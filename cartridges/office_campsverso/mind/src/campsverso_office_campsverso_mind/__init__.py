"""As mentes dos devs do escritório (ADR-0080, ADR-0092, ADR-0093, ADR-0096): o cartão de identidade
de cada um, do cenário, por cima da mente do gênero office (ADR-0031). Entry points
`campsverso.minds`: `tiago_escritorio`, `kenji_escritorio`, `livia_escritorio` e, desde o M38
(ADR-0110), `rafael_escritorio` e `mei_escritorio`. O cartão diz quem
o dev é, nunca com que sistema ele programa: o dev e o sistema são independentes (ADR-0093, decisão
18). E a mente do gerente (o M29, o passo 8), `gerente_escritorio`: o Camps à mesa de reunião, que
responde o que o quadro diz e liga para o resto.

O cartão e os papéis na equipe vêm da ficha da pessoa (o M34, ADR-0105), em
`cartridges/office_campsverso/fichas/`. Os adaptadores conferem a ficha pelo schema ao ler o mundo;
aqui, só se leem o cartão e as funções."""

from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import yaml

import campsverso_office_mind
from campsverso_mind import Mind

FICHAS = Path(__file__).resolve().parents[3] / "fichas"


def _ficha(avatar_id: str) -> dict[str, Any]:
    return cast(dict[str, Any], yaml.safe_load((FICHAS / f"{avatar_id}.yaml").read_text("utf-8")))


def functions_of(avatar_id: str) -> tuple[str, ...]:
    """Os papéis na equipe da ficha de uma pessoa (o M34, ADR-0105, decisão 6)."""
    return tuple(str(f) for f in cast(list[Any], _ficha(avatar_id).get("functions") or ()))


def card_of(avatar_id: str) -> str:
    """O cartão de identidade da ficha de uma pessoa."""
    card = _ficha(avatar_id).get("card")
    if not isinstance(card, str) or not card.strip():
        raise ValueError(f"a ficha {avatar_id} não tem cartão: ninguém com modelo a assume")
    return card


def authority_of(avatar_id: str) -> dict[str, Any]:
    """A alçada da ficha: o que a pessoa decide sozinha, o que liga e o que nunca faz."""
    return cast(dict[str, Any], _ficha(avatar_id).get("authority") or {})


def load(avatar_id: str = "tiago", functions: Sequence[str] | None = None) -> Mind:
    """A mente de um dev, com as funções da ficha ou as que o mundo dá (o M38, ADR-0110)."""
    chosen = functions_of(avatar_id) if functions is None else tuple(functions)
    built = campsverso_office_mind.mind(chosen).extend(card=card_of(avatar_id))

    def again(given: Sequence[str]) -> Mind:
        return load(avatar_id, given)

    return replace(built, with_functions=again)


mind = load()  # entry point campsverso.minds: tiago_escritorio
kenji = load("kenji")  # entry point campsverso.minds: kenji_escritorio
livia = load("livia")  # entry point campsverso.minds: livia_escritorio
rafael = load("rafael")  # entry point campsverso.minds: rafael_escritorio (o M38, ADR-0110)
mei = load("mei")  # entry point campsverso.minds: mei_escritorio (o M38, ADR-0110)
# entry point campsverso.minds: gerente_escritorio
gerente = campsverso_office_mind.manager(authority_of("gerente")).extend(card=card_of("gerente"))

__all__ = [
    "FICHAS",
    "authority_of",
    "card_of",
    "functions_of",
    "gerente",
    "kenji",
    "livia",
    "load",
    "mei",
    "mind",
    "rafael",
]
