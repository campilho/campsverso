"""Dependencias: lista o que o repositório fixa, cruza com o publicado e mostra os avisos.

Uso: python -m tools.robos.dependencias [--publicado <arquivo>] [--json] [--raiz <pasta>]

Sem rede e sem modelo: lê as travas e manifestos do clone atual (`uv.lock`, `pnpm-lock.yaml`,
`package.json`, `tools/computador/receita.yaml` e `.github/workflows/*.yml`), cruza com a
consulta ao publicado (no formato de `tests/fixtures/dependencias/LEIA.md`) e com as classes
em `tools/dependencias/registro.yaml`. Um arquivo que falta vira uma linha de aviso.
"""

import argparse
import json
import re
import tomllib
from collections import deque
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, cast

import yaml

from tools.dependencias import registro

REGISTRY_PATH = Path("tools/dependencias/registro.yaml")
RECIPE_PATH = Path("tools/computador/receita.yaml")
WORKFLOWS_DIR = Path(".github/workflows")

MIN_AGE_DAYS = 7
_CLASS_ORDER: dict[str, int] = {"A": 0, "B": 1, "C": 2, "D": 3}
_IGNORED_DIRS = {
    ".claude",
    ".git",
    ".oficina",
    ".venv",
    "__pycache__",
    "data",
    "dist",
    "fixtures",
    "node_modules",
}
_NPM_KEY_RE = re.compile(r"^(@?[^@/]+(?:/[^@]+)?)@(.+)$")
_ACTION_USE_RE = re.compile(
    r"^\s*-?\s*uses:\s*([\w.-]+/[\w.-]+)@([0-9a-fA-F]{7,64})(?:\s*#\s*v?([^\s#]+))?",
    re.MULTILINE,
)
_VERSION_PART_RE = re.compile(r"^\d+")

type Node = tuple[str, str]


@dataclass(frozen=True)
class LockGraph:
    """Os pacotes de fora de uma trava, com as arestas e os pedidos diretos."""

    direct: frozenset[Node] = frozenset()
    edges: dict[Node, frozenset[Node]] = field(default_factory=dict[Node, frozenset[Node]])
    all_nodes: frozenset[Node] = frozenset()

    def pullers_of(self, name: str, version: str | None = None) -> list[str]:
        """Devolve os nomes dos pacotes diretos que puxam `(name, version)` (ou `name`)."""
        targets: set[Node] = set()
        if version is not None and (name, version) in self.all_nodes:
            targets.add((name, version))
        else:
            targets = {node for node in self.all_nodes if node[0] == name}
        if not targets:
            return []

        reverse: dict[Node, set[Node]] = {}
        for parent, children in self.edges.items():
            for child in children:
                reverse.setdefault(child, set()).add(parent)

        direct_pullers: set[str] = set()
        visited: set[Node] = set(targets)
        queue: deque[Node] = deque(targets)
        while queue:
            current = queue.popleft()
            for parent in reverse.get(current, ()):
                if parent in self.direct:
                    direct_pullers.add(parent[0])
                if parent not in visited:
                    visited.add(parent)
                    queue.append(parent)
        return sorted(direct_pullers)


@dataclass(frozen=True)
class AdvisoryItem:
    """Um aviso de segurança da OSV ligado a um pacote travado."""

    id: str
    aliases: tuple[str, ...]
    severity: str | None
    published_on: str
    fixed_in: tuple[str, ...]
    summary: str
    affected_version: str
    triaged: bool


@dataclass(frozen=True)
class DependencyRow:
    """Uma linha da tabela de dependências."""

    name: str
    ecosystem: str
    klass: str
    direct: bool
    pinned: str
    sources: tuple[str, ...]
    published: str | None = None
    jump: str | None = None
    has_seven_days: bool | None = None
    age_days: int | None = None
    pulled_by: tuple[str, ...] = ()
    waits: str | None = None
    eol: str | None = None
    newer_cycles: tuple[str, ...] = ()
    advisories: tuple[AdvisoryItem, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "nome": self.name,
            "ecossistema": self.ecosystem,
            "classe": self.klass,
            "direta": self.direct,
            "fixado": self.pinned,
            "fontes": list(self.sources),
            "publicado": self.published,
            "salto": self.jump,
            "sete_dias": self.has_seven_days,
            "idade_dias": self.age_days,
            "puxado_por": list(self.pulled_by),
            "espera": self.waits,
            "fim_do_suporte": self.eol,
            "ciclos_novos": list(self.newer_cycles),
            "avisos": [
                {
                    "id": item.id,
                    "apelidos": list(item.aliases),
                    "severidade": item.severity,
                    "publicado": item.published_on,
                    "corrigido_em": list(item.fixed_in),
                    "resumo": item.summary,
                    "versao_afetada": item.affected_version,
                    "triado": item.triaged,
                }
                for item in self.advisories
            ],
        }


