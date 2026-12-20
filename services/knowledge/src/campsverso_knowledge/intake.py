"""A entrada de um arquivo (o M36, ADR-0107): o gateway o deixa na pasta `entrada`, e o serviço o
lê, procura os dados sensíveis, guarda o original pelo hash e põe a ficha na Revisão.

Um arquivo retido (`held`) não vai a modelo nenhum até alguém liberar. Um que não se lê entra só com
a descrição que a pessoa escrever; sem ela, volta o motivo e nada fica guardado.
"""

import asyncio
import hashlib
import re
from collections.abc import Callable, Mapping
from pathlib import Path, PurePath
from typing import Any

from campsverso_knowledge.library import Library, RefusedError, check, item_view
from campsverso_knowledge.repository import summary_of
from campsverso_knowledge.sensitive import sensitive
from campsverso_ports import (
    BlobStore,
    DocumentReader,
    Draft,
    KnowledgeError,
    Origin,
    Section,
    UnreadableDocumentError,
)

SIZE_MAX = 50 * 1024 * 1024
ORIGINALS = "originais"


def original_key(sha256: str) -> str:
    return f"{ORIGINALS}/{sha256[:2]}/{sha256}"


class Intake:
    def __init__(
        self,
        library: Library,
        inbox: Path,
        blobs: BlobStore,
        reader: DocumentReader,
        working: Callable[[bool], None] = lambda _: None,
    ) -> None:
        self._library, self._inbox, self._blobs = library, inbox, blobs
        self._reader, self._working = reader, working

    async def receive(self, ask: Mapping[str, Any], rights: frozenset[str]) -> dict[str, Any]:
        path = self._inbox / str(ask.get("upload") or "")
        try:
            check("upload", rights)
            if not re.fullmatch(r"[a-f0-9]{16,64}", path.name) or not path.is_file():
                raise KnowledgeError("o arquivo não chegou")
            self._working(True)
            return {"ok": True, **await self._take(path, ask, rights)}
        except RefusedError as error:
            return {"ok": False, "refused": True, "error": str(error)}
        except KnowledgeError as error:
            return {"ok": False, "error": str(error)}
        finally:
            path.unlink(missing_ok=True)
            self._working(False)

    async def _take(
        self, path: Path, ask: Mapping[str, Any], rights: frozenset[str]
    ) -> dict[str, Any]:
        size = path.stat().st_size
        if size > SIZE_MAX:
            raise KnowledgeError("o arquivo passa de 50 MB")
        filename = safe_name(str(ask.get("filename") or ""))
        about = str(ask.get("summary") or "").strip()
        try:
            # Numa outra thread: a leitura é um processo à parte, que pode levar um minuto.
            sections = await asyncio.to_thread(self._reader.read, path, filename)
            why = "não achei texto no arquivo"
        except UnreadableDocumentError as error:
            sections, why = (), str(error)
        if not sections:
            if not about:
                raise KnowledgeError(f"{why}: escreva uma descrição para ele entrar")
            sections = (Section("descrição", about),)
        data = path.read_bytes()
        sha256 = hashlib.sha256(data).hexdigest()
        draft = Draft(
            title=str(ask.get("title") or "").strip() or PurePath(filename).stem[:200],
            kind="record" if ask.get("kind") == "record" else "document",
            origin=Origin(str(ask["who"]), self._library.now(), filename),
            sections=sections,
            summary=about or summary_of(sections),
            project=ask.get("project") or None,
            valid_until=ask.get("valid_until") or None,
            replaces=ask.get("replaces"),
            held=sensitive((*sections, Section("descrição", about))),
            sha256=sha256,
            filename=filename,
            size=size,
        )
        item = self._library.propose(draft, ask, rights)  # a recusa não deixa nada guardado
        self._blobs.put(original_key(sha256), data)
        return {"item": item_view(item)}


def safe_name(filename: str) -> str:
    """O nome do arquivo sem caminho e sem controles: ele volta no cabeçalho do download."""
    name = re.split(r"[/\\]", filename)[-1]
    name = re.sub(r"[\x00-\x1f\x7f\"]", "", name).strip().strip(".")
    return name[-200:] or "arquivo"
