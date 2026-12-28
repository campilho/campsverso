"""Resumo: resume o arquivo de um dia do escritório em até 1.000 caracteres.

Uso: python -m tools.robos.resumo <arquivo>
"""

import gzip
import json
import sys
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

MAX_CHARS = 1000

_TICKET_CREATED = "campsverso.office.ticket.created.v1"
_TICKET_TAKEN = "campsverso.office.ticket.taken.v1"
_TICKET_DELIVERED = "campsverso.office.ticket.delivered.v1"
_TICKET_PR_OPENED = "campsverso.office.ticket.pr_opened.v1"
_TICKET_PR_MERGED = "campsverso.office.ticket.pr_merged.v1"
_TICKET_RETURNED = ("campsverso.office.ticket.returned.v1", "campsverso.office.ticket.returned.v2")
_TICKET_ARCHIVED = "campsverso.office.ticket.archived.v1"

_HAND_RAISED = "campsverso.office.hand.raised.v1"
_HAND_ANSWERED = "campsverso.office.hand.answered.v1"
_HAND_EXPIRED = "campsverso.office.hand.expired.v1"

_LLM_COMPLETED = "campsverso.llm.call.completed.v1"
_LIMIT_REACHED = "campsverso.office.limit.reached.v1"
_BUDGET_EXCEEDED = tuple(f"campsverso.ops.budget.exceeded.v{n}" for n in (1, 2, 3))

# Cada passo do caminho do pedido no dia, na ordem em que aparece na linha.
# `devolvido` mostra sempre o número (`1x`); os outros passos só quando passa de 1.
_TICKET_STEPS: tuple[tuple[str, str, bool], ...] = (
    ("created", "criado", False),
    ("taken", "pego", False),
    ("delivered", "entregue", False),
    ("returned", "devolvido", True),
    ("pr_opened", "com PR aberto", False),
    ("pr_merged", "mesclado", False),
    ("archived", "arquivado", False),
)

_FINISHED_STEPS = ("pr_merged", "archived")


@dataclass
class TicketStory:
    """O caminho de um pedido no dia: os passos e quem trabalhou nele."""

    counts: Counter[str] = field(default_factory=Counter[str])
    last_seen: dict[str, int] = field(default_factory=dict[str, int])
    devs: list[str] = field(default_factory=list[str])

    def add(self, category: str, dev: str | None, *, order: int) -> None:
        self.counts[category] += 1
        self.last_seen[category] = order
        if dev is not None and dev not in self.devs:
            self.devs.append(dev)

    def finished(self) -> bool:
        return any(self.counts[step] > 0 for step in _FINISHED_STEPS)


@dataclass
class DaySummary:
    """Os fatos agregados de um dia do escritório."""

    tickets: dict[int, TicketStory] = field(default_factory=dict[int, TicketStory])
    hands_raised: int = 0
    hands_room_mind: int = 0
    hands_room_camps: int = 0
    hands_phone: int = 0
    hands_expired: int = 0
    total_usd: float = 0.0
    spend_by_dev: dict[str, float] = field(default_factory=dict[str, float])
    limits: Counter[tuple[str, str]] = field(default_factory=Counter[tuple[str, str]])
    budgets: Counter[str] = field(default_factory=Counter[str])


