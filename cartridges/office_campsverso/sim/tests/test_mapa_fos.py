"""O mapa com a sala do FOS 9000 (ADR-0107): uma variante (`map: fos`) com a porta em outro lugar, a
oficina com nove apoios, e cada coisa ao alcance de quem anda pela sala."""

from datetime import datetime, timedelta, timezone
from typing import Any

from campsverso_cartridge_api import Position
from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.loader import build_world

MONDAY = datetime(2026, 11, 16, tzinfo=timezone(timedelta(hours=-3)))
HUMAN = {"type": "human", "id": "human/camps-browser"}
TICKS_PER_HOUR = 3600 * 4


def _core(variant: str | None = "fos") -> KernelCore:
    core = KernelCore(
        build_world("office_campsverso", map_variant=variant),
        WorldConfig("office-fos", 1, MONDAY, variant),
        (),
        "test",
    )
    core.start()
    return core


def _until(core: KernelCore, hhmm: str) -> None:
    core.drain()
    core.advance(core.world.ticks_until(hhmm) + 1, jump=True)
    core.drain()


def _act(
    core: KernelCore, avatar: str, action: str, params: dict[str, Any], by: str = "script/dev"
) -> list[str]:
    core.drain()
    core.submit(
        {
            "id": f"cmd-{avatar}-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": by,
            "data": {"avatar_id": avatar, "action": action, "params": params},
        }
    )
    types: list[str] = []
    for _ in range(TICKS_PER_HOUR):
        core.step()
        types += [f.type.removeprefix("campsverso.").removesuffix(".v1") for f in core.drain()]
        if core.world.avatar_map[avatar].action is None:
            break
    return types


def _at(core: KernelCore, entity_id: str) -> tuple[int, int]:
    position = core.world.position_of(entity_id)
    assert position is not None
    return position.x, position.y


def _reach(core: KernelCore, start: tuple[int, int]) -> set[tuple[int, int]]:
    seen, queue = {start}, [start]
    while queue:
        x, y = queue.pop()
        for spot in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if spot not in seen and core.world.walkable(Position(*spot)):
                seen.add(spot)
                queue.append(spot)
    return seen


def test_a_variante_muda_a_porta_e_o_interruptor_e_as_outras_nao() -> None:
    for variant, door, switch in (
        (None, (9, 15), (10, 13)),
        ("reforma", (9, 15), (10, 13)),
        ("fos", (13, 15), (14, 13)),
    ):
        core = _core(variant)
        office = core.world.definition.data["office"]
        assert (office["door"]["x"], office["door"]["y"]) == door
        assert core.world.definition.avatars["gerente"].enters_at == Position(*door)
        assert _at(core, "interruptor") == switch
    assert _core().world.definition.avatars["tiago"].enters_at is None


def test_da_porta_se_chega_a_toda_a_sala_e_ninguem_fica_preso() -> None:
    core = _core()
    reach = _reach(core, (13, 15))
    free = {
        (x, y) for y in range(2, 12) for x in range(1, 31) if core.world.walkable(Position(x, y))
    }
    assert free <= reach
    assert {(x, y) for x in range(24, 31) for y in range(2, 6)} & free  # a sala do FOS 9000


def test_a_oficina_tem_um_robo_por_apoio_na_ordem_do_registro() -> None:
    core = _core()
    robots = [r["id"] for r in core.world.definition.data["office"]["bench_robots"]]
    slots = [(x, y) for left, y in ((17, 9), (20, 9), (20, 11)) for x in range(left, left + 3)]
    assert len(robots) == 6
    assert core.world.entity_map["robo-dependencias"].display_name == "Dependências"
    assert [_at(core, r) for r in robots] == slots[:6]
    for old in (None, "reforma"):  # nos mapas de antes, só cabem os três primeiros
        core = _core(old)
        _until(core, "09:30")
        assert {e for e in core.world.entity_map if e.startswith("robo-")} == set(robots[:3])


def test_o_dev_alcanca_cada_coisa_da_planta() -> None:
    core = _core()
    _until(core, "09:00")
    assert "action.completed" in _act(core, "livia", "move", {"target": {"x": 10, "y": 9}})
    for thing, action in (
        ("bebedouro", "drink"),
        ("maquina-cafe", "coffee"),
        ("geladeira", "fridge"),
        ("micro-ondas", "microwave"),
        ("lixeira", "trash"),
        ("porta-banheiro", "restroom"),
    ):
        _act(core, "livia", "move", {"near": thing})
        assert "action.completed" in _act(core, "livia", action, {}), thing
    for thing in ("bancada-3", "quadro", "bancada-2", "fos", "bancada", "mesa-5", "mesa-reuniao"):
        assert "action.rejected" not in _act(core, "livia", "move", {"near": thing}), thing


def test_a_ronda_do_vigia_passa_por_lugares_deste_mapa() -> None:
    """Os pontos e o posto vão na porta da rua, que o script lê (`GuardScript`)."""
    core = _core()
    door = core.world.entity_map["porta"].attributes
    spots = [
        tuple(int(n) for n in p.split(",")) for p in f"{door['ronda']} {door['posto']}".split()
    ]
    assert len(spots) == 6
    assert set(spots) <= _reach(core, (13, 15))
