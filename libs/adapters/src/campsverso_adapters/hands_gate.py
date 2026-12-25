"""A porta das mãos (ADR-0089, decisão 7): o endereço local por onde um harness de fora chama o
modelo.

O Claude Code chama o modelo sozinho, por HTTP. Em vez da API, ele recebe o endereço desta porta
(`ANTHROPIC_BASE_URL`) e uma chave falsa, que só vale para a sessão. Desde o M27 (ADR-0093), a porta
fala três línguas, uma por sessão (`Dialect`): a da Anthropic, a da OpenAI, que o Codex usa, e a do
Gemini, que o Antigravity usa (`hands_dialects.py`). A porta:

- **confere a chave da sessão** e põe a chave de verdade, que nunca entra no processo do dev;
- **repassa a chamada** ao modelo e devolve a resposta como veio, em streaming;
- **mede** cada resposta pelo `CallMeter`, com o mesmo evento da porta de modelo, e a guarda soma
  por pedido e por dia como sempre;
- **recusa** a chamada seguinte quando o teto do pedido ou do dia estourou (`refuse`);
- **recusa o pedido que mande o laboratório sair à rede** em nome do dev, pela alfândega
  (`hands_customs.py`; ADR-0095): as ferramentas do provedor, o servidor MCP remoto, o conteúdo
  por URL. Recusa e nunca reescreve, e a recusa não conta como chamada nem gasta o teto;
- **conta as ferramentas do provedor** que a resposta declarar (`provider_tools` no evento da
  medida); com nenhuma permitida, uma contagem acima de zero quer dizer que a alfândega falhou, e a
  porta recusa o resto da sessão;
- **grava a fita**, de que os testes respondem, na ordem, sem a API;
- **serve as ferramentas do mundo** no `/mcp` (chamar um robô, anotar), às mãos que as pedem por MCP
  (o Codex), com a mesma chave da sessão (`hands_world_tools.py`; ADR-0093, decisão 18).

Roda dentro do processo de quem a abre, numa porta efêmera de `127.0.0.1`, enquanto a sessão dura.
"""

import asyncio
import contextlib
import json
import secrets
import socket
import time
from collections.abc import AsyncIterator, Callable, Collection, Generator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Protocol, cast

import httpx2
import uvicorn
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route

from campsverso_adapters import hands_customs
from campsverso_adapters.credit import CREDIT, account_of, out_of_credit
from campsverso_adapters.hands_world_tools import mcp_answer
from campsverso_ports import CallMeter, HandsWorld, ModelRequest, ModelResponse, ModelUsage

ANTHROPIC = "https://api.anthropic.com"
MESSAGES = "/v1/messages"
COUNT_TOKENS = "/v1/messages/count_tokens"
# Os cabeçalhos do harness que seguem para o modelo; a chave é a da porta.
FORWARDED = ("anthropic-version", "anthropic-beta", "content-type", "accept")
TIMEOUT_SECONDS = 600.0
MCP_PATH = "/mcp"

type Refuse = Callable[[], str | None]
# O que a porta faz com uma rota: a chamada ao modelo, medida; ou só repassa, sem custo (contar os
# tokens, a lista dos modelos).
type Route_ = Literal["call", "pass"]


def _error(status: int, kind: str, message: str) -> JSONResponse:
    """Um erro no formato da Messages API, que o harness entende e mostra."""
    return JSONResponse(
        {"type": "error", "error": {"type": kind, "message": message}}, status_code=status
    )


def _spent(usage: ModelUsage) -> bool:
    """A resposta já gastou alguma coisa: entrou ou saiu um token."""
    return any(
        (
            usage.input_tokens,
            usage.output_tokens,
            usage.cache_read_input_tokens,
            usage.cache_creation_input_tokens,
        )
    )


class Reader(Protocol):
    """Quem lê uma resposta de um dialeto: em streaming (`feed`, e `finish` no fim) ou inteira
    (`message`). Dá à medida os tokens no sentido da Anthropic (a entrada sem o cache), o modelo, o
    motivo do fim e os blocos."""

    model: str
    stop_reason: str
    request_id: str | None

    def feed(self, chunk: bytes) -> None: ...

    def finish(self) -> None: ...

    def message(self, data: Any) -> None: ...

    @property
    def content(self) -> tuple[dict[str, Any], ...]: ...

    @property
    def tokens(self) -> ModelUsage: ...

    @property
    def provider_tools(self) -> Mapping[str, int]:
        """As ferramentas do provedor que a resposta declarou ter usado, do nome à contagem, só as
        acima de zero (ADR-0095, decisão 3)."""
        ...

    @property
    def complete(self) -> bool: ...


