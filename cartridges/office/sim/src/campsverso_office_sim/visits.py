"""A visita pelo telefone (o M29, ADR-0098, decisão 12): o `/abrir` e o `/fechar` da central da
linha, dois comandos de fora do mundo, como a resposta a uma mão.

- **O `/abrir`** (`cmd.office.visit.open.v1`): fora do expediente, o telefonista entra na sala e
  convoca os devs (a parte 5 do M25), com a origem `telefone`. Sem a lista, vêm os que vêm sozinhos
  quando o gerente entra (`on_manager_enter`, o acordo de cada um): a noite não custa mais mentes
  do que o acordo diz. Com a lista, só esses, cada um com a convocação no acordo dele.
- **As travas:** uma visita de cada vez, só na janela da convocação (das 08:00 às 23:00), no máximo
  `phone_visits.per_day` por dia (2), e nunca com o gerente nas mãos de alguém, pela tela. No
  expediente, a recusa é `office_hours`, e a central responde com quem está.
- **O `/fechar`** (`cmd.office.visit.close.v1`): os devs que a visita chamou vão embora,
  dispensados pelo gerente, e o telefonista sai quando a sala fica sem dev. A visita também acaba
  quando a última convocação dela acaba por outro motivo (o sistema do expediente).

Cada recusa sai no `world.command.rejected`, com o motivo em português, que a central leva ao
celular. A contagem do dia fica escondida no gerente (`aberturas_dia`, `aberturas`).
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import CommandContext, Rejection, WorldOps, WorldView
from campsverso_office_sim.actions import article, devs, of, the
from campsverso_office_sim.config import (
    NAMESPACE,
    door,
    in_window,
    on_call,
    section,
    workday,
)
from campsverso_office_sim.config import minutes as minute_of
from campsverso_office_sim.limits import limited
from campsverso_office_sim.systems import (
    PHONE_ORIGIN,
    PHONE_REASON,
    SUMMON_REASON,
    close_visit,
    end_summon,
    opened,
    phone_summons,
    start_summon,
    summon_of,
    telephonists,
)

OPEN = "campsverso.cmd.office.visit.open.v1"
CLOSE = "campsverso.cmd.office.visit.close.v1"
VISIT_OPENED = "campsverso.office.visit.opened.v1"
PER_DAY = 2  # sem `phone_visits.per_day` nos dados


def _window(rules: Mapping[str, Any]) -> str:
    start, end = rules.get("window") or ("00:00", "24:00")
    return f"das {start} às {end}"


def _working_day(view: WorldView) -> bool:
    """O expediente de hoje, com o almoço: o `/abrir` é para fora dele."""
    rules = section(view, "schedule")
    opens, closes = minute_of(str(rules["opens"])), minute_of(str(rules["closes"]))
    return workday(view) and opens <= view.minute_of_day < closes


def openings(view: WorldView, manager: str) -> int:
    """Quantas visitas o telefone abriu hoje."""
    hidden = view.entity(manager).hidden
    return (
        int(cast(int, hidden.get("aberturas") or 0))
        if hidden.get("aberturas_dia") == view.day
        else 0
    )


def _teller(view: WorldView) -> str | Rejection:
    found = telephonists(view)
    if not found:
        return Rejection("not_allowed", "este escritório não tem gerente ao telefone")
    return found[0]


def _asked(view: WorldView, raw: object) -> list[str] | Rejection:
    """Os devs da lista, cada um com a convocação no acordo e livre para vir agora."""
    cast_devs = devs(view)
    asked = sorted({str(d) for d in cast(Sequence[Any], raw)})
    unknown = [d for d in asked if d not in cast_devs]
    if unknown:
        return Rejection("invalid_params", f"não são devs do elenco: {', '.join(unknown)}")
    for dev in asked:
        rules = on_call(view, dev)
        if not rules.get("enabled"):
            return Rejection("not_allowed", f"o acordo {of(view, dev)} não tem convocação")
        if not in_window(view, rules):
            return Rejection("outside_window", f"{the(view, dev)} vem {_window(rules)}")
        if summon_of(view, dev) is not None:
            said = f"{the(view, dev)} já foi convocad{article(view, dev)}"  # "convocada"
            return Rejection("wrong_state", said)
    return asked


def _usual(view: WorldView) -> list[str] | Rejection:
    """Sem a lista: os que vêm sozinhos quando o gerente entra."""
    chosen = [
        dev
        for dev in devs(view)
        if (rules := on_call(view, dev)).get("enabled")
        and rules.get("on_manager_enter")
        and in_window(view, rules)
        and summon_of(view, dev) is None
    ]
    if not chosen:
        return Rejection("nobody", "nenhum dev vem sozinho agora: chame pelo nome")
    return chosen


@dataclass(frozen=True)
class VisitOpen:
    """`cmd.office.visit.open.v1`: o `/abrir`. Confere tudo antes de mudar o mundo."""

    type: str = OPEN

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        view = ctx.view
        boss = _teller(view)
        if isinstance(boss, Rejection):
            return boss
        if _working_day(view):
            return Rejection("office_hours", "o escritório está no expediente")
        if opened(view, boss):
            return limited(
                Rejection("wrong_state", "o escritório já está aberto pelo telefone"),
                "abrir_uma_por_vez",
                PHONE_ORIGIN,
            )
        if view.possessed(boss):
            return Rejection("wrong_state", "o gerente já está no escritório, pela tela")
        rules = cast(Mapping[str, Any], section(view, "schedule").get("on_call") or {})
        if not in_window(view, rules):
            return limited(
                Rejection("outside_window", f"o escritório abre pelo telefone {_window(rules)}"),
                "abrir_janela",
                PHONE_ORIGIN,
            )
        limit = int(
            cast(Mapping[str, Any], view.data(NAMESPACE).get("phone_visits") or {}).get(
                "per_day", PER_DAY
            )
        )
        count = openings(view, boss)
        if count >= limit:
            said = (
                f"o escritório já abriu {count} vez{'es' if count > 1 else ''} hoje pelo telefone"
            )
            return limited(
                Rejection("quota", f"{said}, o máximo do dia"),
                "abrir_por_dia",
                PHONE_ORIGIN,
                threshold=limit,
                value=count,
            )
        raw = ctx.data.get("devs")
        chosen = _usual(view) if raw is None else _asked(view, raw)
        if isinstance(chosen, Rejection):
            return chosen
        count += 1
        ops.set_attributes(
            boss,
            visible={"aberto_pelo_telefone": True},
            hidden={"aberturas_dia": view.day, "aberturas": count},
        )
        ops.emit(VISIT_OPENED, {"by": boss, "devs": chosen, "opening": count})
        for dev in chosen:
            start_summon(view, ops, dev, boss, PHONE_ORIGIN)
        if not view.present(boss):
            ops.enter(boss, door(view), PHONE_REASON)
        return None


@dataclass(frozen=True)
class VisitClose:
    """`cmd.office.visit.close.v1`: o `/fechar`. Os devs da visita vão embora agora; o telefonista,
    no minuto seguinte, quando a sala fica sem dev."""

    type: str = CLOSE

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        view = ctx.view
        boss = next((t for t in telephonists(view) if opened(view, t)), None)
        if boss is None:
            return Rejection("wrong_state", "o escritório não está aberto pelo telefone")
        for dev in phone_summons(view):
            end_summon(ops, dev, "dispensado", boss)
            if view.present(dev):
                ops.leave(dev, SUMMON_REASON)
        close_visit(ops, boss, "fechado")
        return None
