"""Cartucho office, o gênero: o escritório em tempo real, com o pedido no quadro (ADR-0078)."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from campsverso_cartridge_api import (
    AffordanceDef,
    CartridgeManifest,
    ClockDef,
    EventLabelDef,
    KindDef,
    MetricDef,
    Requirement,
    Scalar,
    WorldBuilder,
)
from campsverso_office_sim import config
from campsverso_office_sim.actions import ALL_ACTIONS
from campsverso_office_sim.calls import CALL_ACTIONS, CALL_SYSTEM
from campsverso_office_sim.commands import COMMANDS
from campsverso_office_sim.designs import DESIGN_COMMANDS, DESIGN_SYSTEM
from campsverso_office_sim.hands import HAND_ACTIONS, HAND_SYSTEM
from campsverso_office_sim.meetings import MEETING_ACTIONS, MEETING_SYSTEM
from campsverso_office_sim.openings import OPENING_ACTIONS, OPENING_COMMANDS, OPENING_SYSTEM
from campsverso_office_sim.owner import OWNER_ACTIONS, OWNER_COMMANDS, OWNER_SYSTEM
from campsverso_office_sim.projects import PROJECT_ACTIONS, PROJECT_COMMANDS
from campsverso_office_sim.sessions import SESSION_ACTIONS
from campsverso_office_sim.stuck import STUCK_ACTIONS, STUCK_COMMANDS
from campsverso_office_sim.systems import build_systems

INTERRUPTS = ("never", "cancel", "partial")


def _kinds() -> tuple[KindDef, ...]:
    return (
        KindDef(config.AVATAR),
        KindDef(config.DESK, blocking=True, attributes={"dono": None}),
        KindDef(config.CHAIR),
        KindDef(config.BOARD, blocking=True),
        KindDef(config.BENCH, blocking=True),
        KindDef(config.DOOR),
        KindDef(config.TICKET),
        KindDef(config.WATER_COOLER, blocking=True),
        KindDef(config.COPA_COUNTER, blocking=True),
        KindDef(config.COPA_TABLE, blocking=True),
        KindDef(config.COPA_CHAIR, attributes={"virada": None}),  # um assento, de lado
        KindDef(config.COFFEE_MACHINE, blocking=True),
        KindDef(config.FRIDGE, blocking=True),
        KindDef(config.MICROWAVE, blocking=True),
        KindDef(config.TRASH, blocking=True),
        KindDef(config.RESTROOM_DOOR, attributes={"lado": None}),
        KindDef(config.RESTROOM),
        KindDef(config.FILE_CABINET, blocking=True),
        KindDef(config.PLANT, blocking=True),
        KindDef(config.TV, blocking=True),
        KindDef(config.SOFA, blocking=True),
        KindDef(config.PUFF, blocking=True, attributes={"cor": None}),
        KindDef(config.ROBOT, attributes={"nome": None, "modulo": None, "descricao": None}),
        KindDef(config.LIGHT_SWITCH, attributes={"acesa": None}),  # na parede (ADR-0088)
        # A reforma (ADR-0097): a porta de dentro tem o `modelo` (a da divisória ou a vaivém); a
        # cadeira da reunião, a `virada` (de lado, ou de costas, um assento).
        KindDef(config.INNER_DOOR, attributes={"modelo": None}),
        KindDef(config.MEETING_TABLE, blocking=True),
        KindDef(config.MEETING_CHAIR, attributes={"virada": None}),
        KindDef(config.PROJECTION_SCREEN),  # na parede do fundo, como o quadro
        KindDef(config.FLIPCHART, blocking=True),
        KindDef(config.LAMP_TABLE, blocking=True),
        # A sala do FOS 9000 (ADR-0107): a máquina e o que fica em volta, só mobília para o mundo.
        KindDef(config.FOS_MACHINE, blocking=True),
        KindDef(config.FOS_TAPES, blocking=True),
        KindDef(config.FOS_PRINTER, blocking=True),
        KindDef(config.CARD_CATALOG, blocking=True),
        KindDef(config.BOOKCASE, blocking=True),
        KindDef(config.HAND),  # a mão levantada (o M29): sem lugar no mapa, como uma ficha solta
        KindDef(config.PROJECT),  # o projeto (o M35): no quadro, como o pedido
        KindDef(config.PLAN_ITEM),  # um item do plano à espera da aprovação (o M35)
        # A reunião, as falas dela e as perguntas ao proprietário (o M37): sem lugar no mapa.
        KindDef(config.MEETING),
        KindDef(config.SPEECH),
        KindDef(config.QUESTION),
    )


def labels(data: Mapping[str, Any]) -> tuple[EventLabelDef, ...]:
    """Os rótulos da linha do tempo, dos dados (ADR-0068)."""
    return tuple(
        EventLabelDef(
            event=str(entry["event"]), text=str(entry["text"]), where=dict(entry.get("where", {}))
        )
        for entry in data.get("labels", [])
    )


def affordances(data: Mapping[str, Any]) -> tuple[AffordanceDef, ...]:
    """O menu de quem está no escritório (ADR-0051, ADR-0082): as pausas, pelo `office.yaml`."""
    return tuple(
        AffordanceDef(
            action=str(entry["action"]),
            label=str(entry["label"]),
            on=tuple(str(k) for k in entry["kinds"]),  # `on` no contrato; `kinds` no YAML
            target=bool(entry.get("target", True)),
            note=None if entry.get("note") is None else str(entry["note"]),
            requires=tuple(
                Requirement(
                    hint=str(need["hint"]),
                    attribute=None if need.get("attribute") is None else str(need["attribute"]),
                    values=tuple(cast(list[Scalar | None], need.get("values") or [])),
                )
                for need in cast(list[Mapping[str, Any]], entry.get("requires") or [])
            ),
        )
        for entry in cast(list[Mapping[str, Any]], data.get("affordances", []))
    )


def metrics(data: Mapping[str, Any]) -> tuple[MetricDef, ...]:
    """As métricas do dia, dos dados (ADR-0054)."""
    return tuple(
        MetricDef(
            id=str(entry["id"]),
            label=str(entry["label"]),
            kind=entry["kind"],
            event=entry.get("event"),
            where=dict(entry.get("where", {})),
            field=entry.get("field"),
        )
        for entry in data.get("metrics", [])
    )


@dataclass(frozen=True)
class OfficeCartridge:
    manifest: CartridgeManifest = field(
        default_factory=lambda: CartridgeManifest(config.NAMESPACE, "0.1.0")
    )

    def contribute(self, world: WorldBuilder) -> None:
        data = config.load()
        clock = data["clock"]
        world.configure_clock(
            ClockDef(
                tick_seconds=float(clock["tick_seconds"]),  # 0,25 s (ADR-0081)
                day_starts_at=str(clock["day_starts_at"]),
                phases=tuple((name, str(hhmm)) for name, hhmm in clock["phases"].items()),
                default_scale=float(clock["default_scale"]),
            )
        )
        movement = data["movement"]
        cap = movement.get("screen_max_scale")
        world.set_screen_tiles_per_second(
            float(movement["screen_tiles_per_second"]),
            max_scale=None if cap is None else float(cap),
        )
        radius = data["perception"]["radius"]
        world.set_perception_radius(None if radius is None else int(radius))
        world.set_interrupt_on_speech(bool(data["speech"]["interrupts"]))
        world.merge_data(config.NAMESPACE, data)
        for kind in _kinds():
            world.define_kind(kind)
        for action in (
            *ALL_ACTIONS,
            *CALL_ACTIONS,
            *HAND_ACTIONS,
            *SESSION_ACTIONS,
            *STUCK_ACTIONS,
            *PROJECT_ACTIONS,
            *OWNER_ACTIONS,  # a alçada do gerente (o M35)
            *MEETING_ACTIONS,  # a reunião e a abertura do projeto (o M37)
            *OPENING_ACTIONS,
        ):
            if data["actions"][action.name].get("interrupt") not in INTERRUPTS:  # ADR-0052
                raise ValueError(f"office.yaml: {action.name} precisa de interrupt em {INTERRUPTS}")
            world.add_action(action)
        for system in (
            *build_systems(data),
            HAND_SYSTEM,
            CALL_SYSTEM,
            OWNER_SYSTEM,
            MEETING_SYSTEM,
            OPENING_SYSTEM,
            DESIGN_SYSTEM,  # o desenho antes do plano (o M38)
        ):
            world.add_system(system)
        for command in (
            *COMMANDS,
            *STUCK_COMMANDS,
            *PROJECT_COMMANDS,  # o plano do projeto (o M35)
            *OWNER_COMMANDS,  # a resposta que vem do telefone
            *OPENING_COMMANDS,  # a resposta de uma pergunta da abertura (o M37)
            *DESIGN_COMMANDS,  # o desenho que o publicador leu da entrega (o M38)
        ):  # o que vem de fora: o PR do dev (ADR-0083, ADR-0084)
            world.add_command(command)
        for label in labels(data):
            world.add_label(label)
        for metric in metrics(data):
            world.add_metric(metric)
        for affordance in affordances(data):
            world.add_affordance(affordance)

    def rules_file(self) -> Path | None:
        return None  # o escritório não tem regra oculta no M23: a medida é o pedido (ADR-0077)
