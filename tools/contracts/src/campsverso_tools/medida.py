"""A medida do escritório (o plano do M32, §6; ADR-0103): `make medida`.

Lê o arquivo de um mundo e, se houver, o diário do supervisor, e escreve, sem chamar modelo:

- **por pedido:** o dev, as sessões e o jeito de cada uma (pronto, mão, pausa, interrupção e
  falha), as travas e a saída de cada reflexão, as mãos e quem respondeu, as devoluções, o que o
  gerente fez (pausar, soltar, arquivar), o custo das chamadas do pedido, o tempo da primeira
  sessão ao fim, e onde ele terminou;
- **por dia:** as sessões, as interrupções, as travas, as mãos, as devoluções, as vezes que o
  humano assumiu um avatar e o custo; do diário do supervisor, as trocas de versão, as quedas e o
  sono do Mac (quantas vezes e quantos minutos).

E **as reuniões** de cada projeto (o M37, ADR-0108): quantas, com quantas falas, e o que mudaram. Na
abertura, as perguntas em que o proprietário não ficou com a opção recomendada; na de rota, as vezes
em que o gerente não seguiu a saída mais apoiada. Se uma reunião não muda nada, ela é só custo.

E **os projetos** (o M38, ADR-0109): o nível de autonomia, as intervenções nossas, o custo e o tempo
de cada um (`medida_projetos.py`).

O dia é o do mundo (o `simtime`); a linha do diário, a hora de São Paulo. `--de` e `--ate` limitam
os dias, os dois inclusive.
"""

import argparse
import json
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast
from zoneinfo import ZoneInfo

from campsverso_tools.limits_report import WEEKDAYS, when
from campsverso_tools.medida_projetos import (
    Intervention,
    Project,
    Projects,
    read_interventions,
    render_projects,
)
from campsverso_tools.metrics import read_archive

SAO_PAULO = ZoneInfo("America/Sao_Paulo")
OFFICE = "campsverso.office."
CREATED = OFFICE + "ticket.created.v1"
TAKEN = OFFICE + "ticket.taken.v1"
OPENED = OFFICE + "session.opened.v1"
CLOSED = OFFICE + "session.closed.v1"
STUCK = OFFICE + "ticket.stuck.v1"
CHOSEN = OFFICE + "reflection.chosen.v1"
PARKED = OFFICE + "ticket.parked.v1"
RELEASED = OFFICE + "ticket.released.v1"
PAUSE = OFFICE + "session.pause_requested.v1"
RAISED = OFFICE + "hand.raised.v1"
ANSWERED = OFFICE + "hand.answered.v1"
EXPIRED = OFFICE + "hand.expired.v1"
DELIVERED = OFFICE + "ticket.delivered.v1"
RETURNED = (OFFICE + "ticket.returned.v1", OFFICE + "ticket.returned.v2")
ACCEPTED = OFFICE + "ticket.accepted.v1"
ARCHIVED = OFFICE + "ticket.archived.v1"
MERGED = OFFICE + "ticket.pr_merged.v1"
MEETING_CALLED = OFFICE + "meeting.called.v1"
MEETING_SAID = OFFICE + "meeting.said.v1"
MEETING_CLOSED = OFFICE + "meeting.closed.v1"
QUESTION_RAISED = OFFICE + "question.raised.v1"
QUESTION_ANSWERED = OFFICE + "question.answered.v1"
SPLIT = OFFICE + "ticket.split.v1"
MEETINGS = ("abertura", "repasse", "rota")
POSSESSED = "campsverso.avatar.possessed.v1"
LLM = "campsverso.llm.call.completed.v1"
ENDINGS = ("pronto", "mao", "pausa", "interrupcao", "falha")
SHORT = {"pronto": "pr", "mao": "mão", "pausa": "pa", "interrupcao": "int", "falha": "f"}


@dataclass
class Ticket:
    number: int
    title: str = ""
    dev: str = ""
    endings: Counter[str] = field(default_factory=Counter[str])
    signals: list[str] = field(default_factory=list[str])
    choices: list[str] = field(default_factory=list[str])
    hands: int = 0
    answered_by: Counter[str] = field(default_factory=Counter[str])
    expired: int = 0
    returns: int = 0
    manager: Counter[str] = field(default_factory=Counter[str])
    cost: float = 0.0
    first: datetime | None = None
    last: datetime | None = None
    end: str = "aberto"

    @property
    def sessions(self) -> int:
        return sum(self.endings.values())


