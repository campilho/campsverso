"""O gateway com e sem o login (o M33, ADR-0104): ele recusa subir sem as pessoas ou sem a chave."""

import ipaddress
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_adapters.access import LOCAL_OWNER, AccessError
from campsverso_adapters.certificate import Names, write
from campsverso_gateway.main import access, home_network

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


NOW = datetime(2026, 12, 15, 12, tzinfo=UTC)
MAC = Names(("mac.local",), (ipaddress.ip_address("192.168.0.20"),))


def test_sem_a_rede_de_casa_nada_muda(tmp_path: Path) -> None:
    assert home_network(False, False, 8766, tmp_path, NOW) is None


def test_a_rede_de_casa_sem_login_nao_sobe(tmp_path: Path) -> None:
    write(tmp_path, MAC, NOW)

    with pytest.raises(AccessError, match=r"gateway\.login"):
        home_network(True, False, 8766, tmp_path, NOW)


def test_a_rede_de_casa_sem_certificado_nao_sobe(tmp_path: Path) -> None:
    with pytest.raises(AccessError, match="make certificado"):
        home_network(True, True, 8766, tmp_path / "nada", NOW)


def test_a_rede_de_casa_com_o_certificado_vencido_nao_sobe(tmp_path: Path) -> None:
    write(tmp_path, MAC, NOW)

    with pytest.raises(AccessError, match="venceu"):
        home_network(True, True, 8766, tmp_path, NOW + timedelta(days=400))


def test_a_rede_de_casa_aceita_os_nomes_do_certificado(tmp_path: Path) -> None:
    write(tmp_path, MAC, NOW)

    lan = home_network(True, True, 8766, tmp_path, NOW)

    assert lan is not None
    assert (lan.port, lan.names) == (8766, ("mac.local", "192.168.0.20"))
