"""A integração no ramo do projeto (o M35, ADR-0106): o que o publicador e a homologação relatam, e
o que o kernel decide com isso.

Uma entrega de um pedido de projeto entra no ramo dele por quatro travas, sem o humano: o CI verde,
a constituição, o revisor de outra família sem achado grave e o aceite do pedido. O kernel guarda as
duas últimas no pedido, presas ao commit do topo: um commit novo as desfaz. Quem confere as quatro e
mescla é o publicador, e só em `projeto/*`.

- **O veredito** (`pull_request.review`): fica no pedido. Um achado grave devolve a entrega ao dev
  que a fez, com o comentário do revisor. No pedido do plano, o revisor só comenta: quem decide é o
  proprietário, ao aprovar o plano.
- **A entrega que não integra** (`delivery.send_back`): o ramo do projeto andou e conflita, a
  constituição a recusou ou o plano não se lê. Volta ao dev do mesmo jeito.
- **A conta das voltas** é uma só (`send_back`, em `projects.py`, com o `project.auto_returns_max`
  do `office.yaml`). Passou dela, o pedido fica entregue, marcado para o gerente (`escalado`); a
  devolução dele no quadro zera a conta.
- **A homologação** (`project.homologate`): passou na ponta do ramo. Com todos os pedidos aceitos, o
  projeto fica homologado, e o publicador abre o PR final.
  A ponta que falhou pode ser julgada de novo (o gabarito estava errado, a ADR-0112); se passar, o
  pedido de conserto dela sai do quadro sozinho.
- **A homologação que falha** (`homologation.fail`): o ramo fica marcado, e nasce um pedido de
  conserto, com o que falhou, na mesma conta das voltas (`project.auto_returns_max`): a entrega que
  entrou por último já está no ramo, e não há como devolvê-la. Passou da conta, o projeto espera o
  proprietário, que pede ajustes ou o arquiva.
- **O PR final** (`project.report`): aberto, mesclado pelo proprietário (a promoção) ou fechado.
"""

from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    CommandContext,
    EntityView,
    Rejection,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    ACCEPTED,
    ARCHIVED,
    DELIVERED,
    HOMOLOGATED,
    PLAN_FUNCTION,
    PLAN_PROFILE,
    PLANNING,
    PR_OPEN,
    PROJECT_WORKING,
    PROMOTED,
    RUNNING,
    archive,
    manager,
    spawn_ticket,
    ticket,
    tickets,
)
from campsverso_office_sim.config import section
from campsverso_office_sim.projects import count, project, returns_allowed, send_back

REVIEW = "campsverso.cmd.office.pull_request.review.v1"
SEND_BACK = "campsverso.cmd.office.delivery.send_back.v1"
HOMOLOGATE = "campsverso.cmd.office.project.homologate.v1"
HOMOLOGATION_FAIL = "campsverso.cmd.office.homologation.fail.v1"
PROJECT_REPORT = "campsverso.cmd.office.project.report.v1"
# O que a ponta nova, ou a homologação que passa, desfaz no projeto.
HOMOLOGATION_CLEARED: dict[str, Any] = {"falhou_topo": None, "falhou_texto": None}
REVIEWER = "revisor"  # por onde a entrega voltou, quando foi o achado grave


def _delivery(view: WorldView, target: object) -> EntityView | Rejection:
    """O pedido de projeto entregue de que o comando fala."""
    found = ticket(view, target)
    if isinstance(found, Rejection):
        return found
    number = found.attributes["numero"]
    if found.attributes.get("projeto") is None:
        return Rejection("not_project", f"o pedido {number} não é de um projeto")
    if found.attributes.get("estado") != DELIVERED:
        return Rejection("wrong_state", f"o pedido {number} não está entregue")
    return found


@dataclass(frozen=True)
class ReviewReport:
    """`cmd.office.pull_request.review.v1`: o veredito do revisor, preso ao commit que ele leu."""

    type: str = REVIEW

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        data = ctx.data
        found = _delivery(ctx.view, data.get("ticket_id"))
        if isinstance(found, Rejection):
            return found
        pr, head, number = int(data["pull_request"]), str(data["head"]), count(found, "numero")
        if found.attributes.get("pr") != pr or found.attributes.get("pr_estado") != PR_OPEN:
            return Rejection("other_pr", f"o pedido {number} não está no PR #{pr}, aberto")
        if found.attributes.get("pr_topo") != head:
            return Rejection("stale_head", f"o PR #{pr} já tem outro commit no topo")
        grave = int(data["grave"])
        visible: dict[str, Any] = {
            "revisao_topo": head,
            "revisao_graves": grave,
            "revisao_texto": str(data["comment"]) if int(data["findings"]) else None,
        }
        event: dict[str, Any] = {
            "ticket_id": found.entity_id,
            "number": number,
            "pull_request": pr,
            "head": head,
            "grave": grave,
            "findings": int(data["findings"]),
            "model": str(data["model"]),
        }
        if data.get("verdict"):
            event["verdict"] = visible["revisao_veredito"] = str(data["verdict"])
        ops.set_attributes(found.entity_id, visible=visible)
        ops.emit("campsverso.office.ticket.pr_reviewed.v1", event)
        if grave > 0 and found.attributes.get("funcao") != PLAN_FUNCTION:
            send_back(ctx.view, found, REVIEWER, str(data["comment"]), ops)
        return None


