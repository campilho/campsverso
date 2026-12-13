"""Mostra o que o clone fixa e, com uma consulta gravada, as novidades e os avisos."""

import argparse
import json
import re
from collections import defaultdict
from collections.abc import Generator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, cast

import yaml

from tools.dependencias.registro import Registry, load
from tools.dependencias.submissao import Graph, Node, npm_graph, python_graph

type Key = tuple[str, str]  # ecossistema, nome
type Row = dict[str, str]
ACTION = re.compile(r"^\s*(?:-\s+)?uses:\s*['\"]?([\w./-]+)@[0-9a-fA-F]+['\"]?\s+#\s*v([\d.]+)\b")
COLUMNS = (
    "nome",
    "ecossistema",
    "classe",
    "fixado",
    "publicado",
    "canal estável",
    "salto",
    "7 dias",
    "puxado por",
    "avisos",
)


def jump(pinned: str, latest: str) -> str:
    if not all(re.fullmatch(r"\d+(?:\.\d+)*", v) for v in (pinned, latest)):
        return "—"
    old, new = (list(map(int, v.split("."))) for v in (pinned, latest))
    size = max(len(old), len(new))
    old.extend([0] * (size - len(old)))
    new.extend([0] * (size - len(new)))
    if new <= old:
        return "igual" if new == old else "anterior"
    if new[0] != old[0]:
        return "maior"
    if new[:2] != old[:2]:
        return "menor"
    return "correção"


def _component_key(ecosystem: str, name: str) -> Key:
    # O registro classifica o gerenciador como binário, inclusive a cópia travada pelo pnpm.
    return ("binario", name) if (ecosystem, name) == ("npm", "pnpm") else (ecosystem, name)


def _packages(root: Path, registry: Registry) -> set[Path]:
    paths = {Path("package.json")}
    for component in registry.components:
        paths.update(Path(p) for p in component.pinned_in if Path(p).name == "package.json")
    workspace = root / "pnpm-workspace.yaml"
    if workspace.is_file():
        for pattern in yaml.safe_load(workspace.read_text()).get("packages", []):
            if "*" in pattern:
                paths.update(
                    p.relative_to(root) / "package.json" for p in root.glob(pattern) if p.is_dir()
                )
            else:
                paths.add(Path(pattern) / "package.json")
    return paths


def _versions(
    root: Path, registry: Registry, graphs: dict[str, Graph], warnings: list[Row]
) -> dict[Key, set[str]]:
    pins: defaultdict[Key, set[str]] = defaultdict(set)
    for eco, graph in graphs.items():
        for name, version in graph.edges.keys() | graph.runtime | graph.development:
            pins[_component_key(eco, name)].add(version)

    for path in sorted(_packages(root, registry)):
        with _source(path, warnings):
            manifest = json.loads((root / path).read_text())
            if manager := manifest.get("packageManager"):
                name, version = manager.rsplit("@", 1)
                pins["binario", name].add(version)
            if runtime := manifest.get("devEngines", {}).get("runtime"):
                pins["runtime", runtime["name"]].add(runtime["version"])
            for field in ("dependencies", "devDependencies", "optionalDependencies"):
                for name, spec in manifest.get(field, {}).items():
                    if re.fullmatch(r"\d+(?:\.\d+)+", spec):
                        pins["npm", name].add(spec)

    recipe = Path("tools/computador/receita.yaml")
    ecosystems = {c.name: c.ecosystem for c in registry.components}
    with _source(recipe, warnings):
        for name, version in yaml.safe_load((root / recipe).read_text())["instalar"].items():
            pins[ecosystems.get(name, "binario"), name].add(str(version))

    workflows = Path(".github/workflows")
    files = sorted(p for p in (root / workflows).glob("*") if p.suffix in {".yaml", ".yml"})
    if not files:
        _warn(warnings, str(workflows), "nenhum workflow encontrado")
    for path in files:
        with _source(path.relative_to(root), warnings):
            for line in path.read_text().splitlines():
                if match := ACTION.match(line):
                    pins["action", match[1]].add(match[2])
    return dict(pins)


