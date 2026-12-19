"""O relatório das travas (o M29, ADR-0098; o plano, §4): `make travas`.

Lê o arquivo de um mundo e escreve, por dia, cada trava que disparou: quantas vezes, a primeira e
a última hora, quem e o que aconteceu. Lê também os tetos de gasto da guarda, os freios que o
usuário puxou (o `/parar`, o `/religar` e o `/quieto`, e desde o M32 a pausa e o soltar de um
pedido) e a conta das mensagens da linha. Não chama modelo nenhum. O teto do dia ou o total que
não pausa o mundo aparece como `seguiu` (no escritório, as mentes desligam ou as sessões param); o
teto de um pedido, como `estourou`, e o dev que o estaciona, na mesma linha, como `estacionou`.

O dia e a hora são os do mundo (o `simtime`); um fato sem ele, de um serviço que ainda não viu o
mundo, fica no dia e na hora de São Paulo. `--de` e `--ate` limitam o período, os dois inclusive.
"""

import argparse
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from zoneinfo import ZoneInfo

from campsverso_tools.metrics import read_archive

LIMIT_REACHED = "campsverso.office.limit.reached.v1"
BUDGET_EXCEEDED = tuple(f"campsverso.ops.budget.exceeded.v{n}" for n in (1, 2, 3))
MINDS_SWITCHED = "campsverso.ops.minds.switched.v1"
PHONE_SENT = "campsverso.office.phone.sent.v1"
PHONE_RECEIVED = "campsverso.office.phone.received.v1"
PAUSE_REQUESTED = "campsverso.office.session.pause_requested.v1"
RELEASED = "campsverso.office.ticket.released.v1"
SAO_PAULO = ZoneInfo("America/Sao_Paulo")
WEEKDAYS = ("Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo")
CEILINGS = {
    "day": "teto_do_dia",
    "ticket": "teto_do_pedido",
    "project": "teto_do_projeto",
    "total": "teto_total",
}
SENT_KINDS = {
    "hand": ("mão", "mãos"),
    "reply": ("resposta", "respostas"),
    "alarm": ("alarme", "alarmes"),
}
CLOSED = "fechou"  # o fim de um fusível: aparece no que aconteceu, mas não conta como disparo


@dataclass
class Limit:
    """Uma trava num dia: os disparos, em ordem."""

    times: list[str] = field(default_factory=list[str])
    who: set[str] = field(default_factory=set[str])
    outcomes: Counter[str] = field(default_factory=Counter[str])

    @property
    def count(self) -> int:
        return sum(n for outcome, n in self.outcomes.items() if outcome != CLOSED)


@dataclass
class Day:
    """O que um dia teve: as travas, os freios e as mensagens da linha."""

    limits: dict[str, Limit] = field(default_factory=dict[str, Limit])
    brakes: list[str] = field(default_factory=list[str])
    sent: Counter[str] = field(default_factory=Counter[str])
    received: int = 0


def when(envelope: Mapping[str, Any]) -> tuple[str, str]:
    """O dia (`AAAA-MM-DD`) e a hora (`HH:MM`) de um fato, no relógio do mundo."""
    simtime = envelope.get("simtime")
    if simtime:
        at = datetime.fromisoformat(str(simtime))
    else:
        at = datetime.fromisoformat(str(envelope["time"]).replace("Z", "+00:00")).astimezone(
            SAO_PAULO
        )
    return at.date().isoformat(), at.strftime("%H:%M")


def _limit(day: Day, name: str, at: str, who: str, outcome: str) -> None:
    found = day.limits.setdefault(name, Limit())
    found.times.append(at)
    found.who.add(who)
    found.outcomes[outcome] += 1


