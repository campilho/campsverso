"""A porta da identidade (o M33, ADR-0104): quem é a pessoa na tela, e com que papel.

A porta só lê. Criar uma pessoa, trocar a senha ou subir a geração é trabalho do adaptador, pelo
`make pessoa`, no terminal da máquina. Um provedor de identidade padrão (OIDC) entra um dia no lugar
do adaptador do arquivo, quando houver contas e convites.
"""

import re
from dataclasses import dataclass
from typing import Literal, Protocol

type Role = Literal["owner", "operator", "player", "guest"]

# Do papel que pode mais ao que pode menos (o plano do M33, §2).
ROLES: tuple[Role, ...] = ("owner", "operator", "player", "guest")

# O login vira o id do controlador (`human/<login>`), que cabe em 128 caracteres.
LOGIN = re.compile(r"^[a-z][a-z0-9_-]{1,31}$")
PASSWORD_MIN = 12
NAME_MAX = 40


@dataclass(frozen=True, slots=True)
class Person:
    login: str  # legível e estável: `camps`
    name: str  # o nome que a tela mostra: "Camps"
    role: Role
    generation: int  # sobe para derrubar todas as sessões da pessoa
    teaches: bool = False  # pode ensinar o FOS (o M36)

    @property
    def controller(self) -> str:
        """O id do controlador quando a pessoa assume um avatar."""
        return f"human/{self.login}"


@dataclass(frozen=True, slots=True)
class Permissions:
    """O que um papel vê e manda (`config/papeis.yaml`; o plano do M33, §2)."""

    views: tuple[str, ...]  # as visões que o papel pode ter; a primeira é a de quem pede outra
    commands: frozenset[str]  # os tipos de comando que o papel manda
    take: bool = False  # toma um assento ocupado por outra pessoa
    guest: bool = False  # só assiste: sem as memórias, as decisões e o custo
    # As partes da ficha de cada pessoa que o papel vê (o M34, ADR-0105, decisão 8): `ficha`,
    # `instrucoes` e `memorias`.
    fichas: frozenset[str] = frozenset({"ficha"})
    # As ações que o papel não propõe, mesmo com o avatar na mão (o M35, ADR-0106): abrir, aprovar
    # e arquivar um projeto são do proprietário e do operador, ainda que o jogador esteja com o
    # gerente.
    denied_actions: frozenset[str] = frozenset()
    # O que o papel pode no acervo (o M36, ADR-0107): `ask`, `read`, `read_reserved`, `pending`,
    # `propose`, `approve`, `approve_rule`, `memories`, `reserve`, `discard` e `log`.
    fos: frozenset[str] = frozenset()


class IdentityPort(Protocol):
    def check(self, login: str, password: str) -> Person | None:
        """A pessoa, se o login existe e a senha confere; senão `None`, sem dizer qual dos dois."""
        ...

    def person(self, login: str) -> Person | None:
        """A pessoa como está agora (o papel e a geração podem ter mudado depois da entrada)."""
        ...
