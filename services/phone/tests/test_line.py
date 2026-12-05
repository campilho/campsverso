"""As regras da linha (o M29, ADR-0098): o horário, a cota do dia, o fusível de saída e o de
entrada, o `/religar`, o `/quieto`, as tentativas, a volta depois de uma subida e quem é ouvido."""

from datetime import UTC, datetime, timedelta

import pytest

from campsverso_phone.line import SAO_PAULO, Line, LineRules, from_user, in_hours, next_open
from campsverso_ports import OutgoingRow, PhoneUpdate

RULES = LineRules()


def sp(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, day, hour, minute, tzinfo=SAO_PAULO)


def test_o_horario_das_maos_e_a_proxima_abertura() -> None:
    assert not in_hours(sp(5, 7, 59), RULES)
    assert in_hours(sp(5, 8), RULES)
    assert in_hours(sp(5, 21, 59), RULES)
    assert not in_hours(sp(5, 22), RULES)
    assert in_hours(sp(5, 12).astimezone(UTC), RULES)  # 15:00 em UTC é meio-dia em São Paulo
    assert next_open(sp(5, 23, 30), RULES) == sp(6, 8)
    assert next_open(sp(6, 2), RULES) == sp(6, 8)
    assert next_open(sp(6, 2).astimezone(UTC), RULES) == sp(6, 8)
    with pytest.raises(ValueError, match="fuso"):
        in_hours(datetime(2026, 12, 5, 9, 0), RULES)


def test_fora_do_horario_a_mao_espera_e_o_resto_passa() -> None:
    line = Line()
    night = sp(5, 23)
    waiting = line.decide("hand", night)
    assert (waiting.verdict, waiting.reason, waiting.until) == ("wait", "hours", sp(6, 8))
    assert line.decide("reply", night).verdict == "send"  # a resposta a um /estado
    assert line.decide("alarm", night).verdict == "send"


def test_a_cota_do_dia_sem_os_alarmes() -> None:
    line = Line()
    start = sp(5, 8)
    for i in range(20):
        at = start + timedelta(minutes=11 * i)  # devagar, longe do fusível
        assert line.decide("hand", at).verdict == "send"
        line.sent("hand", at)
        line.sent("alarm", at)  # os alarmes não gastam a cota
    late = start + timedelta(hours=5)
    assert line.today(late) == 20
    dropped = line.decide("hand", late)
    assert (dropped.verdict, dropped.reason) == ("drop", "quota")
    assert line.decide("reply", late).reason == "quota"
    assert line.decide("alarm", late).verdict == "send"
    # O dia de São Paulo vira à meia-noite de lá, não à de UTC.
    assert line.today(sp(5, 23, 59)) == 20
    assert line.today(sp(6, 0, 1)) == 0
    assert line.decide("hand", sp(6, 8)).verdict == "send"


def test_o_setimo_em_dez_minutos_abre_o_fusivel_com_um_alarme_so() -> None:
    line = Line()
    start = sp(5, 9)
    for i in range(6):
        line.sent("hand" if i % 2 else "reply", start + timedelta(minutes=i))
    seventh = line.decide("hand", start + timedelta(minutes=6))
    assert (seventh.verdict, seventh.reason) == ("wait", "fuse")
    assert seventh.opened is not None
    assert seventh.opened.alarm() == (
        "Fusível aberto: 7 mensagens saindo em 10 min. A linha fica parada até o /religar."
    )
    assert line.blown == start + timedelta(minutes=6)
    # Aberto, nada mais sai, nem alarme, e nenhum outro alarme de fusível nasce.
    for kind in ("hand", "reply", "alarm"):
        again = line.decide(kind, start + timedelta(hours=3))
        assert (again.verdict, again.reason, again.opened) == ("wait", "fuse", None)
    line.reset()
    assert line.blown is None
    assert line.decide("hand", start + timedelta(minutes=7)).verdict == "send"


