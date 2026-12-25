"""O desenho (o M38, ADR-0110): antes do plano, cada dev da reunião de abertura lê o repositório e
escreve o que faria na parte que conhece.

- **Pedir** (`ask_designs`, quando o proprietário põe o teto): um pedido de desenho para cada dev da
  reunião, só dele, na função `desenhar` (que todo dev tem) e no perfil de planejar. O pedido do
  plano nasce junto e depende deles.
- **Chegar** (`cmd.office.project.design.v1`, do publicador): o texto que o dev escreveu em
  `docs/projetos/<projeto>/desenhos/<dev>.md`, que o publicador já pôs no ramo do projeto, sem PR.
  O pedido fica aceito, com o texto, e sai o `office.project.designed.v1`, que o FOS lê.
- **Não esperar para sempre** (o sistema `designs`, a cada minuto): o projeto conta os minutos de
  expediente enquanto falta desenho. No teto, os que faltam são arquivados, e o plano segue com os
  que chegaram, dizendo quem faltou.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import cast

from campsverso_cartridge_api import (
    CommandContext,
    EntityView,
    Rejection,
    SystemContext,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    ACCEPTED,
    ARCHIVED,
    DELIVERED,
    DESIGN_FUNCTION,
    PLAN_PROFILE,
    PLANNING,
    accept,
    archive,
    manager,
    of,
    spawn_ticket,
    ticket,
    tickets,
)
from campsverso_office_sim.config import PROJECT, office_hours, section, words
from campsverso_office_sim.meetings import CLOCK, OPEN_MEETING, limit_reached, meetings
from campsverso_office_sim.projects import path_of, projects, send_back
from campsverso_office_sim.systems import OfficeSystem

DESIGN = "campsverso.cmd.office.project.design.v1"
DESIGNED = "campsverso.office.project.designed.v1"
DESIGN_LEFT = "desenho_restam"  # os minutos de expediente que o plano ainda espera (oculto)
DONE = (ACCEPTED, ARCHIVED)


def design_path(project_id: str, dev: str) -> str:
    """O arquivo do desenho de um dev: `docs/projetos/<nome>/desenhos/<dev>.md`."""
    return f"{path_of(project_id)}/desenhos/{dev}.md"


def waits(view: WorldView) -> int:
    """Os minutos de expediente que o plano espera os desenhos; zero desliga o desenho."""
    return int(section(view, PROJECT).get("design_wait_minutes") or 0)


def worth_designs(view: WorldView, budget_usd: float) -> bool:
    """O projeto pede os desenhos (ADR-0114)? Num pequeno, eles custam mais do que ajudam: abaixo
    do teto de `design_budget_min_usd`, o plano sai direto da especificação."""
    least = float(section(view, PROJECT).get("design_budget_min_usd") or 0)
    return waits(view) > 0 and budget_usd >= least


def chars_max(view: WorldView) -> int:
    return int(section(view, PROJECT).get("design_chars_max") or 3000)


def designers(view: WorldView, owner: EntityView) -> list[str]:
    """Quem desenha: os devs chamados à reunião de abertura do projeto. O projeto os guarda desde
    o M38; um projeto pedido antes acha a reunião, se ela ainda está no mundo."""
    kept = words(owner.attributes.get("pessoas"))
    if kept:
        return kept
    opening = [
        m
        for m in meetings(view)
        if m.attributes.get("projeto") == owner.entity_id
        and m.attributes.get("tipo") == OPEN_MEETING
    ]
    return words(opening[-1].attributes.get("convidados")) if opening else []


def ask_designs(
    view: WorldView, ops: WorldOps, board_id: str, owner: EntityView, by: str, budget_usd: float
) -> list[int]:
    """Um pedido de desenho para cada dev da reunião; devolve os números. Sem o desenho ligado, num
    projeto pequeno ou sem ninguém a quem pedir, nenhum: o plano sai como no M35."""
    if not worth_designs(view, budget_usd):
        return []
    project_id, title = owner.entity_id, str(owner.attributes["titulo"])
    folder, most = path_of(project_id), chars_max(view)
    numbers: list[int] = []
    for dev in designers(view, owner):
        path = design_path(project_id, dev)
        fields = {
            "title": f"O desenho: {title}"[: int(section(view, "ticket")["title_max"])],
            "description": (
                f"Antes do plano do projeto {title}, leia o requisito em {folder}/requisito.md e a "
                f"especificação em {folder}/especificacao.yaml, no ramo do projeto, e o código que "
                f"eles tocam. Não mude o código: escreva só o arquivo {path}, em até {most} "
                "caracteres, com quatro partes: o que você faria na parte que conhece; os arquivos "
                "que tocaria; os riscos que vê; e o que deixaria de fora. Quem planeja lê os "
                "desenhos de todos antes de dividir o trabalho."
            )[: int(section(view, "ticket")["description_max"])],
            "acceptance": (
                f"O arquivo {path} existe, tem até {most} caracteres e as quatro partes; nenhum "
                "outro arquivo muda."
            ),
            "size": str(section(view, PROJECT).get("design_size") or "P"),
            "profile": PLAN_PROFILE,
        }
        numbers.append(
            spawn_ticket(
                ops,
                board_id,
                by,
                fields,
                assignee=dev,
                project=project_id,
                function=DESIGN_FUNCTION,
            )
        )
    if numbers:
        ops.set_attributes(project_id, hidden={DESIGN_LEFT: waits(view)})
    return numbers


def design_tickets(view: WorldView, project_id: str) -> list[EntityView]:
    """Os pedidos de desenho do projeto, na ordem do quadro."""
    return [
        t
        for t in tickets(view)
        if t.attributes.get("projeto") == project_id
        and t.attributes.get("funcao") == DESIGN_FUNCTION
    ]


@dataclass(frozen=True)
class DesignReport:
    """`cmd.office.project.design.v1`: o publicador leu o desenho da entrega e já o pôs no ramo do
    projeto. O kernel confere o tamanho, guarda o texto no pedido e o aceita; o desenho grande
    demais volta ao dev, na conta das voltas sozinhas."""

    type: str = DESIGN

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        found = ticket(ctx.view, ctx.data.get("ticket_id"))
        if isinstance(found, Rejection):
            return found
        a = found.attributes
        number = a["numero"]
        if a.get("projeto") is None or a.get("funcao") != DESIGN_FUNCTION:
            return Rejection("not_design", f"o pedido {number} não é um desenho")
        if a.get("estado") != DELIVERED:
            return Rejection("wrong_state", f"o pedido {number} não está entregue")
        text, most = str(ctx.data["text"]).strip(), chars_max(ctx.view)
        if not text:
            return Rejection("invalid_params", "o desenho está vazio")
        if len(text) > most:
            why = f"O desenho tem {len(text)} caracteres; o limite é {most}. Corte e entregue."
            send_back(ctx.view, found, "desenho", why, ops)
            return None
        commit = ctx.data.get("commit")
        ops.set_attributes(
            found.entity_id, visible={"desenho": text, "desenho_commit": commit or None}
        )
        accept(found, str(a.get("autor") or a.get("dono")), ops)
        event = {
            "project_id": str(a["projeto"]),
            "ticket_id": found.entity_id,
            "number": int(cast(int, number)),
            "by": str(a.get("dono") or a.get("para")),
            "text": text,
        }
        if commit:
            event["commit"] = str(commit)
        ops.emit(DESIGNED, event)
        return None


def patience(ctx: SystemContext, ops: WorldOps) -> None:
    """A cada minuto de expediente: o plano espera os desenhos que faltam até o teto. No teto, eles
    são arquivados, e o pedido do plano segue sem eles, dizendo quem faltou."""
    view = ctx.view
    for owner in projects(view):
        if owner.attributes.get("estado") != PLANNING or DESIGN_LEFT not in owner.hidden:
            continue
        missing = [
            t
            for t in design_tickets(view, owner.entity_id)
            if t.attributes.get("estado") not in DONE
        ]
        if not missing:
            continue
        people = [str(t.attributes.get("para")) for t in missing]
        if not (office_hours(view) or any(view.present(p) for p in people)):
            continue
        left = int(cast(int, owner.hidden.get(DESIGN_LEFT, 0))) - 1
        ops.set_attributes(owner.entity_id, hidden={DESIGN_LEFT: max(left, 0)})
        if left > 0:
            continue
        _go_without(view, ops, owner, missing)


def _go_without(
    view: WorldView, ops: WorldOps, owner: EntityView, missing: Sequence[EntityView]
) -> None:
    """O teto do desenho: os que faltam saem, e o plano anda com os que chegaram."""
    gone = {int(cast(int, t.attributes["numero"])) for t in missing}
    people = [str(t.attributes.get("para")) for t in missing]
    for found in missing:
        archive(view, found, "O plano seguiu sem este desenho: o tempo acabou.", manager(view), ops)
    names = " e ".join(of(view, p) for p in people)
    ops.set_attributes(owner.entity_id, visible={"desenhos_faltaram": " ".join(people)})
    plan = owner.attributes.get("pedido_plano")
    found = next((t for t in tickets(view) if t.attributes.get("numero") == plan), None)
    if found is not None:
        kept = [n for n in words(found.attributes.get("depende")) if int(n) not in gone]
        limit = int(section(view, "ticket")["description_max"])
        note = f" Os desenhos {names} não chegaram a tempo: planeje com os que chegaram."
        ops.set_attributes(
            found.entity_id,
            visible={
                "depende": " ".join(kept) or None,
                "descricao": (str(found.attributes.get("descricao") or "") + note)[:limit],
            },
        )
    limit_reached(ops, "desenho_tempo", "seguiu", owner.entity_id, waits(view))


DESIGN_COMMANDS = (DesignReport(),)
DESIGN_SYSTEM = OfficeSystem("designs", "scheduled", 47, (CLOCK,), patience)
