"""O publicador e o vigia do GitHub (ADR-0083): a ponte entre o escritório e o repositório de fora.

**O publicador** lê os pedidos do escritório num consumidor durável. A cada entrega com patch, ele
lê o patch no depósito de entregas, confere de novo (a constituição, os testes e a lista de
palavras proibidas, como o `make aplicar`), calcula o texto de cada arquivo mudado sobre a base e
manda tudo num commit ao ramo `dev/pedido-N`. Se o pedido ainda não tem PR aberto, abre um e relata
`opened`; se tem (o gerente devolveu no quadro e o dev refez), o PR acompanha o ramo, e o relato é
`updated` com o topo novo. Uma entrega recusada não sai: fica no registro do serviço, e o gerente
devolve o pedido no quadro.

**O vigia**, a cada volta, pergunta ao repositório de fora o estado de cada PR aberto que o mundo
conhece e relata o que mudou: o topo, o CI, mesclado ou fechado. O mundo conhece os PRs pelos fatos
`office.ticket.pr_*` que o kernel publica, e não pelo que o serviço mandou: um relato recusado não
muda nada, e o mesmo relato não sai duas vezes seguidas.

Quem decide é o kernel: o serviço só propõe (`cmd.office.pull_request.report.v1`), como qualquer
controlador (princípio 2). O modelo nunca vê o GitHub, e o serviço nunca mescla no `main`. O
estado (os títulos dos pedidos, os PRs abertos e o último relato de cada um) vai para um arquivo
antes de cada confirmação; depois de uma queda, o serviço retoma dele, e o PR aberto de novo é o
mesmo.

**O revisor de outra família** (parte 3 do M25): cada entrega publicada, aberta ou atualizada, entra
numa fila (no mesmo arquivo), e o laço do serviço a esvazia fora do consumidor, porque uma revisão
leva minutos e o lote do barramento não pode esperar tanto. A revisão vira um comentário no PR; o
comentário passa pela lista de palavras proibidas antes de sair, e não chega ao mundo. Num pedido de
projeto (o M35), o veredito chega: é uma das travas da integração, e um achado grave devolve a
entrega ao dev.

**O projeto** (o M35, ADR-0106): quando um projeto abre, o publicador cria o ramo dele
(`projeto/<nome>`) da ponta do `main`, com o requisito. A entrega de um pedido do projeto continua
no ramo do dev, mas o PR vai contra o ramo do projeto, e o commit nasce sobre a ponta dele. Enquanto
o ramo não existe, a entrega espera, como quando a rede cai.

**A integração** (`integrate`, o M35): a cada volta, a entrega de projeto que passou pelas quatro
travas no mesmo commit (o CI, a constituição, o revisor e o aceite; `projects.py`) entra no ramo do
projeto, sem o humano. A que conflita por três voltas seguidas volta ao dev. Com o projeto
homologado inteiro, o publicador abre o PR final, do ramo do projeto para o `main`, com o relatório;
o vigia conta quando o proprietário o mescla.
"""

import json
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field, replace
from typing import Any, cast

from campsverso_codehost import ci
from campsverso_codehost.hands import Hand, apply, written
from campsverso_codehost.projects import (
    DESIGN_FUNCTION,
    DESIGN_MAX,
    PLAN_FUNCTION,
    Gates,
    Work,
    days_between,
    final_body,
    spec_yaml,
    work_of,
)
from campsverso_codehost.projects import apply as count
from campsverso_codehost.reviewer import (
    Review,
    ReviewInput,
    comment_body,
    findings_of,
    for_the_dev,
    graves,
)
from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_ports import (
    MAIN,
    BlobStore,
    CodeHostError,
    CodeHostPort,
    CommitAuthor,
    Consumer,
    Envelope,
    EventBus,
    IdGenerator,
    MergeConflictError,
    PullRequest,
    Telemetry,
    WallClock,
    mergeable,
)

CREATED = "campsverso.office.ticket.created.v1"
DELIVERED = "campsverso.office.ticket.delivered.v1"
PR_OPENED = "campsverso.office.ticket.pr_opened.v1"
PR_UPDATED = "campsverso.office.ticket.pr_updated.v1"
PR_MERGED = "campsverso.office.ticket.pr_merged.v1"
PR_CLOSED = "campsverso.office.ticket.pr_closed.v1"
RETURNED = "campsverso.office.ticket.returned.v2"
ESCALATED = "campsverso.office.ticket.escalated.v1"
ARCHIVED = "campsverso.office.ticket.archived.v1"
RETRY_LIMIT = 60  # com a volta do vigia de 60 s, uma hora de tentativas
REPORT = "campsverso.cmd.office.pull_request.report.v1"
VERDICT = "campsverso.cmd.office.pull_request.review.v1"
SEND_BACK = "campsverso.cmd.office.delivery.send_back.v1"
# A revisão de um pedido de projeto que nenhum modelo respondeu: sem ela, a entrega não entra.
REVIEW_TRIES = 3
# As voltas seguidas sem mesclar no ramo antes de devolver: o GitHub responde o mesmo quando a base
# acabou de andar, e a volta seguinte passa.
CONFLICT_TRIES = 3
COMMENT_MAX = 1000  # o comentário da devolução, no quadro
PLAN = "campsverso.cmd.office.project.plan.v1"
DESIGN = "campsverso.cmd.office.project.design.v1"
PROJECT_REPORT = "campsverso.cmd.office.project.report.v1"
REVIEWED = "campsverso.office.ticket.pr_reviewed.v1"
APPROVED = "campsverso.office.ticket.approved.v1"
PROJECT_OPENED = "campsverso.office.project.opened.v1"
PROJECT_ADJUSTED = "campsverso.office.project.adjusted.v1"
PROJECT_INTEGRATED = "campsverso.office.project.integrated.v1"
PROJECT_HOMOLOGATED = "campsverso.office.project.homologated.v1"
PROJECT_PR_OPENED = "campsverso.office.project.pr_opened.v1"
PROJECT_PR_CLOSED = "campsverso.office.project.pr_closed.v1"
PROJECT_PROMOTED = "campsverso.office.project.promoted.v1"
PROJECT_ARCHIVED = "campsverso.office.project.archived.v1"
ACTOR = "system/codehost"

# O texto de cada arquivo mudado sobre a base, a partir do patch: o git, na raiz de composição.
type PatchFiles = Callable[[str, str], Awaitable[Mapping[str, str | None]]]
# A revisão do patch (a da oficina), com a alçada que o plano deu ao pedido (o M35; None num pedido
# solto): os motivos para recusar, vazio quando pode sair.
type PatchReview = Callable[[str, Sequence[str] | None], Sequence[str]]
# O revisor de outra família: a revisão de uma entrega, ou None quando todos os modelos falham.
type ReviewFn = Callable[[ReviewInput], Awaitable[Review | None]]
# O texto do `plano.yaml` lido como dado (o YAML, na raiz de composição); um erro vira `ValueError`.
type PlanParse = Callable[[str], object]