@dataclass
class Day:
    sessions: int = 0
    interruptions: int = 0
    stucks: int = 0
    hands: int = 0
    returns: int = 0
    possessions: int = 0
    cost: float = 0.0
    swaps: int = 0
    falls: int = 0
    sleeps: int = 0
    slept_minutes: int = 0

    def empty(self) -> bool:
        return not any(
            (self.sessions, self.stucks, self.hands, self.returns, self.possessions, self.cost)
        ) and not any((self.swaps, self.falls, self.sleeps))


@dataclass
class Meeting:
    kind: str
    project: str
    ticket_id: str | None = None
    speeches: int = 0
    choices: Counter[str] = field(default_factory=Counter[str])
    questions: int = 0
    changed: int = 0  # as respostas diferentes da recomendada
    closed: bool = False
    decided: str | None = None  # na de rota: o que o gerente fez depois

    @property
    def overruled(self) -> bool:
        """O gerente não seguiu nenhuma das saídas mais apoiadas."""
        if self.decided is None or not self.choices:
            return False
        most = max(self.choices.values())
        return self.choices[self.decided] < most


@dataclass
class Profile:
    """As sessões de um perfil das mãos (o M38, ADR-0110): as mãos, o modelo e o esforço."""

    sessions: int = 0
    done: int = 0
    cost: float = 0.0


@dataclass
class Measure:
    tickets: dict[str, Ticket] = field(default_factory=dict[str, Ticket])
    days: dict[str, Day] = field(default_factory=dict[str, Day])
    meetings: dict[str, Meeting] = field(default_factory=dict[str, Meeting])
    projects: dict[str, Project] = field(default_factory=dict[str, Project])
    # Por (perfil, mãos, modelo, esforço); a sessão sem perfil é a de antes do M38.
    profiles: dict[tuple[str, str, str, str], Profile] = field(
        default_factory=dict[tuple[str, str, str, str], Profile]
    )
    raised: set[str] = field(default_factory=set[str])  # os pedidos que subiram de perfil


def _at(envelope: Mapping[str, Any]) -> datetime | None:
    simtime = envelope.get("simtime")
    return datetime.fromisoformat(str(simtime)) if simtime else None


def collect(
    events: Iterable[Mapping[str, Any]],
    journal: Iterable[Mapping[str, Any]] = (),
    *,
    since: str | None = None,
    until: str | None = None,
    interventions: Sequence[tuple[str, Intervention]] = (),
) -> Measure:
    """Os pedidos, os dias e os projetos do período. Um pedido entra se algo dele aconteceu no
    período; um projeto também, e entra inteiro."""
    measure, projects = Measure(), Projects()
    asked: dict[str, tuple[str, int]] = {}  # a pergunta, a reunião dela e a opção recomendada

    def inside(date: str) -> bool:
        return not ((since and date < since) or (until and date > until))

    for envelope in events:
        projects.add(envelope)
        kind = str(envelope.get("type"))
        if not (kind.startswith(OFFICE) or kind in (POSSESSED, LLM)):
            continue
        date, _ = when(envelope)
        if not inside(date):
            continue
        data = cast(Mapping[str, Any], envelope.get("data") or {})
        day = measure.days.setdefault(date, Day())
        if kind == POSSESSED:
            day.possessions += 1
            continue
        if kind == LLM:
            cost = float(data.get("cost_usd") or 0) if data.get("charged") else 0.0
            day.cost += cost
            if (ticket_id := data.get("ticket_id")) is not None:
                _ticket(measure, str(ticket_id), None).cost += cost
            continue
        _meeting(measure, asked, kind, data)
        _profile(measure, kind, data)
        ticket_id = data.get("ticket_id")
        if not isinstance(ticket_id, str) or kind in (MEETING_CALLED, MEETING_CLOSED):
            continue
        number = data.get("ticket_number") if kind in (RAISED, ANSWERED, EXPIRED) else None
        ticket = _ticket(measure, ticket_id, data.get("number") if number is None else number)
        _ticket_event(ticket, day, kind, data, _at(envelope))
    for entry in journal:
        _journal(measure, entry, inside)
    projects.by_hand(interventions)
    measure.projects = projects.inside(since, until)
    return measure


