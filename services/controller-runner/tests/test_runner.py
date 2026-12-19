"""Controller-runner: gravação do replay, a trava contra repetir uma proposta recusada e os
controladores carregados como instância ou fábrica."""

from collections.abc import Mapping
from typing import Any, cast

import pytest

from campsverso_adapters import FakeWallClock, InMemoryBus, MemoryTelemetry, SequentialUuid7Ids
from campsverso_controller_runner.replay import recorded_proposals
from campsverso_controller_runner.runner import ControllerRunner, load_controller

PROPOSE = "campsverso.cmd.action.propose.v1"


def test_replay_usa_o_tick_em_que_cada_proposta_valeu() -> None:
    envelopes: list[dict[str, Any]] = [
        {
            "type": PROPOSE,
            "id": "c1",
            "data": {"avatar_id": "camps", "action": "wait", "params": {}},
        },
        {
            "type": PROPOSE,
            "id": "c2",
            "data": {"avatar_id": "camps", "action": "move", "params": {}},
        },
        {
            "type": PROPOSE,
            "id": "c3",
            "data": {"avatar_id": "outro", "action": "wait", "params": {}},
        },
        {
            "type": PROPOSE,
            "id": "c4",
            "data": {"avatar_id": "camps", "action": "eat", "params": {}},
        },
        {
            "type": "campsverso.action.rejected.v1",
            "causationid": "c2",
            "seq": 9,
            "tick": 7,
            "data": {},
        },
        {
            "type": "campsverso.action.accepted.v1",
            "causationid": "c1",
            "seq": 5,
            "tick": 3,
            "data": {"applied_tick": 3},
        },
    ]
    recorded = recorded_proposals(envelopes, "camps")
    assert [(r.tick, r.data["action"]) for r in recorded] == [
        (3, "wait"),
        (7, "move"),
    ]  # c4: sem fato


class Stubborn:
    controller_type = "script"
    controller_id = "script/teimoso"

    def decide(self, view: Mapping[str, Any]) -> Mapping[str, Any]:
        return {"action": "sleep", "params": {}}


async def test_proposta_recusada_nao_se_repete() -> None:
    bus, ids = InMemoryBus(), SequentialUuid7Ids()
    runner = ControllerRunner(
        "w", "camps", Stubborn(), bus, ids, FakeWallClock(), MemoryTelemetry()
    )
    await runner.start()
    for n, reason in enumerate(("woke_up", "action_rejected")):
        await bus.publish(
            "campsverso.w.agent.camps.perception.delivered.v1",
            {
                "id": ids.new_id(),
                "type": "campsverso.perception.delivered.v1",
                "cartridge": "farm_camps",
                "seq": n,
                "data": {
                    "view": {},
                    "decision": {
                        "reason": reason,
                        "controller": {"type": "script", "id": "script/teimoso"},
                    },
                },
            },
        )
    await bus.publish(
        "campsverso.w.agent.camps.perception.delivered.v1",
        {
            "id": ids.new_id(),
            "type": "campsverso.perception.delivered.v1",
            "cartridge": "farm_camps",
            "seq": 2,
            "data": {
                "view": {},
                "decision": {
                    "reason": "possessed",
                    "controller": {"type": "human", "id": "human/outro"},
                },
            },
        },
    )  # a vez é do humano: o script fica quieto
    actions = [e["data"]["action"] for s, e in bus.published if s.endswith("propose.v1")]
    assert actions == ["sleep", "wait"]


class Notetaker:
    """Um script que guarda a foto que recebe."""

    controller_type = "script"
    controller_id = "script/anotador"

    def __init__(self) -> None:
        self.views: list[Mapping[str, Any]] = []

    def decide(self, view: Mapping[str, Any]) -> Mapping[str, Any]:
        self.views.append(view)
        return {"action": "wait", "params": {"ticks": 1}}


