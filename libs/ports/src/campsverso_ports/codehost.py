"""A porta do repositório de fora (ADR-0083): onde o PR do dev vive, o GitHub no escritório vivo.

Quem a usa é o publicador e o vigia do GitHub, processos nossos; o modelo nunca a vê. O
publicador põe a entrega do dev num ramo e abre o PR; o vigia lê o estado de cada PR aberto. Nada
aqui toca no ramo principal: só o humano mescla nele, no GitHub. Desde o M35 (ADR-0106), a entrega
de um projeto vai ao ramo dele (`projeto/<nome>`), e só nele a porta mescla: quem a implementa
recusa qualquer outra base (`mergeable`).

Os arquivos de um commit são o estado inteiro do que o dev mudou contra a base: o texto de cada
arquivo, ou `None` para um arquivo apagado. No ramo de um pedido devolvido, o commit novo vai
sobre o topo do ramo, e o PR acompanha.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal, Protocol

MAIN = "main"  # o ramo principal, que só o humano mescla
PROJECT_PREFIX = "projeto/"  # os ramos de projeto, os únicos em que a porta mescla

type PullRequestState = Literal["open", "merged", "closed"]
type CiState = Literal["pending", "success", "failure"]


class CodeHostError(Exception):
    """O repositório de fora recusou ou não respondeu."""


class MergeConflictError(CodeHostError):
    """O PR não mescla do jeito que está: conflita com a base, ou o topo dele já é outro."""


def mergeable(base: str) -> bool:
    """A base em que a porta pode mesclar: só um ramo de projeto (ADR-0106, decisão 5)."""
    return base.startswith(PROJECT_PREFIX) and len(base) > len(PROJECT_PREFIX)


@dataclass(frozen=True, slots=True)
class CommitAuthor:
    """Quem assina o commit da entrega: o dev, pelo nome (3/dez). O e-mail não é de ninguém no
    GitHub (`<id>@campsverso.invalid`), então o commit mostra o nome do dev, e não o do App, que
    fica como quem fez o commit."""

    name: str
    email: str


@dataclass(frozen=True, slots=True)
class PullRequest:
    """Um PR como o repositório de fora o mostra agora."""

    number: int
    url: str
    branch: str
    head: str  # o commit do topo do ramo
    state: PullRequestState
    ci: CiState | None  # None: nenhuma verificação no topo ainda
    base: str = MAIN  # o ramo para onde ele vai: o principal, ou o do projeto
    merge_commit: str | None = None  # o commit da mesclagem, num PR mesclado


@dataclass(frozen=True, slots=True)
class FailedCheck:
    """Uma verificação do CI que não passou, com o fim do erro que ela deixou (ADR-0112)."""

    id: int
    name: str
    conclusion: str  # `failure`, `cancelled`, `timed_out`…, como o repositório de fora diz
    text: str = ""


class CodeHostPort(Protocol):
    async def publish_branch(
        self,
        branch: str,
        base: str,
        files: Mapping[str, str | None],
        message: str,
        *,
        fresh: bool = False,
        author: CommitAuthor | None = None,
        join_base: bool = False,
    ) -> str:
        """Um commit com os arquivos mudados contra `base`, no ramo `branch`: cria o ramo sobre a
        base, ou avança o que já existe (o pedido devolvido e refeito, no mesmo PR). Com `fresh`, o
        commit vai sobre a base e reescreve o ramo que já existia: um pedido sem PR aberto começa do
        `main`, e não da ponta de um ramo velho com o mesmo nome (o PR #3, 21/nov). Com `author`, o
        commit leva o nome do dev; sem ele, o do App. Com `join_base` (o M35), se o ramo já existia
        e a base andou desde o commit anterior, o commit novo tem os dois como pais: o PR mostra só
        o que é do pedido, e não o que entrou no ramo do projeto no meio. Devolve o commit novo."""
        ...

    async def branch_head(self, branch: str) -> str | None:
        """O commit da ponta do ramo, ou None quando ele não existe."""
        ...

    async def open_pull_request(
        self, branch: str, title: str, body: str, *, base: str = MAIN
    ) -> PullRequest:
        """Abre o PR do ramo contra `base`: o ramo principal, ou o do projeto (o M35). Se o
        ramo já tem um PR aberto, devolve esse: depois de uma queda, o publicador refaz a entrega
        sem abrir outro."""
        ...

    async def pull_request(self, number: int) -> PullRequest:
        """O estado de agora: aberto, mesclado ou fechado, o topo e o CI do topo."""
        ...

    async def comment(self, number: int, body: str) -> None:
        """Um comentário na conversa do PR (o revisor, na parte 3 do M25)."""
        ...

    async def close_pull_request(self, number: int) -> None:
        """Fecha o PR sem mesclar: o pedido arquivado pelo gerente (a emenda da ADR-0093 de
        28/nov). O ramo fica, como o de todo PR fechado."""
        ...

    async def merge_pull_request(self, number: int, head: str, message: str) -> str:
        """Mescla o PR no ramo do projeto dele e devolve o commit da mesclagem (o M35). Recusa, com
        `CodeHostError`, qualquer base que não seja um ramo de projeto: no principal, só o humano.
        `head` é o topo que passou pelas travas: se o PR já tem outro, ou se conflita com a base,
        levanta `MergeConflictError`. Um PR já mesclado devolve o commit que o mesclou."""
        ...

    async def commit_ci(self, sha: str) -> CiState | None:
        """O CI de um commit qualquer, como o de um topo de PR: o supervisor só troca o escritório
        vivo para um commit verde (a parte 5 do M25). None: nenhuma verificação ainda."""
        ...

    async def failed_checks(self, sha: str) -> tuple[FailedCheck, ...]:
        """As verificações de um commit que não passaram, com o erro de cada uma (ADR-0112)."""
        ...

    async def rerun_ci(self, sha: str) -> None:
        """Roda de novo o que não passou no CI de um commit. Levanta `CodeHostError` quando o
        repositório de fora não deixa: no GitHub, o App precisa da permissão "Actions: write"."""
        ...
