"""A abertura de um projeto (o M37, ADR-0108), do pedido em texto livre até o plano.

1. O proprietário pede o projeto (`request_project`): o nome, o que se espera, o modelo e quem vai à
   reunião. O projeto nasce em `abertura`, com um teto pequeno, e a reunião é chamada.
2. A reunião acaba (`meetings.py`). Se sobrou pergunta, o projeto espera em `perguntas`; o
   proprietário responde na tela ou no telefone, devolve aos devs ou pula. Nenhuma vence.
3. Quem planeja escreve a especificação (`write_spec`): o objetivo, as histórias com os critérios, o
   que fica de fora e o que ficou em aberto. Se ninguém a escreve a tempo, o projeto para e avisa.
4. O projeto fica em `limites`, com a previsão do kernel. O proprietário escolhe o teto
   (`set_limits`), e só aí sai o `office.project.opened.v1`, com o pedido do plano, como no M35.

Num projeto "só especificar", a especificação é a entrega: o proprietário arquiva o projeto, ou
segue para o plano se mudar de ideia.
"""

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    ActionContext,
    CommandContext,
    EntityView,
    Rejection,
    SpawnDef,
    SystemContext,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    ASKING,
    LIMITS,
    OPENING,
    PLAN_FUNCTION,
    PLANNING,
    SPECIFYING,
    OfficeAction,
    at_board,
    devs,
    doing,
    manager,
    text,
)
from campsverso_office_sim.config import PROJECT, at_lunch, functions_of, section
from campsverso_office_sim.designs import ask_designs, designers, worth_designs
from campsverso_office_sim.hands import SEP
from campsverso_office_sim.meetings import (
    ASKED,
    CLOCK,
    OPEN_MEETING,
    SETTLED,
    SPECIFY_LEFT,
    after_opening,
    call,
    cancel,
    items_of,
    limit_reached,
    live,
    questions,
    rules,
)
from campsverso_office_sim.projects import (
    ArchiveProject,
    ask_plan,
    budget_of,
    identity,
    project,
    projects,
    spec_of,
)
from campsverso_office_sim.systems import OfficeSystem

MODELS = ("funcionalidade", "defeito", "especificar")
ANSWER = "campsverso.cmd.office.question.answer.v1"
DELEGATED, SKIPPED = "delegada", "pulada"


