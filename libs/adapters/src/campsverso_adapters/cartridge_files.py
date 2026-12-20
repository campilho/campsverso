"""O que cada cartucho entrega à tela: o mapa lógico, as camadas de arte e a tela que ele pede
(ADR-0053, ADR-0109).

Nada disso é listado na configuração: sai da pasta do cartucho. O mapa é o
`sim/src/campsverso_<cartucho>_sim/data/map.tmj`, com as variantes em `data/maps/`; a arte é a pasta
`art/`; e o `cartucho.yaml` diz quem ele estende e a tela. O gateway não importa o código de um
cartucho, e por isso o `extends` se repete ali; um teste confere que é o do manifesto.

Um atalho (link simbólico) que sai da pasta do cartucho não é servido: o ramo de um projeto, que
nenhum humano leu, diz o que está aqui.
"""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import yaml

MANIFEST = "cartucho.yaml"
_NAME = re.compile(r"[a-z][a-z0-9_]*")


@dataclass(frozen=True, slots=True)
class Screen:
    """A tela que um cartucho pede: a moldura e o painel ao lado do mapa."""

    frame: str
    panel: str

    def message(self) -> dict[str, str]:
        return {"frame": self.frame, "panel": self.panel}


@dataclass(frozen=True, slots=True)
class _Manifest:
    extends: tuple[str, ...] = ()
    screen: Screen | None = None


def _names(raw: object, where: str) -> tuple[str, ...]:
    if not isinstance(raw, list):
        raise ValueError(f"{where}: pede uma lista de cartuchos")
    names = tuple(str(n) for n in cast(list[Any], raw))
    for name in names:
        if not _NAME.fullmatch(name):
            raise ValueError(f"{where}: {name!r} não é o nome de um cartucho")
    return names


def _read(path: Path) -> _Manifest:
    """O `cartucho.yaml`, de forma estrita: um campo errado não deixa o gateway subir."""
    document: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    where = f"{path.parent.name}/{path.name}"
    if not isinstance(document, dict):
        raise ValueError(f"{where}: pede os campos extends e screen")
    raw = cast(dict[str, Any], document)
    if unknown := sorted(set(raw) - {"extends", "screen"}):
        raise ValueError(f"{where}: campo desconhecido: {', '.join(unknown)}")
    screen: Screen | None = None
    if (given := raw.get("screen")) is not None:
        fields = cast(dict[str, Any], given) if isinstance(given, dict) else {}
        if set(fields) != {"frame", "panel"} or not all(
            isinstance(v, str) and _NAME.fullmatch(v) for v in fields.values()
        ):
            raise ValueError(f"{where}: screen pede frame e panel, cada um com um nome")
        screen = Screen(fields["frame"], fields["panel"])
    return _Manifest(_names(raw.get("extends", []), f"{where}: extends"), screen)


@dataclass(frozen=True, slots=True)
class CartridgeFiles:
    """Os cartuchos de uma pasta, normalmente `cartridges/`."""

    folder: Path

    def _inside(self, path: Path, cartridge: str) -> bool:
        return path.resolve().is_relative_to(self.folder.resolve() / cartridge)

    def maps(self) -> dict[str, Path]:
        """Cada mapa lógico pelo id que o kernel publica: `<cartucho>` e `<cartucho>-<variante>`."""
        found: dict[str, Path] = {}
        if not self.folder.is_dir():
            return found
        for base in sorted(p for p in self.folder.iterdir() if _NAME.fullmatch(p.name)):
            name = base.name
            data = base / "sim" / "src" / f"campsverso_{name}_sim" / "data"
            paths = {name: data / "map.tmj"}
            paths |= {f"{name}-{v.stem}": v for v in sorted((data / "maps").glob("*.tmj"))}
            found |= {k: p for k, p in paths.items() if p.is_file() and self._inside(p, name)}
        return found

    def _manifest(self, cartridge: str) -> _Manifest:
        path = self.folder / cartridge / MANIFEST
        return _read(path) if path.is_file() else _Manifest()

    def chain(self, cartridge: str) -> tuple[str, ...]:
        """O cartucho e quem ele estende, do gênero ao cenário: a ordem em que o kernel carrega."""
        ordered: list[str] = []

        def visit(name: str, path: tuple[str, ...]) -> None:
            if name in path:
                raise ValueError(f"ciclo na cadeia de cartuchos: {' -> '.join((*path, name))}")
            if name in ordered:
                return
            for base in self._manifest(name).extends:
                visit(base, (*path, name))
            ordered.append(name)

        visit(cartridge, ())
        return tuple(ordered)

    def art(self, cartridge: str) -> tuple[tuple[str, Path], ...]:
        """As camadas de arte do cartucho do mundo, na ordem em que a tela as junta."""
        layers = ((name, self.folder / name / "art") for name in self.chain(cartridge))
        return tuple((n, path) for n, path in layers if path.is_dir() and self._inside(path, n))

    def screen(self, cartridge: str) -> Mapping[str, str] | None:
        """A tela do cartucho ou, sem uma dele, a do mais próximo que ele estende."""
        for name in reversed(self.chain(cartridge)):
            if (screen := self._manifest(name).screen) is not None:
                return screen.message()
        return None
