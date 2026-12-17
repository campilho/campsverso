"""Cartucho office_campsverso, o escritório do Campsverso: estende o gênero office (ADR-0078)."""

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import yaml

from campsverso_cartridge_api import (
    AvatarDef,
    AvatarTraits,
    CartridgeManifest,
    ControllerRef,
    ControllerType,
    Position,
    SpawnDef,
    WorldBuilder,
)
from campsverso_contracts.models import DataFichaV1
from campsverso_office_sim.roles import permissions

DATA = Path(__file__).parent / "data"
# As fichas das pessoas (o M34, ADR-0105): o nome, o artigo, o papel e o acordo de convocação. Os
# adaptadores as conferem pelo schema ao ler o mundo; aqui, o modelo gerado as lê.
FICHAS = Path(__file__).resolve().parents[3] / "fichas"
ROBOT_NAME = re.compile(r"[a-z][a-z0-9_]{0,23}")
ROBOT_MODULE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")
BENCH_SLOTS = 3  # os apoios da bancada: um por tile da pegada dela
RESERVE_ARGS = 8  # os argumentos do script de reserva (`reserva`), no máximo
RESERVE_ARG = re.compile(r"[^\s]{1,200}")  # um caminho, sem espaço: a lista vai num atributo só


def ficha_of(avatar_id: str, folder: Path = FICHAS) -> DataFichaV1:
    """A ficha de uma pessoa do elenco."""
    path = folder / f"{avatar_id}.yaml"
    if not path.is_file():
        raise ValueError(f"o elenco tem {avatar_id!r}, e não há a ficha {path.name}")
    return DataFichaV1.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")))


def limits_of(ficha: DataFichaV1) -> dict[str, dict[str, int]]:
    """Os limites da ficha que o simulador lê, nos nomes do `office.yaml` (o M34, ADR-0105): as
    cotas da mão (`hands`) e os freios do pedido (`sessions`). Os tetos da sessão das mãos são do
    controlador, que os lê da ficha pelas configurações."""
    found: dict[str, dict[str, int]] = {}
    limits = ficha.limits
    if limits is not None and limits.hands is not None:
        found["hands"] = limits.hands.model_dump(exclude_none=True)
    if limits is not None and limits.tickets is not None:
        tickets = limits.tickets
        named = {"per_ticket": tickets.sessions, "reflections_per_ticket": tickets.reflections}
        found["sessions"] = {k: v for k, v in named.items() if v is not None}
    return {k: v for k, v in found.items() if v}


def permissions_of(ficha: DataFichaV1) -> dict[str, frozenset[str]]:
    """As permissões do avatar, da ficha e da tabela dos papéis do gênero (o M34, ADR-0105)."""
    given = None if ficha.permissions is None else ficha.permissions.model_dump(exclude_none=True)
    return permissions(ficha.role, given)


