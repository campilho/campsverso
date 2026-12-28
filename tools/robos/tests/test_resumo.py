import gzip
import json
import re
from pathlib import Path

import pytest

from tools.robos import resumo


def _envelope(event_type: str, data: dict[str, object], seq: int = 1) -> dict[str, object]:
    return {
        "specversion": "1.0",
        "id": f"01a12d2b-6c90-7a01-8b16-{seq:012d}",
        "source": "/kernel/office-campsverso-04",
        "type": event_type,
        "time": "2026-12-07T13:00:00Z",
        "datacontenttype": "application/json",
        "worldid": "office-campsverso-04",
        "cartridge": "office_campsverso",
        "tick": 15000 + seq,
        "simtime": "2026-12-07T10:00:00-03:00",
        "seq": seq,
        "provenance": "simulated",
        "visibility": "world",
        "data": data,
    }


def _sample_day() -> list[dict[str, object]]:
    return [
        # Pedidos: todos os 7 estados + devolução v1 e v2
        _envelope(
            "campsverso.office.ticket.created.v1",
            {
                "ticket_id": "pedido-001",
                "number": 1,
                "title": "Primeiro",
                "description": "Fazer algo",
                "acceptance": "Passar",
                "size": "P",
                "author": "gerente",
            },
            1,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-001", "number": 1, "by": "livia"},
            2,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-001", "number": 1, "by": "livia", "worked_seconds": 300},
            3,
        ),
        _envelope(
            "campsverso.office.ticket.pr_opened.v1",
            {
                "ticket_id": "pedido-001",
                "number": 1,
                "pull_request": 10,
                "url": "https://github.com/campilho/campsverso/pull/10",
                "branch": "dev/pedido-1",
                "head": "a" * 40,
            },
            4,
        ),
        _envelope(
            "campsverso.office.ticket.pr_merged.v1",
            {"ticket_id": "pedido-001", "number": 1, "pull_request": 10},
            5,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "kenji"},
            6,
        ),
        _envelope(
            "campsverso.office.ticket.returned.v2",
            {"ticket_id": "pedido-002", "number": 2, "by": "gerente", "comment": "Falta teste"},
            7,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-003", "number": 3, "by": "tiago"},
            8,
        ),
        _envelope(
            "campsverso.office.ticket.archived.v1",
            {"ticket_id": "pedido-003", "number": 3, "by": "gerente"},
            9,
        ),
        # Mãos: levantadas, respondidas na sala (mente do gerente e Camps), telefone e vencida
        _envelope(
            "campsverso.office.hand.raised.v1",
            {
                "hand_id": "mao-001",
                "number": 1,
                "avatar_id": "livia",
                "ticket_id": "pedido-001",
                "ticket_number": 1,
                "question": "Qual pasta?",
            },
            10,
        ),
        _envelope(
            "campsverso.office.hand.raised.v1",
            {
                "hand_id": "mao-002",
                "number": 2,
                "avatar_id": "kenji",
                "ticket_id": "pedido-002",
                "ticket_number": 2,
                "question": "Qual formato?",
            },
            11,
        ),
        _envelope(
            "campsverso.office.hand.raised.v1",
            {
                "hand_id": "mao-003",
                "number": 3,
                "avatar_id": "tiago",
                "ticket_id": "pedido-003",
                "ticket_number": 3,
                "question": "Pode apagar?",
            },
            12,
        ),
        _envelope(
            "campsverso.office.hand.raised.v1",
            {
                "hand_id": "mao-004",
                "number": 4,
                "avatar_id": "livia",
                "ticket_id": "pedido-001",
                "ticket_number": 1,
                "question": "Muda a cor?",
            },
            13,
        ),
        _envelope(
            "campsverso.office.hand.answered.v1",
            {
                "hand_id": "mao-001",
                "number": 1,
                "avatar_id": "livia",
                "ticket_id": "pedido-001",
                "ticket_number": 1,
                "by": "gerente",
                "channel": "screen",
                "answer": "Em tools/robos.",
                "controller": {"type": "llm", "id": "llm/gerente"},
            },
            14,
        ),
        _envelope(
            "campsverso.office.hand.answered.v1",
            {
                "hand_id": "mao-002",
                "number": 2,
                "avatar_id": "kenji",
                "ticket_id": "pedido-002",
                "ticket_number": 2,
                "by": "gerente",
                "channel": "screen",
                "answer": "JSON.",
                "controller": {"type": "human", "id": "human/camps"},
            },
            15,
        ),
        _envelope(
            "campsverso.office.hand.answered.v1",
            {
                "hand_id": "mao-003",
                "number": 3,
                "avatar_id": "tiago",
                "ticket_id": "pedido-003",
                "ticket_number": 3,
                "by": "gerente",
                "channel": "phone",
                "answer": "Não.",
            },
            16,
        ),
        _envelope(
            "campsverso.office.hand.expired.v1",
            {
                "hand_id": "mao-004",
                "number": 4,
                "avatar_id": "livia",
                "ticket_id": "pedido-001",
                "ticket_number": 1,
                "outcome": "fallback",
            },
            17,
        ),
        # Gasto: só chamadas com charged=True entram
        _envelope(
            "campsverso.llm.call.completed.v1",
            {"avatar_id": "livia", "cost_usd": 1.25, "charged": True},
            18,
        ),
        _envelope(
            "campsverso.llm.call.completed.v1",
            {"avatar_id": "kenji", "cost_usd": 0.5, "charged": True},
            19,
        ),
        _envelope(
            "campsverso.llm.call.completed.v1",
            {"avatar_id": "livia", "cost_usd": 9.99, "charged": False},
            20,
        ),
        # Travas e tetos de gasto
        _envelope(
            "campsverso.office.limit.reached.v1",
            {"limit": "mao_por_hora", "who": "kenji", "outcome": "recusou"},
            21,
        ),
        _envelope(
            "campsverso.ops.budget.exceeded.v2",
            {"scope": "day", "day": 12, "spent_usd": 5.0, "limit_usd": 5.0, "paused": False},
            22,
        ),
        # Tipo desconhecido: não derruba o robô
        _envelope("campsverso.office.desconhecido.v9", {"qualquer": "coisa"}, 23),
    ]


