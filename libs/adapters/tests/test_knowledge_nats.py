"""As permissões do acervo no NATS (o M36, ADR-0107; o princípio 5): só o gateway pede em nome das
pessoas, com os direitos do papel; a mente de um dev pede só no assunto dos devs; e o serviço não
publica nada no mundo."""

from collections.abc import Mapping
from typing import Any

import pytest

from campsverso_adapters import NatsBus
from campsverso_ports import BusUnavailableError
from campsverso_testkit.nats_server import NatsServer

BASE = "campsverso.office-campsverso-demo.live.knowledge"


async def _bus(server: NatsServer, user: str) -> NatsBus:
    return await NatsBus.connect(
        server.url, user=user, password=server.passwords[user], name=user, streams=()
    )


async def test_cada_um_pede_so_no_seu_assunto(nats: NatsServer) -> None:
    heard: list[tuple[str, str]] = []

    async def answer(subject: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        heard.append((subject.removeprefix(f"{BASE}."), str(message["who"])))
        return {"ok": True}

    service = await _bus(nats, "knowledge")
    for pattern in ("ask", "upload", "dev.*"):
        await service.answer(f"{BASE}.{pattern}", answer)
    gateway, mind, phone = [await _bus(nats, u) for u in ("gateway", "mind", "phone")]
    try:
        for where in ("ask", "upload"):
            assert await gateway.ask(f"{BASE}.{where}", {"who": "ana"}, 5) == {"ok": True}
        assert await mind.ask(f"{BASE}.dev.tiago", {"who": "tiago"}, 5) == {"ok": True}
        for bus, where in (
            (mind, "ask"),  # uma mente não se passa por uma pessoa
            (mind, "upload"),
            (gateway, "dev.tiago"),
            (phone, "ask"),
            (phone, "dev.tiago"),
        ):
            with pytest.raises(BusUnavailableError):
                await bus.ask(f"{BASE}.{where}", {"who": "intruso"}, 0.5)
    finally:
        for bus in (service, gateway, mind, phone):
            await bus.close()
    assert heard == [("ask", "ana"), ("upload", "ana"), ("dev.tiago", "tiago")]
