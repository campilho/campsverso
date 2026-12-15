"""O gateway com e sem o login (o M33, ADR-0104): ele recusa subir sem as pessoas ou sem a chave."""

from pathlib import Path

import pytest

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_adapters.access import LOCAL_OWNER, AccessError
from campsverso_gateway.main import access

KEY = {"GATEWAY_SESSION_KEY": "ab" * 32}


def test_sem_login_toda_tela_e_o_proprietario_local(tmp_path: Path) -> None:
    gate = access(False, tmp_path / "nada.json", {})

    assert not gate.required
    assert gate.who(None) == LOCAL_OWNER


def test_com_login_e_sem_ninguem_o_gateway_nao_sobe(tmp_path: Path) -> None:
    with pytest.raises(AccessError, match="make pessoa"):
        access(True, tmp_path / "pessoas.json", KEY)


def test_com_login_e_sem_a_chave_o_gateway_nao_sobe(tmp_path: Path) -> None:
    people = tmp_path / "pessoas.json"
    FileIdentity(people, cost=ScryptCost(n=2**10)).add("camps", "Camps", "owner", "x" * 12)

    with pytest.raises(AccessError, match="make secrets"):
        access(True, people, {})


def test_o_arquivo_aberto_a_outros_impede_a_subida(tmp_path: Path) -> None:
    people = tmp_path / "pessoas.json"
    FileIdentity(people, cost=ScryptCost(n=2**10)).add("camps", "Camps", "owner", "x" * 12)
    people.chmod(0o644)

    with pytest.raises(AccessError, match="chmod 600"):
        access(True, people, KEY)


def test_com_as_pessoas_e_a_chave_a_entrada_pede_a_sessao(tmp_path: Path) -> None:
    people = tmp_path / "pessoas.json"
    FileIdentity(people, cost=ScryptCost(n=2**10)).add("camps", "Camps", "owner", "x" * 12)

    gate = access(True, people, KEY)

    assert gate.required
    assert gate.who(None) is None
