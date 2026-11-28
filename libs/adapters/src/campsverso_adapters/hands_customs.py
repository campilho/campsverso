"""A alfândega da porta das mãos (ADR-0095, decisões 1 e 2): o que, num pedido de um harness,
mandaria o laboratório sair à rede em nome do dev.

A ADR-0089 diz que as mãos trabalham sem a web. Até 28/nov isso valia por omissão: a porta conferia
a rota e os cabeçalhos e repassava o corpo como veio. Um comando do dev pode chamar a porta direto,
com a chave da sessão, e pedir ao laboratório uma pesquisa, uma página ou um servidor MCP remoto.

Cada língua tem uma função pura que diz o que um pedido tem de proibido, em frases curtas:
- **as ferramentas, por lista fechada:** passa só o que roda do nosso lado (as ferramentas do
  harness e as do mundo). Um tipo desconhecido é recusado, com o nome dele;
- **os campos de topo e o conteúdo por URL, por lista de negação:** o servidor MCP remoto, o modelo
  guardado no laboratório, a imagem ou o arquivo por endereço `http(s)`. O conteúdo embutido
  (`base64`, `data:`) passa: ele não sai daqui.

A porta recusa e nunca reescreve: o corpo segue fiel, e a fita também. O ponto de encaixe do
pesquisador (o plano dele) é o `allowed`: as ferramentas do provedor permitidas, vazio por padrão.

As listas vêm da documentação de cada API e do que o ensaio viu cada harness mandar
(`make ensaio-maos`). A cada troca de versão de um harness, o ensaio roda de novo.
"""

from collections.abc import Collection, Iterator, Mapping
from typing import Any, cast

# Os campos de topo que mandam o laboratório sair à rede ou trazem ferramentas guardadas lá.
ANTHROPIC_TOP = ("mcp_servers", "container")  # o conector MCP remoto; o contêiner com skills
OPENAI_TOP = ("prompt",)  # um modelo de pedido guardado na OpenAI, que pode trazer ferramentas
GEMINI_TOP = ("cachedContent",)  # um conteúdo guardado no Google, que pode trazer ferramentas

# As ferramentas que rodam do nosso lado.
OPENAI_TOOLS = ("function", "custom")  # e o `namespace`, aberto por dentro
GEMINI_TOOL_KEYS = ("functionDeclarations", "function_declarations")

WEB = ("http://", "https://")


def _web(value: object) -> bool:
    return isinstance(value, str) and value.strip().lower().startswith(WEB)


def walk(value: object) -> Iterator[Mapping[str, Any]]:
    """Todos os objetos dentro de um valor, em profundidade: o conteúdo aninhado (o resultado de
    uma ferramenta com uma imagem dentro) também é conferido."""
    if isinstance(value, Mapping):
        item = cast(Mapping[str, Any], value)
        yield item
        for inner in item.values():
            yield from walk(inner)
    elif isinstance(value, list):
        for inner in cast(list[Any], value):
            yield from walk(inner)


def _top(body: Mapping[str, Any], fields: Collection[str]) -> list[str]:
    return [f"o campo {name}" for name in fields if body.get(name) not in (None, [], {}, "")]


def _list(value: object) -> list[Any]:
    return cast(list[Any], value) if isinstance(value, list) else []


# ------------------------------------------------------------------ a Anthropic


def anthropic(body: Mapping[str, Any], allowed: Collection[str] = ()) -> list[str]:
    """A Messages API: as ferramentas sem tipo, ou `custom`, passam; as do servidor (`web_search_*`,
    `web_fetch_*`, `code_execution_*`, `mcp_toolset`…) só se permitidas. O conector MCP no topo e a
    imagem ou o documento com `source.type: "url"` nunca."""
    found = _top(body, ANTHROPIC_TOP)
    for raw in _list(body.get("tools")):
        if not isinstance(raw, Mapping):
            continue
        kind = cast(Mapping[str, Any], raw).get("type")
        if kind in (None, "custom") or kind in allowed:
            continue
        found.append(f"a ferramenta do provedor {kind}")
    for item in walk(body.get("messages")):
        source = item.get("source")
        if isinstance(source, Mapping) and cast(Mapping[str, Any], source).get("type") == "url":
            found.append(f"um conteúdo por URL ({item.get('type') or 'sem tipo'})")
    return found


# ------------------------------------------------------------------ a OpenAI (Responses)


def _openai_tool(raw: object, allowed: Collection[str], found: list[str]) -> None:
    if not isinstance(raw, Mapping):
        return
    tool = cast(Mapping[str, Any], raw)
    kind = tool.get("type")
    if kind == "namespace":
        for inner in _list(tool.get("tools")):
            _openai_tool(inner, allowed, found)
    elif kind not in OPENAI_TOOLS and kind not in allowed:
        found.append(f"a ferramenta do provedor {kind or 'sem tipo'}")


def openai(body: Mapping[str, Any], allowed: Collection[str] = ()) -> list[str]:
    """A Responses API: as ferramentas `function`, `custom` e `namespace`, no `tools` e nos itens
    `additional_tools` da entrada (onde o Codex 0.171 as manda); as do provedor (`web_search*`,
    `mcp`, `code_interpreter`, `file_search`, `image_generation`, `computer_use*`…) só se
    permitidas. O modelo guardado (`prompt`) e a imagem ou o arquivo por `http(s)` nunca."""
    found = _top(body, OPENAI_TOP)
    for raw in _list(body.get("tools")):
        _openai_tool(raw, allowed, found)
    given = body.get("input")
    for item in walk(given):
        if item.get("type") == "additional_tools":
            for raw in _list(item.get("tools")):
                _openai_tool(raw, allowed, found)
        for key in ("image_url", "file_url"):
            value = item.get(key)
            if isinstance(value, Mapping):  # a forma do chat: {"url": ...}
                value = cast(Mapping[str, Any], value).get("url")
            if _web(value):
                found.append(f"um conteúdo por URL ({key})")
    return found


# ------------------------------------------------------------------ o Gemini


def gemini(body: Mapping[str, Any], allowed: Collection[str] = ()) -> list[str]:
    """O `generateContent`: a entrada de `tools` só com `functionDeclarations` passa; as outras
    (`googleSearch`, `urlContext`, `codeExecution`, `googleSearchRetrieval`…) só se permitidas.
    O arquivo por `http(s)` (`fileData.fileUri`) nunca."""
    found = _top(body, GEMINI_TOP)
    for raw in _list(body.get("tools")):
        if not isinstance(raw, Mapping):
            continue
        extra = [k for k in cast(Mapping[str, Any], raw) if k not in GEMINI_TOOL_KEYS]
        found += [f"a ferramenta do provedor {k}" for k in extra if k not in allowed]
    for item in walk(body.get("contents")):
        for key in ("fileData", "file_data"):
            data = item.get(key)
            if isinstance(data, Mapping):
                uri = cast(Mapping[str, Any], data)
                if _web(uri.get("fileUri") or uri.get("file_uri")):
                    found.append("um arquivo por URL (fileData)")
    return found


# ------------------------------------------------------------------ a medida (ADR-0095, decisão 3)


def counted(raw: object) -> dict[str, int]:
    """As contagens acima de zero de um objeto do nome à contagem (o `server_tool_use` da Anthropic,
    por exemplo), ignorando o que não é número inteiro."""
    if not isinstance(raw, Mapping):
        return {}
    out: dict[str, int] = {}
    for key, value in cast(Mapping[str, Any], raw).items():
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            out[str(key)] = value
    return out
