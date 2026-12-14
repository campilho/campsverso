"""A medida do escritório (o plano do M32, §6): por pedido e por dia, do arquivo e do diário do
supervisor, sem modelo."""

from pathlib import Path
from typing import Any

from campsverso_tools.medida import collect, main, render

OFFICE = "campsverso.office."


def _fact(kind: str, at: str, **data: Any) -> dict[str, Any]:
    return {"type": kind, "simtime": f"2026-12-14T{at}:00-03:00", "time": "x", "data": data}


T = {"ticket_id": "pedido-007", "number": 7}
EVENTS = [
    _fact(OFFICE + "ticket.created.v1", "08:00", **T, title="O polimento", author="camps"),
    _fact(OFFICE + "ticket.taken.v1", "08:10", **T, by="tiago"),
    _fact(
        OFFICE + "session.opened.v1", "09:00", **T, dev="tiago", session=1, harness="claude_code"
    ),
    _fact(OFFICE + "session.closed.v1", "09:40", **T, dev="tiago", session=1, ending="pausa"),
    _fact(
        OFFICE + "session.opened.v1", "10:00", **T, dev="tiago", session=2, harness="claude_code"
    ),
    _fact(OFFICE + "session.closed.v1", "10:30", **T, dev="tiago", session=2, ending="falha"),
    _fact(OFFICE + "ticket.stuck.v1", "10:30", **T, dev="tiago", session=2, signal="falha"),
    _fact(OFFICE + "reflection.chosen.v1", "10:31", **T, dev="tiago", choice="perguntar"),
    _fact(
        OFFICE + "hand.raised.v1",
        "10:32",
        hand_id="mao-001",
        number=1,
        ticket_id="pedido-007",
        ticket_number=7,
    ),
    _fact(
        OFFICE + "hand.answered.v1",
        "10:50",
        hand_id="mao-001",
        number=1,
        ticket_id="pedido-007",
        ticket_number=7,
        by="camps",
    ),
    _fact(
        OFFICE + "session.opened.v1", "11:00", **T, dev="tiago", session=3, harness="claude_code"
    ),
    _fact(OFFICE + "session.closed.v1", "12:00", **T, dev="tiago", session=3, ending="pronto"),
    _fact(OFFICE + "ticket.delivered.v1", "12:01", **T, by="tiago"),
    _fact(OFFICE + "ticket.returned.v2", "13:00", **T, by="camps", comment="O teste."),
    _fact(OFFICE + "session.pause_requested.v1", "13:05", **T, via="telefone", by="camps"),
    _fact(
        "campsverso.llm.call.completed.v1",
        "09:30",
        ticket_id="pedido-007",
        cost_usd=1.25,
        charged=True,
    ),
    _fact("campsverso.llm.call.completed.v1", "09:31", cost_usd=0.5, charged=False),
    _fact("campsverso.avatar.possessed.v1", "08:00", avatar_id="camps"),
    _fact("campsverso.world.entity.moved.v1", "08:00"),
]
JOURNAL = [
    {"at": "2026-12-14T03:00:00-03:00", "step": "dormiu"},
    {"at": "2026-12-14T07:00:00-03:00", "step": "acordou", "minutes": 240},
    {"at": "2026-12-14T07:30:00-03:00", "step": "troca"},
    {"at": "2026-12-13T07:30:00-03:00", "step": "troca"},
]


def test_a_medida_por_pedido_e_por_dia() -> None:
    measure = collect(EVENTS, JOURNAL, since="2026-12-14")
    (ticket,) = measure.tickets.values()
    assert (ticket.number, ticket.title, ticket.dev, ticket.sessions) == (
        7,
        "O polimento",
        "tiago",
        3,
    )
    assert (ticket.hands, dict(ticket.answered_by), ticket.returns) == (1, {"camps": 1}, 1)
    assert ticket.cost == 1.25
    report = render("office-campsverso-04", Path("arquivo"), measure)
    assert (
        "| 7 | tiago | 3 (pr 1, pa 1, f 1) | falha → perguntar | 1 (camps 1) | 1"
        " | pausou pelo telefone 1 | US$ 1,25 | 3 h 01 | devolvido |"
    ) in report
    assert "| seg 14/12 | 3 | 0 | 1 | 1 | 1 | 1 | US$ 1,25 | 1 | 0 | 1 (240 min) |" in report
    assert "13/12" not in report  # a troca do dia de antes fica fora do período


def test_sem_o_arquivo_a_medida_diz_e_sai_com_1(tmp_path: Path) -> None:
    assert main([str(tmp_path / "nao-ha")]) == 1
    assert main([str(tmp_path), "--de", "ontem"]) == 2
    assert main([str(tmp_path)]) == 0
