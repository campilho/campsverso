"""Gateway: o mundo para a UI e os comandos do operador para o kernel (ADR-0022, ADR-0050).

- Lê `world`, `agent` de todos os avatares, `internal` e `observer` com consumidores duráveis. Só
  `world` e `agent` entram na projeção; `internal` e `observer` só vão para a linha do tempo do
  operador.
- O operador vê tudo; o jogador vê o que o avatar dele percebe (ADR-0072, decisão 8): o estado
  recortado pela regra da percepção e, do `agent`, só os eventos do avatar dele.
- A projeção e o que já foi visto vão para um arquivo antes de cada confirmação, como na
  percepção: se o gateway cair, volta de onde parou.
- Cada conexão recebe um `welcome` com o estado e a linha do tempo recente, filtrada pela visão,
  e depois um `update` a cada `flush_seconds` com novidade: merge patch do estado e eventos.
- Os fatos da conversa (as falas, os recados, as mãos, o quadro) ficam também à parte, os 200
  últimos, num arquivo próprio: a linha do tempo leva todos os tipos e só os 500 últimos, na
  memória, e a conversa sumia com fatos novos ou com o gateway que reinicia (o M29, passo 7b).
- Comandos chegam como `campsverso.realtime.command.v1`. O gateway monta o envelope, valida contra
  o contrato, grava o seq que ele gasta e publica. Quem aceita ou recusa no mundo é o kernel, com
  um evento.
"""

import asyncio
import contextlib
import json
import re
from collections import deque
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from typing import Any, cast

from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_gateway.state import guest_state, merge_diff, observer_state, player_state
from campsverso_ports import (
    BlobStore,
    BusUnavailableError,
    ConnectionClosedError,
    Consumer,
    Envelope,
    EnvelopeValidator,
    EventBus,
    IdGenerator,
    Message,
    Permissions,
    Person,
    RealtimeConnection,
    Role,
    Subscription,
    Telemetry,
    View,
    WallClock,
)
from campsverso_world_view import OBSERVER_PROJECTED, Projection

WELCOME = "campsverso.realtime.welcome.v1"
UPDATE = "campsverso.realtime.update.v1"
COMMAND = "campsverso.realtime.command.v1"
REPLY = "campsverso.realtime.reply.v1"
NOTICE = "campsverso.realtime.notice.v1"
ALERTS = "campsverso.realtime.alerts.v1"
# A chave do alerta (o pattern do contrato, `tipo:nome`), lida em duas partes pelo primeiro ":":
# cada parte é uma classe só, e a leitura fica linear, sem o retrocesso que o CodeQL aponta.
ALERT_KIND = re.compile(r"[a-z0-9_]+")
ALERT_NAME = re.compile(r"[A-Za-z0-9_.:-]+")
MAX_ALERTS = 32  # o maxItems do contrato
NOTICE_KINDS = ("troca", "espera", "volta")


def _alert_key(key: str) -> bool:
    kind, colon, name = key.partition(":")
    return bool(colon) and bool(ALERT_KIND.fullmatch(kind)) and bool(ALERT_NAME.fullmatch(name))


NOTICE_SECONDS = 120.0  # quanto tempo o último aviso vai no welcome de quem reconecta

