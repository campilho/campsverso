from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from campsverso_adapters import workshop_review
from tools.robos import telefone


def _write_json(path: Path, payload: dict[str, object]) -> Path:
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def test_reuses_workshop_review_secret_pattern() -> None:
    assert telefone._SECRET_PATTERN is workshop_review._SECRET


def test_rejects_long_text(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    outbox = tmp_path / "caixa"
    msg = _write_json(
        tmp_path / "msg.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": "a" * (telefone.MAX_TEXT_LENGTH + 1),
        },
    )
    code = telefone.main([str(msg), "--caixa", str(outbox)])
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert 1 <= len(out) <= 5
    assert any("texto muito longo" in line for line in out)
    assert not outbox.exists()


def test_rejects_fifth_option(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    outbox = tmp_path / "caixa"
    msg = _write_json(
        tmp_path / "msg.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": "Qual caminho prefere?",
            "opcoes": ["A", "B", "C", "D", "E"],
        },
    )
    code = telefone.main([str(msg), "--caixa", str(outbox)])
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert 1 <= len(out) <= 5
    assert any("opções demais" in line for line in out)
    assert not outbox.exists()


def test_rejects_long_option(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    outbox = tmp_path / "caixa"
    msg = _write_json(
        tmp_path / "msg.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": "Escolha uma opção",
            "opcoes": ["curta", "x" * (telefone.MAX_OPTION_LENGTH + 1)],
        },
    )
    code = telefone.main([str(msg), "--caixa", str(outbox)])
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert 1 <= len(out) <= 5
    assert any("opção 2 muito longa" in line for line in out)
    assert not outbox.exists()


def test_rejects_secret(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    outbox = tmp_path / "caixa"
    # Montado em pedaços para o próprio teste não trazer uma chave inteira no diff.
    fake_key = "sk-" + "ant-" + "a1B2" * 6
    msg = _write_json(
        tmp_path / "msg.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": f"Chave encontrada: {fake_key}",
        },
    )
    code = telefone.main([str(msg), "--caixa", str(outbox)])
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert 1 <= len(out) <= 5
    assert any("segredo" in line for line in out)
    assert not outbox.exists()

    private_key = "-----BEGIN " + "RSA PRIVATE KEY-----"
    msg_opt = _write_json(
        tmp_path / "msg_opt.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": "Veja as opções",
            "opcoes": [private_key],
        },
    )
    code_opt = telefone.main([str(msg_opt), "--caixa", str(outbox)])
    out_opt = capsys.readouterr().out.splitlines()
    assert code_opt == 1
    assert any("segredo" in line for line in out_opt)
    assert not outbox.exists()


def test_rejects_forbidden_word_without_revealing_it(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    outbox = tmp_path / "caixa"
    outside = tmp_path / "fora"
    outside.mkdir()
    secret_word = "PalavronaConfidencial"
    words_file = outside / "palavras.txt"
    words_file.write_text(f"\n{secret_word}\n", encoding="utf-8")

    msg = _write_json(
        tmp_path / "msg.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": f"Posso publicar {secret_word.lower()} agora?",
        },
    )
    code = telefone.main([str(msg), "--caixa", str(outbox), "--palavras", str(words_file)])
    captured = capsys.readouterr()
    combined = captured.out + captured.err
    assert code == 1
    assert 1 <= len(captured.out.splitlines()) <= 5
    assert "lista proibida" in combined
    assert secret_word.lower() not in combined.lower()
    assert not outbox.exists()


def test_good_message_goes_to_outbox_with_mao_and_no_overwrite(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    outbox = tmp_path / "caixa"
    with_options = _write_json(
        tmp_path / "msg1.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": "Posso seguir com o plano A ou o plano B?",
            "opcoes": ["Plano A", "Plano B"],
        },
    )
    code1 = telefone.main([str(with_options), "--caixa", str(outbox)])
    out1 = capsys.readouterr().out.splitlines()
    assert code1 == 0
    assert 1 <= len(out1) <= 5

    without_options = _write_json(
        tmp_path / "msg2.json",
        {
            "dev": "livia",
            "pedido": "pedido-002",
            "texto": "Terminei o pedido 2.",
        },
    )
    code2 = telefone.main([str(without_options), "--caixa", str(outbox)])
    out2 = capsys.readouterr().out.splitlines()
    assert code2 == 0
    assert 1 <= len(out2) <= 5

    files = sorted(outbox.glob("*.json"))
    assert len(files) == 2
    first = json.loads(files[0].read_text(encoding="utf-8"))
    second = json.loads(files[1].read_text(encoding="utf-8"))
    assert first == {
        "dev": "livia",
        "pedido": "pedido-002",
        "texto": "Posso seguir com o plano A ou o plano B?",
        "opcoes": ["Plano A", "Plano B"],
        "mao": True,
    }
    assert second == {
        "dev": "livia",
        "pedido": "pedido-002",
        "texto": "Terminei o pedido 2.",
        "opcoes": [],
        "mao": False,
    }


def test_module_cli_runs(tmp_path: Path) -> None:
    outbox = tmp_path / "caixa"
    msg = _write_json(
        tmp_path / "msg.json",
        {
            "dev": "livia",
            "pedido": 2,
            "texto": "Tudo pronto.",
            "opcoes": ["Sim", "Não"],
        },
    )
    proc = subprocess.run(
        [sys.executable, "-m", "tools.robos.telefone", str(msg), "--caixa", str(outbox)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert 1 <= len(proc.stdout.splitlines()) <= 5
    saved = list(outbox.glob("*.json"))
    assert len(saved) == 1
    assert json.loads(saved[0].read_text(encoding="utf-8"))["mao"] is True
