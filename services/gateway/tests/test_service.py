"""Gateway sobre o ciclo inteiro em memória: welcome, updates, visões e comandos (ADR-0050)."""

import asyncio
from collections.abc import AsyncIterator, Mapping
from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters import (
    InMemoryBus,
    MemoryBlobStore,
    MemoryClient,
    MemoryRealtime,
    MemoryTelemetry,
    ValidatingBus,
    load_roles,
)
from campsverso_adapters.access import LOCAL_OWNER
from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_gateway.service import (
    BUDGET_SET,
    COMMAND,
    COMMANDS,
    DEFAULT_ROLES,
    HOMOLOGATE,
    HOMOLOGATION_FAIL,
    HUMAN_ID,
    PHONE_PAIR,
    PLAY_COMMANDS,
    POSSESS,
    PROJECT_ACTIONS,
    PROPOSE,
    RELEASE,
    GatewayService,
)
from campsverso_gateway.state import apply_merge_patch, observer_state
from campsverso_ports import Envelope, EventBus, Person
from campsverso_testkit.farm import WORLD
from campsverso_testkit.pipeline import DAY, Pipeline
from campsverso_tools.contracts import catalog
from campsverso_tools.contracts.validation import MessageValidator

CONTRACTS = catalog.find_contracts_dir(Path(__file__).resolve().parent)
MESSAGES = MessageValidator(catalog.load(CONTRACTS))


class Rig:
    def __init__(
        self,
        pipeline: Pipeline,
        blobs: MemoryBlobStore | None = None,
        *,
        player_clock: bool = False,
        build: Mapping[str, str] | None = None,
        screen: Mapping[str, str] | None = None,
        release_after: float | None = None,
        idle_release_seconds: int | None = None,
        login_required: bool = False,
    ) -> None:
        self.pipeline = pipeline
        self.release_after = release_after
        self.idle_release_seconds = idle_release_seconds
        self.blobs = blobs or MemoryBlobStore()
        self.player_clock = player_clock
        self.build = build
        self.screen = screen
        self.login_required = login_required
        self.gateway = self.new_gateway()
        self.realtime = MemoryRealtime()

    def new_gateway(self, bus: EventBus | None = None) -> GatewayService:
        p = self.pipeline
        return GatewayService(
            WORLD,
            "camps",
            "farm_camps",
            bus or p.bus,
            self.blobs,
            p.clock,
            p.ids,
            MemoryTelemetry(),
            p.validator,
            flush_seconds=3600,  # os testes chamam flush() na hora certa
            player_clock=self.player_clock,
            build=self.build,
            screen=self.screen,
            release_after=self.release_after,
            idle_release_seconds=self.idle_release_seconds,
            login_required=self.login_required,
        )

    async def connect(
        self, view: str, person: Person = LOCAL_OWNER
    ) -> tuple[MemoryClient, dict[str, Any]]:
        client = await self.realtime.connect(view, person=person)  # pyright: ignore[reportArgumentType]
        welcome = dict(await client.receive())
        assert MESSAGES.validate(welcome) == []
        return client, welcome


class Killed(BaseException):
    """O `kill -9`: nada mais roda no processo."""


class DyingBus(ValidatingBus):
    """O barramento de um gateway que morre logo depois de o servidor guardar um comando."""

    def __init__(self, server: InMemoryBus) -> None:
        super().__init__(server)
        self.server = server

    async def publish(self, subject: str, envelope: Envelope) -> None:
        if str(envelope["source"]).startswith("/gateway/"):
            self.server.published.append((subject, envelope))
            raise Killed
        await super().publish(subject, envelope)


class YieldingBus(ValidatingBus):
    """Um publish que espera a resposta do servidor, como o do NATS: outro comando passa."""

    async def publish(self, subject: str, envelope: Envelope) -> None:
        await asyncio.sleep(0)
        await super().publish(subject, envelope)


PAUSE_TYPE = "campsverso.cmd.clock.pause.v1"
PAUSE = {"type": COMMAND, "command": "campsverso.cmd.clock.pause.v1", "data": {"reason": "debug"}}


@pytest.fixture
async def rig() -> AsyncIterator[Rig]:
    pipeline = Pipeline()
    rig = Rig(pipeline)
    await rig.gateway.start()
    serving = asyncio.create_task(rig.realtime.serve(rig.gateway.handle))
    await pipeline.start()
    yield rig
    await rig.realtime.stop()
    await rig.gateway.stop()
    serving.cancel()


async def _drain(client: MemoryClient) -> list[Mapping[str, Any]]:
    """Tudo o que já chegou ou chega logo: o gateway escreve por uma tarefa à parte."""
    received: list[Mapping[str, Any]] = []
    while True:
        try:
            received.append(await client.receive(timeout=0.2))
        except TimeoutError:
            return received


def _types(message: Mapping[str, Any]) -> set[str]:
    return {str(e["type"]).removeprefix("campsverso.") for e in message["events"]}


async def test_a_sessao_traz_a_placa_a_tela_e_o_login_do_gateway(rig: Rig) -> None:
    """ADR-0083: o commit e a data que o gateway roda, para a placa; sem supervisor, nada. E se há
    login: sem ele, quem está na tela não tem de onde sair (a tela 6)."""
    await rig.pipeline.run_until(30)
    rig.gateway.flush()
    _, welcome = await rig.connect("player")
    assert {"build", "screen"}.isdisjoint(welcome)
    assert welcome["login_required"] is False
    build = {"commit": "a" * 40, "date": "2026-11-20T23:30:00-03:00"}
    screen = {"frame": "office", "panel": "board"}  # a tela do cartucho (ADR-0109)
    other = Rig(rig.pipeline, build=build, screen=screen, login_required=True)
    await other.gateway.start()
    serving = asyncio.create_task(other.realtime.serve(other.gateway.handle))
    try:
        await rig.pipeline.run_until(60)
        other.gateway.flush()
        _, welcome = await other.connect("operator")
        assert welcome["build"] == build
        assert welcome["screen"] == screen
        assert welcome["login_required"] is True
    finally:
        await other.realtime.stop()
        await other.gateway.stop()
        serving.cancel()


async def test_a_saude_diz_o_tick_o_pulso_e_a_sessao_na_oficina(rig: Rig) -> None:
    """ADR-0083: o /health do supervisor. Um passo na oficina que não foi a entrega, há pouco,
    é uma sessão em andamento; a entrega, ou um passo antigo, não."""
    await rig.pipeline.run_until(30)
    rig.gateway.flush()
    health = rig.gateway.health()
    assert health["tick"] > 0
    assert health["busy"] is False
    assert "build" not in health
    tick = rig.gateway.projection.tick
    steps = rig.gateway.projection.workshop.setdefault("steps", {})
    steps["camps"] = {"ticket_id": "pedido-001", "tool": "escrever", "ok": True, "tick": tick}
    assert rig.gateway.health()["busy"] is True
    steps["camps"] = {"ticket_id": "pedido-001", "tool": "pronto", "ok": True, "tick": tick}
    assert rig.gateway.health()["busy"] is False
    steps["camps"] = {"ticket_id": "pedido-001", "tool": "escrever", "ok": True, "tick": tick - 6}
    assert rig.gateway.health()["busy"] is False  # 6 minutos de fazenda: a sessão acabou
    rig.gateway.projection.workshop["robots"] = {"testador": {"state": "working", "tick": tick}}
    assert rig.gateway.health()["busy"] is True


