"""Os sistemas do gênero office (ADR-0078): quem está no escritório a cada hora.

O dev chega na abertura, sai para almoçar (quando o almoço é na rua; na copa, fica) e vai embora no
fim do expediente; o vigia fica sempre que o dev não está, à noite, no fim de semana e nos feriados
(o almoço não conta). Tudo pela data e pela hora do relógio do mundo: funções do estado e do tick
(princípio 4).

**A convocação** (a parte 5 do M25): fora do expediente, o gerente chama o dev, pelo botão ou só de
entrar, se o acordo do dev diz que ele vem ao entrar (no momento da entrada, uma vez por visita). O
dev chega depois do deslocamento e fica até ser dispensado, até o gerente sair, até o teto de horas,
até o fim da janela do dia ou até o expediente começar, que o assume. Quando o gerente sai, quem
está com um pedido em "fazendo" termina esse pedido antes de ir (ADR-0113), e não pega outro.
Enquanto um dev está lá, o vigia sai. O sistema roda a cada minuto, além dos horários do expediente,
para os prazos.

**O telefonista** (o M29, o passo 4): o gerente que o cenário marca em `office.telephonists` não
sai ao ser devolvido. Sem ninguém nele, é o script que leva as mãos ao telefone, e fica na sala
enquanto há um dev lá dentro, ou uma decisão de um projeto à espera dele (`calls.py`); com alguém (o
humano, ou o script dos testes), fica até ser devolvido.
A visita e a convocação ao entrar são de quem assume o gerente, não do telefonista.

**A visita pelo telefone** (o M29, o passo 5): o `/abrir` põe o telefonista na sala fora do
expediente e convoca os devs, com a origem `telefone` (`visits.py`). Essas convocações não acabam
quando o humano sai, porque não foi ele quem as abriu: acabam no `/fechar` e nas saídas de sempre
(o teto, a janela, o expediente, a dispensa). Quando a última delas acaba, a visita fecha, e o
telefonista fica na sala só enquanto houver um dev.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    DailyAt,
    EveryMinutes,
    OnSessionStart,
    Position,
    SpawnDef,
    SystemContext,
    Trigger,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.config import (
    AVATAR,
    BENCH,
    DEV,
    GUARD,
    LIGHT_SWITCH,
    MANAGER,
    NAMESPACE,
    ROBOT,
    TICKET,
    at_lunch,
    bench_slots,
    door,
    in_window,
    lunch_out,
    office_hours,
    on_call,
    ticks_of_minutes,
    window_left,
    workday,
)
from campsverso_office_sim.config import minutes as minute_of

SUMMONED = "campsverso.office.staff.summoned.v1"
DISMISSED = "campsverso.office.staff.dismissed.v1"
SUMMON_REASON = "convocacao"  # o motivo de entrar e sair de quem foi convocado
PHONE_REASON = "telefone"  # o motivo de entrar e sair do telefonista (o M29)
PHONE_ORIGIN = "telefone"  # a convocação aberta pelo `/abrir` (o M29, o passo 5)
PROJECT_ORIGIN = "projeto"  # a convocação do gerente sem ninguém nele (o M35, `calls.py`)
# O fato só conhece `entrada` e `gerente` (o v1): quem liga, no `/abrir`, é o gerente, e quem chama
# para o projeto também.
FACT_ORIGIN = {PHONE_ORIGIN: "gerente", PROJECT_ORIGIN: "gerente"}
RESTED = "folga_dia"  # no dev (oculto): o dia em que o projeto não o chama mais
# No dev (oculto): o pedido que ele termina antes de ir, desde que o gerente saiu (ADR-0113).
FINISHING = "termina"
OPENED = "aberto_pelo_telefone"  # no gerente: a visita que o `/abrir` abriu
DECIDES = "decisao_espera"  # no gerente (oculto): um projeto espera por ele agora (`calls.py`)
VISIT_CLOSED = "campsverso.office.visit.closed.v1"
LIGHT_SWITCHED = "campsverso.office.light.switched.v1"
SWITCH_ID = "interruptor"


@dataclass(frozen=True)
class OfficeSystem:
    name: str
    stage: str
    priority: int
    triggers: tuple[Trigger, ...]
    fn: Callable[[SystemContext, WorldOps], None]

    def run(self, ctx: SystemContext, ops: WorldOps) -> None:
        self.fn(ctx, ops)


def _with_role(ctx: SystemContext, role: str) -> list[str]:
    """Os avatares do papel, dentro ou fora do escritório (`avatars()` só traz os presentes)."""
    return [e.entity_id for e in ctx.view.entities(AVATAR) if e.attributes.get("papel") == role]


@dataclass(frozen=True)
class Summon:
    """A convocação de um dev, nos atributos dele: quem chamou, de onde, quando chega e o teto."""

    by: str
    origin: str
    arrives: int
    until: int


def summon_of(view: WorldView, avatar_id: str) -> Summon | None:
    attributes = view.entity(avatar_id).attributes
    if attributes.get("convocado_por") is None:
        return None
    return Summon(
        str(attributes["convocado_por"]),
        str(attributes["convocado_origem"]),
        int(cast(int, attributes["convocado_chega"])),
        int(cast(int, attributes["convocado_ate"])),
    )


def start_summon(view: WorldView, ops: WorldOps, dev: str, by: str, origin: str) -> None:
    """A convocação começa: o dev chega depois do deslocamento e fica até o teto, ou até a janela
    do dia fechar, o que vier antes: é a hora que a tela mostra."""
    rules = on_call(view, dev)
    arrives = view.tick + ticks_of_minutes(view, float(rules.get("arrive_minutes", 2)))
    stay = min(float(rules.get("max_hours", 6)) * 60, window_left(view, rules))
    until = view.tick + ticks_of_minutes(view, stay)
    ops.set_attributes(
        dev,
        visible={
            "convocado_por": by,
            "convocado_origem": origin,
            "convocado_chega": arrives,
            "convocado_ate": until,
        },
    )
    if view.entity(dev).hidden.get(FINISHING) is not None:
        ops.set_attributes(dev, hidden={FINISHING: None})
    data = {"avatar_id": dev, "by": by, "origin": FACT_ORIGIN.get(origin, origin)}
    ops.emit(SUMMONED, {**data, "arrives_tick": arrives, "until_tick": until})


def end_summon(ops: WorldOps, dev: str, reason: str, by: str | None = None) -> None:
    """A convocação acaba. O dev não volta sozinho: a convocação ao entrar vale só no momento em
    que o gerente entra, uma vez por visita, e depois disso só o botão o chama."""
    ops.set_attributes(
        dev,
        visible={
            "convocado_por": None,
            "convocado_origem": None,
            "convocado_chega": None,
            "convocado_ate": None,
        },
    )
    data: dict[str, Any] = {"avatar_id": dev, "reason": reason}
    if by is not None:
        data["by"] = by
    ops.emit(DISMISSED, data)


def _finishes(view: WorldView, ops: WorldOps, dev: str) -> bool:
    """O gerente saiu: o dev fica só até sair do pedido que estava fazendo (ADR-0113). O pedido fica
    guardado na primeira vez, e um outro que ele pegue depois não o segura. O teto de horas e a
    janela valem do mesmo jeito."""
    ticket = next(
        (
            t.entity_id
            for t in sorted(view.entities(TICKET), key=lambda t: t.entity_id)
            if t.attributes.get("estado") == "fazendo" and t.attributes.get("dono") == dev
        ),
        None,
    )
    kept = view.entity(dev).hidden.get(FINISHING)
    if ticket is not None and kept is None:
        ops.set_attributes(dev, hidden={FINISHING: ticket})
    return ticket is not None and kept in (None, ticket)


def _follow_summon(
    view: WorldView,
    ops: WorldOps,
    dev: str,
    working: bool,
    managers: list[str],
    arrived: list[str],
) -> tuple[Summon | None, str | None]:
    """A convocação do dev depois deste minuto (a que segue, a que começa ao entrar ou nenhuma) e,
    se uma acabou agora, por quê. A do telefone (o M29) e a do projeto (o M35) não acabam com a
    saída do humano."""
    rules = on_call(view, dev)
    summon = summon_of(view, dev)
    if summon is not None:
        alone = not managers and summon.origin not in (PHONE_ORIGIN, PROJECT_ORIGIN)
        if not alone and view.entity(dev).hidden.get(FINISHING) is not None:
            ops.set_attributes(dev, hidden={FINISHING: None})  # o gerente voltou
        why = (
            "expediente"
            if working
            else "saida"
            if alone and not _finishes(view, ops, dev)
            else "janela"
            if not in_window(view, rules)
            else "teto"
            if view.tick >= summon.until
            else None
        )
        if why is None:
            return summon, None
        end_summon(ops, dev, why)
        if why == "teto":  # o projeto não o chama de novo hoje (o M35)
            ops.set_attributes(dev, hidden={RESTED: view.day})
        return None, why
    comes = rules.get("enabled") and rules.get("on_manager_enter")
    if comes and arrived and not working and in_window(view, rules):
        start_summon(view, ops, dev, arrived[0], "entrada")
        return summon_of(view, dev), None
    return None, None


def telephonists(view: WorldView) -> list[str]:
    """Os gerentes que ficam na sala sem ninguém neles, para levar as mãos ao telefone (o M29)."""
    return sorted(str(a) for a in cast(list[Any], view.data(NAMESPACE).get("telephonists") or []))


def opened(view: WorldView, manager: str) -> bool:
    """O gerente está numa visita aberta pelo telefone."""
    return bool(view.entity(manager).attributes.get(OPENED))


def phone_summons(view: WorldView) -> list[str]:
    """Os devs com uma convocação aberta pelo telefone."""
    devs = sorted(e.entity_id for e in view.entities(AVATAR) if e.attributes.get("papel") == DEV)
    return [dev for dev in devs if (s := summon_of(view, dev)) and s.origin == PHONE_ORIGIN]


def close_visit(ops: WorldOps, manager: str, reason: str) -> None:
    """A visita acaba: o gerente deixa de estar aberto pelo telefone e sai quando a sala fica sem
    dev (o sistema do expediente)."""
    ops.set_attributes(manager, visible={OPENED: False})
    ops.emit(VISIT_CLOSED, {"by": manager, "reason": reason})


def _arrivals(ctx: SystemContext, ops: WorldOps) -> tuple[list[str], list[str]]:
    """Os gerentes lá dentro com alguém neles e os que acabaram de chegar. A visita fica marcada no
    gerente (`visita`) enquanto alguém o assume lá dentro; quem já estava lá quando o mundo começou
    não conta como entrada. O telefonista sozinho não é visita (o M29): o humano que assume o
    gerente na sala chega naquele momento."""
    view = ctx.view
    managers: list[str] = []
    arrived: list[str] = []
    phone = set(telephonists(view))
    for manager in _with_role(ctx, MANAGER):
        visiting = bool(view.entity(manager).attributes.get("visita"))
        held = manager not in phone or view.possessed(manager)
        if view.present(manager) and held:
            managers.append(manager)
            if not visiting:
                ops.set_attributes(manager, visible={"visita": True})
                if not isinstance(ctx.trigger, OnSessionStart):
                    arrived.append(manager)
        elif visiting:
            ops.set_attributes(manager, visible={"visita": False})
    return managers, arrived


def staff(ctx: SystemContext, ops: WorldOps) -> None:
    """Põe e tira o dev e o vigia conforme o expediente de agora e as convocações: primeiro quem
    sai, depois quem entra, para os dois nunca estarem lá dentro ao mesmo tempo."""
    view = ctx.view
    rules = view.data("office")["schedule"]
    opens, closes = minute_of(str(rules["opens"])), minute_of(str(rules["closes"]))
    managers, arrived = _arrivals(ctx, ops)
    wanted: dict[str, tuple[bool, str]] = {}
    phone_ended: str | None = None  # por que acabou agora uma convocação do telefone
    for dev in _with_role(ctx, DEV):
        working = office_hours(view)
        before = summon_of(view, dev)
        summon, why = _follow_summon(view, ops, dev, working, managers, arrived)
        ended = why is not None
        if ended and before is not None and before.origin == PHONE_ORIGIN:
            phone_ended = why
        if summon is not None:
            wanted[dev] = (view.tick >= summon.arrives, SUMMON_REASON)
        elif ended and not working:
            wanted[dev] = (False, SUMMON_REASON)  # a convocação acabou agora
        else:
            lunch = at_lunch(view) and workday(view) and lunch_out(view)
            wanted[dev] = (working, "almoco" if lunch else "expediente")
    after_hours = not workday(view) or not opens <= view.minute_of_day < closes
    devs_inside = any(inside for inside, _ in wanted.values())
    for guard in _with_role(ctx, GUARD):
        wanted[guard] = (after_hours and not devs_inside, "plantao")
    calling = bool(phone_summons(view))
    # Com um dev lá dentro, com alguém nele, na visita, ou com uma decisão à espera.
    for teller in telephonists(view):
        if opened(view, teller) and not calling:  # a última convocação da visita acabou
            close_visit(ops, teller, phone_ended or "dispensado")
        stays = opened(view, teller) or bool(view.entity(teller).hidden.get(DECIDES))
        wanted[teller] = (devs_inside or view.possessed(teller) or stays, PHONE_REASON)
    for avatar_id, (inside, reason) in sorted(wanted.items()):
        if not inside and view.present(avatar_id):
            ops.leave(avatar_id, reason)
    for avatar_id, (inside, reason) in sorted(wanted.items()):
        if inside and not view.present(avatar_id):
            ops.enter(avatar_id, door(view), reason)


def bench(ctx: SystemContext, ops: WorldOps) -> None:
    """A bancada segue o registro dos robôs (`office.bench_robots`, do cenário): o mundo novo já
    nasce com eles, mas o retomado de um snapshot só os ganha aqui, quando uma versão nova do
    código traz um robô a mais, ou a menos. Sem registro nos dados, a bancada fica como está."""
    view = ctx.view
    declared = cast(list[dict[str, Any]] | None, view.data(NAMESPACE).get("bench_robots"))
    if declared is None:
        return
    wanted = {str(robot["id"]): robot for robot in declared}
    present = {e.entity_id: e for e in view.entities(ROBOT)}
    # O apoio conta das bancadas do mundo: numa variante do mapa, elas ficam noutro lugar
    # (ADR-0097), e pode haver mais de uma (ADR-0107). O robô sem apoio fica de fora.
    slots = bench_slots((e.entity_id, e.position) for e in view.entities(BENCH) if e.position)
    for robot_id in sorted(present):
        if robot_id not in wanted and not view.targeted(robot_id):
            ops.despawn(robot_id, "registro")
    for robot_id, robot in sorted(wanted.items()):
        attributes = cast(dict[str, Any], robot.get("attributes") or {})
        found = present.get(robot_id)
        if found is None:
            slot = int(robot["slot"])
            if slot >= len(slots):
                continue
            name = str(robot.get("name") or robot_id)
            ops.spawn(
                SpawnDef(
                    robot_id,
                    ROBOT,
                    position=slots[slot],
                    display_name=name,
                    attributes=attributes,
                )
            )
        elif any(found.attributes.get(key) != value for key, value in attributes.items()):
            ops.set_attributes(robot_id, visible=attributes)


def team(ctx: SystemContext, ops: WorldOps) -> None:
    """As funções de cada dev na equipe (o M35, ADR-0106) num atributo visível, `funcoes`, para a
    tela e para os scripts verem quem pega o quê. O cenário as põe nos dados, da ficha; o mundo
    novo nasce com elas, e o retomado de um snapshot, que não tem começo de sessão, as ganha aqui no
    minuto seguinte, como a bancada."""
    view = ctx.view
    given = cast(dict[str, list[Any]], view.data(NAMESPACE).get("functions") or {})
    avatars = {e.entity_id: e for e in view.entities("avatar")}
    for avatar_id, functions in sorted(given.items()):
        wanted = " ".join(str(f) for f in functions)
        found = avatars.get(avatar_id)
        if found is not None and found.attributes.get("funcoes") != wanted:
            ops.set_attributes(avatar_id, visible={"funcoes": wanted})


def lights(ctx: SystemContext, ops: WorldOps) -> None:
    """O interruptor e o temporizador do prédio (ADR-0088). O interruptor entra no mundo quando o
    cenário diz onde ele fica e ele ainda não existe, também num mundo retomado (o escritório vivo
    volta de um snapshot a cada troca de versão), aceso se for a hora do temporizador. Nas horas
    marcadas, o temporizador acende e apaga; no meio, quem está na sala manda."""
    view = ctx.view
    data = view.data(NAMESPACE)
    spot = cast(Mapping[str, Any] | None, data.get("light_switch"))
    if spot is None:
        return  # um escritório sem interruptor: a tela segue o horário do art.json
    timer = cast(Mapping[str, Any], data.get("lights") or {})
    on_at = minute_of(str(timer.get("acende", "18:00")))
    off_at = minute_of(str(timer.get("apaga", "21:00")))
    now = view.minute_of_day
    found = view.entities(LIGHT_SWITCH)
    if not found:
        lit = on_at <= now < off_at if on_at < off_at else not off_at <= now < on_at
        ops.spawn(
            SpawnDef(
                SWITCH_ID,
                LIGHT_SWITCH,
                position=Position(int(spot["x"]), int(spot["y"])),
                display_name="Interruptor",
                attributes={"acesa": lit},
            )
        )
        return
    if not isinstance(ctx.trigger, DailyAt):
        return
    want = True if now == on_at else False if now == off_at else None
    switch = found[0]
    if want is not None and bool(switch.attributes.get("acesa")) != want:
        ops.set_attributes(switch.entity_id, visible={"acesa": want}, cause="temporizador")
        ops.emit(LIGHT_SWITCHED, {"switch_id": switch.entity_id, "on": want})


def build_systems(data: dict[str, Any]) -> tuple[OfficeSystem, ...]:
    """Os horários vêm dos dados no momento de montar o mundo; a meia-noite vira o dia útil. O
    sistema roda também a cada minuto, para os prazos da convocação: o cenário a liga depois de o
    gênero montar os sistemas, e o próprio sistema confere o acordo de cada dev."""
    schedule = data["schedule"]
    times = (
        "00:00",
        str(schedule["opens"]),
        *(str(hhmm) for hhmm in schedule["lunch"]),
        str(schedule["closes"]),
    )
    triggers = (OnSessionStart(), DailyAt(tuple(sorted(set(times)))), EveryMinutes(1))
    timer = cast(Mapping[str, Any], data.get("lights") or {})
    switch_times = DailyAt(
        tuple(sorted({str(timer.get("acende", "18:00")), str(timer.get("apaga", "21:00"))}))
    )
    return (
        OfficeSystem("staff", "scheduled", 10, triggers, staff),
        OfficeSystem("bench", "scheduled", 20, (EveryMinutes(1),), bench),
        OfficeSystem("team", "scheduled", 25, (OnSessionStart(), EveryMinutes(1)), team),
        OfficeSystem("lights", "scheduled", 30, (OnSessionStart(), switch_times), lights),
    )
