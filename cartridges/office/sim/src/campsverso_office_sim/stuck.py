"""A trava, a reflexão e os freios do gerente (o plano do M32, §2; ADR-0103, decisões 2 a 5).

- **O detector** (`detect`), sem modelo: uma função pura do que a sessão deixou no pedido, rodada
  pelo kernel a cada `close_session`. Os sinais: a sessão que não mudou o diff nem os testes
  (`sem_mudanca`), a falha (`falha`) e a mesma falha pela terceira vez seguida (`mesmo_erro`). A
  pronta, a mão e a interrupção nunca disparam; a pausa só sem mudança. O gasto em 80% do teto
  fica com o teto que pausa (a parte 5).
- **A trava:** o pedido ganha o atributo `trava`, a próxima sessão não abre, e o dev reflete
  (`reflect`), escolhendo uma saída da lista fechada: `outro_jeito` (no máximo 2 por pedido),
  `perguntar`, `estacionar` ou `devolver`. Sem reflexão sobrando (3 por pedido), o kernel
  estaciona o pedido direto.
- **O estado `travado`** (`park`): fora do trabalho do dev, com o motivo na ficha e a nota
  guardada. Vai para ele o pedido que a reflexão estacionou ou devolveu, o que bateu no máximo de
  sessões ou de reflexões e o que o gerente pausou. O gerente o solta para "a fazer"
  (`release_ticket`), com as contas zeradas, ou o arquiva.
- **A pausa do gerente** (`pause_ticket` na ficha, o `/pausar` pelo telefone): sem sessão aberta,
  o pedido vai para `travado` na hora; com ela, a sessão das mãos para no próximo passo, e o pedido
  vai quando ela fechar.
- **O teto que estaciona** (`park_ticket`, o M32, §5): o pedido que bateu num freio de fora do
  kernel (o teto de gasto, que a guarda soma) é estacionado pelo próprio dev, sem sessão aberta,
  com o motivo e o fato da trava. O kernel não vê o gasto; o freio é do dev, e o gerente vê o
  porquê na ficha.
- **O teto do projeto** (o M35, ADR-0106, decisão 9): o mesmo estacionar, e o projeto fica
  `pausado`. Nenhum pedido dele sai mais do quadro, sem estacionar a fila inteira um por um. Soltar
  ou arquivar o pedido estacionado retoma o projeto; se o teto continuar estourado, o próximo dev o
  pausa de novo, antes de chamar um modelo.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    ActionContext,
    CommandContext,
    EntityView,
    Rejection,
    Scalar,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    BACK_TO,
    DOING,
    HAND_CANCELLED,
    HAND_OPEN_STATE,
    NO_CREDIT,
    NO_CREDIT_DAY,
    PARKED,
    PROJECT_PAUSED,
    TODO,
    OfficeAction,
    _at_board,  # pyright: ignore[reportPrivateUsage]
    able,
    devs,
    doing,
    manager,
    pause_project,
    resume_project,
    text,
    the,
    ticket,
    tickets,
)
from campsverso_office_sim.config import own, section
from campsverso_office_sim.limits import LIMIT_REACHED, limited

STUCK = "campsverso.office.ticket.stuck.v1"
CHOSEN = "campsverso.office.reflection.chosen.v1"
PARKED_EVENT = "campsverso.office.ticket.parked.v1"
RELEASED = "campsverso.office.ticket.released.v1"
PAUSE_REQUESTED = "campsverso.office.session.pause_requested.v1"
PAUSE_COMMAND = "campsverso.cmd.office.session.pause.v1"

NO_CHANGE, SAME_ERROR, FAILURE = "sem_mudanca", "mesmo_erro", "falha"
OTHER_WAY, ASK, PARK, GIVE_BACK = "outro_jeito", "perguntar", "estacionar", "devolver"
CHOICES = (OTHER_WAY, ASK, PARK, GIVE_BACK)
REFLECTIONS = "reflexoes_por_pedido"
OTHER_WAYS = "outro_jeito_por_pedido"
REASON_MAX = 600
STUCK_REASON = "stuck"  # o motivo da recusa da abertura com a trava
PAUSED_REASON = "paused"  # o motivo da recusa da abertura com a pausa pedida

# O que o estacionar, o soltar, a devolução e o arquivo limpam da trava e da pausa.
STUCK_CLEARED: dict[str, Scalar] = {"trava": None, "pausa_pedida": None}


def _int(attributes: Mapping[str, Scalar], key: str) -> int:
    value = attributes.get(key)
    return int(value) if isinstance(value, int) and not isinstance(value, bool) else 0


def numbers(view: Any) -> Mapping[str, Any]:
    """Os números da trava, no `office.yaml` (`sessions`)."""
    return section(view, "sessions")


def signature(ending: str, reason: str | None, tests: int | None) -> str:
    """A assinatura de uma falha: o motivo e os testes que passavam."""
    return f"{ending}|{reason or ''}|{'' if tests is None else tests}"[:200]


def detect(ending: str, changed: bool, *, same_error: int, times: int) -> str | None:
    """O sinal de trava de uma sessão que acabou de fechar, ou None.

    `times` é quantas vezes seguidas a mesma falha aconteceu, contando esta; `same_error`, a partir
    de quantas ela é o `mesmo_erro`."""
    if ending == "falha" and times >= same_error:
        return SAME_ERROR
    if ending in ("falha", "pausa") and not changed:
        return NO_CHANGE
    return FAILURE if ending == "falha" else None


def park(
    view: WorldView,
    found: EntityView,
    by: str,
    why: str,
    reason: str,
    ops: WorldOps,
    *,
    extra: Mapping[str, Scalar] | None = None,
) -> None:
    """O pedido vai para `travado`, com o motivo na ficha; a nota de passagem fica, e a mão aberta
    nele é cancelada, como no arquivo (ninguém espera mais a resposta)."""
    visible: dict[str, Scalar] = {
        **(extra or {}),
        "estado": PARKED,
        "travado_por": why,
        "motivo_trava": reason[:REASON_MAX],
        "sessao": None,
        "bloqueio": None,
        **STUCK_CLEARED,
    }
    hand = found.attributes.get("mao")
    if hand is not None:
        visible["mao"] = None
        if view.entity(str(hand)).attributes.get("estado") == HAND_OPEN_STATE:
            ops.set_attributes(str(hand), visible={"estado": HAND_CANCELLED}, hidden={"restam": 0})
    ops.set_attributes(found.entity_id, visible=visible)
    ops.emit(
        PARKED_EVENT,
        {
            "ticket_id": found.entity_id,
            "number": int(cast(int, found.attributes["numero"])),
            "by": by,
            "why": why,
            "reason": reason[:REASON_MAX],
        },
    )


def after_close(
    view: WorldView,
    found: EntityView,
    dev: str,
    session: int,
    closed: Mapping[str, Scalar],
    signal: str | None,
    ops: WorldOps,
) -> bool:
    """O que vem depois do fechamento, no mesmo passo do kernel: a pausa do gerente, o máximo de
    sessões e o detector, nesta ordem. `closed` são os atributos que o fechamento acabou de
    escrever; o pedido entregue logo depois (o pronto) nunca estaciona. Devolve se o pedido foi
    estacionado."""
    attributes = {**found.attributes, **closed}
    ending = str(closed["sessao_jeito"])
    if ending == "pronto":
        if attributes.get("pausa_pedida"):  # a entrega já vem: a pausa não tem mais o que parar
            ops.set_attributes(found.entity_id, visible={"pausa_pedida": None})
        return False
    if attributes.get("pausa_pedida"):
        park(view, found, manager(view), "pausa", "O gerente pausou o pedido.", ops)
        return True
    limit = int(own(view, dev, "sessions")["per_ticket"])
    opened = _int(attributes, "sessoes") - _int(attributes, "sessoes_base")
    if opened >= limit and ending != "mao":
        reason = f"O pedido teve {opened} sessões, o máximo, sem ficar pronto."
        park(view, found, dev, "sessoes", reason, ops)
        ops.emit(
            LIMIT_REACHED,
            {
                "limit": "sessoes_por_pedido",
                "who": dev,
                "outcome": "estacionou",
                "threshold": limit,
                "value": opened,
                "about": found.entity_id,
            },
        )
        return True
    if signal is None:
        return False
    reflections = _int(attributes, "reflexoes")
    most = int(own(view, dev, "sessions")["reflections_per_ticket"])
    stuck: dict[str, Any] = {
        "ticket_id": found.entity_id,
        "number": int(cast(int, attributes["numero"])),
        "dev": dev,
        "session": session,
        "signal": signal,
        "reflections": reflections,
    }
    if reflections >= most:
        ops.emit(STUCK, {**stuck, "parked": True})
        reason = f"O pedido travou ({signal}) depois de {reflections} reflexões, o máximo."
        park(view, found, dev, "reflexoes", reason, ops)
        ops.emit(
            LIMIT_REACHED,
            {
                "limit": REFLECTIONS,
                "who": dev,
                "outcome": "estacionou",
                "threshold": most,
                "value": reflections,
                "about": found.entity_id,
            },
        )
        return True
    ops.set_attributes(found.entity_id, visible={"trava": signal})
    ops.emit(STUCK, stuck)
    return False


# ------------------------------------------------------------------ a reflexão


def _stuck_ticket(ctx: ActionContext) -> EntityView | Rejection:
    mine = doing(ctx.view, ctx.avatar_id)
    if mine is None:
        return Rejection("no_ticket", "a reflexão é do pedido que você está fazendo")
    target = ctx.params.get("target")
    if target is not None and target != mine.entity_id:
        return Rejection("wrong_state", "a reflexão é do pedido que você está fazendo")
    if not mine.attributes.get("trava"):
        number = mine.attributes["numero"]
        return Rejection("not_stuck", f"o pedido {number} não está travado")
    return mine


def _reflection(ctx: ActionContext) -> dict[str, Any] | Rejection:
    params = ctx.params
    choice = params.get("choice")
    if choice not in CHOICES:
        return Rejection("invalid_params", f"choice é uma de {list(CHOICES)}")
    reason = text(params, "reason", REASON_MAX, required=True)
    if isinstance(reason, Rejection):
        return reason
    path = text(params, "path", REASON_MAX, required=choice == OTHER_WAY)
    if isinstance(path, Rejection):
        return path
    mechanical = params.get("mechanical", False)
    if not isinstance(mechanical, bool):
        return Rejection("invalid_params", "mechanical é verdadeiro ou falso")
    model = params.get("model")
    if model is not None and (not isinstance(model, str) or not model or len(model) > 128):
        return Rejection("invalid_params", "model é o nome do modelo da reflexão")
    return {
        "choice": str(choice),
        "reason": reason,
        "path": path,
        "mechanical": mechanical,
        "model": model,
    }


@dataclass(frozen=True)
class Reflect(OfficeAction):
    """O dev escolhe a saída do pedido travado (o M32, §2)."""

    name: str = "reflect"

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = _stuck_ticket(ctx)
        if isinstance(found, Rejection):
            return found
        given = _reflection(ctx)
        if isinstance(given, Rejection):
            return given
        if given["choice"] == OTHER_WAY:
            most = int(numbers(ctx.view)["other_ways_per_ticket"])
            tried = _int(found.attributes, "outros_jeitos")
            if tried >= most:
                why = f"o pedido {found.attributes['numero']} já tentou {tried} outros jeitos"
                return limited(
                    Rejection("limit", f"{why}: pergunte, estacione ou devolva"),
                    OTHER_WAYS,
                    ctx.avatar_id,
                    threshold=most,
                    value=tried,
                    about=found.entity_id,
                )
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found, given = _stuck_ticket(ctx), _reflection(ctx)
        assert not isinstance(found, Rejection)
        assert not isinstance(given, Rejection)
        attributes = found.attributes
        reflection = _int(attributes, "reflexoes") + 1
        choice = str(given["choice"])
        chosen: dict[str, Any] = {
            "ticket_id": found.entity_id,
            "number": int(cast(int, attributes["numero"])),
            "dev": ctx.avatar_id,
            "reflection": reflection,
            "signal": str(attributes["trava"]),
            "choice": choice,
            "reason": given["reason"],
        }
        if given["path"]:
            chosen["path"] = given["path"]
        if given["mechanical"]:
            chosen["mechanical"] = True
        if given["model"]:
            chosen["model"] = given["model"]
        counted: dict[str, Scalar] = {"reflexoes": reflection, "trava": None}
        ops.emit(CHOSEN, chosen)
        if choice in (PARK, GIVE_BACK):
            park(ctx.view, found, ctx.avatar_id, choice, str(given["reason"]), ops, extra=counted)
            return
        # Outro jeito e perguntar: a próxima sessão abre sem o freio da mudança, que a reflexão
        # (o caminho novo, ou a resposta do gerente) é a novidade.
        visible: dict[str, Scalar] = {**counted, "bloqueio": None, "sessao_jeito": None}
        if choice == OTHER_WAY:
            visible.update(
                {
                    "outros_jeitos": _int(attributes, "outros_jeitos") + 1,
                    "nota_proximo": str(given["path"]),
                    "nota_tentado": str(given["reason"]),
                    "nota_mecanica": False,
                }
            )
        ops.set_attributes(found.entity_id, visible=visible)


# ------------------------------------------------------------------ os freios do gerente


def _parked(ctx: ActionContext) -> EntityView | Rejection:
    found = ticket(ctx.view, ctx.params.get("target"))
    if isinstance(found, Rejection):
        return found
    if found.attributes.get("estado") != PARKED:
        return Rejection("wrong_state", f"o pedido {found.attributes['numero']} não está travado")
    return found


def _by_cap(ctx: ActionContext, found: EntityView) -> bool:
    """O pedido que o teto do projeto estacionou: o projeto dele está pausado (o M35). O da conta
    sem crédito é do proprietário, mesmo num projeto pausado."""
    target = found.attributes.get("projeto")
    if found.attributes.get(NO_CREDIT) is not None:
        return False
    if target is None or found.attributes.get("travado_por") != PARK:
        return False
    return ctx.view.entity(str(target)).attributes.get("estado") == PROJECT_PAUSED


def with_credit(view: WorldView, ops: WorldOps, dev: str) -> None:
    """O dev volta a pegar pedidos: alguém pôs crédito, ou mandou tentar de novo."""
    if view.entity(dev).attributes.get(NO_CREDIT) is not None:
        ops.set_attributes(dev, visible={NO_CREDIT: None, NO_CREDIT_DAY: None})


def release(
    view: WorldView,
    found: EntityView,
    comment: str | None,
    by: str,
    ops: WorldOps,
    *,
    assignee: str | None = None,
) -> None:
    """O pedido `travado` volta para "a fazer", sem dono, com as contas da sessão zeradas (a
    contagem recomeça daqui) e a nota guardada. Com `assignee`, ele é de outro dev, com as mãos
    dele, e não as do pedido (a ADR-0112)."""
    visible: dict[str, Scalar] = {
        "estado": TODO,
        "dono": None,
        "trabalho": 0,
        "travado_por": None,
        "motivo_trava": None,
        "sessoes_base": _int(found.attributes, "sessoes"),
        "reflexoes": 0,
        "outros_jeitos": 0,
        "falhas": 0,
        "interrupcoes": 0,
        "bloqueio": None,
        "sessao_jeito": None,
        **STUCK_CLEARED,
    }
    if found.attributes.get(NO_CREDIT) is not None:
        visible.update({NO_CREDIT: None, "com_dono": None})
    released: dict[str, Any] = {
        "ticket_id": found.entity_id,
        "number": int(cast(int, found.attributes["numero"])),
        "by": by,
    }
    if comment:
        visible["comentario"] = comment
        released["comment"] = comment
    if assignee is not None:
        visible.update({"para": assignee, "maos": None, "modelo": None})
    ops.set_attributes(found.entity_id, visible=visible)
    ops.emit(RELEASED, released)


@dataclass(frozen=True)
class ReleaseTicket(OfficeAction):
    """O gerente solta um pedido `travado`: ele volta para "a fazer", sem dono, com as contas da
    sessão zeradas (a contagem das sessões recomeça daqui) e a nota guardada."""

    name: str = "release_ticket"

    def _comment(self, ctx: ActionContext) -> str | Rejection:
        limit = int(section(ctx.view, "ticket")["comment_max"])
        return text(ctx.params, "comment", limit, required=False)

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = _at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = _parked(ctx)
        if isinstance(found, Rejection):
            return found
        if ctx.controller is not None and ctx.controller.type == "llm" and not _by_cap(ctx, found):
            # A mente solta só o que o teto do projeto parou, quando ele tem folga de novo (o M35).
            number = found.attributes["numero"]
            return Rejection("not_allowed", f"o pedido {number} quem solta é o proprietário")
        comment = self._comment(ctx)
        return comment if isinstance(comment, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found, comment = _parked(ctx), self._comment(ctx)
        assert not isinstance(found, Rejection)
        assert not isinstance(comment, Rejection)
        if found.attributes.get(NO_CREDIT) is not None:
            with_credit(ctx.view, ops, str(found.attributes["dono"]))
        resume_project(ctx.view, found, ops)
        release(ctx.view, found, comment or None, ctx.avatar_id, ops)


def request_pause(view: WorldView, found: EntityView, by: str, via: str, ops: WorldOps) -> None:
    """A pausa do gerente num pedido em "fazendo": sem sessão aberta, ele estaciona agora; com
    ela, quando ela fechar (`after_close`)."""
    now = found.attributes.get("sessao") is None
    ops.emit(
        PAUSE_REQUESTED,
        {
            "ticket_id": found.entity_id,
            "number": int(cast(int, found.attributes["numero"])),
            "by": by,
            "dev": str(found.attributes["dono"]),
            "via": via,
            "parked": now,
        },
    )
    if now:
        park(view, found, by, "pausa", "O gerente pausou o pedido.", ops)
    else:
        ops.set_attributes(found.entity_id, visible={"pausa_pedida": True})


def _pausable(found: EntityView) -> Rejection | None:
    number = found.attributes["numero"]
    if found.attributes.get("estado") != DOING:
        return Rejection("wrong_state", f"o pedido {number} não está em fazendo")
    if found.attributes.get("pausa_pedida"):
        return Rejection("wrong_state", f"a pausa do pedido {number} já foi pedida")
    return None


@dataclass(frozen=True)
class PauseTicket(OfficeAction):
    """O gerente pausa um pedido em "fazendo", pela ficha ("Pausar a sessão")."""

    name: str = "pause_ticket"

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = _at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = ticket(ctx.view, ctx.params.get("target"))
        return found if isinstance(found, Rejection) else _pausable(found)

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = ticket(ctx.view, ctx.params.get("target"))
        assert not isinstance(found, Rejection)
        request_pause(ctx.view, found, ctx.avatar_id, "tela", ops)


@dataclass(frozen=True)
class PhonePause:
    """`cmd.office.session.pause.v1`: o `/pausar <nome>` do telefone."""

    type: str = PAUSE_COMMAND

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        dev = str(ctx.data.get("dev"))
        if dev not in devs(ctx.view):
            return Rejection("invalid_params", f"não há dev {dev} no escritório")
        found = doing(ctx.view, dev)
        if found is None:
            who = the(ctx.view, dev)
            return Rejection(
                "no_ticket", f"{who[0].upper()}{who[1:]} não está fazendo nenhum pedido"
            )
        refused = _pausable(found)
        if refused is not None:
            return refused
        request_pause(ctx.view, found, manager(ctx.view), "telefone", ops)
        return None


# Os freios de fora do kernel com que o dev estaciona o pedido (`park_ticket`).
PROJECT_CAP = "teto_do_projeto"
OUTSIDE_LIMITS = ("teto_do_pedido", PROJECT_CAP, NO_CREDIT)
ACCOUNT = re.compile(r"^[a-z0-9_-]{1,64}$")


def _parkable(ctx: ActionContext) -> tuple[EntityView, str, str] | Rejection:
    mine = doing(ctx.view, ctx.avatar_id)
    if mine is None:
        return Rejection("no_ticket", "estacionar é do pedido que você está fazendo")
    target = ctx.params.get("target")
    if target is not None and target != mine.entity_id:
        return Rejection("wrong_state", "estacionar é do pedido que você está fazendo")
    if mine.attributes.get("sessao") is not None:
        number = mine.attributes["numero"]
        return Rejection("session_open", f"feche a sessão do pedido {number} antes")
    limit = ctx.params.get("limit")
    if limit not in OUTSIDE_LIMITS:
        return Rejection("invalid_params", f"limit é um de {list(OUTSIDE_LIMITS)}")
    if limit == PROJECT_CAP and mine.attributes.get("projeto") is None:
        number = mine.attributes["numero"]
        return Rejection("invalid_params", f"o pedido {number} não é de um projeto")
    account = ctx.params.get("account")
    if limit == NO_CREDIT and not (isinstance(account, str) and ACCOUNT.match(account)):
        return Rejection("invalid_params", "account é o laboratório da conta sem crédito")
    reason = text(ctx.params, "reason", REASON_MAX, required=True)
    if isinstance(reason, Rejection):
        return reason
    return mine, str(limit), reason


def free_returned(view: WorldView, ops: WorldOps, dev: str) -> None:
    """A conta do dev secou: os pedidos que voltaram a ele sem ninguém escolher ficam para quem
    puder, se há alguém (ADR-0113). O que o gerente deu a ele de propósito continua dele."""
    for found in tickets(view):
        if found.attributes.get("estado") != TODO or found.hidden.get(BACK_TO) != dev:
            continue
        if any(able(view, found, other) for other in devs(view) if other != dev):
            ops.set_attributes(found.entity_id, visible={"para": None}, hidden={BACK_TO: None})


@dataclass(frozen=True)
class ParkTicket(OfficeAction):
    """O dev estaciona o pedido que bateu num freio de fora do kernel: o teto de gasto (o M32, §5)
    ou a conta do laboratório sem crédito (a ADR-0112), com o laboratório em `account`. Nela, o
    kernel pergunta ao proprietário (`owner.py`), e o dev não pega outro pedido até a resposta."""

    name: str = "park_ticket"

    def check(self, ctx: ActionContext) -> Rejection | None:
        given = _parkable(ctx)
        return given if isinstance(given, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        given = _parkable(ctx)
        assert not isinstance(given, Rejection)
        found, limit, reason = given
        park(ctx.view, found, ctx.avatar_id, PARK, reason, ops)
        if limit == PROJECT_CAP:
            pause_project(ctx.view, found, ops)
        if limit == NO_CREDIT:
            account = str(ctx.params["account"])
            ops.set_attributes(found.entity_id, visible={NO_CREDIT: account})
            ops.set_attributes(
                ctx.avatar_id, visible={NO_CREDIT: account, NO_CREDIT_DAY: ctx.view.day}
            )
            free_returned(ctx.view, ops, ctx.avatar_id)
        ops.emit(
            LIMIT_REACHED,
            {
                "limit": limit,
                "who": ctx.avatar_id,
                "outcome": "estacionou",
                "about": found.entity_id,
                "detail": reason[:200],
            },
        )


STUCK_ACTIONS: tuple[OfficeAction, ...] = (
    Reflect(),
    ReleaseTicket(),
    PauseTicket(),
    ParkTicket(),
)
STUCK_COMMANDS = (PhonePause(),)

__all__ = [
    "CHOICES",
    "PARKED",
    "STUCK_ACTIONS",
    "STUCK_CLEARED",
    "STUCK_COMMANDS",
    "after_close",
    "detect",
    "park",
    "release",
    "request_pause",
    "signature",
    "with_credit",
]