@dataclass(frozen=True)
class SendBack:
    """`cmd.office.delivery.send_back.v1`: a entrega que o publicador não pôde integrar."""

    type: str = SEND_BACK

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        found = _delivery(ctx.view, ctx.data.get("ticket_id"))
        if isinstance(found, Rejection):
            return found
        send_back(ctx.view, found, str(ctx.data["why"]), str(ctx.data["comment"]), ops)
        return None


def integrated(
    view: WorldView, found: EntityView, pr: int, merge_commit: str | None, ops: WorldOps
) -> None:
    """A entrega entrou no ramo do projeto: a ponta nova espera a homologação."""
    owner = project(view, found.attributes.get("projeto"))
    if isinstance(owner, Rejection):
        return
    visible: dict[str, Any] = {
        "topo": merge_commit,
        "homologado_topo": None,
        "ultimo_pedido": count(found, "numero"),
        **HOMOLOGATION_CLEARED,
    }
    if owner.attributes.get("estado") == HOMOLOGATED:
        visible["estado"] = RUNNING
    ops.set_attributes(owner.entity_id, visible=visible)
    event: dict[str, Any] = {
        "project_id": owner.entity_id,
        "ticket_id": found.entity_id,
        "number": count(found, "numero"),
        "pull_request": pr,
    }
    if merge_commit is not None:
        event["head"] = merge_commit
    ops.emit("campsverso.office.project.integrated.v1", event)


@dataclass(frozen=True)
class Homologate:
    """`cmd.office.project.homologate.v1`: a ponta do ramo passou na homologação."""

    type: str = HOMOLOGATE

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        found = project(ctx.view, ctx.data.get("project_id"))
        if isinstance(found, Rejection):
            return found
        state, head = found.attributes.get("estado"), str(ctx.data["head"])
        if state not in PROJECT_WORKING:
            return Rejection("wrong_state", f"o projeto está {state}")
        if found.attributes.get("topo") != head:
            return Rejection("stale_head", "a ponta do ramo do projeto já é outra")
        if state == HOMOLOGATED and found.attributes.get("homologado_topo") == head:
            return Rejection("already_homologated", "esta ponta já foi homologada")
        mine = [t for t in tickets(ctx.view) if t.attributes.get("projeto") == found.entity_id]
        pending = [t for t in mine if t.attributes.get("estado") not in (ACCEPTED, ARCHIVED)]
        repairs = [t for t in pending if t.attributes.get("conserta_topo") == head]
        complete = state != PLANNING and len(pending) == len(repairs)
        visible: dict[str, Any] = {
            "homologado_topo": head,
            "falhas": None,
            **HOMOLOGATION_CLEARED,
        }
        if complete:
            visible["estado"] = HOMOLOGATED
        ops.set_attributes(found.entity_id, visible=visible)
        ops.emit(
            "campsverso.office.project.homologated.v1",
            {"project_id": found.entity_id, "head": head, "complete": complete},
        )
        for repair in repairs:
            why = "A mesma ponta passou na homologação: não há o que consertar."
            archive(ctx.view, repair, why, manager(ctx.view), ops)
        return None


def _what_broke(found: EntityView, last: EntityView | None, report: str) -> str:
    after = "" if last is None else f" depois do pedido {count(last, 'numero')}"
    return (
        f"O ramo {found.attributes['ramo']} não passou na homologação{after}: a pilha sobe com "
        f"o mundo de demonstração, e os testes da tela rodam contra ela.\n\n{report}"
    )


def _repair(
    view: WorldView,
    found: EntityView,
    last: EntityView | None,
    report: str,
    ops: WorldOps,
    *,
    planned: bool = False,
) -> int:
    """O pedido de conserto, para quem tem a função do que entrou por último."""
    board = found.container_id
    assert board is not None  # o projeto mora no quadro
    after = "" if last is None else f" depois do pedido {count(last, 'numero')}"
    function = None if last is None else last.attributes.get("funcao")
    fields = {
        "title": f"Conserto: a homologação falhou{after}",
        "description": _what_broke(found, last, report),
        "acceptance": (
            "A causa está consertada, com um teste que a pega, e os testes da tela do escritório "
            "passam."
        ),
        "size": str(section(view, "project")["repair_size"]),
        "profile": PLAN_PROFILE if planned else None,
    }
    return spawn_ticket(
        ops,
        board,
        str(found.attributes["autor"]),
        fields,
        project=found.entity_id,
        function="programar" if function in (None, PLAN_FUNCTION) else str(function),
        repairs=str(found.attributes["topo"]),
    )


