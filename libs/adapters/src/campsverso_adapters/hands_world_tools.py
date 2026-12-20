"""As ferramentas do mundo que as mãos de fora oferecem ao modelo (ADR-0089; ADR-0093, decisão 18):
chamar um robô da bancada, anotar na memória do dev, levantar a mão ao gerente (o M29), pausar a
sessão com a nota de passagem (o M32, ADR-0103) e, no mundo que o tem, perguntar ao FOS 9000 (o
M36, ADR-0107). A definição fica aqui, uma só para todas as mãos. O Claude Code as recebe por um
servidor MCP no processo, pelo SDK; o Codex (e o Antigravity, no M28), pelo `/mcp` da porta das
mãos, o único endereço que o cercado deixa alcançar.

O `/mcp` fala o MCP pelo HTTP (o "streamable HTTP" de 2025-06-18) no mínimo que um cliente pede:
o `initialize`, o `ping`, o `tools/list` e o `tools/call`, cada resposta num JSON; as notificações
não têm resposta. Sem a corrente de eventos (o `GET`), que o servidor pode recusar.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from campsverso_ports import (
    HAND_OPTION_MAX,
    HAND_OPTIONS_MAX,
    HAND_TEXT_MAX,
    HANDOFF_MAX,
    HandsWorld,
    ToolResult,
    handoff,
)

ROBOT = "chamar_robo"
NOTE = "anotar"
HAND = "levantar_mao"
PAUSE = "pausar"
ASK = "perguntar_ao_fos"
NAMES = (ROBOT, NOTE, HAND, PAUSE, ASK)
# O nome do servidor, o mesmo em todas as mãos: o modelo vê `mcp__oficina__chamar_robo`.
SERVER = "oficina"
PROTOCOL = "2025-06-18"
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")


@dataclass(frozen=True, slots=True)
class WorldTool:
    """Uma ferramenta do mundo: o nome, a descrição e o esquema da entrada."""

    name: str
    description: str
    schema: Mapping[str, Any]


def world_tools(world: HandsWorld) -> list[WorldTool]:
    """As ferramentas do mundo deste pedido, com os robôs que estão na bancada agora."""
    robots = list(world.robots)
    names = [r.name for r in robots]
    present = "; ".join(f"{r.name}: {r.description}" if r.description else r.name for r in robots)
    return [
        WorldTool(
            ROBOT,
            "Chama um robô da bancada do escritório no espaço do pedido e devolve o que ele disse."
            + (f" Na bancada agora: {present}." if present else " A bancada está vazia."),
            {
                "type": "object",
                "properties": {
                    "nome": {"type": "string", "enum": names or [""]},
                    "argumentos": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["nome"],
            },
        ),
        WorldTool(
            NOTE,
            "Anota na sua memória algo para lembrar nos próximos dias: uma decisão, um cuidado,"
            " o que aprendeu sobre o projeto.",
            {"type": "object", "properties": {"texto": {"type": "string"}}, "required": ["texto"]},
        ),
        WorldTool(HAND, HAND_DESCRIPTION, HAND_SCHEMA),
        WorldTool(PAUSE, PAUSE_DESCRIPTION, PAUSE_SCHEMA),
        *([WorldTool(ASK, ASK_DESCRIPTION, ASK_SCHEMA)] if world.knows else []),
    ]


# A mão levantada (o plano do M29, §2): a mesma definição no nosso harness, pelo `oficina.yaml`.
HAND_DESCRIPTION = (
    "Levanta a mão ao gerente com uma pergunta que não é sua para decidir: um caminho com custo,"
    " uma dúvida do pedido, uma permissão. A sessão termina logo depois, com o espaço como está, e"
    " a resposta abre a próxima. Escreva o que você fará se ninguém responder; sem isso, você larga"
    " o pedido quando a mão vencer. Use pouco: há cotas por hora e por dia."
)
HAND_SCHEMA: Mapping[str, Any] = {
    "type": "object",
    "properties": {
        "pergunta": {
            "type": "string",
            "maxLength": HAND_TEXT_MAX,
            "description": "A pergunta, curta e completa: o gerente não vê o seu espaço.",
        },
        "opcoes": {
            "type": "array",
            "items": {"type": "string", "maxLength": HAND_OPTION_MAX},
            "maxItems": HAND_OPTIONS_MAX,
            "description": "De duas a quatro respostas curtas, que viram botões; [] para texto.",
        },
        "se_ninguem_responder": {
            "type": "string",
            "maxLength": HAND_TEXT_MAX,
            "description": "O que você fará se a mão vencer sem resposta.",
        },
    },
    "required": ["pergunta"],
}


# A nota de passagem (o plano do M32, §1): a mesma definição no nosso harness, pelo `oficina.yaml`.
PAUSE_DESCRIPTION = (
    "Pausa a sessão com a nota de passagem: o que você fez, o que falta, o próximo passo e o que"
    " tentou e não deu. A sessão termina logo depois, com o espaço como está, e a próxima sessão"
    " deste pedido começa lendo a nota. Use perto dos tetos da sessão (as voltas, o custo e o"
    " tempo) ou num ponto bom de parar, quando o pedido é grande para uma sessão só."
)
PAUSE_SCHEMA: Mapping[str, Any] = {
    "type": "object",
    "properties": {
        "feito": {
            "type": "string",
            "maxLength": HANDOFF_MAX,
            "description": "O que você fez nesta sessão, com os arquivos.",
        },
        "falta": {"type": "string", "maxLength": HANDOFF_MAX, "description": "O que falta."},
        "proximo": {
            "type": "string",
            "maxLength": HANDOFF_MAX,
            "description": "O próximo passo, concreto: o que fazer primeiro na próxima sessão.",
        },
        "tentado": {
            "type": "string",
            "maxLength": HANDOFF_MAX,
            "description": "O que você tentou e não deu, para não repetir.",
        },
    },
    "required": ["feito", "proximo"],
}


# A pergunta ao FOS 9000 (o plano do M36, §5): a mesma definição no nosso harness, pelo
# `oficina.yaml`.
ASK_DESCRIPTION = (
    "Pergunta ao FOS 9000, a memória da empresa: os documentos, as decisões e as regras da casa,"
    " que não estão no repositório. Ele responde com as fontes, ou diz que não encontrou. Até cinco"
    " perguntas por sessão, e o custo conta no pedido: pergunte só o que muda o que você vai fazer."
)
ASK_SCHEMA: Mapping[str, Any] = {
    "type": "object",
    "properties": {
        "pergunta": {
            "type": "string",
            "maxLength": 2000,
            "description": "A pergunta, curta e completa: ele não vê o seu espaço nem o pedido.",
        },
    },
    "required": ["pergunta"],
}


def _texts(given: object) -> list[str]:
    if not isinstance(given, list):
        return []
    return [str(a) for a in cast(list[Any], given)]


async def call_world_tool(world: HandsWorld, name: str, args: Mapping[str, Any]) -> ToolResult:
    """Uma chamada de ferramenta do mundo, com os argumentos que o modelo deu."""
    if name == ROBOT:
        given = args.get("argumentos")
        argv = [str(a) for a in cast(list[Any], given)] if isinstance(given, list) else []
        return await world.robot(str(args.get("nome") or ""), argv)
    if name == NOTE:
        return await world.note(str(args.get("texto") or ""))
    if name == HAND:
        return await world.raise_hand(
            str(args.get("pergunta") or ""),
            _texts(args.get("opcoes")),
            str(args.get("se_ninguem_responder") or ""),
        )
    if name == PAUSE:
        note = handoff(
            str(args.get("feito") or ""),
            str(args.get("falta") or ""),
            str(args.get("proximo") or ""),
            str(args.get("tentado") or ""),
        )
        if isinstance(note, str):
            return ToolResult(False, f"a sessão não pausou: {note}", f"pausa: {note}")
        return await world.pause(note)
    if name == ASK and world.knows:
        return await world.ask_knowledge(str(args.get("pergunta") or ""))
    return ToolResult(False, f"ferramenta desconhecida: {name}", f"{name}: desconhecida")


def _error(ident: object, code: int, message: str) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}


async def _answer(world: HandsWorld, message: Mapping[str, Any]) -> dict[str, Any] | None:
    method = message.get("method")
    if "id" not in message:
        return None  # uma notificação (o `notifications/initialized`): sem resposta
    ident = message["id"]
    params = cast(Mapping[str, Any], message.get("params") or {})
    if method == "initialize":
        asked = params.get("protocolVersion")
        result: dict[str, Any] = {
            "protocolVersion": asked if asked in PROTOCOLS else PROTOCOL,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER, "version": "1"},
        }
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {
            "tools": [
                {"name": t.name, "description": t.description, "inputSchema": dict(t.schema)}
                for t in world_tools(world)
            ]
        }
    elif method == "tools/call":
        name = str(params.get("name") or "")
        if name not in NAMES:
            return _error(ident, -32602, f"ferramenta desconhecida: {name}")
        arguments = cast(Mapping[str, Any], params.get("arguments") or {})
        done = await call_world_tool(world, name, arguments)
        result = {"content": [{"type": "text", "text": done.text or "(vazio)"}]}
        if not done.ok:
            result["isError"] = True
    else:
        return _error(ident, -32601, f"método desconhecido: {method}")
    return {"jsonrpc": "2.0", "id": ident, "result": result}


async def mcp_answer(world: HandsWorld, body: object) -> object | None:
    """A resposta do `/mcp` a um corpo JSON-RPC: uma mensagem ou um lote. None quando só havia
    notificações (o HTTP responde 202, sem corpo)."""
    if isinstance(body, Sequence) and not isinstance(body, str | bytes):
        answers = [
            a
            for a in [
                await _answer(world, cast(Mapping[str, Any], m))
                for m in cast(Sequence[Any], body)
                if isinstance(m, Mapping)
            ]
            if a is not None
        ]
        return answers or None
    if not isinstance(body, Mapping):
        return _error(None, -32600, "o corpo não é uma mensagem JSON-RPC")
    return await _answer(world, cast(Mapping[str, Any], body))
