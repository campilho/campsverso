"""O teste do laço (o M29, ADR-0098; o plano, §4): o laço de 24/nov, de propósito, contra as travas.

Três devs que perguntam de novo a cada resposta, o gerente-script que leva cada mão ao telefone, a
central da linha com o Telegram falso e um usuário falso que responde na hora a tudo e ainda manda
um recado a cada resposta. Em memória e no modo máximo; o relógio da central anda com o do mundo, de
minuto em minuto. Confere que as mensagens ficam abaixo das cotas, que nenhum recado chega a um dev,
que o fusível abre uma vez, com um alarme só, e que o `/religar` volta tudo."""

import asyncio
import json
from datetime import datetime
from pathlib import Path

import pytest

from campsverso_adapters import (
    FakeWallClock,
    MemoryPhoneCheck,
    MemoryPhoneLedger,
    MemoryTelemetry,
    TelegramPhone,
)
from campsverso_adapters.phone_fake_telegram import USER, FakeTelegram, Sent
from campsverso_phone.central import PhoneCentral
from campsverso_ports import Envelope
from campsverso_testkit.pipeline import Pipeline
from campsverso_tools.limits_report import collect, render

DEVS = {"tiago": "Tiago", "kenji": "Kenji", "livia": "Lívia"}
QUESTION = "Pergunta: um arquivo por dia, ou um só? (Um por dia/Um só)"
NOTE = "Valeu, segue assim."
TICKETS = [
    {
        "at": "09:30",
        "title": f"Os recados de {name}",
        "description": f"Guardar os recados do dia num arquivo.\n{QUESTION}",
        "acceptance": "Os recados de hoje no arquivo.",
        "size": "M",
        "assignee": dev,
    }
    for dev, name in DEVS.items()
]
UNTIL = "13:00"


class User:
    """O usuário falso: toca o primeiro botão de cada pergunta e manda um recado logo depois; ao
    ver o alarme do fusível, manda o `/religar`, uma vez."""

    def __init__(self, telegram: FakeTelegram) -> None:
        self.telegram = telegram
        self.seen = 0
        self.relit = False

    def react(self) -> None:
        for message in self.telegram.sent[self.seen :]:
            self._read(message)
        self.seen = len(self.telegram.sent)

    def _read(self, message: Sent) -> None:
        if message.buttons:
            data = str(message.buttons[0][0]["callback_data"])
            self.telegram.taps(USER, message.message_id, data)
            self.telegram.says(USER, NOTE)
        elif message.text.startswith("Fusível aberto") and not self.relit:
            self.relit = True
            self.telegram.says(USER, "/religar")


async def _loop() -> tuple[Pipeline, FakeTelegram, PhoneCentral]:
    pipeline = Pipeline(
        cartridge="office_campsverso",
        dev_config={"asks_again": True},
        helper_config={"gerente": {"phones": True, "tickets": TICKETS}},
    )
    telegram, ledger, clock = FakeTelegram(), MemoryPhoneLedger(), FakeWallClock()
    ledger.pair(USER)
    central = PhoneCentral(
        pipeline.worldid,
        pipeline.bus,
        TelegramPhone(telegram.token, telegram.client()),
        ledger,
        MemoryPhoneCheck(),
        clock,
        pipeline.ids,
        MemoryTelemetry(),
        names=DEVS,
    )
    user = User(telegram)
    await central.start()
    await pipeline.start()
    minute = pipeline.core.calendar.ticks_per_minute
    start = pipeline.core.tick
    until = start + minute * (int(UNTIL[:2]) * 60 + int(UNTIL[3:]))
    await pipeline.run_until(start + minute * 9 * 60)  # até as 9h, nada a perguntar
    while pipeline.core.tick < until:
        await pipeline.run_until(pipeline.core.tick + minute)
        simtime = central.world.simtime
        assert simtime is not None
        ahead = (datetime.fromisoformat(simtime) - clock.now()).total_seconds()
        if ahead > 0:
            clock.advance(ahead)  # o relógio da linha é o do mundo
        await central.pump()
        user.react()
        await central.listen(0)
    await central.stop()
    assert central.failure is None
    return pipeline, telegram, central


@pytest.fixture(scope="module")
def loop() -> tuple[Pipeline, FakeTelegram, PhoneCentral]:
    """Uma manhã do laço, rodada uma vez para os testes do módulo, que só leem os fatos."""
    return asyncio.run(_loop())


def _facts(pipeline: Pipeline, kind: str) -> list[Envelope]:
    return [e for e in pipeline.envelopes if e["type"] == f"campsverso.{kind}"]


