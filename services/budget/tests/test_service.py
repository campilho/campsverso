"""A guarda no pipeline em memória (ADR-0058): chamadas cobradas estouram o teto e o kernel para."""

from typing import Any

from campsverso_adapters import MemoryBlobStore
from campsverso_budget.ledger import BudgetLimits
from campsverso_budget.service import (
    COMPLETED,
    EXCEEDED,
    LIMITS_CHANGED,
    PAUSE,
    PROJECT_CLOSED,
    PROJECT_OPENED,
    PROJECT_REQUESTED,
    PULSE,
    SET,
    SWITCH,
    SWITCHED,
    THRESHOLD,
    TICKET_CREATED,
    BudgetService,
)
from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_testkit.farm import WORLD
from campsverso_testkit.pipeline import Pipeline

RESUME = "campsverso.cmd.clock.resume.v1"
LIMITS = BudgetLimits(usd_per_sim_day=0.6, usd_total=10.0)


def _call(
    pipeline: Pipeline,
    seq: int,
    tick: int,
    cost: float,
    *,
    charged: bool = True,
    ticket_id: str | None = None,
) -> dict[str, Any]:
    envelope: dict[str, Any] = {
        "specversion": "1.0",
        "id": pipeline.ids.new_id(),
        "source": "/controller-runner/llm/haiku",
        "type": COMPLETED,
        "time": "2026-10-18T03:00:00Z",
        "datacontenttype": "application/json",
        "dataschema": "contracts://events/llm/call.completed.v1",
        "worldid": WORLD,
        "cartridge": "farm_camps",
        "tick": tick,
        "simtime": "2026-10-10T06:10:00-03:00",
        "seq": seq,
        "provenance": "simulated",
        "visibility": "observer",
        "actor": "system/controller-runner",
        "data": {
            "controller": {"type": "llm", "id": "llm/haiku"},
            "purpose": "decision",
            "provider": "anthropic",
            "model": "claude-haiku-5-5",
            "prompt_sha256": "ab" * 32,
            "latency_ms": 900,
            "usage": {"input_tokens": 10, "output_tokens": 5},
            "cost_usd": cost,
            "charged": charged,
            "stop_reason": "tool_use",
        },
    }
    if ticket_id is not None:
        envelope["data"]["ticket_id"] = ticket_id
    return envelope


async def test_estourar_o_teto_do_dia_pausa_o_mundo_e_o_gasto_sobrevive_a_uma_queda() -> None:
    pipeline = Pipeline(controller="none")
    blobs = MemoryBlobStore()
    guard = BudgetService(
        WORLD, LIMITS, pipeline.bus, blobs, pipeline.clock, pipeline.ids, pipeline.telemetry
    )
    await guard.start()
    await pipeline.start()
    assert pipeline.core.paused is False

    async def call(seq: int, tick: int, cost: float, **kw: Any) -> None:
        await pipeline.bus.publish(
            subject(COMPLETED, WORLD), _call(pipeline, seq, tick, cost, **kw)
        )

    await call(0, 10, 0.25)
    await call(1, 20, 0.40, charged=False)  # reproduzida da fita: não conta
    await call(2, 30, 0.25)
    assert pipeline.core.paused is False
    assert [n["threshold_pct"] for n in pipeline.of_type("ops.budget.threshold_reached.v3")] == [
        50,
        80,
    ]
    await call(3, 40, 0.25)
    assert pipeline.core.paused is True  # o kernel recebeu cmd.clock.pause pelo barramento
    pauses = pipeline.of_type("cmd.clock.pause.v1")
    assert pauses == [{"reason": "budget"}]
    (exceeded,) = pipeline.of_type("ops.budget.exceeded.v3")
    assert exceeded == {
        "scope": "day",
        "day": 1,
        "spent_usd": 0.75,
        "limit_usd": 0.6,
        "paused": True,
    }
    assert guard.paused_times == 1
    assert [
        e["type"] for _, e in pipeline.inner.published if e["type"] in (THRESHOLD, PAUSE, EXCEEDED)
    ] == [THRESHOLD, THRESHOLD, THRESHOLD, PAUSE, EXCEEDED]

    # A guarda caiu e voltou: o livro-caixa veio do arquivo, e uma chamada repetida não conta.
    again = BudgetService(
        WORLD, LIMITS, pipeline.bus, blobs, pipeline.clock, pipeline.ids, pipeline.telemetry
    )
    assert again.ledger.total == 0.75
    assert again.ledger.record(pipeline.inner.published[-5][1]["id"], 1, 0.25) == []
    await guard.stop()


