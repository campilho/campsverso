"""O serviço do FOS 9000 (o M36, ADR-0107): a ligação do acervo com o escritório.

Responde, pela pergunta e resposta do NATS, em três assuntos que nenhum stream guarda:
- `live.knowledge.ask`: os pedidos das pessoas, que só o gateway faz, com os direitos do papel;
- `live.knowledge.upload`: os arquivos, que também vêm do gateway, num assunto à parte: ler um
  arquivo pode levar um minuto, e a busca não espera por ele;
- `live.knowledge.dev.<avatar>`: os pedidos dos devs, que só as mentes fazem. O nome do dev vem do
  assunto, e os direitos são os fixos dele: o que vier no pedido não conta (o princípio 5).

A cada `PULSE_SECONDS`, e logo que muda, dá o sinal de vida em `live.knowledge`: o estado da máquina
da sala e quantas coisas esperam a revisão. Não fala com o kernel e não muda nada no mundo.
"""

import asyncio
import contextlib
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Literal

from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_knowledge.answer import Desk
from campsverso_knowledge.intake import Intake, original_key
from campsverso_knowledge.library import DEV_RIGHTS, Library, stamp
from campsverso_ports import (
    BlobStore,
    BusUnavailableError,
    Draft,
    EventBus,
    IdGenerator,
    KnowledgeError,
    Subscription,
    Telemetry,
    WallClock,
)

ASK = "campsverso.live.knowledge.ask.v1"
REPLY = "campsverso.live.knowledge.reply.v1"
PULSE = "campsverso.live.knowledge.v1"
ASKED = "campsverso.knowledge.asked.v1"
QUESTIONS = frozenset({"question", "answer", "questions"})  # as que a mesa das perguntas atende
PULSE_SECONDS = 5.0
PURGE_EVERY = 720  # sinais de vida: uma vez por hora
DEV_OPS = frozenset({"search", "question", "answer", "propose", "rules"})

type Valid = Callable[[Mapping[str, Any]], bool]