def _meeting(
    measure: Measure, asked: dict[str, tuple[str, int]], kind: str, data: Mapping[str, Any]
) -> None:
    """Um fato de uma reunião, ou a decisão do gerente sobre o pedido da última de rota dele."""
    if kind == MEETING_CALLED:
        measure.meetings[str(data["meeting_id"])] = Meeting(
            str(data["kind"]), str(data["project_id"]), cast(str | None, data.get("ticket_id"))
        )
    elif kind in (MEETING_SAID, MEETING_CLOSED, QUESTION_RAISED):
        found = measure.meetings.get(str(data["meeting_id"]))
        if found is None:
            return  # chamada antes do período
        if kind == MEETING_SAID:
            found.speeches += 1
            if data.get("choice"):
                found.choices[str(data["choice"])] += 1
        elif kind == QUESTION_RAISED:
            found.questions += 1
            asked[str(data["question_id"])] = (str(data["meeting_id"]), int(data["recommended"]))
        else:
            found.closed = True
    elif kind == QUESTION_ANSWERED:
        if (about := asked.get(str(data["question_id"]))) is not None:
            same = data["how"] == "delegada" or data.get("option") == about[1]
            measure.meetings[about[0]].changed += not same
    elif (decided := _decided(kind, data)) is not None:
        waiting = [
            m
            for m in measure.meetings.values()
            if m.closed and m.ticket_id == data.get("ticket_id") and m.decided is None
        ]
        for found in waiting:
            found.decided = decided


def _decided(kind: str, data: Mapping[str, Any]) -> str | None:
    """A saída que o gerente deu a um pedido travado, com os nomes das saídas da reunião."""
    if kind == SPLIT:
        return "dividir"
    if kind in RETURNED and not data.get("via"):  # com `via`, voltou sozinho
        return "outro_dev" if data.get("assignee") else "devolver"
    if kind == RAISED:
        return "perguntar"
    return "aceitar" if kind == ACCEPTED else None


def _ticket(measure: Measure, ticket_id: str, number: Any) -> Ticket:
    found = measure.tickets.get(ticket_id)
    if found is None:
        found = measure.tickets[ticket_id] = Ticket(int(number) if isinstance(number, int) else 0)
    elif not found.number and isinstance(number, int):
        found.number = number
    return found


def _ticket_event(
    ticket: Ticket, day: Day, kind: str, data: Mapping[str, Any], at: datetime | None
) -> None:
    if kind == CREATED:
        ticket.title = str(data.get("title") or "")
    elif kind == TAKEN:
        ticket.dev = str(data.get("by") or data.get("dev") or ticket.dev)
        ticket.end = "fazendo"
    elif kind == OPENED:
        ticket.dev = str(data.get("dev") or ticket.dev)
        if ticket.first is None and at is not None:
            ticket.first = at
    elif kind == CLOSED:
        ending = str(data.get("ending"))
        ticket.endings[ending] += 1
        day.sessions += 1
        day.interruptions += ending == "interrupcao"
    elif kind == STUCK:
        ticket.signals.append(str(data.get("signal")))
        day.stucks += 1
    elif kind == CHOSEN:
        ticket.choices.append(str(data.get("choice")))
    elif kind == PARKED:
        ticket.end = f"travado ({data.get('why')})"
    elif kind == RELEASED:
        ticket.manager["soltou"] += 1
        ticket.end = "a fazer"
    elif kind == PAUSE:
        ticket.manager[f"pausou pelo {data.get('via')}"] += 1
    elif kind == RAISED:
        ticket.hands += 1
        day.hands += 1
    elif kind == ANSWERED:
        ticket.answered_by[str(data.get("by"))] += 1
    elif kind == EXPIRED:
        ticket.expired += 1
    elif kind in RETURNED:
        ticket.returns += 1
        day.returns += 1
        ticket.end = "devolvido"
    elif kind == DELIVERED:
        ticket.end = "entregue"
    elif kind == ACCEPTED:
        ticket.end = "aceito"
    elif kind == MERGED:
        ticket.end = "mesclado"
    elif kind == ARCHIVED:
        ticket.manager["arquivou"] += 1
        ticket.end = "arquivado"
    if at is not None and kind in (DELIVERED, ACCEPTED, ARCHIVED, PARKED, MERGED, CLOSED):
        ticket.last = at