async def test_retomado_com_o_teto_estourado_a_proxima_chamada_pausa_de_novo() -> None:
    """Só o operador retoma o mundo. Se ele retomar sem subir o teto, a guarda não deixa o gasto
    seguir: a chamada cobrada seguinte pausa de novo, sem repetir os avisos de limiar."""
    pipeline = Pipeline(controller="none")
    guard = BudgetService(
        WORLD,
        BudgetLimits(usd_per_sim_day=0.6, usd_total=1.0),
        pipeline.bus,
        MemoryBlobStore(),
        pipeline.clock,
        pipeline.ids,
        pipeline.telemetry,
    )
    await guard.start()
    await pipeline.start()

    async def call(seq: int, tick: int, cost: float) -> None:
        await pipeline.bus.publish(subject(COMPLETED, WORLD), _call(pipeline, seq, tick, cost))

    async def resume() -> None:
        envelope = _call(pipeline, 0, 0, 0.0)
        del envelope["tick"], envelope["simtime"]
        envelope["source"], envelope["actor"] = "/operator/teste", "human/operator"
        envelope["type"], envelope["data"] = RESUME, {}
        envelope["dataschema"] = "contracts://commands/clock/resume.v1"
        await pipeline.bus.publish(subject(RESUME, WORLD), envelope)
        assert pipeline.core.paused is False

    def published() -> list[str]:
        kinds = (THRESHOLD, PAUSE, EXCEEDED)
        return [e["type"] for _, e in pipeline.inner.published if e["type"] in kinds]

    await call(0, 10, 0.70)  # o dia estoura de uma vez: 50, 80 e 100% do dia, e 50% do mundo
    assert pipeline.core.paused is True
    assert published() == [THRESHOLD, THRESHOLD, THRESHOLD, PAUSE, EXCEEDED, THRESHOLD]

    await resume()
    await call(1, 20, 0.05)  # o teto do dia continua estourado: pausa de novo, sem limiar novo
    assert pipeline.core.paused is True
    assert published()[6:] == [PAUSE, EXCEEDED]
    assert guard.paused_times == 2

    await resume()
    await call(2, 30, 0.40)  # o dia de novo, e o mundo passa de 80% e do teto dele
    assert pipeline.core.paused is True
    assert published()[8:] == [PAUSE, EXCEEDED, THRESHOLD, THRESHOLD, EXCEEDED]
    assert guard.paused_times == 3  # uma pausa por chamada, mesmo com os dois tetos
    assert [e["scope"] for e in pipeline.of_type("ops.budget.exceeded.v3")] == [
        "day",
        "day",
        "day",
        "total",
    ]
    await guard.stop()


def _guard(pipeline: Pipeline, limits: BudgetLimits, **kw: Any) -> BudgetService:
    return BudgetService(
        WORLD,
        limits,
        pipeline.bus,
        MemoryBlobStore(),
        pipeline.clock,
        pipeline.ids,
        pipeline.telemetry,
        **kw,
    )


async def test_no_escritorio_o_teto_desliga_a_mente_e_o_mundo_segue() -> None:
    """`on_exceeded: mind_off` (ADR-0080): no teto do dia, a guarda avisa sem pedir a pausa; quem
    reage é a mente, que desliga e deixa a rotina conduzir o dev."""
    pipeline = Pipeline(controller="none")
    guard = _guard(
        pipeline, BudgetLimits(usd_per_sim_day=0.6, usd_total=10.0), on_exceeded="mind_off"
    )
    await guard.start()
    await pipeline.start()
    await pipeline.bus.publish(subject(COMPLETED, WORLD), _call(pipeline, 0, 10, 0.7))
    assert pipeline.core.paused is False
    assert [e["type"] for _, e in pipeline.inner.published if e["type"] == PAUSE] == []
    (exceeded,) = pipeline.of_type("ops.budget.exceeded.v3")
    assert (exceeded["scope"], exceeded["paused"]) == ("day", False)
    assert guard.paused_times == 0
    await guard.stop()


