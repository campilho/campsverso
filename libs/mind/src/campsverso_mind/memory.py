"""A memória da mente (ADR-0060): episódios sem chamada ao modelo, o caderno, o bloco que abre
cada janela e a reflexão de fim de dia.

Tudo o que a mente escreve na memória vem das entregas da percepção e das próprias propostas; o
que ela devolve ao modelo é texto montado só com isso, determinístico, para a fita reproduzir.
"""

import copy
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any, cast

from campsverso_mind.compare import COMPARE, COMPARE_INSTRUCTIONS, COMPARE_TOOL, Columns, Comparison
from campsverso_mind.mind import Mind
from campsverso_mind.notebook import FieldNotebook
from campsverso_mind.profile import MemoryProfile
from campsverso_mind.seasons import Seasons
from campsverso_ports import (
    Belief,
    BeliefRevision,
    Effort,
    Episode,
    Experiment,
    MemoryPort,
    ModelRequest,
    ModelResponse,
    Note,
    Place,
    Reflection,
    Tile,
    request_sha256,
)

NOTE = "note"
NOTE_DESCRIPTION = (
    'Algo que vale lembrar amanhã (uma observação, um número, uma dúvida), ou "" se nada.'
)
NOTE_MAX = 500
LISTING_MAX = 200  # os episódios, as anotações e as crenças da ficha da tela (o M34)
REFLECT = "reflect"
# Marcação de ferramenta que o modelo às vezes escreve dentro de um texto da reflexão, com o plano
# repetido depois (`</summary> <parameter name="plan">`; ADR-0070): o texto acaba antes dela.
TOOL_MARKUP = re.compile(r"</|<(?:parameter|invoke|function_calls)\b")
MAX_ATTEMPTS = 2  # reflexões tentadas por dia: a da noite e, se falhar, uma de manhã
REVIEW_LOOKBACK = 30  # quantos dias a revisão procura para trás, sem revisão nenhuma antes

# A importância por tabela (decisão 4): sem chamada ao modelo, e a mesma em qualquer execução.
IMPORTANCE_BY_TYPE: Mapping[str, int] = {
    "campsverso.avatar.fainted.v1": 10,
    "campsverso.farm.crop.matured.v1": 7,
    "campsverso.farm.crop.withered.v1": 7,
    "campsverso.action.rejected.v1": 6,
    "campsverso.action.failed.v1": 6,
    "campsverso.world.clock.phase_changed.v1": 2,
    "campsverso.world.weather.changed.v1": 2,
    "campsverso.avatar.sleep.started.v2": 2,
    "campsverso.avatar.sleep.ended.v2": 2,
    "campsverso.avatar.possessed.v1": 2,
    "campsverso.avatar.released.v1": 2,
}
IMPORTANCE_BY_ACTION: Mapping[str, int] = {
    "harvest": 7,
    "buy": 4,
    "sell": 4,
    "eat": 4,
    "plant": 3,
    "water": 3,
    "refill": 3,
    "clear": 3,
    "deposit": 3,
    "withdraw": 3,
    "sleep": 2,
    "move": 1,
    "wait": 1,
}
DEFAULT_IMPORTANCE = 1
# O que não vira episódio: ou repete a proposta, ou é ruído de cada tick.
SKIPPED_PREFIXES = (
    "campsverso.action.accepted.",
    "campsverso.world.entity.moved.",
    "campsverso.world.need.",
    "campsverso.world.entity.attributes",
    "campsverso.perception.",
    "campsverso.avatar.decision_requested.",
)
_ID_KEYS = ("avatar_id", "entity_id", "plot_id", "container_id", "target", "near", "bed_id")


@dataclass(frozen=True, slots=True)
class MemorySettings:
    enabled: bool = True
    block_beliefs: int = 20
    block_notes: int = 20
    block_salient: int = 10
    block_places: int = 25  # lugares fora de vista que o bloco lista (ADR-0067)
    reflection_model: str | None = None  # None: o modelo das decisões
    reflection_effort: Effort | None = "medium"
    reflection_max_tokens: int = (
        16384  # o raciocínio adaptativo gasta daqui; 8 mil cortaram uma noite
    )
    reflection_episodes: int = 200  # linhas do dia que a reflexão lê, as mais recentes
    # O caderno de campo e o experimento da noite (ADR-0070): ligados pela mente do cenário.
    field_notebook: bool = False
    experiments: bool = False
    block_plantings: int = 12  # plantios que o bloco de abertura mostra, os mais recentes
    hunger_need: str = "fome"  # a necessidade que a comida mata, para a tabela da comida
    # A ferramenta de comparação na reflexão (ADR-0074): ligada só no braço; pede o caderno.
    compare: bool = False
    # O conselheiro na reflexão (ADR-0074, decisões 8 e 9): o modelo dele, ou None; uma consulta
    # por reflexão, com a saída dele (raciocínio e texto) limitada.
    advisor: str | None = None
    advisor_max_tokens: int = 4096
    # O caderno completo (ADR-0074, decisão 35): a tabela do caderno com a estação e os dias
    # esperados; na reflexão, a tabela inteira, as coisas e o mapa vistos e os experimentos; e o
    # experimento aberto até o veredito. Liga com o procedimento e no braço de dados.
    full_notebook: bool = False
    night_plantings: int = 100  # linhas da tabela na reflexão, as mais recentes
    # O perfil do mundo (o plano do M24, §2.2): o padrão é a fazenda.
    profile: MemoryProfile = field(default_factory=MemoryProfile)


@dataclass(frozen=True, slots=True)
class Clock:
    tick: int
    day: int
    sim_time: str
    season: str | None = None  # num mundo com ano (ADR-0067)
    tick_seconds: float = 60.0  # o tick do mundo: um minuto na fazenda, 250 ms no escritório

    def at(self, tick: int) -> str:
        """A hora de um tick passado, a partir da hora desta entrega (HH:MM)."""
        try:
            now = datetime.fromisoformat(self.sim_time)
        except ValueError:
            return f"t{tick}"
        return (now - timedelta(seconds=(self.tick - tick) * self.tick_seconds)).strftime("%H:%M")


