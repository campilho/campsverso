"""O `/estado` (o M29, ADR-0098, decisão 8): o escritório numa mensagem, montado pela central dos
fatos `world` (a projeção comum, ADR-0050), do sinal da guarda e das contas da linha. Sem modelo, e
sem nada que um modelo escreveu: nem a pergunta de uma mão, nem o título de um pedido, só nomes,
números e estados.
"""

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, tzinfo
from typing import Any, cast

from campsverso_phone.alarms import usd
from campsverso_world_view import Projection

WEEKDAYS = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
# As travas do dia (o passo 6 do M29), pelo nome que o fato `office.limit.reached.v1` traz.
LIMITS = {
    "mao_por_hora": "mão acima da cota da hora",
    "mao_por_dia": "mão acima da cota do dia",
    "abrir_uma_por_vez": "/abrir com o escritório já aberto",
    "abrir_por_dia": "/abrir acima do máximo do dia",
    "abrir_janela": "/abrir fora da janela",
    "linha_cota": "mensagem acima da cota da linha",
    "fusivel_saida": "fusível da linha, de saída",
    "fusivel_entrada": "fusível da linha, de entrada",
    "linha_tentativas": "mensagem que falhou",
    "linha_robo": "mensagem barrada pelo robô",
    "linha_estranho": "conversa de fora",
    "respostas_dev": "fusível de respostas do dev",
    "sem_credito": "conta do laboratório sem crédito",
}
TICKET_STATES = (("a_fazer", "a fazer", "a fazer"), ("fazendo", "fazendo", "fazendo"))
DELIVERED = ("entregue", "entregue", "entregues")


@dataclass(frozen=True, slots=True)
class LineState:
    """As contas da linha para o `/estado`: o que saiu hoje, a cota, o silêncio e o fusível."""

    sent_today: int
    daily: int
    quiet: datetime | None = None
    blown: datetime | None = None


def _clock(at: datetime, zone: tzinfo, now: datetime) -> str:
    local, today = at.astimezone(zone), now.astimezone(zone).date()
    hhmm = local.strftime("%H:%M")
    return hhmm if local.date() == today else f"{local.strftime('%d/%m')} às {hhmm}"


def _when(world: Projection) -> str:
    if world.simtime is None:
        return "Escritório"
    at = datetime.fromisoformat(world.simtime)
    return f"Escritório, {WEEKDAYS[at.weekday()]} {at.strftime('%d/%m')} às {at.strftime('%H:%M')}"


def _name(entity_id: str, entity: Mapping[str, Any], names: Mapping[str, str]) -> str:
    return str(entity.get("display_name") or names.get(entity_id) or entity_id)


def _attrs(entity: Mapping[str, Any]) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], entity.get("attributes") or {})


def _room(world: Projection, names: Mapping[str, str]) -> list[str]:
    inside = sorted(
        _name(entity_id, entity, names)
        for entity_id, entity in world.entities.items()
        if entity.get("kind") == "avatar" and "position" in entity
    )
    lines = [f"Na sala: {', '.join(inside)}." if inside else "Ninguém na sala."]
    if any(_attrs(e).get("aberto_pelo_telefone") for e in world.entities.values()):
        lines.append("Aberto pelo telefone: o /fechar manda embora quem ele chamou.")
    return lines


def _tickets(world: Projection) -> str:
    states = Counter(
        str(_attrs(e).get("estado")) for e in world.entities.values() if e.get("kind") == "ticket"
    )
    parts = [
        f"{states[key]} {plural if states[key] > 1 else one}"
        for key, one, plural in (*TICKET_STATES, DELIVERED)
        if states[key]
    ]
    return f"Pedidos: {', '.join(parts)}." if parts else "Nenhum pedido aberto no quadro."


