"""A consulta ao publicado, contra respostas gravadas: o teste nunca vai à rede (ADR-0102)."""

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from tools.dependencias import consulta
from tools.dependencias.registro import Registry

ROOT = Path(__file__).resolve().parents[3]


def _registry(*components: dict[str, Any]) -> Registry:
    return Registry.model_validate({"componentes": list(components)})


def _component(name: str, ecosystem: str, source: dict[str, str] | None) -> dict[str, Any]:
    item: dict[str, Any] = {
        "nome": name,
        "ecossistema": ecosystem,
        "classe": "B",
        "papel": "teste",
        "fixado_em": [],
    }
    if source is not None:
        item["consulta"] = source
    return item


class Recorded:
    """Um `fetch` com as respostas por endereço; guarda o que foi pedido."""

    def __init__(self, answers: dict[str, Any]) -> None:
        self.answers = answers
        self.asked: list[tuple[str, Any]] = []

    def __call__(self, url: str, body: bytes | None) -> Any:
        self.asked.append((url, None if body is None else json.loads(body)))
        answer = self.answers[url]
        if isinstance(answer, Exception):
            raise answer
        return answer


PYPI = {
    "info": {"version": "2.0.0"},
    "releases": {
        "1.0.0": [{"upload_time_iso_8601": "2026-10-01T10:00:00Z"}],
        "2.0.0": [{"upload_time_iso_8601": "2026-12-01T10:00:00Z"}],
        "2.1.0rc1": [{"upload_time_iso_8601": "2026-12-05T10:00:00Z"}],
        "1.9.0": [{"upload_time_iso_8601": "2026-11-01T10:00:00Z", "yanked": True}],
    },
}
NPM: dict[str, Any] = {
    "dist-tags": {"latest": "2.1.337", "stable": "2.1.332"},
    "versions": {"2.1.332": {}, "2.1.337": {}, "2.2.0-beta.1": {}},
    "time": {
        "2.1.332": "2026-11-27T00:00:00Z",
        "2.1.337": "2026-12-04T00:00:00Z",
        "2.2.0-beta.1": "2026-12-06T00:00:00Z",
    },
}


def _release(tag: str, published: str, prerelease: bool = False) -> dict[str, Any]:
    return {"tag_name": tag, "prerelease": prerelease, "draft": False, "published_at": published}


def _cycle(cycle: str, latest: str, released: str, eol: str) -> dict[str, str]:
    return {
        "cycle": cycle,
        "latest": latest,
        "latestReleaseDate": "2026-11-30",
        "releaseDate": released,
        "eol": eol,
    }


RELEASES = [
    _release("rust-v0.175.0-alpha.1", "2026-12-06T00:00:00Z", prerelease=True),
    _release("rust-v0.174.0", "2026-12-04T00:00:00Z"),
    _release("rust-v0.171.0", "2026-11-20T00:00:00Z"),
]
EOL = [
    _cycle("26", "26.14.0", "2026-05-05", "2029-04-30"),
    _cycle("24", "24.23.0", "2025-05-06", "2028-04-30"),
    _cycle("22", "22.30.0", "2024-04-24", "2027-04-30"),
]


def test_o_pypi_sem_previas_nem_versoes_retiradas() -> None:
    fetch = Recorded({"https://pypi.org/pypi/x/json": PYPI})
    answer = consulta.published(
        _registry(_component("x", "pypi", {"pypi": "x"})).components[0], fetch
    )
    assert answer == {
        "publicado": "2.0.0",
        "versoes": [
            {"versao": "2.0.0", "data": "2026-12-01"},
            {"versao": "1.0.0", "data": "2026-10-01"},
        ],
    }


def test_o_npm_com_o_canal_do_fornecedor() -> None:
    url = "https://registry.npmjs.org/@anthropic-ai%2Fclaude-code"
    component = _component(
        "claude-code", "binario", {"npm": "@anthropic-ai/claude-code", "canal": "stable"}
    )
    answer = consulta.published(_registry(component).components[0], Recorded({url: NPM}))
    assert answer is not None
    assert answer["publicado"] == "2.1.337"
    assert answer["canal"] == {"stable": "2.1.332"}
    assert [v["versao"] for v in answer["versoes"]] == ["2.1.337", "2.1.332"]


def test_as_releases_do_github_pela_etiqueta_sem_previas() -> None:
    url = "https://api.github.com/repos/openai/codex/releases?per_page=30&page=1"
    component = _component(
        "codex", "binario", {"github": "openai/codex", "etiqueta": "rust-v{versao}"}
    )
    answer = consulta.published(_registry(component).components[0], Recorded({url: RELEASES}))
    assert answer == {
        "publicado": "0.174.0",
        "versoes": [
            {"versao": "0.174.0", "data": "2026-12-04"},
            {"versao": "0.171.0", "data": "2026-11-20"},
        ],
    }


def test_o_ciclo_do_node_e_os_ciclos_novos() -> None:
    url = "https://endoflife.date/api/nodejs.json"
    component = _component("node", "runtime", {"endoflife": "nodejs", "ciclo": "24"})
    answer = consulta.published(_registry(component).components[0], Recorded({url: EOL}))
    assert answer is not None
    assert answer["publicado"] == "24.23.0"
    assert answer["fim_do_suporte"] == "2028-04-30"
    assert answer["ciclos_novos"] == [{"ciclo": "26", "ultima": "26.14.0", "data": "2026-05-05"}]


