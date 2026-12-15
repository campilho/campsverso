"""As pessoas de teste do sandbox (o M33, ADR-0104): o `make ui-e2e` entra com elas.

Três pessoas, uma por papel que a tela mostra diferente: o proprietário, que toma o assento; a
jogadora, que assume; e a convidada, que só assiste. As senhas são de teste, valem só no sandbox
descartável (o arquivo fica na pasta dele) e o hash usa um custo baixo, para a subida ser rápida.
"""

import os
import secrets
from collections.abc import MutableMapping
from pathlib import Path
from typing import Final

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_ports import Role

# login, nome, papel e a senha de teste; o e2e (apps/ui/e2e/pessoas.spec.ts) usa as mesmas.
TEST_PEOPLE: Final[tuple[tuple[str, str, Role, str], ...]] = (
    ("camps", "Camps", "owner", "senha-de-teste-camps"),
    ("ana", "Ana", "player", "senha-de-teste-ana"),
    ("bia", "Bia", "guest", "senha-de-teste-bia"),
)
CHEAP: Final = ScryptCost(n=2**10, r=8, p=1)
KEY: Final = "GATEWAY_SESSION_KEY"


def write_test_people(out: Path, environ: MutableMapping[str, str] = os.environ) -> Path:
    """O arquivo das pessoas de teste em `out`, e uma chave de sessão descartável, se faltar."""
    path = out / "pessoas.json"
    if not path.exists():
        identity = FileIdentity(path, CHEAP)
        for login, name, role, password in TEST_PEOPLE:
            identity.add(login, name, role, password)
    environ.setdefault(KEY, secrets.token_hex(32))
    return path
