"""A consulta ao que foi publicado (ADR-0102, decisão 1): a parte do `make dependencias` que vai à
rede. O robô `dependencias`, do escritório, roda sem rede no computador do dev e lê o arquivo que
esta consulta grava.

Lê o registro (`registro.yaml`) e as duas travas, e pergunta:
- ao PyPI e ao npm, a versão de cada componente e as datas;
- às releases do GitHub, a dos programas e das actions;
- ao endoflife.date, a do Node e a do Python;
- à OSV, num lote só, os avisos de cada pacote travado, direto ou indireto.

Grava `data/dependencias/AAAA-MM-DD.json`, no formato de `tests/fixtures/dependencias/LEIA.md`.
Não troca nada, não pede chave e só usa a biblioteca padrão para a rede.

    uv run python -m tools.dependencias.consulta [--saida ARQ]
    uv run python -m tools.dependencias.consulta --estrito ARQ   # 1 se houver um aviso alto ou
                                                                 # crítico sem triagem
"""

import argparse
import json
import re
import sys
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast
from urllib.parse import quote

import yaml

from tools.dependencias.registro import Component, Registry, load

ROOT = Path(__file__).resolve().parents[2]
FORMAT = 1
KEEP_VERSIONS = 40  # as versões mais novas de cada componente, para a regra dos 7 dias
SERIOUS = {"HIGH", "CRITICAL"}

Fetch = Callable[[str, bytes | None], Any]
"""Um GET (sem corpo) ou um POST (com corpo JSON) que devolve o JSON da resposta."""


def fetch_json(url: str, body: bytes | None = None) -> Any:
    """O cliente de verdade: só HTTPS, para os endereços fixos deste módulo."""
    if not url.startswith("https://"):
        raise ValueError(f"só HTTPS: {url}")
    request = urllib.request.Request(  # noqa: S310 — só HTTPS, conferido acima
        url,
        data=body,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "campsverso-dependencias/1",
        },
        method="POST" if body is not None else "GET",
    )
    for attempt in range(3):  # o GitHub dá 504 às vezes na lista grande do Codex
        try:
            with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == 2:
                raise
        except TimeoutError, urllib.error.URLError:
            if attempt == 2:
                raise
    raise AssertionError("inalcançável")


# ---------------------------------------------------------------- o que está travado


def locked_python(root: Path = ROOT) -> list[tuple[str, str]]:
    """Os pacotes de fora do `uv.lock`, com a versão travada."""
    with (root / "uv.lock").open("rb") as stream:
        packages = tomllib.load(stream)["package"]
    return sorted(
        (p["name"], p["version"])
        for p in packages
        if "version" in p and not p["name"].startswith("campsverso")
    )


_NPM_KEY = re.compile(r"^(@?[^@/]+(?:/[^@]+)?)@([^()]+)")


def locked_npm(root: Path = ROOT) -> list[tuple[str, str]]:
    """Os pacotes do `pnpm-lock.yaml` (os dois documentos do pnpm 12), com a versão travada."""
    found: set[tuple[str, str]] = set()
    for document in yaml.safe_load_all((root / "pnpm-lock.yaml").read_text()):
        body = cast(Mapping[str, Any], document or {})
        packages = cast(Mapping[str, object], body.get("packages") or {})
        for key in packages:
            match = _NPM_KEY.match(str(key))
            if match and not match.group(2).startswith(("link:", "file:", "runtime:")):
                found.add((match.group(1), match.group(2)))
    return sorted(found)


# ---------------------------------------------------------------- o publicado


def _stable(version: str) -> bool:
    """Sem as prévias: nada de letras (rc, b, dev, alpha) nem sufixo com hífen."""
    return re.fullmatch(r"\d+(\.\d+)*", version) is not None


def _newest(versions: Iterable[tuple[str, str]]) -> list[dict[str, str]]:
    ordered = sorted(versions, key=lambda item: item[1], reverse=True)
    return [{"versao": v, "data": d} for v, d in ordered[:KEEP_VERSIONS]]


