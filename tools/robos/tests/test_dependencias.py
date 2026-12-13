"""Testes do robô `dependencias` com arquivos pequenos e sem rede."""

import json
from pathlib import Path

import pytest

from tools.robos import dependencias

UV_LOCK = """version = 1

[[package]]
name = "campsverso"
version = "0.1.0"
source = { virtual = "." }
dependencies = [{ name = "anthropic" }, { name = "fastapi" }, { name = "pydantic" }]

[[package]]
name = "anthropic"
version = "1.15.0"

[[package]]
name = "fastapi"
version = "0.165.1"

[[package]]
name = "pydantic"
version = "2.14.2"
dependencies = [{ name = "typing-extensions" }]

[[package]]
name = "typing-extensions"
version = "4.15.0"
"""

PNPM_LOCK = """---
lockfileVersion: '9.0'
importers:
  .:
    packageManagerDependencies:
      pnpm: {specifier: 12.27.0, version: 12.27.0}
packages:
  pnpm@12.27.0: {}
---
lockfileVersion: '9.0'
importers:
  .:
    devDependencies:
      eslint: {specifier: ^10.12.0, version: 10.12.0(supports-color@7.2.0)}
  apps/ui:
    dependencies:
      '@campsverso/contracts': {specifier: 'workspace:*', version: link:../../packages/contracts-ts}
      phaser: {specifier: 4.2.1, version: 4.2.1}
packages:
  eslint@10.12.0: {}
  cross-spawn@7.0.6: {}
  phaser@4.2.1: {}
snapshots:
  eslint@10.12.0(supports-color@7.2.0):
    dependencies:
      cross-spawn: 7.0.6
  cross-spawn@7.0.6: {}
  phaser@4.2.1: {}
"""

PACKAGE_JSON = json.dumps(
    {
        "name": "campsverso",
        "packageManager": "pnpm@12.27.0",
        "devEngines": {"runtime": {"name": "node", "version": "24.21.0"}},
        "devDependencies": {"eslint": "^10.12.0"},
    }
)

RECIPE_YAML = """instalar:
  python: '3.14'
  node: '24.21.0'
  pnpm: '12.27.0'
  claude-code: '2.1.330'
  codex: '0.171.0'
copiar: []
excluir: []
"""

WORKFLOW_YML = """name: check
jobs:
  check:
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v6.1.0
"""

REGISTRY_YAML = """componentes:
  - {nome: claude-code, ecossistema: binario, classe: A, papel: cli, fixado_em: []}
  - {nome: codex, ecossistema: binario, classe: A, papel: codex, fixado_em: []}
  - {nome: anthropic, ecossistema: pypi, classe: B, papel: sdk, fixado_em: []}
  - {nome: fastapi, ecossistema: pypi, classe: B, papel: gateway, fixado_em: []}
  - {nome: pydantic, ecossistema: pypi, classe: B, papel: modelos, fixado_em: []}
  - {nome: phaser, ecossistema: npm, classe: B, papel: tela, fixado_em: []}
  - {nome: node, ecossistema: runtime, classe: B, papel: node, fixado_em: []}
  - {nome: python, ecossistema: runtime, classe: B, papel: python, fixado_em: []}
  - {nome: pnpm, ecossistema: binario, classe: C, papel: pnpm, fixado_em: []}
  - {nome: eslint, ecossistema: npm, classe: C, papel: lint, fixado_em: []}
  - {nome: actions/checkout, ecossistema: action, classe: C, papel: ci, fixado_em: []}
triagem: []
"""

PUBLISHED = {
    "formato": 1,
    "consultado_em": "2026-12-07T23:04:44-03:00",
    "componentes": {
        "pypi:anthropic": {
            "publicado": "2.18.0",
            "versoes": [{"versao": "2.18.0", "data": "2026-12-07"}],
        },
        "pypi:fastapi": {
            "publicado": "0.165.2",
            "versoes": [{"versao": "0.165.2", "data": "2026-12-05"}],
        },
        "pypi:pydantic": {
            "publicado": "2.14.4",
            "versoes": [
                {"versao": "1.10.27", "data": "2026-12-06"},
                {"versao": "2.14.4", "data": "2026-11-19"},
            ],
        },
        "npm:eslint": {
            "publicado": "10.16.0",
            "versoes": [{"versao": "10.16.0", "data": "2026-11-27"}],
        },
        "npm:phaser": {
            "publicado": "4.2.1",
            "versoes": [{"versao": "4.2.1", "data": "2026-07-09"}],
        },
        "binario:claude-code": {
            "publicado": "2.1.337",
            "versoes": [
                {"versao": "2.1.337", "data": "2026-12-04"},
                {"versao": "2.1.332", "data": "2026-11-30"},
            ],
            "canal": {"stable": "2.1.332"},
        },
        "binario:codex": {"erro": "URLError: timeout"},
        "runtime:node": {
            "publicado": "24.23.0",
            "versoes": [{"versao": "24.23.0", "data": "2026-11-30"}],
        },
        "action:actions/checkout": {
            "publicado": "7.0.1",
            "versoes": [{"versao": "7.0.1", "data": "2026-07-20"}],
        },
    },
    "avisos": {
        "npm:cross-spawn@7.0.6": [
            {
                "id": "GHSA-ghv9-86vm-4v8m",
                "apelidos": ["CVE-2026-137199"],
                "severidade": "CRITICAL",
                "publicado": "2026-12-01",
                "corrigido_em": ["6.0.7", "7.1.0"],
                "resumo": "Command injection on Windows",
            }
        ]
    },
}


