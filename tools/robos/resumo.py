"""Resumo para o telefone das 18h. Uso: python -m tools.robos.resumo <arquivo.jsonl[.gz]>."""

import gzip
import json
import sys
from collections import Counter, defaultdict
from collections.abc import Iterable, Sequence
from decimal import Decimal
from pathlib import Path
from typing import cast

_TICKETS = {
    "office.ticket.created.v1": "criados",
    "office.ticket.taken.v1": "pegos",
    "office.ticket.delivered.v1": "entregues",
    "office.ticket.pr_opened.v1": "com PR aberto",
    "office.ticket.pr_merged.v1": "mesclados",
    "office.ticket.returned.v1": "devolvidos",
    "office.ticket.returned.v2": "devolvidos",
    "office.ticket.archived.v1": "arquivados",
}


def _facts(lines: Iterable[bytes]) -> Iterable[tuple[str, dict[str, object]]]:
    for line in lines:
        try:
            event = json.loads(line, parse_float=Decimal)
        except ValueError, RecursionError:
            continue
        if isinstance(event, dict):
            envelope = cast(dict[str, object], event)
            kind, data = envelope.get("type"), envelope.get("data")
            if isinstance(kind, str) and kind.startswith("campsverso.") and isinstance(data, dict):
                yield kind.removeprefix("campsverso."), cast(dict[str, object], data)


def _money(value: Decimal | int) -> str:
    amount = Decimal(value)
    if abs(amount.adjusted()) > 20:
        return format(amount, ".6E").replace(".", ",")
    return format(amount.normalize(), "f").replace(".", ",")


def _render(groups: dict[str, list[str]]) -> str:
    # Reserve espaço para todos os totais. Distribua o restante entre as listas de detalhes.
    labels = list(groups)
    lines = labels.copy()
    room = 1000 - sum(len(line) + 1 for line in lines)
    lists = list(groups.values())
    for index in range(max(map(len, lists), default=0)):
        added = False
        for row, items in enumerate(lists):
            if index >= len(items):
                continue
            detail = (" — " if lines[row] == labels[row] else ", ") + items[index]
            if len(detail) <= room:
                lines[row] += detail
                room -= len(detail)
                added = True
        if not added:
            break
    return "\n".join(lines)


def summarize(lines: Iterable[bytes]) -> str:
    owners: dict[int, str] = {}
    first_owner: dict[int, str] = {}
    tickets: dict[str, list[tuple[int, str | None]]] = defaultdict(list)
    hands: Counter[str] = Counter()
    costs: dict[str, Decimal] = defaultdict(Decimal)
    limits: Counter[str] = Counter()
    budgets: Counter[str] = Counter()
    for kind, data in _facts(lines):
        if kind in _TICKETS:
            number = data.get("number")
            if type(number) is not int:
                continue
            owner = data.get("assignee") if kind == "office.ticket.created.v1" else None
            if kind in ("office.ticket.taken.v1", "office.ticket.delivered.v1"):
                owner = data.get("by")
            if isinstance(owner, str):
                owners[number] = owner
                first_owner.setdefault(number, owner)
            tickets[_TICKETS[kind]].append((number, owners.get(number)))
        elif kind == "office.hand.raised.v1":
            hands["levantadas"] += 1
        elif kind == "office.hand.expired.v1":
            hands["vencidas"] += 1
        elif kind == "office.hand.answered.v1":
            if data.get("channel") == "phone":
                hands["respondidas pelo telefone"] += 1
            elif data.get("channel") == "screen":
                controller = data.get("controller")
                label = "respondidas na sala"
                if isinstance(controller, dict):
                    controller_type = cast(dict[str, object], controller).get("type")
                    if controller_type == "llm":
                        label = "respondidas na sala (mente do gerente)"
                    elif controller_type == "human":
                        label = "respondidas na sala (Camps)"
                hands[label] += 1
        elif kind == "llm.call.completed.v1" and data.get("charged") is True:
            cost = data.get("cost_usd")
            if isinstance(cost, (int, Decimal)):
                costs[str(data.get("avatar_id", "sem dev identificado"))] += cost
        elif kind == "office.limit.reached.v1":
            limits[f"{data.get('limit')} ({data.get('who')})"] += 1
        elif kind in ("ops.budget.exceeded.v1", "ops.budget.exceeded.v2"):
            scope = {"day": "dia", "total": "total", "ticket": data.get("ticket_id", "pedido")}
            limit = data.get("limit_usd")
            if isinstance(limit, (int, Decimal)):
                budgets[f"{scope.get(str(data.get('scope')))} US$ {_money(limit)}"] += 1

    groups: dict[str, list[str]] = {}
    for label in dict.fromkeys(_TICKETS.values()):
        if entries := tickets.get(label):
            details: list[str] = []
            for number, owner in entries:
                if owner is None and label == "criados":
                    owner = first_owner.get(number)
                details.append(f"#{number} {owner or 'sem dev identificado'}")
            groups[f"Pedidos {label} ({len(entries)})"] = details
    if not groups:
        groups["Nenhum pedido movimentado."] = []
    hand_counts = ", ".join(f"{label}: {count}" for label, count in sorted(hands.items()))
    groups["Mãos: " + (hand_counts or "nenhuma")] = []
    groups[f"Gasto total US$ {_money(sum(costs.values()))}"] = [
        f"{dev} US$ {_money(cost)}" for dev, cost in sorted(costs.items())
    ]
    for title, counts in (("Travas", limits), ("Tetos de gasto", budgets)):
        if counts:
            groups[f"{title} ({counts.total()})"] = [
                f"{name} ({count}x)" for name, count in sorted(counts.items())
            ]
    if not limits and not budgets:
        groups["Travas: nenhuma trava"] = []
    return _render(groups)


def main(argv: Sequence[str]) -> int:
    if len(argv) != 1:
        print("uso: python -m tools.robos.resumo <arquivo.jsonl[.gz]>", file=sys.stderr)
        return 2
    path = Path(argv[0])
    try:
        with gzip.open(path, "rb") if path.suffix == ".gz" else path.open("rb") as source:
            print(summarize(source))
    except EOFError, OSError:
        print(f"erro ao ler o arquivo {path}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
