"""A submissão das dependências ao GitHub (ADR-0102, decisão 4).

O grafo de dependências do GitHub não lê o `uv.lock` nem o `pnpm-lock.yaml` do pnpm 12, que tem
dois documentos; sem o grafo, o Dependabot não avisa nada. Este módulo monta, das duas travas, o
retrato que a API de submissão recebe (`POST /repos/{dono}/{repo}/dependency-graph/snapshots`), e o
workflow `dependencias.yml` o manda a cada push no `main` que mude uma trava.

    uv run python -m tools.dependencias.submissao --saida retrato.json

Cada pacote vai com o PURL, se é direto ou indireto (pedido por um pacote nosso ou por outro de
fora) e se é do que roda (`runtime`) ou só do desenvolvimento (`development`): é do que roda quando
algum caminho dos pedidos de runtime chega a ele. Os pacotes do próprio workspace não entram.

Não chama a rede: o envio é do workflow, com o `gh api` e o token do próprio job.
"""

import argparse
import json
import os
import re
import tomllib
from collections.abc import Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import quote

import yaml

ROOT = Path(__file__).resolve().parents[2]
DETECTOR = {
    "name": "campsverso-dependencias",
    "version": "1",
    "url": "https://github.com/campilho/campsverso/tree/main/tools/dependencias",
}
OURS = "campsverso"

type Node = tuple[str, str]  # (nome, versão)


class Graph:
    """Os pacotes de fora de uma trava, com as arestas e os pedidos diretos de cada escopo."""

    def __init__(self) -> None:
        self.edges: dict[Node, set[Node]] = {}
        self.runtime: set[Node] = set()  # pedidos diretos do que roda
        self.development: set[Node] = set()  # pedidos diretos só do desenvolvimento

    def reach(self, start: Iterable[Node]) -> set[Node]:
        seen: set[Node] = set()
        stack = list(start)
        while stack:
            node = stack.pop()
            if node not in seen:
                seen.add(node)
                stack.extend(self.edges.get(node, ()))
        return seen

    def resolved(self, purl: Any) -> dict[str, dict[str, Any]]:
        runtime = self.reach(self.runtime)
        direct = self.runtime | self.development
        found: dict[str, dict[str, Any]] = {}
        for node in sorted(set(self.edges) | direct):
            found[purl(node)] = {
                "package_url": purl(node),
                "relationship": "direct" if node in direct else "indirect",
                "scope": "runtime" if node in runtime else "development",
                "dependencies": sorted(purl(child) for child in self.edges.get(node, ())),
            }
        return found


# ---------------------------------------------------------------- o uv.lock


def python_graph(root: Path = ROOT) -> Graph:
    with (root / "uv.lock").open("rb") as stream:
        packages = cast(list[dict[str, Any]], tomllib.load(stream)["package"])
    versions: dict[str, list[str]] = {}
    for package in packages:
        versions.setdefault(package["name"], []).append(str(package.get("version", "")))

    def node(entry: Mapping[str, Any]) -> Node | None:
        name = str(entry["name"])
        if name.startswith(OURS):
            return None
        version = str(entry.get("version") or versions[name][0])
        return name, version

    def children(package: Mapping[str, Any], *keys: str) -> set[Node]:
        found: set[Node] = set()
        for key in keys:
            value: Any = package.get(key) or []
            if isinstance(value, dict):
                groups = list(cast(dict[str, Any], value).values())
            else:
                groups = [value]
            for group in cast(Iterable[list[Mapping[str, Any]]], groups):
                found |= {n for n in map(node, group) if n is not None}
        return found

    graph = Graph()
    for package in packages:
        if str(package["name"]).startswith(OURS):  # o workspace: os pedidos diretos
            graph.runtime |= children(package, "dependencies", "optional-dependencies")
            graph.development |= children(package, "dev-dependencies")
        else:
            this = (str(package["name"]), str(package["version"]))
            graph.edges[this] = children(package, "dependencies", "optional-dependencies")
    graph.development -= graph.runtime
    return graph