def _pypi(fetch: Fetch, name: str) -> dict[str, Any]:
    data = fetch(f"https://pypi.org/pypi/{quote(name)}/json", None)
    versions: list[tuple[str, str]] = []
    for version, files in data["releases"].items():
        alive = [f for f in files if not f.get("yanked")]
        if alive and _stable(version):
            versions.append((version, min(f["upload_time_iso_8601"][:10] for f in alive)))
    latest = data["info"]["version"]
    return {"publicado": latest, "versoes": _newest(versions)}


def _npm(fetch: Fetch, name: str, channel: str | None) -> dict[str, Any]:
    data = fetch(f"https://registry.npmjs.org/{quote(name, safe='@')}", None)
    times: Mapping[str, str] = data.get("time", {})
    versions = [(v, times[v][:10]) for v in data.get("versions", {}) if _stable(v) and v in times]
    tags: Mapping[str, str] = data.get("dist-tags", {})
    answer: dict[str, Any] = {"publicado": tags.get("latest"), "versoes": _newest(versions)}
    if channel:
        answer["canal"] = {channel: tags.get(channel)}
    return answer


def _github(fetch: Fetch, repository: str, tag: str) -> dict[str, Any]:
    pattern = re.compile("^" + re.escape(tag).replace(re.escape("{versao}"), r"(.+)") + "$")
    releases: list[dict[str, Any]] = []
    for page in range(1, 5):  # de 30 em 30: a lista de 100 do Codex, cheia de prévias, dá 504
        found = fetch(
            f"https://api.github.com/repos/{repository}/releases?per_page=30&page={page}", None
        )
        releases += found
        stable = [r for r in releases if pattern.match(r["tag_name"]) and not r["prerelease"]]
        if len(found) < 30 or len(stable) >= 10:
            break
    versions: list[tuple[str, str]] = []
    for release in releases:
        match = pattern.match(release["tag_name"])
        if match and not release["prerelease"] and not release["draft"]:
            version = match.group(1).lstrip("v")
            if _stable(version):
                versions.append((version, release["published_at"][:10]))
    newest = _newest(versions)
    return {"publicado": newest[0]["versao"] if newest else None, "versoes": newest}


def _endoflife(fetch: Fetch, product: str, cycle: str) -> dict[str, Any]:
    cycles = fetch(f"https://endoflife.date/api/{quote(product)}.json", None)
    ours = next(c for c in cycles if str(c["cycle"]) == cycle)
    return {
        "publicado": ours["latest"],
        "versoes": [{"versao": ours["latest"], "data": ours["latestReleaseDate"]}],
        "fim_do_suporte": ours.get("eol"),
        "ciclos_novos": [
            {"ciclo": str(c["cycle"]), "ultima": c["latest"], "data": c["releaseDate"]}
            for c in cycles
            if _cycle_key(str(c["cycle"])) > _cycle_key(cycle)
        ],
    }


def _cycle_key(cycle: str) -> tuple[int, ...]:
    return tuple(int(part) for part in cycle.split(".") if part.isdigit())


def published(component: Component, fetch: Fetch) -> dict[str, Any] | None:
    """O que foi publicado de um componente, ou None se o registro não diz de onde ler."""
    source = component.source
    if source is None:
        return None
    try:
        if source.pypi:
            return _pypi(fetch, source.pypi)
        if source.npm:
            return _npm(fetch, source.npm, source.canal)
        if source.github and source.etiqueta:
            return _github(fetch, source.github, source.etiqueta)
        if source.endoflife and source.ciclo:
            return _endoflife(fetch, source.endoflife, source.ciclo)
    except Exception as error:  # a consulta segue: o erro vira uma linha no arquivo
        return {"erro": f"{type(error).__name__}: {error}"[:300]}
    return None


# ---------------------------------------------------------------- os avisos