def test_o_laco_para_nas_cotas_e_o_fusivel_abre_uma_vez(
    loop: tuple[Pipeline, FakeTelegram, PhoneCentral],
) -> None:
    pipeline, telegram, _ = loop
    raised = pipeline.of_type("office.hand.raised.v1")
    answered = pipeline.of_type("office.hand.answered.v1")
    # Cada dev pergunta de novo a cada resposta, e a cota da hora (3) o para: a quarta é recusada.
    for dev in DEVS:
        assert sum(1 for h in raised if h["avatar_id"] == dev) == 3, dev
    assert len(answered) == 9
    limits = pipeline.of_type("office.limit.reached.v1")
    refused = [d for d in limits if d["limit"] == "mao_por_hora"]
    assert sorted(d["who"] for d in refused) == sorted(DEVS)
    assert all(d["outcome"] == "recusou" and d["threshold"] == 3 for d in refused)
    # O fusível de saída abre uma vez, com um alarme só, e o /religar o fecha.
    fuse = [(d["limit"], d["outcome"]) for d in limits if d["limit"].startswith("fusivel")]
    assert fuse == [("fusivel_saida", "abriu"), ("fusivel_saida", "fechou")]
    alarms = [m.text for m in telegram.sent if m.text.startswith("Fusível aberto")]
    assert len(alarms) == 1
    # As mensagens ficam abaixo da cota do dia (20, sem os alarmes).
    sent = pipeline.of_type("office.phone.sent.v1")
    assert len([d for d in sent if d["kind"] != "alarm"]) <= 20
    assert max(d["today"] for d in sent) <= 20
    assert not any(d["limit"] in ("linha_cota", "linha_tentativas") for d in limits)


def test_o_religar_volta_tudo(loop: tuple[Pipeline, FakeTelegram, PhoneCentral]) -> None:
    pipeline, telegram, central = loop
    order = [
        (e["type"].removeprefix("campsverso."), dict(e["data"]))
        for e in pipeline.envelopes
        if e["type"] in ("campsverso.office.limit.reached.v1", "campsverso.office.phone.sent.v1")
    ]
    closed = next(
        i
        for i, (kind, data) in enumerate(order)
        if kind.startswith("office.limit") and data["outcome"] == "fechou"
    )
    after = [data for kind, data in order[closed:] if kind == "office.phone.sent.v1"]
    assert any(d["kind"] == "hand" for d in after)  # as mãos que esperavam saíram
    assert any(m.text.startswith("Linha religada") for m in telegram.sent)
    assert central.line.blown is None
    # Nenhuma mão ficou na fila: todas foram e voltaram respondidas.
    assert pipeline.of_type("office.hand.expired.v1") == []


def test_nenhum_recado_chega_a_um_dev(loop: tuple[Pipeline, FakeTelegram, PhoneCentral]) -> None:
    """Uma mente só acorda pelo que chega ao stream dela, em `agent`: a percepção, a cada decisão.
    O recado fica em `observer`, e nenhuma das entregas aos devs o leva."""
    pipeline, _, _ = loop
    noted = _facts(pipeline, "office.phone.noted.v1")
    assert len(noted) == 9  # um recado a cada resposta
    assert {e["data"]["text"] for e in noted} == {NOTE}
    published = pipeline.inner.published
    assert {s.split(".")[2] for s, e in published if e["type"].endswith("phone.noted.v1")} == {
        "observer"
    }
    delivered = [
        (s, e) for s, e in published if s.split(".")[2] == "agent" and e["data"].get("view")
    ]
    assert {e["data"]["avatar_id"] for _, e in delivered} >= set(DEVS)
    for subject, envelope in published:
        if subject.split(".")[2] == "agent":
            assert NOTE not in json.dumps(envelope, ensure_ascii=False), subject


def test_o_relatorio_das_travas_monta_a_tabela_do_laco(
    loop: tuple[Pipeline, FakeTelegram, PhoneCentral],
) -> None:
    """O `make travas` lê o arquivo; aqui, os mesmos envelopes, direto do barramento."""
    pipeline, _, _ = loop
    days = collect(pipeline.envelopes)
    assert list(days) == ["2026-11-16"]
    report = render(pipeline.worldid, Path("laço"), days)
    assert "| `mao_por_hora` | 3 | 09:38 | 09:38 | kenji, livia, tiago | recusou |" in report
    assert "| `fusivel_saida` | 1 |" in report
    assert "abriu (1), fechou (1) |" in report
    assert "A linha: 11 mensagens mandadas (9 mãos, 1 resposta, 1 alarme) e 19 recebidas." in report
