"""O livro da linha (o M29, ADR-0098): o que a central do telefone guarda entre uma subida e outra.

Dois adaptadores da mesma porta (`PhoneLedger`): o de memória, para os testes, e o de SQLite, um
arquivo só da central (`dados/telefone.sqlite`), fora do snapshot do mundo. O SQLite guarda cada
mudança na hora (`autocommit`): o `update_id` lido e a tentativa de mandar ficam gravados antes de a
central agir, e uma queda no meio não lê de novo nem manda duas vezes.

As datas vão em UTC, no formato ISO; a central é quem as converte para o relógio de São Paulo.
"""

import json
import sqlite3
from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from campsverso_ports import OutgoingKind, OutgoingRow, OutgoingState, PhoneButton

_SCHEMA = """
CREATE TABLE IF NOT EXISTS line (
  name TEXT PRIMARY KEY, value INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS marks (
  name TEXT PRIMARY KEY, at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS outgoing (
  seq INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, chat_id INTEGER NOT NULL,
  text TEXT NOT NULL, buttons TEXT NOT NULL, created_at TEXT NOT NULL, hand_id TEXT,
  state TEXT NOT NULL, attempts INTEGER NOT NULL, phone_id INTEGER, sent_at TEXT, photo TEXT
);
CREATE INDEX IF NOT EXISTS outgoing_state ON outgoing (state, seq);
CREATE INDEX IF NOT EXISTS outgoing_phone ON outgoing (phone_id);
"""


def _utc(at: datetime) -> str:
    if at.tzinfo is None:
        raise ValueError("o livro da linha só guarda datas com fuso")
    return at.astimezone(UTC).isoformat(timespec="microseconds")  # a ordem do texto é a do tempo


class MemoryPhoneLedger:
    """O livro da linha em memória, para os testes da central."""

    def __init__(self) -> None:
        self._paired: int | None = None
        self._offset: int | None = None
        self._marks: dict[str, datetime] = {}
        self._rows: dict[str, OutgoingRow] = {}

    def paired(self) -> int | None:
        return self._paired

    def pair(self, chat_id: int) -> None:
        self._paired = chat_id

    def offset(self) -> int | None:
        return self._offset

    def advance(self, update_id: int) -> None:
        following = update_id + 1
        if self._offset is None or following > self._offset:
            self._offset = following

    def blown(self) -> datetime | None:
        return self.mark("blown")

    def blow(self, at: datetime | None) -> None:
        self.set_mark("blown", at)

    def mark(self, name: str) -> datetime | None:
        return self._marks.get(name)

    def set_mark(self, name: str, at: datetime | None) -> None:
        if at is None:
            self._marks.pop(name, None)
            return
        _utc(at)
        self._marks[name] = at

    def enqueue(self, row: OutgoingRow) -> bool:
        if row.key in self._rows:
            return False
        _utc(row.created_at)
        self._rows[row.key] = replace(row, state="queued", attempts=0, phone_id=None, sent_at=None)
        return True

    def queued(self) -> Sequence[OutgoingRow]:
        return [row for row in self._rows.values() if row.state == "queued"]

    def attempt(self, key: str) -> int:
        row = self._rows[key]
        self._rows[key] = replace(row, attempts=row.attempts + 1)
        return row.attempts + 1

    def mark_sent(self, key: str, phone_id: int, at: datetime) -> None:
        _utc(at)
        self._rows[key] = replace(self._rows[key], state="sent", phone_id=phone_id, sent_at=at)

    def mark_failed(self, key: str) -> None:
        self._rows[key] = replace(self._rows[key], state="failed")

    def row(self, key: str) -> OutgoingRow | None:
        return self._rows.get(key)

    def cancel(self, key: str) -> bool:
        found = self._rows.get(key)
        if found is None or found.state != "queued":
            return False
        self._rows[key] = replace(found, state="canceled")
        return True

    def by_phone_id(self, phone_id: int) -> OutgoingRow | None:
        return next((r for r in self._rows.values() if r.phone_id == phone_id), None)

    def sent_since(self, since: datetime) -> Sequence[OutgoingRow]:
        return [
            r
            for r in self._rows.values()
            if r.state == "sent" and r.sent_at is not None and r.sent_at >= since
        ]


