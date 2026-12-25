"""A homologação do ramo do projeto aberto, ao lado do escritório vivo (o M35, ADR-0106).

O escritório vivo segue o `origin/main`; a homologação segue a ponta de `projeto/*`. A cada volta:

1. **Olhar:** o gateway da pilha viva diz o projeto aberto, a ponta do ramo e o que já foi julgado.
2. **Julgar:** a ponta nova, de um projeto em andamento, sobe num contêiner só dela, sem internet
   (`homologation_docker.py`, nos adaptadores): a preparação, os testes da tela, o mundo de
   demonstração de pé e a foto. Com todos os pedidos dentro, roda também o gabarito do projeto, que
   os devs não veem. Roda numa tarefa ao lado; o laço do supervisor segue olhando o
   escritório, e uma troca de versão espera ela acabar.
3. **Dizer:** o resultado vai ao kernel pelo gateway, e ele decide. O que passou fica de pé para o
   proprietário testar; o diário leva a foto à central do telefone.

Uma ponta nova no meio cancela o julgamento da velha. O que falha em volta (o Docker parado, a
imagem de outras travas) não é do ramo: vira um aviso, e a homologação tenta de novo depois. Sem
projeto aberto, o contêiner sai.

**A ponta que falhou é julgada de novo** (o defeito 10 do ensaio do M39, ADR-0112) em dois casos: o
gabarito do projeto mudou desde a falha, ou alguém pediu, com o `make homologar`, que deixa um
arquivo ao lado das fotos. Sem isso, uma ponta que falhou por um gabarito errado esperava um commit
que ninguém tinha por que fazer.
"""

import asyncio
import contextlib
import json
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from campsverso_supervisor.state import Journal

RETRY_SECONDS = 900.0
ALERT = "falta:homologacao"
ASKED, FAILED = "pedido", "falhou.json"  # na pasta da homologação
JUDGED = ("em_andamento", "homologado")  # planejando, o ramo não mudou; pausado, o projeto espera


@dataclass(frozen=True)
class Verdict:
    """O que a homologação achou de uma ponta: com `step`, falhou nele, e `report` diz como."""

    photo: str | None = None
    step: str | None = None
    report: str = ""


@dataclass(frozen=True)
class Scene:
    """O que o plano aprovado manda subir (ADR-0109): o mundo do projeto e o grupo de testes da tela
    dele. Sem eles, o demo do escritório."""

    world: str | None = None
    tests: str | None = None


class Box(Protocol):
    """O computador da homologação."""

    url: str

    async def judge(self, branch: str, head: str, final: bool, scene: Scene) -> Verdict:
        """Com `final`, todos os pedidos estão na ponta: o gabarito do projeto roda também."""
        ...

    async def reopen(self, branch: str, head: str, scene: Scene) -> None: ...

    async def answering(self) -> bool: ...

    def gabarito(self, branch: str) -> str:
        """A marca do gabarito do projeto como está agora; vazia, sem gabarito."""
        ...

    async def remove(self) -> None: ...


class Office(Protocol):
    """A pilha viva, como a homologação a vê."""

    async def project(self) -> Mapping[str, Any] | None:
        """O projeto aberto, ou None. Levanta um erro quando o gateway não responde."""
        ...

    async def homologation(self, result: Mapping[str, Any]) -> bool: ...

    async def alert(self, key: str, text: str | None) -> bool: ...


@dataclass(frozen=True)
class _Work:
    project: str
    title: str
    branch: str
    head: str
    final: bool
    reopening: bool
    scene: Scene
    gabarito: str = ""  # a marca do gabarito na hora de julgar
    again: bool = False  # a ponta já tinha sido julgada


