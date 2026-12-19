"""A entrada da homologação (o M35, ADR-0106): a única porta entre o navegador do proprietário e a
pilha do ramo de um projeto, que roda código que nenhum humano leu ainda.

O navegador manda a qualquer porta de `127.0.0.1` os cookies de `127.0.0.1`, e o do escritório vivo
é um deles. Por isso, nenhum pedido passa com o `Cookie` nem com o `Authorization`: cada conexão
leva um pedido só (o `Connection: close`), com o cabeçalho limpo, e o WebSocket segue aberto depois
dele. A resposta também não grava cookie: o `Set-Cookie` sai.

Só a biblioteca padrão: o adaptador manda este código para um contêiner pequeno, sem privilégios
(`python3 -I -c <código> <escuta> <destino> <porta>`).
"""

import asyncio
import contextlib
import sys

CHUNK = 65536
HEAD_MAX = 65536
HEAD_SECONDS = 15.0
REQUEST_DROP = (b"cookie", b"authorization", b"proxy-authorization")
RESPONSE_DROP = (b"set-cookie",)


def clean(head: bytes, drop: tuple[bytes, ...], *, close: bool) -> bytes:
    """O cabeçalho sem as linhas de `drop`; com `close`, uma conexão por pedido, menos a que sobe
    para um WebSocket. Uma linha dobrada (a continuação, obsoleta) sai junto da dela."""
    first, *lines = head.removesuffix(b"\r\n\r\n").split(b"\r\n")
    kept: list[bytes] = []
    upgrade = skipping = False
    for line in lines:
        if line[:1] in (b" ", b"\t"):
            if not skipping:
                kept.append(line)
            continue
        name, _, value = line.partition(b":")
        name = name.strip().lower()
        upgrade = upgrade or (name == b"upgrade" and value.strip().lower() == b"websocket")
        skipping = name in drop
        if not skipping:
            kept.append(line)
    if close and not upgrade:
        kept = [k for k in kept if k.partition(b":")[0].strip().lower() != b"connection"]
        kept.append(b"Connection: close")
    return b"\r\n".join([first, *kept]) + b"\r\n\r\n"


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    with contextlib.suppress(ConnectionError):
        while data := await reader.read(CHUNK):
            writer.write(data)
            await writer.drain()
    with contextlib.suppress(Exception):
        writer.close()


async def _clean_head(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    drop: tuple[bytes, ...],
    *,
    close: bool,
) -> None:
    head = await reader.readuntil(b"\r\n\r\n")
    writer.write(clean(head, drop, close=close))
    await writer.drain()


async def serve(listen: int, host: str, port: int, bind: str = "0.0.0.0") -> None:  # noqa: S104
    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        upstream: asyncio.StreamWriter | None = None
        try:
            answers, upstream = await asyncio.open_connection(host, port, limit=HEAD_MAX)
            async with asyncio.timeout(HEAD_SECONDS):
                await _clean_head(reader, upstream, REQUEST_DROP, close=True)
            body = asyncio.create_task(_pipe(reader, upstream))
            try:
                await _clean_head(answers, writer, RESPONSE_DROP, close=False)
                await _pipe(answers, writer)
            finally:
                body.cancel()
        except (
            OSError,
            TimeoutError,
            asyncio.IncompleteReadError,
            asyncio.LimitOverrunError,
        ):
            pass
        finally:
            for side in (writer, upstream):
                if side is not None:
                    with contextlib.suppress(Exception):
                        side.close()

    server = await asyncio.start_server(handle, bind, listen, limit=HEAD_MAX)
    async with server:
        await server.serve_forever()


def main(argv: list[str]) -> int:
    asyncio.run(serve(int(argv[1]), argv[2], int(argv[3])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