class Dialect(Protocol):
    """A língua de um provedor na porta: as rotas, onde vem a chave da sessão, como vai a de
    verdade, o modelo e o nome dele na tabela de preços, o leitor e o formato do erro.

    `lean`: a fita guarda a resposta magra e a refaz em streaming (a Anthropic, desde o M26); sem
    ele, a fita guarda a resposta como veio e a devolve igual."""

    name: str
    upstream: str
    lean: bool

    def route(self, method: str, path: str) -> Route_ | None: ...

    def session_key(self, request: Request) -> str: ...

    def headers(self, request: Request, key: str) -> dict[str, str]: ...

    def target(self, request: Request) -> str: ...

    def model(self, path: str, body: Mapping[str, Any]) -> str: ...

    def priced(self, model: str) -> str: ...

    def streaming(self, request: Request, body: Mapping[str, Any]) -> bool: ...

    def parts(
        self, body: Mapping[str, Any]
    ) -> tuple[list[Mapping[str, Any]], Any, list[Mapping[str, Any]], int]:
        """As mensagens, o sistema, as ferramentas e o teto de saída, para o evento da medida."""
        ...

    def reader(self) -> Reader: ...

    def error(self, status: int, kind: str, message: str) -> Response: ...

    def stub(self, path: str) -> Response:
        """A resposta de uma rota `pass` na reprodução da fita, sem a API."""
        ...

    def slim(self, text: str) -> str:
        """A resposta como vai para a fita: sem o que o provedor ecoa do pedido e o harness não lê
        (o mesmo texto, nos dialetos que não ecoam nada)."""
        ...

    def forbidden(self, body: Mapping[str, Any], allowed: Collection[str]) -> list[str]:
        """O que o pedido tem de proibido, pela alfândega da língua (ADR-0095); vazio quando
        passa."""
        ...


TOOL_BLOCKS = ("tool_use", "server_tool_use", "mcp_tool_use")


