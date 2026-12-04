import json
from pathlib import Path

import pytest

from tools.robos import telefone


def _args(root: Path, **fields: object) -> list[str]:
    source = root / "mensagem.json"
    message = {"dev": "kenji", "pedido": "pedido-001", "texto": "Qual horário?", **fields}
    source.write_text(json.dumps(message), encoding="utf-8")
    return [str(source), "--caixa", str(root / "caixa")]


@pytest.mark.parametrize(
    "fields",
    [
        {"texto": "a" * 1001},
        {"opcoes": ["a", "b", "c", "d", "e"]},
        {"opcoes": ["a" * 65]},
        {"opcoes": "manhã"},
        {"texto": "ghp_" + "x" * 16},
        {"dev": "sk-proj-" + "z" * 16},
    ],
)
def test_invalid_message_stays_out(tmp_path: Path, fields: dict[str, object]) -> None:
    assert telefone.main(_args(tmp_path, **fields)) == 1
    assert not (tmp_path / "caixa").exists()


def test_forbidden_word_is_not_disclosed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    clone = tmp_path / "clone"
    clone.mkdir()
    words = tmp_path / "palavras"
    words.write_text("outra\n  Açafrão\n\n", encoding="utf-8")
    args = _args(clone, opcoes=["Usar AÇAFRÃO"])
    assert telefone.main([*args, "--palavras", str(words)]) == 1
    output = capsys.readouterr()
    assert "palavra da lista" in output.out
    assert "açafrão" not in (output.out + output.err).casefold()
    assert not (clone / "caixa").exists()


def test_each_message_has_its_own_file(tmp_path: Path) -> None:
    box = tmp_path / "caixa"
    assert telefone.main(_args(tmp_path)) == 0
    (first,) = box.iterdir()
    original = json.loads(first.read_text(encoding="utf-8"))
    assert original == {
        "dev": "kenji",
        "pedido": "pedido-001",
        "texto": "Qual horário?",
        "opcoes": [],
        "mao": False,
    }

    options = ["ã" * 64, "Meio-dia", "Tarde", "Noite"]
    assert telefone.main(_args(tmp_path, texto="é" * 1000, opcoes=options)) == 0
    (second,) = set(box.iterdir()) - {first}
    assert json.loads(second.read_text(encoding="utf-8")) == {
        **original,
        "texto": "é" * 1000,
        "opcoes": options,
        "mao": True,
    }
    assert json.loads(first.read_text(encoding="utf-8")) == original
