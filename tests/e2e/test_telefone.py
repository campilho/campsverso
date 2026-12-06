"""A central do telefone num NATS de verdade (o M29, ADR-0098; o plano, §3), com o usuário dela e o
Telegram falso: lê as mãos em `world` com um consumidor durável e manda ao kernel a resposta que
veio do celular, pelo único comando que lhe cabe. As permissões do `nats.conf` são parte do que se
testa: a central não lê `agent` nem `internal`, e não propõe ação nenhuma."""

import asyncio
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

import pytest

from campsverso_adapters import (
    FakeWallClock,
    MemoryPhoneCheck,
    MemoryPhoneLedger,
    MemoryTelemetry,
    NatsBus,
    TelegramPhone,
    Uuid7Ids,
    load_env,
)
from campsverso_adapters.phone_fake_telegram import USER, FakeTelegram
from campsverso_contracts import subject
from campsverso_phone.central import (
    ANSWER,
    PAIR,
    PHONED,
    RECEIVED,
    REJECTED,
    SENT,
    VISIT_OPEN,
    PhoneCentral,
)
from campsverso_ports import Envelope, PermissionDeniedError
from campsverso_testkit.nats_server import REPO, NatsServer

ENV = REPO / "config" / "env" / "local.yaml"
WORLD = "office-campsverso-teste"
MONDAY = datetime(2026, 12, 7, 13, 0, tzinfo=UTC)  # 10h em São Paulo: a linha aberta


async def _bus(nats: NatsServer, user: str, *, manage: bool = False) -> NatsBus:
    return await NatsBus.connect(
        nats.url,
        user=user,
        password=nats.passwords[user],
        name=f"teste-{user}",
        streams=load_env(ENV, root=REPO).nats.streams,
        manage_streams=manage,
    )


def _phoned(ids: Uuid7Ids) -> dict[str, Any]:
    return {
        "specversion": "1.0",
        "id": ids.new_id(),
        "source": f"/kernel/{WORLD}",
        "type": PHONED,
        "time": "2026-12-07T13:00:00Z",
        "datacontenttype": "application/json",
        "dataschema": "contracts://events/office/hand.phoned.v1",
        "worldid": WORLD,
        "cartridge": "office_campsverso",
        "tick": 14400,
        "simtime": "2026-12-07T10:00:00-03:00",
        "seq": 1,
        "provenance": "simulated",
        "visibility": "world",
        "data": {
            "hand_id": "mao-001",
            "number": 1,
            "avatar_id": "livia",
            "ticket_id": "pedido-004",
            "ticket_number": 4,
            "by": "gerente",
            "question": "Um arquivo por dia, ou um só?",
            "options": ["Um por dia", "Um só"],
        },
    }


async def _until(check: Any) -> None:
    for _ in range(200):
        if check():
            return
        await asyncio.sleep(0.05)


async def test_a_mao_vai_ao_celular_e_o_toque_volta_ao_kernel(nats: NatsServer) -> None:
    operator = await _bus(nats, "operator", manage=True)
    kernel = await _bus(nats, "kernel")
    phone = await _bus(nats, "phone")
    commands: list[Envelope] = []

    async def heard(batch: Sequence[tuple[str, Envelope]]) -> None:
        commands.extend(envelope for _, envelope in batch)

    watch = await operator.consume(f"campsverso.{WORLD}.cmd.>", "teste-cmd", heard)
    facts: list[Envelope] = []

    async def recorded(batch: Sequence[tuple[str, Envelope]]) -> None:
        facts.extend(envelope for _, envelope in batch)

    records = await operator.consume(
        f"campsverso.{WORLD}.observer.office.>", "teste-registros", recorded
    )
    telegram, ledger, ids = FakeTelegram(), MemoryPhoneLedger(), Uuid7Ids()
    ledger.pair(USER)
    central = PhoneCentral(
        WORLD,
        phone,
        TelegramPhone(telegram.token, telegram.client()),
        ledger,
        MemoryPhoneCheck(),
        FakeWallClock(MONDAY),
        ids,
        MemoryTelemetry(),
        names={"livia": "Lívia"},
    )
    try:
        await central.start()
        await kernel.publish(subject(PHONED, WORLD), _phoned(ids))
        await _until(lambda: ledger.queued())
        assert await central.pump() == 1
        (sent,) = telegram.sent
        assert sent.text.startswith("Lívia pergunta no pedido 4:")
        telegram.taps(USER, sent.message_id, "mao-001:2")
        assert await central.listen(0) == 1
        await _until(lambda: commands)
        (answer,) = commands
        assert (answer["type"], answer["actor"], answer["data"]) == (
            ANSWER,
            "system/phone",
            {"hand_id": "mao-001", "option": 2},
        )
        # Os registros da linha, em `observer`, sem o texto: o que saiu e o que chegou.
        await _until(lambda: len(facts) >= 2)
        assert [(f["type"], f["data"]["kind"]) for f in facts] == [
            (SENT, "hand"),
            (RECEIVED, "button"),
        ]
        assert central.failure is None
    finally:
        await central.stop()
        await records.unsubscribe()
        await watch.unsubscribe()
        for bus in (phone, kernel, operator):
            await bus.close()


