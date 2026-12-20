"""O atendimento do acervo (o M36, ADR-0107): o que cada papel pode, o teto das regras, o descarte e
a entrada dos arquivos. Os nomes e os textos são inventados."""

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest

from campsverso_adapters import (
    DiskBlobStore,
    FakeWallClock,
    ProcessDocumentReader,
    SqliteKnowledge,
    load_roles,
)
from campsverso_adapters.document_parse import markdown_sections
from campsverso_knowledge.intake import Intake, original_key, safe_name
from campsverso_knowledge.library import DEV_RIGHTS, NEEDS, RULES_MAX, Library
from campsverso_knowledge.repository import FOLDERS, repository_drafts, summary_of, title_of
from campsverso_ports import Role, Section

REPO = Path(__file__).resolve().parents[3]
ROLES = load_roles(REPO / "config" / "papeis.yaml")
WHO: dict[str, Role] = {"rosa": "owner", "ivo": "operator", "ana": "player", "gui": "guest"}


class Rig:
    def __init__(self, folder: Path) -> None:
        self.clock = FakeWallClock(datetime(2026, 12, 19, 13, 0, tzinfo=UTC))
        self.port = SqliteKnowledge(folder / "acervo.sqlite")
        self.changes = 0
        self.library = Library(
            self.port,
            self.clock,
            ZoneInfo("America/Sao_Paulo"),
            organization="exemplo",
            cap_usd=10.0,
            changed=self._changed,
        )
        self.blobs = DiskBlobStore(folder)
        self.inbox = folder / "entrada"
        self.inbox.mkdir()
        self.intake = Intake(self.library, self.inbox, self.blobs, ProcessDocumentReader())

    def _changed(self) -> None:
        self.changes += 1

    def ask(self, who: str, op: str, **more: Any) -> dict[str, Any]:
        rights = ROLES[WHO[who]].fos if who in WHO else DEV_RIGHTS
        return self.library.serve({"who": who, "op": op, **more}, rights)

    async def send(self, who: str, data: bytes, filename: str, **more: Any) -> dict[str, Any]:
        (self.inbox / ("ab" * 16)).write_bytes(data)
        ask = {"who": who, "op": "upload", "upload": "ab" * 16, "filename": filename, **more}
        return await self.intake.receive(ask, ROLES[WHO[who]].fos)

    def add(self, title: str, text: str = "Um texto.", by: str = "rosa", **more: Any) -> str:
        item = self.ask(by, "propose", title=title, text=text, **more)["item"]["item_id"]
        assert self.ask("rosa", "approve", item_id=item)["ok"]
        return str(item)


@pytest.fixture
def rig(tmp_path: Path) -> Rig:
    return Rig(tmp_path)


def refused(reply: Mapping[str, Any]) -> bool:
    return bool(reply.get("refused"))


def test_cada_papel_faz_so_o_que_o_plano_diz(rig: Rig) -> None:
    """A tabela do §4 do plano: o convidado não faz nada, e o dev é como o jogador."""
    can = {who: {op for op in NEEDS if NEEDS[op] in ROLES[role].fos} for who, role in WHO.items()}
    assert can["rosa"] == set(NEEDS)
    assert set(NEEDS) - can["ivo"] == {"discard"}
    assert can["ana"] == {op for op in NEEDS if NEEDS[op] in DEV_RIGHTS}
    assert not can["gui"]
    for op in ("state", "items", "search", "propose", "log"):
        assert refused(rig.ask("gui", op, text="x", title="x"))
    assert refused(rig.ask("ana", "log"))
    assert refused(rig.ask("ana", "approve", item_id="item-0001"))


def test_a_ficha_espera_a_aprovacao_e_so_entao_a_busca_a_acha(rig: Rig) -> None:
    item = rig.ask("ana", "propose", title="Feira", text="A feira abre às 8 de sábado.")["item"]
    assert (item["status"], item["origin"]["by"]) == ("proposed", "ana")
    assert (rig.library.waiting(), rig.changes) == (1, 1)
    assert rig.ask("ana", "search", text="feira") == {"ok": True, "excerpts": [], "hidden": 0}
    assert rig.ask("tiago", "item", item_id=item["item_id"])["error"] == "não achei este item"
    done = rig.ask("ivo", "approve", item_id=item["item_id"])["item"]
    assert done["origin"]["approved_by"] == "ivo"
    (found,) = rig.ask("tiago", "search", text="quando abre a feira?")["excerpts"]
    assert (found["title"], found["text"]) == ("Feira", "A feira abre às 8 de sábado.")
    actions = [entry["action"] for entry in rig.ask("ivo", "log")["log"]]
    assert len(actions) == 2


