"""As memórias dos devs no acervo (o M36, ADR-0107): o que cada um aprendeu, montado dos fatos.

A memória de uma pessoa é dela, e o FOS não escreve nela nem lê o arquivo dela: ele refaz o que ela
sabe pelos `memory.*` que o arquivo do mundo guarda, inclusive os dos mundos de antes
(`memories_from`). Cada dev vira um item, com uma seção por lição viva, por resumo da revisão e por
anotação. Só o proprietário e o operador o recebem (`Reader.memories`).
"""

import hashlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any, cast

from campsverso_ports import Draft, Origin, Section

PREFIX = "campsverso.memory."
REVIEWS = 30  # os resumos mais novos de cada dev
NOTES = 100  # e as anotações


@dataclass(slots=True)
class _Lesson:
    world: str
    statement: str
    confidence: float
    day: str


@dataclass(slots=True)
class _Memory:
    lessons: dict[str, _Lesson] = field(default_factory=dict[str, _Lesson])
    past: list[_Lesson] = field(default_factory=list[_Lesson])  # de um mundo que não foi copiado
    reviews: list[Section] = field(default_factory=list[Section])
    notes: list[Section] = field(default_factory=list[Section])


def memory_drafts(facts: Iterable[Mapping[str, Any]], names: Mapping[str, str]) -> list[Draft]:
    """Um item por dev, dos fatos na ordem em que aconteceram."""
    minds: dict[str, _Memory] = {}
    for fact in facts:
        kind = str(fact.get("type") or "")
        if not kind.startswith(PREFIX):
            continue
        data = cast(Mapping[str, Any], fact["data"])
        when = str(fact.get("simtime") or fact.get("time") or "")
        _apply(
            minds.setdefault(str(data["avatar_id"]), _Memory()),
            kind.removeprefix(PREFIX),
            data,
            str(fact.get("worldid") or ""),
            when[:10],
        )
    return [_draft(who, names.get(who, who), memory) for who, memory in sorted(minds.items())]


def _apply(memory: _Memory, kind: str, data: Mapping[str, Any], world: str, day: str) -> None:
    if kind == "reflected.v1":
        text = str(data["summary"]).strip()
        if plan := str(data.get("plan") or "").strip():
            text += f"\n\nO plano: {plan}"
        memory.reviews.append(Section(f"a revisão de {day}", text))
    elif kind == "noted.v1":
        memory.notes.append(Section(f"anotação de {day}", str(data["text"]).strip()))
    elif kind.startswith("belief."):
        key = str(data["belief_id"])
        if kind == "belief.retracted.v1":
            memory.lessons.pop(key, None)
            return
        raw: Any = data.get("confidence", 0.5)
        sure = cast(Mapping[str, Any], raw)["after"] if isinstance(raw, Mapping) else raw
        old = memory.lessons.get(key)
        # Um mundo que começou sem a memória do anterior conta os ids do zero outra vez.
        if old is not None and kind == "belief.formed.v1" and old.world != world:
            memory.past.append(old)
        memory.lessons[key] = _Lesson(world, str(data["statement"]).strip(), float(sure), day)


def _lesson(lesson: _Lesson, ending: str = "") -> Section:
    sure = f"{lesson.confidence:.2f}".replace(".", ",")
    return Section(f"lição de {lesson.day}, confiança {sure}{ending}", lesson.statement)


def _draft(who: str, name: str, memory: _Memory) -> Draft:
    sections = (
        *(_lesson(lesson) for lesson in memory.lessons.values()),
        *(_lesson(lesson, f", do mundo {lesson.world}") for lesson in memory.past),
        *reversed(memory.reviews[-REVIEWS:]),
        *reversed(memory.notes[-NOTES:]),
    )
    digest = hashlib.sha256()
    for section in sections:
        digest.update(f"{section.place}\0{section.text}\0".encode())
    days = [lesson.day for lesson in memory.lessons.values()]
    return Draft(
        title=f"O que {name} aprendeu",
        kind="memory",
        origin=Origin("memorias", max(days, default=""), f"memoria/{who}"),
        sections=sections,
        summary=f"A memória de {name}, montada dos fatos do mundo: {len(memory.lessons)} lições.",
        sha256=digest.hexdigest(),
        size=sum(len(section.text) for section in sections),
    )
