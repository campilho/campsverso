"""A porteira do computador do dev (ADR-0096, decisão 5): a única saída da rede interna.

Repassa uma porta só para um destino só: o que chega em `0.0.0.0:<escuta>` vai para
`<destino>:<porta>`, a porta das mãos no Mac. Não lê o pedido, não escolhe o destino e não guarda
nada; a alfândega e a medida ficam na porta das mãos.

Só a biblioteca padrão: o adaptador do Docker manda este código para rodar num contêiner pequeno,
sem privilégios (`python3 -I -c <código> <escuta> <destino> <porta>`).
"""

import asyncio
import contextlib
import sys

CHUNK = 65536


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(CHUNK):
            writer.write(data)
            await writer.drain()
    except ConnectionError:
        pass
    finally:
        with contextlib.suppress(Exception):
            writer.close()


async def serve(listen: int, host: str, port: int) -> None:
    async def handle(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            upstream_reader, upstream_writer = await asyncio.open_connection(host, port)
        except OSError:
            writer.close()
            return
        await asyncio.gather(
            _pipe(reader, upstream_writer), _pipe(upstream_reader, writer), return_exceptions=True
        )

    # Todas as interfaces do contêiner da porteira, que só está na rede interna dos computadores.
    server = await asyncio.start_server(handle, "0.0.0.0", listen)  # noqa: S104
    async with server:
        await server.serve_forever()


def main(argv: list[str]) -> int:
    listen, host, port = int(argv[1]), argv[2], int(argv[3])
    asyncio.run(serve(listen, host, port))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
