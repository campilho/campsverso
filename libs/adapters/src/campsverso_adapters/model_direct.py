"""Os adaptadores da ModelPort que falam direto com a OpenAI e com o Google, cada um na língua
dele (o M38, a emenda de 22/dez da ADR-0110, decisão 16), por HTTP com o `httpx2`.

Até o M38, os modelos de fora da Anthropic iam pela OpenRouter (ADR-0074, decisão 10). A
OpenRouter fala o formato de chat da OpenAI para todos, mas os laboratórios, direto, pedem outra
coisa (a documentação de 22/dez/2026):

- **A OpenAI** pede a Responses API para os modelos de raciocínio com ferramentas: "Chat
  Completions does not support function calling with GPT-6 Astra or GPT-6.1 Sol"
  (https://developers.openai.com/api/docs/guides/reasoning). Sem guardar nada lá
  (`store: false`), o raciocínio volta cifrado em itens `reasoning`, que voltam na conversa como
  vieram, na mesma ordem, com as chamadas de função e as respostas delas
  (https://developers.openai.com/api/docs/guides/function-calling).
- **O Google** pede, no `generateContent`, que a assinatura do raciocínio (`thoughtSignature`)
  volte exatamente na parte em que veio; sem ela, a chamada de função seguinte é recusada com um
  400 (https://aistudio.google.com/docs/thought-signatures?generate-content=true). As ferramentas
  vão em `functionDeclarations`, com o esquema em `parametersJsonSchema`, e a obrigatória pelo
  `toolConfig.functionCallingConfig.mode: ANY`; o esforço é o `thinkingConfig.thinkingLevel`
  (https://aistudio.google.com/api-reference/generate-content/generate-content).

**A volta, sem mudar nada:** a resposta de cada um vira blocos da Messages API, como na OpenRouter
(o texto e as chamadas, `tool_use`, com os argumentos como o modelo os escreveu), e um bloco
`reasoning` com os itens (`items`, na OpenAI) ou as partes (`parts`, no Google) da resposta
inteira, como vieram. Quando a janela devolve essa resposta, o adaptador manda os itens ou as
partes guardados, e não os remonta dos outros blocos: o raciocínio cifrado e as assinaturas voltam
iguais, byte a byte.

**A ferramenta é obrigatória** quando há ferramentas, como na OpenRouter (o porquê está no
`model_openrouter.py`), e uma por vez. **O custo** não vem na resposta: o medidor usa a tabela do
ambiente, pelo nome do modelo com o prefixo (`openai/gpt-6.3-astra`, `google/gemini-4-neon`).
Os erros e as tentativas seguem os da OpenRouter.
"""

import asyncio
import hashlib
import json
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any, cast

import httpx2

from campsverso_adapters.credit import out_of_credit
from campsverso_ports import (
    ErrorKind,
    ModelCallError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    WallClock,
)

OPENAI_URL = "https://api.openai.com/v1"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_TIMEOUT_SECONDS = 60.0
SECONDS_PER_TOKEN = 0.01  # o mesmo tempo limite crescente dos outros adaptadores
MAX_WAIT_SECONDS = 8.0
ERROR_MARK = "(erro) "
# O esforço da plataforma no nível de raciocínio do Gemini; o `max` é o maior da lista.
THINKING_LEVELS = {
    "low": "LOW",
    "medium": "MEDIUM",
    "high": "HIGH",
    "xhigh": "XHIGH",
    "max": "XHIGH",
}
GEMINI_REFUSALS = ("SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII")
GEMINI_BROKEN = ("MALFORMED_FUNCTION_CALL", "MISSING_THOUGHT_SIGNATURE", "MALFORMED_RESPONSE")

type Sleep = Callable[[float], Awaitable[None]]


class _AttemptError(ModelCallError):
    def __init__(
        self,
        kind: ErrorKind,
        message: str,
        retry_after: float | None = None,
        *,
        credit: bool = False,
    ) -> None:
        super().__init__(kind, message, credit=credit)
        self.retry_after = retry_after