def _warn(rows: list[Row], name: str, message: str) -> None:
    row: Row = dict.fromkeys(COLUMNS, "—")
    row.update(nome=name, avisos=message)
    rows.append(row)


@contextmanager
def _source(path: Path, warnings: list[Row]) -> Generator[None]:
    try:
        yield
    except FileNotFoundError:
        _warn(warnings, str(path), "arquivo ausente")


def report(root: Path, published: Path | None) -> list[Row]:
    warnings: list[Row] = []
    registry = Registry.model_validate({"componentes": []})
    registry_path = Path("tools/dependencias/registro.yaml")
    with _source(registry_path, warnings):
        registry = load(root / registry_path)
    catalog = registry.by_key()
    graphs: dict[str, Graph] = {}
    for eco, file, reader in (
        ("pypi", "uv.lock", python_graph),
        ("npm", "pnpm-lock.yaml", npm_graph),
    ):
        with _source(Path(file), warnings):
            graphs[eco] = reader(root)
    pins = _versions(root, registry, graphs, warnings)

    snapshot: dict[str, Any] = {}
    today = None
    if published is not None:
        with _source(published, warnings):
            snapshot = json.loads(published.read_text())
            today = datetime.fromisoformat(snapshot["consultado_em"]).date()
    if error := snapshot.get("erro_osv"):
        _warn(warnings, "OSV", f"sem resposta: {error}")

    parents: defaultdict[tuple[str, Node], set[str]] = defaultdict(set)
    inherited: defaultdict[tuple[str, Node], set[str]] = defaultdict(set)
    for eco, graph in graphs.items():
        for node, children in graph.edges.items():
            for child in children:
                parents[eco, child].add("@".join(node))
            key = _component_key(eco, node[0])
            if component := catalog.get(key):
                for child in graph.reach([node]):
                    inherited[eco, child].add(component.klass)

    rows: list[Row] = []
    for key in pins.keys() | catalog.keys():
        eco, name = key
        component = catalog.get(key)
        result = snapshot.get("componentes", {}).get(f"{eco}:{name}", {})
        stable = result.get("canal", {}).get("stable")
        latest = stable or result.get("publicado")
        dates = {r["versao"]: r["data"] for r in result.get("versoes", [])}
        age = "—"
        if latest in dates and today is not None:
            age = "sim" if (today - date.fromisoformat(dates[latest])).days >= 7 else "não"
        for version in pins.get(key, {"—"}):
            node = (name, version)
            lock_eco = "npm" if key == ("binario", "pnpm") else eco
            alerts = cast(
                list[dict[str, Any]],
                snapshot.get("avisos", {}).get(f"{lock_eco}:{name}@{version}", []),
            )
            messages = [f"{a['id']} ({a.get('severidade') or 'sem severidade'})" for a in alerts]
            if "erro" in result:
                messages.append(f"sem resposta: {result['erro']}")
            rows.append(
                {
                    "nome": name,
                    "ecossistema": eco,
                    "classe": component.klass
                    if component
                    else min(inherited[lock_eco, node], default="—"),
                    "fixado": version,
                    "publicado": result.get("publicado") or "—",
                    "canal estável": stable or "—",
                    "salto": jump(version, latest) if latest else "—",
                    "7 dias": age,
                    "puxado por": ", ".join(sorted(parents[lock_eco, node])) or "—",
                    "avisos": ", ".join(messages) or "—",
                }
            )
    return sorted(
        rows + warnings, key=lambda r: (r["classe"], r["nome"], r["ecossistema"], r["fixado"])
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publicado", type=Path, help="arquivo JSON da consulta")
    parser.add_argument("--json", action="store_true", help="escreve a tabela em JSON")
    args = parser.parse_args(argv)
    rows = report(Path.cwd(), args.publicado)
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        print(" | ".join(COLUMNS))
        for row in rows:
            print(" | ".join(row[c] for c in COLUMNS))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