@dataclass(frozen=True)
class Report:
    """Resultado completo e determinista da análise."""

    rows: tuple[DependencyRow, ...]
    warnings: tuple[str, ...]
    consulted_at: str | None = None
    reference_date: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "consultado_em": self.consulted_at,
            "data_referencia": self.reference_date,
            "avisos_arquivos": list(self.warnings),
            "componentes": [row.to_dict() for row in self.rows],
        }


# ---------------------------------------------------------------- leitura das fontes


def _as_mapping(value: object) -> Mapping[str, Any]:
    if isinstance(value, Mapping):
        return cast(Mapping[str, Any], value)
    return {}


def _as_list(value: object) -> list[Any]:
    if isinstance(value, list):
        return cast(list[Any], value)
    return []


def _is_workspace_python_package(package: Mapping[str, Any]) -> bool:
    name = str(package.get("name", ""))
    if name.startswith("campsverso"):
        return True
    source = _as_mapping(package.get("source"))
    return "virtual" in source or "editable" in source or "version" not in package


def read_uv_lock(root: Path, warnings: list[str]) -> LockGraph:
    """Lê `uv.lock`, separando pedidos diretos do workspace e arestas entre pacotes."""
    path = root / "uv.lock"
    if not path.is_file():
        warnings.append("arquivo ausente: uv.lock")
        return LockGraph()
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        warnings.append(f"erro ao ler uv.lock: {error}")
        return LockGraph()

    packages = [_as_mapping(item) for item in _as_list(data.get("package"))]
    versions_by_name: dict[str, list[str]] = {}
    for package in packages:
        name = str(package.get("name", ""))
        version = package.get("version")
        if name and isinstance(version, str):
            versions_by_name.setdefault(name, []).append(version)

    workspace_names = {
        str(package.get("name", ""))
        for package in packages
        if _is_workspace_python_package(package)
    }

    def resolve_entry(entry: Mapping[str, Any]) -> Node | None:
        name = str(entry.get("name", ""))
        if not name or name in workspace_names:
            return None
        version = entry.get("version")
        if isinstance(version, str):
            return name, version
        known = versions_by_name.get(name)
        if known:
            return name, known[0]
        return None

    def extract_children(package: Mapping[str, Any], *keys: str) -> set[Node]:
        found: set[Node] = set()
        for key in keys:
            raw = package.get(key)
            if isinstance(raw, Mapping):
                groups = [_as_list(v) for v in cast(Mapping[str, Any], raw).values()]
            else:
                groups = [_as_list(raw)]
            for group in groups:
                for item in group:
                    resolved = resolve_entry(_as_mapping(item))
                    if resolved is not None:
                        found.add(resolved)
        return found

    direct: set[Node] = set()
    edges: dict[Node, set[Node]] = {}
    all_nodes: set[Node] = set()

    for package in packages:
        name = str(package.get("name", ""))
        if not name:
            continue
        if name in workspace_names:
            direct |= extract_children(
                package, "dependencies", "optional-dependencies", "dev-dependencies"
            )
            continue
        version = package.get("version")
        if not isinstance(version, str):
            continue
        node: Node = (name, version)
        all_nodes.add(node)
        children = extract_children(package, "dependencies", "optional-dependencies")
        edges.setdefault(node, set()).update(children)

    if not workspace_names:
        direct = set(all_nodes)

    return LockGraph(
        direct=frozenset(direct),
        edges={node: frozenset(children) for node, children in edges.items()},
        all_nodes=frozenset(all_nodes | direct),
    )


def _clean_npm_version(value: str) -> str | None:
    """Remove o sufixo de peer dependencies (`10.0.1(eslint@10.12.0)`) e ignora locais."""
    if value.startswith(("link:", "file:", "runtime:", "workspace:")):
        return None
    return value.split("(", 1)[0]


