"""O nível de autonomia de cada projeto no `make medida` (o M38, ADR-0109), sem modelo.

Os níveis são os do plano macro da v0.5 (ADR-0101):

- **N3:** o gerente levou o plano ao telefone do proprietário, e ninguém mexeu no trabalho;
- **N2:** o proprietário aprovou o plano na tela, e a integração foi sozinha;
- **N1:** nós mexemos no código, no ramo ou num pedido.

Uma intervenção é tudo o que o humano faz fora do telefone, da aprovação do plano e do clique da
promoção. As que aparecem nos fatos saem daqui sozinhas: o que o gerente fez num pedido com o humano
no assento dele, um commit no ramo de um pedido que não veio de uma entrega, um PR mesclado à mão,
uma mão respondida na tela e um teto trocado. As de fora do mundo, como um conserto no `main`, um
serviço reiniciado ou um commit direto no ramo do projeto, ninguém vê nos fatos: vão numa lista
escrita na hora, o `docs/arena/intervencoes.yaml`.

As que mexem no trabalho levam ao N1; as outras (a mão na tela, a pausa e o teto) só são contadas.
A posse do gerente e o projeto valem do começo do arquivo, mesmo com `--de`.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, cast

import yaml

from campsverso_tools.limits_report import when

OFFICE = "campsverso.office."
POSSESSED = "campsverso.avatar.possessed.v1"
LEFT = "campsverso.avatar.released.v1"
LIMITS = "campsverso.ops.budget.limits_changed.v1"
LLM = "campsverso.llm.call.completed.v1"
PLAN_FUNCTION = "planejar"
DESIGN_FUNCTION = "desenhar"  # o kernel aceita o desenho sozinho, em nome do gerente (o M38)
# O que o gerente faz num pedido e, com o humano no assento dele, é uma intervenção.
BY_HAND = {
    "ticket.approved.v1": "aceitou",
    "ticket.accepted.v1": "aceitou",
    "ticket.returned.v1": "devolveu",
    "ticket.returned.v2": "devolveu",
    "ticket.archived.v1": "arquivou",
    "ticket.released.v1": "soltou",
    "ticket.split.v1": "dividiu",
}


@dataclass(frozen=True)
class Intervention:
    when: str  # AAAA-MM-DD HH:MM
    what: str
    lowers: bool  # mexeu no trabalho: leva o projeto ao N1
    why: str = ""
    tick: int | None = None


@dataclass
class Project:
    title: str = ""
    state: str = "na abertura"
    approvals: list[str] = field(default_factory=list[str])  # por onde veio cada aprovação do plano
    rounds: int = 0
    tickets: int = 0
    returns: int = 0  # o que voltou sozinho: o revisor, o conflito, a constituição e o plano
    cost: float = 0.0
    budget: float | None = None
    first: datetime | None = None
    last: datetime | None = None
    interventions: list[Intervention] = field(default_factory=list[Intervention])
    days: set[str] = field(default_factory=set[str])

    @property
    def level(self) -> str | None:
        """O nível até aqui; None antes do primeiro plano aprovado."""
        if any(i.lowers for i in self.interventions):
            return "N1"
        if not self.approvals:
            return None
        return "N3" if set(self.approvals) == {"telefone"} else "N2"


@dataclass
class _Delivery:
    project: str
    number: int
    plan: bool
    design: bool = False
    pulled: bool = False  # teve PR: o aceite é o `ticket.approved`
    approved: bool = False
    fresh: bool = False  # entregou, e o commit da entrega ainda não apareceu no ramo
    heads: set[str] = field(default_factory=set[str])  # os topos já vistos no ramo


class Projects:
    """Os projetos do arquivo, fato a fato, na ordem."""

    def __init__(self) -> None:
        self.found: dict[str, Project] = {}
        self._tickets: dict[str, _Delivery] = {}
        self._held: set[str] = set()  # os avatares com um humano no assento

    def add(self, envelope: Mapping[str, Any]) -> None:
        kind = str(envelope.get("type"))
        data = cast(Mapping[str, Any], envelope.get("data") or {})
        if kind in (POSSESSED, LEFT):
            controller = cast(Mapping[str, Any], data.get("controller") or {})
            change = self._held.add if controller.get("type") == "human" else self._held.discard
            change(str(data.get("avatar_id")))
            return
        if kind == LIMITS:
            self._limits(envelope, data)
            return
        if kind != LLM and not kind.startswith(OFFICE):
            return
        ticket = self._tickets.get(str(data.get("ticket_id")))
        name = data.get("project_id") or data.get("project") or (ticket and ticket.project)
        if not isinstance(name, str) or not name:
            return
        project = self.found.setdefault(name, Project())
        date, _ = when(envelope)
        project.days.add(date)
        if kind == LLM:
            project.cost += float(data.get("cost_usd") or 0) if data.get("charged") else 0.0
            return
        simtime = envelope.get("simtime")
        if simtime:
            project.last = datetime.fromisoformat(str(simtime))
            project.first = project.first or project.last
        fact = kind.removeprefix(OFFICE)
        if fact.startswith("project."):
            self._project(project, fact, envelope, data)
        elif fact == "ticket.created.v1":
            plan = data.get("function") == PLAN_FUNCTION
            design = data.get("function") == DESIGN_FUNCTION
            number = int(data["number"])
            self._tickets[str(data["ticket_id"])] = _Delivery(name, number, plan, design)
            project.tickets += not plan
        elif ticket is not None:
            self._ticket(project, ticket, fact, envelope, data)

    # ------------------------------------------------------------------ cada tipo de fato

    def _note(
        self, project: Project, envelope: Mapping[str, Any], what: str, *, lowers: bool
    ) -> None:
        tick = envelope.get("tick")
        at = " ".join(when(envelope))
        project.interventions.append(
            Intervention(at, what, lowers, tick=None if tick is None else int(tick))
        )

    def _project(
        self, project: Project, fact: str, envelope: Mapping[str, Any], data: Mapping[str, Any]
    ) -> None:
        project.title = str(data.get("title") or project.title)
        if fact == "project.opened.v1":
            project.state, project.budget = "planejando", float(data["budget_usd"])
        elif fact == "project.planned.v1":
            project.state = "em andamento"
            project.approvals.append(str(data["via"]))
        elif fact == "project.adjusted.v1":
            project.state, project.rounds = "planejando", project.rounds + 1
        elif fact == "project.homologated.v1":
            project.state = "homologado"
        elif fact == "project.promoted.v1":
            project.state = "promovido"
        elif fact == "project.archived.v1":
            project.state = "arquivado"
            # Arquivar o projeto arquiva os pedidos dele: é o fim, e não uma mexida em cada um.
            tick = envelope.get("tick")
            project.interventions = [
                i
                for i in project.interventions
                if not (i.tick is not None and i.tick == tick and "arquivou" in i.what)
            ]

    def _ticket(
        self,
        project: Project,
        ticket: _Delivery,
        fact: str,
        envelope: Mapping[str, Any],
        data: Mapping[str, Any],
    ) -> None:
        about = f"o pedido {ticket.number}"
        ours = str(data.get("by")) in self._held
        if fact == "ticket.delivered.v1":
            ticket.fresh = True
        elif fact in ("ticket.pr_opened.v1", "ticket.pr_updated.v1"):
            ticket.pulled = True
            head = data.get("head")
            # O vigia às vezes relata de novo um topo velho: só um topo novo é um commit.
            if isinstance(head, str) and head not in ticket.heads:
                ticket.heads.add(head)
                if not ticket.fresh:
                    what = f"um commit no ramo d{about}, sem uma entrega do dev"
                    self._note(project, envelope, what, lowers=True)
                ticket.fresh, ticket.approved = False, False
        elif fact == "ticket.pr_merged.v1":
            if not ticket.approved and not ticket.plan:
                what = f"mesclou à mão o PR d{about}"
                self._note(project, envelope, what, lowers=True)
        elif fact == "session.pause_requested.v1":
            if ours and data.get("via") == "tela":
                self._note(project, envelope, f"pausou {about} na tela", lowers=False)
        elif fact == "hand.answered.v1":
            if ours and data.get("channel") != "phone":
                what = f"respondeu na tela a mão d{about}"
                self._note(project, envelope, what, lowers=False)
        elif fact in BY_HAND:
            if fact.startswith("ticket.returned"):
                ticket.fresh = False
                if data.get("via"):  # voltou sozinho
                    project.returns += 1
                    return
            if fact == "ticket.approved.v1":
                ticket.approved = True
            # O plano é do proprietário (o N2); com PR, o aceite já foi o `ticket.approved`.
            if ticket.plan or (fact == "ticket.accepted.v1" and ticket.pulled):
                return
            if ticket.design and BY_HAND[fact] == "aceitou":
                return
            if ours:
                self._note(project, envelope, f"{BY_HAND[fact]} {about}", lowers=True)

    def _limits(self, envelope: Mapping[str, Any], data: Mapping[str, Any]) -> None:
        for name, value in cast(Mapping[str, Any], data.get("projects") or {}).items():
            project = self.found.get(name)
            if project is None or project.budget is None or float(value) == project.budget:
                continue  # antes do teto do proprietário vale o da abertura
            what = f"trocou o teto de {_usd(project.budget)} para {_usd(float(value))}"
            self._note(project, envelope, what, lowers=False)
            project.budget = float(value)

    # ------------------------------------------------------------------ a lista escrita à mão

    def by_hand(self, entries: Sequence[tuple[str, Intervention]]) -> None:
        """As da lista, no projeto delas. Um projeto que este mundo não tem fica de fora."""
        for name, intervention in entries:
            if (project := self.found.get(name)) is not None:
                project.interventions.append(intervention)

    def inside(self, since: str | None, until: str | None) -> dict[str, Project]:
        """Os projetos com algum fato no período, inteiros."""
        return {
            name: project
            for name, project in sorted(self.found.items())
            if any(not ((since and d < since) or (until and d > until)) for d in project.days)
        }


def read_interventions(path: Path) -> list[tuple[str, Intervention]]:
    """A lista escrita à mão, de forma estrita: uma intervenção mal escrita não some da conta."""
    document: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    if document is None:
        return []
    if not isinstance(document, list):
        raise ValueError(f"{path.name}: pede uma lista de intervenções")
    found: list[tuple[str, Intervention]] = []
    for order, raw in enumerate(cast(list[Any], document), start=1):
        entry = cast(dict[str, Any], raw) if isinstance(raw, dict) else {}
        if set(entry) != {"projeto", "quando", "o_que", "por_que", "mexeu_no_trabalho"}:
            raise ValueError(
                f"{path.name}: a {order}ª pede projeto, quando, o_que, por_que e mexeu_no_trabalho"
            )
        try:
            at = datetime.strptime(str(entry["quando"]), "%Y-%m-%d %H:%M")
        except ValueError:
            raise ValueError(f"{path.name}: a {order}ª pede quando como AAAA-MM-DD HH:MM") from None
        if not isinstance(entry["mexeu_no_trabalho"], bool):
            raise ValueError(f"{path.name}: na {order}ª, mexeu_no_trabalho é true ou false")
        name = "projeto-" + str(entry["projeto"]).removeprefix("projeto-")
        intervention = Intervention(
            at.strftime("%Y-%m-%d %H:%M"),
            str(entry["o_que"]),
            entry["mexeu_no_trabalho"],
            str(entry["por_que"]),
        )
        found.append((name, intervention))
    return found


def _usd(value: float) -> str:
    return f"US$ {value:.2f}".replace(".", ",")


def _time(project: Project) -> str:
    if project.first is None or project.last is None:
        return "—"
    hours = int((project.last - project.first).total_seconds() // 3600)
    return f"{hours // 24} d {hours % 24} h" if hours >= 24 else f"{hours} h"


def render_projects(projects: Mapping[str, Project]) -> list[str]:
    """A tabela dos projetos e a lista das intervenções; nada num mundo sem projeto."""
    if not projects:
        return []
    lines = [
        "## Por projeto",
        "",
        "| Projeto | Nível | Onde está | O plano, por | Pedidos | Ajustes | Voltaram sozinhos"
        " | Intervenções | Custo | Teto | Tempo |",
        "|---|---|---|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for name, p in projects.items():
        level = p.level or "—"
        if p.level is not None and p.state != "promovido":
            level += " até aqui"
        lines.append(
            f"| {name.removeprefix('projeto-')} | {level} | {p.state}"
            f" | {', '.join(p.approvals) or '—'} | {p.tickets} | {p.rounds} | {p.returns}"
            f" | {len(p.interventions)} | {_usd(p.cost)}"
            f" | {'—' if p.budget is None else _usd(p.budget)} | {_time(p)} |"
        )
    lines.append("")
    for name, p in projects.items():
        if not p.interventions:
            continue
        lines += [
            f"### As intervenções em {name.removeprefix('projeto-')}",
            "",
            "| Quando | O quê | Mexeu no trabalho | Por quê |",
            "|---|---|---|---|",
        ]
        lines += [
            f"| {i.when} | {_cell(i.what)} | {'sim' if i.lowers else 'não'}"
            f" | {_cell(i.why) or 'dos fatos'} |"
            for i in sorted(p.interventions, key=lambda i: i.when)
        ]
        lines.append("")
    return lines


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "/")