async def test_o_teto_do_pedido_nunca_pausa_o_mundo() -> None:
    """O pedido estourado é da mente, que larga o pedido (ADR-0080): mesmo no mundo que pausa, a
    guarda só avisa, com o id do pedido."""
    pipeline = Pipeline(controller="none")
    limits = BudgetLimits(usd_per_sim_day=10.0, usd_total=100.0, usd_per_ticket=1.0)
    guard = _guard(pipeline, limits)
    await guard.start()
    await pipeline.start()
    await pipeline.bus.publish(
        subject(COMPLETED, WORLD), _call(pipeline, 0, 10, 1.2, ticket_id="pedido-1")
    )
    assert pipeline.core.paused is False
    (exceeded,) = pipeline.of_type("ops.budget.exceeded.v3")
    assert exceeded == {
        "scope": "ticket",
        "ticket_id": "pedido-1",
        "spent_usd": 1.2,
        "limit_usd": 1.0,
        "paused": False,
    }
    assert guard.ledger.exceeded_now() == ["pedido-1"]
    await guard.stop()


async def test_o_operador_sobe_o_teto_com_o_mundo_vivo_e_a_guarda_da_sinal_de_vida() -> None:
    """`cmd.ops.budget.set` (ADR-0080): a guarda troca os tetos, publica o fato e um sinal de vida
    logo atrás; o kernel deixa o comando de lado, sem recusa e sem diário. O sinal sai em
    `live.budget`, sem envelope (o exemplo do contrato confere o formato)."""
    pipeline = Pipeline(controller="none")
    guard = _guard(
        pipeline, BudgetLimits(usd_per_sim_day=0.6, usd_total=10.0), on_exceeded="mind_off"
    )
    pulses: list[dict[str, Any]] = []

    async def heard(_: str, message: Any) -> None:
        pulses.append(dict(message))

    await pipeline.inner.subscribe(f"campsverso.{WORLD}.live.budget", heard)
    await guard.start()
    await pipeline.start()
    await guard.announce_pulse(5.0)
    assert pulses[-1]["exceeded"] == []
    assert pulses[-1]["limits"] == {
        "usd_per_sim_day": 0.6,
        "usd_total": 10.0,
    }
    await pipeline.bus.publish(subject(COMPLETED, WORLD), _call(pipeline, 0, 10, 0.7))
    await guard.announce_pulse(5.0)
    assert pulses[-1]["exceeded"] == ["day"]
    assert (pulses[-1]["day"], pulses[-1]["spent_day_usd"]) == (1, 0.7)

    command = _call(pipeline, 0, 10, 0.0)
    command["source"], command["actor"] = "/gateway/teste", "human/operador"
    command["type"], command["dataschema"] = SET, "contracts://commands/ops/budget.set.v1"
    command["data"] = {"usd_per_sim_day": 2.0, "usd_per_ticket": 1.0, "reason": "o testador"}
    # Como a tela manda, pelo gateway: sem o passo nem a hora do mundo. Até 28/nov, a guarda caía
    # aqui, e o comando sem confirmação a derrubava de novo a cada subida.
    del command["tick"], command["simtime"]
    await pipeline.bus.publish(subject(SET, WORLD), command)
    assert guard.failure is None
    (changed,) = pipeline.of_type("ops.budget.limits_changed.v1")
    assert changed == {
        "usd_per_sim_day": 2.0,
        "usd_per_ticket": 1.0,
        "usd_total": 10.0,
        "reason": "o testador",
    }
    assert [
        (e["causationid"], e["tick"], e["simtime"])
        for _, e in pipeline.inner.published
        if e["type"] == LIMITS_CHANGED
    ] == [(command["id"], 10, "2026-10-10T06:10:00-03:00")]  # o instante da última chamada vista
    assert pulses[-1]["type"] == PULSE
    assert pulses[-1]["exceeded"] == []
    assert pulses[-1]["limits"]["usd_per_ticket"] == 1.0
    assert pipeline.of_type("world.command.rejected.v1") == []
    assert set(pulses[-1]) == {
        "type",
        "worldid",
        "limits",
        "spent_total_usd",
        "spent_day_usd",
        "day",
        "exceeded",
        "near",
        "stopped",
        "pulse_seconds",
        "sent_at",
    }
    await guard.stop()


