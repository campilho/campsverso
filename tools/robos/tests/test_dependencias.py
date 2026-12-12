"""O relatório da CLI sobre um clone pequeno, com uma consulta de data fixa."""

import json
from pathlib import Path

import pytest

from tools.robos import dependencias


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(tmp_path)
    files = {
        "uv.lock": """
[[package]]
name = "motor"
version = "1.0.9"
dependencies = [{name = "folha"}]
[[package]]
name = "folha"
version = "0.2.0"
""",
        "pnpm-lock.yaml": """
---
packages:
  pnpm@12.1.0: {}
---
snapshots:
  '@org/tela@2.3.0(par@1.0.0)':
    dependencies: {meio: 1.0.0}
  meio@1.0.0:
    optionalDependencies: {folha: 0.2.0}
  folha@0.2.0: {}
  folha@0.3.0: {}
""",
        "package.json": '{"devEngines":{"runtime":{"name":"node","version":"24.1.0"}}}',
        "pnpm-workspace.yaml": "packages: [apps/*]",
        "apps/ui/package.json": '{"dependencies":{"fonte":"3.0.0"}}',
        "tools/computador/receita.yaml": "instalar: {codex: '4.0.0'}",
        ".github/workflows/ci.yaml": "steps:\n  - uses: actions/checkout@abcdef # v6.1.2",
        "tools/dependencias/registro.yaml": """
componentes:
  - {nome: motor, ecossistema: pypi, classe: B, papel: teste, fixado_em: [uv.lock]}
  - {nome: '@org/tela', ecossistema: npm, classe: C, papel: teste, fixado_em: [pnpm-lock.yaml]}
""",
    }
    for file, content in files.items():
        path = tmp_path / file
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(content)
    return tmp_path


def test_sources_without_snapshot(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert dependencias.main(["--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert {(r["nome"], r["fixado"]) for r in rows} >= {
        ("motor", "1.0.9"),
        ("pnpm", "12.1.0"),
        ("@org/tela", "2.3.0"),
        ("node", "24.1.0"),
        ("fonte", "3.0.0"),
        ("codex", "4.0.0"),
        ("actions/checkout", "6.1.2"),
    }
    assert all(r["publicado"] == r["7 dias"] == "—" for r in rows)


def test_join_by_locked_version_and_snapshot_date(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def release(version: str, day: str) -> dict[str, object]:
        return {
            "publicado": version,
            "versoes": [{"versao": "0.1", "data": "2020-01-01"}, {"versao": version, "data": day}],
        }

    query = repo / "consulta.json"
    query.write_text(
        json.dumps(
            {
                "formato": 1,
                "consultado_em": "2020-01-10T23:30:00-03:00",
                "componentes": {
                    "pypi:motor": release("1.0.10", "2020-01-03"),
                    "npm:@org/tela": release("2.10.0", "2020-01-04"),
                    "binario:codex": release("5.0.0", "2020-01-01"),
                    "runtime:node": {"erro": "falha na consulta"},
                },
                "avisos": {"npm:folha@0.2.0": [{"id": "GHSA-teste", "severidade": "HIGH"}]},
            }
        )
    )
    args = ["--publicado", str(query), "--json"]
    assert dependencias.main(args) == 0
    output = capsys.readouterr().out
    assert dependencias.main(args) == 0
    assert capsys.readouterr().out == output
    rows = {(r["ecossistema"], r["nome"], r["fixado"]): r for r in json.loads(output)}
    motor = rows["pypi", "motor", "1.0.9"]
    assert (motor["salto"], motor["7 dias"]) == ("correção", "sim")
    screen = rows["npm", "@org/tela", "2.3.0"]
    assert (screen["salto"], screen["7 dias"]) == ("menor", "não")
    assert rows["binario", "codex", "4.0.0"]["salto"] == "maior"
    assert "sem resposta" in rows["runtime", "node", "24.1.0"]["avisos"]
    leaf = rows["npm", "folha", "0.2.0"]
    assert (leaf["classe"], leaf["puxado por"], leaf["avisos"]) == (
        "C",
        "meio@1.0.0",
        "GHSA-teste (HIGH)",
    )
    assert rows["npm", "folha", "0.3.0"]["avisos"] == "—"
    other = rows["pypi", "folha", "0.2.0"]
    assert (other["classe"], other["puxado por"], other["avisos"]) == ("B", "motor@1.0.9", "—")


def test_missing_file_adds_warning_row(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / "uv.lock").unlink()
    assert dependencias.main(["--publicado", "ausente.json"]) == 0
    lines = capsys.readouterr().out.splitlines()
    for name in ("uv.lock", "ausente.json"):
        assert any(line.startswith(name + " |") and "arquivo ausente" in line for line in lines)
    assert any(line.startswith("codex |") and "4.0.0" in line for line in lines)
