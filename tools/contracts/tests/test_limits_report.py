"""O relatório das travas (`make travas`; o M29, ADR-0098) a partir de envelopes do arquivo."""

import gzip
import json
from pathlib import Path
from typing import Any

import pytest

from campsverso_tools.limits_report import collect, main, render, when


def ev(
    kind: str, at: str | None, /, *, time: str = "2026-12-07T13:00:00Z", **data: Any
) -> dict[str, Any]:
    envelope: dict[str, Any] = {"type": f"campsverso.{kind}", "time": time, "data": data}
    if at is not None:
        envelope["simtime"] = f"2026-12-{at}:00-03:00"
    return envelope


ENVELOPES: list[dict[str, Any]] = [
    ev("world.clock.phase_changed.v1", "07T09:00"),  # o resto do arquivo não entra
    ev("office.limit.reached.v1", "07T10:02", limit="mao_por_hora", who="livia", outcome="recusou"),
    ev("office.phone.sent.v1", "07T10:03", kind="hand", key="mao-001", today=1),
    ev("office.limit.reached.v1", "07T10:05", limit="fusivel_saida", who="linha", outcome="abriu"),
    ev("office.limit.reached.v1", "07T11:40", limit="mao_por_hora", who="kenji", outcome="recusou"),
    ev("ops.minds.switched.v1", "07T10:15", on=False, reason="o /parar pelo telefone"),
    ev("office.phone.received.v1", "07T10:16", kind="command", command="parar"),
    ev("office.limit.reached.v1", "07T10:40", limit="fusivel_saida", who="linha", outcome="fechou"),
    ev("ops.minds.switched.v1", "07T10:40", on=True, reason="o /religar pelo telefone"),
    ev("office.phone.received.v1", "07T11:00", kind="command", command="quieto", hours=1.5),
    ev("office.phone.sent.v1", "07T11:00", kind="reply", key="r-1", today=1),
    ev("office.phone.sent.v1", "07T11:01", kind="alarm", key="a-1", today=1),
    ev(
        "ops.budget.exceeded.v2",
        "07T17:00",
        scope="day",
        spent_usd=5.1,
        limit_usd=5.0,
        paused=False,
    ),
    # Sem o relógio do mundo: o dia e a hora de São Paulo (02:30 UTC é 23:30 da véspera).
    ev(
        "office.limit.reached.v1",
        None,
        time="2026-12-09T02:30:00Z",
        limit="linha_estranho",
        who="linha",
        outcome="ignorou",
    ),
    ev(
        "ops.budget.exceeded.v1",
        "09T09:00",
        scope="total",
        spent_usd=50.0,
        limit_usd=50.0,
        paused=True,
    ),
]


def test_o_dia_e_a_hora_sao_os_do_mundo_ou_os_de_sao_paulo() -> None:
    assert when({"simtime": "2026-12-07T10:02:00-03:00", "time": "x"}) == ("2026-12-07", "10:02")
    assert when({"time": "2026-12-09T02:30:00Z"}) == ("2026-12-08", "23:30")


def test_o_relatorio_por_dia_as_travas_os_freios_e_a_linha() -> None:
    days = collect(ENVELOPES)
    assert sorted(days) == ["2026-12-07", "2026-12-08", "2026-12-09"]
    report = render("office-campsverso-04", Path("data/archive/office-campsverso-04"), days)
    assert report == (
        "# As travas de office-campsverso-04\n"
        "\n"
        "Lido de `data/archive/office-campsverso-04`, sem chamar modelo nenhum.\n"
        "\n"
        "## Segunda, 07/12/2026\n"
        "\n"
        "| Trava | Vezes | Primeira | Última | Quem | O que aconteceu |\n"
        "|---|---:|---|---|---|---|\n"
        "| `mao_por_hora` | 2 | 10:02 | 11:40 | kenji, livia | recusou |\n"
        "| `fusivel_saida` | 1 | 10:05 | 10:40 | linha | abriu (1), fechou (1) |\n"
        "| `teto_do_dia` | 1 | 17:00 | 17:00 | guarda | seguiu |\n"
        "\n"
        "Os freios: 10:15 as mentes pararam; 10:40 as mentes voltaram; 11:00 /quieto por 1,5 h.\n"
        "\n"
        "A linha: 3 mensagens mandadas (1 mão, 1 resposta, 1 alarme) e 2 recebidas.\n"
        "\n"
        "## Terça, 08/12/2026\n"
        "\n"
        "| Trava | Vezes | Primeira | Última | Quem | O que aconteceu |\n"
        "|---|---:|---|---|---|---|\n"
        "| `linha_estranho` | 1 | 23:30 | 23:30 | linha | ignorou |\n"
        "\n"
        "## Quarta, 09/12/2026\n"
        "\n"
        "| Trava | Vezes | Primeira | Última | Quem | O que aconteceu |\n"
        "|---|---:|---|---|---|---|\n"
        "| `teto_total` | 1 | 09:00 | 09:00 | guarda | pausou |\n"
    )


def test_o_periodo_e_o_dia_sem_trava() -> None:
    days = collect(ENVELOPES, since="2026-12-07", until="2026-12-07")
    assert list(days) == ["2026-12-07"]
    quiet = collect([ev("office.phone.sent.v1", "10T08:00", kind="hand", key="m", today=1)])
    report = render("w", Path("w"), quiet)
    assert "Nenhuma trava disparou.\n\nA linha: 1 mensagem mandada (1 mão) e 0 recebidas." in report
    assert render("w", Path("w"), {}).endswith(
        "Nenhuma trava, nenhum freio e nenhuma mensagem da linha no período.\n"
    )


def test_a_linha_de_comando_le_o_arquivo_comprimido(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    folder = tmp_path / "office-campsverso-teste"
    folder.mkdir()
    lines = "\n".join(json.dumps(e) for e in ENVELOPES[:3]).encode()
    (folder / "2026-12-07.jsonl.gz").write_bytes(gzip.compress(lines))
    assert main([str(folder), "--de", "2026-12-07", "--ate", "2026-12-07"]) == 0
    assert "| `mao_por_hora` | 1 | 10:02 | 10:02 | livia | recusou |" in capsys.readouterr().out
    assert main([str(folder), "--de", "7/12"]) == 2
    assert main([str(tmp_path / "nao-existe")]) == 1


def test_o_teto_de_um_projeto_tem_o_nome_dele() -> None:
    """O aviso v3 da guarda (o M35)."""
    fact = ev("ops.budget.exceeded.v3", "07T17:00", scope="project", project_id="projeto-x")
    report = render("w", Path("a"), collect([fact]))
    assert "teto_do_projeto" in report