def project_path(project_id: str, name: str) -> str:
    """Um arquivo da pasta de um projeto: `projeto-x` vira `docs/projetos/x`."""
    return f"docs/projetos/{project_id.removeprefix('projeto-')}/{name}"


def plan_path(project_id: str) -> str:
    """O arquivo do plano de um projeto (o M35, ADR-0106)."""
    return project_path(project_id, "plano.yaml")


def project_branch(project_id: str) -> str:
    """O ramo de um projeto: `projeto-x` vira `projeto/x`."""
    return f"projeto/{project_id.removeprefix('projeto-')}"


@dataclass
class OpenPullRequest:
    """Um PR aberto, como o mundo o conhece."""

    pull_request: int
    number: int  # o número do pedido
    branch: str
    head: str
    ci: str | None = "pending"
    gates: Gates = field(default_factory=Gates)  # num pedido de projeto: o revisor e o aceite
    back: bool = False  # já voltou ao dev, ou espera o gerente: até a próxima entrega, nada a dizer
    ci_told: str | None = None  # o topo cujo CI vermelho já devolveu a entrega
    rerun: ci.Rerun | None = None  # a segunda tentativa do CI


@dataclass(frozen=True)
class Ticket:
    number: int
    title: str
    description: str
    acceptance: str
    model: str | None = None  # o modelo das mãos que a prancheta ou a devolução escolheram
    # O projeto e a função do pedido (o M35, ADR-0106): o pedido `planejar` de um projeto entrega
    # o `plano.yaml`, que o publicador manda ao quadro.
    project: str | None = None
    function: str | None = None
    clearance: tuple[str, ...] = ()  # a segunda classe da constituição que o plano lhe deu


@dataclass
class Project:
    """Um projeto do quadro (o M35), como o publicador o conhece."""

    title: str
    requirement: str
    specification: str | None = None  # o YAML da especificação, quando há (o M37)
    created: bool = False  # o ramo já existe no repositório de fora
    attempts: int = 0
    opened: str | None = None  # quando abriu, no relógio do mundo
    ready: str | None = None  # quando a homologação completa passou, à espera do PR final
    pull_request: int | None = None  # o PR final, enquanto está aberto
    pr_attempts: int = 0


def _ticket(saved: Mapping[str, Any]) -> Ticket:
    """O pedido do arquivo: o JSON guarda a alçada como lista."""
    fields: dict[str, Any] = {**saved, "clearance": tuple(saved.get("clearance") or ())}
    return Ticket(**fields)


def _open(saved: Mapping[str, Any]) -> OpenPullRequest:
    gates = cast(Mapping[str, Any], saved.get("gates") or {})
    rerun = cast(Mapping[str, Any] | None, saved.get("rerun"))
    fields: dict[str, Any] = {
        **saved,
        "gates": Gates(**gates),
        "rerun": None if rerun is None else ci.Rerun(**rerun),
    }
    return OpenPullRequest(**fields)


def branch_of(number: int, prefix: str = "dev/", dev: str | None = None) -> str:
    """O ramo do pedido: sob o prefixo do mundo e, num escritório com vários devs (ADR-0093), sob
    o dev que entregou (`dev/m03/kenji/pedido-1`)."""
    return f"{prefix}{dev}/pedido-{number}" if dev else f"{prefix}pedido-{number}"


