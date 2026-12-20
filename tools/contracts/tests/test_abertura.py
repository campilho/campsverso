"""A prova da abertura sem a API (o plano do M37, §6; ADR-0108): os pedidos, a nota e o relatório.

A prova de verdade (`make abertura-prova`) chama os modelos e grava a fita. Enquanto ela não roda,
um modelo de mentira passa pela reunião inteira, e a nota é conferida com respostas boas e ruins."""

from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from campsverso_adapters import RecordingModel
from campsverso_ports import ModelCapabilities, ModelRequest, ModelResponse, ModelUsage
from campsverso_tools.abertura import (
    CHECKS,
    QUESTIONS_MAX,
    RESULTS,
    SLIM,
    Case,
    grade,
    items_of,
    load_cases,
    load_notes,
    load_team,
    open_project,
    passed,
    render,
)

CASES = load_cases()
SPEC: dict[str, Any] = {
    "objective": "O que muda.",
    "stories": [{"title": "Ver", "priority": 1, "criteria": ["QUANDO abro, DEVE mostrar."]}],
}


class Asks:
    """O modelo falso: cada dev pergunta o próximo item de uma lista; sem item, só fala."""

    def __init__(self, *items: str) -> None:
        self.items = list(items)
        self.requests: list[ModelRequest] = []

    @property
    def provider(self) -> str:
        return "roteiro"

    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities()

    async def count_tokens(self, request: ModelRequest) -> int:
        return 0

    async def complete(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        name = str(request.tools[0]["name"])
        given: dict[str, Any] = {
            "objetivo": "O que muda.",
            "historias": [{"titulo": "Ver", "prioridade": 1, "criterios": ["QUANDO x, DEVE y."]}],
            "fora": [],
            "em_aberto": [],
        }
        if name == "falar":
            asked = [self.items.pop(0)] if self.items else []
            given = {
                "fala": "Li o pedido.",
                "cobre": [],
                "perguntas": [
                    {
                        "item": item,
                        "pergunta": f"E {item}?",
                        "porque": "Muda.",
                        "opcoes": ["Sim", "Não"],
                        "recomendada": 2,
                    }
                    for item in asked
                ],
            }
        return ModelResponse(
            content=[{"type": "tool_use", "id": "t", "name": name, "input": given}],
            stop_reason="tool_use",
            usage=ModelUsage(10, 5),
            model=request.model,
            latency_ms=1,
        )


def _question(item: str, options: Sequence[str] = ("Sim", "Não")) -> dict[str, Any]:
    return {"item": item, "opcoes_lista": list(options), "recomendada": 1}


def test_os_quatro_pedidos_dizem_uma_parte_e_escondem_outra() -> None:
    assert [c.name for c in CASES] == ["completo", "curto", "defeito", "especificar"]
    for case in CASES:
        valid = set(items_of(case.model))
        hidden = {item for group in case.missing for item in group}
        assert set(case.says) <= valid, case.name
        assert hidden <= valid, case.name
        assert not hidden & set(case.says), case.name
        assert set(case.answers) <= hidden, case.name
        assert len(case.missing) <= QUESTIONS_MAX


def _case(name: str) -> Case:
    return next(c for c in CASES if c.name == name)


@pytest.mark.parametrize(
    ("name", "items", "failed"),
    [
        ("completo", [], []),
        ("completo", ["qualidades"], []),
        ("completo", ["qualidades", "escopo"], ["quiet", "form"]),
        ("curto", ["caminho", "dados"], []),
        ("curto", ["caminho"], ["asked"]),
        ("defeito", ["reproduzir"], []),
        ("defeito", ["nao_muda"], ["asked", "quiet"]),
        ("especificar", ["qualidades"], []),
    ],
)
def test_a_nota_sai_por_codigo(name: str, items: list[str], failed: list[str]) -> None:
    marks = grade(_case(name), [_question(i) for i in items], SPEC)
    assert [check for check, _ in CHECKS if not marks[check]] == failed
    assert bool(marks["why"]) == bool(failed)


@pytest.mark.parametrize(
    "spec", [None, {"objective": "x", "stories": []}, {**SPEC, "objective": "x" * 1001}]
)
def test_uma_especificacao_fora_do_contrato_reprova(spec: Mapping[str, Any] | None) -> None:
    assert not grade(_case("completo"), [], spec)["spec"]


def test_passa_com_tres_dos_quatro_nas_perguntas_e_todos_no_resto() -> None:
    good = {"grade": {"asked": True, "quiet": True, "form": True, "spec": True}}
    missed = {"grade": {**good["grade"], "asked": False}}
    broken = {"grade": {**good["grade"], "spec": False}}
    assert passed([good, good, good, missed])
    assert not passed([good, good, missed, missed])
    assert not passed([good, good, good, broken])
    assert not passed([good, good, good])  # faltou rodar um


async def test_a_reuniao_inteira_com_um_modelo_de_mentira() -> None:
    case, team, port = _case("curto"), load_team(), Asks("caminho", "dados")
    result = await open_project(case, team, {m.model: port for m in team.values()})
    assert all(result["grade"][name] for name, _ in CHECKS), result["grade"]["why"]
    assert [q["resposta"] for q in result["questions"]] == [
        case.answers["caminho"],
        case.answers["dados"],
    ]
    assert [s["who"] for s in result["speeches"]] == ["kenji", "livia", "tiago"]
    assert len(port.requests) == 4  # três falas e a especificação, com o modelo de cada um
    assert [r.model for r in port.requests] == [
        *(m.model for m in team.values()),
        team["tiago"].model,
    ]
    text = str(port.requests[-1].messages[0]["content"][0]["text"])
    assert case.answers["dados"] in text
    report = render({"results": [result], "date": "2026-12-20"}, CASES, load_notes())
    assert "| curto | sim | sim | sim | sim | 2 |" in report
    assert "**Não passou**" in report  # os outros três não rodaram
    assert case.answers["caminho"] in report


@pytest.mark.skipif(not RESULTS.is_file(), reason="a prova ainda não rodou (make abertura-prova)")
async def test_a_prova_gravada_passa_e_a_fita_a_reproduz() -> None:
    team = load_team()
    results: list[dict[str, Any]] = []
    for case in CASES:
        port = RecordingModel(None, SLIM, "replay")
        results.append(await open_project(case, team, {m.model: port for m in team.values()}))
    assert passed(results), [r["grade"]["why"] for r in results]
