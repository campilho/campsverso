"""O projeto (o M35, ADR-0106): um requisito de uma página que o escritório toca do plano ao ramo
homologado.

- **Abrir:** o proprietário, como o gerente, abre o projeto no quadro, com o requisito, o teto e se
  ele anda fora do expediente. O projeto nasce em "planejando", com o pedido do plano, para quem
  tem a função `planejar`.
- **O plano:** quem planeja entrega `docs/projetos/<projeto>/plano.yaml`; o publicador o lê da
  entrega e o manda ao kernel (`cmd.office.project.plan.v1`), que o confere e o guarda no projeto.
- **Aprovar:** o proprietário aprova na tela (N2); os pedidos nascem na ordem do plano, com a
  função, as dependências e os caminhos da segunda classe, e o projeto passa a "em andamento".
- **Pedir ajustes:** o proprietário testa o que ficou pronto e escreve o que quer mudar. Nasce
  outro pedido de plano, e o projeto volta a "planejando" para mais uma rodada: o plano novo traz só
  os pedidos dela, e o caminho se repete, no mesmo ramo e no mesmo teto.
- **Arquivar:** o projeto sai do quadro vivo, com os pedidos dele que não foram aceitos.

Um projeto ativo por vez no M35 (`project.active_max`): a homologação é uma só.
"""