def read_pnpm_lock(root: Path, warnings: list[str]) -> tuple[LockGraph, dict[str, str]]:
    """Lê `pnpm-lock.yaml` (dois documentos YAML), devolvendo grafo npm e binários (ex: pnpm)."""
    path = root / "pnpm-lock.yaml"
    if not path.is_file():
        warnings.append("arquivo ausente: pnpm-lock.yaml")
        return LockGraph(), {}
    try:
        documents = list(yaml.safe_load_all(path.read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError) as error:
        warnings.append(f"erro ao ler pnpm-lock.yaml: {error}")
        return LockGraph(), {}

    direct: set[Node] = set()
    edges: dict[Node, set[Node]] = {}
    all_nodes: set[Node] = set()
    package_managers: dict[str, str] = {}

    for raw_doc in documents:
        body = _as_mapping(raw_doc)
        importers = _as_mapping(body.get("importers"))
        for raw_importer in importers.values():
            importer = _as_mapping(raw_importer)
            for section in ("dependencies", "optionalDependencies", "devDependencies"):
                wanted = _as_mapping(importer.get(section))
                for name, raw_spec in wanted.items():
                    spec = _as_mapping(raw_spec)
                    raw_version = spec.get("version")
                    if not isinstance(raw_version, str):
                        continue
                    version = _clean_npm_version(raw_version)
                    if version is not None:
                        node: Node = (str(name), version)
                        direct.add(node)
                        all_nodes.add(node)
            pm_deps = _as_mapping(importer.get("packageManagerDependencies"))
            for name, raw_spec in pm_deps.items():
                spec = _as_mapping(raw_spec)
                raw_version = spec.get("version")
                if isinstance(raw_version, str):
                    version = _clean_npm_version(raw_version)
                    if version is not None:
                        package_managers[str(name)] = version

        packages = _as_mapping(body.get("packages"))
        for key in packages:
            match = _NPM_KEY_RE.match(str(key))
            if not match:
                continue
            name = match.group(1)
            version = _clean_npm_version(match.group(2))
            if version is None or name in package_managers:
                continue
            all_nodes.add((name, version))

        snapshots = _as_mapping(body.get("snapshots"))
        for key, raw_entry in snapshots.items():
            match = _NPM_KEY_RE.match(str(key))
            if not match:
                continue
            name = match.group(1)
            version = _clean_npm_version(match.group(2))
            if version is None or name in package_managers:
                continue
            parent: Node = (name, version)
            all_nodes.add(parent)
            entry = _as_mapping(raw_entry)
            node_edges = edges.setdefault(parent, set())
            for field_name in ("dependencies", "optionalDependencies"):
                deps = _as_mapping(entry.get(field_name))
                for dep_name, dep_value in deps.items():
                    if not isinstance(dep_value, str):
                        continue
                    dep_version = _clean_npm_version(dep_value)
                    if dep_version is not None:
                        child: Node = (str(dep_name), dep_version)
                        node_edges.add(child)
                        all_nodes.add(child)

    if not direct and all_nodes:
        direct = set(all_nodes)

    graph = LockGraph(
        direct=frozenset(direct),
        edges={node: frozenset(children) for node, children in edges.items()},
        all_nodes=frozenset(all_nodes),
    )
    return graph, package_managers


def _iter_package_jsons(root: Path) -> list[Path]:
    found: list[Path] = []
    for path in sorted(root.glob("**/package.json")):
        rel_parts = path.relative_to(root).parts[:-1]
        if any(part in _IGNORED_DIRS or part.startswith(".") for part in rel_parts):
            continue
        found.append(path)
    return found


def read_package_jsons(
    root: Path, warnings: list[str]
) -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """Lê os `package.json` do repositório.

    Devolve:
    - versões de runtime/binário declaradas (`packageManager` e `devEngines.runtime`);
    - dependências diretas npm declaradas (`nome -> especificação`), usadas como reserva
      quando `pnpm-lock.yaml` não estiver presente.
    """
    paths = _iter_package_jsons(root)
    if not paths:
        warnings.append("arquivo ausente: package.json")
        return {}, {}

    tools_pinned: dict[tuple[str, str], str] = {}
    npm_declared: dict[str, str] = {}

    for path in paths:
        rel = path.relative_to(root).as_posix()
        try:
            data = _as_mapping(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError) as error:
            warnings.append(f"erro ao ler {rel}: {error}")
            continue

        package_manager = data.get("packageManager")
        if isinstance(package_manager, str) and "@" in package_manager:
            manager, version = package_manager.split("@", 1)
            tools_pinned[("binario", manager)] = version.split("+", 1)[0]

        dev_engines = _as_mapping(data.get("devEngines"))
        runtime = _as_mapping(dev_engines.get("runtime"))
        runtime_name = runtime.get("name")
        runtime_version = runtime.get("version")
        if isinstance(runtime_name, str) and isinstance(runtime_version, str):
            tools_pinned[("runtime", runtime_name)] = runtime_version

        for section in ("dependencies", "devDependencies", "optionalDependencies"):
            deps = _as_mapping(data.get(section))
            for name, spec in deps.items():
                if not isinstance(spec, str) or spec.startswith("workspace:"):
                    continue
                npm_declared.setdefault(str(name), spec.lstrip("^~"))

    return tools_pinned, npm_declared


def read_recipe(root: Path, warnings: list[str]) -> dict[str, str]:
    """Lê `tools/computador/receita.yaml` (`instalar`)."""
    path = root / RECIPE_PATH
    if not path.is_file():
        warnings.append(f"arquivo ausente: {RECIPE_PATH.as_posix()}")
        return {}
    try:
        data = _as_mapping(yaml.safe_load(path.read_text(encoding="utf-8")))
    except (OSError, yaml.YAMLError) as error:
        warnings.append(f"erro ao ler {RECIPE_PATH.as_posix()}: {error}")
        return {}

    install = _as_mapping(data.get("instalar"))
    return {str(name): str(version) for name, version in install.items()}


def read_workflow_actions(root: Path, warnings: list[str]) -> dict[str, list[str]]:
    """Lê as actions fixadas em `.github/workflows/*.yml` (`uses: dono/repo@hash # vX`)."""
    workflows_dir = root / WORKFLOWS_DIR
    if not workflows_dir.is_dir():
        warnings.append(f"arquivo ausente: {WORKFLOWS_DIR.as_posix()}")
        return {}

    files = sorted(
        [*workflows_dir.glob("*.yml"), *workflows_dir.glob("*.yaml")],
        key=lambda p: p.name,
    )
    if not files:
        warnings.append(f"arquivo ausente: {WORKFLOWS_DIR.as_posix()}/*.yml")
        return {}

    found: dict[str, set[str]] = {}
    for workflow in files:
        try:
            text = workflow.read_text(encoding="utf-8")
        except OSError as error:
            warnings.append(f"erro ao ler {workflow.relative_to(root).as_posix()}: {error}")
            continue
        for match in _ACTION_USE_RE.finditer(text):
            name = match.group(1)
            commit_hash = match.group(2)
            comment_version = match.group(3)
            version = comment_version if comment_version else commit_hash[:12]
            found.setdefault(name, set()).add(version)

    return {name: sorted(versions) for name, versions in sorted(found.items())}


def read_registry(root: Path, warnings: list[str]) -> registro.Registry | None:
    """Lê `tools/dependencias/registro.yaml`, ou devolve `None` com aviso se faltar."""
    path = root / REGISTRY_PATH
    if not path.is_file():
        warnings.append(f"arquivo ausente: {REGISTRY_PATH.as_posix()}")
        return None
    try:
        return registro.load(path)
    except Exception as error:
        warnings.append(f"erro ao ler {REGISTRY_PATH.as_posix()}: {error}")
        return None


def read_published_snapshot(path: Path, warnings: list[str]) -> Mapping[str, Any] | None:
    """Lê o JSON da consulta ao publicado (`--publicado`)."""
    if not path.is_file():
        warnings.append(f"arquivo ausente: {path}")
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        warnings.append(f"erro ao ler {path}: {error}")
        return None
    if not isinstance(parsed, Mapping):
        warnings.append(f"formato inválido em {path}: esperado objeto JSON")
        return None
    return cast(Mapping[str, Any], parsed)


# ---------------------------------------------------------------- versões, salto e 7 dias


def parse_version(version: str) -> tuple[int, ...] | None:
    """Extrai os componentes numéricos de uma versão (`v2.14.4` -> `(2, 14, 4)`)."""
    cleaned = version.strip().lstrip("v")
    if not cleaned:
        return None
    parts: list[int] = []
    for raw in cleaned.split("."):
        match = _VERSION_PART_RE.match(raw)
        if not match:
            return None
        parts.append(int(match.group(0)))
    return tuple(parts) if parts else None


def classify_jump(pinned: str, published: str | None) -> str | None:
    """Classifica o salto entre `pinned` e `published`: `em dia`, `correção`, `menor` ou `maior`."""
    if not published or published == "sem resposta":
        return None
    pinned_parts = parse_version(pinned)
    published_parts = parse_version(published)
    if pinned_parts is None or published_parts is None:
        return None

    size = max(len(pinned_parts), len(published_parts), 3)
    left = pinned_parts + (0,) * (size - len(pinned_parts))
    right = published_parts + (0,) * (size - len(published_parts))

    if right <= left:
        return "em dia"
    if right[0] > left[0]:
        return "maior"
    if right[1] > left[1]:
        return "menor"
    return "correção"


def _target_published_version(entry: Mapping[str, Any]) -> str | None:
    """Devolve a versão publicada alvo: prefere o canal estável quando existir."""
    if "erro" in entry:
        return "sem resposta"
    channel = _as_mapping(entry.get("canal"))
    if channel:
        stable = channel.get("stable")
        if isinstance(stable, str) and stable:
            return stable
        for value in channel.values():
            if isinstance(value, str) and value:
                return value
    pub = entry.get("publicado")
    return str(pub) if isinstance(pub, str) and pub else None


def _release_date_for(entry: Mapping[str, Any], target_version: str) -> date | None:
    """Procura a data da versão exata em `versoes` (comparando pelo número, não pela posição)."""
    for item in _as_list(entry.get("versoes")):
        row = _as_mapping(item)
        if row.get("versao") == target_version and isinstance(row.get("data"), str):
            try:
                return date.fromisoformat(row["data"][:10])
            except ValueError:
                return None
    return None


def evaluate_seven_days(
    entry: Mapping[str, Any],
    target_version: str | None,
    jump: str | None,
    reference_date: date | None,
) -> tuple[bool | None, int | None]:
    """Confere se a versão nova já completou 7 dias em relação à data da consulta."""
    if reference_date is None or target_version is None or jump in (None, "em dia"):
        return None, None
    release_date = _release_date_for(entry, target_version)
    if release_date is None:
        return None, None
    age_days = (reference_date - release_date).days
    return age_days >= MIN_AGE_DAYS, age_days


# ---------------------------------------------------------------- cruzamento e montagem


def _ecosystem_for_recipe(name: str, registry_by_name: Mapping[str, registro.Component]) -> str:
    component = registry_by_name.get(name)
    if component is not None:
        return component.ecosystem
    if name in {"python", "node"}:
        return "runtime"
    return "binario"


def _inherit_class(
    ecosystem: str,
    pullers: Sequence[str],
    registry_by_key: Mapping[tuple[str, str], registro.Component],
) -> str:
    classes = [
        registry_by_key[(ecosystem, puller)].klass
        for puller in pullers
        if (ecosystem, puller) in registry_by_key
    ]
    if not classes:
        return "-"
    return min(classes, key=lambda c: _CLASS_ORDER.get(c, 99))


def _parse_advisory_key(key: str) -> tuple[str, str, str] | None:
    if ":" not in key:
        return None
    ecosystem, rest = key.split(":", 1)
    if "@" not in rest:
        return None
    name, version = rest.rsplit("@", 1)
    return ecosystem, name, version


def _build_advisory_items(
    raw_items: Iterable[object],
    affected_version: str,
    triaged_ids: frozenset[str],
) -> list[AdvisoryItem]:
    items: list[AdvisoryItem] = []
    for raw in raw_items:
        data = _as_mapping(raw)
        adv_id = str(data.get("id", ""))
        if not adv_id:
            continue
        aliases = tuple(str(a) for a in _as_list(data.get("apelidos")))
        severity_raw = data.get("severidade")
        severity = str(severity_raw) if isinstance(severity_raw, str) else None
        published_on = str(data.get("publicado") or "")
        fixed_in = tuple(str(v) for v in _as_list(data.get("corrigido_em")))
        summary = str(data.get("resumo") or "")
        triaged = adv_id in triaged_ids or any(alias in triaged_ids for alias in aliases)
        items.append(
            AdvisoryItem(
                id=adv_id,
                aliases=aliases,
                severity=severity,
                published_on=published_on,
                fixed_in=fixed_in,
                summary=summary,
                affected_version=affected_version,
                triaged=triaged,
            )
        )
    return sorted(items, key=lambda item: item.id)


def analyze(root: Path, published_path: Path | None = None) -> Report:
    """Lê todas as fontes locais, cruza com o registro e com `--publicado`, sem rede."""
    warnings: list[str] = []

    reg = read_registry(root, warnings)
    registry_by_key = reg.by_key() if reg is not None else {}
    registry_by_name = {c.name: c for c in reg.components} if reg is not None else {}
    triaged_ids = frozenset(t.id for t in reg.triage) if reg is not None else frozenset[str]()

    uv_graph = read_uv_lock(root, warnings)
    pnpm_graph, pnpm_managers = read_pnpm_lock(root, warnings)
    pkg_tools, npm_declared = read_package_jsons(root, warnings)
    recipe_tools = read_recipe(root, warnings)
    actions = read_workflow_actions(root, warnings)

    snapshot: Mapping[str, Any] | None = None
    consulted_at: str | None = None
    reference_date: date | None = None
    if published_path is not None:
        snapshot = read_published_snapshot(published_path, warnings)
        if snapshot is not None:
            raw_consulted = snapshot.get("consultado_em")
            if isinstance(raw_consulted, str) and raw_consulted:
                consulted_at = raw_consulted
                try:
                    reference_date = datetime.fromisoformat(raw_consulted).date()
                except ValueError:
                    warnings.append(f"data inválida em consultado_em: {raw_consulted}")
            osv_error = snapshot.get("erro_osv")
            if isinstance(osv_error, str) and osv_error:
                warnings.append(f"OSV sem resposta: {osv_error}")

    # Consolida os componentes diretos fixados por (ecossistema, nome).
    pinned_versions: dict[tuple[str, str], list[str]] = {}
    pinned_sources: dict[tuple[str, str], list[str]] = {}

    def record(ecosystem: str, name: str, version: str, source: str) -> None:
        key = (ecosystem, name)
        versions = pinned_versions.setdefault(key, [])
        if version not in versions:
            versions.append(version)
        sources = pinned_sources.setdefault(key, [])
        if source not in sources:
            sources.append(source)

    for name, version in sorted(uv_graph.direct):
        record("pypi", name, version, "uv.lock")

    for name, version in sorted(pnpm_graph.direct):
        record("npm", name, version, "pnpm-lock.yaml")

    for name, version in sorted(pnpm_managers.items()):
        record("binario", name, version, "pnpm-lock.yaml")

    for (ecosystem, name), version in sorted(pkg_tools.items()):
        record(ecosystem, name, version, "package.json")

    # Dependências npm declaradas em package.json só entram se não vieram do pnpm-lock.yaml.
    for name, spec in sorted(npm_declared.items()):
        if ("npm", name) not in pinned_versions:
            record("npm", name, spec, "package.json")

    for name, version in sorted(recipe_tools.items()):
        ecosystem = _ecosystem_for_recipe(name, registry_by_name)
        record(ecosystem, name, version, RECIPE_PATH.as_posix())

    for name, versions in sorted(actions.items()):
        for version in versions:
            record("action", name, version, WORKFLOWS_DIR.as_posix())

    # Agrupa avisos do arquivo --publicado por (ecossistema, nome).
    advisories_by_key: dict[tuple[str, str], list[AdvisoryItem]] = {}
    if snapshot is not None:
        raw_advisories = _as_mapping(snapshot.get("avisos"))
        for adv_key, raw_list in sorted(raw_advisories.items()):
            parsed_key = _parse_advisory_key(str(adv_key))
            if parsed_key is None:
                continue
            ecosystem, name, version = parsed_key
            built = _build_advisory_items(_as_list(raw_list), version, triaged_ids)
            if built:
                advisories_by_key.setdefault((ecosystem, name), []).extend(built)

    published_components = _as_mapping(snapshot.get("componentes")) if snapshot is not None else {}

    rows: list[DependencyRow] = []

    # 1. Linhas de componentes diretos fixados.
    for (ecosystem, name), versions in sorted(pinned_versions.items()):
        pinned_str = ", ".join(versions)
        parsed_versions = [v for v in versions if parse_version(v) is not None]
        primary_pinned = (
            min(parsed_versions, key=lambda v: parse_version(v) or ())
            if parsed_versions
            else versions[0]
        )
        component = registry_by_key.get((ecosystem, name))
        klass = component.klass if component is not None else "-"
        waits = component.waits if component is not None else None

        pub_entry = _as_mapping(published_components.get(f"{ecosystem}:{name}"))
        target_pub = _target_published_version(pub_entry) if pub_entry else None
        jump = classify_jump(primary_pinned, target_pub)
        has_seven, age_days = evaluate_seven_days(pub_entry, target_pub, jump, reference_date)
        raw_eol = pub_entry.get("fim_do_suporte") if pub_entry else None
        eol = str(raw_eol) if isinstance(raw_eol, str) and raw_eol else None
        newer_cycles: list[str] = []
        if pub_entry:
            for raw_cycle in _as_list(pub_entry.get("ciclos_novos")):
                cycle = _as_mapping(raw_cycle)
                cycle_id = cycle.get("ciclo")
                latest_cycle = cycle.get("ultima")
                if isinstance(cycle_id, str) and isinstance(latest_cycle, str):
                    newer_cycles.append(f"{cycle_id} ({latest_cycle})")

        rows.append(
            DependencyRow(
                name=name,
                ecosystem=ecosystem,
                klass=klass,
                direct=True,
                pinned=pinned_str,
                sources=tuple(pinned_sources[(ecosystem, name)]),
                published=target_pub,
                jump=jump,
                has_seven_days=has_seven,
                age_days=age_days,
                pulled_by=(),
                waits=waits,
                eol=eol,
                newer_cycles=tuple(newer_cycles),
                advisories=tuple(advisories_by_key.get((ecosystem, name), ())),
            )
        )

    # 2. Dependências indiretas com avisos de segurança.
    for (ecosystem, name), adv_items in sorted(advisories_by_key.items()):
        if (ecosystem, name) in pinned_versions:
            continue
        graph = uv_graph if ecosystem == "pypi" else pnpm_graph if ecosystem == "npm" else None
        affected_version = adv_items[0].affected_version
        pullers: list[str] = []
        locked_versions: list[str] = []
        source_name = "uv.lock" if ecosystem == "pypi" else "pnpm-lock.yaml"
        if graph is not None:
            pullers = graph.pullers_of(name, affected_version)
            locked_versions = sorted({v for n, v in graph.all_nodes if n == name})

        pinned_str = ", ".join(locked_versions) if locked_versions else affected_version
        klass = _inherit_class(ecosystem, pullers, registry_by_key)

        pub_entry = _as_mapping(published_components.get(f"{ecosystem}:{name}"))
        target_pub = _target_published_version(pub_entry) if pub_entry else None
        primary_locked = locked_versions[0] if locked_versions else affected_version
        jump = classify_jump(primary_locked, target_pub)
        has_seven, age_days = evaluate_seven_days(pub_entry, target_pub, jump, reference_date)

        rows.append(
            DependencyRow(
                name=name,
                ecosystem=ecosystem,
                klass=klass,
                direct=False,
                pinned=pinned_str,
                sources=(source_name,) if locked_versions else (),
                published=target_pub,
                jump=jump,
                has_seven_days=has_seven,
                age_days=age_days,
                pulled_by=tuple(pullers),
                waits=None,
                advisories=tuple(adv_items),
            )
        )

    rows.sort(
        key=lambda row: (
            _CLASS_ORDER.get(row.klass, 99),
            row.name.casefold(),
            row.ecosystem,
        )
    )
    return Report(
        rows=tuple(rows),
        warnings=tuple(warnings),
        consulted_at=consulted_at,
        reference_date=reference_date.isoformat() if reference_date is not None else None,
    )


# ---------------------------------------------------------------- formatação em português


def _format_seven_days(row: DependencyRow) -> str:
    if row.has_seven_days is None:
        return "-"
    label = "sim" if row.has_seven_days else "não"
    if row.age_days is not None:
        return f"{label} ({row.age_days}d)"
    return label


def _pinned_set(pinned: str) -> set[str]:
    return {part.strip() for part in pinned.split(",") if part.strip()}


def _format_advisories_cell(row: DependencyRow) -> str:
    if not row.advisories:
        return "-"
    pinned_versions = _pinned_set(row.pinned)
    parts: list[str] = []
    for item in row.advisories:
        sev = item.severity or "SEM_SEV"
        tag = f"{item.id} ({sev})"
        if item.affected_version and item.affected_version not in pinned_versions:
            tag += f" [consulta @{item.affected_version}]"
        if item.triaged:
            tag += " [triado]"
        parts.append(tag)
    text = ", ".join(parts)
    if not row.direct:
        via = ", ".join(row.pulled_by) if row.pulled_by else "origem desconhecida"
        text += f" [puxado por: {via}]"
    return text


def render_table(report: Report) -> str:
    """Monta a tabela em português, determinista, com avisos de arquivos e de segurança."""
    lines: list[str] = []
    if report.consulted_at is not None:
        ref = report.reference_date or "-"
        lines.append(f"Consulta: {report.consulted_at} (data de referência: {ref})")
    else:
        lines.append("Sem --publicado: exibindo apenas o que está fixado no repositório.")

    for warning in report.warnings:
        lines.append(f"AVISO: {warning}")

    headers = ("Nome", "Classe", "Fixado", "Publicado", "Salto", "7 dias", "Avisos")
    table_rows: list[tuple[str, ...]] = []
    for row in report.rows:
        display_name = row.name if row.direct else f"{row.name} (indireta)"
        table_rows.append(
            (
                display_name,
                row.klass,
                row.pinned,
                row.published or "-",
                row.jump or "-",
                _format_seven_days(row),
                _format_advisories_cell(row),
            )
        )

    widths = [len(header) for header in headers]
    for values in table_rows:
        for index, value in enumerate(values):
            widths[index] = max(widths[index], len(value))

    def fmt_row(values: Sequence[str]) -> str:
        cells = [value.ljust(widths[i]) for i, value in enumerate(values)]
        return "| " + " | ".join(cells) + " |"

    lines.append("")
    lines.append(fmt_row(headers))
    lines.append("| " + " | ".join("-" * w for w in widths) + " |")
    if table_rows:
        for values in table_rows:
            lines.append(fmt_row(values))
    else:
        lines.append("(nenhum componente encontrado)")

    advisory_rows = [row for row in report.rows if row.advisories]
    if advisory_rows:
        lines.append("")
        lines.append("Avisos de segurança:")
        for row in advisory_rows:
            origin = (
                "direta"
                if row.direct
                else f"indireta, puxada por: {', '.join(row.pulled_by) or 'desconhecido'}"
            )
            lines.append(
                f"- {row.ecosystem}:{row.name} (fixado {row.pinned}, classe {row.klass}, {origin}):"
            )
            pinned_versions = _pinned_set(row.pinned)
            for item in row.advisories:
                sev = item.severity or "SEM_SEV"
                fixed = ", ".join(item.fixed_in) if item.fixed_in else "sem correção listada"
                triaged = " [triado]" if item.triaged else ""
                mismatch = (
                    f" [consulta @{item.affected_version}]"
                    if item.affected_version and item.affected_version not in pinned_versions
                    else ""
                )
                lines.append(
                    f"  - {item.id} ({sev}, publicado {item.published_on or '-'}, "
                    f"corrigido em {fixed}){mismatch}{triaged}: {item.summary}"
                )

    cycle_rows = [row for row in report.rows if row.eol or row.newer_cycles]
    if cycle_rows:
        lines.append("")
        lines.append("Suporte e ciclos novos:")
        for row in cycle_rows:
            details: list[str] = []
            if row.eol:
                details.append(f"fim do suporte: {row.eol}")
            if row.newer_cycles:
                details.append(f"ciclos novos: {', '.join(row.newer_cycles)}")
            lines.append(f"- {row.name} ({row.pinned}): {'; '.join(details)}")

    waiting_rows = [row for row in report.rows if row.waits]
    if waiting_rows:
        lines.append("")
        lines.append("Em espera (registro):")
        for row in waiting_rows:
            lines.append(f"- {row.name}: {row.waits}")

    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.robos.dependencias",
        description="Lista o que o repositório fixa, cruza com o publicado e mostra os avisos.",
    )
    parser.add_argument(
        "--publicado",
        type=Path,
        default=None,
        help=(
            "arquivo JSON da consulta ao publicado (formato de tests/fixtures/dependencias/LEIA.md)"
        ),
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="as_json",
        help="emite o resultado em JSON em vez da tabela em português",
    )
    parser.add_argument(
        "--raiz",
        type=Path,
        default=None,
        help="pasta raiz do repositório (padrão: diretório atual)",
    )
    args = parser.parse_args(argv)
    root = args.raiz if args.raiz is not None else Path.cwd()
    report = analyze(root, published_path=args.publicado)
    if args.as_json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(render_table(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