@dataclass(frozen=True)
class FailHomologation:
    """`cmd.office.homologation.fail.v1`: a ponta do ramo falhou na homologação. A mesma ponta,
    julgada de novo (ADR-0112), troca o motivo e não conta outra falha: o conserto que está no
    quadro fica com o texto novo, e só nasce outro se ele já saiu de lá."""

    type: str = HOMOLOGATION_FAIL

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        found = project(ctx.view, ctx.data.get("project_id"))
        if isinstance(found, Rejection):
            return found
        state, head = found.attributes.get("estado"), str(ctx.data["head"])
        if state not in (RUNNING, HOMOLOGATED):
            return Rejection("wrong_state", f"o projeto está {state}")
        if found.attributes.get("topo") != head:
            return Rejection("stale_head", "a ponta do ramo do projeto já é outra")
        again = found.attributes.get("falhou_topo") == head
        report, failures = str(ctx.data["report"]), count(found, "falhas") + (0 if again else 1)
        mine = [t for t in tickets(ctx.view) if t.attributes.get("projeto") == found.entity_id]
        number = count(found, "ultimo_pedido")
        last = next((t for t in mine if count(t, "numero") == number), None)
        visible: dict[str, Any] = {
            "estado": RUNNING,
            "homologado_topo": None,
            "falhou_topo": head,
            "falhou_texto": report,
            "falhas": failures,
        }
        event: dict[str, Any] = {
            "project_id": found.entity_id,
            "head": head,
            "report": report,
            "failures": failures,
        }
        if last is not None:
            event["last_ticket"] = number
        most, extra = returns_allowed(ctx.view)
        waiting = [
            t
            for t in mine
            if t.attributes.get("conserta_topo") == head
            and t.attributes.get("estado") not in (ACCEPTED, ARCHIVED)
        ]
        if waiting:
            for repair in waiting:
                text = {"descricao": _what_broke(found, last, report)}
                ops.set_attributes(repair.entity_id, visible=text)
            event["repair_ticket"] = count(waiting[-1], "numero")
        elif failures <= most + extra:
            # Passada a conta, o conserto vai no perfil de planejar (o M38, ADR-0110).
            born = _repair(ctx.view, found, last, report, ops, planned=failures > most)
            event["repair_ticket"] = born
            visible["pedidos"] = f"{found.attributes.get('pedidos') or ''} {born}".strip()
        ops.set_attributes(found.entity_id, visible=visible)
        ops.emit("campsverso.office.project.homologation_failed.v1", event)
        return None


@dataclass(frozen=True)
class ProjectReport:
    """`cmd.office.project.report.v1`: o PR final, que só o proprietário mescla."""

    type: str = PROJECT_REPORT

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        data = ctx.data
        found = project(ctx.view, data.get("project_id"))
        if isinstance(found, Rejection):
            return found
        pr, state = int(data["pull_request"]), str(data["state"])
        event: dict[str, Any] = {"project_id": found.entity_id, "pull_request": pr}
        if state == "opened":
            return self._opened(found, pr, data.get("url"), data.get("head"), event, ops)
        if found.attributes.get("pr") != pr or found.attributes.get("pr_estado") != PR_OPEN:
            return Rejection("other_pr", f"o projeto não está no PR #{pr}, aberto")
        if state == "merged":
            # Promovido no meio de uma rodada de ajustes: o que não entrou sai do quadro.
            for other in tickets(ctx.view):
                mine = other.attributes.get("projeto") == found.entity_id
                if mine and other.attributes.get("estado") not in (ACCEPTED, ARCHIVED):
                    why = "O projeto foi promovido antes deste pedido."
                    archive(ctx.view, other, why, manager(ctx.view), ops)
            ops.set_attributes(
                found.entity_id, visible={"estado": PROMOTED, "pr_estado": "mesclado"}
            )
            ops.emit("campsverso.office.project.promoted.v1", event)
            return None
        ops.set_attributes(
            found.entity_id,
            visible={"estado": RUNNING, "pr_estado": "fechado", "homologado_topo": None},
        )
        ops.emit("campsverso.office.project.pr_closed.v1", event)
        return None

    def _opened(
        self,
        found: EntityView,
        pr: int,
        url: object,
        head: object,
        event: dict[str, Any],
        ops: WorldOps,
    ) -> Rejection | None:
        if found.attributes.get("estado") != HOMOLOGATED:
            return Rejection("wrong_state", f"o projeto está {found.attributes.get('estado')}")
        if found.attributes.get("pr_estado") == PR_OPEN:
            return Rejection("pr_exists", f"o projeto já está no PR #{found.attributes['pr']}")
        if not url or not head:
            return Rejection("missing_field", "o PR aberto precisa do endereço e do topo")
        ops.set_attributes(
            found.entity_id, visible={"pr": pr, "pr_url": str(url), "pr_estado": PR_OPEN}
        )
        ops.emit(
            "campsverso.office.project.pr_opened.v1",
            {**event, "url": str(cast(str, url)), "head": str(cast(str, head))},
        )
        return None


INTEGRATION_COMMANDS = (
    ReviewReport(),
    SendBack(),
    Homologate(),
    FailHomologation(),
    ProjectReport(),
)
