"""Montagem do mundo a partir da cadeia de cartuchos (ADR-0031, ADR-0036)."""

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, cast

from campsverso_cartridge_api import (
    ActionSpec,
    AffordanceDef,
    AvatarDef,
    CartridgeManifest,
    ClockDef,
    CommandSpec,
    ControllerRef,
    EventLabelDef,
    ItemDef,
    KindDef,
    MetricDef,
    NeedDef,
    Position,
    RuleImpl,
    SpawnDef,
    SystemSpec,
    ThresholdDef,
    YearDef,
)
from campsverso_contracts import CONTRACT_TYPES
from campsverso_kernel.calendar import month_day
from campsverso_kernel.errors import DefinitionError
from campsverso_kernel.pipeline import DEFAULT_STAGES
from campsverso_kernel.space import GridMap

# O espaço e o tempo (ADR-0038), e a fala (ADR-0078).
KERNEL_ACTIONS = frozenset({"move", "wait", "say"})
# O tipo de um comando do cartucho (ADR-0084): o domínio é o segundo pedaço.
CARTRIDGE_COMMAND = re.compile(r"campsverso\.cmd\.([a-z][a-z0-9_]*)\.[a-z0-9_.]+\.v[0-9]+")
# O nome de uma variante entra no id do mapa (`farm_morada_do_sol-b`), que o contrato limita.
MAP_VARIANT = re.compile(r"[a-z0-9_]{1,16}")


@dataclass(frozen=True)
class MapVariant:
    """Uma variante do mapa (ADR-0070), com o que ela troca além dele (ADR-0107): dados do cartucho
    e o tile por onde entram os avatares que têm um."""

    tiled: Mapping[str, Any]
    data: Mapping[str, Mapping[str, Any]] = field(default_factory=dict[str, Mapping[str, Any]])
    enters_at: Position | None = None


@dataclass(frozen=True)
class WorldDefinition:
    chain: tuple[CartridgeManifest, ...]  # da base para o topo
    clock: ClockDef
    tiles_per_minute: float
    data: Mapping[str, Mapping[str, Any]]
    kinds: Mapping[str, KindDef]
    items: Mapping[str, ItemDef]
    needs: Mapping[str, NeedDef]
    thresholds: tuple[ThresholdDef, ...]
    actions: Mapping[str, ActionSpec]
    systems: Mapping[str, SystemSpec]
    rule_impls: Mapping[str, RuleImpl]
    grid: GridMap
    spawns: Mapping[str, SpawnDef]
    avatars: Mapping[str, AvatarDef]
    initial_items: tuple[tuple[str, str, int], ...]
    stages: tuple[str, ...] = DEFAULT_STAGES
    affordances: tuple[AffordanceDef, ...] = ()  # catálogo de ações para quem joga (ADR-0051)
    metrics: tuple[MetricDef, ...] = ()  # métricas do dia para o operador (ADR-0054)
    labels: tuple[EventLabelDef, ...] = ()  # rótulos da linha do tempo (ADR-0068)
    perception_radius: int | None = None  # None: o mapa inteiro (ADR-0056)
    # O passo de tela (ADR-0079): tiles por segundo na tela, convertidos pela escala do momento;
    # None anda no relógio do mundo (`tiles_per_minute`).
    screen_tiles_per_second: float | None = None
    # A escala até onde vale o passo de tela; acima dela, o andar custa no mundo o que custa nela
    # (o adendo de 5/dez da ADR-0079). None: em qualquer escala.
    screen_max_scale: float | None = None
    # Falar com um avatar interrompe a ação dele, e ele decide de novo (ADR-0080).
    interrupt_on_speech: bool = False
    perception_landmarks: tuple[str, ...] = ()  # vistos além do raio (ADR-0067)
    perception_by_phase: Mapping[str, int] = field(default_factory=dict[str, int])  # ADR-0068
    perception_lights: Mapping[str, int] = field(default_factory=dict[str, int])
    movement_cost: tuple[str, float] | None = None  # (necessidade, pontos por tile) (ADR-0062)
    year: YearDef | None = None  # o ano com estações (ADR-0067); None: sem data do ano
    event_domains: frozenset[str] = frozenset()  # as bibliotecas de mundo em uso (ADR-0069)
    # Os comandos que os cartuchos declaram, pelo tipo (ADR-0084): o que vem de fora do mundo.
    commands: Mapping[str, CommandSpec] = field(default_factory=dict[str, CommandSpec])

    @property
    def top(self) -> CartridgeManifest:
        return self.chain[-1]