async def test_desde_o_m32_a_sessao_aberta_no_pedido_e_o_que_ocupa_o_dev(rig: Rig) -> None:
    """O plano do M32, §4: com a sessão como fato, a troca espera só a sessão aberta, e não os 5
    minutos depois do último passo."""
    await rig.pipeline.run_until(30)
    rig.gateway.flush()
    tick = rig.gateway.projection.tick
    steps = rig.gateway.projection.workshop.setdefault("steps", {})
    steps["camps"] = {"ticket_id": "pedido-001", "tool": "escrever", "ok": True, "tick": tick}
    ticket: dict[str, Any] = {"kind": "ticket", "attributes": {"sessoes": 1, "sessao": 1}}
    rig.gateway.projection.entities["pedido-001"] = ticket
    assert rig.gateway.health()["busy"] is True
    ticket["attributes"] = {"sessoes": 1, "sessao": None}
    assert rig.gateway.health()["busy"] is False  # fechada, mesmo com o passo de agora há pouco


async def test_o_aviso_do_supervisor_vai_a_todas_as_telas(rig: Rig) -> None:
    """A parte 5 do M25: antes de trocar de versão, o supervisor avisa as telas pelo gateway."""
    await rig.pipeline.run_until(30)
    rig.gateway.flush()
    player, _ = await rig.connect("player")
    operator, _ = await rig.connect("operator")
    commit = "8" * 40
    given = {"kind": "troca", "text": "O escritório vai trocar de versão.", "commit": commit}
    assert rig.gateway.notice({**given, "pull_requests": [2]}) is None
    for client in (player, operator):
        message = dict(await client.receive())
        assert MESSAGES.validate(message) == []
        assert (message["kind"], message["commit"], message["pull_requests"]) == (
            "troca",
            commit,
            [2],
        )
    # A tela que reconecta no meio da troca recebe o aviso no welcome, por dois minutos.
    _, welcome = await rig.connect("player")
    assert welcome["notice"]["kind"] == "troca"
    rig.pipeline.clock.advance(121)
    _, later = await rig.connect("player")
    assert "notice" not in later
    assert rig.gateway.notice({"kind": "festa", "text": "oi"}) == (
        "kind é um de ['troca', 'espera', 'volta']"
    )
    assert rig.gateway.notice({"kind": "volta", "text": ""}) is not None


async def test_os_alertas_do_supervisor_ficam_na_faixa_ate_sair(rig: Rig) -> None:
    """ADR-0100: o alerta é um estado. Cada mudança manda a lista inteira a todas as telas, e quem
    conecta depois a recebe no welcome, enquanto houver algum."""
    await rig.pipeline.run_until(30)
    rig.gateway.flush()
    player, _ = await rig.connect("player")
    docker = {"key": "falta:docker", "text": "O motor do Docker não responde."}
    assert rig.gateway.alert(docker) is None
    message = dict(await player.receive())
    assert MESSAGES.validate(message) == []
    assert message == {"type": "campsverso.realtime.alerts.v1", "alerts": [docker]}
    phone = {"key": "servico:phone", "text": "A central do telefone ficou fora."}
    assert rig.gateway.alert(phone) is None
    assert dict(await player.receive())["alerts"] == [docker, phone]
    _, welcome = await rig.connect("operator")
    assert MESSAGES.validate(welcome) == []
    assert welcome["alerts"] == [docker, phone]
    assert rig.gateway.alert(docker) is None  # o mesmo alerta de novo: nada muda, nada vai
    assert rig.gateway.alert({"key": "falta:docker", "text": None}) is None
    assert dict(await player.receive())["alerts"] == [phone]
    assert rig.gateway.alert({"key": "servico:phone", "text": None}) is None
    assert dict(await player.receive())["alerts"] == []
    _, quiet = await rig.connect("player")
    assert "alerts" not in quiet
    assert rig.gateway.alert({"key": "falta:docker", "text": None}) is None  # já não estava
    assert rig.gateway.alert({"key": "sem dois pontos", "text": "x"}) is not None
    for key in ("Falta:docker", "falta:", ":docker", "falta:do cker", "0" * 99):
        assert rig.gateway.alert({"key": key, "text": "x"}) is not None, key
    assert rig.gateway.alert({"key": "servico:phone:linha-1.2", "text": "x"}) is None
    assert rig.gateway.alert({"key": "falta:docker", "text": ""}) is not None


async def test_welcome_traz_o_estado_e_o_mapa(rig: Rig) -> None:
    await rig.pipeline.run_until(30)
    rig.gateway.flush()
    _, welcome = await rig.connect("player")
    state = welcome["state"]
    session_map = state["session"]["map"]
    assert (session_map["id"], session_map["width"], session_map["height"]) == (
        "farm_camps",
        32,
        18,
    )
    assert len(session_map["rows"]) == 18  # o terreno vem no session.started (ADR-0056)
    assert session_map["legend"]["G"]["kind"] == "grass"
    assert state["clock"] == {"mode": "max", "scale": 72.0, "paused": False}
    assert state["entities"]["bed"]["kind"] == "bed"
    assert state["controllers"]["camps"] == {"type": "script", "id": "script/farmer-v1"}
    assert welcome["commands"] == list(PLAY_COMMANDS)  # joga, mas não mexe no relógio
    assert "world.session.started.v1" in _types(welcome)
    assert "perception.delivered.v1" not in _types(welcome)  # as fotos ficam com os controladores


async def test_updates_levam_ao_mesmo_estado_da_projecao(rig: Rig) -> None:
    client, welcome = await rig.connect("operator")
    state = welcome["state"]
    for _ in range(12):
        await rig.pipeline.run_until(rig.pipeline.core.tick + 10)
        rig.gateway.flush()
    updates = await _drain(client)
    assert len(updates) == 12
    for update in updates:
        assert MESSAGES.validate(dict(update)) == []
        state = apply_merge_patch(state, update["patch"])
    assert state == observer_state(rig.gateway.projection)
    # O tick é o do último evento: tick quieto não gera evento, e a UI estima o relógio entre eles.
    assert 100 < state["tick"] <= rig.pipeline.core.tick


