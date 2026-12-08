"""O registro cobre o que o repositório pede de fora (ADR-0102, decisão 2): uma dependência nova
entra no registro no mesmo commit que a traz."""

import json
import re
import tomllib
from pathlib import Path

import yaml

from tools.dependencias.registro import load

ROOT = Path(__file__).resolve().parents[3]


def _keys() -> set[tuple[str, str]]:
    return set(load().by_key())


def _requirement_name(spec: str) -> str:
    match = re.match(r"[A-Za-z0-9_.\-]+", spec)
    assert match is not None
    return match.group(0).lower()


def test_o_registro_le_e_nao_repete_nome() -> None:
    registry = load()
    keys = [(c.ecosystem, c.name) for c in registry.components]
    assert len(keys) == len(set(keys))
    for component in registry.components:
        if component.ecosystem == "modelo":
            assert component.retires, component.name
        if component.source is not None and component.source.github:
            assert component.source.etiqueta is not None
            assert "{versao}" in component.source.etiqueta


def test_cada_dependencia_do_python_esta_no_registro() -> None:
    keys = _keys()
    missing: list[str] = []
    for path in ROOT.glob("**/pyproject.toml"):
        if any(part in {".venv", "node_modules", ".claude", "fixtures"} for part in path.parts):
            continue
        data = tomllib.loads(path.read_text())
        specs = list(data.get("project", {}).get("dependencies", []))
        for group in data.get("dependency-groups", {}).values():
            specs += [s for s in group if isinstance(s, str)]
        for spec in specs:
            name = _requirement_name(spec)
            if not name.startswith("campsverso") and ("pypi", name) not in keys:
                missing.append(f"{path.relative_to(ROOT)}: {name}")
    assert missing == []


def test_cada_dependencia_do_typescript_esta_no_registro() -> None:
    keys = _keys()
    missing: list[str] = []
    for path in [
        ROOT / "package.json",
        *ROOT.glob("apps/*/package.json"),
        *ROOT.glob("*/*-ts/package.json"),
        *ROOT.glob("packages/*/package.json"),
    ]:
        data = json.loads(path.read_text())
        for section in ("dependencies", "devDependencies"):
            for name, spec in data.get(section, {}).items():
                if not str(spec).startswith("workspace:") and ("npm", name) not in keys:
                    missing.append(f"{path.relative_to(ROOT)}: {name}")
    assert missing == []


def test_cada_programa_da_receita_e_cada_action_estao_no_registro() -> None:
    keys = _keys()
    recipe = yaml.safe_load((ROOT / "tools/computador/receita.yaml").read_text())
    named = {name for (_, name) in keys}
    assert sorted(set(recipe["instalar"]) - named) == []
    actions: set[str] = set()
    for workflow in (ROOT / ".github/workflows").glob("*.yml"):
        actions |= set(re.findall(r"uses:\s*([\w.\-]+/[\w.\-]+)@", workflow.read_text()))
    assert sorted(a for a in actions if ("action", a) not in keys) == []


def test_os_lugares_fixados_existem() -> None:
    for component in load().components:
        for place in component.pinned_in:
            assert (ROOT / place).exists(), f"{component.name}: {place}"


def test_cada_aviso_aceito_esta_no_texto() -> None:
    text = (ROOT / "docs/arquitetura/dependencias-externas.md").read_text()
    for item in load().triage:
        assert item.id in text, item.id