async def test_a_central_ouve_o_sinal_da_guarda_e_avisa_o_teto(nats: NatsServer) -> None:
    """O alarme do teto de gasto (o passo 5): a central assina o `live.budget`, que nenhum stream
    guarda, como a mente do escritório."""
    operator = await _bus(nats, "operator", manage=True)
    budget = await _bus(nats, "budget")
    phone = await _bus(nats, "phone")
    telegram, ledger = FakeTelegram(), MemoryPhoneLedger()
    ledger.pair(USER)
    central = PhoneCentral(
        WORLD,
        phone,
        TelegramPhone(telegram.token, telegram.client()),
        ledger,
        MemoryPhoneCheck(),
        FakeWallClock(MONDAY),
        Uuid7Ids(),
        MemoryTelemetry(),
    )
    pulse: dict[str, Any] = {
        "type": "campsverso.live.budget.v1",
        "worldid": WORLD,
        "limits": {"usd_per_sim_day": 12.0, "usd_total": 40.0},
        "spent_total_usd": 3.0,
        "spent_day_usd": 12.5,
        "day": 2,
        "exceeded": [],
        "pulse_seconds": 5,
        "sent_at": "2026-12-07T13:00:00.000Z",
    }
    try:
        await central.start()
        await budget.announce(f"campsverso.{WORLD}.live.budget", pulse)
        await _until(lambda: central.guard is not None)
        await budget.announce(f"campsverso.{WORLD}.live.budget", pulse | {"exceeded": ["day"]})
        await _until(lambda: ledger.queued())
        assert await central.pump() == 1
        assert telegram.sent[0].text.startswith("Bateu o teto do dia: US$ 12,50")
    finally:
        await central.stop()
        for bus in (phone, budget, operator):
            await bus.close()


async def test_o_abrir_vai_ao_kernel_e_a_recusa_volta_ao_celular(nats: NatsServer) -> None:
    """O `/abrir` (o passo 5): o comando vai ao kernel, e a recusa dele, que sai em `observer`,
    volta ao celular. Das recusas, a central só cria o consumidor dela."""
    operator = await _bus(nats, "operator", manage=True)
    kernel = await _bus(nats, "kernel")
    phone = await _bus(nats, "phone")
    commands: list[Envelope] = []

    async def heard(batch: Sequence[tuple[str, Envelope]]) -> None:
        commands.extend(envelope for _, envelope in batch)

    watch = await operator.consume(f"campsverso.{WORLD}.cmd.>", "teste-cmd-abrir", heard)
    telegram, ledger, ids = FakeTelegram(), MemoryPhoneLedger(), Uuid7Ids()
    ledger.pair(USER)
    central = PhoneCentral(
        WORLD,
        phone,
        TelegramPhone(telegram.token, telegram.client()),
        ledger,
        MemoryPhoneCheck(),
        FakeWallClock(MONDAY),
        ids,
        MemoryTelemetry(),
    )
    try:
        await central.start()
        telegram.says(USER, "/abrir")
        assert await central.listen(0) == 1
        await _until(lambda: commands)
        (opening,) = commands
        assert (opening["type"], opening["data"]) == (VISIT_OPEN, {})
        rejected = {
            **_phoned(ids),
            "type": REJECTED,
            "dataschema": "contracts://events/world/command.rejected.v1",
            "visibility": "observer",
            "data": {
                "command_id": opening["id"],
                "command_type": VISIT_OPEN,
                "reason": "wrong_state",
                "detail": "o escritório já está aberto pelo telefone",
            },
        }
        await kernel.publish(subject(REJECTED, WORLD), rejected)
        await _until(lambda: ledger.queued())
        assert await central.pump() == 1
        assert telegram.sent[-1].text == "O escritório já está aberto pelo telefone."
        assert central.failure is None
    finally:
        await central.stop()
        await watch.unsubscribe()
        for bus in (phone, kernel, operator):
            await bus.close()