@dataclass(frozen=True)
class RequestProject(OfficeAction):
    """O proprietário pede um projeto, e o gerente chama a reunião de abertura."""

    name: str = "request_project"

    def _fields(self, ctx: ActionContext) -> dict[str, Any] | Rejection:
        named = identity(ctx.view, ctx.params)
        if isinstance(named, Rejection):
            return named
        limit = int(section(ctx.view, "project")["requirement_max"])
        request = text(ctx.params, "request", limit, required=True)
        if isinstance(request, Rejection):
            return request
        model = ctx.params.get("model", MODELS[0])
        if model not in MODELS:
            return Rejection("invalid_params", f"model é um de {list(MODELS)}")
        everyone = devs(ctx.view)
        raw = ctx.params.get("people")
        if raw is not None and not isinstance(raw, list):
            return Rejection("invalid_params", "people é uma lista de devs")
        chosen = everyone if raw is None else cast(list[Any], raw)
        if not chosen or any(p not in everyone for p in chosen):
            return Rejection("invalid_params", f"people são devs do elenco: {everyone}")
        if live(ctx.view) is not None:
            return Rejection("busy", "já há uma reunião: espere ela acabar")
        return {
            "project_id": named[0],
            "title": named[1],
            "request": request,
            "model": str(model),
            "people": [p for p in everyone if p in chosen],  # a ordem da fala é a do elenco
        }

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = at_board(ctx)
        if isinstance(board, Rejection):
            return board
        fields = self._fields(ctx)
        return fields if isinstance(fields, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        board, fields = at_board(ctx), self._fields(ctx)
        assert not isinstance(board, Rejection)
        assert not isinstance(fields, Rejection)
        project_id, title = str(fields["project_id"]), str(fields["title"])
        budget = float(rules(ctx.view)["opening_budget_usd"])
        ops.spawn(
            SpawnDef(
                project_id,
                PROJECT,
                container_id=board.entity_id,
                display_name=title[:64],
                attributes={
                    "titulo": title,
                    "requisito": fields["request"],
                    "modelo": fields["model"],
                    # O que este modelo pergunta: a tela mostra a lista, e quem a diz é o mundo.
                    "itens": " ".join(items_of(ctx.view, str(fields["model"]))),
                    "estado": OPENING,
                    "teto": budget,
                    "fora_do_expediente": False,
                    # Quem foi chamado à abertura desenha antes do plano (o M38, ADR-0110).
                    "pessoas": " ".join(fields["people"]),
                    "ramo": f"projeto/{project_id.removeprefix('projeto-')}",
                    "autor": ctx.avatar_id,
                    "plano": None,
                    "pedido_plano": None,
                    "especificacao": None,
                    "espec_por": None,
                    "espec_parada": None,
                    "previsao": None,
                },
            )
        )
        ops.emit(
            "campsverso.office.project.requested.v1",
            {**fields, "opening_budget_usd": budget, "by": ctx.avatar_id},
        )
        agenda = f"A abertura do projeto {title}: o que falta saber antes do plano."
        call(ctx.view, ops, OPEN_MEETING, project_id, agenda, fields["people"])


# ------------------------------------------------------------------------------ as respostas


def _question(view: WorldView, target: object) -> EntityView | Rejection:
    for owner in projects(view):
        for found in questions(view, owner.entity_id):
            if found.entity_id == target:
                if found.attributes.get("estado") != ASKED:
                    number = found.attributes["numero"]
                    return Rejection("wrong_state", f"a pergunta {number} já foi resolvida")
                return found
    return Rejection("unknown_question", f"não há a pergunta {target!r}")


def _resolved(
    view: WorldView, found: EntityView, params: Mapping[str, Any]
) -> tuple[str, int | None, str | None] | Rejection:
    """Como a pergunta se resolve: o jeito, a opção que vale e o texto."""
    options = str(found.attributes["opcoes"]).split(SEP)
    how, option = params.get("how"), params.get("option")
    said = text(params, "text", int(section(view, "ticket")["comment_max"]), required=False)
    if isinstance(said, Rejection):
        return said
    if how is not None:
        if how not in (DELEGATED, SKIPPED) or option is not None or said:
            return Rejection("invalid_params", f"how é {DELEGATED} ou {SKIPPED}, sozinho")
        if how == SKIPPED:
            return SKIPPED, None, None
        best = int(cast(int, found.attributes["recomendada"]))
        return DELEGATED, best, options[best - 1]
    if option is not None:
        if not isinstance(option, int) or isinstance(option, bool):
            return Rejection("invalid_params", "option é o número da opção, a partir de 1")
        if not 1 <= option <= len(options):
            return Rejection("invalid_params", f"option é de 1 a {len(options)}")
        chosen = options[option - 1]
        limit = int(section(view, "ticket")["comment_max"])
        return "opcao", option, f"{chosen}. {said}"[:limit] if said else chosen
    if not said:
        return Rejection("invalid_params", "escolha uma opção, escreva a resposta ou diga o how")
    return "texto", None, said


def _settle(
    view: WorldView,
    ops: WorldOps,
    found: EntityView,
    settled: tuple[str, int | None, str | None],
    by: str,
    channel: str,
) -> None:
    how, option, said = settled
    project_id = str(found.attributes["projeto"])
    ops.set_attributes(
        found.entity_id,
        visible={"estado": SETTLED, "como": how, "opcao": option, "resposta": said},
    )
    event: dict[str, Any] = {
        "question_id": found.entity_id,
        "number": int(cast(int, found.attributes["numero"])),
        "project_id": project_id,
        "how": how,
        "by": by,
        "channel": channel,
    }
    if option is not None:
        event["option"] = option
    if said is not None:
        event["answer"] = said
    ops.emit("campsverso.office.question.answered.v1", event)
    if view.entity(project_id).attributes.get("estado") == ASKING:
        after_opening(view, ops, project_id)


@dataclass(frozen=True)
class AnswerQuestion(OfficeAction):
    """O proprietário responde uma pergunta da abertura pela tela, de onde estiver: uma opção, um
    texto, "Decidam vocês" (vale a recomendada) ou "Pular" (fica em aberto na especificação)."""

    name: str = "answer_question"

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = _question(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        settled = _resolved(ctx.view, found, ctx.params)
        return settled if isinstance(settled, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = _question(ctx.view, ctx.params.get("target"))
        assert not isinstance(found, Rejection)
        settled = _resolved(ctx.view, found, ctx.params)
        assert not isinstance(settled, Rejection)
        _settle(ctx.view, ops, found, settled, ctx.avatar_id, "screen")


@dataclass(frozen=True)
class QuestionPhoneAnswer:
    """`cmd.office.question.answer.v1`: a mesma resposta, vinda do telefone."""

    type: str = ANSWER

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        found = _question(ctx.view, ctx.data.get("question_id"))
        if isinstance(found, Rejection):
            return found
        settled = _resolved(ctx.view, found, ctx.data)
        if isinstance(settled, Rejection):
            return settled
        _settle(ctx.view, ops, found, settled, manager(ctx.view), "phone")
        return None


# ------------------------------------------------------------------------------ a especificação


def forecast(view: WorldView, spec: Mapping[str, Any], designers: int = 0) -> dict[str, Any]:
    """A previsão, por uma tabela fixa: um pedido a cada tantos critérios, mais o do plano e, desde
    o M38, um desenho por dev chamado, todos ao mesmo tempo. O teto sugerido tem uma folga, em
    dólares inteiros. O projeto que, sem os desenhos, já cabe num teto pequeno vai sem eles
    (ADR-0114)."""
    table = cast(Mapping[str, Any], section(view, "project")["forecast"])
    criteria = sum(len(s["criteria"]) for s in cast(list[Mapping[str, Any]], spec["stories"]))
    count = max(1, math.ceil(criteria / int(table["criteria_per_ticket"])))
    margin = float(table["margin"])
    bare = count * float(table["ticket_usd"]) + float(table["plan_usd"])
    designs = designers if worth_designs(view, math.ceil(bare * margin)) else 0
    usd = round(bare + designs * float(table.get("design_usd") or 0), 2)
    top = float(section(view, "project")["budget_max_usd"])
    minutes = count * int(table["ticket_minutes"]) + int(table["plan_minutes"])
    if designs:
        minutes += int(table.get("design_minutes") or 0)
    return {
        "tickets": count,
        "usd": usd,
        "minutes": minutes,
        "suggested_usd": min(float(math.ceil(usd * margin)), top),
    }


def _texts(raw: object, name: str, most: int, longest: int, least: int) -> list[str] | Rejection:
    """Uma lista de textos curtos, cada um numa linha."""
    given: list[Any] = [] if raw is None else cast(list[Any], raw) if isinstance(raw, list) else [0]
    if not least <= len(given) <= most:
        return Rejection("invalid_params", f"{name} tem de {least} a {most} itens")
    found: list[str] = []
    for item in given:
        value = " ".join(item.split()) if isinstance(item, str) else ""
        if not 0 < len(value) <= longest:
            return Rejection("invalid_params", f"cada item de {name} tem de 1 a {longest} letras")
        found.append(value)
    return found


def read_spec(view: WorldView, owner: EntityView, raw: object) -> dict[str, Any] | Rejection:
    """A especificação, conferida: o que o schema pede e uma história com ao menos um critério. Os
    nomes das histórias (`h1`, `h2`…) são do kernel, na ordem em que vieram. A pergunta pulada
    entra sozinha no que ficou em aberto."""
    if not isinstance(raw, Mapping):
        return Rejection("invalid_params", "specification tem objective, stories e out_of_scope")
    given = cast(Mapping[str, Any], raw)
    objective = text(given, "objective", 1000, required=True)
    if isinstance(objective, Rejection):
        return objective
    stories: list[dict[str, Any]] = []
    listed = given.get("stories")
    if not isinstance(listed, list) or not 1 <= len(cast(list[Any], listed)) <= 12:
        return Rejection("invalid_params", "stories tem de 1 a 12 histórias")
    for number, item in enumerate(cast(list[Any], listed), start=1):
        if not isinstance(item, Mapping):
            return Rejection("invalid_params", "cada história tem title, priority e criteria")
        story = cast(Mapping[str, Any], item)
        title = text(story, "title", 120, required=True)
        if isinstance(title, Rejection):
            return title
        priority = story.get("priority", 2)
        if isinstance(priority, bool) or priority not in (1, 2, 3):
            return Rejection("invalid_params", "priority é 1, 2 ou 3")
        criteria = _texts(story.get("criteria"), f"criteria da história {number}", 8, 300, 1)
        if isinstance(criteria, Rejection):
            return criteria
        stories.append(
            {"id": f"h{number}", "title": title, "priority": priority, "criteria": criteria}
        )
    outside = _texts(given.get("out_of_scope"), "out_of_scope", 12, 300, 0)
    if isinstance(outside, Rejection):
        return outside
    still = _texts(given.get("open"), "open", 12, 300, 0)
    if isinstance(still, Rejection):
        return still
    skipped = [
        " ".join(str(q.attributes["pergunta"]).split())
        for q in questions(view, owner.entity_id)
        if q.attributes.get("como") == SKIPPED
    ]
    still = [*skipped, *(s for s in still if s not in skipped)][:12]
    spec: dict[str, Any] = {
        "type": "campsverso.data.especificacao.v1",
        "project": owner.entity_id,
        "objective": objective,
        "stories": stories,
    }
    if outside:
        spec["out_of_scope"] = outside
    if still:
        spec["open"] = still
    return spec


@dataclass(frozen=True)
class WriteSpec(OfficeAction):
    """Quem planeja escreve a especificação, com o pedido e as respostas do proprietário."""

    name: str = "write_spec"

    def _owner(self, ctx: ActionContext) -> EntityView | Rejection:
        found = project(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        state = found.attributes.get("estado")
        if state != SPECIFYING:
            return Rejection("wrong_state", f"o projeto está {state}")
        if found.attributes.get("espec_parada"):
            return Rejection("wrong_state", "a especificação parou: o proprietário decide")
        mine = functions_of(ctx.view, ctx.avatar_id)
        if mine is not None and PLAN_FUNCTION not in mine:
            return Rejection("not_allowed", "quem escreve a especificação é quem planeja")
        return found

    def check(self, ctx: ActionContext) -> Rejection | None:
        owner = self._owner(ctx)
        if isinstance(owner, Rejection):
            return owner
        spec = read_spec(ctx.view, owner, ctx.params.get("specification"))
        return spec if isinstance(spec, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        owner = self._owner(ctx)
        assert not isinstance(owner, Rejection)
        spec = read_spec(ctx.view, owner, ctx.params.get("specification"))
        assert not isinstance(spec, Rejection)
        expected = forecast(ctx.view, spec, len(designers(ctx.view, owner)))
        ops.set_attributes(
            owner.entity_id,
            visible={
                "estado": LIMITS,
                "especificacao": json.dumps(spec, ensure_ascii=False),
                "espec_por": ctx.avatar_id,
                "previsao": json.dumps(expected),
            },
        )
        ops.emit(
            "campsverso.office.project.specified.v1",
            {
                "project_id": owner.entity_id,
                "by": ctx.avatar_id,
                "specification": spec,
                "forecast": expected,
            },
        )


@dataclass(frozen=True)
class RetrySpec(OfficeAction):
    """O proprietário manda tentar de novo a especificação que parou."""

    name: str = "retry_spec"

    def _owner(self, ctx: ActionContext) -> EntityView | Rejection:
        found = project(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        if not found.attributes.get("espec_parada"):
            return Rejection("wrong_state", "a especificação não está parada")
        return found

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = self._owner(ctx)
        return found if isinstance(found, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = self._owner(ctx)
        assert not isinstance(found, Rejection)
        after_opening(ctx.view, ops, found.entity_id)


# ------------------------------------------------------------------------------ os limites


@dataclass(frozen=True)
class SetLimits(OfficeAction):
    """O proprietário põe o teto e manda planejar: o projeto abre de verdade, como no M35."""

    name: str = "set_limits"

    def _owner(self, ctx: ActionContext) -> EntityView | Rejection:
        found = project(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        state = found.attributes.get("estado")
        if state != LIMITS:
            return Rejection("wrong_state", f"o projeto está {state}")
        return found

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = at_board(ctx)
        if isinstance(board, Rejection):
            return board
        owner = self._owner(ctx)
        if isinstance(owner, Rejection):
            return owner
        budget = budget_of(ctx.view, ctx.params)
        return budget if isinstance(budget, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        board, owner = at_board(ctx), self._owner(ctx)
        budget = budget_of(ctx.view, ctx.params)
        assert not isinstance(board, Rejection)
        assert not isinstance(owner, Rejection)
        assert not isinstance(budget, Rejection)
        spec = spec_of(owner)
        assert spec is not None  # só se chega aos limites com ela
        project_id, title = owner.entity_id, str(owner.attributes["titulo"])
        ops.set_attributes(
            project_id,
            visible={"estado": PLANNING, "teto": budget[0], "fora_do_expediente": budget[1]},
        )
        designs = ask_designs(ctx.view, ops, board.entity_id, owner, ctx.avatar_id, budget[0])
        number = ask_plan(ctx.view, ops, board.entity_id, project_id, title, ctx.avatar_id, designs)
        ops.emit(
            "campsverso.office.project.opened.v1",
            {
                "project_id": project_id,
                "title": title,
                "requirement": str(owner.attributes["requisito"]),
                "model": str(owner.attributes["modelo"]),
                "specification": spec,
                "budget_usd": budget[0],
                "off_hours": budget[1],
                "plan_ticket": number,
                "by": ctx.avatar_id,
            },
        )


def patience(ctx: SystemContext, ops: WorldOps) -> None:
    """A cada minuto com quem planeja livre na sala: a especificação que não vem para o projeto, e o
    proprietário decide se tenta de novo."""
    view = ctx.view
    for owner in projects(view):
        a = owner.attributes
        if a.get("estado") != SPECIFYING or a.get("espec_parada") or at_lunch(view):
            continue
        if not any(_free_planner(view, dev) for dev in devs(view)):
            continue
        left = int(cast(int, owner.hidden.get(SPECIFY_LEFT, 0))) - 1
        ops.set_attributes(owner.entity_id, hidden={SPECIFY_LEFT: max(left, 0)})
        if left <= 0:
            ops.set_attributes(owner.entity_id, visible={"espec_parada": "tempo"})
            most = int(rules(view)["specify_minutes"])
            limit_reached(ops, "especificacao_tempo", "parou", owner.entity_id, most)


def _free_planner(view: WorldView, dev: str) -> bool:
    mine = functions_of(view, dev)
    if not view.present(dev) or (mine is not None and PLAN_FUNCTION not in mine):
        return False
    held = doing(view, dev)
    return held is None or not held.attributes.get("sessao")


OPENING_ACTIONS: tuple[OfficeAction, ...] = (
    RequestProject(),
    AnswerQuestion(),
    WriteSpec(),
    RetrySpec(),
    SetLimits(),
    ArchiveProject(closers=(cancel,)),
)
OPENING_COMMANDS = (QuestionPhoneAnswer(),)
OPENING_SYSTEM = OfficeSystem("openings", "scheduled", 46, (CLOCK,), patience)