# O relógio é só do operador (ADR-0050); jogar, assumir e devolver valem nas duas visões (ADR-0051).
CLOCK_COMMANDS = tuple(
    f"campsverso.cmd.clock.{verb}.v1"
    for verb in ("pause", "resume", "step", "set_scale", "set_mode")
)
PROPOSE = "campsverso.cmd.action.propose.v1"
POSSESS = "campsverso.cmd.avatar.possess.v1"
RELEASE = "campsverso.cmd.avatar.release.v1"
PLAY_COMMANDS = (PROPOSE, POSSESS, RELEASE)
# A homologação do ramo de um projeto (o M35, ADR-0106): nenhuma tela manda estes dois, só o
# supervisor, por esta máquina.
HOMOLOGATE = "campsverso.cmd.office.project.homologate.v1"
HOMOLOGATION_FAIL = "campsverso.cmd.office.homologation.fail.v1"
SUPERVISOR = "human/supervisor"  # quem roda o supervisor é o operador desta máquina
PROJECT_OPEN = ("planejando", "em_andamento", "homologado", "pausado")
# Os tetos do orçamento com o mundo vivo, só pela tela do operador (ADR-0080), e o "Ligar o
# telefone", que pede o código de pareamento à central (o M29, ADR-0098).
BUDGET_SET = "campsverso.cmd.ops.budget.set.v1"
PHONE_PAIR = "campsverso.cmd.ops.phone.pair.v1"
COMMANDS: Mapping[View, tuple[str, ...]] = {
    "player": PLAY_COMMANDS,
    "operator": (*CLOCK_COMMANDS, *PLAY_COMMANDS, BUDGET_SET, PHONE_PAIR),
}
# No sandbox, quem joga também opera: pausar e mudar a velocidade pela tela do jogador (ADR-0074,
# decisão 16). Avançar tick a tick e trocar o modo seguem só do operador.
PLAYER_CLOCK = tuple(f"campsverso.cmd.clock.{verb}.v1" for verb in ("pause", "resume", "set_scale"))
# Quem joga pelo browser sem o login: a mesma pessoa, nas duas visões (ADR-0051). Com o login (o
# M33, ADR-0104), o controlador e o autor de cada comando são a pessoa da tela, `human/<login>`.
HUMAN_ID = "human/camps-browser"
# Os papéis de `config/papeis.yaml`, para quem não os passa (os testes); um teste confere os dois.
_ALL = frozenset((*CLOCK_COMMANDS, *PLAY_COMMANDS, BUDGET_SET, PHONE_PAIR))
_EVERYTHING = frozenset({"ficha", "instrucoes", "memorias"})  # as partes da ficha (o M34)
# As ações do projeto (o M35, ADR-0106) e da abertura dele (o M37, ADR-0108): só o proprietário e o
# operador.
PROJECT_ACTIONS = frozenset(
    (
        *("open_project", "approve_plan", "adjust_project", "archive_project"),
        *("request_project", "answer_question", "retry_spec", "set_limits", "close_meeting"),
    )
)
# O acervo (o M36, ADR-0107): o operador aprova o comum; uma regra da casa, só o proprietário.
_FOS_PLAYER = frozenset({"ask", "read", "propose"})
_FOS_OPERATOR = _FOS_PLAYER | {"read_reserved", "pending", "approve", "memories", "log"}
_FOS_OWNER = _FOS_OPERATOR | {"approve_rule", "reserve", "discard"}
DEFAULT_ROLES: Mapping[Role, Permissions] = {
    "owner": Permissions(
        views=("operator", "player"), commands=_ALL, take=True, fichas=_EVERYTHING, fos=_FOS_OWNER
    ),
    "operator": Permissions(
        views=("operator", "player"), commands=_ALL, fichas=_EVERYTHING, fos=_FOS_OPERATOR
    ),
    "player": Permissions(
        views=("player",),
        commands=frozenset(PLAY_COMMANDS),
        fichas=frozenset({"ficha", "instrucoes"}),
        denied_actions=PROJECT_ACTIONS,
        fos=_FOS_PLAYER,
    ),
    "guest": Permissions(
        views=("player",), commands=frozenset(), guest=True, denied_actions=PROJECT_ACTIONS
    ),
}
GUEST = "guest"  # a chave do estado do convidado, ao lado das duas visões
REVIEWER = "reviewer"  # a do jogador que revisa o acervo: a mesma, com o selo do FOS (ADR-0107)
VISIBLE: Mapping[View, frozenset[str]] = {
    "player": frozenset({"world", "agent"}),
    "operator": frozenset({"world", "agent", "internal", "observer"}),
}
# As fotos da percepção são para os controladores: pesadas e sem uso na tela.
SKIPPED = frozenset({"campsverso.perception.delivered.v1"})
PROJECTED = ("world", "agent")
# Do observer, só o caderno e o custo entram na projeção (ADR-0060, ADR-0074; a lista é da
# world-view). Fora da projeção, a reentrega se reconhece pelo id do evento, não pelo seq: no
# observer, o runner e o medidor do mesmo controlador têm o mesmo source e contadores próprios, e o
# seq de um controlador volta a zero quando ele reinicia (o sandbox que retoma, ADR-0074).
RECENT_IDS = 4096  # os ids recentes guardados: a reentrega do JetStream é do que ainda não teve ack
QUEUE_LIMIT = 2000  # mensagens esperando uma UI lenta; acima disso, a conexão cai
PULSE = "campsverso.live.kernel.v1"
GUARD_PULSE = "campsverso.live.budget.v1"
LINE_PULSE = "campsverso.live.phone.v1"
FOS_PULSE = "campsverso.live.knowledge.v1"
COMMAND_REJECTED = "campsverso.world.command.rejected.v1"
WORKSHOP = "campsverso.workshop."  # os fatos da oficina, que o jogador também vê (ADR-0089)
# O recado do telefone (ADR-0098): `observer`, para nenhuma mente o ler, e na tela do gerente.
PHONE_NOTED = "campsverso.office.phone.noted.v1"
# Os fatos da conversa da tela (o M29, o passo 7b): as falas, os recados do telefone e os fatos do
# quadro, da convocação, da luz, da mão e da visita, guardados à parte da linha do tempo.
TALK = re.compile(
    r"^campsverso\.(avatar\.spoke|office\.phone\.noted"
    r"|office\.(ticket|staff|light|hand|visit)\.[a-z_]+)\.v\d+$"
)
TALK_LIMIT = 200
# As instruções de cada mente (o M34, ADR-0105, decisão 7): o gateway guarda a última de cada
# avatar, num arquivo próprio, para a ficha da tela; o fato não vai para a linha do tempo.
INSTRUCTIONS = "campsverso.cognition.instructions.published.v1"
# A pergunta das memórias à mente, pelo NATS: o assunto, os tipos e quanto o gateway espera.
MEMORIES_ASK = "campsverso.live.memories.ask.v1"
MEMORIES = "campsverso.live.memories.v1"
MEMORIES_SECONDS = 3.0
KNOWLEDGE_ASK = "campsverso.live.knowledge.ask.v1"
KNOWLEDGE_REPLY = "campsverso.live.knowledge.reply.v1"
KNOWLEDGE_SECONDS = 10.0
UPLOAD_SECONDS = 80.0  # a leitura tem 60 s; a permissão de responder, 90 s
PULSES_TO_SILENCE = 3  # pulsos perdidos até o kernel ficar "sem sinal" (ADR-0051)
# Uma sessão na oficina conta como em andamento até 5 minutos simulados depois do último passo que
# não foi a entrega: a troca de versão espera o dev terminar (ADR-0083).
BUSY_MINUTES = 5
# O gerente assumido sem tela (o plano do M32, §7): a última tela fechou, e a posse não volta
# sozinha. Em 12/dez, a tela foi fechada sem o "Soltar o gerente", e a pergunta da Lívia só foi ao
# celular quatro horas depois: com o humano no gerente, a mente dele não telefona. Os tempos vêm
# da configuração (`gateway.release` no ambiente).


