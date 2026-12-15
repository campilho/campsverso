"""A entrada (o M33, ADR-0104): o cookie assinado, a validade, a geração e a espera crescente."""

from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_adapters.access import (
    LOCAL_OWNER,
    Access,
    AccessError,
    LoginThrottle,
    SessionSigner,
    session_key,
)
from campsverso_ports import Person

KEY = bytes(range(32))
PASSWORD = "uma senha comprida"
CAMPS = Person(login="camps", name="Camps", role="owner", generation=1)


class Clock:
    def __init__(self, at: float = 1_000_000.0) -> None:
        self.at = at

    def __call__(self) -> float:
        return self.at


def access(tmp_path: Path, clock: Clock) -> tuple[Access, FileIdentity]:
    people = FileIdentity(tmp_path / "pessoas.json", cost=ScryptCost(n=2**10))
    people.add("camps", "Camps", "owner", PASSWORD)
    return Access(people, SessionSigner(KEY), now=clock), people


def test_a_sessao_assinada_volta_com_a_pessoa_e_a_geracao() -> None:
    signer = SessionSigner(KEY)

    session = signer.read(signer.issue(CAMPS, 100.0), 101.0)

    assert session is not None
    assert (session.login, session.generation) == ("camps", 1)
    assert session.expires == 100 + 30 * 86_400


def test_a_sessao_vencida_nao_vale() -> None:
    signer = SessionSigner(KEY, days=1)
    token = signer.issue(CAMPS, 0.0)

    assert signer.read(token, 86_399.0) is not None
    assert signer.read(token, 86_400.0) is None


def test_outra_chave_nao_le_a_sessao() -> None:
    token = SessionSigner(KEY).issue(CAMPS, 0.0)

    assert SessionSigner(bytes(32)).read(token, 1.0) is None


@given(st.text(max_size=200))
def test_nenhum_texto_qualquer_vira_sessao(token: str) -> None:
    assert SessionSigner(KEY).read(token, 0.0) is None


def test_mexer_no_conteudo_quebra_a_assinatura() -> None:
    signer = SessionSigner(KEY)
    payload, signature = signer.issue(CAMPS, 0.0).split(".")
    other = signer.issue(Person("ana", "Ana", "owner", 1), 0.0).split(".")[0]

    assert signer.read(f"{other}.{signature}", 1.0) is None
    assert signer.read(f"{payload}.{signature}x", 1.0) is None


def test_a_chave_curta_ou_ausente_e_recusada() -> None:
    with pytest.raises(AccessError, match="make secrets"):
        session_key(None)
    with pytest.raises(AccessError, match="hexadecimal"):
        session_key("zz")
    with pytest.raises(AccessError, match="32 bytes"):
        session_key("ab" * 16)
    assert session_key("ab" * 32) == bytes([0xAB]) * 32


def test_a_espera_dobra_a_cada_erro_e_para_em_cinco_minutos() -> None:
    throttle = LoginThrottle()
    keys = ("login:camps",)
    waits: list[float] = []
    for _ in range(12):
        throttle.failed(keys, 0.0)
        waits.append(throttle.wait(keys, 0.0))

    assert waits[:5] == [1, 2, 4, 8, 16]
    assert waits[-1] == 300
    assert throttle.wait(keys, 300.0) == 0


def test_o_acerto_zera_a_espera() -> None:
    throttle = LoginThrottle()
    throttle.failed(("login:camps", "ip:1"), 0.0)

    throttle.succeeded(("login:camps", "ip:1"))

    assert throttle.wait(("login:camps", "ip:1"), 0.0) == 0


def test_entra_com_a_senha_certa_e_a_sessao_diz_quem_e(tmp_path: Path) -> None:
    clock = Clock()
    gate, _ = access(tmp_path, clock)

    entry = gate.enter("Camps ", PASSWORD, "10.0.0.2")

    assert entry.ok
    assert gate.who(entry.token) == CAMPS


def test_a_senha_errada_e_o_login_que_nao_existe_dao_a_mesma_espera(tmp_path: Path) -> None:
    clock = Clock()
    gate, _ = access(tmp_path, clock)

    wrong = gate.enter("camps", "senha errada demais", "10.0.0.2")
    clock.at += 10
    nobody = gate.enter("ninguem", PASSWORD, "10.0.0.3")

    assert (wrong.ok, wrong.token, wrong.wait) == (False, None, 1.0)
    assert (nobody.ok, nobody.token, nobody.wait) == (False, None, 1.0)


def test_durante_a_espera_nem_a_senha_certa_entra(tmp_path: Path) -> None:
    clock = Clock()
    gate, _ = access(tmp_path, clock)
    gate.enter("camps", "senha errada demais", "10.0.0.2")
    gate.enter("camps", "senha errada demais", "10.0.0.2")  # ainda na espera: não conta

    early = gate.enter("camps", PASSWORD, "10.0.0.9")
    clock.at += 1
    late = gate.enter("camps", PASSWORD, "10.0.0.9")

    assert not early.ok
    assert early.held
    assert early.wait == pytest.approx(1.0)
    assert late.ok


def test_o_mesmo_endereco_tentando_logins_diferentes_tambem_espera(tmp_path: Path) -> None:
    clock = Clock()
    gate, _ = access(tmp_path, clock)
    gate.enter("ana", PASSWORD, "10.0.0.2")

    assert gate.enter("camps", PASSWORD, "10.0.0.2").wait > 0
    assert gate.enter("camps", PASSWORD, "10.0.0.3").ok


def test_subir_a_geracao_derruba_a_sessao(tmp_path: Path) -> None:
    clock = Clock()
    gate, people = access(tmp_path, clock)
    token = gate.enter("camps", PASSWORD, "10.0.0.2").token

    people.change("camps", sign_out=True)

    assert gate.who(token) is None


def test_tirar_a_pessoa_derruba_a_sessao(tmp_path: Path) -> None:
    clock = Clock()
    gate, people = access(tmp_path, clock)
    token = gate.enter("camps", PASSWORD, "10.0.0.2").token

    people.remove("camps")

    assert gate.who(token) is None


def test_o_papel_novo_vale_na_sessao_aberta(tmp_path: Path) -> None:
    clock = Clock()
    gate, people = access(tmp_path, clock)
    token = gate.enter("camps", PASSWORD, "10.0.0.2").token

    people.change("camps", role="guest")

    person = gate.who(token)
    assert person is not None
    assert person.role == "guest"


def test_sem_login_toda_tela_e_o_proprietario_local() -> None:
    gate = Access.open()

    assert not gate.required
    assert gate.who(None) == LOCAL_OWNER
    assert gate.enter("", "", "").person == LOCAL_OWNER
    assert LOCAL_OWNER.controller == "human/camps-browser"


def test_o_login_pede_as_pessoas_e_a_chave_juntas(tmp_path: Path) -> None:
    with pytest.raises(AccessError):
        Access(None, SessionSigner(KEY))
