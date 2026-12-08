"""O registro do que vem de fora (ADR-0094, decisões 15 e 16; ADR-0102, decisão 2).

O arquivo `registro.yaml`, ao lado, diz a classe de cada componente, onde ele está fixado e de
onde a consulta lê o publicado. Este módulo só o lê e o confere: sem rede e sem relógio.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

REGISTRY = Path(__file__).with_name("registro.yaml")

Ecosystem = Literal[
    "pypi", "npm", "binario", "action", "runtime", "imagem", "sistema", "modelo", "servico"
]
Klass = Literal["A", "B", "C", "D"]


class Source(BaseModel):
    """De onde a consulta lê o publicado: um registro de pacotes, as releases ou o endoflife."""

    model_config = ConfigDict(extra="forbid", strict=True)

    pypi: str | None = None
    npm: str | None = None
    canal: str | None = None  # um dist-tag do npm, como o `stable` do Claude Code
    github: str | None = None  # dono/repositório das releases
    etiqueta: str | None = None  # o nome da etiqueta, com {versao}
    endoflife: str | None = None  # o produto no endoflife.date
    ciclo: str | None = None  # o ciclo que seguimos, como "24" ou "3.14"


class Component(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    name: str = Field(alias="nome")
    ecosystem: Ecosystem = Field(alias="ecossistema")
    klass: Klass = Field(alias="classe")
    role: str = Field(alias="papel")
    pinned_in: list[str] = Field(alias="fixado_em")
    source: Source | None = Field(default=None, alias="consulta")
    waits: str | None = Field(default=None, alias="espera")
    retires: str | None = Field(default=None, alias="aposenta")


class Triage(BaseModel):
    """Um aviso aceito, com o motivo e a data de rever (o texto fica em docs/arquitetura)."""

    model_config = ConfigDict(extra="forbid", strict=True)

    id: str
    component: str = Field(alias="componente")
    decision: str = Field(alias="decisao")
    review_on: str = Field(alias="rever_em")


class Registry(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    components: list[Component] = Field(alias="componentes")
    triage: list[Triage] = Field(default_factory=list[Triage], alias="triagem")

    def by_key(self) -> dict[tuple[str, str], Component]:
        """O componente por (ecossistema, nome)."""
        return {(c.ecosystem, c.name): c for c in self.components}


def load(path: Path = REGISTRY) -> Registry:
    return Registry.model_validate(yaml.safe_load(path.read_text()))