async def test_jogador_nunca_recebe_internal_nem_observer(rig: Rig) -> None:
    player, _ = await rig.connect("player")
    operator, _ = await rig.connect("operator")
    await rig.pipeline.run_until(DAY + 60)  # a virada do dia aplica a regra oculta (internal)
    rig.gateway.flush()
    seen_by_player = {e["visibility"] for e in (await player.receive())["events"]}
    seen_by_operator = {e["visibility"] for e in (await operator.receive())["events"]}
    assert seen_by_player <= {"world", "agent"}  # numa fazenda, nem a oficina
    assert "internal" in seen_by_operator


async def test_o_jogador_ve_o_recado_do_telefone_e_nao_o_resto_do_observer(rig: Rig) -> None:
    """ADR-0098: o recado é `observer`, para nenhuma mente o ler; a tela do gerente o mostra."""
    player, _ = await rig.connect("player")
    note = _observer("id-r1", 1, "office.phone.noted.v1", by="gerente", text="volto às 9")
    batch = [("x", note), ("x", _call("id-r2", 2))]
    await rig.gateway._on_batch("observer", batch)  # pyright: ignore[reportPrivateUsage]
    rig.gateway.flush()
    update = await player.receive_until("update")
    assert "office.phone.noted.v1" in _types(update)
    assert "llm.call.completed.v1" not in _types(update)


async def test_o_jogador_acompanha_a_oficina_do_dev(rig: Rig) -> None:
    """ADR-0089: o computador do dev fica na sala; o gerente recebe os fatos da oficina, para a
    tela acompanhar a sessão. O resto do observer (o custo, o caderno) continua só do operador."""
    player, _ = await rig.connect("player")
    who = {"avatar_id": "camps", "ticket_id": "pedido-002"}
    step = {"harness": "claude_code", "tool": "Edit", "summary": "Edit: a.py", "ok": True}
    batch = [
        ("x", _observer("id-w1", 1, "workshop.step.v2", duration_ms=5, **step, **who)),
        ("x", _call("id-w2", 2)),
    ]
    await rig.gateway._on_batch("observer", batch)  # pyright: ignore[reportPrivateUsage]
    rig.gateway.flush()
    update = await player.receive_until("update")
    assert "workshop.step.v2" in _types(update)
    assert "llm.call.completed.v1" not in _types(update)
    session = update["patch"]["workshop"]["sessions"]["camps"]
    assert (session["ticket_id"], session["harness"], session["count"]) == (
        "pedido-002",
        "claude_code",
        1,
    )


async def test_operador_pausa_e_o_kernel_responde(rig: Rig) -> None:
    rig.gateway.flush()  # o welcome já sai com a sessão; o update traz só a pausa
    operator, welcome = await rig.connect("operator")
    assert "campsverso.cmd.clock.pause.v1" in welcome["commands"]
    await operator.send(
        {
            "type": "campsverso.realtime.command.v1",
            "request_id": "ui-1",
            "command": "campsverso.cmd.clock.pause.v1",
            "data": {"reason": "debug"},
        }
    )
    reply = await operator.receive_until("reply")
    assert MESSAGES.validate(dict(reply)) == []
    assert (reply["request_id"], reply["ok"]) == ("ui-1", True)
    await rig.pipeline.kernel.run_ticks(1)
    rig.gateway.flush()
    update = await operator.receive_until("update")
    assert update["patch"]["clock"] == {"paused": True}
    assert "world.clock.paused.v1" in _types(update)


async def test_no_sandbox_o_jogador_pausa_e_muda_a_velocidade() -> None:
    """ADR-0074, decisão 16: quem joga o sandbox também opera o relógio, menos o passo a passo."""
    pipeline = Pipeline()
    rig = Rig(pipeline, player_clock=True)
    await rig.gateway.start()
    serving = asyncio.create_task(rig.realtime.serve(rig.gateway.handle))
    await pipeline.start()
    try:
        player, welcome = await rig.connect("player")
        clock = {c for c in welcome["commands"] if ".clock." in c}
        assert clock == {
            "campsverso.cmd.clock.pause.v1",
            "campsverso.cmd.clock.resume.v1",
            "campsverso.cmd.clock.set_scale.v1",
        }
        base = {"type": "campsverso.realtime.command.v1", "request_id": "ui-1"}
        pause = {"command": "campsverso.cmd.clock.pause.v1", "data": {"reason": "debug"}}
        await player.send({**base, **pause})
        assert (await player.receive_until("reply"))["ok"] is True
        step = {"command": "campsverso.cmd.clock.step.v1", "data": {"ticks": 1}}
        await player.send({**base, "request_id": "ui-2", **step})
        assert (await player.receive_until("reply"))["error"]["code"] == "not_allowed"
    finally:
        await rig.realtime.stop()
        await rig.gateway.stop()
        serving.cancel()


async def test_comandos_recusados_pelo_gateway(rig: Rig) -> None:
    player, _ = await rig.connect("player")
    operator, _ = await rig.connect("operator")
    step = {"type": "campsverso.realtime.command.v1", "request_id": "ui-2"}
    await player.send(
        {**step, "command": "campsverso.cmd.clock.pause.v1", "data": {"reason": "debug"}}
    )
    assert (await player.receive_until("reply"))["error"]["code"] == "not_allowed"
    await operator.send({**step, "command": "campsverso.cmd.clock.step.v1", "data": {"ticks": 0}})
    assert (await operator.receive_until("reply"))["error"]["code"] == "invalid_command"
    await operator.send({"type": "campsverso.realtime.hello.v1"})
    reply = await operator.receive_until("reply")
    assert (reply["request_id"], reply["error"]["code"]) == ("desconhecido", "invalid_message")
    published = [e for e in rig.pipeline.envelopes if str(e["source"]).startswith("/gateway/")]
    assert published == []


async def test_gateway_volta_do_arquivo_sem_repetir_eventos(rig: Rig) -> None:
    await rig.pipeline.run_until(120)
    rig.gateway.flush()
    before = observer_state(rig.gateway.projection)
    again = Rig(rig.pipeline, rig.blobs).new_gateway()
    assert observer_state(again.projection) == before
    replayed = [e for _, e in rig.pipeline.inner.published if e["visibility"] == "world"]
    await again._on_batch("world", [("x", e) for e in replayed])  # pyright: ignore[reportPrivateUsage]
    assert observer_state(again.projection) == before  # reentrega não muda nada


