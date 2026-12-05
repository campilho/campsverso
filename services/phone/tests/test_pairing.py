"""O pareamento (o M29, ADR-0098): o código de uma vez, o prazo, os chutes e o `/start` sem
código."""

from datetime import datetime, timedelta
from itertools import cycle

from campsverso_phone.line import SAO_PAULO
from campsverso_phone.pairing import ALPHABET, LENGTH, Pairing, new_code

NOW = datetime(2026, 12, 5, 10, 0, tzinfo=SAO_PAULO)


def test_o_codigo_tem_oito_letras_sem_as_que_se_confundem() -> None:
    picks = cycle([0, 8, 31, 22])
    code = new_code(lambda _: next(picks))
    assert code == "AJ9YAJ9Y"
    assert len(new_code()) == LENGTH
    assert not set("0O1I") & set(ALPHABET)
    assert all(c in ALPHABET for c in new_code())


def test_o_codigo_certo_pareia_uma_vez_so() -> None:
    pairing = Pairing()
    assert pairing.offer("aj9yaj9y", NOW) == NOW + timedelta(minutes=10)
    assert pairing.waiting
    assert pairing.claim("oi, bot", NOW) == "not_start"
    assert pairing.claim("/start", NOW) == "no_code"  # o botão "Começar": não é chute
    assert pairing.claim("/start AJ9YAJ9Y", NOW + timedelta(minutes=9)) == "paired"
    assert not pairing.waiting
    assert pairing.claim("/start AJ9YAJ9Y", NOW) == "closed"


def test_o_link_do_bot_e_o_codigo_em_minusculas_tambem_valem() -> None:
    pairing = Pairing()
    pairing.offer("AJ9YAJ9Y", NOW)
    assert pairing.claim("  /start@campsverso_bot aj9yaj9y ", NOW) == "paired"


def test_o_codigo_vence_em_dez_minutos() -> None:
    pairing = Pairing()
    assert not pairing.live(NOW)
    pairing.offer("AJ9YAJ9Y", NOW)
    assert pairing.live(NOW + timedelta(minutes=9))
    assert not pairing.live(NOW + timedelta(minutes=10))  # a central oferece outro
    assert pairing.claim("/start AJ9YAJ9Y", NOW + timedelta(minutes=10)) == "expired"
    assert pairing.claim("/start AJ9YAJ9Y", NOW) == "closed"


def test_cinco_chutes_queimam_o_codigo_e_um_novo_recomeca_a_conta() -> None:
    pairing = Pairing()
    pairing.offer("AJ9YAJ9Y", NOW)
    assert [pairing.claim("/start AAAAAAAA", NOW) for _ in range(4)] == ["wrong"] * 4
    pairing.offer("BBBBBBBB", NOW)  # a tela mostrou outro: a conta recomeça
    assert [pairing.claim("/start AAAAAAAA", NOW) for _ in range(5)] == ["wrong"] * 4 + ["burned"]
    assert pairing.claim("/start BBBBBBBB", NOW) == "closed"
