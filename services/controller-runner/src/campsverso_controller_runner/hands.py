"""As mãos do dev, do lado do controlador (ADR-0089).

- **`OfficeHandsWorld`** é o que o escritório oferece a qualquer mão, num pedido: os robôs da
  bancada (que animam na tela pelos fatos da oficina), a memória do dev, a mão levantada (o M29), a
  pausa com a nota de passagem (o M32), a pergunta ao FOS 9000 (o M36) e o sinal de parar.
- **`ApiHands`** é o nosso harness atrás da porta das mãos: a `WorkSession` da mente, com as oito
  ferramentas da oficina pela porta de modelo. É o que o M24 e o M25 fizeram, só mudado de lugar: os
  passos, os textos e as chamadas ao modelo são os mesmos, e a fita do escritório continua valendo.
"""

import json
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from campsverso_controller_runner.knowledge import PER_SESSION, QUESTION_MAX, KnowledgeLine
from campsverso_controller_runner.workshop import WorkshopSession
from campsverso_mind import Clock, Memory, StepOutcome, WorkSession
from campsverso_ports import (
    HAND_OPTION_MAX,
    HAND_OPTIONS_MAX,
    HAND_TEXT_MAX,
    Handoff,
    HandsJob,
    HandsResult,
    HandsStep,
    HandsWorld,
    ModelPort,
    Robot,
    ToolResult,
    Workspace,
    handoff,
)

NOTED = "anotado: você vai rever isso de manhã"
NOT_NOTED = "nada anotado: o texto veio vazio"
RAISED = (
    "mão levantada: o gerente vai responder. Termine a sessão agora, sem mudar mais nada; o espaço"
    " fica como está, e a resposta abre a próxima sessão."
)
IGNORED_AFTER_HAND = "Ignorada: a mão está levantada, e a sessão acaba aqui."
PAUSED = (
    "sessão pausada: a nota fica no pedido. Termine agora, sem mudar mais nada; a próxima sessão"
    " deste pedido começa por esta nota."
)
IGNORED_AFTER_PAUSE = "Ignorada: a sessão está pausada e acaba aqui."


@dataclass(frozen=True, slots=True)
class RaisedHand:
    """A mão que o dev levantou numa sessão (o plano do M29, §2): a pergunta, as opções e o que ele
    fará se ninguém responder. A sessão para, e o controlador a propõe ao kernel."""

    question: str
    options: tuple[str, ...]
    fallback: str


def raised_hand(question: str, options: Sequence[str], fallback: str) -> RaisedHand | str:
    """A mão como o modelo a deu, conferida como o kernel confere; ou o motivo da recusa."""
    asked = question.strip()
    if not asked:
        return "a pergunta veio vazia"
    if len(asked) > HAND_TEXT_MAX:
        return f"a pergunta passa de {HAND_TEXT_MAX} caracteres"
    given = [" ".join(o.split()) for o in options if o.strip()]
    if given and not 2 <= len(given) <= HAND_OPTIONS_MAX:
        return f"as opções são de 2 a {HAND_OPTIONS_MAX}, ou nenhuma"
    if any(len(o) > HAND_OPTION_MAX for o in given):
        return f"cada opção tem até {HAND_OPTION_MAX} caracteres"
    if len(set(given)) != len(given):
        return "as opções se repetem"
    plan = fallback.strip()
    if len(plan) > HAND_TEXT_MAX:
        return f'o "se ninguém responder" passa de {HAND_TEXT_MAX} caracteres'
    return RaisedHand(asked, tuple(given), plan)


@dataclass(frozen=True, slots=True)
class BenchRobot:
    """Um robô na bancada (o plano do M24, §4), como a foto o mostra."""

    entity_id: str
    name: str
    module: str
    description: str


def robot_tool(template: Mapping[str, Any], robots: Sequence[Robot]) -> dict[str, Any]:
    """A ferramenta da bancada com os robôs que estão nela: os nomes em `nome` e o que cada um faz
    na descrição."""
    tool = cast(dict[str, Any], json.loads(json.dumps(template)))
    present = "; ".join(f"{r.name}: {r.description}" if r.description else r.name for r in robots)
    tool["description"] = f"{str(tool['description']).strip()} Na bancada agora: {present}."
    props = cast(dict[str, Any], tool["input_schema"]["properties"])
    props["nome"] = {
        **cast(Mapping[str, Any], props.get("nome") or {}),
        "enum": [r.name for r in robots],
    }
    return tool


def robot_args(given: object) -> list[str]:
    """Os argumentos de um robô como o modelo os deu: uma lista, um texto só, ou nada."""
    if isinstance(given, list):
        return [str(a) for a in cast(list[Any], given)]
    return [] if given is None else [str(given)]


