"""A OpenAI e o Google direto, sem rede: um transporte HTTP falso (o M38, a emenda de 22/dez da
ADR-0110, decisão 16). O que importa: a conversa vai na língua de cada um, o raciocínio cifrado e
as assinaturas voltam iguais, e o mundo escolhe quem vai direto."""

import json
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import httpx2
import pytest

from campsverso_adapters import (
    FakeWallClock,
    OpenRouterModel,
    direct_upstreams,
    for_world,
    key_variable,
    load_env,
    load_world,
    model_port,
    provider_of,
)
from campsverso_adapters.model_direct import GeminiModel, OpenAIModel
from campsverso_ports import ModelCallError, ModelRequest

REPO = Path(__file__).resolve().parents[3]
ASTRA = "openai/gpt-6.3-astra"
NEON = "google/gemini-4-neon"
TOOL: dict[str, Any] = {
    "name": "propose",
    "description": "Propõe a próxima ação.",
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {"action": {"type": "string"}},
        "required": ["action"],
        "additionalProperties": False,
    },
}

type Handler = Callable[[httpx2.Request], httpx2.Response]


def _client(handler: Handler, base: str) -> httpx2.AsyncClient:
    return httpx2.AsyncClient(base_url=base, transport=httpx2.MockTransport(handler))


def _openai(handler: Handler, waits: list[float] | None = None) -> OpenAIModel:
    async def sleep(seconds: float) -> None:
        if waits is not None:
            waits.append(seconds)

    return OpenAIModel(
        base_url="https://openai.test/v1",
        api_key="chave-openai",
        clock=FakeWallClock(),
        client=_client(handler, "https://openai.test/v1"),
        sleep=sleep,
    )


def _gemini(handler: Handler) -> GeminiModel:
    return GeminiModel(
        base_url="https://gemini.test/v1beta",
        api_key="chave-gemini",
        clock=FakeWallClock(),
        client=_client(handler, "https://gemini.test/v1beta"),
    )


def _request(model: str, **overrides: Any) -> ModelRequest:
    fields: dict[str, Any] = {
        "model": model,
        "system": [{"type": "text", "text": "Você é o Rafael.", "cache_control": {"type": "x"}}],
        "messages": [{"role": "user", "content": "O que fazer agora?"}],
        "tools": [TOOL],
        "effort": "high",
        "max_tokens": 512,
    }
    fields.update(overrides)
    return ModelRequest(**fields)


REASONING: dict[str, Any] = {
    "id": "rs_1",
    "type": "reasoning",
    "summary": [],
    "encrypted_content": "gAAAAcifrado",
}
CALL = {
    "id": "fc_1",
    "type": "function_call",
    "call_id": "call_1",
    "name": "propose",
    "arguments": '{"action":"regar"}',
    "status": "completed",
}


def _openai_answer(**overrides: Any) -> dict[str, Any]:
    answer: dict[str, Any] = {
        "id": "resp_1",
        "status": "completed",
        "output": [
            REASONING,
            {
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "status": "completed",
                "content": [{"type": "output_text", "text": "Vou regar.", "annotations": []}],
            },
            CALL,
        ],
        "usage": {
            "input_tokens": 1000,
            "input_tokens_details": {"cached_tokens": 600, "cache_write_tokens": 100},
            "output_tokens": 80,
            "output_tokens_details": {"reasoning_tokens": 50},
        },
    }
    answer.update(overrides)
    return answer


