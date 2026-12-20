"""A reunião (o M37, ADR-0108): uma entidade do mundo, que o kernel conduz do chamado ao fim.

O kernel sabe o tipo, a pauta, quem veio, de quem é a vez e quando acabou; quem fala só dá o
conteúdo da fala. São três tipos:

- **a abertura** (`abertura`): os devs que o proprietário escolheu leem o pedido e propõem
  perguntas, com opções e uma recomendada. Uma por item, e poucas ao todo;
- **o repasse** (`repasse`): uma vez por dia, no projeto que atravessou a noite. Cada um diz o que
  pega, e o gerente fecha com a ordem do dia, que só muda quem pega o quê primeiro;
- **a de rota** (`rota`): uma entrega voltou sozinha o máximo de vezes. Cada um apoia uma saída, e
  quem decide depois é o gerente.

**Toda reunião acaba.** Nenhum passo espera um modelo: a vez vence, a reunião tem um teto de
minutos, uma rodada por pessoa, e o dia tem um teto de reuniões. Uma fala não é um `avatar.spoke`:
fora da vez, nenhuma mente responde, e a regra de 24/nov (o dev só responde ao gerente) continua.

Ninguém para uma sessão por causa de uma reunião. Quem está livre vai à mesa; ela começa quando
todos chegaram, ou uns minutos depois do primeiro. O tempo de espera só conta com algum convidado
no escritório: o projeto aberto à noite espera os devs de manhã.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    ActionContext,
    EntityView,
    EveryMinutes,
    Rejection,
    SpawnDef,
    SystemContext,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    ACCEPTED,
    ARCHIVED,
    ASKING,
    DOING,
    OPENING,
    PLAN_FUNCTION,
    PROJECT_WORKING,
    RUNNING,
    SPECIFYING,
    TODO,
    OfficeAction,
    blocked,
    devs,
    doing,
    manager,
    open_to,
    role,
    text,
    tickets,
)
from campsverso_office_sim.config import (
    DEV,
    MANAGER,
    MEETING,
    MEETING_TABLE,
    QUESTION,
    SPEECH,
    at_lunch,
    functions_of,
    minutes,
    section,
    ticks_of_minutes,
    words,
    workday,
)
from campsverso_office_sim.hands import SEP
from campsverso_office_sim.limits import LIMIT_REACHED
from campsverso_office_sim.projects import APPROVED_DAY, project, projects
from campsverso_office_sim.systems import OfficeSystem

# Os tipos, e os estados da reunião no atributo `estado`.
OPEN_MEETING, DAILY, ROUTE = "abertura", "repasse", "rota"
CALLED, RUNNING_NOW, ENDED = "chamada", "andamento", "encerrada"
# As saídas da reunião de rota, com os nomes do que o gerente já sabe fazer (`owner.py`).
CHOICES = ("devolver", "outro_dev", "dividir", "perguntar")
# Os estados da pergunta, no atributo `estado`.
ASKED, SETTLED, CANCELLED = "aberta", "resolvida", "cancelada"
# No pedido que travou: a reunião dele. `pendente` até o kernel a chamar, e `sem` quando não há.
PENDING_ROUTE, NO_ROUTE = "pendente", "sem"
SPECIFY_LEFT = "espec_restam"  # no projeto (oculto): os minutos de quem escreve a especificação
CLOCK = EveryMinutes(1)


def rules(view: WorldView) -> Mapping[str, Any]:
    return section(view, "meetings")


def meetings(view: WorldView) -> list[EntityView]:
    return sorted(view.entities(MEETING), key=lambda m: int(cast(int, m.attributes["numero"])))


def live(view: WorldView) -> EntityView | None:
    """A reunião chamada ou em andamento: uma só por vez no escritório."""
    return next((m for m in meetings(view) if m.attributes.get("estado") != ENDED), None)


def questions(view: WorldView, project_id: str) -> list[EntityView]:
    """As perguntas do projeto, na ordem."""
    mine = [q for q in view.entities(QUESTION) if q.attributes.get("projeto") == project_id]
    return sorted(mine, key=lambda q: int(cast(int, q.attributes["numero"])))


def waiting_questions(view: WorldView, project_id: str) -> list[EntityView]:
    return [q for q in questions(view, project_id) if q.attributes.get("estado") == ASKED]


def _int(entity: EntityView, key: str) -> int:
    value = entity.attributes.get(key)
    return value if isinstance(value, int) else 0


# ------------------------------------------------------------------------------ chamar


def today_count(view: WorldView, project_id: str) -> int:
    return sum(
        1
        for m in meetings(view)
        if m.attributes.get("projeto") == project_id and m.attributes.get("dia") == view.day
    )


def call(
    view: WorldView,
    ops: WorldOps,
    kind: str,
    project_id: str,
    agenda: str,
    people: Sequence[str],
    ticket_id: str | None = None,
) -> str:
    """Chama a reunião: ela nasce à espera de quem está livre. Quem chama confere antes que não há
    outra em aberto e que o dia ainda cabe uma."""
    _prune(view, ops)
    number = ops.next_seq("reuniao")
    meeting_id = f"reuniao-{number:03d}"
    patience = cast(Mapping[str, Any], rules(view)["patience_minutes"])
    ops.spawn(
        SpawnDef(
            meeting_id,
            MEETING,
            display_name={
                OPEN_MEETING: "a reunião de abertura",
                DAILY: "o repasse do dia",
                ROUTE: "a reunião de rota",
            }[kind],
            attributes={
                "numero": number,
                "tipo": kind,
                "projeto": project_id,
                "pauta": agenda[: int(rules(view)["agenda_max"])],
                "pedido": ticket_id,
                "convidados": " ".join(people),
                "presentes": None,
                "falaram": None,
                "estado": CALLED,
                "rodada": 0,
                "rodadas": int(rules(view)["rounds"]),
                "vez": None,
                "vez_ate": None,
                "comeca_ate": None,
                "acaba_ate": None,
                "motivo": None,
                "tick": view.tick,
                "dia": view.day,
            },
            hidden={"restam": int(patience[kind])},
        )
    )
    event: dict[str, Any] = {
        "meeting_id": meeting_id,
        "number": number,
        "kind": kind,
        "project_id": project_id,
        "agenda": agenda[: int(rules(view)["agenda_max"])],
        "people": list(people),
    }
    if ticket_id is not None:
        event["ticket_id"] = ticket_id
        ops.set_attributes(ticket_id, visible={"rota": meeting_id})
    ops.emit("campsverso.office.meeting.called.v1", event)
    return meeting_id


def _prune(view: WorldView, ops: WorldOps) -> None:
    """As reuniões velhas saem do mundo: os fatos delas ficam no arquivo."""
    keep = int(rules(view)["keep"])
    old = [m for m in meetings(view) if m.attributes.get("estado") == ENDED][: -keep or None]
    gone = {m.entity_id for m in old if not view.targeted(m.entity_id)}
    for speech in view.entities(SPEECH):
        if speech.attributes.get("reuniao") in gone:
            ops.despawn(speech.entity_id, "reuniao_antiga")
    for meeting_id in sorted(gone):
        ops.despawn(meeting_id, "reuniao_antiga")


# ------------------------------------------------------------------------------ andar


def start(view: WorldView, ops: WorldOps, meeting_id: str) -> None:
    """A reunião começa com quem está na mesa."""
    found = view.entity(meeting_id)
    kind = str(found.attributes["tipo"])
    came = words(found.attributes.get("presentes"))
    people = [p for p in words(found.attributes["convidados"]) if p in came]
    missing = [p for p in words(found.attributes["convidados"]) if p not in came]
    length = cast(Mapping[str, Any], rules(view)["minutes"])[kind]
    ends = view.tick + ticks_of_minutes(view, float(length))
    ops.set_attributes(
        meeting_id,
        visible={
            "estado": RUNNING_NOW,
            "presentes": " ".join(people),
            "rodada": 1,
            "acaba_ate": ends,
            "comeca_ate": None,
        },
    )
    event: dict[str, Any] = {
        "meeting_id": meeting_id,
        "kind": kind,
        "project_id": str(found.attributes["projeto"]),
        "people": people,
        "ends_by_tick": ends,
    }
    if missing:
        event["missing"] = missing
    ops.emit("campsverso.office.meeting.started.v1", event)
    _give_turn(view, ops, meeting_id, people[0])


def _give_turn(view: WorldView, ops: WorldOps, meeting_id: str, who: str) -> None:
    until = view.tick + ticks_of_minutes(view, float(rules(view)["turn_minutes"]))
    ops.set_attributes(meeting_id, visible={"vez": who, "vez_ate": until})


def next_turn(view: WorldView, ops: WorldOps, meeting_id: str) -> None:
    """Passa a vez ao próximo da mesa; depois do último da última rodada, a reunião acaba."""
    found = view.entity(meeting_id)
    people = words(found.attributes["presentes"])
    at = people.index(str(found.attributes["vez"])) + 1
    if at < len(people):
        _give_turn(view, ops, meeting_id, people[at])
        return
    if _int(found, "rodada") < _int(found, "rodadas"):
        ops.set_attributes(meeting_id, visible={"rodada": _int(found, "rodada") + 1})
        _give_turn(view, ops, meeting_id, people[0])
        return
    close(view, ops, meeting_id, "completa")


def skip(view: WorldView, ops: WorldOps, meeting_id: str, reason: str) -> None:
    """A vez passa sem fala: a pessoa não tem o que dizer, saiu, ou o tempo dela venceu."""
    found = view.entity(meeting_id)
    ops.emit(
        "campsverso.office.meeting.passed.v1",
        {
            "meeting_id": meeting_id,
            "avatar_id": str(found.attributes["vez"]),
            "round": _int(found, "rodada"),
            "reason": reason,
        },
    )
    next_turn(view, ops, meeting_id)


def close(view: WorldView, ops: WorldOps, meeting_id: str, reason: str) -> None:
    """A reunião acaba, com o que ela tem, e o projeto segue."""
    found = view.entity(meeting_id)
    kind, project_id = str(found.attributes["tipo"]), str(found.attributes["projeto"])
    ops.set_attributes(
        meeting_id,
        visible={
            "estado": ENDED,
            "vez": None,
            "vez_ate": None,
            "comeca_ate": None,
            "acaba_ate": None,
            "motivo": reason,
        },
    )
    event: dict[str, Any] = {
        "meeting_id": meeting_id,
        "kind": kind,
        "project_id": project_id,
        "reason": reason,
        "spoke": list(dict.fromkeys(words(found.attributes.get("falaram")))),
    }
    if kind == OPEN_MEETING:
        event["questions"] = len(questions(view, project_id))
    if found.attributes.get("pedido"):
        event["ticket_id"] = str(found.attributes["pedido"])
    ops.emit("campsverso.office.meeting.closed.v1", event)
    if reason == "tempo":
        limit = cast(Mapping[str, Any], rules(view)["minutes"])[kind]
        limit_reached(ops, "reuniao_tempo", "encerrou", project_id, int(limit))
    owner = project(view, project_id)
    if (
        kind == OPEN_MEETING
        and not isinstance(owner, Rejection)
        and owner.attributes.get("estado") == OPENING
    ):
        after_opening(view, ops, project_id)


def after_opening(view: WorldView, ops: WorldOps, project_id: str) -> None:
    """O projeto depois da reunião ou de uma resposta: espera o proprietário enquanto há pergunta;
    sem nenhuma, quem planeja escreve a especificação."""
    if waiting_questions(view, project_id):
        ops.set_attributes(project_id, visible={"estado": ASKING})
        return
    ops.set_attributes(
        project_id,
        visible={"estado": SPECIFYING, "espec_parada": None},
        hidden={SPECIFY_LEFT: int(rules(view)["specify_minutes"])},
    )


def limit_reached(ops: WorldOps, limit: str, outcome: str, about: str, threshold: int) -> None:
    ops.emit(
        LIMIT_REACHED,
        {
            "limit": limit,
            "who": "reuniao",
            "outcome": outcome,
            "threshold": threshold,
            "about": about,
        },
    )


def cancel(view: WorldView, ops: WorldOps, project_id: str) -> None:
    """O projeto foi arquivado: a reunião e as perguntas dele acabam com ele."""
    for found in meetings(view):
        a = found.attributes
        if a.get("projeto") == project_id and a.get("estado") != ENDED:
            close(view, ops, found.entity_id, "cancelada")
    for question in waiting_questions(view, project_id):
        ops.set_attributes(question.entity_id, visible={"estado": CANCELLED})


# ------------------------------------------------------------------------------ as ações


def _live(ctx: ActionContext, state: str) -> EntityView | Rejection:
    found = live(ctx.view)
    target = ctx.params.get("target")
    if found is None or (target is not None and target != found.entity_id):
        return Rejection("no_meeting", "não há reunião agora")
    if found.attributes.get("estado") != state:
        return Rejection("wrong_state", f"a reunião está {found.attributes.get('estado')}")
    return found


def near_table(view: WorldView, avatar_id: str) -> bool:
    """Na mesa de reunião, ou em qualquer lugar da sala no mapa que não tem uma."""
    tables = view.entities(MEETING_TABLE)
    me = view.entity(avatar_id).position
    if not tables or me is None:
        return me is not None
    return any(t.position is not None and me.chebyshev(t.position) <= 2 for t in tables)


@dataclass(frozen=True)
class JoinMeeting(OfficeAction):
    """O convidado senta à mesa. Com a sessão aberta num pedido, ele fica nela."""

    name: str = "join_meeting"

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = _live(ctx, CALLED)
        if isinstance(found, Rejection):
            return found
        if ctx.avatar_id not in words(found.attributes["convidados"]):
            return Rejection("not_allowed", "você não foi chamado para esta reunião")
        if ctx.avatar_id in words(found.attributes.get("presentes")):
            return Rejection("already_there", "você já está na mesa")
        mine = doing(ctx.view, ctx.avatar_id)
        if mine is not None and mine.attributes.get("sessao"):
            return Rejection("busy", "a sessão do pedido continua: a reunião não a para")
        if not near_table(ctx.view, ctx.avatar_id):
            return Rejection("not_adjacent", "longe da mesa de reunião")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = _live(ctx, CALLED)
        assert not isinstance(found, Rejection)
        came = [*words(found.attributes.get("presentes")), ctx.avatar_id]
        visible: dict[str, Any] = {"presentes": " ".join(came)}
        if found.attributes.get("comeca_ate") is None:
            gather = float(rules(ctx.view)["gather_minutes"])
            visible["comeca_ate"] = ctx.view.tick + ticks_of_minutes(ctx.view, gather)
        ops.set_attributes(found.entity_id, visible=visible)
        if set(came) >= set(words(found.attributes["convidados"])):
            start(ctx.view, ops, found.entity_id)


def _my_turn(ctx: ActionContext) -> EntityView | Rejection:
    found = _live(ctx, RUNNING_NOW)
    if isinstance(found, Rejection):
        return found
    if found.attributes.get("vez") != ctx.avatar_id:
        return Rejection("not_your_turn", "a vez não é sua")
    return found


def _options(view: WorldView, raw: object) -> list[str] | Rejection:
    limits = rules(view)
    most, longest = int(limits["options_max"]), int(limits["option_max"])
    if not isinstance(raw, list) or not 2 <= len(cast(list[Any], raw)) <= most:
        return Rejection("invalid_params", f"options tem de 2 a {most} opções")
    found: list[str] = []
    for item in cast(list[Any], raw):
        value = " ".join(item.split()) if isinstance(item, str) else ""
        if not 0 < len(value) <= longest:
            return Rejection("invalid_params", f"cada opção tem de 1 a {longest} caracteres")
        found.append(value)
    if len(set(found)) != len(found):
        return Rejection("invalid_params", "as opções se repetem")
    return found


def _listed(raw: object) -> list[Any] | None:
    """Uma lista de um parâmetro opcional: vazia sem ele, `None` quando não é uma lista."""
    if raw is None:
        return []
    return cast(list[Any], raw) if isinstance(raw, list) else None


def items_of(view: WorldView, model: str) -> list[str]:
    """Os itens das perguntas mínimas que valem no modelo do projeto."""
    asked = cast(Mapping[str, list[str]], rules(view)["items"])
    return [item for item, models in asked.items() if model in models]


@dataclass(frozen=True)
class SayMeeting(OfficeAction):
    """A fala de quem está com a vez. Na abertura, traz as perguntas e os itens que o pedido já
    responde; na de rota, a saída que a pessoa apoia; no repasse, o gerente dá a ordem do dia."""

    name: str = "say_meeting"

    def _parts(self, ctx: ActionContext, found: EntityView) -> dict[str, Any] | Rejection:
        said = text(ctx.params, "text", int(rules(ctx.view)["text_max"]), required=True)
        if isinstance(said, Rejection):
            return said
        parts: dict[str, Any] = {"text": said}
        kind = found.attributes["tipo"]
        if kind == OPEN_MEETING:
            extra = self._questions(ctx, str(found.attributes["projeto"]))
        elif kind == ROUTE:
            extra = self._choice(ctx)
        else:
            extra = self._order(ctx, str(found.attributes["projeto"]))
        return extra if isinstance(extra, Rejection) else {**parts, **extra}

    def _questions(self, ctx: ActionContext, project_id: str) -> dict[str, Any] | Rejection:
        owner = project(ctx.view, project_id)
        assert not isinstance(owner, Rejection)
        items = items_of(ctx.view, str(owner.attributes.get("modelo")))
        covered = _listed(ctx.params.get("covered"))
        if covered is None or any(c not in items for c in covered):
            return Rejection("invalid_params", f"covered são itens de {items}")
        raw = _listed(ctx.params.get("questions"))
        most = int(rules(ctx.view)["questions_per_turn"])
        if raw is None or len(raw) > most:
            return Rejection("invalid_params", f"questions tem até {most} perguntas")
        found: list[dict[str, Any]] = []
        for one in raw:
            question = self._question(ctx.view, one, items)
            if isinstance(question, Rejection):
                return question
            found.append(question)
        return {"covered": [str(c) for c in dict.fromkeys(covered)], "ask": found}

    def _question(
        self, view: WorldView, raw: object, items: Sequence[str]
    ) -> dict[str, Any] | Rejection:
        if not isinstance(raw, Mapping):
            return Rejection("invalid_params", "cada pergunta tem item, question e options")
        one = cast(Mapping[str, Any], raw)
        if one.get("item") not in items:
            return Rejection("invalid_params", f"item é um de {list(items)}")
        question = text(one, "question", int(rules(view)["question_max"]), required=True)
        if isinstance(question, Rejection):
            return question
        why = text(one, "why", int(rules(view)["why_max"]), required=False)
        if isinstance(why, Rejection):
            return why
        options = _options(view, one.get("options"))
        if isinstance(options, Rejection):
            return options
        best = one.get("recommended", 1)
        if not isinstance(best, int) or isinstance(best, bool) or not 1 <= best <= len(options):
            return Rejection("invalid_params", f"recommended é de 1 a {len(options)}")
        return {
            "item": str(one["item"]),
            "question": question,
            "why": why,
            "options": options,
            "recommended": best,
        }

    def _choice(self, ctx: ActionContext) -> dict[str, Any] | Rejection:
        choice = ctx.params.get("choice")
        if choice not in CHOICES:
            return Rejection("invalid_params", f"choice é uma de {list(CHOICES)}")
        return {"choice": str(choice)}

    def _order(self, ctx: ActionContext, project_id: str) -> dict[str, Any] | Rejection:
        raw = _listed(ctx.params.get("order"))
        if raw is None or len(raw) > 10:
            return Rejection("invalid_params", "order tem até 10 linhas")
        if not raw:
            return {}
        if role(ctx.view, ctx.avatar_id) != MANAGER:
            return Rejection("not_allowed", "quem fecha a ordem do dia é o gerente")
        numbers = {_int(t, "numero"): t for t in tickets(ctx.view)}
        order: list[dict[str, Any]] = []
        for one in raw:
            line: Mapping[str, Any] = (
                cast(Mapping[str, Any], one) if isinstance(one, Mapping) else {}
            )
            number, dev = line.get("ticket_number"), line.get("avatar_id")
            found = numbers.get(number) if isinstance(number, int) else None
            if found is None or found.attributes.get("projeto") != project_id:
                return Rejection("invalid_params", f"{number!r} não é um pedido do projeto")
            if dev not in devs(ctx.view):
                return Rejection("invalid_params", f"avatar_id é um de {devs(ctx.view)}")
            if any(done["ticket_number"] == number for done in order):
                return Rejection("invalid_params", f"o pedido {number} aparece duas vezes")
            order.append({"ticket_number": number, "avatar_id": str(dev)})
        return {"order": order}

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = _my_turn(ctx)
        if isinstance(found, Rejection):
            return found
        parts = self._parts(ctx, found)
        return parts if isinstance(parts, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = _my_turn(ctx)
        assert not isinstance(found, Rejection)
        parts = self._parts(ctx, found)
        assert not isinstance(parts, Rejection)
        meeting_id, project_id = found.entity_id, str(found.attributes["projeto"])
        spoke = [*words(found.attributes.get("falaram")), ctx.avatar_id]
        ops.spawn(
            SpawnDef(
                f"{meeting_id}-fala-{len(spoke):02d}",
                SPEECH,
                attributes={
                    "reuniao": meeting_id,
                    "ordem": len(spoke),
                    "quem": ctx.avatar_id,
                    "rodada": _int(found, "rodada"),
                    "texto": parts["text"],
                    "cobertos": " ".join(parts.get("covered") or ()) or None,
                    "saida": parts.get("choice"),
                    "tick": ctx.view.tick,
                },
            )
        )
        ops.set_attributes(meeting_id, visible={"falaram": " ".join(spoke)})
        event: dict[str, Any] = {
            "meeting_id": meeting_id,
            "avatar_id": ctx.avatar_id,
            "round": _int(found, "rodada"),
            "text": parts["text"],
        }
        event.update({k: parts[k] for k in ("covered", "choice", "order") if parts.get(k)})
        ops.emit("campsverso.office.meeting.said.v1", event)
        for question in parts.get("ask") or ():
            self._ask(ctx, ops, meeting_id, project_id, question)
        for line in parts.get("order") or ():
            _first(ctx.view, ops, int(line["ticket_number"]), str(line["avatar_id"]))
        next_turn(ctx.view, ops, meeting_id)

    def _ask(
        self,
        ctx: ActionContext,
        ops: WorldOps,
        meeting_id: str,
        project_id: str,
        question: Mapping[str, Any],
    ) -> None:
        """A pergunta vai ao proprietário: uma por item, e até o teto da reunião."""
        mine = questions(ctx.view, project_id)
        full = len(mine) >= int(rules(ctx.view)["questions_max"])
        if full or any(q.attributes.get("item") == question["item"] for q in mine):
            return  # a segunda sobre o mesmo item, ou a sexta: a primeira que veio vale
        number = ops.next_seq("pergunta")
        question_id = f"pergunta-{number:03d}"
        ops.spawn(
            SpawnDef(
                question_id,
                QUESTION,
                attributes={
                    "numero": number,
                    "projeto": project_id,
                    "reuniao": meeting_id,
                    "item": question["item"],
                    "pergunta": question["question"],
                    "porque": question["why"] or None,
                    "opcoes": SEP.join(question["options"]),
                    "recomendada": question["recommended"],
                    "quem": ctx.avatar_id,
                    "estado": ASKED,
                    "como": None,
                    "opcao": None,
                    "resposta": None,
                    "tick": ctx.view.tick,
                },
            )
        )
        event: dict[str, Any] = {
            "question_id": question_id,
            "number": number,
            "project_id": project_id,
            "meeting_id": meeting_id,
            "item": question["item"],
            "question": question["question"],
            "options": question["options"],
            "recommended": question["recommended"],
            "avatar_id": ctx.avatar_id,
        }
        if question["why"]:
            event["why"] = question["why"]
        ops.emit("campsverso.office.question.raised.v1", event)


def _first(view: WorldView, ops: WorldOps, number: int, dev: str) -> None:
    """A ordem do dia: o pedido fica com o dev, se ele ainda está a fazer e é da função dele. O que
    não cabe fica como estava, sem derrubar o resto da ordem."""
    found = next((t for t in tickets(view) if t.attributes["numero"] == number), None)
    if found is None or found.attributes.get("estado") != TODO:
        return
    function, mine = found.attributes.get("funcao"), functions_of(view, dev)
    if function is not None and mine is not None and str(function) not in mine:
        return
    ops.set_attributes(found.entity_id, visible={"para": dev})


@dataclass(frozen=True)
class PassMeeting(OfficeAction):
    """Quem está com a vez não tem o que dizer: a reunião segue."""

    name: str = "pass_meeting"

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = _my_turn(ctx)
        return found if isinstance(found, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = _my_turn(ctx)
        assert not isinstance(found, Rejection)
        skip(ctx.view, ops, found.entity_id, "nada")


@dataclass(frozen=True)
class CloseMeeting(OfficeAction):
    """O proprietário encerra a reunião pela tela: ela acaba com o que tem."""

    name: str = "close_meeting"

    def check(self, ctx: ActionContext) -> Rejection | None:
        if live(ctx.view) is None:
            return Rejection("no_meeting", "não há reunião agora")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = live(ctx.view)
        assert found is not None
        close(ctx.view, ops, found.entity_id, "encerrada")


# ------------------------------------------------------------------------------ o relógio


def walk(ctx: SystemContext, ops: WorldOps) -> None:
    """A cada minuto: a reunião de agora anda sozinha, ou o kernel chama a próxima."""
    view = ctx.view
    found = live(view)
    if found is None:
        _call_next(view, ops)
        return
    a = found.attributes
    if a.get("estado") == RUNNING_NOW:
        if view.tick >= _int(found, "acaba_ate"):
            close(view, ops, found.entity_id, "tempo")
        elif not view.present(str(a["vez"])):
            skip(view, ops, found.entity_id, "saiu")
        elif view.tick >= _int(found, "vez_ate"):
            skip(view, ops, found.entity_id, "tempo")
        return
    came = [p for p in words(a.get("presentes")) if view.present(p)]
    if came != words(a.get("presentes")):  # quem foi embora antes do começo não conta
        ops.set_attributes(
            found.entity_id,
            visible={
                "presentes": " ".join(came) or None,
                **({} if came else {"comeca_ate": None}),
            },
        )
    if came and view.tick >= _int(found, "comeca_ate"):
        start(view, ops, found.entity_id)
        return
    someone = any(view.present(p) for p in words(a["convidados"]) if role(view, p) == DEV)
    if came or not someone or at_lunch(view):
        return  # sem ninguém no escritório, a espera não conta
    left = int(cast(int, found.hidden.get("restam", 0))) - 1
    ops.set_attributes(found.entity_id, hidden={"restam": max(left, 0)})
    if left <= 0:
        close(view, ops, found.entity_id, "ninguem")


def _call_next(view: WorldView, ops: WorldOps) -> None:
    """As reuniões que se chamam sozinhas, por regra: a de rota, para a entrega que travou, e o
    repasse, na manhã do projeto que atravessou a noite."""
    automatic = bool(rules(view).get("automatic"))
    for found in tickets(view):
        if found.attributes.get("rota") != PENDING_ROUTE:
            continue
        owner = project(view, found.attributes.get("projeto"))
        stuck = (
            not isinstance(owner, Rejection)
            and owner.attributes.get("estado") in PROJECT_WORKING
            and found.attributes.get("escalado")
            and found.attributes.get("funcao") != PLAN_FUNCTION
        )
        here = [d for d in devs(view) if view.present(d)]
        if not automatic or not stuck or not here or not _room(view, ops, owner, "rota"):
            ops.set_attributes(found.entity_id, visible={"rota": NO_ROUTE})
            continue
        assert not isinstance(owner, Rejection)
        number, returns = found.attributes["numero"], found.attributes.get("voltas") or 0
        agenda = (
            f"O pedido {number}, {found.attributes['titulo']}, já voltou {returns} vezes. "
            f"O motivo da última: {found.attributes.get('comentario') or 'não dito'}"
        )
        call(view, ops, ROUTE, owner.entity_id, agenda, here, found.entity_id)
        return
    if automatic:
        _daily(view, ops)


def _room(view: WorldView, ops: WorldOps, owner: EntityView | Rejection, about: str) -> bool:
    """Se o dia do projeto ainda cabe uma reunião."""
    if isinstance(owner, Rejection):
        return False
    most = int(rules(view)["per_day"])
    if today_count(view, owner.entity_id) < most:
        return True
    limit_reached(ops, "reunioes_por_dia", "recusou", owner.entity_id, most)
    return False


def _daily(view: WorldView, ops: WorldOps) -> None:
    """O repasse: no começo do expediente, uma vez por dia, com o projeto aprovado num dia anterior,
    ao menos dois pedidos por fazer e dois devs na sala."""
    daily = cast(Mapping[str, Any], rules(view)["daily"])
    opens = minutes(str(section(view, "schedule")["opens"]))
    now = view.minute_of_day
    start_at = opens + int(daily["after_minutes"])
    if not workday(view) or not start_at <= now < start_at + int(daily["window_minutes"]):
        return
    here = [d for d in devs(view) if view.present(d)]
    for owner in projects(view):
        approved = owner.hidden.get(APPROVED_DAY)
        if (
            owner.attributes.get("estado") != RUNNING
            or not isinstance(approved, int)
            or approved >= view.day
            or owner.hidden.get("repasse_dia") == view.day
            or len(here) < int(daily["devs_min"])
        ):
            continue
        left = [
            t
            for t in tickets(view)
            if t.attributes.get("projeto") == owner.entity_id
            and t.attributes.get("estado") not in (ACCEPTED, ARCHIVED)
        ]
        ops.set_attributes(owner.entity_id, hidden={"repasse_dia": view.day})
        if len(left) < int(daily["tickets_min"]) or not _room(view, ops, owner, "repasse"):
            continue
        boss = manager(view)
        people = [*here, *([boss] if view.present(boss) else [])]
        call(view, ops, DAILY, owner.entity_id, daily_agenda(view, owner.entity_id), people)
        return


def daily_agenda(view: WorldView, project_id: str) -> str:
    """O projeto inteiro em poucas linhas: o que está feito, andando, livre e esperando."""
    groups: dict[str, list[str]] = {"feitos": [], "andando": [], "livres": [], "esperam": []}
    for t in tickets(view):
        a = t.attributes
        if a.get("projeto") != project_id or a.get("estado") == ARCHIVED:
            continue
        number, state = str(a["numero"]), a.get("estado")
        if state == ACCEPTED:
            groups["feitos"].append(number)
        elif state == TODO:
            ready = any(open_to(t, d) and blocked(view, t, d) is None for d in devs(view))
            groups["livres" if ready else "esperam"].append(number)
        else:
            mark = f"{number} ({a.get('dono')})" if state == DOING else number
            groups["andando"].append(mark)
    return "; ".join(f"{name}: {', '.join(found) or 'nenhum'}" for name, found in groups.items())


MEETING_ACTIONS: tuple[OfficeAction, ...] = (
    JoinMeeting(),
    SayMeeting(),
    PassMeeting(),
    CloseMeeting(),
)
MEETING_SYSTEM = OfficeSystem("meetings", "scheduled", 45, (CLOCK,), walk)
