"""A homologação do ramo do projeto no laço do supervisor (o M35, ADR-0106), com um contêiner falso:
a ponta nova, o resultado ao kernel, a falha em volta, a ponta que anda no meio e o fim do
projeto."""

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from campsverso_supervisor.homologacao import ALERT, RETRY_SECONDS, Homologator, Scene, Verdict
from campsverso_supervisor.state import Journal

A, B = "a" * 40, "b" * 40


@dataclass
class Box:
    url: str = "http://127.0.0.1:8767"
    verdicts: dict[str, Verdict | Exception] = field(
        default_factory=dict[str, "Verdict | Exception"]
    )
    judged: list[str] = field(default_factory=list[str])
    finals: list[bool] = field(default_factory=list[bool])
    scenes: list[Scene] = field(default_factory=list[Scene])
    reopened: list[str] = field(default_factory=list[str])
    canceled: list[str] = field(default_factory=list[str])
    removed: int = 0
    up: bool = False
    gate: asyncio.Event = field(default_factory=asyncio.Event)

    async def judge(self, branch: str, head: str, final: bool, scene: Scene) -> Verdict:
        self.judged.append(head)
        self.scenes.append(scene)
        self.finals.append(final)
        try:
            await self.gate.wait()
        except asyncio.CancelledError:
            self.canceled.append(head)
            raise
        found = self.verdicts.get(head, Verdict(photo="/fotos/a.png"))
        if isinstance(found, Exception):
            raise found
        self.up = found.step is None
        return found

    async def reopen(self, branch: str, head: str, scene: Scene) -> None:
        self.reopened.append(head)
        self.scenes.append(scene)
        self.up = True

    async def answering(self) -> bool:
        return self.up

    async def remove(self) -> None:
        self.removed += 1
        self.up = False


@dataclass
class Office:
    about: dict[str, Any] | None = None
    down: bool = False
    deaf: bool = False  # o gateway não aceita o resultado
    results: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    alerts: list[tuple[str, str | None]] = field(default_factory=list[tuple[str, str | None]])

    async def project(self) -> Mapping[str, Any] | None:
        if self.down:
            raise RuntimeError("fora do ar")
        return self.about

    async def homologation(self, result: Mapping[str, Any]) -> bool:
        if self.deaf:
            return False
        assert self.about is not None
        self.results.append(dict(result))
        self.about["homologated" if result["passed"] else "failed"] = result["head"]
        return True

    async def alert(self, key: str, text: str | None) -> bool:
        self.alerts.append((key, text))
        return True


class Rig:
    def __init__(self, home: Path) -> None:
        self.box, self.office, self.now = Box(), Office(_project()), 0.0
        self.journal = Journal(home / "supervisor.jsonl", lambda: datetime.now(UTC))
        self.loop = Homologator(self.box, self.journal, lambda: self.now)

    async def turn(self) -> None:
        await self.loop.turn(self.office)
        for _ in range(5):  # a tarefa ao lado anda até onde dá
            await asyncio.sleep(0)

    def steps(self) -> list[str]:
        return [str(e["step"]) for e in self.journal.entries()]


def _project(head: str | None = A, state: str = "em_andamento") -> dict[str, Any]:
    return {
        "id": "projeto-ficha",
        "title": "A ficha",
        "state": state,
        "branch": "projeto/ficha",
        "head": head,
        "homologated": None,
        "failed": None,
        "complete": False,
    }


@pytest.fixture
def rig(tmp_path: Path) -> Rig:
    return Rig(tmp_path)


async def test_a_ponta_nova_e_julgada_uma_vez_e_o_resultado_vai_ao_kernel(rig: Rig) -> None:
    await rig.turn()
    assert rig.loop.busy  # o contêiner anda ao lado; o laço não espera
    await rig.turn()
    rig.box.gate.set()
    await rig.turn()
    await rig.turn()
    assert not rig.loop.busy
    assert rig.office.results == [{"project_id": "projeto-ficha", "head": A, "passed": True}]
    await rig.turn()
    assert rig.box.judged == [A]
    assert rig.steps() == ["homologando", "homologou"]
    (last,) = [e for e in rig.journal.entries() if e["step"] == "homologou"]
    assert (last["photo"], last["url"], last["title"]) == ("/fotos/a.png", rig.box.url, "A ficha")


async def test_a_falha_do_ramo_vai_com_o_passo_e_espera_a_proxima_ponta(rig: Rig) -> None:
    rig.box.gate.set()
    rig.box.verdicts[A] = Verdict(step="os testes da tela", report="falta o botão")
    for _ in range(3):
        await rig.turn()
    (result,) = rig.office.results
    assert result["passed"] is False
    assert result["report"] == "Falhou em: os testes da tela.\nfalta o botão"
    rig.now += 10 * RETRY_SECONDS
    await rig.turn()
    assert rig.box.judged == [A]  # a mesma ponta não volta
    assert rig.office.about is not None
    rig.office.about["head"] = B
    for _ in range(3):
        await rig.turn()
    assert (rig.box.judged, rig.office.results[-1]["passed"]) == ([A, B], True)


