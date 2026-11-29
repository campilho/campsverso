"""O Gemini falso do ensaio do Antigravity (ADR-0096): o roteiro, um passo por resposta, no
`streamGenerateContent` (SSE) e no `generateContent`; os pedidos sem ferramentas não gastam o
roteiro."""

import json
from typing import Any

import httpx2

from campsverso_adapters.model_fake_http import FakeGemini, gemini_call, gemini_text

TOOLS = [{"functionDeclarations": [{"name": "run_command"}]}]
STREAM = "/v1beta/models/gemini-4-neon:streamGenerateContent?alt=sse"


def _sse(body: bytes) -> dict[str, Any]:
    (line,) = [x for x in body.decode().splitlines() if x.startswith("data: ")]
    return json.loads(line.removeprefix("data: "))


async def test_o_gemini_falso_responde_o_roteiro_e_grava_os_pedidos() -> None:
    fake = FakeGemini([gemini_call("run_command", CommandLine="ls"), gemini_text("Pronto.")])
    async with httpx2.AsyncClient(transport=fake.transport(), base_url="http://falso") as client:
        title = await client.post("/v1beta/models/gemini-4-neon:generateContent", json={})
        first = await client.post(STREAM, json={"tools": TOOLS})
        second = await client.post(STREAM, json={"tools": TOOLS})
        after = await client.post(STREAM, json={"tools": TOOLS})
        counted = await client.post("/v1beta/models/gemini-4-neon:countTokens", json={})
    assert title.json()["candidates"][0]["content"]["parts"] == [{"text": "ok"}]
    call = _sse(first.content)
    assert call["candidates"][0]["content"]["parts"] == [
        {"functionCall": {"name": "run_command", "args": {"CommandLine": "ls"}}}
    ]
    usage = call["usageMetadata"]["promptTokenCount"]
    assert (call["modelVersion"], usage) == ("gemini-4-neon", 1000)
    assert _sse(second.content)["candidates"][0]["content"]["parts"] == [{"text": "Pronto."}]
    assert _sse(after.content)["candidates"][0]["content"]["parts"] == [{"text": "fim do roteiro"}]
    assert counted.json() == {"totalTokens": 100}
    assert (fake.used, len(fake.seen)) == (2, 5)
