"""O serviço do FOS 9000 no barramento (o M36, ADR-0107): quem responde a quem, com quais direitos,
e o sinal de vida da máquina da sala."""

import asyncio
import contextlib
from collections.abc import AsyncIterator, Mapping
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from campsverso_adapters import (
    DiskBlobStore,
    FakeWallClock,
    InMemoryBus,
    MemoryTelemetry,
    ProcessDocumentReader,
    SequentialUuid7Ids,
    SqliteKnowledge,
)
from campsverso_knowledge.answer import Desk
from campsverso_knowledge.intake import Intake
from campsverso_knowledge.library import Library
from campsverso_knowledge.main import (
    _parse,  # pyright: ignore[reportPrivateUsage]
    commit_of,
    run,
    validators,
)
from campsverso_knowledge.service import ASK, KnowledgeService
from campsverso_ports import BusUnavailableError

W = "office-campsverso-demo"
OWNER = ["ask", "read", "read_reserved", "pending", "propose", "approve", "approve_rule", "log"]


class Office:
    def __init__(self, folder: Path) -> None:
        self.bus, self.clock = InMemoryBus(), FakeWallClock()
        self.telemetry = MemoryTelemetry()
        self.library = Library(
            SqliteKnowledge(":memory:"),
            self.clock,
            ZoneInfo("America/Sao_Paulo"),
            organization="exemplo",
            cap_usd=10.0,
        )
        blobs = DiskBlobStore(folder)
        self.inbox = folder / "entrada"
        self.inbox.mkdir()
        intake = Intake(self.library, self.inbox, blobs, ProcessDocumentReader())
        ids = SequentialUuid7Ids()
        self.desk = Desk(  # sem modelo: só a busca
            self.library, None, ids.new_id, self.telemetry, monotonic=self.clock.monotonic
        )
        self.service = KnowledgeService(
            W,
            self.bus,
            self.library,
            intake,
            blobs,
            self.desk,
            self.clock,
            ids,
            self.telemetry,
            "office_campsverso",
            validators(),
        )

    async def ask(self, where: str, who: str, op: str, **more: Any) -> Mapping[str, Any]:
        message = {"type": ASK, "worldid": W, "who": who, "op": op, **more}
        return await self.bus.ask(f"campsverso.{W}.live.knowledge.{where}", message, 5)


@pytest.fixture
async def office(tmp_path: Path) -> AsyncIterator[Office]:
    office = Office(tmp_path)
    await office.service.start()
    yield office
    await office.service.stop()


async def test_a_pessoa_pede_com_os_direitos_do_papel(office: Office) -> None:
    given = {"title": "Feira", "text": "A feira abre às 8."}
    reply = await office.ask("ask", "ana", "propose", rights=["propose", "read"], **given)
    item = reply["item"]["item_id"]
    assert (await office.ask("ask", "ana", "approve", rights=["read"], item_id=item))["refused"]
    assert (await office.ask("ask", "ana", "items"))["refused"]  # sem direitos, nada
    assert (await office.ask("ask", "rosa", "approve", rights=OWNER, item_id=item))["ok"]


async def test_os_direitos_de_um_dev_sao_fixos_e_o_nome_vem_do_assunto(office: Office) -> None:
    given = {"title": "Ideia", "text": "Um robô que conta o estoque."}
    reply = await office.ask("dev.kenji", "camps", "propose", rights=OWNER, **given)
    assert (reply["item"]["origin"]["by"], reply["item"]["status"]) == ("kenji", "proposed")
    item = reply["item"]["item_id"]
    for op in ("approve", "log", "items", "upload"):
        assert (await office.ask("dev.kenji", "kenji", op, rights=OWNER, item_id=item))["refused"]
    await office.ask("ask", "rosa", "approve", rights=OWNER, item_id=item)
    assert (await office.ask("dev.livia", "livia", "search", text="estoque"))["excerpts"]