import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from campsverso_cartridge_api import (
    ActionContext,
    CommandContext,
    EntityView,
    Rejection,
    SpawnDef,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.actions import (
    ACCEPTED,
    ARCHIVED,
    DELIVERED,
    GATES_CLEARED,
    HOMOLOGATED,
    PLAN_FUNCTION,
    PLAN_PROFILE,
    PLANNING,
    PR_OPEN,
    PROJECT_ARCHIVED,
    PROJECT_BEFORE,
    PROJECT_PAUSED,
    PROJECT_WORKING,
    PROMOTED,
    RUNNING,
    SCREEN_FUNCTION,
    SESSION_CLEARED,
    TODO,
    OfficeAction,
    accept,
    approve_delivery,
    archive,
    at_board,
    manager,
    spawn_ticket,
    text,
    the_board,
    ticket,
    tickets,
)
from campsverso_office_sim.config import NAMESPACE, PLAN_ITEM, PROJECT, section, words

PLAN = "campsverso.cmd.office.project.plan.v1"
APPROVED_DAY = "aprovado_dia"  # no projeto (oculto): o repasse só vem no dia seguinte (o M37)
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def projects(view: WorldView) -> list[EntityView]:
    return sorted(view.entities(PROJECT), key=lambda p: p.entity_id)


def project(view: WorldView, target: object) -> EntityView | Rejection:
    found = next((p for p in view.entities(PROJECT) if p.entity_id == target), None)
    return found or Rejection("invalid_params", f"{target!r} não é um projeto")


def plan_items(view: WorldView, project_id: str) -> list[EntityView]:
    """Os itens do plano que esperam a aprovação, na ordem do plano."""
    found = [i for i in view.entities(PLAN_ITEM) if i.attributes.get("projeto") == project_id]
    return sorted(found, key=lambda i: int(cast(int, i.attributes["ordem"])))


def path_of(project_id: str) -> str:
    """A pasta do projeto no repositório: `docs/projetos/<nome>`."""
    return f"docs/projetos/{project_id.removeprefix('projeto-')}"


def team_functions(view: WorldView) -> frozenset[str]:
    """As funções que alguém da equipe tem, dos dados do mundo (o cenário as põe da ficha), com
    os devs dentro ou fora da sala. Sem as funções no mundo, todas as do catálogo do gênero."""
    known = frozenset(str(f) for f in cast(list[Any], section(view, "ticket")["functions"]))
    given = cast(Mapping[str, list[Any]], view.data(NAMESPACE).get("functions") or {})
    if not given:
        return known
    return frozenset(str(f) for functions in given.values() for f in functions)


def identity(view: WorldView, params: Mapping[str, Any]) -> tuple[str, str] | Rejection:
    """O id e o título de um projeto novo: o nome livre, o lugar vago (um por vez) e alguém da
    equipe que planeje."""
    rules = section(view, "project")
    slug = params.get("slug")
    if not isinstance(slug, str) or not SLUG.fullmatch(slug):
        return Rejection("invalid_params", "slug é o nome do projeto: minúsculas, números e -")
    if len(slug) > int(rules["slug_max"]):
        return Rejection("invalid_params", f"slug passa de {rules['slug_max']} caracteres")
    project_id = f"projeto-{slug}"
    if any(p.entity_id == project_id for p in view.entities(PROJECT)):
        return Rejection("invalid_params", f"já há um projeto {slug}")
    # O pausado pelo teto também ocupa o lugar: ele volta quando o gerente solta o pedido.
    taken = (*PROJECT_BEFORE, *PROJECT_WORKING, PROJECT_PAUSED)
    active = [p for p in view.entities(PROJECT) if p.attributes.get("estado") in taken]
    if len(active) >= int(rules["active_max"]):
        return Rejection("busy", f"já há um projeto em andamento: {active[0].display_name}")
    title = text(params, "title", int(section(view, "ticket")["title_max"]), required=True)
    if isinstance(title, Rejection):
        return title
    if PLAN_FUNCTION not in team_functions(view):
        return Rejection("invalid_params", "ninguém do elenco tem a função planejar")
    return project_id, title


def budget_of(view: WorldView, params: Mapping[str, Any]) -> tuple[float, bool] | Rejection:
    """O teto em dólares e se o projeto anda fora do expediente."""
    budget = params.get("budget_usd")
    top = float(section(view, "project")["budget_max_usd"])
    if not isinstance(budget, int | float) or isinstance(budget, bool) or not 0 < budget <= top:
        return Rejection("invalid_params", f"budget_usd é o teto em dólares, até {top:g}")
    off_hours = params.get("off_hours", False)
    if not isinstance(off_hours, bool):
        return Rejection("invalid_params", "off_hours é sim ou não")
    return float(budget), off_hours


def apart(view: WorldView) -> str:
    """O aceite de todo plano (ADR-0114): o que pode andar ao mesmo tempo não espera na fila, e o
    que mexe na tela vai para quem cuida dela, se alguém da equipe cuida."""
    rule = (
        " Um pedido só depende de outro se usa o que ele cria ou mexe no mesmo arquivo: os outros "
        "andam ao mesmo tempo, com devs diferentes."
    )
    if SCREEN_FUNCTION in team_functions(view):
        rule += f" O que muda a tela é da função `{SCREEN_FUNCTION}`."
    return rule


def ask_plan(
    view: WorldView,
    ops: WorldOps,
    board_id: str,
    project_id: str,
    title: str,
    by: str,
    depends: Sequence[int] = (),
) -> int:
    """O pedido do plano, para quem planeja; devolve o número. Com uma especificação (o M37), o
    plano parte dela e diz que história cada pedido atende; com os desenhos (o M38), ele os espera
    e os lê."""
    folder = path_of(project_id)
    specified = spec_of(view.entity(project_id)) is not None
    extra = (
        f" A especificação está em {folder}/especificacao.yaml, ao lado do requisito: cada pedido "
        "diz a `phase` e as `stories` que atende, e nenhuma história fica sem pedido."
        if specified
        else ""
    )
    if depends:
        extra += f" Leia antes os desenhos da equipe, em {folder}/desenhos/."
    fields = {
        "title": f"O plano: {title}"[: int(section(view, "ticket")["title_max"])],
        "description": (
            f"Planeje o projeto {title}: divida o requisito em pedidos pequenos, em ordem, "
            f"com o aceite, o tamanho, a função de quem pega e as dependências, e entregue o "
            f"arquivo {folder}/plano.yaml, no schema contracts/data/plano.v1.schema.json, sem "
            f"mudar código. Um pedido que precise de um contrato novo, um mundo novo, uma "
            f"dependência ou da receita do computador declara os caminhos em `clearance`; um "
            f"pacote ou um cartucho novo, o `pyproject.toml` dele e o da raiz. O "
            f"requisito está em {folder}/requisito.md, no ramo do projeto.{extra}"
        )[: int(section(view, "ticket")["description_max"])],
        "acceptance": (
            "O plano.yaml passa no schema do plano; cada pedido tem o aceite, a função e as "
            "dependências, e nenhum depende de um pedido que vem depois."
            + apart(view)
            + (" Toda história da especificação tem ao menos um pedido." if specified else "")
        ),
        "size": str(section(view, "project")["plan_size"]),
    }
    number = spawn_ticket(
        ops, board_id, by, fields, project=project_id, function=PLAN_FUNCTION, depends=depends
    )
    ops.set_attributes(project_id, visible={"pedido_plano": number})
    return number


def spec_of(found: EntityView) -> dict[str, Any] | None:
    """A especificação do projeto (o M37, `openings.py`), ou nada."""
    raw = found.attributes.get("especificacao")
    return None if not raw else cast(dict[str, Any], json.loads(str(raw)))


@dataclass(frozen=True)
class OpenProject(OfficeAction):
    """O proprietário abre um projeto no quadro (o M35, ADR-0106): o nome (o ramo será
    `projeto/<nome>`), o título, o requisito, o teto em dólares e se anda fora do expediente."""

    name: str = "open_project"

    def _fields(self, ctx: ActionContext) -> dict[str, Any] | Rejection:
        named = identity(ctx.view, ctx.params)
        if isinstance(named, Rejection):
            return named
        project_id, title = named
        limit = int(section(ctx.view, "project")["requirement_max"])
        requirement = text(ctx.params, "requirement", limit, required=True)
        if isinstance(requirement, Rejection):
            return requirement
        budget = budget_of(ctx.view, ctx.params)
        if isinstance(budget, Rejection):
            return budget
        return {
            "project_id": project_id,
            "title": title,
            "requirement": requirement,
            "budget_usd": budget[0],
            "off_hours": budget[1],
        }

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = at_board(ctx)
        if isinstance(board, Rejection):
            return board
        fields = self._fields(ctx)
        return fields if isinstance(fields, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        board, fields = at_board(ctx), self._fields(ctx)
        assert not isinstance(board, Rejection)
        assert not isinstance(fields, Rejection)
        project_id, title = str(fields["project_id"]), str(fields["title"])
        ops.spawn(
            SpawnDef(
                project_id,
                PROJECT,
                container_id=board.entity_id,
                display_name=title[:64],
                attributes={
                    "titulo": title,
                    "requisito": fields["requirement"],
                    "estado": PLANNING,
                    "teto": fields["budget_usd"],
                    "fora_do_expediente": fields["off_hours"],
                    "ramo": f"projeto/{project_id.removeprefix('projeto-')}",
                    "autor": ctx.avatar_id,
                    "plano": None,  # quantos itens tem o plano que espera a aprovação
                    "pedido_plano": None,
                },
            )
        )
        number = ask_plan(ctx.view, ops, board.entity_id, project_id, title, ctx.avatar_id)
        ops.emit(
            "campsverso.office.project.opened.v1",
            {
                "project_id": project_id,
                "title": title,
                "requirement": fields["requirement"],
                "budget_usd": fields["budget_usd"],
                "off_hours": fields["off_hours"],
                "plan_ticket": number,
                "by": ctx.avatar_id,
            },
        )


@dataclass(frozen=True)
class AdjustProject(OfficeAction):
    """O proprietário testou o projeto e pede ajustes: mais uma rodada, do plano à homologação. O
    que ainda está no quadro segue. O PR final já aberto acompanha o ramo."""

    name: str = "adjust_project"

    def _found(self, ctx: ActionContext) -> EntityView | Rejection:
        found = project(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        state = found.attributes.get("estado")
        if state not in (RUNNING, HOMOLOGATED):
            return Rejection("wrong_state", f"o projeto está {state}")
        return found

    def _request(self, ctx: ActionContext) -> str | Rejection:
        limit = int(section(ctx.view, "project")["adjust_max"])
        return text(ctx.params, "request", limit, required=True)

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = self._found(ctx)
        if isinstance(found, Rejection):
            return found
        request = self._request(ctx)
        return request if isinstance(request, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        board, found, request = at_board(ctx), self._found(ctx), self._request(ctx)
        assert not isinstance(board, Rejection)
        assert not isinstance(found, Rejection)
        assert not isinstance(request, Rejection)
        current = (count(found, "rodada") or 1) + 1
        folder = path_of(found.entity_id)
        title = f"Ajustes {current - 1}: {found.attributes['titulo']}"
        fields = {
            "title": title[: int(section(ctx.view, "ticket")["title_max"])],
            "description": f"O proprietário testou o projeto e pediu ajustes:\n\n{request}",
            "acceptance": (
                f"O {folder}/plano.yaml é reescrito só com os pedidos desta rodada, e passa no "
                "schema do plano; os de antes já estão prontos. Cada ajuste está num pedido, com "
                "o aceite, a função e as dependências. Nenhum código muda aqui." + apart(ctx.view)
            ),
            "size": str(section(ctx.view, "project")["plan_size"]),
        }
        number = spawn_ticket(
            ops,
            board.entity_id,
            ctx.avatar_id,
            fields,
            project=found.entity_id,
            function=PLAN_FUNCTION,
        )
        ops.set_attributes(
            found.entity_id,
            visible={
                "estado": PLANNING,
                "rodada": current,
                "ajuste": request,
                "plano": None,
                "plano_resumo": None,
                "pedido_plano": number,
            },
        )
        ops.emit(
            "campsverso.office.project.adjusted.v1",
            {
                "project_id": found.entity_id,
                "round": current,
                "request": request,
                "plan_ticket": number,
                "by": ctx.avatar_id,
            },
        )


def count(entity: EntityView, key: str) -> int:
    """Um número do pedido ou do projeto; sem ele, zero."""
    value = entity.attributes.get(key)
    return int(value) if isinstance(value, int) and not isinstance(value, bool) else 0


def _settled_plan(view: WorldView, found: EntityView) -> bool:
    """O pedido do plano que o proprietário já aprovou: refazê-lo não teria quem aprovasse."""
    if found.attributes.get("funcao") != PLAN_FUNCTION:
        return False
    owner = project(view, found.attributes.get("projeto"))
    return not isinstance(owner, Rejection) and owner.attributes.get("estado") != PLANNING


def returns_allowed(view: WorldView) -> tuple[int, int]:
    """As voltas sozinhas no perfil do pedido e as que vêm depois delas no perfil de planejar (o
    M38, ADR-0110): só depois de todas o pedido espera o gerente."""
    numbers = section(view, "project")
    return int(numbers["auto_returns_max"]), int(numbers.get("plan_profile_returns") or 0)


def send_back(view: WorldView, found: EntityView, why: str, comment: str, ops: WorldOps) -> None:
    """Devolve a entrega ao dev que a fez, sem o gerente. Passada a conta, ela volta mais uma vez
    no perfil de planejar (o M38); depois disso, fica com o gerente."""
    number, returns = count(found, "numero"), count(found, "voltas")
    most, extra = returns_allowed(view)
    if returns >= most + extra or _settled_plan(view, found):
        visible: dict[str, Any] = {"escalado": why, "comentario": comment}
        if section(view, "meetings")["automatic"]:  # o kernel chama a reunião de rota (o M37)
            visible["rota"] = "pendente"
        ops.set_attributes(found.entity_id, visible=visible)
        ops.emit(
            "campsverso.office.ticket.escalated.v1",
            {
                "ticket_id": found.entity_id,
                "number": number,
                "returns": returns,
                "why": why,
                "comment": comment,
            },
        )
        return
    ops.set_attributes(
        found.entity_id,
        visible={
            **SESSION_CLEARED,
            **GATES_CLEARED,
            "estado": TODO,
            "dono": None,
            "para": found.attributes.get("dono"),  # quem fez refaz, no mesmo ramo
            "trabalho": 0,
            "comentario": comment,
            "voltas": returns + 1,
            **({"perfil": PLAN_PROFILE} if returns >= most else {}),
        },
    )
    returned: dict[str, Any] = {
        "ticket_id": found.entity_id,
        "number": number,
        "by": manager(view),
        "comment": comment,
        "via": why,
    }
    if returns >= most:
        returned["profile"] = PLAN_PROFILE
    ops.emit("campsverso.office.ticket.returned.v2", returned)


def plan_problem(view: WorldView, found: EntityView, plan: Mapping[str, Any]) -> str | None:
    """O que o kernel recusa num plano que o schema aceitou: o projeto errado, a função que
    ninguém tem, o item repetido e a dependência que não vem antes."""
    if plan.get("project") != found.entity_id:
        return f"o plano é do projeto {plan.get('project')}, e não de {found.entity_id}"
    known = {str(f) for f in cast(list[Any], section(view, "ticket")["functions"])}
    team = team_functions(view)
    seen: set[str] = set()
    for item in cast(list[Mapping[str, Any]], plan.get("tickets") or ()):
        key, function = str(item["id"]), str(item["function"])
        if key in seen:
            return f"o item {key} aparece duas vezes no plano"
        if function not in known:
            return f"o item {key} tem a função {function}, fora de {sorted(known)}"
        if function not in team:
            return f"o item {key} é da função {function}, que ninguém da equipe tem"
        for need in cast(list[str], item.get("depends") or ()):
            if need not in seen:
                return f"o item {key} depende de {need}, que não vem antes dele no plano"
        seen.add(key)
    return _uncovered(found, plan)


def _uncovered(found: EntityView, plan: Mapping[str, Any]) -> str | None:
    """A história da especificação que o plano esqueceu, ou a que ele inventou (o M37). Só na
    primeira rodada: o plano dos ajustes traz só o que mudou."""
    spec = spec_of(found)
    if spec is None or count(found, "rodada"):
        return None
    stories = [str(s["id"]) for s in cast(list[Mapping[str, Any]], spec["stories"])]
    covered: set[str] = set()
    for item in cast(list[Mapping[str, Any]], plan.get("tickets") or ()):
        for story in cast(list[str], item.get("stories") or ()):
            if story not in stories:
                return f"o item {item['id']} cita a história {story}, que a especificação não tem"
            covered.add(story)
    missing = [s for s in stories if s not in covered]
    if missing:
        return f"nenhum pedido atende a história {missing[0]} da especificação"
    return None


def _story_fields(item: Mapping[str, Any]) -> dict[str, str]:
    """A fase e as histórias do item, só quando o plano as diz (o M37)."""
    phase, stories = item.get("phase"), cast(list[str], item.get("stories") or ())
    return {
        **({"fase": str(phase)} if phase else {}),
        **({"historias": " ".join(stories)} if stories else {}),
    }


def _scene(plan: Mapping[str, Any]) -> dict[str, str | None]:
    """O mundo que a homologação sobe e os testes da tela dele (ADR-0109), quando o plano os diz.
    O plano de uma rodada de ajustes que não os repete fica com os de antes."""
    given = cast(Mapping[str, Any] | None, plan.get("homologation"))
    if given is None:
        return {}
    return {"mundo_demo": str(given["world"]), "testes_tela": given.get("tests")}


def _plan_forecast(view: WorldView, owner: EntityView, items: int) -> dict[str, Any]:
    """A previsão com o plano pronto (ADR-0112): as tarefas dele, pela mesma tabela da abertura. O
    que já se gastou, a tela soma da guarda. O teto sugerido é o da abertura, que já passou."""
    table = cast(Mapping[str, Any], section(view, "project")["forecast"])
    usd = round(items * float(table["ticket_usd"]), 2)
    before = json.loads(str(owner.attributes.get("previsao") or "{}"))
    return {
        "tickets": items,
        "usd": usd,
        "minutes": items * int(table["ticket_minutes"]),
        "suggested_usd": before.get("suggested_usd", usd),
        "plan": True,
    }


@dataclass(frozen=True)
class ProposePlan:
    """`cmd.office.project.plan.v1`: o publicador leu o `plano.yaml` da entrega do pedido do plano.
    O plano fica no projeto, à espera da aprovação; um plano novo substitui o que esperava. O plano
    que não confere volta a quem planeja, com o motivo."""

    type: str = PLAN

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        found = ticket(ctx.view, ctx.data.get("ticket_id"))
        if isinstance(found, Rejection):
            return found
        number = found.attributes["numero"]
        project_id = found.attributes.get("projeto")
        if project_id is None or found.attributes.get("funcao") != PLAN_FUNCTION:
            return Rejection("not_plan", f"o pedido {number} não é o plano de um projeto")
        if found.attributes.get("estado") != DELIVERED:
            return Rejection("wrong_state", f"o pedido {number} não está entregue")
        owner = project(ctx.view, project_id)
        if isinstance(owner, Rejection):
            return owner
        if owner.attributes.get("estado") != PLANNING:
            return Rejection("wrong_state", f"o projeto está {owner.attributes.get('estado')}")
        plan = cast(Mapping[str, Any], ctx.data["plan"])
        problem = plan_problem(ctx.view, owner, plan)
        if problem is not None:  # volta a quem planeja, com o motivo
            send_back(ctx.view, found, "plano", f"O plano não confere: {problem}.", ops)
            return None
        board = the_board(ctx.view)
        if isinstance(board, Rejection):
            return board
        for old in plan_items(ctx.view, owner.entity_id):  # um plano novo substitui o que esperava
            ops.despawn(old.entity_id, "plano_novo")
        items = cast(list[Mapping[str, Any]], plan["tickets"])
        for order, item in enumerate(items, start=1):
            ops.spawn(
                SpawnDef(
                    f"plano-{int(cast(int, number)):03d}-{order:02d}",
                    PLAN_ITEM,
                    container_id=board.entity_id,
                    display_name=str(item["title"])[:64],
                    attributes={
                        "projeto": owner.entity_id,
                        "ordem": order,
                        "chave": str(item["id"]),
                        "titulo": str(item["title"]),
                        "descricao": str(item.get("description") or ""),
                        "aceite": str(item["acceptance"]),
                        "tamanho": str(item["size"]),
                        "funcao": str(item["function"]),
                        "depende": " ".join(cast(list[str], item.get("depends") or ())) or None,
                        "alcada": " ".join(cast(list[str], item.get("clearance") or ())) or None,
                        **_story_fields(item),
                    },
                )
            )
        summary = str(plan.get("summary") or "")
        ops.set_attributes(
            owner.entity_id,
            visible={
                "plano": len(items),
                "plano_resumo": summary or None,
                "previsao": json.dumps(_plan_forecast(ctx.view, owner, len(items))),
                **_scene(plan),
            },
        )
        event: dict[str, Any] = {
            "project_id": owner.entity_id,
            "ticket_id": found.entity_id,
            "tickets": len(items),
        }
        if summary:
            event["summary"] = summary
        ops.emit("campsverso.office.project.plan_proposed.v1", event)
        return None


def approve(view: WorldView, ops: WorldOps, found: EntityView, by: str, via: str) -> None:
    """Aprova o plano do projeto: os pedidos nascem na ordem dele, com as dependências trocadas
    pelos números, e o projeto passa a "em andamento". O pedido do plano é aceito aqui, a não ser
    que tenha o PR aberto: aí a aprovação é a quarta trava dele, e ele vira "aceito" quando o
    publicador o mescla no ramo do projeto."""
    board = the_board(view)
    assert not isinstance(board, Rejection)
    numbers: dict[str, int] = {}
    created: list[int] = []
    for item in plan_items(view, found.entity_id):
        a = item.attributes
        fields = {
            "title": str(a["titulo"]),
            "description": str(a.get("descricao") or ""),
            "acceptance": str(a["aceite"]),
            "size": str(a["tamanho"]),
        }
        number = spawn_ticket(
            ops,
            board.entity_id,
            by,
            fields,
            project=found.entity_id,
            function=str(a["funcao"]),
            depends=[numbers[need] for need in words(a.get("depende"))],
            clearance=words(a.get("alcada")),
            phase=None if a.get("fase") is None else str(a["fase"]),
            stories=words(a.get("historias")),
        )
        numbers[str(a["chave"])] = number
        created.append(number)
        ops.despawn(item.entity_id, "plano_aprovado")
    pedidos = " ".join([*words(found.attributes.get("pedidos")), *(str(n) for n in created)])
    ops.set_attributes(
        found.entity_id,
        visible={"estado": RUNNING, "pedidos": pedidos},
        hidden={APPROVED_DAY: view.day},
    )
    plan_number = found.attributes["pedido_plano"]
    plan_ticket = next((t for t in tickets(view) if t.attributes["numero"] == plan_number), None)
    if plan_ticket is not None and plan_ticket.attributes.get("estado") == DELIVERED:
        if plan_ticket.attributes.get("pr_estado") == PR_OPEN:  # o aceite, preso ao topo do ramo
            approve_delivery(plan_ticket, by, ops)
        else:
            accept(plan_ticket, by, ops)
    ops.emit(
        "campsverso.office.project.planned.v1",
        {"project_id": found.entity_id, "by": by, "via": via, "numbers": created},
    )


def _waiting_plan(ctx: ActionContext) -> EntityView | Rejection:
    found = project(ctx.view, ctx.params.get("target"))
    if isinstance(found, Rejection):
        return found
    if found.attributes.get("estado") != PLANNING:
        return Rejection("wrong_state", f"o projeto está {found.attributes.get('estado')}")
    if not found.attributes.get("plano"):
        return Rejection("no_plan", "o plano do projeto ainda não chegou")
    return found


@dataclass(frozen=True)
class ApprovePlan(OfficeAction):
    """O proprietário aprova o plano do projeto na tela (o N2; ADR-0106, decisão 4)."""

    name: str = "approve_plan"

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = _waiting_plan(ctx)
        return found if isinstance(found, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = _waiting_plan(ctx)
        assert not isinstance(found, Rejection)
        approve(ctx.view, ops, found, ctx.avatar_id, "tela")


@dataclass(frozen=True)
class ArchiveProject(OfficeAction):
    """O proprietário arquiva o projeto: os pedidos dele que não foram aceitos saem junto."""

    name: str = "archive_project"
    closers: tuple[Callable[[WorldView, WorldOps, str], None], ...] = ()

    def _found(self, ctx: ActionContext) -> EntityView | Rejection:
        found = project(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        state = found.attributes.get("estado")
        if state in (PROJECT_ARCHIVED, PROMOTED):
            return Rejection("wrong_state", f"o projeto já foi {state}")
        return found

    def _comment(self, ctx: ActionContext) -> str | Rejection:
        return text(ctx.params, "comment", 500, required=False)

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = self._found(ctx)
        if isinstance(found, Rejection):
            return found
        comment = self._comment(ctx)
        return comment if isinstance(comment, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found, comment = self._found(ctx), self._comment(ctx)
        assert not isinstance(found, Rejection)
        assert not isinstance(comment, Rejection)
        why = comment or f"O projeto {found.display_name} foi arquivado."
        for other in tickets(ctx.view):
            if other.attributes.get("projeto") == found.entity_id and other.attributes.get(
                "estado"
            ) not in (ACCEPTED, ARCHIVED):
                archive(ctx.view, other, why, ctx.avatar_id, ops)
        for close in self.closers:  # a reunião e as perguntas abertas (o M37)
            close(ctx.view, ops, found.entity_id)
        ops.set_attributes(found.entity_id, visible={"estado": PROJECT_ARCHIVED})
        event: dict[str, Any] = {"project_id": found.entity_id, "by": ctx.avatar_id}
        if comment:
            event["comment"] = comment
        ops.emit("campsverso.office.project.archived.v1", event)


PROJECT_ACTIONS: tuple[OfficeAction, ...] = (
    OpenProject(),
    ApprovePlan(),
    AdjustProject(),
)
# O `archive_project` nasce em `openings.py`, com o que fecha a reunião e as perguntas do projeto.
PROJECT_COMMANDS = (ProposePlan(),)