async def test_comando_nunca_repete_o_seq(rig: Rig) -> None:
    """O seq de um comando é gasto e gravado antes de ele sair: nem a volta de uma queda depois
    do publish nem dois comandos ao mesmo tempo, de conexões diferentes, o repetem."""
    dying = rig.new_gateway(DyingBus(rig.pipeline.inner))
    with pytest.raises(Killed):
        await dying._send("ui-1", PAUSE_TYPE, {"reason": "debug"}, HUMAN_ID)  # pyright: ignore[reportPrivateUsage]
    again = rig.new_gateway(YieldingBus(rig.pipeline.inner))
    replies = await asyncio.gather(
        *(
            again._send(f"ui-{n}", PAUSE_TYPE, {"reason": "debug"}, HUMAN_ID)  # pyright: ignore[reportPrivateUsage]
            for n in (2, 3)
        )
    )
    assert all(reply["ok"] for reply in replies)
    sent = [e for e in rig.pipeline.envelopes if str(e["source"]).startswith("/gateway/")]
    assert len({e["id"] for e in sent}) == 3
    assert sorted(int(e["seq"]) for e in sent) == [0, 1, 2]


async def test_pulso_do_kernel_e_sem_sinal(rig: Rig) -> None:
    """O pulso entra no estado; sem pulso por 3 intervalos, o kernel fica sem sinal (ADR-0051)."""
    rig.gateway.flush()
    operator, _ = await rig.connect("operator")
    pulse = {
        "type": "campsverso.live.kernel.v1",
        "worldid": WORLD,
        "tick": 42,
        "sim_time": "2026-10-10T06:42:00-03:00",
        "mode": "continuous",
        "scale": 72,
        "paused": False,
        "pulse_seconds": 1,
        "sent_at": "2026-10-12T15:00:00.000Z",
    }
    await rig.pipeline.inner.announce(f"campsverso.{WORLD}.live.kernel", pulse)
    rig.gateway.flush()
    update = await operator.receive_until("update")
    assert MESSAGES.validate(dict(update)) == []
    assert update["patch"]["pulse"] == {
        "tick": 42,
        "sim_time": "2026-10-10T06:42:00-03:00",
        "alive": True,
    }
    rig.pipeline.clock.advance(3.5)
    rig.gateway.flush()
    assert (await operator.receive_until("update"))["patch"] == {"pulse": {"alive": False}}
    assert rig.pipeline.inner.announced[-1][1] is pulse  # nada do pulso em `published`


async def test_sinal_da_guarda_e_os_tetos_pela_tela_do_operador(rig: Rig) -> None:
    """O sinal de vida da guarda entra em `costs.guard`, só na visão do operador, e fica sem sinal
    depois de 3 intervalos; só o operador manda os tetos novos (ADR-0080)."""
    rig.gateway.flush()
    operator, _ = await rig.connect("operator")
    player, _ = await rig.connect("player")
    signal = {
        "type": "campsverso.live.budget.v1",
        "worldid": WORLD,
        "limits": {"usd_per_sim_day": 3.0, "usd_per_ticket": 1.0, "usd_total": 30.0},
        "spent_total_usd": 4.37,
        "spent_day_usd": 1.12,
        "day": 8,
        "exceeded": ["pedido-3"],
        "projects": {"projeto-x": {"spent_usd": 3.2, "limit_usd": 25.0}},  # o M35
        "pulse_seconds": 5,
        "sent_at": "2026-11-16T12:01:05.120Z",
    }
    await rig.pipeline.inner.announce(f"campsverso.{WORLD}.live.budget", signal)
    rig.gateway.flush()
    update = await operator.receive_until("update")
    assert MESSAGES.validate(dict(update)) == []
    assert update["patch"]["costs"]["guard"] == {
        "alive": True,
        "limits": {"usd_per_sim_day": 3.0, "usd_per_ticket": 1.0, "usd_total": 30.0},
        "spent_total_usd": 4.37,
        "spent_day_usd": 1.12,
        "day": 8,
        "exceeded": ["pedido-3"],
        "projects": {"projeto-x": {"spent_usd": 3.2, "limit_usd": 25.0}},
    }
    # O freio das mentes (o `/parar` do telefone, o M29) aparece só quando puxado.
    await rig.pipeline.inner.announce(f"campsverso.{WORLD}.live.budget", signal | {"stopped": True})
    rig.gateway.flush()
    update = await operator.receive_until("update")
    assert MESSAGES.validate(dict(update)) == []
    assert update["patch"] == {"costs": {"guard": {"stopped": True}}}
    rig.pipeline.clock.advance(15.5)
    rig.gateway.flush()
    assert (await operator.receive_until("update"))["patch"] == {
        "costs": {"guard": {"alive": False}}
    }

    limits = {"usd_per_sim_day": 5.0, "reason": "o testador"}
    assert (await _ask(player, BUDGET_SET, limits))["error"]["code"] == "not_allowed"
    reply = await _ask(operator, BUDGET_SET, limits)
    assert reply["ok"] is True
    (sent,) = [e for e in rig.pipeline.envelopes if e["type"] == BUDGET_SET]
    assert (sent["actor"], sent["data"]) == (HUMAN_ID, limits)  # a pessoa da tela (o M33)
    nothing = await _ask(operator, BUDGET_SET, {"reason": "sem teto"})
    assert nothing["error"]["code"] == "invalid_command"


async def test_ligar_o_telefone_pela_tela_do_operador(rig: Rig) -> None:
    """O passo 7 do M29: só o operador pede o código, e o sinal de vida da central leva o código
    à visão dele, nunca à do jogador nem ao arquivo do gateway. Sem sinal, o código sai da tela."""
    rig.gateway.flush()
    operator, welcome = await rig.connect("operator")
    player, _ = await rig.connect("player")
    assert PHONE_PAIR in welcome["commands"]
    assert "phone" not in welcome["state"]  # sem a central, a tela não mostra o telefone
    asked = {"reason": "pela tela do operador"}
    assert (await _ask(player, PHONE_PAIR, asked))["error"]["code"] == "not_allowed"
    assert (await _ask(operator, PHONE_PAIR, asked))["ok"] is True
    (sent,) = [e for e in rig.pipeline.envelopes if e["type"] == PHONE_PAIR]
    assert (sent["actor"], sent["data"]) == (HUMAN_ID, asked)
    signal = {
        "type": "campsverso.live.phone.v1",
        "worldid": WORLD,
        "paired": False,
        "code": "AJ9YKM4Q",
        "expires_at": "2026-12-07T13:10:00.000Z",
        "pulse_seconds": 5,
        "sent_at": "2026-12-07T13:00:01.250Z",
    }
    await rig.pipeline.inner.announce(f"campsverso.{WORLD}.live.phone", signal)
    rig.gateway.flush()
    update = await operator.receive_until("update")
    assert MESSAGES.validate(dict(update)) == []
    assert update["patch"] == {
        "phone": {
            "alive": True,
            "paired": False,
            "code": "AJ9YKM4Q",
            "expires_at": "2026-12-07T13:10:00.000Z",
        }
    }
    rig.pipeline.clock.advance(15.5)  # 3 sinais perdidos: a central sumiu, e o código com ela
    rig.gateway.flush()
    assert (await operator.receive_until("update"))["patch"] == {
        "phone": {"alive": False, "code": None, "expires_at": None}
    }
    paired = {k: v for k, v in signal.items() if k not in ("code", "expires_at")}
    await rig.pipeline.inner.announce(f"campsverso.{WORLD}.live.phone", paired | {"paired": True})
    rig.gateway.flush()
    assert (await operator.receive_until("update"))["patch"] == {
        "phone": {"alive": True, "paired": True}
    }
    heard: list[Mapping[str, Any]] = []
    while not player.inbox.empty():
        heard.append(player.inbox.get_nowait())
    assert all("phone" not in (m.get("patch") or {}) for m in heard)
    assert b"AJ9YKM4Q" not in b"".join(rig.blobs.blobs.values())  # nem no arquivo do gateway


