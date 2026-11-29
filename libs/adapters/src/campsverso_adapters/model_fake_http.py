"""Os modelos falsos por HTTP, para testar um harness de fora sem a API (ADR-0089): o da Messages
API, para o Claude Code, o da Responses API, para o Codex (o ensaio das mãos, ADR-0095), e o do
Gemini, para o Antigravity (ADR-0096).

Responde, na ordem, os passos de um roteiro: cada passo é um texto final ou o uso de uma ferramenta.
As chamadas auxiliares de um harness (sem ferramentas, como dar título a uma conversa) recebem um
texto curto e não gastam o roteiro. Serve em processo, pelo transporte ASGI do `httpx2`, atrás da
porta das mãos: o harness fala com a porta, e a porta, com o falso.
"""

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, cast

import httpx2
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route

from campsverso_adapters.hands_gate import sse_of

USAGE = {
    "input_tokens": 1000,
    "output_tokens": 50,
    "cache_read_input_tokens": 0,
    "cache_creation_input_tokens": 0,
}


def text(value: str) -> dict[str, Any]:
    """Um passo do roteiro: a resposta final, em texto."""
    return {"text": value}


def use(tool: str, **given: Any) -> dict[str, Any]:
    """Um passo do roteiro: o modelo usa uma ferramenta com estes argumentos."""
    return {"tool": tool, "input": given}


def said(value: str, step: Mapping[str, Any]) -> dict[str, Any]:
    """Um passo de ferramenta do roteiro com um texto antes dela, na mesma resposta (o texto entre
    os passos, ADR-0093, decisão 12)."""
    return {**step, "said": value}


@dataclass
class FakeModel:
    """O falso, com o roteiro e o que ele viu: cada pedido, os cabeçalhos e as ferramentas."""

    script: Sequence[Mapping[str, Any]]
    usage: Mapping[str, Any] = field(default_factory=lambda: dict(USAGE))
    seen: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    _next: int = 0

    def _step(self, body: Mapping[str, Any]) -> Mapping[str, Any]:
        if not body.get("tools"):
            return text("ok")
        if self._next >= len(self.script):
            return text("fim do roteiro")
        step = self.script[self._next]
        self._next += 1
        return step

    @property
    def used(self) -> int:
        """Quantos passos do roteiro já foram."""
        return self._next

    async def _messages(self, request: Request) -> Response:
        body = cast(dict[str, Any], json.loads(await request.body() or b"{}"))
        self.seen.append({"path": request.url.path, "headers": dict(request.headers), "body": body})
        if request.url.path.endswith("/count_tokens"):
            return JSONResponse({"input_tokens": 100})
        step = self._step(body)
        if "tool" in step:
            block: dict[str, Any] = {
                "type": "tool_use",
                "id": f"toolu_{len(self.seen):04d}",
                "name": step["tool"],
                "input": step["input"],
            }
            stop = "tool_use"
        else:
            block = {"type": "text", "text": step["text"]}
            stop = "end_turn"
        before = [{"type": "text", "text": str(step["said"])}] if "said" in step else []
        message: dict[str, Any] = {
            "id": f"msg_{len(self.seen):04d}",
            "model": str(body.get("model") or "x"),
            "content": [*before, block],
            "stop_reason": stop,
            "usage": dict(self.usage),
        }
        if body.get("stream"):
            return Response(sse_of(message), media_type="text/event-stream")
        return JSONResponse(
            {"type": "message", "role": "assistant", "stop_sequence": None, **message}
        )

    def app(self) -> Starlette:
        return Starlette(routes=[Route("/v1/{rest:path}", self._messages, methods=["POST"])])

    def transport(self) -> httpx2.ASGITransport:
        """O transporte em processo, para a porta das mãos falar com o falso."""
        return httpx2.ASGITransport(app=self.app())


# ------------------------------------------------------------------ a Responses API (o Codex)

RESPONSES_USAGE = {
    "input_tokens": 1000,
    "input_tokens_details": {"cached_tokens": 0},
    "output_tokens": 50,
    "total_tokens": 1050,
}


def exec_call(number: int, script: str) -> dict[str, Any]:
    """Um item do modo código do Codex 0.171: o JavaScript que chama as ferramentas dele
    (`tools.exec_command`), como o Astra o manda (a fita da comparação de 23/nov)."""
    return {
        "type": "custom_tool_call",
        "id": f"ctc_{number}",
        "call_id": f"call_{number}",
        "name": "exec",
        "input": script,
        "status": "completed",
    }


def final(number: int, value: str) -> dict[str, Any]:
    """Um item de resposta final, em texto."""
    return {
        "type": "message",
        "id": f"msg_{number}",
        "role": "assistant",
        "status": "completed",
        "content": [{"type": "output_text", "text": value, "annotations": []}],
    }