def with_default_controllers(
    definition: WorldDefinition, defaults: Mapping[str, ControllerRef]
) -> WorldDefinition:
    """O controlador padrão que o arquivo do mundo escolhe (o M29, o passo 8), no lugar do do
    cartucho: é para ele que o avatar volta ao ser devolvido, e com ele o avatar não conta como
    assumido. Vale no mundo novo e no retomado, que segue o padrão da definição. O tipo precisa
    estar entre os que o avatar aceita."""
    if not defaults:
        return definition
    avatars = dict(definition.avatars)
    for avatar_id, controller in sorted(defaults.items()):
        avatar = avatars.get(avatar_id)
        if avatar is None:
            raise DefinitionError(f"controlador padrão de um avatar inexistente: {avatar_id!r}")
        allowed = avatar.controllers
        if allowed is not None and controller.type not in allowed:
            raise DefinitionError(
                f"{avatar_id!r} não aceita um controlador {controller.type} como padrão: "
                f"{sorted(allowed)}"
            )
        avatars[avatar_id] = replace(avatar, default_controller=controller)
    return replace(definition, avatars=avatars)


def _deep_merge(base: Mapping[str, Any], extra: Mapping[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in extra.items():
        current = merged.get(key)
        if isinstance(current, Mapping) and isinstance(value, Mapping):
            merged[key] = _deep_merge(
                cast(Mapping[str, Any], current), cast(Mapping[str, Any], value)
            )
        else:
            merged[key] = value
    return merged


def _register[T](table: dict[str, T], name: str, value: T, *, override: bool, what: str) -> None:
    if override and name not in table:
        raise DefinitionError(f"override de {what} {name!r}, que não existe nas camadas de baixo")
    if not override and name in table:
        raise DefinitionError(f"{what} {name!r} repetido sem override (ADR-0036)")
    table[name] = value


@dataclass
class DefinitionBuilder:
    """Implementa WorldBuilder. Cada camada contribui; `build` valida o conjunto."""

    stages: tuple[str, ...] = DEFAULT_STAGES
    # Os parâmetros do arquivo do mundo (o M38, ADR-0110): o kernel só os entrega ao cartucho.
    parameters: Mapping[str, Any] = field(default_factory=dict[str, Any])
    clock: ClockDef | None = None
    year: YearDef | None = None
    event_domains: set[str] = field(default_factory=set[str])
    tiles_per_minute: float = 1.0
    screen_tiles_per_second: float | None = None
    screen_max_scale: float | None = None
    interrupt_on_speech: bool = False
    perception_radius: int | None = None
    perception_landmarks: tuple[str, ...] = ()
    perception_by_phase: dict[str, int] = field(default_factory=dict[str, int])
    perception_lights: dict[str, int] = field(default_factory=dict[str, int])
    movement_cost: tuple[str, float] | None = None
    data: dict[str, dict[str, Any]] = field(default_factory=dict[str, dict[str, Any]])
    kinds: dict[str, KindDef] = field(default_factory=dict[str, KindDef])
    items: dict[str, ItemDef] = field(default_factory=dict[str, ItemDef])
    needs: dict[str, NeedDef] = field(default_factory=dict[str, NeedDef])
    thresholds: list[ThresholdDef] = field(default_factory=list[ThresholdDef])
    actions: dict[str, ActionSpec] = field(default_factory=dict[str, ActionSpec])
    affordances: list[AffordanceDef] = field(default_factory=list[AffordanceDef])
    metrics: dict[str, MetricDef] = field(default_factory=dict[str, MetricDef])
    labels: list[EventLabelDef] = field(default_factory=list[EventLabelDef])
    systems: dict[str, SystemSpec] = field(default_factory=dict[str, SystemSpec])
    commands: dict[str, CommandSpec] = field(default_factory=dict[str, CommandSpec])
    rule_impls: dict[str, RuleImpl] = field(default_factory=dict[str, RuleImpl])
    tiled: Mapping[str, Any] | None = None
    map_variants: dict[str, MapVariant] = field(default_factory=dict[str, MapVariant])
    spawns: dict[str, SpawnDef] = field(default_factory=dict[str, SpawnDef])
    avatars: dict[str, AvatarDef] = field(default_factory=dict[str, AvatarDef])
    initial_items: list[tuple[str, str, int]] = field(default_factory=list[tuple[str, str, int]])

    def configure_clock(self, clock: ClockDef) -> None:
        self.clock = clock

    def use_domain(self, domain: str) -> None:
        self.event_domains.add(domain)

    def configure_year(self, year: YearDef) -> None:
        if year.days < len(year.seasons) or not year.seasons:
            raise DefinitionError("o ano precisa de estações e de pelo menos um dia por estação")
        names = [name for name, _ in year.seasons]
        if len(set(names)) != len(names):
            raise DefinitionError(f"estação repetida no ano: {names}")
        for when in (year.start, *(start for _, start in year.seasons)):
            try:
                month_day(when)
            except ValueError as error:
                raise DefinitionError(f"data do ano inválida: {when!r}") from error
        self.year = year

    def set_tiles_per_minute(self, speed: float) -> None:
        if speed <= 0:
            raise DefinitionError("a velocidade precisa ser positiva")
        self.tiles_per_minute = speed

    def set_screen_tiles_per_second(self, speed: float, *, max_scale: float | None = None) -> None:
        if not math.isfinite(speed) or speed <= 0:
            raise DefinitionError("o passo de tela precisa ser positivo e finito")
        if max_scale is not None and (not math.isfinite(max_scale) or max_scale <= 0):
            raise DefinitionError("a escala máxima do passo de tela precisa ser positiva e finita")
        self.screen_tiles_per_second = speed
        self.screen_max_scale = max_scale

    def set_interrupt_on_speech(self, interrupts: bool) -> None:
        self.interrupt_on_speech = interrupts

    def set_perception_light(self, by_phase: Mapping[str, int], lights: Mapping[str, int]) -> None:
        if any(r < 0 for r in [*by_phase.values(), *lights.values()]):
            raise DefinitionError("raio negativo na percepção")
        self.perception_by_phase = dict(sorted(by_phase.items()))
        self.perception_lights = dict(sorted(lights.items()))

    def set_perception_landmarks(self, kinds: tuple[str, ...]) -> None:
        self.perception_landmarks = tuple(sorted(set(kinds)))

    def set_perception_radius(self, radius: int | None) -> None:
        if radius is not None and radius < 0:
            raise DefinitionError("o raio de percepção não pode ser negativo")
        self.perception_radius = radius

    def set_movement_cost(self, need: str, points_per_tile: float) -> None:
        if points_per_tile < 0:
            raise DefinitionError("o custo de andar não pode ser negativo")
        self.movement_cost = (need, points_per_tile)

    def merge_data(self, namespace: str, data: Mapping[str, Any]) -> None:
        self.data[namespace] = _deep_merge(self.data.get(namespace, {}), data)

    def define_kind(self, kind: KindDef, *, override: bool = False) -> None:
        _register(self.kinds, kind.kind, kind, override=override, what="tipo de entidade")

    def define_item(self, item: ItemDef, *, override: bool = False) -> None:
        _register(self.items, item.item_id, item, override=override, what="item")

    def define_need(self, need: NeedDef, *, override: bool = False) -> None:
        _register(self.needs, need.need, need, override=override, what="necessidade")

    def add_threshold(self, threshold: ThresholdDef) -> None:
        self.thresholds.append(threshold)

    def add_action(self, spec: ActionSpec, *, override: bool = False) -> None:
        if spec.name in KERNEL_ACTIONS:
            raise DefinitionError(f"a ação {spec.name!r} é do kernel (ADR-0038)")
        _register(self.actions, spec.name, spec, override=override, what="ação")

    def add_system(self, spec: SystemSpec, *, override: bool = False) -> None:
        _register(self.systems, spec.name, spec, override=override, what="sistema")

    def add_command(self, spec: CommandSpec) -> None:
        _register(self.commands, spec.type, spec, override=False, what="comando")

    def add_rule_impl(self, impl: RuleImpl, *, override: bool = False) -> None:
        _register(
            self.rule_impls, impl.name, impl, override=override, what="implementação de regra"
        )

    def add_affordance(self, affordance: AffordanceDef, *, replace: bool = False) -> None:
        if replace:
            self.affordances = [a for a in self.affordances if a.action != affordance.action]
        self.affordances.append(affordance)

    def add_metric(self, metric: MetricDef, *, override: bool = False) -> None:
        _register(self.metrics, metric.id, metric, override=override, what="métrica")

    def add_label(self, label: EventLabelDef, *, replace: bool = False) -> None:
        if replace:
            key = (label.event, dict(label.where))
            self.labels = [x for x in self.labels if (x.event, dict(x.where)) != key]
        self.labels.append(label)

    def set_map(self, tiled: Mapping[str, Any]) -> None:
        self.tiled = tiled

    def add_map_variant(
        self,
        name: str,
        tiled: Mapping[str, Any],
        *,
        data: Mapping[str, Mapping[str, Any]] | None = None,
        enters_at: Position | None = None,
    ) -> None:
        if not MAP_VARIANT.fullmatch(name):
            raise DefinitionError(f"nome de variante do mapa inválido: {name!r}")
        self.map_variants[name] = MapVariant(tiled, data or {}, enters_at)

    def spawn(self, entity: SpawnDef, *, override: bool = False) -> None:
        _register(self.spawns, entity.entity_id, entity, override=override, what="entidade")

    def add_avatar(self, avatar: AvatarDef, *, override: bool = False) -> None:
        allowed = avatar.controllers
        if allowed is not None and avatar.default_controller.type not in allowed:
            raise DefinitionError(
                f"o controlador padrão de {avatar.entity_id!r} ({avatar.default_controller.type}) "
                f"não está entre os aceitos: {sorted(allowed)}"
            )
        if avatar.enters_at is not None and avatar.present:
            raise DefinitionError(
                f"{avatar.entity_id!r} entra pela porta ao ser assumido: precisa de present=False"
            )
        _register(self.avatars, avatar.entity_id, avatar, override=override, what="avatar")

    def add_items(self, container_id: str, item: str, qty: int) -> None:
        self.initial_items.append((container_id, item, qty))

    def _metrics(self) -> tuple[MetricDef, ...]:
        """Cada métrica cita o que existe: um evento dos contratos, uma necessidade, um item."""
        for metric in self.metrics.values():
            problem = None
            if metric.kind == "count" and metric.event not in CONTRACT_TYPES:
                problem = f"o evento {metric.event!r} não está nos contratos"
            elif metric.kind == "count" and metric.by_attribute and not metric.by_field:
                problem = "agrupar por atributo exige o campo com o id da entidade"
            elif metric.kind == "max_need" and metric.need not in self.needs:
                problem = f"a necessidade {metric.need!r} não existe"
            elif metric.kind == "item" and metric.item not in self.items:
                problem = f"o item {metric.item!r} não existe"
            if problem is not None:
                raise DefinitionError(f"métrica {metric.id!r}: {problem}")
        return tuple(self.metrics.values())

    def _labels(self) -> tuple[EventLabelDef, ...]:
        for label in self.labels:
            if label.event not in CONTRACT_TYPES:
                raise DefinitionError(f"rótulo: o evento {label.event!r} não está nos contratos")
        return tuple(self.labels)

    def _affordances(self) -> tuple[AffordanceDef, ...]:
        for affordance in self.affordances:
            if affordance.action not in self.actions and affordance.action not in KERNEL_ACTIONS:
                raise DefinitionError(
                    f"o catálogo cita a ação {affordance.action!r}, que não existe"
                )
        return tuple(self.affordances)

    def build(
        self, chain: Sequence[CartridgeManifest], map_variant: str | None = None
    ) -> WorldDefinition:
        """`map_variant` troca o mapa pela variante com esse nome (ADR-0070)."""
        if self.clock is None:
            raise DefinitionError("nenhuma camada configurou o relógio")
        tiled, map_id = self.tiled, chain[-1].id
        if map_variant is not None:
            if map_variant not in self.map_variants:
                known = ", ".join(sorted(self.map_variants)) or "nenhuma"
                raise DefinitionError(
                    f"o cartucho {map_id!r} não tem a variante de mapa {map_variant!r} ({known})"
                )
            variant, map_id = self.map_variants[map_variant], f"{map_id}-{map_variant}"
            tiled = variant.tiled
            for namespace, changes in variant.data.items():
                self.merge_data(namespace, changes)
            if variant.enters_at is not None:
                self.avatars = {
                    avatar_id: replace(avatar, enters_at=variant.enters_at)
                    if avatar.enters_at is not None
                    else avatar
                    for avatar_id, avatar in self.avatars.items()
                }
        if tiled is None:
            raise DefinitionError("nenhuma camada definiu o mapa")
        grid = GridMap.from_tiled(tiled, map_id)
        for obj in grid.objects:  # objetos nomeados do mapa viram entidades
            self.spawn(
                SpawnDef(
                    entity_id=obj.name,
                    kind=obj.kind,
                    position=obj.position,
                    blocking=bool(obj.properties.get("blocking", False)),
                    display_name=cast(str | None, obj.properties.get("display_name")),
                    # As outras propriedades viram atributos visíveis (o `group` dos canteiros).
                    attributes={
                        k: v
                        for k, v in sorted(obj.properties.items())
                        if k not in ("blocking", "display_name")
                    },
                )
            )
        self._validate(grid)
        self._check_commands(chain)
        return WorldDefinition(
            chain=tuple(chain),
            clock=self.clock,
            year=self.year,
            event_domains=frozenset(self.event_domains),
            tiles_per_minute=self.tiles_per_minute,
            screen_tiles_per_second=self.screen_tiles_per_second,
            screen_max_scale=self.screen_max_scale,
            interrupt_on_speech=self.interrupt_on_speech,
            data=dict(self.data),
            kinds=dict(self.kinds),
            items=dict(self.items),
            needs=dict(self.needs),
            thresholds=tuple(self.thresholds),
            actions=dict(self.actions),
            affordances=self._affordances(),
            metrics=self._metrics(),
            labels=self._labels(),
            systems=dict(self.systems),
            commands=dict(self.commands),
            rule_impls=dict(self.rule_impls),
            grid=grid,
            spawns=dict(sorted(self.spawns.items())),
            avatars=dict(sorted(self.avatars.items())),
            initial_items=tuple(self.initial_items),
            stages=self.stages,
            perception_radius=self.perception_radius,
            perception_landmarks=self.perception_landmarks,
            perception_by_phase=dict(self.perception_by_phase),
            perception_lights=dict(self.perception_lights),
            movement_cost=self.movement_cost,
        )

    def _check_commands(self, chain: Sequence[CartridgeManifest]) -> None:
        """Um comando do cartucho é do domínio de um cartucho da cadeia, ou de uma biblioteca que
        ele usa, e está declarado em `contracts/` como comando (ADR-0084)."""
        domains = {m.id for m in chain} | self.event_domains
        problems: list[str] = []
        for command_type in sorted(self.commands):
            match = CARTRIDGE_COMMAND.fullmatch(command_type)
            info = CONTRACT_TYPES.get(command_type)
            if match is None or match.group(1) not in domains:
                problems.append(f"{command_type}: o domínio precisa ser um cartucho da cadeia")
            elif info is None or info.kind != "command":
                problems.append(f"{command_type}: não é um comando declarado em contracts/")
        if problems:
            raise DefinitionError("; ".join(problems))

    def _validate(self, grid: GridMap) -> None:
        if self.movement_cost is not None and self.movement_cost[0] not in self.needs:
            raise DefinitionError(
                f"custo de andar numa necessidade indefinida: {self.movement_cost[0]}"
            )
        """Junta todos os problemas e falha uma vez só, com a lista completa."""
        problems: list[str] = []
        for spawn in self.spawns.values():
            if spawn.kind not in self.kinds:
                problems.append(f"entidade {spawn.entity_id}: tipo {spawn.kind!r} indefinido")
            avatar = self.avatars.get(spawn.entity_id)
            if avatar is not None and not avatar.present:  # fora do mundo (ADR-0072)
                if spawn.position is not None or spawn.container_id is not None:
                    problems.append(f"avatar {spawn.entity_id} fora do mundo não tem posição")
            elif (spawn.position is None) == (spawn.container_id is None):
                problems.append(f"entidade {spawn.entity_id}: precisa de posição ou de contêiner")
            if spawn.position is not None and not grid.in_bounds(spawn.position):
                problems.append(f"entidade {spawn.entity_id} fora do mapa")
        problems.extend(
            f"avatar {avatar} não está entre as entidades"
            for avatar in self.avatars
            if avatar not in self.spawns
        )
        for avatar in sorted(self.avatars.values(), key=lambda a: a.entity_id):
            for kind, actions in sorted((avatar.traits.permissions or {}).items()):
                if kind not in ("human", "llm", "script"):  # o replay pode a união (ADR-0105)
                    problems.append(f"avatar {avatar.entity_id}: permissões do tipo {kind!r}")
                problems.extend(
                    f"avatar {avatar.entity_id}: permissão de {kind} numa ação indefinida: {a}"
                    for a in sorted(actions)
                    if a != "*" and a not in self.actions
                )
        for container, item, qty in self.initial_items:
            if container not in self.spawns:
                problems.append(f"contêiner {container!r} inexistente")
            if item not in self.items:
                problems.append(f"item {item!r} indefinido")
            if qty <= 0:
                problems.append(f"quantidade inicial de {item} precisa ser positiva")
        problems.extend(
            f"limiar de necessidade indefinida: {t.need}"
            for t in self.thresholds
            if t.need not in self.needs
        )
        problems.extend(
            f"sistema {s.name}: etapa {s.stage!r} desconhecida"
            for s in self.systems.values()
            if s.stage not in self.stages
        )
        if problems:
            raise DefinitionError("; ".join(problems))