def bench_of(tmj: Mapping[str, Any]) -> Position:
    """O tile da bancada no mapa: o meio dela, que bloqueia."""
    tile = int(tmj["tilewidth"])
    for layer in cast(list[Mapping[str, Any]], tmj["layers"]):
        for item in cast(list[Mapping[str, Any]], layer.get("objects") or ()):
            if item.get("type") == "bench":
                return Position(int(item["x"]) // tile, int(item["y"]) // tile)
    raise ValueError("o mapa do escritório não tem bancada")


def reserve_args(name: str, raw: object) -> list[str]:
    """Os argumentos com que o dev-script, o script de reserva, chama o robô antes de entregar
    (`reserva`): uma lista de caminhos sem espaço. Os atributos de uma entidade são escalares, então
    eles viajam juntos, separados por espaço."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError(f"robos: {name}: a reserva é uma lista de argumentos")
    given = [str(a) for a in cast(list[object], raw)]
    if len(given) > RESERVE_ARGS or not all(RESERVE_ARG.fullmatch(a) for a in given):
        raise ValueError(
            f"robos: {name}: a reserva tem até {RESERVE_ARGS} argumentos, sem espaço, de até 200"
        )
    return given


def robots(raw: object, bench: Position) -> list[SpawnDef]:
    """Os robôs do registro, sobre a bancada: um por apoio, na ordem (o plano do M24, §4)."""
    entries = cast(list[Mapping[str, Any]], raw or [])
    if len(entries) > BENCH_SLOTS:
        raise ValueError(
            f"robos: a bancada tem {BENCH_SLOTS} apoios, e o registro tem {len(entries)}"
        )
    found: list[SpawnDef] = []
    names: set[str] = set()
    for slot, entry in enumerate(entries):
        name, module = str(entry.get("nome", "")), str(entry.get("modulo", ""))
        if not ROBOT_NAME.fullmatch(name) or name in names:
            raise ValueError(f"robos: nome inválido ou repetido: {name!r}")
        if not ROBOT_MODULE.fullmatch(module):
            raise ValueError(f"robos: {name}: o módulo {module!r} não é um módulo Python")
        names.add(name)
        attributes: dict[str, Any] = {
            "nome": name,
            "modulo": module,
            "descricao": " ".join(str(entry.get("descricao", "")).split())[:300],
        }
        reserve = reserve_args(name, entry.get("reserva"))
        if reserve:
            attributes["reserva"] = " ".join(reserve)
        found.append(
            SpawnDef(
                f"robo-{name}",
                "robot",
                position=Position(bench.x - 1 + slot, bench.y),
                display_name=name.capitalize(),
                attributes=attributes,
            )
        )
    return found


def with_robots(tmj: Mapping[str, Any], bench: list[SpawnDef]) -> dict[str, Any]:
    """O mapa com os robôs da bancada como objetos: o kernel os põe no mundo como as outras coisas
    do mapa, com o nome e os atributos de texto."""
    tile = int(tmj["tilewidth"])
    layers: list[dict[str, Any]] = []
    for layer in cast(list[Mapping[str, Any]], tmj["layers"]):
        if layer.get("type") != "objectgroup":
            layers.append(dict(layer))
            continue
        objects = list(cast(list[Mapping[str, Any]], layer.get("objects") or ()))
        first = max((int(o.get("id", 0)) for o in objects), default=0) + 1
        for k, robot in enumerate(bench):
            spot = robot.position or Position(0, 0)
            properties: list[dict[str, Any]] = [
                {"name": "display_name", "type": "string", "value": robot.display_name or ""}
            ]
            properties += [
                {"name": key, "type": "string", "value": str(value)}
                for key, value in robot.attributes.items()
            ]
            objects.append(
                {
                    "id": first + k,
                    "name": robot.entity_id,
                    "type": robot.kind,
                    "x": spot.x * tile,
                    "y": spot.y * tile,
                    "width": tile,
                    "height": tile,
                    "rotation": 0,
                    "visible": True,
                    "properties": properties,
                }
            )
        layers.append({**layer, "objects": objects})
    return {**tmj, "layers": layers}


@dataclass(frozen=True)
class OfficeCampsversoCartridge:
    manifest: CartridgeManifest = field(
        default_factory=lambda: CartridgeManifest("office_campsverso", "0.1.0", extends=("office",))
    )

    def contribute(self, world: WorldBuilder) -> None:
        state = cast(
            dict[str, Any], yaml.safe_load((DATA / "escritorio.yaml").read_text(encoding="utf-8"))
        )
        # Os robôs vão em cada mapa como objetos, sobre a bancada daquele mapa: a variante da
        # reforma (ADR-0097) tem a bancada em outro lugar, e o mundo escolhe o mapa depois daqui.
        # Os spawns saem ordenados por id, então o mundo do mapa de sempre nasce igual.
        tmj = cast(dict[str, Any], json.loads((DATA / "map.tmj").read_text(encoding="utf-8")))
        bench = robots(state.get("robos"), bench_of(tmj))
        world.set_map(with_robots(tmj, bench))
        for variant in sorted((DATA / "maps").glob("*.tmj")):
            other = cast(dict[str, Any], json.loads(variant.read_text(encoding="utf-8")))
            world.add_map_variant(
                variant.stem, with_robots(other, robots(state.get("robos"), bench_of(other)))
            )
        # O registro também vai aos dados: o sistema da bancada põe no mundo retomado o robô que o
        # registro ganhou numa versão nova, e tira o que saiu (o briefing do PR #2, 21/nov). O apoio
        # (`slot`) conta da ponta esquerda da bancada do mundo, em qualquer mapa.
        world.merge_data(
            "office",
            {
                "bench_robots": [
                    {
                        "id": r.entity_id,
                        "x": r.position.x if r.position else 0,
                        "y": r.position.y if r.position else 0,
                        "slot": slot,
                        "name": r.display_name or r.entity_id,
                        "attributes": dict(r.attributes),
                    }
                    for slot, r in enumerate(bench)
                ]
            },
        )
        office = cast(Mapping[str, Any], state["office"])
        world.merge_data("office", office)
        door = Position(int(office["door"]["x"]), int(office["door"]["y"]))
        tellers: list[str] = []
        for member in cast(list[Mapping[str, Any]], state["cast"]):
            controller = cast(Mapping[str, str], member["controller"])
            avatar_id = str(member["id"])
            ficha = ficha_of(avatar_id)
            if ficha.on_call is not None:  # o acordo de convocação próprio (a parte 5 do M25)
                agreement = ficha.on_call.model_dump(mode="json", exclude_none=True)
                world.merge_data("office", {"agreements": {avatar_id: agreement}})
            functions = [f.root for f in ficha.functions or ()]
            if functions:  # as funções na equipe (o M35): a fila do pedido de projeto
                world.merge_data("office", {"functions": {avatar_id: functions}})
            limits = limits_of(ficha)
            if limits:  # as cotas e os freios próprios (o M34): o resto é o padrão do gênero
                world.merge_data("office", {"limits": {avatar_id: limits}})
            # O telefonista (o M29): sem ninguém nele, o gerente fica na sala com os devs e leva as
            # mãos ao telefone; ao ser devolvido, não sai pela porta, e o expediente decide.
            telephonist = bool(member.get("telephonist"))
            if telephonist:
                tellers.append(avatar_id)
            # O artigo do nome, só quando não é "o" (ADR-0096): as falas do kernel dizem "da Lívia".
            article = {"artigo": ficha.article} if ficha.article not in (None, "o") else {}
            # Todos começam fora: o expediente põe o dev, o vigia e o telefonista; o gerente também
            # entra ao ser assumido.
            world.spawn(
                SpawnDef(
                    avatar_id,
                    "avatar",
                    display_name=ficha.name,
                    attributes={
                        "papel": ficha.role,
                        **article,
                        **({"funcoes": " ".join(functions)} if functions else {}),
                    },
                )
            )
            world.add_avatar(
                AvatarDef(
                    avatar_id,
                    ControllerRef(cast(ControllerType, controller["type"]), controller["id"]),
                    present=False,
                    # O que cada tipo de controlador pode propor (o M34): o papel da ficha, na
                    # tabela dos papéis do gênero, e as permissões dela.
                    traits=AvatarTraits(permissions=permissions_of(ficha)),
                    controllers=frozenset(str(kind) for kind in member["accepts"]),
                    enters_at=door if member.get("enters_at_door") else None,
                    leaves_on_release=not telephonist,
                )
            )
        if tellers:
            world.merge_data("office", {"telephonists": tellers})

    def rules_file(self) -> Path | None:
        return None
