"""O nosso harness com a pausa e os tetos das outras mãos (o plano do M32, §1; ADR-0103)."""

from collections.abc import Mapping, Sequence
from typing import Any, cast

from campsverso_controller_runner.hands import ApiHands
from campsverso_controller_runner.workshop import WorkshopSession
from campsverso_office_mind import pause_tool
from campsverso_ports import (
    Handoff,
    HandsJob,
    HandsLimits,
    HandsStep,
    ModelCallError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    Robot,
    ToolResult,
    Workspace,
)


class Scripted:
    def __init__(self, *answers: Sequence[Mapping[str, Any]] | ModelCallError) -> None:
        self.answers = list(answers)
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
        answer = self.answers.pop(0)
        if isinstance(answer, ModelCallError):
            raise answer
        return ModelResponse(
            content=[dict(b) for b in answer],
            stop_reason="tool_use",
            usage=ModelUsage(10, 5),
            model=request.model,
            latency_ms=1,
        )


class World:
    def __init__(self) -> None:
        self.pauses: list[Handoff] = []

    @property
    def robots(self) -> Sequence[Robot]:
        return []

    async def robot(self, name: str, args: Sequence[str]) -> ToolResult:
        return ToolResult(False, "", "")

    async def note(self, text: str) -> ToolResult:
        return ToolResult(False, "", "")

    async def raise_hand(self, question: str, options: Sequence[str], fallback: str) -> ToolResult:
        return ToolResult(False, "", "")

    async def pause(self, note: Handoff) -> ToolResult:
        self.pauses.append(note)
        return ToolResult(True, "sessão pausada", "sessão pausada")

    @property
    def knows(self) -> bool:
        return False

    async def ask_knowledge(self, question: str) -> ToolResult:
        return ToolResult(False, "sem o FOS 9000", "sem o FOS 9000")

    async def step(self, step: HandsStep) -> None:
        return None

    def should_stop(self) -> bool:
        return False


def _hands(port: Scripted) -> ApiHands:
    return ApiHands(
        port,
        cast(WorkshopSession, None),  # a pausa e o teto não passam pela oficina
        tools=[],
        robot_tool=None,
        note_tool=None,
        pause_tool=pause_tool(),
    )


def _job(**limits: Any) -> HandsJob:
    return HandsJob(
        "pedido-001", "Pedido 1", "Trabalhe.", "m", "tiago", limits=HandsLimits(**limits)
    )


async def test_o_nosso_harness_pausa_com_a_nota_e_para() -> None:
    use = {
        "type": "tool_use",
        "id": "t1",
        "name": "pausar",
        "input": {"feito": "O robô lê.", "proximo": "O teste vazio.", "tentado": ""},
    }
    port = Scripted([use])
    world = World()
    result = await _hands(port).run(cast(Workspace, None), _job(), world)
    assert world.pauses == [Handoff("O robô lê.", "", "O teste vazio.", "")]
    assert (result.done, result.reason, result.turns) == (False, "parada", 1)
    assert "pausar" in {t["name"] for t in port.requests[0].tools}


async def test_a_nota_vazia_volta_ao_modelo() -> None:
    empty = {"type": "tool_use", "id": "t1", "name": "pausar", "input": {"feito": " "}}
    done = {
        "type": "tool_use",
        "id": "t2",
        "name": "pausar",
        "input": {"feito": "x", "proximo": "y"},
    }
    port = Scripted([empty], [done])
    world = World()
    result = await _hands(port).run(cast(Workspace, None), _job(), world)
    assert len(world.pauses) == 1
    sent = port.requests[1].messages[-1]["content"][0]
    assert sent["is_error"] is True
    assert "a sessão não pausou" in sent["content"]
    assert result.reason == "parada"


async def test_o_relogio_da_sessao_vale_no_nosso_harness() -> None:
    port = Scripted()
    result = await _hands(port).run(cast(Workspace, None), _job(max_seconds=0), World())
    assert (result.done, result.reason, result.turns) == (False, "limite de tempo", 0)
    assert port.requests == []


async def test_as_falhas_do_provedor_viram_a_interrupcao_e_as_outras_nao() -> None:
    """O M32: a sessão que acaba nas falhas do modelo leva o tipo da última, quando ela é do
    provedor (repetível); a chave recusada é do nosso lado, e não é interrupção."""
    down = Scripted(*(ModelCallError("rate_limit", "429") for _ in range(3)))
    result = await _hands(down).run(cast(Workspace, None), _job(), World())
    assert (result.reason, result.outage) == ("falhas do modelo", "rate_limit")
    refused = Scripted(*(ModelCallError("auth", "sem crédito") for _ in range(3)))
    result = await _hands(refused).run(cast(Workspace, None), _job(), World())
    assert (result.reason, result.outage) == ("falhas do modelo", None)
