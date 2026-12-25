"""A central do telefone (o M29, ADR-0098; o plano, §3): a linha entre o escritório e o celular.

- **Ouve as mãos** (`office.hand.*`, com um consumidor durável, como o publicador). A mão que o
  gerente levou ao telefone (`hand.phoned`, o passo 4) vira uma mensagem (o dev, o pedido, a
  pergunta, os botões e o plano dele), que passa pelo robô `telefone` desta versão antes de entrar
  na fila: o veredito do computador do dev não vale. Só a mão ligada por um avatar de
  `phone.callers` sai; a mão só levantada fica na tela. A mão respondida ou vencida tira os botões
  da pergunta, ou cancela a que ainda não saiu.
- **Manda** o que está na fila, pelas regras da linha (`line.py`): o horário, a cota, o fusível e
  as tentativas. O livro grava cada passo antes dele.
- **Lê** a linha: grava o `update_id` antes de agir. De uma conversa que não é a do usuário, só o
  pareamento. Do usuário, o toque num botão e a resposta citando a pergunta viram o
  `cmd.office.hand.answer.v1`; os comandos (`commands.py`, o passo 5) viram o freio das mentes na
  guarda, a visita no kernel, o silêncio da linha e o `/estado`; o resto do texto é um recado
  (`cmd.office.phone.note.v1`), que fica na tela e nenhuma mente lê. Com o fusível aberto, só o
  `/religar` vale.
- **Responde:** o `/abrir` e o `/fechar` esperam o fato do kernel (pelo `causationid`) ou a recusa
  (`world.command.rejected`, pelo `command_id`), até 30 segundos; a resposta a uma mão que o kernel
  recusa também volta ao celular. A visita que acaba sozinha (o teto, a janela) avisa.
- **Avisa** (`alarms.py`): o teto de gasto, pelo sinal de vida da guarda, e a troca recusada, a
  volta e o laço de quedas, pelo diário do supervisor; o fusível de respostas de um dev, pela trava
  que a mente dele publica. Cada alarme sai uma vez, a qualquer hora.
- **Registra** (o passo 6): cada trava da linha vira o fato `office.limit.reached.v1` (a cota do
  dia, os fusíveis, as tentativas, o robô e a conversa de fora), e cada mensagem que sai ou chega, o
  `office.phone.sent.v1` ou o `office.phone.received.v1`, sem o texto. As travas do dia, de todos,
  vão ao `/estado`.
- **Resume o dia** (a criação do M29, o robô `resumo`): às 18:00 de São Paulo, nos dias em que um
  dev entrou pelo expediente (o fato `avatar.entered` com o motivo `expediente`: a central não
  conhece os feriados do cartucho, só os fatos), e a qualquer hora pelo `/resumo`. O texto é o do
  robô da versão do `main`, com o arquivo dos fatos do dia, e conta na cota como uma resposta.
- **Pareia pela tela** (o passo 7): o "Ligar o telefone" da tela do operador manda o
  `cmd.ops.phone.pair.v1`, que a central lê com um consumidor durável, como a guarda lê os tetos.
  Sem telefone pareado, ela gera o código de uma vez e o mostra só no sinal de vida dela
  (`live.phone`, que nenhum stream guarda e só o gateway ouve), a cada `PULSE_SECONDS` e logo depois
  de cada mudança. O código nunca vai ao registro nem a um fato.

A central monta o mundo dos fatos `world` (a projeção comum, ADR-0050, guardada em `mundo.json`)
só para o `/estado`, e nenhuma mente lê o que ela recebe: o que vem do celular entra no mundo pelo
kernel, que confere como confere a tela.
"""

import contextlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any, cast

from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_phone.alarms import (
    Alarm,
    budget_alarms,
    credit_alarm,
    project_name,
    supervisor_alarm,
    usd,
)
from campsverso_phone.commands import HELP, Command, parse
from campsverso_phone.line import Fuse, Line, LineRules, from_user
from campsverso_phone.pairing import Pairing, new_code
from campsverso_phone.status import LineState, day_left, status_text
from campsverso_ports import (
    BlobStore,
    BusUnavailableError,
    Consumer,
    DaySummary,
    Envelope,
    EventBus,
    IdGenerator,
    OutgoingKind,
    OutgoingRow,
    PhoneButton,
    PhoneCheck,
    PhoneError,
    PhoneLedger,
    PhoneMessage,
    PhonePort,
    PhoneUpdate,
    Subscription,
    SummaryError,
    Telemetry,
    WallClock,
)
from campsverso_world_view import Projection

PHONED = "campsverso.office.hand.phoned.v1"
ANSWERED = "campsverso.office.hand.answered.v1"
EXPIRED = "campsverso.office.hand.expired.v1"
ANSWER = "campsverso.cmd.office.hand.answer.v1"
# As perguntas da abertura de um projeto (o M37, ADR-0108): vão direto ao celular, com as opções,
# o "Decidam vocês" e o "Pular".
QUESTION_RAISED = "campsverso.office.question.raised.v1"
QUESTION_ANSWERED = "campsverso.office.question.answered.v1"
QUESTION_ANSWER = "campsverso.cmd.office.question.answer.v1"
HOWS = {"decidam": ("Decidam vocês", "delegada"), "pular": ("Pular", "pulada")}
MEETING_CLOSED = "campsverso.office.meeting.closed.v1"  # o resumo da reunião vai ao celular
CHOICES = {
    "devolver": "devolver",
    "outro_dev": "dar a outro dev",
    "dividir": "dividir",
    "perguntar": "perguntar a você",
}
NOTE = "campsverso.cmd.office.phone.note.v1"
NOTED = "campsverso.office.phone.noted.v1"
SWITCH = "campsverso.cmd.ops.minds.switch.v1"
VISIT_OPEN = "campsverso.cmd.office.visit.open.v1"
VISIT_CLOSE = "campsverso.cmd.office.visit.close.v1"
VISIT_OPENED = "campsverso.office.visit.opened.v1"
VISIT_CLOSED = "campsverso.office.visit.closed.v1"
BUDGET_SET = "campsverso.cmd.ops.budget.set.v1"
PAUSE = "campsverso.cmd.office.session.pause.v1"
PAUSE_REQUESTED = "campsverso.office.session.pause_requested.v1"
REJECTED = "campsverso.world.command.rejected.v1"
GUARD_PULSE = "campsverso.live.budget.v1"
LIMIT_REACHED = "campsverso.office.limit.reached.v1"
CALL_FAILED = "campsverso.llm.call.failed.v1"
SENT = "campsverso.office.phone.sent.v1"
RECEIVED = "campsverso.office.phone.received.v1"
PAIR = "campsverso.cmd.ops.phone.pair.v1"
ENTERED = "campsverso.avatar.entered.v1"
SUMMARY_AT = time(18, 0)  # o resumo do dia, na hora em que o expediente fecha
LINE_PULSE = "campsverso.live.phone.v1"
PULSE_SECONDS = 5.0  # o sinal de vida da central, como o da guarda
PAIR_FRESH = timedelta(minutes=1)  # o pedido de código mais velho que isto esperou a central subir
LIMITS_KEY = "travas.json"  # as travas do dia, para o `/estado`
STRANGER_EVERY = timedelta(minutes=10)  # a conversa de fora vira trava no máximo uma vez nisto
ACTOR = "system/phone"
TEXT_MAX = 1000  # a régua do robô `telefone` e o limite da resposta no kernel
WORLD_KEY = "mundo.json"  # a projeção do mundo, para o `/estado`
ANSWER_WAIT = timedelta(seconds=30)  # quanto a central espera o kernel responder a um comando
_FUSES = {"out": "fusivel_saida", "in": "fusivel_entrada"}  # o lado do fusível e a trava dele
_BUTTON = re.compile(r"^(?P<hand>(?:mao|pergunta)-[0-9]+):(?P<option>[1-4]|decidam|pular)$")
# A visita que acabou sem o `/fechar` (o teto, a janela, o expediente, a dispensa na tela).
VISIT_ENDED = {
    "fechado": "O escritório foi fechado pelo telefone.",
    "dispensado": "A visita pelo telefone acabou: os devs foram dispensados na tela.",
    "teto": "A visita pelo telefone acabou: a convocação chegou ao teto de horas.",
    "janela": "A visita pelo telefone acabou: a janela da convocação fechou.",
    "expediente": "A visita pelo telefone acabou: o expediente começou, e os devs seguem nele.",
}


