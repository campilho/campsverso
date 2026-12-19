"""Núcleo determinístico do kernel: recebe comandos, avança ticks e produz fatos (ADR-0038).

Não lê relógio de parede, não faz IO e não conhece fazendas: só o modelo de mundo (ADR-0025).
"""

import math
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Literal, cast

from campsverso_cartridge_api import (
    Accepted,
    ActionContext,
    CommandContext,
    CommandSpec,
    ControllerRef,
    DailyAt,
    EveryMinutes,
    OnSessionStart,
    OnThreshold,
    Position,
    Rechecked,
    Record,
    Rejection,
    Remote,
    SystemContext,
    SystemSpec,
    Validation,
)
from campsverso_kernel.calendar import Calendar, parse_hhmm
from campsverso_kernel.definition import WorldDefinition
from campsverso_kernel.facts import Fact, FactLog
from campsverso_kernel.rng import RngStreams
from campsverso_kernel.rules import RulesEngine
from campsverso_kernel.space import corners, find_path, nearest
from campsverso_kernel.world import (
    Avatar,
    RunningAction,
    Trajectory,
    World,
    controller_data,
    plain,
    position_data,
    to_units,
)
from campsverso_ports import RuleConfig

type ClockMode = Literal["continuous", "max"]

PROPOSE = "campsverso.cmd.action.propose.v1"
# Quando vários motivos se acumulam, o pedido de decisão leva o mais importante.
REASON_PRECEDENCE = (
    "possessed",
    "session_started",
    "woke_up",
    "action_completed",
    "action_rejected",
    "action_interrupted",
    "need_threshold",
    "phase_changed",
)
LOCKSTEP_CONTROLLERS = frozenset({"script", "replay"})  # modo máximo (escopo §5)
# A fala (ADR-0078): o tamanho de um balão e quanto tempo o avatar fala.
SAY_MAX_CHARS = 280
SAY_MIN_SECONDS = 2.0
SAY_MAX_SECONDS = 12.0
SAY_CHARS_PER_SECOND = 20.0


def command_cause(command_type: str) -> str:
    """A causa curta de um comando do cartucho nos fatos genéricos (o `cause` é um token):
    `campsverso.cmd.office.pull_request.report.v1` vira `pull_request_report`."""
    return "_".join(command_type.split(".")[3:-1])


@dataclass(frozen=True, slots=True)
class WorldConfig:
    worldid: str
    seed: int
    start: datetime  # data-base do calendário, com fuso (ADR-0038)
    map: str | None = None  # a variante do mapa (ADR-0070); None: o mapa do cartucho


