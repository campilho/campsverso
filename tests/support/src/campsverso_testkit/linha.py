"""A linha falsa (o M29, ADR-0098): a central do telefone de verdade, com o Telegram falso e um
usuário falso, para o teste do laço e o soak do escritório. O CI nunca chama o Telegram.

O relógio da central anda com o do mundo: no modo máximo, a hora de parede não diz nada, e o
horário da linha, a cota do dia e a janela do fusível são contados na hora do mundo.
"""

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, cast

from campsverso_adapters import (
    FakeWallClock,
    MemoryPhoneCheck,
    MemoryPhoneLedger,
    MemoryTelemetry,
    TelegramPhone,
)
from campsverso_adapters.phone_fake_telegram import USER, FakeTelegram, Sent
from campsverso_phone.central import PhoneCentral
from campsverso_ports import EventBus, IdGenerator

NOTE = "Valeu, segue assim."
FUSE_ALARM = "Fusível aberto"


class FakeUser:
    """O usuário falso: toca o primeiro botão de cada pergunta e, com `note`, manda um recado logo
    depois; ao ver o alarme do fusível, manda o `/religar`, uma vez."""

    def __init__(self, telegram: FakeTelegram, note: str | None = NOTE) -> None:
        self.telegram = telegram
        self.note = note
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
            if self.note is not None:
                self.telegram.says(USER, self.note)
        elif message.text.startswith(FUSE_ALARM) and not self.relit:
            self.relit = True
            self.telegram.says(USER, "/religar")


class FakeLine:
    """A central, o Telegram falso e o usuário, pareados. A cada volta, o relógio alcança a hora do
    mundo, a central manda o que tem, o usuário responde e a central ouve."""

    def __init__(
        self,
        worldid: str,
        bus: EventBus,
        ids: IdGenerator,
        *,
        names: Mapping[str, str],
        note: str | None = NOTE,
    ) -> None:
        self.telegram = FakeTelegram()
        self.ledger = MemoryPhoneLedger()
        self.ledger.pair(USER)
        self.clock = FakeWallClock()
        self.telemetry = MemoryTelemetry()
        self.central = PhoneCentral(
            worldid,
            bus,
            TelegramPhone(self.telegram.token, self.telegram.client()),
            self.ledger,
            MemoryPhoneCheck(),
            self.clock,
            ids,
            self.telemetry,
            names=names,
        )
        self.user = FakeUser(self.telegram, note)

    async def start(self) -> None:
        await self.central.start()

    async def stop(self) -> None:
        await self.central.stop()

    async def turn(self) -> None:
        simtime = self.central.world.simtime
        if simtime is not None:
            ahead = (datetime.fromisoformat(simtime) - self.clock.now()).total_seconds()
            if ahead > 0:
                self.clock.advance(ahead)
        await self.central.pump()
        self.user.react()
        await self.central.listen(0)
        if self.central.failure is not None:
            raise self.central.failure


@dataclass
class LineReport:
    """A linha num arquivo: as mãos que foram ao telefone, as que saíram e as que voltaram, os
    recados e as travas. `problems` diz o que não devia acontecer num dia comum."""

    phoned: int = 0
    sent: Counter[str] = field(default_factory=Counter[str])
    answered: int = 0
    noted: int = 0
    limits: Counter[str] = field(default_factory=Counter[str])
    problems: list[str] = field(default_factory=list[str])

    @property
    def ok(self) -> bool:
        return not self.problems


def line_report(events: Iterable[Mapping[str, Any]]) -> LineReport:
    """Confere a linha num arquivo: cada mão ligada saiu uma vez só e voltou respondida pelo
    telefone, e nenhuma trava da linha disparou."""
    report = LineReport()
    phoned: list[str] = []
    hands: Counter[str] = Counter()
    by_phone: set[str] = set()
    for envelope in events:
        kind = str(envelope.get("type", "")).removeprefix("campsverso.")
        data = cast(Mapping[str, Any], envelope.get("data") or {})
        if kind == "office.hand.phoned.v1":
            phoned.append(str(data["hand_id"]))
        elif kind == "office.phone.sent.v1":
            report.sent[str(data["kind"])] += 1
            if data.get("hand_id"):
                hands[str(data["hand_id"])] += 1
        elif kind == "office.hand.answered.v1" and data.get("channel") == "phone":
            by_phone.add(str(data["hand_id"]))
        elif kind == "office.phone.noted.v1":
            report.noted += 1
        elif kind == "office.limit.reached.v1":
            report.limits[str(data["limit"])] += 1
    report.phoned, report.answered = len(phoned), len(by_phone)
    for hand in phoned:
        if hands[hand] != 1:
            report.problems.append(f"a mão {hand} saiu {hands[hand]} vezes")
        elif hand not in by_phone:
            report.problems.append(f"a mão {hand} saiu e não voltou respondida")
    line = sorted(name for name in report.limits if name.startswith(("linha_", "fusivel_")))
    if line:
        report.problems.append(f"travas da linha num dia comum: {', '.join(line)}")
    return report
