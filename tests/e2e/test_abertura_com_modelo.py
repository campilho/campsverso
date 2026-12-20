"""A abertura com o modelo na voz dos devs (o M37, ADR-0108), de graça: o modelo é de mentira.

O Tiago é a mente de verdade do escritório; o Kenji e a Lívia falam pela mesma voz, em cima da
rotina. Dois testes: do pedido à especificação, com o custo no projeto; e o laço de 24/nov de
propósito, em que os três sempre querem falar e perguntar mais, e a reunião acaba mesmo assim."""

from collections.abc import Mapping
from pathlib import Path
from typing import Any

from campsverso_controller_runner.meeting_voice import MeetingVoice
from campsverso_controller_runner.runner import Controller
from campsverso_knowledge.minutes import minutes_drafts
from campsverso_office_mind import meetings
from campsverso_ports import ModelCapabilities, ModelRequest, ModelResponse, ModelUsage
from campsverso_testkit.git_host import GitCodeHost
from campsverso_testkit.oficina import example_office_repo
from campsverso_testkit.pipeline import Pipeline
from campsverso_tools.medida import collect
from campsverso_world_view import apply_delta

PROJECT = "projeto-diario"
REQUEST = {
    "slug": "diario",
    "title": "O diário da sala",
    "request": "Um diário do que acontece na sala, por dia.",
    "model": "funcionalidade",
}
SPEC = {
    "objetivo": "Saber o que houve na sala em cada dia.",
    "historias": [
        {"titulo": "Ler o dia", "prioridade": 1, "criterios": ["QUANDO abro, DEVE mostrar hoje."]}
    ],
    "fora": [],
    "em_aberto": [],
}


class Talkative:
    """O modelo falso: em toda vez, fala e faz duas perguntas, nos dois primeiros itens que a
    ferramenta ainda oferece; a especificação, escreve certa."""

    def __init__(self) -> None:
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
        tool: Mapping[str, Any] = request.tools[0]
        given: Mapping[str, Any] = SPEC
        if tool["name"] == "falar":
            fields = tool["input_schema"]["properties"]
            free = fields["perguntas"]["items"]["properties"]["item"]["enum"]
            given = {
                "fala": "Ainda tenho muito a dizer.",
                "cobre": [],
                "perguntas": [
                    {
                        "item": item,
                        "pergunta": f"E {item}?",
                        "porque": "Muda o projeto.",
                        "opcoes": ["Sim", "Não"],
                        "recomendada": 1,
                    }
                    for item in free[:2]
                ],
            }
        use = {"type": "tool_use", "id": f"t-{len(self.requests)}", "name": tool["name"]}
        return ModelResponse(
            content=[{**use, "input": dict(given)}],
            stop_reason="tool_use",
            usage=ModelUsage(4000, 400),
            model=request.model,
            latency_ms=1,
        )


class Voiced:
    """A rotina de um dev com a voz do modelo, sem a oficina e sem a conversa."""

    controller_type = "script"
    gave_up = False

    def __init__(self, script: Controller, port: Talkative) -> None:
        self._script, self._port = script, port
        self._view: dict[str, Any] | None = None
        self._voice: MeetingVoice | None = None

    @property
    def controller_id(self) -> str:
        return self._script.controller_id

    def observe(self, delivery: Mapping[str, Any]) -> None:
        if "view" in delivery:
            self._view = dict(delivery["view"])
        elif self._view is not None:
            self._view = apply_delta(self._view, delivery)

    async def decide(self, delivery: Mapping[str, Any]) -> dict[str, Any] | None:
        self.observe(delivery)
        view: dict[str, Any] = {**(self._view or {}), "decision": delivery.get("decision")}
        if self._voice is None:
            self._voice = MeetingVoice(
                self._port,
                meetings(),
                avatar_id=str(view["self"]["entity_id"]),
                model="claude-opus-5-5",
                identity="Você é dev.",
            )
        self._voice.settle(view)
        proposal = dict(self._script.decide(view))
        return await self._voice.step(view, proposal) or proposal

    async def after_proposal(self) -> None:
        return None

    def drain_events(self) -> list[dict[str, Any]]:
        return []


