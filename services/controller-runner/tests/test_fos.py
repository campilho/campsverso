"""A pergunta do dev ao FOS 9000 (o M36, ADR-0107): a linha pelo barramento, com o serviço de
mentira, os limites da sessão, e a mesma definição em todas as mãos. Os textos são inventados."""

from collections.abc import Mapping
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters import InMemoryBus, MemoryTelemetry
from campsverso_adapters.contract_validation import message_validator
from campsverso_adapters.hands_world_tools import ASK, ASK_DESCRIPTION, ASK_SCHEMA
from campsverso_controller_runner.hands import OfficeHandsWorld
from campsverso_controller_runner.knowledge import (
    PER_SESSION,
    HouseRules,
    KnowledgeLine,
    shared,
    subject,
    told,
)
from campsverso_office_mind import ask_tool
from campsverso_ports import ModelResponse, ModelUsage, ToolResult, Workspace

W = "office-campsverso-05"
CHECK = message_validator("contracts://live/knowledge.ask.v1")
PENDING: dict[str, Any] = {"question_id": "q-1", "state": "pending"}
ANSWER: dict[str, Any] = {
    **PENDING,
    "state": "answered",
    "parts": [{"text": "Até as 8h", "sources": [1, 2]}, {"text": ", sempre.", "sources": []}],
    "sources": [
        {"title": "Aviso da padaria", "place": "Entregas"},
        {"title": "Registro", "place": ""},
    ],
}


class Fos:
    """O serviço de mentira: responde o roteiro, em ordem, e guarda o que ouviu."""

    def __init__(self, *replies: Mapping[str, Any]) -> None:
        self.replies, self.heard = list(replies), list[Mapping[str, Any]]()

    async def __call__(self, _: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        assert CHECK(message) == []
        self.heard.append(message)
        return self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]


class Rig:
    def __init__(self) -> None:
        self.bus, self.now = InMemoryBus(), 0.0
        self.telemetry = MemoryTelemetry()
        self.line = KnowledgeLine(
            self.bus, W, "kenji", self.telemetry, sleep=self._sleep, monotonic=lambda: self.now
        )

    async def _sleep(self, seconds: float) -> None:
        self.now += seconds

    async def ask(self, fos: Fos | None, *, stop: bool = False) -> ToolResult:
        if fos is not None:
            await self.bus.answer(subject(W, "kenji"), fos)
        return await self.line.ask("Até que horas?", "ticket-0012", lambda: stop)


def ok(answer: Mapping[str, Any]) -> dict[str, Any]:
    return {"ok": True, "answer": dict(answer)}


async def test_a_resposta_vem_com_os_numeros_das_fontes() -> None:
    fos = Fos(ok(PENDING), ok(PENDING), ok(ANSWER))
    result = await Rig().ask(fos)
    assert (result.ok, result.summary) == (True, "FOS 9000: achou")
    assert result.text == (
        "Até as 8h [1] [2], sempre.\nFontes:\n[1] Aviso da padaria, Entregas\n[2] Registro"
    )
    assert [m["op"] for m in fos.heard] == ["question", "answer", "answer"]
    assert (fos.heard[0]["ticket_id"], fos.heard[1]["question_id"]) == ("ticket-0012", "q-1")


def test_os_avisos_da_resposta() -> None:
    warned = told({**ANSWER, "conflict": True, "unsourced": True, "hidden": 1}).text
    assert "duas fontes discordam" in warned
    assert "não cita fonte" in warned
    assert "reservado" in warned
    empty = told({**PENDING, "state": "not_found"})
    assert (empty.ok, empty.text) == (True, "Não encontrei isso no acervo.")
    capped = told({**PENDING, "state": "capped", "why": "o teto do mês foi atingido"})
    assert not capped.ok
    assert "teto do mês" in capped.text


@pytest.mark.parametrize(
    ("case", "text"),
    [
        ("down", "fora do ar"),
        ("refused", "a anterior ainda"),
        ("slow", "demorou demais"),
        ("stop", "parando"),
    ],
)
async def test_sem_resposta_o_dev_segue_sem_ele(case: str, text: str) -> None:
    refused = {"ok": False, "error": "a anterior ainda está com ele"}
    fos = None if case == "down" else Fos(refused if case == "refused" else ok(PENDING))
    result = await Rig().ask(fos, stop=case == "stop")
    assert not result.ok
    assert text in result.text


