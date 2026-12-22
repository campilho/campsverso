"""A prova dos perfis (o M38, ADR-0110) sem modelo e sem computador: o defeito plantado, as
configurações e a tabela do relatório."""

import json
from pathlib import Path

import pytest

from campsverso_testkit import perfis

REPO = Path(__file__).resolve().parents[2]


def test_o_defeito_entra_uma_vez_no_codigo_de_hoje() -> None:
    text = (REPO / perfis.LINE).read_text(encoding="utf-8")
    bad = perfis.planted(text, perfis.CONSERTO.plant[perfis.LINE])
    assert bad != text
    assert "    local = _aware(now)\n    today = local.replace(" in bad
    with pytest.raises(ValueError, match="uma vez só"):
        perfis.planted(bad, perfis.CONSERTO.plant[perfis.LINE])


def test_as_configuracoes_e_os_pedidos() -> None:
    assert len({c.label for c in perfis.CONFIGS}) == len(perfis.CONFIGS)
    assert [c.number for c in perfis.CONFIGS] == list(range(1, len(perfis.CONFIGS) + 1))
    assert {c.harness for c in perfis.CONFIGS} == {"claude_code", "codex", "antigravity"}
    assert list(perfis.TICKETS) == ["robo", "tela", "conserto", "texto"]
    assert perfis.CONSERTO.task.untouched == ("services/phone/tests/test_line.py",)
    assert perfis.TELA.hidden_path.startswith("apps/ui/src/")


def _result(config: int, ticket: str, **changes: object) -> dict[str, object]:
    base: dict[str, object] = {
        "ticket": ticket,
        "config": config,
        "done": True,
        "reason": "pronto",
        "tests_pass": True,
        "hidden_pass": True,
        "graves": 0,
        "shop_review": [],
        "touched": [],
        "passed": True,
        "cost_usd": 0.5,
        "review_usd": 0.05,
        "seconds": 120.0,
        "turns": 10,
        "added": 30,
        "removed": 2,
    }
    return base | changes


def test_a_tabela_soma_por_configuracao_e_diz_por_que_nao_passou() -> None:
    results = [
        _result(1, "robo"),
        _result(1, "tela", passed=False, hidden_pass=False),
        _result(9, "robo", passed=False, done=False, reason="teto", graves=1),
    ]
    text = perfis.table(results)
    lines = text.splitlines()
    one = next(line for line in lines if line.startswith("| 1 |"))
    assert "| sim | não (escondido) | — | — |" in one
    assert "| 1 de 2 | US$ 1,10 | 4,0 min | 20 | 64 |" in one
    nine = next(line for line in lines if line.startswith("| 9 |"))
    assert "não (teto, 1 grave)" in nine
    assert not any(line.startswith("| 2 |") for line in lines)
    assert "**Total:** 3 sessões, US$ 1,65, dos quais US$ 0,15 do revisor." in text


def test_o_relatorio_troca_so_a_tabela(tmp_path: Path) -> None:
    folder = tmp_path / "prova"
    (folder / "robo-1-x").mkdir(parents=True)
    (folder / "robo-1-x" / "resultado.json").write_text(json.dumps(_result(1, "robo")))
    target = tmp_path / "relatorio.md"
    target.write_text(f"# Antes\n\n{perfis.BEGIN}\nvelha\n{perfis.END}\n\nDepois.\n")
    perfis.write_report(folder, target)
    text = target.read_text()
    assert text.startswith("# Antes")
    assert text.endswith("Depois.\n")
    assert "velha" not in text
    assert "| 1 | Claude Code | claude-opus-5-6 | medium | sim |" in text