async def test_o_script_recebe_a_foto_com_o_motivo_do_pedido() -> None:
    # O script 3 anota o que a última ação fez pelo motivo do pedido (ADR-0070).
    bus, ids, script = InMemoryBus(), SequentialUuid7Ids(), Notetaker()
    runner = ControllerRunner("w", "camps", script, bus, ids, FakeWallClock(), MemoryTelemetry())
    await runner.start()
    decision = {
        "reason": "action_completed",
        "controller": {"type": "script", "id": "script/anotador"},
    }
    await bus.publish(
        "campsverso.w.agent.camps.perception.delivered.v1",
        {
            "id": ids.new_id(),
            "type": "campsverso.perception.delivered.v1",
            "cartridge": "farm_camps",
            "seq": 0,
            "data": {"view": {"clock": {"tick": 5}}, "decision": decision},
        },
    )
    assert script.views == [{"clock": {"tick": 5}, "decision": decision}]


def test_o_controlador_vem_pronto_ou_de_uma_fabrica_por_avatar() -> None:
    farmer = load_controller("farmer2", "camps")  # instância pronta: o avatar não muda nada
    assert farmer.controller_id == "script/farmer2-v1"
    dita, nina = load_controller("ajudante", "dita"), load_controller("ajudante", "nina")
    assert (dita.controller_id, nina.controller_id) == (
        "script/ajudante-dita",
        "script/ajudante-nina",
    )  # uma instância por ajudante (ADR-0072)
    with pytest.raises(LookupError, match="fábrica"):
        load_controller("ajudante")


def test_cada_mundo_recebe_o_seu_script_sem_a_lembranca_do_anterior() -> None:
    """Dois mundos no mesmo processo (19/nov): o bom-dia dado no primeiro não vale no segundo."""
    first, second = load_controller("dev"), load_controller("dev")
    assert first is not second
    cast(Any, first).greeted = 1
    assert cast(Any, second).greeted == 0
    assert cast(Any, load_controller("dev")).greeted == 0


async def test_o_dev_que_vai_embora_desliga_o_computador(tmp_path: Any) -> None:
    """ADR-0096, decisão 10: o `avatar.left.v1` do próprio dev, na percepção, desliga o computador
    dele; o de outro avatar, não."""
    import subprocess
    import sys
    from pathlib import PurePosixPath

    from campsverso_adapters import MemoryBlobStore
    from campsverso_adapters.computer_fake import FakeComputer
    from campsverso_adapters.workshop_machine import MachineWorkshop
    from campsverso_controller_runner.workshop import WorkshopSession

    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "README.md").write_text("oi\n")
    git = ["git", "-c", "user.name=T", "-c", "user.email=t@e", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run([*git, "-C", str(repo), "add", "-A"], check=True)
    subprocess.run([*git, "-C", str(repo), "commit", "-q", "-m", "base"], check=True)
    computer = FakeComputer(tmp_path / "computador")
    shop = MachineWorkshop(
        computer, repo, tmp_path / "mac", python_env=False, python=PurePosixPath(sys.executable)
    )
    session = WorkshopSession("w", "tiago", shop, MemoryBlobStore(), lambda diff, clearance: [])
    bus, ids, script = InMemoryBus(), SequentialUuid7Ids(), Notetaker()
    runner = ControllerRunner(
        "w", "tiago", script, bus, ids, FakeWallClock(), MemoryTelemetry(), workshop=session
    )
    await runner.start()
    await session.begin("pedido-001")
    assert await computer.state() == "ligado"

    def delta(who: str, seq: int) -> dict[str, Any]:
        seen = {"tick": 9, "type": "campsverso.avatar.left.v1", "data": {"avatar_id": who}}
        return {
            "id": ids.new_id(),
            "type": "campsverso.perception.delivered.v1",
            "cartridge": "office_campsverso",
            "seq": seq,
            "data": {"avatar_id": "tiago", "events": [seen]},
        }

    # O script recebe só a foto, que também traz o que aconteceu desde a anterior.
    await bus.publish("campsverso.w.agent.tiago.perception.delivered.v1", delta("kenji", 1))
    assert await computer.state() == "ligado"
    await bus.publish("campsverso.w.agent.tiago.perception.delivered.v1", delta("tiago", 2))
    assert await computer.state() == "desligado"