@dataclass(slots=True)
class UsageReader:
    """Lê uma resposta, em streaming ou não: os tokens, o modelo, o motivo do fim e os blocos (o
    texto, o pensamento e as ferramentas usadas), para a medida e para a fita."""

    model: str = ""
    stop_reason: str = ""
    request_id: str | None = None
    usage: dict[str, int] = field(default_factory=dict[str, int])
    blocks: dict[int, dict[str, Any]] = field(default_factory=dict[int, dict[str, Any]])
    provider: dict[str, int] = field(default_factory=dict[str, int])
    _partial: dict[int, list[str]] = field(default_factory=dict[int, list[str]])
    _pending: bytes = b""

    def _take(self, usage: Mapping[str, Any]) -> None:
        for key in (
            "input_tokens",
            "output_tokens",
            "cache_read_input_tokens",
            "cache_creation_input_tokens",
        ):
            value = usage.get(key)
            if isinstance(value, int):
                self.usage[key] = value
        # As ferramentas do servidor (`web_search_requests`, `web_fetch_requests`…), somadas na
        # mensagem toda: o último número vale.
        self.provider.update(hands_customs.counted(usage.get("server_tool_use")))

    def _delta(self, index: int, delta: Mapping[str, Any]) -> None:
        block = self.blocks.get(index)
        if block is None:
            return
        kind = delta.get("type")
        if kind == "text_delta":
            block["text"] = str(block.get("text") or "") + str(delta.get("text") or "")
        elif kind == "input_json_delta" and index in self._partial:
            self._partial[index].append(str(delta.get("partial_json") or ""))
        elif kind == "thinking_delta":
            block["thinking"] = str(block.get("thinking") or "") + str(delta.get("thinking") or "")
        elif kind == "signature_delta":
            block["signature"] = str(block.get("signature") or "") + str(
                delta.get("signature") or ""
            )

    def _close(self, index: int) -> None:
        raw = "".join(self._partial.pop(index, []))
        block = self.blocks.get(index)
        if block is None or block.get("type") not in TOOL_BLOCKS:
            return
        if raw.strip():
            try:
                block["input"] = json.loads(raw)
            except ValueError:
                block["input"] = raw  # o modelo mandou argumentos que não são JSON
        else:
            block.setdefault("input", {})

    def event(self, data: Mapping[str, Any]) -> None:
        kind = data.get("type")
        index = data.get("index")
        if kind == "message_start":
            message = cast(Mapping[str, Any], data.get("message") or {})
            self.model = str(message.get("model") or self.model)
            self.request_id = cast(str | None, message.get("id")) or self.request_id
            self._take(cast(Mapping[str, Any], message.get("usage") or {}))
        elif kind == "message_delta":
            delta = cast(Mapping[str, Any], data.get("delta") or {})
            self.stop_reason = str(delta.get("stop_reason") or self.stop_reason)
            self._take(cast(Mapping[str, Any], data.get("usage") or {}))
        elif kind == "content_block_start" and isinstance(index, int):
            block = dict(cast(Mapping[str, Any], data.get("content_block") or {}))
            self.blocks[index] = block
            if block.get("type") in TOOL_BLOCKS:
                self._partial[index] = []
        elif kind == "content_block_delta" and isinstance(index, int):
            self._delta(index, cast(Mapping[str, Any], data.get("delta") or {}))
        elif kind == "content_block_stop" and isinstance(index, int):
            self._close(index)

    def feed(self, chunk: bytes) -> None:
        """Um pedaço do streaming (SSE): os eventos inteiros são lidos, o resto espera."""
        self._pending += chunk
        *events, self._pending = self._pending.replace(b"\r\n", b"\n").split(b"\n\n")
        for raw in events:
            for line in raw.split(b"\n"):
                if line.startswith(b"data:"):
                    with contextlib.suppress(ValueError):
                        self.event(cast(Mapping[str, Any], json.loads(line[5:].strip())))

    def finish(self) -> None:
        """O fim do streaming: na Messages API, cada evento já foi lido."""

    def message(self, data: Mapping[str, Any]) -> None:
        """Uma resposta inteira, sem streaming."""
        self.model = str(data.get("model") or "")
        self.stop_reason = str(data.get("stop_reason") or "")
        self.request_id = cast(str | None, data.get("id"))
        self._take(cast(Mapping[str, Any], data.get("usage") or {}))
        content = cast(list[Any], data.get("content") or [])
        self.blocks = {
            i: dict(cast(Mapping[str, Any], b))
            for i, b in enumerate(content)
            if isinstance(b, Mapping)
        }

    @property
    def content(self) -> tuple[dict[str, Any], ...]:
        return tuple(self.blocks[i] for i in sorted(self.blocks))

    @property
    def tokens(self) -> ModelUsage:
        return ModelUsage(
            input_tokens=self.usage.get("input_tokens", 0),
            output_tokens=self.usage.get("output_tokens", 0),
            cache_read_input_tokens=self.usage.get("cache_read_input_tokens", 0),
            cache_creation_input_tokens=self.usage.get("cache_creation_input_tokens", 0),
        )

    @property
    def provider_tools(self) -> Mapping[str, int]:
        return dict(self.provider)

    @property
    def complete(self) -> bool:
        return bool(self.stop_reason)

    def as_message(self) -> dict[str, Any]:
        """A resposta inteira, no formato da Messages API sem streaming."""
        return {
            "id": self.request_id,
            "model": self.model,
            "content": [dict(b) for b in self.content],
            "stop_reason": self.stop_reason,
            "usage": dict(self.usage),
        }


def _sse(event: str, data: Mapping[str, Any]) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()


