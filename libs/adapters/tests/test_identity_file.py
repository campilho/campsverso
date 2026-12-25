"""O arquivo das pessoas (o M33, ADR-0104): o hash, a geração, a senha curta e a permissão."""

import json
import os
import stat
from pathlib import Path

import pytest

from campsverso_adapters import FileIdentity, IdentityFileError, ScryptCost
from campsverso_adapters.identity_file import hash_password, password_matches

SMALL = ScryptCost(n=2**10, r=8, p=1)  # o N do escritório leva 0,18 s; nos testes, um pequeno
PASSWORD = "uma senha comprida"


def identity(tmp_path: Path) -> FileIdentity:
    return FileIdentity(tmp_path / "privado" / "pessoas.json", cost=SMALL)


def test_a_pessoa_entra_com_a_senha_dela(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("camps", "Camps", "owner", PASSWORD)

    person = people.check("camps", PASSWORD)

    assert person is not None
    assert (person.login, person.name, person.role, person.generation) == (
        "camps",
        "Camps",
        "owner",
        1,
    )
    assert person.controller == "human/camps"
    assert not person.teaches


def test_a_senha_errada_e_o_login_que_nao_existe_dao_o_mesmo_nada(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("camps", "Camps", "owner", PASSWORD)

    assert people.check("camps", PASSWORD + "!") is None
    assert people.check("ninguem", PASSWORD) is None
    assert people.check("camps", "") is None


def test_o_arquivo_guarda_o_hash_e_nunca_a_senha(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("camps", "Camps", "owner", PASSWORD)

    text = people.path.read_text(encoding="utf-8")
    entry = json.loads(text)["people"]["camps"]

    assert PASSWORD not in text
    assert entry["password"]["scheme"] == "scrypt"
    assert (entry["password"]["n"], entry["password"]["r"], entry["password"]["p"]) == (
        2**10,
        8,
        1,
    )
    assert stat.S_IMODE(people.path.stat().st_mode) == 0o600


def test_o_mesmo_sal_da_o_mesmo_hash_e_sais_diferentes_nao() -> None:
    salt = bytes(16)
    first = hash_password(PASSWORD, SMALL, salt)

    assert hash_password(PASSWORD, SMALL, salt) == first
    assert hash_password(PASSWORD, SMALL)["hash"] != hash_password(PASSWORD, SMALL)["hash"]
    assert password_matches(PASSWORD, first)
    assert not password_matches(PASSWORD, {**first, "scheme": "md5"})


def test_o_custo_do_escritorio_e_o_minimo_da_owasp() -> None:
    cost = ScryptCost()

    assert (cost.n, cost.r, cost.p) == (2**17, 8, 1)
    assert cost.maxmem == 256 * 1024 * 1024


def test_cada_senha_guarda_o_proprio_custo(tmp_path: Path) -> None:
    path = tmp_path / "pessoas.json"
    FileIdentity(path, cost=SMALL).add("camps", "Camps", "owner", PASSWORD)

    # Um gateway com outro custo ainda confere a senha antiga.
    assert FileIdentity(path, cost=ScryptCost(n=2**11)).check("camps", PASSWORD) is not None


@pytest.mark.parametrize(
    "password",
    ["curta", "onze letras", " com espaco no começo", "com espaco no fim "],
)
def test_a_senha_curta_ou_com_espaco_na_ponta_e_recusada(tmp_path: Path, password: str) -> None:
    with pytest.raises(IdentityFileError):
        identity(tmp_path).add("camps", "Camps", "owner", password)


@pytest.mark.parametrize("login", ["C", "Camps", "1camps", "camps!", "a" * 33, "human/camps"])
def test_o_login_errado_e_recusado(tmp_path: Path, login: str) -> None:
    with pytest.raises(IdentityFileError):
        identity(tmp_path).add(login, "Camps", "owner", PASSWORD)


def test_o_papel_errado_e_recusado(tmp_path: Path) -> None:
    with pytest.raises(IdentityFileError):
        identity(tmp_path).add("camps", "Camps", "admin", PASSWORD)  # type: ignore[arg-type]


def test_a_mesma_pessoa_duas_vezes_e_recusada(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("camps", "Camps", "owner", PASSWORD)

    with pytest.raises(IdentityFileError, match="já existe"):
        people.add("camps", "Outro", "guest", PASSWORD)


def test_trocar_a_senha_sobe_a_geracao(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("camps", "Camps", "owner", PASSWORD)

    changed = people.change("camps", password="outra senha comprida")

    assert changed.generation == 2
    assert people.check("camps", PASSWORD) is None
    assert people.check("camps", "outra senha comprida") is not None


def test_sair_de_todos_os_aparelhos_sobe_a_geracao_sem_trocar_a_senha(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("ana", "Ana", "player", PASSWORD)

    people.change("ana", sign_out=True)

    person = people.person("ana")
    assert person is not None
    assert person.generation == 2
    assert people.check("ana", PASSWORD) is not None


def test_mudar_o_papel_e_o_nome_nao_derruba_as_sessoes(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("ana", "Ana", "guest", PASSWORD)

    changed = people.change("ana", role="player", name="Ana Clara", teaches=True)

    assert (changed.role, changed.name, changed.generation, changed.teaches) == (
        "player",
        "Ana Clara",
        1,
        True,
    )


def test_tirar_a_pessoa(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("ana", "Ana", "guest", PASSWORD)
    people.add("camps", "Camps", "owner", PASSWORD)

    people.remove("ana")

    assert [person.login for person in people.people()] == ["camps"]
    with pytest.raises(IdentityFileError):
        people.remove("ana")


def test_o_gateway_no_ar_ve_a_mudanca_do_make_pessoa(tmp_path: Path) -> None:
    path = tmp_path / "pessoas.json"
    gateway = FileIdentity(path, cost=SMALL)
    terminal = FileIdentity(path, cost=SMALL)
    terminal.add("camps", "Camps", "owner", PASSWORD)
    assert gateway.person("camps") is not None

    terminal.change("camps", sign_out=True)
    os.utime(path, (1, 1))  # a data de mudança pode empatar no mesmo instante

    person = gateway.person("camps")
    assert person is not None
    assert person.generation == 2


def test_sem_o_arquivo_ninguem_entra(tmp_path: Path) -> None:
    people = identity(tmp_path)

    assert people.check("camps", PASSWORD) is None
    assert people.people() == []


def test_o_arquivo_aberto_a_outros_usuarios_e_recusado(tmp_path: Path) -> None:
    people = identity(tmp_path)
    people.add("camps", "Camps", "owner", PASSWORD)
    people.path.chmod(0o644)

    with pytest.raises(IdentityFileError, match="chmod 600"):
        identity(tmp_path).person("camps")


def test_o_arquivo_estragado_e_recusado(tmp_path: Path) -> None:
    path = tmp_path / "pessoas.json"
    path.write_text('{"version": 1, "people": {"camps": {"role": "rei"}}}', encoding="utf-8")
    path.chmod(0o600)

    with pytest.raises(IdentityFileError, match="papel errado"):
        FileIdentity(path, cost=SMALL).person("camps")


def test_a_regra_da_senha_traz_o_minimo_de_hoje() -> None:
    """O texto fixo da regra (o alerta do CodeQL) acompanha o `PASSWORD_MIN`."""
    from campsverso_adapters.identity_file import RULE_TEXT
    from campsverso_ports import PASSWORD_MIN

    assert f"{PASSWORD_MIN} caracteres" in RULE_TEXT
