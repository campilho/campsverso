"""As rotas da ficha no gateway (o M34, ADR-0105, decisão 8): a ficha para todos os papéis, as
instruções sem o convidado, e as memórias só para o proprietário e o operador."""

import asyncio
import http.client
import json
import socket
from collections.abc import AsyncIterator, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_adapters.access import COOKIE, Access, SessionSigner
from campsverso_adapters.realtime_fastapi import FastApiRealtime, FichaRoutes
from campsverso_ports import Person, RealtimeConnection, Role

PASSWORD = "uma senha comprida"
SEES = {
    "owner": frozenset({"ficha", "instrucoes", "memorias"}),
    "operator": frozenset({"ficha", "instrucoes", "memorias"}),
    "player": frozenset({"ficha", "instrucoes"}),
    "guest": frozenset({"ficha"}),
}
LOGINS: dict[str, Role] = {"camps": "owner", "opera": "operator", "ana": "player", "gui": "guest"}
TIAGO = {
    "type": "campsverso.data.ficha.v1",
    "id": "tiago",
    "name": "Tiago",
    "role": "dev",
    "card": "Você é o Tiago.",
    "functions": ["programar"],
}


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def _quiet(connection: RealtimeConnection) -> None:
    async for _ in connection.messages():
        pass


def _call(
    port: int,
    method: str,
    path: str,
    *,
    form: Mapping[str, str] | None = None,
    cookie: str | None = None,
) -> tuple[int, str, str | None]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    headers: dict[str, str] = {}
    body = None
    if form is not None:
        body = urlencode(form)
        headers["content-type"] = "application/x-www-form-urlencoded"
    if cookie is not None:
        headers["cookie"] = f"{COOKIE}={cookie}"
    connection.request(method, path, body=body, headers=headers)
    response = connection.getresponse()
    raw = response.getheader("set-cookie") or ""
    token = raw.split(";")[0].removeprefix(f"{COOKIE}=") if raw.startswith(COOKIE) else None
    text = response.read().decode("utf-8")
    connection.close()
    return response.status, text, token


async def _memories(avatar_id: str, day: int | None) -> Mapping[str, Any] | None:
    if avatar_id != "tiago":
        return None  # nenhuma mente responde
    return {"type": "campsverso.live.memories.v1", "avatar_id": avatar_id, "day": day or 7}


@pytest.fixture
async def gateway(tmp_path: Path) -> AsyncIterator[int]:
    people = FileIdentity(tmp_path / "pessoas.json", cost=ScryptCost(n=2**10))
    for login, role in LOGINS.items():
        people.add(login, login.title(), role, PASSWORD)

    def sees(person: Person) -> frozenset[str]:
        return SEES[person.role]

    routes = FichaRoutes(
        people={"tiago": TIAGO, "vigia": {"id": "vigia", "name": "Vigia", "role": "vigia"}},
        sees=sees,
        instructions=lambda a: (
            {"avatar_id": a, "parts": [{"name": "sessao", "text": "x"}]} if a == "tiago" else None
        ),
        memories=_memories,
    )
    port = _free_port()
    realtime = FastApiRealtime(
        "127.0.0.1",
        port,
        access=Access(people, SessionSigner(bytes(range(32)))),
        fichas=routes,
    )
    task = asyncio.create_task(realtime.serve(_quiet))
    async with asyncio.timeout(10):
        while not realtime.started:
            await asyncio.sleep(0.02)
    yield port
    await realtime.stop()
    await asyncio.wait_for(task, 5)


async def _as(port: int, login: str) -> str:
    form = {"login": login, "senha": PASSWORD, "next": "/"}
    status, _, token = await asyncio.to_thread(_call, port, "POST", "/entrar", form=form)
    assert status == 303
    assert token is not None
    return token


async def _get(port: int, path: str, cookie: str | None) -> tuple[int, Any]:
    status, text, _ = await asyncio.to_thread(_call, port, "GET", path, cookie=cookie)
    return status, json.loads(text)


async def test_cada_papel_ve_a_parte_da_ficha_que_e_dele(gateway: int) -> None:
    seen: dict[str, tuple[int, int, int]] = {}
    for login in LOGINS:
        cookie = await _as(gateway, login)
        status = [
            (await _get(gateway, f"/fichas/tiago{part}", cookie))[0]
            for part in ("", "/instrucoes", "/memorias")
        ]
        seen[login] = (status[0], status[1], status[2])
    assert seen == {
        "camps": (200, 200, 200),
        "opera": (200, 200, 200),
        "ana": (200, 200, 403),
        "gui": (200, 403, 403),
    }


async def test_o_convidado_ve_a_ficha_sem_o_cartao(gateway: int) -> None:
    guest = await _as(gateway, "gui")
    owner = await _as(gateway, "camps")
    _, listed = await _get(gateway, "/fichas", guest)
    assert [f["id"] for f in listed] == ["tiago", "vigia"]
    assert "card" not in listed[0]
    assert listed[0]["functions"] == ["programar"]
    _, full = await _get(gateway, "/fichas/tiago", owner)
    assert full["card"] == "Você é o Tiago."


async def test_sem_sessao_sem_ficha_e_sem_mente(gateway: int) -> None:
    assert (await _get(gateway, "/fichas", None))[0] == 401
    owner = await _as(gateway, "camps")
    assert (await _get(gateway, "/fichas/ninguem", owner))[0] == 404
    assert (await _get(gateway, "/fichas/vigia/instrucoes", owner))[0] == 404
    assert (await _get(gateway, "/fichas/vigia/memorias", owner))[0] == 503
    status, found = await _get(gateway, "/fichas/tiago/memorias?dia=3", owner)
    assert (status, found["day"]) == (200, 3)
    assert (await _get(gateway, "/fichas/tiago/memorias?dia=-1", owner))[0] == 422
