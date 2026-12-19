"""A rede de casa (o M33, ADR-0104): o segundo endereço, só por HTTPS e só com o login, com o
certificado gerado na hora pela autoridade nossa."""

import asyncio
import http.client
import ipaddress
import json
import socket
import ssl
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import pytest
import websockets

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_adapters.access import COOKIE, Access, SessionSigner
from campsverso_adapters.certificate import AUTHORITY_CERT, Names, read_server, write
from campsverso_adapters.realtime_fastapi import FastApiRealtime, Lan
from campsverso_ports import RealtimeConnection

PASSWORD = "uma senha comprida"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def _hello(connection: RealtimeConnection) -> None:
    await connection.send({"who": connection.person.login})
    async for _ in connection.messages():
        pass


@dataclass
class Rig:
    local: int  # o endereço local, em HTTP
    lan: int  # o da rede de casa, em HTTPS
    trust: ssl.SSLContext  # o aparelho com a autoridade instalada


@dataclass
class Reply:
    status: int
    headers: Mapping[str, str]

    @property
    def cookie(self) -> str | None:
        raw = self.headers.get("set-cookie", "")
        return raw.split(";")[0].removeprefix(f"{COOKIE}=") if raw.startswith(COOKIE) else None


def call(
    rig: Rig,
    method: str,
    path: str,
    *,
    lan: bool = True,
    form: Mapping[str, str] | None = None,
    body: str | None = None,
    headers: Mapping[str, str] | None = None,
    cookie: str | None = None,
) -> Reply:
    connection = (
        http.client.HTTPSConnection("127.0.0.1", rig.lan, timeout=10, context=rig.trust)
        if lan
        else http.client.HTTPConnection("127.0.0.1", rig.local, timeout=10)
    )
    sent = dict(headers or {})
    if form is not None:
        body = urlencode(form)
        sent["content-type"] = "application/x-www-form-urlencoded"
    if cookie is not None:
        sent["cookie"] = f"{COOKIE}={cookie}"
    connection.request(method, path, body=body, headers=sent)
    response = connection.getresponse()
    reply = Reply(response.status, {k.lower(): v for k, v in response.getheaders()})
    response.read()
    connection.close()
    return reply


def _people(tmp_path: Path) -> Access:
    people = FileIdentity(tmp_path / "pessoas.json", cost=ScryptCost(n=2**10))
    people.add("ana", "Ana", "player", PASSWORD)
    return Access(people, SessionSigner(bytes(range(32))))


async def _judged(_: Mapping[str, Any]) -> str | None:
    return None


@pytest.fixture
async def rig(tmp_path: Path) -> AsyncIterator[Rig]:
    folder = tmp_path / "certificado"
    write(folder, Names(("localhost",), (ipaddress.ip_address("127.0.0.1"),)))
    made = read_server(folder)
    local, lan = _free_port(), _free_port()
    realtime = FastApiRealtime(
        "127.0.0.1",
        local,
        access=_people(tmp_path),
        notice=lambda _: None,
        homologation=_judged,
        lan=Lan(lan, made.cert, made.key, ("localhost", "127.0.0.1"), host="127.0.0.1"),
    )
    task = asyncio.create_task(realtime.serve(_hello))
    async with asyncio.timeout(10):
        while not realtime.started:
            await asyncio.sleep(0.02)
    yield Rig(local, lan, ssl.create_default_context(cafile=folder / AUTHORITY_CERT))
    await realtime.stop()
    await asyncio.wait_for(task, 5)


async def _enter(rig: Rig, lan: bool = True) -> Reply:
    form = {"login": "ana", "senha": PASSWORD, "next": "/"}
    return await asyncio.to_thread(call, rig, "POST", "/entrar", lan=lan, form=form)


def test_a_rede_de_casa_sem_login_nao_sobe() -> None:
    lan = Lan(8766, Path("c.crt"), Path("c.key"), ("mac.local",))
    with pytest.raises(ValueError, match="login"):
        FastApiRealtime("127.0.0.1", 8765, lan=lan)


async def test_o_aparelho_sem_a_autoridade_nao_confia(rig: Rig) -> None:
    stranger = Rig(rig.local, rig.lan, ssl.create_default_context())
    with pytest.raises(ssl.SSLCertVerificationError):
        await asyncio.to_thread(call, stranger, "GET", "/entrar")


async def test_a_rede_so_fala_o_tls_1_3(rig: Rig) -> None:
    """Pedido do usuário em 16/dez: a versão mais nova, e nenhuma abaixo dela."""
    old = ssl.create_default_context()
    old.load_verify_locations(cadata=rig.trust.get_ca_certs(binary_form=True)[0])
    old.maximum_version = ssl.TLSVersion.TLSv1_2
    with pytest.raises(ssl.SSLError):
        await asyncio.to_thread(call, Rig(rig.local, rig.lan, old), "GET", "/entrar")
    page = await asyncio.to_thread(call, rig, "GET", "/entrar")
    assert page.status == 200


async def test_pela_rede_so_a_entrada_atende_sem_sessao(rig: Rig) -> None:
    page = await asyncio.to_thread(call, rig, "GET", "/entrar")
    health = await asyncio.to_thread(call, rig, "GET", "/health")
    local = await asyncio.to_thread(call, rig, "GET", "/health", lan=False)

    assert page.status == 200
    assert health.status == 401  # na rede, o /health também pede a sessão
    assert local.status == 200  # o supervisor continua pelo endereço local


async def test_o_cookie_da_rede_so_vai_por_https(rig: Rig) -> None:
    lan, local = await _enter(rig), await _enter(rig, lan=False)

    assert lan.status == local.status == 303
    assert "secure" in lan.headers["set-cookie"].lower()
    assert "secure" not in local.headers["set-cookie"].lower()
    health = await asyncio.to_thread(call, rig, "GET", "/health", cookie=lan.cookie)
    assert health.status == 200


@pytest.mark.parametrize("route", ["/aviso", "/homologacao"])
async def test_o_que_e_do_supervisor_nunca_vem_pela_rede(rig: Rig, route: str) -> None:
    cookie = (await _enter(rig)).cookie
    headers = {"content-type": "application/json"}
    lan = await asyncio.to_thread(
        call, rig, "POST", route, body=json.dumps({}), headers=headers, cookie=cookie
    )
    local = await asyncio.to_thread(
        call, rig, "POST", route, lan=False, body=json.dumps({}), headers=headers
    )

    assert lan.status == 403
    assert local.status == 200


async def test_o_websocket_da_rede_pela_origem_do_certificado(rig: Rig) -> None:
    cookie = (await _enter(rig)).cookie
    url = f"wss://localhost:{rig.lan}/ws"  # o navegador manda a mesma origem e o mesmo `Host`
    sent = {"cookie": f"{COOKIE}={cookie}"}
    async with websockets.connect(
        url,
        ssl=rig.trust,
        origin=websockets.Origin(f"https://localhost:{rig.lan}"),
        additional_headers=sent,
    ) as ws:
        assert await ws.recv() == '{"who":"ana"}'

    with pytest.raises(websockets.InvalidStatus):
        async with websockets.connect(
            url,
            ssl=rig.trust,
            origin=websockets.Origin("https://outro.site"),
            additional_headers=sent,
        ):
            pass
    with pytest.raises(websockets.InvalidStatus):
        async with websockets.connect(url, ssl=rig.trust):  # sem a sessão
            pass
