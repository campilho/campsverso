"""As rotas do acervo no gateway (o M36, ADR-0107): quem pede vem da sessão, o arquivo vai à entrada
com um nome sorteado, e o original sai sempre como download."""

import asyncio
import http.client
import json
import socket
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

import pytest

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_adapters.access import COOKIE, Access, SessionSigner
from campsverso_adapters.realtime_fastapi import FastApiRealtime
from campsverso_adapters.realtime_knowledge import KnowledgeRoutes
from campsverso_ports import Person, RealtimeConnection, Role

PASSWORD = "uma senha comprida"
LOGINS: dict[str, Role] = {"camps": "owner", "gui": "guest"}
SHA = "ab" * 32


@dataclass
class Desk:
    folder: Path
    asked: list[tuple[str, dict[str, Any], bool]] = field(
        default_factory=list[tuple[str, dict[str, Any], bool]]
    )
    received: bytes = b""
    reply: Mapping[str, Any] | None = field(default_factory=lambda: {"ok": True, "hidden": 0})

    async def ask(
        self, person: Person, body: Mapping[str, Any], *, upload: bool = False
    ) -> Mapping[str, Any] | None:
        self.asked.append((person.login, dict(body), upload))
        if upload:
            self.received = (self.folder / "entrada" / str(body["upload"])).read_bytes()
        return self.reply


@dataclass
class Gateway:
    port: int
    desk: Desk
    cookies: dict[str, str]

    async def call(
        self,
        method: str,
        path: str,
        body: bytes | None = None,
        login: str | None = "camps",
        **headers: str,
    ) -> tuple[int, dict[str, str], bytes]:
        given = {k.replace("_", "-"): v for k, v in headers.items()}
        if login is not None:
            given["cookie"] = f"{COOKIE}={self.cookies[login]}"

        def go() -> tuple[int, dict[str, str], bytes]:
            connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
            connection.request(method, path, body=body, headers=given)
            response = connection.getresponse()
            data = response.read()
            connection.close()
            return response.status, {k.lower(): v for k, v in response.getheaders()}, data

        return await asyncio.to_thread(go)

    async def ask(self, body: Any, **headers: str) -> tuple[int, Any]:
        headers = {"content_type": "application/json", **headers}
        status, _, data = await self.call("POST", "/acervo", json.dumps(body).encode(), **headers)
        return status, json.loads(data)

    async def send(self, data: bytes, ficha: Any, login: str = "camps") -> tuple[int, Any]:
        header = quote(json.dumps(ficha))
        status, _, answer = await self.call(
            "POST", "/acervo/arquivo", data, login, x_ficha=header, content_type="application/pdf"
        )
        return status, json.loads(answer)


async def _quiet(connection: RealtimeConnection) -> None:
    async for _ in connection.messages():
        pass


@pytest.fixture
async def gateway(tmp_path: Path) -> AsyncIterator[Gateway]:
    people = FileIdentity(tmp_path / "pessoas.json", cost=ScryptCost(n=2**10))
    for login, role in LOGINS.items():
        people.add(login, login.title(), role, PASSWORD)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = int(s.getsockname()[1])
    desk = Desk(tmp_path / "exemplo")
    realtime = FastApiRealtime(
        "127.0.0.1",
        port,
        access=Access(people, SessionSigner(bytes(range(32)))),
        knowledge=KnowledgeRoutes(desk.folder, desk.ask, lambda p: p.role != "guest"),
    )
    task = asyncio.create_task(realtime.serve(_quiet))
    async with asyncio.timeout(10):
        while not realtime.started:
            await asyncio.sleep(0.02)
    rig = Gateway(port, desk, {})
    for login in LOGINS:
        form = urlencode({"login": login, "senha": PASSWORD, "next": "/"}).encode()
        kind = "application/x-www-form-urlencoded"
        _, headers, _ = await rig.call("POST", "/entrar", form, None, content_type=kind)
        rig.cookies[login] = headers["set-cookie"].split(";")[0].removeprefix(f"{COOKIE}=")
    yield rig
    await realtime.stop()
    await asyncio.wait_for(task, 5)