def collect(
    events: Iterable[Mapping[str, Any]], *, since: str | None = None, until: str | None = None
) -> dict[str, Day]:
    """Os dias do período, com o que cada um teve. Os outros fatos do arquivo não entram."""
    days: dict[str, Day] = {}
    for envelope in events:
        kind = envelope.get("type")
        if kind not in (
            LIMIT_REACHED,
            MINDS_SWITCHED,
            PHONE_SENT,
            PHONE_RECEIVED,
            PAUSE_REQUESTED,
            RELEASED,
            *BUDGET_EXCEEDED,
        ):
            continue
        date, at = when(envelope)
        if (since and date < since) or (until and date > until):
            continue
        day = days.setdefault(date, Day())
        data = cast(Mapping[str, Any], envelope.get("data") or {})
        if kind == LIMIT_REACHED:
            _limit(day, str(data["limit"]), at, str(data["who"]), str(data["outcome"]))
        elif kind in BUDGET_EXCEEDED:
            scope = str(data["scope"])
            if data.get("paused"):
                outcome = "pausou"
            else:
                outcome = "estourou" if scope in ("ticket", "project") else "seguiu"
            _limit(day, CEILINGS.get(scope, f"teto_{scope}"), at, "guarda", outcome)
        elif kind == PAUSE_REQUESTED:
            via = "pelo telefone" if data.get("via") == "telefone" else "pela tela"
            day.brakes.append(f"{at} o gerente pausou o pedido {data['number']} {via}")
        elif kind == RELEASED:
            day.brakes.append(f"{at} o gerente soltou o pedido {data['number']}")
        elif kind == MINDS_SWITCHED:
            day.brakes.append(f"{at} as mentes {'voltaram' if data.get('on') else 'pararam'}")
        elif kind == PHONE_SENT:
            day.sent[str(data["kind"])] += 1
        else:
            day.received += 1
            if data.get("kind") == "command" and data.get("command") == "quieto":
                hours = float(data.get("hours", 0))
                text = "acabou" if hours == 0 else f"por {_hours(hours)}"
                day.brakes.append(f"{at} /quieto {text}")
    return days


def _hours(hours: float) -> str:
    number = f"{hours:g}".replace(".", ",")
    return f"{number} h"


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _outcomes(limit: Limit) -> str:
    if len(limit.outcomes) == 1:
        return next(iter(limit.outcomes))
    return ", ".join(f"{outcome} ({n})" for outcome, n in limit.outcomes.items())


def _line(day: Day) -> str | None:
    total = sum(day.sent.values())
    if not total and not day.received:
        return None
    kinds = [
        _plural(n, *SENT_KINDS.get(kind, (kind, kind)))
        for kind in (*SENT_KINDS, *sorted(set(day.sent) - set(SENT_KINDS)))
        if (n := day.sent.get(kind, 0))
    ]
    sent = _plural(total, "mensagem mandada", "mensagens mandadas")
    detail = f" ({', '.join(kinds)})" if kinds else ""
    return f"A linha: {sent}{detail} e {_plural(day.received, 'recebida', 'recebidas')}."


def render(world: str, folder: Path, days: Mapping[str, Day]) -> str:
    """O relatório em markdown, um dia por seção, do mais antigo ao mais novo."""
    lines = [f"# As travas de {world}", "", f"Lido de `{folder}`, sem chamar modelo nenhum.", ""]
    if not days:
        lines.append("Nenhuma trava, nenhum freio e nenhuma mensagem da linha no período.")
        return "\n".join(lines) + "\n"
    for date in sorted(days):
        day = days[date]
        weekday = WEEKDAYS[datetime.fromisoformat(date).weekday()]
        lines += [f"## {weekday}, {date[8:10]}/{date[5:7]}/{date[:4]}", ""]
        if day.limits:
            lines += [
                "| Trava | Vezes | Primeira | Última | Quem | O que aconteceu |",
                "|---|---:|---|---|---|---|",
            ]
            ordered = sorted(day.limits.items(), key=lambda item: (min(item[1].times), item[0]))
            for name, limit in ordered:
                who = ", ".join(sorted(limit.who))
                lines.append(
                    f"| `{name}` | {limit.count} | {min(limit.times)} | {max(limit.times)} "
                    f"| {who} | {_outcomes(limit)} |"
                )
        else:
            lines.append("Nenhuma trava disparou.")
        lines.append("")
        if day.brakes:
            lines += [f"Os freios: {'; '.join(day.brakes)}.", ""]
        if (line := _line(day)) is not None:
            lines += [line, ""]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_tools.limits_report")
    parser.add_argument("archive", type=Path, help="a pasta do arquivo do mundo")
    parser.add_argument("--de", dest="since", help="o primeiro dia, AAAA-MM-DD")
    parser.add_argument("--ate", dest="until", help="o último dia, AAAA-MM-DD")
    args = parser.parse_args(argv)
    folder = cast(Path, args.archive)
    if not folder.is_dir():
        print(f"travas: não achei o arquivo do mundo em {folder}", file=sys.stderr)
        return 1
    for value in (args.since, args.until):
        if value is not None:
            try:
                datetime.strptime(str(value), "%Y-%m-%d")
            except ValueError:
                print(f"travas: o dia {value!r} não é AAAA-MM-DD", file=sys.stderr)
                return 2
    days = collect(read_archive(folder), since=args.since, until=args.until)
    sys.stdout.write(render(folder.name, folder, days))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