def _switch(pipeline: Pipeline, on: bool) -> dict[str, Any]:
    command = _call(pipeline, 0, 10, 0.0)
    del command["tick"], command["simtime"]
    command["source"], command["actor"] = "/phone/teste", "system/phone"
    command["type"], command["dataschema"] = SWITCH, "contracts://commands/ops/minds.switch.v1"
    command["data"] = {"on": on, "reason": "o /religar do telefone" if on else "o /parar"}
    return command


async def test_o_freio_para_as_mentes_e_vale_depois_de_uma_queda() -> None:
    """`cmd.ops.minds.switch` (o M29): o `/parar` do telefone puxa o freio na guarda, que publica o
    fato e um sinal de vida com `stopped`; um segundo `/parar` não muda nada; o freio fica no
    livro-caixa, e o `/religar` o solta."""
    pipeline = Pipeline(controller="none")
    blobs = MemoryBlobStore()
    guard = BudgetService(
        WORLD,
        LIMITS,
        pipeline.bus,
        blobs,
        pipeline.clock,
        pipeline.ids,
        pipeline.telemetry,
        on_exceeded="mind_off",
    )
    pulses: list[dict[str, Any]] = []

    async def heard(_: str, message: Any) -> None:
        pulses.append(dict(message))

    await pipeline.inner.subscribe(f"campsverso.{WORLD}.live.budget", heard)
    await guard.start()
    await pipeline.start()
    await guard.announce_pulse(5.0)
    assert pulses[-1]["stopped"] is False
    stop = _switch(pipeline, on=False)
    await pipeline.bus.publish(subject(SWITCH, WORLD), stop)
    await pipeline.bus.publish(subject(SWITCH, WORLD), _switch(pipeline, on=False))
    assert guard.failure is None
    assert pipeline.of_type("ops.minds.switched.v1") == [{"on": False, "reason": "o /parar"}]
    assert [e["causationid"] for _, e in pipeline.inner.published if e["type"] == SWITCHED] == [
        stop["id"]
    ]
    assert pulses[-1]["stopped"] is True
    assert "budget.minds_unchanged" in pipeline.telemetry.events()
    assert pipeline.of_type("world.command.rejected.v1") == []  # o kernel deixa o comando de lado
    await guard.stop()

    again = BudgetService(
        WORLD, LIMITS, pipeline.bus, blobs, pipeline.clock, pipeline.ids, pipeline.telemetry
    )
    assert again.ledger.stopped  # depois de uma queda, o freio continua puxado
    await again.start()
    await pipeline.bus.publish(subject(SWITCH, WORLD), _switch(pipeline, on=True))
    assert not again.ledger.stopped
    assert pipeline.of_type("ops.minds.switched.v1")[-1]["on"] is True
    await again.stop()


async def test_o_dia_da_guarda_e_o_do_mundo_com_o_passo_de_250_ms() -> None:
    """A guarda lê o passo no `session.started`, cujo assunto repete o `world`
    (`campsverso.<mundo>.world.world.session.started.v2`). Até 28/nov, o padrão sem a repetição
    nunca casou, e a guarda contava um dia a cada 1.440 passos: no escritório, 6 minutos."""
    pipeline = Pipeline(controller="none", cartridge="office_campsverso")
    blobs = MemoryBlobStore()
    world = pipeline.worldid
    limits = BudgetLimits(usd_per_sim_day=15.0, usd_total=40.0)
    guard = BudgetService(
        world, limits, pipeline.bus, blobs, pipeline.clock, pipeline.ids, pipeline.telemetry
    )
    await guard.start()
    await pipeline.start()  # o kernel publica o session.started.v2, com o tick_ms de 250
    per_day = 86_400_000 // 250

    async def call(seq: int, tick: int) -> None:
        envelope = _call(pipeline, seq, tick, 0.5)
        envelope["worldid"], envelope["cartridge"] = world, "office_campsverso"
        await pipeline.bus.publish(subject(COMPLETED, world), envelope)

    await call(0, 10)
    await call(1, 1_440 * 3)  # 18 minutos depois: o mesmo dia
    await call(2, per_day * 2 + 10)  # o terceiro dia
    assert guard.ledger.by_day == {"1": 1.0, "3": 0.5}
    assert guard.ledger.tick_ms == 250
    await guard.stop()
    # A guarda que sobe de novo, sem o session.started (já confirmado), lembra o passo.
    again = BudgetService(
        world, limits, pipeline.bus, blobs, pipeline.clock, pipeline.ids, pipeline.telemetry
    )
    assert again.ledger.tick_ms == 250


