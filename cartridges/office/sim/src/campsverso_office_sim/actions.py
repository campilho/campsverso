"""As ações do gênero office (ADR-0078): o pedido no quadro, do gerente ao dev e de volta.

O gerente (que o humano assume) escreve o pedido e o aceita ou devolve; o dev (sempre um LLM ou um
script) o pega, trabalha na mesa e entrega. Cada papel faz só o que é dele, e o kernel recusa o
resto. A duração vem em segundos, e o kernel converte em ticks.
"""

import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, ClassVar, cast

from campsverso_cartridge_api import (
    Accepted,
    ActionContext,
    EntityView,
    Interrupt,
    Rejection,
    SpawnDef,
    Validation,
    WorldOps,
    WorldView,
)
from campsverso_office_sim.config import (
    BOARD,
    COFFEE_MACHINE,
    COPA_TABLE,
    DESK,
    DEV,
    FRIDGE,
    LIGHT_SWITCH,
    MANAGER,
    MICROWAVE,
    PROJECT,
    RESTROOM_DOOR,
    SOFA,
    TICKET,
    TRASH,
    WATER_COOLER,
    at_lunch,
    functions_of,
    lunch_end,
    lunch_tail,
    section,
    tick_ms,
    words,
)
from campsverso_office_sim.systems import (
    LIGHT_SWITCHED,
    RESTED,
    SUMMON_REASON,
    end_summon,
    summon_of,
)

# Os estados do pedido, no atributo `estado`.
TODO, DOING, DELIVERED, ACCEPTED = "a_fazer", "fazendo", "entregue", "aceito"
# O pedido arquivado pelo gerente (a emenda da ADR-0093 de 28/nov): fora do quadro vivo, sem dev.
ARCHIVED = "arquivado"
# O pedido estacionado (o M32, ADR-0103, decisão 4): fora do trabalho do dev, à espera do gerente.
PARKED = "travado"
# A conta do laboratório sem crédito (a ADR-0112). No pedido estacionado por ela, e no dev que a
# usa, que não pega outro pedido até alguém pôr crédito ou o dia virar.
NO_CREDIT = "sem_credito"
NO_CREDIT_DAY = "sem_credito_dia"
# No pedido devolvido (oculto): quem o fez, e para quem ele voltou sem ninguém escolher (ADR-0113).
BACK_TO = "volta_a"
ACCOUNTS = {
    "anthropic": "da Anthropic",
    "openai": "da OpenAI",
    "google": "do Google",
    "deepseek": "da DeepSeek",
    "openrouter": "da OpenRouter",
}
# Os estados do projeto (o M35, ADR-0106), no atributo `estado` dele. Os pedidos de um projeto
# pausado ou arquivado não saem do quadro para ninguém.
PLANNING, RUNNING, HOMOLOGATED = "planejando", "em_andamento", "homologado"
PROMOTED, PROJECT_PAUSED, PROJECT_ARCHIVED = "promovido", "pausado", "arquivado"
PROJECT_WORKING = (PLANNING, RUNNING, HOMOLOGATED)
# Antes do plano (o M37, ADR-0108): a reunião de abertura, as perguntas ao proprietário, a
# especificação sendo escrita e os limites, que ele escolhe. O projeto ainda não tem pedidos.
OPENING, ASKING, SPECIFYING, LIMITS = "abertura", "perguntas", "especificando", "limites"
PROJECT_BEFORE = (OPENING, ASKING, SPECIFYING, LIMITS)
# A mão aberta e a mão de um pedido arquivado em andamento (o cancelar, ADR-0103, decisão 14).
HAND_OPEN_STATE, HAND_CANCELLED = "aberta", "cancelada"
SIZES = ("P", "M", "G")
# O que o arquivo do pedido e a devolução limpam da sessão (o M32, `sessions.py`): a sessão aberta
# e o bloqueio. A devolução traz o comentário do gerente, que é a novidade da próxima sessão.
SESSION_CLEARED: dict[str, Any] = {
    "sessao": None,
    "bloqueio": None,
    "sessao_jeito": None,
    "trava": None,
    "pausa_pedida": None,
}
PR_OPEN = "aberto"
PLAN_FUNCTION = "planejar"  # a função de quem escreve o plano de um projeto (o M35)
SCREEN_FUNCTION = "tela"  # a de quem cuida do que o usuário vê (a ADR-0114)
# O desenho antes do plano (o M38, ADR-0110): todo dev chamado à abertura desenha a parte dele, e
# a função não está em ficha nenhuma: o pedido de desenho já diz para quem é.
DESIGN_FUNCTION = "desenhar"
# As travas da integração de um pedido de projeto (o M35, ADR-0106), presas ao topo do ramo: um
# commit novo ou uma devolução as desfaz.
GATES_CLEARED: dict[str, Any] = {
    "revisao_topo": None,
    "revisao_veredito": None,
    "revisao_graves": None,
    "revisao_texto": None,  # os achados, para o gerente decidir o aceite
    "aceite_topo": None,
    "aceite_por": None,
    "escalado": None,
    "com_dono": None,  # o proprietário disse que vê na tela (`owner.py`)
    "rota": None,  # a reunião de rota da entrega que travou (`meetings.py`, o M37)
}


def role(view: WorldView, avatar_id: str) -> str | None:
    value = view.entity(avatar_id).attributes.get("papel")
    return None if value is None else str(value)


def manager(view: WorldView) -> str:
    """O gerente do elenco: quem assina o que vem de fora em nome dele (o aceite e a devolução do
    GitHub, ADR-0083; a resposta pelo telefone, o M29)."""
    managers = sorted(
        e.entity_id for e in view.entities("avatar") if role(view, e.entity_id) == MANAGER
    )
    return managers[0] if managers else MANAGER


def article(view: WorldView, avatar_id: str) -> str:
    """O artigo do nome do avatar, "o" ou "a" (ADR-0096): o atributo `artigo`, que o elenco do
    cenário dá; sem ele, "o". Serve também de terminação: "convocado", "convocada"."""
    return "a" if view.entity(avatar_id).attributes.get("artigo") == "a" else "o"


def the(view: WorldView, avatar_id: str) -> str:
    """O nome com o artigo, nas falas do kernel: "o Kenji", "a Lívia"."""
    return f"{article(view, avatar_id)} {view.entity(avatar_id).display_name or avatar_id}"


def of(view: WorldView, avatar_id: str) -> str:
    """O nome com a preposição: "do Kenji", "da Lívia"."""
    return "d" + the(view, avatar_id)


def adjacent(view: WorldView, avatar_id: str, entity: EntityView) -> bool:
    me = view.entity(avatar_id).position
    return me is not None and entity.position is not None and me.chebyshev(entity.position) <= 1


def the_board(view: WorldView) -> EntityView | Rejection:
    boards = view.entities(BOARD)
    return boards[0] if boards else Rejection("invalid_params", "não há quadro")