def test_full_day_summary(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    day_file = tmp_path / "2026-12-07.jsonl"
    day_file.write_text(
        "\n".join(json.dumps(event) for event in _sample_day()) + "\n",
        encoding="utf-8",
    )

    assert resumo.main([str(day_file)]) == 0
    out = capsys.readouterr().out

    assert len(out) <= resumo.MAX_CHARS
    # Pedidos: uma linha só por pedido, com quem fez e o caminho do dia
    lines = out.splitlines()
    assert lines[0] == "Resumo do dia:"
    assert lines[1] == "Pedidos:"
    assert "#1 livia: criado, pego, entregue, com PR aberto, mesclado" in lines
    assert "#2 kenji: pego, devolvido 1x" in lines
    assert "#3 tiago: pego, arquivado" in lines
    assert out.count("#1 livia") == 1
    assert out.count("#2 kenji") == 1
    assert out.count("#3 tiago") == 1
    # Mãos
    assert "4 levantadas" in out
    assert "1 (mente do gerente)" in out
    assert "1 (Camps)" in out
    assert "pelo telefone: 1" in out
    assert "vencidas: 1" in out
    # Gasto (ignora charged=False)
    assert "US$ 1,75" in out
    assert "livia US$ 1,25" in out
    assert "kenji US$ 0,50" in out
    assert "9,99" not in out
    # Travas e tetos
    assert "mao_por_hora (kenji)" in out
    assert "teto do dia" in out
    assert "nenhuma trava" not in out

    # Determinismo: a segunda execução dá o mesmo texto
    assert resumo.main([str(day_file)]) == 0
    assert capsys.readouterr().out == out


def test_empty_day(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    day_file = tmp_path / "vazio.jsonl"
    day_file.write_text("", encoding="utf-8")

    assert resumo.main([str(day_file)]) == 0
    out = capsys.readouterr().out

    assert "Pedidos: nenhum movimento." in out
    assert "Mãos: nenhuma." in out
    assert "Gasto: US$ 0,00." in out
    assert "nenhuma trava" in out
    assert len(out) <= resumo.MAX_CHARS


def test_broken_line_and_unknown_type_do_not_crash(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    day_file = tmp_path / "quebrado.jsonl"
    valid = _envelope(
        "campsverso.llm.call.completed.v1",
        {"avatar_id": "tiago", "cost_usd": 0.42, "charged": True},
        1,
    )
    unknown = _envelope("campsverso.outro.qualquer.v1", {"x": 1}, 2)
    lines = [
        "{isso não é json",
        "[]",
        "123",
        json.dumps({"type": "campsverso.office.ticket.taken.v1", "data": "errado"}),
        json.dumps(unknown),
        json.dumps(valid),
    ]
    day_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

    assert resumo.main([str(day_file)]) == 0
    out = capsys.readouterr().out

    assert "US$ 0,42" in out
    assert "tiago US$ 0,42" in out
    assert "nenhuma trava" in out


def test_gzip_input_matches_plain_jsonl(tmp_path: Path) -> None:
    content = "\n".join(json.dumps(event) for event in _sample_day()) + "\n"
    plain = tmp_path / "dia.jsonl"
    gz = tmp_path / "dia.jsonl.gz"
    plain.write_text(content, encoding="utf-8")
    gz.write_bytes(gzip.compress(content.encode("utf-8")))

    assert resumo.summarize_file(gz) == resumo.summarize_file(plain)


def test_respects_1000_char_limit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    events: list[dict[str, object]] = []
    seq = 1
    for number in range(1, 80):
        dev = f"dev-{number:02d}"
        events.append(
            _envelope(
                "campsverso.office.ticket.taken.v1",
                {"ticket_id": f"pedido-{number:03d}", "number": number, "by": dev},
                seq,
            )
        )
        seq += 1
        events.append(
            _envelope(
                "campsverso.office.ticket.delivered.v1",
                {
                    "ticket_id": f"pedido-{number:03d}",
                    "number": number,
                    "by": dev,
                    "worked_seconds": 60,
                },
                seq,
            )
        )
        seq += 1
        if number <= 10:
            # Os dez primeiros terminaram; os demais ainda não.
            events.append(
                _envelope(
                    "campsverso.office.ticket.pr_merged.v1",
                    {"ticket_id": f"pedido-{number:03d}", "number": number, "pull_request": number},
                    seq,
                )
            )
            seq += 1
        events.append(
            _envelope(
                "campsverso.llm.call.completed.v1",
                {"avatar_id": dev, "cost_usd": 0.1, "charged": True},
                seq,
            )
        )
        seq += 1
        events.append(
            _envelope(
                "campsverso.office.limit.reached.v1",
                {"limit": f"trava_muito_longa_{number:02d}", "who": dev, "outcome": "recusou"},
                seq,
            )
        )
        seq += 1

    day_file = tmp_path / "cheio.jsonl"
    day_file.write_text(
        "\n".join(json.dumps(event) for event in events) + "\n",
        encoding="utf-8",
    )

    assert resumo.main([str(day_file)]) == 0
    out = capsys.readouterr().out

    assert len(out) <= 1000
    assert "Pedidos:" in out
    assert "Mãos:" in out
    assert "Gasto:" in out
    assert "Travas:" in out

    # Mostra primeiro os que não terminaram e diz quantos ficaram de fora.
    shown = set(re.findall(r"#(\d+) dev-", out))
    assert 0 < len(shown) < 79
    assert "11" in shown
    assert "1" not in shown
    missing = 79 - len(shown)
    if missing == 1:
        assert "1 pedido ficou de fora." in out
    else:
        assert f"{missing} pedidos ficaram de fora." in out


def test_ticket_returned_and_delivered_again(tmp_path: Path) -> None:
    events = [
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-019", "number": 19, "by": "tiago"},
            1,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-019", "number": 19, "by": "tiago", "worked_seconds": 60},
            2,
        ),
        _envelope(
            "campsverso.office.ticket.returned.v2",
            {"ticket_id": "pedido-019", "number": 19, "by": "gerente", "comment": "Falta teste"},
            3,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-019", "number": 19, "by": "tiago"},
            4,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-019", "number": 19, "by": "tiago", "worked_seconds": 90},
            5,
        ),
        _envelope(
            "campsverso.office.ticket.pr_opened.v1",
            {
                "ticket_id": "pedido-019",
                "number": 19,
                "pull_request": 34,
                "url": "https://github.com/campilho/campsverso/pull/34",
                "branch": "dev/pedido-19",
                "head": "b" * 40,
            },
            6,
        ),
        _envelope(
            "campsverso.office.ticket.pr_merged.v1",
            {"ticket_id": "pedido-019", "number": 19, "pull_request": 34},
            7,
        ),
    ]
    day_file = tmp_path / "dia.jsonl"
    day_file.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

    out = resumo.summarize_file(day_file)

    assert (
        "#19 tiago: pego 2x, entregue 2x, devolvido 1x, com PR aberto, mesclado" in out.splitlines()
    )
    assert out.count("#19") == 1


def test_ticket_passed_through_two_devs(tmp_path: Path) -> None:
    events = [
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "tiago"},
            1,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "tiago", "worked_seconds": 60},
            2,
        ),
        _envelope(
            "campsverso.office.ticket.returned.v2",
            {"ticket_id": "pedido-002", "number": 2, "by": "gerente", "comment": "Outro dev"},
            3,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "kenji"},
            4,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "kenji", "worked_seconds": 90},
            5,
        ),
        _envelope(
            "campsverso.office.ticket.pr_opened.v1",
            {
                "ticket_id": "pedido-002",
                "number": 2,
                "pull_request": 35,
                "url": "https://github.com/campilho/campsverso/pull/35",
                "branch": "dev/pedido-2",
                "head": "c" * 40,
            },
            6,
        ),
        _envelope(
            "campsverso.office.ticket.pr_merged.v1",
            {"ticket_id": "pedido-002", "number": 2, "pull_request": 35},
            7,
        ),
    ]
    day_file = tmp_path / "dia.jsonl"
    day_file.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

    out = resumo.summarize_file(day_file)

    assert (
        "#2 tiago, kenji: pego 2x, entregue 2x, devolvido 1x, com PR aberto, mesclado"
        in out.splitlines()
    )
    assert out.count("#2") == 1


