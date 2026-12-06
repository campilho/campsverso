"""Uso: python -m tools.robos.resumo <arquivo>.

O arquivo é o de um dia do escritório: um fato por linha, o envelope inteiro, em JSON (ou o mesmo
em .jsonl.gz). O robô escreve o resumo do dia em português, de até 1.000 caracteres, para o
telefone das 18:00: os pedidos, as mãos, o gasto e as travas. O mesmo arquivo dá o mesmo texto;
uma linha que não é JSON e um tipo desconhecido ficam de fora.
"""

import gzip
import json
import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import cast

LIMIT = 1000
_PREFIX = "campsverso."

# Os estados do pedido no resumo, na ordem do texto: o tipo do fato (sem prefixo nem versão).
_TICKET_STEPS = (
    ("office.ticket.created", "criados"),
    ("office.ticket.taken", "pegos"),
    ("office.ticket.delivered", "entregues"),
    ("office.ticket.pr_opened", "com PR aberto"),
    ("office.ticket.pr_merged", "mesclados"),
    ("office.ticket.returned", "devolvidos"),
    ("office.ticket.archived", "arquivados"),
)


@dataclass
class _Day:
    date: str = ""
    tickets: dict[str, set[int]] = field(default_factory=lambda: {}, init=False)
    pull_requests: dict[int, int] = field(default_factory=lambda: {}, init=False)
    devs: dict[int, str] = field(default_factory=lambda: {}, init=False)
    raised: list[tuple[int, str]] = field(default_factory=lambda: [], init=False)
    by_mind: list[tuple[int, str]] = field(default_factory=lambda: [], init=False)
    by_manager: list[tuple[int, str]] = field(default_factory=lambda: [], init=False)
    by_phone: list[tuple[int, str]] = field(default_factory=lambda: [], init=False)
    expired: list[tuple[int, str]] = field(default_factory=lambda: [], init=False)
    spent: dict[str, float] = field(default_factory=lambda: {}, init=False)
    limits: list[str] = field(default_factory=lambda: [], init=False)


def _facts(lines: Iterator[str]) -> Iterator[tuple[str, dict[str, object]]]:
    """O tipo sem prefixo nem versão e o payload de cada fato que se lê; o resto fica de fora."""
    for line in lines:
        try:
            envelope: object = json.loads(line)
        except ValueError, RecursionError:
            continue
        if not isinstance(envelope, dict):
            continue
        fields = cast(dict[str, object], envelope)
        kind, data = fields.get("type"), fields.get("data")
        if not isinstance(kind, str) or not kind.startswith(_PREFIX) or not isinstance(data, dict):
            continue
        name, _, version = kind[len(_PREFIX) :].rpartition(".")
        if not name or not version.startswith("v"):
            continue
        payload = cast(dict[str, object], data)
        simtime = fields.get("simtime")
        if isinstance(simtime, str) and len(simtime) >= 10:
            payload = {**payload, "_date": simtime[:10]}
        yield name, payload


def _int(data: dict[str, object], key: str) -> int | None:
    value = data.get(key)
    return value if type(value) is int else None


def _str(data: dict[str, object], key: str) -> str | None:
    value = data.get(key)
    return value if isinstance(value, str) and value else None


def _read(facts: Sequence[tuple[str, dict[str, object]]]) -> _Day:
    day = _Day()
    dates = sorted({date for _, data in facts if (date := _str(data, "_date"))})
    if dates:
        day.date = dates[0] if dates[0] == dates[-1] else f"{dates[0]} a {dates[-1]}"
    for name, data in facts:
        number = _int(data, "number")
        if name in ("office.ticket.created", "office.ticket.taken", "office.ticket.delivered"):
            dev = _str(data, "assignee") if name == "office.ticket.created" else _str(data, "by")
            if number is not None and dev is not None:
                day.devs[number] = dev
        if name.startswith("office.ticket.") and number is not None:
            day.tickets.setdefault(name, set()).add(number)
            pull_request = _int(data, "pull_request")
            if name == "office.ticket.pr_opened" and pull_request is not None:
                day.pull_requests[number] = pull_request
        elif name.startswith("office.hand."):
            hand = (_int(data, "ticket_number") or 0, _str(data, "avatar_id") or "")
            if name == "office.hand.raised":
                day.raised.append(hand)
            elif name == "office.hand.expired":
                day.expired.append(hand)
            elif name == "office.hand.answered" and data.get("channel") == "phone":
                day.by_phone.append(hand)
            elif name == "office.hand.answered":
                controller = data.get("controller")
                ref = cast(dict[str, object], controller) if isinstance(controller, dict) else {}
                (day.by_mind if ref.get("type") == "llm" else day.by_manager).append(hand)
        elif name == "llm.call.completed" and data.get("charged") is True:
            cost = data.get("cost_usd")
            if isinstance(cost, int | float) and not isinstance(cost, bool):
                who = _str(data, "avatar_id") or _controller_id(data) or "?"
                day.spent[who] = day.spent.get(who, 0.0) + float(cost)
        elif name == "office.limit.reached":
            who, outcome = _str(data, "who") or "?", _str(data, "outcome") or "?"
            day.limits.append(f"{_str(data, 'limit') or '?'} ({who}, {outcome})")
        elif name == "ops.budget.exceeded":
            day.limits.append(_budget(data))
    return day