def test_seis_espalhados_nao_abrem() -> None:
    line = Line()
    start = sp(5, 9)
    for i in range(12):
        at = start + timedelta(minutes=2 * i)
        assert line.decide("hand", at).verdict == "send"
        line.sent("hand", at)


def test_mais_de_trinta_chegando_abrem_o_fusivel_de_entrada() -> None:
    line = Line()
    start = sp(5, 9)
    opened = [line.heard(start + timedelta(seconds=10 * i)) for i in range(31)]
    assert opened[:30] == [None] * 30
    fuse = opened[30]
    assert fuse is not None
    assert (fuse.side, fuse.count) == ("in", 31)
    assert "31 mensagens chegando em 10 min" in fuse.alarm()
    assert line.heard(start + timedelta(minutes=6)) is None  # já aberto: nada de novo
    assert line.decide("reply", start + timedelta(minutes=6)).reason == "fuse"


def test_as_tentativas_esperam_e_param_na_terceira() -> None:
    line = Line()
    now = sp(5, 9)
    first = line.retry(1, now)
    assert (first.verdict, first.until) == ("wait", now + timedelta(seconds=5))
    assert line.retry(2, now).until == now + timedelta(seconds=10)
    assert line.retry(1, now, asked=7.0).until == now + timedelta(seconds=7)  # o 429 da linha
    last = line.retry(3, now)
    assert (last.verdict, last.reason) == ("drop", "attempts")


def _row(key: str, kind: str, at: datetime | None) -> OutgoingRow:
    return OutgoingRow(
        key=key,
        kind="alarm" if kind == "alarm" else "hand",
        chat_id=4242,
        text="?",
        buttons=(),
        created_at=sp(5, 8),
        state="sent" if at else "queued",
        sent_at=at,
    )


def test_a_volta_depois_de_uma_subida_conta_o_que_ja_saiu() -> None:
    start = sp(5, 9)
    sent = [_row(f"mao-{i:03d}", "hand", start + timedelta(minutes=i)) for i in range(5, -1, -1)]
    sent.append(_row("teto:2026-12-05", "alarm", start))
    sent.append(_row("mao-999", "hand", None))  # ainda na fila: não conta
    line = Line.restored(RULES, sent)
    assert line.today(start) == 6
    assert line.decide("hand", start + timedelta(minutes=6, seconds=30)).reason == "fuse"
    assert Line.restored(RULES, [], blown=start).decide("alarm", start).reason == "fuse"


def test_so_o_usuario_e_ouvido() -> None:
    mine = PhoneUpdate(1, 4242, "text", text="/estado")
    assert from_user(mine, 4242)
    assert not from_user(mine, None)  # antes do pareamento, ninguém
    assert not from_user(PhoneUpdate(2, 777, "text", text="oi"), 4242)
    assert not from_user(PhoneUpdate(3, 4242, "text", text="eco", from_bot=True), 4242)
    assert not from_user(PhoneUpdate(4, None, "other"), 4242)


def test_quieta_a_mao_espera_e_o_alarme_e_a_resposta_passam() -> None:
    line = Line(quiet=sp(5, 14))
    waiting = line.decide("hand", sp(5, 12))
    assert (waiting.verdict, waiting.reason, waiting.until) == ("wait", "quiet", sp(5, 14))
    assert line.decide("alarm", sp(5, 12)).verdict == "send"
    assert line.decide("reply", sp(5, 12)).verdict == "send"
    assert line.quiet(sp(5, 12)) == sp(5, 14)
    assert line.quiet(sp(5, 14)) is None  # a hora marcada já é de tocar
    assert line.decide("hand", sp(5, 14)).verdict == "send"
    line.hush(sp(5, 23))
    assert line.decide("hand", sp(5, 22, 30)).reason == "quiet"
    assert line.decide("hand", sp(5, 23, 30)).reason == "hours"  # o silêncio acaba fora do horário
    line.hush(None)
    assert line.decide("hand", sp(5, 13)).verdict == "send"