async def test_a_openai_recebe_a_responses_api_e_o_raciocinio_volta_igual() -> None:
    sent: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return httpx2.Response(200, json=_openai_answer())

    model = _openai(handler)
    response = await model.complete(_request(ASTRA))
    body = json.loads(sent[0].content)
    assert sent[0].url.path == "/v1/responses"
    assert sent[0].headers["authorization"] == "Bearer chave-openai"
    assert body["model"] == "gpt-6.3-astra"  # sem o prefixo da tabela de preços
    assert body["store"] is False
    assert body["include"] == ["reasoning.encrypted_content"]
    assert body["reasoning"] == {"effort": "high"}
    assert body["tool_choice"] == "required"
    assert body["parallel_tool_calls"] is False
    assert body["max_output_tokens"] == 512
    assert body["tools"] == [
        {
            "type": "function",
            "name": "propose",
            "parameters": TOOL["input_schema"],
            "strict": True,
            "description": "Propõe a próxima ação.",
        }
    ]
    # As instruções numa mensagem `developer` no começo, que entra no cache.
    assert body["input"][0] == {
        "role": "developer",
        "content": [{"type": "input_text", "text": "Você é o Rafael."}],
    }
    assert body["input"][1] == {
        "role": "user",
        "content": [{"type": "input_text", "text": "O que fazer agora?"}],
    }
    assert response.stop_reason == "tool_use"
    assert response.served_by == "openai"
    assert response.model == ASTRA
    kinds = [b["type"] for b in response.content]
    assert kinds == ["reasoning", "text", "tool_use"]
    use = response.content[2]
    assert use["id"] == "call_1"
    assert use["input"] == {"action": "regar"}
    assert use["arguments"] == '{"action":"regar"}'
    # Os tokens no sentido da Anthropic: a entrada sem o cache lido nem o gravado.
    assert response.usage.input_tokens == 300
    assert response.usage.cache_read_input_tokens == 600
    assert response.usage.cache_creation_input_tokens == 100
    assert response.usage.output_tokens == 80
    assert response.usage.cost_usd is None  # o medidor usa a tabela

    # A vez seguinte: a resposta volta como veio, e o resultado da ferramenta vem depois.
    second = _request(
        ASTRA,
        messages=[
            {"role": "user", "content": "O que fazer agora?"},
            {"role": "assistant", "content": response.content},
            {
                "role": "user",
                "content": [
                    {"type": "tool_result", "tool_use_id": "call_1", "content": "regado"},
                    {"type": "text", "text": "E agora?"},
                ],
            },
        ],
    )
    await model.complete(second)
    items = json.loads(sent[1].content)["input"]
    assert items[2:5] == _openai_answer()["output"]  # o raciocínio cifrado, byte a byte
    assert items[5] == {"type": "function_call_output", "call_id": "call_1", "output": "regado"}
    assert items[6] == {"role": "user", "content": [{"type": "input_text", "text": "E agora?"}]}


def test_a_openai_remonta_uma_resposta_de_fora_e_marca_o_erro() -> None:
    """Uma conversa que não veio da OpenAI (a fita de outro modelo): o texto e as chamadas viram
    itens; o resultado com erro leva a marca."""
    model = _openai(lambda r: httpx2.Response(500))
    body = model.body(
        _request(
            ASTRA,
            system=None,
            effort=None,
            messages=[
                {"role": "user", "content": "Oi"},
                {
                    "role": "assistant",
                    "content": [
                        {"type": "text", "text": "Vou ver."},
                        {"type": "tool_use", "id": "t1", "name": "propose", "input": {"a": 1}},
                    ],
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "t1",
                            "content": "x",
                            "is_error": True,
                        }
                    ],
                },
            ],
        )
    )
    assert "reasoning" not in body
    assert body["input"] == [
        {"role": "user", "content": [{"type": "input_text", "text": "Oi"}]},
        {"role": "assistant", "content": [{"type": "output_text", "text": "Vou ver."}]},
        {"type": "function_call", "call_id": "t1", "name": "propose", "arguments": '{"a": 1}'},
        {"type": "function_call_output", "call_id": "t1", "output": "(erro) x"},
    ]


async def test_a_openai_diz_o_limite_a_recusa_e_repete_o_429() -> None:
    answers = [
        httpx2.Response(429, json={"error": {"message": "devagar"}}, headers={"retry-after": "2"}),
        httpx2.Response(
            200,
            json=_openai_answer(
                status="incomplete",
                incomplete_details={"reason": "max_output_tokens"},
                output=[REASONING],
            ),
        ),
    ]
    waits: list[float] = []
    model = _openai(lambda r: answers.pop(0), waits)
    response = await model.complete(_request(ASTRA))
    assert response.stop_reason == "max_tokens"
    assert response.attempts == 2
    assert waits == [2.0]

    refusal = {
        "id": "msg_2",
        "type": "message",
        "role": "assistant",
        "content": [{"type": "refusal", "refusal": "Não posso."}],
    }
    model = _openai(lambda r: httpx2.Response(200, json=_openai_answer(output=[refusal])))
    assert (await model.complete(_request(ASTRA))).stop_reason == "refusal"

    model = _openai(lambda r: httpx2.Response(401, json={"error": {"message": "chave"}}))
    with pytest.raises(ModelCallError) as caught:
        await model.complete(_request(ASTRA))
    assert caught.value.kind == "auth"
    assert not caught.value.retryable