def pypi_purl(node: Node) -> str:
    return f"pkg:pypi/{node[0]}@{node[1]}"


# ---------------------------------------------------------------- o pnpm-lock.yaml

_KEY = re.compile(r"^(@?[^@/]+(?:/[^@]+)?)@(.+)$")


def _version(value: str) -> str | None:
    """A versão sem o sufixo dos pares (`10.0.1(eslint@10.12.0)`); None para o que não é de fora."""
    if value.startswith(("link:", "file:", "runtime:", "workspace:")):
        return None
    return value.split("(", 1)[0]


def npm_graph(root: Path = ROOT) -> Graph:
    graph = Graph()
    for document in yaml.safe_load_all((root / "pnpm-lock.yaml").read_text()):
        body = cast(Mapping[str, Any], document or {})
        importers = cast(Mapping[str, Mapping[str, Any]], body.get("importers") or {})
        for importer in importers.values():
            for key, target in (
                ("dependencies", graph.runtime),
                ("optionalDependencies", graph.runtime),
                ("devDependencies", graph.development),
                ("packageManagerDependencies", graph.development),
            ):
                wanted = cast(Mapping[str, Mapping[str, str]], importer.get(key) or {})
                for name, spec in wanted.items():
                    version = _version(str(spec["version"]))
                    if version is not None:
                        target.add((name, version))
        snapshots = cast(Mapping[str, Any], body.get("snapshots") or body.get("packages") or {})
        for key, entry in snapshots.items():
            match = _KEY.match(str(key))
            version = _version(match.group(2)) if match else None
            if match is None or version is None:
                continue
            this = (match.group(1), version)
            entry = cast(Mapping[str, Any], entry or {})
            edges = graph.edges.setdefault(this, set())
            for field in ("dependencies", "optionalDependencies"):
                for name, value in cast(Mapping[str, str], entry.get(field) or {}).items():
                    child = _version(str(value))
                    if child is not None:
                        edges.add((name, child))
    graph.development -= graph.runtime
    return graph


def npm_purl(node: Node) -> str:
    return f"pkg:npm/{quote(node[0], safe='/')}@{node[1]}"


# ---------------------------------------------------------------- o retrato


def snapshot(environ: Mapping[str, str], now: datetime, root: Path = ROOT) -> dict[str, Any]:
    """O corpo do POST, com o commit, o ramo e o job do Actions (ou valores locais, para ler)."""
    workflow = environ.get("GITHUB_WORKFLOW", "local")
    job = environ.get("GITHUB_JOB", "local")
    return {
        "version": 0,
        "sha": environ.get("GITHUB_SHA", "0" * 40),
        "ref": environ.get("GITHUB_REF", "refs/heads/main"),
        "job": {"correlator": f"{workflow}_{job}", "id": environ.get("GITHUB_RUN_ID", "local")},
        "detector": DETECTOR,
        "scanned": now.isoformat(timespec="seconds"),
        "manifests": {
            "uv.lock": {
                "name": "uv.lock",
                "file": {"source_location": "uv.lock"},
                "resolved": python_graph(root).resolved(pypi_purl),
            },
            "pnpm-lock.yaml": {
                "name": "pnpm-lock.yaml",
                "file": {"source_location": "pnpm-lock.yaml"},
                "resolved": npm_graph(root).resolved(npm_purl),
            },
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="o retrato das duas travas para o GitHub")
    parser.add_argument("--saida", type=Path, required=True)
    args = parser.parse_args(argv)
    body = snapshot(os.environ, datetime.now(UTC))
    args.saida.write_text(json.dumps(body, indent=1) + "\n")
    for name, manifest in body["manifests"].items():
        resolved = manifest["resolved"].values()
        runtime = sum(1 for r in resolved if r["scope"] == "runtime")
        print(f"{name}: {len(resolved)} pacotes, {runtime} do que roda")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
