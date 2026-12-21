"""As atas das reuniões no acervo (o M37, ADR-0108): o que a equipe disse e o que o dono respondeu.
Desde o M38 (ADR-0110), também os desenhos que cada dev escreve antes do plano.

A ata é montada dos fatos do arquivo, sem modelo, e entra como uma proposta na Revisão: quem decide
se ela fica é uma pessoa. Só a abertura e a de rota viram ata; o repasse é do dia. A da abertura
espera a última resposta do proprietário, porque sem ela a ata só teria as perguntas.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, cast

from campsverso_knowledge.sensitive import sensitive
from campsverso_ports import Draft, Origin, Section

# O começo comum dos fatos, o que o `ArchivedFacts` procura: as reuniões e as perguntas delas.
MEETINGS, QUESTIONS = "campsverso.office.meeting.", "campsverso.office.question."
DESIGNS = "campsverso.office.project.designed."  # o desenho de um dev (o M38)
MINUTES = "reunioes"  # quem traz as atas
KINDS = {"abertura": "Reunião de abertura", "rota": "Reunião de rota"}
CHOICES = {
    "devolver": "devolver ao mesmo dev",
    "outro_dev": "dar a outro dev",
    "dividir": "dividir o pedido",
    "perguntar": "perguntar ao proprietário",
}


@dataclass(slots=True)
class _Meeting:
    kind: str
    project: str
    agenda: str
    ticket: str | None
    said: list[Mapping[str, Any]] = field(default_factory=list[Mapping[str, Any]])
    asked: list[Mapping[str, Any]] = field(default_factory=list[Mapping[str, Any]])
    closed: str | None = None


def minutes_drafts(facts: Iterable[Mapping[str, Any]], names: Mapping[str, str]) -> list[Draft]:
    """Uma ata por reunião acabada em que alguém falou, na ordem em que foram chamadas. Os fatos
    podem vir em qualquer ordem entre as reuniões e as perguntas, e na ordem dentro de cada uma."""
    meetings: dict[tuple[str, str], _Meeting] = {}
    answers: dict[tuple[str, str], Mapping[str, Any]] = {}
    raised: list[tuple[str, Mapping[str, Any]]] = []
    designs: list[Draft] = []
    for fact in facts:
        kind, world = str(fact.get("type") or ""), str(fact.get("worldid") or "")
        data = cast(Mapping[str, Any], fact.get("data") or {})
        if kind == f"{DESIGNS}v1":
            day = str(fact.get("simtime") or fact.get("time") or "")[:10]
            designs.append(_design(world, day, data, names))
        elif kind == f"{QUESTIONS}raised.v1":
            raised.append((world, data))
        elif kind == f"{QUESTIONS}answered.v1":
            answers[world, str(data["question_id"])] = data
        elif kind == f"{MEETINGS}called.v1":
            meetings[world, str(data["meeting_id"])] = _Meeting(
                str(data["kind"]),
                str(data["project_id"]),
                str(data["agenda"]),
                cast(str | None, data.get("ticket_id")),
            )
        elif kind.startswith(MEETINGS):
            found = meetings.get((world, str(data["meeting_id"])))
            if found is not None and kind == f"{MEETINGS}said.v1":
                found.said.append(data)
            elif found is not None and kind == f"{MEETINGS}closed.v1":
                found.closed = str(fact.get("simtime") or fact.get("time") or "")[:10]
    for world, question in raised:
        found = meetings.get((world, str(question["meeting_id"])))
        if found is not None:
            found.asked.append(question)
    return [
        _draft(world, meeting_id, meeting, answers, names)
        for (world, meeting_id), meeting in meetings.items()
        if meeting.kind in KINDS
        and meeting.closed
        and meeting.said
        and all((world, str(q["question_id"])) in answers for q in meeting.asked)
    ] + designs


def _design(world: str, day: str, data: Mapping[str, Any], names: Mapping[str, str]) -> Draft:
    """O desenho de um dev, como ele o escreveu, para quem decide se ele fica no acervo."""
    who = names.get(str(data["by"]), str(data["by"]).capitalize())
    project = str(data["project_id"]).removeprefix("projeto-")
    sections = (Section("o desenho", str(data["text"])),)
    when = "/".join(reversed(day.split("-")))
    return Draft(
        title=f"O desenho de {who} no projeto {project}, {when}",
        kind="document",
        origin=Origin(MINUTES, day, f"desenho/{world}/{data['ticket_id']}"),
        sections=sections,
        summary=f"O que {who} faria antes do plano: a parte, os arquivos, os riscos e o que sai.",
        project=project,
        held=sensitive(sections),
        size=len(str(data["text"])),
    )


def _draft(
    world: str,
    meeting_id: str,
    meeting: _Meeting,
    answers: Mapping[tuple[str, str], Mapping[str, Any]],
    names: Mapping[str, str],
) -> Draft:
    def name(who: object) -> str:
        return names.get(str(who), str(who).capitalize())

    said = "\n\n".join(
        f"{name(s['avatar_id'])}: {s['text']}"
        + (f" (apoia {CHOICES.get(str(s['choice']), s['choice'])})" if s.get("choice") else "")
        for s in meeting.said
    )
    sections = [Section("a pauta", meeting.agenda), Section("o que cada um disse", said)]
    if meeting.asked:
        replies = [
            f"{q['question']}\n{_answer(q, answers[world, str(q['question_id'])])}"
            for q in meeting.asked
        ]
        sections.append(Section("as perguntas e as respostas", "\n\n".join(replies)))
    project = meeting.project.removeprefix("projeto-")
    about = f"do projeto {project}"
    if meeting.ticket is not None:
        about = f"do {meeting.ticket.replace('-', ' ')}, {about}"
    day = "/".join(reversed(str(meeting.closed).split("-")))
    people = ", ".join(dict.fromkeys(name(s["avatar_id"]) for s in meeting.said))
    summary = f"A ata, montada dos fatos. Falaram: {people}."
    if meeting.asked:
        summary += f" Perguntas respondidas pelo proprietário: {len(meeting.asked)}."
    return Draft(
        title=f"{KINDS[meeting.kind]} {about}, {day}",
        kind="record",
        origin=Origin(MINUTES, str(meeting.closed), f"reuniao/{world}/{meeting_id}"),
        sections=tuple(sections),
        summary=summary,
        project=project,
        held=sensitive(sections),
        size=sum(len(section.text) for section in sections),
    )


def _answer(question: Mapping[str, Any], answer: Mapping[str, Any]) -> str:
    """O que o proprietário disse, e se a escolha foi dele ou dos devs."""
    if answer["how"] == "pulada":
        return "Pulada: ficou em aberto."
    said = answer.get("answer")
    if not said:
        options = cast(Sequence[str], question["options"])
        said = options[int(answer.get("option") or question["recommended"]) - 1]
    return f"Os devs decidiram: {said}" if answer["how"] == "delegada" else f"O dono: {said}"
