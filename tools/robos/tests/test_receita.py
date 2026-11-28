from pathlib import Path
from shutil import copyfile

import pytest
import yaml

from tools.robos import receita

ROOT = Path(__file__).resolve().parents[3]


def test_project_recipe_passes(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(ROOT)
    assert receita.main() == 0


@pytest.fixture
def clone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for path in (
        receita.RECIPE,
        Path("Makefile"),
        Path("uv.lock"),
        Path("package.json"),
        Path(".python-version"),
        Path("libs/adapters/pyproject.toml"),
    ):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / path, tmp_path / path)
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_project_pin_changed(clone: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (clone / ".python-version").write_text("9.99\n")
    assert receita.main() == 1
    assert "python: a versão esperada é 9.99" in capsys.readouterr().out


def test_copy_project_file(clone: Path) -> None:
    file = clone / receita.RECIPE
    recipe = yaml.safe_load(file.read_text())
    recipe["copiar"] = [".python-version"]
    file.write_text(yaml.safe_dump(recipe))
    assert receita.main() == 0


@pytest.mark.parametrize("path", [".env", ".ENV", "privado/chave", "~/.ssh/id_ed25519", "data/"])
@pytest.mark.parametrize("section", ["instalar", "copiar"])
def test_secret_rejected(
    clone: Path, section: str, path: str, capsys: pytest.CaptureFixture[str]
) -> None:
    file = clone / receita.RECIPE
    recipe = yaml.safe_load(file.read_text())
    if section == "instalar":
        recipe[section][path] = "1"
    else:
        recipe[section].append(path)
    file.write_text(yaml.safe_dump(recipe))
    assert receita.main() == 1
    reason = capsys.readouterr().out
    assert section in reason
    if section == "copiar":
        assert "caminho proibido" in reason
