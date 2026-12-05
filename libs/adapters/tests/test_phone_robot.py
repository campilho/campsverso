"""A régua do telefone (o M29, ADR-0098; o plano, §3): o robô `telefone` desta pasta, rodado como
um processo, com um ambiente sem segredos, e a régua em memória dos testes da central."""

import os
from pathlib import Path

import pytest

from campsverso_adapters import MemoryPhoneCheck, RobotPhoneCheck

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