class KernelCore:
    def __init__(
        self,
        definition: WorldDefinition,
        config: WorldConfig,
        rules: Sequence[RuleConfig] = (),
        rules_source: str = "",
    ) -> None:
        self.definition = definition
        self.config = config
        self.calendar = Calendar.create(config.start, definition.clock, definition.year)
        self.log = FactLog()
        self.world = World(
            definition,
            self.calendar,
            RngStreams(config.seed),
            RulesEngine(definition.rule_impls, rules),
            self.log,
        )
        self.rules_source = rules_source
        self.mode: ClockMode = "continuous"
        self.scale = float(definition.clock.default_scale)
        self.paused = False
        # A versão do código que roda o mundo (ADR-0083), quando o supervisor a diz: o commit e a
        # data. Sem supervisor (os testes, o sandbox), fica vazia.
        self.build: dict[str, str] | None = None
        self._queue: deque[Mapping[str, Any]] = deque()
        self._scheduled: list[tuple[int, Mapping[str, Any]]] = []  # (at_tick, comando) do replay
        self._initial_controllers: dict[str, ControllerRef] = {}
        self._action_counter = 0
        self._triggered: list[tuple[SystemSpec, OnThreshold, str]] = []
        self._phases = {parse_hhmm(hhmm): name for name, hhmm in definition.clock.phases}
        self._daily = self._index_daily()
        self._handlers: dict[str, Callable[[], None]] = {
            "scheduled": self._stage_scheduled,
            "clock": self._stage_clock,
            "needs": self._stage_needs,
            "wake": self._stage_wake,
            "actions": self._stage_actions,
            "commands": self._stage_commands,
            "decisions": self._stage_decisions,
        }
        self._control: dict[str, Callable[[Mapping[str, Any], Mapping[str, Any]], str | None]] = {
            "campsverso.cmd.clock.set_mode.v1": self._set_mode,
            "campsverso.cmd.clock.set_scale.v1": self._set_scale,
            "campsverso.cmd.clock.pause.v1": self._pause,
            "campsverso.cmd.clock.resume.v1": self._resume,
            "campsverso.cmd.clock.step.v1": self._step_command,
            "campsverso.cmd.clock.catch_up.v1": self._catch_up,
            "campsverso.cmd.world.version.record.v1": self._record_version,
            "campsverso.cmd.avatar.possess.v1": self._possess,
            "campsverso.cmd.avatar.release.v1": self._release,
            "campsverso.cmd.rules.toggle.v1": self._toggle_rule,
        }

    # ------------------------------------------------------------- estado público

    @property
    def tick(self) -> int:
        return self.world.tick

    def drain(self) -> list[Fact]:
        return self.log.drain()

    def _index_daily(self) -> dict[tuple[str, int], list[SystemSpec]]:
        index: dict[tuple[str, int], list[SystemSpec]] = {}
        for system in self.definition.systems.values():
            for trigger in system.triggers:
                if isinstance(trigger, DailyAt):
                    for hhmm in trigger.times:
                        index.setdefault((system.stage, parse_hhmm(hhmm)), []).append(system)
                elif isinstance(trigger, EveryMinutes):
                    if trigger.minutes < 1:
                        raise ValueError(f"{system.name}: EveryMinutes precisa de 1 minuto ou mais")
                    for minute in range(0, 1440, trigger.minutes):
                        index.setdefault((system.stage, minute), []).append(system)
        return {key: sorted(set(v), key=lambda s: (s.priority, s.name)) for key, v in index.items()}

    def describe_order(self, hhmm: str) -> list[str]:
        """Ordem efetiva das etapas e sistemas num horário (ADR-0037), para o teste."""
        minute = parse_hhmm(hhmm)
        lines: list[str] = []
        for stage in self.definition.stages:
            parts = ["kernel"] if stage in self._handlers else []
            parts += [f"{s.name}({s.priority})" for s in self._daily.get((stage, minute), [])]
            if stage == "clock" and minute in self._phases:
                parts.append(f"fase:{self._phases[minute]}")
            lines.append(f"{stage}: {', '.join(parts) or '-'}")
        return lines

    def configure_controllers(self, controllers: Mapping[str, ControllerRef]) -> None:
        """Quem controla cada avatar quando um mundo novo começa (config/worlds/), antes de `start`.

        O controlador padrão continua o da definição, o do cartucho ou o que o arquivo do mundo
        escolhe com `default: true` (o M29, o passo 8): é para ele que `release` devolve o avatar.
        """
        unknown = sorted(set(controllers) - set(self.definition.avatars))
        if unknown:
            raise ValueError(f"avatares inexistentes: {unknown}")
        for avatar_id, controller in sorted(controllers.items()):
            if not self._accepts(avatar_id, controller):
                raise ValueError(f"{avatar_id} não aceita um controlador {controller.type}")
        self._initial_controllers |= dict(controllers)  # chamadas seguidas somam

    def _accepts(self, avatar_id: str, controller: ControllerRef) -> bool:
        """O avatar aceita esse tipo de controlador (ADR-0078): o dev não aceita `human`."""
        allowed = self.definition.avatars[avatar_id].controllers
        return allowed is None or controller.type in allowed

    def configure_clock(self, mode: ClockMode, scale: float | None, paused: bool) -> None:
        """Estado inicial do relógio de um mundo novo, antes de `start` (config/worlds/)."""
        initial = {a.entity_id: a.default_controller for a in self.definition.avatars.values()}
        initial |= self._initial_controllers
        if mode == "max" and any(c.type not in LOCKSTEP_CONTROLLERS for c in initial.values()):
            raise ValueError("o modo max só é permitido com controladores script ou replay")
        if scale is not None and scale <= 0:
            raise ValueError("a escala precisa ser positiva")
        self.mode, self.paused = mode, paused
        self.scale = self.scale if scale is None else float(scale)

    # ------------------------------------------------------------- snapshot (M2)

    def export_state(self) -> dict[str, Any]:
        """Tudo o que muda durante a simulação; a definição vem de novo dos cartuchos."""
        return {
            "mode": self.mode,
            "scale": self.scale,
            "paused": self.paused,
            "queue": [plain(command) for command in self._queue],
            "scheduled": [[tick, plain(command)] for tick, command in self._scheduled],
            "action_counter": self._action_counter,
            "triggered": [
                {
                    "system": system.name,
                    "need": trigger.need,
                    "value": trigger.value,
                    "direction": trigger.direction,
                    "avatar_id": avatar_id,
                }
                for system, trigger, avatar_id in self._triggered
            ],
            "next_seq": self.log.next_seq,
            "world": self.world.export_state(),
            # Só quando há: o snapshot de um mundo sem supervisor fica igual, byte a byte.
            **({} if self.build is None else {"build": dict(self.build)}),
        }

    def restore_state(self, state: Mapping[str, Any]) -> None:
        self.mode = cast(ClockMode, state["mode"])
        self.scale = float(state["scale"])
        self.paused = bool(state["paused"])
        self._queue = deque(cast(list[Mapping[str, Any]], state["queue"]))
        self._scheduled = [
            (int(tick), cast(Mapping[str, Any], command)) for tick, command in state["scheduled"]
        ]
        self._action_counter = int(state["action_counter"])
        self._triggered = []
        for raw in cast(list[Mapping[str, Any]], state["triggered"]):
            system = self.definition.systems[str(raw["system"])]
            trigger = next(
                t
                for t in system.triggers
                if isinstance(t, OnThreshold)
                and (t.need, t.value, t.direction) == (raw["need"], raw["value"], raw["direction"])
            )
            self._triggered.append((system, trigger, str(raw["avatar_id"])))
        self.log.next_seq = int(state["next_seq"])
        self.world.import_state(cast(Mapping[str, Any], state["world"]))
        build = cast(Mapping[str, Any] | None, state.get("build"))
        self.build = None if build is None else {k: str(v) for k, v in build.items()}

    # ------------------------------------------------------------- sessão

    def _perception(self) -> dict[str, Any]:
        """A configuração da percepção declarada pelo cartucho (ADR-0056, ADR-0067, ADR-0068)."""
        d = self.definition
        config: dict[str, Any] = {"radius": d.perception_radius}
        if d.perception_landmarks:
            config["landmarks"] = list(d.perception_landmarks)
        if d.perception_by_phase:
            config["by_phase"] = dict(d.perception_by_phase)
        if d.perception_lights:
            config["lights"] = dict(d.perception_lights)
        return config

    def _affordances(self) -> dict[str, Any]:
        """O catálogo de ações do cartucho, para quem joga (ADR-0051); ausente se não houver."""
        catalog: list[dict[str, Any]] = []
        for a in self.definition.affordances:
            entry: dict[str, Any] = {
                "action": a.action,
                "label": a.label,
                "on": list(a.on),
                "target": a.target,
            }
            params: list[dict[str, Any]] = []
            for p in a.params:
                param: dict[str, Any] = {"name": p.name, "label": p.label, "source": p.source}
                if p.choices:
                    param["choices"] = list(p.choices)
                if p.minimum is not None:
                    param["minimum"] = p.minimum
                if p.default is not None:
                    param["default"] = p.default
                if p.entities:
                    param["entities"] = True
                if p.prices:
                    param["prices"] = dict(p.prices)
                if p.price_attribute is not None:
                    param["price_attribute"] = p.price_attribute
                if p.stock_attribute is not None:
                    param["stock_attribute"] = p.stock_attribute
                if p.held_prefix is not None:
                    param["held_prefix"] = p.held_prefix
                if p.option_notes:
                    param["option_notes"] = dict(p.option_notes)
                params.append(param)
            if params:
                entry["params"] = params
            if a.cost is not None:
                entry["cost"] = {"energy": a.cost[0], "minutes": a.cost[1]}
            if a.note is not None:
                entry["note"] = a.note
            if a.requires:
                entry["requires"] = [
                    {"hint": r.hint}
                    | ({"attribute": r.attribute, "values": list(r.values)} if r.attribute else {})
                    | ({"item": r.item} if r.item else {})
                    for r in a.requires
                ]
            catalog.append(entry)
        return {"affordances": catalog} if catalog else {}

    def _items(self) -> dict[str, Any]:
        """O peso de cada item com peso, para a tela desenhar o que ocupa num contêiner (M21)."""
        weights = {
            name: {"weight": float(item.weight)}
            for name, item in sorted(self.definition.items.items())
            if item.weight
        }
        return {"items": weights} if weights else {}

    def _metrics(self) -> dict[str, Any]:
        """O catálogo de métricas do dia (ADR-0054); ausente se o cartucho não declarar nenhuma."""
        catalog: list[dict[str, Any]] = []
        for m in self.definition.metrics:
            entry: dict[str, Any] = {"id": m.id, "label": m.label, "kind": m.kind}
            if m.event is not None:
                entry["event"] = m.event
            if m.where:
                entry["where"] = dict(m.where)
            if m.by_field is not None:
                entry["by"] = {"field": m.by_field} | (
                    {"attribute": m.by_attribute} if m.by_attribute else {}
                )
            if m.need is not None:
                entry["need"] = m.need
            if m.item is not None:
                entry["item"] = m.item
            if m.field is not None:
                entry["field"] = m.field
            catalog.append(entry)
        return {"metrics": catalog} if catalog else {}

    def _labels(self) -> dict[str, Any]:
        """Os rótulos da linha do tempo (ADR-0068); ausente se o cartucho não declarar nenhum."""
        catalog = [
            {"event": x.event, "text": x.text} | ({"where": dict(x.where)} if x.where else {})
            for x in self.definition.labels
        ]
        return {"labels": catalog} if catalog else {}

    def start(self) -> None:
        world = self.world
        grid = self.definition.grid
        rows, legend = grid.terrain()  # o terreno inteiro, uma vez (ADR-0056)
        # O passo vai em segundos inteiros, no v1 de sempre (a fazenda, byte a byte), ou em
        # milissegundos, no v2, quando o tick é menor que um segundo (o escritório, ADR-0081).
        whole = self.calendar.whole_seconds
        tick: dict[str, Any] = (
            {"tick_ms": self.calendar.tick_ms} if whole is None else {"tick_seconds": whole}
        )
        screen = self.definition.screen_tiles_per_second
        world.emit_fact(
            "campsverso.world.session.started.v1"
            if whole is not None
            else "campsverso.world.session.started.v2",
            {
                "cartridge_version": self.definition.top.version,
                "seed": self.config.seed,
                **tick,
                **({} if screen is None else {"screen_tiles_per_second": screen}),
                "mode": self.mode,
                "paused": self.paused,
                "scale": self.scale,
                "resumed": False,
                "map": {
                    "id": grid.map_id,
                    "width": grid.width,
                    "height": grid.height,
                    "rows": rows,
                    "legend": legend,
                },
                "perception": self._perception(),
                **self._affordances(),
                **self._metrics(),
                **self._labels(),
                **self._items(),
            },
        )
        world.emit_fact(
            "campsverso.rules.loaded.v1",
            {"rules": world.rules.loaded(), "source_ref": self.rules_source or "(nenhum)"},
        )
        world.spawn_all()
        for avatar_id, controller in sorted(self._initial_controllers.items()):
            world.avatar_map[avatar_id].controller = controller
        for avatar in world.avatar_map.values():
            world.emit_fact(
                "campsverso.avatar.possessed.v1",
                {
                    "avatar_id": avatar.avatar_id,
                    "controller": controller_data(avatar.controller),
                    "by": "system/kernel",
                },
            )
            avatar.add_pending("session_started")
        for avatar_id in sorted(world.avatar_map):
            self._through_door(avatar_id)  # o gerente-script dos testes já começa lá dentro
        minute = self.calendar.minute_of_day(self.tick)
        if self._phases and minute not in self._phases:
            # Um mundo que não começa numa troca de fase (o escritório de demonstração, às 08:59):
            # a fase em vigor, para a tela e as mentes não ficarem sem ela até a próxima troca.
            current = max((m for m in self._phases if m <= minute), default=max(self._phases))
            world.emit_fact(
                "campsverso.world.clock.phase_changed.v1",
                {"phase": self._phases[current], "day": world.day},
            )
        starters = [
            s
            for s in self.definition.systems.values()
            if any(isinstance(t, OnSessionStart) for t in s.triggers)
        ]
        for system in sorted(starters, key=lambda s: (s.priority, s.name)):
            with world.context(cause=system.name):
                system.run(SystemContext(world, OnSessionStart()), world)

    # ------------------------------------------------------------- comandos

    @property
    def has_pending_proposals(self) -> bool:
        """Há proposta esperando a etapa `commands` do próximo tick (ADR-0057)."""
        return bool(self._queue)

    @property
    def lockstep_blocked(self) -> bool:
        """No modo máximo, o relógio espera o controlador que deve uma decisão (escopo §5)."""
        return self.mode == "max" and any(
            a.awaiting and a.controller.type in LOCKSTEP_CONTROLLERS
            for a in self.world.avatar_map.values()
        )

    def submit(self, command: Mapping[str, Any]) -> None:
        """Propostas de ação esperam a etapa `commands`; controle vale já (ADR-0037).

        Uma proposta com `at_tick` no futuro (controlador replay) espera esse tick.
        """
        command_type = str(command.get("type", ""))
        if command_type == PROPOSE:
            data = cast(Mapping[str, Any], command.get("data") or {})
            avatar = self.world.avatar_map.get(str(data.get("avatar_id")))
            if avatar is not None and command.get("controllerid") == avatar.controller.id:
                avatar.awaiting = False
            at_tick = data.get("at_tick")
            if isinstance(at_tick, int) and at_tick > self.tick:
                self._scheduled.append((at_tick, command))
            else:
                self._queue.append(command)
            return
        spec = self.definition.commands.get(command_type)
        if spec is not None:
            self._apply_command(spec, command)
            return
        handler = self._control.get(command_type)
        if handler is None:
            self.reject_command(command, "unknown_command")
            return
        try:
            reason = handler(command, cast(Mapping[str, Any], command.get("data") or {}))
        except (KeyError, TypeError, ValueError) as error:
            reason = f"invalid_command:{error}"
        if reason is not None:
            code, _, detail = reason.partition(":")
            self.reject_command(command, code, detail or None)

    def _apply_command(self, spec: CommandSpec, command: Mapping[str, Any]) -> None:
        """Um comando do cartucho (ADR-0084), aplicado na hora, como o controle: os fatos levam o
        comando como causa, e a recusa vira `world.command.rejected`."""
        command_id = str(command.get("id") or "")
        data = cast(Mapping[str, Any], command.get("data") or {})
        correlation = command.get("correlationid")
        world = self.world
        with world.context(
            cause=command_cause(spec.type),
            caused_by=command_id or None,
            correlation=None if correlation is None else str(correlation),
        ):
            rejection = spec.apply(CommandContext(command_id, data, world), world)
        if rejection is not None:
            self.reject_command(command, rejection.reason, rejection.detail)
            for event_type, record in rejection.records:  # a trava que a recusa atingiu (ADR-0098)
                world.record(
                    event_type,
                    record,
                    caused_by=command_id or None,
                    correlation=None if correlation is None else str(correlation),
                )

    def reject_command(
        self, command: Mapping[str, Any], reason: str, detail: str | None = None
    ) -> None:
        data: dict[str, Any] = {
            "command_id": str(command.get("id", "")),
            "command_type": str(command.get("type", "")),
            "reason": reason,
        }
        if detail:
            data["detail"] = detail
        self.world.emit_fact(
            "campsverso.world.command.rejected.v1", data, caused_by=data["command_id"]
        )

    @staticmethod
    def _by(command: Mapping[str, Any]) -> str:
        return str(command.get("actor") or command.get("controllerid") or "unknown")

    def _set_mode(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        mode = cast(ClockMode, data["mode"])
        if mode == self.mode:
            return "no_change"
        if mode == "max" and any(
            a.controller.type not in LOCKSTEP_CONTROLLERS for a in self.world.avatar_map.values()
        ):
            return "mode_not_allowed:o modo max só é permitido com controladores script ou replay"
        previous, self.mode = self.mode, mode
        self.world.emit_fact(
            "campsverso.world.clock.mode_changed.v1",
            {
                "previous_mode": previous,
                "mode": mode,
                "reason": str(data.get("reason") or "operator"),
                "by": self._by(command),
            },
            caused_by=str(command.get("id")),
        )
        return None

    def _set_scale(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        try:
            scale = float(data["scale"])
        except OverflowError:  # um inteiro que não cabe num float
            scale = math.inf
        if not math.isfinite(scale) or scale <= 0:  # NaN e infinito derrubariam o ritmo do relógio
            return "invalid_command:a escala precisa ser positiva e finita"
        pace = self.tiles_per_tick()
        previous, self.scale = self.scale, scale
        self.world.emit_fact(
            "campsverso.world.clock.scale_changed.v1",
            {
                "previous_scale": previous,
                "scale": scale,
                "reason": data["reason"],
                "by": self._by(command),
            },
            caused_by=str(command.get("id")),
        )
        self._retime_walks(pace, str(command.get("id")))
        return None

    def _pause(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        if self.paused:
            return "already_paused"
        self.paused = True
        self.world.emit_fact(
            "campsverso.world.clock.paused.v1",
            {"reason": data["reason"], "by": self._by(command)},
            caused_by=str(command.get("id")),
        )
        return None

    def _resume(self, command: Mapping[str, Any], _: Mapping[str, Any]) -> str | None:
        if not self.paused:
            return "not_paused"
        self.paused = False
        self.world.emit_fact(
            "campsverso.world.clock.resumed.v1",
            {"by": self._by(command)},
            caused_by=str(command.get("id")),
        )
        return None

    def _catch_up(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        """O relógio ancorado no real (ADR-0078): ao subir, o mundo salta até o tick de agora,
        pulando o que não acontece e rodando o que vence no caminho (o salto do tempo §4)."""
        to_tick = int(data["to_tick"])
        if to_tick <= self.tick:
            return "no_change"
        start = self.tick
        self.advance(to_tick - start, jump=True)
        self.world.emit_fact(
            "campsverso.world.clock.caught_up.v1",
            {"from_tick": start, "to_tick": self.tick, "reason": str(data["reason"])},
            caused_by=str(command.get("id")),
        )
        return None

    def _record_version(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        """A versão do código que subiu (ADR-0083): guardada no estado e, se mudou, contada a
        todos. O mesmo commit de novo (um reinício sem troca) não muda nada."""
        commit, date = str(data["commit"]), str(data["date"])
        previous = None if self.build is None else self.build.get("commit")
        if previous == commit:
            return "no_change"
        self.build = {"commit": commit, "date": date}
        fact: dict[str, Any] = {"commit": commit, "date": date}
        if previous is not None:
            fact["previous"] = previous
        prs = [int(n) for n in cast(list[Any], data.get("pull_requests") or [])]
        if prs:
            fact["pull_requests"] = prs
        self.world.emit_fact(
            "campsverso.world.version.changed.v1", fact, caused_by=str(command.get("id"))
        )
        return None

    def _step_command(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        if not self.paused:
            return "not_paused:o passo a passo só vale com o relógio pausado (ADR-0026)"
        ticks = int(data["ticks"])
        start = self.tick
        for _ in range(ticks):
            self.step()
        self.world.emit_fact(
            "campsverso.world.clock.stepped.v1",
            {"ticks": ticks, "from_tick": start, "to_tick": self.tick},
            caused_by=str(command.get("id")),
        )
        return None

    def _possess(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        avatar = self.world.avatar_map.get(str(data["avatar_id"]))
        if avatar is None:
            return "unknown_avatar"
        raw = cast(Mapping[str, Any], data["controller"])
        controller = ControllerRef(raw["type"], str(raw["id"]))
        if controller == avatar.controller:
            return "no_change"
        held = avatar.controller
        if held.type == "human" and controller.type == "human" and not data.get("take"):
            # Um assento, uma pessoa por vez (o M33, ADR-0104): só com `take` uma pessoa toma o
            # avatar de outra. Vale para qualquer cartucho e para qualquer gateway.
            return f"seat_taken:{avatar.avatar_id} está com {held.id}"
        if not self._accepts(avatar.avatar_id, controller):
            kind = controller.type
            return f"controller_not_allowed:{avatar.avatar_id} não aceita um controlador {kind}"
        if self.mode == "max" and controller.type not in LOCKSTEP_CONTROLLERS:
            return "mode_not_allowed:no modo max só script ou replay assumem o avatar"
        previous, avatar.controller = avatar.controller, controller
        avatar.awaiting = False
        self.world.emit_fact(
            "campsverso.avatar.possessed.v1",
            {
                "avatar_id": avatar.avatar_id,
                "previous_controller": controller_data(previous),
                "controller": controller_data(controller),
                "by": self._by(command),
            },
            caused_by=str(command.get("id")),
        )
        avatar.add_pending("possessed")
        self._through_door(avatar.avatar_id, caused_by=str(command.get("id")))
        return None

    def _through_door(self, avatar_id: str, caused_by: str | None = None) -> None:
        """Quem vem de fora (ADR-0078) entra ao ser assumido e sai ao ser devolvido; com
        `leaves_on_release` falso, fica, e a saída é do cenário (o M29)."""
        definition = self.definition.avatars[avatar_id]
        door = definition.enters_at
        avatar = self.world.avatar_map[avatar_id]
        if door is None:
            return
        with self.world.context(caused_by=caused_by):
            if avatar.controller != avatar.default_controller and not avatar.present:
                self.world.enter(avatar_id, door, "possessed")
            elif (
                avatar.controller == avatar.default_controller
                and avatar.present
                and definition.leaves_on_release
            ):
                self.world.leave(avatar_id, "released")

    def _release(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        avatar = self.world.avatar_map.get(str(data["avatar_id"]))
        if avatar is None:
            return "unknown_avatar"
        if avatar.controller == avatar.default_controller:
            return "no_change"
        held, asker = avatar.controller, self._by(command)
        if (
            held.type == "human"
            and asker.startswith("human/")
            and asker != held.id
            and not data.get("take")
        ):
            # Só quem está no assento solta (o M33, ADR-0104); o `take` é do proprietário.
            return f"seat_taken:{avatar.avatar_id} está com {held.id}"
        previous, avatar.controller = avatar.controller, avatar.default_controller
        avatar.awaiting = False
        self.world.emit_fact(
            "campsverso.avatar.released.v1",
            {
                "avatar_id": avatar.avatar_id,
                "previous_controller": controller_data(previous),
                "controller": controller_data(avatar.controller),
                "by": self._by(command),
            },
            caused_by=str(command.get("id")),
        )
        avatar.add_pending("possessed")
        self._through_door(avatar.avatar_id, caused_by=str(command.get("id")))
        return None

    def _toggle_rule(self, command: Mapping[str, Any], data: Mapping[str, Any]) -> str | None:
        rule = str(data["rule"])
        if not self.world.rules.knows(rule):
            return "unknown_rule"
        params = cast(Mapping[str, Any] | None, data.get("params"))
        version = self.world.rules.toggle(rule, bool(data["enabled"]), params)
        payload: dict[str, Any] = {
            "rule": rule,
            "from_version": version,
            "to_version": version,
            "enabled": bool(data["enabled"]),
            "by": self._by(command),
            "reason": str(data["reason"]),
            "effective_at_tick": self.tick,
        }
        if params is not None:
            payload["params"] = dict(params)
        if data.get("experiment_id"):
            payload["experiment_id"] = str(data["experiment_id"])
        self.world.emit_fact(
            "campsverso.rules.toggled.v1", payload, caused_by=str(command.get("id"))
        )
        return None

    # ------------------------------------------------------------- tick

    def step(self) -> None:
        """Roda as etapas do tick corrente e avança um tick."""
        for stage in self.definition.stages:
            handler = self._handlers.get(stage)
            if handler is not None:
                handler()
            self._collect_crossings()
            self._run_systems(stage)
        self.world.tick += 1

    def advance(self, ticks: int, *, jump: bool = False) -> None:
        """Avança `ticks` ticks. Com `jump`, salta trechos em que nada acontece (tempo §4)."""
        target = self.tick + ticks
        while self.tick < target:
            if jump:
                due = min(self.next_due_tick(), target)
                if due > self.tick:
                    start = self.tick
                    self.world.integrate_needs(due - start)
                    self.world.emit_fact(
                        "campsverso.world.clock.jumped.v1", {"from_tick": start, "to_tick": due}
                    )
                    self.world.tick = due
                    continue
            self.step()

    def _collect_crossings(self) -> None:
        for avatar_id, threshold in self.world.crossings:
            for system in self.definition.systems.values():
                for trigger in system.triggers:
                    if isinstance(trigger, OnThreshold) and (
                        trigger.need,
                        trigger.value,
                        trigger.direction,
                    ) == (threshold.need, threshold.value, threshold.direction):
                        self._triggered.append((system, trigger, avatar_id))
        self.world.crossings.clear()

    def _run_systems(self, stage: str) -> None:
        world = self.world
        if self.calendar.is_minute_start(self.tick):
            minute = self.calendar.minute_of_day(self.tick)
            for system in self._daily.get((stage, minute), []):
                trigger = _due(system, minute)
                with world.context(cause=system.name):
                    system.run(SystemContext(world, trigger), world)
        ready = sorted(
            (item for item in self._triggered if item[0].stage == stage),
            key=lambda item: (item[0].priority, item[0].name, item[2]),
        )
        self._triggered = [item for item in self._triggered if item[0].stage != stage]
        for system, trigger, avatar_id in ready:
            with world.context(cause=system.name):
                system.run(SystemContext(world, trigger, avatar_id), world)

    def _stage_scheduled(self) -> None:
        """Antes dos sistemas agendados: na virada do dia, o kernel estraga o que venceu
        (ADR-0062). Nada a fazer sem lotes."""
        if (
            self.world.lots
            and self.calendar.is_minute_start(self.tick)
            and self.calendar.minute_of_day(self.tick) == self.calendar.day_starts_at
        ):
            with self.world.context(cause="spoilage"):
                self.world.spoil()

    def _stage_clock(self) -> None:
        if not self.calendar.is_minute_start(self.tick):
            return
        minute, day = self.calendar.minute_of_day(self.tick), self.world.day
        season = self.calendar.season(day)
        if minute == self.calendar.day_starts_at and day > 1 and season is not None:
            previous = self.calendar.season(day - 1)
            if season != previous:  # a virada do dia que troca a estação (ADR-0067)
                self.world.emit_fact(
                    "campsverso.world.clock.season_changed.v1",
                    {"day": day, "date": self.world.date(day), "season": season}
                    | ({"previous_season": previous} if previous else {}),
                )
        phase = self._phases.get(minute)
        if phase is None:
            return
        data: dict[str, Any] = {"phase": phase, "day": day}
        if season is not None:
            data |= {"date": self.world.date(day), "season": season}
        self.world.emit_fact("campsverso.world.clock.phase_changed.v1", data)
        for avatar in self.world.avatar_map.values():
            if avatar.present:  # quem está fora do mundo não decide nada (ADR-0072)
                avatar.add_pending("phase_changed")

    def _stage_needs(self) -> None:
        self.world.integrate_needs(1)
        if (
            self.calendar.is_minute_start(self.tick)
            and self.calendar.minute_of_day(self.tick) % 60 == 0
        ):
            self.world.report_needs()

    def _stage_wake(self) -> None:
        for avatar_id, avatar in sorted(self.world.avatar_map.items()):
            if avatar.asleep and avatar.wake_tick == self.tick:
                self.world.wake(avatar_id)

    def _stage_actions(self) -> None:
        for _, avatar in sorted(self.world.avatar_map.items()):
            if avatar.action is not None and avatar.action.end_tick == self.tick:
                self._complete(avatar)

    def _stage_commands(self) -> None:
        due = [command for tick, command in self._scheduled if tick == self.tick]
        self._scheduled = [
            (tick, command) for tick, command in self._scheduled if tick != self.tick
        ]
        self._queue.extendleft(reversed(due))
        while self._queue:
            self._propose(self._queue.popleft())

    def _has_scheduled(self, avatar: Avatar) -> bool:
        return any(
            command.get("controllerid") == avatar.controller.id
            and cast(Mapping[str, Any], command.get("data") or {}).get("avatar_id")
            == avatar.avatar_id
            for _, command in self._scheduled
        )

    def _stage_decisions(self) -> None:
        for avatar_id, avatar in sorted(self.world.avatar_map.items()):
            if not avatar.present:  # fora do mundo: nada a decidir até entrar (ADR-0072)
                avatar.pending.clear()
                if avatar_id in self.world.called and avatar.idle:  # chamado de fora (ADR-0106)
                    self._request_decision(avatar, "woke_up", self._door(avatar_id))
                continue
            if avatar.pending and avatar.idle:
                reason = next(r for r in REASON_PRECEDENCE if r in avatar.pending)
                position = self.world.position_of(avatar_id)
                assert position is not None
                self._request_decision(avatar, reason, position)
            avatar.pending.clear()
        self.world.called.clear()

    def _door(self, avatar_id: str) -> Position:
        """A porta de quem vem de fora (ADR-0078): o lugar de quem decide sem estar no mundo."""
        door = self.definition.avatars[avatar_id].enters_at
        assert door is not None  # `call` confere
        return door

    def _request_decision(self, avatar: Avatar, reason: str, position: Position) -> None:
        self.world.emit_fact(
            "campsverso.avatar.decision_requested.v1",
            {
                "avatar_id": avatar.avatar_id,
                "reason": reason,
                "controller": controller_data(avatar.controller),
                "needs": self.world.needs_points(avatar.avatar_id),
                "position": position_data(position),
            },
            caused_by=None,
            correlation=None,
            opens_correlation=True,
        )
        # Quem já mandou uma proposta agendada (replay) não deve nada ao relógio.
        avatar.awaiting = not self._has_scheduled(avatar)

    # ------------------------------------------------------------- ações

    def _propose(self, command: Mapping[str, Any]) -> None:
        world = self.world
        command_id = str(command.get("id", ""))
        correlation = cast(str | None, command.get("correlationid"))
        data = cast(Mapping[str, Any], command.get("data") or {})
        avatar = world.avatar_map.get(str(data.get("avatar_id")))
        if avatar is None:
            self.reject_command(command, "unknown_avatar")
            return
        name = str(data.get("action", ""))
        params = dict(cast(Mapping[str, Any], data.get("params") or {}))

        def reject(
            reason: str, detail: str | None = None, records: tuple[Record, ...] = ()
        ) -> None:
            payload: dict[str, Any] = {
                "avatar_id": avatar.avatar_id,
                "action": name,
                "params": params,
                "reason": reason,
            }
            if detail:
                payload["detail"] = detail
            world.emit_fact(
                "campsverso.action.rejected.v1",
                payload,
                caused_by=command_id,
                correlation=correlation,
            )
            for event_type, data in records:  # a trava que a recusa atingiu (ADR-0098)
                world.record(event_type, data, caused_by=command_id, correlation=correlation)
            avatar.add_pending("action_rejected")

        if command.get("controllerid") != avatar.controller.id:
            return reject("not_in_control")
        spec = self.definition.actions.get(name)
        if not avatar.present and not (isinstance(spec, Remote) and spec.remote):
            return reject("absent", "o avatar está fora do mundo")  # ADR-0072; ADR-0106
        at_tick = data.get("at_tick")
        if at_tick is not None:
            if avatar.controller.type != "replay" or self.mode != "max":
                return reject("unsupported", "at_tick só vale do controlador replay no modo máximo")
            if at_tick != self.tick:  # chegou depois do tick pedido
                return reject("too_late", f"at_tick {at_tick}, tick atual {self.tick}")
        if avatar.asleep:
            return reject("busy", "o avatar está dormindo")
        running = avatar.action
        if running is not None and running.interrupt == "never":  # ADR-0052
            return reject("busy", f"{running.name} termina no tick {running.end_tick}")
        action_id = f"act-{self._action_counter + 1:06d}"
        result, trajectory = self._validate(avatar, name, params, action_id)
        if isinstance(result, Rejection):
            return reject(result.reason, result.detail, result.records)

        with world.context(caused_by=command_id, correlation=correlation):
            # Um andar que parte depois de agora termina o passo começado: o avatar fica no tile
            # em que estava entrando, e não volta para o de trás (ADR-0079).
            ahead = trajectory is not None and trajectory.depart_tick > self.tick
            committed = trajectory.origin if trajectory is not None and ahead else None
            replaced = world.interrupt_action(avatar.avatar_id, "cancelled", at=committed)
        if running is not None and running.interrupt == "partial":
            # O trabalho guardado pode mudar a validação: retomar a mesma ação fica mais curto.
            result, trajectory = self._validate(avatar, name, params, action_id)
            if isinstance(result, Rejection):
                return reject(result.reason, result.detail, result.records)
        self._action_counter += 1
        action = RunningAction(
            action_id=action_id,
            name=name,
            params=params,
            applied_tick=self.tick,
            end_tick=self.tick + result.duration_ticks,
            command_id=command_id,
            correlation=correlation,
            trajectory=trajectory,
            interrupt=result.interrupt,
            controller=avatar.controller,
        )
        avatar.action = action
        accepted: dict[str, Any] = {
            "action_id": action_id,
            "avatar_id": avatar.avatar_id,
            "action": name,
            "params": params,
            "applied_tick": self.tick,
            "duration_ticks": result.duration_ticks,
            "interrupt": result.interrupt,
        }
        if replaced is not None:
            accepted["replaces"] = replaced
        intent = data.get("intent")
        if intent:  # a intenção declarada vai no fato, para a tela e a linha do tempo (ADR-0059)
            accepted["intent"] = str(intent)[:500]
        world.emit_fact(
            "campsverso.action.accepted.v1", accepted, caused_by=command_id, correlation=correlation
        )
        if trajectory is not None:
            world.emit_fact(
                "campsverso.world.entity.moved.v1",
                {
                    "entity_id": avatar.avatar_id,
                    "action_id": action_id,
                    "origin": position_data(trajectory.origin),
                    # Parar no tile em que já estava entrando (ADR-0079): o destino é a origem.
                    "waypoints": [position_data(p) for p in corners(trajectory.path)]
                    or [position_data(trajectory.origin)],
                    "depart_tick": trajectory.depart_tick,
                    "arrival_tick": action.end_tick,
                    "tiles_per_tick": trajectory.tiles_per_tick,
                },
                caused_by=command_id,
                correlation=correlation,
            )
        if name == "say":
            spoke: dict[str, Any] = {
                "avatar_id": avatar.avatar_id,
                "action_id": action_id,
                "text": str(params["text"]).strip(),
            }
            if params.get("to") is not None:
                spoke["listener_id"] = str(params["to"])
            where = world.position_of(avatar.avatar_id)
            if where is not None:
                spoke["position"] = position_data(where)
            world.emit_fact(
                "campsverso.avatar.spoke.v1", spoke, caused_by=command_id, correlation=correlation
            )
            listener = world.avatar_map.get(str(params.get("to")))
            if self.definition.interrupt_on_speech and listener is not None:
                self._interrupt_listener(listener, command_id, correlation)

    def _interrupt_listener(
        self, listener: Avatar, command_id: str, correlation: str | None
    ) -> None:
        """Quem ouve o próprio nome para o que está fazendo e decide de novo (ADR-0080). Só uma ação
        em curso que aceita parar; quem está parado já vê a fala no próximo pedido de decisão. O
        humano nunca: ele lê a fala na tela, e o dev, ao avisar que entregou, cancelava o aceite que
        o gerente acabava de começar."""
        running = listener.action
        if not listener.present or running is None or running.interrupt == "never":
            return
        if listener.controller.type == "human":
            return
        with self.world.context(caused_by=command_id, correlation=correlation):
            self.world.interrupt_action(listener.avatar_id, "cancelled")
        listener.add_pending("action_interrupted")

    def _validate(
        self, avatar: Avatar, name: str, params: Mapping[str, Any], action_id: str
    ) -> tuple[Validation, Trajectory | None]:
        if name == "move":
            return self._validate_move(avatar, params)
        if name == "wait":
            return self._validate_wait(params), None
        if name == "say":
            return self._validate_say(avatar, params), None
        spec = self.definition.actions.get(name)
        if spec is None:
            return Rejection("unknown_action"), None
        kind = avatar.controller.type
        if not self.world.traits(avatar.avatar_id).permits(kind, name):  # a ficha (o M34)
            detail = f"a ficha de {avatar.avatar_id} não dá {name} ao controlador {kind}"
            return Rejection("not_permitted", detail), None
        ctx = ActionContext(avatar.avatar_id, action_id, params, self.world, avatar.controller)
        result = spec.validate(ctx)
        if isinstance(result, Accepted) and result.seconds is not None:
            result = replace(result, duration_ticks=self._ticks_for(result.seconds), seconds=None)
        if isinstance(result, Accepted) and result.duration_ticks < 1:
            raise ValueError(f"a ação {name} declarou duração {result.duration_ticks} (mínimo 1)")
        factor = self.world.traits(avatar.avatar_id).time_factor(name)  # a ficha (ADR-0072)
        if isinstance(result, Accepted) and factor != 1.0:
            ticks = max(1, math.ceil(result.duration_ticks * factor - 1e-9))
            result = replace(result, duration_ticks=ticks)
        return result, None

    def _ticks_for(self, seconds: float) -> int:
        """Segundos simulados em ticks, pelo relógio do cartucho (ADR-0078): pelo menos um. A
        conta é em milissegundos (ADR-0081), e a fazenda dá o mesmo de antes."""
        return max(1, math.ceil(seconds * 1000 / self.calendar.tick_ms - 1e-9))

    def _validate_wait(self, params: Mapping[str, Any]) -> Validation:
        """Esperar `ticks` (de 1 a 60) ou `seconds` (de 1 a 3.600), que o kernel converte: num
        mundo de tick curto, 60 ticks são dois minutos (ADR-0078). Andar e esperar se cancelam
        (ADR-0052)."""
        ticks, seconds = params.get("ticks"), params.get("seconds")
        if ticks is not None and seconds is None:
            if not isinstance(ticks, int) or isinstance(ticks, bool) or not 1 <= ticks <= 60:
                return Rejection("invalid_params", "wait exige ticks entre 1 e 60")
            return Accepted(ticks, "cancel")
        if seconds is not None and ticks is None:
            whole = isinstance(seconds, int) and not isinstance(seconds, bool)
            if not whole or not 1 <= seconds <= 3600:
                return Rejection("invalid_params", "wait exige seconds entre 1 e 3600")
            return Accepted(self._ticks_for(seconds), "cancel")
        return Rejection("invalid_params", "wait exige ticks ou seconds, um só")

    def _validate_say(self, avatar: Avatar, params: Mapping[str, Any]) -> Validation:
        """Falar (ADR-0078): até 280 caracteres, para alguém que está no mundo, ou para quem ouvir.
        A fala sai na hora; o avatar fala por uns segundos, conforme o tamanho do texto."""
        text = params.get("text")
        if not isinstance(text, str) or not 1 <= len(text.strip()) <= SAY_MAX_CHARS:
            return Rejection("invalid_params", f"say exige text com 1 a {SAY_MAX_CHARS} caracteres")
        to = params.get("to")
        if to is not None:
            listener = self.world.avatar_map.get(str(to))
            if listener is None or not listener.present:
                return Rejection("not_present", f"{to} não está no mundo")
            if listener.avatar_id == avatar.avatar_id:
                return Rejection("invalid_params", "say para si mesmo")
        seconds = min(SAY_MAX_SECONDS, SAY_MIN_SECONDS + len(text.strip()) / SAY_CHARS_PER_SECOND)
        return Accepted(self._ticks_for(seconds), "cancel")

    def _validate_move(
        self, avatar: Avatar, params: Mapping[str, Any]
    ) -> tuple[Validation, Trajectory | None]:
        """`{target: {x, y}}` ou `{near: entity_id | {x, y}}`: no `near`, o tile livre mais perto ao
        lado da coisa ou do tile (ADR-0047; o tile, ADR-0068).

        No meio de um passo, o passo começado termina (ADR-0079): o andar novo parte do tile em que
        o avatar está entrando, no tick em que chega nele; com o destino nesse tile, para ali. Um
        avatar andando que pede o tile em que está, na virada exata de um tile, também para: com o
        tick de 250 ms, a 1x ele anda um tile por tick e está sempre na virada, e a parada da seta
        solta era recusada (`already_there`), com o andar velho seguindo até o fim (ADR-0081)."""
        origin, depart = self._move_start(avatar)
        running = avatar.action
        stepping = depart > self.tick or (running is not None and running.trajectory is not None)
        speed = self.tiles_per_tick() * self.world.traits(avatar.avatar_id).speed  # ADR-0072
        stop = (
            Accepted(max(1, depart - self.tick), "cancel"),
            Trajectory(origin, (origin,), depart, speed),
        )
        raw, near = params.get("target"), params.get("near")
        if (raw is None) == (near is None):
            return Rejection("invalid_params", "move exige target {x, y} ou near"), None
        if near is not None:
            spot = self._near_spot(near)
            if spot is None:
                return Rejection("invalid_params", f"{near!r} não é uma entidade no mapa"), None
            if origin.chebyshev(spot) <= 1:
                return stop if stepping else (Rejection("already_there"), None)
            around = (
                Position(spot.x + dx, spot.y + dy)
                for dy in (-1, 0, 1)
                for dx in (-1, 0, 1)
                if (dx, dy) != (0, 0)
            )
            target = nearest(origin, around, self.world.walkable)
            if target is None:
                return Rejection("unreachable"), None
        else:
            if not isinstance(raw, Mapping):
                return Rejection("invalid_params", "move exige target {x, y}"), None
            target_raw = cast(Mapping[str, Any], raw)
            x, y = target_raw.get("x"), target_raw.get("y")
            if not isinstance(x, int) or not isinstance(y, int):
                return Rejection("invalid_params", "move exige target {x, y}"), None
            target = Position(x, y)
            if target == origin:
                return stop if stepping else (Rejection("already_there"), None)
            if not self.world.walkable(target):
                return Rejection("not_passable"), None
        path = find_path(origin, target, self.world.walkable)
        if path is None:
            return Rejection("unreachable"), None
        walking = max(1, math.ceil((len(path) - 1) / speed - 1e-9))
        trajectory = Trajectory(origin, tuple(path), depart, speed)
        return Accepted(depart - self.tick + walking, "cancel"), trajectory

    def tiles_per_tick(self) -> float:
        """Quantos tiles um avatar anda num tick. Com o passo de tela (ADR-0079), o que ele anda na
        tela no tempo real que um tick dura na escala do momento: a escala é estado, muda por
        comando e volta no replay. Sem ele, o passo é do relógio do mundo. Acima da escala máxima
        do passo de tela, vale a dela: o andar custa no mundo o que custa nela, e a tela anda mais
        rápido (o adendo de 5/dez; a 720x, um tile levava 3 minutos do mundo)."""
        screen = self.definition.screen_tiles_per_second
        if screen is None:
            return self.definition.tiles_per_minute / self.calendar.ticks_per_minute
        cap = self.definition.screen_max_scale
        scale = self.scale if cap is None else min(self.scale, cap)
        return screen * self.calendar.tick_seconds / scale

    def _retime_walks(self, before: float, caused_by: str) -> None:
        """Na troca de escala, o andar em curso segue no passo novo (o adendo de 5/dez da ADR-0079).
        Antes, ele guardava os ticks da escala em que começou: de 72x para 1x, a caminhada de 18
        tiles do gerente (1.296 ticks, 4,5 s na tela) levou 5,4 minutos. O pedaço do passo começado
        termina no passo novo, como no andar trocado no meio do passo, e o resto do caminho segue
        nele; o `world.entity.moved` sai de novo, com a mesma ação, para a tela e a percepção."""
        after = self.tiles_per_tick()
        if math.isclose(after, before):
            return
        world = self.world
        for avatar_id in sorted(world.avatar_map):
            action = world.avatar_map[avatar_id].action
            if action is None or action.trajectory is None:
                continue
            speed = action.trajectory.tiles_per_tick * after / before  # o `speed` dele (ADR-0072)
            retimed = self._retimed(action.trajectory, speed)
            if retimed is None:
                continue
            action.trajectory, action.end_tick = retimed
            trajectory = action.trajectory
            world.emit_fact(
                "campsverso.world.entity.moved.v1",
                {
                    "entity_id": avatar_id,
                    "action_id": action.action_id,
                    "origin": position_data(trajectory.origin),
                    "waypoints": [position_data(p) for p in corners(trajectory.path)]
                    or [position_data(trajectory.origin)],
                    "depart_tick": trajectory.depart_tick,
                    "arrival_tick": action.end_tick,
                    "tiles_per_tick": trajectory.tiles_per_tick,
                },
                caused_by=caused_by,
                correlation=action.correlation,
            )

    def _retimed(self, trajectory: Trajectory, speed: float) -> tuple[Trajectory, int] | None:
        """O resto de um andar no passo `speed`, e o tick em que ele chega; nada, se já chegou.
        No meio de um passo, o avatar termina o passo no passo novo e parte do tile em que estava
        entrando (ADR-0079); um andar que ainda não partiu termina, também no passo novo, o passo
        do andar anterior."""
        now, path = self.tick, trajectory.path
        if trajectory.depart_tick > now:
            rest = (trajectory.depart_tick - now) * trajectory.tiles_per_tick
        else:
            walked = (now - trajectory.depart_tick) * trajectory.tiles_per_tick
            steps = math.floor(walked + 1e-9)
            if steps >= len(path) - 1:
                return None
            rest = 0.0 if walked - steps <= 1e-9 else steps + 1 - walked
            path = path[steps:] if rest == 0.0 else path[steps + 1 :]
        depart = now + math.ceil(rest / speed - 1e-9)
        walking = math.ceil((len(path) - 1) / speed - 1e-9)
        return Trajectory(path[0], path, depart, speed), max(now + 1, depart + walking)

    def _move_start(self, avatar: Avatar) -> tuple[Position, int]:
        """De onde e quando parte um andar novo: daqui e agora, ou, no meio de um passo, do tile em
        que o avatar está entrando, no tick em que chega nele (ADR-0079). Sem isso, trocar o destino
        a cada pedaço de tile (a seta segurada) voltava o avatar para o tile de trás e ele não saía
        do lugar. Um andar que ainda não partiu guarda o tile e o tick dele."""
        origin = self.world.position_of(avatar.avatar_id)
        assert origin is not None
        running = avatar.action
        trajectory = None if running is None else running.trajectory
        if trajectory is None:
            return origin, self.tick
        if trajectory.depart_tick > self.tick:
            return trajectory.path[0], trajectory.depart_tick
        walked = (self.tick - trajectory.depart_tick) * trajectory.tiles_per_tick
        steps = math.floor(walked + 1e-9)
        if walked - steps <= 1e-9 or steps + 1 >= len(trajectory.path):
            return origin, self.tick
        arrives = math.ceil((steps + 1) / trajectory.tiles_per_tick - 1e-9)
        return trajectory.path[steps + 1], trajectory.depart_tick + arrives

    def _near_spot(self, near: Any) -> Position | None:
        """Onde fica o `near` de um move: a entidade no mapa, ou um tile `{x, y}` dentro dele."""
        if isinstance(near, str):
            entity = self.world.entity_map.get(near)
            return None if entity is None else self.world.position_of(entity.entity_id)
        if not isinstance(near, Mapping):
            return None
        raw = cast(Mapping[str, Any], near)
        x, y = raw.get("x"), raw.get("y")
        if not isinstance(x, int) or not isinstance(y, int):
            return None
        spot = Position(x, y)
        return spot if self.definition.grid.in_bounds(spot) else None

    def _complete(self, avatar: Avatar) -> None:
        world = self.world
        action = avatar.action
        assert action is not None
        avatar.action = None
        with world.context(
            action=action,
            cause=action.name,
            caused_by=action.command_id,
            correlation=action.correlation,
        ):
            if action.trajectory is not None:
                world.entity_map[avatar.avatar_id].position = action.trajectory.path[-1]
                cost = self.definition.movement_cost
                tiles = len(action.trajectory.path) - 1
                if cost is not None and cost[1] and tiles > 0:  # andar gasta (ADR-0062)
                    world.change_need(avatar.avatar_id, cost[0], -(cost[1] * tiles))
            spec = self.definition.actions.get(action.name)
            ctx = ActionContext(
                avatar.avatar_id, action.action_id, action.params, world, action.controller
            )
            if isinstance(spec, Rechecked) and spec.recheck(ctx) is not None:
                # Outro avatar desfez a ação no meio (ADR-0072): ela não conclui.
                world.emit_fact(
                    "campsverso.action.failed.v1",
                    {
                        "action_id": action.action_id,
                        "avatar_id": avatar.avatar_id,
                        "action": action.name,
                        "reason": "precondition_lost",
                        "elapsed_ticks": self.tick - action.applied_tick,
                    },
                )
                avatar.add_pending("action_interrupted")
                return
            if spec is not None:
                spec.complete(ctx, world)
            world.emit_fact(
                "campsverso.action.completed.v1",
                {
                    "action_id": action.action_id,
                    "avatar_id": avatar.avatar_id,
                    "action": action.name,
                    "params": action.params,
                    "duration_ticks": self.tick - action.applied_tick,
                },
            )
        avatar.add_pending("action_completed")

    # ------------------------------------------------------------- salto de tempo

    def next_due_tick(self) -> int:
        """Próximo tick em que algo pode acontecer; os ticks antes dele só integram necessidades."""
        now = self.tick
        world = self.world
        if (
            self._queue
            or self._triggered
            or any(a.pending and a.present for a in world.avatar_map.values())
        ):
            return now
        candidates_scheduled = [tick for tick, _ in self._scheduled if tick >= now]
        minutes = (
            {minute for _, minute in self._daily}
            | set(self._phases)
            | set(range(0, 1440, 60))
            | {self.calendar.day_starts_at}  # a virada do dia pode trocar a estação (ADR-0067)
        )
        if self.calendar.is_minute_start(now) and self.calendar.minute_of_day(now) in minutes:
            return now
        candidates = [now + self.calendar.ticks_until(now, minute) for minute in minutes]
        candidates += candidates_scheduled
        candidates += [tick for tick in world.modifier_expiries() if tick >= now]
        for avatar_id, avatar in world.avatar_map.items():
            if avatar.action is not None:  # também a ação à distância de quem está fora (ADR-0106)
                candidates.append(avatar.action.end_tick)
            if not avatar.present:  # fora do mundo, nada mais acontece com ele (ADR-0072)
                continue
            if avatar.wake_tick is not None:
                candidates.append(avatar.wake_tick)
            for threshold in self.definition.thresholds:
                rate = world.rate(avatar_id, threshold.need)
                units = world.needs[avatar_id][threshold.need]
                level = to_units(threshold.value)
                if threshold.direction == "up" and rate > 0 and units < level:
                    candidates.append(now + math.ceil((level - units) / rate) - 1)
                if threshold.direction == "down" and rate < 0 and units > level:
                    candidates.append(now + math.ceil((units - level) / -rate) - 1)
        return max(now, min(candidates))


def _due(system: SystemSpec, minute: int) -> DailyAt | EveryMinutes:
    """O gatilho que venceu neste minuto: o horário fixo, se é um dos dele; senão, o periódico."""
    periodic: EveryMinutes | None = None
    for trigger in system.triggers:
        if isinstance(trigger, DailyAt) and minute in {parse_hhmm(h) for h in trigger.times}:
            return trigger
        if isinstance(trigger, EveryMinutes):
            periodic = trigger
    assert periodic is not None, f"{system.name} não tem gatilho no minuto {minute}"
    return periodic
