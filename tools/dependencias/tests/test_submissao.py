"""O retrato das duas travas para a submissão ao GitHub (ADR-0102), com travas pequenas e falsas."""

from datetime import UTC, datetime
from pathlib import Path

from tools.dependencias import submissao

UV_LOCK = """version = 1

[[package]]
name = "campsverso"
version = "0.1.0"
source = { virtual = "." }
dependencies = [{ name = "campsverso-kernel" }]

[package.dev-dependencies]
dev = [{ name = "pytest" }]

[[package]]
name = "campsverso-kernel"
version = "0.1.0"
source = { editable = "services/kernel" }
dependencies = [{ name = "pydantic" }]

[[package]]
name = "pydantic"
version = "2.14.1"
dependencies = [{ name = "typing-extensions" }]

[[package]]
name = "typing-extensions"
version = "4.15.0"

[[package]]
name = "pytest"
version = "9.0.2"
dependencies = [{ name = "pluggy" }, { name = "typing-extensions" }]

[[package]]
name = "pluggy"
version = "1.6.0"
"""

PNPM_LOCK = """---
lockfileVersion: '9.0'
importers:
  .:
    packageManagerDependencies:
      pnpm: {specifier: 12.11.2, version: 12.11.2}
packages:
  pnpm@12.11.2: {}
---
lockfileVersion: '9.0'
importers:
  .:
    devDependencies:
      eslint: {specifier: ^10.12.0, version: 10.12.0(supports-color@7.2.0)}
      node: {specifier: runtime:24.21.0, version: runtime:24.21.0}
  apps/ui:
    dependencies:
      '@campsverso/contracts': {specifier: 'workspace:*', version: link:../../packages/contracts-ts}
      phaser: {specifier: 4.2.1, version: 4.2.1}
packages:
  eslint@10.12.0: {}
snapshots:
  eslint@10.12.0(supports-color@7.2.0):
    dependencies:
      cross-spawn: 7.0.6
  cross-spawn@7.0.6: {}
  phaser@4.2.1:
    dependencies:
      eventemitter3: 5.0.1
  eventemitter3@5.0.1: {}
"""


def _root(tmp_path: Path) -> Path:
    (tmp_path / "uv.lock").write_text(UV_LOCK)
    (tmp_path / "pnpm-lock.yaml").write_text(PNPM_LOCK)
    return tmp_path


def test_o_uv_lock_com_o_escopo_e_a_relacao(tmp_path: Path) -> None:
    found = submissao.python_graph(_root(tmp_path)).resolved(submissao.pypi_purl)
    summary = {k: (v["relationship"], v["scope"]) for k, v in found.items()}
    assert summary == {
        "pkg:pypi/pluggy@1.6.0": ("indirect", "development"),
        "pkg:pypi/pydantic@2.14.1": ("direct", "runtime"),
        "pkg:pypi/pytest@9.0.2": ("direct", "development"),
        "pkg:pypi/typing-extensions@4.15.0": ("indirect", "runtime"),  # também do que roda
    }
    assert found["pkg:pypi/pytest@9.0.2"]["dependencies"] == [
        "pkg:pypi/pluggy@1.6.0",
        "pkg:pypi/typing-extensions@4.15.0",
    ]


def test_o_pnpm_lock_nos_dois_documentos(tmp_path: Path) -> None:
    found = submissao.npm_graph(_root(tmp_path)).resolved(submissao.npm_purl)
    summary = {k: (v["relationship"], v["scope"]) for k, v in found.items()}
    assert summary == {
        "pkg:npm/cross-spawn@7.0.6": ("indirect", "development"),
        "pkg:npm/eslint@10.12.0": ("direct", "development"),
        "pkg:npm/eventemitter3@5.0.1": ("indirect", "runtime"),
        "pkg:npm/phaser@4.2.1": ("direct", "runtime"),
        "pkg:npm/pnpm@12.11.2": ("direct", "development"),  # o primeiro documento
    }


def test_o_purl_do_npm_com_escopo() -> None:
    assert submissao.npm_purl(("@eslint/js", "10.0.1")) == "pkg:npm/%40eslint/js@10.0.1"


def test_o_corpo_do_post(tmp_path: Path) -> None:
    environ = {
        "GITHUB_SHA": "a" * 40,
        "GITHUB_REF": "refs/heads/main",
        "GITHUB_WORKFLOW": "dependencias",
        "GITHUB_JOB": "submeter",
        "GITHUB_RUN_ID": "42",
    }
    body = submissao.snapshot(environ, datetime(2026, 12, 8, tzinfo=UTC), _root(tmp_path))
    assert body["job"] == {"correlator": "dependencias_submeter", "id": "42"}
    assert body["sha"] == "a" * 40
    assert body["scanned"] == "2026-12-08T00:00:00+00:00"
    assert set(body["manifests"]) == {"uv.lock", "pnpm-lock.yaml"}
    assert body["manifests"]["uv.lock"]["file"] == {"source_location": "uv.lock"}


def test_as_travas_de_verdade_viram_um_retrato() -> None:
    body = submissao.snapshot({}, datetime(2026, 12, 8, tzinfo=UTC))
    python = body["manifests"]["uv.lock"]["resolved"]
    assert python["pkg:pypi/anthropic@1.15.0"]["scope"] == "runtime"
    assert not any("campsverso" in key for key in python)
    npm = body["manifests"]["pnpm-lock.yaml"]["resolved"]
    assert any(key.startswith("pkg:npm/phaser@") for key in npm)
