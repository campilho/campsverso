"""Projeção do mundo, montada só com eventos `world` e `agent` publicados (ADR-0028, ADR-0050).

Nada aqui conhece fazendas: o estado é o modelo de mundo do kernel (ADR-0025), e o que é da fazenda
chega como atributo. Também não há nada de desenho: posições são tiles, trajetos são ticks.
Pontos de crescimento e regras ocultas nunca chegam a esta projeção, porque o kernel não os publica
fora de `internal`, e quem a usa (percepção, gateway) não aplica eventos `internal` (princípio 5).
"""

import math
from collections.abc import Callable, Mapping
from typing import Any, cast

NOTES_KEPT = 20  # anotações do caderno que a tela guarda (ADR-0060)
BELIEFS_KEPT = 50
UNKNOWN_PHASE = "desconhecida"
METRIC_DAYS = 8  # hoje e os 7 anteriores (ADR-0054)
SESSION_STEPS_KEPT = 50  # os últimos passos da sessão de um dev que a tela mostra (ADR-0089)
# Do stream observer, o que entra na projeção: o caderno (ADR-0060), o custo das chamadas de
# modelo com os avisos do orçamento (ADR-0074) e a oficina do dev (ADR-0080). O resto só vai para a
# linha do tempo.
OBSERVER_PROJECTED = (
    "campsverso.memory.",
    "campsverso.llm.call.completed.",
    "campsverso.ops.budget.",
    "campsverso.workshop.",
)


# O começo da sessão: o v2 leva o passo em milissegundos, num tick menor que o segundo (ADR-0081).
SESSION_STARTED = (
    "campsverso.world.session.started.v1",
    "campsverso.world.session.started.v2",
)


def session_tick_ms(session: Mapping[str, Any]) -> int:
    """O passo em milissegundos de um `session.started` (v1 ou v2) ou da sessão projetada; sem
    nenhum dos dois, o minuto da fazenda."""
    if session.get("tick_ms") is not None:
        return int(session["tick_ms"])
    return int(session.get("tick_seconds") or 60) * 1000


def _lookup(data: Mapping[str, Any], path: str) -> Any:
    """Um campo do evento por caminho com ponto (`params.target`); ausente vira None."""
    node: Any = data
    for key in path.split("."):
        if not isinstance(node, Mapping):
            return None
        node = cast(Mapping[str, Any], node).get(key)
    return node


def _position(raw: Any) -> dict[str, int]:
    return {"x": int(raw["x"]), "y": int(raw["y"])}


def path_from(
    origin: Mapping[str, int], waypoints: list[Mapping[str, int]]
) -> list[dict[str, int]]:
    """Refaz o trajeto tile a tile a partir das esquinas (D1): segmentos retos em 4 direções.

    Um segmento torto, que o kernel não publica, vira um L (primeiro em x, depois em y): o passo
    em diagonal de antes passava da esquina e o laço não acabava (o mesmo conserto da tela, M23).
    """
    path = [_position(origin)]
    for corner in waypoints:
        x, y = path[-1]["x"], path[-1]["y"]
        while x != corner["x"]:
            x += 1 if corner["x"] > x else -1
            path.append({"x": x, "y": y})
        while y != corner["y"]:
            y += 1 if corner["y"] > y else -1
            path.append({"x": x, "y": y})
    return path