async def test_o_que_falha_em_volta_nao_e_do_ramo_avisa_uma_vez_e_tenta_de_novo(rig: Rig) -> None:
    rig.box.gate.set()
    rig.box.verdicts[A] = RuntimeError("a imagem do computador não tem o navegador")
    for _ in range(3):
        await rig.turn()
    assert (rig.office.results, rig.box.judged) == ([], [A])
    rig.now += RETRY_SECONDS + 1
    for _ in range(3):
        await rig.turn()
    assert rig.box.judged == [A, A]
    ((key, text),) = rig.office.alerts
    assert key == ALERT
    assert "não tem o navegador" in str(text)
    del rig.box.verdicts[A]
    rig.now += RETRY_SECONDS + 1
    for _ in range(3):
        await rig.turn()
    assert rig.office.results[-1]["passed"] is True
    assert rig.office.alerts[-1] == (ALERT, None)
    assert [s for s in rig.steps() if s in ("faltou", "voltou_a_ter")] == ["faltou", "voltou_a_ter"]


async def test_a_ponta_que_anda_no_meio_cancela_a_velha_e_o_gateway_fora_nao(rig: Rig) -> None:
    await rig.turn()
    rig.office.down = True
    await rig.turn()
    assert rig.loop.busy
    rig.office.down = False
    assert rig.office.about is not None
    rig.office.about["head"] = B
    rig.box.gate.clear()
    await rig.turn()
    assert (rig.box.canceled, rig.box.judged) == ([A], [A, B])
    await rig.loop.close()
    assert rig.box.canceled == [A, B]


async def test_o_resultado_espera_o_gateway_voltar(rig: Rig) -> None:
    rig.box.gate.set()
    rig.office.deaf = True
    for _ in range(4):
        await rig.turn()
    assert (rig.office.results, rig.box.judged) == ([], [A])
    rig.office.deaf = False
    await rig.turn()
    assert len(rig.office.results) == 1
    assert rig.steps() == ["homologando", "homologou"]


async def test_planejando_nao_julga_e_a_que_passou_volta_a_ficar_de_pe(rig: Rig) -> None:
    rig.box.gate.set()
    rig.office.about = _project(state="planejando")
    await rig.turn()
    rig.office.about = _project(None)  # nada entrou no ramo
    await rig.turn()
    assert rig.box.judged == []
    rig.office.about = _project() | {"homologated": A, "state": "homologado"}
    await rig.turn()  # o Mac reiniciou: de pé outra vez, sem julgar
    await rig.turn()
    assert (rig.box.reopened, rig.box.judged, rig.office.results) == ([A], [], [])


async def test_sem_projeto_aberto_o_conteiner_sai_uma_vez(rig: Rig) -> None:
    rig.office.about = None
    await rig.turn()
    await rig.turn()
    assert rig.box.removed == 1
    assert rig.steps() == []


async def test_com_todos_os_pedidos_dentro_a_ponta_e_julgada_como_a_final(rig: Rig) -> None:
    """O gabarito só roda no fim: antes, ele falharia à toa e abriria um conserto. E a ponta que já
    passou volta quando o último pedido é arquivado depois dela, para o PR final abrir."""
    rig.box.gate.set()
    for _ in range(3):
        await rig.turn()
    assert (rig.box.judged, rig.box.finals) == ([A], [False])
    assert rig.office.about is not None
    rig.office.about["complete"] = True
    rig.now += RETRY_SECONDS + 1
    for _ in range(3):
        await rig.turn()
    assert (rig.box.judged, rig.box.finals) == ([A, A], [False, True])
    rig.office.about["state"] = "homologado"  # o kernel viu tudo dentro
    rig.now += RETRY_SECONDS + 1
    for _ in range(3):
        await rig.turn()
    assert rig.box.judged == [A, A]


async def test_o_mundo_do_plano_vai_ao_computador_ao_julgar_e_ao_reabrir(rig: Rig) -> None:
    """ADR-0109: o projeto que é um cartucho novo sobe no mundo dele."""
    rig.box.gate.set()
    rig.office.about = {**_project(), "world": "office-novo-demo", "tests": "novo"}
    await rig.turn()
    await rig.turn()
    wanted = Scene("office-novo-demo", "novo")
    assert rig.box.scenes == [wanted]
    rig.office.about = {**(rig.office.about or {}), "homologated": A, "state": "homologado"}
    rig.box.up = False
    rig.now += 3600
    await rig.turn()
    await rig.turn()
    assert (rig.box.reopened, rig.box.scenes) == ([A], [wanted, wanted])
