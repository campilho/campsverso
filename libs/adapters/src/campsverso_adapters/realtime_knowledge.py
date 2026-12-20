"""As rotas do acervo no gateway (o M36, ADR-0107): a janela do FOS 9000 pede aqui, e o serviço
`knowledge` responde pelo barramento.

- `POST /acervo`: um pedido em JSON (`{"op": "items", ...}`), com os campos de
  `live.knowledge.ask.v1`. Quem pede e o que pode vêm da sessão, e não do corpo.
- `POST /acervo/arquivo`: o arquivo no corpo, e a ficha em JSON no cabeçalho `x-ficha`, codificada
  como num endereço. O arquivo vai para a pasta `entrada` da organização, com um nome sorteado.
- `GET /acervo/original/<item>`: o arquivo guardado, sempre como download: um HTML ou um SVG da
  organização nunca abre dentro da tela.

Os dois `POST` só valem vindos da página do gateway: o JSON e o cabeçalho próprio já fazem o
navegador pedir a licença que a página de outro site não tem, e a origem é conferida por cima.
"""

import asyncio
import json
import re
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol, cast
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response

from campsverso_ports import Person

BODY_MAX = 64 * 1024  # um pedido em JSON
FILE_MAX = 50 * 1024 * 1024
FICHA_HEADER = "x-ficha"
FICHA_FIELDS = frozenset(
    (
        "title",
        "summary",
        "kind",
        "project",
        "valid_until",
        "replaces",
        "reserved",
        "restricted",
        "filename",
    )
)
ELSEWHERE = frozenset({"upload", "original"})  # estes têm a rota própria
ITEM_ID = re.compile(r"item-[0-9]{4,12}")
SHA256 = re.compile(r"[0-9a-f]{64}")


class AskKnowledge(Protocol):
    def __call__(
        self, person: Person, body: Mapping[str, Any], *, upload: bool = False
    ) -> Awaitable[Mapping[str, Any] | None]: ...


@dataclass(frozen=True, slots=True)
class KnowledgeRoutes:
    """O acervo para a tela: a pasta da organização e a pergunta ao serviço."""

    folder: Path
    ask: AskKnowledge
    sends: Callable[[Person], bool]  # o papel carrega arquivos: conferido antes de recebê-los


def add_knowledge_routes(
    app: FastAPI,
    routes: KnowledgeRoutes | None,
    who: Callable[[Request], Person | None],
    ours: Callable[[Request], bool],
) -> None:
    def guard(request: Request, *, change: bool) -> tuple[KnowledgeRoutes, Person]:
        if routes is None:
            raise HTTPException(status_code=404, detail="este mundo não tem o acervo")
        if change and not ours(request):
            raise HTTPException(status_code=403, detail="o pedido vem da página do escritório")
        person = who(request)
        if person is None:
            raise HTTPException(status_code=401, detail="entre primeiro em /entrar")
        return routes, person

    @app.post("/acervo")
    async def ask(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
        book, person = guard(request, change=True)
        media = request.headers.get("content-type", "").split(";")[0].strip().lower()
        if media != "application/json":
            raise HTTPException(status_code=415, detail="o pedido é um JSON")
        data = bytearray()
        async for chunk in request.stream():
            data += chunk
            if len(data) > BODY_MAX:
                raise HTTPException(status_code=413, detail="o pedido é grande demais")
        body = _object(bytes(data))
        if body.get("op") in ELSEWHERE:
            raise HTTPException(status_code=422, detail="este pedido tem a rota própria")
        return _answer(await book.ask(person, body))

    @app.post("/acervo/arquivo")
    async def upload(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
        book, person = guard(request, change=True)
        if not book.sends(person):
            raise HTTPException(status_code=403, detail="o seu papel não carrega arquivos")
        given = _object(unquote(request.headers.get(FICHA_HEADER, "")).encode())
        ficha = {k: v for k, v in given.items() if k in FICHA_FIELDS}
        if not ficha.get("filename"):
            raise HTTPException(status_code=422, detail="falta o nome do arquivo")
        name = uuid.uuid4().hex
        path = book.folder / "entrada" / name
        try:
            await _receive(request, path)
            return _answer(
                await book.ask(person, {**ficha, "op": "upload", "upload": name}, upload=True)
            )
        finally:
            path.unlink(missing_ok=True)  # o serviço já o guardou, ou ninguém o quis

    @app.get("/acervo/original/{item_id}")
    async def original(  # pyright: ignore[reportUnusedFunction]
        request: Request, item_id: str
    ) -> Response:
        book, person = guard(request, change=False)
        if not ITEM_ID.fullmatch(item_id):
            raise HTTPException(status_code=404, detail="não achei este item")
        reply = await book.ask(person, {"op": "original", "item_id": item_id})
        if reply is None or not reply.get("ok"):
            return _answer(reply)
        sha = str(reply.get("original") or "")
        path = book.folder / "originais" / sha[:2] / sha
        if not SHA256.fullmatch(sha) or not path.is_file():
            raise HTTPException(status_code=404, detail="o arquivo não está mais guardado")
        item = cast(Mapping[str, Any], reply.get("item") or {})
        return FileResponse(
            path,
            media_type="application/octet-stream",
            filename=str(item.get("filename") or item_id),
            headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
        )


async def _receive(request: Request, path: Path) -> None:
    """O corpo no disco, aos pedaços, até o teto."""
    path.parent.mkdir(parents=True, exist_ok=True)
    size = 0
    file = await asyncio.to_thread(path.open, "wb")
    try:
        async for chunk in request.stream():
            size += len(chunk)
            if size > FILE_MAX:
                raise HTTPException(status_code=413, detail="o arquivo passa de 50 MB")
            await asyncio.to_thread(file.write, chunk)
    finally:
        file.close()
    if size == 0:
        raise HTTPException(status_code=422, detail="o arquivo está vazio")


def _object(data: bytes) -> dict[str, Any]:
    try:
        body: Any = json.loads(data)
    except ValueError:
        body = None
    if not isinstance(body, dict):
        raise HTTPException(status_code=422, detail="o pedido é um objeto JSON")
    return cast(dict[str, Any], body)


def _answer(reply: Mapping[str, Any] | None) -> Response:
    if reply is None:
        raise HTTPException(status_code=503, detail="o FOS 9000 não respondeu")
    if not reply.get("ok"):
        status = 403 if reply.get("refused") else 422
        raise HTTPException(status_code=status, detail=str(reply.get("error") or "não deu certo"))
    body = {k: v for k, v in reply.items() if k not in ("type", "worldid", "ok")}
    return JSONResponse(body, headers={"Cache-Control": "no-store"})