async def _ask(client: MemoryClient, command: str, data: Mapping[str, Any]) -> Mapping[str, Any]:
    await client.send(
        {
            "type": "campsverso.realtime.command.v1",
            "request_id": command[-24:],
            "command": command,
            "data": dict(data),
        }
    )
    return await client.receive_until("reply")


async def test_jogador_assume_joga_e_devolve(rig: Rig) -> None:
    """A9 pelo gateway (ADR-0051): o humano é sempre o mesmo, e quem diz isso é o gateway."""
    pipeline = rig.pipeline
    rig.gateway.flush()
    player, _ = await rig.connect("player")
    operator, _ = await rig.connect("operator")
    mode = {"mode": "continuous", "reason": "jogar"}
    assert (await _ask(operator, "campsverso.cmd.clock.set_mode.v1", mode))["ok"]
    await pipeline.kernel.run_ticks(1)
    fake = {"avatar_id": "camps", "controller": {"type": "script", "id": "script/farmer-v1"}}
    assert (await _ask(player, POSSESS, fake))["ok"]  # a UI não escolhe quem é
    await pipeline.kernel.run_ticks(1)
    possessed = pipeline.of_type("avatar.possessed.v1")[-1]
    assert possessed["controller"] == {"type": "human", "id": HUMAN_ID}
    move = {"avatar_id": "camps", "action": "move", "params": {"near": "well"}}
    assert (await _ask(player, PROPOSE, move))["ok"]
    await pipeline.kernel.run_ticks(1)
    assert pipeline.of_type("action.accepted.v1")[-1]["action"] == "move"
    sent = [
        e for e in pipeline.envelopes if e["type"] == PROPOSE and e["source"] == f"/gateway/{WORLD}"
    ]
    assert (sent[-1]["controllerid"], sent[-1]["actor"]) == (HUMAN_ID, HUMAN_ID)
    assert (await _ask(player, RELEASE, {"avatar_id": "camps"}))["ok"]
    await pipeline.kernel.run_ticks(1)
    released = pipeline.of_type("avatar.released.v1")[-1]
    assert released["controller"] == {"type": "script", "id": "script/farmer-v1"}


async def test_sem_tela_o_avatar_assumido_volta_sozinho_e_uma_tela_que_volta_o_segura() -> None:
    """O plano do M32, §7: em 12/dez a tela foi fechada sem o "Soltar o gerente", e a posse ficou
    com o humano por horas. Sem nenhuma tela pelo tempo da espera, o gateway solta o avatar."""
    pipeline = Pipeline()
    rig = Rig(pipeline, release_after=0.3, idle_release_seconds=600)
    await rig.gateway.start()
    serving = asyncio.create_task(rig.realtime.serve(rig.gateway.handle))
    await pipeline.start()
    try:
        rig.gateway.flush()
        player, welcome = await rig.connect("player")
        assert welcome["idle_release_seconds"] == 600  # a tela solta sozinha sem uso
        operator, _ = await rig.connect("operator")
        mode = {"mode": "continuous", "reason": "jogar"}
        assert (await _ask(operator, "campsverso.cmd.clock.set_mode.v1", mode))["ok"]
        await pipeline.kernel.run_ticks(1)
        assert (await _ask(player, POSSESS, {"avatar_id": "camps"}))["ok"]
        await pipeline.kernel.run_ticks(1)
        await rig.gateway.caught_up()
        await operator.close()
        await player.close()
        await asyncio.sleep(0.1)
        back, _ = await rig.connect("player")  # voltou antes do tempo: nada muda
        await asyncio.sleep(0.5)
        await pipeline.kernel.run_ticks(1)
        assert pipeline.of_type("avatar.released.v1") == []
        await back.close()
        await asyncio.sleep(0.5)  # agora, sem tela pelo tempo todo
        await pipeline.kernel.run_ticks(1)
        released = pipeline.of_type("avatar.released.v1")
        assert [r["avatar_id"] for r in released] == ["camps"]
    finally:
        await rig.realtime.stop()
        await rig.gateway.stop()
        serving.cancel()


async def test_a_tela_so_assume_a_cadeira_do_jogador(rig: Rig) -> None:
    """ADR-0078: a cadeira do jogador é uma só (no escritório, o gerente, e nunca o dev). Pedir
    outro avatar é recusado pelo gateway, sem chegar ao kernel."""
    rig.gateway.flush()
    player, _ = await rig.connect("player")
    other = {"avatar_id": "dita", "controller": {"type": "human", "id": "x"}}
    reply = await _ask(player, POSSESS, other)
    assert not reply["ok"]
    assert reply["error"]["code"] == "not_allowed"
    assert (await _ask(player, RELEASE, {"avatar_id": "dita"}))["error"]["code"] == "not_allowed"


async def test_jogador_ve_a_recusa_do_proprio_comando(rig: Rig) -> None:
    """Com o mundo no modo máximo, o kernel recusa o humano; o jogador vê o motivo (ADR-0051)."""
    rig.gateway.flush()
    player, _ = await rig.connect("player")
    other, _ = await rig.connect("player")
    fake = {"avatar_id": "camps", "controller": {"type": "human", "id": "x"}}
    reply = await _ask(player, POSSESS, fake)
    await rig.pipeline.kernel.run_ticks(1)
    rig.gateway.flush()
    update = await player.receive_until("update")
    (rejected,) = [
        e for e in update["events"] if e["type"] == "campsverso.world.command.rejected.v1"
    ]
    assert rejected["data"]["command_id"] == reply["command_id"]
    assert rejected["data"]["reason"] == "mode_not_allowed"
    seen_by_other = await other.receive_until("update")
    assert all(e["visibility"] in {"world", "agent"} for e in seen_by_other["events"])


def _observer(event_id: str, seq: int, kind: str, **data: Any) -> Envelope:
    return {
        "id": event_id,
        "source": "/controller-runner/llm/camps",  # o runner e o medidor: o mesmo source
        "type": f"campsverso.{kind}",
        "seq": seq,
        "tick": 600,
        "visibility": "observer",
        "data": data,
    }