def _facts(pipeline: Pipeline, name: str) -> list[dict[str, Any]]:
    return pipeline.of_type(f"office.{name}")


async def _until(pipeline: Pipeline, name: str) -> None:
    end = pipeline.core.tick + pipeline.day
    while not _facts(pipeline, name):
        assert pipeline.core.tick < end, f"{name} não chegou num dia"
        await pipeline.run_until(pipeline.core.tick + pipeline.day // 1440)  # um minuto


def _manager() -> dict[str, Any]:
    return {"tickets": [], "project": REQUEST, "limits": {"budget_usd": 5, "off_hours": False}}


async def test_da_reuniao_a_especificacao_com_o_modelo_e_o_custo_no_projeto(tmp_path: Path) -> None:
    repo = example_office_repo(tmp_path)
    port = Talkative()
    pipeline = Pipeline(
        controller="llm",
        port=port,
        cartridge="office_campsverso",
        workshop_repo=repo,
        codehost=True,
        project_host=GitCodeHost(repo, tmp_path / "fora.git"),
        helper_config={"gerente": _manager()},
        devs=["tiago", "kenji", "livia"],
        dev_wrap=lambda script: Voiced(script, port),  # pyright: ignore[reportArgumentType]
    )
    await pipeline.start()
    await _until(pipeline, "project.specified.v1")
    said = _facts(pipeline, "meeting.said.v1")
    assert [s["avatar_id"] for s in said] == ["kenji", "livia", "tiago"]
    assert {s["text"] for s in said} == {"Ainda tenho muito a dizer."}
    (specified,) = _facts(pipeline, "project.specified.v1")
    assert specified["by"] == "tiago"
    assert specified["specification"]["objective"] == SPEC["objetivo"]
    assert specified["specification"]["stories"][0]["id"] == "h1"
    # As chamadas do Tiago passam pelo medidor, e as duas são do projeto, sem pedido.
    paid = ("meeting", "specification")
    calls = [c for c in pipeline.of_type("llm.call.completed.v1") if c["purpose"] in paid]
    assert [c["purpose"] for c in calls] == list(paid)
    assert all(c["project_id"] == PROJECT and "ticket_id" not in c for c in calls)
    assert pipeline.of_type("action.rejected.v1") == []
    # Dos mesmos fatos saem a ata, que vai à Revisão do FOS 9000, e a conta da medida.
    questions = _facts(pipeline, "question.raised.v1")
    (minutes,) = minutes_drafts(pipeline.envelopes, {"tiago": "Tiago"})
    assert minutes.title.startswith("Reunião de abertura do projeto diario, ")
    assert [s.place for s in minutes.sections][-1] == "as perguntas e as respostas"
    (meeting,) = collect(pipeline.envelopes).meetings.values()
    assert (meeting.kind, meeting.speeches, meeting.questions) == ("abertura", 3, len(questions))
    assert meeting.closed


async def test_tres_devs_que_sempre_querem_falar_e_a_reuniao_acaba() -> None:
    port = Talkative()
    pipeline = Pipeline(
        cartridge="office_campsverso",
        helper_config={"gerente": {**_manager(), "answers": {}}},
        devs=["tiago", "kenji", "livia"],
        dev_wrap=lambda script: Voiced(script, port),  # pyright: ignore[reportArgumentType]
    )
    await pipeline.start()
    await _until(pipeline, "meeting.closed.v1")
    (closed,) = _facts(pipeline, "meeting.closed.v1")
    said = _facts(pipeline, "meeting.said.v1")
    assert len(said) == 3  # uma fala de cada um, e ninguém responde a ninguém
    assert closed["reason"] == "completa"
    assert len(_facts(pipeline, "question.raised.v1")) == 5  # o teto do projeto, e não seis
    assert sum(1 for r in port.requests if r.purpose == "meeting") == 3
    # Depois dela, uma hora sem outra fala na mesa e sem outra chamada de reunião.
    await pipeline.run_until(pipeline.core.tick + pipeline.day // 24)
    assert len(_facts(pipeline, "meeting.said.v1")) == 3
    assert len(_facts(pipeline, "meeting.called.v1")) == 1
    assert sum(1 for r in port.requests if r.purpose == "meeting") == 3
