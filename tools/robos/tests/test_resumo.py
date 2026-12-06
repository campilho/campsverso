import gzip
import json
from pathlib import Path

import pytest

from tools.robos import resumo

_EXAMPLES = Path(__file__).resolve().parents[3] / "contracts/examples/valid"


def _fact(name: str, **fields: object) -> bytes:
    event = json.loads((_EXAMPLES / f"campsverso.{name}.json").read_bytes())
    event["data"].update(fields)
    return json.dumps(event).encode() + b"\n"


@pytest.mark.parametrize("compressed", [False, True])
def test_office_day(tmp_path: Path, capsys: pytest.CaptureFixture[str], compressed: bool) -> None:
    archive = b"".join(
        [
            _fact("office.ticket.created.v1"),
            _fact("office.ticket.taken.v1", by="kenji"),
            _fact("office.ticket.delivered.v1", by="kenji"),
            b'{"type":\n',
            b'{"type":"campsverso.office.ticket.pr_opened.v9","data":{"number":999}}\n',
            _fact("office.ticket.pr_opened.v1"),
            _fact("office.ticket.pr_merged.v1"),
            _fact("office.ticket.returned.v1"),
            _fact("office.ticket.returned.v2"),
            _fact("office.ticket.archived.v1", number=3, ticket_id="pedido-003"),
            _fact("office.hand.raised.v1"),
            _fact("office.hand.answered.v1--mente"),
            _fact("office.hand.answered.v1", controller={"type": "human", "id": "human/camps"}),
            _fact("office.hand.answered.v1", channel="phone"),
            _fact("office.hand.expired.v1"),
            _fact("llm.call.completed.v1", avatar_id="kenji", cost_usd=0.01),
            _fact("llm.call.completed.v1--conselheiro", avatar_id="kenji"),
            _fact("llm.call.completed.v1", avatar_id="livia", cost_usd=0.000002),
            _fact("llm.call.completed.v1", charged=False, cost_usd=99),
            _fact("office.limit.reached.v1"),
            _fact("ops.budget.exceeded.v1"),
            _fact("ops.budget.exceeded.v2"),
        ]
    )
    path = tmp_path / ("dia.jsonl.gz" if compressed else "dia.jsonl")
    path.write_bytes(gzip.compress(archive) if compressed else archive)
    assert resumo.main([str(path)]) == 0
    text = capsys.readouterr().out
    for label in ("criados", "pegos", "entregues", "com PR aberto", "mesclados", "arquivados"):
        assert f"Pedidos {label} (1) — #3 kenji" in text
    assert "devolvidos (2) — #3 kenji, #3 kenji" in text
    for label in (
        "levantadas",
        "respondidas na sala (mente do gerente)",
        "respondidas na sala (Camps)",
        "respondidas pelo telefone",
        "vencidas",
    ):
        assert f"{label}: 1" in text
    assert "Gasto total US$ 0,075102 — kenji US$ 0,0751, livia US$ 0,000002" in text
    assert "Travas (1) — mao_por_hora (kenji)" in text
    assert "Tetos de gasto (2) — dia US$ 0,6 (1x), pedido-3 US$ 1 (1x)" in text


def test_empty_day() -> None:
    assert resumo.summarize([]).splitlines() == [
        "Nenhum pedido movimentado.",
        "Mãos: nenhuma",
        "Gasto total US$ 0",
        "Travas: nenhuma trava",
    ]


def test_ticket_owners() -> None:
    text = resumo.summarize(
        [
            _fact("office.ticket.created.v1--para-todos"),
            _fact("office.ticket.pr_opened.v1"),
            _fact("office.ticket.archived.v1"),
            _fact("office.ticket.taken.v1", by="tiago"),
            _fact("office.ticket.returned.v1"),
            _fact("office.ticket.taken.v1", by="livia"),
            _fact("office.ticket.delivered.v1", by="livia"),
        ]
    )
    assert "com PR aberto (1) — #3 sem dev identificado" in text
    assert "criados (1) — #22 kenji" in text
    assert "arquivados (1) — #2 sem dev identificado" in text
    assert "devolvidos (1) — #3 tiago" in text
    assert "entregues (1) — #3 livia" in text


def test_busy_day_fits_phone() -> None:
    lines = [_fact("office.ticket.created.v1", number=n, assignee="kenji") for n in range(1, 201)]
    lines.extend(
        [
            _fact("office.ticket.pr_merged.v1"),
            _fact("office.hand.raised.v1"),
            _fact("llm.call.completed.v1"),
            _fact("office.limit.reached.v1"),
            _fact("ops.budget.exceeded.v2"),
        ]
    )
    text = resumo.summarize(lines)
    assert text == resumo.summarize(lines)
    assert len(text + "\n") <= 1000
    for detail in (
        "criados (200) — #1 kenji",
        "mesclados (1) — #3 kenji",
        "levantadas: 1",
        "camps US$ 0,000168",
        "mao_por_hora",
        "pedido-3 US$ 1",
    ):
        assert detail in text
