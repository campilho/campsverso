"""Tempo real com FastAPI e uvicorn: o WebSocket da UI e os arquivos de conteúdo (ADR-0050).

- `/ws?view=player|operator`: uma conexão por UI; mensagens JSON de `contracts/realtime`.
- `/content/maps/<id>.tmj`: o mapa do cartucho, pelo id que vem no `session.started`.
- `/content/art/index.json` e `/content/art/<camada>/<arquivo>`: a arte dos cartuchos, em camadas
  do gênero ao cenário (ADR-0053). A tela junta os manifestos na ordem do índice.
- `/content/locale/<camada>/<língua>.json`: os nomes que quem joga lê, por língua (ADR-0075), na
  pasta `locale/` ao lado da `art/` de cada camada; a tela os junta na ordem do índice da arte.
- `/content/entregas/<mundo>/<pedido>/<carimbo>.patch` e `.json`: o patch que o dev entregou da
  oficina e o resumo dele (ADR-0080), para o gerente ver antes de aceitar. Só leitura, e só esses.
- `/acervo`: os pedidos da janela do FOS 9000 (o M36; `realtime_knowledge.py`).
- `/`: a UI compilada, quando há uma pasta para ela (fora do modo de desenvolvimento).
- `/entrar` e `/sair`: a entrada com o login e a senha, e a saída (o M33, ADR-0104).

Só escuta no endereço dado (127.0.0.1, fora da rede de casa). Escutar só na própria máquina não
basta contra o navegador: uma página de qualquer site pode abrir um WebSocket para 127.0.0.1. Por
isso o `/ws` confere a origem, e só aceita a tela servida por esta máquina.

**Com o login ligado** (o M33), tudo pede a sessão, menos a entrada, a saída, o `/health` do
supervisor e o `/aviso`, o `/alerta` e o `/homologacao` (o M35), que já só atendem a própria
máquina. Sem a sessão, a página vai à entrada, o resto recebe 401, e o WebSocket fecha antes de
abrir. O WebSocket também só aceita a página deste mesmo endereço: a tela da homologação (o M35)
roda o código de um projeto noutra porta desta máquina, e não pode falar com o escritório vivo.

**A rede de casa** (o M33, ADR-0104) é um segundo endereço, na rede, só por HTTPS e só com o
login: lá, só a entrada e a saída atendem sem a sessão (o `/health` também a pede), o `/aviso`, o
`/alerta` e o `/homologacao` nunca atendem, o cookie vai com `Secure` e o WebSocket só aceita a
origem pelos nomes do certificado. O endereço local continua igual, para o supervisor e a tela do
Mac.
"""

import asyncio
import contextlib
import html
import json
import re
import ssl
from collections.abc import AsyncIterator, Awaitable, Callable, Generator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast
from urllib.parse import parse_qs, quote, urlparse, urlsplit

import uvicorn
from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles

from campsverso_adapters.access import COOKIE, Access
from campsverso_adapters.fichas import FOLDER as FICHAS
from campsverso_adapters.fichas import locale_of_fichas, read_fichas
from campsverso_adapters.realtime_knowledge import KnowledgeRoutes, add_knowledge_routes
from campsverso_ports import (
    ConnectionClosedError,
    ConnectionHandler,
    Message,
    Person,
    Telemetry,
    View,
)

VIEWS: tuple[View, ...] = ("player", "operator")
POLICY_VIOLATION = 1008  # código WebSocket para pedido fora das regras
LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1"})  # os nomes desta máquina
LANGUAGE_FILE = re.compile(r"[a-z]{2}(-[A-Z]{2})?\.json")  # pt-BR.json, en.json
# O que o depósito de entregas mostra (ADR-0080): o patch, em texto, e o resumo dele.
DELIVERY_TYPES = {".patch": "text/plain; charset=utf-8", ".json": "application/json"}


