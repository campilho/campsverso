from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
import yaml

from tools.robos import receita

REPO_ROOT = Path(__file__).resolve().parents[3]


def _recipe() -> dict[str, object]:
    data = yaml.safe_load(receita.DEFAULT_RECIPE.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return cast(dict[str, object], data)


def _installs(recipe: dict[str, object]) -> list[dict[str, object]]:
    return cast(list[dict[str, object]], recipe["instalar"])


def test_the_new_recipe_passes(capsys: pytest.CaptureFixture[str]) -> None:
    assert receita.check(_recipe(), REPO_ROOT) == []
    assert receita.main([]) == 0
    assert capsys.readouterr().out.strip() == "receita certa"


def test_fails_when_a_version_diverges_from_the_project(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    recipe = _recipe()
    for entry in _installs(recipe):
        if entry["nome"] == "nats-server":
            entry["versao"] = "2.14.7"
    path = tmp_path / "receita.yaml"
    path.write_text(yaml.safe_dump(recipe, allow_unicode=True), encoding="utf-8")

    assert receita.main([str(path)]) == 1
    assert "nats-server: versão 2.14.7 diverge da fixada (2.14.8)" in capsys.readouterr().out


@pytest.mark.parametrize("secret", [".env", "privado/notas.md", "~/.ssh/id_ed25519"])
def test_fails_when_a_secret_path_is_copied(secret: str) -> None:
    recipe = _recipe()
    recipe["copiar"] = ["o clone do repositório", secret]
    assert receita.check(recipe, REPO_ROOT) == [f"caminho com segredo em copiar: {secret}"]


def test_fails_when_a_secret_path_is_installed() -> None:
    recipe = _recipe()
    _installs(recipe).append({"nome": "codex", "versao": "0.171.0", "de_onde": "~/.ssh"})
    assert "caminho com segredo em instalar: ~/.ssh" in receita.check(recipe, REPO_ROOT)


def test_fails_when_something_required_is_not_left_out() -> None:
    recipe = _recipe()
    recipe["fora"] = [{"item": ".env", "motivo": "as chaves"}]
    problems = receita.check(recipe, REPO_ROOT)
    assert "falta deixar de fora: ~/.ssh" in problems
    assert "falta deixar de fora: privado/" in problems


def test_unpinned_tool_must_say_where_the_version_comes_from() -> None:
    recipe = _recipe()
    for entry in _installs(recipe):
        if entry["nome"] == "uv":
            entry["de_onde"] = ""
    assert receita.check(recipe, REPO_ROOT) == [
        "uv: o projeto não fixa a versão; diga de onde ela vem"
    ]


def test_reads_the_pins_from_the_repository() -> None:
    pins = {name: read(REPO_ROOT) for name, read in receita.PINS.items()}
    assert pins["uv"] is None
    assert all(pins[name] for name in pins if name != "uv")
