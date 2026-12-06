"""O pareamento (o M29, ADR-0098; o plano, §3): como a linha descobre qual conversa é a do usuário.

A tela do operador pede um código ("Ligar o telefone", o passo 7) e o mostra, e o usuário o manda
ao bot com `/start <código>`; o link do bot com o código (`t.me/<bot>?start=<código>`) faz o mesmo.
Daí em diante, só essa conversa é ouvida.

- **O código** tem 8 letras e números sem os que se confundem (0 e O, 1 e I): 32^8, cerca de um
  trilhão. Ele vale 10 minutos e uma vez só.
- **Quem chuta** perde: 5 códigos errados queimam o código, e a tela precisa mostrar outro.
- **Um `/start` sem código** (o botão "Começar" do Telegram) não conta como chute.

A geração usa o `secrets` por padrão; os testes passam um sorteio fixo. A comparação não vaza, pelo
tempo, quantas letras acertaram.
"""

import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from hmac import compare_digest
from typing import Literal

ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0, O, 1 e I
LENGTH = 8
_START = re.compile(r"^/start(?:@\w+)?(?:\s+(?P<code>\S+))?\s*$", re.IGNORECASE)

type Claim = Literal["paired", "not_start", "no_code", "closed", "expired", "wrong", "burned"]


def new_code(randbelow: Callable[[int], int] = secrets.randbelow) -> str:
    return "".join(ALPHABET[randbelow(len(ALPHABET))] for _ in range(LENGTH))


@dataclass
class Pairing:
    ttl: timedelta = timedelta(minutes=10)
    tries: int = 5
    _code: str | None = None
    _expires: datetime | None = None
    _wrong: int = 0

    def offer(self, code: str, now: datetime) -> datetime:
        """Um código novo, que troca o anterior; devolve até quando ele vale."""
        if now.tzinfo is None:
            raise ValueError("o pareamento só conta horas com fuso")
        self._code, self._expires, self._wrong = code.upper(), now + self.ttl, 0
        return self._expires

    @property
    def waiting(self) -> bool:
        """Há um código mostrado na tela, ainda não usado nem queimado."""
        return self._code is not None

    def live(self, now: datetime) -> bool:
        """O código mostrado ainda vale agora: nem usado, nem queimado, nem vencido."""
        return self._code is not None and self._expires is not None and now < self._expires

    def shown(self, now: datetime) -> tuple[str, datetime] | None:
        """O código que vale agora e até quando, para a tela; nenhum fora disso."""
        if self._code is None or self._expires is None or now >= self._expires:
            return None
        return self._code, self._expires

    def claim(self, text: str, now: datetime) -> Claim:
        """Uma mensagem de uma conversa ainda não pareada: é o `/start` com o código certo?"""
        found = _START.match(text.strip())
        if found is None:
            return "not_start"
        sent = found.group("code")
        if sent is None:
            return "no_code"
        if self._code is None or self._expires is None:
            return "closed"
        if now >= self._expires:
            self._code = self._expires = None
            return "expired"
        if not compare_digest(sent.upper().encode(), self._code.encode()):
            self._wrong += 1
            if self._wrong >= self.tries:
                self._code = self._expires = None
                return "burned"
            return "wrong"
        self._code = self._expires = None
        return "paired"
