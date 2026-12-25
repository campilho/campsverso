"""O gateway com o login ligado (o M33, ADR-0104): a entrada, a saída e o WebSocket com a sessão."""

import asyncio
import http.client
import socket
from collections.abc import AsyncIterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlencode

import pytest
import websockets

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_adapters.access import COOKIE, Access, SessionSigner
from campsverso_adapters.realtime_fastapi import FastApiRealtime, safe_next, same_site
from campsverso_ports import RealtimeConnection

PASSWORD = "uma senha comprida"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


async def _hello(connection: RealtimeConnection) -> None:
    await connection.send({"who": connection.person.login, "role": connection.person.role})
    async for _ in connection.messages():
        pass


@dataclass
class Reply:
    status: int
    headers: Mapping[str, str]
    text: str

    @property
    def cookie(self) -> str | None:
        raw = self.headers.get("set-cookie", "")
        start = f"{COOKIE}="
        return raw.split(";")[0].removeprefix(start) if raw.startswith(start) else None


def call(
    port: int,
    method: str,
    path: str,
    *,
    form: Mapping[str, str] | None = None,
    headers: Mapping[str, str] | None = None,
    cookie: str | None = None,
) -> Reply:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    sent = dict(headers or {})
    body = None
    if form is not None:
        body = urlencode(form)
        sent["content-type"] = "application/x-www-form-urlencoded"
    if cookie is not None:
        sent["cookie"] = f"{COOKIE}={cookie}"
    connection.request(method, path, body=body, headers=sent)
    response = connection.getresponse()
    reply = Reply(
        response.status,
        {k.lower(): v for k, v in response.getheaders()},
        response.read().decode("utf-8"),
    )
    connection.close()
    return reply


@pytest.fixture
async def gateway(tmp_path: Path) -> AsyncIterator[int]:
    people = FileIdentity(tmp_path / "pessoas.json", cost=ScryptCost(n=2**10))
    people.add("camps", "Camps", "owner", PASSWORD)
    ui = tmp_path / "ui"
    ui.mkdir()
    (ui / "index.html").write_text("<p>a tela</p>", encoding="utf-8")
    port = _free_port()
    realtime = FastApiRealtime(
        "127.0.0.1",
        port,
        ui_dir=ui,
        access=Access(people, SessionSigner(bytes(range(32)))),
        notice=lambda _: None,
    )
    task = asyncio.create_task(realtime.serve(_hello))
    async with asyncio.timeout(10):
        while not realtime.started:
            await asyncio.sleep(0.02)
    yield port
    await realtime.stop()
    await asyncio.wait_for(task, 5)


async def enter(port: int, password: str = PASSWORD, next_path: str = "/") -> Reply:
    form = {"login": "camps", "senha": password, "next": next_path}
    return await asyncio.to_thread(call, port, "POST", "/entrar", form=form)


async def test_sem_sessao_a_tela_vai_para_a_entrada(gateway: int) -> None:
    reply = await asyncio.to_thread(
        call, gateway, "GET", "/?assumir=1", headers={"accept": "text/html"}
    )

    assert reply.status == 303
    assert reply.headers["location"] == "/entrar?next=%2F%3Fassumir%3D1"


async def test_sem_sessao_o_conteudo_recebe_401(gateway: int) -> None:
    reply = await asyncio.to_thread(call, gateway, "GET", "/content/art/index.json")

    assert reply.status == 401


async def test_a_entrada_e_o_health_atendem_sem_sessao(gateway: int) -> None:
    page = await asyncio.to_thread(call, gateway, "GET", "/entrar?next=/x")
    health = await asyncio.to_thread(call, gateway, "GET", "/health")

    assert page.status == 200
    assert 'name="senha"' in page.text
    assert 'value="/x"' in page.text
    assert health.status == 200


async def test_entra_e_volta_para_onde_ia_com_o_cookie(gateway: int) -> None:
    reply = await enter(gateway, next_path="/?assumir=1")

    assert reply.status == 303
    assert reply.headers["location"] == "/?assumir=1"
    flags = reply.headers["set-cookie"].lower()
    assert "httponly" in flags
    assert "samesite=strict" in flags
    assert "max-age=2592000" in flags
    assert reply.cookie
    page = await asyncio.to_thread(call, gateway, "GET", "/", cookie=reply.cookie)
    assert page.status == 200
    assert "a tela" in page.text