@dataclass(frozen=True, slots=True)
class Asked:
    """Um comando que espera o kernel: o que foi (`abrir`, `fechar`, `pausar`, `resposta`,
    `recado`), o fato que diz que deu certo, o update do usuário a responder e quando saiu. A
    resposta e o recado só voltam ao celular quando o kernel os recusa."""

    what: str
    fact: str
    update_id: int
    at: datetime


def _clip(text: str, room: int) -> str:
    return text if len(text) <= room else text[: max(0, room - 1)].rstrip() + "…"


def hand_text(name: str, number: int, question: str, fallback: str | None) -> str:
    """A mensagem de uma mão: quem pergunta e em que pedido, a pergunta e o plano do dev. Cabe na
    régua do robô (1.000 caracteres): o plano encurta primeiro, depois a pergunta."""
    head = f"{name} pergunta no pedido {number}:\n"
    tail = f"\n\nSe ninguém responder: {fallback}" if fallback else ""
    tail = _clip(tail, max(0, TEXT_MAX - len(head) - min(len(question), 600)))
    return head + _clip(question, TEXT_MAX - len(head) - len(tail)) + tail


def question_text(name: str, data: Mapping[str, Any]) -> str:
    """A mensagem de uma pergunta da abertura: quem pergunta, de que projeto, por que importa e a
    opção que a pessoa recomenda. O tamanho de cada parte vem do contrato, e tudo cabe na régua."""
    options = cast(Sequence[str], data["options"])
    parts = [f"{name} pergunta sobre o projeto {project_name(str(data['project_id']))}:"]
    parts.append(str(data["question"]))
    if data.get("why"):
        parts.append(f"Por quê: {data['why']}")
    parts.append(f"Recomenda: {options[int(data['recommended']) - 1]}")
    return _clip("\n".join(parts), TEXT_MAX)


def meeting_text(data: Mapping[str, Any], said: Sequence[tuple[str, str, str | None]]) -> str:
    """O resumo de uma reunião que acabou: na abertura, só quantas perguntas vêm, porque cada uma
    chega sozinha; nas outras, uma linha por fala, com a saída que a pessoa apoia na de rota."""
    project = project_name(str(data["project_id"]))
    if data["kind"] == "abertura":
        asked = int(data.get("questions") or 0)
        ending = {0: "sem perguntas para você", 1: "com uma pergunta para você"}.get(
            asked, f"com {asked} perguntas para você"
        )
        return f"A reunião de abertura do projeto {project} acabou, {ending}."
    about = f"do projeto {project}"
    if data.get("ticket_id"):
        about = f"do {str(data['ticket_id']).replace('-', ' ')} ({project})"
    head = {"repasse": f"O repasse {about}:", "rota": f"A reunião de rota {about}:"}[data["kind"]]
    room = (TEXT_MAX - len(head) - 60) // max(1, len(said)) - 30
    lines = [
        f"{name}{f' (apoia {CHOICES.get(choice, choice)})' if choice else ''}: {_clip(text, room)}"
        for name, text, choice in said
    ]
    if data["kind"] == "rota":
        lines.append("O gerente decide agora.")
    return _clip("\n".join([head, *lines]), TEXT_MAX)


def question_closing(data: Mapping[str, Any]) -> str:
    """O fim da pergunta da abertura, na mensagem que ficou no celular."""
    if data.get("how") == "pulada":
        return "Pulada: fica em aberto na especificação."
    if data.get("how") == "delegada":
        return f"Com os devs: {data.get('answer')}."
    return closing("", data, True)


def closing(name: str, data: Mapping[str, Any], answered: bool) -> str:
    """O fim da pergunta, na mensagem que ficou no celular (o M29, o passo 7b): a resposta e por
    onde ela veio, ou a mão que venceu e o que o dev faz."""
    if not answered:
        does = "segue o plano" if data.get("outcome") == "fallback" else "larga o pedido"
        return f"Venceu sem resposta: {name} {does}."
    answer = _clip(str(data.get("answer") or ""), TEXT_MAX).strip()
    end = "" if answer.endswith((".", "!", "?", "…")) else "."
    where = "Respondida" if data.get("channel") == "phone" else "Respondida na tela"
    return f"{where}: {answer}{end}"