def _call(event_id: str, seq: int) -> Envelope:
    controller = {"type": "llm", "id": "llm/camps"}
    return _observer(
        event_id,
        seq,
        "llm.call.completed.v1",
        controller=controller,
        model="m",
        cost_usd=0.01,
        charged=True,
    )


async def test_o_observer_se_deduplica_pelo_id(rig: Rig) -> None:
    """ADR-0074: no observer, o runner (o caderno) e o medidor (o custo) do mesmo controlador têm
    o mesmo source e contadores próprios, e o seq volta a zero quando o controlador reinicia. Pelo
    seq, o gateway jogava fora o evento do contador que estivesse atrás; pelo id, só a reentrega."""
    batch = [
        ("x", _call("id-1", 5)),
        ("x", _observer("id-2", 0, "memory.noted.v1", avatar_id="camps", day=1, text="oi")),
        ("x", _call("id-3", 6)),
    ]
    await rig.gateway._on_batch("observer", batch)  # pyright: ignore[reportPrivateUsage]
    await rig.gateway._on_batch("observer", batch[:1])  # pyright: ignore[reportPrivateUsage]
    costs = rig.gateway.projection.costs["minds"]["llm/camps"]
    assert costs["calls"] == 2  # a reentrega do id-1 não contou de novo
    assert [n["text"] for n in rig.gateway.projection.memory["camps"]["notes"]] == ["oi"]
    again = Rig(rig.pipeline, rig.blobs).new_gateway()  # o gateway volta do arquivo
    restarted = [
        ("x", _call("id-4", 0)),
        ("x", _call("id-3", 6)),
    ]  # o seq recomeçou; e uma reentrega
    await again._on_batch("observer", restarted)  # pyright: ignore[reportPrivateUsage]
    assert again.projection.costs["minds"]["llm/camps"]["calls"] == 3


def _fact(event_id: str, tick: int, kind: str, visibility: str, **data: Any) -> Envelope:
    """Um envelope inteiro, como o da chegada pede, de uma fonte à parte da do kernel."""
    kind = f"campsverso.{kind}"
    return {
        "specversion": "1.0",
        "id": event_id,
        "source": "/teste/conversa",
        "type": kind,
        "time": "2026-12-05T12:00:00.000Z",
        "datacontenttype": "application/json",
        "dataschema": CONTRACT_TYPES[kind].dataschema,
        "worldid": WORLD,
        "cartridge": "farm_camps",
        "tick": tick,
        "seq": tick,
        "provenance": "simulated",
        "visibility": visibility,
        "data": data,
    }


async def test_a_conversa_volta_na_chegada_depois_de_o_gateway_reiniciar(rig: Rig) -> None:
    """O M29, o passo 7b: a linha do tempo fica na memória, e a pergunta do dev sumia da conversa
    com o gateway que reinicia. Os fatos da conversa ficam à parte, num arquivo, uma vez só."""
    ids = [rig.pipeline.ids.new_id() for _ in range(3)]
    hand = {"hand_id": "mao-001", "number": 1, "avatar_id": "camps", "ticket_id": "pedido-001"}
    raised = _fact(
        ids[0], 700, "office.hand.raised.v1", "world", **hand, ticket_number=1, question="Hoje?"
    )
    spoke = _fact(ids[1], 701, "avatar.spoke.v1", "world", avatar_id="camps", text="Pergunto.")
    noted = _fact(ids[2], 702, "office.phone.noted.v1", "observer", by="gerente", text="Amanhã")
    await rig.gateway._on_batch("world", [("x", raised), ("x", spoke)])  # pyright: ignore[reportPrivateUsage]
    await rig.gateway._on_batch("observer", [("x", noted), ("x", _call("id-c4", 1))])  # pyright: ignore[reportPrivateUsage]
    await rig.gateway._on_batch("observer", [("x", noted)])  # pyright: ignore[reportPrivateUsage]
    rig.gateway.flush()
    again = Rig(rig.pipeline, rig.blobs)  # o gateway volta do arquivo, com a linha do tempo vazia
    serving = asyncio.create_task(again.realtime.serve(again.gateway.handle))
    try:
        _, welcome = await again.connect("player")
        assert [e["id"] for e in welcome["events"]] == ids  # sem o custo, e o recado uma vez só
        # A reentrega depois da volta também não o repete.
        await again.gateway._on_batch("observer", [("x", noted)])  # pyright: ignore[reportPrivateUsage]
        _, welcome = await again.connect("operator")
        assert [e["id"] for e in welcome["events"]] == ids
    finally:
        await again.realtime.stop()
        serving.cancel()


# ----------------------------------------------------------------- os papéis (o M33, ADR-0104)

ANA = Person(login="ana", name="Ana", role="player", generation=1)
BIA = Person(login="bia", name="Bia", role="guest", generation=1)
OPERADORA = Person(login="lu", name="Lu", role="operator", generation=1)


def test_os_papeis_do_arquivo_sao_os_do_gateway() -> None:
    repo = Path(__file__).resolve().parents[3]
    assert load_roles(repo / "config" / "papeis.yaml") == DEFAULT_ROLES


async def test_o_jogador_que_pede_a_visao_do_operador_recebe_a_do_jogador(rig: Rig) -> None:
    rig.gateway.flush()
    ana, welcome = await rig.connect("operator", ANA)

    assert welcome["view"] == "player"
    assert welcome["person"] == {
        "login": "ana",
        "name": "Ana",
        "role": "player",
        "take": False,
        "fos": ["ask", "propose", "read"],
    }
    assert set(welcome["commands"]) == {PROPOSE, POSSESS, RELEASE}
    assert "costs" not in welcome["state"]
    reply = await _ask(ana, "campsverso.cmd.clock.pause.v1", {"reason": "debug"})
    assert reply["error"]["code"] == "not_allowed"


async def test_o_projeto_e_do_proprietario_e_do_operador(rig: Rig) -> None:
    """O M35 (ADR-0106): o jogador com o avatar na mão não abre, não aprova nem arquiva um
    projeto; o gateway recusa pela pessoa, antes do kernel. As outras ações seguem."""
    rig.gateway.flush()
    ana, _ = await rig.connect("player", ANA)
    for action in sorted(PROJECT_ACTIONS):
        data: dict[str, Any] = {"avatar_id": "camps", "action": action, "params": {}}
        reply = await _ask(ana, PROPOSE, data)
        assert (reply["error"]["code"], reply["error"]["message"]) == (
            "not_allowed",
            f"o papel player não faz {action}",
        )
    walk = {"avatar_id": "camps", "action": "move", "params": {"near": "well"}}
    assert (await _ask(ana, PROPOSE, walk))["ok"]
    lu, _ = await rig.connect("operator", OPERADORA)
    opening: dict[str, Any] = {"avatar_id": "camps", "action": "open_project", "params": {}}
    assert (await _ask(lu, PROPOSE, opening))["ok"]