def _sse(*events: Mapping[str, Any]) -> bytes:
    return b"".join(
        f"event: {e['type']}\ndata: {json.dumps(e, ensure_ascii=False)}\n\n".encode()
        for e in events
    )


def responses_stream(number: int, model: str, item: Mapping[str, Any]) -> bytes:
    """Uma resposta da Responses API em streaming, com um item só."""
    base: dict[str, Any] = {"id": f"resp_{number}", "object": "response", "model": model}
    base["output"] = []
    done = {**base, "status": "completed", "output": [item], "usage": dict(RESPONSES_USAGE)}
    return _sse(
        {"type": "response.created", "response": {**base, "status": "in_progress"}},
        {"type": "response.output_item.done", "output_index": 0, "item": item},
        {"type": "response.completed", "response": done},
    )


type ResponsesStep = Callable[[int], Mapping[str, Any]]


@dataclass
class FakeResponses:
    """A OpenAI falsa: grava cada pedido e responde o roteiro, um item por resposta; acabado o
    roteiro, um texto final."""

    script: Sequence[ResponsesStep]
    seen: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    _next: int = 0

    async def _responses(self, request: Request) -> Response:
        body = cast(dict[str, Any], json.loads(await request.body() or b"{}"))
        self.seen.append({"path": request.url.path, "headers": dict(request.headers), "body": body})
        number = len(self.seen)
        if self._next < len(self.script):
            item = self.script[self._next](number)
            self._next += 1
        else:
            item = final(number, "fim do roteiro")
        stream = responses_stream(number, str(body.get("model") or "x"), item)
        return Response(stream, media_type="text/event-stream")

    async def _models(self, request: Request) -> Response:
        return JSONResponse({"object": "list", "data": []})

    @property
    def used(self) -> int:
        return self._next

    def app(self) -> Starlette:
        return Starlette(
            routes=[
                Route("/v1/responses", self._responses, methods=["POST"]),
                Route("/v1/models", self._models, methods=["GET"]),
            ]
        )

    def transport(self) -> httpx2.ASGITransport:
        return httpx2.ASGITransport(app=self.app())


# ------------------------------------------------------------------ o Gemini (o Antigravity)

GEMINI_USAGE = {"promptTokenCount": 1000, "candidatesTokenCount": 50, "totalTokenCount": 1050}


def gemini_text(value: str) -> dict[str, Any]:
    """Um passo do roteiro do Gemini: o texto final."""
    return {"text": value}


def gemini_call(name: str, **args: Any) -> dict[str, Any]:
    """Um passo do roteiro do Gemini: a chamada de uma ferramenta do harness."""
    return {"functionCall": {"name": name, "args": args}}


@dataclass
class FakeGemini:
    """O Gemini falso, para o Antigravity (ADR-0096): grava cada pedido e responde o roteiro, uma
    parte por resposta, no `generateContent` ou no `streamGenerateContent` (com `alt=sse`, um
    pedaço só); acabado o roteiro, um texto final. Um pedido sem ferramentas (um título, um resumo)
    recebe um texto curto e não gasta o roteiro."""

    script: Sequence[Mapping[str, Any]]
    seen: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    _next: int = 0

    async def _generate(self, request: Request) -> Response:
        body = cast(dict[str, Any], json.loads(await request.body() or b"{}"))
        self.seen.append({"path": request.url.path, "headers": dict(request.headers), "body": body})
        model, _, method = request.url.path.rpartition("/")[2].partition(":")
        if method == "countTokens":
            return JSONResponse({"totalTokens": 100})
        if not body.get("tools"):
            part: Mapping[str, Any] = gemini_text("ok")
        elif self._next < len(self.script):
            part = self.script[self._next]
            self._next += 1
        else:
            part = gemini_text("fim do roteiro")
        answer = {
            "candidates": [
                {"content": {"role": "model", "parts": [dict(part)]}, "finishReason": "STOP"}
            ],
            "usageMetadata": dict(GEMINI_USAGE),
            "modelVersion": model or "x",
            "responseId": f"resp_{len(self.seen):04d}",
        }
        if method == "streamGenerateContent":
            data = f"data: {json.dumps(answer)}\r\n\r\n".encode()
            return Response(data, media_type="text/event-stream")
        return JSONResponse(answer)

    @property
    def used(self) -> int:
        return self._next

    def app(self) -> Starlette:
        return Starlette(
            routes=[Route("/{version}/models/{call:path}", self._generate, methods=["POST"])]
        )

    def transport(self) -> httpx2.ASGITransport:
        return httpx2.ASGITransport(app=self.app())
