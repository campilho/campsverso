"""A sessão como fato do mundo (o plano do M32, §1; ADR-0103).

Um pedido grande atravessa várias sessões de trabalho. Cada uma abre e fecha no kernel:

- **Abrir** (`open_session`, do dev): antes de a oficina abrir, o kernel confere os freios. A
  recusa deixa o registro da trava (`office.limit.reached.v1`).
- **Fechar** (`close_session`, do dev): o jeito de terminar, a nota de passagem, o hash do diff e
  os testes que passavam. O kernel guarda a nota no pedido (a próxima sessão abre com ela, mesmo
  depois de um reinício, do sono ou de uma troca de versão), confere se a sessão mudou algo e decide
  se a próxima pode abrir (`bloqueio`).

Os freios, em números do cartucho (`sessions` no `office.yaml`):
- as sessões por pedido (8): a nona não abre;
- a sessão sem mudança: a próxima só abre se a anterior mudou o diff ou passou mais testes, salvo
  depois de uma mão (a resposta é a novidade) ou de uma interrupção (o que parou veio de fora).

A entrega e a mão vêm depois do fechamento, cada uma com a ação dela. O arquivo do pedido (o
cancelar) e a devolução limpam a sessão aberta e o bloqueio.
"""

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    ActionContext,
    EntityView,
    Rejection,
    Scalar,
    WorldOps,
)
from campsverso_office_sim.actions import (
    DOING,
    PROFILES,
    OfficeAction,
    doing,
    ticket,
    waiting,
)
from campsverso_office_sim.config import own
from campsverso_office_sim.limits import limited
from campsverso_office_sim.stuck import (
    PAUSED_REASON,
    STUCK_REASON,
    after_close,
    detect,
    numbers,
    signature,
)

# Os esforços que a sessão registra (o M38): os da porta de modelo.
EFFORTS = ("low", "medium", "high", "xhigh", "max")
OPENED = "campsverso.office.session.opened.v1"
CLOSED = "campsverso.office.session.closed.v1"
LIMIT_REACHED = "campsverso.office.limit.reached.v1"
ENDINGS = ("pronto", "mao", "pausa", "interrupcao", "falha")
# Depois delas, a próxima sessão abre mesmo sem mudança.
EXEMPT = frozenset({"mao", "interrupcao"})
PER_TICKET = "sessoes_por_pedido"
NO_CHANGE = "sessao_sem_mudanca"
# O diff vazio: o de um pedido antes da primeira sessão.
EMPTY_DIFF = hashlib.sha256(b"").hexdigest()
NOTE_FIELDS = (
    ("did", "nota_feito"),
    ("left", "nota_falta"),
    ("next", "nota_proximo"),
    ("tried", "nota_tentado"),
)
NOTE_MAX = 600
HARNESS_MAX = 40
MODEL_MAX = 128
REASON_MAX = 80
SESSION_OPEN = "session_open"  # o motivo da recusa com uma sessão ainda aberta
BLOCKED = "blocked"  # o motivo da recusa por um freio


def per_ticket(view: Any, dev: str) -> int:
    """Quantas sessões um pedido do dev pode ter: o padrão do gênero, ou o da ficha (o M34)."""
    return int(own(view, dev, "sessions")["per_ticket"])


def _int(attributes: Mapping[str, Scalar], key: str) -> int:
    value = attributes.get(key)
    return int(value) if isinstance(value, int) and not isinstance(value, bool) else 0


def _token(params: Mapping[str, Any], key: str, limit: int) -> str | Rejection | None:
    raw = params.get(key)
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str) or len(raw) > limit or not raw.strip() or " " in raw:
        return Rejection("invalid_params", f"{key} é um nome curto, sem espaços")
    return raw