def test_so_o_proprietario_reserva_e_o_reservado_nao_aparece(rig: Rig) -> None:
    given = {"title": "Salários", "text": "A tabela.", "reserved": True}
    for who in ("ana", "ivo"):
        assert refused(rig.ask(who, "propose", **given))
    item = rig.add("Salários", "A tabela.", reserved=True)
    assert refused(rig.ask("ivo", "amend", item_id=item, reserved=False))
    assert rig.ask("ivo", "item", item_id=item)["item"]["reserved"] is True
    for who in ("ana", "kenji"):
        assert rig.ask(who, "item", item_id=item)["error"] == "não achei este item"
        assert rig.ask(who, "search", text="tabela") == {"ok": True, "excerpts": [], "hidden": 1}


def test_uma_regra_da_casa_e_so_do_proprietario(rig: Rig) -> None:
    text = "Todo pedido cita o documento de onde veio."
    rule = rig.ask("ana", "propose", title="Fontes", text=text, kind="rule")["item"]
    assert rule["summary"] == text
    assert refused(rig.ask("ivo", "approve", item_id=rule["item_id"]))
    assert rig.ask("rosa", "approve", item_id=rule["item_id"])["ok"]
    # O texto aprovado não muda: outra regra entra no lugar, e só vale quando aprovada.
    assert (
        "proponha outra" in rig.ask("rosa", "amend", item_id=rule["item_id"], summary="x")["error"]
    )
    other = rig.add("Fontes", "Cite a página.", kind="rule", replaces=rule["item_id"])
    assert [r.item_id for r in rig.port.rules("2026-12-19")] == [other]
    assert other in rig.ask("rosa", "restore", item_id=rule["item_id"])["error"]


def test_o_teto_das_regras(rig: Rig) -> None:
    long = rig.ask("rosa", "propose", title="Longa", text="a" * 401, kind="rule")
    assert "400 caracteres" in long["error"]
    for n in range(5):
        rig.add(f"Regra {n}", f"{n}" * 400, kind="rule")
    over = rig.ask("rosa", "propose", title="Mais uma", text="b", kind="rule")["item"]["item_id"]
    assert "2000 caracteres" in rig.ask("rosa", "approve", item_id=over)["error"]
    for rule in rig.port.rules("2026-12-19"):
        rig.ask("rosa", "archive", item_id=rule.item_id)
    for n in range(RULES_MAX):
        rig.add(f"Curta {n}", "c", kind="rule")
    assert f"{RULES_MAX} regras" in rig.ask("rosa", "approve", item_id=over)["error"]


async def test_o_descarte_pede_o_nome_e_espera_sete_dias(rig: Rig) -> None:
    sent = (await rig.send("ana", b"o mel chega na terca", "Mel.txt"))["item"]
    item = sent["item_id"]
    rig.ask("rosa", "approve", item_id=item)
    assert refused(rig.ask("ivo", "discard", item_id=item, title="Mel"))
    assert "não é o do item" in rig.ask("rosa", "discard", item_id=item, title="Pão")["error"]
    gone = rig.ask("rosa", "discard", item_id=item, title=" mel ")["item"]
    assert gone["discard_at"].startswith("2026-12-26")
    assert rig.ask("ana", "search", text="mel")["excerpts"] == []
    assert rig.library.purge() == []
    rig.clock.advance(7 * 86_400 + 1)
    (sha,) = rig.library.purge()
    assert rig.blobs.get(original_key(sha)) == b"o mel chega na terca"
    assert rig.ask("rosa", "item", item_id=item)["error"] == "não achei este item"