class PhoneCentral:
    def __init__(
        self,
        worldid: str,
        bus: EventBus,
        phone: PhonePort,
        ledger: PhoneLedger,
        check: PhoneCheck,
        clock: WallClock,
        ids: IdGenerator,
        telemetry: Telemetry,
        *,
        names: Mapping[str, str] | None = None,
        callers: Sequence[str] = ("gerente",),
        caller_names: Mapping[str, str] | None = None,
        rules: LineRules | None = None,
        pairing: Pairing | None = None,
        codes: Callable[[], str] = new_code,
        blobs: BlobStore | None = None,
        summary: DaySummary | None = None,
        hold_on_cap: bool = False,
    ) -> None:
        self._worldid = worldid
        self._bus, self._phone, self._ledger, self._check = bus, phone, ledger, check
        self._clock, self._ids, self._telemetry = clock, ids, telemetry
        self._names = dict(names or {})
        self._callers = frozenset(callers)
        # O nome de quem liga, para a pergunta dele mesmo (o M35); fora dos nomes do `/abrir`.
        self._caller_names = dict(caller_names or {})
        self.pairing = pairing or Pairing()
        self._codes = codes
        now = clock.now()
        self.line = Line.restored(
            rules or LineRules(),
            ledger.sent_since(now - timedelta(days=1)),
            blown=ledger.blown(),
            quiet=ledger.mark("quieto"),
        )
        self._blobs = blobs
        self._summary = summary
        self._hold_on_cap = hold_on_cap  # o teto do dia para só as sessões (o M32, §5)
        self.world = Projection(self._load_world())
        self._world_consumer: Consumer | None = None
        self._rejections: Consumer | None = None
        self._limit_consumer: Consumer | None = None
        self._failed_consumer: Consumer | None = None
        self._limits_live = False  # depois de alcançar as travas, o fusível de um dev avisa
        self._limits_day, self.limits = self._load_limits()
        self._stranger_at: datetime | None = None
        self._caught_up = False  # depois de alcançar o stream, a visita que acaba avisa
        self._asked: dict[str, Asked] = {}  # pelo id do comando
        self._waits: dict[str, datetime] = {}
        self._cap: tuple[str, float, int, datetime] | None = None  # o `/teto` que espera a guarda
        # A mensagem sem rede (o plano do M32, §3): quando falhou a primeira vez assim e quantas
        # vezes; essas tentativas não contam para largá-la.
        self._offline: dict[str, tuple[datetime, int]] = {}
        self._cartridge = "office_campsverso"
        self._seq = 0
        self._consumer: Consumer | None = None
        self._question_consumer: Consumer | None = None
        self._pair_consumer: Consumer | None = None
        self._guard_live: Subscription | None = None
        self.guard: dict[str, Any] | None = None  # o último sinal da guarda, para o `/estado`
        self.failure: Exception | None = None
        # Uma mensagem que tentou sair antes de uma queda tem destino incerto: no máximo uma vez.
        for row in ledger.queued():
            if row.attempts > 0:
                ledger.mark_failed(row.key)
                telemetry.warning("phone.unknown_outcome", key=row.key, attempts=row.attempts)

    # ------------------------------------------------------------------ o pareamento

    @property
    def paired(self) -> bool:
        return self._ledger.paired() is not None

    async def _on_pair(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        """Os pedidos de código da tela. Como na guarda, um pedido estranho vira um erro no log, e
        não uma queda; o sinal de vida vai logo atrás, para a tela não esperar o próximo."""
        changed = False
        for _, envelope in batch:
            if envelope["type"] != PAIR:
                continue
            try:
                changed = self.on_pair(envelope) or changed
            except Exception as error:
                self._telemetry.error("phone.pairing_failed", error=repr(error))
        if changed:
            await self.announce()

    def on_pair(self, envelope: Envelope) -> bool:
        """O "Ligar o telefone": sem telefone pareado, um código novo, ou o mesmo enquanto ele
        vale. O pedido de mais de um minuto (o que esperou a central subir, ou a reentrega de um
        velho) não faz nada. Devolve se a tela precisa de um sinal novo. O código nunca vai ao
        registro."""
        now = self._clock.now()
        sent = datetime.fromisoformat(str(envelope["time"]).replace("Z", "+00:00"))
        if now - sent > PAIR_FRESH:
            self._telemetry.info("phone.pairing_stale", sent=sent.isoformat())
            return False
        if self._ledger.paired() is not None:
            self._telemetry.info("phone.pairing_paired")  # já pareado: a tela mostra "ligado"
            return True
        if self.pairing.live(now):
            self._telemetry.info("phone.pairing_again")
            return True
        until = self.pairing.offer(self._codes(), now)
        self._telemetry.info("phone.pairing_offered", until=until.isoformat())
        return True

    def line_pulse(self) -> dict[str, Any]:
        """O sinal de vida da central (`live.phone.v1`): o pareamento e, enquanto vale, o código."""
        now = self._clock.now()
        paired = self._ledger.paired() is not None
        message: dict[str, Any] = {
            "type": LINE_PULSE,
            "worldid": self._worldid,
            "paired": paired,
            "pulse_seconds": PULSE_SECONDS,
            "sent_at": _stamp(now),
        }
        shown = None if paired else self.pairing.shown(now)
        if shown is not None:
            message["code"], message["expires_at"] = shown[0], _stamp(shown[1])
        return message

    async def announce(self) -> None:
        """O sinal de vida, num assunto que nenhum stream guarda e só o gateway ouve. Perdê-lo não
        perde nada: o próximo tenta de novo."""
        with contextlib.suppress(BusUnavailableError):
            await self._bus.announce(f"campsverso.{self._worldid}.live.phone", self.line_pulse())

    # ------------------------------------------------------------------ as mãos

    async def start(self) -> None:
        """Assina as mãos e alcança o stream antes de mandar a primeira: numa subida, a mão que
        foi levantada e respondida enquanto a central estava fora entra e sai da fila sem tocar o
        celular. Depois, o mundo (para o `/estado`) e as recusas do kernel."""
        w = self._worldid
        self._consumer = await self._bus.consume(
            f"campsverso.{w}.world.office.hand.>", f"phone-{w}-hands", self._on_hands
        )
        await self._consumer.caught_up()
        self._question_consumer = await self._bus.consume(
            f"campsverso.{w}.world.office.question.>", f"phone-{w}-questions", self._on_hands
        )
        await self._question_consumer.caught_up()
        self._world_consumer = await self._bus.consume(
            f"campsverso.{w}.world.>", f"phone-{w}-world", self._on_world
        )
        await self._world_consumer.caught_up()
        self._caught_up = True
        await self.ring_missed()
        self._rejections = await self._bus.consume(
            subject(REJECTED, w), f"phone-{w}-rejected", self._on_rejected
        )
        self._limit_consumer = await self._bus.consume(
            subject(LIMIT_REACHED, w), f"phone-{w}-limits", self._on_limits
        )
        await self._limit_consumer.caught_up()
        self._limits_live = True
        self._failed_consumer = await self._bus.consume(
            subject(CALL_FAILED, w), f"phone-{w}-failed", self._on_failed
        )
        self._guard_live = await self._bus.subscribe(f"campsverso.{w}.live.budget", self._on_guard)
        self._pair_consumer = await self._bus.consume(
            subject(PAIR, w), f"phone-{w}-pair", self._on_pair
        )

    async def stop(self) -> None:
        if self._guard_live is not None:
            await self._guard_live.unsubscribe()
            self._guard_live = None
        for consumer in (
            self._consumer,
            self._question_consumer,
            self._world_consumer,
            self._rejections,
            self._limit_consumer,
            self._failed_consumer,
            self._pair_consumer,
        ):
            if consumer is not None:
                await consumer.unsubscribe()

    async def _on_hands(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        try:
            for _, envelope in batch:
                await self.on_hand(envelope)
        except Exception as error:
            self.failure = error
            raise

    async def on_hand(self, envelope: Envelope) -> None:
        kind, data = str(envelope["type"]), cast(Mapping[str, Any], envelope["data"])
        self._cartridge = str(envelope.get("cartridge") or self._cartridge)
        if kind == PHONED:
            await self._phoned(data)
        elif kind in (ANSWERED, EXPIRED):
            hand = str(data["hand_id"])
            end = closing(self._name(str(data["avatar_id"])), data, kind == ANSWERED)
            await self._closed(hand, end, kind == ANSWERED)
        elif kind == QUESTION_RAISED:
            await self._asks(data)
        elif kind == QUESTION_ANSWERED:
            await self._closed(str(data["question_id"]), question_closing(data), True)

    def _name(self, dev: str) -> str:
        return self._names.get(dev) or self._caller_names.get(dev) or dev.capitalize()

    async def _phoned(self, data: Mapping[str, Any]) -> None:
        hand, dev, by = str(data["hand_id"]), str(data["avatar_id"]), str(data["by"])
        if by not in self._callers:
            self._telemetry.warning("phone.not_a_caller", hand_id=hand, by=by)
            return
        chat = self._ledger.paired()
        if chat is None:
            self._telemetry.info("phone.unpaired", hand_id=hand)
            return
        number = int(data["ticket_number"])
        options = [str(o) for o in cast(Sequence[Any], data.get("options") or [])]
        fallback = data.get("fallback")
        text = hand_text(self._name(dev), number, str(data["question"]), fallback and str(fallback))
        await self._ring(hand, dev, number, text, options, chat)

    async def ring_missed(self) -> None:
        """As mãos que o gerente ligou sem telefone pareado (o ensaio do M39, 24/dez): o pareamento
        é de cada mundo, e a ligação de antes dele se perdia, porque o gerente liga uma vez por
        mão e a pergunta dele não vence. Ao parear, e a cada subida já pareada, a central procura
        na projeção do mundo as mãos abertas e ligadas que o livro não tem, e as manda, uma vez
        por mão (a marca `reenvio:<mão>`, para a que o robô barrar não voltar a cada subida)."""
        chat = self._ledger.paired()
        if chat is None:
            return
        for hand, entity in sorted(self.world.entities.items()):
            a = cast(Mapping[str, Any], entity.get("attributes") or {})
            if entity.get("kind") != "hand" or a.get("estado") != "aberta":
                continue
            if str(a.get("ligada") or "") not in self._callers:
                continue
            mark = f"reenvio:{hand}"
            if self._ledger.row(hand) is not None or self._ledger.mark(mark) is not None:
                continue
            self._ledger.set_mark(mark, self._clock.now())
            dev, number = str(a["dev"]), int(a["pedido_numero"])
            options = [o for o in str(a.get("opcoes") or "").split("\n") if o]
            plan = a.get("se_ninguem_responder")
            text = hand_text(self._name(dev), number, str(a["pergunta"]), plan and str(plan))
            self._telemetry.info("phone.missed", hand_id=hand)
            await self._ring(hand, dev, number, text, options, chat)

    async def _asks(self, data: Mapping[str, Any]) -> None:
        """A pergunta da abertura: o gerente conduz a reunião, e a pergunta é do proprietário desde
        que nasce. Nada vence, e a mesma pergunta está na tela."""
        question, dev = str(data["question_id"]), str(data["avatar_id"])
        chat = self._ledger.paired()
        if chat is None:
            self._telemetry.info("phone.unpaired", hand_id=question)
            return
        options = [str(o) for o in cast(Sequence[Any], data["options"])]
        text = question_text(self._name(dev), data)
        more = tuple(PhoneButton(label, f"{question}:{key}") for key, (label, _) in HOWS.items())
        await self._ring(question, dev, int(data["number"]), text, options, chat, more)

    async def _ring(
        self,
        hand: str,
        dev: str,
        number: int,
        text: str,
        options: Sequence[str],
        chat: int,
        more: tuple[PhoneButton, ...] = (),
    ) -> None:
        """A mensagem com os botões: passa pelo robô e entra na fila."""
        refused = await self._check.check(dev, number, text, options)
        if refused is not None:
            self._telemetry.warning("phone.refused", hand_id=hand, reason=refused[:200])
            await self._limit("linha_robo", dev, "barrou", about=hand, detail=refused[:200])
            return
        buttons = tuple(PhoneButton(o, f"{hand}:{i}") for i, o in enumerate(options, 1)) + more
        row = OutgoingRow(hand, "hand", chat, text, buttons, self._clock.now(), hand_id=hand)
        if self._ledger.enqueue(row):
            self._telemetry.info("phone.queued", key=hand, kind="hand", ticket_number=number)

    async def _closed(self, hand: str, end: str, answered: bool) -> None:
        row = self._ledger.row(hand)
        if row is None:
            return
        if row.state == "queued":
            self._ledger.cancel(hand)
            self._telemetry.info("phone.canceled", key=hand, answered=answered)
        elif row.state == "sent" and row.phone_id is not None:
            # A pergunta fica no celular com o fim dela, e sem os botões (o passo 7b).
            text = f"{row.text}\n\n{end}"
            try:
                await self._phone.close(row.chat_id, row.phone_id, text)
            except PhoneError as error:  # a pergunta fica como estava; o kernel recusa o toque
                self._telemetry.warning("phone.close_failed", key=hand, error=str(error))

    # ------------------------------------------------------------------ o mundo e as respostas

    def _load_world(self) -> Mapping[str, Any] | None:
        if self._blobs is None:
            return None
        try:
            return cast(Mapping[str, Any], json.loads(self._blobs.get(WORLD_KEY)))
        except FileNotFoundError, KeyError:
            return None

    def _save_world(self) -> None:
        if self._blobs is not None:
            data = json.dumps(self.world.export(), ensure_ascii=False, separators=(",", ":"))
            self._blobs.put(WORLD_KEY, data.encode())

    async def _on_world(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        """Os fatos `world`: a projeção, gravada antes de confirmar o lote, e as respostas."""
        try:
            for _, envelope in batch:
                if self.world.seen("world", envelope):
                    continue
                self.world.apply("world", envelope)
                self.on_fact(envelope)
            self._save_world()
        except Exception as error:
            self.failure = error
            raise

    def on_fact(self, envelope: Envelope) -> None:
        """O fato que responde a um comando da central, a visita que acabou sozinha, ou o dev que
        entrou pelo expediente (o dia ganha o resumo das 18:00)."""
        kind, data = str(envelope["type"]), cast(Mapping[str, Any], envelope["data"])
        cause = str(envelope.get("causationid") or "")
        asked = self._asked.get(cause)
        now = self._clock.now()
        if kind == ENTERED and data.get("reason") == "expediente":
            day = str(envelope.get("simtime") or "")[:10] or self._local_day(now).isoformat()
            if self._ledger.mark(f"expediente:{day}") is None:
                self._ledger.set_mark(f"expediente:{day}", now)
            return
        if asked is not None and asked.fact == kind:
            del self._asked[cause]
            if kind == VISIT_OPENED:
                self._reply(asked.update_id, self._opened(data), now)
            elif kind == VISIT_CLOSED:
                text = "Fechei o escritório: quem o /abrir chamou foi para casa."
                self._reply(asked.update_id, text, now)
            elif kind == PAUSE_REQUESTED:
                self._reply(asked.update_id, self._paused(data), now)
            return
        if kind == VISIT_CLOSED and self._caught_up:
            text = VISIT_ENDED.get(str(data.get("reason")), "A visita pelo telefone acabou.")
            self._enqueue(f"visita:{envelope['id']}", "reply", text, now)
        elif kind == MEETING_CLOSED and self._caught_up and data.get("spoke"):
            text = meeting_text(data, self._said(str(data["meeting_id"])))
            self._enqueue(f"reuniao:{envelope['id']}", "reply", text, now)

    def _said(self, meeting: str) -> list[tuple[str, str, str | None]]:
        """As falas de uma reunião, na ordem: quem, o quê e a saída que apoia."""
        mine = [
            attributes
            for entity in self.world.entities.values()
            if entity.get("kind") == "meeting_speech"
            and (attributes := cast(Mapping[str, Any], entity.get("attributes") or {})).get(
                "reuniao"
            )
            == meeting
        ]
        return [
            (self._name(str(s["quem"])), str(s["texto"]), cast(str | None, s.get("saida")))
            for s in sorted(mine, key=lambda s: int(s["ordem"]))
        ]

    def _paused(self, data: Mapping[str, Any]) -> str:
        head = f"Pausei o pedido {data.get('number')} de {self._name(str(data.get('dev')))}"
        if data.get("parked"):
            return f"{head}: ele foi para travado, com a nota. Solte-o pelo quadro."
        return (
            f"{head}: a sessão para no próximo passo, e o pedido vai para travado, com a nota."
            " Solte-o pelo quadro."
        )

    def _opened(self, data: Mapping[str, Any]) -> str:
        devs = ", ".join(self._name(str(d)) for d in cast(Sequence[Any], data.get("devs") or ()))
        text = (
            f"Abri o escritório pelo telefone (a abertura {data.get('opening')} de hoje). "
            f"Chamei: {devs}; chegam em poucos minutos."
        )
        left = day_left(self.guard, self.world.day)
        if left is None:
            text += " Ainda sem sinal da guarda: as mentes ligam quando ela voltar."
        else:
            text += f" Do teto do dia, sobram {usd(left)}."
        return text + " O /fechar manda todos embora."

    async def _on_rejected(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        try:
            for _, envelope in batch:
                self.on_rejected(cast(Mapping[str, Any], envelope["data"]))
        except Exception as error:
            self.failure = error
            raise

    def on_rejected(self, data: Mapping[str, Any]) -> None:
        """A recusa de um comando da central: o motivo do kernel volta ao celular."""
        asked = self._asked.pop(str(data.get("command_id")), None)
        if asked is None:
            return
        now = self._clock.now()
        detail = str(data.get("detail") or data.get("reason") or "recusado")[:300]
        if asked.what in ("resposta", "recado"):
            head = "A resposta" if asked.what == "resposta" else "O recado"
            self._reply(asked.update_id, f"{head} não entrou: {detail}.", now)
        elif data.get("reason") == "office_hours":
            head = "O escritório está no expediente: não precisa abrir."
            self._reply(asked.update_id, f"{head}\n\n{self.status(now)}", now)
        else:
            self._reply(asked.update_id, f"{detail[:1].upper()}{detail[1:]}.", now)

    def _overdue(self, now: datetime) -> None:
        """O comando que o kernel não respondeu a tempo: o escritório pode estar fora do ar."""
        for command_id, asked in list(self._asked.items()):
            if now - asked.at < ANSWER_WAIT:
                continue
            del self._asked[command_id]
            self._telemetry.warning("phone.no_answer", what=asked.what)
            if asked.what in ("abrir", "fechar", "pausar"):
                text = f"O escritório não respondeu ao /{asked.what}: pode estar fora do ar."
                self._reply(asked.update_id, text, now)

        if self._cap is not None and now - self._cap[3] >= ANSWER_WAIT:
            update_id, self._cap = self._cap[2], None
            self._telemetry.warning("phone.no_answer", what="teto")
            text = "A guarda não respondeu ao /teto: o escritório pode estar fora do ar."
            self._reply(update_id, text, now)

    async def _set_cap(self, value: float, update_id: int, now: datetime) -> None:
        """O `/teto`: o teto novo do projeto aberto vai à guarda; a resposta sai quando o sinal de
        vida dela traz o número novo."""
        projects = cast(Mapping[str, Any], (self.guard or {}).get("projects") or {})
        if len(projects) != 1:
            text = (
                "Não há projeto aberto: o /teto é do projeto."
                if not projects
                else "Há mais de um projeto aberto: mude o teto na tela do operador."
            )
            self._reply(update_id, text, now)
            return
        ((project, money),) = projects.items()
        spent, limit = float(money["spent_usd"]), float(money["limit_usd"])
        if value <= spent:
            text = (
                f"O projeto {project_name(project)} já gastou {usd(spent)}: o teto novo precisa"
                " passar disso. O /parar desliga as mentes."
            )
            self._reply(update_id, text, now)
            return
        if value == limit:
            self._reply(update_id, f"O teto já é {usd(limit)}.", now)
            return
        data = {"projects": {project: value}, "reason": "o /teto do telefone"}
        await self._publish(BUDGET_SET, data)
        self._cap = (project, value, update_id, now)

    def _cap_changed(self, now: datetime) -> None:
        if self._cap is None:
            return
        project, value, update_id, _ = self._cap
        projects = cast(Mapping[str, Any], (self.guard or {}).get("projects") or {})
        money = cast(Mapping[str, Any], projects.get(project) or {})
        if money.get("limit_usd") != value:
            return
        self._cap = None
        text = (
            f"O teto do projeto {project_name(project)} agora é {usd(value)}; gastos até aqui,"
            f" {usd(float(money['spent_usd']))}. Se ele estava parado, volta quando o gerente"
            " soltar o pedido no quadro."
        )
        self._reply(update_id, text, now)

    def status(self, now: datetime) -> str:
        """O texto do `/estado`."""
        line = LineState(
            self.line.today(now), self.line.rules.daily, self.line.quiet(now), self.line.blown
        )
        zone = self.line.rules.zone
        limits = self.limits if self._limits_day == self._today(now) else {}
        return status_text(
            self.world, self.guard, line, names=self._names, zone=zone, now=now, limits=limits
        )

    def _reply(self, update_id: int, text: str, now: datetime) -> None:
        self._enqueue(f"resposta:{update_id}", "reply", text, now)

    # ------------------------------------------------------------------ os alarmes

    async def _on_guard(self, _: str, message: Envelope) -> None:
        try:
            self.on_budget(message)
        except Exception as error:  # um sinal estranho não derruba a assinatura
            self._telemetry.error("phone.guard_failed", error=repr(error))

    def on_budget(self, pulse: Mapping[str, Any]) -> None:
        """O sinal de vida da guarda: fica para o `/estado`, e o teto estourado vira alarme. O
        primeiro sinal que a central ouve só marca o que já estava estourado: o teto de um pedido
        fica no sinal para sempre, e o que estourou semana passada não precisa de alarme."""
        if pulse.get("type") != GUARD_PULSE:
            return
        now = self._clock.now()
        self.guard = dict(pulse)
        self._cap_changed(now)
        first = self._ledger.mark("guarda") is None
        if first:
            self._ledger.set_mark("guarda", now)
        for alarm in budget_alarms(pulse, hold=self._hold_on_cap):
            self._alarm(alarm, now, send=not first)

    def on_journal(self, entries: Sequence[Mapping[str, Any]]) -> None:
        """As linhas do diário do supervisor, lido inteiro a cada mudança: só as mais novas que a
        última lida viram alarme. Na primeira leitura, o diário de antes fica nele."""
        now = self._clock.now()
        read = self._ledger.mark("supervisor")
        if read is None:
            self._ledger.set_mark("supervisor", now)
            read = now
        newest = read
        for entry in entries:
            try:
                at = datetime.fromisoformat(str(entry.get("at")))
            except ValueError:
                continue
            if at.tzinfo is None or at <= read:
                continue
            newest = max(newest, at)
            alarm = supervisor_alarm(entry)
            if alarm is not None:
                self._alarm(alarm, now)
        if newest > read:
            self._ledger.set_mark("supervisor", newest)

    def _alarm(self, alarm: Alarm, now: datetime, *, send: bool = True) -> None:
        """Um alarme sai uma vez: a marca fica mesmo sem telefone pareado, para o pareamento não
        trazer de uma vez tudo o que estourou antes dele."""
        seen = f"visto:{alarm.key}"
        if self._ledger.mark(seen) is not None:
            return
        self._ledger.set_mark(seen, now)
        if send:
            self._enqueue(alarm.key, "alarm", alarm.text, now, alarm.photo)
            self._telemetry.warning("phone.alarm", key=alarm.key)

    # ------------------------------------------------------------------ mandar

    async def pump(self) -> int:
        """Uma volta na fila: manda o que as regras deixam agora. Devolve quantas saíram. O
        fusível que abre no meio da volta manda o alarme dele nela mesma."""
        self._overdue(self._clock.now())
        await self._evening(self._clock.now())
        sent, again = 0, True
        while again:
            again = False
            for queued in self._ledger.queued():
                row = self._ledger.row(queued.key)  # a mão respondida enquanto a anterior saía
                if row is None or row.state != "queued":
                    continue
                now = self._clock.now()
                until = self._waits.get(row.key)
                if until is not None and now < until:
                    continue
                if row.key.startswith("fusivel:"):  # o alarme do fusível sai com ele aberto
                    sent += await self._send(row, now)
                    continue
                decision = self.line.decide(row.kind, now)
                if decision.opened is not None:
                    await self._blow(decision.opened)
                    again = True
                if decision.reason == "quiet":  # o `/quieto 0` a solta na volta seguinte
                    continue
                if decision.verdict == "wait":
                    if decision.until is not None:
                        self._waits[row.key] = decision.until
                        self._telemetry.info(
                            "phone.waiting", key=row.key, until=decision.until.isoformat()
                        )
                    continue
                if decision.verdict == "drop":
                    self._ledger.mark_failed(row.key)
                    self._telemetry.warning("phone.dropped", key=row.key, reason=decision.reason)
                    if decision.reason == "quota":
                        rules = self.line.rules
                        await self._limit(
                            "linha_cota",
                            "linha",
                            "largou",
                            threshold=rules.daily,
                            value=self.line.today(now),
                            about=row.key,
                        )
                    continue
                sent += await self._send(row, now)
        return sent

    async def _send(self, row: OutgoingRow, now: datetime) -> int:
        attempts = self._ledger.attempt(row.key)
        try:
            phone_id = await self._phone.send(
                PhoneMessage(row.chat_id, row.text, row.buttons, photo=row.photo)
            )
        except PhoneError as error:
            since, tries = self._offline.get(row.key, (now, 0))
            if error.offline:  # sem rede: espera ela voltar, sem gastar as tentativas
                self._offline[row.key] = (since, tries + 1)
                retry = self.line.offline(tries + 1, since, now)
            else:
                retry = self.line.retry(attempts - tries, now, error.retry_after)
            if retry.verdict == "drop":
                self._offline.pop(row.key, None)
                self._ledger.mark_failed(row.key)
                self._telemetry.error("phone.failed", key=row.key, error=str(error))
                await self._limit(
                    "linha_tentativas",
                    "linha",
                    "largou",
                    threshold=self.line.rules.attempts,
                    value=attempts,
                    about=row.key,
                    detail=str(error)[:200] or None,
                )
            else:
                assert retry.until is not None
                self._waits[row.key] = retry.until
                self._telemetry.warning("phone.retry", key=row.key, error=str(error))
            return 0
        self._waits.pop(row.key, None)
        if self._offline.pop(row.key, None) is not None:
            self._telemetry.info("phone.back_online", key=row.key)
        self._ledger.mark_sent(row.key, phone_id, now)
        self.line.sent(row.kind, now)
        self._telemetry.info("phone.sent", key=row.key, kind=row.kind, phone_id=phone_id)
        sent: dict[str, Any] = {
            "kind": row.kind,
            "key": row.key,
            "attempts": attempts,
            "today": self.line.today(now),
        }
        if row.hand_id is not None:
            sent["hand_id"] = row.hand_id
        await self._record(SENT, sent)
        return 1

    # ------------------------------------------------------------------ o resumo do dia

    def _local_day(self, now: datetime) -> date:
        return now.astimezone(self.line.rules.zone).date()

    async def _evening(self, now: datetime) -> None:
        """O resumo das 18:00, uma vez por dia de expediente, até a linha fechar. A marca vem antes
        do robô: o resumo que falhou não tenta de novo a cada volta, e o aviso da falha vai no
        lugar dele."""
        if self._summary is None or self._ledger.paired() is None:
            return
        rules = self.line.rules
        if not SUMMARY_AT <= now.astimezone(rules.zone).time() < rules.closes:
            return
        day = self._local_day(now)
        key = f"resumo:{day.isoformat()}"
        if self._ledger.mark(f"expediente:{day.isoformat()}") is None:
            return  # o fim de semana, o feriado e o dia em que ninguém entrou pelo expediente
        if self._ledger.mark(key) is not None:
            return
        self._ledger.set_mark(key, now)
        self._enqueue(key, "reply", await self._summarize(day), now)

    async def _summarize(self, day: date) -> str:
        """O texto do robô, ou o aviso de que ele falhou (o motivo vai ao registro também)."""
        assert self._summary is not None
        try:
            text = await self._summary.summary(day)
        except SummaryError as error:
            self._telemetry.warning("phone.summary_failed", day=day.isoformat(), error=str(error))
            return f"O resumo do dia não saiu: {error}."
        self._telemetry.info("phone.summary", day=day.isoformat(), length=len(text))
        return text[:TEXT_MAX]

    def _enqueue(
        self, key: str, kind: OutgoingKind, text: str, at: datetime, photo: str | None = None
    ) -> None:
        chat = self._ledger.paired()
        if chat is None:
            return
        if self._ledger.enqueue(OutgoingRow(key, kind, chat, text, (), at, photo=photo)):
            self._telemetry.info("phone.queued", key=key, kind=kind)

    async def _blow(self, fuse: Fuse) -> None:
        self._ledger.blow(fuse.at)
        self._ledger.set_mark(f"fusivel:{fuse.side}", fuse.at)  # o lado, para o registro do fim
        self._telemetry.error("phone.fuse", side=fuse.side, count=fuse.count)
        self._enqueue(
            f"fusivel:{fuse.at.isoformat(timespec='seconds')}", "alarm", fuse.alarm(), fuse.at
        )
        rules = self.line.rules
        await self._limit(
            _FUSES[fuse.side],
            "linha",
            "abriu",
            threshold=rules.out_burst if fuse.side == "out" else rules.in_burst,
            value=fuse.count,
        )

    # ------------------------------------------------------------------ ler

    async def listen(self, wait_seconds: int) -> int:
        """Uma leitura da linha, com espera longa. Devolve quantos updates chegaram."""
        updates = await self._phone.updates(self._ledger.offset(), wait_seconds)
        for update in updates:
            self._ledger.advance(update.update_id)  # antes de agir: nada se repete numa subida
            await self._heard(update)
        return len(updates)

    async def _heard(self, update: PhoneUpdate) -> None:
        now = self._clock.now()
        paired = self._ledger.paired()
        if not from_user(update, paired):
            await self._stranger(update, now)
            return
        fuse = self.line.heard(now)
        if fuse is not None:
            await self._blow(fuse)
        command = parse(update.text, self._names) if update.kind == "text" else None
        await self._record(RECEIVED, self._received(update, command))
        if update.kind == "button" and update.button_id is not None:
            note = "A linha está parada." if self.line.blown else None
            try:
                await self._phone.answer_button(update.button_id, note)
            except PhoneError as error:
                self._telemetry.warning("phone.button_ack_failed", error=str(error))
        if self.line.blown is not None:
            if command is not None and command.name == "religar":
                await self._relight(update.update_id, now)
            return
        if command is not None:
            await self._run(command, update.update_id, now)
        elif update.kind == "button":
            found = _BUTTON.match(update.data)
            if found is None:
                self._telemetry.warning("phone.bad_button", data=update.data[:64])
                return
            hand, option = found["hand"], found["option"]
            if option in HOWS and hand.startswith("pergunta-"):
                await self._answer(hand, update.update_id, how=HOWS[option][1])
            elif option not in HOWS:
                await self._answer(hand, update.update_id, option=int(option))
        elif update.kind == "text" and update.text.strip():
            text = update.text.strip()[:TEXT_MAX]
            quoted = None if update.reply_to is None else self._ledger.by_phone_id(update.reply_to)
            if quoted is not None and quoted.hand_id is not None:
                await self._answer(quoted.hand_id, update.update_id, text=text)
            else:  # o texto solto, ou citando um alarme: um recado
                await self._note(update.update_id, text, now)
        else:
            self._telemetry.info("phone.ignored", kind=update.kind)

    async def _run(self, command: Command, update_id: int, now: datetime) -> None:
        """Um comando do usuário. Só o nome vai ao registro, nunca o texto."""
        self._telemetry.info("phone.command", name=command.name)
        match command.name:
            case "estado":
                self._reply(update_id, self.status(now), now)
            case "parar":
                await self._publish(SWITCH, {"on": False, "reason": "o /parar do telefone"})
                text = "Parei as mentes dos devs: a rotina conduz até o /religar."
                self._reply(update_id, text, now)
            case "religar":
                await self._relight(update_id, now)
            case "quieto":
                self._hush(command.hours or 0.0, update_id, now)
            case "abrir":
                data: dict[str, Any] = {"devs": list(command.devs)} if command.devs else {}
                command_id = await self._publish(VISIT_OPEN, data)
                self._asked[command_id] = Asked("abrir", VISIT_OPENED, update_id, now)
            case "fechar":
                command_id = await self._publish(VISIT_CLOSE, {})
                self._asked[command_id] = Asked("fechar", VISIT_CLOSED, update_id, now)
            case "pausar":
                command_id = await self._publish(PAUSE, {"dev": command.devs[0]})
                self._asked[command_id] = Asked("pausar", PAUSE_REQUESTED, update_id, now)
            case "teto":
                await self._set_cap(command.usd or 0.0, update_id, now)
            case "resumo":
                if self._summary is None:
                    self._reply(update_id, "O resumo do dia não está ligado nesta central.", now)
                else:
                    self._reply(update_id, await self._summarize(self._local_day(now)), now)
            case _:
                text = (
                    HELP
                    if command.problem is None
                    else f"{command.problem.capitalize()}.\n\n{HELP}"
                )
                self._reply(update_id, text, now)

    async def _note(self, update_id: int, text: str, now: datetime) -> None:
        """O recado: vai ao kernel, que o põe na tela. Sem resposta, para a linha ficar quieta; só a
        recusa volta. O texto nunca vai ao registro."""
        command_id = await self._publish(NOTE, {"text": text})
        self._asked[command_id] = Asked("recado", NOTED, update_id, now)
        self._telemetry.info("phone.noted", length=len(text))

    async def _relight(self, update_id: int, now: datetime) -> None:
        """O `/religar`: fecha o fusível, se aberto, e solta o freio das mentes na guarda."""
        parts: list[str] = []
        if self.line.blown is not None:
            self.line.reset()
            self._ledger.blow(None)
            self._telemetry.info("phone.fuse_closed")
            parts.append("Linha religada.")
            for side, limit in _FUSES.items():
                if self._ledger.mark(f"fusivel:{side}") is not None:
                    self._ledger.set_mark(f"fusivel:{side}", None)
                    await self._limit(limit, "linha", "fechou")
        await self._publish(SWITCH, {"on": True, "reason": "o /religar do telefone"})
        if self.guard is None:
            parts.append("Pedi à guarda para religar as mentes.")
        elif self.guard.get("stopped"):
            parts.append("As mentes voltam a ligar.")
        else:
            parts.append("O freio das mentes já estava solto.")
        self._reply(update_id, " ".join(parts), now)

    def _hush(self, hours: float, update_id: int, now: datetime) -> None:
        """O `/quieto`: as mãos esperam até a hora; com zero, o silêncio acaba."""
        if hours <= 0:
            self._ledger.set_mark("quieto", None)
            self.line.hush(None)
            text = "A linha voltou a tocar: as perguntas que esperavam saem agora."
        else:
            until = now + timedelta(hours=hours)
            self._ledger.set_mark("quieto", until)
            self.line.hush(until)
            hhmm = until.astimezone(self.line.rules.zone).strftime("%H:%M")
            text = (
                f"Quieto até as {hhmm}: as perguntas dos devs esperam; os alarmes e as respostas "
                "passam. O /quieto 0 acaba antes."
            )
        self._reply(update_id, text, now)

    async def _stranger(self, update: PhoneUpdate, now: datetime) -> None:
        if (
            self._ledger.paired() is None
            and update.kind == "text"
            and update.chat_id is not None
            and not update.from_bot
            and self.pairing.waiting
        ):
            claim = self.pairing.claim(update.text, now)
            self._telemetry.info("phone.pairing", claim=claim)
            if claim == "paired":
                self._ledger.pair(update.chat_id)
                text = "Telefone ligado ao escritório. As mãos levantadas chegam aqui."
                self._enqueue(f"pareou:{update.update_id}", "reply", text, now)
                await self.ring_missed()
            if claim in ("paired", "burned", "expired"):  # a tela troca o código pelo que houve
                await self.announce()
            return
        self._telemetry.info("phone.stranger", kind=update.kind)
        if self._stranger_at is None or now - self._stranger_at >= STRANGER_EVERY:
            self._stranger_at = now
            await self._limit("linha_estranho", "linha", "ignorou")

    async def _answer(
        self,
        hand: str,
        update_id: int,
        *,
        option: int | None = None,
        text: str | None = None,
        how: str | None = None,
    ) -> None:
        if self._ledger.row(hand) is None:
            self._telemetry.warning("phone.unknown_hand", hand_id=hand)
            return
        asks = hand.startswith("pergunta-")
        data: dict[str, Any] = {"question_id" if asks else "hand_id": hand}
        if how is not None:
            data["how"] = how
        if option is not None:
            data["option"] = option
        if text is not None:
            data["text"] = text
        command, fact = (QUESTION_ANSWER, QUESTION_ANSWERED) if asks else (ANSWER, ANSWERED)
        command_id = await self._publish(command, data)
        self._asked[command_id] = Asked("resposta", fact, update_id, self._clock.now())
        self._telemetry.info("phone.answer", hand_id=hand, option=option, text=text is not None)

    def _received(self, update: PhoneUpdate, command: Command | None) -> dict[str, Any]:
        """O fato do que chegou da conversa pareada, sem o texto: o tipo, o comando e a mão."""
        if command is not None:
            data: dict[str, Any] = {"kind": "command", "command": command.name}
            if command.name == "quieto" and command.hours is not None:
                data["hours"] = command.hours
            return data
        if update.kind == "button":
            found = _BUTTON.match(update.data)
            return {"kind": "button"} | ({} if found is None else {"hand_id": found["hand"]})
        if update.kind == "text" and update.text.strip():
            quoted = None if update.reply_to is None else self._ledger.by_phone_id(update.reply_to)
            if quoted is not None and quoted.hand_id is not None:
                return {"kind": "answer", "hand_id": quoted.hand_id}
            return {"kind": "note"}
        return {"kind": "other"}

    # ------------------------------------------------------------------ as travas

    def _today(self, now: datetime) -> str:
        """O dia do mundo (o da última foto), ou o de São Paulo antes dela."""
        if self.world.simtime:
            return self.world.simtime[:10]
        return now.astimezone(self.line.rules.zone).date().isoformat()

    def _load_limits(self) -> tuple[str | None, dict[tuple[str, str], int]]:
        if self._blobs is None:
            return None, {}
        try:
            raw = cast(Mapping[str, Any], json.loads(self._blobs.get(LIMITS_KEY)))
        except FileNotFoundError, KeyError:
            return None, {}
        rows = cast(Sequence[Sequence[Any]], raw.get("counts") or ())
        return str(raw.get("day")), {(str(r[0]), str(r[1])): int(r[2]) for r in rows}

    def _save_limits(self) -> None:
        if self._blobs is not None:
            rows = [[limit, who, n] for (limit, who), n in sorted(self.limits.items())]
            data = json.dumps({"day": self._limits_day, "counts": rows}, ensure_ascii=False)
            self._blobs.put(LIMITS_KEY, data.encode())

    async def _on_limits(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        try:
            for _, envelope in batch:
                self.on_limit(envelope)
            self._save_limits()
        except Exception as error:
            self.failure = error
            raise

    async def _on_failed(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        try:
            for _, envelope in batch:
                self.on_call_failed(envelope)
        except Exception as error:
            self.failure = error
            raise

    def on_call_failed(self, envelope: Envelope) -> None:
        """Uma chamada de modelo que falhou: só a conta sem crédito (a ADR-0112) vira alarme, e só
        a de hoje, no relógio de parede: a primeira subida lê as falhas antigas do stream."""
        now, zone = self._clock.now(), self.line.rules.zone
        day = datetime.fromisoformat(str(envelope["time"]).replace("Z", "+00:00")).astimezone(zone)
        if day.date() != now.astimezone(zone).date():
            return
        alarm = credit_alarm(cast(Mapping[str, Any], envelope["data"]), day.date().isoformat())
        if alarm is not None:
            self._alarm(alarm, now)

    def on_limit(self, envelope: Envelope) -> None:
        """Uma trava atingida, de quem for: conta no dia dela, para o `/estado`. O fusível de
        respostas de um dev vira alarme, depois de a central alcançar as travas."""
        data = cast(Mapping[str, Any], envelope["data"])
        if data.get("outcome") == "fechou":  # o fim de um fusível não é um disparo
            return
        simtime = envelope.get("simtime")
        day = (
            str(simtime)[:10]
            if simtime
            else datetime.fromisoformat(str(envelope["time"]).replace("Z", "+00:00"))
            .astimezone(self.line.rules.zone)
            .date()
            .isoformat()
        )
        if day != self._limits_day:
            if self._limits_day is not None and day < self._limits_day:
                return  # uma reentrega de um dia que já passou
            self._limits_day, self.limits = day, {}
        key = (str(data["limit"]), str(data["who"]))
        self.limits[key] = self.limits.get(key, 0) + 1
        if self._limits_live and data["limit"] == "respostas_dev":
            dev = str(data["who"])
            text = (
                f"O fusível de respostas de {self._name(dev)} abriu: "
                f"{data.get('value', '?')} respostas do modelo na última hora do mundo. "
                "A rotina responde por ele até a hora passar."
            )
            self._alarm(Alarm(f"respostas:{envelope['id']}", text), self._clock.now())

    async def _limit(
        self,
        limit: str,
        who: str,
        outcome: str,
        *,
        threshold: int | None = None,
        value: int | None = None,
        about: str | None = None,
        detail: str | None = None,
    ) -> None:
        """Uma trava da linha disparou: o fato, sem o texto de ninguém."""
        data: dict[str, Any] = {"limit": limit, "who": who, "outcome": outcome}
        extra = {"threshold": threshold, "value": value, "about": about, "detail": detail}
        data |= {k: v for k, v in extra.items() if v is not None}
        self._telemetry.warning("phone.limit", limit=limit, outcome=outcome)
        await self._record(LIMIT_REACHED, data)

    async def _record(self, kind: str, data: Mapping[str, Any]) -> None:
        """Um fato `observer` da central, com o tick e a hora do mundo que ela já viu. A falha em
        publicá-lo não para a linha: fica no registro."""
        envelope = self._envelope(kind, data)
        if self.world.tick > 0:
            envelope["tick"] = self.world.tick
        if self.world.simtime:
            envelope["simtime"] = self.world.simtime
        try:
            await self._bus.publish(subject(kind, self._worldid), envelope)
        except Exception as error:
            self._telemetry.error("phone.record_failed", type=kind, error=repr(error))

    async def _publish(self, kind: str, data: Mapping[str, Any]) -> str:
        """Manda um comando da central e devolve o id dele, que o fato e a recusa trazem."""
        envelope = self._envelope(kind, data)
        await self._bus.publish(subject(kind, self._worldid), envelope)
        return str(envelope["id"])

    def _envelope(self, kind: str, data: Mapping[str, Any]) -> dict[str, Any]:
        info = CONTRACT_TYPES[kind]
        envelope: dict[str, Any] = {
            "specversion": "1.0",
            "id": self._ids.new_id(),
            "source": f"/phone/{self._worldid}",
            "type": kind,
            "time": self._clock.now().isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "datacontenttype": "application/json",
            "dataschema": info.dataschema,
            "worldid": self._worldid,
            "cartridge": self._cartridge,
            "seq": self._seq,
            "actor": ACTOR,
            "provenance": "real",
            "visibility": info.visibility,
            "data": dict(data),
        }
        self._seq += 1
        return envelope


def _stamp(at: datetime) -> str:
    """A hora de parede em UTC, com milissegundos, como o resto dos sinais de vida."""
    return at.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
