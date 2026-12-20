"""As pessoas de um mundo novo nas permissões do NATS (o ensaio do encaixe do M38, ADR-0109).

No `config/nats/nats.conf`, cada processo que controla avatares só lê o que é dos avatares dele,
pelo nome: o `controller`, os devs; os `helpers`, o vigia; a `mind`, quem tem uma mente. Um cartucho
novo traz pessoas novas, e o `config/` é da constituição: sem isto, o controlador delas caía ao
subir.

Os arquivos dos mundos já dizem quem é de quem (`avatar` e `devs`, `helpers` e `minds`). Aqui, cada
pessoa que eles têm e o `nats.conf` não tem ganha as mesmas linhas de um vizinho dela no papel, e
nada além do `agent` dela. Sem pessoa nova, o texto sai igual.

    python -m campsverso_adapters.nats_cast config/nats/nats.conf config/worlds > nats.conf
"""

import re
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import yaml

# O vizinho de cada papel: quem já está no nats.conf com as linhas que a pessoa nova copia.
NEIGHBOURS = {"controller": "tiago", "helpers": "vigia", "mind": "tiago"}
AVATAR = re.compile(r"[a-z][a-z0-9-]{0,62}")
_USER = re.compile(r"^\s*user: (\w+)$", re.MULTILINE)


def cast_of(worlds: Path) -> dict[str, set[str]]:
    """Os avatares de cada papel, de todos os arquivos de mundo da pasta."""
    found: dict[str, set[str]] = {role: set() for role in NEIGHBOURS}
    for path in sorted(worlds.glob("*.yaml")):
        world = cast(dict[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))
        names = {
            "controller": [
                *([world["avatar"]] if world.get("avatar") else []),
                *_list(world, "devs"),
            ],
            "helpers": _list(cast(dict[str, Any], world.get("helpers") or {}), "avatars"),
            "mind": list(cast(dict[str, Any], world.get("minds") or {})),
        }
        for role, avatars in names.items():
            for avatar in map(str, avatars):
                # Um curinga do NATS (`*`, `>`) daria ao processo o que é dos outros.
                if not AVATAR.fullmatch(avatar):
                    raise ValueError(f"{path.name}: {avatar!r} não é o id de um avatar")
                found[role].add(avatar)
    return found


def _list(world: Mapping[str, Any], key: str) -> list[Any]:
    return list(cast(list[Any], world.get(key) or []))


def _beside(block: str, neighbour: str, missing: Sequence[str]) -> str:
    """Ao lado de cada linha do vizinho, a mesma linha para cada pessoa que falta."""

    def lines(found: re.Match[str]) -> str:
        return ", ".join([found.group(0), *(f'"{found.group(1)}{a}.>"' for a in missing)])

    return re.sub(rf'"([^"\n]*\.agent\.){neighbour}\.>"', lines, block)


def with_cast(conf: str, found: Mapping[str, set[str]]) -> str:
    """O `nats.conf` com as linhas das pessoas que faltam, em cada papel."""
    starts = [(m.group(1), m.start()) for m in _USER.finditer(conf)]
    pieces = [conf[: starts[0][1]]] if starts else [conf]
    for k, (user, start) in enumerate(starts):
        block = conf[start : starts[k + 1][1] if k + 1 < len(starts) else len(conf)]
        missing = [a for a in sorted(found.get(user, ())) if f".agent.{a}.>" not in block]
        if missing:
            block = _beside(block, NEIGHBOURS[user], missing)
        pieces.append(block)
    return "".join(pieces)


def render(conf: Path, worlds: Path) -> str:
    return with_cast(conf.read_text(encoding="utf-8"), cast_of(worlds))


if __name__ == "__main__":
    sys.stdout.write(render(Path(sys.argv[1]), Path(sys.argv[2])))