def _controller_id(data: dict[str, object]) -> str | None:
    controller = data.get("controller")
    if not isinstance(controller, dict):
        return None
    return _str(cast(dict[str, object], controller), "id")


def _usd(value: object) -> str:
    amount = float(value) if isinstance(value, int | float) else 0.0
    return f"US$ {amount:.2f}".replace(".", ",")


def _budget(data: dict[str, object]) -> str:
    scope = data.get("scope")
    where = {"day": "do dia", "total": "do mundo"}.get(str(scope), "")
    if scope == "ticket":
        where = f"do {_str(data, 'ticket_id') or 'pedido'}"
    spent, limit = _usd(data.get("spent_usd")), _usd(data.get("limit_usd"))
    return f"teto {where} ({spent} de {limit})" if where else f"teto ({spent} de {limit})"


def _items(entries: Sequence[str], most: int | None) -> str:
    if most is None or len(entries) <= most:
        return ", ".join(entries)
    shown = ", ".join(entries[:most])
    rest = f"+{len(entries) - most}"
    return f"{shown}, {rest}" if shown else rest


def _hands(label: str, hands: Sequence[tuple[int, str]], most: int | None) -> str:
    entries = [f"pedido {n} ({dev})" if dev else f"pedido {n}" for n, dev in sorted(hands)]
    listed = _items(entries, most)
    return f"{label} {len(hands)}" + (f": {listed}" if listed else "")


def _render(day: _Day, most: int | None) -> str:
    lines = [f"Resumo do dia {day.date}" if day.date else "Resumo do dia"]

    def ticket(number: int, name: str) -> str:
        details = [dev] if (dev := day.devs.get(number)) else []
        if name == "office.ticket.pr_opened" and number in day.pull_requests:
            details.append(f"PR #{day.pull_requests[number]}")
        return f"{number} ({', '.join(details)})" if details else str(number)

    steps: list[str] = []
    for name, label in _TICKET_STEPS:
        numbers = sorted(day.tickets.get(name, set()))
        if numbers:
            steps.append(f"{label} {_items([ticket(n, name) for n in numbers], most)}")
    lines.append("Pedidos: " + ("; ".join(steps) if steps else "nenhum movimento") + ".")

    hands: list[tuple[str, Sequence[tuple[int, str]]]] = [
        ("levantadas", day.raised),
        ("respondidas na sala pela mente do gerente", day.by_mind),
        ("respondidas na sala pelo Camps", day.by_manager),
        ("respondidas pelo telefone", day.by_phone),
        ("vencidas", day.expired),
    ]
    if any(group for _, group in hands):
        lines.append("Mãos: " + "; ".join(_hands(label, g, most) for label, g in hands) + ".")
    else:
        lines.append("Mãos: nenhuma.")

    total = sum(day.spent[who] for who in sorted(day.spent))
    per_dev = [f"{who} {_usd(day.spent[who])}" for who in sorted(day.spent)]
    shown = _items(per_dev, most)
    lines.append(f"Gasto: {_usd(total)}" + (f" ({shown})" if shown else "") + ".")

    trava = _items(day.limits, most)
    lines.append(f"Travas: {trava}." if trava else "Travas: nenhuma trava.")
    return "\n".join(lines)


def summary(lines: Iterator[str]) -> str:
    """O resumo de um dia de fatos, de até 1.000 caracteres: as listas encolhem antes do corte."""
    day = _read(list(_facts(lines)))
    if not day.date and not (day.tickets or day.raised or day.spent or day.limits):
        return "Resumo do dia: nenhum fato no arquivo."
    text = ""
    for most in (None, 10, 5, 3, 1, 0):
        text = _render(day, most)
        if len(text) <= LIMIT:
            return text
    return text[: LIMIT - 1] + "…"


def _opener(path: Path) -> Callable[[], Iterator[str]]:
    def lines() -> Iterator[str]:
        if path.name.endswith(".gz"):
            with gzip.open(path, mode="rt", encoding="utf-8", errors="replace") as source:
                yield from source
        else:
            with path.open(encoding="utf-8", errors="replace") as source:
                yield from source

    return lines


def main(argv: Sequence[str]) -> int:
    usage = "python -m tools.robos.resumo ARQUIVO (.jsonl ou .jsonl.gz)"
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        print(f"uso: {usage}")
        return 2
    try:
        text = summary(_opener(Path(argv[0]))())
    except OSError, EOFError:
        print("erro ao ler o arquivo do dia")
        return 1
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
