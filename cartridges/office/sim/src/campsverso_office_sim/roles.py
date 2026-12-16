"""Os papéis do escritório como dado (o M34, ADR-0105, decisão 4): a tabela `roles` do
`office.yaml` diz as ações de cada papel, e a ficha de cada pessoa diz, por tipo de controlador, o
que ela pode. O cenário monta as permissões do avatar daqui; o kernel as confere (`not_permitted`).

Nas permissões de uma ficha, `papel` são as ações do papel dela e as de `todos`; `todos`, só as de
qualquer papel; um nome de ação soma aquela ação. Sem as permissões na ficha, os três tipos
(`human`, `llm` e `script`) têm as do papel, como antes do M34. Com elas, o tipo que a ficha não
diz não propõe nenhuma ação.
"""

from collections.abc import Mapping, Sequence
from functools import cache
from typing import Any, cast

import yaml

from campsverso_office_sim.config import DATA_FILE

ALL = "todos"  # as ações de qualquer papel
OWN = "papel"  # nas permissões da ficha: as ações do papel dela
KINDS = ("human", "llm", "script")  # o replay pode a união (ADR-0105, decisão 3)


@cache
def table() -> dict[str, frozenset[str]]:
    """A tabela dos papéis do `office.yaml`."""
    raw = cast(Mapping[str, Any], yaml.safe_load(DATA_FILE.read_text(encoding="utf-8")))["roles"]
    return {
        str(role): frozenset(str(a) for a in cast(list[Any], actions or []))
        for role, actions in cast(Mapping[str, Any], raw).items()
    }


def actions_of(role: str) -> frozenset[str]:
    """As ações de um papel, com as de qualquer um."""
    roles = table()
    if role not in roles:
        raise ValueError(f"o papel {role!r} não está na tabela dos papéis ({sorted(roles)})")
    return roles[role] | roles.get(ALL, frozenset())


def _expand(role: str, token: str) -> frozenset[str]:
    if token == OWN:
        return actions_of(role)
    if token == ALL:
        return table().get(ALL, frozenset())
    return frozenset({token})


def permissions(
    role: str, given: Mapping[str, Sequence[str]] | None = None
) -> dict[str, frozenset[str]]:
    """As permissões de um avatar: do tipo de controlador para as ações que ele pode propor."""
    wanted: Mapping[str, Sequence[str]] = (
        given if given is not None else {kind: [OWN] for kind in KINDS}
    )
    found: dict[str, frozenset[str]] = {}
    for kind in KINDS:
        tokens = wanted.get(kind) or ()
        found[kind] = frozenset(action for token in tokens for action in _expand(role, token))
    return found
