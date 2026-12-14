"""A base nova na abertura (o plano do M32, §4): depois de uma troca de versão, o espaço de um
pedido em andamento ainda está no commit de antes. Ao abrir a sessão seguinte, a oficina tenta
trazê-lo para a base nova, com o trabalho do dev por cima; num conflito, fica na base velha, com o
trabalho como estava, e a sessão diz isso ao dev.

As duas oficinas (a da máquina e a do computador do dev) usam este passo com o `git` delas: uma
função que roda `git -C <espaço> <args>` e diz se deu certo e a saída.
"""

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass

from campsverso_ports import WorkshopError

# Roda `git -C <espaço> <args>`: (deu certo, a saída).
type Git = Callable[[Sequence[str]], Awaitable[tuple[bool, str]]]

SAME, MOVED, CONFLICT = "mesma", "movida", "conflito"
# O que pede o ambiente Python de novo, se mudou entre as bases.
LOCKS = ("uv.lock", "pyproject.toml")
STASH = "campsverso: a base nova"
# O `stash` faz commits: o espaço e o computador do dev podem não ter um nome no git.
WHO = ["-c", "user.name=Campsverso", "-c", "user.email=oficina@campsverso.invalid"]


@dataclass(frozen=True, slots=True)
class Moved:
    """Como a abertura deixou o espaço: na `mesma` base, `movida` para a nova, ou na velha por um
    `conflito`; e se o ambiente Python precisa ser montado de novo (a trava mudou)."""

    state: str
    base: str
    sync: bool = False


async def move_base(git: Git, base: str, new: str) -> Moved:
    """Traz o espaço de `base` para `new`, com o trabalho por cima. Os dois commits já estão no
    repositório do espaço. Levanta `WorkshopError` só quando o trabalho não volta para o lugar."""
    if new == base:
        return Moved(SAME, base)
    ok, status = await git(["status", "--porcelain"])
    if not ok:
        return Moved(CONFLICT, base)
    dirty = bool(status.strip())
    if dirty:
        ok, _ = await git([*WHO, "stash", "push", "--include-untracked", "--quiet", "-m", STASH])
        if not ok:
            return Moved(CONFLICT, base)
    ok, _ = await git(["checkout", "--quiet", "--detach", new])
    if not ok:
        if dirty:
            await _restore(git)
        return Moved(CONFLICT, base)
    if dirty:
        ok, _ = await git([*WHO, "stash", "pop", "--quiet"])
        if not ok:  # o trabalho conflita com a base nova: tudo volta à velha, como estava
            await git(["reset", "--hard", "--quiet"])
            await git(["clean", "-fd", "--quiet"])
            await git(["checkout", "--quiet", "--detach", base])
            await _restore(git)
            return Moved(CONFLICT, base)
    same, _ = await git(["diff", "--quiet", base, new, "--", *LOCKS])
    return Moved(MOVED, new, sync=not same)


async def _restore(git: Git) -> None:
    ok, out = await git([*WHO, "stash", "pop", "--quiet"])
    if not ok:
        raise WorkshopError(
            f"o trabalho do espaço não voltou depois da troca de base: {out[-300:]}"
        )
