"""O acervo da organização em SQLite (o M36, ADR-0107): as fichas, os trechos, a busca e o registro.

A busca é por palavras, pelo FTS5 do próprio SQLite, sem os acentos e sem vetores (a decisão 7). Só
o que está aprovado entra no índice da busca: o proposto, o retido e o arquivado têm ficha e texto,
e nenhuma pergunta os acha.

O formato tem um número (`FORMAT`). Antes de abrir um arquivo de um formato anterior, o adaptador
guarda uma cópia ao lado; um arquivo de um formato mais novo ele recusa, porque a versão que voltou
atrás não saberia lê-lo.
"""

import json
import re
import sqlite3
from collections.abc import Generator, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import asdict, replace
from pathlib import Path
from typing import Any, cast

from campsverso_ports import (
    Answer,
    AnswerPart,
    Draft,
    Excerpt,
    Found,
    Item,
    ItemKind,
    ItemStatus,
    KnowledgeError,
    LogEntry,
    Origin,
    Reader,
    Section,
)

FORMAT = 1
EXCERPT_CHARS = 1_200  # o tamanho de um trecho: cabe num bloco de fonte, e dez cabem numa pergunta
WORDS_MAX = 24  # quantas palavras de uma busca contam
REPOSITORY = "repositorio"  # quem traz os documentos da versão no ar
MEMORIES = "memorias"  # quem traz as memórias dos devs, montadas dos fatos