def desk_of(view: WorldView, avatar_id: str) -> EntityView | None:
    """A mesa do avatar (o atributo `dono`), ou a primeira, se nenhuma tem dono."""
    desks = view.entities(DESK)
    mine = [d for d in desks if d.attributes.get("dono") == avatar_id]
    return (mine or list(desks) or [None])[0]


def devs(view: WorldView) -> list[str]:
    """Os devs do elenco, pelo id."""
    return sorted(e.entity_id for e in view.entities("avatar") if e.attributes.get("papel") == DEV)


def open_to(entity: EntityView, avatar_id: str) -> bool:
    """O pedido que o dev pode pegar (ADR-0093, decisão 8): o dele, ou o de ninguém."""
    return entity.attributes.get("para") in (None, avatar_id)


def account_name(account: object) -> str:
    """A conta de um laboratório, com a preposição: "do Google"."""
    return ACCOUNTS.get(str(account), f"de {account}")


def blocked(view: WorldView, entity: EntityView, avatar_id: str) -> str | None:
    """Por que o dev não pode pegar este pedido "a fazer" (o M35, ADR-0106), ou `None`: o pedido
    de outra função, o que espera outros pedidos serem aceitos, e o de um projeto parado. O pedido
    solto, sem projeto nem função, fica como antes. O dev com a conta sem crédito não pega nenhum
    (a ADR-0112): cada sessão falharia, e ele estacionaria o quadro inteiro."""
    number = entity.attributes["numero"]
    dry = view.entity(avatar_id).attributes.get(NO_CREDIT)
    if dry is not None:
        return f"a conta {account_name(dry)} está sem crédito"
    function = entity.attributes.get("funcao")
    mine = functions_of(view, avatar_id)
    if (
        function is not None
        and function != DESIGN_FUNCTION
        and mine is not None
        and str(function) not in mine
    ):
        return f"o pedido {number} é de quem tem a função {function}"
    project = entity.attributes.get("projeto")
    if project is not None:
        state = next(
            (p.attributes.get("estado") for p in view.entities(PROJECT) if p.entity_id == project),
            None,
        )
        if state not in PROJECT_WORKING:
            return f"o projeto do pedido {number} está {state or 'fora do quadro'}"
    numbers = {int(cast(int, t.attributes["numero"])): t for t in view.entities(TICKET)}
    for need in words(entity.attributes.get("depende")):
        other = numbers.get(int(need))
        if other is None or other.attributes.get("estado") != ACCEPTED:
            return f"o pedido {number} espera o pedido {need} ser aceito"
    return None


def tickets(view: WorldView) -> list[EntityView]:
    """Os pedidos do quadro, na ordem em que foram escritos."""
    return sorted(view.entities(TICKET), key=lambda t: int(cast(int, t.attributes["numero"])))


def ticket(view: WorldView, target: object) -> EntityView | Rejection:
    found = next((t for t in view.entities(TICKET) if t.entity_id == target), None)
    return found or Rejection("invalid_params", f"{target!r} não é um pedido")


def doing(view: WorldView, avatar_id: str) -> EntityView | None:
    """O pedido que o dev está fazendo, se há."""
    return next(
        (
            t
            for t in tickets(view)
            if t.attributes.get("estado") == DOING and t.attributes.get("dono") == avatar_id
        ),
        None,
    )


HAND_OPEN = "hand_open"  # o motivo da recusa com a mão levantada (o M29)


def waiting(entity: EntityView) -> Rejection | None:
    """O pedido com a mão levantada (o M29, `hands.py`): o dev não trabalha nele nem o entrega até
    a resposta, ou até a mão vencer."""
    if entity.attributes.get("mao") is None:
        return None
    number = entity.attributes["numero"]
    return Rejection(HAND_OPEN, f"a sua mão está levantada no pedido {number}: espere a resposta")


def total_seconds(view: WorldView, entity: EntityView) -> int:
    """O trabalho simulado do pedido, pelo tamanho (no M23, o dev-script; ADR-0078, decisão 11)."""
    sizes = cast(Mapping[str, Any], section(view, "ticket")["sizes"])
    return int(sizes[str(entity.attributes["tamanho"])]) * 60


def text(params: Mapping[str, Any], key: str, limit: int, *, required: bool) -> str | Rejection:
    raw = params.get(key, "")
    if not isinstance(raw, str):
        return Rejection("invalid_params", f"{key} precisa ser texto")
    value = raw.strip()
    if required and not value:
        return Rejection("invalid_params", f"{key} não pode ficar vazio")
    if len(value) > limit:
        return Rejection("invalid_params", f"{key} passa de {limit} caracteres")
    return value


_FIELD = re.compile(r"[a-z][a-z0-9]*(_[a-z0-9]+)*")  # o nome de um produto e o de um parâmetro


def catalogue(
    params: Mapping[str, Any], limits: Mapping[str, Any]
) -> tuple[str | None, str | None] | Rejection:
    """O produto do pedido e os parâmetros dele (ADR-0109), opcionais: o gênero confere só a forma.
    Que produtos existem, e o que cada um pede, é regra do cenário que os tem. Os parâmetros
    voltam como um JSON de chaves ordenadas, porque um atributo é um valor simples."""
    product, raw = params.get("product"), params.get("parameters")
    if product in (None, ""):
        if raw:
            return Rejection("invalid_params", "parameters vem com o product")
        return None, None
    if not isinstance(product, str) or len(product) > 64 or not _FIELD.fullmatch(product):
        return Rejection("invalid_params", "product é o nome de um produto, em snake_case")
    if raw is None:
        return product, None
    if not isinstance(raw, Mapping):
        return Rejection("invalid_params", "parameters é uma lista de nomes com valores")
    given = cast(Mapping[object, object], raw)
    many, longest = int(limits["parameters_max"]), int(limits["parameter_max"])
    if len(given) > many:
        return Rejection("invalid_params", f"parameters passa de {many} campos")
    for name, value in given.items():
        if not isinstance(name, str) or len(name) > 64 or not _FIELD.fullmatch(name):
            return Rejection("invalid_params", f"o parâmetro {name!r} precisa ser em snake_case")
        if not isinstance(value, str | int | float) or (
            isinstance(value, float) and not math.isfinite(value)
        ):
            return Rejection("invalid_params", f"{name} é um texto, um número, ou sim ou não")
        if isinstance(value, str) and len(value) > longest:
            return Rejection("invalid_params", f"{name} passa de {longest} caracteres")
    return product, json.dumps(given, ensure_ascii=False, sort_keys=True) if given else None


