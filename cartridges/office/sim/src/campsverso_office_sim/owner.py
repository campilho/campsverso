"""A alçada do gerente no projeto (o M35, ADR-0106, decisão 5): o que ele leva ao proprietário pelo
telefone, e como dividir um pedido que não anda.

**A pergunta do gerente** (`ask_owner`) é uma mão levantada por ele, que já nasce no telefone: a
central da linha a trata como a de um dev. O assunto é um de quatro, pelo estado do quadro, e as
opções são do kernel, não de quem pergunta:

- `plano`: o plano do projeto espera a aprovação. O botão aprova, com `via: telefone` no fato;
- `entrega`: uma entrega de projeto espera o aceite, e o gerente não decidiu. O botão aceita;
- `travado`: uma entrega já voltou sozinha o máximo de vezes. O botão dá o pedido a outro dev ou o
  arquiva.

- `credito`: a conta de um laboratório ficou sem crédito e parou um pedido ou mais (a ADR-0112).
  Esta quem levanta é o kernel, em nome do gerente, uma por laboratório: nenhum modelo precisa
  decidir isso, e o do gerente pode ser do mesmo laboratório. "Já pus crédito" solta todos os
  parados por ele, e "Dar a outro dev" os passa a quem usa outra conta.

Nos três primeiros, o texto do proprietário devolve o pedido a quem o fez, com as palavras dele; no
crédito, solta os parados com elas. "Vejo na tela" deixa tudo como está e não pergunta de novo. A
mão do gerente não vence, e quem a responde é uma pessoa: o kernel recusa à mente responder a
própria pergunta. Se o assunto se resolve no quadro antes da resposta, a mão é cancelada no minuto
seguinte, e a resposta atrasada é recusada.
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
    DELIVERED,
    HAND_CANCELLED,
    HAND_OPEN_STATE,
    NO_CREDIT,
    NO_CREDIT_DAY,
    PARKED,
    PLAN_FUNCTION,
    PLANNING,
    PROJECT_WORKING,
    SIZES,
    AcceptTicket,
    OfficeAction,
    account_name,
    archive,
    at_board,
    devs,
    give_back,
    manager,
    mind_only_projects,
    spawn_ticket,
    text,
    ticket,
    tickets,
)
from campsverso_office_sim.config import HAND, functions_of, section, words
from campsverso_office_sim.hands import (
    PHONED,
    RAISED,
    SEP,
    AnswerHand,
    PhoneAnswer,
    options_of,
)
from campsverso_office_sim.projects import approve, project
from campsverso_office_sim.stuck import release, with_credit
from campsverso_office_sim.systems import OfficeSystem

SPLIT = "campsverso.office.ticket.split.v1"
PLAN, DELIVERY, STUCK, CREDIT = "plano", "entrega", "travado", "credito"
WITH_OWNER = "com_dono"  # no pedido: o proprietário disse que vê na tela
LATER = "Vejo na tela"
PAID, OTHER_DEV = "Já pus crédito", "Dar a outro dev"
OPTIONS: Mapping[str, tuple[str, ...]] = {
    PLAN: ("Aprovar o plano", LATER),
    DELIVERY: ("Aceitar no projeto", LATER),
    STUCK: (OTHER_DEV, "Arquivar o pedido", LATER),
}
PARTS = (2, 3)  # em quantos pedidos um se divide


def subject(view: WorldView, found: EntityView) -> str | None:
    """O que o pedido espera do gerente ou do proprietário, pelo estado do quadro, ou nada."""
    a = found.attributes
    if a.get("estado") == PARKED and a.get(NO_CREDIT) is not None:
        return CREDIT
    if a.get("estado") != DELIVERED or a.get("projeto") is None:
        return None
    owner = project(view, a["projeto"])
    if isinstance(owner, Rejection) or owner.attributes.get("estado") not in PROJECT_WORKING:
        return None
    if a.get("escalado"):
        return STUCK
    if a.get("funcao") == PLAN_FUNCTION:
        ready = owner.attributes.get("estado") == PLANNING and owner.attributes.get("plano")
        return PLAN if ready else None
    return DELIVERY if AcceptTicket().gate(found) is None else None


def asked(view: WorldView, found: EntityView) -> EntityView | None:
    """A pergunta aberta do gerente sobre o pedido."""
    return next(
        (
            h
            for h in view.entities(HAND)
            if h.attributes.get("assunto")
            and h.attributes.get("pedido") == found.entity_id
            and h.attributes.get("estado") == HAND_OPEN_STATE
        ),
        None,
    )


@dataclass(frozen=True)
class AskOwner(OfficeAction):
    """O gerente leva ao telefone um assunto do projeto, de qualquer lugar da sala: uma pergunta
    por assunto, com as opções do kernel."""

    name: str = "ask_owner"

    def _subject(self, ctx: ActionContext) -> tuple[EntityView, str] | Rejection:
        found = ticket(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        number, about = found.attributes["numero"], subject(ctx.view, found)
        if about is None:
            return Rejection("wrong_state", f"o pedido {number} não espera o proprietário")
        if about == CREDIT:
            return Rejection("wrong_state", f"a pergunta do pedido {number} é do kernel")
        if asked(ctx.view, found) is not None or found.attributes.get(WITH_OWNER):
            return Rejection("already_asked", f"o proprietário já sabe do pedido {number}")
        return found, about

    def check(self, ctx: ActionContext) -> Rejection | None:
        about = self._subject(ctx)
        if isinstance(about, Rejection):
            return about
        question = self._question(ctx)
        return question if isinstance(question, Rejection) else None

    def _question(self, ctx: ActionContext) -> str | Rejection:
        limit = int(section(ctx.view, "ticket")["comment_max"])
        return text(ctx.params, "question", limit, required=True)

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        about, question = self._subject(ctx), self._question(ctx)
        assert not isinstance(about, Rejection)
        assert not isinstance(question, Rejection)
        found, kind = about
        raise_question(ctx.view, ops, found, kind, question, OPTIONS[kind], ctx.avatar_id)


def raise_question(
    view: WorldView,
    ops: WorldOps,
    found: EntityView,
    kind: str,
    question: str,
    options: Sequence[str],
    by: str,
) -> None:
    """A mão do gerente ao proprietário, que já nasce no telefone."""
    number = ops.next_seq("mao")
    hand_id = f"mao-{number:03d}"
    ticket_number = int(cast(int, found.attributes["numero"]))
    ops.spawn(
        SpawnDef(
            hand_id,
            HAND,
            display_name=f"a pergunta do pedido {ticket_number}",
            attributes={
                "numero": number,
                "dev": by,
                "pedido": found.entity_id,
                "pedido_numero": ticket_number,
                "pergunta": question,
                "opcoes": SEP.join(options),
                "se_ninguem_responder": None,
                "estado": HAND_OPEN_STATE,
                "tick": view.tick,
                "dia": view.day,
                "resposta": None,
                "opcao": None,
                "por": None,
                "ligada": by,
                "assunto": kind,
            },
        )
    )
    raised: dict[str, Any] = {
        "hand_id": hand_id,
        "number": number,
        "avatar_id": by,
        "ticket_id": found.entity_id,
        "ticket_number": ticket_number,
        "question": question,
        "options": list(options),
        "about": kind,
    }
    ops.emit(RAISED, raised)
    ops.emit(PHONED, {**raised, "by": by})


def other_dev(view: WorldView, found: EntityView) -> str | None:
    """O primeiro dev da função do pedido que não é quem o fez, com crédito na conta, ou
    ninguém."""
    function = found.attributes.get("funcao")
    for dev in devs(view):
        mine = functions_of(view, dev)
        dry = view.entity(dev).attributes.get(NO_CREDIT) is not None
        if (
            dev != found.attributes.get("dono")
            and not dry
            and (function is None or mine is None or str(function) in mine)
        ):
            return dev
    return None


def _with_question(said: str, question: str, view: WorldView) -> str:
    """A resposta com a pergunta junto: o dev não viu a pergunta, e um "a primeira" sozinho não lhe
    diz nada. A pergunta é cortada no que sobra do comentário."""
    head = f"{said}\n\nA pergunta do gerente: "
    room = int(section(view, "ticket")["comment_max"]) - len(head)
    if room < 40:
        return said
    return head + (question if len(question) <= room else question[: room - 1].rstrip() + "…")


class OwnerDesk:
    """O que a resposta do proprietário faz, quando a mão é do gerente (`assunto`)."""

    def check(self, view: WorldView, hand: EntityView) -> Rejection | None:
        kind = hand.attributes.get("assunto")
        if kind is None or subject(view, view.entity(str(hand.attributes["pedido"]))) == kind:
            return None
        number = hand.attributes["pedido_numero"]
        return Rejection("wrong_state", f"o assunto do pedido {number} já foi resolvido")

    def settle(
        self,
        view: WorldView,
        ops: WorldOps,
        hand: EntityView,
        said: str,
        option: int | None,
        by: str,
        channel: str,
    ) -> None:
        kind = hand.attributes.get("assunto")
        if kind is None:
            return
        found = view.entity(str(hand.attributes["pedido"]))
        if kind == CREDIT:
            _settle_credit(view, ops, hand, None if option is not None else said, option, by)
            return
        if option is None:  # as palavras do proprietário: volta a quem fez
            maker = found.attributes.get("dono")
            why = _with_question(said, str(hand.attributes["pergunta"]), view)
            give_back(view, found, why, by, ops, assignee=None if maker is None else str(maker))
            return
        chosen = OPTIONS[str(kind)][option - 1]
        if chosen == LATER:
            ops.set_attributes(found.entity_id, visible={WITH_OWNER: True})
        elif kind == PLAN:
            owner = project(view, found.attributes["projeto"])
            assert not isinstance(owner, Rejection)  # `subject` confere
            approve(view, ops, owner, by, "telefone" if channel == "phone" else "tela")
        elif kind == DELIVERY:
            AcceptTicket().settle(found, by, ops)
        elif option == 1:
            why = found.attributes.get("comentario")
            give_back(view, found, str(why or said), by, ops, assignee=other_dev(view, found))
        else:
            archive(view, found, "O proprietário arquivou pelo telefone.", by, ops)


def _dry(view: WorldView, account: object) -> list[EntityView]:
    """Os pedidos estacionados pela conta de um laboratório, na ordem do quadro."""
    return [
        t
        for t in tickets(view)
        if subject(view, t) == CREDIT and t.attributes[NO_CREDIT] == account
    ]


def _settle_credit(
    view: WorldView,
    ops: WorldOps,
    hand: EntityView,
    said: str | None,
    option: int | None,
    by: str,
) -> None:
    """A resposta sobre a conta vale para todos os parados por ela."""
    account = view.entity(str(hand.attributes["pedido"])).attributes[NO_CREDIT]
    parked = _dry(view, account)
    chosen = PAID if option is None else options_of(hand)[option - 1]
    if chosen == PAID:
        for parked_one in parked:
            release(view, parked_one, said, by, ops)
        for dev in devs(view):
            if view.entity(dev).attributes.get(NO_CREDIT) == account:
                with_credit(view, ops, dev)
        return
    for parked_one in parked:
        other = other_dev(view, parked_one) if chosen == OTHER_DEV else None
        if other is not None:
            release(view, parked_one, None, by, ops, assignee=other)
        else:  # ninguém mais tem a função, ou o proprietário vê na tela
            ops.set_attributes(parked_one.entity_id, visible={WITH_OWNER: True})


def _ask_credit(view: WorldView, ops: WorldOps) -> None:
    """Uma pergunta por laboratório sem crédito, enquanto houver pedido parado por ele e o
    proprietário não tiver dito que vê na tela."""
    for account in sorted(
        {str(t.attributes[NO_CREDIT]) for t in tickets(view) if subject(view, t) == CREDIT}
    ):
        parked = _dry(view, account)
        if any(t.attributes.get(WITH_OWNER) or asked(view, t) is not None for t in parked):
            continue
        listed = [str(t.attributes["numero"]) for t in parked]
        which = (
            f"O pedido {listed[0]} parou"
            if len(listed) == 1
            else f"Os pedidos {', '.join(listed[:-1])} e {listed[-1]} pararam"
        )
        question = (
            f"A conta {account_name(account)} ficou sem crédito, ou bateu no teto de gasto dela."
            f" {which}. Quando houver crédito, eles voltam ao quadro."
        )
        able = other_dev(view, parked[0]) is not None
        options = (PAID, OTHER_DEV, LATER) if able else (PAID, LATER)
        raise_question(view, ops, parked[0], CREDIT, question, options, manager(view))


@dataclass(frozen=True)
class SplitTicket(OfficeAction):
    """O gerente divide um pedido de projeto que já voltou sozinho o máximo de vezes: nascem dois
    ou três, em fila, com a função, as dependências e a alçada do primeiro, e ele é arquivado. Quem
    dependia dele passa a esperar o último. O plano não cresce: a alçada é a mesma."""

    name: str = "split_ticket"

    def _parts(self, ctx: ActionContext) -> list[dict[str, str | None]] | Rejection:
        raw = ctx.params.get("parts")
        least, most = PARTS
        if not isinstance(raw, list) or not least <= len(cast(list[Any], raw)) <= most:
            return Rejection("invalid_params", f"parts tem de {least} a {most} pedidos")
        limits = section(ctx.view, "ticket")
        parts: list[dict[str, str | None]] = []
        for item in cast(list[Any], raw):
            if not isinstance(item, Mapping):
                return Rejection("invalid_params", "cada parte tem title, description e acceptance")
            given = cast(Mapping[str, Any], item)
            part: dict[str, str | None] = {}
            for key, required in (("title", True), ("description", False), ("acceptance", True)):
                value = text(given, key, int(limits[f"{key}_max"]), required=required)
                if isinstance(value, Rejection):
                    return value
                part[key] = value
            size = given.get("size", "P")
            if size not in SIZES:
                return Rejection("invalid_params", f"size é um de {list(SIZES)}")
            part["size"] = str(size)
            parts.append(part)
        return parts

    def _found(self, ctx: ActionContext) -> EntityView | Rejection:
        found = ticket(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        if subject(ctx.view, found) != STUCK or found.attributes.get("funcao") == PLAN_FUNCTION:
            number = found.attributes["numero"]
            return Rejection("wrong_state", f"o pedido {number} não é um que se divide")
        return found

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = self._found(ctx)
        if isinstance(found, Rejection):
            return found
        mine = mind_only_projects(ctx, found)
        if mine is not None:
            return mine
        parts = self._parts(ctx)
        return parts if isinstance(parts, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        board, found, parts = at_board(ctx), self._found(ctx), self._parts(ctx)
        assert not isinstance(board, Rejection)
        assert not isinstance(found, Rejection)
        assert not isinstance(parts, Rejection)
        a = found.attributes
        number = int(cast(int, a["numero"]))
        others = [t for t in tickets(ctx.view) if str(number) in words(t.attributes.get("depende"))]
        depends = [int(n) for n in words(a.get("depende"))]
        created: list[int] = []
        for part in parts:
            new = spawn_ticket(
                ops,
                board.entity_id,
                ctx.avatar_id,
                part,
                project=str(a["projeto"]),
                function=None if a.get("funcao") is None else str(a["funcao"]),
                depends=depends,
                clearance=words(a.get("alcada")),
            )
            created.append(new)
            depends = [new]  # em fila: a parte seguinte parte da anterior
        for other in others:
            needs = [
                str(created[-1]) if need == str(number) else need
                for need in words(other.attributes.get("depende"))
            ]
            ops.set_attributes(other.entity_id, visible={"depende": " ".join(needs)})
        owner = ctx.view.entity(str(a["projeto"]))
        listed = [*words(owner.attributes.get("pedidos")), *(str(n) for n in created)]
        ops.set_attributes(owner.entity_id, visible={"pedidos": " ".join(listed)})
        into = " e ".join(str(n) for n in created)
        archive(ctx.view, found, f"Dividido nos pedidos {into}.", ctx.avatar_id, ops)
        ops.emit(
            SPLIT,
            {
                "ticket_id": found.entity_id,
                "number": number,
                "by": ctx.avatar_id,
                "into": created,
            },
        )


def owner_hands(ctx: SystemContext, ops: WorldOps) -> None:
    """A cada minuto: a pergunta cujo assunto se resolveu no quadro é cancelada, a da conta sem
    crédito é feita, e no dia seguinte o dev da conta seca volta a tentar."""
    for dev in devs(ctx.view):
        a = ctx.view.entity(dev).attributes
        if a.get(NO_CREDIT) is not None and a.get(NO_CREDIT_DAY) != ctx.view.day:
            with_credit(ctx.view, ops, dev)
    _ask_credit(ctx.view, ops)
    for hand in ctx.view.entities(HAND):
        a = hand.attributes
        kind = a.get("assunto")
        if kind is None or a.get("estado") != HAND_OPEN_STATE:
            continue
        if subject(ctx.view, ctx.view.entity(str(a["pedido"]))) != kind:
            ops.set_attributes(hand.entity_id, visible={"estado": HAND_CANCELLED})


_DESK = OwnerDesk()
OWNER_ACTIONS: tuple[OfficeAction, ...] = (AskOwner(), SplitTicket(), AnswerHand(desk=_DESK))
OWNER_COMMANDS = (PhoneAnswer(desk=_DESK),)
OWNER_SYSTEM = OfficeSystem("owner_hands", "scheduled", 41, (EveryMinutes(1),), owner_hands)