class Projection:
    """O mundo como se vê de fora, por mundo. Serializável em JSON; chaves desconhecidas ficam de
    fora, para que um serviço guarde as suas junto (a percepção guarda o `seq` das fotos)."""

    def __init__(self, state: Mapping[str, Any] | None = None) -> None:
        raw: Mapping[str, Any] = state or {}
        self.last_seq: dict[str, int] = dict(raw.get("last_seq", {}))  # por stream lido
        self.cartridge: str | None = raw.get("cartridge")
        self.tick: int = int(raw.get("tick", 0))
        self.simtime: str | None = raw.get("simtime")
        self.day: int = int(raw.get("day", 1))
        self.phase: str = str(raw.get("phase", UNKNOWN_PHASE))
        # A data e a estação do ano acelerado (ADR-0067), da última mudança de fase; None sem ano.
        self.date: str | None = raw.get("date")
        self.season: str | None = raw.get("season")
        self.weather: dict[str, str] = dict(raw.get("weather", {}))  # dia -> condição
        self.forecasts: set[str] = set(raw.get("forecasts", []))  # os dias que vieram de previsão
        self.entities: dict[str, dict[str, Any]] = {
            k: dict(v) for k, v in raw.get("entities", {}).items()
        }
        self.containers: dict[str, dict[str, int]] = {
            k: dict(v) for k, v in raw.get("containers", {}).items()
        }
        # Os lotes com validade (ADR-0062): contêiner -> item -> dia em que vence -> qty. Só os
        # eventos de item que trazem `expires_day` entram aqui; a contagem fica em `containers`.
        self.lots: dict[str, dict[str, dict[str, int]]] = {
            c: {item: dict(days) for item, days in by_item.items()}
            for c, by_item in raw.get("lots", {}).items()
        }
        self.motion: dict[str, dict[str, Any]] = dict(raw.get("motion", {}))
        self.actions: dict[str, dict[str, Any]] = dict(raw.get("actions", {}))
        self.needs: dict[str, dict[str, float]] = {
            k: dict(v) for k, v in raw.get("needs", {}).items()
        }
        self.asleep: dict[str, bool] = dict(raw.get("asleep", {}))
        self.sleep: dict[str, dict[str, Any]] = {  # início, fim previsto e cama (ADR-0052)
            k: dict(v) for k, v in raw.get("sleep", {}).items()
        }
        self.session: dict[str, Any] | None = raw.get("session")  # do session.started
        self.clock: dict[str, Any] = dict(raw.get("clock", {}))  # mode, scale, paused
        self.controllers: dict[str, dict[str, str]] = {
            k: dict(v) for k, v in raw.get("controllers", {}).items()
        }
        self.decisions: dict[str, dict[str, Any]] = {  # último pedido de decisão por avatar
            k: dict(v) for k, v in raw.get("decisions", {}).items()
        }
        # A porta de quem foi chamado de fora do mundo (ADR-0106): o lugar de onde ele decide.
        self.doors: dict[str, dict[str, int]] = {
            k: dict(v) for k, v in raw.get("doors", {}).items()
        }
        self.metrics: dict[str, dict[str, Any]] = {  # dia -> id -> valor (ADR-0054)
            k: dict(v) for k, v in raw.get("metrics", {}).items()
        }
        # O pico de cada necessidade por dia, com ou sem catálogo: a fome chega pelo stream
        # agent, que pode passar na frente do session.started (stream world). O máximo não
        # depende da ordem.
        self.peaks: dict[str, dict[str, float]] = {
            k: dict(v) for k, v in raw.get("peaks", {}).items()
        }
        # O caderno de cada avatar (ADR-0060): crenças, anotações e a última reflexão, dos
        # eventos memory.* (observer). Só quem lê o stream observer o preenche (o gateway).
        self.memory: dict[str, dict[str, Any]] = {
            k: dict(v) for k, v in raw.get("memory", {}).items()
        }
        # O custo das mentes e o último aviso do orçamento (ADR-0074), dos eventos llm.call.* e
        # ops.budget.* (observer): também só o gateway o preenche.
        self.costs: dict[str, Any] = dict(raw.get("costs", {}))
        # A oficina (ADR-0080), dos eventos workshop.* (observer): o último passo de cada dev, que
        # acende o monitor da mesa, a última chamada de cada robô, que o anima na bancada, e a
        # sessão de cada dev, com os últimos passos e o custo, que a tela mostra (ADR-0089).
        self.workshop: dict[str, dict[str, dict[str, Any]]] = {
            k: {kk: dict(vv) for kk, vv in v.items()} for k, v in raw.get("workshop", {}).items()
        }
        self._event_tick = self.tick  # o tick do evento sendo aplicado

    def export(self) -> dict[str, Any]:
        return {
            "last_seq": self.last_seq,
            "cartridge": self.cartridge,
            "tick": self.tick,
            "simtime": self.simtime,
            "day": self.day,
            "phase": self.phase,
            "date": self.date,
            "season": self.season,
            "weather": self.weather,
            "forecasts": sorted(self.forecasts, key=int),
            "entities": self.entities,
            "containers": self.containers,
            "lots": self.lots,
            "motion": self.motion,
            "actions": self.actions,
            "needs": self.needs,
            "asleep": self.asleep,
            "sleep": self.sleep,
            "session": self.session,
            "clock": self.clock,
            "memory": self.memory,
            "costs": self.costs,
            "workshop": self.workshop,
            "controllers": self.controllers,
            "decisions": self.decisions,
            "doors": self.doors,
            "metrics": self.metrics,
            "peaks": self.peaks,
        }

    # ------------------------------------------------------------- eventos

    def seen(self, stream: str, envelope: Mapping[str, Any]) -> bool:
        """Já aplicado? Cada stream chega em ordem de seq; uma reentrega fica para trás."""
        return int(envelope["seq"]) <= self.last_seq.get(stream, -1)

    def apply(self, stream: str, envelope: Mapping[str, Any]) -> None:
        self.last_seq[stream] = int(envelope["seq"])
        self.cartridge = str(envelope.get("cartridge") or self.cartridge)
        tick = envelope.get("tick")
        # O tick do próprio evento: `self.tick` é o maior já visto, e world e agent chegam por
        # streams diferentes, sem ordem garantida entre eles.
        self._event_tick = tick if isinstance(tick, int) else self.tick
        if isinstance(tick, int) and tick >= self.tick:
            self.tick, self.simtime = tick, cast(str | None, envelope.get("simtime"))
        name = str(envelope["type"]).removeprefix("campsverso.").rsplit(".", 1)[0]
        if name.startswith("workshop."):
            # O fato da oficina vale a partir do mundo que já se viu (29/nov): o runner carimba
            # todos os fatos de uma sessão com o tick da decisão, e não lê percepções enquanto ela
            # roda. A 72x, o "passou" de um robô que levou 24 s chegava com meia hora de idade, já
            # vencido na tela.
            self._event_tick = max(self._event_tick, self.tick)
        data = cast(Mapping[str, Any], envelope["data"])
        if str(envelope["type"]) in SESSION_STARTED:
            self._on_world_session_started(data)  # o catálogo precisa estar lá antes de contar
            for day in list(self.peaks):
                self._show_peaks(day)
        else:
            self._count(str(envelope["type"]), data)  # antes: o grupo é o da entidade agora
            self._peak(str(envelope["type"]), data)
        handler = getattr(self, "_on_" + name.replace(".", "_"), None)
        if handler is not None and name != "world.session.started":
            handler(data)
        if stream == "world":  # itens só mudam por eventos world, que chegam em ordem
            self._sample()

    def _on_world_entity_spawned(self, data: Mapping[str, Any]) -> None:
        entity: dict[str, Any] = {
            "kind": data["kind"],
            "attributes": dict(data.get("attributes") or {}),
        }
        if data.get("position") is not None:
            entity["position"] = _position(data["position"])
        if data.get("container_id") is not None:
            entity["container_id"] = data["container_id"]
        if data.get("display_name") is not None:
            entity["display_name"] = data["display_name"]
        self.entities[str(data["entity_id"])] = entity

    def _on_world_entity_stored(self, data: Mapping[str, Any]) -> None:
        """A entidade foi guardada noutro contêiner (ADR-0062): sai do mapa."""
        entity = self.entities.get(str(data["entity_id"]))
        if entity is None:
            return
        entity["container_id"] = data["to_container"]
        entity.pop("position", None)
        self.motion.pop(str(data["entity_id"]), None)

    def _on_world_entity_despawned(self, data: Mapping[str, Any]) -> None:
        """A entidade saiu do mundo (ADR-0067): some da projeção e do movimento."""
        self.entities.pop(str(data["entity_id"]), None)
        self.motion.pop(str(data["entity_id"]), None)

    def _on_world_entity_state_changed(self, data: Mapping[str, Any]) -> None:
        entity = self.entities.get(str(data["entity_id"]))
        if entity is not None:
            entity["attributes"].update(data["changes"])

    def _on_world_entity_moved(self, data: Mapping[str, Any]) -> None:
        entity_id = str(data["entity_id"])
        path = path_from(data["origin"], list(data["waypoints"]))
        motion: dict[str, Any] = {
            "path": path,
            "depart_tick": int(data["depart_tick"]),
            "tiles_per_tick": float(data["tiles_per_tick"]),
        }
        if data.get("action_id") is not None:
            # A tela distingue dois trajetos que saem no mesmo tick (ADR-0078).
            motion["action_id"] = str(data["action_id"])
        self.motion[entity_id] = motion
        if entity_id in self.entities:
            self.entities[entity_id]["position"] = path[-1]  # onde vai estar ao chegar

    def _on_world_entity_move_interrupted(self, data: Mapping[str, Any]) -> None:
        entity_id = str(data["entity_id"])
        self.motion.pop(entity_id, None)
        if entity_id in self.entities:
            self.entities[entity_id]["position"] = _position(data["position"])

    def _add(self, container: str, item: str, qty: int) -> None:
        stock = self.containers.setdefault(container, {})
        stock[item] = stock.get(item, 0) + qty
        if stock[item] <= 0:
            del stock[item]

    def _add_lot(self, container: str, item: str, data: Mapping[str, Any], qty: int) -> None:
        if "expires_day" not in data:
            return
        day = str(int(data["expires_day"]))
        days = self.lots.setdefault(container, {}).setdefault(item, {})
        days[day] = days.get(day, 0) + qty
        if days[day] <= 0:
            del days[day]
        if not days:
            del self.lots[container][item]
        if not self.lots[container]:
            del self.lots[container]

    def expires_in(self, container: str, item: str) -> int | None:
        """Dias até o lote mais antigo do item vencer, pela validade nominal; None sem lotes."""
        days = self.lots.get(container, {}).get(item)
        if not days:
            return None
        return min(int(day) for day in days) - self.day

    def stack(self, container: str, item: str, qty: int) -> dict[str, Any]:
        """Um `item_stack` do contrato, com a validade quando o item a tem."""
        entry: dict[str, Any] = {"item": item, "qty": qty}
        expires = self.expires_in(container, item)
        if expires is not None:
            entry["expires_in_days"] = expires
        return entry

    def _on_world_item_created(self, data: Mapping[str, Any]) -> None:
        container, item, qty = str(data["container_id"]), str(data["item"]), int(data["qty"])
        self._add(container, item, qty)
        self._add_lot(container, item, data, qty)

    def _on_world_item_transferred(self, data: Mapping[str, Any]) -> None:
        item, qty = str(data["item"]), int(data["qty"])
        source, target = str(data["from_container"]), str(data["to_container"])
        self._add(source, item, -qty)
        self._add(target, item, qty)
        self._add_lot(source, item, data, -qty)
        self._add_lot(target, item, data, qty)

    def _on_world_item_consumed(self, data: Mapping[str, Any]) -> None:
        container, item, qty = str(data["container_id"]), str(data["item"]), int(data["qty"])
        self._add(container, item, -qty)
        self._add_lot(container, item, data, -qty)

    def _on_world_weather_changed(self, data: Mapping[str, Any]) -> None:
        day = str(data["day"])
        self.weather[day] = str(data["condition"])
        if data.get("forecast"):  # a previsão da véspera (ADR-0069)
            self.forecasts.add(day)
        else:
            self.forecasts.discard(day)

    def _on_world_clock_phase_changed(self, data: Mapping[str, Any]) -> None:
        self.phase, self.day = str(data["phase"]), int(data["day"])
        self.date, self.season = data.get("date"), data.get("season")

    def _on_action_accepted(self, data: Mapping[str, Any]) -> None:
        action: dict[str, Any] = {
            "action_id": data["action_id"],
            "action": data["action"],
            "params": dict(data.get("params") or {}),
            "applied_tick": int(data["applied_tick"]),
            "end_tick": int(data["applied_tick"]) + int(data["duration_ticks"]),
        }
        if "interrupt" in data:  # ADR-0052; ausente nos arquivos antigos
            action["interrupt"] = data["interrupt"]
        if data.get("intent"):  # ADR-0059; o script e o humano nem sempre declaram
            action["intent"] = str(data["intent"])
        self.actions[str(data["avatar_id"])] = action

    def _finish(self, data: Mapping[str, Any]) -> None:
        avatar_id = str(data["avatar_id"])
        current = self.actions.get(avatar_id)
        if current is not None and current["action_id"] == data["action_id"]:
            del self.actions[avatar_id]
            self.motion.pop(avatar_id, None)

    _on_action_completed = _finish
    _on_action_failed = _finish

    def _on_avatar_sleep_started(self, data: Mapping[str, Any]) -> None:
        avatar_id = str(data["avatar_id"])
        self.asleep[avatar_id] = True
        if "wake_at_tick" in data:  # só na v2
            self.sleep[avatar_id] = {
                "since_tick": self._event_tick,
                "wake_at_tick": int(data["wake_at_tick"]),
            }
            if data.get("bed_id") is not None:
                self.sleep[avatar_id]["bed_id"] = str(data["bed_id"])

    def _on_avatar_sleep_ended(self, data: Mapping[str, Any]) -> None:
        avatar_id = str(data["avatar_id"])
        self.asleep[avatar_id] = False
        self.sleep.pop(avatar_id, None)

    def _on_world_need_changed(self, data: Mapping[str, Any]) -> None:
        self.needs.setdefault(str(data["avatar_id"]), {})[str(data["need"])] = float(data["value"])

    def _on_avatar_decision_requested(self, data: Mapping[str, Any]) -> None:
        avatar_id = str(data["avatar_id"])
        self.needs[avatar_id] = {k: float(v) for k, v in data["needs"].items()}
        entity = self.entities.get(avatar_id)
        if entity is not None and entity.get("position") is None:
            # Quem está fora do mundo decide da porta (ADR-0106) e continua fora do mapa.
            self.doors[avatar_id] = _position(data["position"])
        elif entity is not None:
            entity["position"] = _position(data["position"])
        self.controllers[avatar_id] = dict(data["controller"])
        self.decisions[avatar_id] = {"reason": data["reason"], "tick": self._event_tick}

    def _on_avatar_possessed(self, data: Mapping[str, Any]) -> None:
        self.controllers[str(data["avatar_id"])] = dict(data["controller"])

    _on_avatar_released = _on_avatar_possessed

    def _on_avatar_entered(self, data: Mapping[str, Any]) -> None:
        """O avatar de fora entrou no mundo (ADR-0072): ganha a posição."""
        entity = self.entities.get(str(data["avatar_id"]))
        if entity is not None:
            entity["position"] = _position(data["position"])

    def _on_avatar_left(self, data: Mapping[str, Any]) -> None:
        """O avatar saiu do mundo (ADR-0072): some do mapa, e o movimento para."""
        avatar_id = str(data["avatar_id"])
        entity = self.entities.get(avatar_id)
        if entity is not None:
            entity.pop("position", None)
        self.motion.pop(avatar_id, None)

    # ------------------------------------------------------------- sessão e relógio

    def _on_world_session_started(self, data: Mapping[str, Any]) -> None:
        tick_ms = session_tick_ms(data)
        self.session = {"cartridge_version": data["cartridge_version"], "tick_ms": tick_ms}
        if tick_ms % 1000 == 0:
            self.session["tick_seconds"] = tick_ms // 1000  # o de sempre, para a tela antiga
        if data.get("screen_tiles_per_second") is not None:
            self.session["screen_tiles_per_second"] = float(data["screen_tiles_per_second"])
        if data.get("map") is not None:
            self.session["map"] = dict(data["map"])
        if data.get("affordances"):
            self.session["affordances"] = [dict(a) for a in data["affordances"]]  # ADR-0051
        if data.get("metrics"):
            self.session["metrics"] = [dict(m) for m in data["metrics"]]  # ADR-0054
        if data.get("labels"):
            self.session["labels"] = [dict(x) for x in data["labels"]]  # ADR-0068
        if data.get("items"):  # o peso de cada item, para desenhar o baú (M21)
            self.session["items"] = {str(k): dict(v) for k, v in data["items"].items()}
        # ADR-0056. O estado não carrega null: o raio nulo (o mapa inteiro) é ausência.
        perception = cast(Mapping[str, Any], data.get("perception") or {})
        radius = perception.get("radius")
        if radius is not None:
            config: dict[str, Any] = {"radius": int(radius)}
            if perception.get("landmarks"):  # as construções vistas além do raio (ADR-0067)
                config["landmarks"] = [str(k) for k in cast(list[Any], perception["landmarks"])]
            for key in ("by_phase", "lights"):  # a noite e a lanterna (ADR-0068)
                if perception.get(key):
                    config[key] = {
                        str(k): int(v) for k, v in cast(Mapping[str, Any], perception[key]).items()
                    }
            self.session["perception"] = config
        self.clock = {
            "mode": data["mode"],
            "scale": float(data["scale"]),
            "paused": bool(data["paused"]),
        }

    def _on_world_clock_paused(self, data: Mapping[str, Any]) -> None:
        self.clock["paused"] = True

    def _on_world_clock_resumed(self, data: Mapping[str, Any]) -> None:
        self.clock["paused"] = False

    def _on_world_clock_mode_changed(self, data: Mapping[str, Any]) -> None:
        self.clock["mode"] = data["mode"]

    def _on_world_clock_scale_changed(self, data: Mapping[str, Any]) -> None:
        self.clock["scale"] = float(data["scale"])

    # ------------------------------------------------------------- consultas

    def position_at(self, entity_id: str, tick: int) -> dict[str, int] | None:
        motion = self.motion.get(entity_id)
        if motion is None:
            return self.entities.get(entity_id, {}).get("position")
        path = cast(list[dict[str, int]], motion["path"])
        steps = math.floor((tick - motion["depart_tick"]) * motion["tiles_per_tick"] + 1e-9)
        return path[max(0, min(len(path) - 1, steps))]

    # ------------------------------------------------------------- o que um avatar vê

    def radius(self, avatar_id: str | None = None) -> int | None:
        """O raio da hora (ADR-0068): o da fase, se o cartucho declarou, ou o de sempre; um item de
        luz no inventário do avatar garante o raio dele. A ficha do avatar (ADR-0072) multiplica o
        raio (`vision`), e quem enxerga à noite (`night_vision`) usa o raio de sempre em qualquer
        fase. None é o mapa inteiro."""
        perception = cast(Mapping[str, Any], (self.session or {}).get("perception") or {})
        value = perception.get("radius")
        if not isinstance(value, int):
            return None
        traits = cast(
            Mapping[str, Any], self.entities.get(avatar_id or "", {}).get("attributes") or {}
        )
        by_phase = cast(Mapping[str, int], perception.get("by_phase") or {})
        radius = value if traits.get("night_vision") else int(by_phase.get(self.phase, value))
        vision = traits.get("vision")
        if isinstance(vision, int | float) and vision != 1:
            radius = round(radius * float(vision))
        lights = cast(Mapping[str, int], perception.get("lights") or {})
        held = self.containers.get(avatar_id or "", {})
        return max([radius, *(int(r) for item, r in lights.items() if held.get(item, 0) > 0)])

    def other_avatar(self, entity_id: str | None, avatar_id: str) -> bool:
        """Outro avatar (ADR-0072): o inventário dele, e o que ele guarda, não aparecem."""
        return (
            entity_id is not None
            and entity_id != avatar_id
            and self.entities.get(entity_id, {}).get("kind") == "avatar"
        )

    def landmarks(self) -> frozenset[str]:
        """Os tipos que se veem além do raio (ADR-0067): as construções fixas da fazenda."""
        perception = cast(Mapping[str, Any], (self.session or {}).get("perception") or {})
        return frozenset(str(k) for k in cast(list[Any], perception.get("landmarks") or []))

    def seer(self, avatar_id: str, tick: int) -> Callable[[str], bool]:
        """O que o avatar vê no tick (a percepção e a visão do jogador; ADR-0072): dentro do raio,
        pela posição ou pela do contêiner que guarda a coisa; o próprio avatar e o que não tem
        lugar conhecido entram sempre; as construções fixas, de longe; o avatar fora do mundo e o
        que outro avatar carrega, nunca."""
        radius = self.radius(avatar_id)
        landmarks = self.landmarks()
        center = self.position_at(avatar_id, tick)

        def sees(entity_id: str) -> bool:
            if entity_id == avatar_id:
                return True
            entity = self.entities.get(entity_id, {})
            if entity.get("kind") == "avatar" and self.position_at(entity_id, tick) is None:
                return False  # o avatar fora do mundo não está em lugar nenhum
            if self.other_avatar(entity.get("container_id"), avatar_id):
                return False  # o que outro avatar carrega não se vê
            if radius is None or center is None:
                return True
            if entity.get("kind") in landmarks:
                return True  # a construção fixa: quem mora ali sabe onde fica
            where = self.position_at(entity_id, tick)
            if where is None:
                holder = self.entities.get(entity_id, {}).get("container_id")
                where = self.position_at(str(holder), tick) if holder else None
            if where is None:
                return True
            return max(abs(center["x"] - where["x"]), abs(center["y"] - where["y"])) <= radius

        return sees

    # ------------------------------------------------------------- métricas do dia (ADR-0054)

    def _catalog(self) -> list[Mapping[str, Any]]:
        return list((self.session or {}).get("metrics", []))

    def _metric_day(self) -> str:
        """O dia simulado do evento: o tick dividido pelos ticks de um dia, a partir do dia 1."""
        tick_ms = session_tick_ms(self.session or {})
        return str(self._event_tick // max(1, 86_400_000 // tick_ms) + 1)

    def _day_values(self, day: str) -> dict[str, Any]:
        values = self.metrics.setdefault(day, {})
        newest = max(int(d) for d in self.metrics)
        for old in [d for d in self.metrics if int(d) <= newest - METRIC_DAYS]:
            del self.metrics[old]
        return values

    def _count(self, kind: str, data: Mapping[str, Any]) -> None:
        for metric in self._catalog():
            if metric["kind"] == "count" and metric.get("event") == kind:
                where = cast(Mapping[str, Any], metric.get("where") or {})
                if all(_lookup(data, path) == value for path, value in where.items()):
                    values = self._day_values(self._metric_day())
                    step = 1  # contar; com `field`, somar o valor do campo (ADR-0069)
                    if metric.get("field"):
                        raw = _lookup(data, str(metric["field"]))
                        step = raw if isinstance(raw, int | float) else 0
                    by = cast(Mapping[str, Any] | None, metric.get("by"))
                    if by is None:
                        values[metric["id"]] = values.get(metric["id"], 0) + step
                    else:
                        group = self._group(_lookup(data, str(by["field"])), by.get("attribute"))
                        counts = values.setdefault(metric["id"], {})
                        counts[group] = counts.get(group, 0) + step

    def _peak(self, kind: str, data: Mapping[str, Any]) -> None:
        values: Mapping[str, Any] = {}
        if kind == "campsverso.world.need.changed.v1":
            values = {str(data["need"]): data["value"]}
        elif kind == "campsverso.avatar.decision_requested.v1":
            values = cast(Mapping[str, Any], data.get("needs") or {})
        if not values:
            return
        day = self._metric_day()
        peaks = self.peaks.setdefault(day, {})
        for need, value in values.items():
            peaks[need] = max(peaks.get(need, 0.0), float(value))
        newest = max(int(d) for d in self.peaks)
        for old in [d for d in self.peaks if int(d) <= newest - METRIC_DAYS]:
            del self.peaks[old]
        self._show_peaks(day)

    def _show_peaks(self, day: str) -> None:
        peaks = self.peaks.get(day, {})
        for metric in self._catalog():
            need = str(metric.get("need"))
            if metric["kind"] == "max_need" and need in peaks:
                self._day_values(day)[metric["id"]] = peaks[need]

    def _group(self, value: Any, attribute: Any) -> str:
        if attribute is None:
            return str(value)
        entity = self.entities.get(str(value))
        group = None if entity is None else entity["attributes"].get(str(attribute))
        return "?" if group is None else str(group)

    def _sample(self) -> None:
        """Itens com os avatares: o último valor do dia é o do fim do dia."""
        items = [m for m in self._catalog() if m["kind"] == "item"]
        if not items or self.session is None:
            return
        day = self._metric_day()
        avatars = [i for i, e in self.entities.items() if e["kind"] == "avatar"]
        values = self._day_values(day)
        for metric in items:
            item = str(metric.get("item"))
            values[metric["id"]] = sum(self.containers.get(a, {}).get(item, 0) for a in avatars)

    # ------------------------------------------------------------- o custo (ADR-0074)

    def _on_llm_call_completed(self, data: Mapping[str, Any]) -> None:
        """Uma chamada cobrada soma no dia e no total do controlador; a da fita não custou nada. A
        da oficina soma também na sessão do pedido, como o fim da sessão conta (ADR-0089)."""
        session = self.workshop.get("sessions", {}).get(str(data.get("avatar_id") or ""))
        if (
            session is not None
            and data.get("purpose") == "workshop"
            and data.get("ticket_id") == session["ticket_id"]
            and "finished" not in session
        ):
            session["cost_usd"] = round(float(session["cost_usd"]) + float(data["cost_usd"]), 6)
        if not data.get("charged"):
            return
        controller = cast(Mapping[str, Any], data["controller"])
        minds = cast(dict[str, dict[str, Any]], self.costs.setdefault("minds", {}))
        mind = minds.setdefault(
            str(controller["id"]), {"day": 1, "day_usd": 0.0, "total_usd": 0.0, "calls": 0}
        )
        day = int(self._metric_day())
        if mind["day"] != day:
            mind["day"], mind["day_usd"] = day, 0.0
        cost = float(data["cost_usd"])
        mind["day_usd"] = round(float(mind["day_usd"]) + cost, 6)
        mind["total_usd"] = round(float(mind["total_usd"]) + cost, 6)
        mind["calls"] = int(mind["calls"]) + 1
        mind["model"] = str(data["model"])
        if data.get("avatar_id"):
            mind["avatar_id"] = str(data["avatar_id"])
        advisor = cast(Mapping[str, Any] | None, data.get("advisor"))
        if advisor is not None:
            paid = float(mind.get("advisor_usd", 0.0)) + float(advisor["cost_usd"])
            mind["advisor_usd"] = round(paid, 6)

    def _budget(self, data: Mapping[str, Any], *, exceeded: bool) -> None:
        notice: dict[str, Any] = {
            "scope": str(data["scope"]),
            "spent_usd": float(data["spent_usd"]),
            "limit_usd": float(data["limit_usd"]),
            "exceeded": exceeded,
        }
        for key in ("day", "ticket_id", "project_id", "threshold_pct", "paused"):  # do v1 ao v3
            if data.get(key) is not None:
                notice[key] = data[key]
        self.costs["budget"] = notice

    def _on_ops_budget_threshold_reached(self, data: Mapping[str, Any]) -> None:
        self._budget(data, exceeded=False)

    def _on_ops_budget_exceeded(self, data: Mapping[str, Any]) -> None:
        self._budget(data, exceeded=True)

    # ------------------------------------------------------------- a oficina (ADR-0080)

    def _on_workshop_step(self, data: Mapping[str, Any]) -> None:
        """O último passo do dev, do v1 ou do v2: a ferramenta, se deu certo e, no v2, as mãos e o
        modelo. Um passo depois de um robô que começou e não terminou (o processo caiu no meio) o
        devolve ao parado."""
        avatar_id = str(data["avatar_id"])
        step: dict[str, Any] = {
            "ticket_id": str(data["ticket_id"]),
            "tool": str(data["tool"]),
            "ok": bool(data["ok"]),
            "tick": self._event_tick,
        }
        # O v2 (ADR-0089) traz as mãos e o modelo, para o chip "programando · Claude Code".
        for key in ("harness", "model"):
            if data.get(key):
                step[key] = str(data[key])
        self.workshop.setdefault("steps", {})[avatar_id] = step
        session = self._session(avatar_id, str(data["ticket_id"]))
        session["harness"] = str(data.get("harness") or session.get("harness") or "api")
        if data.get("model"):
            session["model"] = str(data["model"])
        entry: dict[str, Any] = {
            "tick": self._event_tick,
            "tool": str(data["tool"]),
            "summary": str(data["summary"]),
            "ok": bool(data["ok"]),
        }
        if data.get("path"):
            entry["path"] = str(data["path"])
        if data.get("note"):  # o texto do modelo antes do passo (ADR-0093, decisão 12)
            entry["note"] = str(data["note"])
        self._session_entry(session, entry)
        robots = self.workshop.get("robots", {})
        for robot_id in sorted(robots):
            robot = robots[robot_id]
            if robot["state"] == "working" and robot.get("avatar_id") == avatar_id:
                del robots[robot_id]

    def _robot(self, data: Mapping[str, Any], state: str) -> None:
        self.workshop.setdefault("robots", {})[str(data["robot_id"])] = {
            "state": state,
            "avatar_id": str(data["avatar_id"]),
            "tick": self._event_tick,
        }

    def _on_workshop_robot_started(self, data: Mapping[str, Any]) -> None:
        self._robot(data, "working")

    def _on_workshop_computer_changed(self, data: Mapping[str, Any]) -> None:
        """O computador de cada dev (ADR-0096): o estado e o que roda nele, para a mesa."""
        entry: dict[str, Any] = {
            "computer": str(data["computer"]),
            "state": str(data["state"]),
            "tick": self._event_tick,
        }
        for key in ("running", "ticket_id"):
            if data.get(key):
                entry[key] = str(data[key])
        self.workshop.setdefault("computers", {})[str(data["avatar_id"])] = entry

    def _on_workshop_robot_called(self, data: Mapping[str, Any]) -> None:
        self._robot(data, "passed" if data["ok"] else "failed")
        session = self._session(str(data["avatar_id"]), str(data["ticket_id"]))
        name = str(data["robot_id"]).removeprefix("robo-")
        result = "passou" if data["ok"] else "falhou"
        entry = {"tick": self._event_tick, "tool": "robô", "summary": f"{name} {result}"}
        self._session_entry(session, {**entry, "ok": bool(data["ok"])})

    def _session(self, avatar_id: str, ticket_id: str) -> dict[str, Any]:
        """A sessão de um dev na oficina (ADR-0089): a do pedido em curso, ou uma nova quando o
        pedido muda ou a anterior terminou. O briefing chega antes do primeiro passo."""
        sessions = self.workshop.setdefault("sessions", {})
        current = sessions.get(avatar_id)
        if current is None or current["ticket_id"] != ticket_id or "finished" in current:
            steps: list[dict[str, Any]] = []
            current = {
                "ticket_id": ticket_id,
                "started_tick": self._event_tick,
                "count": 0,
                "cost_usd": 0.0,
                "steps": steps,
            }
            sessions[avatar_id] = current
        return current

    @staticmethod
    def _session_entry(session: dict[str, Any], entry: dict[str, Any]) -> None:
        steps = cast(list[dict[str, Any]], session["steps"])
        steps.append(entry)
        del steps[:-SESSION_STEPS_KEPT]
        session["count"] = int(session["count"]) + 1

    def _on_workshop_session_finished(self, data: Mapping[str, Any]) -> None:
        """O fim da sessão: o motivo, as voltas, os passos, o custo e o tempo."""
        session = self._session(str(data["avatar_id"]), str(data["ticket_id"]))
        finished: dict[str, Any] = {
            "tick": self._event_tick,
            "done": bool(data["done"]),
            "reason": str(data["reason"]),
            "turns": int(data["turns"]),
            "steps": int(data["steps"]),
            "duration_ms": int(data["duration_ms"]),
        }
        if data.get("cost_usd") is not None:
            finished["cost_usd"] = float(data["cost_usd"])
            session["cost_usd"] = round(float(data["cost_usd"]), 6)
        session["harness"] = str(data["harness"])
        session["model"] = str(data["model"])
        session["finished"] = finished

    # ------------------------------------------------------------- o caderno (ADR-0060)

    def _notebook(self, avatar_id: str) -> dict[str, Any]:
        return self.memory.setdefault(avatar_id, {"beliefs": [], "notes": []})

    def _on_memory_noted(self, data: Mapping[str, Any]) -> None:
        notes = cast(list[dict[str, Any]], self._notebook(str(data["avatar_id"]))["notes"])
        notes.append({"tick": self._event_tick, "text": str(data["text"])})
        del notes[:-NOTES_KEPT]

    def _on_memory_reflected(self, data: Mapping[str, Any]) -> None:
        book = self._notebook(str(data["avatar_id"]))
        book["day"] = int(data["day"])
        book["summary"] = str(data["summary"])
        if data.get("plan"):
            book["plan"] = str(data["plan"])
        else:
            book.pop("plan", None)

    def _on_memory_belief_formed(self, data: Mapping[str, Any]) -> None:
        self._belief(data, float(data["confidence"]))

    def _on_memory_belief_updated(self, data: Mapping[str, Any]) -> None:
        after = cast(Mapping[str, Any], data["confidence"])["after"]
        self._belief(data, float(after))

    def _on_memory_belief_retracted(self, data: Mapping[str, Any]) -> None:
        book = self._notebook(str(data["avatar_id"]))
        beliefs = cast(list[dict[str, Any]], book["beliefs"])
        book["beliefs"] = [b for b in beliefs if b["belief_id"] != data["belief_id"]]

    def _belief(self, data: Mapping[str, Any], confidence: float) -> None:
        book = self._notebook(str(data["avatar_id"]))
        beliefs = [
            b
            for b in cast(list[dict[str, Any]], book["beliefs"])
            if b["belief_id"] != data["belief_id"]
        ]
        beliefs.append(
            {
                "belief_id": str(data["belief_id"]),
                "statement": str(data["statement"]),
                "confidence": confidence,
            }
        )
        beliefs.sort(key=lambda b: (-float(b["confidence"]), str(b["belief_id"])))
        book["beliefs"] = beliefs[:BELIEFS_KEPT]