def api_name(model: str) -> str:
    """O nome do modelo na API do laboratório: sem o prefixo da tabela (`openai/`, `google/`)."""
    return model.split("/", 1)[1] if "/" in model else model


def _plain(content: Any) -> str:
    if isinstance(content, str):
        return content
    blocks = cast(Sequence[Mapping[str, Any]], content or ())
    return "".join(str(b.get("text", "")) for b in blocks if b.get("type") == "text")


def _system(request: ModelRequest) -> str:
    system = request.system
    if system is None:
        return ""
    return system if isinstance(system, str) else _plain(system)


def _arguments(block: Mapping[str, Any]) -> str:
    written = block.get("arguments")
    if isinstance(written, str):
        return written
    return json.dumps(block.get("input") or {}, ensure_ascii=False)


def _given(written: str) -> dict[str, Any]:
    try:
        value: Any = json.loads(written) if written.strip() else {}
    except json.JSONDecodeError:
        return {}
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def _saved(blocks: Sequence[Mapping[str, Any]], key: str) -> list[Any] | None:
    """Os itens ou as partes guardados no bloco de raciocínio de uma resposta deste adaptador."""
    for block in blocks:
        if block.get("type") == "reasoning" and isinstance(block.get(key), list):
            return list(cast(list[Any], block[key]))
    return None


def _kind(status: int) -> ErrorKind:
    if status in (401, 402, 403):
        return "auth"
    if status == 408:
        return "timeout"
    if status == 429:
        return "rate_limit"
    if status >= 500:
        return "server"
    return "bad_request"


def _failure(status: int, body: Any, retry_after: str | None) -> _AttemptError:
    found: Mapping[str, Any] = cast(Mapping[str, Any], body) if isinstance(body, dict) else {}
    error = cast(Mapping[str, Any], found.get("error") or {})
    message = str(error.get("message") or f"HTTP {status}")
    wait: float | None = None
    if retry_after is not None:
        try:
            wait = float(retry_after)
        except ValueError:
            wait = None
    credit = out_of_credit(status, found)
    return _AttemptError(_kind(status), message[:1000], wait, credit=credit)


# ----------------------------------------------------------------------------- a OpenAI


def openai_input(request: ModelRequest) -> list[dict[str, Any]]:
    """A conversa em itens da Responses API. As instruções vão numa mensagem `developer` no
    começo, e não em `instructions`: desde o GPT-6.2, o `instructions` vai depois da entrada e
    não entra no cache (https://developers.openai.com/api/docs/guides/prompt-caching)."""
    items: list[dict[str, Any]] = []
    system = _system(request)
    if system:
        items.append({"role": "developer", "content": [{"type": "input_text", "text": system}]})
    for message in request.messages:
        role = str(message["role"])
        content = message.get("content")
        if isinstance(content, str):
            kind = "output_text" if role == "assistant" else "input_text"
            items.append({"role": role, "content": [{"type": kind, "text": content}]})
            continue
        blocks = cast(Sequence[Mapping[str, Any]], content or ())
        if role == "assistant":
            saved = _saved(blocks, "items")
            if saved is not None:
                items.extend(cast(list[dict[str, Any]], saved))  # como vieram (o raciocínio)
                continue
            for block in blocks:
                if block.get("type") == "text":
                    text = str(block.get("text", ""))
                    items.append(
                        {"role": "assistant", "content": [{"type": "output_text", "text": text}]}
                    )
                elif block.get("type") == "tool_use":
                    items.append(
                        {
                            "type": "function_call",
                            "call_id": str(block["id"]),
                            "name": str(block["name"]),
                            "arguments": _arguments(block),
                        }
                    )
                else:
                    raise ValueError(f"o bloco {block.get('type')!r} não tem tradução na OpenAI")
            continue
        parts: list[dict[str, Any]] = []
        for block in blocks:
            if block.get("type") == "tool_result":
                text = _plain(block.get("content", ""))
                items.append(
                    {
                        "type": "function_call_output",
                        "call_id": str(block["tool_use_id"]),
                        "output": f"{ERROR_MARK}{text}" if block.get("is_error") else text,
                    }
                )
            elif block.get("type") == "text":
                parts.append({"type": "input_text", "text": str(block.get("text", ""))})
            else:
                raise ValueError(f"o bloco {block.get('type')!r} não tem tradução na OpenAI")
        if parts:
            items.append({"role": "user", "content": parts})
    return items


