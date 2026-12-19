"""Vários avatares (ADR-0072): um avatar declarado fora do mundo, que entra e sai, a ficha que
distingue o corpo dele (a velocidade, o tempo das ações, o ritmo das necessidades, o gasto de
energia, a capacidade, o desmaio e a visão) e a ação que outro avatar desfaz no meio, num
laboratório próprio."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from campsverso_cartridge_api import (
    Accepted,
    ActionContext,
    AvatarDef,
    AvatarTraits,
    CartridgeManifest,
    ClockDef,
    ControllerRef,
    ControllerType,
    DailyAt,
    EveryMinutes,
    ItemDef,
    KindDef,
    NeedDef,
    Position,
    Rejection,
    SpawnDef,
    SystemContext,
    Validation,
    WorldBuilder,
    WorldOps,
)
from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.errors import WorldRuleError
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world
from campsverso_kernel.testing import SCRIPT, START, LabSystem, command, lab_map

HELPER = ControllerRef("script", "script/bia-v1")
BIA = AvatarTraits(
    speed=0.5,
    action_time={"*": 2.0},
    need_rates={"fome": 2.0},
    energy_cost=1.5,
    capacity=14,
    faints=False,
    vision=2.0,
    night_vision=True,
)


@dataclass(frozen=True)
class Work:
    """Trabalha 4 ticks e gasta 10 de energia."""

    name: str = "work"

    def validate(self, ctx: ActionContext) -> Validation:
        return Accepted(4, "cancel")

    def complete(self, ctx: ActionContext, ops: WorldOps) -> None:
        ops.change_need(ctx.avatar_id, "energia", -10)

    def interrupted(self, ctx: ActionContext, ops: WorldOps, elapsed_ticks: int) -> None:
        pass


@dataclass(frozen=True)
class Take:
    """Pega a pedra da caixa, que é dos dois: confere de novo na conclusão (`Rechecked`)."""

    name: str = "take"

    def validate(self, ctx: ActionContext) -> Validation:
        return self.recheck(ctx) or Accepted(int(ctx.params["ticks"]), "never")

    def recheck(self, ctx: ActionContext) -> Rejection | None:
        return None if ctx.view.items("box").get("pedra") else Rejection("empty")

    def complete(self, ctx: ActionContext, ops: WorldOps) -> None:
        ops.transfer_item("pedra", 1, "box", ctx.avatar_id, "take")

    def interrupted(self, ctx: ActionContext, ops: WorldOps, elapsed_ticks: int) -> None:
        pass


def _arrive(ctx: SystemContext, ops: WorldOps) -> None:
    ops.enter("bia", Position(2, 1), "work_day", {"fome": 0, "energia": 100})


def _go_home(ctx: SystemContext, ops: WorldOps) -> None:
    if ctx.view.present("bia"):
        ops.leave("bia", "end_of_day")


@dataclass(frozen=True)
class Lab3:
    manifest: CartridgeManifest = field(default_factory=lambda: CartridgeManifest("lab3", "0.1.0"))
    bia: AvatarDef = field(default_factory=lambda: AvatarDef("bia", HELPER, BIA, present=False))

    def contribute(self, world: WorldBuilder) -> None:
        world.configure_clock(
            ClockDef(60, "06:00", (("manha", "06:00"), ("noite", "20:00")), default_scale=72)
        )
        world.set_tiles_per_minute(1)
        world.set_map(lab_map())
        world.define_kind(KindDef("avatar", capacity=7))
        world.define_kind(KindDef("box", blocking=True))
        world.define_item(ItemDef("moeda", "moeda"))
        world.define_item(ItemDef("pedra", "recurso", weight=2))
        world.define_need(NeedDef("energia", 100, {"asleep": 12}, role="energy"))
        world.define_need(NeedDef("fome", 10, {"awake": 3, "asleep": 1}))
        world.add_action(Work())
        world.add_action(Take())
        world.add_system(LabSystem("arrive", "scheduled", 10, (DailyAt(("08:00",)),), _arrive))
        world.add_system(LabSystem("home", "scheduled", 10, (DailyAt(("18:00",)),), _go_home))
        world.add_avatar(AvatarDef("ana", SCRIPT))
        world.add_avatar(self.bia)
        world.spawn(SpawnDef("bia", "avatar"))  # fora do mundo: sem posição nem contêiner

    def rules_file(self) -> Path | None:
        return None


def make_core(cartridge: Lab3 | None = None) -> KernelCore:
    definition = build_world("lab3", {"lab3": cartridge or Lab3()})
    core = KernelCore(definition, WorldConfig("lab3-01", 7, START), (), rules_source="test")
    core.start()
    core.drain()
    return core


def _run(core: KernelCore, ticks: int = 1) -> list[Fact]:
    core.drain()
    for _ in range(ticks):
        core.step()
    return core.drain()


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    wanted = f"campsverso.{event}" if re.search(r"\.v\d+$", event) else f"campsverso.{event}.v1"
    return [dict(f.data) for f in facts if f.type == wanted]


def _as_bia(action: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    proposal = command(action, params, controller=HELPER.id)
    proposal["data"]["avatar_id"] = "bia"
    return proposal


def test_o_ajudante_comeca_fora_do_mundo_e_nao_deve_decisao() -> None:
    core = make_core()
    world = core.world
    assert world.avatars() == ["ana"]
    assert not world.present("bia")
    assert world.position_of("bia") is None
    facts = _run(core, 60)  # a primeira hora: só a Ana decide
    assert {d["avatar_id"] for d in _only(facts, "avatar.decision_requested")} <= {"ana"}
    assert world.needs["bia"] == {"energia": 12000, "fome": 1200}  # paradas, como no começo
    core.submit(_as_bia("work"))
    (rejected,) = _only(_run(core), "action.rejected")
    assert (rejected["avatar_id"], rejected["reason"]) == ("bia", "absent")


def test_entrar_e_sair_com_os_eventos_e_o_pedido_de_decisao() -> None:
    core = make_core()
    facts = _run(core, 121)  # até depois das 08:00
    (entered,) = _only(facts, "avatar.entered")
    assert entered == {"avatar_id": "bia", "position": {"x": 2, "y": 1}, "reason": "work_day"}
    assert core.world.avatars() == ["ana", "bia"]
    requested = [d for d in _only(facts, "avatar.decision_requested") if d["avatar_id"] == "bia"]
    assert [d["reason"] for d in requested] == ["woke_up"]
    assert core.world.need("bia", "fome") == 0.1  # chegou com 0, e um minuto a 6 por hora
    core.submit(_as_bia("work"))
    facts = _run(core, 3)
    (accepted,) = _only(facts, "action.accepted")
    assert accepted["duration_ticks"] == 8  # o tempo dobrado da ficha
    facts = _run(core, 600)  # até as 18:00, com a ação no meio do caminho
    (left,) = _only(facts, "avatar.left")
    assert left == {"avatar_id": "bia", "position": {"x": 2, "y": 1}, "reason": "end_of_day"}
    assert core.world.position_of("bia") is None
    assert not core.lockstep_blocked
    frozen = dict(core.world.needs["bia"])
    _run(core, 60)
    assert core.world.needs["bia"] == frozen  # em casa, as necessidades param


def test_a_ficha_muda_o_corpo() -> None:
    core = make_core()
    world = core.world
    attributes = world.entity("bia").attributes
    assert (attributes["capacity"], attributes["vision"], attributes["night_vision"]) == (
        14,
        2.0,
        True,
    )
    assert world.capacity("bia") == 14
    assert world.capacity("ana") == 7
    assert world.rate("bia", "fome") == 2 * world.rate("ana", "fome")
    _run(core, 121)
    before = world.need("bia", "energia")
    world.change_need("bia", "energia", -10)
    assert world.need("bia", "energia") == before - 15  # 50% a mais de gasto
    world.change_need("bia", "energia", 5)
    assert world.need("bia", "energia") == before - 10  # recuperar não muda
    core.submit(_as_bia("move", {"target": {"x": 1, "y": 2}}))
    (moved,) = _only(_run(core, 3), "world.entity.moved")
    assert moved["tiles_per_tick"] == 0.5 * core.tiles_per_tick()
    world.faint("bia", "exhausted", 60, {"energia": 50})
    assert not world.is_asleep("bia")  # a ficha diz que não desmaia


def test_o_snapshot_guarda_quem_esta_fora() -> None:
    core = make_core()
    state = core.export_state()
    (bia,) = [a for a in state["world"]["avatars"] if a["avatar_id"] == "bia"]
    assert bia["present"] is False
    (ana,) = [a for a in state["world"]["avatars"] if a["avatar_id"] == "ana"]
    assert "present" not in ana  # quem está no mundo não muda o snapshot de sempre
    other = make_core()
    other.restore_state(state)
    assert other.world.avatars() == ["ana"]
    assert other.world.position_of("bia") is None


def test_a_definicao_confere_o_avatar_de_fora_e_a_ficha() -> None:
    @dataclass(frozen=True)
    class Placed(Lab3):
        def contribute(self, world: WorldBuilder) -> None:
            super().contribute(world)
            world.spawn(SpawnDef("bia", "avatar", position=Position(2, 1)), override=True)

    with pytest.raises(Exception, match="fora do mundo não tem posição"):
        build_world("lab3", {"lab3": Placed()})
    odd = Lab3(bia=AvatarDef("bia", HELPER, AvatarTraits(need_rates={"fome": 1.3}), False))
    with pytest.raises(WorldRuleError, match="não dá unidades inteiras"):
        make_core(odd)


def test_a_acao_que_outro_avatar_desfez_no_meio_falha_na_conclusao() -> None:
    core = make_core()
    _run(core, 121)  # a Bia chegou
    core.world.create_item("pedra", 1, "box", "test")
    core.submit(command("take", {"ticks": 6}))  # a Ana leva 6 minutos
    core.submit(_as_bia("take", {"ticks": 1}))  # a Bia, 2 (a ficha dobra o tempo)
    facts = _run(core, 8)
    assert len(_only(facts, "action.accepted")) == 2  # as duas valiam na proposta
    (done,) = _only(facts, "action.completed")
    assert done["avatar_id"] == "bia"
    (failed,) = _only(facts, "action.failed")
    assert (failed["avatar_id"], failed["action"], failed["reason"]) == (
        "ana",
        "take",
        "precondition_lost",
    )
    assert core.world.items("bia") == {"pedra": 1}
    asked = [d for d in _only(facts, "avatar.decision_requested") if d["avatar_id"] == "ana"]
    assert asked[-1]["reason"] == "action_interrupted"


def test_o_gatilho_a_cada_n_minutos_roda_no_minuto_certo_e_o_salto_para_nele() -> None:
    """A parte 5 do M25: o prazo contado em minutos (a chegada do dev convocado). O horário fixo do
    mesmo sistema ganha do periódico quando os dois vencem."""
    seen: list[tuple[int, str]] = []

    def note(ctx: SystemContext, _ops: WorldOps) -> None:
        seen.append((ctx.view.minute_of_day, type(ctx.trigger).__name__))

    @dataclass(frozen=True)
    class Periodic(Lab3):
        def contribute(self, world: WorldBuilder) -> None:
            super().contribute(world)
            triggers = (EveryMinutes(15), DailyAt(("06:05", "06:30")))
            world.add_system(LabSystem("ronda", "scheduled", 20, triggers, note))

    core = make_core(Periodic())
    _run(core, 31)  # das 06:00 às 06:30
    assert seen == [
        (360, "EveryMinutes"),
        (365, "DailyAt"),
        (375, "EveryMinutes"),
        (390, "DailyAt"),
    ]
    core.advance(30, jump=True)  # o salto para em cada vencimento
    assert seen[-2:] == [(405, "EveryMinutes"), (420, "EveryMinutes")]


# ---------------------------------------------------------------- as permissões (o M34, ADR-0105)

KINDS = ("human", "llm", "script", "replay")


def _with_permissions(permissions: dict[str, frozenset[str]] | None) -> KernelCore:
    """A Ana com as permissões dadas, já no mundo (a Bia fica fora: ela só entra às 08:00)."""

    @dataclass(frozen=True)
    class Allowed(Lab3):
        def contribute(self, world: WorldBuilder) -> None:
            super().contribute(world)
            world.add_avatar(
                AvatarDef("ana", SCRIPT, AvatarTraits(permissions=permissions)), override=True
            )

    return make_core(Allowed())


def _as(core: KernelCore, kind: str, action: str, params: dict[str, Any] | None = None) -> str:
    """Propõe a ação pela Ana com um controlador do tipo dado e devolve o desfecho: `accepted` ou o
    motivo da recusa."""
    ref = ControllerRef(cast(ControllerType, kind), f"{kind}/teste")
    core.world.avatar_map["ana"].controller = ref
    core.submit(command(action, params, controller=ref.id))
    facts = _run(core)
    if _only(facts, "action.accepted"):
        core.world.interrupt_action("ana", "cancelled")
        _run(core)
        return "accepted"
    (rejected,) = _only(facts, "action.rejected")
    return str(rejected["reason"])


def test_a_ficha_diz_o_que_cada_controlador_pode_propor() -> None:
    core = _with_permissions({"human": frozenset({"work", "take"}), "llm": frozenset({"work"})})
    core.world.create_item("pedra", 3, "box", "test")
    assert _as(core, "human", "take", {"ticks": 1}) == "accepted"
    assert _as(core, "llm", "work") == "accepted"
    assert _as(core, "llm", "take", {"ticks": 1}) == "not_permitted"
    assert _as(core, "script", "work") == "not_permitted"  # o tipo fora do mapa: nenhuma ação
    assert _as(core, "script", "move", {"target": {"x": 1, "y": 2}}) == "accepted"  # o corpo
    assert _as(core, "script", "wait", {"ticks": 2}) == "accepted"
    assert _as(core, "replay", "take", {"ticks": 1}) == "accepted"  # a união
    assert _as(core, "llm", "dance") == "unknown_action"  # a ação que não existe, antes
    core.world.avatar_map["ana"].controller = ControllerRef("llm", "llm/teste")
    core.submit(command("take", {"ticks": 1}, controller="llm/teste"))
    (rejected,) = _only(_run(core), "action.rejected")
    assert rejected["detail"] == "a ficha de ana não dá take ao controlador llm"


def test_sem_o_mapa_tudo_como_antes() -> None:
    core = _with_permissions(None)
    for kind in KINDS:
        assert _as(core, kind, "work") == "accepted"


def test_o_estrela_da_todas_as_acoes() -> None:
    core = _with_permissions({"human": frozenset({"*"})})
    assert _as(core, "human", "work") == "accepted"
    assert _as(core, "replay", "work") == "accepted"
    assert _as(core, "llm", "work") == "not_permitted"


@settings(max_examples=40, deadline=None)
@given(
    permissions=st.dictionaries(
        st.sampled_from(("human", "llm", "script")),
        st.frozensets(st.sampled_from(("work", "take", "*")), max_size=3),
        max_size=3,
    ),
    proposals=st.lists(
        st.tuples(st.sampled_from(KINDS), st.sampled_from(("work", "take"))), max_size=6
    ),
)
def test_nenhuma_sequencia_passa_uma_acao_fora_da_ficha(
    permissions: dict[str, frozenset[str]], proposals: list[tuple[str, str]]
) -> None:
    """Para quaisquer permissões e quaisquer propostas de quaisquer controladores, o kernel só deixa
    passar a ação que a ficha dá ao tipo da hora; o `replay` pode a união."""
    core = _with_permissions(permissions)
    core.world.create_item("pedra", 10, "box", "test")
    traits = AvatarTraits(permissions=permissions)
    for kind, action in proposals:
        outcome = _as(core, kind, action, {"ticks": 1} if action == "take" else None)
        assert (outcome == "not_permitted") == (not traits.permits(kind, action)), (kind, action)


def test_a_definicao_confere_as_permissoes() -> None:
    @dataclass(frozen=True)
    class Odd(Lab3):
        given: Any = None

        def contribute(self, world: WorldBuilder) -> None:
            super().contribute(world)
            world.add_avatar(
                AvatarDef("ana", SCRIPT, AvatarTraits(permissions=self.given)), override=True
            )

    with pytest.raises(Exception, match="ação indefinida: dance"):
        build_world("lab3", {"lab3": Odd(given={"llm": frozenset({"dance"})})})
    with pytest.raises(Exception, match="permissões do tipo 'replay'"):
        build_world("lab3", {"lab3": Odd(given={"replay": frozenset({"work"})})})


def test_o_mundo_retomado_le_as_permissoes_da_definicao_de_agora() -> None:
    """Os traços vêm da definição do cartucho a cada subida, e não do snapshot: a ficha nova vale
    no mundo retomado."""
    before = _with_permissions(None)
    state = before.export_state()
    after = _with_permissions({"human": frozenset({"work"})})
    after.restore_state(state)
    assert _as(after, "llm", "work") == "not_permitted"
    assert _as(after, "human", "work") == "accepted"


@dataclass(frozen=True)
class Ring:
    """Uma ação à distância (o M35, ADR-0106): não pede presença."""

    name: str = "ring"
    remote: bool = True

    def validate(self, ctx: ActionContext) -> Validation:
        return Accepted(4, "cancel")

    def complete(self, ctx: ActionContext, ops: WorldOps) -> None:
        ops.create_item("moeda", 1, "box", "ring")

    def interrupted(self, ctx: ActionContext, ops: WorldOps, elapsed_ticks: int) -> None:
        pass


@dataclass(frozen=True)
class Lab4(Lab3):
    """A Bia tem uma porta, e às 07:00 alguém a chama de fora."""

    def contribute(self, world: WorldBuilder) -> None:
        super().contribute(world)
        world.add_action(Ring())

        def ask(ctx: SystemContext, ops: WorldOps) -> None:
            ops.call("bia")

        world.add_system(LabSystem("ask", "scheduled", 10, (DailyAt(("07:00",)),), ask))


def _lab4(*permissions: str) -> KernelCore:
    traits = AvatarTraits(permissions={"script": frozenset(permissions)}) if permissions else BIA
    bia = AvatarDef("bia", HELPER, traits, present=False, enters_at=Position(2, 1))
    return make_core(Lab4(bia=bia))


def test_chamado_de_fora_ele_decide_da_porta_e_so_a_acao_a_distancia_vale() -> None:
    core = _lab4()
    facts = _run(core, 61)  # até depois das 07:00
    asked = [d for d in _only(facts, "avatar.decision_requested") if d["avatar_id"] == "bia"]
    assert [(d["reason"], d["position"]) for d in asked] == [("woke_up", {"x": 2, "y": 1})]
    assert not core.world.present("bia")
    core.submit(_as_bia("work"))
    (rejected,) = _only(_run(core), "action.rejected")
    assert rejected["reason"] == "absent"
    core.submit(_as_bia("ring"))
    _run(core)
    action = core.world.avatar_map["bia"].action
    assert action is not None
    assert core.next_due_tick() <= action.end_tick  # o relógio que pula não passa do fim dela
    facts = _run(core, 8)  # 4 ticks, no ritmo da Bia (o dobro do tempo)
    done = [d for d in _only(facts, "action.completed") if d["avatar_id"] == "bia"]
    assert len(done) == 1
    assert core.world.items("box")["moeda"] == 1
    assert core.world.position_of("bia") is None  # a ação não a pôs no mundo


def test_a_acao_a_distancia_passa_pela_ficha() -> None:
    core = _lab4("work")
    core.submit(_as_bia("ring"))
    (rejected,) = _only(_run(core), "action.rejected")
    assert rejected["reason"] == "not_permitted"


def test_so_se_chama_de_fora_quem_tem_uma_porta() -> None:
    core = make_core()
    with pytest.raises(WorldRuleError, match="porta"):
        core.world.call("bia")
    core.world.call("ana")  # quem está no mundo já decide por conta própria
    assert core.world.called == set()
