"""Receita: confere a receita do computador do dev contra o repositório.

Cada versão da receita tem de ser a que o projeto fixa (o Makefile, o package.json, o
.python-version, o uv.lock), e nenhum caminho com segredo entra no que se instala ou se copia.
Sai com 0 quando a receita está certa; com 1 e o motivo quando não está.

Uso: python -m tools.robos.receita [<receita.yaml>]
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import cast

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_RECIPE = _REPO_ROOT / "tools" / "computador" / "receita.yaml"

# O que tem de ficar de fora da máquina do dev, no `fora:` da receita.
REQUIRED_OUT = (".env", "privado/", "data/", "~/.ssh", "login do usuário")
# Um caminho com segredo: o .env (e os .env.*), a pasta privado/, a data/ e o ~/.ssh.
_SECRET = re.compile(r"(?:^|[\s/~(\"'])(?:\.env\b|privado/|data/|\.ssh\b)")


def _makefile_var(name: str) -> Callable[[Path], str | None]:
    def read(root: Path) -> str | None:
        text = (root / "Makefile").read_text(encoding="utf-8")
        match = re.search(rf"^{name}\s*:?=\s*(\S+)\s*$", text, re.MULTILINE)
        return match[1] if match else None

    return read


def _python(root: Path) -> str | None:
    return (root / ".python-version").read_text(encoding="utf-8").strip() or None


def _package_json(root: Path) -> dict[str, object]:
    data = json.loads((root / "package.json").read_text(encoding="utf-8"))
    return cast(dict[str, object], data) if isinstance(data, dict) else {}


def _node(root: Path) -> str | None:
    engines = _package_json(root).get("devEngines")
    runtime = cast(dict[str, object], engines).get("runtime") if isinstance(engines, dict) else None
    version = cast(dict[str, object], runtime).get("version") if isinstance(runtime, dict) else None
    return version if isinstance(version, str) else None


def _pnpm(root: Path) -> str | None:
    manager = _package_json(root).get("packageManager")
    if not isinstance(manager, str):
        return None
    name, _, version = manager.partition("@")
    return version if name == "pnpm" and version else None


def _claude_code(root: Path) -> str | None:
    """O Claude Code vem dentro do claude-agent-sdk; a versão é a do SDK no uv.lock."""
    with (root / "uv.lock").open("rb") as handle:
        packages = cast(list[dict[str, object]], tomllib.load(handle).get("package", []))
    for package in packages:
        if package.get("name") == "claude-agent-sdk":
            return str(package.get("version"))
    return None


def _not_pinned(_root: Path) -> str | None:
    return None


# Cada ferramenta da receita e onde o projeto fixa a versão dela (None: o projeto não fixa).
PINS: dict[str, Callable[[Path], str | None]] = {
    "python": _python,
    "uv": _not_pinned,
    "node": _node,
    "pnpm": _pnpm,
    "nats-server": _makefile_var("NATS_VERSION"),
    "claude-code": _claude_code,
    "codex": _makefile_var("CODEX_VERSION"),
    "agy": _makefile_var("AGY_VERSION"),
}


def _strings(value: object) -> list[str]:
    """Todos os textos de um pedaço da receita, em qualquer profundidade."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for item in cast(dict[object, object], value).values() for s in _strings(item)]
    if isinstance(value, list):
        return [s for item in cast(list[object], value) for s in _strings(item)]
    return []


def _entries(recipe: dict[str, object], key: str) -> list[dict[str, object]]:
    raw = recipe.get(key)
    if not isinstance(raw, list):
        return []
    return [cast(dict[str, object], e) for e in cast(list[object], raw) if isinstance(e, dict)]


def check(recipe: object, root: Path) -> list[str]:
    """Os problemas da receita contra o repositório em `root`; vazio quando ela está certa."""
    if not isinstance(recipe, dict):
        return ["a receita não é um mapa com instalar, copiar e fora"]
    data = cast(dict[str, object], recipe)
    problems: list[str] = []

    installs = _entries(data, "instalar")
    names = [str(e.get("nome")) for e in installs]
    problems += [f"falta instalar {n}" for n in PINS if n not in names]
    for entry in installs:
        name = str(entry.get("nome"))
        version = str(entry.get("versao", "")).strip()
        source = str(entry.get("de_onde", "")).strip()
        if name not in PINS:
            problems.append(f"{name}: ferramenta fora da lista do projeto")
            continue
        pinned = PINS[name](root)
        if pinned is None:
            if not source:
                problems.append(f"{name}: o projeto não fixa a versão; diga de onde ela vem")
        elif version != pinned:
            problems.append(f"{name}: versão {version or '(vazia)'} diverge da fixada ({pinned})")

    for where in ("instalar", "copiar"):
        for text in _strings(data.get(where)):
            if _SECRET.search(text):
                problems.append(f"caminho com segredo em {where}: {text}")

    out = [str(e.get("item", "")).strip() for e in _entries(data, "fora")]
    problems += [f"falta deixar de fora: {item}" for item in REQUIRED_OUT if item not in out]
    return problems


def main(argv: Sequence[str]) -> int:
    path = Path(argv[0]) if argv else DEFAULT_RECIPE
    try:
        recipe: object = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        print(f"receita ilegível: {error}")
        return 1
    problems = check(recipe, _REPO_ROOT)
    if problems:
        print("\n".join(problems))
        return 1
    print("receita certa")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
