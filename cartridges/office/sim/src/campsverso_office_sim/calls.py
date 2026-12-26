"""O chamado do projeto (o M35, ADR-0106, decisão 8): quando convocar um dev fora do expediente.

A regra não usa modelo. A cada minuto, fora do expediente, ela olha os projetos que o proprietário
abriu com o trabalho fora do expediente: se há um pedido pronto para um dev (o dele, ou o de
ninguém, da função dele, com as dependências aceitas e o projeto andando) e o acordo dele tem
convocação e está na janela, o nome dele vai para o atributo `chamar` do gerente. O projeto que
bateu no teto está pausado, e os pedidos dele não ficam prontos: a folga do teto já está na regra.

Quem convoca é o gerente, com a ação de sempre (`summon`), que o kernel confere pela ficha. Fora do
expediente ele não está na sala: o sistema o chama (`WorldOps.call`), e o `summon` é uma ação à
distância. Com o humano no gerente, a regra se cala: quem decide é ele.

A convocação do projeto não depende de o humano estar na sala. Acaba quando o dev não tem mais
trabalho do projeto, e nas saídas de sempre (o teto de horas, a janela, o expediente). Quem bateu no
teto de horas ou foi dispensado por uma pessoa não é chamado de novo naquele dia.

**A decisão à espera** (o exame da v0.5): um plano entregue, uma entrega pronta ou um pedido travado
num desses projetos segura o gerente na sala, ou o traz de volta, dentro da janela da convocação,
até ele decidir ou perguntar ao proprietário. Sem isso, ele saía com o último dev, e a decisão que
já estava pensando era recusada por ele não estar lá.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    ActionContext,
    EntityView,
    EveryMinutes,
    Rejection,
    SystemContext,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    DELIVERED,
    DOING,
    HAND_OPEN_STATE,
    PROJECT_WORKING,
    TODO,
    OfficeAction,
    article,
    blocked,
    devs,
    of,
    open_to,
    summoned_dev,
    the,
    tickets,
)
from campsverso_office_sim.config import (
    HAND,
    PROJECT,
    in_window,
    office_hours,
    on_call,
    section,
    ticks_of_minutes,
)
from campsverso_office_sim.owner import DELIVERY, PLAN, STUCK, subject
from campsverso_office_sim.systems import (
    DECIDES,
    PROJECT_ORIGIN,
    RESTED,
    SUMMON_REASON,
    OfficeSystem,
    end_summon,
    start_summon,
    summon_of,
    telephonists,
)

CALL = "chamar"  # no gerente: os devs que os projetos precisam agora, pelo id
CALLED_AT = "chamado_tick"  # no gerente (oculto): quando o sistema o chamou de fora
AGAIN_MINUTES = 30  # de quanto em quanto tempo o chamado que ninguém atendeu se repete


def open_projects(view: WorldView) -> frozenset[str]:
    """Os projetos andando que trabalham fora do expediente."""
    return frozenset(
        p.entity_id
        for p in view.entities(PROJECT)
        if p.attributes.get("fora_do_expediente") and p.attributes.get("estado") in PROJECT_WORKING
    )


def with_owner(view: WorldView, ticket: EntityView) -> bool:
    """O gerente já levou este pedido ao telefone, e quem decide agora é o proprietário."""
    return bool(ticket.attributes.get("com_dono")) or any(
        h.attributes.get("pedido") == ticket.entity_id
        and h.attributes.get("estado") == HAND_OPEN_STATE
        and h.attributes.get("assunto") is not None
        for h in view.entities(HAND)
    )


def has_work(view: WorldView, dev: str, *, waiting: bool) -> bool:
    """O dev tem um pedido de projeto para fazer fora do expediente: o que está fazendo ou um
    pronto. Com `waiting`, conta também a entrega dele que ainda espera as travas ou o gerente: o
    dev fica na sala, e o gerente com ele."""
    projects = open_projects(view)
    for ticket in tickets(view):
        a = ticket.attributes
        if a.get("projeto") not in projects:
            continue
        state, mine = a.get("estado"), a.get("dono") == dev
        if state == DOING and mine:
            return True
        if state == TODO and open_to(ticket, dev) and blocked(view, ticket, dev) is None:
            return True
        if waiting and state == DELIVERED and mine and not with_owner(view, ticket):
            return True
    return False


def decision_waits(view: WorldView) -> bool:
    """Um projeto que anda fora do expediente espera agora uma decisão do gerente."""
    rules = cast(Mapping[str, Any], section(view, "schedule").get("on_call") or {})
    if not in_window(view, rules):
        return False
    projects = open_projects(view)
    return any(
        t.attributes.get("projeto") in projects
        and subject(view, t) in (PLAN, DELIVERY, STUCK)
        and not with_owner(view, t)
        for t in tickets(view)
    )


def wanted(view: WorldView, dev: str) -> bool:
    """A regra do chamado para um dev, agora."""
    rules = on_call(view, dev)
    return (
        bool(rules.get("enabled"))
        and not office_hours(view)
        and in_window(view, rules)
        and summon_of(view, dev) is None
        and view.entity(dev).hidden.get(RESTED) != view.day
        and has_work(view, dev, waiting=False)
    )


@dataclass(frozen=True)
class SummonDev(OfficeAction):
    """O gerente convoca um dev fora do expediente (a parte 5 do M25), de qualquer lugar da sala:
    ele chega pela porta depois do deslocamento. É a ação à distância do escritório (o M35): o
    gerente sem ninguém nele convoca de fora, e só quem a regra do projeto chama."""

    name: str = "summon"
    remote: bool = True

    def check(self, ctx: ActionContext) -> Rejection | None:
        dev = summoned_dev(ctx)
        if isinstance(dev, Rejection):
            return dev
        rules = on_call(ctx.view, dev)
        if not rules.get("enabled"):
            return Rejection("not_allowed", f"o acordo {of(ctx.view, dev)} não tem convocação")
        if office_hours(ctx.view):
            return Rejection("wrong_state", f"{the(ctx.view, dev)} está no expediente")
        if not in_window(ctx.view, rules):
            start, end = rules.get("window") or ("00:00", "24:00")
            return Rejection("wrong_state", f"a convocação vale das {start} às {end}")
        if summon_of(ctx.view, dev) is not None:
            said = f"{the(ctx.view, dev)} já foi convocad{article(ctx.view, dev)}"  # "convocada"
            return Rejection("wrong_state", said)
        if not _human(ctx) and not wanted(ctx.view, dev):
            return Rejection("not_needed", f"nenhum projeto precisa {of(ctx.view, dev)} agora")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        dev = summoned_dev(ctx)
        assert not isinstance(dev, Rejection)
        origin = "gerente" if _human(ctx) else PROJECT_ORIGIN
        start_summon(ctx.view, ops, dev, ctx.avatar_id, origin)


def _human(ctx: ActionContext) -> bool:
    return ctx.controller is not None and ctx.controller.type == "human"


def calls(ctx: SystemContext, ops: WorldOps) -> None:
    """Dispensa quem ficou sem trabalho do projeto e diz ao gerente quem chamar e se um projeto
    espera por ele."""
    view = ctx.view
    for dev in devs(view):
        summon = summon_of(view, dev)
        if summon is None or summon.origin != PROJECT_ORIGIN or has_work(view, dev, waiting=True):
            continue
        end_summon(ops, dev, "dispensado", summon.by)
        if view.present(dev):
            ops.leave(dev, SUMMON_REASON)
    waits = decision_waits(view)
    for teller in telephonists(view):
        if bool(view.entity(teller).hidden.get(DECIDES)) != waits:
            ops.set_attributes(teller, hidden={DECIDES: waits or None})
        held = view.possessed(teller)
        names = "" if held else " ".join(dev for dev in devs(view) if wanted(view, dev))
        entity = view.entity(teller)
        changed = (entity.attributes.get(CALL) or "") != names
        if changed:
            ops.set_attributes(teller, visible={CALL: names or None})
        if not names or view.present(teller):
            continue  # na sala, ele lê o atributo na próxima decisão
        last = entity.hidden.get(CALLED_AT)
        waited = not isinstance(last, int) or (
            view.tick - last >= ticks_of_minutes(view, AGAIN_MINUTES)
        )
        if changed or waited:
            ops.set_attributes(teller, hidden={CALLED_AT: view.tick})
            ops.call(teller)


CALL_ACTIONS = (SummonDev(),)
# Antes do expediente (prioridade 10): quem saiu aqui já não conta para o vigia do mesmo minuto.
CALL_SYSTEM = OfficeSystem("calls", "scheduled", 8, (EveryMinutes(1),), calls)