def _write_repo(root: Path) -> Path:
    (root / "uv.lock").write_text(UV_LOCK, encoding="utf-8")
    (root / "pnpm-lock.yaml").write_text(PNPM_LOCK, encoding="utf-8")
    (root / "package.json").write_text(PACKAGE_JSON, encoding="utf-8")
    (root / "tools/computador").mkdir(parents=True)
    (root / "tools/computador/receita.yaml").write_text(RECIPE_YAML, encoding="utf-8")
    (root / "tools/dependencias").mkdir(parents=True)
    (root / "tools/dependencias/registro.yaml").write_text(REGISTRY_YAML, encoding="utf-8")
    (root / ".github/workflows").mkdir(parents=True)
    (root / ".github/workflows/check.yml").write_text(WORKFLOW_YML, encoding="utf-8")
    published = root / "publicado.json"
    published.write_text(json.dumps(PUBLISHED), encoding="utf-8")
    return published


def test_le_cada_fonte_e_cruza_com_publicado(tmp_path: Path) -> None:
    published = _write_repo(tmp_path)
    report = dependencias.analyze(tmp_path, published_path=published)
    assert report.warnings == ()

    by_name = {row.name: row for row in report.rows}
    # uv.lock
    assert by_name["anthropic"].pinned == "1.15.0"
    assert by_name["fastapi"].pinned == "0.165.1"
    # pnpm-lock.yaml (dois documentos: eslint/phaser no 2o e pnpm no 1o)
    assert by_name["eslint"].pinned == "10.12.0"
    assert by_name["phaser"].pinned == "4.2.1"
    assert by_name["pnpm"].pinned == "12.27.0"
    assert by_name["pnpm"].ecosystem == "binario"
    # package.json + receita.yaml
    assert by_name["node"].pinned == "24.21.0"
    assert by_name["python"].pinned == "3.14"
    assert by_name["claude-code"].pinned == "2.1.330"
    assert by_name["claude-code"].published == "2.1.332"  # usa o canal stable
    assert by_name["codex"].published == "sem resposta"
    # .github/workflows
    assert by_name["actions/checkout"].pinned == "6.1.0"
    assert by_name["actions/checkout"].published == "7.0.1"


def test_classifica_salto_correcao_menor_maior_e_em_dia() -> None:
    assert dependencias.classify_jump("0.165.1", "0.165.2") == "correção"
    assert dependencias.classify_jump("10.12.0", "10.16.0") == "menor"
    assert dependencias.classify_jump("1.15.0", "2.18.0") == "maior"
    assert dependencias.classify_jump("4.2.1", "4.2.1") == "em dia"
    assert dependencias.classify_jump("6.0.12.20260906", "6.0.12.20261122") == "correção"
    assert dependencias.classify_jump("0.171.0", "sem resposta") is None


def test_regra_dos_sete_dias_usa_data_da_consulta(tmp_path: Path) -> None:
    published = _write_repo(tmp_path)
    report = dependencias.analyze(tmp_path, published_path=published)
    by_name = {row.name: row for row in report.rows}

    # Referência: 2026-12-07
    # fastapi 0.165.2 saiu em 2026-12-05 -> 2 dias (< 7)
    assert by_name["fastapi"].jump == "correção"
    assert by_name["fastapi"].has_seven_days is False
    assert by_name["fastapi"].age_days == 2

    # pydantic 2.14.4 saiu em 2026-11-19 -> 18 dias (>= 7), mesmo com 1.10.27 na posição 0
    assert by_name["pydantic"].jump == "correção"
    assert by_name["pydantic"].has_seven_days is True
    assert by_name["pydantic"].age_days == 18

    # claude-code canal stable 2.1.332 saiu em 2026-11-30 -> exatos 7 dias (>= 7)
    assert by_name["claude-code"].has_seven_days is True
    assert by_name["claude-code"].age_days == 7

    # phaser está em dia -> sem regra dos 7 dias
    assert by_name["phaser"].jump == "em dia"
    assert by_name["phaser"].has_seven_days is None

    # Determinismo: mesma entrada produz a mesma tabela
    assert dependencias.render_table(report) == dependencias.render_table(
        dependencias.analyze(tmp_path, published_path=published)
    )


