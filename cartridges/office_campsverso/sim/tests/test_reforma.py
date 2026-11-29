"""A reforma do escritório (ADR-0097): a planta nova é uma variante do mapa (`map: reforma`), e o
mundo que nasce com ela tem cada coisa ao alcance de quem anda pela sala."""

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from campsverso_cartridge_api import Position
from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world

SAO_PAULO = timezone(timedelta(hours=-3))
MONDAY = datetime(2026, 11, 16, tzinfo=SAO_PAULO)
DEV = "script/dev"
HUMAN = {"type": "human", "id": "human/camps-browser"}
TICKS_PER_HOUR = 3600 * 4


def _core(variant: str | None = "reforma") -> KernelCore:
    core = KernelCore(
        build_world("office_campsverso", map_variant=variant),
        WorldConfig("office-reforma", 1, MONDAY, variant),
        (),
        "test",
    )
    core.start()
    return core


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    return [dict(f.data) for f in facts if f.type == f"campsverso.{event}.v1"]


def _until(core: KernelCore, hhmm: str) -> None:
    core.drain()
    core.advance(core.world.ticks_until(hhmm) + 1, jump=True)
    core.drain()


def _act(
    core: KernelCore, avatar: str, action: str, params: dict[str, Any], controller: str = DEV
) -> list[Fact]:
    facts = core.drain()
    core.submit(
        {
            "id": f"cmd-{avatar}-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": controller,
            "data": {"avatar_id": avatar, "action": action, "params": params},
        }
    )
    for _ in range(TICKS_PER_HOUR):
        core.step()
        facts += core.drain()
        if core.world.avatar_map[avatar].action is None:
            break
    return facts


def _kind(core: KernelCore, x: int, y: int) -> str:
    return core.world.definition.grid.tile_kinds[y][x]


def _at(core: KernelCore, entity_id: str) -> tuple[int, int]:
    position = core.world.position_of(entity_id)
    assert position is not None
    return position.x, position.y


def test_o_mapa_da_reforma_tem_o_proprio_id_e_a_divisoria_alta() -> None:
    core = _core()
    assert core.world.definition.grid.map_id == "office_campsverso-reforma"
    assert _kind(core, 14, 2) == "partition_high"  # a sala de reuniões
    assert _kind(core, 9, 12) == "floor"  # o vão da porta na parede alta
    assert _kind(core, 8, 12) == "wall"
    assert _at(core, "mesa") == (2, 4)  # os cubículos encostados na parede da esquerda
    assert "pufe-azul" not in core.world.entity_map  # a sala de descompressão saiu


def test_os_robos_ficam_na_bancada_de_cada_mapa() -> None:
    """A bancada anda de (8, 4) para (6, 4) na reforma, e os robôs vão com ela."""
    for variant, bench in ((None, (8, 4)), ("reforma", (6, 4))):
        core = _core(variant)
        assert _at(core, "bancada") == bench
        robots = sorted(e for e in core.world.entity_map if e.startswith("robo-"))
        assert robots  # o registro do cenário tem robôs
        spots = sorted(_at(core, r) for r in robots)
        assert spots == [(bench[0] - 1 + k, bench[1]) for k in range(len(robots))]


def test_o_dev_alcanca_cada_coisa_da_planta_nova() -> None:
    """A mesa, o quadro, a bancada, as pausas da copa e o banheiro, todos pelo corredor central."""
    core = _core()
    _until(core, "09:00")
    _act(core, "tiago", "move", {"target": {"x": 2, "y": 5}})  # a cadeira do Tiago
    assert _at(core, "tiago") == (2, 5)
    for thing, action in (
        ("bebedouro", "drink"),
        ("maquina-cafe", "coffee"),
        ("geladeira", "fridge"),
        ("micro-ondas", "microwave"),
        ("lixeira", "trash"),
        ("porta-banheiro", "restroom"),
    ):
        _act(core, "tiago", "move", {"near": thing})
        assert _only(_act(core, "tiago", action, {}), "action.completed"), thing
    for thing in ("quadro", "bancada", "arquivo-1", "arquivo-2", "mesa-reuniao", "flipchart"):
        facts = _act(core, "tiago", "move", {"near": thing})
        assert not _only(facts, "action.rejected"), thing


def test_o_sofa_fica_de_frente_para_a_tv_com_o_tapete_atras() -> None:
    """Quem joga senta no sofá de dois lugares vindo do tapete, logo abaixo dele (a rotina)."""
    core = _core()
    _until(core, "09:00")
    sofa = _at(core, "sofa")
    below = {"x": sofa[0], "y": sofa[1] + 1}
    _act(core, "tiago", "move", {"target": below})
    assert _at(core, "tiago") == (below["x"], below["y"])
    assert _only(_act(core, "tiago", "videogame", {}), "action.accepted")


def _closed(core: KernelCore, room: set[tuple[int, int]]) -> set[tuple[int, int]]:
    """As saídas de um conjunto de tiles: os vizinhos de fora por onde se anda."""
    exits: set[tuple[int, int]] = set()
    for x, y in room:
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if (nx, ny) not in room and core.world.walkable(Position(nx, ny)):
                exits.add((nx, ny))
    return exits


def test_a_reuniao_e_a_copa_so_tem_a_porta() -> None:
    """Na sala de reuniões se entra pela porta (16, 6); na copa, pela meia porta (12, 8)."""
    core = _core()
    meeting = {(x, y) for x in range(15, 19) for y in range(2, 6)}
    assert _closed(core, meeting) == {(16, 6)}
    copa = {(x, y) for x in range(12, 19) for y in range(9, 12)}
    assert _closed(core, copa) == {(12, 8)}


@pytest.mark.parametrize("spot", [(15, 2), (16, 4), (17, 4), (12, 10), (18, 10)])
def test_dentro_da_reuniao_e_da_copa_se_chega(spot: tuple[int, int]) -> None:
    core = _core()
    _until(core, "09:00")
    _act(core, "tiago", "move", {"target": {"x": spot[0], "y": spot[1]}})
    assert _at(core, "tiago") == spot


def test_o_gerente_entra_pela_porta_da_parede_alta() -> None:
    core = _core()
    _until(core, "09:00")
    core.submit(
        {
            "id": "cmd-assumir",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": HUMAN},
        }
    )
    core.drain()
    facts = _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    assert not _only(facts, "action.rejected")
    assert _at(core, "gerente")[1] == 2  # a frente do quadro é a linha 2