async def test_a_senha_errada_volta_a_entrada_e_espera(gateway: int) -> None:
    first = await enter(gateway, password="senha errada demais")
    second = await enter(gateway)

    assert first.status == 401
    assert "Login ou senha errados" in first.text
    assert first.cookie is None
    assert second.status == 429  # ainda na espera, nem a senha certa entra
    assert "PASSWORD" not in second.text


async def test_o_formulario_de_outro_site_e_recusado(gateway: int) -> None:
    form = {"login": "camps", "senha": PASSWORD}
    reply = await asyncio.to_thread(
        call, gateway, "POST", "/entrar", form=form, headers={"origin": "https://outro.site"}
    )

    assert reply.status == 403


async def test_sair_apaga_o_cookie(gateway: int) -> None:
    cookie = (await enter(gateway)).cookie

    reply = await asyncio.to_thread(call, gateway, "POST", "/sair", cookie=cookie)

    assert reply.status == 303
    assert reply.headers["location"] == "/entrar"
    assert reply.headers["set-cookie"].startswith(f'{COOKIE}=""')


async def test_o_websocket_sem_sessao_fecha_e_com_sessao_diz_quem_e(gateway: int) -> None:
    url = f"ws://127.0.0.1:{gateway}/ws"
    with pytest.raises(websockets.InvalidStatus):
        async with websockets.connect(url):
            pass

    cookie = (await enter(gateway)).cookie
    async with websockets.connect(url, additional_headers={"cookie": f"{COOKIE}={cookie}"}) as ws:
        assert await ws.recv() == '{"who":"camps","role":"owner"}'


async def test_o_aviso_do_supervisor_continua_sem_sessao(gateway: int) -> None:
    connection = http.client.HTTPConnection("127.0.0.1", gateway, timeout=10)
    await asyncio.to_thread(
        connection.request,
        "POST",
        "/aviso",
        body="{}",
        headers={"content-type": "application/json"},
    )
    response = await asyncio.to_thread(connection.getresponse)

    assert response.status == 200


async def test_sem_login_a_entrada_vai_direto_para_a_tela(tmp_path: Path) -> None:
    port = _free_port()
    realtime = FastApiRealtime("127.0.0.1", port)
    task = asyncio.create_task(realtime.serve(_hello))
    async with asyncio.timeout(10):
        while not realtime.started:
            await asyncio.sleep(0.02)
    try:
        page = await asyncio.to_thread(call, port, "GET", "/entrar?next=/x")
        async with websockets.connect(f"ws://127.0.0.1:{port}/ws") as ws:
            hello = await ws.recv()
    finally:
        await realtime.stop()
        await asyncio.wait_for(task, 5)

    assert (page.status, page.headers["location"]) == (303, "/x")
    assert hello == '{"who":"camps-browser","role":"owner"}'


@pytest.mark.parametrize(
    ("target", "safe"),
    [
        ("/?assumir=1", "/?assumir=1"),
        ("https://outro.site", "/"),
        ("//outro.site", "/"),
        ("/\\outro.site", "/"),
        ("/\t/outro.site", "/"),
        ("/\n/outro.site", "/"),
        ("javascript:alert(1)", "/"),
        ("/escritorio?sala=fos#mapa", "/escritorio?sala=fos#mapa"),
        ("", "/"),
        (None, "/"),
    ],
)
def test_so_volta_para_um_caminho_desta_maquina(target: str | None, safe: str) -> None:
    assert safe_next(target) == safe


def test_o_formulario_vem_do_mesmo_endereco() -> None:
    assert same_site(None, "mac.local:8765")
    assert same_site("https://mac.local:8765", "mac.local:8765")
    assert not same_site("https://outro.site", "mac.local:8765")


async def test_a_tela_de_outra_porta_desta_maquina_nao_abre_o_websocket(gateway: int) -> None:
    """A tela da homologação (o M35) roda o código de um projeto noutra porta de 127.0.0.1, e o
    navegador manda a ela, e por ela, o mesmo cookie: só a página deste gateway conversa com ele."""
    cookie = (await enter(gateway)).cookie
    uri = f"ws://127.0.0.1:{gateway}/ws"
    headers = {"cookie": f"{COOKIE}={cookie}"}
    async with websockets.connect(
        uri, origin=websockets.Origin(f"http://127.0.0.1:{gateway}"), additional_headers=headers
    ) as ws:
        assert "camps" in str(await ws.recv())
    for other in ("http://127.0.0.1:8767", "http://localhost:8767"):
        with pytest.raises(websockets.InvalidStatus):
            async with websockets.connect(
                uri, origin=websockets.Origin(other), additional_headers=headers
            ):
                pass