async def test_o_ligar_o_telefone_vai_a_central_e_o_codigo_so_ao_gateway(nats: NatsServer) -> None:
    """O passo 7: o "Ligar o telefone" sai pelo usuário do gateway e fica no COMMANDS; a central o
    lê com o consumidor dela e põe o código no sinal de vida, que só o gateway ouve. A mente não
    ouve `live.phone`, e a central não fala pela guarda."""
    operator = await _bus(nats, "operator", manage=True)
    gateway = await _bus(nats, "gateway")
    phone = await _bus(nats, "phone")
    mind = await _bus(nats, "mind")
    signals: list[Any] = []

    async def heard(_: str, message: Any) -> None:
        signals.append(message)

    line = await gateway.subscribe(f"campsverso.{WORLD}.live.phone", heard)
    telegram, ledger = FakeTelegram(), MemoryPhoneLedger()
    central = PhoneCentral(
        WORLD,
        phone,
        TelegramPhone(telegram.token, telegram.client()),
        ledger,
        MemoryPhoneCheck(),
        FakeWallClock(MONDAY),
        Uuid7Ids(),
        MemoryTelemetry(),
        codes=lambda: "AJ9YKM4Q",
    )
    pair = {
        "specversion": "1.0",
        "id": Uuid7Ids().new_id(),
        "source": f"/gateway/{WORLD}",
        "type": PAIR,
        "time": "2026-12-07T13:00:00.000Z",
        "datacontenttype": "application/json",
        "dataschema": "contracts://commands/ops/phone.pair.v1",
        "worldid": WORLD,
        "cartridge": "office_campsverso",
        "seq": 1,
        "provenance": "simulated",
        "visibility": "observer",
        "actor": "human/operador",
        "data": {"reason": "pela tela do operador"},
    }
    try:
        await central.start()
        await gateway.publish(subject(PAIR, WORLD), pair)
        await _until(lambda: any(s.get("code") for s in signals))
        shown = next(s for s in signals if s.get("code"))
        assert (shown["paired"], shown["code"]) == (False, "AJ9YKM4Q")
        telegram.says(777, "/start AJ9YKM4Q")
        await central.listen(0)
        await _until(lambda: signals[-1]["paired"])
        assert "code" not in signals[-1]
        with pytest.raises(PermissionDeniedError):
            await mind.subscribe(f"campsverso.{WORLD}.live.phone", _ignore)
        # O sinal sem confirmação não levanta erro: quem ouve tudo recebe só o da central, que
        # saiu depois do falso pela mesma conexão.
        seen: list[str] = []

        async def everything(subject_: str, _: Any) -> None:
            seen.append(subject_)

        watch = await operator.subscribe(f"campsverso.{WORLD}.live.>", everything)
        await phone.announce(f"campsverso.{WORLD}.live.budget", {"type": "x"})
        await central.announce()
        await _until(lambda: seen)
        assert seen[0] == f"campsverso.{WORLD}.live.phone"
        await watch.unsubscribe()
        assert central.failure is None
    finally:
        await central.stop()
        await line.unsubscribe()
        for bus in (mind, phone, gateway, operator):
            await bus.close()


async def test_a_central_so_responde_maos_e_nao_le_o_que_e_das_mentes(nats: NatsServer) -> None:
    operator = await _bus(nats, "operator", manage=True)
    phone = await _bus(nats, "phone")
    propose = {**_phoned(Uuid7Ids()), "type": "campsverso.cmd.action.propose.v1"}
    try:
        with pytest.raises(PermissionDeniedError):
            await phone.publish(f"campsverso.{WORLD}.cmd.action.propose.v1", propose)
        with pytest.raises(PermissionDeniedError):
            await phone.publish(subject(PHONED, WORLD), _phoned(Uuid7Ids()))  # nem fatos do mundo
        # Em `observer`, só os registros dela: nem a chamada de modelo, nem o caderno.
        llm = {**_phoned(Uuid7Ids()), "type": "campsverso.llm.call.completed.v1"}
        with pytest.raises(PermissionDeniedError):
            await phone.publish(f"campsverso.{WORLD}.observer.llm.call.completed.v1", llm)
        for pattern in (f"campsverso.{WORLD}.agent.>", f"campsverso.{WORLD}.internal.>"):
            with pytest.raises(PermissionDeniedError):
                await phone.subscribe(pattern, _ignore)
        # De `observer`, lê só as recusas e as travas: as chamadas de modelo das mentes, não.
        with pytest.raises(PermissionDeniedError):
            await phone.consume(f"campsverso.{WORLD}.observer.llm.>", "phone-teste-llm", _batch)
    finally:
        for bus in (phone, operator):
            await bus.close()


async def _ignore(_: str, __: Any) -> None:
    return None


async def _batch(_: Sequence[tuple[str, Envelope]]) -> None:
    return None
