"""O livro da linha (o M29, ADR-0098), em memória e em SQLite: o pareamento, o `offset` que nunca
volta, a mensagem que entra uma vez só, as tentativas, o estado e o que sobrevive a uma subida."""

import sqlite3
from collections.abc import Iterator
from contextlib import closing
from dataclasses import replace
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest

from campsverso_adapters import MemoryPhoneLedger, SqlitePhoneLedger
from campsverso_ports import OutgoingRow, PhoneButton, PhoneLedger

AT = datetime(2026, 12, 5, 13, 0, tzinfo=UTC)
SAO_PAULO = timezone(timedelta(hours=-3))


def _hand(key: str = "mao-001", at: datetime = AT) -> OutgoingRow:
    return OutgoingRow(
        key=key,
        kind="hand",
        chat_id=4242,
        text="O Tiago pergunta no pedido 3: um arquivo por dia ou um só?",
        buttons=(PhoneButton("um por dia", f"{key}:1"), PhoneButton("um só", f"{key}:2")),
        created_at=at,
        hand_id=key,
    )


@pytest.fixture(params=["memoria", "sqlite"])
def ledger(request: pytest.FixtureRequest) -> Iterator[PhoneLedger]:
    if request.param == "memoria":
        yield MemoryPhoneLedger()
        return
    opened = SqlitePhoneLedger(":memory:")
    yield opened
    opened.close()


def test_o_pareamento_e_o_offset(ledger: PhoneLedger) -> None:
    assert (ledger.paired(), ledger.offset()) == (None, None)
    ledger.pair(4242)
    ledger.pair(5151)  # um pareamento novo troca o anterior
    ledger.advance(500)
    ledger.advance(503)
    ledger.advance(501)  # nunca anda para trás
    assert (ledger.paired(), ledger.offset()) == (5151, 504)


def test_o_fusivel_aberto_fica_guardado_ate_o_religar(ledger: PhoneLedger) -> None:
    assert ledger.blown() is None
    ledger.blow(AT.astimezone(SAO_PAULO))
    assert ledger.blown() == AT
    ledger.blow(None)
    assert ledger.blown() is None


def test_as_marcas_guardam_uma_hora_por_nome(ledger: PhoneLedger) -> None:
    assert ledger.mark("quieto") is None
    ledger.set_mark("quieto", AT.astimezone(SAO_PAULO))
    ledger.set_mark("visto:teto:total:40.0", AT)
    ledger.set_mark("quieto", AT + timedelta(hours=2))  # a marca nova troca a anterior
    assert ledger.mark("quieto") == AT + timedelta(hours=2)
    assert ledger.mark("visto:teto:total:40.0") == AT
    ledger.set_mark("quieto", None)
    ledger.set_mark("nunca", None)  # tirar o que não há: nada muda
    assert (ledger.mark("quieto"), ledger.blown()) == (None, None)
    with pytest.raises(ValueError, match="fuso"):
        ledger.set_mark("quieto", datetime(2026, 12, 5, 10, 0))


def test_a_mensagem_entra_uma_vez_e_anda_da_fila_ao_fim(ledger: PhoneLedger) -> None:
    assert ledger.enqueue(_hand())
    assert not ledger.enqueue(_hand())  # a mesma chave, depois de uma queda: nada muda
    assert ledger.enqueue(_hand("teto:2026-12-05"))
    assert [r.key for r in ledger.queued()] == ["mao-001", "teto:2026-12-05"]
    (first, _) = ledger.queued()
    assert first.buttons[1] == PhoneButton("um só", "mao-001:2")
    assert (first.state, first.attempts, first.hand_id) == ("queued", 0, "mao-001")
    assert (ledger.attempt("mao-001"), ledger.attempt("mao-001")) == (1, 2)
    ledger.mark_sent("mao-001", 17, AT + timedelta(minutes=1))
    ledger.mark_failed("teto:2026-12-05")
    assert ledger.queued() == []
    sent = ledger.by_phone_id(17)
    assert sent is not None
    assert (sent.state, sent.attempts, sent.sent_at) == ("sent", 2, AT + timedelta(minutes=1))
    assert ledger.by_phone_id(18) is None


