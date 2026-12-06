import gzip
import json
from pathlib import Path

import pytest

from tools.robos import resumo


def _fact(kind: str, minute: int, **data: object) -> str:
    envelope = {
        "specversion": "1.0",
        "type": f"campsverso.{kind}",
        "simtime": f"2026-12-07T10:{minute:02d}:00-03:00",
        "worldid": "office-campsverso-04",
        "data": data,
    }
    return json.dumps(envelope, ensure_ascii=False)


def _hand(kind: str, minute: int, number: int, dev: str, ticket: int, **data: object) -> str:
    return _fact(
        kind,
        minute,
        hand_id=f"mao-{number:03d}",
        number=number,
        avatar_id=dev,
        ticket_id=f"pedido-{ticket:03d}",
        ticket_number=ticket,
        **data,
    )


def _call(minute: int, who: str, cost: float, *, charged: bool = True) -> str:
    controller = {"type": "llm", "id": f"llm/{who}"}
    return _fact(
        "llm.call.completed.v1",
        minute,
        controller=controller,
        avatar_id=who,
        cost_usd=cost,
        charged=charged,
    )


DAY = [
    _fact("office.ticket.created.v1", 1, ticket_id="pedido-004", number=4, assignee="kenji"),
    _fact("office.ticket.created.v1", 2, ticket_id="pedido-005", number=5),
    _fact("office.ticket.taken.v1", 3, ticket_id="pedido-004", number=4, by="kenji"),
    _fact("office.ticket.taken.v1", 4, ticket_id="pedido-005", number=5, by="tiago"),
    _fact("office.ticket.delivered.v1", 5, ticket_id="pedido-004", number=4, by="kenji"),
    _fact("office.ticket.pr_opened.v1", 6, ticket_id="pedido-004", number=4, pull_request=9),
    _fact("office.ticket.pr_merged.v1", 7, ticket_id="pedido-004", number=4, pull_request=9),
    _fact("office.ticket.returned.v2", 8, ticket_id="pedido-005", number=5, by="gerente"),
    _fact("office.ticket.archived.v1", 9, ticket_id="pedido-005", number=5, by="gerente"),
    _hand("office.hand.raised.v1", 10, 1, "tiago", 5),
    _hand("office.hand.raised.v1", 11, 2, "kenji", 4),
    _hand("office.hand.raised.v1", 12, 3, "tiago", 5),
    _hand("office.hand.raised.v1", 13, 4, "kenji", 4),
    _hand("office.hand.answered.v1", 14, 1, "tiago", 5, channel="screen", by="gerente"),
    _hand(
        "office.hand.answered.v1",
        15,
        2,
        "kenji",
        4,
        channel="screen",
        controller={"type": "llm", "id": "llm/gerente"},
    ),
    _hand("office.hand.answered.v1", 16, 3, "tiago", 5, channel="phone", by="gerente"),
    _hand("office.hand.expired.v1", 17, 4, "kenji", 4, outcome="fallback"),
    _call(18, "tiago", 0.5),
    _call(19, "kenji", 0.25),
    _call(20, "kenji", 0.125),
    _call(21, "tiago", 100.0, charged=False),
    _fact("office.limit.reached.v1", 22, limit="mao_por_hora", who="tiago", outcome="recusou"),
    _fact(
        "ops.budget.exceeded.v2",
        23,
        scope="ticket",
        ticket_id="pedido-004",
        spent_usd=2.5,
        limit_usd=2.0,
        paused=False,
    ),
]


def _summary(lines: list[str]) -> str:
    return resumo.summary(iter(lines))


def test_tickets_with_number_and_dev() -> None:
    text = _summary(DAY)
    assert text.startswith("Resumo do dia 2026-12-07\n")
    assert (
        "Pedidos: criados 4 (kenji), 5 (tiago); pegos 4 (kenji), 5 (tiago); entregues 4 (kenji); "
        "com PR aberto 4 (kenji, PR #9); mesclados 4 (kenji); devolvidos 5 (tiago); "
        "arquivados 5 (tiago)." in text
    )


def test_hands_by_channel_and_who_answered() -> None:
    text = _summary(DAY)
    assert "levantadas 4: pedido 4 (kenji), pedido 4 (kenji), pedido 5 (tiago)" in text
    assert "respondidas na sala pela mente do gerente 1: pedido 4 (kenji)" in text
    assert "respondidas na sala pelo Camps 1: pedido 5 (tiago)" in text
    assert "respondidas pelo telefone 1: pedido 5 (tiago)" in text
    assert "vencidas 1: pedido 4 (kenji)" in text


def test_spending_counts_only_charged_calls() -> None:
    assert "Gasto: US$ 0,88 (kenji US$ 0,38, tiago US$ 0,50)." in _summary(DAY)


def test_limits_and_budget_ceilings() -> None:
    assert (
        "Travas: mao_por_hora (tiago, recusou), teto do pedido-004 (US$ 2,50 de US$ 2,00)."
        in _summary(DAY)
    )


def test_quiet_day_has_no_limits() -> None:
    text = _summary(DAY[:2])
    assert "Mãos: nenhuma." in text
    assert "Gasto: US$ 0,00." in text
    assert "Travas: nenhuma trava." in text


def test_same_facts_give_the_same_text() -> None:
    assert _summary(DAY) == _summary(list(DAY))
    # Pedidos, mãos e gasto vêm ordenados; as travas ficam na ordem em que aconteceram.
    forward, backward = _summary(DAY).splitlines(), _summary(list(reversed(DAY))).splitlines()
    assert forward[:-1] == backward[:-1]
    assert forward[-1] != backward[-1]


def test_day_without_facts(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "2026-12-07.jsonl"
    source.write_text("", encoding="utf-8")
    assert resumo.main([str(source)]) == 0
    assert capsys.readouterr().out == "Resumo do dia: nenhum fato no arquivo.\n"


def test_broken_line_and_unknown_type_are_skipped() -> None:
    noise = ["{quebrada", "[1, 2]", _fact("office.coffee.spilled.v1", 30, cup=1), "null"]
    assert _summary([*noise, *DAY]) == _summary(DAY)


def test_gzip_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    source = tmp_path / "2026-12-07.jsonl.gz"
    with gzip.open(source, "wt", encoding="utf-8") as sink:
        sink.write("\n".join(DAY) + "\n")
    assert resumo.main([str(source)]) == 0
    assert capsys.readouterr().out == _summary(DAY) + "\n"


def test_long_day_fits_in_1000_characters() -> None:
    many = [
        _fact(
            "office.ticket.created.v1", n % 60, ticket_id=f"pedido-{n}", number=n, assignee="livia"
        )
        for n in range(1, 400)
    ]
    limits = [
        _fact(
            "office.limit.reached.v1", 1, limit="abrir_por_dia", who=f"dev-{n}", outcome="recusou"
        )
        for n in range(100)
    ]
    text = _summary([*many, *limits, *DAY])
    assert len(text) <= resumo.LIMIT
    assert "Gasto: US$ 0,88" in text
    assert "Travas:" in text


def test_missing_file_and_usage(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert resumo.main([str(tmp_path / "falta.jsonl")]) == 1
    assert resumo.main([]) == 2
    assert "uso:" in capsys.readouterr().out
