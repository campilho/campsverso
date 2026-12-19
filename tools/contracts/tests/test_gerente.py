"""A prova da decisão do gerente sem a API (ADR-0106, decisão 5): os casos, a fita e o relatório.

A fita foi gravada em 19/dez com `make gerente-prova` (8 chamadas ao Fable 5.2, US$ 0,40). Se o
cartão do gerente, o texto da decisão, as ferramentas ou a mesa mudarem o que vai ao modelo, ela
deixa de bater, e é preciso gravar de novo.
"""

import pytest

from campsverso_adapters import RecordingModel
from campsverso_controller_runner.manager_desk import matters
from campsverso_tools.gerente import MODEL, SLIM, Case, decide, load_cases, load_notes, render

CASES = load_cases()


def test_os_casos_sao_quatro_entregas_dois_travados_e_dois_planos() -> None:
    assert [c.kind for c in CASES] == ["entrega"] * 4 + ["travado"] * 2 + ["plano"] * 2
    for case in CASES:
        (matter,) = matters(case.view)  # a mesa vê no quadro o assunto que o caso diz
        assert matter.kind == case.kind
        patches = [b for name, b in case.blobs.items() if name.endswith(".patch")]
        assert all(b.startswith(b"diff --git") for b in patches)
        assert len(patches) == (0 if case.kind == "plano" else 1)


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
async def test_a_decisao_reproduz_da_fita_e_bate_com_o_gabarito(case: Case) -> None:
    found = await decide(case, RecordingModel(None, SLIM, "replay"), MODEL)
    assert found["tool"] in case.tools
    assert found["right"], found["missing"]


def test_o_relatorio_tem_a_tabela_a_leitura_e_as_decisoes() -> None:
    result = {
        "case": CASES[0].name,
        "model": MODEL,
        "tool": "aceitar",
        "said": {"motivo": "Está tudo no diff."},
        "right": True,
        "cost_usd": 0.04,
        "latency_ms": 7000,
    }
    text = render({"date": "2026-12-19T12:00:00+00:00", "results": [result]}, CASES, load_notes())
    assert f"| {CASES[0].name} | aceitar | aceitar · certo · US$ 0,040 |" in text
    assert f"| {CASES[1].name} | devolver | não rodou |" in text
    assert "## A leitura à mão" in text
    assert "Está tudo no diff." in text