def test_a_mensagem_na_fila_se_cancela_e_a_que_saiu_nao(ledger: PhoneLedger) -> None:
    # A mão respondida na tela antes de a pergunta sair (o passo 3): ela não sai mais.
    assert ledger.row("mao-001") is None
    assert not ledger.cancel("mao-001")
    ledger.enqueue(_hand())
    ledger.enqueue(_hand("mao-002"))
    ledger.mark_sent("mao-002", 18, AT)
    assert ledger.cancel("mao-001")
    assert not ledger.cancel("mao-001")
    assert not ledger.cancel("mao-002")  # já saiu: a central tira os botões
    canceled, sent = ledger.row("mao-001"), ledger.row("mao-002")
    assert canceled is not None
    assert sent is not None
    assert (canceled.state, sent.state, sent.phone_id) == ("canceled", "sent", 18)
    assert canceled.buttons == _hand().buttons
    assert ledger.queued() == []


def test_o_que_saiu_desde_uma_hora_em_qualquer_fuso(ledger: PhoneLedger) -> None:
    for minute in (0, 5, 9):
        key = f"mao-{minute:03d}"
        ledger.enqueue(_hand(key))
        ledger.mark_sent(key, 100 + minute, AT + timedelta(minutes=minute, microseconds=minute))
    since = (AT + timedelta(minutes=5)).astimezone(SAO_PAULO)  # 10:05 em São Paulo
    assert [r.key for r in ledger.sent_since(since)] == ["mao-005", "mao-009"]


def test_sem_fuso_a_data_e_recusada(ledger: PhoneLedger) -> None:
    with pytest.raises(ValueError, match="fuso"):
        ledger.enqueue(_hand(at=datetime(2026, 12, 5, 10, 0)))


def test_o_sqlite_guarda_tudo_para_a_subida_seguinte(tmp_path: Path) -> None:
    path = tmp_path / "dados" / "telefone.sqlite"
    first = SqlitePhoneLedger(path)
    first.pair(4242)
    first.advance(510)
    first.enqueue(_hand())
    first.attempt("mao-001")
    first.blow(AT)
    first.set_mark("quieto", AT)
    first.close()
    second = SqlitePhoneLedger(path)
    assert (second.paired(), second.offset(), second.blown()) == (4242, 511, AT)
    assert second.mark("quieto") == AT
    (row,) = second.queued()
    assert (row.key, row.attempts, row.created_at) == ("mao-001", 1, AT)
    assert not second.enqueue(_hand())
    second.close()


def test_a_foto_fica_na_fila_e_um_livro_de_antes_dela_ganha_a_coluna(tmp_path: Path) -> None:
    path = tmp_path / "telefone.sqlite"
    with closing(sqlite3.connect(path, autocommit=True)) as old:  # o livro da v0.4
        old.execute(
            "CREATE TABLE outgoing (seq INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, kind TEXT"
            " NOT NULL, chat_id INTEGER NOT NULL, text TEXT NOT NULL, buttons TEXT NOT NULL,"
            " created_at TEXT NOT NULL, hand_id TEXT, state TEXT NOT NULL, attempts INTEGER NOT"
            " NULL, phone_id INTEGER, sent_at TEXT)"
        )
        old.execute(
            "INSERT INTO outgoing (key, kind, chat_id, text, buttons, created_at, state, attempts)"
            " VALUES ('velha', 'alarm', 1, 'oi', '[]', ?, 'queued', 0)",
            (AT.isoformat(),),
        )
    for _ in range(2):  # a segunda subida já tem a coluna
        opened = SqlitePhoneLedger(path)
        opened.enqueue(replace(_hand("foto"), photo="/fotos/a.png"))
        assert [(r.key, r.photo) for r in opened.queued()] == [
            ("velha", None),
            ("foto", "/fotos/a.png"),
        ]
        opened.close()
