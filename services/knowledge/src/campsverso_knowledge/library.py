"""Os pedidos ao acervo (o M36, ADR-0107): quem pode o quê, e o que cada um recebe de volta.

`Library` é a mesa de atendimento: recebe um pedido já validado (`live.knowledge.ask.v1`), confere o
direito e devolve a resposta (`live.knowledge.reply.v1`). Não conhece o NATS nem o modelo. O filtro
do que a pessoa vê fica na porta (`Reader`), antes de qualquer resposta (o princípio 5).

Os direitos vêm do papel da pessoa, pelo gateway. Os de um dev são fixos (`DEV_RIGHTS`): ele
pergunta, lê e propõe, e nunca vê o reservado nem as memórias dos outros.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any, cast
from zoneinfo import ZoneInfo

from campsverso_ports import (
    Draft,
    Excerpt,
    Item,
    ItemKind,
    ItemStatus,
    KnowledgeError,
    KnowledgePort,
    LogEntry,
    Origin,
    Reader,
    Section,
    WallClock,
)

DEV_RIGHTS = frozenset({"ask", "read", "propose"})
DISCARD_DAYS = 7
DEV_WAITING = 3  # quantas propostas de um dev esperam a revisão ao mesmo tempo
RULES_MAX = 20  # as regras da casa vão em toda chamada dos devs (a decisão do §6 do plano)
RULES_CHARS = 2_000
RULE_CHARS = 400  # uma regra só
TEXT_MAX = 200_000  # o texto de um item numa resposta: o NATS não leva mais de 1 MB
WAITING: tuple[ItemStatus, ...] = ("proposed", "held")
COUNTED: tuple[ItemStatus, ...] = (*WAITING, "approved", "rejected", "archived", "discarding")

# O direito que cada pedido pede. O que depende do item (a regra, o reservado) é conferido depois.
NEEDS: Mapping[str, str] = {
    "state": "read",
    "items": "read",
    "item": "read",
    "search": "read",
    "original": "read",
    "propose": "propose",
    "upload": "propose",
    "amend": "approve",
    "approve": "approve",
    "release": "approve",
    "reject": "approve",
    "archive": "approve",
    "restore": "approve",
    "discard": "discard",
    "log": "log",
    "question": "ask",
    "answer": "ask",
    "questions": "ask",
    "rules": "read",
}


class RefusedError(Exception):
    """O papel da pessoa não pode isso."""


def reader_of(who: str, rights: frozenset[str]) -> Reader:
    return Reader(
        who,
        reserved="read_reserved" in rights,
        memories="memories" in rights,
        pending="pending" in rights,
    )


def stamp(at: datetime) -> str:
    return at.isoformat(timespec="seconds")


class Library:
    def __init__(
        self,
        port: KnowledgePort,
        clock: WallClock,
        timezone: ZoneInfo,
        *,
        organization: str,
        cap_usd: float,
        model: str = "",
        changed: Callable[[], None] = lambda: None,
    ) -> None:
        self.port = port
        self._clock, self._zone = clock, timezone
        self.organization, self.cap_usd, self.model = organization, cap_usd, model
        self._changed = changed  # o selo da máquina muda

    # ------------------------------------------------------------- o tempo

    def now(self) -> str:
        return stamp(self._clock.now())

    def today(self) -> str:
        return self._clock.now().astimezone(self._zone).date().isoformat()

    def month(self) -> str:
        return self.today()[:7]

    # ------------------------------------------------------------- os pedidos

    def serve(self, ask: Mapping[str, Any], rights: frozenset[str]) -> dict[str, Any]:
        """A resposta a um pedido que não é uma pergunta (essas são do `Desk`)."""
        op, who = str(ask["op"]), str(ask["who"])
        try:
            check(op, rights)
            handler = cast(
                Callable[[Mapping[str, Any], str, frozenset[str]], dict[str, Any]],
                getattr(self, f"_{op}"),
            )
            return {"ok": True, **handler(ask, who, rights)}
        except RefusedError as error:
            return {"ok": False, "refused": True, "error": str(error)}
        except KnowledgeError as error:
            return {"ok": False, "error": str(error)}

    def waiting(self) -> int:
        return len(self.port.items(_ALL, statuses=WAITING, limit=10_000))

    def purge(self) -> list[str]:
        """Apaga o que passou dos 7 dias do descarte; devolve o hash dos originais que sobraram sem
        dono, para quem chama apagá-los do disco."""
        gone = {i.sha256 for i in self.port.purge(self.now()) if i.sha256 is not None}
        if not gone:
            return []
        self._changed()
        kept = {i.sha256 for i in self.port.items(_ALL, statuses=COUNTED, limit=100_000)}
        return sorted(gone - kept)

    def _state(self, _: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        reader = reader_of(who, rights)
        counts = {s: len(self.port.items(reader, statuses=(s,), limit=100_000)) for s in COUNTED}
        rules = self.port.rules(self.today())
        return {
            "state": {
                "organization": self.organization,
                "counts": {name: n for name, n in counts.items() if n},
                "month": self.month(),
                "spent_usd": round(self.port.spend(self.month(), 0.0), 4),
                "asked": self.port.asked(self.month()),
                "cap_usd": self.cap_usd,
                "rules": len(rules),
                "rules_chars": sum(len(r.summary) for r in rules),
                **({"model": self.model} if self.model else {}),
            }
        }

    def _items(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        found = self.port.items(
            reader_of(who, rights),
            statuses=cast(Sequence[ItemStatus], ask.get("statuses") or ("approved",)),
            kind=cast(ItemKind | None, ask.get("kind")),
            project=ask.get("project") or None,
            text=str(ask.get("text") or ""),
            limit=int(ask.get("limit") or 200),
        )
        return {"items": [item_view(item) for item in found]}

    def _item(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        reader = reader_of(who, rights)
        item = self._find(ask, reader)
        sections, cut = clip(self.port.sections(item.item_id, reader), TEXT_MAX)
        return {
            "item": item_view(item),
            "sections": [{"place": s.place[:1000], "text": s.text} for s in sections],
            **({"truncated": True} if cut else {}),
        }

    def _search(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        found = self.port.search(
            str(ask.get("text") or ""),
            reader_of(who, rights),
            today=self.today(),
            limit=min(int(ask.get("limit") or 8), 50),
        )
        return {"excerpts": [excerpt_view(e) for e in found.excerpts], "hidden": found.hidden}

    def _rules(self, _: Mapping[str, Any], __: str, ___: frozenset[str]) -> dict[str, Any]:
        """As regras que valem hoje, para as instruções das mentes."""
        return {"items": [item_view(rule) for rule in self.port.rules(self.today())]}

    def room_for_dev(self, dev: str, title: str) -> None:
        """Um dev não enche a Revisão, nem repete o que já propôs, aceito ou não."""
        mine = [
            i for i in self.port.items(_ALL, statuses=COUNTED, limit=100_000) if i.origin.by == dev
        ]
        if any(same(i.title) == same(title) for i in mine):
            raise KnowledgeError("você já propôs isto")
        if sum(i.status in WAITING for i in mine) >= DEV_WAITING:
            raise KnowledgeError(f"{DEV_WAITING} propostas suas já esperam a revisão")

    def _original(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        item = self._find(ask, reader_of(who, rights))
        if item.sha256 is None or item.origin.commit is not None or item.filename is None:
            raise KnowledgeError("este item não tem um arquivo guardado")
        if item.restricted and "read_reserved" not in rights:
            raise RefusedError("este documento nunca sai")
        return {"original": item.sha256, "item": item_view(item)}

    # ------------------------------------------------------------- a revisão

    def _propose(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        text = str(ask.get("text") or "").strip()
        title = str(ask.get("title") or "").strip()
        if not title or not text:
            raise KnowledgeError("a ficha pede um título e um texto")
        kind = cast(ItemKind, ask.get("kind") or "record")
        draft = Draft(
            title=title,
            kind=kind,
            origin=Origin(who, self.now(), "ensinado"),
            sections=(Section("", text),),
            # O texto de uma regra é o resumo dela: é ele que vai às instruções.
            summary=text if kind == "rule" else str(ask.get("summary") or "").strip(),
            project=ask.get("project") or None,
            valid_until=ask.get("valid_until") or None,
            replaces=ask.get("replaces"),
        )
        return {"item": item_view(self.propose(draft, ask, rights))}

    def propose(self, draft: Draft, ask: Mapping[str, Any], rights: frozenset[str]) -> Item:
        """Põe uma ficha na Revisão: ela nunca entra direto no acervo."""
        if (ask.get("reserved") or ask.get("restricted")) and "reserve" not in rights:
            raise RefusedError("só o proprietário reserva um documento")
        if draft.kind == "rule" and len(draft.summary) > RULE_CHARS:
            raise KnowledgeError(f"uma regra da casa tem até {RULE_CHARS} caracteres")
        if draft.kind == "rule" and (ask.get("reserved") or ask.get("restricted")):
            raise KnowledgeError("uma regra da casa vai a todos: ela não pode ser reservada")
        if draft.replaces is not None:
            old = self.port.item(draft.replaces, reader_of(draft.origin.by, rights))
            if old is None or old.status != "approved":
                raise KnowledgeError("o item que este substitui não está no acervo")
        draft = replace(
            draft, reserved=bool(ask.get("reserved")), restricted=bool(ask.get("restricted"))
        )
        item = self.port.propose(draft)
        self._changed()
        return item

    def _approve(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        item = self._mine(ask, who, rights)
        if item.kind == "rule":
            self._room_for(item)
        return self._after(self.port.approve(item.item_id, who, self.now()))

    def _room_for(self, rule: Item) -> None:
        """O teto das regras: elas vão em toda chamada dos devs."""
        others = [
            r
            for r in self.port.rules(self.today())
            if r.item_id not in (rule.item_id, rule.replaces)
        ]
        if len(others) + 1 > RULES_MAX:
            raise KnowledgeError(f"a casa já tem {RULES_MAX} regras: arquive uma antes")
        if sum(len(r.summary) for r in others) + len(rule.summary) > RULES_CHARS:
            raise KnowledgeError(
                f"as regras da casa passariam de {RULES_CHARS} caracteres: encurte ou arquive uma"
            )

    def _release(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        item = self._mine(ask, who, rights)
        return self._after(self.port.release(item.item_id, who, self.now()))

    def _reject(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        item = self._mine(ask, who, rights)
        reason = str(ask.get("text") or "")
        return self._after(self.port.reject(item.item_id, who, self.now(), reason))

    def _archive(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        item = self._mine(ask, who, rights)
        self._not_repository(item)
        return self._after(self.port.archive(item.item_id, who, self.now()))

    def _restore(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        item = self._mine(ask, who, rights)
        if item.replaced_by is not None:
            newer = self.port.item(item.replaced_by, reader_of(who, rights))
            if newer is not None and newer.status == "approved":
                raise KnowledgeError(f"o item {item.replaced_by} está no lugar deste")
        if item.kind == "rule" and item.origin.approved_at is not None:
            self._room_for(item)
        return self._after(self.port.restore(item.item_id, who, self.now()))

    def _discard(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        """Descartar apaga de vez: a pessoa digita o nome, e o item espera 7 dias."""
        item = self._mine(ask, who, rights)
        self._not_repository(item)
        if same(str(ask.get("title") or "")) != same(item.title):
            raise KnowledgeError("o nome digitado não é o do item")
        when = stamp(self._clock.now() + timedelta(days=DISCARD_DAYS))
        return self._after(self.port.discard(item.item_id, who, self.now(), when))

    def _amend(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> dict[str, Any]:
        item = self._mine(ask, who, rights)
        if ("reserved" in ask or "restricted" in ask) and "reserve" not in rights:
            raise RefusedError("só o proprietário reserva um documento")
        self._not_repository(item)
        title, summary = ask.get("title"), ask.get("summary")
        if title is not None and not str(title).strip():
            raise KnowledgeError("a ficha pede um título")
        if item.kind == "rule" and summary is not None:
            # Uma regra aprovada que mudasse de texto pularia a aprovação: ela é outra regra.
            raise KnowledgeError("o texto de uma regra não muda: proponha outra no lugar dela")
        if item.kind == "rule" and (ask.get("reserved") or ask.get("restricted")):
            raise KnowledgeError("uma regra da casa vai a todos: ela não pode ser reservada")
        return self._after(
            self.port.amend(
                item.item_id,
                who,
                self.now(),
                title=title,
                summary=summary,
                project=ask.get("project"),
                valid_until=ask.get("valid_until"),
                reserved=ask.get("reserved"),
                restricted=ask.get("restricted"),
            )
        )

    def _log(self, ask: Mapping[str, Any], _: str, rights: frozenset[str]) -> dict[str, Any]:
        entries = self.port.log(limit=int(ask.get("limit") or 100), before=ask.get("before"))
        return {"log": [log_view(entry) for entry in entries]}

    # ------------------------------------------------------------- por dentro

    def _find(self, ask: Mapping[str, Any], reader: Reader) -> Item:
        item = self.port.item(str(ask.get("item_id") or ""), reader)
        if item is None:  # o que a pessoa não pode ver não existe para ela
            raise KnowledgeError("não achei este item")
        return item

    def _mine(self, ask: Mapping[str, Any], who: str, rights: frozenset[str]) -> Item:
        """O item de uma mudança: uma regra da casa é só de quem aprova regras."""
        item = self._find(ask, reader_of(who, rights))
        if item.kind == "rule" and "approve_rule" not in rights:
            raise RefusedError("só o proprietário decide uma regra da casa")
        if item.kind == "memory":
            raise KnowledgeError("a memória é do dev: ela muda com o que ele aprende")
        return item

    @staticmethod
    def _not_repository(item: Item) -> None:
        if item.origin.commit is not None or item.origin.by == "repositorio":
            raise KnowledgeError("este documento é do repositório: ele muda lá")

    def _after(self, item: Item) -> dict[str, Any]:
        self._changed()
        return {"item": item_view(item)}


_ALL = Reader("fos", reserved=True, memories=True, pending=True)


def check(op: str, rights: frozenset[str]) -> None:
    need = NEEDS[op]
    if need not in rights:
        raise RefusedError("o seu papel não pode fazer isso")


def same(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def clip(sections: Sequence[Section], room: int) -> tuple[list[Section], bool]:
    """As seções até `room` caracteres, e se algo ficou de fora."""
    kept: list[Section] = []
    for section in sections:
        if len(section.text) > room:
            if room > 0:
                kept.append(replace(section, text=section.text[:room]))
            return kept, True
        room -= len(section.text)
        kept.append(section)
    return kept, False


def _given(**values: Any) -> dict[str, Any]:
    return {k: v for k, v in values.items() if v is not None and v != "" and v is not False}


def item_view(item: Item) -> dict[str, Any]:
    origin = item.origin
    return {
        "item_id": item.item_id,
        "title": item.title[:200],
        "kind": item.kind,
        "status": item.status,
        "origin": {
            "by": origin.by,
            "at": origin.at,
            **_given(
                source=origin.source[:1000],
                commit=origin.commit,
                approved_by=origin.approved_by,
                approved_at=origin.approved_at,
            ),
        },
        "size": item.size,
        **_given(
            summary=item.summary[:1200],
            project=item.project,
            valid_until=item.valid_until,
            replaces=item.replaces,
            replaced_by=item.replaced_by,
            reserved=item.reserved,
            restricted=item.restricted,
            held=[h[:300] for h in item.held[:20]] or None,
            filename=item.filename,
            original=item.sha256 is not None
            and item.filename is not None
            and origin.commit is None
            and origin.by != "repositorio",
            discard_at=item.discard_at,
        ),
    }


def excerpt_view(excerpt: Excerpt) -> dict[str, Any]:
    return {
        "excerpt_id": excerpt.excerpt_id,
        "item_id": excerpt.item_id,
        "title": excerpt.title[:200],
        "kind": excerpt.kind,
        "place": excerpt.place[:1000],
        "text": excerpt.text[:4000],
        **_given(approved_at=excerpt.approved_at, restricted=excerpt.restricted),
    }


def log_view(entry: LogEntry) -> dict[str, Any]:
    return {
        "entry_id": entry.entry_id,
        "at": entry.at,
        "who": entry.who,
        "action": entry.action,
        **_given(item_id=entry.item_id, detail=entry.detail[:500]),
    }