def _as_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _as_str(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped or None


def _as_non_negative_float(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    amount = float(value)
    return amount if amount >= 0 else None


def _usd(value: float) -> str:
    """Formata dólares como no restante do escritório: `US$ 12,40`."""
    return f"US$ {value:.2f}".replace(".", ",")


def _is_gzip(path: Path) -> bool:
    if path.suffix == ".gz":
        return True
    with path.open("rb") as handle:
        return handle.read(2) == b"\x1f\x8b"


def iter_events(path: Path) -> Iterator[dict[str, object]]:
    """Lê envelopes JSON linha a linha (aceita .jsonl e .jsonl.gz), ignorando linhas quebradas."""
    opener = gzip.open if _is_gzip(path) else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.strip()
            if not line:
                continue
            try:
                parsed: object = json.loads(line)
            except ValueError:
                continue
            if isinstance(parsed, dict):
                yield cast(dict[str, object], parsed)


def _record_ticket(
    day: DaySummary,
    category: str,
    data: Mapping[str, object],
    *,
    order: int,
    dev_from_by: bool = False,
) -> None:
    number = _as_int(data.get("number"))
    if number is None:
        return
    dev = _as_str(data.get("by")) if dev_from_by else None
    day.tickets.setdefault(number, TicketStory()).add(category, dev, order=order)


def _record_hand_answered(day: DaySummary, data: Mapping[str, object]) -> None:
    channel = _as_str(data.get("channel"))
    if channel == "phone":
        day.hands_phone += 1
        return
    if channel == "screen":
        controller = data.get("controller")
        if isinstance(controller, dict):
            ctrl = cast(Mapping[str, object], controller)
            if _as_str(ctrl.get("type")) == "llm":
                day.hands_room_mind += 1
                return
        day.hands_room_camps += 1


def _record_llm_call(day: DaySummary, data: Mapping[str, object]) -> None:
    if data.get("charged") is not True:
        return
    cost = _as_non_negative_float(data.get("cost_usd"))
    if cost is None:
        return
    day.total_usd += cost
    dev = _as_str(data.get("avatar_id")) or "outros"
    day.spend_by_dev[dev] = day.spend_by_dev.get(dev, 0.0) + cost


def _record_budget(day: DaySummary, data: Mapping[str, object]) -> None:
    scope = _as_str(data.get("scope")) or "desconhecido"
    if scope == "day":
        label = "teto do dia"
    elif scope == "total":
        label = "teto total"
    elif scope == "ticket":
        ticket_id = _as_str(data.get("ticket_id"))
        label = f"teto do pedido {ticket_id}" if ticket_id else "teto do pedido"
    elif scope == "project":
        project_id = _as_str(data.get("project_id"))
        label = f"teto do projeto {project_id}" if project_id else "teto do projeto"
    else:
        label = f"teto {scope}"
    day.budgets[label] += 1


def collect(events: Iterable[Mapping[str, object]]) -> DaySummary:
    """Agrega os fatos relevantes de um dia; tipos desconhecidos são ignorados."""
    day = DaySummary()
    order = 0
    for envelope in events:
        kind = _as_str(envelope.get("type"))
        raw_data = envelope.get("data")
        if kind is None or not isinstance(raw_data, dict):
            continue
        data = cast(Mapping[str, object], raw_data)

        if kind == _TICKET_CREATED:
            order += 1
            _record_ticket(day, "created", data, order=order)
        elif kind == _TICKET_TAKEN:
            order += 1
            _record_ticket(day, "taken", data, order=order, dev_from_by=True)
        elif kind == _TICKET_DELIVERED:
            order += 1
            _record_ticket(day, "delivered", data, order=order, dev_from_by=True)
        elif kind == _TICKET_PR_OPENED:
            order += 1
            _record_ticket(day, "pr_opened", data, order=order)
        elif kind == _TICKET_PR_MERGED:
            order += 1
            _record_ticket(day, "pr_merged", data, order=order)
        elif kind in _TICKET_RETURNED:
            order += 1
            _record_ticket(day, "returned", data, order=order)
        elif kind == _TICKET_ARCHIVED:
            order += 1
            _record_ticket(day, "archived", data, order=order)
        elif kind == _HAND_RAISED:
            day.hands_raised += 1
        elif kind == _HAND_ANSWERED:
            _record_hand_answered(day, data)
        elif kind == _HAND_EXPIRED:
            day.hands_expired += 1
        elif kind == _LLM_COMPLETED:
            _record_llm_call(day, data)
        elif kind == _LIMIT_REACHED:
            limit_name = _as_str(data.get("limit"))
            who = _as_str(data.get("who")) or ""
            if limit_name is not None:
                day.limits[(limit_name, who)] += 1
        elif kind in _BUDGET_EXCEEDED:
            _record_budget(day, data)
    return day


def _ticket_text(number: int, story: TicketStory) -> str:
    present: list[tuple[str, str]] = []
    for key, label, always_count in _TICKET_STEPS:
        count = story.counts[key]
        if count == 0:
            continue
        present.append((key, f"{label} {count}x" if always_count or count > 1 else label))
    if present:
        # O último passo da linha é o último que aconteceu no dia.
        last_key = max(present, key=lambda item: story.last_seen[item[0]])[0]
        ordered = [text for key, text in present if key != last_key]
        ordered.extend(text for key, text in present if key == last_key)
    else:
        ordered = []
    who = f" {', '.join(story.devs)}" if story.devs else ""
    return f"#{number}{who}: {', '.join(ordered)}"


def _ticket_block(items: Sequence[str], total: int) -> str:
    if total == 0:
        return "Pedidos: nenhum movimento."
    lines = ["Pedidos:"]
    lines.extend(items if items else ["nenhum coube"])
    rest = total - len(items)
    if rest == 1:
        lines.append("1 pedido ficou de fora.")
    elif rest > 1:
        lines.append(f"{rest} pedidos ficaram de fora.")
    return "\n".join(lines)


def _format_tickets(day: DaySummary, *, budget: int) -> tuple[str, int]:
    """Formata uma linha por pedido; quando não cabe, prioriza os que não terminaram."""
    total = len(day.tickets)
    entries = [
        (number, _ticket_text(number, story), story.finished())
        for number, story in day.tickets.items()
    ]
    by_number = sorted(entries, key=lambda item: item[0])
    complete = _ticket_block([text for _, text, _ in by_number], total)
    if len(complete) <= budget or total == 0:
        return complete, 0

    # Os que ainda não terminaram vêm primeiro; depois os terminados.
    priority = sorted(entries, key=lambda item: (item[2], item[0]))
    items: list[str] = []
    for _, text, _ in priority:
        candidate = [*items, text]
        if len(_ticket_block(candidate, total)) <= budget:
            items = candidate
        else:
            # Um pedido comprido não impede os seguintes, que podem caber.
            continue
    return _ticket_block(items, total), total - len(items)


def _format_hands(day: DaySummary) -> str:
    total = (
        day.hands_raised
        + day.hands_room_mind
        + day.hands_room_camps
        + day.hands_phone
        + day.hands_expired
    )
    if total == 0:
        return "Mãos: nenhuma."
    return (
        f"Mãos: {day.hands_raised} levantadas; "
        f"na sala: {day.hands_room_mind} (mente do gerente), {day.hands_room_camps} (Camps); "
        f"pelo telefone: {day.hands_phone}; "
        f"vencidas: {day.hands_expired}."
    )


def _format_spend(day: DaySummary, *, max_devs: int | None = None) -> str:
    if not day.spend_by_dev:
        return f"Gasto: {_usd(day.total_usd)}."
    ordered = sorted(day.spend_by_dev.items(), key=lambda item: (-item[1], item[0]))
    if max_devs == 0:
        return f"Gasto: {_usd(day.total_usd)} ({len(ordered)} devs)."
    if max_devs is not None and len(ordered) > max_devs:
        shown = ordered[:max_devs]
        rest = len(ordered) - max_devs
        breakdown = "; ".join(f"{dev} {_usd(cost)}" for dev, cost in shown)
        return f"Gasto: {_usd(day.total_usd)} ({breakdown}; +{rest})."
    breakdown = "; ".join(f"{dev} {_usd(cost)}" for dev, cost in ordered)
    return f"Gasto: {_usd(day.total_usd)} ({breakdown})."


def _format_limits(day: DaySummary, *, compact: bool = False) -> str:
    if not day.limits and not day.budgets:
        return "Travas: nenhuma trava."
    if compact:
        parts: list[str] = []
        total_limits = sum(day.limits.values())
        total_budgets = sum(day.budgets.values())
        if total_limits:
            parts.append(f"{total_limits} {'trava' if total_limits == 1 else 'travas'}")
        if total_budgets:
            parts.append(
                f"{total_budgets} {'teto de gasto' if total_budgets == 1 else 'tetos de gasto'}"
            )
        return f"Travas: {', '.join(parts)}."

    items: list[str] = []
    for (limit_name, who), count in sorted(
        day.limits.items(), key=lambda item: (-item[1], item[0][0], item[0][1])
    ):
        if who and count > 1:
            items.append(f"{limit_name} ({who}, {count}x)")
        elif who:
            items.append(f"{limit_name} ({who})")
        elif count > 1:
            items.append(f"{limit_name} ({count}x)")
        else:
            items.append(limit_name)
    for label, count in sorted(day.budgets.items(), key=lambda item: (-item[1], item[0])):
        items.append(f"{label} ({count}x)" if count > 1 else label)
    return f"Travas: {'; '.join(items)}."


def render(day: DaySummary, *, max_chars: int = MAX_CHARS) -> str:
    """Formata o resumo do dia em português, respeitando o limite de caracteres."""
    attempts = (
        (None, False),
        (5, False),
        (0, False),
        (0, True),
    )
    header = "Resumo do dia:"
    text = ""
    for max_devs, compact_limits in attempts:
        tail = [
            _format_hands(day),
            _format_spend(day, max_devs=max_devs),
            _format_limits(day, compact=compact_limits),
        ]
        budget = max_chars - len(header) - sum(len(line) for line in tail) - 4
        tickets_line, rest = _format_tickets(day, budget=budget)
        text = "\n".join([header, tickets_line, *tail])
        if rest == 0 and len(text) <= max_chars:
            return text
    if len(text) <= max_chars:
        return text
    if max_chars <= 1:
        return text[:max_chars]
    return text[: max_chars - 1].rstrip() + "…"


def summarize_file(path: Path, *, max_chars: int = MAX_CHARS) -> str:
    """Lê o arquivo de um dia do escritório e devolve o resumo pronto."""
    return render(collect(iter_events(path)), max_chars=max_chars)


def main(argv: Sequence[str]) -> int:
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print("uso: python -m tools.robos.resumo <arquivo>")
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    path = Path(argv[0])
    try:
        text = summarize_file(path)
    except (OSError, EOFError, gzip.BadGzipFile) as error:
        print(f"erro ao ler {path}: {error}")
        return 1
    end = "\n" if len(text) < MAX_CHARS else ""
    print(text, end=end)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