class OfficeHandsWorld:
    """O mundo de um pedido, para as mãos: a bancada, a memória, os passos na tela (o
    `workshop.step.v2`, com as mãos e o modelo) e o sinal de parar."""

    def __init__(
        self,
        workshop: WorkshopSession,
        space: Workspace,
        robots: Sequence[BenchRobot],
        memory: Memory | None,
        should_stop: Callable[[], bool],
        *,
        harness: str,
        model: str,
        knowledge: KnowledgeLine | None = None,
        ticket_id: str = "",
    ) -> None:
        self._workshop = workshop
        self._space = space
        self._knowledge, self._ticket_id, self._questions = knowledge, ticket_id, 0
        self._bench = list(robots)
        self._memory = memory
        self._should_stop = should_stop
        self._harness = harness
        self._model = model
        self.raised: RaisedHand | None = None
        self.paused: Handoff | None = None

    @property
    def robots(self) -> Sequence[Robot]:
        return [Robot(r.name, r.description) for r in self._bench]

    async def robot(self, name: str, args: Sequence[str]) -> ToolResult:
        found = next((r for r in self._bench if r.name == name), None)
        if found is None:
            names = ", ".join(r.name for r in self._bench)
            text = f"não há robô {name!r} na bancada; estão nela: {names}"
            return ToolResult(False, text, f"robô {name}: não está na bancada")
        return await self._workshop.robot(self._space, found.entity_id, found.module, list(args))

    async def note(self, text: str) -> ToolResult:
        memory = self._memory
        if memory is None:
            return ToolResult(False, "a memória não está ligada", "anotar: sem memória")
        clock = memory.clock or Clock(0, 1, "")
        if not memory.write_note(clock, text):
            return ToolResult(False, NOT_NOTED, "anotar: vazio")
        return ToolResult(True, NOTED, "anotado")

    async def raise_hand(self, question: str, options: Sequence[str], fallback: str) -> ToolResult:
        if self.raised is not None:
            return ToolResult(False, "a sua mão já está levantada: termine a sessão", "mão: já")
        if self.paused is not None:
            return ToolResult(False, "a sessão já está pausada: termine", "mão: depois da pausa")
        hand = raised_hand(question, options, fallback)
        if isinstance(hand, str):
            return ToolResult(False, f"a mão não subiu: {hand}", f"mão: {hand}")
        self.raised = hand
        return ToolResult(True, RAISED, "mão levantada")

    async def pause(self, note: Handoff) -> ToolResult:
        """A pausa com a nota de passagem (o M32): a sessão para, e a mente a fecha com a nota."""
        if self.raised is not None:
            return ToolResult(False, "a sua mão já está levantada: termine a sessão", "pausa: mão")
        if self.paused is not None:
            return ToolResult(False, "a sessão já está pausada: termine", "pausa: já")
        self.paused = note
        return ToolResult(True, PAUSED, "sessão pausada")

    @property
    def knows(self) -> bool:
        return self._knowledge is not None

    async def ask_knowledge(self, question: str) -> ToolResult:
        if self._knowledge is None:
            return ToolResult(False, "não há um FOS 9000 neste escritório", "FOS 9000: não há")
        asked = question.strip()
        if not asked or len(asked) > QUESTION_MAX:
            why = "veio vazia" if not asked else f"passa de {QUESTION_MAX} caracteres"
            return ToolResult(False, f"a pergunta {why}", "FOS 9000: a pergunta não foi")
        if self._questions >= PER_SESSION:
            text = f"já foram {PER_SESSION} perguntas nesta sessão: siga com o que você tem"
            return ToolResult(False, text, "FOS 9000: o limite da sessão")
        self._questions += 1
        return await self._knowledge.ask(asked, self._ticket_id, self.should_stop)

    async def step(self, step: HandsStep) -> None:
        await self._workshop.shown(self._space, step, harness=self._harness, model=self._model)

    def should_stop(self) -> bool:
        """O sinal de parar da mente, a mão levantada ou a pausa: o dev não trabalha mais no pedido
        nesta sessão."""
        return self.raised is not None or self.paused is not None or self._should_stop()


