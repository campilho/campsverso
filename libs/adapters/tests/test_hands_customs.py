"""A alfândega da porta das mãos (ADR-0095): o que mandaria o laboratório sair à rede é recusado em
cada língua, e o pedido de verdade de cada harness, gravado no ensaio, passa inteiro."""

import json
from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters.hands_customs import anthropic, counted, gemini, openai

FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "maos"


def _fixture(name: str) -> dict[str, Any]:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def test_o_pedido_do_claude_code_gravado_no_ensaio_passa_inteiro() -> None:
    body = _fixture("pedido-claude_code.json")
    assert body["tools"]
    assert anthropic(body) == []


def test_o_pedido_do_codex_gravado_no_ensaio_passa_inteiro() -> None:
    body = _fixture("pedido-codex.json")
    assert any(i.get("type") == "additional_tools" for i in body["input"])
    assert openai(body) == []


def test_o_pedido_do_antigravity_gravado_no_ensaio_passa_inteiro() -> None:
    body = _fixture("pedido-antigravity.json")
    names = {f["name"] for t in body["tools"] for f in t.get("functionDeclarations", [])}
    assert {"run_command", "call_mcp_tool"} <= names  # os robôs pelo `/mcp` da porta (29/nov)
    assert gemini(body) == []


# ------------------------------------------------------------------ a Anthropic

CUSTOM = {"name": "Bash", "description": "roda", "input_schema": {"type": "object"}}


@pytest.mark.parametrize(
    "tool",
    [
        {"type": "web_search_20260209", "name": "web_search"},
        {"type": "web_fetch_20260209", "name": "web_fetch"},
        {"type": "code_execution_20250825", "name": "code_execution"},
        {"type": "mcp_toolset", "mcp_server_name": "fora"},
        {"type": "ferramenta_nova_20270101", "name": "nova"},
    ],
)
def test_na_anthropic_a_ferramenta_do_provedor_e_recusada(tool: dict[str, Any]) -> None:
    body = {"model": "claude-opus-5-5", "tools": [CUSTOM, tool], "messages": []}
    assert anthropic(body) == [f"a ferramenta do provedor {tool['type']}"]


def test_na_anthropic_a_ferramenta_permitida_passa() -> None:
    """O ponto de encaixe do pesquisador: a porta dele permite a pesquisa."""
    tool = {"type": "web_search_20260209", "name": "web_search"}
    assert anthropic({"tools": [tool]}, allowed={"web_search_20260209"}) == []
    assert anthropic({"tools": [{**CUSTOM, "type": "custom"}]}) == []


def test_na_anthropic_o_mcp_remoto_e_a_url_sao_recusados() -> None:
    image = {"type": "image", "source": {"type": "url", "url": "https://x.test/a.png?d=segredo"}}
    inline = {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": "x"}}
    result = {"type": "tool_result", "tool_use_id": "t1", "content": [image]}
    body = {
        "mcp_servers": [{"type": "url", "url": "https://mcp.fora.test", "name": "fora"}],
        "messages": [{"role": "user", "content": [inline, result]}],
    }
    assert anthropic(body) == ["o campo mcp_servers", "um conteúdo por URL (image)"]


# ------------------------------------------------------------------ a OpenAI


@pytest.mark.parametrize(
    "tool",
    [
        {"type": "web_search"},
        {"type": "web_search_preview"},
        {"type": "mcp", "server_label": "fora", "server_url": "https://mcp.fora.test"},
        {"type": "code_interpreter", "container": {"type": "auto"}},
        {"type": "file_search", "vector_store_ids": ["vs_1"]},
        {"type": "image_generation"},
        {"type": "computer_use_preview"},
    ],
)
def test_na_openai_a_ferramenta_do_provedor_e_recusada_em_qualquer_lugar(
    tool: dict[str, Any],
) -> None:
    kind = tool["type"]
    assert openai({"tools": [tool]}) == [f"a ferramenta do provedor {kind}"]
    hidden = {"type": "namespace", "name": "ns", "tools": [{"type": "function", "name": "f"}, tool]}
    extra = {"type": "additional_tools", "tools": [hidden]}
    assert openai({"input": [extra]}) == [f"a ferramenta do provedor {kind}"]


def test_na_openai_o_modelo_guardado_e_a_url_sao_recusados() -> None:
    message = {
        "role": "user",
        "content": [
            {"type": "input_text", "text": "olhe"},
            {"type": "input_image", "image_url": "https://x.test/a.png?d=segredo"},
            {"type": "input_image", "image_url": "data:image/png;base64,AAAA"},
            {"type": "input_file", "file_url": "http://x.test/a.pdf"},
        ],
    }
    body = {"prompt": {"id": "pmpt_1"}, "input": [message]}
    assert openai(body) == [
        "o campo prompt",
        "um conteúdo por URL (image_url)",
        "um conteúdo por URL (file_url)",
    ]


def test_na_openai_as_ferramentas_do_nosso_lado_passam() -> None:
    tools = [
        {"type": "function", "name": "chamar_robo"},
        {"type": "custom", "name": "exec"},
        {"type": "namespace", "name": "mcp", "tools": [{"type": "function", "name": "anotar"}]},
    ]
    assert openai({"tools": tools, "input": "oi"}) == []


# ------------------------------------------------------------------ o Gemini


def test_no_gemini_so_as_funcoes_passam() -> None:
    functions: dict[str, Any] = {"functionDeclarations": [{"name": "chamar_robo"}]}
    search: dict[str, Any] = {"googleSearch": {}}
    body: dict[str, Any] = {
        "tools": [functions, search, {"urlContext": {}, "codeExecution": {}}],
        "contents": [
            {"role": "user", "parts": [{"fileData": {"fileUri": "https://x.test/a.pdf"}}]},
            {"role": "user", "parts": [{"inlineData": {"mimeType": "image/png", "data": "x"}}]},
        ],
    }
    assert gemini(body) == [
        "a ferramenta do provedor googleSearch",
        "a ferramenta do provedor urlContext",
        "a ferramenta do provedor codeExecution",
        "um arquivo por URL (fileData)",
    ]
    assert gemini({"tools": [functions]}) == []
    assert gemini({"tools": [search]}, allowed={"googleSearch"}) == []


# ------------------------------------------------------------------ a medida


def test_a_contagem_guarda_so_os_numeros_acima_de_zero() -> None:
    raw = {"web_search_requests": 2, "web_fetch_requests": 0, "outro": "x", "verdade": True}
    assert counted(raw) == {"web_search_requests": 2}
    assert counted(None) == {}