def test_the_project_cap_has_its_name(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    hit = {"scope": "project", "project_id": "projeto-x", "spent_usd": 2.1, "limit_usd": 2.0}
    event = _envelope("campsverso.ops.budget.exceeded.v3", {**hit, "paused": False}, 1)
    day_file = tmp_path / "teto.jsonl"
    day_file.write_text(json.dumps(event) + "\n", encoding="utf-8")
    assert resumo.main([str(day_file)]) == 0
    assert "teto do projeto projeto-x" in capsys.readouterr().out


def test_each_ticket_on_its_own_line(tmp_path: Path) -> None:
    events = [
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-001", "number": 1, "by": "livia"},
            1,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "kenji"},
            2,
        ),
    ]
    day_file = tmp_path / "dia.jsonl"
    day_file.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

    lines = resumo.summarize_file(day_file).splitlines()

    assert "Pedidos:" in lines
    assert "#1 livia: pego" in lines
    assert "#2 kenji: pego" in lines
    assert not any(";" in line for line in lines if line.startswith("#"))


def test_last_step_is_the_last_that_happened(tmp_path: Path) -> None:
    events = [
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-001", "number": 1, "by": "tiago"},
            1,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-001", "number": 1, "by": "tiago", "worked_seconds": 60},
            2,
        ),
        _envelope(
            "campsverso.office.ticket.returned.v2",
            {"ticket_id": "pedido-001", "number": 1, "by": "gerente", "comment": "Falta"},
            3,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "tiago"},
            4,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "tiago", "worked_seconds": 60},
            5,
        ),
        _envelope(
            "campsverso.office.ticket.returned.v2",
            {"ticket_id": "pedido-002", "number": 2, "by": "gerente", "comment": "Outro"},
            6,
        ),
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "tiago"},
            7,
        ),
        _envelope(
            "campsverso.office.ticket.delivered.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "tiago", "worked_seconds": 90},
            8,
        ),
    ]
    day_file = tmp_path / "dia.jsonl"
    day_file.write_text("\n".join(json.dumps(e) for e in events) + "\n", encoding="utf-8")

    lines = resumo.summarize_file(day_file).splitlines()

    assert "#1 tiago: pego, entregue, devolvido 1x" in lines
    assert "#2 tiago: pego 2x, devolvido 1x, entregue 2x" in lines
    assert next(line for line in lines if line.startswith("#1")).endswith("devolvido 1x")
    assert next(line for line in lines if line.startswith("#2")).endswith("entregue 2x")


def test_long_ticket_does_not_block_shorter_ones() -> None:
    events: list[dict[str, object]] = []
    seq = 1
    for i in range(12):
        events.append(
            _envelope(
                "campsverso.office.ticket.taken.v1",
                {"ticket_id": "pedido-001", "number": 1, "by": f"dev-{i:02d}"},
                seq,
            )
        )
        seq += 1
    events.append(
        _envelope(
            "campsverso.office.ticket.taken.v1",
            {"ticket_id": "pedido-002", "number": 2, "by": "tiago"},
            seq,
        )
    )

    text = resumo.render(resumo.collect(events), max_chars=200)

    assert len(text) <= 200
    lines = text.splitlines()
    assert "#1 dev-00" not in "\n".join(lines)
    assert "#2 tiago: pego" in lines
    assert "1 pedido ficou de fora." in lines