THOUGHT = {"text": "Pensando no canteiro.", "thought": True}
SIGNED_CALL = {
    "functionCall": {"name": "propose", "args": {"action": "regar"}},
    "thoughtSignature": "assinatura-cifrada",
}


def _gemini_answer(parts: list[dict[str, Any]], finish: str = "STOP") -> dict[str, Any]:
    return {
        "responseId": "r-1",
        "candidates": [
            {"content": {"role": "model", "parts": parts}, "finishReason": finish, "index": 0}
        ],
        "usageMetadata": {
            "promptTokenCount": 5000,
            "cachedContentTokenCount": 4096,
            "candidatesTokenCount": 30,
            "thoughtsTokenCount": 70,
            "totalTokenCount": 5100,
        },
    }


async def test_o_google_recebe_o_generatecontent_e_a_assinatura_volta_igual() -> None:
    sent: list[httpx2.Request] = []

    def handler(request: httpx2.Request) -> httpx2.Response:
        sent.append(request)
        return httpx2.Response(200, json=_gemini_answer([THOUGHT, SIGNED_CALL]))

    model = _gemini(handler)
    response = await model.complete(_request(NEON, effort="xhigh"))
    body = json.loads(sent[0].content)
    assert sent[0].url.path == "/v1beta/models/gemini-4-neon:generateContent"
    assert sent[0].headers["x-goog-api-key"] == "chave-gemini"
    assert body["systemInstruction"] == {"parts": [{"text": "Você é o Rafael."}]}
    assert body["contents"] == [{"role": "user", "parts": [{"text": "O que fazer agora?"}]}]
    assert body["generationConfig"] == {
        "maxOutputTokens": 512,
        "thinkingConfig": {"thinkingLevel": "XHIGH"},
    }
    assert body["tools"] == [
        {
            "functionDeclarations": [
                {
                    "name": "propose",
                    "description": "Propõe a próxima ação.",
                    "parametersJsonSchema": TOOL["input_schema"],
                }
            ]
        }
    ]
    assert body["toolConfig"] == {"functionCallingConfig": {"mode": "ANY"}}
    assert response.stop_reason == "tool_use"
    assert response.served_by == "google"
    assert [b["type"] for b in response.content] == ["reasoning", "tool_use"]  # o pensamento não
    use = response.content[1]
    assert use["name"] == "propose"
    assert use["input"] == {"action": "regar"}
    assert use["id"].startswith("call_")
    # O cache dentro do prompt; o pensamento cobrado como saída.
    assert response.usage.input_tokens == 904
    assert response.usage.cache_read_input_tokens == 4096
    assert response.usage.output_tokens == 100

    await model.complete(
        _request(
            NEON,
            messages=[
                {"role": "user", "content": "O que fazer agora?"},
                {"role": "assistant", "content": response.content},
                {
                    "role": "user",
                    "content": [{"type": "tool_result", "tool_use_id": use["id"], "content": "ok"}],
                },
            ],
        )
    )
    contents = json.loads(sent[1].content)["contents"]
    assert contents[1] == {"role": "model", "parts": [THOUGHT, SIGNED_CALL]}  # iguais
    # Sem id do Gemini, a resposta vai só com o nome da chamada.
    assert contents[2] == {
        "role": "user",
        "parts": [{"functionResponse": {"name": "propose", "response": {"result": "ok"}}}],
    }


