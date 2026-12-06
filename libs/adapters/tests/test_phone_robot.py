"""Os robôs da central (o M29, ADR-0098): a régua do telefone (o robô `telefone`, o plano, §3) e o
resumo do dia (o robô `resumo`), os desta pasta, rodados como processos, com um ambiente sem
segredos, e os gêmeos em memória dos testes da central."""

import gzip
import json
import os
from datetime import date
from pathlib import Path

import pytest

from campsverso_adapters import (
    MemoryDaySummary,
    MemoryPhoneCheck,
    RobotDaySummary,
    RobotPhoneCheck,
)
from campsverso_ports import SummaryError

ROOT = Path(__file__).resolve().parents[3]
QUESTION = "Lívia pergunta no pedido 4:\nUm arquivo por dia, ou um arquivo só?"


async def test_o_robo_de_verdade_deixa_sair_e_recusa_com_o_motivo(tmp_path: Path) -> None:
    words = tmp_path / "palavras.txt"
    words.write_text("abacaxi\n", encoding="utf-8")
    check = RobotPhoneCheck(ROOT, words=words)
    assert await check.check("livia", 4, QUESTION, ["Um por dia", "Um só"]) is None
    refused = await check.check("livia", 4, "Pode usar abacaxi?", [])
    assert refused == "recusado: palavra da lista proibida na mensagem"
    assert await check.check("livia", 4, "x" * 1001, []) == (
        "recusado: o texto deve ter de 1 a 1.000 caracteres"
    )
    five = await check.check("livia", 4, QUESTION, ["a", "b", "c", "d", "e"])
    assert five == "recusado: opcoes deve ser uma lista com até quatro itens"


async def test_o_robo_nao_ve_os_segredos_do_ambiente(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # O robô lê o ambiente que recebe; a central lhe dá só o PATH, uma casa vazia e a língua.
    probe = tmp_path / "tools" / "robos"
    probe.mkdir(parents=True)
    (tmp_path / "tools" / "__init__.py").write_text("", encoding="utf-8")
    (probe / "__init__.py").write_text("", encoding="utf-8")
    (probe / "telefone.py").write_text(
        "import os, sys\nprint('recusado: ' + ','.join(sorted(os.environ)))\nsys.exit(1)\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:nao-pode-vazar")
    assert "TELEGRAM_BOT_TOKEN" in os.environ
    seen = await RobotPhoneCheck(tmp_path).check("livia", 4, QUESTION, [])
    assert seen is not None
    assert "TELEGRAM_BOT_TOKEN" not in seen
    assert set(seen.removeprefix("recusado: ").split(",")) <= {
        "PATH",
        "HOME",
        "LANG",
        "LC_CTYPE",
        "__CF_USER_TEXT_ENCODING",
        "PWD",
    }


async def test_o_robo_que_trava_vira_recusa(tmp_path: Path) -> None:
    probe = tmp_path / "tools" / "robos"
    probe.mkdir(parents=True)
    (tmp_path / "tools" / "__init__.py").write_text("", encoding="utf-8")
    (probe / "__init__.py").write_text("", encoding="utf-8")
    (probe / "telefone.py").write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    refused = await RobotPhoneCheck(tmp_path, timeout=0.5).check("livia", 4, QUESTION, [])
    assert refused == "o robô telefone não respondeu"


async def test_a_regua_em_memoria() -> None:
    check = MemoryPhoneCheck(refuse=("Abacaxi",))
    assert await check.check("livia", 4, QUESTION, ["Um por dia"]) is None
    assert await check.check("livia", 4, "", []) is not None
    assert await check.check("livia", 4, "um abacaxi", []) is not None
    assert [c[:2] for c in check.checked] == [("livia", 4)] * 3


# ------------------------------------------------------------------ o resumo do dia


def _created(number: int) -> str:
    data = {"ticket_id": f"pedido-{number:03d}", "number": number, "title": "O robô resumo"}
    data |= {"description": "Resumir o dia.", "acceptance": "Os testes.", "size": "M"}
    envelope = {
        "specversion": "1.0",
        "id": f"01a12d2b-6c90-7a01-8b16-{number:012d}",
        "type": "campsverso.office.ticket.created.v1",
        "simtime": "2026-12-07T10:00:00-03:00",
        "data": data | {"author": "gerente"},
    }
    return json.dumps(envelope) + "\n"


async def test_o_resumo_de_verdade_le_o_dia_o_gz_e_o_dia_sem_arquivo(tmp_path: Path) -> None:
    (tmp_path / "2026-12-07.jsonl").write_text(_created(4) + "{quebrada\n", encoding="utf-8")
    (tmp_path / "2026-12-04.jsonl.gz").write_bytes(gzip.compress(_created(2).encode()))
    summary = RobotDaySummary(ROOT, tmp_path)
    monday = await summary.summary(date(2026, 12, 7))
    assert monday.startswith("Resumo do dia:")
    assert "#4" in monday
    assert "#2" in await summary.summary(date(2026, 12, 4))  # o dia já compactado
    empty = await summary.summary(date(2026, 12, 8))  # sem arquivo: o dia sem fatos
    assert empty.startswith("Resumo do dia:")
    assert "#" not in empty
    assert len(monday) <= 1000


async def test_o_resumo_que_falha_ou_trava_vira_o_motivo(tmp_path: Path) -> None:
    probe = tmp_path / "tools" / "robos"
    probe.mkdir(parents=True)
    (tmp_path / "tools" / "__init__.py").write_text("", encoding="utf-8")
    (probe / "__init__.py").write_text("", encoding="utf-8")
    (probe / "resumo.py").write_text(
        "import os, sys\nprint('erro ao ler: ' + ','.join(sorted(os.environ)))\nsys.exit(1)\n",
        encoding="utf-8",
    )
    os.environ["TELEGRAM_BOT_TOKEN_PROVA"] = "123:nao-pode-vazar"
    try:
        with pytest.raises(SummaryError) as failed:
            await RobotDaySummary(tmp_path, tmp_path).summary(date(2026, 12, 7))
    finally:
        del os.environ["TELEGRAM_BOT_TOKEN_PROVA"]
    assert str(failed.value).startswith("erro ao ler: ")
    assert "TELEGRAM" not in str(failed.value)  # o robô não vê os segredos
    (probe / "resumo.py").write_text("import time\ntime.sleep(30)\n", encoding="utf-8")
    with pytest.raises(SummaryError, match="não respondeu"):
        await RobotDaySummary(tmp_path, tmp_path, timeout=0.5).summary(date(2026, 12, 7))


async def test_o_resumo_em_memoria() -> None:
    summary = MemoryDaySummary({date(2026, 12, 7): "Resumo do dia:\nNada."})
    assert await summary.summary(date(2026, 12, 7)) == "Resumo do dia:\nNada."
    with pytest.raises(SummaryError):
        await MemoryDaySummary(fail="quebrou").summary(date(2026, 12, 7))
    assert summary.asked == [date(2026, 12, 7)]
