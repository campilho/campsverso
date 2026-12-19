"""Confere a receita do computador do dev contra as fontes do clone atual."""

import json
import re
import sys
import tomllib
from importlib.metadata import PackageNotFoundError, distribution
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field

RECIPE = Path("tools/computador/receita.yaml")
EXCLUSIONS = {".env", "privado/", "data/", "~/.ssh", "login do usuário"}


class Recipe(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True)

    install: dict[str, str] = Field(alias="instalar")
    copy_files: list[str] = Field(alias="copiar")
    exclude: list[str] = Field(alias="excluir")


def _pins(root: Path) -> dict[str, str]:
    package = json.loads((root / "package.json").read_text())
    manager, version = package["packageManager"].split("@")
    runtime = package["devEngines"]["runtime"]
    if manager != "pnpm" or runtime["name"] != "node":
        raise ValueError("esperava pnpm e node no package.json")

    with (root / "uv.lock").open("rb") as stream:
        locked = tomllib.load(stream)["package"]
    (sdk,) = [p["version"] for p in locked if p["name"] == "claude-agent-sdk"]
    with (root / "libs/adapters/pyproject.toml").open("rb") as stream:
        dependencies = tomllib.load(stream)["project"]["dependencies"]
    if f"claude-agent-sdk=={sdk}" not in dependencies:
        raise ValueError("claude-agent-sdk diverge entre libs/adapters/pyproject.toml e uv.lock")
    installed = distribution("claude-agent-sdk")
    if installed.version != sdk:
        raise ValueError(
            f"claude-agent-sdk: o uv.lock fixa {sdk}, mas está instalado {installed.version}"
        )
    cli_file = installed.locate_file("claude_agent_sdk/_cli_version.py")
    cli = re.search(r"""^__cli_version__\s*=\s*["']([^"']+)["']""", cli_file.read_text(), re.M)
    if cli is None:
        raise ValueError("claude-agent-sdk: falta __cli_version__ em _cli_version.py")

    makefile = (root / "Makefile").read_text()
    versions = dict(re.findall(r"^(\w+)_VERSION[ \t]*:=[ \t]*(\S+)", makefile, re.MULTILINE))
    return {
        "python": (root / ".python-version").read_text().strip(),
        "node": runtime["version"],
        "pnpm": version,
        "nats-server": versions["NATS"],
        "codex": versions["CODEX"],
        "agy": versions["AGY"],
        "claude-code": cli[1],
    }


def check(root: Path) -> None:
    recipe = Recipe.model_validate(yaml.safe_load((root / RECIPE).read_text()))
    if set(recipe.exclude) != EXCLUSIONS:
        raise ValueError("exclusões esperadas: " + ", ".join(sorted(EXCLUSIONS)))
    for name in recipe.copy_files:
        path = Path(name)
        if path.is_absolute() or any(
            part in {"..", ".env", ".git", ".oficina", ".ssh", "data", "privado"}
            or part.startswith(".env.")
            for part in map(str.casefold, path.parts)
        ):
            raise ValueError(f"copiar contém caminho proibido: {name}")
        source = root.resolve() / path
        if source.resolve() != source or not source.is_file():
            raise ValueError(f"copiar requer um arquivo do repositório: {name}")

    pins = _pins(root)
    install = recipe.install
    # O uv e o Chromium não têm a versão numa fonte do repositório: aqui se confere só o formato, e
    # o gerador da imagem prende o Chromium ao Playwright da trava.
    expected_names = {*pins, "uv", "chromium"}
    if install.keys() != expected_names:
        raise ValueError("instalar deve conter apenas " + ", ".join(sorted(expected_names)))
    for name, expected in pins.items():
        if install[name] != expected:
            raise ValueError(f"{name}: a versão esperada é {expected}")
    if not re.fullmatch(r"\d+\.\d+\.\d+", install["uv"]):
        raise ValueError("uv precisa de uma versão no formato X.Y.Z")
    if not re.fullmatch(r"\d+\.\d+\.\d+\.\d+", install["chromium"]):
        raise ValueError("chromium precisa de uma versão no formato W.X.Y.Z")


def main() -> int:
    try:
        check(Path.cwd())
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        PackageNotFoundError,
        yaml.YAMLError,
    ) as error:
        print(f"receita inválida: {error}")
        return 1
    print("Receita conferida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
