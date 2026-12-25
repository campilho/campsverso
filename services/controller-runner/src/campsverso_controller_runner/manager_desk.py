"""O andar da decisão do gerente (o M35, ADR-0106, decisão 5): os assuntos de um projeto.

A mesa olha o quadro e acha o que espera uma decisão, na ordem: uma entrega pronta para o aceite, um
pedido que já voltou sozinho o máximo de vezes e um plano que chegou. O kernel confere tudo de novo;
aqui, a leitura é só para não gastar uma chamada à toa.

- **Uma chamada por assunto.** A chave é o pedido, o assunto e o commit; um commit novo é um assunto
  novo. O modelo é o da decisão, mais forte que o da mesa das mãos, e lê o pedido, o requisito, o
  resumo do dev, os achados do revisor e o diff, que vem do depósito das entregas.
- **A decisão vira um ato no quadro:** aceitar, devolver (com outro dev, se for o caso) ou dividir;
  a mente anda até lá e o propõe. Levar ao telefone não pede o quadro.
- **A falha nunca aceita.** O modelo que não responde, recusa, não usa a ferramenta ou pede o que o
  assunto não permite vira uma pergunta ao proprietário, escrita sem modelo. Um ato que o kernel
  recusa também; a pergunta recusada encerra o assunto, que fica na tela.
- **O teto do projeto** (decisão 9): o pedido que o teto parou é solto pela mesa, sem modelo, quando
  a guarda diz que o projeto tem folga de novo (o proprietário subiu o teto na tela ou no telefone).
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from campsverso_controller_runner.meeting_voice import route_lines, route_waits
from campsverso_mind import Mind
from campsverso_ports import (
    BlobStore,
    Effort,
    ModelCallError,
    ModelPort,
    ModelRequest,
    Telemetry,
)

PROJECT, TICKET, HAND, BOARD, ITEM = "project", "ticket", "hand", "board", "plan_item"
DELIVERED, PARKED, WORKING = "entregue", "travado", ("planejando", "em_andamento", "homologado")
PLAN, DELIVERY, STUCK = "plano", "entrega", "travado"
ACCEPT, RETURN, SPLIT = "aceitar", "devolver", "dividir"
ASK, BRING = "perguntar", "levar_plano"
# As ferramentas que servem a cada assunto; outra vira a pergunta ao proprietário.
SERVES = {DELIVERY: (ACCEPT, RETURN, ASK), STUCK: (RETURN, SPLIT, ASK), PLAN: (BRING,)}
SIZES = ("P", "M", "G")
STEPS = 20  # as propostas (andar e agir) antes de desistir de um ato
DIFF_MAX = 60_000  # os caracteres do diff que vão ao modelo
QUESTION_MAX = 900  # a pergunta ao proprietário cabe na mensagem do telefone
COMMENT_MAX, TITLE_MAX, DESCRIPTION_MAX, ACCEPTANCE_MAX = 1000, 80, 1000, 500


def _attrs(entity: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], (entity or {}).get("attributes") or {})


def _entities(view: Mapping[str, Any], kind: str) -> list[Mapping[str, Any]]:
    found = cast(Sequence[Mapping[str, Any]], view.get("entities") or ())
    return [e for e in found if e.get("kind") == kind]


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _near(a: Mapping[str, Any] | None, b: Mapping[str, Any] | None) -> bool:
    if a is None or b is None:
        return False
    return max(abs(int(a["x"]) - int(b["x"])), abs(int(a["y"]) - int(b["y"]))) <= 1


def clip(text: str, limit: int) -> str:
    clean = text.strip()
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


@dataclass(frozen=True, slots=True)
class Matter:
    """Um assunto de projeto que espera o gerente."""

    kind: str
    ticket: Mapping[str, Any]
    project: Mapping[str, Any]

    @property
    def ticket_id(self) -> str:
        return str(self.ticket["entity_id"])

    @property
    def number(self) -> int:
        return _int(_attrs(self.ticket).get("numero"))

    @property
    def key(self) -> tuple[str, str, str, str]:
        a = _attrs(self.ticket)
        what = str(a.get("comentario") or "") if self.kind == STUCK else ""
        return (self.ticket_id, self.kind, str(a.get("pr_topo") or a.get("patch") or ""), what)


def _kind(ticket: Mapping[str, Any], project: Mapping[str, Any]) -> str | None:
    """O assunto do pedido entregue, pela mesma régua do kernel, com o CI verde antes de gastar."""
    a, owner = _attrs(ticket), _attrs(project)
    if a.get("escalado"):
        return STUCK
    if a.get("funcao") == "planejar":
        return PLAN if owner.get("estado") == "planejando" and owner.get("plano") else None
    head = a.get("pr_topo")
    if a.get("pr_estado") != "aberto":
        return None if a.get("patch") else DELIVERY  # sem patch não há PR, nem o que esperar
    read = a.get("revisao_topo") == head and not _int(a.get("revisao_graves"))
    ready = a.get("pr_ci") == "success" and read and a.get("aceite_topo") != head
    return DELIVERY if ready else None


def matters(view: Mapping[str, Any]) -> list[Matter]:
    """Os assuntos que esperam o gerente, na ordem dos pedidos; os que já estão com o proprietário
    ficam de fora."""
    projects = {str(p["entity_id"]): p for p in _entities(view, PROJECT)}
    asked = {
        str(_attrs(h).get("pedido"))
        for h in _entities(view, HAND)
        if _attrs(h).get("assunto") and _attrs(h).get("estado") == "aberta"
    }
    found: list[Matter] = []
    for ticket in _entities(view, TICKET):
        a = _attrs(ticket)
        project = projects.get(str(a.get("projeto")))
        if a.get("estado") != DELIVERED or project is None or a.get("com_dono"):
            continue
        if _attrs(project).get("estado") not in WORKING or str(ticket["entity_id"]) in asked:
            continue
        kind = _kind(ticket, project)
        if kind == STUCK and route_waits(view, ticket):
            continue  # a equipe ainda vai opinar (o M37): a decisão vem depois da reunião
        if kind is not None:
            found.append(Matter(kind, ticket, project))
    return sorted(found, key=lambda m: m.number)


def capped(view: Mapping[str, Any], projects: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """O pedido que o teto do projeto estacionou, quando a guarda já vê folga de novo."""
    for ticket in _entities(view, TICKET):
        a = _attrs(ticket)
        if a.get("estado") != PARKED or a.get("travado_por") != "estacionar":
            continue
        if a.get("sem_credito"):  # a conta do laboratório, e não o teto: é do proprietário
            continue
        owner = next(
            (p for p in _entities(view, PROJECT) if p["entity_id"] == a.get("projeto")), None
        )
        money = cast(Mapping[str, Any] | None, projects.get(str(a.get("projeto"))))
        if _attrs(owner).get("estado") != "pausado" or money is None:
            continue
        if float(money["spent_usd"]) < float(money["limit_usd"]):
            return ticket
    return None


@dataclass(frozen=True, slots=True)
class Member:
    """Um dev da equipe, da ficha: o nome e as funções."""

    name: str
    functions: tuple[str, ...]


def team_of(fichas: Mapping[str, Any]) -> dict[str, Member]:
    """A equipe, das fichas do mundo: quem tem o papel de dev, na ordem dos nomes."""
    return {
        # A função da ficha é um modelo com `root` (o `str` dele seria "root='planejar'").
        str(avatar): Member(
            str(f.name), tuple(str(getattr(x, "root", x)) for x in f.functions or ())
        )
        for avatar, f in sorted(fichas.items())
        if str(f.role) == "dev"
    }


def decision_system(mind: Mind) -> str:
    """As instruções do andar: o cartão e como decidir, com a alçada da ficha."""
    return f"{mind.card.strip()}\n\n{mind.decision_session.strip()}"


def ticket_text(ticket: Mapping[str, Any]) -> str:
    a = _attrs(ticket)
    lines = [f"Pedido {a.get('numero')}: {a.get('titulo')} (tamanho {a.get('tamanho')})"]
    lines += [
        f"{label}: {a.get(name)}"
        for name, label in (
            ("descricao", "O que fazer"),
            ("aceite", "Aceite"),
            ("funcao", "Função"),
            ("depende", "Depende dos pedidos"),
            ("alcada", "Caminhos da segunda classe que pode tocar"),
        )
        if a.get(name)
    ]
    return "\n".join(lines)


def project_text(project: Mapping[str, Any]) -> str:
    a = _attrs(project)
    said = f"O projeto: {a.get('titulo')}\nO requisito do proprietário:\n{a.get('requisito')}"
    if a.get("ajuste"):
        said += f"\n\nO que ele pediu nesta rodada, depois de testar (a {a.get('rodada')}ª):\n"
        said += str(a["ajuste"])
    return said


def plan_items(view: Mapping[str, Any], project: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    found = [i for i in _entities(view, ITEM) if _attrs(i).get("projeto") == project["entity_id"]]
    return sorted(found, key=lambda i: _int(_attrs(i).get("ordem")))


def plain_question(view: Mapping[str, Any], matter: Matter) -> str:
    """A pergunta escrita sem modelo: o que o quadro diz."""
    a, owner = _attrs(matter.ticket), _attrs(matter.project)
    if matter.kind == PLAN:
        items = [
            f"{n}. {_attrs(i).get('titulo')}"
            for n, i in enumerate(plan_items(view, matter.project), start=1)
        ]
        head = f"O plano do projeto “{owner.get('titulo')}” está pronto, com {len(items)} pedidos:"
        return clip("\n".join([head, *items]), QUESTION_MAX)
    if matter.kind == STUCK:
        why = a.get("comentario")
        return clip(f"“{a.get('titulo')}” já voltou sozinho e não passou. {why}", QUESTION_MAX)
    return clip(
        f"“{a.get('titulo')}” foi entregue, com o CI verde e sem achado grave do revisor. "
        "Não consegui decidir o aceite: olhe o PR antes de aceitar.",
        QUESTION_MAX,
    )


@dataclass(slots=True)
class Act:
    """Um ato decidido, até o quadro o mostrar feito."""

    key: tuple[str, str, str, str]
    proposal: dict[str, Any]
    board: bool
    steps: int = 0


class ProjectDesk:
    def __init__(
        self,
        port: ModelPort,
        *,
        avatar_id: str,
        model: str,
        system: str,
        tools: Sequence[Mapping[str, Any]],
        team: Mapping[str, Member],
        deliveries: BlobStore | None = None,
        effort: Effort | None = "high",
        max_tokens: int = 16384,
        telemetry: Telemetry | None = None,
    ) -> None:
        self._port, self._avatar, self._model = port, avatar_id, model
        self.system = system
        self.rules = ""  # as regras da casa (o M36), que a mente lê de manhã
        self._tools = [dict(t) for t in tools]
        self._team = dict(team)
        self._deliveries = deliveries
        self._effort: Effort | None = effort
        self._max_tokens = max_tokens
        self._telemetry = telemetry
        self._seen: set[tuple[str, str, str, str]] = set()
        self._act: Act | None = None
        self._proposed = False  # a última proposta da mesa foi o ato, e não andar até o quadro
        self.decided: list[tuple[int, str, str]] = []  # (pedido, assunto, ação), para a prova

    def _ruled(self) -> list[dict[str, Any]]:
        text = f"{self.system}\n\n{self.rules}" if self.rules else self.system
        return [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]

    # ------------------------------------------------------------- o passo

    async def step(
        self, view: Mapping[str, Any], *, rejected: bool, money: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """A próxima proposta da mesa, ou nada quando nenhum projeto espera o gerente."""
        waiting = {m.key: m for m in matters(view)}
        proposed, self._proposed = self._proposed, False
        act = self._act
        if act is not None:
            matter = waiting.get(act.key)
            if matter is None:
                self._act = None  # feito, ou o quadro mudou
            elif (proposed and rejected) or act.steps >= STEPS:
                self._act = self._instead(view, matter, act)
        if self._act is None:
            for matter in waiting.values():
                if matter.key in self._seen:
                    continue
                self._seen.add(matter.key)
                self._act = await self._decide(view, matter)
                break
        if self._act is not None:
            return self._next(view, self._act.proposal, self._act)
        parked = capped(view, money)
        if parked is None:
            return None
        number = _attrs(parked).get("numero")
        release = {
            "action": "release_ticket",
            "params": {"target": str(parked["entity_id"])},
            "intent": f"soltar o pedido {number}: o projeto tem folga no teto de novo",
        }
        return self._next(view, release, None)

    def _instead(self, view: Mapping[str, Any], matter: Matter, act: Act) -> Act | None:
        """O ato não passou: a pergunta ao proprietário, ou o fim do assunto."""
        action = str(act.proposal["action"])
        self._warn("mind.decision_refused", ticket=matter.ticket_id, action=action)
        return None if action == "ask_owner" else self._ask(matter, plain_question(view, matter))

    def _next(
        self, view: Mapping[str, Any], proposal: dict[str, Any], act: Act | None
    ) -> dict[str, Any]:
        if act is not None:
            act.steps += 1
        board = next(iter(_entities(view, BOARD)), None)
        here = cast(Mapping[str, Any], view.get("self") or {}).get("position")
        on_site = act is not None and not act.board
        if on_site or board is None or _near(here, board.get("position")):
            self._proposed = act is not None
            return dict(proposal)
        return {
            "action": "move",
            "params": {"near": str(board["entity_id"])},
            "intent": f"ir ao quadro {proposal['intent']}",
        }

    # ------------------------------------------------------------- a decisão

    async def _decide(self, view: Mapping[str, Any], matter: Matter) -> Act:
        request = ModelRequest(
            model=self._model,
            messages=[
                {
                    "role": "user",
                    "content": [{"type": "text", "text": self.brief(view, matter)}],
                }
            ],
            system=self._ruled(),
            tools=self._tools,
            max_tokens=self._max_tokens,
            effort=self._effort,
            purpose="manager_decision",
            avatar_id=self._avatar,
            ticket_id=matter.ticket_id,  # o custo é do pedido, e do projeto
        )
        fallback = self._ask(matter, plain_question(view, matter))
        try:
            response = await self._port.complete(request)
        except ModelCallError as error:
            self._warn("mind.decision_failed", kind=error.kind, ticket=matter.ticket_id)
            return self._note(matter, "falha", fallback)
        use = next(iter(response.tool_uses()), None)
        name = "" if use is None else str(use.get("name"))
        if name not in SERVES[matter.kind]:
            self._warn(
                "mind.decision_unusable",
                ticket=matter.ticket_id,
                tool=name,
                stop=response.stop_reason,
            )
            return self._note(matter, "falha", fallback)
        said = cast(Mapping[str, Any], (use or {}).get("input") or {})
        return self._note(matter, name, self._from(matter, name, said) or fallback, said)

    def _note(
        self, matter: Matter, name: str, act: Act, said: Mapping[str, Any] | None = None
    ) -> Act:
        action = str(act.proposal["action"])
        self.decided.append((matter.number, matter.kind, name))
        self._info(
            "mind.decided",
            ticket=matter.ticket_id,
            matter=matter.kind,
            tool=name,
            action=action,
            why=clip(str((said or {}).get("motivo") or ""), 300),
        )
        return act

    def _from(self, matter: Matter, name: str, said: Mapping[str, Any]) -> Act | None:
        """O ato da ferramenta, ou nada quando falta o que ela precisa."""
        number, target = matter.number, matter.ticket_id
        if name == ACCEPT:
            return Act(
                matter.key,
                {
                    "action": "accept_ticket",
                    "params": {"target": target},
                    "intent": f"aceitar a entrega do pedido {number}",
                },
                True,
            )
        if name == RETURN:
            comment = clip(str(said.get("comentario") or ""), COMMENT_MAX)
            if not comment:
                return None
            params: dict[str, Any] = {"target": target, "comment": comment}
            dev, function = str(said.get("dev") or ""), _attrs(matter.ticket).get("funcao")
            member = self._team.get(dev)
            if member is not None and (function is None or str(function) in member.functions):
                params["assignee"] = dev
            return Act(
                matter.key,
                {
                    "action": "return_ticket",
                    "params": params,
                    "intent": f"devolver o pedido {number}",
                },
                True,
            )
        if name == SPLIT:
            parts = _parts(said.get("partes"))
            if parts is None:
                return None
            return Act(
                matter.key,
                {
                    "action": "split_ticket",
                    "params": {"target": target, "parts": parts},
                    "intent": f"dividir o pedido {number} em {len(parts)}",
                },
                True,
            )
        question = clip(
            str(said.get("resumo" if name == BRING else "pergunta") or ""), QUESTION_MAX
        )
        return self._ask(matter, question) if question else None

    def _ask(self, matter: Matter, question: str) -> Act:
        return Act(
            matter.key,
            {
                "action": "ask_owner",
                "params": {"target": matter.ticket_id, "question": question},
                "intent": f"levar ao proprietário o pedido {matter.number}",
            },
            False,
        )

    # ------------------------------------------------------------- o que o modelo lê

    def brief(self, view: Mapping[str, Any], matter: Matter) -> str:
        parts = [project_text(matter.project)]
        if matter.kind == PLAN:
            parts.insert(0, "O plano do projeto chegou. Leve-o ao proprietário com o seu resumo.")
            summary = _attrs(matter.project).get("plano_resumo")
            if summary:
                parts.append(f"O resumo de quem planejou:\n{summary}")
            items = plan_items(view, matter.project)
            listed = [self._item_text(n, i) for n, i in enumerate(items, start=1)]
            return "\n\n".join([*parts, "Os pedidos do plano, em ordem:", *listed])
        a = _attrs(matter.ticket)
        if matter.kind == DELIVERY:
            parts.insert(0, f"A entrega do pedido {matter.number} espera a sua decisão.")
        else:
            parts.insert(0, f"O pedido {matter.number} já voltou sozinho e não passou de novo.")
        parts.append(ticket_text(matter.ticket))
        maker = str(a.get("dono") or "")
        member = self._team.get(maker)
        parts.append(f"Quem entregou: {member.name if member else maker} (id {maker})")
        if matter.kind == STUCK:
            parts.append(f"O último motivo ({a.get('escalado')}):\n{a.get('comentario')}")
            said = route_lines(view, matter.ticket)
            if said:
                parts.append("O que a equipe disse na reunião de rota:\n" + "\n".join(said))
        parts.append("A equipe:\n" + "\n".join(self._members()))
        others = self._board_lines(view, matter)
        if others:
            parts.append("Os outros pedidos do projeto:\n" + "\n".join(others))
        patch, summary = self._delivery(a.get("patch"))
        if summary:
            parts.append(f"O resumo do dev:\n{summary}")
        parts.append(self._gates(a))
        parts.append("O diff da entrega:\n" + patch if patch else "Esta entrega não trouxe diff.")
        return "\n\n".join(parts)

    def _item_text(self, order: int, item: Mapping[str, Any]) -> str:
        a = _attrs(item)
        needs = f"; depende de {a.get('depende')}" if a.get("depende") else ""
        lines = [
            f"{order}. {a.get('titulo')} ({a.get('tamanho')}, função {a.get('funcao')}{needs})",
            str(a.get("descricao") or ""),
            f"Aceite: {a.get('aceite')}",
        ]
        if a.get("alcada"):
            lines.append(f"Pede a alçada de tocar: {a.get('alcada')}")
        return "\n".join(line for line in lines if line)

    def _members(self) -> list[str]:
        return [
            f"- {m.name} (id {dev}): {', '.join(m.functions) or 'sem função'}"
            for dev, m in self._team.items()
            if m.functions
        ]

    def _board_lines(self, view: Mapping[str, Any], matter: Matter) -> list[str]:
        mine = [
            t
            for t in _entities(view, TICKET)
            if _attrs(t).get("projeto") == matter.project["entity_id"]
            and t["entity_id"] != matter.ticket_id
            and _attrs(t).get("estado") != "arquivado"
        ]
        mine.sort(key=lambda t: _int(_attrs(t).get("numero")))
        return [
            f"- {_attrs(t).get('numero')}. {_attrs(t).get('titulo')} ({_attrs(t).get('estado')})"
            for t in mine
        ]

    def _gates(self, a: Mapping[str, Any]) -> str:
        ci = {"success": "verde", "failure": "vermelho", "pending": "rodando"}
        lines = [f"O CI: {ci.get(str(a.get('pr_ci')), 'não rodou')}"]
        if a.get("revisao_topo"):
            lines.append(
                f"O revisor: {a.get('revisao_veredito') or 'sem veredito'}, "
                f"{_int(a.get('revisao_graves'))} achados graves"
            )
            lines.append(f"Os achados dele:\n{a.get('revisao_texto') or 'nenhum'}")
        else:
            lines.append("O revisor não leu esta entrega.")
        return "\n".join(lines)

    def _delivery(self, ref: object) -> tuple[str, str]:
        """O diff, cortado, e o resumo do dev, do depósito das entregas; vazios sem eles."""
        if self._deliveries is None or not isinstance(ref, str):
            return "", ""
        try:
            diff = self._deliveries.get(ref).decode("utf-8", "replace")
        except (OSError, KeyError) as error:
            self._warn("mind.delivery_missing", ref=ref, error=repr(error))
            return "", ""
        try:
            about = json.loads(self._deliveries.get(ref.removesuffix(".patch") + ".json"))
        except OSError, KeyError, ValueError:
            about = {}
        if len(diff) > DIFF_MAX:
            rest = len(diff) - DIFF_MAX
            diff = diff[:DIFF_MAX] + f"\n(o diff foi cortado aqui: faltam {rest} caracteres)"
        return diff, str(cast(Mapping[str, Any], about).get("summary") or "")

    def _info(self, event: str, **fields: Any) -> None:
        if self._telemetry is not None:
            self._telemetry.info(event, **fields)

    def _warn(self, event: str, **fields: Any) -> None:
        if self._telemetry is not None:
            self._telemetry.warning(event, **fields)


def _parts(raw: object) -> list[dict[str, str]] | None:
    """As partes de um pedido dividido, nos limites do quadro; uma que não serve desfaz tudo."""
    if not isinstance(raw, list) or not 2 <= len(cast(list[Any], raw)) <= 3:
        return None
    parts: list[dict[str, str]] = []
    for item in cast(list[Any], raw):
        if not isinstance(item, Mapping):
            return None
        given = cast(Mapping[str, Any], item)
        size = str(given.get("tamanho") or "P")
        part = {
            "title": clip(str(given.get("titulo") or ""), TITLE_MAX),
            "description": str(given.get("descricao") or "").strip(),
            "acceptance": str(given.get("aceite") or "").strip(),
            "size": size,
        }
        if not part["title"] or not part["acceptance"] or size not in SIZES:
            return None
        if len(part["description"]) > DESCRIPTION_MAX or len(part["acceptance"]) > ACCEPTANCE_MAX:
            return None  # um aceite cortado mudaria o pedido
        parts.append(part)
    return parts
