"""O CI vermelho de uma entrega de projeto (ADR-0112): o que roda de novo e o que volta ao dev.

No ensaio do M39, o CI do PR #20 parou no lint, e a entrega ficou no quadro sem ninguém agir: o
gerente só decide com o CI verde, e o publicador só mescla com ele. Agora a falha volta sozinha a
quem fez, com o fim do erro, na mesma conta das outras voltas.

O pytest e a tela às vezes caem sem defeito (uma máquina lenta), e uma execução cancelada ou que
passou do tempo não diz nada do código: esses rodam de novo, uma vez por commit. O lint, os tipos,
os contratos e a constituição dão sempre o mesmo resultado, e voltam na hora.

Tudo aqui é puro: as verificações entram, a decisão e o texto saem.
"""

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from campsverso_ports import FailedCheck

WHY = "ci"  # por onde a entrega voltou
# Os jobs do `.github/workflows/check.yml` que vale rodar de novo, pelo começo do nome.
FLAKY = ("make check: o pytest", "make ui-e2e: ")
# Os que só juntam as partes: falham com elas, e não dizem nada a mais.
GATHER = frozenset({"make check", "make ui-e2e"})
NOT_THE_CODE = frozenset({"cancelled", "timed_out", "startup_failure"})
# As voltas do vigia à espera de a execução nova aparecer no GitHub, antes de desistir dela.
RERUN_ROUNDS = 5

_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
# O que o make e o pnpm escrevem depois do erro, igual em todos.
_NOISE = re.compile(r"^\s*(make(\[\d+\])?: \*\*\*|\[?ELIFECYCLE|ELIFECYCLE|exit status \d+)")


@dataclass
class Rerun:
    """A segunda tentativa de um commit: as verificações que tinham falhado antes dela."""

    head: str
    failed: list[int] = field(default_factory=list[int])
    rounds: int = 0

    def waiting(self, failures: Sequence[FailedCheck]) -> bool:
        """O GitHub ainda mostra só as falhas de antes: a execução nova não apareceu."""
        return self.rounds < RERUN_ROUNDS and {f.id for f in failures} <= set(self.failed)


def parts(failures: Sequence[FailedCheck]) -> list[FailedCheck]:
    """As partes que falharam, sem os jobs que só as juntam (a não ser que falhem sozinhos)."""
    found = [f for f in failures if f.name not in GATHER]
    return found or list(failures)


def worth_rerun(failures: Sequence[FailedCheck]) -> bool:
    """Todas as partes que falharam podem ter caído sem defeito."""
    found = parts(failures)
    return bool(found) and all(
        f.conclusion in NOT_THE_CODE or f.name.startswith(FLAKY) for f in found
    )


def tail(text: str, size: int) -> str:
    """O fim do erro, em linhas inteiras, sem as cores e sem o que o make diz depois dele."""
    lines = [line.rstrip() for line in _ANSI.sub("", text).splitlines()]
    lines = [line for line in lines if line and not _NOISE.match(line)]
    kept: list[str] = []
    used = 0
    for line in reversed(lines):
        line = line if len(line) <= 300 else line[:299] + "…"
        if used + len(line) + 1 > size:
            break
        kept.append(line)
        used += len(line) + 1
    return "\n".join(reversed(kept))


def comment(failures: Sequence[FailedCheck], size: int, *, again: bool) -> str:
    """O comentário da devolução: o que falhou e o fim do erro de cada parte."""
    found = parts(failures)
    names = "; ".join(f"“{f.name}”" for f in found[:4])
    if len(found) > 4:
        names += f" e mais {len(found) - 4}"
    head = f"O CI do PR falhou em {names}"
    head += ", duas vezes. " if again else ". "
    head += "Conserte e entregue de novo."
    told = [f for f in found if f.text.strip()]
    if not told:
        return f"{head} O GitHub não trouxe o erro: rode a mesma verificação na oficina."[:size]
    room = (size - len(head)) // len(told[:3])
    blocks = [f"\n\n{f.name}:\n{tail(f.text, room - len(f.name) - 4)}" for f in told[:3]]
    return (head + "".join(blocks))[:size]