def clock_of(delivery: Mapping[str, Any], tick_seconds: float = 60.0) -> Clock:
    raw = cast(
        Mapping[str, Any], delivery.get("clock") or delivery.get("view", {}).get("clock") or {}
    )
    season = raw.get("season")
    return Clock(
        int(raw.get("tick", delivery.get("as_of_tick", 0))),
        int(raw.get("day", 1)),
        str(raw.get("sim_time", "")),
        None if season is None else str(season),
        tick_seconds,
    )


def _clean(text: object, limit: int) -> str:
    """Um texto da reflexão numa linha, cortado na primeira marcação de ferramenta e no tamanho."""
    flat = " ".join(str(text).split())
    found = TOOL_MARKUP.search(flat)
    return (flat if found is None else flat[: found.start()].rstrip())[:limit]


def _box(terrain: Mapping[str, Any] | None) -> tuple[int, int, int, int] | None:
    """O recorte de terreno da foto (origem e tamanho): o que está à vista."""
    if terrain is None:
        return None
    origin = cast(Mapping[str, int], terrain.get("origin") or {"x": 0, "y": 0})
    rows = cast(Sequence[str], terrain.get("rows") or ())
    width = max((len(r) for r in rows), default=0)
    return int(origin["x"]), int(origin["y"]), width, len(rows)


def _inside(box: tuple[int, int, int, int], x: int, y: int) -> bool:
    x0, y0, width, height = box
    return x0 <= x < x0 + width and y0 <= y < y0 + height


def _place_line(clock: Clock, place: Place) -> str:
    hhmm = place.sim_time[11:16] or clock.at(place.tick)
    when = hhmm if place.day == clock.day else f"dia {place.day}, {hhmm}"
    attributes = ", ".join(f"{k} {v}" for k, v in place.attributes if v not in ("null", "false"))
    detail = f": {attributes}" if attributes else ""
    return f"- {place.entity_id} ({place.kind}) em ({place.x},{place.y}){detail}; visto {when}"


def _short(event_type: str) -> str:
    return event_type.removeprefix("campsverso.").rsplit(".v", 1)[0]


