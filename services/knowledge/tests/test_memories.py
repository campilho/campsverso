"""As memórias dos devs no acervo (o M36, ADR-0107): montadas dos fatos, lidas só por quem pode. Os
nomes e as lições são inventados."""

from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from campsverso_adapters import FakeWallClock, SqliteKnowledge
from campsverso_knowledge.answer import source_block
from campsverso_knowledge.library import Library
from campsverso_knowledge.memories import memory_drafts
from campsverso_ports import Reader

OWNER = frozenset({"read", "read_reserved", "memories", "approve", "discard", "reserve"})
PLAYER = frozenset({"read", "ask", "propose"})


def fact(
    kind: str, day: int, world: str = "w-2", who: str = "kenji", **data: Any
) -> dict[str, Any]:
    return {
        "type": f"campsverso.memory.{kind}",
        "worldid": world,
        "simtime": f"2026-12-{day:02d}T09:00:00-03:00",
        "data": {"avatar_id": who, **data},
    }


def formed(
    number: int, day: int, text: str, world: str = "w-2", who: str = "kenji"
) -> dict[str, Any]:
    return fact(
        "belief.formed.v1",
        day,
        world,
        who,
        belief_id=f"bel-{number:04d}",
        statement=text,
        confidence=0.6,
    )


FACTS: list[dict[str, Any]] = [
    formed(1, 1, "O forno demora.", world="w-1"),
    formed(1, 3, "A entrega é às 8."),  # o mundo novo começou sem a memória: o id volta ao zero
    formed(2, 3, "O portão emperra."),
    fact(
        "belief.updated.v1",
        4,
        belief_id="bel-0001",
        statement="A entrega é às 7.",
        confidence={"before": 0.6, "after": 0.85},
    ),
    fact("belief.retracted.v1", 4, belief_id="bel-0002", statement="O portão emperra."),
    fact("reflected.v1", 4, summary="Entreguei o cardápio.", plan="Cobrir o caso vazio."),
    fact("noted.v1", 5, text="Conferir o estoque antes."),
    formed(1, 5, "O cliente prefere azul.", who="livia"),
    {"type": "campsverso.world.clock.v1", "data": {}},
]


def test_cada_dev_vira_um_item_com_as_licoes_que_valem() -> None:
    kenji, livia = memory_drafts(FACTS, {"kenji": "Kenji"})
    assert (kenji.title, kenji.kind, livia.title) == (
        "O que Kenji aprendeu",
        "memory",
        "O que livia aprendeu",
    )
    assert [(s.place, s.text) for s in kenji.sections] == [
        ("lição de 2026-12-04, confiança 0,85", "A entrega é às 7."),
        ("lição de 2026-12-01, confiança 0,60, do mundo w-1", "O forno demora."),
        ("a revisão de 2026-12-04", "Entreguei o cardápio.\n\nO plano: Cobrir o caso vazio."),
        ("anotação de 2026-12-05", "Conferir o estoque antes."),
    ]


def test_so_quem_pode_le_as_memorias_e_ninguem_mexe_nelas() -> None:
    clock = FakeWallClock(datetime(2026, 12, 19, 13, 0, tzinfo=UTC))
    port = SqliteKnowledge(":memory:")
    library = Library(
        port, clock, ZoneInfo("America/Sao_Paulo"), organization="exemplo", cap_usd=10.0
    )
    drafts = memory_drafts(FACTS, {"kenji": "Kenji"})
    assert port.sync_memories(drafts, library.now()) == 2
    assert port.sync_memories(drafts, library.now()) == 0

    def ask(op: str, rights: frozenset[str], **more: Any) -> dict[str, Any]:
        return library.serve({"who": "rosa", "op": op, **more}, rights)

    found = ask("search", OWNER, text="entrega")
    item = found["excerpts"][0]["item_id"]
    assert found["excerpts"][0]["text"] == "A entrega é às 7."
    # Para os outros ela não existe, e a resposta não diz que existe.
    assert ask("search", PLAYER, text="entrega") == {"ok": True, "excerpts": [], "hidden": 0}
    assert ask("items", PLAYER)["items"] == []
    assert not ask("item", PLAYER, item_id=item)["ok"]
    for op in ("archive", "discard", "amend"):
        assert "a memória é do dev" in ask(op, OWNER, item_id=item, title="x")["error"]
    assert "original" not in ask("item", OWNER, item_id=item)["item"]

    # A memória que muda fica com o mesmo id, e o texto antigo sai da busca.
    later = [*FACTS, fact("belief.retracted.v1", 6, belief_id="bel-0001", statement="x")]
    assert port.sync_memories(memory_drafts(later, {"kenji": "Kenji"}), library.now()) == 1
    assert ask("search", OWNER, text="entrega")["excerpts"] == []
    assert ask("item", OWNER, item_id=item)["ok"]
    assert port.sync_memories([], library.now()) == 2
    assert ask("items", OWNER)["items"] == []


def test_o_modelo_sabe_que_e_uma_memoria() -> None:
    port = SqliteKnowledge(":memory:")
    port.sync_memories(memory_drafts(FACTS, {"kenji": "Kenji"}), "2026-12-19T13:00:00Z")
    reader = Reader("rosa", memories=True)
    (excerpt, *_) = port.search("cardápio", reader, today="2026-12-19").excerpts
    title = source_block("trecho-1", excerpt)["title"]
    assert title == "O que Kenji aprendeu (a revisão de 2026-12-04), a memória de um dev"
