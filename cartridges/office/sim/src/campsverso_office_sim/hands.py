"""A mão levantada (o plano do M29, §2; ADR-0098, decisão 6 e o adendo de 5/dez): o dev pergunta ao
gerente o que não é dele decidir, e espera no pedido, sem trabalhar nele, até a resposta.

- **Levantar** (`raise_hand`, do dev): a pergunta, até quatro opções curtas (os botões) e o que o
  dev fará se ninguém responder. Só no pedido que ele está fazendo, uma mão aberta por dev, e as
  cotas por hora e por dia (`hands` no `office.yaml`). A mão é uma entidade do mundo (`mao-001`),
  sem lugar no mapa, que todos veem, como o pedido; o pedido guarda a mão aberta em `mao`, e o
  kernel recusa o trabalho e a entrega dele enquanto ela está aberta.
- **Responder** (`answer_hand`, do gerente, de qualquer lugar da sala): uma opção ou um texto.
- **Vencer** (o sistema `hands`, a cada minuto): a mão conta os minutos em que o dev está na sala,
  fora da hora do almoço, e vence no teto. O dev segue pelo "se ninguém responder", ou larga o
  pedido sem ele. A conta fica num atributo oculto, para não publicar um fato a cada minuto. A mão
  vencida nunca se levanta de novo sozinha.

- **Responder pelo telefone** (`cmd.office.hand.answer.v1`, da central da linha, o passo 3): o
  toque num botão ou a resposta citando a pergunta. O kernel confere como a resposta da tela e
  responde em nome do gerente, pelo canal `phone`.
- **Ligar** (`phone_hand`, do gerente, de qualquer lugar da sala; o passo 4): o gerente leva uma
  mão aberta ao telefone, uma vez por mão, e o fato `hand.phoned` é o que a central da linha manda
  ao celular. Quem liga é o telefonista, o gerente que ninguém assumiu; com o humano no gerente,
  ninguém liga, e ele responde na tela.
- **O recado** (`cmd.office.phone.note.v1`, da central, o passo 5): o texto que o usuário manda
  sem citar uma pergunta. Não muda o mundo: vira o `office.phone.noted`, de visibilidade observer,
  que a tela mostra e nenhuma mente lê.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol, cast

from campsverso_cartridge_api import (
    ActionContext,
    CommandContext,
    ControllerRef,
    EntityView,
    EveryMinutes,
    Rejection,
    SpawnDef,
    SystemContext,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    HAND_OPEN,
    HAND_OPEN_STATE,
    OfficeAction,
    doing,
    manager,
    text,
    ticket,
)
from campsverso_office_sim.config import HAND, at_lunch, own, section, ticks_of_minutes
from campsverso_office_sim.limits import limited
from campsverso_office_sim.systems import OfficeSystem

RAISED = "campsverso.office.hand.raised.v1"
ANSWERED = "campsverso.office.hand.answered.v1"
EXPIRED = "campsverso.office.hand.expired.v1"
PHONED = "campsverso.office.hand.phoned.v1"
ANSWER = "campsverso.cmd.office.hand.answer.v1"
NOTE = "campsverso.cmd.office.phone.note.v1"
NOTED = "campsverso.office.phone.noted.v1"
# Os estados da mão, no atributo `estado`.
# A mão de um pedido arquivado em andamento fica "cancelada" (`HAND_CANCELLED`, em actions.py).
OPEN, ANSWERED_STATE, EXPIRED_STATE = HAND_OPEN_STATE, "respondida", "vencida"
SEP = "\n"  # as opções num atributo só: os atributos são escalares
_NOTE = "anote no pedido e siga"  # o que a mente lê na recusa pela cota (o plano do M29, §4)


def rules(view: WorldView) -> Mapping[str, Any]:
    return section(view, "hands")


def hands(view: WorldView) -> list[EntityView]:
    """As mãos do mundo, na ordem em que foram levantadas."""
    return sorted(view.entities(HAND), key=lambda h: int(cast(int, h.attributes["numero"])))


def open_hand(view: WorldView, avatar_id: str) -> EntityView | None:
    """A mão aberta do dev, se há."""
    return next(
        (
            h
            for h in hands(view)
            if h.attributes.get("dev") == avatar_id and h.attributes.get("estado") == OPEN
        ),
        None,
    )


def options_of(hand: EntityView) -> list[str]:
    raw = hand.attributes.get("opcoes")
    return [] if not raw else str(raw).split(SEP)


def _options(params: Mapping[str, Any], view: WorldView) -> list[str] | Rejection:
    """As opções da pergunta: nenhuma (a resposta em texto), ou de duas a quatro, curtas."""
    raw = params.get("options")
    if raw is None or raw == []:
        return []
    if not isinstance(raw, list):
        return Rejection("invalid_params", "options é uma lista de textos")
    limits = rules(view)
    most, longest = int(limits["options_max"]), int(limits["option_max"])
    given = cast(list[Any], raw)
    if not 2 <= len(given) <= most:
        return Rejection("invalid_params", f"options tem de 2 a {most} opções")
    options: list[str] = []
    for item in given:
        if not isinstance(item, str) or not item.strip():
            return Rejection("invalid_params", "cada opção é um texto não vazio")
        value = " ".join(item.split())  # numa linha: o atributo guarda as opções separadas
        if len(value) > longest:
            return Rejection("invalid_params", f"cada opção tem até {longest} caracteres")
        options.append(value)
    if len(set(options)) != len(options):
        return Rejection("invalid_params", "as opções se repetem")
    return options


def _quota(view: WorldView, avatar_id: str, about: str) -> Rejection | None:
    """As cotas do dev (ADR-0098, decisão 7): tantas mãos por hora do mundo e por dia. A recusa
    deixa o registro da trava (`mao_por_hora` ou `mao_por_dia`), com o pedido. A ficha do dev pode
    trocar as cotas (o M34)."""
    limits = own(view, avatar_id, "hands")
    mine = [h for h in hands(view) if h.attributes.get("dev") == avatar_id]
    hour = ticks_of_minutes(view, 60)
    last_hour = [h for h in mine if view.tick - int(cast(int, h.attributes["tick"])) < hour]
    per_hour, per_day = int(limits["per_hour"]), int(limits["per_day"])
    if len(last_hour) >= per_hour:
        return limited(
            Rejection("quota", f"já são {len(last_hour)} mãos nesta hora: {_NOTE}"),
            "mao_por_hora",
            avatar_id,
            threshold=per_hour,
            value=len(last_hour),
            about=about,
        )
    today = [h for h in mine if h.attributes.get("dia") == view.day]
    if len(today) >= per_day:
        return limited(
            Rejection("quota", f"já são {len(today)} mãos hoje: {_NOTE}"),
            "mao_por_dia",
            avatar_id,
            threshold=per_day,
            value=len(today),
            about=about,
        )
    return None


@dataclass(frozen=True)
class RaiseHand(OfficeAction):
    """O dev levanta a mão no pedido que está fazendo, de onde estiver."""

    name: str = "raise_hand"

    def _ticket(self, ctx: ActionContext) -> EntityView | Rejection:
        mine = doing(ctx.view, ctx.avatar_id)
        target = ctx.params.get("target")
        if mine is None:
            return Rejection("no_ticket", "a mão é sobre o pedido que você está fazendo")
        if target is not None and target != mine.entity_id:
            found = ticket(ctx.view, target)
            if isinstance(found, Rejection):
                return found
            number = found.attributes["numero"]
            return Rejection("wrong_state", f"você não está fazendo o pedido {number}")
        return mine

    def _fields(self, ctx: ActionContext) -> tuple[str, list[str], str] | Rejection:
        limit = int(section(ctx.view, "ticket")["comment_max"])
        question = text(ctx.params, "question", limit, required=True)
        if isinstance(question, Rejection):
            return question
        options = _options(ctx.params, ctx.view)
        if isinstance(options, Rejection):
            return options
        fallback = text(ctx.params, "fallback", limit, required=False)
        if isinstance(fallback, Rejection):
            return fallback
        return question, options, fallback

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = self._ticket(ctx)
        if isinstance(found, Rejection):
            return found
        if open_hand(ctx.view, ctx.avatar_id) is not None:
            return Rejection(HAND_OPEN, "a sua mão já está levantada: espere a resposta")
        quota = _quota(ctx.view, ctx.avatar_id, found.entity_id)
        if quota is not None:
            return quota
        fields = self._fields(ctx)
        return fields if isinstance(fields, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found, fields = self._ticket(ctx), self._fields(ctx)
        assert not isinstance(found, Rejection)
        assert not isinstance(fields, Rejection)
        question, options, fallback = fields
        number = ops.next_seq("mao")
        hand_id = f"mao-{number:03d}"
        ticket_number = int(cast(int, found.attributes["numero"]))
        ops.spawn(
            SpawnDef(
                hand_id,
                HAND,
                display_name=f"a mão do pedido {ticket_number}",
                attributes={
                    "numero": number,
                    "dev": ctx.avatar_id,
                    "pedido": found.entity_id,
                    "pedido_numero": ticket_number,
                    "pergunta": question,
                    "opcoes": SEP.join(options) or None,
                    "se_ninguem_responder": fallback or None,
                    "estado": OPEN,
                    "tick": ctx.view.tick,
                    "dia": ctx.view.day,
                    "resposta": None,
                    "opcao": None,
                    "por": None,
                    "ligada": None,  # o gerente que levou a mão ao telefone (o passo 4)
                },
                hidden={"restam": int(rules(ctx.view)["expire_minutes"])},
            )
        )
        ops.set_attributes(found.entity_id, visible={"mao": hand_id})
        raised: dict[str, Any] = {
            "hand_id": hand_id,
            "number": number,
            "avatar_id": ctx.avatar_id,
            "ticket_id": found.entity_id,
            "ticket_number": ticket_number,
            "question": question,
        }
        if options:
            raised["options"] = options
        if fallback:
            raised["fallback"] = fallback
        ops.emit(RAISED, raised)


class Desk(Protocol):
    """O que a resposta a uma pergunta do gerente faz no quadro (o M35, `owner.py`)."""

    def check(self, view: WorldView, hand: EntityView) -> Rejection | None: ...

    def settle(
        self,
        view: WorldView,
        ops: WorldOps,
        hand: EntityView,
        said: str,
        option: int | None,
        by: str,
        channel: str,
    ) -> None: ...


def _hand(view: WorldView, target: object) -> EntityView | Rejection:
    found = next((h for h in view.entities(HAND) if h.entity_id == target), None)
    if found is None:
        return Rejection("invalid_params", f"{target!r} não é uma mão")
    if found.attributes.get("estado") != OPEN:
        number, state = found.attributes["pedido_numero"], found.attributes["estado"]
        return Rejection("wrong_state", f"a mão do pedido {number} já foi {state}")
    return found


def _answer(
    view: WorldView, hand: EntityView, params: Mapping[str, Any]
) -> tuple[str, int | None] | Rejection:
    """A resposta: uma opção (contada de 1) e, se quiser, um comentário; ou só o texto. Com a
    opção, o comentário vem depois dela ("um só: com a data no nome"), no mesmo limite."""
    options = options_of(hand)
    raw = params.get("option")
    limit = int(section(view, "ticket")["comment_max"])
    if raw is None:
        said = text(params, "text", limit, required=True)
        return said if isinstance(said, Rejection) else (said, None)
    if not isinstance(raw, int) or isinstance(raw, bool) or not 1 <= raw <= len(options):
        many = f"de 1 a {len(options)}" if options else "nenhuma: a mão não tem opções"
        return Rejection("invalid_params", f"option é {many}")
    chosen = options[raw - 1]
    said = text(params, "text", limit - len(chosen) - 2, required=False)
    if isinstance(said, Rejection):
        return said
    return (f"{chosen}: {said}" if said else chosen), raw


def answer(
    view: WorldView,
    ops: WorldOps,
    hand: EntityView,
    said: str,
    option: int | None,
    by: str,
    channel: str,
    controller: ControllerRef | None = None,
) -> None:
    """Responder a mão, pela tela ou pelo telefone: a mão fecha, e o pedido volta ao dev. Na
    tela, o fato diz quem respondeu pelo gerente (o passo 8): o humano ou a mente dele."""
    attributes = hand.attributes
    # O tipo de quem respondeu pela tela (o passo 8): o `/estado` conta as respostas da mente.
    kind = None if controller is None else controller.type
    ops.set_attributes(
        hand.entity_id,
        visible={
            "estado": ANSWERED_STATE,
            "resposta": said,
            "opcao": option,
            "por": by,
            "controlador": kind,
        },
    )
    ticket_id = str(attributes["pedido"])
    if view.entity(ticket_id).attributes.get("mao") == hand.entity_id:
        ops.set_attributes(ticket_id, visible={"mao": None})
    answered: dict[str, Any] = {
        "hand_id": hand.entity_id,
        "number": int(cast(int, attributes["numero"])),
        "avatar_id": str(attributes["dev"]),
        "ticket_id": ticket_id,
        "ticket_number": int(cast(int, attributes["pedido_numero"])),
        "by": by,
        "channel": channel,
        "answer": said,
    }
    if option is not None:
        answered["option"] = option
    if controller is not None:
        answered["controller"] = {"type": controller.type, "id": controller.id}
    ops.emit(ANSWERED, answered)


@dataclass(frozen=True)
class AnswerHand(OfficeAction):
    """O gerente responde uma mão levantada, de qualquer lugar da sala, pela fila do painel."""

    name: str = "answer_hand"
    desk: Desk | None = None

    def check(self, ctx: ActionContext) -> Rejection | None:
        hand = _hand(ctx.view, ctx.params.get("target"))
        if isinstance(hand, Rejection):
            return hand
        if hand.attributes.get("assunto") is not None:
            # A pergunta do gerente é para o proprietário: só uma pessoa a responde (o M35).
            if ctx.controller is None or ctx.controller.type != "human":
                return Rejection("not_allowed", "esta pergunta é do proprietário")
            settled = None if self.desk is None else self.desk.check(ctx.view, hand)
            if settled is not None:
                return settled
        said = _answer(ctx.view, hand, ctx.params)
        return said if isinstance(said, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        hand = _hand(ctx.view, ctx.params.get("target"))
        assert not isinstance(hand, Rejection)
        said = _answer(ctx.view, hand, ctx.params)
        assert not isinstance(said, Rejection)
        answer(ctx.view, ops, hand, said[0], said[1], ctx.avatar_id, "screen", ctx.controller)
        if self.desk is not None:
            self.desk.settle(ctx.view, ops, hand, said[0], said[1], ctx.avatar_id, "screen")


@dataclass(frozen=True)
class PhoneHand(OfficeAction):
    """O gerente leva uma mão aberta ao telefone, de qualquer lugar da sala, uma vez por mão: o
    fato `hand.phoned` leva a pergunta inteira, e a central da linha não precisa de mais nada."""

    name: str = "phone_hand"

    def check(self, ctx: ActionContext) -> Rejection | None:
        hand = _hand(ctx.view, ctx.params.get("target"))
        if isinstance(hand, Rejection):
            return hand
        if hand.attributes.get("ligada"):
            number = hand.attributes["pedido_numero"]
            return Rejection("wrong_state", f"a mão do pedido {number} já foi ao telefone")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        hand = _hand(ctx.view, ctx.params.get("target"))
        assert not isinstance(hand, Rejection)
        attributes = hand.attributes
        ops.set_attributes(hand.entity_id, visible={"ligada": ctx.avatar_id})
        phoned: dict[str, Any] = {
            "hand_id": hand.entity_id,
            "number": int(cast(int, attributes["numero"])),
            "avatar_id": str(attributes["dev"]),
            "ticket_id": str(attributes["pedido"]),
            "ticket_number": int(cast(int, attributes["pedido_numero"])),
            "by": ctx.avatar_id,
            "question": str(attributes["pergunta"]),
        }
        options = options_of(hand)
        if options:
            phoned["options"] = options
        if attributes.get("se_ninguem_responder"):
            phoned["fallback"] = str(attributes["se_ninguem_responder"])
        ops.emit(PHONED, phoned)


@dataclass(frozen=True)
class PhoneAnswer:
    """`cmd.office.hand.answer.v1`: a resposta que veio do telefone, pela central da linha (o M29).
    A mesma conferência da tela: a mão aberta, a opção entre as dela, o texto no limite. Quem
    responde é o gerente, que leva a pergunta ao celular do usuário."""

    type: str = ANSWER
    desk: Desk | None = None

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        hand = _hand(ctx.view, ctx.data.get("hand_id"))
        if isinstance(hand, Rejection):
            return hand
        settled = None if self.desk is None else self.desk.check(ctx.view, hand)
        if settled is not None:
            return settled
        said = _answer(ctx.view, hand, ctx.data)
        if isinstance(said, Rejection):
            return said
        by = manager(ctx.view)
        answer(ctx.view, ops, hand, said[0], said[1], by, "phone")
        if self.desk is not None:
            self.desk.settle(ctx.view, ops, hand, said[0], said[1], by, "phone")
        return None


@dataclass(frozen=True)
class PhoneNote:
    """`cmd.office.phone.note.v1`: o recado do telefone, do gerente, no tamanho da resposta."""

    type: str = NOTE

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        said = text(
            ctx.data, "text", int(section(ctx.view, "ticket")["comment_max"]), required=True
        )
        if isinstance(said, Rejection):
            return said
        ops.emit(NOTED, {"by": manager(ctx.view), "text": said})
        return None


def expire_hands(ctx: SystemContext, ops: WorldOps) -> None:
    """A cada minuto: cada mão aberta conta um minuto em que o dev está na sala, e vence no teto.
    A hora do almoço (na rua ou na copa) e a noite não contam."""
    view = ctx.view
    for hand in hands(view):
        attributes = hand.attributes
        if attributes.get("estado") != OPEN or attributes.get("assunto") is not None:
            continue  # a pergunta do gerente espera o proprietário, sem vencer (o M35)
        dev = str(attributes["dev"])
        if not view.present(dev) or at_lunch(view):
            continue
        left = int(cast(int, hand.hidden.get("restam", 0))) - 1
        if left > 0:
            ops.set_attributes(hand.entity_id, hidden={"restam": left})
            continue
        ticket_id = str(attributes["pedido"])
        ops.set_attributes(hand.entity_id, visible={"estado": EXPIRED_STATE}, hidden={"restam": 0})
        if view.entity(ticket_id).attributes.get("mao") == hand.entity_id:
            ops.set_attributes(ticket_id, visible={"mao": None})
        ops.emit(
            EXPIRED,
            {
                "hand_id": hand.entity_id,
                "number": int(cast(int, attributes["numero"])),
                "avatar_id": dev,
                "ticket_id": ticket_id,
                "ticket_number": int(cast(int, attributes["pedido_numero"])),
                "outcome": "fallback" if attributes.get("se_ninguem_responder") else "dropped",
            },
        )


# O `answer_hand` e o comando do telefone nascem em `owner.py`, com a mesa do proprietário.
HAND_ACTIONS: Sequence[OfficeAction] = (RaiseHand(), PhoneHand())
HAND_SYSTEM = OfficeSystem("hands", "scheduled", 40, (EveryMinutes(1),), expire_hands)
