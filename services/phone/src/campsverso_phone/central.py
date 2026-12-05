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
  `cmd.office.hand.answer.v1`, e o `/religar` fecha o fusível. Os outros comandos e os recados
  chegam no passo 5.
- **Avisa** (`alarms.py`): o teto de gasto, pelo sinal de vida da guarda, e a troca recusada, a
  volta e o laço de quedas, pelo diário do supervisor. Cada alarme sai uma vez, a qualquer hora.

A central não lê o estado do mundo, só os fatos das mãos, e nenhuma mente lê o que ela recebe: a
resposta entra no mundo pelo kernel, que a confere como a da tela.
"""

import re
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, cast

from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_phone.alarms import Alarm, budget_alarms, supervisor_alarm
from campsverso_phone.line import Fuse, Line, LineRules, from_user
from campsverso_phone.pairing import Pairing, new_code
from campsverso_ports import (
    Consumer,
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
    Telemetry,
    WallClock,
)

PHONED = "campsverso.office.hand.phoned.v1"
ANSWERED = "campsverso.office.hand.answered.v1"
EXPIRED = "campsverso.office.hand.expired.v1"
ANSWER = "campsverso.cmd.office.hand.answer.v1"
GUARD_PULSE = "campsverso.live.budget.v1"
ACTOR = "system/phone"
TEXT_MAX = 1000  # a régua do robô `telefone` e o limite da resposta no kernel
_BUTTON = re.compile(r"^(?P<hand>mao-[0-9]+):(?P<option>[1-4])$")
_RELIGHT = re.compile(r"^/religar(?:@\w+)?\s*$", re.IGNORECASE)


def _clip(text: str, room: int) -> str:
    return text if len(text) <= room else text[: max(0, room - 1)].rstrip() + "…"


def hand_text(name: str, number: int, question: str, fallback: str | None) -> str:
    """A mensagem de uma mão: quem pergunta e em que pedido, a pergunta e o plano do dev. Cabe na
    régua do robô (1.000 caracteres): o plano encurta primeiro, depois a pergunta."""
    head = f"{name} pergunta no pedido {number}:\n"
    tail = f"\n\nSe ninguém responder: {fallback}" if fallback else ""
    tail = _clip(tail, max(0, TEXT_MAX - len(head) - min(len(question), 600)))
    return head + _clip(question, TEXT_MAX - len(head) - len(tail)) + tail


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
        rules: LineRules | None = None,
        pairing: Pairing | None = None,
        codes: Callable[[], str] = new_code,
    ) -> None:
        self._worldid = worldid
        self._bus, self._phone, self._ledger, self._check = bus, phone, ledger, check
        self._clock, self._ids, self._telemetry = clock, ids, telemetry
        self._names = dict(names or {})
        self._callers = frozenset(callers)
        self.pairing = pairing or Pairing()
        self._codes = codes
        now = clock.now()
        self.line = Line.restored(
            rules or LineRules(), ledger.sent_since(now - timedelta(days=1)), blown=ledger.blown()
        )
        self._waits: dict[str, datetime] = {}
        self._cartridge = "office_campsverso"
        self._seq = 0
        self._consumer: Consumer | None = None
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

    def pairing_code(self) -> str | None:
        """Sem telefone pareado, um código novo quando o anterior venceu, queimou ou nunca houve: a
        raiz o grava num arquivo só do usuário, até a tela mostrá-lo (o passo 7). O código nunca
        vai ao registro."""
        now = self._clock.now()
        if self._ledger.paired() is not None or self.pairing.live(now):
            return None
        code = self._codes()
        until = self.pairing.offer(code, now)
        self._telemetry.info("phone.pairing_offered", until=until.isoformat())
        return code

    # ------------------------------------------------------------------ as mãos

    async def start(self) -> None:
        """Assina as mãos e alcança o stream antes de mandar a primeira: numa subida, a mão que
        foi levantada e respondida enquanto a central estava fora entra e sai da fila sem tocar o
        celular."""
        w = self._worldid
        self._consumer = await self._bus.consume(
            f"campsverso.{w}.world.office.hand.>", f"phone-{w}-hands", self._on_hands
        )
        await self._consumer.caught_up()
        self._guard_live = await self._bus.subscribe(f"campsverso.{w}.live.budget", self._on_guard)

    async def stop(self) -> None:
        if self._guard_live is not None:
            await self._guard_live.unsubscribe()
            self._guard_live = None
        if self._consumer is not None:
            await self._consumer.unsubscribe()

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
            await self._closed(str(data["hand_id"]), kind == ANSWERED)

    def _name(self, dev: str) -> str:
        return self._names.get(dev) or dev.capitalize()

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
        refused = await self._check.check(dev, number, text, options)
        if refused is not None:
            self._telemetry.warning("phone.refused", hand_id=hand, reason=refused[:200])
            return
        buttons = tuple(PhoneButton(o, f"{hand}:{i}") for i, o in enumerate(options, 1))
        row = OutgoingRow(hand, "hand", chat, text, buttons, self._clock.now(), hand_id=hand)
        if self._ledger.enqueue(row):
            self._telemetry.info("phone.queued", key=hand, kind="hand", ticket_number=number)

    async def _closed(self, hand: str, answered: bool) -> None:
        row = self._ledger.row(hand)
        if row is None:
            return
        if row.state == "queued":
            self._ledger.cancel(hand)
            self._telemetry.info("phone.canceled", key=hand, answered=answered)
        elif row.state == "sent" and row.phone_id is not None and row.buttons:
            try:
                await self._phone.clear_buttons(row.chat_id, row.phone_id)
            except PhoneError as error:  # a pergunta fica com os botões; o kernel recusa o toque
                self._telemetry.warning("phone.clear_failed", key=hand, error=str(error))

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
        first = self._ledger.mark("guarda") is None
        if first:
            self._ledger.set_mark("guarda", now)
        for alarm in budget_alarms(pulse):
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
            self._enqueue(alarm.key, "alarm", alarm.text, now)
            self._telemetry.warning("phone.alarm", key=alarm.key)

    # ------------------------------------------------------------------ mandar

    async def pump(self) -> int:
        """Uma volta na fila: manda o que as regras deixam agora. Devolve quantas saíram. O
        fusível que abre no meio da volta manda o alarme dele nela mesma."""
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
                    continue
                sent += await self._send(row, now)
        return sent

    async def _send(self, row: OutgoingRow, now: datetime) -> int:
        attempts = self._ledger.attempt(row.key)
        try:
            phone_id = await self._phone.send(PhoneMessage(row.chat_id, row.text, row.buttons))
        except PhoneError as error:
            retry = self.line.retry(attempts, now, error.retry_after)
            if retry.verdict == "drop":
                self._ledger.mark_failed(row.key)
                self._telemetry.error("phone.failed", key=row.key, error=str(error))
            else:
                assert retry.until is not None
                self._waits[row.key] = retry.until
                self._telemetry.warning("phone.retry", key=row.key, error=str(error))
            return 0
        self._waits.pop(row.key, None)
        self._ledger.mark_sent(row.key, phone_id, now)
        self.line.sent(row.kind, now)
        self._telemetry.info("phone.sent", key=row.key, kind=row.kind, phone_id=phone_id)
        return 1

    def _enqueue(self, key: str, kind: OutgoingKind, text: str, at: datetime) -> None:
        chat = self._ledger.paired()
        if chat is not None and self._ledger.enqueue(OutgoingRow(key, kind, chat, text, (), at)):
            self._telemetry.info("phone.queued", key=key, kind=kind)

    async def _blow(self, fuse: Fuse) -> None:
        self._ledger.blow(fuse.at)
        self._telemetry.error("phone.fuse", side=fuse.side, count=fuse.count)
        self._enqueue(
            f"fusivel:{fuse.at.isoformat(timespec='seconds')}", "alarm", fuse.alarm(), fuse.at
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
        if update.kind == "button" and update.button_id is not None:
            note = "A linha está parada." if self.line.blown else None
            try:
                await self._phone.answer_button(update.button_id, note)
            except PhoneError as error:
                self._telemetry.warning("phone.button_ack_failed", error=str(error))
        if self.line.blown is not None:
            if update.kind == "text" and _RELIGHT.match(update.text.strip()):
                self.line.reset()
                self._ledger.blow(None)
                self._telemetry.info("phone.fuse_closed")
                self._enqueue(f"religou:{update.update_id}", "reply", "Linha religada.", now)
            return
        if update.kind == "button":
            found = _BUTTON.match(update.data)
            if found is None:
                self._telemetry.warning("phone.bad_button", data=update.data[:64])
                return
            await self._answer(found["hand"], option=int(found["option"]))
        elif update.kind == "text" and update.reply_to is not None:
            row = self._ledger.by_phone_id(update.reply_to)
            if row is None or row.hand_id is None or not update.text.strip():
                self._telemetry.info("phone.note", reason="reply_to_unknown")
                return
            await self._answer(row.hand_id, text=update.text.strip()[:TEXT_MAX])
        else:
            self._telemetry.info("phone.note", kind=update.kind)  # os comandos e recados: passo 5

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
            return
        self._telemetry.info("phone.stranger", kind=update.kind)

    async def _answer(
        self, hand: str, *, option: int | None = None, text: str | None = None
    ) -> None:
        if self._ledger.row(hand) is None:
            self._telemetry.warning("phone.unknown_hand", hand_id=hand)
            return
        data: dict[str, Any] = {"hand_id": hand}
        if option is not None:
            data["option"] = option
        if text is not None:
            data["text"] = text
        info = CONTRACT_TYPES[ANSWER]
        envelope: dict[str, Any] = {
            "specversion": "1.0",
            "id": self._ids.new_id(),
            "source": f"/phone/{self._worldid}",
            "type": ANSWER,
            "time": self._clock.now().isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "datacontenttype": "application/json",
            "dataschema": info.dataschema,
            "worldid": self._worldid,
            "cartridge": self._cartridge,
            "seq": self._seq,
            "actor": ACTOR,
            "provenance": "real",
            "visibility": info.visibility,
            "data": data,
        }
        self._seq += 1
        await self._bus.publish(subject(ANSWER, self._worldid), envelope)
        self._telemetry.info("phone.answer", hand_id=hand, option=option, text=text is not None)