def _mine(ctx: ActionContext) -> EntityView | Rejection:
    """O pedido que o dev está fazendo, e o `target`, se veio, tem de ser ele."""
    mine = doing(ctx.view, ctx.avatar_id)
    target = ctx.params.get("target")
    if mine is None:
        return Rejection("no_ticket", "a sessão é do pedido que você está fazendo")
    if target is not None and target != mine.entity_id:
        found = ticket(ctx.view, target)
        if isinstance(found, Rejection):
            return found
        number = found.attributes["numero"]
        return Rejection("wrong_state", f"você não está fazendo o pedido {number}")
    return mine


def blocked_by(attributes: Mapping[str, Scalar], limit: int) -> str | None:
    """O freio que impede a próxima sessão do pedido, pelo que ficou nele: None se ela pode
    abrir."""
    # Desde a última vez que o gerente soltou o pedido (`sessoes_base`), que zera a conta.
    opened = _int(attributes, "sessoes") - _int(attributes, "sessoes_base")
    if opened >= limit:
        return PER_TICKET
    if opened == 0:
        return None
    ending = attributes.get("sessao_jeito")
    if ending is None or ending in EXEMPT or ending == "pronto":
        return None  # sem jeito: a devolução ou o arquivo limparam, e a novidade é do gerente
    return None if attributes.get("sessao_mudou") else NO_CHANGE


@dataclass(frozen=True)
class OpenSession(OfficeAction):
    """O dev abre uma sessão de trabalho no pedido que está fazendo, antes da oficina."""

    name: str = "open_session"

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = _mine(ctx)
        if isinstance(found, Rejection):
            return found
        hand = waiting(found)
        if hand is not None:
            return hand
        number = found.attributes["numero"]
        current = found.attributes.get("sessao")
        if current is not None:
            return Rejection(SESSION_OPEN, f"a sessão {current} do pedido {number} está aberta")
        for key, limit in (("harness", HARNESS_MAX), ("model", MODEL_MAX)):
            given = _token(ctx.params, key, limit)
            if isinstance(given, Rejection):
                return given
        if _token(ctx.params, "harness", HARNESS_MAX) is None:
            return Rejection("invalid_params", "harness diz as mãos da sessão")
        shape = _shape(ctx.params)
        if shape is not None:
            return shape
        if found.attributes.get("pausa_pedida"):
            return Rejection(PAUSED_REASON, f"o gerente pausou o pedido {number}")
        if found.attributes.get("trava"):
            return Rejection(STUCK_REASON, f"o pedido {number} travou: reflita antes da sessão")
        limit = per_ticket(ctx.view, ctx.avatar_id)
        brake = found.attributes.get("bloqueio") or blocked_by(found.attributes, limit)
        if brake is None:
            return None
        opened = _int(found.attributes, "sessoes") - _int(found.attributes, "sessoes_base")
        why = (
            f"o pedido {number} já teve {opened} sessões, o máximo"
            if brake == PER_TICKET
            else f"a última sessão do pedido {number} não mudou o diff nem os testes"
        )
        return limited(
            Rejection(BLOCKED, why),
            str(brake),
            ctx.avatar_id,
            threshold=limit if brake == PER_TICKET else None,
            value=opened,
            about=found.entity_id,
        )

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = _mine(ctx)
        assert not isinstance(found, Rejection)
        session = _int(found.attributes, "sessoes") + 1
        ops.set_attributes(found.entity_id, visible={"sessoes": session, "sessao": session})
        data: dict[str, Any] = {
            "ticket_id": found.entity_id,
            "number": int(cast(int, found.attributes["numero"])),
            "dev": ctx.avatar_id,
            "session": session,
            "harness": str(ctx.params["harness"]),
        }
        if ctx.params.get("model"):
            data["model"] = str(ctx.params["model"])
        data.update(_profile(ctx.params))
        ops.emit(OPENED, data)


def _shape(params: Mapping[str, Any]) -> Rejection | None:
    """O esforço e o perfil da sessão (o M38, ADR-0110), quando vêm: o mundo só os registra."""
    effort = params.get("effort")
    if effort is not None and effort not in EFFORTS:
        return Rejection("invalid_params", f"effort é um de {list(EFFORTS)}")
    profile = params.get("profile")
    if profile is not None and profile not in PROFILES:
        return Rejection("invalid_params", f"profile é um de {list(PROFILES)}")
    return None