class ApiHands:
    """O nosso harness: a sessão da mente pela porta de modelo, com as ferramentas da oficina, a da
    bancada (quando há robôs), a de anotar (quando há memória), a mão e a pausa. Os tetos são os
    das outras mãos (o M32): as voltas e o relógio aqui; o custo, pela guarda, no mundo."""

    def __init__(
        self,
        port: ModelPort,
        workshop: WorkshopSession,
        *,
        tools: Sequence[Mapping[str, Any]],
        robot_tool: Mapping[str, Any] | None,
        note_tool: str | None,
        hand_tool: Mapping[str, Any] | None = None,
        pause_tool: Mapping[str, Any] | None = None,
        ask_tool: Mapping[str, Any] | None = None,
    ) -> None:
        self._port = port
        self._workshop = workshop
        extra = [dict(t) for t in (hand_tool, pause_tool) if t is not None]
        self._tools = [dict(t) for t in tools] + extra
        self._robot_tool = robot_tool
        self._note = note_tool
        self._hand = None if hand_tool is None else str(hand_tool["name"])
        self._ask_tool = None if ask_tool is None else dict(ask_tool)
        self._pause = None if pause_tool is None else str(pause_tool["name"])

    @property
    def harness(self) -> str:
        return "api"

    async def run(self, space: Workspace, job: HandsJob, world: HandsWorld) -> HandsResult:
        robots = list(world.robots)
        bench = (
            None if self._robot_tool is None or not robots else robot_tool(self._robot_tool, robots)
        )
        asking = self._ask_tool if world.knows else None
        tools = self._tools + [t for t in (asking, bench) if t is not None]
        summary = ""
        tests = ""
        steps = 0
        raised = paused = False
        started = time.monotonic()
        late = False

        def stop() -> bool:
            nonlocal late
            late = late or time.monotonic() - started > job.limits.max_seconds
            return raised or paused or late or world.should_stop()

        async def execute(tool: str, args: Mapping[str, Any]) -> StepOutcome:
            nonlocal summary, tests, steps, raised, paused
            if raised:  # depois da mão, nada mais roda: o espaço fica como está até a resposta
                return StepOutcome(IGNORED_AFTER_HAND, False)
            if paused:
                return StepOutcome(IGNORED_AFTER_PAUSE, False)
            steps += 1
            if bench is not None and tool == bench["name"]:
                result = await world.robot(
                    str(args.get("nome", "")), robot_args(args.get("argumentos"))
                )
                return StepOutcome(result.text, result.ok)
            if tool == self._note:
                texto = args.get("texto")
                result = await world.note("" if texto is None else str(texto))
                return StepOutcome(result.text, result.ok)
            if tool == self._hand:
                given = args.get("opcoes")
                options = (
                    [str(o) for o in cast(list[Any], given)] if isinstance(given, list) else []
                )
                result = await world.raise_hand(
                    str(args.get("pergunta") or ""),
                    options,
                    str(args.get("se_ninguem_responder") or ""),
                )
                # A mão levantada para a sessão antes do próximo passo, pelo `should_stop` do
                # mundo (a razão é "parada", e não o pronto); a recusa volta ao modelo, que segue.
                raised = result.ok
                return StepOutcome(result.text, result.ok)
            if tool == self._pause:
                note = handoff(
                    str(args.get("feito") or ""),
                    str(args.get("falta") or ""),
                    str(args.get("proximo") or ""),
                    str(args.get("tentado") or ""),
                )
                if isinstance(note, str):
                    return StepOutcome(f"a sessão não pausou: {note}", False)
                result = await world.pause(note)
                paused = result.ok
                return StepOutcome(result.text, result.ok)
            if asking is not None and tool == asking["name"]:
                question = str(args.get("pergunta") or "")
                began = time.monotonic()
                result = await world.ask_knowledge(question)
                # As mãos de fora mostram o passo pela conversa delas; aqui, quem mostra somos nós.
                shown = f"{tool}: {' '.join(question.split())}"[:200]
                ms = int((time.monotonic() - began) * 1000)
                await world.step(HandsStep(tool, shown, result.ok, ms))
                return StepOutcome(result.text, result.ok)
            # O que o modelo escreveu antes da ferramenta (ADR-0093, decisão 12).
            note = session.said
            if tool == "pronto":
                summary = str(args.get("resumo") or "")
                await self._workshop.step(
                    space, tool, args, harness="api", model=job.model, note=note
                )
                return StepOutcome("pronto: a entrega vai para a revisão", True, True)
            result = await self._workshop.step(
                space, tool, args, harness="api", model=job.model, note=note
            )
            if tool == "rodar_testes":
                tests = (result.text.splitlines() or [""])[0][:160]
            return StepOutcome(result.text, result.ok)

        session = WorkSession(
            self._port,
            model=job.model,
            system=job.system,
            tools=tools,
            avatar_id=job.avatar_id,
            ticket_id=job.ticket_id,
            max_steps=job.limits.max_turns,
            effort=job.effort,
        )
        result = await session.run(job.opening, execute, stop)
        reason = "limite de tempo" if late and not result.done else result.reason
        return HandsResult(
            result.done, summary, result.steps, steps, reason, None, tests, result.outage
        )
