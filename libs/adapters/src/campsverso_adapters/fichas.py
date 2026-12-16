"""As fichas das pessoas do mundo (o M34, ADR-0105): um arquivo YAML por pessoa, no cenário
(`cartridges/<cenário>/fichas/<id>.yaml`).

O leitor é o modelo gerado do contrato (`DataFichaV1`), que o cartucho e as mentes também usam.
Aqui, ao ler o mundo, a ficha passa antes pelo schema, de forma estrita: um campo com erro de
digitação faz o processo não subir, em vez de ser ignorado.
"""

from collections.abc import Callable, Mapping
from functools import cache
from pathlib import Path
from typing import Any

import yaml

from campsverso_adapters.contract_validation import Problem, message_validator
from campsverso_contracts.models import DataFichaV1

SCHEMA = "contracts://data/ficha.v1"
FOLDER = "fichas"


@cache
def _strict() -> Callable[[Any], list[Problem]]:
    return message_validator(SCHEMA)


def fichas_dir(root: Path, cartridge: str) -> Path:
    """A pasta das fichas de um cartucho, a partir da raiz do repositório."""
    return root / "cartridges" / cartridge / FOLDER


def read_ficha(path: Path) -> DataFichaV1:
    """Uma ficha, conferida pelo schema; o id é o nome do arquivo."""
    document: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    problems = _strict()(document)
    if problems:
        raise ValueError(f"ficha {path.name}: " + "; ".join(str(p) for p in problems))
    ficha = DataFichaV1.model_validate(document)
    if ficha.id != path.stem:
        raise ValueError(f"ficha {path.name}: o id {ficha.id!r} não é o nome do arquivo")
    return ficha


def read_fichas(folder: Path) -> dict[str, DataFichaV1]:
    """As fichas de uma pasta, pelo id; sem a pasta, nenhuma."""
    if not folder.is_dir():
        return {}
    return {path.stem: read_ficha(path) for path in sorted(folder.glob("*.yaml"))}


def dev_names(fichas: Mapping[str, DataFichaV1], role: str = "dev") -> dict[str, str]:
    """O nome de cada pessoa de um papel, pelo id (o `codehost.names` de antes do M34)."""
    return {key: f.name for key, f in sorted(fichas.items()) if f.role == role}