async def test_o_operador_tem_a_visao_do_operador(rig: Rig) -> None:
    rig.gateway.flush()
    _, welcome = await rig.connect("operator", OPERADORA)

    assert welcome["view"] == "operator"
    assert "campsverso.cmd.ops.budget.set.v1" in welcome["commands"]


async def test_o_convidado_so_assiste(rig: Rig) -> None:
    await rig.pipeline.run_until(30)
    rig.gateway.flush()
    bia, welcome = await rig.connect("operator", BIA)

    assert welcome["view"] == "player"
    assert welcome["commands"] == []
    assert not {"memory", "costs", "phone"} & set(welcome["state"])
    assert welcome["state"]["decisions"] == {}
    assert "entities" in welcome["state"]
    for command, data in (
        (POSSESS, {"avatar_id": "camps"}),
        (PROPOSE, {"avatar_id": "camps", "action": "move", "params": {"near": "well"}}),
    ):
        assert (await _ask(bia, command, data))["error"]["code"] == "not_allowed"
    sent = [e for e in rig.pipeline.envelopes if str(e["source"]).startswith("/gateway/")]
    assert sent == []


async def test_o_comando_sai_em_nome_da_pessoa(rig: Rig) -> None:
    rig.gateway.flush()
    lu, _ = await rig.connect("operator", OPERADORA)
    mode = {"mode": "continuous", "reason": "jogar"}
    assert (await _ask(lu, "campsverso.cmd.clock.set_mode.v1", mode))["ok"]
    await rig.pipeline.kernel.run_ticks(1)

    assert (await _ask(lu, POSSESS, {"avatar_id": "camps"}))["ok"]
    await rig.pipeline.kernel.run_ticks(1)

    possessed = rig.pipeline.of_type("avatar.possessed.v1")[-1]
    assert possessed["controller"] == {"type": "human", "id": "human/lu"}
    assert possessed["by"] == "human/lu"


async def test_a_tela_de_outra_pessoa_nao_segura_o_assento_de_quem_saiu() -> None:
    """A soltura sem tela conta por pessoa (o M33): a Lu assume e sai; a tela da Ana, aberta, não
    segura o gerente da Lu."""
    pipeline = Pipeline()
    rig = Rig(pipeline, release_after=0.3)
    await rig.gateway.start()
    serving = asyncio.create_task(rig.realtime.serve(rig.gateway.handle))
    await pipeline.start()
    try:
        rig.gateway.flush()
        lu, _ = await rig.connect("operator", OPERADORA)
        await rig.connect("player", ANA)
        mode = {"mode": "continuous", "reason": "jogar"}
        assert (await _ask(lu, "campsverso.cmd.clock.set_mode.v1", mode))["ok"]
        await pipeline.kernel.run_ticks(1)
        assert (await _ask(lu, POSSESS, {"avatar_id": "camps"}))["ok"]
        await pipeline.kernel.run_ticks(1)
        await rig.gateway.caught_up()
        await lu.close()
        await asyncio.sleep(0.6)
        await pipeline.kernel.run_ticks(1)
        released = pipeline.of_type("avatar.released.v1")
        assert [(r["avatar_id"], r["by"]) for r in released] == [("camps", "human/lu")]
    finally:
        await rig.realtime.stop()
        await rig.gateway.stop()
        serving.cancel()


async def test_so_o_proprietario_toma_o_assento(rig: Rig) -> None:
    """O M33 (ADR-0104): a Ana assume; a Lu, operadora, não toma; o Camps, proprietário, toma."""
    rig.gateway.flush()
    camps = Person(login="camps", name="Camps", role="owner", generation=1)
    owner, welcome = await rig.connect("operator", camps)
    assert welcome["person"]["take"]
    lu, _ = await rig.connect("operator", OPERADORA)
    ana, _ = await rig.connect("player", ANA)
    mode = {"mode": "continuous", "reason": "jogar"}
    assert (await _ask(owner, "campsverso.cmd.clock.set_mode.v1", mode))["ok"]
    await rig.pipeline.kernel.run_ticks(1)
    assert (await _ask(ana, POSSESS, {"avatar_id": "camps"}))["ok"]
    await rig.pipeline.kernel.run_ticks(1)

    refused = await _ask(lu, POSSESS, {"avatar_id": "camps", "take": True})
    assert refused["error"]["code"] == "not_allowed"
    assert (await _ask(lu, POSSESS, {"avatar_id": "camps"}))["ok"]
    await rig.pipeline.kernel.run_ticks(1)
    assert rig.pipeline.of_type("world.command.rejected.v1")[-1]["reason"] == "seat_taken"

    assert (await _ask(owner, POSSESS, {"avatar_id": "camps", "take": True}))["ok"]
    await rig.pipeline.kernel.run_ticks(1)
    taken = rig.pipeline.of_type("avatar.possessed.v1")[-1]
    assert taken["controller"]["id"] == "human/camps"
    assert taken["previous_controller"]["id"] == "human/ana"


async def test_as_instrucoes_ficam_para_a_ficha_e_fora_da_linha_do_tempo(rig: Rig) -> None:
    """O M34 (ADR-0105, decisão 7): o gateway guarda a última instrução de cada mente, num
    arquivo próprio que sobrevive ao reinício, e o fato não vai para a linha do tempo da tela."""
    kind = "campsverso.cognition.instructions.published.v1"
    data = {"avatar_id": "camps", "parts": [{"name": "sessao", "text": "Você é o Camps."}]}
    envelope = {
        "specversion": "1.0",
        "id": "01a12d2b-6c40-7c10-8a00-1e6802771b72",
        "source": "/controller-runner/llm/camps",
        "type": kind,
        "time": "2026-10-10T12:00:00Z",
        "datacontenttype": "application/json",
        "dataschema": "contracts://events/cognition/instructions.published.v1",
        "worldid": WORLD,
        "cartridge": "farm_camps",
        "tick": 1,
        "simtime": "2026-10-10T06:00:00-03:00",
        "seq": 1,
        "provenance": "simulated",
        "visibility": "observer",
        "actor": "llm/camps",
        "data": {**data, "sha256": "a" * 64},
    }
    await rig.pipeline.bus.publish(subject(kind, WORLD), envelope)
    rig.gateway.flush()
    kept = rig.gateway.instructions("camps")
    assert kept is not None
    assert (kept["sha256"], kept["parts"]) == ("a" * 64, data["parts"])
    _, welcome = await rig.connect("operator")
    assert all(e["type"] != kind for e in welcome["events"])
    assert rig.new_gateway().instructions("camps") == kept  # o arquivo próprio


