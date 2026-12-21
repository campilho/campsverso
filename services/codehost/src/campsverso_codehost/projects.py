"""O projeto no publicador (o M35, ADR-0106): as travas de uma entrega e o relatório do PR final.

**As quatro travas.** Uma entrega entra no ramo do projeto, sem o humano, quando tem, no mesmo
commit do topo:

1. o CI verde, que o publicador lê de novo no GitHub antes de mesclar;
2. a constituição inteira, que ele confere antes de publicar o ramo;
3. o revisor de outra família sem achado grave;
4. o aceite no quadro.

No pedido do plano, o aceite é a aprovação do proprietário, e o revisor só comenta: ele não é uma
trava. Um commit novo, ou a devolução, desfaz a terceira e a quarta.

**O PR final** leva o projeto do ramo dele ao `main`, e só o proprietário o mescla. O corpo conta o
que o projeto levou, somado dos fatos: os pedidos, as devoluções, as mãos, as sessões, o custo e o
tempo.

Tudo aqui é puro: os fatos entram, as decisões e as linhas saem.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Any, cast

DELIVERED = "campsverso.office.ticket.delivered.v1"
RETURNED = "campsverso.office.ticket.returned.v2"
PR_MERGED = "campsverso.office.ticket.pr_merged.v1"
SESSION_CLOSED = "campsverso.office.session.closed.v1"
PLAN_FUNCTION = "planejar"
DESIGN_FUNCTION = "desenhar"  # o desenho antes do plano (o M38, ADR-0110): vai ao ramo sem PR
DESIGN_MAX = 3000  # os caracteres de um desenho


@dataclass
class Gates:
    """A terceira e a quarta travas de um PR, com o commit em que cada uma passou."""

    reviewed: str | None = None
    graves: int = 0
    approved: str | None = None
    conflicts: int = 0  # as voltas seguidas em que ele não mesclou no ramo

    def missing(self, head: str, ci: str | None, function: str | None) -> list[str]:
        """O que falta para a entrega entrar no ramo; vazio quando as travas passaram."""
        found: list[str] = []
        if ci != "success":
            found.append("ci")
        if function != PLAN_FUNCTION and (self.reviewed != head or self.graves > 0):
            found.append("revisor")
        if self.approved != head:
            found.append("aceite")
        return found


# O que cada pedido de projeto levou: quem entregou, as devoluções, as sessões, o custo das mãos e o
# do revisor, e o PR em que entrou.
type Work = dict[str, Any]


def work_of(works: dict[str, Work], ticket_id: str) -> Work:
    return works.setdefault(
        ticket_id,
        {"by": None, "returns": 0, "sessions": 0, "hands_usd": 0.0, "review_usd": 0.0, "pr": None},
    )


def apply(works: dict[str, Work], kind: str, data: Mapping[str, Any]) -> bool:
    """Soma um fato do pedido; diz se era um dos que contam."""
    if kind not in (DELIVERED, RETURNED, PR_MERGED, SESSION_CLOSED):
        return False
    work = work_of(works, str(data["ticket_id"]))
    if kind == DELIVERED:
        work["by"] = str(data["by"]) if data.get("by") else work["by"]
    elif kind == RETURNED:
        work["returns"] += 1
    elif kind == PR_MERGED:
        work["pr"] = int(data["pull_request"])
    else:
        work["sessions"] += 1
        work["hands_usd"] += float(data.get("cost_usd") or 0)
    return True


def days_between(opened: str | None, ended: str | None) -> str | None:
    """O tempo do projeto, da abertura à homologação, no relógio do mundo."""
    if opened is None or ended is None:
        return None
    hours = (datetime.fromisoformat(ended) - datetime.fromisoformat(opened)).total_seconds() / 3600
    if hours < 48:
        return f"{max(hours, 0):.0f} h"
    return f"{hours / 24:.0f} dias"


def _usd(value: float) -> str:
    return f"US$ {value:.2f}".replace(".", ",")


def final_body(
    title: str,
    branch: str,
    tickets: Sequence[tuple[int, str, Work, int]],
    names: Mapping[str, str],
    took: str | None,
) -> str:
    """O corpo do PR final. `tickets` traz o número, o título, o trabalho e as mãos de cada pedido
    que entrou no ramo, na ordem."""

    def total(key: str) -> float:
        return sum(float(work[key]) for _, _, work, _ in tickets)

    lines = [
        f"**O projeto: {title}**",
        "",
        "Passou na homologação e está pronto para a promoção. O requisito e o plano estão em "
        f"`docs/projetos/{branch.removeprefix('projeto/')}/`.",
        "",
        "| Pedido | Quem fez | PR | Devoluções | Mãos | Sessões | Custo |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for number, name, work, hands in tickets:
        by = work["by"]
        who = "" if by is None else names.get(by) or str(by).capitalize()
        cost = _usd(float(work["hands_usd"]) + float(work["review_usd"]))
        pr = "" if work["pr"] is None else f"#{work['pr']}"
        cells = [f"{number}. {name.replace('|', '/')}", who, pr, work["returns"], hands]
        lines.append(f"| {' | '.join(str(c) for c in cells)} | {work['sessions']} | {cost} |")
    spent = f"{_usd(total('hands_usd'))} das mãos dos devs e {_usd(total('review_usd'))} do revisor"
    lines += [
        "",
        f"No total: {len(tickets)} pedido(s), {total('returns'):.0f} devolução(ões), "
        f"{sum(hands for _, _, _, hands in tickets)} mão(s) levantada(s), "
        f"{total('sessions'):.0f} sessão(ões), {spent}"
        + ("" if took is None else f", em {took}")
        + ". A conversa das mentes não entra nesta conta.",
        "",
        "---",
        "",
        f"Aberto pelo publicador do escritório (ADR-0106), de `{branch}` para o `main`. Só o "
        "proprietário mescla: mesclar promove o projeto, e fechar sem mesclar o devolve ao quadro.",
    ]
    return "\n".join(lines)


def spec_yaml(spec: Mapping[str, Any]) -> str:
    """A especificação em YAML, na ordem do contrato (`data/especificacao.v1`). Os textos vão entre
    aspas, como no JSON, que o YAML também lê."""

    def quoted(value: object) -> str:
        return json.dumps(value, ensure_ascii=False)

    def listed(name: str) -> list[str]:
        items = cast(Sequence[Any], spec.get(name) or ())
        return [f"{name}:", *(f"  - {quoted(i)}" for i in items)] if items else []

    lines = [
        "# A especificação, da reunião de abertura e das respostas do proprietário (ADR-0108).",
        f"type: {spec['type']}",
        f"project: {spec['project']}",
        f"objective: {quoted(spec['objective'])}",
        "stories:",
    ]
    for story in cast(Sequence[Mapping[str, Any]], spec["stories"]):
        lines += [
            f"  - id: {story['id']}",
            f"    title: {quoted(story['title'])}",
            f"    priority: {story['priority']}",
            "    criteria:",
            *(f"      - {quoted(c)}" for c in cast(Sequence[Any], story["criteria"])),
        ]
    return "\n".join([*lines, *listed("out_of_scope"), *listed("open")]) + "\n"