class KnowledgeService:
    def __init__(
        self,
        worldid: str,
        bus: EventBus,
        library: Library,
        intake: Intake,
        blobs: BlobStore,
        desk: Desk,
        clock: WallClock,
        ids: IdGenerator,
        telemetry: Telemetry,
        cartridge: str,
        valid: Valid = lambda _: True,
    ) -> None:
        self._worldid, self._bus, self._library = worldid, bus, library
        self._intake, self._blobs, self._desk = intake, blobs, desk
        self._ids, self._cartridge, self._seq = ids, cartridge, 0
        self._clock, self._telemetry, self._valid = clock, telemetry, valid
        self._subscriptions: list[Subscription] = []
        self._receiving = 0
        self._said: tuple[str, int] | None = None
        self._changed = asyncio.Event()

    # ------------------------------------------------------------- a vida

    def sync(self, drafts: Sequence[Draft]) -> int:
        """Os documentos da versão no ar; o que mudou entra, e o que saiu vai para o arquivo."""
        return self._library.port.sync_repository(drafts, "repositorio", self._library.now())

    def remember(self, drafts: Sequence[Draft]) -> int:
        """As memórias dos devs, como estão no arquivo dos fatos."""
        return self._library.port.sync_memories(drafts, self._library.now())

    def minutes(self, drafts: Sequence[Draft]) -> int:
        """As atas das reuniões que ainda não passaram pela Revisão."""
        added = self._library.port.sync_minutes(drafts, self._library.now())
        if added:
            self.changed()
        return added

    async def start(self) -> None:
        self.purge()
        self._desk.recover()
        base = f"campsverso.{self._worldid}.live.knowledge"
        for where, responder in (
            (f"{base}.ask", self._on_person),
            (f"{base}.upload", self._on_upload),
            (f"{base}.dev.*", self._on_dev),
        ):
            self._subscriptions.append(await self._bus.answer(where, responder))

    async def stop(self) -> None:
        for subscription in self._subscriptions:
            await subscription.unsubscribe()
        self._subscriptions.clear()
        await self._desk.stop()

    def purge(self) -> None:
        for sha256 in self._library.purge():
            self._blobs.delete(original_key(sha256))

    # ------------------------------------------------------------- os pedidos

    async def _on_person(self, _: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        rights = frozenset(str(r) for r in message.get("rights") or ())
        if (bad := self._malformed(message)) is not None:
            return bad
        return self._reply(self._serve(message, rights, "person"))

    def _serve(
        self, message: Mapping[str, Any], rights: frozenset[str], by: Literal["person", "dev"]
    ) -> Mapping[str, Any]:
        if message["op"] in QUESTIONS:
            return self._desk.serve(message, rights, by)
        reply = self._library.serve(message, rights)
        if reply["ok"] and message["op"] == "release":
            self._desk.describe(reply["item"]["item_id"])  # só agora um modelo pode lê-lo
        return reply

    async def _on_upload(self, _: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        rights = frozenset(str(r) for r in message.get("rights") or ())
        if (bad := self._malformed(message)) is not None:
            return bad
        reply = await self._intake.receive(message, rights)
        if reply["ok"] and not message.get("summary"):
            self._desk.describe(reply["item"]["item_id"])
        return self._reply(reply)

    async def _on_dev(self, subject: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        if (bad := self._malformed(message)) is not None:
            return bad
        if message["op"] not in DEV_OPS:
            return self._reply({"ok": False, "refused": True, "error": "um dev não faz isso"})
        dev = subject.rsplit(".", 1)[-1]
        if message["op"] == "propose":
            try:
                self._library.room_for_dev(dev, str(message.get("title") or ""))
            except KnowledgeError as error:
                return self._reply({"ok": False, "error": str(error)})
        return self._reply(self._serve({**message, "who": dev}, DEV_RIGHTS, "dev"))

    def _malformed(self, message: Mapping[str, Any]) -> Mapping[str, Any] | None:
        if self._valid(message) and message.get("worldid") == self._worldid:
            return None
        self._telemetry.warning("knowledge.malformed", op=str(message.get("op"))[:40])
        return self._reply({"ok": False, "error": "não entendi o pedido"})

    def _reply(self, body: Mapping[str, Any]) -> Mapping[str, Any]:
        reply = {"type": REPLY, "worldid": self._worldid, **body}
        if self._valid(reply):
            return reply
        self._telemetry.error("knowledge.bad_reply", keys=sorted(body))
        return {
            "type": REPLY,
            "worldid": self._worldid,
            "ok": False,
            "error": "o acervo se confundiu: veja o log do serviço",
        }

    # ------------------------------------------------------------- o fato de uma pergunta

    async def asked(self, data: Mapping[str, Any]) -> None:
        """Conta ao mundo que alguém perguntou, sem dizer o quê: o `make medida` e a tela leem."""
        info = CONTRACT_TYPES[ASKED]
        envelope: dict[str, Any] = {
            "specversion": "1.0",
            "id": self._ids.new_id(),
            "source": f"/knowledge/{self._worldid}",
            "type": ASKED,
            "time": self._clock.now().isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "datacontenttype": "application/json",
            "dataschema": info.dataschema,
            "worldid": self._worldid,
            "cartridge": self._cartridge,
            "seq": self._seq,
            "actor": "system/knowledge",
            "provenance": "real",
            "visibility": info.visibility,
            "data": dict(data),
        }
        self._seq += 1
        try:
            await self._bus.publish(subject(ASKED, self._worldid), envelope)
        except BusUnavailableError as error:
            self._telemetry.error("knowledge.fact_failed", error=repr(error))

    # ------------------------------------------------------------- o sinal de vida

    def working(self, on: bool) -> None:
        self._receiving += 1 if on else -1
        self._changed.set()

    def changed(self) -> None:
        self._changed.set()

    def state(self) -> str:
        if self._receiving > 0:
            return "recebendo"
        if (asking := self._desk.state()) is not None:
            return asking
        return "esperando" if self._library.waiting() else "ocioso"

    def pulse(self) -> dict[str, Any]:
        return {
            "type": PULSE,
            "worldid": self._worldid,
            "state": self.state(),
            "waiting": self._library.waiting(),
            "pulse_seconds": PULSE_SECONDS,
            "sent_at": stamp(self._clock.now()),
        }

    async def beat(self, stop: asyncio.Event) -> None:
        """O sinal de vida até `stop`; uma mudança o adianta."""
        turn = 0
        while not stop.is_set():
            turn += 1
            if turn % PURGE_EVERY == 0:
                self.purge()
            self._changed.clear()
            with contextlib.suppress(BusUnavailableError):
                await self._bus.announce(f"campsverso.{self._worldid}.live.knowledge", self.pulse())
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._changed.wait(), PULSE_SECONDS)