@dataclass(frozen=True)
class OfficeAction:
    """Uma ação do escritório: um lugar e uma duração em segundos. Quem pode fazê-la está na
    tabela dos papéis do `office.yaml`, e o kernel confere pela ficha (o M34, ADR-0105)."""

    name: str = ""
    # O dev e o gerente mexem nos mesmos pedidos: a conferência se repete na conclusão (ADR-0072).
    shared: ClassVar[bool] = True

    def check(self, ctx: ActionContext) -> Rejection | None:
        raise NotImplementedError

    def recheck(self, ctx: ActionContext) -> Rejection | None:
        return self.check(ctx) if self.shared else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        raise NotImplementedError

    def seconds(self, ctx: ActionContext) -> float:
        return float(section(ctx.view, "actions", self.name)["seconds"])

    def validate(self, ctx: ActionContext) -> Validation:
        rejection = self.check(ctx)
        if rejection is not None:
            return rejection
        interrupt = cast(Interrupt, section(ctx.view, "actions", self.name)["interrupt"])
        return Accepted(0, interrupt, seconds=self.seconds(ctx))

    def complete(self, ctx: ActionContext, ops: WorldOps) -> None:
        self.apply(ctx, ops)

    def interrupted(self, ctx: ActionContext, ops: WorldOps, elapsed_ticks: int) -> None:
        pass


def _at_board(ctx: ActionContext) -> EntityView | Rejection:
    board = the_board(ctx.view)
    if isinstance(board, Rejection):
        return board
    if not adjacent(ctx.view, ctx.avatar_id, board):
        return Rejection("not_adjacent", "longe do quadro")
    return board


at_board = _at_board  # o quadro, para as ações do projeto (`projects.py`)


def _at_desk(ctx: ActionContext) -> Rejection | None:
    desk = desk_of(ctx.view, ctx.avatar_id)
    if desk is None:
        return Rejection("invalid_params", "não há mesa")
    return (
        None
        if adjacent(ctx.view, ctx.avatar_id, desk)
        else Rejection("not_adjacent", "longe da mesa")
    )


def _delivered(ctx: ActionContext) -> EntityView | Rejection:
    """O pedido entregue que o gerente vai aceitar ou devolver."""
    found = ticket(ctx.view, ctx.params.get("target"))
    if isinstance(found, Rejection):
        return found
    state = found.attributes.get("estado")
    if state != DELIVERED:
        number = found.attributes["numero"]
        # Dois cliques em aceitar saíam juntos da fila; o segundo dizia "não foi entregue" (18/nov).
        why = "já foi aceito" if state == ACCEPTED else "ainda não foi entregue"
        return Rejection("wrong_state", f"o pedido {number} {why}")
    return found


def choice(params: Mapping[str, Any], key: str, allowed: object) -> str | Rejection | None:
    """Uma escolha da prancheta, entre as que o cartucho oferece; vazia, o padrão do mundo."""
    raw = params.get(key)
    if raw is None or raw == "":
        return None
    options = [str(o) for o in cast(list[Any], allowed or [])]
    if raw not in options:
        return Rejection("invalid_params", f"{key} é um de {options}")
    return str(raw)


# Os perfis das mãos (o M38, ADR-0110): o de executar, de cada pedido, e o de planejar, do desenho,
# do plano e da volta que passa da conta. A ficha diz o modelo e o esforço de cada um; o pedido diz
# só qual vale, e sem ele vale o da função.
EXECUTE_PROFILE = "executar"
PLAN_PROFILE = "planejar"
PROFILES = (EXECUTE_PROFILE, PLAN_PROFILE)


def system(
    params: Mapping[str, Any], systems: Mapping[str, Any]
) -> tuple[str | None, str | None] | Rejection:
    """O sistema do pedido (ADR-0093, decisão 18): o harness e o modelo, conferidos como par. Sem
    harness, nenhum dos dois (o padrão do dev); o harness sem o modelo leva o primeiro da lista
    dele; o modelo sozinho, não."""
    harness = choice(params, "harness", list(systems))
    if isinstance(harness, Rejection):
        return harness
    if harness is None:
        if params.get("model") not in (None, ""):
            return Rejection("invalid_params", "o modelo vem com quem programa (harness)")
        return None, None
    models = [str(m) for m in cast(list[Any], systems[harness] or [])]
    model = choice(params, "model", models)
    if isinstance(model, Rejection):
        return Rejection("invalid_params", f"o {harness} programa com um de {models}")
    return harness, model if model is not None else models[0]