def _journal(measure: Measure, entry: Mapping[str, Any], inside: Any) -> None:
    try:
        at = datetime.fromisoformat(str(entry.get("at"))).astimezone(SAO_PAULO)
    except ValueError:
        return
    date = at.date().isoformat()
    if not inside(date):
        return
    step = entry.get("step")
    day = measure.days.setdefault(date, Day())
    if step == "troca":
        day.swaps += 1
    elif step in ("caiu", "servico_caiu"):
        day.falls += 1
    elif step == "acordou":
        day.sleeps += 1
        day.slept_minutes += int(entry.get("minutes") or 0)


def read_journal(path: Path | None) -> list[dict[str, Any]]:
    if path is None or not path.is_file():
        return []
    entries: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            entries.append(json.loads(line))
        except ValueError:
            continue
    return entries


def _usd(value: float) -> str:
    return f"US$ {value:.2f}".replace(".", ",")


def _duration(ticket: Ticket) -> str:
    if ticket.first is None or ticket.last is None or ticket.last < ticket.first:
        return "—"
    minutes = round((ticket.last - ticket.first).total_seconds() / 60)
    return f"{minutes // 60} h {minutes % 60:02d}" if minutes >= 60 else f"{minutes} min"


def _counts(counter: Counter[str], order: Sequence[str] = ()) -> str:
    keys = [k for k in order if counter.get(k)] + sorted(set(counter) - set(order))
    return ", ".join(f"{SHORT.get(k, k)} {counter[k]}" for k in keys) or "—"