def _fact(pipeline: Pipeline, kind: str, data: dict[str, Any]) -> dict[str, Any]:
    info = CONTRACT_TYPES[kind]
    envelope = _call(pipeline, 0, 5, 0.0)
    envelope.update(
        type=kind, dataschema=info.dataschema, visibility=info.visibility, actor="system/kernel"
    )
    return {**envelope, "source": f"/kernel/{WORLD}", "data": data}


async def test_o_teto_do_projeto_vem_da_abertura_e_para_so_o_projeto() -> None:
    """O escopo `project` (o M35): o teto do fato da abertura, o projeto de cada pedido, o aviso
    v3, o sinal de vida com o gasto e o teto novo pelo operador, sem tocar nos do mundo."""
    pipeline = Pipeline(controller="none")
    guard = _guard(pipeline, BudgetLimits(usd_per_sim_day=50.0, usd_total=100.0))
    pulses: list[dict[str, Any]] = []

    async def heard(_: str, message: Any) -> None:
        pulses.append(dict(message))

    async def put(envelope: dict[str, Any]) -> None:
        await pipeline.bus.publish(subject(envelope["type"], WORLD), envelope)

    opened = {
        "project_id": "projeto-x",
        "title": "O x",
        "requirement": "Um x.",
        "budget_usd": 2,
        "off_hours": False,
        "plan_ticket": 1,
        "by": "gerente",
    }
    ticket = {
        "ticket_id": "pedido-001",
        "number": 1,
        "title": "O plano",
        "description": "",
        "acceptance": "",
        "size": "M",
        "author": "gerente",
        "project": "projeto-x",
    }
    await guard.start()
    await pipeline.bus.subscribe(f"campsverso.{WORLD}.live.budget", heard)
    await pipeline.start()
    requested = {
        "project_id": "projeto-x",
        "title": "O x",
        "request": "Um x.",
        "model": "funcionalidade",
        "people": ["tiago"],
        "opening_budget_usd": 1,
        "by": "gerente",
    }
    await put(_fact(pipeline, PROJECT_REQUESTED, requested))  # o teto da abertura (o M37)
    assert guard.ledger.projects == {"projeto-x": 1.0}
    await put(_fact(pipeline, PROJECT_OPENED, opened))
    await put(_fact(pipeline, TICKET_CREATED, ticket))
    await guard.announce_pulse(5.0)
    await put(_call(pipeline, 1, 10, 2.5, ticket_id="pedido-001"))
    assert pipeline.core.paused is False  # mesmo no mundo que pausa no teto do dia
    (exceeded,) = pipeline.of_type("ops.budget.exceeded.v3")
    assert exceeded == {
        "scope": "project",
        "project_id": "projeto-x",
        "spent_usd": 2.5,
        "limit_usd": 2.0,
        "paused": False,
    }
    command = _fact(pipeline, SET, {"projects": {"projeto-x": 9.0}, "reason": "segue"})
    await put({**command, "actor": "human/operador"})
    (changed,) = pipeline.of_type("ops.budget.limits_changed.v1")
    assert changed["projects"] == {"projeto-x": 9.0}
    assert guard.ledger.limits_changed is False  # os tetos do mundo seguem os do arquivo
    assert pulses[-1]["projects"] == {"projeto-x": {"spent_usd": 2.5, "limit_usd": 9.0}}
    assert pulses[-1]["exceeded"] == []
    await put(_fact(pipeline, PROJECT_CLOSED[0], {"project_id": "projeto-x", "by": "gerente"}))
    await guard.announce_pulse(5.0)
    assert "projects" not in pulses[-1]
    await guard.stop()