@dataclass(eq=False)
class _Client:
    connection: RealtimeConnection
    avatar_id: str  # o avatar do jogador: só os eventos `agent` dele chegam à visão do jogador
    view: View  # a que o papel permite, e não a que o endereço pediu (o M33)
    commands: tuple[str, ...]  # os da visão que o papel também tem
    guest: bool = False  # só assiste
    reviews: bool = False  # aprova no acervo: vê o selo do FOS 9000 (o M36)
    queue: asyncio.Queue[Message] = field(
        default_factory=lambda: asyncio.Queue[Message](QUEUE_LIMIT)
    )
    sent: set[str] = field(default_factory=set[str])  # ids dos comandos que esta conexão mandou

    @property
    def person(self) -> Person:
        return self.connection.person

    @property
    def state_key(self) -> str:
        if self.guest:
            return GUEST
        return REVIEWER if self.reviews and self.view == "player" else self.view

    def sees(self, envelope: Envelope) -> bool:
        """O que a visão vê, mais a recusa dos próprios comandos: quem joga precisa saber por que
        o kernel não aceitou o seu "Assumir", mesmo sem ver os eventos `observer` (ADR-0051). E a
        oficina: o computador do dev fica na sala, e o gerente acompanha o trabalho (ADR-0089). E o
        recado que o usuário mandou pelo telefone, que fica na tela do escritório (ADR-0098)."""
        data: Mapping[str, Any] = envelope["data"]
        if envelope["visibility"] in VISIBLE[self.view]:
            mine = data.get("avatar_id") in (None, self.avatar_id)
            return self.view == "operator" or envelope["visibility"] != "agent" or mine
        if str(envelope["type"]).startswith(WORKSHOP):
            return True
        if envelope["type"] == PHONE_NOTED:  # o recado do usuário não é para o convidado
            return not self.guest
        return envelope["type"] == COMMAND_REJECTED and data.get("command_id") in self.sent


def _order(envelope: Envelope) -> tuple[int, str, int]:
    return int(envelope.get("tick") or 0), str(envelope["source"]), int(envelope["seq"])