def openai_tools(tools: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for tool in tools:
        if "input_schema" not in tool:
            name = tool.get("type") or tool.get("name")
            raise ValueError(f"a ferramenta {name!r} é da Anthropic")
        function: dict[str, Any] = {
            "type": "function",
            "name": str(tool["name"]),
            "parameters": dict(cast(Mapping[str, Any], tool["input_schema"])),
            "strict": bool(tool.get("strict", False)),
        }
        if tool.get("description"):
            function["description"] = str(tool["description"])
        found.append(function)
    return found


def openai_body(request: ModelRequest) -> dict[str, Any]:
    body: dict[str, Any] = {
        "model": api_name(request.model),
        "input": openai_input(request),
        "max_output_tokens": request.max_tokens,
        "store": False,
        "include": ["reasoning.encrypted_content"],
    }
    if request.tools:
        body["tools"] = openai_tools(request.tools)
        body["tool_choice"] = "required"
        body["parallel_tool_calls"] = False  # uma ação por vez (ADR-0059)
    if request.effort is not None:
        body["reasoning"] = {"effort": request.effort}
    return body


def openai_blocks(output: Sequence[Mapping[str, Any]]) -> tuple[list[dict[str, Any]], bool]:
    """Os itens da resposta em blocos, e se o modelo recusou."""
    blocks: list[dict[str, Any]] = [{"type": "reasoning", "items": [dict(i) for i in output]}]
    refused = False
    for item in output:
        kind = item.get("type")
        if kind == "message":
            for part in cast(Sequence[Mapping[str, Any]], item.get("content") or ()):
                if part.get("type") == "output_text" and part.get("text"):
                    blocks.append({"type": "text", "text": str(part["text"])})
                elif part.get("type") == "refusal":
                    refused = True
                    blocks.append({"type": "text", "text": str(part.get("refusal") or "")})
        elif kind == "function_call":
            written = str(item.get("arguments") or "")
            blocks.append(
                {
                    "type": "tool_use",
                    "id": str(item.get("call_id")),
                    "name": str(item.get("name")),
                    "input": _given(written),
                    "arguments": written or "{}",
                }
            )
    return blocks, refused


def openai_usage(raw: Mapping[str, Any]) -> ModelUsage:
    """Os tokens no sentido da Messages API: na OpenAI, o cache está dentro da entrada, e o
    raciocínio, dentro da saída."""
    details = cast(Mapping[str, Any], raw.get("input_tokens_details") or {})
    read = int(details.get("cached_tokens") or 0)
    written = int(details.get("cache_write_tokens") or 0)
    return ModelUsage(
        input_tokens=max(int(raw.get("input_tokens") or 0) - read - written, 0),
        output_tokens=int(raw.get("output_tokens") or 0),
        cache_read_input_tokens=read,
        cache_creation_input_tokens=written,
    )


# ----------------------------------------------------------------------------- o Google


def _call_id(part: Mapping[str, Any], index: int, salt: str) -> str:
    """O id de uma chamada: o que o Gemini deu, ou um nosso, estável para a mesma resposta."""
    given = cast(Mapping[str, Any], part.get("functionCall") or {}).get("id")
    if given:
        return str(given)
    digest = hashlib.sha1(f"{salt}:{index}".encode(), usedforsecurity=False).hexdigest()[:12]
    return f"call_{digest}"


def gemini_contents(request: ModelRequest) -> list[dict[str, Any]]:
    """A conversa em `contents`: o assistente é o `model`, com as partes guardadas como vieram;
    a resposta de uma ferramenta é uma parte `functionResponse` do usuário, com o nome da chamada
    (e o id dela, quando o Gemini deu um)."""
    contents: list[dict[str, Any]] = []
    calls: dict[str, tuple[str, bool]] = {}  # o id do tool_use -> o nome e se o id é do Gemini
    for message in request.messages:
        role = str(message["role"])
        content = message.get("content")
        if isinstance(content, str):
            contents.append(
                {"role": "model" if role == "assistant" else "user", "parts": [{"text": content}]}
            )
            continue
        blocks = cast(Sequence[Mapping[str, Any]], content or ())
        if role == "assistant":
            for block in blocks:
                if block.get("type") == "tool_use":
                    calls[str(block["id"])] = (str(block["name"]), bool(block.get("given_id")))
            saved = _saved(blocks, "parts")
            if saved is not None:
                contents.append({"role": "model", "parts": saved})
                continue
            parts: list[dict[str, Any]] = []
            for block in blocks:
                if block.get("type") == "text":
                    parts.append({"text": str(block.get("text", ""))})
                elif block.get("type") == "tool_use":
                    call = {"name": str(block["name"]), "args": _given(_arguments(block))}
                    parts.append({"functionCall": call})
                else:
                    raise ValueError(f"o bloco {block.get('type')!r} não tem tradução no Gemini")
            contents.append({"role": "model", "parts": parts})
            continue
        parts = []
        for block in blocks:
            if block.get("type") == "tool_result":
                text = _plain(block.get("content", ""))
                use_id = str(block["tool_use_id"])
                name, given = calls.get(use_id, ("", False))
                answer: dict[str, Any] = {
                    "name": name,
                    "response": {"error": text} if block.get("is_error") else {"result": text},
                }
                if given:
                    answer["id"] = use_id
                parts.append({"functionResponse": answer})
            elif block.get("type") == "text":
                parts.append({"text": str(block.get("text", ""))})
            else:
                raise ValueError(f"o bloco {block.get('type')!r} não tem tradução no Gemini")
        if parts:
            contents.append({"role": "user", "parts": parts})
    return contents


def gemini_body(request: ModelRequest) -> dict[str, Any]:
    config: dict[str, Any] = {"maxOutputTokens": request.max_tokens}
    if request.effort is not None:
        config["thinkingConfig"] = {"thinkingLevel": THINKING_LEVELS[request.effort]}
    body: dict[str, Any] = {"contents": gemini_contents(request), "generationConfig": config}
    system = _system(request)
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    if request.tools:
        declarations: list[dict[str, Any]] = []
        for tool in request.tools:
            if "input_schema" not in tool:
                raise ValueError(
                    f"a ferramenta {tool.get('type') or tool.get('name')!r} é da Anthropic"
                )
            declaration: dict[str, Any] = {
                "name": str(tool["name"]),
                "description": str(tool.get("description") or tool["name"]),
                "parametersJsonSchema": dict(cast(Mapping[str, Any], tool["input_schema"])),
            }
            declarations.append(declaration)
        body["tools"] = [{"functionDeclarations": declarations}]
        body["toolConfig"] = {"functionCallingConfig": {"mode": "ANY"}}
    return body


def gemini_blocks(parts: Sequence[Mapping[str, Any]], salt: str) -> list[dict[str, Any]]:
    """As partes da resposta em blocos; as do raciocínio (`thought`) só ficam no bloco guardado."""
    blocks: list[dict[str, Any]] = [{"type": "reasoning", "parts": [dict(p) for p in parts]}]
    for index, part in enumerate(parts):
        if part.get("thought"):
            continue
        if part.get("text"):
            blocks.append({"type": "text", "text": str(part["text"])})
        elif part.get("functionCall") is not None:
            call = cast(Mapping[str, Any], part["functionCall"])
            args = cast(dict[str, Any], call.get("args") or {})
            blocks.append(
                {
                    "type": "tool_use",
                    "id": _call_id(part, index, salt),
                    "name": str(call.get("name")),
                    "input": dict(args),
                    "arguments": json.dumps(args, ensure_ascii=False),
                    "given_id": bool(call.get("id")),
                }
            )
    return blocks


def gemini_usage(raw: Mapping[str, Any]) -> ModelUsage:
    """Os tokens no sentido da Messages API: o cache está dentro do prompt, e o raciocínio é
    cobrado como saída (https://aistudio.google.com/docs/thinking)."""
    read = int(raw.get("cachedContentTokenCount") or 0)
    return ModelUsage(
        input_tokens=max(int(raw.get("promptTokenCount") or 0) - read, 0),
        output_tokens=int(raw.get("candidatesTokenCount") or 0)
        + int(raw.get("thoughtsTokenCount") or 0),
        cache_read_input_tokens=read,
    )


# ----------------------------------------------------------------------------- os adaptadores


class _DirectModel:
    """O que os dois têm em comum: o cliente, a chave, as tentativas e os erros."""

    provider = "direct"

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        clock: WallClock,
        client: httpx2.AsyncClient | None = None,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        max_retries: int = 2,
        max_wait_seconds: float = MAX_WAIT_SECONDS,
        sleep: Sleep = asyncio.sleep,
    ) -> None:
        self._clock = clock
        self._client = client or httpx2.AsyncClient(base_url=base_url, timeout=timeout_seconds)
        self._key = api_key
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._max_wait_seconds = max_wait_seconds
        self._sleep = sleep

    async def aclose(self) -> None:
        await self._client.aclose()

    def timeout_for(self, request: ModelRequest) -> float:
        return max(self._timeout_seconds, request.max_tokens * SECONDS_PER_TOKEN)

    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities(
            tool_use=True, prompt_cache=True, batch=False, max_context_tokens=1_000_000
        )

    async def count_tokens(self, request: ModelRequest) -> int:
        raise ModelCallError(
            "bad_request", f"o adaptador {self.provider} não conta tokens", retryable=False
        )

    def _path(self, request: ModelRequest) -> str:
        raise NotImplementedError

    def _headers(self) -> dict[str, str]:
        raise NotImplementedError

    def _body(self, request: ModelRequest) -> dict[str, Any]:
        raise NotImplementedError

    def body(self, request: ModelRequest) -> dict[str, Any]:
        try:
            return self._body(request)
        except ValueError as error:
            raise ModelCallError("bad_request", str(error), retryable=False) from error

    async def _post(self, request: ModelRequest) -> tuple[Mapping[str, Any], int, float]:
        body = self.body(request)
        if not self._key:
            raise ModelCallError("auth", f"sem a chave de {self.provider}", retryable=False)
        started = self._clock.monotonic()
        for attempt in range(self._max_retries + 1):
            try:
                answer = await self._attempt(self._path(request), body, self.timeout_for(request))
                return answer, attempt + 1, started
            except _AttemptError as failed:
                if not failed.retryable or attempt == self._max_retries:
                    raise ModelCallError(
                        failed.kind, failed.message, credit=failed.credit
                    ) from failed
                wait = failed.retry_after if failed.retry_after is not None else 0.5 * 2**attempt
                await self._sleep(min(wait, self._max_wait_seconds))
        raise AssertionError("o laço sempre volta ou levanta")  # pragma: no cover

    async def _attempt(
        self, path: str, body: Mapping[str, Any], timeout: float
    ) -> Mapping[str, Any]:
        try:
            reply = await self._client.post(
                path, json=body, headers=self._headers(), timeout=timeout
            )
        except httpx2.TimeoutException as error:
            raise _AttemptError("timeout", str(error) or "tempo esgotado") from error
        except httpx2.TransportError as error:
            raise _AttemptError("connection", str(error) or "sem conexão") from error
        try:
            answer: Any = reply.json()
        except ValueError:
            answer = None
        if reply.status_code >= 400:
            raise _failure(reply.status_code, answer, reply.headers.get("retry-after"))
        if not isinstance(answer, dict):
            raise _AttemptError("server", f"resposta sem JSON (HTTP {reply.status_code})")
        return cast(dict[str, Any], answer)

    def _elapsed(self, started: float) -> int:
        return round((self._clock.monotonic() - started) * 1000)


