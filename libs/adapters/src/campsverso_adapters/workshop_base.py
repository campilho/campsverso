"""A base nova na abertura (o plano do M32, §4): depois de uma troca de versão, o espaço de um
pedido em andamento ainda está no commit de antes. Ao abrir a sessão seguinte, a oficina tenta
trazê-lo para a base nova, com o trabalho do dev por cima; num conflito, fica na base velha, com o
trabalho como estava, e a sessão diz isso ao dev.

As duas oficinas (a da máquina e a do computador do dev) usam este passo com o `git` delas: uma
função que roda `git -C <espaço> <args>` e diz se deu certo e a saída.

O pedido de um projeto (o M35, ADR-0106) sai da ponta do ramo dele, e não da versão que roda: a
máquina a busca no repositório de fora (`branch_tip`) e a guarda numa referência nossa
(`refs/campsverso/projeto/<nome>`), fora dos ramos de quem usa o repositório.
"""

import asyncio
import re
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from campsverso_ports import BranchUnavailableError, WorkshopError

# Roda `git -C <espaço> <args>`: (deu certo, a saída).
type Git = Callable[[Sequence[str]], Awaitable[tuple[bool, str]]]

SAME, MOVED, CONFLICT = "mesma", "movida", "conflito"
# O que pede o ambiente Python de novo, se mudou entre as bases.
LOCKS = ("uv.lock", "pyproject.toml")
STASH = "campsverso: a base nova"
# O `stash` faz commits: o espaço e o computador do dev podem não ter um nome no git.
WHO = ["-c", "user.name=Campsverso", "-c", "user.email=oficina@campsverso.invalid"]


# Só o ramo de um projeto: nenhum outro nome chega ao git.
PROJECT_BRANCH = re.compile(r"projeto/[a-z0-9]+(-[a-z0-9]+)*")
FETCH_TRIES = 3  # dois devs buscam ao mesmo tempo, e um encontra a referência trancada
FETCH_SECONDS = 120.0


async def branch_tip(repo: Path, branch: str, remote: str) -> tuple[str, str]:
    """A ponta do ramo do projeto, buscada em `remote`: a referência em `repo` e o commit."""
    if not PROJECT_BRANCH.fullmatch(branch):
        raise WorkshopError(f"não é o ramo de um projeto: {branch!r}")
    ref = f"refs/campsverso/{branch}"
    out = ""
    for attempt in range(FETCH_TRIES):
        if attempt:
            await asyncio.sleep(0.5 * attempt)
        spec = f"+refs/heads/{branch}:{ref}"
        ok, out = await _git(repo, "fetch", "--quiet", "--no-tags", remote, spec)
        if ok:
            break
    else:
        raise BranchUnavailableError(f"o ramo {branch} não chegou: {out.strip()[-300:]}")
    ok, out = await _git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")
    if not ok:
        raise BranchUnavailableError(f"o ramo {branch} não tem commit: {out.strip()[-300:]}")
    return ref, out.strip()


async def _git(repo: Path, *args: str) -> tuple[bool, str]:
    process = await asyncio.create_subprocess_exec(
        "git",
        "-C",
        str(repo),
        *args,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    try:
        out, _ = await asyncio.wait_for(process.communicate(), FETCH_SECONDS)
    except TimeoutError:
        process.kill()
        await process.wait()
        return False, "o git não respondeu"
    return process.returncode == 0, out.decode("utf-8", errors="replace")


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
