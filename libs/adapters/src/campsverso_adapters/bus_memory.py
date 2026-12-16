"""EventBus em memória: testes e, no futuro, forks sem NATS (D4)."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from campsverso_ports import BatchHandler, BusUnavailableError, Envelope, Handler, Responder


def subject_matches(pattern: str, subject: str) -> bool:
    """Casamento de assunto no estilo NATS: `*` é um token, `>` é o resto (um ou mais tokens)."""
    wanted, actual = pattern.split("."), subject.split(".")
    for index, piece in enumerate(wanted):
        if piece == ">":
            return len(actual) > index
        if index >= len(actual) or (piece != "*" and piece != actual[index]):
            return False
    return len(wanted) == len(actual)


@dataclass(eq=False)
class _Answer:
    bus: InMemoryBus
    pattern: str
    responder: Responder

    async def unsubscribe(self) -> None:
        self.bus.answers.remove(self)


@dataclass(eq=False)
class _Subscription:
    bus: InMemoryBus
    pattern: str
    handler: Handler

    async def unsubscribe(self) -> None:
        self.bus.remove(self)

    async def caught_up(self) -> None:
        """A entrega em memória é síncrona: quem publicou já foi entregue."""


class InMemoryBus:
    """Entrega síncrona, na ordem de publicação, a cada assinatura que casa com o assunto."""

    def __init__(self) -> None:
        self._subscriptions: list[_Subscription] = []
        self.published: list[tuple[str, Envelope]] = []
        self.announced: list[tuple[str, Mapping[str, Any]]] = []  # avisos: fora do `published`
        self.answers: list[_Answer] = []  # quem responde às perguntas (o M34)
        self.asked: list[tuple[str, Mapping[str, Any]]] = []

    async def announce(self, subject: str, message: Mapping[str, Any]) -> None:
        self.announced.append((subject, message))
        for subscription in list(self._subscriptions):
            if subject_matches(subscription.pattern, subject):
                await subscription.handler(subject, message)

    async def publish(self, subject: str, envelope: Envelope) -> None:
        self.published.append((subject, envelope))
        for subscription in list(self._subscriptions):
            if subject_matches(subscription.pattern, subject):
                await subscription.handler(subject, envelope)

    async def subscribe(self, pattern: str, handler: Handler) -> _Subscription:
        subscription = _Subscription(self, pattern, handler)
        self._subscriptions.append(subscription)
        return subscription

    async def ask(
        self, subject: str, message: Mapping[str, Any], timeout: float
    ) -> Mapping[str, Any]:
        """A primeira resposta que casa com o assunto; sem ninguém, como o NATS sem resposta."""
        self.asked.append((subject, message))
        for answer in list(self.answers):
            if subject_matches(answer.pattern, subject):
                return await answer.responder(subject, message)
        raise BusUnavailableError(f"ninguém responde em {subject}")

    async def answer(self, pattern: str, responder: Responder) -> _Answer:
        answer = _Answer(self, pattern, responder)
        self.answers.append(answer)
        return answer

    async def consume(self, pattern: str, durable: str, handler: BatchHandler) -> _Subscription:
        """Sem durabilidade em memória: entrega cada mensagem como um lote de uma."""

        async def one(subject: str, envelope: Envelope) -> None:
            await handler([(subject, envelope)])

        return await self.subscribe(pattern, one)

    def remove(self, subscription: _Subscription) -> None:
        self._subscriptions.remove(subscription)