class OpenAIModel(_DirectModel):
    """A OpenAI pela Responses API, sem guardar nada lá (`store: false`)."""

    provider = "openai"

    def _path(self, request: ModelRequest) -> str:
        return "/responses"

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._key}"}

    def _body(self, request: ModelRequest) -> dict[str, Any]:
        return openai_body(request)

    async def complete(self, request: ModelRequest) -> ModelResponse:
        answer, attempts, started = await self._post(request)
        if answer.get("status") == "failed" or answer.get("error"):
            error = cast(Mapping[str, Any], answer.get("error") or {})
            credit = out_of_credit(429, answer)  # o código do erro vem no corpo, num 200
            said = str(error.get("message") or "a resposta falhou")
            raise ModelCallError("server", said, credit=credit)
        output = cast(Sequence[Mapping[str, Any]], answer.get("output") or ())
        content, refused = openai_blocks(output)
        details = cast(Mapping[str, Any], answer.get("incomplete_details") or {})
        if any(b["type"] == "tool_use" for b in content):
            stop = "tool_use"
        elif refused:
            stop = "refusal"
        elif answer.get("status") == "incomplete" and details.get("reason") == "max_output_tokens":
            stop = "max_tokens"
        else:
            stop = "end_turn"
        return ModelResponse(
            content=content,
            stop_reason=stop,
            usage=openai_usage(cast(Mapping[str, Any], answer.get("usage") or {})),
            model=request.model,
            latency_ms=self._elapsed(started),
            request_id=cast(str | None, answer.get("id")),
            served_by=self.provider,
            attempts=attempts,
        )