# Sem a sessão, só estes atendem (o M33): a entrada, a saída e os do supervisor.
OPEN_PATHS = frozenset({"/entrar", "/sair", "/health", "/aviso", "/alerta", "/homologacao"})
LAN_OPEN_PATHS = frozenset({"/entrar", "/sair"})  # na rede de casa, só a entrada e a saída
SECURE_SCHEMES = frozenset({"https", "wss"})  # o pedido chegou pela rede de casa
FORM_MAX = 4096  # bytes do formulário da entrada


def safe_next(target: str | None) -> str:
    """Para onde voltar depois de entrar: só um caminho desta máquina, nunca outro site.

    Recusa a barra invertida e os caracteres de controle: o navegador troca `\\` por `/` e apaga
    o tab e a quebra de linha, e `/<tab>/site` viraria `//site`. O `replace` e o `urlparse` sem
    esquema e sem servidor seguem o exemplo da documentação do CodeQL, que só assim reconhece a
    checagem (os alertas de 15/dez)."""
    if not target or "\\" in target or any(ord(char) < 0x20 or char == "\x7f" for char in target):
        return "/"
    target = target.replace("\\", "")  # já recusada acima; é o passo que o CodeQL reconhece
    if (
        not urlparse(target).netloc
        and not urlparse(target).scheme
        and target.startswith("/")
        and not target.startswith("//")
    ):
        return target
    return "/"


def same_site(origin: str | None, host: str | None) -> bool:
    """O formulário veio de uma página deste gateway? Sem `Origin`, não é um navegador."""
    if origin is None:
        return True
    try:
        return urlsplit(origin).netloc == (host or "")
    except ValueError:
        return False