async def test_as_mentes_leem_as_regras_da_casa(office: Office) -> None:
    rule = {"title": "Padaria", "text": "Não ligue para a padaria antes das 9.", "kind": "rule"}
    item = (await office.ask("ask", "rosa", "propose", rights=OWNER, **rule))["item"]["item_id"]
    assert (await office.ask("dev.kenji", "kenji", "rules"))["items"] == []  # falta aprovar
    await office.ask("ask", "rosa", "approve", rights=OWNER, item_id=item)
    (found,) = (await office.ask("dev.gerente", "gerente", "rules"))["items"]
    assert found["summary"] == rule["text"]
    for hidden in ("reserved", "restricted"):  # ela vai a todos
        more = {**rule, hidden: True}
        assert not (await office.ask("ask", "rosa", "propose", rights=OWNER, **more))["ok"]
        ask = {"item_id": item, hidden: True}
        assert not (await office.ask("ask", "rosa", "amend", rights=OWNER, **ask))["ok"]


async def test_um_dev_nao_enche_a_revisao_nem_repete(office: Office) -> None:
    async def propose(title: str) -> Mapping[str, Any]:
        return await office.ask("dev.kenji", "kenji", "propose", title=title, text="Um fato.")

    first = await propose("Ideia 1")
    assert first["ok"]
    assert "já propôs" in (await propose("ideia  1"))["error"]
    assert (await propose("Ideia 2"))["ok"]
    assert (await propose("Ideia 3"))["ok"]
    assert "esperam a revisão" in (await propose("Ideia 4"))["error"]
    item = first["item"]["item_id"]
    await office.ask("ask", "rosa", "reject", rights=OWNER, item_id=item)
    assert "já propôs" in (await propose("Ideia 1"))["error"]  # a recusada também conta
    assert (await propose("Ideia 4"))["ok"]


async def test_um_pedido_torto_nao_derruba_o_servico(office: Office) -> None:
    reply = await office.ask("ask", "ana", "apagar_tudo", rights=OWNER)
    assert reply == {
        "type": "campsverso.live.knowledge.reply.v1",
        "worldid": W,
        "ok": False,
        "error": "não entendi o pedido",
    }


async def test_o_sinal_de_vida_diz_o_que_espera(office: Office) -> None:
    assert (office.service.pulse()["state"], office.service.pulse()["waiting"]) == ("ocioso", 0)
    assert validators()(office.service.pulse())
    (office.inbox / ("cd" * 16)).write_bytes(b"O mel chega cedo.")
    more = {"upload": "cd" * 16, "filename": "mel.txt", "rights": ["propose"]}
    assert (await office.ask("upload", "ana", "upload", **more))["ok"]
    assert (office.service.pulse()["state"], office.service.pulse()["waiting"]) == ("esperando", 1)
    office.service.working(True)
    assert office.service.pulse()["state"] == "recebendo"
    stop = asyncio.Event()
    beating = asyncio.create_task(office.service.beat(stop))
    async with asyncio.timeout(5):
        while len(office.bus.announced) < 1:
            await asyncio.sleep(0.01)
        office.service.working(False)  # a mudança adianta o próximo
        while len(office.bus.announced) < 2:
            await asyncio.sleep(0.01)
    stop.set()
    office.service.changed()
    await asyncio.wait_for(beating, 5)
    assert [m["state"] for _, m in office.bus.announced][:2] == ["recebendo", "esperando"]


async def test_sem_modelo_a_pergunta_e_recusada_com_o_motivo(office: Office) -> None:
    reply = await office.ask("ask", "ana", "question", rights=OWNER, text="Que horas abre?")
    assert not reply["ok"]
    assert "sem modelo" in reply["error"]
    assert (await office.ask("ask", "ana", "questions", rights=OWNER))["answers"] == []


async def test_parado_ninguem_responde(office: Office) -> None:
    await office.service.stop()
    with contextlib.suppress(BusUnavailableError):
        await office.ask("ask", "ana", "state", rights=OWNER)
        raise AssertionError("alguém respondeu")


@pytest.mark.parametrize("world", ["farm-camps-01", "office-campsverso-demo"])
async def test_sem_a_organizacao_ou_sem_a_senha_o_processo_so_espera(
    world: str, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("NATS_KNOWLEDGE_PASSWORD", raising=False)
    args = _parse(["--world", f"config/worlds/{world}.yaml", "--organization-dir", str(tmp_path)])
    task = asyncio.create_task(run(args))
    await asyncio.sleep(0.2)
    assert not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert list(tmp_path.iterdir()) == []


def test_o_commit_da_versao_no_ar() -> None:
    assert commit_of({"CAMPSVERSO_COMMIT": "a" * 40}) == "a" * 40
    assert commit_of({"CAMPSVERSO_COMMIT": "main; rm"}) is None
    assert commit_of({}) is None