def _opening(block: Mapping[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Como um bloco começa no streaming, e os pedaços que vêm depois."""
    kind = block.get("type")
    if kind == "text":
        return {"type": "text", "text": ""}, [{"type": "text_delta", "text": block.get("text", "")}]
    if kind in TOOL_BLOCKS:
        given = block.get("input")
        raw = given if isinstance(given, str) else json.dumps(given or {}, ensure_ascii=False)
        start: dict[str, Any] = {k: v for k, v in block.items() if k != "input"}
        start["input"] = {}
        return start, [{"type": "input_json_delta", "partial_json": raw}]
    if kind == "thinking":
        deltas = [{"type": "thinking_delta", "thinking": block.get("thinking", "")}]
        if block.get("signature"):
            deltas.append({"type": "signature_delta", "signature": block["signature"]})
        return {"type": "thinking", "thinking": "", "signature": ""}, deltas
    return dict(block), []


def sse_of(message: Mapping[str, Any]) -> bytes:
    """Uma resposta inteira como o streaming da Messages API a mandaria: o modelo falso e a fita
    respondem assim a quem pediu em streaming."""
    usage = dict(cast(Mapping[str, int], message.get("usage") or {}))
    start: dict[str, Any] = {
        "id": message.get("id") or "msg_fita",
        "type": "message",
        "role": "assistant",
        "model": message.get("model") or "",
        "content": [],
        "stop_reason": None,
        "stop_sequence": None,
        "usage": {**usage, "output_tokens": 1},
    }
    out = _sse("message_start", {"type": "message_start", "message": start})
    for index, block in enumerate(cast(list[Mapping[str, Any]], message.get("content") or [])):
        opening, deltas = _opening(block)
        out += _sse(
            "content_block_start",
            {"type": "content_block_start", "index": index, "content_block": opening},
        )
        for delta in deltas:
            out += _sse(
                "content_block_delta",
                {"type": "content_block_delta", "index": index, "delta": delta},
            )
        out += _sse("content_block_stop", {"type": "content_block_stop", "index": index})
    out += _sse(
        "message_delta",
        {
            "type": "message_delta",
            "delta": {"stop_reason": message.get("stop_reason"), "stop_sequence": None},
            "usage": {"output_tokens": usage.get("output_tokens", 0)},
        },
    )
    return out + _sse("message_stop", {"type": "message_stop"})


class AnthropicDialect:
    """A língua da Anthropic (a Messages API), a do Claude Code, desde o M26."""

    name = "anthropic"
    upstream = ANTHROPIC
    lean = True

    def route(self, method: str, path: str) -> Route_ | None:
        if method != "POST":
            return None
        return "call" if path == MESSAGES else "pass" if path == COUNT_TOKENS else None

    def session_key(self, request: Request) -> str:
        given = request.headers.get("x-api-key") or ""
        bearer = request.headers.get("authorization") or ""
        if bearer.lower().startswith("bearer "):
            given = given or bearer[7:]
        return given

    def headers(self, request: Request, key: str) -> dict[str, str]:
        headers = {k: v for k in FORWARDED if (v := request.headers.get(k)) is not None}
        headers["x-api-key"] = key
        return headers

    def target(self, request: Request) -> str:
        query = request.url.query
        return request.url.path + (f"?{query}" if query else "")

    def model(self, path: str, body: Mapping[str, Any]) -> str:
        return str(body.get("model") or "")

    def priced(self, model: str) -> str:
        return model

    def streaming(self, request: Request, body: Mapping[str, Any]) -> bool:
        return bool(body.get("stream"))

    def parts(
        self, body: Mapping[str, Any]
    ) -> tuple[list[Mapping[str, Any]], Any, list[Mapping[str, Any]], int]:
        return (
            cast(list[Mapping[str, Any]], body.get("messages") or []),
            body.get("system"),
            cast(list[Mapping[str, Any]], body.get("tools") or []),
            int(body.get("max_tokens") or 0),
        )

    def reader(self) -> Reader:
        return UsageReader()

    def error(self, status: int, kind: str, message: str) -> Response:
        kinds = {
            "auth": "authentication_error",
            "not_found": "not_found_error",
            "bad_request": "invalid_request_error",
            "refused": "permission_error",
        }
        return _error(status, kinds.get(kind, "api_error"), message)

    def stub(self, path: str) -> Response:
        return JSONResponse({"input_tokens": 0})

    def forbidden(self, body: Mapping[str, Any], allowed: Collection[str]) -> list[str]:
        return hands_customs.anthropic(body, allowed)

    def slim(self, text: str) -> str:
        return text


SPACE = "{espaco}"


def _swap(value: Any, old: Sequence[str], new: str) -> Any:
    if isinstance(value, str):
        for item in old:
            value = value.replace(item, new)
        return value
    if isinstance(value, Mapping):
        return {k: _swap(v, old, new) for k, v in cast(Mapping[str, Any], value).items()}
    if isinstance(value, list):
        return [_swap(v, old, new) for v in cast(list[Any], value)]
    return value


class Tape:
    """A fita da porta: cada chamada ao modelo e a resposta inteira, magra (os blocos, o motivo do
    fim e os tokens), uma por linha.

    O caminho do espaço vira `{espaco}` na gravação e volta, no espaço de agora, na reprodução: a
    fita toca em outra pasta e em outra máquina. No modo `replay`, responde na ordem, pela primeira
    resposta ainda não usada do mesmo caminho e do mesmo tipo (com ferramentas ou sem), de
    preferência do mesmo modelo: as chamadas auxiliares de um harness nunca gastam as respostas das
    principais."""

    def __init__(self, path: Path, mode: str, space: Path | None = None) -> None:
        if mode not in ("record", "replay"):
            raise ValueError(f"modo da fita desconhecido: {mode}")
        self.path = path
        self.mode = mode
        self._space: list[str] = []
        self.at(space)
        self._entries: list[dict[str, Any]] = []
        self._used: set[int] = set()
        if mode == "replay":
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    self._entries.append(cast(dict[str, Any], json.loads(line)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)

    def at(self, space: Path | None) -> Tape:
        """O espaço da sessão de agora. A mesma fita segue de uma sessão para a outra: a segunda
        sessão de uma prova continua de onde a primeira parou."""
        self._space = (
            []
            if space is None
            else sorted({str(space), str(space.resolve())}, key=len, reverse=True)
        )
        return self

    def write(self, path: str, body: Mapping[str, Any], message: Mapping[str, Any]) -> None:
        entry = {
            "path": path,
            "model": str(body.get("model") or ""),
            "tools": bool(body.get("tools")),
            "message": _swap(dict(message), self._space, SPACE),
        }
        with self.path.open("a", encoding="utf-8") as tape:
            tape.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def write_raw(
        self,
        path: str,
        model: str,
        tools: bool,
        raw: bytes,
        *,
        stream: bool,
        slim: Callable[[str], str] | None = None,
    ) -> None:
        """A resposta como veio (o streaming inteiro, ou o JSON), nos dialetos sem a resposta magra
        (ADR-0093), menos o eco do pedido (`slim`): a reprodução a devolve igual, na língua do
        harness."""
        text = raw.decode("utf-8", errors="replace")
        if slim is not None:
            text = slim(text)
        text = _swap(text, self._space, SPACE)
        entry = {"path": path, "model": model, "tools": tools, "stream": stream, "raw": text}
        with self.path.open("a", encoding="utf-8") as tape:
            tape.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def next_entry(self, path: str, model: str, tools: bool) -> dict[str, Any] | None:
        """A próxima entrada gravada, inteira, com o espaço de agora no lugar de `{espaco}`."""
        same_path = [
            i for i, e in enumerate(self._entries) if i not in self._used and e["path"] == path
        ]
        same_kind = [i for i in same_path if bool(self._entries[i].get("tools")) == tools]
        exact = [i for i in same_kind if self._entries[i].get("model") == model]
        chosen = (exact or same_kind or [None])[0]
        if chosen is None:
            return None
        self._used.add(chosen)
        here = self._space[-1] if self._space else SPACE
        return cast(dict[str, Any], _swap(self._entries[chosen], [SPACE], here))

    def next(self, path: str, model: str, tools: bool) -> dict[str, Any] | None:
        """A próxima resposta magra gravada (a Anthropic)."""
        entry = self.next_entry(path, model, tools)
        return None if entry is None else cast(dict[str, Any], entry.get("message"))


type Warn = Callable[[str, Mapping[str, Any]], None]


def network_warnings(gate: HandsGate, warn: Warn) -> str | None:
    """Os avisos da rede fechada no fim de uma sessão (ADR-0095): o que a alfândega recusou
    (`hands.gate_blocked`) e as ferramentas que o laboratório disse ter usado
    (`hands.provider_tool_used`). Devolve o motivo do fim, quando a rede fechada parou a sessão."""
    if gate.blocked:
        warn("hands.gate_blocked", {"blocked": gate.blocked[:5]})
    if gate.provider_used:
        warn("hands.provider_tool_used", {"tools": dict(gate.provider_used)})
    return gate.network_reason()


class _QuietServer(uvicorn.Server):
    """O uvicorn sem mexer nos sinais do processo: quem para a porta é quem a abriu."""

    @contextlib.contextmanager
    def capture_signals(self) -> Generator[None]:
        yield


class HandsGate:
    """A porta de uma sessão. Use com `async with`: `url` e `token` vão para o harness."""

    def __init__(
        self,
        meter: CallMeter,
        *,
        api_key: str,
        harness: str,
        avatar_id: str,
        ticket_id: str,
        refuse: Refuse = lambda: None,
        upstream: str | None = None,
        transport: httpx2.AsyncBaseTransport | None = None,
        tape: Tape | None = None,
        dialect: Dialect | None = None,
        world: HandsWorld | None = None,
        provider_tools: Collection[str] = (),
        port: int = 0,
        advertised: str | None = None,
    ) -> None:
        self._meter = meter
        # No computador do dev (ADR-0096), a porta escuta numa porta fixa por dev, para onde a
        # porteira repassa, e o harness a chama pelo nome de dentro (`advertised`).
        self._port = port
        self._advertised = advertised
        self._world = world
        self._key = api_key
        self._harness = harness
        self._avatar = avatar_id
        self._ticket = ticket_id
        self._refuse = refuse
        self._dialect: Dialect = dialect or AnthropicDialect()
        self._upstream = (upstream or self._dialect.upstream).rstrip("/")
        self._transport = transport
        self._tape = tape
        self.token = f"sessao-{secrets.token_hex(16)}"
        self.url = ""
        self.local_url = ""
        self.calls = 0
        self.refused = 0
        self.cost_usd = 0.0
        # A alfândega (ADR-0095): as ferramentas do provedor permitidas (vazio por padrão: o ponto
        # de encaixe do pesquisador), o que ela recusou e o que o laboratório disse ter usado.
        self._provider_tools = frozenset(provider_tools)
        self.blocked: list[str] = []
        self.provider_used: dict[str, int] = {}
        # A falha do provedor (o M32): o tipo da última resposta de fora que não veio (o 429, o
        # 5xx, a conexão, o tempo), até a próxima que veio. A sessão que acaba nela foi
        # interrompida, e não falhou.
        self.outage: str | None = None
        self._client: httpx2.AsyncClient | None = None
        self._server: _QuietServer | None = None
        self._task: asyncio.Task[None] | None = None

    # ------------------------------------------------------------- o ciclo

    async def __aenter__(self) -> HandsGate:
        self._client = httpx2.AsyncClient(
            base_url=self._upstream, timeout=TIMEOUT_SECONDS, transport=self._transport
        )
        app = Starlette(
            routes=[Route("/{path:path}", self._handle, methods=["GET", "POST", "DELETE"])]
        )
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", self._port))
        port = int(sock.getsockname()[1])
        config = uvicorn.Config(
            app, log_level="warning", access_log=False, lifespan="off", timeout_keep_alive=30
        )
        self._server = _QuietServer(config)
        self._task = asyncio.create_task(self._server.serve(sockets=[sock]))
        while not self._server.started:
            if self._task.done():
                await self._task  # a porta não subiu: o erro aparece aqui
            await asyncio.sleep(0.01)
        self.local_url = f"http://127.0.0.1:{port}"
        self.url = self._advertised or self.local_url
        return self

    async def __aexit__(self, *exc: object) -> None:
        if self._server is not None:
            self._server.should_exit = True
        if self._task is not None:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(self._task, 10)
        if self._client is not None:
            await self._client.aclose()

    # ------------------------------------------------------------- as chamadas

    def _authorized(self, request: Request) -> bool:
        return secrets.compare_digest(self._dialect.session_key(request), self.token)

    async def _mcp(self, request: Request) -> Response:
        """As ferramentas do mundo pelo MCP, com a chave da sessão no `Authorization: Bearer`. Só o
        `POST`: a corrente de eventos (o `GET`) e o fim da sessão (o `DELETE`) não existem aqui."""
        given = request.headers.get("authorization", "")
        bearer = given[7:] if given.lower().startswith("bearer ") else ""
        if not secrets.compare_digest(bearer, self.token):
            return JSONResponse({"error": "chave da sessão inválida"}, status_code=401)
        if request.method != "POST":
            return Response(status_code=405, headers={"Allow": "POST"})
        try:
            body: object = json.loads(await request.body() or b"null")
        except ValueError:
            error = {"code": -32700, "message": "o corpo não é JSON"}
            return JSONResponse({"jsonrpc": "2.0", "id": None, "error": error}, status_code=400)
        assert self._world is not None
        answer = await mcp_answer(self._world, body)
        return Response(status_code=202) if answer is None else JSONResponse(answer)

    async def _handle(self, request: Request) -> Response:
        dialect = self._dialect
        if self._world is not None and request.url.path.rstrip("/") == MCP_PATH:
            return await self._mcp(request)
        if not self._authorized(request):
            return dialect.error(401, "auth", "chave da sessão inválida")
        path = request.url.path
        route = dialect.route(request.method, path)
        if route is None:
            return dialect.error(404, "not_found", f"a porta das mãos não serve {path}")
        raw = await request.body()
        try:
            parsed: object = json.loads(raw or b"{}")
        except ValueError:
            if route == "call":
                return dialect.error(400, "bad_request", "o corpo não é JSON")
            parsed = {}
        body = cast(dict[str, Any], parsed) if isinstance(parsed, dict) else {}
        stop = self._customs(body)
        if stop is not None:
            return stop
        if route == "pass":
            return await self._pass(request, raw)
        model = dialect.priced(dialect.model(path, body))
        try:
            self._meter.assert_priced(model)
        except LookupError as error:
            return dialect.error(400, "bad_request", str(error))
        reason = self._refuse()
        if reason:
            self.refused += 1
            # Um 403 não é repetido pelo harness: a sessão termina com o motivo.
            return dialect.error(403, "refused", f"a porta das mãos recusou: {reason}")
        self.calls += 1
        stream = dialect.streaming(request, body)
        if self._tape is not None and self._tape.mode == "replay":
            return await self._replay(path, model, body, stream)
        if stream:
            return await self._stream(request, raw, body, model)
        return await self._once(request, raw, body, model)

    def _customs(self, body: Mapping[str, Any]) -> Response | None:
        """A alfândega (ADR-0095): recusa o pedido que mande o laboratório sair à rede, e o resto
        da sessão depois que o laboratório disse ter usado uma ferramenta dele. Antes do teto e da
        contagem: a recusa não conta como chamada."""
        if self.provider_used:
            used = ", ".join(sorted(self.provider_used))
            message = f"a porta das mãos parou a sessão: o laboratório usou {used} (ADR-0095)"
            return self._dialect.error(403, "refused", message)
        problems = self._dialect.forbidden(body, self._provider_tools)
        if not problems:
            return None
        self.blocked += [p for p in problems if p not in self.blocked]
        message = f"a porta das mãos recusou: {'; '.join(problems)} (a rede fechada, ADR-0095)"
        return self._dialect.error(403, "refused", message)

    def _seen(self, status: int, content: bytes = b"") -> int:
        """O que a resposta de fora diz da saúde do provedor (o M32), e o status que o harness vê:
        a conta sem crédito (a ADR-0112) chega a ele como 402, que ninguém repete, e não como o
        429 do limite de chamadas."""
        if status == 200:
            self.outage = None
        elif out_of_credit(status, content):
            self.outage = CREDIT
            return 402
        elif status == 429:
            self.outage = "rate_limit"
        elif status >= 500:
            self.outage = "server"
        return status

    @property
    def account(self) -> str | None:
        """De quem é a conta que paga as chamadas desta porta."""
        return account_of(self._upstream)

    def _unreachable(self, error: Exception) -> Response:
        """O provedor não respondeu (o tempo, a conexão): o harness vê um erro de servidor, que ele
        repete como de costume, e a porta guarda a interrupção."""
        timeout = isinstance(error, httpx2.TimeoutException)
        self.outage = "timeout" if timeout else "connection"
        message = f"a porta das mãos não chegou ao provedor: {type(error).__name__}"
        return self._dialect.error(504 if timeout else 502, "server", message)

    def network_reason(self) -> str | None:
        """O motivo do fim da sessão quando a rede fechada a parou; None quando não parou."""
        if self.provider_used:
            return "o laboratório usou ferramentas do provedor"
        if self.blocked:
            return f"a porta recusou {self.blocked[0]}"[:80]
        return None

    async def _pass(self, request: Request, raw: bytes) -> Response:
        """O que não custa nem vira evento (contar os tokens, a lista dos modelos): repassa; na
        fita, a resposta de sempre do dialeto."""
        if self._tape is not None and self._tape.mode == "replay":
            return self._dialect.stub(request.url.path)
        assert self._client is not None
        response = await self._client.request(
            request.method,
            self._dialect.target(request),
            content=raw or None,
            headers=self._dialect.headers(request, self._key),
        )
        return Response(
            response.content,
            status_code=response.status_code,
            media_type=response.headers.get("content-type"),
        )

    async def _once(
        self, request: Request, raw: bytes, body: Mapping[str, Any], model: str
    ) -> Response:
        assert self._client is not None
        started = time.monotonic()
        try:
            response = await self._client.post(
                self._dialect.target(request),
                content=raw,
                headers=self._dialect.headers(request, self._key),
            )
        except httpx2.TransportError as error:
            return self._unreachable(error)
        status = self._seen(response.status_code, response.content)
        if response.status_code == 200:
            reader = self._dialect.reader()
            with contextlib.suppress(ValueError):
                reader.message(response.json())
            await self._measure(body, reader, started, replayed=False, model=model)
            self._record(request.url.path, body, model, reader, response.content, stream=False)
        return Response(
            response.content,
            status_code=status,
            media_type=response.headers.get("content-type"),
        )

    async def _stream(
        self, request: Request, raw: bytes, body: Mapping[str, Any], model: str
    ) -> Response:
        assert self._client is not None
        started = time.monotonic()
        upstream = self._client.build_request(
            "POST",
            self._dialect.target(request),
            content=raw,
            headers=self._dialect.headers(request, self._key),
        )
        try:
            response = await self._client.send(upstream, stream=True)
        except httpx2.TransportError as error:
            return self._unreachable(error)
        if response.status_code != 200:
            content = await response.aread()
            await response.aclose()
            return Response(
                content,
                status_code=self._seen(response.status_code, content),
                media_type=response.headers.get("content-type"),
            )
        self._seen(response.status_code)
        reader = self._dialect.reader()
        path = request.url.path
        media = response.headers.get("content-type") or "text/event-stream"
        seen: list[bytes] = []

        async def relay() -> AsyncIterator[bytes]:
            try:
                async for chunk in response.aiter_raw():
                    reader.feed(chunk)
                    seen.append(chunk)
                    yield chunk
            finally:
                await response.aclose()
                reader.finish()
                # O que passou foi cobrado, mesmo que o harness tenha largado a resposta no meio.
                if _spent(reader.tokens):
                    await self._measure(body, reader, started, replayed=False, model=model)
                    if reader.complete:
                        self._record(path, body, model, reader, b"".join(seen), stream=True)

        return StreamingResponse(relay(), media_type=media)

    async def _replay(
        self, path: str, model: str, body: Mapping[str, Any], stream: bool
    ) -> Response:
        assert self._tape is not None
        dialect = self._dialect
        tools = bool(body.get("tools"))
        if dialect.lean:
            message = self._tape.next(path, model, tools)
            if message is None:
                # Um 400 não é repetido pelo harness: a sessão termina, em vez de esperar a fita.
                return dialect.error(400, "bad_request", "a fita acabou: não há resposta para isto")
            started = time.monotonic()
            reader = UsageReader()
            reader.message(message)
            await self._measure(body, reader, started, replayed=True, model=model)
            if stream:
                return Response(sse_of(message), media_type="text/event-stream")
            whole = {"type": "message", "role": "assistant", "stop_sequence": None, **message}
            return JSONResponse(whole)
        entry = self._tape.next_entry(path, model, tools)
        if entry is None or "raw" not in entry:
            return dialect.error(400, "bad_request", "a fita acabou: não há resposta para isto")
        started = time.monotonic()
        raw = str(entry["raw"]).encode()
        reader = dialect.reader()
        if entry.get("stream"):
            reader.feed(raw)
            reader.finish()
        else:
            with contextlib.suppress(ValueError):
                reader.message(json.loads(raw))
        await self._measure(body, reader, started, replayed=True, model=model)
        media = "text/event-stream" if entry.get("stream") else "application/json"
        return Response(raw, media_type=media)

    def _record(
        self,
        path: str,
        body: Mapping[str, Any],
        model: str,
        reader: Reader,
        raw: bytes,
        *,
        stream: bool,
    ) -> None:
        if self._tape is None or self._tape.mode != "record":
            return
        if self._dialect.lean and isinstance(reader, UsageReader):
            self._tape.write(path, body, reader.as_message())
        else:
            tools = bool(body.get("tools"))
            self._tape.write_raw(path, model, tools, raw, stream=stream, slim=self._dialect.slim)

    async def _measure(
        self,
        body: Mapping[str, Any],
        reader: Reader,
        started: float,
        *,
        replayed: bool,
        model: str,
    ) -> None:
        messages, system, tools, max_tokens = self._dialect.parts(body)
        request = ModelRequest(
            model=model,
            messages=messages,
            system=system,
            tools=tools,
            max_tokens=max_tokens,
            purpose="workshop",
            avatar_id=self._avatar,
            ticket_id=self._ticket,
        )
        response = ModelResponse(
            content=reader.content,
            stop_reason=reader.stop_reason or "unknown",
            usage=reader.tokens,
            model=reader.model or model,
            latency_ms=round((time.monotonic() - started) * 1000),
            request_id=reader.request_id,
            replayed=replayed,
            provider_tools=dict(reader.provider_tools) or None,
        )
        self.cost_usd += await self._meter.observed(request, response, harness=self._harness)
        if reader.provider_tools and not self._provider_tools:
            self.provider_used.update(reader.provider_tools)