def _hands(world: Projection, names: Mapping[str, str]) -> str:
    """As mãos abertas e, quando houve, quantas a mente do gerente respondeu sozinha hoje (o
    passo 8): as do dia de hoje, respondidas pela tela com o controlador `llm`."""
    found: list[tuple[int, str]] = []
    by_mind = 0
    for entity in world.entities.values():
        attrs = _attrs(entity)
        if entity.get("kind") != "hand":
            continue
        if attrs.get("estado") == "aberta":
            dev = str(attrs.get("dev") or "?")
            dev_entity = cast(Mapping[str, Any], world.entities.get(dev) or {})
            found.append((int(attrs.get("pedido_numero") or 0), _name(dev, dev_entity, names)))
        elif attrs.get("controlador") == "llm" and attrs.get("dia") == world.day:
            by_mind += 1
    text = "Nenhuma mão levantada."
    if found:
        listed = ", ".join(f"pedido {number} ({who})" for number, who in sorted(found))
        text = f"Mãos levantadas: {listed}."
    if by_mind:
        text += f" A mente do gerente respondeu {by_mind} {'mão' if by_mind == 1 else 'mãos'} hoje."
    return text


def spent_today(guard: Mapping[str, Any] | None, day: int) -> float | None:
    """O gasto do dia do mundo, pelo sinal da guarda: o do último dia com chamadas, se é hoje."""
    if guard is None:
        return None
    return float(guard.get("spent_day_usd") or 0) if guard.get("day") == day else 0.0


def day_left(guard: Mapping[str, Any] | None, day: int) -> float | None:
    """Quanto sobra do teto do dia, ou nada sem sinal da guarda."""
    spent = spent_today(guard, day)
    if guard is None or spent is None:
        return None
    limits = cast(Mapping[str, Any], guard.get("limits") or {})
    return max(0.0, float(limits.get("usd_per_sim_day") or 0) - spent)


def _money(guard: Mapping[str, Any] | None, day: int) -> str:
    spent = spent_today(guard, day)
    if guard is None or spent is None:
        return "Gasto do dia: ainda sem sinal da guarda."
    limits = cast(Mapping[str, Any], guard.get("limits") or {})
    text = f"Gasto do dia: {usd(spent)} de {usd(float(limits.get('usd_per_sim_day') or 0))}."
    exceeded = {str(x) for x in cast(Sequence[Any], guard.get("exceeded") or ())}
    if "total" in exceeded:
        text += " O teto total do mundo foi batido: as mentes estão desligadas."
    elif "day" in exceeded and guard.get("day") == day:
        text += " O teto do dia foi batido: as mentes estão desligadas."
    if guard.get("stopped"):
        text += " As mentes estão paradas pelo /parar."
    return text


def _line(line: LineState, zone: tzinfo, now: datetime) -> str:
    text = f"Linha: {line.sent_today} de {line.daily} mensagens hoje."
    if line.quiet is not None:
        text += f" Quieta até {_clock(line.quiet, zone, now)}."
    if line.blown is not None:
        text += " O fusível está aberto: só o /religar a volta."
    return text


def limits_line(counts: Mapping[tuple[str, str], int], names: Mapping[str, str]) -> str:
    """As travas atingidas no dia: quantas vezes cada uma, e de quem, quando foi um dev."""
    if not counts:
        return "Nenhuma trava atingida hoje."
    by_limit: dict[str, Counter[str]] = {}
    for (limit, who), times in counts.items():
        by_limit.setdefault(limit, Counter())[who] += times
    lines = ["Travas atingidas hoje:"]
    for limit in sorted(by_limit, key=lambda name: (-sum(by_limit[name].values()), name)):
        who = by_limit[limit]
        times = sum(who.values())
        people = sorted(names[w] for w in who if w in names)
        text = f"- {LIMITS.get(limit, limit)}, {times} {'vez' if times == 1 else 'vezes'}"
        lines.append(f"{text} ({', '.join(people)})" if people else text)
    return "\n".join(lines)


def status_text(
    world: Projection,
    guard: Mapping[str, Any] | None,
    line: LineState,
    *,
    names: Mapping[str, str],
    zone: tzinfo,
    now: datetime,
    limits: Mapping[tuple[str, str], int] | None = None,
) -> str:
    """A mensagem do `/estado`."""
    lines = [
        f"{_when(world)}.",
        *_room(world, names),
        _tickets(world),
        _hands(world, names),
        _money(guard, world.day),
        _line(line, zone, now),
    ]
    if limits is not None:
        lines.append(limits_line(limits, names))
    return "\n".join(lines)
