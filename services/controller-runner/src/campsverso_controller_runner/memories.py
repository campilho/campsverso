"""A resposta da mente à pergunta das memórias (o M34, ADR-0105, decisão 7): o gateway pergunta
pelo NATS, em `campsverso.<mundo>.live.mind.memories.<avatar>`, e a mente responde do caderno dela.
O gateway não abre o SQLite de outro serviço, e a permissão do assunto diz quem pode perguntar."""

from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from campsverso_mind import Memory
from campsverso_ports import Telemetry

ASK = "campsverso.live.memories.ask.v1"
REPLY = "campsverso.live.memories.v1"


def subject(worldid: str, avatar_id: str) -> str:
    return f"campsverso.{worldid}.live.mind.memories.{avatar_id}"


def responder(
    worldid: str, memory: Memory, telemetry: Telemetry | None = None
) -> Callable[[str, Mapping[str, Any]], Awaitable[Mapping[str, Any]]]:
    """Responde com as memórias do dia pedido; a pergunta errada recebe o erro, e não as
    memórias de outro dia."""

    async def answer(_: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        day = message.get("day")
        if isinstance(day, bool) or not isinstance(day, int) or day < 0:
            return {"error": "pergunta fora do contrato"}
        mine = (ASK, worldid, memory.avatar_id)
        if (message.get("type"), message.get("worldid"), message.get("avatar_id")) != mine:
            return {"error": "pergunta fora do contrato"}
        if telemetry is not None:
            telemetry.info("mind.memories_asked", day=day)
        return {"type": REPLY, "worldid": worldid, **memory.listing(day)}

    return answer
