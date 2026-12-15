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


class IdentityPort(Protocol):
    def check(self, login: str, password: str) -> Person | None:
        """A pessoa, se o login existe e a senha confere; senão `None`, sem dizer qual dos dois."""
        ...

    def person(self, login: str) -> Person | None:
        """A pessoa como está agora (o papel e a geração podem ter mudado depois da entrada)."""
        ...