def render(world: str, folder: Path, measure: Measure) -> str:
    lines = [f"# A medida de {world}", "", f"Lido de `{folder}`, sem chamar modelo nenhum.", ""]
    lines += ["## Por pedido", ""]
    tickets = sorted(measure.tickets.values(), key=lambda t: t.number)
    worked = [t for t in tickets if t.sessions or t.hands or t.returns or t.manager or t.cost]
    if not worked:
        lines += ["Nenhum pedido com sessão, mão, devolução ou gasto no período.", ""]
    else:
        lines += [
            "| Pedido | Dev | Sessões | Travas → reflexões | Mãos | Devoluções | Gerente"
            " | Custo | Tempo | Fim |",
            "|---:|---|---|---|---|---:|---|---:|---|---|",
        ]
        for t in worked:
            sessions = f"{t.sessions} ({_counts(t.endings, ENDINGS)})" if t.sessions else "0"
            stuck = f"{', '.join(t.signals)} → {', '.join(t.choices) or '—'}" if t.signals else "—"
            hands = str(t.hands)
            if t.answered_by:
                hands += f" ({_counts(t.answered_by)})"
            if t.expired:
                hands += f", {t.expired} vencida{'s' if t.expired > 1 else ''}"
            lines.append(
                f"| {t.number} | {t.dev or '—'} | {sessions} | {stuck} | {hands} | {t.returns}"
                f" | {_counts(t.manager)} | {_usd(t.cost)} | {_duration(t)} | {t.end} |"
            )
        lines.append("")
    lines += render_projects(measure.projects)
    lines += _meetings(measure)
    lines += _profiles(measure)
    lines += ["## Por dia", ""]
    days = {d: v for d, v in sorted(measure.days.items()) if not v.empty()}
    if not days:
        lines += ["Nada no período.", ""]
        return "\n".join(lines)
    lines += [
        "| Dia | Sessões | Interrupções | Travas | Mãos | Devoluções | Posse | Custo | Trocas"
        " | Quedas | Sono |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for date, d in days.items():
        weekday = WEEKDAYS[datetime.fromisoformat(date).weekday()][:3].lower()
        sleep = f"{d.sleeps} ({d.slept_minutes} min)" if d.sleeps else "—"
        lines.append(
            f"| {weekday} {date[8:10]}/{date[5:7]} | {d.sessions} | {d.interruptions}"
            f" | {d.stucks} | {d.hands} | {d.returns} | {d.possessions} | {_usd(d.cost)}"
            f" | {d.swaps} | {d.falls} | {sleep} |"
        )
    total = sum(d.cost for d in days.values())
    lines += ["", f"O custo do período: {_usd(total)}.", ""]
    return "\n".join(lines)


def _profile(measure: Measure, kind: str, data: Mapping[str, Any]) -> None:
    """As sessões por perfil e os pedidos que voltaram sozinhos no perfil de planejar."""
    if kind in RETURNED and data.get("profile") == "planejar" and data.get("via"):
        measure.raised.add(str(data.get("ticket_id")))
    if kind != CLOSED:
        return
    key = tuple(str(data.get(k) or "—") for k in ("profile", "harness", "model", "effort"))
    found = measure.profiles.setdefault(cast(tuple[str, str, str, str], key), Profile())
    found.sessions += 1
    found.done += data.get("ending") == "pronto"
    found.cost += float(data.get("cost_usd") or 0)


def _profiles(measure: Measure) -> list[str]:
    """As sessões por perfil das mãos (o M38); nada antes de alguma sessão dizer o perfil."""
    if not any(key[0] != "—" for key in measure.profiles):
        return []
    lines = [
        "## Os perfis das mãos",
        "",
        "| Perfil | Mãos | Modelo | Esforço | Sessões | Prontas | Custo das mãos |",
        "|---|---|---|---|---:|---:|---:|",
    ]
    for (profile, harness, model, effort), p in sorted(measure.profiles.items()):
        lines.append(
            f"| {profile} | {harness} | {model} | {effort} | {p.sessions} | {p.done}"
            f" | {_usd(p.cost)} |"
        )
    raised = len(measure.raised)
    lines += [
        "",
        f"Pedidos que voltaram sozinhos no perfil de planejar: {raised}.",
        "",
    ]
    return lines


def _meetings(measure: Measure) -> list[str]:
    """As reuniões por projeto e por tipo; nada num mundo em que não houve nenhuma."""
    groups: dict[tuple[str, int], list[Meeting]] = {}
    for m in measure.meetings.values():
        groups.setdefault((m.project, MEETINGS.index(m.kind)), []).append(m)
    if not groups:
        return []
    lines = [
        "## As reuniões",
        "",
        "| Projeto | Reunião | Quantas | Falas | O que mudou |",
        "|---|---|---:|---:|---|",
    ]
    for (project, kind), held in sorted(groups.items()):
        changed = "—"
        if MEETINGS[kind] == "abertura":
            asked = sum(m.questions for m in held)
            changed = f"{sum(m.changed for m in held)} de {asked} respostas fora da recomendada"
        elif MEETINGS[kind] == "rota":
            decided = [m for m in held if m.decided is not None and m.choices]
            changed = (
                f"{sum(m.overruled for m in decided)} de {len(decided)} decisões fora do apoio"
            )
        lines.append(
            f"| {project.removeprefix('projeto-')} | {MEETINGS[kind]} | {len(held)}"
            f" | {sum(m.speeches for m in held)} | {changed} |"
        )
    return [*lines, ""]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_tools.medida")
    parser.add_argument("archive", type=Path, help="a pasta do arquivo do mundo")
    parser.add_argument("--diario", type=Path, help="o diário do supervisor (supervisor.jsonl)")
    parser.add_argument("--de", dest="since", help="o primeiro dia, AAAA-MM-DD")
    parser.add_argument("--ate", dest="until", help="o último dia, AAAA-MM-DD")
    parser.add_argument(
        "--intervencoes", type=Path, help="a lista das intervenções escrita à mão (YAML)"
    )
    args = parser.parse_args(argv)
    folder = cast(Path, args.archive)
    if not folder.is_dir():
        print(f"medida: não achei o arquivo do mundo em {folder}", file=sys.stderr)
        return 1
    for value in (args.since, args.until):
        if value is not None:
            try:
                datetime.strptime(str(value), "%Y-%m-%d")
            except ValueError:
                print(f"medida: o dia {value!r} não é AAAA-MM-DD", file=sys.stderr)
                return 2
    try:
        written = [] if args.intervencoes is None else read_interventions(args.intervencoes)
    except (OSError, ValueError) as error:
        print(f"medida: {error}", file=sys.stderr)
        return 2
    measure = collect(
        read_archive(folder),
        read_journal(args.diario),
        since=args.since,
        until=args.until,
        interventions=written,
    )
    sys.stdout.write(render(folder.name, folder, measure))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