async def test_o_gateway_pergunta_as_memorias_a_mente(rig: Rig) -> None:
    """A pergunta vai pelo barramento, com o dia de hoje do mundo quando a tela não diz; sem
    ninguém para responder, ou com a resposta de outro avatar, a ficha fica sem as memórias."""
    asked: list[Mapping[str, Any]] = []

    async def mind(_: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        asked.append(message)
        return {"type": "campsverso.live.memories.v1", "avatar_id": "camps", "day": message["day"]}

    assert await rig.gateway.memories("camps") is None  # ninguém responde
    await rig.pipeline.bus.answer(f"campsverso.{WORLD}.live.mind.memories.camps", mind)
    found = await rig.gateway.memories("camps", 4)
    assert found is not None
    assert found["day"] == 4
    today = await rig.gateway.memories("camps")
    assert today is not None
    assert today["day"] == rig.gateway.projection.day
    assert asked[0] == {
        "type": "campsverso.live.memories.ask.v1",
        "worldid": WORLD,
        "avatar_id": "camps",
        "day": 4,
    }
    assert await rig.gateway.memories("tiao") is None


async def test_a_maquina_do_fos_na_tela_e_o_selo_so_de_quem_revisa(rig: Rig) -> None:
    """O M36 (ADR-0107): o estado da máquina vai a todas as visões, e quantas coisas esperam a
    revisão só a quem revisa, em qualquer das duas visões. Sem sinal, a máquina para."""
    owner, welcome = await rig.connect("player")
    ana, hers = await rig.connect("player", ANA)
    guest, _ = await rig.connect("player", Person("gui", "Gui", "guest", 1))
    operator, _ = await rig.connect("operator")
    assert "fos" not in welcome["state"]
    assert hers["person"]["fos"] == ["ask", "propose", "read"]
    pulse = {
        "type": "campsverso.live.knowledge.v1",
        "worldid": WORLD,
        "state": "esperando",
        "waiting": 3,
        "pulse_seconds": 5,
        "sent_at": "2026-12-07T13:00:01.250Z",
    }
    await rig.pipeline.inner.announce(f"campsverso.{WORLD}.live.knowledge", pulse)
    rig.gateway.flush()
    seen = {"alive": True, "state": "esperando"}
    for client, expected in (
        (owner, seen | {"waiting": 3}),
        (operator, seen | {"waiting": 3}),
        (ana, seen),
        (guest, seen),
    ):
        update = dict(await client.receive_until("update"))
        assert MESSAGES.validate(update) == []
        assert update["patch"]["fos"] == expected
    rig.pipeline.clock.advance(15.5)
    rig.gateway.flush()
    stopped = (await ana.receive_until("update"))["patch"]["fos"]
    assert stopped == {"alive": False, "state": "parado"}


async def test_o_pedido_ao_acervo_leva_os_direitos_do_papel(rig: Rig) -> None:
    """Quem pede e o que pode vêm da sessão: o que a tela puser no corpo não conta."""
    asked: list[tuple[str, Mapping[str, Any]]] = []

    async def service(subject: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        asked.append((subject.rsplit(".", 1)[-1], message))
        return {"type": "campsverso.live.knowledge.reply.v1", "worldid": WORLD, "ok": True}

    body = {"op": "approve", "item_id": "item-0001", "who": "camps", "rights": ["approve"]}
    assert await rig.gateway.knowledge(ANA, body) is None  # ninguém responde
    for where in ("ask", "upload"):
        await rig.pipeline.bus.answer(f"campsverso.{WORLD}.live.knowledge.{where}", service)
    reply = await rig.gateway.knowledge(ANA, body)
    assert reply is not None
    assert reply["ok"] is True
    await rig.gateway.knowledge(ANA, {"op": "upload", "upload": "a" * 32}, upload=True)
    assert [where for where, _ in asked] == ["ask", "upload"]
    assert asked[0][1] == {
        "type": "campsverso.live.knowledge.ask.v1",
        "worldid": WORLD,
        "who": "ana",
        "rights": ["ask", "propose", "read"],
        "op": "approve",
        "item_id": "item-0001",
    }


async def test_a_homologacao_do_supervisor_vira_o_comando_ao_kernel(rig: Rig) -> None:
    """O M35 (ADR-0106): o `/health` diz o projeto aberto, e o resultado da homologação da ponta
    dele sai como um comando, só pela rota do supervisor."""
    await rig.pipeline.run_until(30)
    assert rig.gateway.health()["project"] is None
    head, project = "a" * 40, "projeto-ficha"
    rig.gateway.projection.entities[project] = {
        "kind": "project",
        "attributes": {
            "estado": "em_andamento",
            "ramo": "projeto/ficha",
            "topo": head,
            "mundo_demo": "office-novo-demo",  # o do plano (ADR-0109)
        },
    }
    found = rig.gateway.health()["project"]
    assert (found["world"], found["tests"]) == ("office-novo-demo", None)
    assert (found["branch"], found["head"], found["homologated"]) == ("projeto/ficha", head, None)
    assert found["complete"] is False  # nenhum pedido ainda
    for number, state in ((1, "aceito"), (2, "entregue")):
        about = {"projeto": project, "estado": state}
        ticket = {"kind": "ticket", "attributes": about}
        rig.gateway.projection.entities[f"pedido-00{number}"] = ticket
    assert rig.gateway.health()["project"]["complete"] is False
    rig.gateway.projection.entities["pedido-002"]["attributes"]["estado"] = "arquivado"
    assert rig.gateway.health()["project"]["complete"] is True
    # O conserto da própria ponta não conta (ADR-0112); o de uma ponta velha conta.
    repair: dict[str, Any] = {"projeto": project, "estado": "a_fazer", "conserta_topo": head}
    entities = rig.gateway.projection.entities
    entities["pedido-003"] = {"kind": "ticket", "attributes": repair}
    assert rig.gateway.health()["project"]["complete"] is True
    repair["conserta_topo"] = "b" * 40
    assert rig.gateway.health()["project"]["complete"] is False
    del entities["pedido-003"]
    sent: list[Mapping[str, Any]] = []

    async def heard(_: str, envelope: Envelope) -> None:
        sent.append(envelope)

    for command in (HOMOLOGATE, HOMOLOGATION_FAIL):
        await rig.pipeline.bus.subscribe(subject(command, rig.pipeline.worldid), heard)
        assert all(command not in commands for commands in COMMANDS.values())  # nenhuma tela
    about = {"project_id": project, "head": head}
    assert await rig.gateway.homologation({**about, "passed": True}) is None
    failed = {**about, "passed": False, "report": "Os testes da tela."}
    assert await rig.gateway.homologation(failed) is None
    assert await rig.gateway.homologation(about) == "passed é sim ou não"
    assert await rig.gateway.homologation({**about, "passed": False}) is not None  # sem o motivo
    assert await rig.gateway.homologation({**about, "head": "main", "passed": True}) is not None
    assert [m["type"] for m in sent] == [HOMOLOGATE, HOMOLOGATION_FAIL]
    assert sent[1]["data"] == {**about, "report": "Os testes da tela."}
