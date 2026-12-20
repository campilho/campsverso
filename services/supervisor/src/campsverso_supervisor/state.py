"""O que o supervisor lembra entre uma volta e outra, e o diário da troca (ADR-0083).

**O estado** (`estado.json`): qual das duas worktrees está viva, o commit que ela roda, os commits
recusados e a troca em andamento. Ele vai para o disco antes de cada passo que mexe em algo: se o
supervisor cai no meio de uma troca, ao subir de novo ele acha a troca anotada e volta.

**O mundo e as mentes** também ficam no estado: uma subida sem eles repete os da última. Um mundo
diferente do anotado só sobe com a troca pedida, que zera as recusas, porque elas eram do outro
mundo. Em 5/dez, depois de um reinício do Mac, o `make escritorio` sem o mundo subiu o 03, parado
desde 2/dez, no lugar do 04: o kernel não abriu o 03, e a versão nova foi recusada por isso.

**O diário** (`versoes/supervisor.jsonl`): cada passo numa linha, com a hora, o commit, o
resultado e o tempo. É dele que saem os números do auto-update: quanto tempo o escritório ficou
fora do ar em cada troca, quantas deram certo e quantas voltaram.
"""

import json
import os
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast

SLOTS = ("a", "b")
DEFAULT_WORLD = "config/worlds/office-campsverso-05.yaml"  # o mundo do escritório vivo desde 20/dez


@dataclass
class Swap:
    """Uma troca em andamento: de onde, para onde e a cópia dos dados para a volta."""

    from_slot: str
    from_commit: str
    to_slot: str
    to_commit: str
    backup: str


@dataclass
class State:
    live: str = "a"
    commit: str | None = None
    rejected: list[str] = field(default_factory=list[str])
    swap: Swap | None = None
    world: str | None = None
    mind: str | None = None
    # A entrada com a senha e a rede de casa (o M33, ADR-0104): desligadas até a pessoa ligar.
    login: bool = False
    lan: bool = False

    @property
    def other(self) -> str:
        return SLOTS[1 - SLOTS.index(self.live)]

    @classmethod
    def load(cls, path: Path) -> State:
        if not path.is_file():
            return cls()
        raw = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
        swap = raw.get("swap")
        return cls(
            live=str(raw["live"]),
            commit=None if raw.get("commit") is None else str(raw["commit"]),
            rejected=[str(c) for c in cast(list[Any], raw.get("rejected") or [])],
            swap=None if swap is None else Swap(**cast(dict[str, str], swap)),
            world=None if raw.get("world") is None else str(raw["world"]),
            mind=None if raw.get("mind") is None else str(raw["mind"]),
            login=raw.get("login") is True,
            lan=raw.get("lan") is True,
        )

    def save(self, path: Path) -> None:
        """Grava inteiro ou não grava: um arquivo novo, trocado de nome por cima do antigo."""
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(asdict(self), indent=2) + "\n", encoding="utf-8")
        with temp.open("rb") as handle:
            os.fsync(handle.fileno())
        temp.replace(path)


class OtherWorldError(Exception):
    """A subida pediu um mundo diferente do que o escritório vivo roda, sem pedir a troca."""


class LanWithoutLoginError(OtherWorldError):
    """A subida pediu a rede de casa sem o login (o M33): uma configuração errada, como o mundo."""


def remember(
    state: State,
    world: str | None,
    mind: str | None,
    *,
    switch: bool = False,
    no_mind: bool = False,
    login: bool | None = None,
    lan: bool | None = None,
) -> None:
    """O mundo e as mentes desta subida, anotados no estado: os da linha de comando, ou os da
    última subida. Um mundo novo só com `switch`, e as recusas do outro mundo saem. O login e a
    rede de casa (o M33) ficam como estavam, a não ser que a subida diga outra coisa; a rede de
    casa sem o login não existe (o gateway recusaria subir)."""
    chosen = world or state.world or DEFAULT_WORLD
    if state.world is not None and chosen != state.world:
        if not switch:
            raise OtherWorldError(
                f"o escritório vivo roda o {state.world}, e esta subida pediu o {chosen}; "
                "para trocar de mundo, peça a troca (make escritorio MUNDO_VIVO=... TROCAR_MUNDO=1)"
            )
        state.rejected = []
    state.world = chosen
    state.mind = None if no_mind else (mind or state.mind)
    if login is not None:
        state.login = login
    if lan is not None:
        state.lan = lan
    if state.lan and not state.login:
        raise LanWithoutLoginError("a rede de casa só com o login: LOGIN=sim REDE=sim")


class Journal:
    def __init__(self, path: Path, now: Callable[[], datetime]) -> None:
        self._path = path
        self._now = now

    def write(self, step: str, **fields: Any) -> dict[str, Any]:
        entry = {"at": self._now().isoformat(timespec="seconds"), "step": step, **fields}
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with self._path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def entries(self) -> list[dict[str, Any]]:
        if not self._path.is_file():
            return []
        lines = self._path.read_text(encoding="utf-8").splitlines()
        return [cast(dict[str, Any], json.loads(line)) for line in lines if line.strip()]