async def test_a_sessao_tem_um_limite_de_perguntas(tmp_path: Path) -> None:
    rig = Rig()
    fos = Fos(ok(ANSWER))
    await rig.bus.answer(subject(W, "kenji"), fos)

    def world(line: KnowledgeLine | None) -> OfficeHandsWorld:
        space: Any = Workspace
        return OfficeHandsWorld(
            space,
            space,
            [],
            None,
            lambda: False,
            harness="api",
            model="m",
            knowledge=line,
            ticket_id="ticket-0012",
        )

    hands = world(rig.line)
    assert hands.knows
    assert not (await hands.ask_knowledge("  ")).ok  # a vazia não conta
    for _ in range(PER_SESSION):
        assert (await hands.ask_knowledge("Até que horas?")).ok
    last = await hands.ask_knowledge("Mais uma?")
    assert (last.ok, len(fos.heard)) == (False, PER_SESSION)
    without = world(None)
    assert not without.knows
    assert not (await without.ask_knowledge("Alô?")).ok


def test_a_mesma_ferramenta_em_todas_as_maos() -> None:
    tool = ask_tool()
    assert tool is not None
    assert (tool["name"], tool["description"].strip()) == (ASK, ASK_DESCRIPTION)
    assert tool["input_schema"] == ASK_SCHEMA


MONDAY, TUESDAY = date(2026, 12, 21), date(2026, 12, 22)


def house(*rules: str) -> dict[str, Any]:
    return {"ok": True, "items": [{"title": "Regra", "summary": text} for text in rules]}


async def test_as_regras_entram_uma_vez_por_dia_e_com_a_mesa_livre() -> None:
    rig, fos = Rig(), Fos(house("Teste antes."), house("Teste antes.", "Conte o estoque."))
    await rig.bus.answer(subject(W, "kenji"), fos)
    rules = HouseRules(rig.line, lambda: rig.now)
    assert rules.add_to("Trabalhe.") == "Trabalhe."
    assert await rules.refresh(MONDAY, busy=True)  # ao subir, mesmo com um pedido em andamento
    assert rules.add_to("Trabalhe.").endswith("\n\n- Teste antes.")
    assert not await rules.refresh(MONDAY, busy=False)
    assert not await rules.refresh(TUESDAY, busy=True)  # o pedido não muda de regra no meio
    assert "estoque" not in rules.text
    assert await rules.refresh(TUESDAY, busy=False)
    assert rules.text.endswith("- Teste antes.\n- Conte o estoque.")
    assert [m["op"] for m in fos.heard] == ["rules", "rules"]


async def test_sem_o_fos_valem_as_regras_de_ontem() -> None:
    rig = Rig()
    rules = HouseRules(rig.line, lambda: rig.now)
    assert not await rules.refresh(MONDAY, busy=False)
    fos = Fos(house("Teste antes."), {"ok": False}, house())
    await rig.bus.answer(subject(W, "kenji"), fos)
    assert not await rules.refresh(MONDAY, busy=False)  # espera um minuto para tentar de novo
    rig.now = 61
    assert await rules.refresh(MONDAY, busy=False)
    assert not await rules.refresh(TUESDAY, busy=False)
    assert "Teste antes." in rules.text
    rig.now = 130
    assert await rules.refresh(TUESDAY, busy=False)  # a regra arquivada sai
    assert rules.text == ""


@pytest.mark.parametrize(
    ("given", "found"),
    [
        ({"title": " O  forno ", "text": "Ele demora."}, ("O forno", "Ele demora.")),
        ({"title": "", "text": ""}, None),
        ({"title": "O forno", "text": " "}, None),
        (None, None),
    ],
)
async def test_o_que_vale_para_todos_vai_a_revisao(given: Any, found: Any) -> None:
    block = {"type": "tool_use", "id": "t", "name": "revisar", "input": {"para_todos": given}}
    response = ModelResponse([block], "tool_use", ModelUsage(1, 1), "m", 1)
    assert shared(response) == found
    if found is not None:
        rig, fos = Rig(), Fos({"ok": True})
        assert not await rig.line.propose(*found)  # ele está fora do ar: fica para outro dia
        await rig.bus.answer(subject(W, "kenji"), fos)
        assert await rig.line.propose(*found)
        assert (fos.heard[0]["op"], fos.heard[0]["kind"]) == ("propose", "record")
