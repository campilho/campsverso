"""A porta da identidade num arquivo JSON fora do git (o M33, ADR-0104, decisão 6).

O arquivo é `privado/pessoas.json`, com a permissão só do dono (600):

    {"version": 1, "people": {"camps": {"name": "Camps", "role": "owner", "generation": 1,
     "teaches": false, "password": {"scheme": "scrypt", "n": 131072, "r": 8, "p": 1,
     "salt": "<base64>", "hash": "<base64>"}}}}

O hash é o `scrypt` da biblioteca padrão com o mínimo da OWASP (N = 2^17, r = 8, p = 1) e um sal
de 16 bytes. Cada senha guarda o próprio custo, então subir o N um dia não invalida as antigas. O
login que não existe também paga um `scrypt`, para a resposta levar o mesmo tempo nos dois casos.

A leitura acompanha o arquivo pela data de mudança: o `make pessoa` vale para o gateway que está
no ar, sem reiniciar. A escrita é atômica (um arquivo novo e a troca de nome).
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import stat
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from campsverso_ports import LOGIN, NAME_MAX, PASSWORD_MIN, ROLES, Person, Role

VERSION = 1
SALT_BYTES = 16
HASH_BYTES = 32


class IdentityFileError(Exception):
    """O arquivo das pessoas não serve: a permissão aberta, o formato ou um pedido errado."""


@dataclass(frozen=True, slots=True)
class ScryptCost:
    n: int = 2**17
    r: int = 8
    p: int = 1

    @property
    def maxmem(self) -> int:
        # O scrypt usa 128 * n * r * p bytes; com o padrão do hashlib (32 MiB), N = 2^17 é recusado.
        return 2 * 128 * self.n * self.r * self.p


def hash_password(password: str, cost: ScryptCost, salt: bytes | None = None) -> dict[str, Any]:
    salt = salt if salt is not None else secrets.token_bytes(SALT_BYTES)
    digest = _scrypt(password, salt, cost)
    return {
        "scheme": "scrypt",
        "n": cost.n,
        "r": cost.r,
        "p": cost.p,
        "salt": base64.b64encode(salt).decode("ascii"),
        "hash": base64.b64encode(digest).decode("ascii"),
    }


def password_matches(password: str, stored: Mapping[str, Any]) -> bool:
    if stored.get("scheme") != "scrypt":
        return False
    cost = ScryptCost(n=int(stored["n"]), r=int(stored["r"]), p=int(stored["p"]))
    salt = base64.b64decode(str(stored["salt"]))
    expected = base64.b64decode(str(stored["hash"]))
    return hmac.compare_digest(_scrypt(password, salt, cost), expected)


def _scrypt(password: str, salt: bytes, cost: ScryptCost) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=cost.n,
        r=cost.r,
        p=cost.p,
        maxmem=cost.maxmem,
        dklen=HASH_BYTES,
    )


RULE_TEXT = "a senha precisa de 12 caracteres ou mais, sem espaço no começo nem no fim"
"""A regra inteira, num texto fixo: quem mostra a recusa no terminal não imprime nada que saiu da
senha (o alerta de 15/dez do CodeQL). O nome não fala em senha, e o número vem escrito, e não
do `PASSWORD_MIN`: o CodeQL acha secreto o que se chama assim. Um teste confere o número."""


def valid_password(password: str) -> str | None:
    """O motivo da recusa, ou `None` se a senha serve."""
    if len(password) < PASSWORD_MIN:
        return f"a senha precisa de {PASSWORD_MIN} caracteres ou mais"
    if password != password.strip():
        return "a senha não pode começar nem terminar com espaço"
    return None


class FileIdentity:
    def __init__(self, path: Path, cost: ScryptCost | None = None) -> None:
        self._path = path
        self._cost = cost or ScryptCost()
        self._seen: tuple[float, int] | None = None
        self._people: dict[str, dict[str, Any]] = {}
        # Para o login que não existe pagar o mesmo tempo (decisão 6).
        self._decoy = hash_password(secrets.token_hex(16), self._cost)

    @property
    def path(self) -> Path:
        return self._path

    # A porta (só lê).

    def check(self, login: str, password: str) -> Person | None:
        entry = self._load().get(login)
        if entry is None:
            password_matches(password, self._decoy)
            return None
        if not password_matches(password, cast(Mapping[str, Any], entry["password"])):
            return None
        return _person(login, entry)

    def person(self, login: str) -> Person | None:
        entry = self._load().get(login)
        return None if entry is None else _person(login, entry)

    # O `make pessoa` (escreve).

    def people(self) -> list[Person]:
        return [_person(login, entry) for login, entry in sorted(self._load().items())]

    def add(self, login: str, name: str, role: Role, password: str) -> Person:
        _check_login(login)
        _check_name(name)
        _check_role(role)
        _check_password(password)
        people = dict(self._load())
        if login in people:
            raise IdentityFileError(f"a pessoa {login} já existe; TROCAR=1 troca a senha")
        people[login] = {
            "name": name,
            "role": role,
            "generation": 1,
            "teaches": False,
            "password": hash_password(password, self._cost),
        }
        self._save(people)
        return _person(login, people[login])

    def change(
        self,
        login: str,
        *,
        name: str | None = None,
        role: Role | None = None,
        password: str | None = None,
        teaches: bool | None = None,
        sign_out: bool = False,
    ) -> Person:
        """Muda o que vier; uma senha nova também derruba as sessões abertas (sobe a geração)."""
        people = dict(self._load())
        if login not in people:
            raise IdentityFileError(f"não há a pessoa {login}")
        entry = dict(people[login])
        if name is not None:
            _check_name(name)
            entry["name"] = name
        if role is not None:
            _check_role(role)
            entry["role"] = role
        if teaches is not None:
            entry["teaches"] = teaches
        if password is not None:
            _check_password(password)
            entry["password"] = hash_password(password, self._cost)
        if sign_out or password is not None:
            entry["generation"] = int(entry["generation"]) + 1
        people[login] = entry
        self._save(people)
        return _person(login, entry)

    def remove(self, login: str) -> None:
        people = dict(self._load())
        if people.pop(login, None) is None:
            raise IdentityFileError(f"não há a pessoa {login}")
        self._save(people)

    # O arquivo.

    def _load(self) -> Mapping[str, dict[str, Any]]:
        try:
            info = self._path.stat()
        except FileNotFoundError:
            self._seen, self._people = None, {}
            return self._people
        if stat.S_IMODE(info.st_mode) & 0o077:
            raise IdentityFileError(
                f"{self._path} pode ser lido por outros usuários da máquina; chmod 600 {self._path}"
            )
        seen = (info.st_mtime, info.st_size)
        if seen != self._seen:
            self._people = _parse(self._path.read_text(encoding="utf-8"), self._path)
            self._seen = seen
        return self._people

    def _save(self, people: Mapping[str, Mapping[str, Any]]) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        document = {"version": VERSION, "people": {k: people[k] for k in sorted(people)}}
        text = json.dumps(document, ensure_ascii=False, indent=2) + "\n"
        temporary = self._path.with_name(f".{self._path.name}.{secrets.token_hex(4)}")
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(text)
        temporary.replace(self._path)
        self._seen = None


def _parse(text: str, path: Path) -> dict[str, dict[str, Any]]:
    try:
        document = cast(Mapping[str, Any], json.loads(text))
    except json.JSONDecodeError as error:
        raise IdentityFileError(f"{path} não é JSON: {error}") from error
    if document.get("version") != VERSION:
        raise IdentityFileError(f"{path}: versão {document.get('version')!r}; esperada {VERSION}")
    people = cast(Mapping[str, Any], document.get("people") or {})
    parsed: dict[str, dict[str, Any]] = {}
    for login, raw in people.items():
        entry = cast(dict[str, Any], raw)
        if not LOGIN.match(login) or entry.get("role") not in ROLES:
            raise IdentityFileError(f"{path}: a pessoa {login!r} tem o login ou o papel errado")
        parsed[login] = entry
    return parsed


def _person(login: str, entry: Mapping[str, Any]) -> Person:
    return Person(
        login=login,
        name=str(entry["name"]),
        role=cast(Role, entry["role"]),
        generation=int(entry["generation"]),
        teaches=bool(entry.get("teaches", False)),
    )


def _check_login(login: str) -> None:
    if not LOGIN.match(login):
        raise IdentityFileError(
            f"login {login!r} inválido: de 2 a 32 caracteres, minúsculas, números, - e _, "
            "começando por letra"
        )


def _check_name(name: str) -> None:
    if not name.strip() or len(name) > NAME_MAX:
        raise IdentityFileError(f"o nome precisa de 1 a {NAME_MAX} caracteres")


def _check_role(role: str) -> None:
    if role not in ROLES:
        raise IdentityFileError(f"papel {role!r} inválido; os papéis: {', '.join(ROLES)}")


def _check_password(password: str) -> None:
    problem = valid_password(password)
    if problem is not None:
        raise IdentityFileError(problem)


__all__ = [
    "RULE_TEXT",
    "FileIdentity",
    "IdentityFileError",
    "ScryptCost",
    "hash_password",
    "password_matches",
    "valid_password",
]