async def test_o_pedido_vai_com_a_pessoa_da_sessao(gateway: Gateway) -> None:
    assert await gateway.ask({"op": "search", "text": "mel"}) == (200, {"hidden": 0})
    assert gateway.desk.asked == [("camps", {"op": "search", "text": "mel"}, False)]
    for op in ("upload", "original"):
        assert (await gateway.ask({"op": op}))[0] == 422
    assert (await gateway.ask(["lista"]))[0] == 422
    assert (await gateway.ask({"op": "search", "text": "a" * 70_000}))[0] == 413
    assert len(gateway.desk.asked) == 1


async def test_outra_pagina_nao_pede_pela_pessoa(gateway: Gateway) -> None:
    body = {"op": "state"}
    assert (await gateway.ask(body, origin="https://outro.example"))[0] == 403
    assert (await gateway.ask(body, origin="http://127.0.0.1:8767"))[0] == 403  # a homologação
    assert (await gateway.ask(body, content_type="text/plain"))[0] == 415
    assert (await gateway.ask(body, origin=f"http://127.0.0.1:{gateway.port}"))[0] == 200
    status, _, _ = await gateway.call(
        "POST", "/acervo", b"{}", None, content_type="application/json"
    )
    assert status == 401


async def test_a_recusa_o_erro_e_o_silencio_tem_codigos_diferentes(gateway: Gateway) -> None:
    gateway.desk.reply = {"ok": False, "refused": True, "error": "o seu papel não pode"}
    assert await gateway.ask({"op": "log"}) == (403, {"detail": "o seu papel não pode"})
    gateway.desk.reply = {"ok": False, "error": "não achei este item"}
    assert await gateway.ask({"op": "item"}) == (422, {"detail": "não achei este item"})
    gateway.desk.reply = None
    assert (await gateway.ask({"op": "state"}))[0] == 503


async def test_o_arquivo_vai_a_entrada_e_sai_dela(gateway: Gateway) -> None:
    ficha = {"filename": "Cotação do mel.pdf", "title": "Mel", "who": "outra", "op": "approve"}
    assert (await gateway.send(b"%PDF mel", ficha))[0] == 200
    ((who, body, upload),) = gateway.desk.asked
    name = body.pop("upload")
    assert (who, upload) == ("camps", True)
    assert body == {"filename": "Cotação do mel.pdf", "title": "Mel", "op": "upload"}
    assert (len(name), gateway.desk.received) == (32, b"%PDF mel")
    assert list((gateway.desk.folder / "entrada").iterdir()) == []
    assert (await gateway.send(b"", ficha))[0] == 422
    assert (await gateway.send(b"x", {"title": "sem nome"}))[0] == 422
    assert (await gateway.send(b"x", ficha, "gui"))[0] == 403  # antes de receber o arquivo
    assert len(gateway.desk.asked) == 1


async def test_o_original_sai_so_como_download(gateway: Gateway) -> None:
    path = gateway.desk.folder / "originais" / SHA[:2] / SHA
    path.parent.mkdir(parents=True)
    path.write_bytes(b"<script>alert(1)</script>")
    item = {"filename": "página.html"}
    gateway.desk.reply = {"ok": True, "original": SHA, "item": item}
    status, headers, data = await gateway.call("GET", "/acervo/original/item-0007")
    assert (status, data) == (200, b"<script>alert(1)</script>")
    assert headers["content-type"] == "application/octet-stream"
    assert headers["content-disposition"].startswith("attachment;")
    assert headers["x-content-type-options"] == "nosniff"
    assert gateway.desk.asked[-1][1] == {"op": "original", "item_id": "item-0007"}
    assert (await gateway.call("GET", "/acervo/original/..%2F..%2Fenv"))[0] == 404
    gateway.desk.reply = {"ok": True, "original": "../../segredo", "item": item}
    assert (await gateway.call("GET", "/acervo/original/item-0007"))[0] == 404


async def test_sem_a_organizacao_nao_ha_acervo(tmp_path: Path) -> None:
    realtime = FastApiRealtime("127.0.0.1", 0)
    paths = {getattr(route, "path", "") for route in realtime.app(_quiet).routes}
    assert {"/acervo", "/acervo/arquivo"} <= paths  # as rotas existem e respondem 404