class SqlitePhoneLedger:
    """O livro da linha num arquivo SQLite (ou `:memory:`)."""

    def __init__(self, path: Path | str) -> None:
        if isinstance(path, Path):
            path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(path, autocommit=True)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)
        columns = {str(row["name"]) for row in self._db.execute("PRAGMA table_info(outgoing)")}
        if "photo" not in columns:  # um livro de antes da foto (o M35)
            self._db.execute("ALTER TABLE outgoing ADD COLUMN photo TEXT")

    def close(self) -> None:
        self._db.close()

    def _value(self, name: str) -> int | None:
        row = self._db.execute("SELECT value FROM line WHERE name = ?", (name,)).fetchone()
        return None if row is None else int(row["value"])

    def _set(self, name: str, value: int) -> None:
        self._db.execute(
            "INSERT INTO line (name, value) VALUES (?, ?)"
            " ON CONFLICT (name) DO UPDATE SET value = excluded.value",
            (name, value),
        )

    def paired(self) -> int | None:
        return self._value("paired")

    def pair(self, chat_id: int) -> None:
        self._set("paired", chat_id)

    def offset(self) -> int | None:
        return self._value("offset")

    def advance(self, update_id: int) -> None:
        self._db.execute(
            "INSERT INTO line (name, value) VALUES ('offset', ?)"
            " ON CONFLICT (name) DO UPDATE SET value = max(value, excluded.value)",
            (update_id + 1,),
        )

    def blown(self) -> datetime | None:
        return self.mark("blown")

    def blow(self, at: datetime | None) -> None:
        self.set_mark("blown", at)

    def mark(self, name: str) -> datetime | None:
        row = self._db.execute("SELECT at FROM marks WHERE name = ?", (name,)).fetchone()
        return None if row is None else datetime.fromisoformat(row["at"])

    def set_mark(self, name: str, at: datetime | None) -> None:
        if at is None:
            self._db.execute("DELETE FROM marks WHERE name = ?", (name,))
            return
        self._db.execute(
            "INSERT INTO marks (name, at) VALUES (?, ?)"
            " ON CONFLICT (name) DO UPDATE SET at = excluded.at",
            (name, _utc(at)),
        )

    def enqueue(self, row: OutgoingRow) -> bool:
        buttons = json.dumps([[b.label, b.data] for b in row.buttons], ensure_ascii=False)
        cursor = self._db.execute(
            "INSERT OR IGNORE INTO outgoing (key, kind, chat_id, text, buttons, created_at,"
            " hand_id, photo, state, attempts) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'queued', 0)",
            (
                row.key,
                row.kind,
                row.chat_id,
                row.text,
                buttons,
                _utc(row.created_at),
                row.hand_id,
                row.photo,
            ),
        )
        return cursor.rowcount == 1

    def _rows(self, where: str, args: tuple[Any, ...]) -> list[OutgoingRow]:
        # O `where` é sempre um texto fixo desta classe; os valores vão por parâmetro.
        query = f"SELECT * FROM outgoing WHERE {where} ORDER BY seq"  # noqa: S608
        found = self._db.execute(query, args)
        return [_row(r) for r in found.fetchall()]

    def queued(self) -> Sequence[OutgoingRow]:
        return self._rows("state = 'queued'", ())

    def attempt(self, key: str) -> int:
        found = self._db.execute(
            "UPDATE outgoing SET attempts = attempts + 1 WHERE key = ? RETURNING attempts", (key,)
        ).fetchone()
        if found is None:
            raise KeyError(key)
        return int(found["attempts"])

    def mark_sent(self, key: str, phone_id: int, at: datetime) -> None:
        self._db.execute(
            "UPDATE outgoing SET state = 'sent', phone_id = ?, sent_at = ? WHERE key = ?",
            (phone_id, _utc(at), key),
        )

    def mark_failed(self, key: str) -> None:
        self._db.execute("UPDATE outgoing SET state = 'failed' WHERE key = ?", (key,))

    def row(self, key: str) -> OutgoingRow | None:
        found = self._rows("key = ?", (key,))
        return found[0] if found else None

    def cancel(self, key: str) -> bool:
        cursor = self._db.execute(
            "UPDATE outgoing SET state = 'canceled' WHERE key = ? AND state = 'queued'", (key,)
        )
        return cursor.rowcount == 1

    def by_phone_id(self, phone_id: int) -> OutgoingRow | None:
        found = self._rows("phone_id = ?", (phone_id,))
        return found[0] if found else None

    def sent_since(self, since: datetime) -> Sequence[OutgoingRow]:
        return self._rows("state = 'sent' AND sent_at >= ?", (_utc(since),))


def _row(row: sqlite3.Row) -> OutgoingRow:
    pairs = cast(list[list[str]], json.loads(row["buttons"]))
    sent_at = row["sent_at"]
    return OutgoingRow(
        key=row["key"],
        kind=cast(OutgoingKind, row["kind"]),
        chat_id=int(row["chat_id"]),
        text=row["text"],
        buttons=tuple(PhoneButton(label, data) for label, data in pairs),
        created_at=datetime.fromisoformat(row["created_at"]),
        hand_id=row["hand_id"],
        state=cast(OutgoingState, row["state"]),
        attempts=int(row["attempts"]),
        phone_id=None if row["phone_id"] is None else int(row["phone_id"]),
        sent_at=None if sent_at is None else datetime.fromisoformat(sent_at),
        photo=row["photo"],
    )
