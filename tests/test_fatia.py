"""A fatia do pytest no CI (ADR-0111): as fatias cobrem todos os testes, cada um uma vez só."""

import pytest

from campsverso_testkit.fatia import in_slice, parse

IDS = [f"services/x/tests/test_{n}.py::test_caso[{n % 7}]" for n in range(500)]


def test_cada_teste_cai_numa_fatia_so() -> None:
    for count in (1, 2, 3, 4, 6):
        for nodeid in IDS:
            assert sum(in_slice(nodeid, number, count) for number in range(1, count + 1)) == 1


def test_as_fatias_dividem_por_igual() -> None:
    sizes = [sum(in_slice(nodeid, number, 4) for nodeid in IDS) for number in range(1, 5)]
    assert sum(sizes) == len(IDS)
    assert min(sizes) > len(IDS) / 4 * 0.75


def test_a_fatia_se_le_do_texto() -> None:
    assert parse("2/4") == (2, 4)
    assert parse("1/1") == (1, 1)
    for spec in ("0/4", "5/4", "1/0", "a/4"):
        with pytest.raises(ValueError, match="PYTEST_FATIA"):
            parse(spec)