def _profile(params: Mapping[str, Any]) -> dict[str, str]:
    return {k: str(params[k]) for k in ("effort", "profile") if params.get(k) is not None}


def _note(params: Mapping[str, Any]) -> dict[str, Any] | Rejection | None:
    raw = params.get("note")
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        return Rejection("invalid_params", "note é um objeto com did, left, next e tried")
    given = cast(Mapping[str, Any], raw)
    note: dict[str, Any] = {}
    for key, _ in NOTE_FIELDS:
        value = given.get(key, "")
        if not isinstance(value, str) or len(value) > NOTE_MAX:
            return Rejection("invalid_params", f"note.{key} é um texto de até {NOTE_MAX} letras")
        if value.strip():
            note[key] = value.strip()
    mechanical = given.get("mechanical", False)
    if not isinstance(mechanical, bool):
        return Rejection("invalid_params", "note.mechanical é verdadeiro ou falso")
    if mechanical:
        note["mechanical"] = True
    return note


def _count(params: Mapping[str, Any], key: str, *, real: bool = False) -> float | Rejection | None:
    raw = params.get(key)
    if raw is None:
        return None
    number = isinstance(raw, int | float) if real else isinstance(raw, int)
    if isinstance(raw, bool) or not number or cast(float, raw) < 0:
        return Rejection("invalid_params", f"{key} é um número a partir de zero")
    return cast(float, raw)