class Homologator:
    def __init__(
        self,
        box: Box,
        journal: Journal,
        monotonic: Callable[[], float],
        *,
        retry_seconds: float = RETRY_SECONDS,
        folder: Path | None = None,
    ) -> None:
        self._box, self._journal, self._monotonic = box, journal, monotonic
        self._retry = retry_seconds
        self._task: asyncio.Task[Verdict | None] | None = None
        self._work: _Work | None = None
        self._unsent: tuple[_Work, Verdict] | None = None  # julgado, e o gateway não atendeu
        self._after: dict[str, float] = {}  # ponta → quando pode ser olhada de novo
        self._down: str | None = None  # o motivo já avisado
        self._cleared = False  # sem projeto aberto, o contêiner já saiu
        self._folder = folder  # onde ficam o pedido do `make homologar` e a marca da última falha
        self._asked_at: int | None = None  # o pedido que já começou

    @property
    def busy(self) -> bool:
        """Um contêiner está julgando: a troca de versão espera, para não pesar na fumaça dela."""
        return self._task is not None

    async def turn(self, office: Office) -> None:
        """Uma olhada: recolhe o que acabou e começa o que falta. Nunca derruba o escritório."""
        try:
            project = await office.project()
        except Exception:  # o gateway fora do ar, ou no meio de uma troca: a próxima volta
            return
        head = None if project is None else project.get("head")
        if self._task is not None and self._work is not None:
            final = project is not None and project.get("complete") is True
            if (self._work.head, self._work.final) != (head, final):  # andou, ou o projeto acabou
                await self._cancel()
            elif self._task.done():
                await self._collect(office)
        if self._unsent is not None:
            await self._send(office, project)
        if self._task is not None:
            return
        if project is None:
            await self._clear(office)
            return
        self._cleared = False
        await self._begin(project)

    async def _begin(self, project: Mapping[str, Any]) -> None:
        head, branch = project.get("head"), project.get("branch")
        if not isinstance(head, str) or not isinstance(branch, str):
            return  # nada entrou no ramo ainda
        asked = self._asked()
        # Um pedido novo não espera a volta de uma falha em volta; o mesmo, depois dela, espera.
        fresh = asked is not None and asked != self._asked_at
        if not fresh and self._after.get(head, 0.0) > self._monotonic():
            return
        final = project.get("complete") is True
        stamp = self._box.gabarito(branch) if final else ""
        failed = project.get("failed") == head
        changed = failed and self._other(head, stamp)
        # A ponta que passou antes de o último pedido ser arquivado passa de novo, como a final.
        reopening = (
            asked is None
            and project.get("homologated") == head
            and not (final and project.get("state") == "em_andamento")
        )
        if reopening:
            if await self._box.answering():
                return
        elif project.get("state") not in JUDGED or (failed and not (asked or changed)):
            return
        self._asked_at = asked
        again = failed or asked is not None
        title = str(project.get("title") or project["id"])
        scene = Scene(project.get("world"), project.get("tests"))
        work = _Work(str(project["id"]), title, branch, head, final, reopening, scene, stamp, again)
        self._after = {head: self._monotonic() + self._retry}
        self._journal.write(
            "reabrindo_homologacao" if reopening else "homologando",
            project=work.project,
            branch=branch,
            head=head,
        )
        self._work = work
        self._task = asyncio.create_task(self._do(work))

    async def _do(self, work: _Work) -> Verdict | None:
        if work.reopening:
            await self._box.reopen(work.branch, work.head, work.scene)
            return None
        return await self._box.judge(work.branch, work.head, work.final, work.scene)

    async def _collect(self, office: Office) -> None:
        assert self._task is not None
        assert self._work is not None
        task, work = self._task, self._work
        self._task = self._work = None
        self._after[work.head] = self._monotonic() + self._retry
        try:
            verdict = task.result()
        except Exception as error:
            await self._unavailable(office, str(error) or repr(error))
            return
        if self._down is not None:
            self._down = None
            text = "A homologação do projeto voltou a funcionar."
            self._journal.write("voltou_a_ter", what="homologacao", text=text)
            await office.alert(ALERT, None)
        if verdict is not None:
            self._unsent = (work, verdict)
            self._judged(work, verdict)

    def _asked(self) -> int | None:
        """O pedido do `make homologar`, pela hora do arquivo; None quando não há."""
        if self._folder is None:
            return None
        try:
            return (self._folder / ASKED).stat().st_mtime_ns
        except OSError:
            return None

    def _other(self, head: str, stamp: str) -> bool:
        """Se o gabarito mudou desde que esta ponta falhou com ele."""
        if self._folder is None or not stamp:
            return False
        try:
            failed: Any = json.loads((self._folder / FAILED).read_text(encoding="utf-8"))
            return failed["head"] == head and failed["gabarito"] != stamp
        except OSError, ValueError, KeyError, TypeError:
            return False

    def _judged(self, work: _Work, verdict: Verdict) -> None:
        """O pedido foi atendido, e a falha guarda com qual gabarito foi. Um pedido feito no meio
        do julgamento é outro, e fica."""
        if self._folder is None:
            return
        if self._asked() == self._asked_at:
            (self._folder / ASKED).unlink(missing_ok=True)
        if verdict.step is not None:
            self._folder.mkdir(parents=True, exist_ok=True)
            said = json.dumps({"head": work.head, "gabarito": work.gabarito})
            (self._folder / FAILED).write_text(said, encoding="utf-8")

    async def _unavailable(self, office: Office, why: str) -> None:
        self._journal.write("sem_homologacao", error=why[:300])
        if self._down is not None:
            return
        self._down = why
        text = (
            f"A homologação do projeto não pôde rodar: {why[:150]}. Ela tenta de novo a cada "
            f"{self._retry / 60:.0f} minutos."
        )
        self._journal.write("faltou", what="homologacao", text=text)
        await office.alert(ALERT, text)

    async def _send(self, office: Office, project: Mapping[str, Any] | None) -> None:
        assert self._unsent is not None
        work, verdict = self._unsent
        result: dict[str, Any] = {"project_id": work.project, "head": work.head}
        if verdict.step is None:
            result["passed"] = True
        else:
            said = f"Falhou em: {verdict.step}.\n{verdict.report}".strip()
            result |= {"passed": False, "report": said[:600]}
        # O kernel recusa a ponta que já está homologada: sem isto, o resultado iria a cada volta.
        known = (
            verdict.step is None
            and project is not None
            and (project.get("homologated"), project.get("state")) == (work.head, "homologado")
        )
        if not known and not await office.homologation(result):
            return  # o gateway não atendeu: a próxima volta manda de novo
        self._unsent = None
        about: dict[str, Any] = {"project": work.project, "title": work.title, "head": work.head}
        if work.again:
            about["again"] = True
        if verdict.step is None:
            self._journal.write("homologou", **about, url=self._box.url, photo=verdict.photo)
        else:
            self._journal.write(
                "nao_homologou", **about, failed_step=verdict.step, report=verdict.report[:600]
            )

    async def _clear(self, office: Office) -> None:
        self._unsent = None
        if self._cleared:
            return
        self._cleared = True
        if self._down is not None:
            self._down = None
            await office.alert(ALERT, None)
        with contextlib.suppress(Exception):
            await self._box.remove()

    async def _cancel(self) -> None:
        assert self._task is not None
        task, work = self._task, self._work
        self._task = self._work = None
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await task
        if work is not None:
            self._after.pop(work.head, None)
            self._journal.write("homologacao_cancelada", project=work.project, head=work.head)

    async def close(self) -> None:
        """O supervisor para: o julgamento no meio é desfeito, e o que está de pé fica."""
        if self._task is not None:
            await self._cancel()