async def test_o_google_devolve_o_id_que_deu_e_conta_as_falhas() -> None:
    given: dict[str, Any] = {"functionCall": {"id": "g-7", "name": "propose", "args": {}}}
    model = _gemini(lambda r: httpx2.Response(200, json=_gemini_answer([given])))
    response = await model.complete(_request(NEON))
    use = response.content[1]
    assert use["id"] == "g-7"
    body = model.body(
        _request(
            NEON,
            messages=[
                {"role": "assistant", "content": response.content},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "tool_result",
                            "tool_use_id": "g-7",
                            "content": "x",
                            "is_error": True,
                        }
                    ],
                },
            ],
        )
    )
    assert body["contents"][1]["parts"] == [
        {"functionResponse": {"name": "propose", "response": {"error": "x"}, "id": "g-7"}}
    ]

    text = _gemini_answer([{"text": "Pronto."}], finish="MAX_TOKENS")
    model = _gemini(lambda r: httpx2.Response(200, json=text))
    assert (await model.complete(_request(NEON))).stop_reason == "max_tokens"

    broken = _gemini_answer([], finish="MALFORMED_FUNCTION_CALL")
    model = _gemini(lambda r: httpx2.Response(200, json=broken))
    with pytest.raises(ModelCallError, match="MALFORMED_FUNCTION_CALL") as caught:
        await model.complete(_request(NEON))
    assert caught.value.retryable

    blocked = {"promptFeedback": {"blockReason": "SAFETY"}}
    model = _gemini(lambda r: httpx2.Response(200, json=blocked))
    with pytest.raises(ModelCallError, match="bloqueado") as caught:
        await model.complete(_request(NEON))
    assert not caught.value.retryable


def test_o_direto_passa_por_cima_da_openrouter(monkeypatch: pytest.MonkeyPatch) -> None:
    routes = {ASTRA: "openai", NEON: "google-ai-studio"}
    direct = {ASTRA: "openai", NEON: "google", "deepseek-flash": "deepseek"}
    clock = FakeWallClock()
    assert isinstance(model_port(ASTRA, routes=routes, clock=clock), OpenRouterModel)
    assert isinstance(model_port(ASTRA, routes=routes, clock=clock, direct=direct), OpenAIModel)
    assert isinstance(model_port(NEON, routes=routes, clock=clock, direct=direct), GeminiModel)
    assert provider_of(ASTRA, routes, direct) == "openai"
    assert key_variable(ASTRA, routes, direct) == "OPENAI_API_KEY"
    assert key_variable(NEON, routes, direct) == "GEMINI_API_KEY"
    assert key_variable(ASTRA, routes) == "OPENROUTER_API_KEY"
    # As mãos do Claude Code só recebem quem fala a língua da Anthropic.
    for variable in ("OPENAI_API_KEY", "GEMINI_API_KEY", "DEEPSEEK_API_KEY"):
        monkeypatch.setenv(variable, "chave")
    assert list(direct_upstreams(direct)) == ["deepseek-flash"]


def test_o_mundo_escolhe_quem_vai_direto(tmp_path: Path) -> None:
    source = REPO / "config" / "worlds" / "office-campsverso-06.yaml"
    world_file = tmp_path / "mundo.yaml"
    world_file.write_text(
        source.read_text(encoding="utf-8")
        + "\ndireto:\n  openai/gpt-6.3-astra: openai\n  google/gemini-4-neon: google\n",
        encoding="utf-8",
    )
    world = load_world(world_file, REPO)
    assert world.direct == {ASTRA: "openai", NEON: "google"}
    env = load_env(REPO / "config" / "env" / "local.yaml", REPO)
    merged = for_world(env, world)
    assert merged.direct[ASTRA] == "openai"
    assert merged.direct["deepseek-flash"] == "deepseek"  # o do ambiente continua
    assert provider_of(ASTRA, merged.routes, merged.direct) == "openai"
    assert for_world(env, replace(world, direct={})) is env


async def test_a_conta_sem_credito_falha_na_primeira_e_diz_que_e_ela() -> None:
    """A ADR-0112: o 429 do teto de gasto não é o limite de chamadas, e não se repete."""
    body = {"error": {"type": "insufficient_quota", "code": "insufficient_quota", "message": "x"}}
    waits: list[float] = []
    model = _openai(lambda r: httpx2.Response(429, json=body), waits)
    with pytest.raises(ModelCallError) as caught:
        await model.complete(_request(ASTRA))
    found = caught.value
    assert (found.kind, found.credit, found.retryable, waits) == ("rate_limit", True, False, [])