def test_aviso_em_dependencia_indireta_mostra_quem_puxa_e_herda_classe(tmp_path: Path) -> None:
    published = _write_repo(tmp_path)
    report = dependencias.analyze(tmp_path, published_path=published)
    by_name = {row.name: row for row in report.rows}

    cross_spawn = by_name["cross-spawn"]
    assert cross_spawn.direct is False
    assert cross_spawn.klass == "C"  # herdada do eslint
    assert cross_spawn.pulled_by == ("eslint",)
    assert len(cross_spawn.advisories) == 1
    assert cross_spawn.advisories[0].id == "GHSA-ghv9-86vm-4v8m"

    table = dependencias.render_table(report)
    assert "cross-spawn (indireta)" in table
    assert "puxado por: eslint" in table
    assert "GHSA-ghv9-86vm-4v8m" in table


def test_sem_publicado_lista_fixados_e_classes(tmp_path: Path) -> None:
    _write_repo(tmp_path)
    report = dependencias.analyze(tmp_path, published_path=None)

    assert report.consulted_at is None
    assert report.warnings == ()
    by_name = {row.name: row for row in report.rows}
    assert by_name["fastapi"].klass == "B"
    assert by_name["fastapi"].published is None
    assert by_name["fastapi"].jump is None
    assert "cross-spawn" not in by_name

    table = dependencias.render_table(report)
    assert "Sem --publicado" in table
    assert "fastapi" in table


def test_arquivo_que_falta_vira_linha_de_aviso(tmp_path: Path) -> None:
    # Só escreve receita.yaml; uv.lock, pnpm-lock.yaml, package.json, workflows e registro faltam.
    (tmp_path / "tools/computador").mkdir(parents=True)
    (tmp_path / "tools/computador/receita.yaml").write_text(RECIPE_YAML, encoding="utf-8")

    missing_pub = tmp_path / "nao-existe.json"
    report = dependencias.analyze(tmp_path, published_path=missing_pub)

    assert any("uv.lock" in w for w in report.warnings)
    assert any("pnpm-lock.yaml" in w for w in report.warnings)
    assert any("package.json" in w for w in report.warnings)
    assert any(".github/workflows" in w for w in report.warnings)
    assert any("registro.yaml" in w for w in report.warnings)
    assert any("nao-existe.json" in w for w in report.warnings)

    table = dependencias.render_table(report)
    assert "AVISO: arquivo ausente: uv.lock" in table
    assert "codex" in table


def test_cli_json_e_tabela(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    published = _write_repo(tmp_path)

    code = dependencias.main(["--raiz", str(tmp_path), "--publicado", str(published), "--json"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["consultado_em"] == "2026-12-07T23:04:44-03:00"
    assert payload["data_referencia"] == "2026-12-07"
    names = {item["nome"] for item in payload["componentes"]}
    assert {"anthropic", "fastapi", "eslint", "cross-spawn", "actions/checkout"} <= names

    code_table = dependencias.main(["--raiz", str(tmp_path), "--publicado", str(published)])
    assert code_table == 0
    out = capsys.readouterr().out
    assert "| Nome" in out
    assert "Avisos de segurança:" in out


def test_consulta_antiga_ciclos_e_espera(tmp_path: Path) -> None:
    published = _write_repo(tmp_path)
    # Adiciona segundo workflow com versão mais antiga da mesma action.
    (tmp_path / ".github/workflows/outro.yml").write_text(
        "jobs:\n  x:\n    steps:\n"
        "      - uses: actions/checkout@1111111111111111111111111111111111111111 # v5.1.0\n",
        encoding="utf-8",
    )
    # Atualiza registro para incluir `espera` em anthropic.
    reg_path = tmp_path / "tools/dependencias/registro.yaml"
    reg_path.write_text(
        reg_path.read_text(encoding="utf-8").replace(
            "papel: sdk, fixado_em: []}",
            'papel: sdk, fixado_em: [], espera: "aguarda modelo 2.x"}',
        ),
        encoding="utf-8",
    )
    # Atualiza publicado.json com fim_do_suporte, ciclos_novos e aviso em versão antiga.
    pub_data = json.loads(published.read_text(encoding="utf-8"))
    pub_data["componentes"]["runtime:node"]["fim_do_suporte"] = "2028-04-30"
    pub_data["componentes"]["runtime:node"]["ciclos_novos"] = [
        {"ciclo": "26", "ultima": "26.14.0", "data": "2026-05-05"}
    ]
    pub_data["avisos"]["npm:cross-spawn@7.0.5"] = pub_data["avisos"].pop("npm:cross-spawn@7.0.6")
    published.write_text(json.dumps(pub_data), encoding="utf-8")

    report = dependencias.analyze(tmp_path, published_path=published)
    by_name = {row.name: row for row in report.rows}

    assert by_name["actions/checkout"].pinned == "5.1.0, 6.1.0"
    assert by_name["actions/checkout"].jump == "maior"
    assert by_name["node"].eol == "2028-04-30"
    assert by_name["node"].newer_cycles == ("26 (26.14.0)",)
    assert by_name["anthropic"].waits == "aguarda modelo 2.x"

    table = dependencias.render_table(report)
    assert "[consulta @7.0.5]" in table
    assert "Suporte e ciclos novos:" in table
    assert "fim do suporte: 2028-04-30" in table
    assert "ciclos novos: 26 (26.14.0)" in table
    assert "Em espera (registro):" in table
    assert "aguarda modelo 2.x" in table