def advisories(
    python: Iterable[tuple[str, str]], npm: Iterable[tuple[str, str]], fetch: Fetch
) -> dict[str, list[dict[str, Any]]]:
    """Os avisos da OSV para cada pacote travado, pela chave `ecossistema:nome@versao`."""
    asked = [("pypi", "PyPI", n, v) for n, v in python] + [("npm", "npm", n, v) for n, v in npm]
    body = {
        "queries": [{"package": {"ecosystem": e, "name": n}, "version": v} for _, e, n, v in asked]
    }
    results = fetch("https://api.osv.dev/v1/querybatch", json.dumps(body).encode())["results"]
    hits: dict[str, list[str]] = {}
    for (prefix, _, name, version), result in zip(asked, results, strict=True):
        ids = sorted(v["id"] for v in result.get("vulns", []))
        if ids:
            hits[f"{prefix}:{name}@{version}"] = ids

    def detail(vuln_id: str) -> dict[str, Any]:
        vuln = fetch(f"https://api.osv.dev/v1/vulns/{quote(vuln_id)}", None)
        fixed = sorted(
            {
                event["fixed"]
                for affected in vuln.get("affected", [])
                for ranges in affected.get("ranges", [])
                for event in ranges.get("events", [])
                if "fixed" in event
            }
        )
        return {
            "id": vuln_id,
            "apelidos": sorted(vuln.get("aliases", [])),
            "severidade": cast(Mapping[str, Any], vuln.get("database_specific") or {}).get(
                "severity"
            ),
            "publicado": (vuln.get("published") or "")[:10],
            "corrigido_em": fixed,
            "resumo": (vuln.get("summary") or "")[:200],
        }

    unique = sorted({i for ids in hits.values() for i in ids})
    with ThreadPoolExecutor(8) as pool:
        details = dict(zip(unique, pool.map(detail, unique), strict=True))
    return {key: [details[i] for i in ids] for key, ids in sorted(hits.items())}


# ---------------------------------------------------------------- a consulta inteira


def consult(registry: Registry, fetch: Fetch, now: datetime, root: Path = ROOT) -> dict[str, Any]:
    def one(component: Component) -> tuple[Component, dict[str, Any] | None]:
        return component, published(component, fetch)

    with ThreadPoolExecutor(8) as pool:
        found = list(pool.map(one, registry.components))
    components = {f"{c.ecosystem}:{c.name}": answer for c, answer in found if answer is not None}
    try:
        warnings = advisories(locked_python(root), locked_npm(root), fetch)
        osv_error = None
    except Exception as error:
        warnings, osv_error = {}, f"{type(error).__name__}: {error}"[:300]
    snapshot: dict[str, Any] = {
        "formato": FORMAT,
        "consultado_em": now.isoformat(timespec="seconds"),
        "componentes": dict(sorted(components.items())),
        "avisos": warnings,
    }
    if osv_error:
        snapshot["erro_osv"] = osv_error
    return snapshot


def untriaged_serious(snapshot: Mapping[str, Any], accepted: Iterable[str]) -> list[str]:
    """Os avisos altos ou críticos que a triagem do registro ainda não aceitou."""
    known = set(accepted)
    return sorted(
        f"{key} {advisory['id']} ({advisory['severidade']})"
        for key, items in snapshot.get("avisos", {}).items()
        for advisory in items
        if advisory.get("severidade") in SERIOUS
        and advisory["id"] not in known
        and not known.intersection(advisory.get("apelidos", []))
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="A consulta ao que foi publicado (ADR-0102).")
    parser.add_argument("--saida", type=Path, help="o arquivo (padrão: data/dependencias/<dia>)")
    parser.add_argument("--estrito", type=Path, help="só confere uma consulta já gravada")
    args = parser.parse_args(argv)
    registry = load()
    if args.estrito:
        snapshot = json.loads(args.estrito.read_text())
        open_ones = untriaged_serious(snapshot, (t.id for t in registry.triage))
        for line in open_ones:
            print(f"aviso sem triagem: {line}")
        return 1 if open_ones else 0
    now = datetime.now(UTC).astimezone()
    snapshot = consult(registry, fetch_json, now)
    target = args.saida or ROOT / "data" / "dependencias" / f"{now.date().isoformat()}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(snapshot, ensure_ascii=False, indent=1) + "\n")
    failed = sorted(k for k, v in snapshot["componentes"].items() if "erro" in v)
    print(
        f"{len(snapshot['componentes'])} componentes, "
        f"{sum(len(v) for v in snapshot['avisos'].values())} avisos em "
        f"{len(snapshot['avisos'])} pacotes travados; {target}"
    )
    for key in failed:
        print(f"sem resposta: {key}: {snapshot['componentes'][key]['erro']}", file=sys.stderr)
    if "erro_osv" in snapshot:
        print(f"a OSV não respondeu: {snapshot['erro_osv']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
