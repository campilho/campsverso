"""O computador da homologação (o M35, ADR-0106): a entrada que tira os cookies e o que volta de um
passo que falhou. O contêiner de verdade é do `make ensaio-homologacao`, fora do CI."""

import asyncio
import contextlib
import socket
from collections.abc import AsyncIterator
from dataclasses import dataclass, field

import pytest

from campsverso_adapters.homologation_docker import REPORT_MAX, readable
from campsverso_adapters.homologation_gate import REQUEST_DROP, clean, serve


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_o_cabecalho_sai_sem_o_cookie_e_com_uma_conexao_por_pedido() -> None:
    head = (
        b"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:8767\r\nCOOKIE: campsverso=segredo;\r\n  mais=1\r\n"
        b"Connection: keep-alive\r\nAuthorization: Bearer x\r\nAccept: */*\r\n\r\n"
    )
    assert clean(head, REQUEST_DROP, close=True) == (
        b"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:8767\r\nAccept: */*\r\nConnection: close\r\n\r\n"
    )
    upgrade = b"GET /ws HTTP/1.1\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nCookie: a\r\n\r\n"
    assert clean(upgrade, REQUEST_DROP, close=True) == (
        b"GET /ws HTTP/1.1\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n"
    )


@dataclass
class Branch:
    """O gateway do ramo, que tenta ler e gravar um cookie."""

    port: int
    heard: list[bytes] = field(default_factory=list[bytes])


@pytest.fixture
async def branch() -> AsyncIterator[tuple[int, Branch]]:
    found = Branch(_free_port())

    async def answer(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        found.heard.append(await reader.readuntil(b"\r\n\r\n"))
        found.heard.append(await reader.readexactly(4))
        writer.write(b"HTTP/1.1 200 OK\r\nSet-Cookie: campsverso=troca\r\nX: 1\r\n\r\nfim")
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(answer, "127.0.0.1", found.port)
    listen = _free_port()
    gate = asyncio.create_task(serve(listen, "127.0.0.1", found.port, "127.0.0.1"))
    yield listen, found
    gate.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await gate
    server.close()


async def test_nenhum_cookie_passa_pela_entrada_em_nenhum_sentido(
    branch: tuple[int, Branch],
) -> None:
    port, found = branch
    async with asyncio.timeout(10):
        while True:
            try:
                reader, writer = await asyncio.open_connection("127.0.0.1", port)
                break
            except OSError:
                await asyncio.sleep(0.02)
        writer.write(b"POST / HTTP/1.1\r\nCookie: campsverso=segredo\r\nContent-Length: 4\r\n\r\n")
        writer.write(b"oi!!")
        answer = await reader.read()
        writer.close()
    assert found.heard == [
        b"POST / HTTP/1.1\r\nContent-Length: 4\r\nConnection: close\r\n\r\n",
        b"oi!!",
    ]
    assert answer == b"HTTP/1.1 200 OK\r\nX: 1\r\n\r\nfim"


def test_o_relato_comeca_na_primeira_falha_dos_testes_sem_as_cores() -> None:
    output = (
        "Running 10 tests\n  ✓ 1 entra\n\x1b[31m  1) [escritorio] a ficha\x1b[39m\n\n"
        "    Error: falta o botão\n" + "x" * 2000
    )
    said = readable(output)
    assert said.startswith("1) [escritorio] a ficha\nError: falta o botão\n")
    assert len(said) <= REPORT_MAX
    assert readable("linha\n" * 500 + "o erro no fim").endswith("o erro no fim")