def entry_page(next_path: str, message: str = "", login: str = "") -> str:
    """A página de entrada, fora do Phaser: só o login e a senha."""
    warning = f'<p class="erro" role="alert">{html.escape(message)}</p>' if message else ""
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Campsverso — entrar</title>
<style>
  body {{ margin: 0; min-height: 100vh; display: grid; place-items: center;
         background: #10141a; color: #d8e6d0; font: 16px/1.4 system-ui, sans-serif; }}
  form {{ width: min(20rem, 90vw); display: grid; gap: .75rem; padding: 1.5rem;
         border: 1px solid #2e3a2a; border-radius: .5rem; background: #161c22; }}
  h1 {{ margin: 0 0 .5rem; font-size: 1.25rem; color: #7fd36b; }}
  label {{ display: grid; gap: .25rem; font-size: .9rem; }}
  input {{ font: inherit; padding: .5rem; border-radius: .25rem; border: 1px solid #3a4636;
          background: #0c1014; color: inherit; }}
  button {{ font: inherit; padding: .6rem; border: 0; border-radius: .25rem;
           background: #3f7d33; color: #fff; cursor: pointer; }}
  .erro {{ margin: 0; color: #ffb4a8; font-size: .9rem; }}
</style>
</head>
<body>
<form method="post" action="/entrar">
  <h1>Campsverso</h1>
  {warning}
  <label>Login <input name="login" autocomplete="username" autocapitalize="none"
    value="{html.escape(login)}" required autofocus></label>
  <label>Senha <input name="senha" type="password" autocomplete="current-password" required></label>
  <input type="hidden" name="next" value="{html.escape(next_path)}">
  <button type="submit">Entrar</button>
</form>
</body>
</html>
"""


# Os mapas e a arte mudam com o repositório (as margens da água do ADR-0070 ficaram pretas numa
# tela com o terrain.png antigo no cache): o navegador confere a cada vez, e o ETag responde 304.
REVALIDATE = {"Cache-Control": "no-cache"}


def local_origin(origin: str | None, host: str | frozenset[str]) -> bool:
    """A origem do pedido de WebSocket é esta máquina (ou o endereço em que o gateway escuta)?

    Todo navegador manda `Origin` ao abrir um WebSocket, e a página não consegue trocá-lo: a tela
    do gateway e a do Vite chegam de `localhost` ou `127.0.0.1`, em qualquer porta, e a página de
    outro site chega com o nome dele (inclusive um nome que aponta para 127.0.0.1). Sem `Origin`
    não é um navegador, e sim um processo desta máquina, como os testes: esse a origem não segura.
    """
    if origin is None:
        return True
    try:
        name = urlsplit(origin).hostname
    except ValueError:
        return False
    hosts = frozenset({host}) if isinstance(host, str) else host
    return name is not None and (name in LOOPBACK or name in hosts)


@dataclass(frozen=True, slots=True)
class Lan:
    """A rede de casa (o M33): a porta, o certificado do `make certificado` e os nomes dele, que
    são as origens aceitas no WebSocket."""

    port: int
    cert: Path
    key: Path
    names: tuple[str, ...]
    host: str = "0.0.0.0"  # noqa: S104 - a rede de casa é o motivo; só com o login e o HTTPS


def tls13(config: uvicorn.Config, default: Callable[[], ssl.SSLContext]) -> ssl.SSLContext:
    """O TLS da rede de casa: só o 1.3, a versão mais nova (pedido do usuário em 16/dez). O iOS 12.2
    e o Android 10 em diante o falam; o 1.1 os navegadores já recusam, e o 1.2 fica de fora."""
    context = default()
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    return context


class _Server(uvicorn.Server):
    """O servidor sem os sinais: quem os trata é a raiz de composição, que para os dois endereços
    juntos. (O uvicorn trocaria o tratador de cada sinal, e o segundo servidor, o do primeiro.)"""

    @contextlib.contextmanager
    def capture_signals(self) -> Generator[None]:
        yield


class _WsConnection:
    def __init__(
        self, websocket: WebSocket, view: View, person: Person, run: str | None = None
    ) -> None:
        self._ws = websocket
        self._view: View = view
        self._person = person
        self._run = run

    @property
    def person(self) -> Person:
        return self._person

    @property
    def view(self) -> View:
        return self._view

    @property
    def run(self) -> str | None:
        return self._run

    async def send(self, message: Message) -> None:
        try:
            await self._ws.send_text(json.dumps(message, ensure_ascii=False, separators=(",", ":")))
        except Exception as error:  # desconectou: qualquer falha ao mandar significa isso
            raise ConnectionClosedError from error

    async def messages(self) -> AsyncIterator[Message]:
        while True:
            try:
                text = await self._ws.receive_text()
            except WebSocketDisconnect, RuntimeError:
                return
            try:
                data = json.loads(text)
            except ValueError:
                data = {}
            yield cast(Message, data) if isinstance(data, dict) else {}

    async def close(self) -> None:
        with contextlib.suppress(Exception):
            await self._ws.close()


# O que a ficha mostra a quem não vê as instruções (o M34, ADR-0105, decisão 8): o cartão e a
# alçada são parte do texto que o modelo recebe.
FICHA_PRIVATE = ("card", "authority")


@dataclass(frozen=True, slots=True)
class FichaRoutes:
    """A ficha de cada pessoa para a tela (o M34, ADR-0105): as fichas, as partes que o papel de
    quem pergunta vê (`ficha`, `instrucoes`, `memorias`), as últimas instruções que a mente
    publicou e a pergunta das memórias à mente, pelo barramento."""

    people: Mapping[str, Mapping[str, Any]]  # pelo id, na ordem das listas da tela
    sees: Callable[[Person], frozenset[str]]
    instructions: Callable[[str], Mapping[str, Any] | None]
    memories: Callable[[str, int | None], Awaitable[Mapping[str, Any] | None]]

    def shown(self, ficha: Mapping[str, Any], parts: frozenset[str]) -> dict[str, Any]:
        if "instrucoes" in parts:
            return dict(ficha)
        return {k: v for k, v in ficha.items() if k not in FICHA_PRIVATE}


class FastApiRealtime:
    def __init__(
        self,
        host: str,
        port: int,
        maps: Mapping[str, Path] | None = None,
        ui_dir: Path | None = None,
        art: Sequence[tuple[str, Path]] = (),
        runs: Callable[[], list[dict[str, Any]]] | None = None,
        deliveries: Path | None = None,
        status: Callable[[], Mapping[str, Any]] | None = None,
        notice: Callable[[Mapping[str, Any]], str | None] | None = None,
        alert: Callable[[Mapping[str, Any]], str | None] | None = None,
        homologation: Callable[[Mapping[str, Any]], Awaitable[str | None]] | None = None,
        access: Access | None = None,
        secure: bool = False,
        telemetry: Telemetry | None = None,
        lan: Lan | None = None,
        fichas: FichaRoutes | None = None,
        knowledge: KnowledgeRoutes | None = None,
    ) -> None:
        self.host, self.port = host, port
        self._fichas = fichas  # as rotas da ficha (o M34); sem elas, nenhuma
        self._knowledge = knowledge  # as do acervo (o M36)
        self._access = access or Access.open()  # sem login: toda tela é o proprietário local
        if lan is not None and not self._access.required:
            raise ValueError("a rede de casa só com o login (o M33, ADR-0104)")
        self._lan = lan
        self._origins = frozenset({host, *(lan.names if lan is not None else ())})
        self._secure = secure  # o cookie só vai por HTTPS (a rede de casa)
        self._telemetry = telemetry
        self._status = status  # o que o /health diz além do ok (o supervisor, ADR-0083)
        self._notice = notice  # o aviso do supervisor às telas (a parte 5 do M25)
        self._alert = alert  # o alerta do supervisor, que fica na faixa até sair (ADR-0100)
        self._homologation = homologation  # o resultado da homologação de um projeto (o M35)
        self._deliveries = None if deliveries is None else deliveries.resolve()
        self._runs = runs  # o modo de assistir lista as corridas em /arena/runs (ADR-0068)
        self._maps = dict(maps or {})
        self._ui_dir = ui_dir
        self._art = [(name, folder.resolve()) for name, folder in art]
        self._servers: list[uvicorn.Server] = []

    def app(self, handler: ConnectionHandler) -> FastAPI:
        app = FastAPI(title="Campsverso gateway", docs_url=None, redoc_url=None)
        access = self._access

        @app.middleware("http")
        async def session(  # pyright: ignore[reportUnusedFunction]
            request: Request, call_next: Callable[[Request], Awaitable[Response]]
        ) -> Response:
            path = request.url.path
            lan = request.url.scheme in SECURE_SCHEMES
            if not lan and (not access.required or path in OPEN_PATHS):
                return await call_next(request)
            if lan and path in LAN_OPEN_PATHS:
                return await call_next(request)
            if access.who(request.cookies.get(COOKIE)) is not None:
                return await call_next(request)
            if request.method == "GET" and "text/html" in request.headers.get("accept", ""):
                target = path + (f"?{request.url.query}" if request.url.query else "")
                return RedirectResponse(f"/entrar?next={quote(target, safe='')}", 303)
            return JSONResponse({"detail": "entre primeiro em /entrar"}, status_code=401)

        @app.get("/entrar")
        async def entry_form(  # pyright: ignore[reportUnusedFunction]
            request: Request, next: str = "/"
        ) -> Response:
            if not access.required or access.who(request.cookies.get(COOKIE)) is not None:
                return RedirectResponse(safe_next(next), 303)
            return HTMLResponse(entry_page(safe_next(next)))

        @app.post("/entrar")
        async def enter(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
            if not same_site(request.headers.get("origin"), request.headers.get("host")):
                raise HTTPException(status_code=403, detail="a entrada vem desta página")
            body = await request.body()
            if len(body) > FORM_MAX:
                raise HTTPException(status_code=413, detail="formulário grande demais")
            form = parse_qs(body.decode("utf-8", "replace"), max_num_fields=8)
            login = (form.get("login") or [""])[0]
            target = safe_next((form.get("next") or ["/"])[0])
            address = request.client.host if request.client is not None else ""
            entry = access.enter(login, (form.get("senha") or [""])[0], address)
            if entry.person is None or entry.token is None:
                if not access.required:
                    return RedirectResponse(target, 303)
                self._log("gateway.entry_failed", login=login[:40], address=address)
                seconds = max(1, round(entry.wait))
                message = f"Login ou senha errados. Espere {seconds} s para tentar de novo."
                return HTMLResponse(
                    entry_page(target, message, login[:40]),
                    status_code=429 if entry.held else 401,
                )
            self._log("gateway.entered", login=entry.person.login, address=address)
            response = RedirectResponse(target, 303)
            response.set_cookie(
                COOKIE,
                entry.token,
                max_age=access.max_age,
                httponly=True,
                samesite="strict",
                secure=self._secure or request.url.scheme in SECURE_SCHEMES,
                path="/",
            )
            return response

        @app.api_route("/sair", methods=["GET", "POST"])
        async def leave(request: Request) -> Response:  # pyright: ignore[reportUnusedFunction]
            person = access.who(request.cookies.get(COOKIE)) if access.required else None
            if person is not None:
                self._log("gateway.left", login=person.login)
            response = RedirectResponse("/entrar" if access.required else "/", 303)
            secure = self._secure or request.url.scheme in SECURE_SCHEMES
            response.delete_cookie(
                COOKIE, path="/", httponly=True, samesite="strict", secure=secure
            )
            return response

        @app.websocket("/ws")
        async def ws(  # pyright: ignore[reportUnusedFunction]
            websocket: WebSocket, view: str = "player", run: str | None = None
        ) -> None:
            origin = websocket.headers.get("origin")
            here = not access.required or same_site(origin, websocket.headers.get("host"))
            if view not in VIEWS or not local_origin(origin, self._origins) or not here:
                await websocket.close(code=POLICY_VIOLATION)
                return
            # A sessão é conferida a cada abertura, e a tela reconecta depois de cada queda.
            person = access.who(websocket.cookies.get(COOKIE))
            if person is None:
                await websocket.close(code=POLICY_VIOLATION)
                return
            await websocket.accept()
            connection = _WsConnection(websocket, view, person, run)
            try:
                await handler(connection)
            finally:
                await connection.close()

        def _parts(request: Request, avatar_id: str | None, part: str) -> FichaRoutes:
            """A guarda das rotas da ficha: a pessoa da sessão, o papel dela e a ficha pedida."""
            book = self._fichas
            if book is None:
                raise HTTPException(status_code=404, detail="este mundo não tem fichas")
            person = access.who(request.cookies.get(COOKIE))
            if person is None:
                raise HTTPException(status_code=401, detail="entre primeiro em /entrar")
            if part not in book.sees(person):
                raise HTTPException(status_code=403, detail=f"o seu papel não vê {part}")
            if avatar_id is not None and avatar_id not in book.people:
                raise HTTPException(status_code=404, detail=f"não há a ficha {avatar_id}")
            return book

        def _seen(request: Request, book: FichaRoutes) -> frozenset[str]:
            person = access.who(request.cookies.get(COOKIE))
            return frozenset() if person is None else book.sees(person)

        @app.get("/fichas")
        async def fichas(request: Request) -> list[dict[str, Any]]:  # pyright: ignore[reportUnusedFunction]
            book = _parts(request, None, "ficha")
            parts = _seen(request, book)
            return [book.shown(f, parts) for f in book.people.values()]

        @app.get("/fichas/{avatar_id}")
        async def ficha(request: Request, avatar_id: str) -> dict[str, Any]:  # pyright: ignore[reportUnusedFunction]
            book = _parts(request, avatar_id, "ficha")
            return book.shown(book.people[avatar_id], _seen(request, book))

        @app.get("/fichas/{avatar_id}/instrucoes")
        async def ficha_instructions(  # pyright: ignore[reportUnusedFunction]
            request: Request, avatar_id: str
        ) -> Mapping[str, Any]:
            found = _parts(request, avatar_id, "instrucoes").instructions(avatar_id)
            if found is None:
                raise HTTPException(status_code=404, detail=f"a mente de {avatar_id} não publicou")
            return found

        @app.get("/fichas/{avatar_id}/memorias")
        async def ficha_memories(  # pyright: ignore[reportUnusedFunction]
            request: Request, avatar_id: str, dia: int | None = None
        ) -> Mapping[str, Any]:
            if dia is not None and dia < 0:
                raise HTTPException(status_code=422, detail="o dia é um número a partir de 0")
            found = await _parts(request, avatar_id, "memorias").memories(avatar_id, dia)
            if found is None:
                raise HTTPException(status_code=503, detail=f"a mente de {avatar_id} não respondeu")
            return found

        def _ours(request: Request) -> bool:
            """A mesma regra do `/ws`: a página desta máquina e, com o login, a deste endereço."""
            origin = request.headers.get("origin")
            here = not access.required or same_site(origin, request.headers.get("host"))
            return here and local_origin(origin, self._origins)

        add_knowledge_routes(
            app, self._knowledge, lambda request: access.who(request.cookies.get(COOKIE)), _ours
        )

        @app.get("/arena/runs")
        async def runs() -> list[dict[str, Any]]:  # pyright: ignore[reportUnusedFunction]
            return [] if self._runs is None else self._runs()

        @app.get("/content/maps/{name}")
        async def map_file(name: str) -> FileResponse:  # pyright: ignore[reportUnusedFunction]
            path = self._maps.get(name.removesuffix(".tmj"))
            if path is None or not path.is_file():
                raise HTTPException(status_code=404, detail=f"mapa {name!r} desconhecido")
            return FileResponse(path, media_type="application/json", headers=REVALIDATE)

        @app.get("/content/art/index.json")
        async def art_index() -> dict[str, list[str]]:  # pyright: ignore[reportUnusedFunction]
            return {"layers": [name for name, folder in self._art if folder.is_dir()]}

        @app.get("/content/art/{layer}/{path:path}")
        async def art_file(layer: str, path: str) -> FileResponse:  # pyright: ignore[reportUnusedFunction]
            folder = dict(self._art).get(layer)
            target = None if folder is None else (folder / path).resolve()
            if target is None or folder is None or not target.is_relative_to(folder):
                raise HTTPException(status_code=404, detail=f"arte {layer}/{path} desconhecida")
            if not target.is_file():
                raise HTTPException(status_code=404, detail=f"arte {layer}/{path} desconhecida")
            return FileResponse(target, headers=REVALIDATE)

        @app.get("/content/locale/{layer}/{name}")
        async def locale_file(layer: str, name: str) -> Response:  # pyright: ignore[reportUnusedFunction]
            art = dict(self._art).get(layer)
            folder = None if art is None else art.parent / "locale"
            target = None if folder is None else (folder / name).resolve()
            fichas = {} if art is None else read_fichas(art.parent / FICHAS)
            if self._fichas is not None:
                # Só as pessoas do mundo (o M38, ADR-0110): a pasta tem também os devs de outros.
                fichas = {k: f for k, f in fichas.items() if k in self._fichas.people}
            if (
                target is None
                or folder is None
                or not LANGUAGE_FILE.fullmatch(name)
                or not target.is_relative_to(folder)
                or not (target.is_file() or fichas)
            ):
                raise HTTPException(status_code=404, detail=f"língua {layer}/{name} desconhecida")
            if not fichas:
                return FileResponse(target, media_type="application/json", headers=REVALIDATE)
            # Os nomes das pessoas vêm das fichas da camada (o M34, ADR-0105), por cima do arquivo.
            given: Any = json.loads(target.read_text("utf-8")) if target.is_file() else {}
            return JSONResponse(locale_of_fichas(given, fichas), headers=REVALIDATE)

        @app.get("/content/entregas/{path:path}")
        async def delivery_file(path: str) -> FileResponse:  # pyright: ignore[reportUnusedFunction]
            root = self._deliveries
            target = None if root is None else (root / path).resolve()
            if (
                target is None
                or root is None
                or target.suffix not in DELIVERY_TYPES
                or not target.is_relative_to(root)
                or not target.is_file()
            ):
                raise HTTPException(status_code=404, detail=f"entrega {path} desconhecida")
            return FileResponse(target, media_type=DELIVERY_TYPES[target.suffix])

        @app.get("/health")
        async def health() -> dict[str, Any]:  # pyright: ignore[reportUnusedFunction]
            return {"ok": True, **(self._status() if self._status is not None else {})}

        async def from_supervisor(
            request: Request,
            handle: Callable[[Mapping[str, Any]], str | Awaitable[str | None] | None] | None,
            what: str,
        ) -> dict[str, Any]:
            # Só da própria máquina: quem avisa é o supervisor, ao lado do gateway.
            client = request.client.host if request.client is not None else ""
            # O navegador desta máquina também chega de 127.0.0.1, com a página de qualquer site.
            # Duas travas o separam do supervisor: o navegador manda `Origin` em todo POST, e a
            # página de outro site não consegue mandar JSON sem a permissão que o gateway não dá.
            browser = "origin" in request.headers
            media = request.headers.get("content-type", "").split(";")[0].strip().lower()
            if (
                handle is None
                or request.url.scheme in SECURE_SCHEMES  # nunca pela rede de casa
                or client not in ("127.0.0.1", "::1", "localhost")
                or browser
                or media != "application/json"
            ):
                raise HTTPException(status_code=403, detail=f"o {what} vem só do supervisor local")
            body = await request.json()
            if not isinstance(body, dict):
                raise HTTPException(status_code=422, detail=f"o {what} é um objeto")
            answer = handle(cast(Mapping[str, Any], body))
            reason = answer if answer is None or isinstance(answer, str) else await answer
            if reason is not None:
                raise HTTPException(status_code=422, detail=reason)
            return {"ok": True}

        @app.post("/aviso")
        async def notice(request: Request) -> dict[str, Any]:  # pyright: ignore[reportUnusedFunction]
            return await from_supervisor(request, self._notice, "aviso")

        @app.post("/alerta")
        async def alert(request: Request) -> dict[str, Any]:  # pyright: ignore[reportUnusedFunction]
            return await from_supervisor(request, self._alert, "alerta")

        @app.post("/homologacao")
        async def homologation(request: Request) -> dict[str, Any]:  # pyright: ignore[reportUnusedFunction]
            return await from_supervisor(request, self._homologation, "resultado da homologação")

        if self._ui_dir is not None and self._ui_dir.is_dir():
            app.mount("/", StaticFiles(directory=self._ui_dir, html=True), name="ui")
        return app

    def _log(self, event: str, **fields: Any) -> None:
        if self._telemetry is not None:
            self._telemetry.info(event, **fields)

    async def serve(self, handler: ConnectionHandler) -> None:
        """O endereço local e, com a rede de casa, o da rede, juntos: se um cai, o outro para."""
        app = self.app(handler)
        common: dict[str, Any] = {
            "ws": "websockets-sansio",
            "lifespan": "off",
            "log_level": "warning",
        }
        configs = [uvicorn.Config(app, host=self.host, port=self.port, **common)]
        if self._lan is not None:
            configs.append(
                uvicorn.Config(
                    app,
                    host=self._lan.host,
                    port=self._lan.port,
                    ssl_certfile=self._lan.cert,
                    ssl_keyfile=self._lan.key,
                    ssl_context_factory=tls13,
                    **common,
                )
            )
        self._servers = [_Server(config) for config in configs]
        tasks = [asyncio.create_task(server.serve()) for server in self._servers]
        try:
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for server in self._servers:
                server.should_exit = True
            await asyncio.gather(*tasks, return_exceptions=True)
        for task in done:
            task.result()  # a falha de um servidor sobe a quem o esperava

    @property
    def started(self) -> bool:
        return bool(self._servers) and all(server.started for server in self._servers)

    async def stop(self) -> None:
        for server in self._servers:
            server.should_exit = True