@dataclass(frozen=True)
class WriteTicket(OfficeAction):
    """O gerente escreve um pedido no quadro: o título, a descrição, o teste de aceite e o
    tamanho; e, se quiser, quem programa e o modelo (ADR-0089)."""

    name: str = "write_ticket"

    def _fields(self, ctx: ActionContext) -> dict[str, str | None] | Rejection:
        limits = section(ctx.view, "ticket")
        found: dict[str, str | None] = {}
        for key, limit, required in (
            ("title", "title_max", True),
            ("description", "description_max", False),
            ("acceptance", "acceptance_max", False),
        ):
            value = text(ctx.params, key, int(limits[limit]), required=required)
            if isinstance(value, Rejection):
                return value
            found[key] = value
        size = ctx.params.get("size", "P")
        if size not in SIZES:
            return Rejection("invalid_params", f"size é um de {list(SIZES)}")
        found["size"] = str(size)
        picked = system(ctx.params, cast(Mapping[str, Any], limits.get("systems") or {}))
        if isinstance(picked, Rejection):
            return picked
        found["harness"], found["model"] = picked
        profile = choice(ctx.params, "profile", PROFILES)
        if isinstance(profile, Rejection):
            return profile
        found["profile"] = profile
        wanted = catalogue(ctx.params, limits)
        if isinstance(wanted, Rejection):
            return wanted
        found["product"], found["parameters"] = wanted
        # Para quem e para todos (ADR-0093, decisão 8): um dev do elenco, ou uma ficha para cada.
        cast_devs = devs(ctx.view)
        assignee = ctx.params.get("assignee")
        everyone = ctx.params.get("everyone")
        if everyone not in (None, False, True):
            return Rejection("invalid_params", "everyone é sim ou não")
        if assignee in (None, ""):
            found["assignee"] = None
        elif everyone:
            return Rejection("invalid_params", "o pedido é para todos ou para um dev, não os dois")
        elif assignee not in cast_devs:
            return Rejection("invalid_params", f"assignee é um dev do elenco: {cast_devs}")
        else:
            found["assignee"] = str(assignee)
        found["everyone"] = "sim" if everyone else None
        return found

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = _at_board(ctx)
        if isinstance(board, Rejection):
            return board
        fields = self._fields(ctx)
        return fields if isinstance(fields, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        board, fields = _at_board(ctx), self._fields(ctx)
        assert not isinstance(board, Rejection)
        assert not isinstance(fields, Rejection)
        if fields["everyone"] is None:
            self._spawn(ctx, ops, board, fields, fields["assignee"], None)
            return
        # Para todos: uma ficha por dev, com o mesmo texto, ligadas pelo grupo do primeiro número.
        group: str | None = None
        for dev in devs(ctx.view):
            number = self._spawn(ctx, ops, board, fields, dev, group)
            group = group or f"grupo-{number:03d}"

    def _spawn(
        self,
        ctx: ActionContext,
        ops: WorldOps,
        board: EntityView,
        fields: Mapping[str, str | None],
        assignee: str | None,
        group: str | None,
    ) -> int:
        """Uma ficha no quadro e o fato dela; devolve o número."""
        return spawn_ticket(
            ops,
            board.entity_id,
            ctx.avatar_id,
            fields,
            assignee=assignee,
            group=group,
            everyone=fields["everyone"] is not None,
        )


def spawn_ticket(
    ops: WorldOps,
    board_id: str,
    author: str,
    fields: Mapping[str, str | None],
    *,
    assignee: str | None = None,
    group: str | None = None,
    everyone: bool = False,
    project: str | None = None,
    function: str | None = None,
    depends: Sequence[int] = (),
    clearance: Sequence[str] = (),
    phase: str | None = None,
    stories: Sequence[str] = (),
    repairs: str | None = None,
) -> int:
    """Uma ficha no quadro e o fato dela; devolve o número. Escrita pelo gerente (`WriteTicket`)
    ou nascida do plano aprovado de um projeto (o M35, `projects.py`), com o projeto, a função de
    quem pega, as dependências e os caminhos da segunda classe da constituição."""
    number = ops.next_seq("pedido")
    ticket_id = f"pedido-{number:03d}"
    group = group or (f"grupo-{number:03d}" if everyone else None)
    attributes: dict[str, Any] = {
        "numero": number,
        "titulo": fields["title"],
        "descricao": fields["description"],
        "aceite": fields["acceptance"],
        "tamanho": fields["size"],
        "estado": TODO,
        "autor": author,
        "dono": None,
        "trabalho": 0,
        "comentario": None,
        "patch": None,  # a referência da entrega da oficina (ADR-0080)
    }
    # Quem programa e o modelo (ADR-0089), para quem e o grupo (ADR-0093), o projeto (o M35), só
    # quando há: sem eles, o padrão, e o pedido fica igual ao de antes.
    chosen: dict[str, Any] = {
        "maos": fields.get("harness"),
        "modelo": fields.get("model"),
        "perfil": fields.get("profile"),
        "para": assignee,
        "grupo": group,
        "projeto": project,
        "funcao": function,
        "depende": " ".join(str(n) for n in depends) or None,
        "alcada": " ".join(clearance) or None,
        "fase": phase,
        "historias": " ".join(stories) or None,
        "produto": fields.get("product"),
        "parametros": fields.get("parameters"),
        "conserta_topo": repairs,  # a ponta que falhou na homologação (a ADR-0112)
    }
    attributes.update({k: v for k, v in chosen.items() if v is not None})
    ops.spawn(
        SpawnDef(
            ticket_id,
            TICKET,
            container_id=board_id,
            display_name=_name(str(fields["title"])),
            attributes=attributes,
        )
    )
    created: dict[str, Any] = {
        "ticket_id": ticket_id,
        "number": number,
        "title": fields["title"],
        "description": fields["description"],
        "acceptance": fields["acceptance"],
        "size": fields["size"],
        "author": author,
    }
    optional: dict[str, Any] = {
        "harness": fields.get("harness"),
        "model": fields.get("model"),
        "profile": fields.get("profile"),
        "assignee": assignee,
        "group": group,
        "project": project,
        "function": function,
        "depends": list(depends) or None,
        "clearance": list(clearance) or None,
        "phase": phase,
        "stories": list(stories) or None,
        "product": fields.get("product"),
        "parameters": json.loads(fields.get("parameters") or "null"),
    }
    created.update({k: v for k, v in optional.items() if v is not None})
    ops.emit("campsverso.office.ticket.created.v1", created)
    return number


@dataclass(frozen=True)
class TakeTicket(OfficeAction):
    """O dev pega um pedido do quadro: o escolhido, ou o mais antigo a fazer. Um de cada vez, e só
    o dele ou o de ninguém (ADR-0093, decisão 8)."""

    name: str = "take_ticket"

    def _ticket(self, ctx: ActionContext) -> EntityView | Rejection:
        target = ctx.params.get("target")
        if target is None:
            todo = [
                t
                for t in tickets(ctx.view)
                if t.attributes.get("estado") == TODO
                and open_to(t, ctx.avatar_id)
                and blocked(ctx.view, t, ctx.avatar_id) is None
            ]
            return todo[0] if todo else Rejection("no_ticket", "não há pedido a fazer")
        found = ticket(ctx.view, target)
        if isinstance(found, Rejection):
            return found
        number = found.attributes["numero"]
        if found.attributes.get("estado") != TODO:
            return Rejection("wrong_state", f"o pedido {number} não está a fazer")
        if not open_to(found, ctx.avatar_id):
            owner = str(found.attributes["para"])
            return Rejection("not_allowed", f"o pedido {number} é {of(ctx.view, owner)}")
        why = blocked(ctx.view, found, ctx.avatar_id)
        if why is not None:  # o M35: a função, as dependências e o projeto parado
            return Rejection("not_ready", why)
        return found

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = _at_board(ctx)
        if isinstance(board, Rejection):
            return board
        if doing(ctx.view, ctx.avatar_id) is not None:
            return Rejection("busy", "já há um pedido em andamento: um de cada vez")
        found = self._ticket(ctx)
        return found if isinstance(found, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = self._ticket(ctx)
        assert not isinstance(found, Rejection)
        ops.set_attributes(
            found.entity_id,
            visible={
                "estado": DOING,
                "dono": ctx.avatar_id,
                "fazendo_desde": ctx.view.tick,  # a ficha diz há quanto tempo (a tela 6)
            },
        )
        ops.emit(
            "campsverso.office.ticket.taken.v1",
            {
                "ticket_id": found.entity_id,
                "number": int(cast(int, found.attributes["numero"])),
                "by": ctx.avatar_id,
            },
        )


@dataclass(frozen=True)
class Work(OfficeAction):
    """O dev trabalha no pedido, na mesa. A ação é `partial`: parar no meio (o almoço, o fim do
    expediente, outra ação) guarda o que foi feito (ADR-0052). No M23 o trabalho é simulado.

    `seconds` limita o bloco desta vez: o dev-script trabalha um minuto por vez e, entre um bloco
    e outro, responde a quem falou com ele (interromper na hora em que alguém fala fica para o
    M24)."""

    name: str = "work"

    def _check(self, ctx: ActionContext) -> Rejection | None:
        rejection = _at_desk(ctx)
        if rejection is not None:
            return rejection
        mine = doing(ctx.view, ctx.avatar_id)
        if mine is None:
            return Rejection("no_ticket", "pegue um pedido no quadro antes")
        hand = waiting(mine)
        if hand is not None:
            return hand
        if self._left(ctx, mine) <= 0:
            return Rejection("done", "o trabalho deste pedido acabou: entregue")
        return None

    def _left(self, ctx: ActionContext, entity: EntityView) -> int:
        return total_seconds(ctx.view, entity) - int(
            cast(int, entity.attributes.get("trabalho", 0))
        )

    def _chunk(self, ctx: ActionContext, entity: EntityView) -> int:
        """Os segundos desta vez: o que falta, ou menos, se a proposta pediu um bloco."""
        left = self._left(ctx, entity)
        cap = ctx.params.get("seconds")
        whole = isinstance(cap, int) and not isinstance(cap, bool) and cap >= 1
        return min(left, int(cast(int, cap))) if whole else left

    def check(self, ctx: ActionContext) -> Rejection | None:
        cap = ctx.params.get("seconds")
        if cap is not None and (not isinstance(cap, int) or isinstance(cap, bool) or cap < 1):
            return Rejection(
                "invalid_params", "seconds é um número inteiro de segundos, a partir de 1"
            )
        return self._check(ctx)

    def seconds(self, ctx: ActionContext) -> float:
        mine = doing(ctx.view, ctx.avatar_id)
        return 1.0 if mine is None else float(self._chunk(ctx, mine))

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        mine = doing(ctx.view, ctx.avatar_id)
        if mine is not None:
            done = int(cast(int, mine.attributes.get("trabalho", 0))) + self._chunk(ctx, mine)
            ops.set_attributes(mine.entity_id, visible={"trabalho": done})

    def interrupted(self, ctx: ActionContext, ops: WorldOps, elapsed_ticks: int) -> None:
        mine = doing(ctx.view, ctx.avatar_id)
        if mine is None:
            return
        done = int(cast(int, mine.attributes.get("trabalho", 0)))
        worked = min(
            total_seconds(ctx.view, mine), done + elapsed_ticks * tick_ms(ctx.view) // 1000
        )
        ops.set_attributes(mine.entity_id, visible={"trabalho": worked})


@dataclass(frozen=True)
class Deliver(OfficeAction):
    """O dev entrega o pedido em que acabou de trabalhar: ele vai para "entregue" e espera o
    gerente."""

    name: str = "deliver"

    def check(self, ctx: ActionContext) -> Rejection | None:
        rejection = _at_desk(ctx)
        if rejection is not None:
            return rejection
        mine = doing(ctx.view, ctx.avatar_id)
        if mine is None:
            return Rejection("no_ticket", "não há pedido em andamento")
        hand = waiting(mine)
        if hand is not None:
            return hand
        if _patch(ctx.params.get("patch")) is not None:
            return None  # quem entrega um patch da oficina não precisa do tempo simulado (ADR-0080)
        if int(cast(int, mine.attributes.get("trabalho", 0))) < total_seconds(ctx.view, mine):
            return Rejection("not_done", "o trabalho deste pedido ainda não acabou")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        mine = doing(ctx.view, ctx.avatar_id)
        assert mine is not None
        patch = _patch(ctx.params.get("patch"))
        visible: dict[str, Any] = {"estado": DELIVERED}
        if patch is not None:
            visible["patch"] = patch["ref"]  # o quadro mostra o "ver o patch" (ADR-0080)
        ops.set_attributes(mine.entity_id, visible=visible)
        data: dict[str, Any] = {
            "ticket_id": mine.entity_id,
            "number": int(cast(int, mine.attributes["numero"])),
            "by": ctx.avatar_id,
            "worked_seconds": int(cast(int, mine.attributes.get("trabalho", 0))),
        }
        if patch is not None:
            data["patch"] = patch
        ops.emit("campsverso.office.ticket.delivered.v1", data)


def _patch(raw: object) -> dict[str, Any] | None:
    """O resumo do patch da oficina, quando a entrega o traz (ADR-0080). O patch fica no depósito
    de entregas; o mundo guarda só a referência e o resumo. Um resumo malformado fica de fora."""
    if not isinstance(raw, Mapping):
        return None
    patch = cast(Mapping[str, Any], raw)
    ref, base = patch.get("ref"), patch.get("base")
    files = patch.get("files")
    added, removed = patch.get("added"), patch.get("removed")
    if not (isinstance(ref, str) and isinstance(base, str) and isinstance(files, list)):
        return None
    if not (isinstance(added, int) and isinstance(removed, int)):
        return None
    names = [str(f) for f in cast(list[Any], files)][:200]
    return {"ref": ref, "base": base, "files": names, "added": added, "removed": removed}


def mind_only_projects(ctx: ActionContext, found: EntityView) -> Rejection | None:
    """A alçada da mente do gerente (o M35): aceitar, devolver e dividir só valem para a entrega de
    um projeto que está andando. O pedido solto, e o do projeto pausado, são do proprietário."""
    if ctx.controller is None or ctx.controller.type != "llm":
        return None
    target = found.attributes.get("projeto")
    if target is not None:
        owner = next((p for p in ctx.view.entities(PROJECT) if p.entity_id == target), None)
        if owner is not None and owner.attributes.get("estado") in PROJECT_WORKING:
            return None
    number = found.attributes["numero"]
    return Rejection("not_allowed", f"o pedido {number} quem decide é o proprietário")


@dataclass(frozen=True)
class AcceptTicket(OfficeAction):
    """O gerente aceita um pedido entregue: ele está pronto. Num pedido de projeto com o PR aberto
    (o M35), o aceite é a quarta trava: fica preso ao topo do ramo, e o pedido vira "aceito" quando
    o publicador o mescla no ramo do projeto."""

    name: str = "accept_ticket"

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = _at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = _delivered(ctx)
        if isinstance(found, Rejection):
            return found
        mine = mind_only_projects(ctx, found)
        if mine is not None:
            return mine
        if found.attributes.get("projeto") is not None:
            return self.gate(found) or self._unread(ctx, found)
        if found.attributes.get("pr_estado") == PR_OPEN:  # o aceite é mesclar (ADR-0083)
            number, pr = found.attributes["numero"], found.attributes["pr"]
            return Rejection("pr_open", f"o pedido {number} se aceita mesclando o PR #{pr}")
        return None

    def _unread(self, ctx: ActionContext, found: EntityView) -> Rejection | None:
        """A mente só aceita a entrega que o revisor, de outra família, já leu neste commit."""
        a = found.attributes
        if ctx.controller is None or ctx.controller.type != "llm" or a.get("pr_estado") != PR_OPEN:
            return None
        if a.get("revisao_topo") == a.get("pr_topo"):
            return None
        return Rejection(
            "not_reviewed", f"o revisor ainda não leu a entrega do pedido {a['numero']}"
        )

    def gate(self, found: EntityView) -> Rejection | None:
        """O que impede o aceite da entrega de um projeto."""
        a, number = found.attributes, found.attributes["numero"]
        if a.get("pr_estado") != PR_OPEN:
            if a.get("patch") is None:
                return None  # sem oficina nem publicador, o pedido se aceita no quadro
            return Rejection("pr_pending", f"a entrega do pedido {number} ainda não virou um PR")
        if a.get("funcao") == PLAN_FUNCTION:
            return Rejection("plan_ticket", "o plano se aprova na janela do projeto")
        head = a.get("pr_topo")
        if a.get("revisao_topo") == head and int(cast(int, a.get("revisao_graves") or 0)) > 0:
            return Rejection("grave_finding", f"o revisor achou algo grave no pedido {number}")
        if a.get("aceite_topo") == head:
            return Rejection("already_accepted", f"o pedido {number} já tem o aceite nesta entrega")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found = _delivered(ctx)
        assert not isinstance(found, Rejection)
        self.settle(found, ctx.avatar_id, ops)

    def settle(self, found: EntityView, by: str, ops: WorldOps) -> None:
        a = found.attributes
        if a.get("projeto") is not None and a.get("pr_estado") == PR_OPEN:
            approve_delivery(found, by, ops)
            return
        accept(found, by, ops)


def accept(found: EntityView, by: str, ops: WorldOps) -> None:
    """O pedido vira "aceito", com quem aceitou no fato."""
    ops.set_attributes(found.entity_id, visible={"estado": ACCEPTED})
    ops.emit(
        "campsverso.office.ticket.accepted.v1",
        {
            "ticket_id": found.entity_id,
            "number": int(cast(int, found.attributes["numero"])),
            "by": by,
        },
    )


def approve_delivery(found: EntityView, by: str, ops: WorldOps) -> None:
    """O aceite da entrega de um projeto, preso ao topo do ramo de agora."""
    head = str(found.attributes["pr_topo"])
    ops.set_attributes(found.entity_id, visible={"aceite_topo": head, "aceite_por": by})
    ops.emit(
        "campsverso.office.ticket.approved.v1",
        {
            "ticket_id": found.entity_id,
            "number": int(cast(int, found.attributes["numero"])),
            "by": by,
            "pull_request": int(cast(int, found.attributes["pr"])),
            "head": head,
        },
    )


# O nome de uma entidade no contrato (`entity.spawned.v1`) vai até 64 caracteres; o título do
# pedido, até 80 (`ticket.title_max`). Um título longo publicava um evento inválido, e o kernel
# parava (achado em 22/nov, ADR-0092). O título inteiro fica no atributo `titulo`.
NAME_MAX = 64


def _name(title: str) -> str:
    """O nome da ficha: o título, abreviado com reticências quando passa do limite do contrato."""
    return title if len(title) <= NAME_MAX else title[: NAME_MAX - 1].rstrip() + "…"


@dataclass(frozen=True)
class ReturnTicket(OfficeAction):
    """O gerente devolve um pedido entregue, com o comentário do que falta: ele volta para "a
    fazer", e o trabalho recomeça. Se quiser, troca quem programa a volta (ADR-0093,
    decisão 12): o harness e o modelo, como um par que o kernel confere. A volta é de quem fez
    (ADR-0113), ou, num projeto (o M35), do dev que o gerente escolher."""

    name: str = "return_ticket"

    def _comment(self, ctx: ActionContext) -> str | Rejection:
        limit = int(section(ctx.view, "ticket")["comment_max"])
        return text(ctx.params, "comment", limit, required=True)

    def _system(self, ctx: ActionContext) -> tuple[str | None, str | None] | Rejection:
        systems = cast(Mapping[str, Any], section(ctx.view, "ticket").get("systems") or {})
        return system(ctx.params, systems)

    def _assignee(self, ctx: ActionContext, found: EntityView) -> str | Rejection | None:
        """Para quem volta o pedido de um projeto: um dev da função dele, ou ninguém escolhido."""
        dev = ctx.params.get("assignee")
        if dev in (None, ""):
            return None
        if found.attributes.get("projeto") is None:
            return Rejection("invalid_params", "assignee é só do pedido de um projeto")
        if dev not in devs(ctx.view):
            return Rejection("invalid_params", f"assignee é um dev do elenco: {devs(ctx.view)}")
        function, mine = found.attributes.get("funcao"), functions_of(ctx.view, str(dev))
        if function is not None and mine is not None and str(function) not in mine:
            return Rejection(
                "invalid_params", f"{the(ctx.view, str(dev))} não tem a função {function}"
            )
        return str(dev)

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = _at_board(ctx)
        if isinstance(board, Rejection):
            return board
        found = _delivered(ctx)
        if isinstance(found, Rejection):
            return found
        mine = mind_only_projects(ctx, found)
        if mine is not None:
            return mine
        comment = self._comment(ctx)
        if isinstance(comment, Rejection):
            return comment
        assignee = self._assignee(ctx, found)
        if isinstance(assignee, Rejection):
            return assignee
        a = found.attributes
        if a.get("projeto") is not None and a.get("funcao") == PLAN_FUNCTION:
            state = next(
                (
                    p.attributes.get("estado")
                    for p in ctx.view.entities(PROJECT)
                    if p.entity_id == a["projeto"]
                ),
                None,
            )
            if state != PLANNING:
                return Rejection("wrong_state", "o plano deste projeto já foi aprovado")
        picked = self._system(ctx)
        if isinstance(picked, Rejection):
            return picked
        profile = choice(ctx.params, "profile", PROFILES)
        return profile if isinstance(profile, Rejection) else None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        found, comment, picked = _delivered(ctx), self._comment(ctx), self._system(ctx)
        assert not isinstance(found, Rejection)
        assert not isinstance(comment, Rejection)
        assert not isinstance(picked, Rejection)
        assignee = self._assignee(ctx, found)
        assert not isinstance(assignee, Rejection)
        profile = choice(ctx.params, "profile", PROFILES)
        assert not isinstance(profile, Rejection)
        give_back(
            ctx.view,
            found,
            comment,
            ctx.avatar_id,
            ops,
            assignee=assignee,
            picked=picked,
            profile=profile,
        )


def able(view: WorldView, found: EntityView, dev: str) -> bool:
    """O dev pode fazer este pedido: tem a função dele e crédito na conta. O desenho não é função de
    ficha nenhuma: é de quem o fez."""
    if view.entity(dev).attributes.get(NO_CREDIT) is not None:
        return False
    function, mine = found.attributes.get("funcao"), functions_of(view, dev)
    if function == DESIGN_FUNCTION and dev == found.attributes.get("dono"):
        return True
    return function is None or mine is None or str(function) in mine


def give_back(
    view: WorldView,
    found: EntityView,
    comment: str,
    by: str,
    ops: WorldOps,
    *,
    assignee: str | None = None,
    picked: tuple[str | None, str | None] = (None, None),
    profile: str | None = None,
) -> None:
    """Devolve a entrega com o comentário: pelo gerente, no quadro, ou pelo proprietário, na
    resposta a uma pergunta do gerente (`owner.py`). Sem um dev escolhido, volta a quem fez, que
    conhece o trabalho (ADR-0113); se essa pessoa não pode pegá-lo, fica para quem puder. O perfil
    da volta é o escolhido, ou nenhum: o da função (o M38)."""
    harness, model = picked
    maker = found.attributes.get("dono")
    back = maker if maker is not None and able(view, found, str(maker)) else None
    visible: dict[str, Any] = {
        "estado": TODO,
        "dono": None,
        "para": assignee or back,
        "trabalho": 0,
        "comentario": comment,
        "perfil": profile,
        **SESSION_CLEARED,
    }
    returned: dict[str, Any] = {
        "ticket_id": found.entity_id,
        "number": int(cast(int, found.attributes["numero"])),
        "by": by,
        "comment": comment,
    }
    if found.attributes.get("projeto") is not None:
        # O gerente olhou: as travas e a conta das voltas sozinhas recomeçam.
        visible.update({**GATES_CLEARED, "voltas": 0})
        if assignee is not None:
            returned["assignee"] = assignee
    if harness is not None:
        visible.update({"maos": harness, "modelo": model})
        returned.update({"harness": harness, "model": model})
    if profile is not None:
        returned["profile"] = profile
    hidden = {BACK_TO: None if assignee is not None else back}
    ops.set_attributes(found.entity_id, visible=visible, hidden=hidden)
    ops.emit("campsverso.office.ticket.returned.v2", returned)


def pause_project(view: WorldView, found: EntityView, ops: WorldOps) -> None:
    """O projeto do pedido fica `pausado` (o teto dele, o M35): nenhum pedido dele sai do quadro. O
    estado de antes fica guardado, para a volta."""
    target = str(found.attributes["projeto"])
    state = view.entity(target).attributes.get("estado")
    if state in PROJECT_WORKING:
        ops.set_attributes(target, visible={"estado": PROJECT_PAUSED, "antes_da_pausa": state})


def resume_project(view: WorldView, found: EntityView, ops: WorldOps) -> None:
    """Retoma o projeto pausado do pedido que o gerente soltou ou arquivou; os outros ficam como
    estão."""
    target = found.attributes.get("projeto")
    if target is None:
        return
    owner = view.entity(str(target)).attributes
    if owner.get("estado") == PROJECT_PAUSED:
        before = owner.get("antes_da_pausa") or RUNNING
        ops.set_attributes(str(target), visible={"estado": before, "antes_da_pausa": None})


@dataclass(frozen=True)
class ArchiveTicket(OfficeAction):
    """O gerente arquiva um pedido "a fazer", "fazendo" ou "entregue" (a emenda da ADR-0093 de
    28/nov): ele sai do quadro vivo sem voltar a nenhum dev. É a saída da entrega que perdeu num
    "Para todos", e do pedido que ninguém deve fazer. Desde o M32, também o cancelar (ADR-0103,
    decisão 14): o pedido em "fazendo" se arquiva, a sessão das mãos para no próximo passo, a
    entrega que chegar depois é recusada (`no_ticket`), e a mão aberta nele é cancelada. O motivo
    é opcional; o PR aberto fica marcado como fechado aqui, e o publicador o fecha no GitHub, com
    um comentário, sem que o fechamento devolva o pedido."""

    name: str = "archive_ticket"

    def _found(self, ctx: ActionContext) -> EntityView | Rejection:
        found = ticket(ctx.view, ctx.params.get("target"))
        if isinstance(found, Rejection):
            return found
        state = found.attributes.get("estado")
        if state not in (TODO, DOING, DELIVERED, PARKED):
            number = found.attributes["numero"]
            words = {
                ACCEPTED: "já foi aceito",
                ARCHIVED: "já foi arquivado",
            }
            why = words.get(str(state), f"está em {state}")
            return Rejection("wrong_state", f"o pedido {number} {why}")
        return found

    def _comment(self, ctx: ActionContext) -> str | Rejection:
        limit = int(section(ctx.view, "ticket")["comment_max"])
        return text(ctx.params, "comment", limit, required=False)

    def check(self, ctx: ActionContext) -> Rejection | None:
        board = _at_board(ctx)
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
        archive(ctx.view, found, comment, ctx.avatar_id, ops)
        if found.attributes.get("estado") == PARKED:  # o projeto que o teto pausou segue sem ele
            resume_project(ctx.view, found, ops)


def archive(
    view: WorldView,
    found: EntityView,
    comment: str,
    by: str,
    ops: WorldOps,
    *,
    close_pr: bool = True,
) -> None:
    """Arquiva o pedido: pelo gerente no quadro, ou quando um irmão do "Para todos" é mesclado ou
    tem o PR fechado (o plano do M32, §7). Com o PR aberto, o fato leva o número, e o publicador o
    fecha no GitHub; `close_pr` falso: ele já foi fechado lá."""
    visible: dict[str, Any] = {"estado": ARCHIVED, "comentario": comment or None}
    # A sessão aberta acaba com o pedido; a trava e a pausa pedida também (o M32).
    visible.update(SESSION_CLEARED)
    archived: dict[str, Any] = {
        "ticket_id": found.entity_id,
        "number": int(cast(int, found.attributes["numero"])),
        "by": by,
    }
    if comment:
        archived["comment"] = comment
    if found.attributes.get("pr_estado") == "aberto":
        # O relato do fechamento que o vigia mandar depois é recusado (`pr_not_open`): o pedido
        # arquivado não volta a "a fazer".
        visible["pr_estado"] = "fechado"
        if close_pr:
            archived["pull_request"] = int(cast(int, found.attributes["pr"]))
    hand = found.attributes.get("mao")
    if hand is not None:  # a pergunta do pedido cancelado não espera mais resposta
        visible["mao"] = None
        if view.entity(str(hand)).attributes.get("estado") == HAND_OPEN_STATE:
            ops.set_attributes(str(hand), visible={"estado": HAND_CANCELLED}, hidden={"restam": 0})
    ops.set_attributes(found.entity_id, visible=visible)
    ops.emit("campsverso.office.ticket.archived.v1", archived)


def siblings(view: WorldView, found: EntityView) -> list[EntityView]:
    """Os outros pedidos do mesmo "Para todos" (o grupo, ADR-0093, decisão 8), em ordem de id."""
    group = found.attributes.get("grupo")
    if group is None:
        return []
    return sorted(
        (
            t
            for t in view.entities(TICKET)
            if t.attributes.get("grupo") == group and t.entity_id != found.entity_id
        ),
        key=lambda t: t.entity_id,
    )


def summoned_dev(ctx: ActionContext) -> str | Rejection:
    """O dev que o gerente convoca ou dispensa: o dado, ou o único dev do elenco."""
    cast_devs = devs(ctx.view)
    target = ctx.params.get("target") or (cast_devs[0] if len(cast_devs) == 1 else None)
    if target not in cast_devs:
        return Rejection("invalid_params", f"target é um dev do elenco: {cast_devs}")
    return str(target)


@dataclass(frozen=True)
class DismissDev(OfficeAction):
    """O gerente dispensa o dev convocado: ele vai embora, e o vigia volta. O dev não volta
    sozinho nesta visita do gerente; o botão o chama de novo."""

    name: str = "dismiss"

    def check(self, ctx: ActionContext) -> Rejection | None:
        dev = summoned_dev(ctx)
        if isinstance(dev, Rejection):
            return dev
        if summon_of(ctx.view, dev) is None:
            said = f"{the(ctx.view, dev)} não está convocad{article(ctx.view, dev)}"  # "convocada"
            return Rejection("wrong_state", said)
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        dev = summoned_dev(ctx)
        assert not isinstance(dev, Rejection)
        end_summon(ops, dev, "dispensado", ctx.avatar_id)
        ops.set_attributes(dev, hidden={RESTED: ctx.view.day})
        if ctx.view.present(dev):
            ops.leave(dev, SUMMON_REASON)


@dataclass(frozen=True)
class GoHome(OfficeAction):
    """O dev convocado vai para casa (ADR-0093, decisão 10), quando o gerente diz que pode ir e ele
    concorda na conversa: a dispensa pelo próprio dev, como o "Dispensar" do chip, com ele no
    `by`. Só fora do expediente, e só convocado."""

    name: str = "go_home"

    def check(self, ctx: ActionContext) -> Rejection | None:
        if summon_of(ctx.view, ctx.avatar_id) is None:
            return Rejection("wrong_state", "só vai para casa assim quem foi convocado")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        end_summon(ops, ctx.avatar_id, "dispensado", ctx.avatar_id)
        ops.set_attributes(ctx.avatar_id, hidden={RESTED: ctx.view.day})
        if ctx.view.present(ctx.avatar_id):
            ops.leave(ctx.avatar_id, SUMMON_REASON)


@dataclass(frozen=True)
class Break(OfficeAction):
    """Uma pausa da rotina (ADR-0080): beber água, um café, o banheiro, as etapas do almoço. É
    ilustrativa: não mexe em nada do mundo, e qualquer um faz, ao lado da coisa."""

    kind: str = ""
    shared: ClassVar[bool] = False

    def check(self, ctx: ActionContext) -> Rejection | None:
        things = ctx.view.entities(self.kind)
        if not things:
            return Rejection("invalid_params", f"não há {self.kind} no escritório")
        if not any(adjacent(ctx.view, ctx.avatar_id, thing) for thing in things):
            return Rejection("not_adjacent", f"longe de {self.kind}")
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        # A marmita (ADR-0082): pega na geladeira, carrega até o micro-ondas e a mesinha, e sai no
        # lixo. Só um atributo visível do avatar, para a tela desenhá-lo carregando.
        if self.name == "fridge":
            ops.set_attributes(ctx.avatar_id, visible={"carregando": "marmita"})
        elif self.name == "trash":
            ops.set_attributes(ctx.avatar_id, visible={"carregando": None})


@dataclass(frozen=True)
class SofaBreak(Break):
    """No sofá da sala de descompressão (ADR-0082): ver TV ou jogar videogame. O avatar fica no
    tapete, logo acima ou logo abaixo do sofá, e a tela o desenha sentado nele, virado para a TV."""

    def check(self, ctx: ActionContext) -> Rejection | None:
        here = ctx.view.entity(ctx.avatar_id).position
        sofas = [s for s in ctx.view.entities(self.kind) if s.position is not None]
        if not sofas:
            return Rejection("invalid_params", f"não há {self.kind} no escritório")
        if here is None or not any(
            abs(here.y - s.position.y) == 1 and abs(here.x - s.position.x) <= 1
            for s in sofas
            if s.position is not None
        ):
            return Rejection("not_adjacent", "sente no sofá: no tapete, logo acima ou abaixo dele")
        return None


@dataclass(frozen=True)
class Lunch(Break):
    """Comer na mesinha da copa, só na hora do almoço, até uns minutos antes de ela acabar (o
    resto é para jogar fora e voltar à mesa)."""

    def check(self, ctx: ActionContext) -> Rejection | None:
        if not at_lunch(ctx.view):
            return Rejection("invalid_params", "fora da hora do almoço")
        return super().check(ctx)

    def seconds(self, ctx: ActionContext) -> float:
        until = lunch_end(ctx.view) - lunch_tail(ctx.view)
        return float(max(60, (until - ctx.view.minute_of_day) * 60))


@dataclass(frozen=True)
class SwitchLight(OfficeAction):
    """Acender ou apagar a luz da sala no interruptor (ADR-0088): qualquer um que esteja ao lado
    dele (o gerente, o dev, o vigia). O estado é do mundo, igual para todos; a tela só o desenha."""

    on: bool = True
    shared: ClassVar[bool] = True  # duas mãos no mesmo interruptor: confere de novo ao concluir

    def _switch(self, ctx: ActionContext) -> EntityView | Rejection:
        switches = ctx.view.entities(LIGHT_SWITCH)
        if not switches:
            return Rejection("invalid_params", "não há interruptor no escritório")
        near = [s for s in switches if adjacent(ctx.view, ctx.avatar_id, s)]
        if not near:
            return Rejection("not_adjacent", "longe do interruptor")
        return near[0]

    def check(self, ctx: ActionContext) -> Rejection | None:
        switch = self._switch(ctx)
        if isinstance(switch, Rejection):
            return switch
        if bool(switch.attributes.get("acesa")) == self.on:
            already = "a luz já está acesa" if self.on else "a luz já está apagada"
            return Rejection("invalid_params", already)
        return None

    def apply(self, ctx: ActionContext, ops: WorldOps) -> None:
        switch = self._switch(ctx)
        assert not isinstance(switch, Rejection)
        ops.set_attributes(switch.entity_id, visible={"acesa": self.on}, cause=self.name)
        fact = {"switch_id": switch.entity_id, "on": self.on, "by": ctx.avatar_id}
        ops.emit(LIGHT_SWITCHED, fact)


BREAKS: tuple[OfficeAction, ...] = (
    Break("drink", WATER_COOLER),
    Break("coffee", COFFEE_MACHINE),
    Break("restroom", RESTROOM_DOOR),
    # O almoço em etapas (ADR-0082): pegar na geladeira, esquentar, comer na mesinha, jogar fora.
    Break("fridge", FRIDGE),
    Break("microwave", MICROWAVE),
    Lunch("lunch", COPA_TABLE),
    Break("trash", TRASH),
    SofaBreak("tv", SOFA),
    SofaBreak("videogame", SOFA),
)

ALL_ACTIONS: tuple[OfficeAction, ...] = (
    WriteTicket(),
    TakeTicket(),
    Work(),
    Deliver(),
    AcceptTicket(),
    ReturnTicket(),
    ArchiveTicket(),
    DismissDev(),
    GoHome(),
    SwitchLight("light_on", on=True),
    SwitchLight("light_off", on=False),
    *BREAKS,
)