def test_sem_resposta_vira_erro_e_sem_consulta_fica_de_fora() -> None:
    fetch = Recorded({"https://pypi.org/pypi/x/json": TimeoutError("lento")})
    registry = _registry(_component("x", "pypi", {"pypi": "x"}), _component("agy", "binario", None))
    assert consulta.published(registry.components[0], fetch) == {"erro": "TimeoutError: lento"}
    assert consulta.published(registry.components[1], fetch) is None


def test_os_avisos_num_lote_e_o_detalhe_de_cada_um() -> None:
    fetch = Recorded(
        {
            "https://api.osv.dev/v1/querybatch": {
                "results": [{}, {"vulns": [{"id": "GHSA-b"}, {"id": "GHSA-a"}]}]
            },
            "https://api.osv.dev/v1/vulns/GHSA-a": {
                "aliases": ["CVE-2"],
                "database_specific": {"severity": "HIGH"},
                "published": "2026-12-01T00:00:00Z",
                "affected": [{"ranges": [{"events": [{"introduced": "0"}, {"fixed": "7.1.1"}]}]}],
                "summary": "uma falha",
            },
            "https://api.osv.dev/v1/vulns/GHSA-b": {"summary": "outra"},
        }
    )
    found = consulta.advisories([("jinja2", "3.1.6")], [("cross-spawn", "7.0.6")], fetch)
    assert fetch.asked[0][1] == {
        "queries": [
            {"package": {"ecosystem": "PyPI", "name": "jinja2"}, "version": "3.1.6"},
            {"package": {"ecosystem": "npm", "name": "cross-spawn"}, "version": "7.0.6"},
        ]
    }
    assert list(found) == ["npm:cross-spawn@7.0.6"]
    assert [a["id"] for a in found["npm:cross-spawn@7.0.6"]] == ["GHSA-a", "GHSA-b"]
    assert found["npm:cross-spawn@7.0.6"][0] == {
        "id": "GHSA-a",
        "apelidos": ["CVE-2"],
        "severidade": "HIGH",
        "publicado": "2026-12-01",
        "corrigido_em": ["7.1.1"],
        "resumo": "uma falha",
    }


def test_as_travas_do_repositorio() -> None:
    python = dict(consulta.locked_python(ROOT))
    npm = dict(consulta.locked_npm(ROOT))
    assert "anthropic" in python
    assert not any(name.startswith("campsverso") for name in python)
    assert "eslint" in npm  # o segundo documento
    assert "pnpm" in npm  # o primeiro documento, o do pnpm 12
    assert "@campsverso/contracts" not in npm


def test_a_consulta_inteira_e_o_estrito(tmp_path: Path) -> None:
    (tmp_path / "uv.lock").write_text(
        'version = 1\n[[package]]\nname = "x"\nversion = "1.0.0"\n'
        '[[package]]\nname = "campsverso-kernel"\nversion = "0.1.0"\n'
    )
    (tmp_path / "pnpm-lock.yaml").write_text("---\npackages: {}\n---\npackages:\n  a@1.0.0: {}\n")
    fetch = Recorded(
        {
            "https://pypi.org/pypi/x/json": PYPI,
            "https://api.osv.dev/v1/querybatch": {"results": [{}, {"vulns": [{"id": "GHSA-a"}]}]},
            "https://api.osv.dev/v1/vulns/GHSA-a": {"database_specific": {"severity": "CRITICAL"}},
        }
    )
    now = datetime(2026, 12, 7, 23, 0, tzinfo=UTC)
    registry = _registry(_component("x", "pypi", {"pypi": "x"}))
    snapshot = consulta.consult(registry, fetch, now, tmp_path)
    assert snapshot["formato"] == 1
    assert snapshot["consultado_em"] == "2026-12-07T23:00:00+00:00"
    assert list(snapshot["componentes"]) == ["pypi:x"]
    assert list(snapshot["avisos"]) == ["npm:a@1.0.0"]
    assert consulta.untriaged_serious(snapshot, []) == ["npm:a@1.0.0 GHSA-a (CRITICAL)"]
    assert consulta.untriaged_serious(snapshot, ["GHSA-a"]) == []


def test_o_exemplo_do_formato_e_uma_consulta_valida() -> None:
    example = json.loads((ROOT / "tests/fixtures/dependencias/publicado.json").read_text())
    assert example["formato"] == consulta.FORMAT
    datetime.fromisoformat(example["consultado_em"])
    for key, value in example["componentes"].items():
        assert ":" in key
        assert {"publicado", "versoes"} <= set(value) or "erro" in value
    for key, items in example["avisos"].items():
        assert "@" in key
        for item in items:
            assert set(item) == {
                "id",
                "apelidos",
                "severidade",
                "publicado",
                "corrigido_em",
                "resumo",
            }


@pytest.mark.parametrize("url", ["http://pypi.org/x", "file:///etc/passwd"])
def test_o_cliente_so_aceita_https(url: str) -> None:
    with pytest.raises(ValueError, match="só HTTPS"):
        consulta.fetch_json(url)
