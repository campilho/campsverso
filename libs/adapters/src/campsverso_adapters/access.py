"""A entrada no escritório (o M33, ADR-0104): a sessão assinada e a espera de quem erra a senha.

**A sessão é um cookie, sem estado no servidor (decisão 1):** a pessoa, a geração e a validade,
assinados com HMAC-SHA256 pela chave do `.env` (`GATEWAY_SESSION_KEY`). A troca de versão reinicia
o gateway, e a sessão sobrevive a ela. Subir a geração da pessoa (`make pessoa SAIR=1`, ou uma
senha nova) derruba todas as sessões dela, na próxima conferência.

**Quem erra espera:** 1 s, 2 s, 4 s, até 5 minutos, por login e por endereço, na memória do
gateway. Durante a espera a senha nem é conferida. A resposta é a mesma para o login que não existe
e para a senha errada.

**Sem login** (`gateway.login: false`, o sandbox e os testes; decisão 2), toda tela é o proprietário
local, com o controlador de sempre (`human/camps-browser`).
"""

import base64
import binascii
import hashlib
import hmac
import json
import time
from collections import OrderedDict
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, cast

from campsverso_ports import LOGIN, IdentityPort, Person

COOKIE = "campsverso_sessao"
SESSION_DAYS = 30
KEY_BYTES_MIN = 32
WAIT_FIRST = 1.0
WAIT_MAX = 300.0
TRACKED_MAX = 10_000  # quantos logins e endereços a espera lembra; o mais velho sai primeiro

# O dono da máquina quando não há login: o controlador de sempre, para o sandbox e os testes.
LOCAL_OWNER = Person(login="camps-browser", name="Camps", role="owner", generation=0)


class AccessError(Exception):
    """A configuração da entrada não serve (a chave curta ou ausente)."""


def session_key(text: str | None) -> bytes:
    """A chave do `.env`, em hexadecimal; recusa a ausente e a curta."""
    if not text:
        raise AccessError("falta GATEWAY_SESSION_KEY no .env; rode `make secrets`")
    try:
        key = bytes.fromhex(text.strip())
    except ValueError as error:
        raise AccessError("GATEWAY_SESSION_KEY não é hexadecimal") from error
    if len(key) < KEY_BYTES_MIN:
        raise AccessError(f"GATEWAY_SESSION_KEY precisa de {KEY_BYTES_MIN} bytes ou mais")
    return key


def _b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


@dataclass(frozen=True, slots=True)
class Session:
    login: str
    generation: int
    expires: float  # segundos desde a época


class SessionSigner:
    def __init__(self, key: bytes, days: float = SESSION_DAYS) -> None:
        if len(key) < KEY_BYTES_MIN:
            raise AccessError(f"a chave da sessão precisa de {KEY_BYTES_MIN} bytes ou mais")
        self._key = key
        self.seconds = days * 86_400

    def issue(self, person: Person, now: float) -> str:
        body = {"p": person.login, "g": person.generation, "e": int(now + self.seconds)}
        payload = _b64(json.dumps(body, separators=(",", ":"), sort_keys=True).encode("utf-8"))
        return f"{payload}.{self._sign(payload)}"

    def read(self, token: str | None, now: float) -> Session | None:
        """A sessão do cookie, se a assinatura confere e ela não venceu; senão `None`."""
        if not token or not token.isascii() or token.count(".") != 1:
            return None
        payload, signature = token.split(".")
        if not hmac.compare_digest(signature, self._sign(payload)):
            return None
        try:
            body = cast(Mapping[str, Any], json.loads(_unb64(payload)))
            session = Session(str(body["p"]), int(body["g"]), float(body["e"]))
        except ValueError, KeyError, TypeError, binascii.Error:
            return None
        if session.expires <= now or not LOGIN.match(session.login):
            return None
        return session

    def _sign(self, payload: str) -> str:
        return _b64(hmac.new(self._key, payload.encode("ascii"), hashlib.sha256).digest())


class LoginThrottle:
    """A espera crescente depois de cada erro, por chave (o login e o endereço)."""

    def __init__(self, first: float = WAIT_FIRST, most: float = WAIT_MAX) -> None:
        self._first, self._most = first, most
        self._failures: OrderedDict[str, tuple[int, float]] = OrderedDict()

    def wait(self, keys: tuple[str, ...], now: float) -> float:
        """Quantos segundos faltam até a próxima tentativa valer; 0 se já vale."""
        longest = 0.0
        for key in keys:
            entry = self._failures.get(key)
            if entry is not None:
                failures, last = entry
                longest = max(longest, last + self._delay(failures) - now)
        return max(0.0, longest)

    def failed(self, keys: tuple[str, ...], now: float) -> None:
        for key in keys:
            failures, _ = self._failures.pop(key, (0, now))
            self._failures[key] = (failures + 1, now)
        while len(self._failures) > TRACKED_MAX:
            self._failures.popitem(last=False)

    def succeeded(self, keys: tuple[str, ...]) -> None:
        for key in keys:
            self._failures.pop(key, None)

    def _delay(self, failures: int) -> float:
        return min(self._most, self._first * 2 ** (failures - 1))


@dataclass(frozen=True, slots=True)
class Entry:
    """O resultado de uma tentativa de entrar."""

    person: Person | None = None
    token: str | None = None
    wait: float = 0.0  # segundos até poder tentar de novo
    held: bool = False  # a tentativa caiu na espera, e a senha nem foi conferida

    @property
    def ok(self) -> bool:
        return self.person is not None


class Access:
    """Quem está na tela: a entrada pela senha e a conferência da sessão a cada pedido."""

    def __init__(
        self,
        identity: IdentityPort | None,
        signer: SessionSigner | None,
        *,
        now: Callable[[], float] = time.time,
        throttle: LoginThrottle | None = None,
    ) -> None:
        if (identity is None) != (signer is None):
            raise AccessError("o login pede as pessoas e a chave da sessão juntas")
        self._identity, self._signer = identity, signer
        self._now = now
        self._throttle = throttle or LoginThrottle()

    @classmethod
    def open(cls) -> Access:
        """Sem login: toda tela é o proprietário local (decisão 2)."""
        return cls(None, None)

    @property
    def required(self) -> bool:
        return self._identity is not None

    @property
    def max_age(self) -> int:
        return 0 if self._signer is None else int(self._signer.seconds)

    def enter(self, login: str, password: str, address: str) -> Entry:
        if self._identity is None or self._signer is None:
            return Entry(person=LOCAL_OWNER)
        login = login.strip().lower()
        keys = (f"login:{login}", f"ip:{address}")
        now = self._now()
        wait = self._throttle.wait(keys, now)
        if wait > 0:
            return Entry(wait=wait, held=True)
        person = self._identity.check(login, password)
        if person is None:
            self._throttle.failed(keys, self._now())
            return Entry(wait=self._throttle.wait(keys, self._now()))
        self._throttle.succeeded(keys)
        return Entry(person=person, token=self._signer.issue(person, now))

    def who(self, token: str | None) -> Person | None:
        """A pessoa da sessão, como ela está agora; `None` sem sessão, vencida ou derrubada."""
        if self._identity is None or self._signer is None:
            return LOCAL_OWNER
        session = self._signer.read(token, self._now())
        if session is None:
            return None
        person = self._identity.person(session.login)
        if person is None or person.generation != session.generation:
            return None
        return person