class GatewayService:
    def __init__(
        self,
        worldid: str,
        avatar_id: str,
        cartridge: str,
        bus: EventBus,
        blobs: BlobStore,
        clock: WallClock,
        ids: IdGenerator,
        telemetry: Telemetry,
        validator: EnvelopeValidator,
        *,
        flush_seconds: float = 0.1,
        timeline: int = 500,
        player_clock: bool = False,
        build: Mapping[str, str] | None = None,
        screen: Mapping[str, str] | None = None,
        release_after: float | None = None,
        idle_release_seconds: int | None = None,
        roles: Mapping[Role, Permissions] | None = None,
        names: Callable[[], Mapping[str, str]] | None = None,
        login_required: bool = False,
    ) -> None:
        self._roles = roles or DEFAULT_ROLES  # o M33 (ADR-0104)
        self._names = names  # login -> o nome que a tela mostra, para "o gerente está com Fulano"
        self._login_required = login_required  # a tela só mostra o "Sair" com ele (a tela 6)
        self._build = None if build is None else dict(build)  # a placa (ADR-0083)
        self._screen = None if screen is None else dict(screen)  # a tela do cartucho (ADR-0109)
        self._commands: Mapping[View, tuple[str, ...]] = {
            **COMMANDS,
            "player": (*PLAYER_CLOCK, *PLAY_COMMANDS) if player_clock else PLAY_COMMANDS,
        }
        self._worldid = worldid
        self._avatar = avatar_id
        self._cartridge = cartridge
        self._bus = bus
        self._blobs = blobs
        self._clock = clock
        self._notice: tuple[float, Message] | None = None  # o último aviso e quando chegou
        self._alerts: dict[str, str] = {}  # os alertas de agora (ADR-0100), do mais antigo ao novo
        self._ids = ids
        self._telemetry = telemetry
        self._validator = validator
        self._flush_seconds = flush_seconds
        self._key = f"{worldid}/gateway.json"
        self._talk_key = f"{worldid}/gateway-talk.json"
        self._talk: deque[Envelope] = deque(maxlen=TALK_LIMIT)
        self._talk_ids: set[str] = set()
        self.projection = Projection()
        self._recent: deque[str] = deque(maxlen=RECENT_IDS)  # ids vistos fora da projeção
        self._recent_ids: set[str] = set()
        self._out_seq = 0  # seq dos comandos publicados pelo gateway
        self._instructions_key = f"{worldid}/gateway-instrucoes.json"
        self._instructions: dict[str, dict[str, Any]] = {}
        self._load()
        self._load_talk()
        self._load_instructions()
        self._timeline: deque[Envelope] = deque(maxlen=timeline)
        self._pending: list[Envelope] = []
        self._clients: set[_Client] = set()
        self._consumers: list[Consumer] = []
        self._live: Subscription | None = None
        self._guard_live: Subscription | None = None
        self._guard: dict[str, Any] | None = None  # o último sinal da guarda e quando chegou
        self._line_live: Subscription | None = None
        self._line: dict[str, Any] | None = None  # o último sinal da central do telefone
        self._fos_live: Subscription | None = None
        self._fos: dict[str, Any] | None = None  # o último sinal do FOS 9000 (o M36)
        self._pulse: dict[str, Any] | None = None  # o último pulso e quando chegou
        self._states = self._views()  # como ficou no último flush, por visão
        self._flusher: asyncio.Task[None] | None = None
        self.failure: BaseException | None = None
        # Solta o avatar do jogador quando nenhuma tela fica conectada por tanto tempo; None: nunca.
        self._release_after = release_after
        # E a tela solta sozinha depois de tanto tempo sem uso (vai no welcome); None: nunca.
        self._idle_release = idle_release_seconds
        self._releaser: asyncio.Task[None] | None = None

    # ------------------------------------------------------------- estado em arquivo

    def _load(self) -> None:
        try:
            raw = json.loads(self._blobs.get(self._key))
        except FileNotFoundError, KeyError:
            return
        self.projection = Projection(raw)
        own = raw.get("gateway", {})
        for event_id in cast(list[str], own.get("recent", [])):
            self._remember(str(event_id))
        self._out_seq = int(own.get("out_seq", 0))

    def _load_talk(self) -> None:
        try:
            raw = json.loads(self._blobs.get(self._talk_key))
        except FileNotFoundError, KeyError:
            return
        for envelope in cast(list[Envelope], raw.get("events", [])):
            self._keep_talk(envelope)

    def _keep_talk(self, envelope: Envelope) -> bool:
        """Guarda um fato da conversa, uma vez só: a reentrega do JetStream não o repete."""
        event_id = str(envelope["id"])
        if not TALK.match(str(envelope["type"])) or event_id in self._talk_ids:
            return False
        if len(self._talk) == self._talk.maxlen:
            self._talk_ids.discard(str(self._talk[0]["id"]))
        self._talk.append(envelope)
        self._talk_ids.add(event_id)
        return True

    def _load_instructions(self) -> None:
        try:
            raw = json.loads(self._blobs.get(self._instructions_key))
        except FileNotFoundError, KeyError:
            return
        self._instructions = {str(k): dict(v) for k, v in dict(raw.get("avatars", {})).items()}

    def _keep_instructions(self, envelope: Envelope) -> None:
        data = cast(Mapping[str, Any], envelope["data"])
        kept = {**data, "time": envelope.get("time"), "simtime": envelope.get("simtime")}
        self._instructions[str(data["avatar_id"])] = kept
        document = {"avatars": self._instructions}
        text = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
        self._blobs.put(self._instructions_key, text.encode())

    def instructions(self, avatar_id: str) -> Mapping[str, Any] | None:
        """As últimas instruções que a mente do avatar publicou, ou None (sem mente)."""
        return self._instructions.get(avatar_id)

    async def memories(self, avatar_id: str, day: int | None = None) -> Mapping[str, Any] | None:
        """As memórias do avatar, perguntadas à mente dele pelo NATS (o M34, ADR-0105, decisão 7);
        o dia de hoje do mundo quando a tela não diz. None quando nenhuma mente responde."""
        ask = {
            "type": MEMORIES_ASK,
            "worldid": self._worldid,
            "avatar_id": avatar_id,
            "day": self.projection.day if day is None else day,
        }
        where = f"campsverso.{self._worldid}.live.mind.memories.{avatar_id}"
        try:
            reply = await self._bus.ask(where, ask, MEMORIES_SECONDS)
        except BusUnavailableError:
            return None
        if reply.get("type") != MEMORIES or reply.get("avatar_id") != avatar_id:
            self._telemetry.warning("gateway.memories_refused", avatar=avatar_id)
            return None
        return reply

    def _save_talk(self) -> None:
        data = json.dumps({"events": list(self._talk)}, ensure_ascii=False, separators=(",", ":"))
        self._blobs.put(self._talk_key, data.encode())

    def _save(self) -> None:
        document = {
            **self.projection.export(),
            "gateway": {"recent": list(self._recent), "out_seq": self._out_seq},
        }
        data = json.dumps(document, ensure_ascii=False, separators=(",", ":"))
        self._blobs.put(self._key, data.encode())

    # ------------------------------------------------------------- ciclo de vida

    async def start(self) -> None:
        w = self._worldid
        patterns = {
            "world": f"campsverso.{w}.world.>",
            "agent": f"campsverso.{w}.agent.*.>",  # todos os avatares (ADR-0072)
            "internal": f"campsverso.{w}.internal.>",
            "observer": f"campsverso.{w}.observer.>",
        }
        for stream, pattern in patterns.items():
            handler = partial(self._on_batch, stream)
            # O consumidor do agent mudou de filtro com os ajudantes: outro nome, outro durável.
            durable = f"gateway-{w}-{'agents' if stream == 'agent' else stream}"
            self._consumers.append(await self._bus.consume(pattern, durable, handler))
        self._live = await self._bus.subscribe(f"campsverso.{w}.live.kernel", self._on_pulse)
        self._guard_live = await self._bus.subscribe(f"campsverso.{w}.live.budget", self._on_guard)
        self._line_live = await self._bus.subscribe(f"campsverso.{w}.live.phone", self._on_line)
        self._fos_live = await self._bus.subscribe(f"campsverso.{w}.live.knowledge", self._on_fos)
        self._flusher = asyncio.create_task(self._flush_loop())
        self._schedule_release()  # a tela que fechou antes de o gateway subir (a troca de versão)

    async def stop(self) -> None:
        if self._releaser is not None:
            self._releaser.cancel()
        if self._flusher is not None:
            self._flusher.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._flusher
        for consumer in self._consumers:
            await consumer.unsubscribe()
        self._consumers.clear()
        for live in (self._live, self._guard_live, self._line_live, self._fos_live):
            if live is not None:
                await live.unsubscribe()
        self._live = self._guard_live = self._line_live = self._fos_live = None

    async def caught_up(self) -> None:
        """Todos os streams entregues até agora já estão na projeção (para testes e para subir)."""
        for consumer in self._consumers:
            await consumer.caught_up()

    # ------------------------------------------------------------- eventos

    async def _on_batch(self, stream: str, batch: Sequence[tuple[str, Envelope]]) -> None:
        try:
            talked = False
            for _, envelope in batch:
                if envelope["type"] in SKIPPED or self._seen_before(stream, envelope):
                    continue
                if envelope["type"] == INSTRUCTIONS:  # para a ficha, e não para a linha do tempo
                    self._remember(str(envelope["id"]))
                    self._keep_instructions(envelope)
                    continue
                talked = self._keep_talk(envelope) or talked
                if stream in PROJECTED:
                    self.projection.apply(stream, envelope)
                else:
                    self._remember(str(envelope["id"]))
                    if str(envelope["type"]).startswith(OBSERVER_PROJECTED):
                        self.projection.apply(stream, envelope)
                self._pending.append(envelope)
            if talked:  # antes do estado: a reentrega de um fato já guardado não o repete
                self._save_talk()
            self._save()
        except Exception as error:
            self.failure = error
            raise

    async def _on_pulse(self, _: str, message: Envelope) -> None:
        """O pulso do kernel: fica só na memória; nada dele vai para o arquivo do gateway."""
        if message.get("type") != PULSE or not isinstance(message.get("tick"), int):
            return
        self._pulse = {
            "tick": int(message["tick"]),
            "sim_time": message.get("sim_time"),
            "every": float(message.get("pulse_seconds") or 1.0),
            "at": self._clock.monotonic(),
        }

    async def _on_guard(self, _: str, message: Envelope) -> None:
        """O sinal de vida da guarda de orçamento (ADR-0080): como o pulso, só na memória."""
        if message.get("type") != GUARD_PULSE or not isinstance(message.get("limits"), Mapping):
            return
        self._guard = {"message": dict(message), "at": self._clock.monotonic()}

    def _guard_state(self) -> dict[str, Any] | None:
        """Os tetos, o gasto e o que está estourado; `alive` é falso depois de 3 sinais perdidos."""
        if self._guard is None:
            return None
        message = cast(Mapping[str, Any], self._guard["message"])
        every = float(message.get("pulse_seconds") or 5.0)
        silent = self._clock.monotonic() - self._guard["at"] > PULSES_TO_SILENCE * every
        state: dict[str, Any] = {
            "alive": not silent,
            "limits": dict(cast(Mapping[str, Any], message["limits"])),
            "spent_total_usd": float(message.get("spent_total_usd") or 0.0),
            "exceeded": [str(x) for x in cast(list[Any], message.get("exceeded") or [])],
        }
        for key in ("spent_day_usd", "day", "projects"):  # os projetos: o gasto e o teto (o M35)
            if message.get(key) is not None:
                state[key] = message[key]
        if message.get("stopped"):  # o freio das mentes, o `/parar` do telefone (o M29)
            state["stopped"] = True
        return state

    async def _on_line(self, _: str, message: Envelope) -> None:
        """O sinal de vida da central do telefone (o M29): como o da guarda, só na memória. O
        código de pareamento que ele traz não vai para o arquivo do gateway nem para o log."""
        if message.get("type") != LINE_PULSE or not isinstance(message.get("paired"), bool):
            return
        self._line = {"message": dict(message), "at": self._clock.monotonic()}

    def _line_state(self) -> dict[str, Any] | None:
        """Se há telefone pareado e o código de agora; `alive` é falso depois de 3 sinais perdidos,
        e aí o código sai da tela: sem a central, ninguém o confere."""
        if self._line is None:
            return None
        message = cast(Mapping[str, Any], self._line["message"])
        every = float(message.get("pulse_seconds") or 5.0)
        alive = self._clock.monotonic() - self._line["at"] <= PULSES_TO_SILENCE * every
        state: dict[str, Any] = {"alive": alive, "paired": bool(message["paired"])}
        if alive and not state["paired"] and message.get("code") and message.get("expires_at"):
            state["code"], state["expires_at"] = message["code"], message["expires_at"]
        return state

    async def _on_fos(self, _: str, message: Envelope) -> None:
        """O sinal de vida do FOS 9000 (o M36, ADR-0107): como o da guarda, só na memória."""
        if message.get("type") != FOS_PULSE or not isinstance(message.get("waiting"), int):
            return
        self._fos = {"message": dict(message), "at": self._clock.monotonic()}

    def _fos_state(self) -> dict[str, Any] | None:
        """A máquina da sala; sem sinal, ela fica parada."""
        if self._fos is None:
            return None
        message = cast(Mapping[str, Any], self._fos["message"])
        every = float(message.get("pulse_seconds") or 5.0)
        alive = self._clock.monotonic() - self._fos["at"] <= PULSES_TO_SILENCE * every
        return {
            "alive": alive,
            "state": str(message["state"]) if alive else "parado",
            "waiting": int(message["waiting"]),
        }

    async def knowledge(
        self, person: Person, body: Mapping[str, Any], *, upload: bool = False
    ) -> Mapping[str, Any] | None:
        """Um pedido da pessoa ao acervo (o M36, ADR-0107), com os direitos do papel dela: quem
        confere é o serviço. Ler um arquivo demora mais, num assunto à parte. None quando o serviço
        não responde."""
        ask = {
            **body,
            "type": KNOWLEDGE_ASK,
            "worldid": self._worldid,
            "who": person.login,
            "rights": sorted(self._roles[person.role].fos),
        }
        where, seconds = ("upload", UPLOAD_SECONDS) if upload else ("ask", KNOWLEDGE_SECONDS)
        try:
            reply = await self._bus.ask(
                f"campsverso.{self._worldid}.live.knowledge.{where}", ask, seconds
            )
        except BusUnavailableError:
            return None
        return reply if reply.get("type") == KNOWLEDGE_REPLY else None

    def health(self) -> dict[str, Any]:
        """O que o `/health` diz ao supervisor do escritório vivo (ADR-0083): o tick, o pulso do
        kernel, se um dev está numa sessão na oficina, o projeto aberto (o M35) e a versão."""
        return {
            "tick": self.projection.tick,
            "pulse": self._pulse_state(),
            "busy": self._busy(),
            "project": self._project(),
            **({} if self._build is None else {"build": self._build}),
        }

    def _project(self) -> dict[str, Any] | None:
        """O projeto aberto, para o supervisor homologar a ponta do ramo dele: um por vez no M35."""
        for project_id, entity in sorted(self.projection.entities.items()):
            about = cast(Mapping[str, Any], entity.get("attributes") or {})
            if entity.get("kind") == "project" and about.get("estado") in PROJECT_OPEN:
                return {
                    "id": project_id,
                    "title": about.get("titulo"),
                    "state": about.get("estado"),
                    "branch": about.get("ramo"),
                    "head": about.get("topo"),
                    "homologated": about.get("homologado_topo"),
                    "failed": about.get("falhou_topo"),
                    "complete": self._complete(project_id),
                    # O mundo do projeto e os testes da tela dele (ADR-0109); sem eles, o demo.
                    "world": about.get("mundo_demo"),
                    "tests": about.get("testes_tela"),
                }
        return None

    def _complete(self, project_id: str) -> bool:
        """Todos os pedidos do projeto aceitos ou arquivados: a homologação da ponta vale como a
        final, com o gabarito. O conserto da própria ponta não conta: se ela passar de novo, ele
        sai do quadro (a ADR-0112). Quem decide é o kernel, pela mesma conta."""
        entities = self.projection.entities
        owner = cast(Mapping[str, Any], entities[project_id]["attributes"])
        if owner.get("estado") == "planejando":
            return False
        head = owner.get("topo")
        states = [
            about.get("estado")
            for entity in entities.values()
            if entity.get("kind") == "ticket"
            and (about := cast(Mapping[str, Any], entity.get("attributes") or {})).get("projeto")
            == project_id
            and (head is None or about.get("conserta_topo") != head)
        ]
        return bool(states) and all(state in ("aceito", "arquivado") for state in states)

    async def homologation(self, given: Mapping[str, Any]) -> str | None:
        """O resultado da homologação da ponta do ramo de um projeto, do supervisor (o M35,
        ADR-0106): vira o comando ao kernel, que decide. None se saiu, ou o motivo."""
        data = {"project_id": given.get("project_id"), "head": given.get("head")}
        passed = given.get("passed")
        if not isinstance(passed, bool):
            return "passed é sim ou não"
        command = HOMOLOGATE if passed else HOMOLOGATION_FAIL
        if not passed:
            data["report"] = given.get("report")
        reply = await self._send("homologacao", command, data, SUPERVISOR)
        if reply.get("ok"):
            return None
        return str(cast(Mapping[str, Any], reply["error"])["message"])

    def notice(self, given: Mapping[str, Any]) -> str | None:
        """Um aviso do supervisor para as telas (a parte 5 do M25): a troca de versão que vem, a
        que espera o dev, a volta. Vai a todas as telas conectadas; None se saiu, ou o motivo."""
        kind, text = given.get("kind"), given.get("text")
        if kind not in NOTICE_KINDS:
            return f"kind é um de {list(NOTICE_KINDS)}"
        if not isinstance(text, str) or not 0 < len(text) <= 300:
            return "text é uma frase de até 300 caracteres"
        message: Message = {"type": NOTICE, "kind": kind, "text": text}
        commit = given.get("commit")
        if isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit):
            message["commit"] = commit
        prs = given.get("pull_requests")
        if isinstance(prs, list):
            message["pull_requests"] = [int(n) for n in cast(list[Any], prs)[:100] if int(n) > 0]
        self._notice = (self._clock.monotonic(), message)
        for client in list(self._clients):
            self._enqueue(client, message)
        self._telemetry.info("gateway.notice", kind=kind, clients=len(self._clients))
        return None

    def alert(self, given: Mapping[str, Any]) -> str | None:
        """Um alerta do supervisor (ADR-0100): o que falta ou o que caiu fica na faixa das telas
        até sair, com `text` nulo. Vai a todas as telas a lista inteira; None se saiu, ou o
        motivo."""
        key, text = given.get("key"), given.get("text")
        if not isinstance(key, str) or len(key) > 100 or not _alert_key(key):
            return "key é como falta:docker ou servico:phone"
        if text is None:
            if self._alerts.pop(key, None) is None:
                return None  # já não estava: nada a mandar
        elif not isinstance(text, str) or not 0 < len(text) <= 300:
            return "text é uma frase de até 300 caracteres, ou nulo para tirar o alerta"
        elif self._alerts.get(key) == text:
            return None
        elif key not in self._alerts and len(self._alerts) >= MAX_ALERTS:
            return f"no máximo {MAX_ALERTS} alertas"
        else:
            self._alerts[key] = text
        message: Message = {"type": ALERTS, "alerts": self._alert_list()}
        for client in list(self._clients):
            self._enqueue(client, message)
        self._telemetry.info("gateway.alert", key=key, on=text is not None)
        return None

    def _alert_list(self) -> list[dict[str, str]]:
        return [{"key": key, "text": text} for key, text in self._alerts.items()]

    def _recent_notice(self) -> Message | None:
        if self._notice is None or self._clock.monotonic() - self._notice[0] > NOTICE_SECONDS:
            return None
        return self._notice[1]

    def _busy(self) -> bool:
        shop = self.projection.workshop
        if any(robot.get("state") == "working" for robot in shop.get("robots", {}).values()):
            return True
        # Desde o M32, a sessão é um fato (ADR-0103): aberta no pedido, em andamento; fechada, não,
        # e a troca não espera os 5 minutos depois do último passo. Os pedidos de antes da sessão
        # como fato não têm a contagem, e vale a janela dos passos.
        tickets = [
            cast(Mapping[str, Any], e.get("attributes") or {})
            for e in self.projection.entities.values()
            if e.get("kind") == "ticket"
        ]
        if any("sessoes" in attributes for attributes in tickets):
            return any(attributes.get("sessao") for attributes in tickets)
        tick_ms = int((self.projection.session or {}).get("tick_ms") or 60_000)
        window = BUSY_MINUTES * 60_000 // tick_ms
        return any(
            step.get("tool") != "pronto" and self.projection.tick - int(step["tick"]) <= window
            for step in shop.get("steps", {}).values()
        )

    def _pulse_state(self) -> dict[str, Any] | None:
        if self._pulse is None:
            return None
        silent = (
            self._clock.monotonic() - self._pulse["at"] > PULSES_TO_SILENCE * self._pulse["every"]
        )
        return {
            "tick": self._pulse["tick"],
            "sim_time": self._pulse["sim_time"],
            "alive": not silent,
        }

    def _seen_before(self, stream: str, envelope: Envelope) -> bool:
        if stream in PROJECTED:
            return self.projection.seen(stream, envelope)
        return str(envelope["id"]) in self._recent_ids

    def _remember(self, event_id: str) -> None:
        if len(self._recent) == self._recent.maxlen:
            self._recent_ids.discard(self._recent[0])
        self._recent.append(event_id)
        self._recent_ids.add(event_id)

    async def _flush_loop(self) -> None:
        while True:
            await asyncio.sleep(self._flush_seconds)
            self.flush()

    def _views(self) -> dict[str, dict[str, Any]]:
        pulse = self._pulse_state()
        fos = self._fos_state()
        player = player_state(self.projection, self._avatar, pulse, fos)
        return {
            "operator": observer_state(
                self.projection, pulse, self._guard_state(), self._line_state(), fos
            ),
            "player": player,
            REVIEWER: player if fos is None else {**player, "fos": fos},
            GUEST: guest_state(player),
        }

    def flush(self) -> None:
        """Manda o que mudou desde o último flush. Sem `await`: conexão nova não entra no meio."""
        states = self._views()
        patches = {view: merge_diff(self._states[view], states[view]) for view in states}
        events = sorted(self._pending, key=_order)
        self._pending = []
        if not any(patches.values()) and not events:
            return
        self._states = states
        self._timeline.extend(events)
        for client in list(self._clients):
            patch = patches[client.state_key]
            visible = [e for e in events if client.sees(e)]
            if patch or visible:
                self._enqueue(client, {"type": UPDATE, "patch": patch, "events": visible})

    # ------------------------------------------------------------- conexões

    async def handle(self, connection: RealtimeConnection) -> None:
        """Uma UI conectada: welcome, updates e os comandos que ela mandar, até desconectar."""
        client = self._client(connection)
        view = client.view
        person = client.person
        welcome: Message = {
            "type": WELCOME,
            "worldid": self._worldid,
            "view": view,
            "avatar_id": self._avatar,
            "person": {
                "login": person.login,
                "name": person.name,
                "role": person.role,
                "take": self._roles[person.role].take,
                "fos": sorted(self._roles[person.role].fos),
            },
            "login_required": self._login_required,
            **({} if self._names is None else {"people": dict(self._names())}),
            **({} if self._build is None else {"build": self._build}),
            **({} if self._screen is None else {"screen": self._screen}),
            **({} if (notice := self._recent_notice()) is None else {"notice": notice}),
            **({"alerts": self._alert_list()} if self._alerts else {}),
            **({} if self._idle_release is None else {"idle_release_seconds": self._idle_release}),
            "commands": list(client.commands),
            "state": self._states[client.state_key],
            "events": [e for e in self._talk_before() if client.sees(e)]
            + [e for e in self._timeline if client.sees(e)],
        }
        client.queue.put_nowait(welcome)
        self._clients.add(client)  # sem await desde o welcome: o próximo flush já vale para ela
        if self._releaser is not None and person.controller == self._holder():
            # Quem tem o avatar voltou: ele fica com essa pessoa.
            self._releaser.cancel()
            self._releaser = None
        self._telemetry.info(
            "gateway.connected", view=view, person=person.login, clients=len(self._clients)
        )
        writer = asyncio.create_task(self._write(client))
        try:
            async for message in connection.messages():
                reply = await self._command(client, message)
                if reply.get("ok"):
                    client.sent.add(str(reply["command_id"]))
                self._enqueue(client, reply)
        finally:
            self._clients.discard(client)
            writer.cancel()
            self._telemetry.info(
                "gateway.disconnected", view=view, person=person.login, clients=len(self._clients)
            )
            self._schedule_release()

    def _client(self, connection: RealtimeConnection) -> _Client:
        """A tela com a visão e os comandos que o papel permite: o `?view=` é só um pedido."""
        policy = self._roles[connection.person.role]
        view: View = cast(
            View, connection.view if connection.view in policy.views else policy.views[0]
        )
        commands = tuple(c for c in self._commands[view] if c in policy.commands)
        return _Client(
            connection,
            self._avatar,
            view,
            commands,
            guest=policy.guest,
            reviews="approve" in policy.fos,
        )

    def _holder(self) -> str | None:
        """O controlador humano que tem o avatar do jogador agora, ou None."""
        controller = self.projection.controllers.get(self._avatar) or {}
        return str(controller["id"]) if controller.get("type") == "human" else None

    def _holder_away(self) -> bool:
        holder = self._holder()
        return holder is not None and all(c.person.controller != holder for c in self._clients)

    def _schedule_release(self) -> None:
        """Sem nenhuma tela de quem tem o avatar, conta o tempo para soltá-lo (por pessoa, desde
        o M33: a tela de outra pessoa aberta não segura o assento de quem saiu)."""
        if self._release_after is None or self._releaser is not None or not self._holder_away():
            return
        self._releaser = asyncio.create_task(self._release_later(self._release_after))

    async def _release_later(self, seconds: float) -> None:
        """Passado o tempo sem a tela de quem tem o avatar, solta-o em nome dessa pessoa: ele volta
        à mente ou à rotina, como no "Soltar o gerente"."""
        await asyncio.sleep(seconds)
        self._releaser = None
        holder = self._holder()
        if holder is None or not self._holder_away():
            return
        reply = await self._send("soltar-sem-tela", RELEASE, {"avatar_id": self._avatar}, holder)
        self._telemetry.info(
            "gateway.released_without_screen",
            avatar=self._avatar,
            holder=holder,
            ok=bool(reply.get("ok")),
        )

    def _talk_before(self) -> list[Envelope]:
        """Os fatos da conversa mais velhos que a linha do tempo: os que ela já perdeu, ou de antes
        de o gateway reiniciar. Os que esperam o flush vão no próximo update, e não aqui."""
        shown = {str(e["id"]) for e in (*self._timeline, *self._pending)}
        return sorted((e for e in self._talk if str(e["id"]) not in shown), key=_order)

    def _enqueue(self, client: _Client, message: Message) -> None:
        try:
            client.queue.put_nowait(message)
        except asyncio.QueueFull:
            self._clients.discard(client)
            self._telemetry.warning("gateway.slow_client", view=client.view)
            task = asyncio.create_task(client.connection.close())
            task.add_done_callback(lambda _: None)

    async def _write(self, client: _Client) -> None:
        while True:
            message = await client.queue.get()
            try:
                await client.connection.send(message)
            except ConnectionClosedError:
                self._clients.discard(client)
                return

    # ------------------------------------------------------------- comandos

    def _reply(self, request_id: str, code: str, text: str) -> Message:
        return {
            "type": REPLY,
            "request_id": request_id,
            "ok": False,
            "error": {"code": code, "message": text[:500]},
        }

    async def _command(self, client: _Client, message: Message) -> Message:
        raw_id = message.get("request_id")
        request_id = raw_id if isinstance(raw_id, str) and 0 < len(raw_id) <= 64 else "desconhecido"
        command, data = message.get("command"), message.get("data")
        if message.get("type") != COMMAND or not isinstance(command, str):
            return self._reply(request_id, "invalid_message", "esperado um command com `command`")
        if not isinstance(data, Mapping):
            return self._reply(request_id, "invalid_message", "`data` precisa ser um objeto")
        if command not in client.commands:
            role, view = client.person.role, client.view
            return self._reply(
                request_id, "not_allowed", f"o papel {role}, na visão {view}, não manda {command}"
            )
        target = cast(Mapping[str, Any], data).get("avatar_id")
        action = cast(Mapping[str, Any], data).get("action")
        if command == PROPOSE and action in self._roles[client.person.role].denied_actions:
            # O projeto é do proprietário e do operador (o M35, ADR-0106), mesmo com o jogador
            # no gerente: o kernel confere o avatar, e o gateway, a pessoa.
            role = client.person.role
            return self._reply(request_id, "not_allowed", f"o papel {role} não faz {action}")
        if command in (POSSESS, RELEASE) and target != self._avatar:
            # A cadeira do jogador é uma só (ADR-0078): no escritório, o gerente, e nunca o dev.
            return self._reply(request_id, "not_allowed", f"esta tela só assume {self._avatar}")
        if "take" in data and (
            command not in (POSSESS, RELEASE) or not self._roles[client.person.role].take
        ):
            # Tomar o assento de outra pessoa é do proprietário (o M33, ADR-0104, decisão 4).
            return self._reply(request_id, "not_allowed", "só o proprietário toma um assento")
        return await self._send(
            request_id, command, dict(cast(Mapping[str, Any], data)), client.person.controller
        )

    async def _send(
        self, request_id: str, command: str, data: dict[str, Any], actor: str
    ) -> Message:
        """Monta, valida e publica um comando em nome de `actor` (a pessoa, `human/<login>`)."""
        envelope = self._envelope(actor, command, data)
        problems = self._validator.validate(envelope)
        if problems:
            text = "; ".join(str(p) for p in problems)
            return self._reply(request_id, "invalid_command", text)
        # O seq é gasto e gravado antes de sair: nem a volta de uma queda depois do publish nem
        # outro comando publicado enquanto este espera o servidor o repetem. Um seq que não saiu
        # fica de fora. Sem caixa de saída, como a da percepção: quem mandou vê a conexão cair e
        # manda de novo, e um comando velho não deve sair sozinho depois.
        self._out_seq += 1
        self._save()
        try:
            await self._bus.publish(subject(command, self._worldid), envelope)
        except BusUnavailableError as error:
            return self._reply(request_id, "unavailable", f"barramento indisponível: {error}")
        self._telemetry.info("gateway.command", command=command, id=envelope["id"])
        return {"type": REPLY, "request_id": request_id, "ok": True, "command_id": envelope["id"]}

    def _envelope(self, actor: str, command: str, data: dict[str, Any]) -> dict[str, Any]:
        """O envelope completo. Quem é o humano é o gateway que diz, nunca a UI (ADR-0051): o
        controlador e o autor são a pessoa da sessão (o M33)."""
        info = CONTRACT_TYPES[command]
        if command == POSSESS:
            data = {**data, "controller": {"type": "human", "id": actor}}
        envelope: dict[str, Any] = {
            "specversion": "1.0",
            "id": self._ids.new_id(),
            "source": f"/gateway/{self._worldid}",
            "type": command,
            "time": self._clock.now().isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "datacontenttype": "application/json",
            "dataschema": info.dataschema,
            "worldid": self._worldid,
            "cartridge": self.projection.cartridge or self._cartridge,
            "seq": self._out_seq,
            "actor": actor,
            "provenance": "simulated",
            "visibility": info.visibility,
            "data": data,
        }
        if command == PROPOSE:
            envelope |= {"controller": "human", "controllerid": actor}
        return envelope