class GeminiModel(_DirectModel):
    """O Google pelo `generateContent`, com a chave no `x-goog-api-key`."""

    provider = "google"

    def _path(self, request: ModelRequest) -> str:
        return f"/models/{api_name(request.model)}:generateContent"

    def _headers(self) -> dict[str, str]:
        return {"x-goog-api-key": self._key}

    def _body(self, request: ModelRequest) -> dict[str, Any]:
        return gemini_body(request)

    async def complete(self, request: ModelRequest) -> ModelResponse:
        answer, attempts, started = await self._post(request)
        candidates = cast(Sequence[Mapping[str, Any]], answer.get("candidates") or ())
        if not candidates:
            feedback = cast(Mapping[str, Any], answer.get("promptFeedback") or {})
            if feedback.get("blockReason"):
                reason = feedback["blockReason"]
                raise ModelCallError("bad_request", f"pedido bloqueado ({reason})", retryable=False)
            raise ModelCallError("server", "resposta sem candidatos")
        first = candidates[0]
        finish = str(first.get("finishReason") or "STOP")
        if finish in GEMINI_BROKEN:
            raise ModelCallError("server", f"o modelo falhou no meio da geração ({finish})")
        parts = cast(
            Sequence[Mapping[str, Any]],
            cast(Mapping[str, Any], first.get("content") or {}).get("parts") or (),
        )
        salt = str(answer.get("responseId") or self._clock.monotonic())
        content = gemini_blocks(parts, salt)
        if any(b["type"] == "tool_use" for b in content):
            stop = "tool_use"
        elif finish in GEMINI_REFUSALS:
            stop = "refusal"
        elif finish == "MAX_TOKENS":
            stop = "max_tokens"
        else:
            stop = "end_turn"
        return ModelResponse(
            content=content,
            stop_reason=stop,
            usage=gemini_usage(cast(Mapping[str, Any], answer.get("usageMetadata") or {})),
            model=request.model,
            latency_ms=self._elapsed(started),
            request_id=cast(str | None, answer.get("responseId")),
            served_by=self.provider,
            attempts=attempts,
        )