class CodeHostService:
    def __init__(
        self,
        worldid: str,
        bus: EventBus,
        host: CodeHostPort,
        deliveries: BlobStore,
        state: BlobStore,
        files: PatchFiles,
        review: PatchReview,
        forbidden: Sequence[str],
        clock: WallClock,
        ids: IdGenerator,
        telemetry: Telemetry,
        *,
        reviewer: ReviewFn | None = None,
        branch_prefix: str = "dev/",
        branch_by_dev: bool = False,
        dev_models: Mapping[str, str] | None = None,
        dev_names: Mapping[str, str] | None = None,
        plan_parse: PlanParse | None = None,
    ) -> None:
        self._worldid = worldid
        self._bus = bus
        self._host = host
        self._deliveries = deliveries
        self._state = state
        self._files = files
        self._review = review
        self._forbidden = [w.strip().lower() for w in forbidden if w.strip()]
        self._clock = clock
        self._ids = ids
        self._telemetry = telemetry
        self._reviewer = reviewer
        self._branch_prefix = branch_prefix
        self._branch_by_dev = branch_by_dev
        # O modelo padrão das mãos de cada dev (o arquivo do mundo): sem a escolha da prancheta, é
        # ele que escreve a entrega, e o revisor é de outra família (ADR-0083; ADR-0093).
        self._dev_models = dict(dev_models or {})
        # O nome de cada dev no título do PR e no autor do commit (3/dez): todos os PRs saem do
        # mesmo App, e o título é o que a lista do GitHub e o celular mostram.
        self._dev_names = dict(dev_names or {})
        self._plan_parse = plan_parse
        self._key = f"{worldid}/codehost.json"
        self.tickets: dict[str, Ticket] = {}
        self.open: dict[str, OpenPullRequest] = {}
        self.sent: dict[str, list[Any]] = {}
        self.refused: list[str] = []
        # As entregas que o GitHub não recebeu (a rede caiu, 21/nov): a volta do vigia tenta de
        # novo, até `RETRY_LIMIT` vezes; uma entrega nova do mesmo pedido toma o lugar.
        self.pending: dict[str, dict[str, Any]] = {}
        self.reviews: list[dict[str, Any]] = []  # a fila do revisor: o PR, o topo e a entrega
        # As revisões de projeto que nenhum modelo respondeu: a volta do vigia as devolve à fila.
        self.unreviewed: list[dict[str, Any]] = []
        # A última entrega publicada de cada pedido, para revisar de novo à mão (make revisar).
        self.published: dict[str, dict[str, Any]] = {}
        # Os PRs dos pedidos arquivados que o GitHub ainda não fechou (a emenda da ADR-0093 de
        # 28/nov): a volta do vigia tenta de novo, como a entrega que a rede derrubou.
        self.closing: dict[str, dict[str, Any]] = {}
        # As mãos de cada pedido (ADR-0100, decisão 6): vão no corpo do PR e no pedido ao revisor.
        self.hands: dict[str, dict[str, Hand]] = {}
        # O patch de cada plano que já foi ao quadro (o M35): a mesma entrega não vai duas vezes,
        # nem quando o GitHub falha e a volta do vigia publica de novo.
        self.plans: dict[str, str] = {}
        self.projects: dict[str, Project] = {}
        # O que cada pedido de projeto levou, para o relatório do PR final.
        self.works: dict[str, Work] = {}
        self._cartridge = ""
        self.at = (0, clock.now().isoformat())  # o instante do mundo, para o custo do revisor
        self._load()
        self._consumer: Consumer | None = None
        self._projects_consumer: Consumer | None = None
        self._hands_consumer: Consumer | None = None
        self._sessions_consumer: Consumer | None = None
        self._seq = 0
        self.failure: BaseException | None = None

    # ------------------------------------------------------------------ o estado em arquivo

    def _load(self) -> None:
        try:
            saved = json.loads(self._state.get(self._key))
        except FileNotFoundError, KeyError:
            return
        self.tickets = {k: _ticket(v) for k, v in saved["tickets"].items()}
        self.open = {k: _open(v) for k, v in saved["open"].items()}
        self.sent = saved["sent"]
        self.reviews = list(saved.get("reviews") or [])
        self.unreviewed = list(saved.get("unreviewed") or [])
        self.published = dict(saved.get("published") or {})
        self.pending = dict(saved.get("pending") or {})
        self.closing = dict(saved.get("closing") or {})
        self.hands = dict(saved.get("hands") or {})
        self.plans = dict(saved.get("plans") or {})
        projects = cast(Mapping[str, Mapping[str, Any]], saved.get("projects") or {})
        self.projects = {k: Project(**v) for k, v in projects.items()}
        self.works = dict(saved.get("works") or {})
        self._cartridge = saved["cartridge"]
        tick, simtime = saved.get("at") or self.at
        self.at = (int(tick), str(simtime))

    def _save(self) -> None:
        saved = {
            "tickets": {k: asdict(v) for k, v in self.tickets.items()},
            "open": {k: asdict(v) for k, v in self.open.items()},
            "sent": self.sent,
            "reviews": self.reviews,
            "unreviewed": self.unreviewed,
            "published": self.published,
            "pending": self.pending,
            "closing": self.closing,
            "hands": self.hands,
            "plans": self.plans,
            "projects": {k: asdict(v) for k, v in self.projects.items()},
            "works": self.works,
            "cartridge": self._cartridge,
            "at": list(self.at),
        }
        self._state.put(self._key, json.dumps(saved, ensure_ascii=False).encode())

    def _seen(self, envelope: Envelope) -> None:
        """O cartucho e o último instante do mundo que o publicador viu: a chamada do revisor, que
        não tem relógio simulado, é medida nele. Um consumidor novo relê fatos antigos, e o instante
        não anda para trás."""
        self._cartridge = str(envelope["cartridge"])
        tick = int(envelope.get("tick") or 0)
        if tick > self.at[0]:
            self.at = (tick, str(envelope["simtime"]))

    # ------------------------------------------------------------------ o publicador

    async def start(self) -> None:
        w = self._worldid
        self.requeue_lost_reviews()
        # As mãos primeiro: elas vêm antes da entrega, e o corpo do PR as leva. Um consumidor
        # próprio, porque um novo começa do início do stream, e o dos pedidos publicaria de novo
        # as entregas antigas.
        self._hands_consumer = await self._bus.consume(
            f"campsverso.{w}.world.office.hand.>", f"codehost-{w}-hands", self._on_hands
        )
        # Os projetos e as sessões, pelo mesmo motivo, em consumidores próprios (o M35).
        self._sessions_consumer = await self._bus.consume(
            f"campsverso.{w}.world.office.session.>", f"codehost-{w}-sessions", self._on_sessions
        )
        self._projects_consumer = await self._bus.consume(
            f"campsverso.{w}.world.office.project.>", f"codehost-{w}-projects", self._on_projects
        )
        self._consumer = await self._bus.consume(
            f"campsverso.{w}.world.office.ticket.>", f"codehost-{w}-tickets", self._on_tickets
        )

    async def stop(self) -> None:
        for consumer in (
            self._consumer,
            self._projects_consumer,
            self._sessions_consumer,
            self._hands_consumer,
        ):
            if consumer is not None:
                await consumer.unsubscribe()

    async def _on_hands(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        changed = False
        for _, envelope in batch:
            data = cast(Mapping[str, Any], envelope["data"])
            changed = apply(self.hands, str(envelope["type"]), data) or changed
        if changed:
            self._save()

    async def _on_sessions(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        changed = False
        for _, envelope in batch:
            data = cast(Mapping[str, Any], envelope["data"])
            changed = count(self.works, str(envelope["type"]), data) or changed
        if changed:
            self._save()

    async def _on_projects(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        try:
            for _, envelope in batch:
                self._seen(envelope)
                await self._on_project(envelope, cast(Mapping[str, Any], envelope["data"]))
            self._save()
        except Exception as error:
            self.failure = error
            raise

    async def _on_project(self, envelope: Envelope, data: Mapping[str, Any]) -> None:
        kind, project_id = str(envelope["type"]), str(data["project_id"])
        when = str(envelope["simtime"]) if envelope.get("simtime") else None
        if kind == PROJECT_OPENED:
            if project_id not in self.projects:
                spec = cast(Mapping[str, Any] | None, data.get("specification"))
                self.projects[project_id] = Project(
                    str(data["title"]),
                    str(data["requirement"]),
                    None if spec is None else spec_yaml(spec),
                    opened=when,
                )
                await self._open_branch(project_id)
            return
        project = self.projects.get(project_id)
        if project is None:
            return
        if kind in (PROJECT_INTEGRATED, PROJECT_ADJUSTED):
            project.ready = None  # a ponta andou, ou vai andar: a homologação de antes não vale
        elif kind == PROJECT_HOMOLOGATED and data.get("complete"):
            if project.pull_request is None:  # um PR final já aberto acompanha o ramo sozinho
                project.ready, project.pr_attempts = when or str(envelope["time"]), 0
                await self._open_final(project_id)
        elif kind == PROJECT_PR_OPENED:
            project.pull_request, project.ready = int(data["pull_request"]), None
        elif kind in (PROJECT_PR_CLOSED, PROJECT_PROMOTED):
            project.pull_request = project.ready = None
        elif kind == PROJECT_ARCHIVED:
            number, project.pull_request, project.ready = project.pull_request, None, None
            if number is not None:
                body = _closing_body(
                    "O projeto foi arquivado",
                    self._public(data.get("comment"))
                    or "O proprietário arquivou o projeto no quadro do escritório.",
                )
                self.closing[project_id] = {"pull_request": number, "body": body, "attempts": 0}
                await self._close(project_id)

    async def _open_final(self, project_id: str) -> None:
        """O PR final (o M35, ADR-0106): do ramo do projeto para o `main`, com o relatório. O
        publicador só o abre; quem mescla é o proprietário."""
        project, branch = self.projects[project_id], project_branch(project_id)
        mine = sorted(
            (t.number, t.title, self.works[key], len(self.hands.get(key) or {}))
            for key, t in self.tickets.items()
            if t.project == project_id and self.works.get(key, {}).get("pr") is not None
        )
        title = f"Projeto: {project.title}"
        took = days_between(project.opened, project.ready)
        body = final_body(project.title, branch, mine, self._dev_names, took)
        if self._has_forbidden(f"{title}\n{body}"):  # o PR é público: o relatório fica no quadro
            self._telemetry.warning("codehost.final_withheld", project_id=project_id)
            title = "Projeto do escritório"
            body = "O relatório deste projeto não pode sair; os pedidos estão no quadro."
        try:
            pull = await self._host.open_pull_request(branch, title, body)
        except CodeHostError as error:
            project.pr_attempts += 1
            self._telemetry.warning(
                "codehost.final_failed",
                project_id=project_id,
                tries=project.pr_attempts,
                error=str(error),
            )
            return
        project.pull_request, project.ready = pull.number, None
        self._telemetry.info("codehost.final", project_id=project_id, pull_request=pull.number)
        await self._project_report(
            project_id, pull.number, "opened", {"url": pull.url, "head": pull.head}
        )

    async def _project_report(
        self,
        project_id: str,
        pull_request: int,
        state: str,
        extra: Mapping[str, str] | None = None,
    ) -> int:
        mark = [pull_request, state]
        if self.sent.get(project_id) == mark:
            return 0
        self.sent[project_id] = mark
        data = {"project_id": project_id, "pull_request": pull_request, "state": state}
        await self._command(PROJECT_REPORT, {**data, **(extra or {})}, None)
        return 1

    async def _open_branch(self, project_id: str) -> None:
        """O ramo do projeto, da ponta do `main`, com o requisito num arquivo e, se há, a
        especificação noutro (o M37). O repositório é público: o texto com uma palavra da lista
        proibida fica só no quadro."""
        project, branch = self.projects[project_id], project_branch(project_id)
        text = f"# {project.title}\n\n{project.requirement.strip()}\n"
        if self._has_forbidden(text):
            self._telemetry.warning("codehost.requirement_withheld", project_id=project_id)
            text = "# O requisito\n\nO requisito deste projeto fica só no quadro do escritório.\n"
        files = {project_path(project_id, "requisito.md"): text}
        if project.specification is not None:
            spec = project.specification
            if self._has_forbidden(spec):
                self._telemetry.warning("codehost.specification_withheld", project_id=project_id)
                spec = "# A especificação deste projeto fica só no quadro do escritório.\n"
            files[project_path(project_id, "especificacao.yaml")] = spec
        try:
            if await self._host.branch_head(branch) is None:
                main = await self._host.branch_head(MAIN)
                if main is None:
                    raise CodeHostError("o ramo principal não existe")
                name = project_id.removeprefix("projeto-")
                await self._host.publish_branch(
                    branch,
                    main,
                    files,
                    f"docs: o requisito do projeto {name}\n\n"
                    "Aberto no quadro do escritório e publicado pelo publicador (ADR-0106).",
                )
        except CodeHostError as error:
            project.attempts += 1
            self._telemetry.warning(
                "codehost.project_failed",
                project_id=project_id,
                tries=project.attempts,
                error=str(error),
            )
            return
        project.created = True
        self._telemetry.info("codehost.project", project_id=project_id, branch=branch)

    def hand_lines(self, ticket_id: str) -> list[str]:
        """As mãos do pedido, para o corpo do PR e para o revisor."""
        return written(self.hands.get(ticket_id) or {}, self._dev_names)

    async def _on_tickets(self, batch: Sequence[tuple[str, Envelope]]) -> None:
        try:
            for _, envelope in batch:
                await self._on_ticket(envelope)
            self._save()
        except Exception as error:
            self.failure = error
            raise

    async def _on_ticket(self, envelope: Envelope) -> None:
        kind, data = str(envelope["type"]), cast(Mapping[str, Any], envelope["data"])
        self._seen(envelope)
        ticket_id = str(data.get("ticket_id"))
        if self._ticket(ticket_id).project is not None:
            count(self.works, kind, data)
        if kind == CREATED:
            self.tickets[ticket_id] = Ticket(
                int(data["number"]),
                str(data["title"]),
                str(data.get("description") or ""),
                str(data.get("acceptance") or ""),
                str(data["model"]) if data.get("model") else None,
                str(data["project"]) if data.get("project") else None,
                str(data["function"]) if data.get("function") else None,
                tuple(str(c) for c in cast(Sequence[Any], data.get("clearance") or ())),
            )
        elif kind == RETURNED:
            self.plans.pop(ticket_id, None)  # o plano refeito vai de novo ao quadro
            if ticket_id in self.open:
                self.open[ticket_id].gates = Gates()
                self.open[ticket_id].back = True
            if data.get("model") and ticket_id in self.tickets:
                self.tickets[ticket_id] = replace(self.tickets[ticket_id], model=str(data["model"]))
        elif kind == ESCALATED and ticket_id in self.open:
            self.open[ticket_id].back = True
        elif kind == PR_OPENED:
            self.open[ticket_id] = OpenPullRequest(
                int(data["pull_request"]),
                int(data["number"]),
                str(data["branch"]),
                str(data["head"]),
            )
        elif kind == PR_UPDATED and ticket_id in self.open:
            known = self.open[ticket_id]
            if data.get("head") and str(data["head"]) != known.head:
                known.head, known.gates = str(data["head"]), Gates()
                self.requeue_lost_reviews()
            known.ci = str(data.get("ci") or known.ci)
        elif kind == REVIEWED and ticket_id in self.open:
            gates = self.open[ticket_id].gates
            gates.reviewed, gates.graves = str(data["head"]), int(data["grave"])
        elif kind == APPROVED and ticket_id in self.open:
            self.open[ticket_id].gates.approved = str(data["head"])
        elif kind in (PR_MERGED, PR_CLOSED):
            self.open.pop(ticket_id, None)
        elif kind == ARCHIVED and data.get("pull_request"):
            await self._archive(
                ticket_id, int(data["number"]), int(data["pull_request"]), data.get("comment")
            )
        elif kind == DELIVERED and data.get("patch"):
            self.pending.pop(ticket_id, None)  # a entrega nova toma o lugar da que esperava
            if ticket_id in self.open:
                self.open[ticket_id].back = False
            await self._publish(envelope, ticket_id, data)

    async def _publish(
        self, cause: Envelope, ticket_id: str, data: Mapping[str, Any], attempts: int = 0
    ) -> None:
        number = int(data["number"])
        patch = cast(Mapping[str, Any], data["patch"])
        ticket = self.tickets.get(ticket_id, Ticket(number, f"pedido {number}", "", ""))
        if ticket.project is not None and ticket.function == DESIGN_FUNCTION:
            await self._design(cause, ticket_id, data, attempts)
            return
        text = self._deliveries.get(str(patch["ref"])).decode("utf-8")
        by = str(data["by"]) if data.get("by") else None
        name = None if by is None else self._dev_names.get(by) or by.capitalize()
        title = f"Pedido {number}{'' if name is None else f' · {name}'}: {ticket.title}"
        body = _body(ticket, by or "dev", name, patch, self.hand_lines(ticket_id))
        author = (
            None if by is None or name is None else CommitAuthor(name, f"{by}@campsverso.invalid")
        )
        reasons = [*self._review(text, None if ticket.project is None else ticket.clearance)]
        if self._has_forbidden(f"{title}\n{body}"):
            reasons.append("o título ou a descrição tem uma palavra da lista proibida")
        if reasons:
            self.refused.append(ticket_id)
            self._telemetry.warning(
                "codehost.refused", ticket_id=ticket_id, number=number, reasons=reasons
            )
            if ticket.project is not None:
                # Num projeto, o dev conserta sozinho; o motivo não repete a palavra proibida.
                why = "O publicador recusou a entrega:\n" + "\n".join(f"- {r}" for r in reasons)
                await self._send_back(ticket_id, "constituicao", why, cause)
            return
        dev = (by or "dev") if self._branch_by_dev else None
        known = self.open.get(ticket_id)
        # O pedido refeito segue no ramo do PR aberto, mesmo que outro dev o tenha pegado.
        branch = branch_of(number, self._branch_prefix, dev) if known is None else known.branch
        base = MAIN if ticket.project is None else project_branch(ticket.project)
        try:
            if base != MAIN and await self._host.branch_head(base) is None:
                raise CodeHostError(f"o ramo {base} ainda não existe")
            files = await self._files(str(patch["base"]), text)
            # Sem PR aberto, o pedido começa da base dele: um ramo velho com o mesmo nome (o do
            # primeiro PR de todos, fechado) não pode ser o pai, ou o PR mostra o que não é do dev.
            head = await self._host.publish_branch(
                branch,
                str(patch["base"]),
                files,
                _message(number, ticket.title),
                fresh=known is None,
                author=author,
                join_base=base != MAIN,
            )
            if known is not None:  # o pedido devolvido e refeito: o PR acompanha o ramo
                known.head, known.gates = head, Gates()
                await self._report(ticket_id, known.pull_request, "updated", {"head": head}, cause)
                self._queue_review(ticket_id, known.pull_request, head, str(patch["ref"]), by)
                await self._plan(ticket_id, ticket, str(patch["ref"]), files, cause)
                return
            pull = await self._host.open_pull_request(branch, title, body, base=base)
        except CodeHostError as error:
            self._wait(cause, ticket_id, data, attempts, error)
            return
        self._telemetry.info(
            "codehost.opened", ticket_id=ticket_id, number=number, pull_request=pull.number
        )
        opened = {"url": pull.url, "branch": pull.branch, "head": pull.head}
        await self._report(ticket_id, pull.number, "opened", opened, cause)
        self._queue_review(ticket_id, pull.number, pull.head, str(patch["ref"]), by)
        await self._plan(ticket_id, ticket, str(patch["ref"]), files, cause)

    def _wait(
        self,
        cause: Envelope,
        ticket_id: str,
        data: Mapping[str, Any],
        attempts: int,
        error: CodeHostError,
    ) -> None:
        """A entrega que o GitHub não recebeu espera a próxima volta do vigia, até o limite."""
        number, tries = int(data["number"]), attempts + 1
        if tries >= RETRY_LIMIT:
            self.refused.append(ticket_id)
            self._telemetry.error(
                "codehost.publish_gave_up", ticket_id=ticket_id, number=number, tries=tries
            )
            return
        self.pending[ticket_id] = {"cause": dict(cause), "data": dict(data), "attempts": tries}
        self._telemetry.warning(
            "codehost.publish_failed",
            ticket_id=ticket_id,
            number=number,
            tries=tries,
            error=str(error),
        )

    async def _design(
        self, cause: Envelope, ticket_id: str, data: Mapping[str, Any], attempts: int
    ) -> None:
        """O desenho entregue (o M38, ADR-0110): o publicador lê da entrega o arquivo do desenho do
        dev, o põe no ramo do projeto num commit, sem PR, como o requisito, e manda o texto ao
        kernel. O resto do patch fica de fora: o desenho não muda código. Sem o arquivo, grande
        demais ou com uma palavra da lista proibida (o repositório é público), volta ao dev."""
        number = int(data["number"])
        patch = cast(Mapping[str, Any], data["patch"])
        ticket = self.tickets[ticket_id]
        project_id = str(ticket.project)
        by = str(data.get("by") or "dev")
        name = self._dev_names.get(by) or by.capitalize()
        path = project_path(project_id, f"desenhos/{by}.md")
        files = await self._files(
            str(patch["base"]), self._deliveries.get(str(patch["ref"])).decode("utf-8")
        )
        text = (files.get(path) or "").strip()
        problem: str | None = None
        if not text:
            problem = f"a entrega não traz o arquivo {path}"
        elif len(text) > DESIGN_MAX:
            problem = f"o desenho tem {len(text)} caracteres; o limite é {DESIGN_MAX}"
        elif self._has_forbidden(text):
            problem = "o desenho tem uma palavra da lista proibida"
        if problem is not None:
            self._telemetry.warning("codehost.design_refused", ticket_id=ticket_id, problem=problem)
            await self._send_back(ticket_id, "desenho", f"O desenho não chegou: {problem}.", cause)
            return
        branch = project_branch(project_id)
        try:
            head = await self._host.branch_head(branch)
            if head is None:
                raise CodeHostError(f"o ramo {branch} ainda não existe")
            commit = await self._host.publish_branch(
                branch,
                head,
                {path: text + "\n"},
                f"docs: o desenho de {name} no projeto {project_id.removeprefix('projeto-')}\n\n"
                f"O pedido {number}, lido da entrega e publicado pelo publicador (ADR-0110).",
                author=CommitAuthor(name, f"{by}@campsverso.invalid"),
            )
        except CodeHostError as error:
            self._wait(cause, ticket_id, data, attempts, error)
            return
        await self._command(DESIGN, {"ticket_id": ticket_id, "text": text, "commit": commit}, cause)
        self._telemetry.info("codehost.design", ticket_id=ticket_id, number=number, commit=commit)

    async def _plan(
        self,
        ticket_id: str,
        ticket: Ticket,
        ref: str,
        files: Mapping[str, str | None],
        cause: Envelope,
    ) -> None:
        """O pedido do plano entregue (o M35, ADR-0106): o `plano.yaml` da entrega vai ao quadro,
        depois do PR, porque a aprovação se prende ao topo dele. Sem o arquivo, ou com um que não
        se lê, a entrega volta a quem planeja com o motivo; o plano que não confere, o kernel
        devolve."""
        if ticket.project is None or ticket.function != PLAN_FUNCTION:
            return
        if self.plans.get(ticket_id) == ref:
            return
        path = plan_path(ticket.project)
        text = files.get(path)
        problem: str | None = None
        plan: object = None
        if text is None:
            problem = f"a entrega não traz o arquivo {path}"
        elif self._plan_parse is None:
            self._telemetry.warning("codehost.plan_unread", ticket_id=ticket_id, path=path)
            return
        else:
            try:
                plan = self._plan_parse(text)
            except ValueError as error:
                problem = f"o {path} não se lê: {error}"
        self.plans[ticket_id] = ref
        if problem is not None:
            self._telemetry.warning("codehost.plan_refused", ticket_id=ticket_id, problem=problem)
            await self._send_back(
                ticket_id, "plano", f"O plano não chegou ao quadro: {problem}", cause
            )
            return
        await self._command(PLAN, {"ticket_id": ticket_id, "plan": plan}, cause)
        self._telemetry.info("codehost.plan", ticket_id=ticket_id, number=ticket.number)

    async def _send_back(
        self, ticket_id: str, why: str, comment: str, cause: Envelope | None = None
    ) -> None:
        """A entrega de um projeto que não integra volta ao dev (o M35): quem decide é o kernel."""
        text = comment if len(comment) <= COMMENT_MAX else comment[: COMMENT_MAX - 1] + "…"
        await self._command(SEND_BACK, {"ticket_id": ticket_id, "why": why, "comment": text}, cause)
        self._telemetry.info("codehost.sent_back", ticket_id=ticket_id, why=why)

    def _has_forbidden(self, text: str) -> bool:
        lowered = text.lower()
        return any(word in lowered for word in self._forbidden)

    # ------------------------------------------------------------------ o revisor

    def _queue_review(
        self, ticket_id: str, pull_request: int, head: str, ref: str, dev: str | None
    ) -> None:
        """Põe a entrega na fila do revisor; um topo novo do mesmo PR toma o lugar do antigo."""
        item = {"pull_request": pull_request, "head": head, "ref": ref, "dev": dev}
        self.published[ticket_id] = item
        if self._reviewer is None:
            return
        self._drop_reviews(pull_request)
        self.reviews.append({"ticket_id": ticket_id, **item})

    def requeue_lost_reviews(self) -> int:
        """O veredito que o kernel recusou por um topo trocado (o ensaio do M39, 24/dez): uma
        leitura atrasada do GitHub relatou o topo velho meio segundo depois do novo, e o veredito
        do topo novo chegou ao kernel com o velho no quadro. Num pedido de projeto, o PR cujo topo
        é o da última entrega, sem veredito desse topo e sem revisão na fila, volta à fila; a fita
        do revisor responde de graça o pedido já pago. Na subida e a cada topo novo relatado."""
        if self._reviewer is None:
            return 0
        queued = {int(r["pull_request"]) for r in (*self.reviews, *self.unreviewed)}
        again = 0
        for ticket_id, known in sorted(self.open.items()):
            item = self.published.get(ticket_id)
            if item is None or known.pull_request in queued or str(item["head"]) != known.head:
                continue
            ticket = self.tickets.get(ticket_id)
            if ticket is None or ticket.project is None or known.gates.reviewed == known.head:
                continue
            self.reviews.append({"ticket_id": ticket_id, **item})
            self._telemetry.info("codehost.review_again", pull_request=known.pull_request)
            again += 1
        if again:
            self._save()
        return again

    def _drop_reviews(self, pull_request: int) -> None:
        self.reviews = [r for r in self.reviews if r["pull_request"] != pull_request]
        self.unreviewed = [r for r in self.unreviewed if r["pull_request"] != pull_request]

    def dev_model(self, ticket_id: str, dev: object) -> str | None:
        """O modelo que escreveu a entrega: o da ficha, ou o padrão do dev que entregou."""
        return self._ticket(ticket_id).model or self._dev_models.get(str(dev))

    async def review_pending(self) -> int:
        """Revisa a fila, um PR por vez, e comenta cada revisão. Devolve quantas saíram da fila.

        Uma revisão que falha em todos os modelos sai da fila com um aviso: `make revisar PR=N` a
        roda de novo à mão. Uma que cai no meio volta da fila na próxima subida, e a fita do
        revisor responde de graça o pedido que já foi pago."""
        if self._reviewer is None:
            return 0
        done = 0
        for item in list(self.reviews):
            pull_request = int(item["pull_request"])
            ticket = self._ticket(str(item["ticket_id"]))
            try:
                diff = self._deliveries.get(str(item["ref"])).decode("utf-8")
            except FileNotFoundError, KeyError:
                diff = None
            result = None
            if diff is not None:
                given = ReviewInput(
                    ticket.number,
                    ticket.title,
                    ticket.description,
                    ticket.acceptance,
                    diff,
                    str(item["head"]),
                    self.dev_model(str(item["ticket_id"]), item.get("dev")),
                    tuple(self.hand_lines(str(item["ticket_id"]))),
                    ticket.clearance,
                    str(item["ticket_id"]),
                )
                result = await self._reviewer(given)
                if result is not None:
                    if ticket.project is not None and not result.replayed:
                        work = work_of(self.works, str(item["ticket_id"]))
                        work["review_usd"] += result.cost_usd or 0.0
                    await self._comment(pull_request, result, comment_body(result, given))
                    if ticket.project is not None:
                        await self._verdict(item, result)
            tries = int(item.get("tries") or 0) + 1
            again = result is None and diff is not None and ticket.project is not None
            if again and tries < REVIEW_TRIES and item in self.reviews:
                # Num projeto, o veredito é uma das quatro travas: a volta do vigia tenta de novo.
                self.reviews.remove(item)
                self.unreviewed.append({**item, "tries": tries})
                self._save()
                continue
            if result is None:
                self._telemetry.warning(
                    "codehost.review_failed",
                    pull_request=pull_request,
                    reason="sem a entrega" if diff is None else "nenhum modelo respondeu",
                )
            if item in self.reviews:  # um topo novo pode ter tomado o lugar durante a revisão
                self.reviews.remove(item)
            self._save()
            done += 1
        return done

    async def _verdict(self, item: Mapping[str, Any], review: Review) -> None:
        """O veredito no quadro (o M35, ADR-0106), preso ao commit que o revisor leu."""
        comment = for_the_dev(review.text, COMMENT_MAX)
        if self._has_forbidden(comment):
            comment = (
                "O revisor achou algo na entrega, e o texto dele não pode sair. Releia o diff."
            )
        data: dict[str, Any] = {
            "ticket_id": str(item["ticket_id"]),
            "pull_request": int(item["pull_request"]),
            "head": str(item["head"]),
            "grave": graves(review.text),
            "findings": len(findings_of(review.text)),
            "comment": comment,
            "model": review.model,
        }
        if review.verdict is not None:
            data["verdict"] = review.verdict
        await self._command(VERDICT, data, None)

    def _ticket(self, ticket_id: str) -> Ticket:
        known = self.tickets.get(ticket_id)
        if known is not None:
            return known
        return Ticket(0, ticket_id, "", "")

    async def _comment(self, pull_request: int, review: Review, body: str) -> None:
        facts = {
            "pull_request": pull_request,
            "model": review.model,
            "verdict": review.verdict,
            "findings": review.findings,
            "cost_usd": review.cost_usd,
            "replayed": review.replayed,
            "failed": [list(f) for f in review.failed],
        }
        if self._has_forbidden(body):
            self._telemetry.warning("codehost.review_withheld", **facts)
            return
        try:
            await self._host.comment(pull_request, body)
        except CodeHostError as error:
            self._telemetry.error("codehost.comment_failed", error=str(error), **facts)
            return
        self._telemetry.info("codehost.reviewed", **facts)

    async def _archive(
        self, ticket_id: str, number: int, pull_request: int, comment: object
    ) -> None:
        """O pedido arquivado no quadro: o PR fecha sem mesclar, com um comentário que diz por
        quê, e sai da vista do vigia e da fila do revisor. O kernel já o marcou como fechado: o
        relato do fechamento seria recusado."""
        self.open.pop(ticket_id, None)
        self._drop_reviews(pull_request)
        body = _closing_body(
            f"O pedido {number} foi arquivado",
            self._public(comment) or "O gerente arquivou o pedido no quadro do escritório.",
            " Arquivar não devolve o pedido ao dev (ADR-0093, emenda de 28/nov).",
        )
        self.closing[ticket_id] = {"pull_request": pull_request, "body": body, "attempts": 0}
        await self._close(ticket_id)

    def _public(self, comment: object) -> str:
        """Um comentário do quadro que pode ir a um PR, que é público; vazio quando não pode."""
        text = str(comment).strip() if isinstance(comment, str) else ""
        return "" if self._has_forbidden(text) else text

    async def _close(self, ticket_id: str) -> None:
        item = self.closing[ticket_id]
        pull_request = int(item["pull_request"])
        try:
            if not item.get("commented"):
                await self._host.comment(pull_request, str(item["body"]))
                item["commented"] = True
            await self._host.close_pull_request(pull_request)
        except CodeHostError as error:
            item["attempts"] = int(item.get("attempts") or 0) + 1
            if item["attempts"] >= RETRY_LIMIT:
                self.closing.pop(ticket_id)
                self._telemetry.error(
                    "codehost.close_gave_up", ticket_id=ticket_id, pull_request=pull_request
                )
            else:
                self._telemetry.warning(
                    "codehost.close_failed", pull_request=pull_request, error=str(error)
                )
            return
        self.closing.pop(ticket_id)
        self._telemetry.info("codehost.closed", ticket_id=ticket_id, pull_request=pull_request)

    async def retry_pending(self) -> int:
        """Tenta de novo os ramos de projeto e as entregas que o GitHub não recebeu, e os PRs dos
        pedidos arquivados que ele não fechou; devolve quantas saíram da espera."""
        waiting_branch = [
            k
            for k, p in sorted(self.projects.items())
            if not p.created and p.attempts < RETRY_LIMIT
        ]
        for project_id in waiting_branch:
            await self._open_branch(project_id)
        waiting_final = [
            k
            for k, p in sorted(self.projects.items())
            if p.ready is not None and p.pr_attempts < RETRY_LIMIT
        ]
        for project_id in waiting_final:
            await self._open_final(project_id)
        if waiting_branch or waiting_final or self.unreviewed:
            self.reviews += self.unreviewed
            self.unreviewed = []
            self._save()
        closing = sorted(self.closing)
        for ticket_id in closing:
            await self._close(ticket_id)
        closed = len(closing) - len(self.closing)
        if closing:
            self._save()
        if not self.pending:
            return closed
        waiting = sorted(self.pending.items())
        self.pending = {}
        for ticket_id, item in waiting:
            cause = cast(Envelope, item["cause"])
            data = cast(Mapping[str, Any], item["data"])
            await self._publish(cause, ticket_id, data, int(item.get("attempts") or 0))
        self._save()
        return closed + len(waiting) - len(self.pending)

    # ------------------------------------------------------------------ o vigia

    async def watch(self) -> int:
        """Uma volta do vigia: relata o que mudou em cada PR aberto. Devolve quantos relatos."""
        reports = 0
        for ticket_id, known in sorted(self.open.items()):
            try:
                now = await self._host.pull_request(known.pull_request)
            except CodeHostError as error:  # o GitHub fora do ar: a próxima volta tenta de novo
                self._telemetry.warning(
                    "codehost.watch_failed", pull_request=known.pull_request, error=str(error)
                )
                continue
            reports += await self._compare(ticket_id, known, now)
        for project_id, project in sorted(self.projects.items()):
            if project.pull_request is not None:
                reports += await self._watch_final(project_id, project.pull_request)
        if reports:
            self._save()
        return reports

    async def _watch_final(self, project_id: str, number: int) -> int:
        """O PR final: só interessa quando o proprietário o mescla, ou o fecha."""
        try:
            now = await self._host.pull_request(number)
        except CodeHostError as error:
            self._telemetry.warning("codehost.watch_failed", pull_request=number, error=str(error))
            return 0
        if now.state == "open":
            return 0
        return await self._project_report(project_id, number, now.state)

    # ------------------------------------------------------------------ a integração

    async def integrate(self) -> int:
        """Mescla no ramo do projeto cada entrega que passou pelas quatro travas (o M35, ADR-0106).
        Devolve quantas entraram. O `main` não passa por aqui: a base é conferida no GitHub, e a
        porta recusa qualquer uma que não seja `projeto/*`."""
        merged = 0
        for ticket_id, known in sorted(self.open.items()):
            ticket = self._ticket(ticket_id)
            # A entrega refeita que o GitHub ainda não recebeu: o topo de lá é o de antes.
            if ticket.project is None or ticket_id in self.pending:
                continue
            if known.gates.missing(known.head, known.ci, ticket.function):
                continue
            merged += await self._integrate(
                ticket_id, ticket, known, project_branch(ticket.project)
            )
        return merged

    async def _integrate(
        self, ticket_id: str, ticket: Ticket, known: OpenPullRequest, base: str
    ) -> int:
        number = known.pull_request
        try:
            now = await self._host.pull_request(number)
            if now.state != "open" or now.head != known.head or now.ci != "success":
                return 0  # mudou desde a última volta: o vigia relata
            if now.base != base or not mergeable(now.base):
                raise CodeHostError(f"o PR #{number} vai ao {now.base}, e não ao {base}")
            message = (
                f"Pedido {ticket.number}: {ticket.title} (#{number})\n\n"
                "Integrado pelo publicador do escritório com as quatro travas: o CI, a "
                "constituição, o revisor e o aceite (ADR-0106)."
            )
            commit = await self._host.merge_pull_request(number, known.head, message)
        except MergeConflictError as error:
            known.gates.conflicts += 1
            self._telemetry.warning(
                "codehost.merge_conflict",
                pull_request=number,
                tries=known.gates.conflicts,
                error=str(error),
            )
            if known.gates.conflicts >= CONFLICT_TRIES:
                known.gates = Gates()
                await self._send_back(
                    ticket_id,
                    "conflito",
                    f"O ramo `{base}` andou, e a entrega conflita com ele. O espaço já sai da "
                    "ponta nova: refaça a mudança sobre ela e entregue de novo.",
                )
            self._save()
            return 0
        except CodeHostError as error:  # a próxima volta tenta de novo
            self._telemetry.warning("codehost.merge_failed", pull_request=number, error=str(error))
            return 0
        self._telemetry.info(
            "codehost.integrated", ticket_id=ticket_id, pull_request=number, branch=base
        )
        await self._report(ticket_id, number, "merged", {"merge_commit": commit})
        self._save()
        return 1

    # ------------------------------------------------------------------ o CI vermelho

    async def settle_ci(self) -> int:
        """A entrega de projeto com o CI vermelho (ADR-0112): roda de novo, uma vez, o que pode ter
        caído sem defeito, e devolve o resto a quem fez, com o fim do erro. Devolve quantas
        voltaram. O estado sai do GitHub na hora: o do quadro pode ser o do topo de antes."""
        returned = 0
        for ticket_id, known in sorted(self.open.items()):
            if known.ci != "failure" or known.back or known.ci_told == known.head:
                continue
            if self._ticket(ticket_id).project is None or ticket_id in self.pending:
                continue
            try:
                returned += await self._settle_ci(ticket_id, known)
            except CodeHostError as error:  # a próxima volta tenta de novo
                self._telemetry.warning(
                    "codehost.ci_unread", pull_request=known.pull_request, error=str(error)
                )
            self._save()
        return returned

    async def _settle_ci(self, ticket_id: str, known: OpenPullRequest) -> int:
        number, head = known.pull_request, known.head
        now = await self._host.pull_request(number)
        if now.state != "open" or now.head != head or now.ci != "failure":
            return 0  # mudou desde a última volta: o vigia relata
        failures = await self._host.failed_checks(head)
        if not failures or known.head != head or known.back:
            return 0  # uma entrega nova, ou a devolução do gerente, chegou no meio
        names = [f.name for f in failures]
        again = known.rerun is not None and known.rerun.head == head
        if known.rerun is not None and again:
            known.rerun.rounds += 1
            if known.rerun.waiting(failures):
                return 0
        elif ci.worth_rerun(failures):
            try:
                await self._host.rerun_ci(head)
            except CodeHostError as error:  # sem a permissão no App, a entrega volta direto
                self._telemetry.warning("codehost.rerun_refused", pr=number, error=str(error))
            else:
                known.rerun = ci.Rerun(head, sorted(f.id for f in failures))
                self._telemetry.info("codehost.ci_again", pull_request=number, failed=names)
                return 0
        text = ci.comment(failures, COMMENT_MAX, again=again)
        if self._has_forbidden(text):
            text = ci.comment([replace(f, text="") for f in failures], COMMENT_MAX, again=again)
        known.ci_told = head
        self._telemetry.warning("codehost.ci_failed", pull_request=number, failed=names)
        await self._send_back(ticket_id, ci.WHY, text)
        return 1

    async def _compare(self, ticket_id: str, known: OpenPullRequest, now: PullRequest) -> int:
        if now.state == "merged":
            # Num projeto, a ponta nova do ramo vai junto, também quando foi o humano que mesclou.
            mine = self._ticket(ticket_id).project is not None and now.merge_commit is not None
            extra = {"merge_commit": str(now.merge_commit)} if mine else None
            return await self._report(ticket_id, known.pull_request, "merged", extra)
        if now.state == "closed":
            return await self._report(ticket_id, known.pull_request, "closed")
        changed: dict[str, str] = {}
        if now.head != known.head:
            changed["head"] = now.head
        if now.ci is not None and now.ci != known.ci:
            changed["ci"] = now.ci
        if not changed:
            return 0
        return await self._report(ticket_id, known.pull_request, "updated", changed)

    async def _report(
        self,
        ticket_id: str,
        pull_request: int,
        state: str,
        extra: Mapping[str, str] | None = None,
        cause: Envelope | None = None,
    ) -> int:
        extra = extra or {}
        data: dict[str, Any] = {
            "ticket_id": ticket_id,
            "pull_request": pull_request,
            "state": state,
            **extra,
        }
        mark = [pull_request, state, extra.get("head"), extra.get("ci")]
        if self.sent.get(ticket_id) == mark:
            return 0  # o mesmo relato, de novo: o kernel já o tem, ou já o recusou
        self.sent[ticket_id] = mark
        await self._command(REPORT, data, cause)
        self._telemetry.info("codehost.report", **{k: v for k, v in data.items() if k != "url"})
        return 1

    async def _command(self, kind: str, data: Mapping[str, Any], cause: Envelope | None) -> None:
        """Um comando ao kernel, como qualquer controlador (princípio 2)."""
        info = CONTRACT_TYPES[kind]
        envelope: dict[str, Any] = {
            "specversion": "1.0",
            "id": self._ids.new_id(),
            "source": f"/codehost/{self._worldid}",
            "type": kind,
            "time": self._clock.now().isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "datacontenttype": "application/json",
            "dataschema": info.dataschema,
            "worldid": self._worldid,
            "cartridge": self._cartridge,
            "seq": self._seq,
            "actor": ACTOR,
            "provenance": "simulated",
            "visibility": info.visibility,
            "data": data,
        }
        if cause is not None:
            envelope["causationid"] = cause["id"]
        self._seq += 1
        await self._bus.publish(subject(kind, self._worldid), envelope)


def _closing_body(title: str, why: str, after: str = "") -> str:
    """O comentário de um PR que o publicador fecha, porque o quadro o arquivou."""
    note = f"<sub>O PR fecha sem mesclar, e o ramo fica como registro.{after}</sub>"
    return "\n".join([f"### {title}", "", why, "", "---", "", note])


def _message(number: int, title: str) -> str:
    return (
        f"feat: o pedido {number} do escritório\n\n{title}\n\n"
        "Entregue pelo dev do escritório na oficina e publicado pelo publicador (ADR-0083)."
    )


def _body(
    ticket: Ticket,
    by: str,
    dev_name: str | None,
    patch: Mapping[str, Any],
    hands: Sequence[str] = (),
) -> str:
    files = [str(f) for f in cast(list[Any], patch.get("files") or [])]
    lines = [f"**Pedido {ticket.number}: {ticket.title}**", ""]
    if ticket.description:
        lines += [ticket.description, ""]
    if ticket.acceptance:
        lines += [f"**Aceite:** {ticket.acceptance}", ""]
    if hands:  # as decisões do gerente no meio do pedido (ADR-0100, decisão 6)
        lines += ["**As dúvidas no caminho**", "", *hands, ""]
    lines += [
        "---",
        "",
        (
            f"Entregue pelo dev do escritório (`{by}`) na oficina"
            if dev_name is None
            else f"Entregue por {dev_name} (`{by}`), dev do escritório, na oficina"
        )
        + f", sobre `{str(patch['base'])[:8]}`: "
        f"{len(files)} arquivo(s), +{patch['added']} -{patch['removed']}.",
        "",
        *[f"- `{name}`" for name in files[:50]],
        *([f"- e mais {len(files) - 50}"] if len(files) > 50 else []),
        "",
        "Aberto pelo publicador do escritório (ADR-0083). Mesclar aceita o pedido no quadro; "
        "fechar sem mesclar o devolve ao dev.",
    ]
    if ticket.project is not None:  # o M35: a base é o ramo do projeto
        lines[-1] = (
            f"Aberto pelo publicador do escritório (ADR-0106), contra o ramo do projeto, "
            f"`{project_branch(ticket.project)}`. Nada aqui vai ao `main`: o projeto chega lá num "
            "PR só, que o proprietário mescla."
        )
    return "\n".join(lines)