def _compact(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def _tags(data: Mapping[str, Any]) -> tuple[str, ...]:
    found: list[str] = []
    params = cast(Mapping[str, Any], data.get("params") or {})
    for key in _ID_KEYS:
        for source in (data, params):
            value = source.get(key)
            if isinstance(value, str) and value and value not in found:
                found.append(value)
    return tuple(found)


class _Fields(dict[str, Any]):
    """Os campos de um evento para a linha do perfil: o que falta fica vazio."""

    def __missing__(self, key: str) -> str:
        return ""


def _line(
    clock: Clock,
    event: Mapping[str, Any],
    profile: MemoryProfile | None = None,
    me: str | None = None,
) -> tuple[str, int] | None:
    """Uma linha legível e a importância de um evento percebido; None para o que o perfil cala.
    Sem perfil, a fazenda (ADR-0060)."""
    profile = profile or MemoryProfile()
    by_type = (
        IMPORTANCE_BY_TYPE if profile.importance_by_type is None else profile.importance_by_type
    )
    by_action = (
        IMPORTANCE_BY_ACTION
        if profile.importance_by_action is None
        else profile.importance_by_action
    )
    kind = str(event.get("type", ""))
    data = cast(Mapping[str, Any], event.get("data") or {})
    when = clock.at(int(event.get("tick", clock.tick)))
    action = str(data.get("action", ""))
    params = _compact(data.get("params") or {})
    author = data.get("avatar_id", data.get("by"))
    if kind.startswith("campsverso.action."):
        if action in profile.quiet_actions:
            return None  # a rotina: a conclusão, a recusa e a falha
        if not profile.others_actions and me is not None and author not in (None, me):
            return None  # a ação de outro avatar: o evento do pedido conta melhor
    mine = me is not None and author == me and f"{kind}:self" in profile.lines
    key = f"{kind}:self" if mine else kind
    template = profile.lines.get(key)
    if template is not None:
        importance = by_type.get(key, by_type.get(kind, DEFAULT_IMPORTANCE))
        return " ".join(template.format_map(_Fields({**data, "when": when})).split()), importance
    if kind == "campsverso.action.completed.v1":
        return f"{when} fiz {action} {params}", by_action.get(action, 3)
    if kind == "campsverso.action.rejected.v1":
        detail = f" ({data['detail']})" if data.get("detail") else ""
        return f"{when} recusado {action} {params}: {data.get('reason')}{detail}", 6
    if kind == "campsverso.action.failed.v1":
        return f"{when} falhou {action} {params}: {data.get('reason')}", 6
    if kind == "campsverso.avatar.fainted.v1":
        return f"{when} desmaiei ({data.get('reason')})", 10
    if kind == "campsverso.world.clock.phase_changed.v1":
        return f"{when} fase do dia: {data.get('phase')}", 2
    if kind == "campsverso.world.weather.changed.v1":
        return f"{when} clima do dia {data.get('day')}: {data.get('condition')}", 2
    if kind == "campsverso.farm.crop.matured.v1":
        return f"{when} {data.get('plot_id')} amadureceu em {data.get('days')} dias", 7
    if kind == "campsverso.farm.crop.withered.v1":
        return f"{when} {data.get('plot_id')} murchou", 7
    if kind.startswith("campsverso.avatar.sleep."):
        verb = "dormi" if "started" in kind else "acordei"
        return f"{when} {verb} ({data.get('cause')})", 2
    rest = {k: v for k, v in data.items() if k not in ("avatar_id", "action_id")}
    return f"{when} {_short(kind)} {_compact(rest)}", by_type.get(kind, DEFAULT_IMPORTANCE)


REFLECT_TOOL: dict[str, Any] = {
    "name": REFLECT,
    "description": (
        "Feche o dia: o que aconteceu, o que você aprendeu sobre como esta fazenda funciona e o "
        "que pretende amanhã."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "summary": {
                "type": "string",
                "description": "O dia em 3 a 5 linhas, em português, em primeira pessoa.",
            },
            "plan": {
                "type": "string",
                "description": 'O que você pretende amanhã, em 1 a 3 linhas; ou "".',
            },
            "beliefs": {
                "type": "array",
                "description": (
                    "A lista inteira de crenças, revisada: as que continuam (confirmed), as que "
                    "mudaram de confiança (confirmed ou weakened), as que você abandona "
                    "(retracted) e as novas (new). Uma crença é o que você acredita sobre como "
                    "a fazenda funciona, tirado do que você viu."
                ),
                "items": {
                    "type": "object",
                    "properties": {
                        "id": {
                            "type": "string",
                            "description": 'O id da crença existente (bel-0001), ou "" se nova.',
                        },
                        "statement": {"type": "string", "description": "A crença, em uma frase."},
                        "confidence": {
                            "type": "number",
                            "description": "Quanto você acredita, de 0 a 1.",
                        },
                        "evidence": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "O que você viu que sustenta isso: horas e fatos.",
                        },
                        "status": {
                            "type": "string",
                            "enum": ["new", "confirmed", "weakened", "retracted"],
                        },
                        "reason": {
                            "type": "string",
                            "description": 'Por que, em uma frase; ou "".',
                        },
                    },
                    "required": ["id", "statement", "confidence", "evidence", "status", "reason"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["summary", "plan", "beliefs"],
        "additionalProperties": False,
    },
}

EXPERIMENT_RESULTS = ("cumpriu", "falhou", "inconclusivo")
UNSEEN = "?"  # o tile que nenhuma foto mostrou, no mapa da reflexão (decisão 35)
UNPLACED = frozenset({"plot", "avatar"})  # o que "Onde ficam as coisas" não lista
ADVISOR = "advisor"
ADVISOR_RESULTS = frozenset({"advisor_result", "advisor_redacted_result"})


def advisor_tool(model: str, max_tokens: int) -> dict[str, Any]:
    """O conselheiro (ADR-0074): a ferramenta do servidor, no beta `advisor-tool-2026-03-01`."""
    return {
        "type": "advisor_20260301",
        "name": ADVISOR,
        "model": model,
        "max_uses": 1,
        "max_tokens": max_tokens,
    }


ADVISOR_INSTRUCTIONS = """\
Você tem um conselheiro: a ferramenta `advisor` consulta um modelo mais experiente, que lê esta \
conversa inteira e devolve um conselho. Consulte-o uma vez, antes de revisar as crenças e escolher \
o experimento de amanhã; pese o conselho com o que você viu, e decida você. Depois feche o dia com \
`reflect`."""
ADVISOR_NOTE = "(Conselheiro: responda em português, em até 150 palavras.)"


def reflect_tool(experiments: bool, open_ended: bool = False) -> dict[str, Any]:
    """A ferramenta da reflexão; com experimentos (ADR-0070), o experimento de amanhã e o veredito
    do de ontem. `open_ended` (o caderno completo, ADR-0074, decisão 35): o experimento fica
    aberto até o veredito, e o texto não diz "amanhã"."""
    if not experiments:
        return REFLECT_TOOL
    tool = copy.deepcopy(REFLECT_TOOL)
    schema = cast(dict[str, Any], tool["input_schema"])
    properties = cast(dict[str, Any], schema["properties"])
    text = {"type": "string"}
    if open_ended:
        about = (
            "Um experimento barato, sobre algo que você ainda não sabe; o mesmo de antes, "
            'enquanto o teste dele não tiver resultado; ou os três "".'
        )
        test = "O que fazer para ver, e com o que comparar."
        result = (
            'Se a previsão do experimento aberto se cumpriu; "" se não havia, ou se o teste '
            "ainda não tem resultado."
        )
    else:
        about = (
            'Um experimento barato para amanhã, sobre algo que você ainda não sabe; ou os três "".'
        )
        test = "O que fazer amanhã para ver, e com o que comparar."
        result = 'Se a previsão do experimento de ontem se cumpriu; "" se não havia.'
    properties["experiment"] = {
        "type": "object",
        "description": about,
        "properties": {
            "hypothesis": {**text, "description": "O que você acha que acontece, em uma frase."},
            "test": {**text, "description": test},
            "prediction": {**text, "description": "O que deve acontecer se a hipótese for certa."},
        },
        "required": ["hypothesis", "test", "prediction"],
        "additionalProperties": False,
    }
    properties["experiment_result"] = {
        "type": "string",
        "enum": [*EXPERIMENT_RESULTS, ""],
        "description": result,
    }
    schema["required"] = [*cast(list[str], schema["required"]), "experiment", "experiment_result"]
    return tool


EXPERIMENT_INSTRUCTIONS = """\
Proponha também um experimento barato para amanhã, sobre algo que você ainda não sabe de como a \
fazenda funciona: a hipótese, o teste (o que fazer amanhã, e com o que comparar) e a previsão (o \
que deve acontecer se a hipótese estiver certa). Se havia um experimento de ontem, diga em \
`experiment_result` se a previsão se cumpriu, falhou ou ficou inconclusiva."""

# O caderno completo (ADR-0074, decisão 35): o experimento fica aberto até o veredito.
OPEN_EXPERIMENT_INSTRUCTIONS = """\
Proponha também um experimento barato sobre algo que você ainda não sabe de como a fazenda \
funciona: a hipótese, o teste (o que fazer, e com o que comparar) e a previsão (o que deve \
acontecer se a hipótese estiver certa). Ele fica aberto até você dar o veredito em \
`experiment_result` (cumpriu, falhou ou inconclusivo): enquanto o teste não tiver resultado, \
deixe `experiment_result` vazio e copie em `experiment` o mesmo experimento."""

NOTEBOOK_INSTRUCTIONS = """\
Você recebe também o seu caderno de campo inteiro, numa tabela, onde ficam as coisas que você \
conhece, o mapa que você já viu e os seus experimentos, com o veredito de cada um."""

REFLECTION_INSTRUCTIONS = """\
## A reflexão da noite

O dia acabou. Você recebe o que aconteceu hoje (uma linha por acontecimento, na ordem), o que \
você mesmo anotou e as crenças que já tinha. Responda com a ferramenta `reflect`, e só com ela: \
o resumo do dia, o plano para amanhã e a lista inteira de crenças revisada. Uma crença é uma \
regra que você acha que vale nesta fazenda, tirada do que viu, com a confiança que a evidência \
sustenta: confirme o que se repetiu, enfraqueça o que não se repetiu, abandone o que o dia \
desmentiu, e forme crenças novas só com evidência. Cite as horas e os fatos. Seja econômico: \
até 12 crenças, cada uma com até três evidências de uma linha curta, e o resumo em 3 a 5 linhas."""


class Memory:
    """A memória de um avatar na mente: escreve episódios e anotações, monta o bloco de abertura e
    conduz a reflexão; os eventos para o operador saem por `drain_events`."""

    def __init__(
        self, port: MemoryPort, avatar_id: str, settings: MemorySettings | None = None
    ) -> None:
        self.port = port
        self.avatar_id = avatar_id
        self.settings = settings or MemorySettings()
        self._events: list[dict[str, Any]] = []
        self.last_proposal: str | None = None
        self.reflect_due: Clock | None = None
        self.attempts: dict[int, int] = {}  # tentativas de reflexão por dia; o teto evita o laço
        self.fresh = False  # há uma reflexão nova que a próxima entrega precisa mostrar
        self.in_view: set[str] = set()  # o que a última entrega mostrou (ADR-0067)
        self.clock: Clock | None = None  # o relógio da última entrega (a prova do fim, ADR-0070)
        self.notebook = FieldNotebook(port, avatar_id, self.settings.hunger_need)
        self.columns: Columns | None = None  # o que a comparação mede (ADR-0074)
        self.known: dict[tuple[int, int], str] = {}  # os tiles que a porta já guarda
        self.legend: dict[str, tuple[str, Mapping[str, Any]]] = {}  # tipo: (letra, propriedades)
        self.seasons: Seasons | None = None  # o manual em números (decisão 35)
        self.comparisons = 0  # as vezes que a reflexão usou a comparação
        self.advised = 0  # os conselhos que a reflexão recebeu (ADR-0074)

    def adopt(self, mind: Mind) -> None:
        """O caderno de campo e o experimento da noite, se a mente do cenário os usa (ADR-0070);
        e as colunas da comparação, quando a corrida a liga (ADR-0074)."""
        self.settings = replace(
            self.settings,
            field_notebook=self.settings.field_notebook or mind.field_notebook,
            experiments=self.settings.experiments or mind.experiments,
        )
        if self.settings.compare:
            if mind.columns is None or not self.settings.field_notebook:
                raise ValueError(f"a mente {mind.name} não tem caderno de campo e colunas")
            self.columns = mind.columns
        if self.settings.full_notebook:  # o caderno completo (decisão 35)
            if not self.settings.field_notebook:
                raise ValueError(f"a mente {mind.name} não tem caderno de campo")
            self.seasons = mind.seasons
        if self.columns is not None or self.settings.full_notebook:
            self.known = {(t.x, t.y): t.kind for t in self.port.terrain()}

    # ------------------------------------------------------------- registrar

    def _places(self, clock: Clock, delivery: Mapping[str, Any]) -> None:
        """O último estado visto de cada coisa com posição (ADR-0067). A foto mostra tudo o que
        está à vista: o que era lembrado dentro do recorte dela e não está mais lá, sumiu. O delta
        traz o que mudou, o que saiu do raio (`out_of_view`, que se lembra) e o que deixou de
        existir à vista (`gone`, que se esquece)."""
        view = cast(Mapping[str, Any] | None, delivery.get("view"))
        seen = cast(
            Sequence[Mapping[str, Any]],
            (view or {}).get("entities") if view is not None else delivery.get("entities") or (),
        )
        mine = {self.avatar_id}
        places = [
            Place(
                str(e["entity_id"]),
                str(e["kind"]),
                int(e["position"]["x"]),
                int(e["position"]["y"]),
                tuple(
                    (str(k), _compact(v))
                    for k, v in sorted(cast(Mapping[str, Any], e.get("attributes") or {}).items())
                ),
                clock.tick,
                clock.day,
                clock.sim_time,
            )
            for e in seen
            if e.get("position") is not None and str(e["entity_id"]) not in mine
        ]
        if places:
            self.port.remember(places)
        ids = {p.entity_id for p in places}
        if view is not None:
            self.in_view = {str(e["entity_id"]) for e in seen}
            self._terrain(cast(Mapping[str, Any] | None, view.get("map")))
            box = _box(cast(Mapping[str, Any] | None, view.get("map")))
            if box is not None:
                stale = [
                    p.entity_id
                    for p in self.port.places()
                    if p.entity_id not in self.in_view and _inside(box, p.x, p.y)
                ]
                if stale:
                    self.port.forget(stale)
            return
        gone = [str(i) for i in cast(Sequence[Any], delivery.get("gone") or ())]
        away = {str(i) for i in cast(Sequence[Any], delivery.get("out_of_view") or ())}
        if gone:
            self.port.forget(gone)
        self.in_view = (self.in_view | ids) - away - set(gone)

    def _terrain(self, terrain: Mapping[str, Any] | None) -> None:
        """Os tiles da foto que a comparação mede (a água, a mata...), os que ainda não estavam
        guardados (ADR-0074); com o caderno completo, todos, e o que mudou (decisão 35)."""
        if terrain is None or (self.columns is None and not self.settings.full_notebook):
            return
        kinds = (
            None
            if self.settings.full_notebook or self.columns is None
            else frozenset[str]().union(*self.columns.terrain.values())
        )
        legend = cast(Mapping[str, Mapping[str, Any]], terrain.get("legend") or {})
        for code, entry in sorted(legend.items()):
            properties = cast(Mapping[str, Any], entry.get("properties") or {})
            self.legend[str(entry.get("kind"))] = (code, dict(properties))
        origin = cast(Mapping[str, int], terrain.get("origin") or {"x": 0, "y": 0})
        x0, y0 = int(origin["x"]), int(origin["y"])
        fresh: list[Tile] = []
        for dy, row in enumerate(cast(Sequence[str], terrain.get("rows") or ())):
            for dx, code in enumerate(row):
                kind = str((legend.get(code) or {}).get("kind"))
                tile = (x0 + dx, y0 + dy)
                if (kinds is None or kind in kinds) and self.known.get(tile) != kind:
                    fresh.append(Tile(tile[0], tile[1], kind))
                    self.known[tile] = kind
        if fresh:
            self.port.see(fresh)

    def observe(self, delivery: Mapping[str, Any]) -> Clock:
        """O que aconteceu desde a última entrega vira episódios; a foto não (é estado). As coisas
        vistas viram lugares lembrados (ADR-0067)."""
        profile = self.settings.profile
        clock = clock_of(delivery, profile.tick_seconds)
        self.clock = clock
        if profile.places:
            self._places(clock, delivery)
        if self.settings.field_notebook:
            places = {p.entity_id: p for p in self.port.places()}
            self.notebook.observe(clock.day, delivery, places, self.in_view, clock.season)
        reason = str(cast(Mapping[str, Any], delivery.get("decision") or {}).get("reason", ""))
        if reason in ("session_started", "possessed"):
            text = "assumi o corpo" if reason == "possessed" else "a sessão começou"
            self.port.record(
                Episode(
                    clock.tick,
                    clock.day,
                    f"{clock.at(clock.tick)} {text}",
                    2,
                    reason,
                    (),
                    clock.sim_time,
                )
            )
        for event in cast(Sequence[Mapping[str, Any]], delivery.get("events") or ()):
            kind = str(event.get("type", ""))
            if kind.startswith(SKIPPED_PREFIXES + profile.skipped):
                continue
            found = _line(clock, event, profile, self.avatar_id)
            if found is None:
                continue
            text, importance = found
            data = cast(Mapping[str, Any], event.get("data") or {})
            self.port.record(
                Episode(
                    int(event.get("tick", clock.tick)),
                    clock.day,
                    text,
                    importance,
                    _short(kind),
                    _tags(data),
                    clock.sim_time,
                )
            )
        return clock

    def proposed(self, clock: Clock, proposal: Mapping[str, Any], note: object) -> None:
        action = str(proposal.get("action", ""))
        intent = str(proposal.get("intent", ""))
        params = _compact(proposal.get("params") or {})
        text = f"{clock.at(clock.tick)} propus {action} {params}: {intent}"
        self.port.record(
            Episode(
                clock.tick,
                clock.day,
                text,
                (
                    IMPORTANCE_BY_ACTION
                    if self.settings.profile.importance_by_action is None
                    else self.settings.profile.importance_by_action
                ).get(action, 2),
                "proposal",
                _tags(proposal),
                clock.sim_time,
            )
        )
        self.last_proposal = f"{action} {_compact(proposal.get('params') or {})}: {intent}"
        self.write_note(clock, note)
        if action == "sleep":
            self.reflect_due = clock

    def write_note(self, clock: Clock, note: object) -> str:
        """Uma anotação do próprio agente, numa linha; devolve o que ficou ("" se nada)."""
        written = " ".join(str(note).split()) if isinstance(note, str) else ""
        if written:
            written = written[:NOTE_MAX]
            self.port.note(Note(clock.tick, clock.day, written, clock.sim_time))
            self._events.append(
                {
                    "type": "campsverso.memory.noted.v1",
                    "data": {"avatar_id": self.avatar_id, "day": clock.day, "text": written},
                }
            )
        return written

    def record(
        self, clock: Clock, text: str, importance: int, kind: str, tags: Sequence[str] = ()
    ) -> None:
        """Um episódio que a própria mente conta (a sessão na oficina, a resposta a quem falou),
        com a hora na frente, como os outros."""
        line = f"{clock.at(clock.tick)} {' '.join(text.split())}"
        self.port.record(
            Episode(clock.tick, clock.day, line, importance, kind, tuple(tags), clock.sim_time)
        )

    def drain_events(self) -> list[dict[str, Any]]:
        events, self._events = self._events, []
        return events

    def listing(self, day: int, limit: int = LISTING_MAX) -> dict[str, Any]:
        """O que a memória guarda, para a ficha da tela (o M34, ADR-0105, decisão 7): os episódios
        e as anotações do dia, as crenças com a confiança e o último dia revisto, e a última
        reflexão. Só lê; os textos vão como estão guardados."""
        episodes = self.port.episodes(day)
        notes = self.port.notes(day)
        found: dict[str, Any] = {
            "avatar_id": self.avatar_id,
            "day": day,
            "episodes": [
                {
                    "tick": e.tick,
                    "sim_time": e.sim_time,
                    "text": e.text,
                    "importance": e.importance,
                    "kind": e.kind,
                }
                for e in episodes[-limit:]
            ],
            "notes": [
                {"tick": n.tick, "sim_time": n.sim_time, "text": n.text} for n in notes[-limit:]
            ],
            "beliefs": [
                {
                    "belief_id": b.belief_id,
                    "statement": b.statement,
                    "confidence": b.confidence,
                    "source_kind": b.source_kind,
                    "first_day": b.first_day,
                    "last_day": b.last_day,
                    "retracted": b.retracted,
                }
                for b in self.port.beliefs()[:limit]
            ],
            "truncated": len(episodes) > limit or len(notes) > limit,
        }
        last = self.port.last_reflection()
        if last is not None:
            found["reflection"] = {"day": last.day, "summary": last.summary}
            if last.plan:
                found["reflection"]["plan"] = last.plan
        return found

    # ------------------------------------------------------------- lembrar

    def block(self, clock: Clock) -> str:
        """O que o agente lembra, na abertura de uma janela (decisão 6)."""
        s = self.settings
        lines: list[str] = ["## O que você lembra"]
        last = self.port.last_reflection()
        if last is not None:
            lines.append(f"Dia {last.day}, {s.profile.reflected_when}: {last.summary}")
            if last.plan:
                lines.append(f"Plano: {last.plan}")
        beliefs = self.port.beliefs()[: s.block_beliefs]
        if beliefs:
            lines.append(s.profile.beliefs_header)
            lines.extend(f"- {b.belief_id} ({b.confidence:.2f}): {b.statement}" for b in beliefs)
        notes = self.port.notes(clock.day)[-s.block_notes :]
        if notes:
            lines.append(f"Anotações de hoje (dia {clock.day}):")
            lines.extend(f"- {clock.at(n.tick)} {n.text}" for n in notes)
        salient = self.port.salient(clock.day, now_tick=clock.tick, limit=s.block_salient)
        if salient:
            lines.append("Momentos de hoje:")
            lines.extend(f"- {e.text}" for e in salient)
        away = [p for p in self.port.places() if p.entity_id not in self.in_view]
        if away:
            lines.append("Fora de vista, pelo que você viu por último:")
            lines.extend(_place_line(clock, p) for p in away[: s.block_places])
        if s.full_notebook:  # a tabela, com a rega contada até ontem (decisão 35)
            lines.extend(self.notebook.table(s.block_plantings, clock.day, self.seasons))
        elif s.field_notebook:
            lines.extend(self.notebook.lines(s.block_plantings))
        trial = self.open_experiment()
        if s.experiments and trial is not None:
            lines.append(
                f"Experimento em teste (proposto na noite do dia {trial.day}): hipótese: "
                f"{trial.hypothesis}; teste: {trial.test}; previsão: {trial.prediction}"
            )
        if self.last_proposal:
            lines.append(f"Última ação: {self.last_proposal}")
        if len(lines) == 1:
            lines.append(s.profile.empty)
        return "\n".join(lines)

    # ------------------------------------------------------------- refletir

    def open_experiment(self) -> Experiment | None:
        """O último experimento proposto que ainda não teve veredito."""
        if not self.settings.experiments:
            return None
        found = [e for e in self.port.experiments() if e.result is None]
        return found[-1] if found else None

    def pending_day(self, clock: Clock) -> int | None:
        """Um dia anterior com episódios e sem reflexão: a noite passou sem dormir (desmaio).
        No máximo `MAX_ATTEMPTS` tentativas por dia: uma reflexão que falha de manhã não pode
        ser tentada de novo a cada entrega, cobrando cada tentativa."""
        previous = clock.day - 1
        if (
            previous < 1
            or self.port.has_reflection(previous)
            or self.attempts.get(previous, 0) >= MAX_ATTEMPTS
            or not self.port.episodes(previous, limit=1)
        ):
            return None
        return previous

    def attempted(self, day: int) -> int:
        """Conta uma tentativa de refletir o dia; devolve quantas já foram."""
        self.attempts[day] = self.attempts.get(day, 0) + 1
        return self.attempts[day]

    def pending_days(self, clock: Clock, lookback: int = REVIEW_LOOKBACK) -> list[int]:
        """Os dias ainda não revistos, do mais antigo ao mais novo, até `review_days` (o plano do
        M24, §2.3): desde a última revisão, e não só a véspera, para a segunda rever a sexta. Um
        dia sem episódios (o fim de semana, o feriado) não conta. A revisão que falhou
        `MAX_ATTEMPTS` vezes não volta nesta execução."""
        last = self.port.last_reflection()
        floor = max(0, clock.day - 1 - lookback, 0 if last is None else last.day)
        days = [
            day
            for day in range(clock.day - 1, floor, -1)
            if self.port.episodes(day, limit=1) and not self.port.has_reflection(day)
        ][: self.settings.profile.review_days]
        if not days or self.attempts.get(days[0], 0) >= MAX_ATTEMPTS:
            return []
        return sorted(days)

    def review_request(
        self, system: str, clock: Clock, days: Sequence[int], model: str
    ) -> ModelRequest:
        """A revisão de vários dias de uma vez (o plano do M24, §2.3): o que aconteceu e o que o
        agente anotou em cada um, e o que ele já sabia; a ferramenta e as instruções do perfil."""
        s = self.settings
        profile = s.profile
        parts: list[str] = []
        for day in days:
            episodes = self.port.episodes(day, limit=s.reflection_episodes)
            notes = self.port.notes(day)
            parts.append(f"Dia {day}. O que aconteceu, na ordem:")
            parts.extend(f"- {e.text}" for e in episodes) if episodes else parts.append(
                "- (nada registrado)"
            )
            if notes:
                parts.append(f"O que você anotou no dia {day}:")
                parts.extend(f"- {clock.at(n.tick)} {n.text}" for n in notes)
        beliefs = self.port.beliefs()
        parts.append(profile.beliefs_header)
        parts.extend(
            f"- {b.belief_id} ({b.confidence:.2f}): {b.statement}" for b in beliefs
        ) if beliefs else parts.append("- (nada ainda)")
        parts.append(profile.review_closing)
        instructions = profile.review_instructions or REFLECTION_INSTRUCTIONS
        return ModelRequest(
            model=s.reflection_model or model,
            messages=[{"role": "user", "content": [{"type": "text", "text": "\n".join(parts)}]}],
            system=[
                {
                    "type": "text",
                    "text": f"{system}\n\n{instructions}",
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=[dict(profile.review_tool or REFLECT_TOOL)],
            max_tokens=s.reflection_max_tokens,
            effort=s.reflection_effort,
            purpose="reflection",
            avatar_id=self.avatar_id,
        )

    def reflect_request(self, system: str, clock: Clock, day: int, model: str) -> ModelRequest:
        s = self.settings
        episodes = self.port.episodes(day, limit=s.reflection_episodes)
        notes = self.port.notes(day)
        beliefs = self.port.beliefs()
        parts = [f"Dia {day}. O que aconteceu, na ordem:"]
        parts.extend(f"- {e.text}" for e in episodes) if episodes else parts.append(
            "- (nada registrado)"
        )
        parts.append("O que você anotou:")
        parts.extend(f"- {clock.at(n.tick)} {n.text}" for n in notes) if notes else parts.append(
            "- (nada)"
        )
        parts.append("As crenças que você já tinha:")
        parts.extend(
            f"- {b.belief_id} ({b.confidence:.2f}): {b.statement}" for b in beliefs
        ) if beliefs else parts.append("- (nenhuma)")
        if s.full_notebook:  # o caderno completo (decisão 35), com a rega de hoje
            parts.extend(self.notebook.table(s.night_plantings, day + 1, self.seasons))
            parts.extend(self._known_places())
            parts.extend(self._seen_map())
            parts.extend(self._experiments())
        trial = self.open_experiment()
        if trial is not None and trial.day < day:
            verdict = (
                "Diga se a previsão se cumpriu, ou deixe `experiment_result` vazio se o teste "
                "ainda não tem resultado."
                if s.full_notebook
                else "Diga se a previsão se cumpriu."
            )
            parts.append(
                f"O experimento que você propôs na noite do dia {trial.day}: hipótese: "
                f"{trial.hypothesis}; teste: {trial.test}; previsão: {trial.prediction}. {verdict}"
            )
        if s.advisor is not None:
            parts.append(ADVISOR_NOTE)
        parts.append("Feche o dia com a ferramenta reflect.")
        tools: list[dict[str, Any]] = []
        if self.columns is not None:
            tools.append(COMPARE_TOOL)
        if s.advisor is not None:
            tools.append(advisor_tool(s.advisor, s.advisor_max_tokens))
        tools.append(reflect_tool(s.experiments, s.full_notebook))
        return ModelRequest(
            model=s.reflection_model or model,
            messages=[{"role": "user", "content": [{"type": "text", "text": "\n".join(parts)}]}],
            system=[
                {
                    "type": "text",
                    "text": f"{system}\n\n{self._instructions()}",
                    "cache_control": {"type": "ephemeral"},
                }
            ],
            tools=tools,
            max_tokens=s.reflection_max_tokens,
            effort=s.reflection_effort,
            purpose="reflection",
            avatar_id=self.avatar_id,
        )

    def _known_places(self) -> list[str]:
        """As coisas com lugar que o avatar já viu, menos os canteiros, que estão na tabela, e os
        avatares, que andam (decisão 35)."""
        found = [
            f"- {p.entity_id} ({p.kind}) em ({p.x},{p.y})"
            for p in self.port.places()
            if p.kind not in UNPLACED
        ]
        return ["Onde ficam as coisas que você conhece:", *found] if found else []

    def _seen_map(self) -> list[str]:
        """O terreno que as fotos mostraram, no formato do `map` da foto; `?` é o nunca visto."""
        tiles = self.port.terrain()
        if not tiles:
            return []
        x0, x1 = min(t.x for t in tiles), max(t.x for t in tiles)
        y0, y1 = min(t.y for t in tiles), max(t.y for t in tiles)
        codes: dict[str, str] = {}
        legend: dict[str, Any] = {UNSEEN: {"kind": "nunca visto"}}
        for kind in sorted({t.kind for t in tiles}):
            code, properties = self.legend.get(kind, ("", {}))
            if not code or code in legend:  # sem foto desde que a corrida voltou: uma letra livre
                free = f"{kind.upper()}ABCDEFGHIJKLMNOPQRSUVWXYZ"
                code = next(c for c in free if c not in legend)
            codes[kind] = code
            legend[code] = {"kind": kind, "properties": dict(properties)}
        grid = [[UNSEEN] * (x1 - x0 + 1) for _ in range(y1 - y0 + 1)]
        for t in tiles:
            grid[t.y - y0][t.x - x0] = codes[t.kind]
        seen = {"legend": legend, "origin": {"x": x0, "y": y0}, "rows": ["".join(r) for r in grid]}
        return [
            "O mapa que você já viu (como o `map` da foto; y cresce para baixo):",
            json.dumps(seen, ensure_ascii=False, separators=(",", ":")),
        ]

    def _experiments(self) -> list[str]:
        """Todos os experimentos, do mais antigo ao mais novo, com o veredito (decisão 35)."""
        found: list[str] = []
        for e in self.port.experiments():
            verdict = (
                "ainda aberto"
                if e.result is None
                else f"{e.result}, na noite do dia {e.result_day}"
            )
            found.append(f"- noite do dia {e.day}: hipótese: {e.hypothesis}; veredito: {verdict}")
        return ["Os seus experimentos:", *found] if found else []

    def _instructions(self) -> str:
        parts = [REFLECTION_INSTRUCTIONS]
        if self.settings.full_notebook:
            parts.append(NOTEBOOK_INSTRUCTIONS)
        if self.settings.experiments:
            parts.append(
                OPEN_EXPERIMENT_INSTRUCTIONS
                if self.settings.full_notebook
                else EXPERIMENT_INSTRUCTIONS
            )
        if self.columns is not None:
            parts.append(COMPARE_INSTRUCTIONS)
        if self.settings.advisor is not None:
            parts.append(ADVISOR_INSTRUCTIONS)
        return "\n\n".join(parts)

    def heard(self, response: ModelResponse) -> int:
        """Os conselhos que uma resposta da reflexão trouxe (ADR-0074); conta e devolve."""
        found = sum(
            1
            for block in response.content
            if block.get("type") == "advisor_tool_result"
            and cast(Mapping[str, Any], block.get("content") or {}).get("type") in ADVISOR_RESULTS
        )
        self.advised += found
        return found

    def compared(
        self, request: ModelRequest, response: ModelResponse, day: int
    ) -> ModelRequest | None:
        """A reflexão pediu a comparação (ADR-0074): o pedido seguinte, com a resposta e o
        resultado da ferramenta; `None` quando ela não pediu (fechou o dia, ou parou)."""
        uses = response.tool_uses()
        names = {str(t.get("name")) for t in uses}
        if self.columns is None or COMPARE not in names or REFLECT in names:
            return None
        if response.stop_reason == "max_tokens":
            return None
        comparison = Comparison(
            self.columns, self.port.plantings(), self.port.terrain(), self.port.places()
        )
        results: list[dict[str, Any]] = []
        for use in uses:
            given = cast(Mapping[str, Any], use.get("input") or {})
            if use.get("name") == COMPARE:
                self.comparisons += 1
                text = comparison.text(str(given.get("crop") or ""), day)
                results.append({"type": "tool_result", "tool_use_id": use["id"], "content": text})
            else:
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": use["id"],
                        "content": "Ferramenta desconhecida na reflexão.",
                        "is_error": True,
                    }
                )
        messages = [
            *request.messages,
            {"role": "assistant", "content": [dict(b) for b in response.content]},
            {"role": "user", "content": results},
        ]
        return replace(request, messages=messages)

    def _experiment(self, given: Mapping[str, Any], day: int, data: dict[str, Any]) -> None:
        """O veredito do experimento de ontem e o experimento de amanhã (ADR-0070)."""
        verdict = str(given.get("experiment_result") or "")
        trial = self.open_experiment()
        closed = False
        if trial is not None and trial.day < day and verdict in EXPERIMENT_RESULTS:
            self.port.save_experiment(replace(trial, result=verdict, result_day=day))
            data["experiment_result"] = verdict
            closed = True
        raw = cast(Mapping[str, Any], given.get("experiment") or {})
        hypothesis, test, prediction = (
            _clean(raw.get(k, ""), 300) for k in ("hypothesis", "test", "prediction")
        )
        kept = (  # o caderno completo (decisão 35): o mesmo experimento continua aberto
            self.settings.full_notebook
            and trial is not None
            and not closed
            and trial.hypothesis == hypothesis
        )
        if hypothesis and not kept:
            self.port.save_experiment(Experiment(day, hypothesis, test, prediction))
            data["experiment"] = {"hypothesis": hypothesis, "test": test, "prediction": prediction}

    def apply_reflection(
        self,
        request: ModelRequest,
        response: ModelResponse,
        clock: Clock,
        day: int,
        days: Sequence[int] | None = None,
    ) -> Reflection | None:
        """A resposta da reflexão vira crenças guardadas e eventos; `None` sem a ferramenta. Na
        revisão de vários dias, `day` é o mais novo e `days` vai no evento."""
        name = str((self.settings.profile.review_tool or REFLECT_TOOL)["name"])
        chosen = next((t for t in response.tool_uses() if t.get("name") == name), None)
        if chosen is None:
            return None
        given = cast(Mapping[str, Any], chosen.get("input") or {})
        if response.stop_reason == "max_tokens" or not str(given.get("summary", "")).strip():
            return None  # cortada no meio: nada se guarda, e a manhã tenta de novo
        revisions: list[BeliefRevision] = []
        for raw in cast(Sequence[Mapping[str, Any]], given.get("beliefs") or ()):
            statement = " ".join(str(raw.get("statement", "")).split())[:500]
            if not statement:
                continue
            status = str(raw.get("status", "confirmed"))
            if status not in ("new", "confirmed", "weakened", "retracted"):
                status = "confirmed"
            evidence = tuple(
                " ".join(str(e).split())[:300]
                for e in cast(Sequence[Any], raw.get("evidence") or ())
                if str(e).strip()
            )[:20]
            belief_id = str(raw.get("id") or "").strip() or None
            reason = " ".join(str(raw.get("reason", "")).split())[:500] or None
            try:
                confidence = min(1.0, max(0.0, float(raw.get("confidence", 0.5))))
            except TypeError, ValueError:
                confidence = 0.5
            revisions.append(
                BeliefRevision(
                    statement,
                    round(confidence, 2),
                    evidence,
                    status,
                    reason,
                    belief_id,
                )
            )
        summary = _clean(given.get("summary", ""), 2000) or "(sem resumo)"
        plan = _clean(given.get("plan", ""), 1000) or None
        reflection = Reflection(
            day, clock.tick, summary, plan, tuple(revisions), request_sha256(request)
        )
        changes = self.port.save_reflection(reflection)
        counts = {"formed": 0, "updated": 0, "retracted": 0}
        for change in changes:
            counts[change.kind] += 1
            self._events.append(
                self._belief_event(change.kind, change.belief, change.previous_confidence)
            )
        data: dict[str, Any] = {
            "avatar_id": self.avatar_id,
            "day": day,
            "summary": summary,
            "beliefs": {**counts, "total": len(self.port.beliefs())},
            "prompt_sha256": reflection.prompt_sha256,
        }
        if plan:
            data["plan"] = plan
        if days:
            data["days"] = sorted(days)
        if self.settings.experiments:
            self._experiment(given, day, data)
        self._events.insert(
            len(self._events) - len(changes),
            {"type": "campsverso.memory.reflected.v1", "data": data},
        )
        self.reflect_due = None
        self.fresh = True
        return reflection

    def _belief_event(self, kind: str, belief: Belief, previous: float | None) -> dict[str, Any]:
        data: dict[str, Any] = {
            "avatar_id": self.avatar_id,
            "belief_id": belief.belief_id,
            "statement": belief.statement,
        }
        if kind != "retracted":
            data["evidence"] = list(belief.evidence)
            data["source"] = {
                "kind": belief.source_kind,
                **({"by": belief.source_by} if belief.source_by else {}),
            }
            data["confidence"] = (
                belief.confidence
                if kind == "formed"
                else {
                    "before": previous if previous is not None else belief.confidence,
                    "after": belief.confidence,
                }
            )
        if belief.reason:
            data["reason"] = belief.reason
        return {"type": f"campsverso.memory.belief.{kind}.v1", "data": data}