@dataclass(frozen=True)
class CloseSession(OfficeAction):
    """O dev fecha a sessão aberta do pedido, com o jeito de terminar e a nota de passagem."""

    name: str = "close_session"

    def _fields(self, ctx: ActionContext) -> dict[str, Any] | Rejection:
        params = ctx.params
        ending = params.get("ending")
        if ending not in ENDINGS:
            return Rejection("invalid_params", f"ending é um de {list(ENDINGS)}")
        note = _note(params)
        if isinstance(note, Rejection):
            return note
        diff = params.get("diff_sha256")
        if diff is not None and (
            not isinstance(diff, str) or len(diff) != 64 or diff.strip("0123456789abcdef")
        ):
            return Rejection("invalid_params", "diff_sha256 é o sha256 do diff, em hexadecimal")
        fields: dict[str, Any] = {"ending": ending, "note": note, "diff": diff}
        for key in ("tests_passed", "turns", "duration_ms"):
            value = _count(params, key)
            if isinstance(value, Rejection):
                return value
            fields[key] = value
        cost = _count(params, "cost_usd", real=True)
        if isinstance(cost, Rejection):
            return cost
        fields["cost_usd"] = cost
        for key, limit in (("harness", HARNESS_MAX), ("model", MODEL_MAX)):
            given = _token(params, key, limit)
            if isinstance(given, Rejection):
                return given
            fields[key] = given
        reason = params.get("reason")
        if reason is not None and (not isinstance(reason, str) or not reason.strip()):
            return Rejection("invalid_params", "reason é um texto curto")
        fields["reason"] = None if reason is None else reason.strip()[:REASON_MAX]
        shape = _shape(params)
        return shape if shape is not None else fields

    def check(self, ctx: ActionContext) -> Rejection | None:
        found = _mine(ctx)
        if isinstance(found, Rejection):
            return found
        number = found.attributes["numero"]
        open_now = found.attributes.get("sessao")
        if open_now is None:
            return Rejection("no_session", f"não há sessão aberta no pedido {number}")
        given = ctx.params.get("session")
        if given is not None and given != open_now:
            return Rejection("wrong_state", f"a sessão aberta do pedido {number} é a {open_now}")
        fields = self._fields(ctx)
        return fields if isinstance(fields, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found, fields = _mine(ctx), self._fields(ctx)
        assert not isinstance(found, Rejection)
        assert not isinstance(fields, Rejection)
        attributes = found.attributes
        session = int(cast(int, attributes["sessao"]))
        ending = str(fields["ending"])
        before_diff = str(attributes.get("sessao_diff") or EMPTY_DIFF)
        before_tests = _int(attributes, "sessao_testes")
        diff = fields["diff"] or before_diff
        tests = fields["tests_passed"]
        changed = diff != before_diff or (tests is not None and tests > before_tests)
        note = cast(Mapping[str, Any] | None, fields["note"]) or {}
        visible: dict[str, Scalar] = {
            "sessao": None,
            "sessao_jeito": ending,
            "sessao_mudou": changed,
            "sessao_diff": diff,
            "sessao_testes": before_tests if tests is None else int(tests),
            # A interrupção veio de fora: não zera as falhas seguidas, nem conta como uma.
            "falhas": (
                _int(attributes, "falhas") + 1
                if ending == "falha"
                else _int(attributes, "falhas")
                if ending == "interrupcao"
                else 0
            ),
            "interrupcoes": _int(attributes, "interrupcoes") + 1 if ending == "interrupcao" else 0,
        }
        # A mesma falha seguida (o detector, o M32 §2): a assinatura e quantas vezes ela veio. A
        # interrupção não conta nem zera; o resto zera.
        sig = signature(ending, fields["reason"], tests)
        times = _int(attributes, "assinatura_vezes")
        if ending == "falha":
            times = times + 1 if attributes.get("assinatura") == sig else 1
            visible.update({"assinatura": sig, "assinatura_vezes": times})
        elif ending != "interrupcao":
            visible.update({"assinatura": None, "assinatura_vezes": 0})
        if fields["note"] is not None:  # sem nota, fica a da sessão anterior
            for key, attribute in NOTE_FIELDS:
                visible[attribute] = note.get(key)
            visible["nota_mecanica"] = bool(note.get("mechanical"))
            visible["nota_sessao"] = session
        limit = per_ticket(ctx.view, ctx.avatar_id)
        brake = None if ending == "pronto" else blocked_by({**attributes, **visible}, limit)
        visible["bloqueio"] = brake
        ops.set_attributes(found.entity_id, visible=visible)
        data: dict[str, Any] = {
            "ticket_id": found.entity_id,
            "number": int(cast(int, attributes["numero"])),
            "dev": ctx.avatar_id,
            "session": session,
            "harness": fields["harness"] or "api",
            "ending": ending,
            "changed": changed,
        }
        if fields["note"] is not None:
            data["note"] = dict(note)
        optional = {
            "model": fields["model"],
            "diff_sha256": fields["diff"],
            "tests_passed": tests,
            "cost_usd": fields["cost_usd"],
            "turns": fields["turns"],
            "duration_ms": fields["duration_ms"],
            "reason": fields["reason"],
            "blocked": brake,
        }
        data.update({k: v for k, v in optional.items() if v is not None})
        data.update(_profile(ctx.params))
        ops.emit(CLOSED, data)
        same = int(numbers(ctx.view)["same_error_times"])
        signal = detect(ending, changed, same_error=same, times=times)
        parked = after_close(ctx.view, found, ctx.avatar_id, session, visible, signal, ops)
        if brake is not None and not parked:
            # O registro da trava: o pedido fica sem a próxima sessão (o plano do M32, §1).
            record: dict[str, Any] = {
                "limit": brake,
                "who": ctx.avatar_id,
                "outcome": "parou",
                "value": _int(attributes, "sessoes"),
                "about": found.entity_id,
            }
            if brake == PER_TICKET:
                record["threshold"] = limit
            ops.emit(LIMIT_REACHED, record)


SESSION_ACTIONS: tuple[OfficeAction, ...] = (OpenSession(), CloseSession())

__all__ = [
    "CLOSED",
    "DOING",
    "ENDINGS",
    "OPENED",
    "SESSION_ACTIONS",
    "blocked_by",
]
