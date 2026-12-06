"""As mentes dos devs do escritório (ADR-0080, ADR-0092, ADR-0093, ADR-0096): o cartão de identidade
de cada um, do cenário, por cima da mente do gênero office (ADR-0031). Entry points
`campsverso.minds`: `tiago_escritorio`, `kenji_escritorio` e `livia_escritorio`. O cartão diz quem
o dev é, nunca com que sistema ele programa: o dev e o sistema são independentes (ADR-0093, decisão
18). E a mente do gerente (o M29, o passo 8), `gerente_escritorio`: o Camps à mesa de reunião, que
responde o que o quadro diz e liga para o resto."""

from pathlib import Path

import campsverso_office_mind
from campsverso_mind import Mind

DATA = Path(__file__).parent / "data"
CARD = DATA / "tiago.md"
KENJI_CARD = DATA / "kenji.md"
LIVIA_CARD = DATA / "livia.md"
MANAGER_CARD = DATA / "gerente.md"


def load(card: Path = CARD) -> Mind:
    return campsverso_office_mind.mind().extend(card=card.read_text(encoding="utf-8"))


mind = load()  # entry point campsverso.minds: tiago_escritorio
kenji = load(KENJI_CARD)  # entry point campsverso.minds: kenji_escritorio
livia = load(LIVIA_CARD)  # entry point campsverso.minds: livia_escritorio
# entry point campsverso.minds: gerente_escritorio
gerente = campsverso_office_mind.manager().extend(card=MANAGER_CARD.read_text(encoding="utf-8"))

__all__ = [
    "CARD",
    "KENJI_CARD",
    "LIVIA_CARD",
    "MANAGER_CARD",
    "gerente",
    "kenji",
    "livia",
    "load",
    "mind",
]