# As palavras que casam com tudo e não dizem nada.
_COMMON = frozenset(
    """
    a ao aos as com como da das de do dos e em entre essa esse esta este eu foi for ha isso ja la
    mais mas me meu minha na nas no nos nem o os ou para pela pelas pelo pelos por qual quais quando
    que quem se sem ser sao seu sua so sobre tem ter um uma uns voce
    """.split()  # noqa: SIM905 (uma lista de uma palavra por linha não se lê)
)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
  seq INTEGER PRIMARY KEY, item_id TEXT NOT NULL UNIQUE, title TEXT NOT NULL, kind TEXT NOT NULL,
  status TEXT NOT NULL, summary TEXT NOT NULL, project TEXT, valid_until TEXT, replaces TEXT,
  replaced_by TEXT, reserved INTEGER NOT NULL, restricted INTEGER NOT NULL, held TEXT NOT NULL,
  sha256 TEXT, filename TEXT, size INTEGER NOT NULL, discard_at TEXT, proposed_by TEXT NOT NULL,
  proposed_at TEXT NOT NULL, source TEXT NOT NULL, commit_sha TEXT, approved_by TEXT,
  approved_at TEXT
);
CREATE INDEX IF NOT EXISTS items_status ON items (status, seq);
CREATE INDEX IF NOT EXISTS items_source ON items (proposed_by, source);
CREATE TABLE IF NOT EXISTS excerpts (
  excerpt_id INTEGER PRIMARY KEY, item_id TEXT NOT NULL, section INTEGER NOT NULL,
  place TEXT NOT NULL, text TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS excerpts_item ON excerpts (item_id, excerpt_id);
CREATE VIRTUAL TABLE IF NOT EXISTS found USING fts5 (
  title, place, text, tokenize = 'unicode61 remove_diacritics 2'
);
CREATE TABLE IF NOT EXISTS log (
  entry_id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT NOT NULL, action TEXT NOT NULL,
  item_id TEXT, detail TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS answers (
  seq INTEGER PRIMARY KEY, question_id TEXT NOT NULL UNIQUE, who TEXT NOT NULL, at TEXT NOT NULL,
  state TEXT NOT NULL, body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS answers_who ON answers (who, seq);
CREATE TABLE IF NOT EXISTS spending (month TEXT PRIMARY KEY, usd REAL NOT NULL);
CREATE TABLE IF NOT EXISTS minutes (source TEXT PRIMARY KEY, at TEXT NOT NULL);
"""


def split_excerpts(text: str, size: int = EXCERPT_CHARS) -> list[str]:
    """O texto em trechos de até `size` caracteres, cortado entre parágrafos, senão entre linhas,
    senão entre palavras."""
    pieces: list[str] = []
    current = ""
    for paragraph in re.split(r"\n\s*\n", text.strip()):
        for part in _fit(paragraph.strip(), size):
            if current and len(current) + len(part) + 2 > size:
                pieces.append(current)
                current = ""
            current = f"{current}\n\n{part}" if current else part
    if current:
        pieces.append(current)
    return pieces


def _fit(paragraph: str, size: int) -> Iterator[str]:
    while len(paragraph) > size:
        cut = max(paragraph.rfind("\n", 0, size), paragraph.rfind(" ", 0, size))
        cut = cut if cut > size // 2 else size
        yield paragraph[:cut].rstrip()
        paragraph = paragraph[cut:].lstrip()
    if paragraph:
        yield paragraph


def match_words(text: str) -> str:
    """As palavras da busca como uma consulta do FTS5: entre aspas, que tiram o sentido dos sinais
    dele, e com o começo da palavra nas mais longas, para o plural casar."""
    seen: list[str] = []
    for word in re.findall(r"\w+", text.lower()):
        if len(word) > 1 and word not in _COMMON and word not in seen:
            seen.append(word)
    return " OR ".join(f'"{w}"*' if len(w) > 4 else f'"{w}"' for w in seen[:WORDS_MAX])


class SqliteKnowledge:
    def __init__(self, path: Path | str) -> None:
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(str(path))
        self._db.row_factory = sqlite3.Row
        have = int(self._db.execute("PRAGMA user_version").fetchone()[0])
        if have > FORMAT:
            self._db.close()
            raise KnowledgeError(f"o acervo está no formato {have}, e esta versão lê até {FORMAT}")
        if 0 < have < FORMAT and isinstance(path, Path):
            copy = sqlite3.connect(str(path.with_name(f"{path.stem}.formato-{have}{path.suffix}")))
            with copy:
                self._db.backup(copy)
            copy.close()
        self._db.executescript(_SCHEMA)
        self._db.execute(f"PRAGMA user_version = {FORMAT}")
        self._db.commit()

    def close(self) -> None:
        self._db.close()

    @contextmanager
    def _change(self) -> Generator[None]:
        with self._db:  # confirma no fim, ou desfaz tudo se algo falhar
            yield

    # ------------------------------------------------------------- a vida de um item

    def propose(self, draft: Draft) -> Item:
        with self._change():
            item = self._insert(draft, "held" if draft.held else "proposed")
            self._note(draft.origin.by, draft.origin.at, "proposed", item.item_id, item.title)
        return item

    def approve(self, item_id: str, who: str, at: str) -> Item:
        item = self._expect(item_id, "proposed")
        with self._change():
            self._set(item_id, status="approved", approved_by=who, approved_at=at)
            self._index(item_id)
            old = None if item.replaces is None else self._get(item.replaces)
            if old is not None and old.status == "approved":
                self._set(old.item_id, status="archived", replaced_by=item_id)
                self._unindex(old.item_id)
                self._note(who, at, "replaced", old.item_id, f"por {item_id}")
            self._note(who, at, "approved", item_id, item.title)
        return self._must(item_id)

    def release(self, item_id: str, who: str, at: str) -> Item:
        item = self._expect(item_id, "held")
        with self._change():
            self._set(item_id, status="proposed")
            self._note(who, at, "released", item_id, "; ".join(item.held))
        return self._must(item_id)

    def reject(self, item_id: str, who: str, at: str, reason: str = "") -> Item:
        self._expect(item_id, "proposed", "held")
        with self._change():
            self._set(item_id, status="rejected")
            self._note(who, at, "rejected", item_id, reason)
        return self._must(item_id)

    def archive(self, item_id: str, who: str, at: str) -> Item:
        item = self._expect(item_id, "approved", "rejected")
        with self._change():
            self._set(item_id, status="archived")
            self._unindex(item_id)
            self._note(who, at, "archived", item_id, item.title)
        return self._must(item_id)

    def restore(self, item_id: str, who: str, at: str) -> Item:
        item = self._expect(item_id, "archived", "rejected", "discarding")
        # O que nunca foi aprovado volta à revisão, e não direto ao acervo.
        status = "proposed" if item.origin.approved_at is None else "approved"
        if status == "proposed" and item.held:
            status = "held"
        with self._change():
            self._set(item_id, status=status, discard_at=None, replaced_by=None)
            if status == "approved":
                self._index(item_id)
            self._note(who, at, "restored", item_id, item.title)
        return self._must(item_id)

    def discard(self, item_id: str, who: str, at: str, when: str) -> Item:
        item = self._expect(item_id, "proposed", "held", "approved", "rejected", "archived")
        with self._change():
            self._set(item_id, status="discarding", discard_at=when)
            self._unindex(item_id)
            self._note(who, at, "discard_asked", item_id, item.title)
        return self._must(item_id)

    def purge(self, at: str) -> list[Item]:
        rows = self._db.execute(
            "SELECT * FROM items WHERE status = 'discarding' AND discard_at <= ? ORDER BY seq",
            (at,),
        ).fetchall()
        gone = [_item(row) for row in rows]
        with self._change():
            for item in gone:
                self._drop_text(item.item_id)
                self._db.execute("DELETE FROM items WHERE item_id = ?", (item.item_id,))
                # O registro guarda que houve um descarte, e não o que o item dizia.
                self._db.execute("UPDATE log SET detail = '' WHERE item_id = ?", (item.item_id,))
                # As respostas que o citam trazem o texto dele.
                self._db.execute(
                    "DELETE FROM answers WHERE instr(body, ?) > 0", (f'"{item.item_id}"',)
                )
                self._note("fos", at, "discarded", item.item_id, "")
        return gone

    def amend(
        self,
        item_id: str,
        who: str,
        at: str,
        *,
        title: str | None = None,
        summary: str | None = None,
        project: str | None = None,
        valid_until: str | None = None,
        reserved: bool | None = None,
        restricted: bool | None = None,
    ) -> Item:
        self._must(item_id)
        given: dict[str, Any] = {
            "title": title,
            "summary": summary,
            "project": project,
            "valid_until": valid_until,
            "reserved": None if reserved is None else int(reserved),
            "restricted": None if restricted is None else int(restricted),
        }
        # Um texto vazio tira o projeto ou a validade; `None` deixa como está.
        changes = {
            k: (None if v == "" and k in ("project", "valid_until") else v)
            for k, v in given.items()
            if v is not None
        }
        if changes:
            with self._change():
                self._set(item_id, **changes)
                if title is not None and self._must(item_id).status == "approved":
                    self._index(item_id)
                self._note(who, at, "amended", item_id, ", ".join(sorted(changes)))
        return self._must(item_id)

    # ------------------------------------------------------------- ler

    def item(self, item_id: str, reader: Reader) -> Item | None:
        item = self._get(item_id)
        return item if item is not None and _sees(item, reader) else None

    def items(
        self,
        reader: Reader,
        *,
        statuses: Sequence[ItemStatus] = ("approved",),
        kind: ItemKind | None = None,
        project: str | None = None,
        text: str = "",
        limit: int = 200,
    ) -> list[Item]:
        where = [f"status IN ({', '.join('?' * len(statuses))})"]
        given: list[Any] = list(statuses)
        for column, value in (("kind", kind), ("project", project)):
            if value is not None:
                where.append(f"{column} = ?")
                given.append(value)
        rows = self._db.execute(
            f"SELECT * FROM items WHERE {' AND '.join(where)} ORDER BY seq DESC",  # noqa: S608 (só nomes de colunas fixos e `?`)
            given,
        )
        words = text.lower().split()
        found: list[Item] = []
        for row in rows:
            item = _item(row)
            about = f"{item.title} {item.summary} {item.origin.source}".lower()
            if _sees(item, reader) and all(word in about for word in words):
                found.append(item)
            if len(found) >= limit:
                break
        return found

    def search(self, text: str, reader: Reader, *, today: str, limit: int = 8) -> Found:
        query = match_words(text)
        if not query:
            return Found(())
        rows = self._db.execute(
            "SELECT e.*, i.* FROM found JOIN excerpts e ON e.excerpt_id = found.rowid"
            " JOIN items i ON i.item_id = e.item_id"
            " WHERE found MATCH ? AND i.status = 'approved'"
            " AND (i.valid_until IS NULL OR i.valid_until >= ?)"
            " ORDER BY bm25(found, 4.0, 2.0, 1.0), e.excerpt_id LIMIT 200",
            (query, today),
        )
        excerpts: list[Excerpt] = []
        hidden: set[str] = set()
        for rank, row in enumerate(rows):
            item = _item(row)
            if not _sees(item, reader):
                # Só o que estaria na resposta vira o aviso de "mais um item"; uma memória, nunca:
                # ela não é um documento que se peça a alguém.
                if rank < limit and item.kind != "memory":
                    hidden.add(item.item_id)
            elif len(excerpts) < limit:
                excerpts.append(_excerpt(row, item))
        return Found(tuple(excerpts), len(hidden))

    def excerpt(self, excerpt_id: int, reader: Reader) -> Excerpt | None:
        row = self._db.execute(
            "SELECT e.*, i.* FROM excerpts e JOIN items i ON i.item_id = e.item_id"
            " WHERE e.excerpt_id = ?",
            (excerpt_id,),
        ).fetchone()
        if row is None:
            return None
        item = _item(row)
        if item.status != "approved" or not _sees(item, reader):
            return None
        return _excerpt(row, item)

    def sections(self, item_id: str, reader: Reader) -> list[Section]:
        if self.item(item_id, reader) is None:
            return []
        found: dict[int, Section] = {}
        for row in self._db.execute(
            "SELECT * FROM excerpts WHERE item_id = ? ORDER BY excerpt_id", (item_id,)
        ):
            number, text = int(row["section"]), str(row["text"])
            have = found.get(number)
            found[number] = (
                Section(str(row["place"]), text)
                if have is None
                else replace(have, text=f"{have.text}\n\n{text}")
            )
        return list(found.values())

    def rules(self, today: str) -> list[Item]:
        rows = self._db.execute(
            "SELECT * FROM items WHERE kind = 'rule' AND status = 'approved'"
            " AND (valid_until IS NULL OR valid_until >= ?) ORDER BY approved_at, seq",
            (today,),
        )
        return [_item(row) for row in rows]

    # ------------------------------------------------------------- o repositório

    def sync_repository(self, drafts: Sequence[Draft], who: str, at: str) -> int:
        rows = self._db.execute(
            "SELECT * FROM items WHERE proposed_by = ? AND status = 'approved'", (REPOSITORY,)
        )
        have = {str(row["source"]): _item(row) for row in rows}
        changed = 0
        with self._change():
            for draft in drafts:
                old = have.pop(draft.origin.source, None)
                if old is not None and old.sha256 == draft.sha256:
                    continue
                changed += 1
                origin = replace(draft.origin, by=REPOSITORY, approved_by=who, approved_at=at)
                new = self._insert(replace(draft, origin=origin), "approved")
                self._index(new.item_id)
                if old is not None:
                    self._retire(old, new.item_id)
            for old in have.values():  # saiu do repositório
                changed += 1
                self._retire(old, None)
            if changed:
                self._note(who, at, "repository", None, f"{changed} documentos mudaram")
        return changed

    def sync_memories(self, drafts: Sequence[Draft], at: str) -> int:
        rows = self._db.execute("SELECT * FROM items WHERE proposed_by = ?", (MEMORIES,))
        have = {str(row["source"]): _item(row) for row in rows}
        changed = 0
        with self._change():
            for draft in drafts:
                old = have.pop(draft.origin.source, None)
                if old is not None and old.sha256 == draft.sha256:
                    continue
                changed += 1
                if old is None:
                    origin = replace(
                        draft.origin, by=MEMORIES, approved_by=MEMORIES, approved_at=at
                    )
                    item_id = self._insert(replace(draft, origin=origin), "approved").item_id
                else:  # o id fica: uma resposta de ontem ainda abre a ficha
                    item_id = old.item_id
                    self._drop_text(item_id)
                    self._set(
                        item_id,
                        title=draft.title,
                        summary=draft.summary,
                        sha256=draft.sha256,
                        size=draft.size,
                        proposed_at=draft.origin.at,
                        approved_at=at,
                    )
                    self._cut(item_id, draft.sections)
                self._index(item_id)
            for gone in have.values():
                changed += 1
                self._drop_text(gone.item_id)
                self._db.execute("DELETE FROM items WHERE item_id = ?", (gone.item_id,))
        return changed

    def sync_minutes(self, drafts: Sequence[Draft], at: str) -> int:
        # A lista das origens fica à parte dos itens: um descarte apaga o item, e a ata montada de
        # novo dos mesmos fatos voltaria à Revisão a cada leitura.
        seen = {str(row["source"]) for row in self._db.execute("SELECT source FROM minutes")}
        added = 0
        for draft in drafts:
            if draft.origin.source in seen:
                continue
            with self._change():
                item = self._insert(draft, "held" if draft.held else "proposed")
                self._note(draft.origin.by, at, "proposed", item.item_id, item.title)
                self._db.execute("INSERT INTO minutes VALUES (?, ?)", (draft.origin.source, at))
            added += 1
        return added

    def _drop_text(self, item_id: str) -> None:
        self._unindex(item_id)
        self._db.execute("DELETE FROM excerpts WHERE item_id = ?", (item_id,))

    def _retire(self, item: Item, by: str | None) -> None:
        self._set(item.item_id, status="archived", replaced_by=by)
        self._unindex(item.item_id)

    # ------------------------------------------------------------- o registro e o gasto

    def note(self, who: str, at: str, action: str, item_id: str | None, detail: str) -> None:
        with self._change():
            self._note(who, at, action, item_id, detail)

    def log(self, *, limit: int = 100, before: int | None = None) -> list[LogEntry]:
        rows = self._db.execute(
            "SELECT * FROM log WHERE ? IS NULL OR entry_id < ? ORDER BY entry_id DESC LIMIT ?",
            (before, before, limit),
        )
        return [
            LogEntry(
                int(row["entry_id"]),
                str(row["at"]),
                str(row["who"]),
                str(row["action"]),
                cast(str | None, row["item_id"]),
                str(row["detail"]),
            )
            for row in rows
        ]

    # ------------------------------------------------------------- as perguntas

    def keep_answer(self, answer: Answer) -> None:
        with self._change():
            self._db.execute(
                "INSERT INTO answers (question_id, who, at, state, body) VALUES (?, ?, ?, ?, ?)"
                " ON CONFLICT (question_id) DO UPDATE SET state = excluded.state,"
                " body = excluded.body",
                (
                    answer.question_id,
                    answer.who,
                    answer.at,
                    answer.state,
                    json.dumps(asdict(answer), ensure_ascii=False),
                ),
            )

    def answer(self, question_id: str, who: str) -> Answer | None:
        row = self._db.execute(
            "SELECT body FROM answers WHERE question_id = ? AND who = ?", (question_id, who)
        ).fetchone()
        return None if row is None else _answer(str(row["body"]))

    def answers(self, who: str, *, limit: int = 30) -> list[Answer]:
        rows = self._db.execute(
            "SELECT body FROM answers WHERE who = ? ORDER BY seq DESC LIMIT ?", (who, limit)
        )
        return [_answer(str(row["body"])) for row in rows]

    def asked(self, month: str) -> int:
        row = self._db.execute(
            "SELECT COUNT(*) FROM answers WHERE substr(at, 1, 7) = ?", (month,)
        ).fetchone()
        return int(row[0])

    def drop_pending(self, why: str) -> int:
        rows = self._db.execute("SELECT body FROM answers WHERE state = 'pending'").fetchall()
        for row in rows:
            self.keep_answer(replace(_answer(str(row["body"])), state="failed", why=why))
        return len(rows)

    def spend(self, month: str, usd: float) -> float:
        with self._change():
            self._db.execute(
                "INSERT INTO spending (month, usd) VALUES (?, ?)"
                " ON CONFLICT (month) DO UPDATE SET usd = usd + excluded.usd",
                (month, usd),
            )
        row = self._db.execute("SELECT usd FROM spending WHERE month = ?", (month,)).fetchone()
        return float(row["usd"])

    # ------------------------------------------------------------- por dentro

    def _note(self, who: str, at: str, action: str, item_id: str | None, detail: str) -> None:
        self._db.execute(
            "INSERT INTO log (at, who, action, item_id, detail) VALUES (?, ?, ?, ?, ?)",
            (at, who, action, item_id, detail[:500]),
        )

    def _insert(self, draft: Draft, status: ItemStatus) -> Item:
        # O número nunca volta, nem depois de um descarte: o registro cita o id.
        last = self._db.execute(
            "SELECT MAX(n) FROM (SELECT MAX(seq) AS n FROM items"
            " UNION ALL SELECT MAX(CAST(substr(item_id, 6) AS INTEGER)) FROM log)"
        ).fetchone()[0]
        seq = int(last or 0) + 1
        item_id, origin = f"item-{seq:04d}", draft.origin
        self._db.execute(
            "INSERT INTO items (seq, item_id, title, kind, status, summary, project, valid_until,"
            " replaces, reserved, restricted, held, sha256, filename, size, proposed_by,"
            " proposed_at, source, commit_sha, approved_by, approved_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                seq,
                item_id,
                draft.title,
                draft.kind,
                status,
                draft.summary,
                draft.project,
                draft.valid_until,
                draft.replaces,
                int(draft.reserved),
                int(draft.restricted),
                json.dumps(list(draft.held), ensure_ascii=False),
                draft.sha256,
                draft.filename,
                draft.size,
                origin.by,
                origin.at,
                origin.source,
                origin.commit,
                origin.approved_by,
                origin.approved_at,
            ),
        )
        self._cut(item_id, draft.sections)
        return self._must(item_id)

    def _cut(self, item_id: str, sections: Sequence[Section]) -> None:
        self._db.executemany(
            "INSERT INTO excerpts (item_id, section, place, text) VALUES (?, ?, ?, ?)",
            [
                (item_id, number, section.place, text)
                for number, section in enumerate(sections)
                for text in split_excerpts(section.text)
            ],
        )

    def _index(self, item_id: str) -> None:
        self._unindex(item_id)
        self._db.execute(
            "INSERT INTO found (rowid, title, place, text)"
            " SELECT e.excerpt_id, i.title, e.place, e.text FROM excerpts e"
            " JOIN items i ON i.item_id = e.item_id WHERE e.item_id = ?",
            (item_id,),
        )

    def _unindex(self, item_id: str) -> None:
        self._db.execute(
            "DELETE FROM found WHERE rowid IN (SELECT excerpt_id FROM excerpts WHERE item_id = ?)",
            (item_id,),
        )

    def _set(self, item_id: str, **values: Any) -> None:
        columns = ", ".join(f"{name} = ?" for name in values)
        self._db.execute(
            f"UPDATE items SET {columns} WHERE item_id = ?",  # noqa: S608 (os nomes vêm deste arquivo)
            (*values.values(), item_id),
        )

    def _get(self, item_id: str) -> Item | None:
        row = self._db.execute("SELECT * FROM items WHERE item_id = ?", (item_id,)).fetchone()
        return None if row is None else _item(row)

    def _must(self, item_id: str) -> Item:
        item = self._get(item_id)
        if item is None:
            raise KnowledgeError(f"não existe o item {item_id}")
        return item

    def _expect(self, item_id: str, *statuses: ItemStatus) -> Item:
        item = self._must(item_id)
        if item.status not in statuses:
            raise KnowledgeError(f"o item {item_id} está {item.status}")
        return item


def _sees(item: Item, reader: Reader) -> bool:
    if item.kind == "memory" and not reader.memories:
        return False
    if item.reserved and not reader.reserved:
        return False
    if item.status in ("approved", "archived"):
        return True
    return reader.pending or item.origin.by == reader.who


def _item(row: sqlite3.Row) -> Item:
    return Item(
        item_id=str(row["item_id"]),
        title=str(row["title"]),
        kind=cast(ItemKind, str(row["kind"])),
        status=cast(ItemStatus, str(row["status"])),
        origin=Origin(
            by=str(row["proposed_by"]),
            at=str(row["proposed_at"]),
            source=str(row["source"]),
            commit=cast(str | None, row["commit_sha"]),
            approved_by=cast(str | None, row["approved_by"]),
            approved_at=cast(str | None, row["approved_at"]),
        ),
        summary=str(row["summary"]),
        project=cast(str | None, row["project"]),
        valid_until=cast(str | None, row["valid_until"]),
        replaces=cast(str | None, row["replaces"]),
        replaced_by=cast(str | None, row["replaced_by"]),
        reserved=bool(row["reserved"]),
        restricted=bool(row["restricted"]),
        held=tuple(cast(list[str], json.loads(str(row["held"])))),
        sha256=cast(str | None, row["sha256"]),
        filename=cast(str | None, row["filename"]),
        size=int(row["size"]),
        discard_at=cast(str | None, row["discard_at"]),
    )


def _excerpt(row: sqlite3.Row, item: Item) -> Excerpt:
    return Excerpt(
        excerpt_id=int(row["excerpt_id"]),
        item_id=item.item_id,
        title=item.title,
        kind=item.kind,
        place="" if item.restricted else str(row["place"]),
        text="" if item.restricted else str(row["text"]),
        approved_at=item.origin.approved_at,
        restricted=item.restricted,
    )


def _answer(body: str) -> Answer:
    raw = cast(dict[str, Any], json.loads(body))
    raw["parts"] = tuple(AnswerPart(p["text"], tuple(p["sources"])) for p in raw["parts"])
    raw["sources"] = tuple(Excerpt(**s) for s in raw["sources"])
    return Answer(**raw)