async def test_o_arquivo_entra_na_revisao_com_o_original_guardado(rig: Rig) -> None:
    reply = await rig.send(
        "ana", b"# Entregas\nO mel chega sempre na terca de manha bem cedo.", "a/b/Mel.md"
    )
    item = reply["item"]
    assert (item["title"], item["filename"], item["status"]) == ("Mel", "Mel.md", "proposed")
    assert item["summary"] == "O mel chega sempre na terca de manha bem cedo."
    assert item["original"] is True
    sha = rig.ask("ana", "original", item_id=item["item_id"])["original"]
    assert rig.blobs.get(original_key(sha)) is not None
    assert list(rig.inbox.iterdir()) == []  # a entrada fica vazia


async def test_o_arquivo_com_um_dado_sensivel_fica_retido(rig: Rig) -> None:
    text = "Cadastro do Beto, CPF 529.982.247-25."
    item = (await rig.send("ana", text.encode(), "cadastro.txt"))["item"]
    assert (item["status"], item["held"]) == ("held", ["um CPF"])
    assert "529" not in str(rig.ask("rosa", "log"))
    assert "error" in rig.ask("ivo", "approve", item_id=item["item_id"])  # antes, liberar
    assert rig.ask("ivo", "release", item_id=item["item_id"])["item"]["status"] == "proposed"
    assert rig.ask("ivo", "approve", item_id=item["item_id"])["ok"]


async def test_o_que_nao_se_le_pede_uma_descricao(rig: Rig) -> None:
    bad = await rig.send("ana", b"\x89PNG", "foto.png")
    assert bad["error"] == "não achei texto no arquivo: escreva uma descrição para ele entrar"
    assert not (rig.inbox.parent / "originais").exists()
    good = await rig.send("ana", b"\x89PNG", "foto.png", summary="A fachada da loja em maio.")
    assert rig.ask("rosa", "approve", item_id=good["item"]["item_id"])["ok"]
    assert len(rig.ask("ana", "search", text="fachada")["excerpts"]) == 1
    assert refused(await rig.send("gui", b"x", "a.txt"))
    assert list(rig.inbox.iterdir()) == []


def test_o_nome_do_arquivo_perde_o_caminho_e_os_controles() -> None:
    assert safe_name("../../etc/senhas.txt") == "senhas.txt"
    assert safe_name('C:\\coisas\\a"b\r\n.pdf') == "ab.pdf"
    assert safe_name("..") == "arquivo"


def test_os_documentos_do_repositorio_entram_aprovados_e_nao_se_mudam_aqui(rig: Rig) -> None:
    drafts = repository_drafts(REPO, rig.library.now(), markdown_sections, "a" * 40)
    sources = [d.origin.source for d in drafts]
    assert "docs/decisoes/0107-o-fos-9000.md" in sources
    assert all(s.startswith(tuple(f"{folder}/" for folder, _ in FOLDERS)) for s in sources)
    assert rig.port.sync_repository(drafts, "main", rig.library.now()) == len(drafts)
    found = rig.ask("ana", "search", text="quem aprova uma regra da casa")["excerpts"]
    assert found
    items = rig.ask("ana", "items", text="fos 9000")["items"]
    item = next(i for i in items if i["origin"]["source"].endswith("0107-o-fos-9000.md"))
    assert (item["status"], item["origin"]["commit"], item.get("original")) == (
        "approved",
        "a" * 40,
        None,
    )
    for op in ("archive", "amend", "discard"):
        assert "repositório" in rig.ask("rosa", op, item_id=item["item_id"], title="x")["error"]


def test_um_link_para_fora_nao_entra(tmp_path: Path) -> None:
    folder = tmp_path / "docs" / "decisoes"
    folder.mkdir(parents=True)
    (tmp_path / "segredo.md").write_text("# Segredo\nnada", "utf-8")
    (folder / "0001-a.md").write_text("# Uma decisão\n\nO mel chega na terça.", "utf-8")
    (folder / "0002-b.md").symlink_to(tmp_path / "segredo.md")
    (draft,) = repository_drafts(tmp_path, "2026-12-19T10:00:00Z", markdown_sections)
    assert (draft.title, draft.kind) == ("Uma decisão", "record")


def test_o_titulo_e_o_resumo_de_um_documento() -> None:
    long = "O FOS 9000 lê, responde e propõe, e nunca age no mundo. " * 10
    sections = [Section("", "- uma lista"), Section("Plano > Meta", f"| a | b |\n\n{long}")]
    assert title_of(sections) == "Plano"
    assert summary_of(sections).startswith("O FOS 9000 lê")
    assert summary_of(sections).endswith("…")
