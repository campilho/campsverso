"""A fatia do pytest no CI (ADR-0111): o CI roda os testes em várias máquinas ao mesmo tempo, e cada
uma fica com uma fatia.

No CI, `make test-py PYTEST_ARGS="-p campsverso_testkit.fatia --fatia 2/4"` carrega o plugin e diz
a fatia daquela máquina. Cada teste vai para uma fatia só, pelo CRC32 do id dele, então as fatias
juntas são o conjunto inteiro, sem repetir nenhum. Sem `--fatia`, o plugin não faz nada: a máquina
local roda tudo, como sempre.

A fatia vem pela linha de comando, e não por uma variável de ambiente: o xdist passa a opção aos
processos dele, e um pytest que um teste roda por dentro (o robô testador) não a herda. Com a
variável, esse pytest de dentro pulava os próprios testes (o ensaio de 25/dez).
"""

import zlib
from typing import cast

import pytest

OPTION = "--fatia"


def parse(spec: str) -> tuple[int, int]:
    """`"2/4"` vira `(2, 4)`: a fatia 2 de 4, contadas a partir de 1."""
    wrong = ValueError(f"{OPTION} {spec!r}: use N/M, com 1 <= N <= M")
    index, _, total = spec.partition("/")
    try:
        number, count = int(index), int(total)
    except ValueError:
        raise wrong from None
    if count < 1 or not 1 <= number <= count:
        raise wrong
    return number, count


def in_slice(nodeid: str, number: int, count: int) -> bool:
    """O teste é desta fatia."""
    return zlib.crc32(nodeid.encode()) % count == number - 1


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(OPTION, default=None, help="a fatia desta máquina, N/M (ADR-0111)")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    spec = cast(str | None, config.getoption(OPTION))
    if not spec:
        return
    number, count = parse(spec)
    keep = [item for item in items if in_slice(item.nodeid, number, count)]
    drop = [item for item in items if not in_slice(item.nodeid, number, count)]
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = keep
