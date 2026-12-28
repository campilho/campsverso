"""Os scripts do escritório (ADR-0078): o dev, o vigia, o telefonista e o gerente dos testes.

Cada um lê a foto da percepção (`perception.delivered.v1`) e devolve uma proposta de ação; o
kernel decide (princípio 2). O dev-script é a linha de base do escritório: pega o pedido mais
antigo do quadro, trabalha na mesa em blocos de um minuto, entrega e avisa, e responde com uma
frase pronta a quem fala com ele (entender o que foi dito é do M24, com a mente). O vigia faz a
ronda no começo de cada hora e passa o resto na cadeira. O telefonista (o M29) é o gerente sem
ninguém nele: leva as mãos levantadas ao telefone e espera na mesa de reunião. O gerente-script só
existe nos testes e no soak: escreve os pedidos de um roteiro, cumprimenta o dev e aceita ou devolve
o que foi entregue.

A rotina (ADR-0080) é o que o dev faz quando não há pedido: almoça na copa, faz as pausas do dia
(água, café, banheiro) e fica sentado na mesa. As pausas são ilustrativas e não custam nada; os
horários saem de um sorteio pelo dia, o mesmo sempre que o dia se repete. O dev-script usa a rotina
quando não tem pedido, e a mente com rotina (M24) a usa quando o modelo não tem trabalho.

Os scripts lembram pouco, por instância (como o ajudante da fazenda lembra os canteiros): o que já
anunciaram, o dia do bom-dia e as pausas feitas. O resto vem da foto.
"""

import random
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import yaml

from campsverso_office_script.meetings import attending, meeting_step, plan_of, write_spec
from campsverso_office_script.view import (
    Proposal,
    View,
    adjacent,
    at,
    attrs,
    day_of,
    entities,
    entity,
    go_near,
    go_to,
    me,
    minute_of,
    minutes,
    position,
    present,
    say,
    tickets,
    wait,
    xy,
)

DATA = Path(__file__).parent / "data" / "escritorio.yaml"

TODO, DOING, DELIVERED = "a_fazer", "fazendo", "entregue"
PLAN_FUNCTION = "planejar"  # a função do pedido do plano de um projeto (o M35)
DESIGN_FUNCTION = "desenhar"  # o desenho antes do plano, de todo dev chamado (o M38)
PR_OPEN = "aberto"  # o PR do pedido, no GitHub (ADR-0083)
# As coisas da copa e das pausas (os tipos do gênero office; ADR-0080, ADR-0082).
COOLER, COFFEE, COPA_TABLE, COPA_CHAIR, RESTROOM = (
    "water_cooler",
    "coffee_machine",
    "copa_table",
    "copa_chair",
    "restroom_door",
)
FRIDGE, MICROWAVE, TRASH, SOFA = "fridge", "microwave", "trash", "sofa"
BREAK_PLACES = {"drink": COOLER, "coffee": COFFEE, "restroom": RESTROOM, "videogame": SOFA}
# O passo da sessão que chama um robô da bancada, com o nome da ferramenta da mente (ADR-0080).
ROBOT_STEP = "chamar_robo"
# O almoço em etapas (ADR-0082): a geladeira, o micro-ondas, a mesinha e o lixo da copa.
LUNCH_STEPS = (
    ("fridge", FRIDGE, "pegar o almoço na geladeira"),
    ("microwave", MICROWAVE, "esquentar o almoço"),
    ("lunch", COPA_TABLE, "almoçar na copa"),
    ("trash", TRASH, "jogar fora o resto"),
)

# A pergunta que o gerente deixa no pedido para o dev-script levantar a mão (o M29): uma linha
# "Pergunta: ...?" na descrição e, entre parênteses, as opções separadas por "/". Com ela, o demo e
# os testes da tela mostram a mão sem modelo nenhum; a mente decide sozinha quando perguntar.
QUESTION = re.compile(
    r"^\s*Pergunta:\s*(?P<q>[^\n?]+\?)[ \t]*(?:\((?P<o>[^)\n]*)\))?", re.MULTILINE
)
HAND, ANSWERED = "hand", "respondida"


def question_of(ticket: Mapping[str, Any]) -> tuple[str, list[str]] | None:
    """A pergunta da linha "Pergunta:" da descrição do pedido e as opções dela, ou nada."""
    found = QUESTION.search(str(attrs(ticket).get("descricao") or ""))
    if found is None:
        return None
    options = [o.strip() for o in (found["o"] or "").split("/") if o.strip()]
    return found["q"].strip(), options


def load_config() -> dict[str, Any]:
    return cast(dict[str, Any], yaml.safe_load(DATA.read_text(encoding="utf-8")))


def _with_meetings(data: Mapping[str, Any], name: str) -> dict[str, Any]:
    """A configuração de um script, com a parte da reunião, que é a mesma para todos (o M37)."""
    return {**cast(Mapping[str, Any], data[name]), "meetings": data["meetings"]}


ARRIVAL = 2  # a quantos passos da porta fica quem acabou de chegar
RETRY_MINUTES = 5  # quanto o dev espera para tentar de novo o pedido que o kernel recusou
# Os estados do projeto em que os pedidos dele saem do quadro (o M35, ADR-0106).
PROJECT_WORKING = ("planejando", "em_andamento", "homologado")


def ready(view: View, item: Mapping[str, Any], me: str) -> bool:
    """O pedido "a fazer" que o dev pode pegar, como o kernel confere (o M35, ADR-0106): o dele ou
    o de ninguém, da função dele, com as dependências aceitas e o projeto andando."""
    a = attrs(item)
    if a.get("para") not in (None, me):
        return False
    mine = entity(view, me)
    if mine is not None and attrs(mine).get("sem_credito"):  # a conta seca (a ADR-0112)
        return False
    functions = None if mine is None else attrs(mine).get("funcoes")
    function = a.get("funcao")
    if (
        function not in (None, DESIGN_FUNCTION)
        and functions
        and function not in str(functions).split()
    ):
        return False
    if a.get("projeto") is not None:
        project = entity(view, str(a["projeto"]))
        if project is None or attrs(project).get("estado") not in PROJECT_WORKING:
            return False
    accepted = {int(attrs(t)["numero"]) for t in tickets(view) if attrs(t)["estado"] == "aceito"}
    return all(int(n) in accepted for n in str(a.get("depende") or "").split())


def already_in(view: View) -> bool:
    """O avatar já está sala adentro, longe da porta. Quem chega aparece do lado de fora dela, a
    dois passos, do outro lado da parede."""
    here = position(view)
    doors = [xy(d) for d in entities(view, DOOR) if d.get("position") is not None]
    if here is None or not doors:
        return False
    return all(max(abs(here["x"] - x), abs(here["y"] - y)) > ARRIVAL for x, y in doors)


def heard_from_others(view: View) -> list[Mapping[str, Any]]:
    """O que disseram com este avatar, ou perto dele, desde a última foto (ADR-0078)."""
    mine = me(view)
    return [
        h
        for h in cast(Sequence[Mapping[str, Any]], view.get("heard") or [])
        if h["avatar_id"] != mine and h.get("listener_id") in (None, mine)
    ]


def heard_from_manager(view: View) -> list[Mapping[str, Any]]:
    """O que o gerente disse com este avatar, ou perto dele. O dev só responde ao gerente, nunca a
    outro dev: dois devs que se respondem não param mais (a emenda de 28/nov da ADR-0093)."""
    managers = {
        str(e["entity_id"]) for e in entities(view, "avatar") if attrs(e).get("papel") == "gerente"
    }
    return [h for h in heard_from_others(view) if str(h["avatar_id"]) in managers]


# ---------------------------------------------------------------------------------- o dev


@dataclass
class Routine:
    """A rotina do dev (ADR-0080): o almoço na copa, as pausas do dia e a mesa. De graça."""

    config: Mapping[str, Any]
    done: dict[int, set[int]] = field(default_factory=dict[int, set[int]])  # pausas feitas, por dia
    lunched: dict[int, int] = field(default_factory=dict[int, int])  # etapas do almoço, por dia

    def plan(self, me: str, day: int) -> list[tuple[int, str]]:
        """As pausas do dia, em minutos do dia: o sorteio pelo avatar e pelo dia, sempre igual."""
        rng = random.Random(f"rotina:{me}:{day}")
        spread = int(self.config["spread_minutes"])
        start, end = minutes(str(self.config["start"])), minutes(str(self.config["end"]))

        def jitter(minute: int) -> int:
            return max(start, min(end, minute + rng.randint(-spread, spread)))

        pauses = [(jitter(minutes(str(at))), "coffee") for at in self.config["coffee"]]
        every = int(self.config["water_every_minutes"])
        pauses += [(jitter(at), "drink") for at in range(start + every // 2, end, every)]
        pauses += [
            (rng.randint(start, end), "restroom")
            for _ in range(int(self.config["restroom_per_day"]))
        ]
        # O videogame no sofá (ADR-0082), à tarde, depois do almoço.
        after = minutes(str(self.config["lunch"][1]))
        pauses += [
            (rng.randint(after, end), "videogame")
            for _ in range(int(self.config.get("videogame_per_day", 0)))
        ]
        return sorted(pauses)

    def lunch(self, view: View) -> Proposal | None:
        """Na hora do almoço, as etapas na copa (ADR-0082): pegar na geladeira, esquentar no
        micro-ondas, comer sentado na mesinha e jogar fora. Cada etapa vai até a coisa e a faz;
        depois da última, a rotina volta à mesa."""
        start, end = (minutes(str(hhmm)) for hhmm in self.config["lunch"])
        if not start <= minute_of(view) < end:
            return None
        day = day_of(view)
        step = self.lunched.get(day, 0)
        while step < len(LUNCH_STEPS):
            action, kind, label = LUNCH_STEPS[step]
            thing = next(iter(entities(view, kind)), None)
            if thing is None:  # a coisa não está no escritório: a etapa fica de fora
                step += 1
                self.lunched[day] = step
                continue
            if action == "lunch":
                seat = chair_by(view, thing, COPA_CHAIR)
                if seat is not None and not at(position(view), *xy(seat)):
                    return go_to(*xy(seat), f"rotina: ir {label}")
            if not adjacent(position(view), thing.get("position")):
                return go_near(str(thing["entity_id"]), f"rotina: ir {label}")
            self.lunched[day] = step + 1
            return {"action": action, "params": {}, "intent": f"rotina: {label}"}
        return None

    def pause(self, view: View) -> Proposal | None:
        """A próxima pausa vencida: ir até a coisa e fazer a pausa. O dev convocado fora do
        expediente veio trabalhar e não faz pausa nenhuma; num dia normal, a pausa com mais de
        `stale_minutes` de atraso fica para outro dia. Antes, o dev que chegava à noite fazia as
        pausas do dia que tinham ficado para trás, o videogame de 15 minutos com elas, antes de
        olhar o quadro (o primeiro pedido do dev convocado, 21/nov)."""
        mine, day, now = me(view), day_of(view), minute_of(view)
        myself = entity(view, mine)
        if myself is not None and attrs(myself).get("convocado_por") is not None:
            return None
        stale = int(self.config.get("stale_minutes", 60))
        done = self.done.setdefault(day, set())
        for index, (minute, action) in enumerate(self.plan(mine, day)):
            if index in done or minute > now:
                continue
            if now - minute > stale:
                done.add(index)
                continue
            thing = next(iter(entities(view, BREAK_PLACES[action])), None)
            if thing is None:
                done.add(index)
                continue
            if action == "videogame":  # no tapete, logo abaixo do sofá
                spot = cast(Mapping[str, int], thing.get("position") or {})
                below = (int(spot.get("x", 0)), int(spot.get("y", 0)) + 1)
                if not at(position(view), *below):
                    return go_to(*below, f"rotina: ir {LABELS[action]}")
            elif not adjacent(position(view), thing.get("position")):
                return go_near(str(thing["entity_id"]), f"rotina: ir {LABELS[action]}")
            done.add(index)
            return {"action": action, "params": {}, "intent": f"rotina: {LABELS[action]}"}
        return None

    def decide(
        self, view: View, desk_chair: Mapping[str, Any] | None, wait_seconds: int
    ) -> Proposal:
        """O que a rotina faz agora: o almoço, uma pausa vencida, ou a mesa."""
        found = self.lunch(view) or self.pause(view)
        if found is not None:
            return found
        if desk_chair is not None and not at(position(view), *xy(desk_chair)):
            return go_to(*xy(desk_chair), "rotina: voltar para a mesa")
        return wait(wait_seconds, "rotina: esperar um pedido no quadro")


LABELS = {
    "drink": "beber água",
    "coffee": "tomar um café",
    "restroom": "ao banheiro",
    "videogame": "jogar videogame",
}


def chair_by(
    view: View, thing: Mapping[str, Any] | None, kind: str = "chair"
) -> Mapping[str, Any] | None:
    """A cadeira ao lado da coisa (a mesa do dev; na copa, a cadeira de lado da mesinha)."""
    spot = None if thing is None else thing.get("position")
    return next((c for c in entities(view, kind) if adjacent(c.get("position"), spot)), None)


def bench_calls(view: View) -> list[dict[str, Any]]:
    """Os robôs da bancada que o script de reserva chama antes de entregar: os que o registro do
    cenário deu argumentos para ele (`reserva`, os caminhos separados por espaço), na ordem dos
    apoios. Sem modelo, ele não escolhe o que testar: o cenário escolhe."""
    calls: list[dict[str, Any]] = []
    for robot in sorted(entities(view, "robot"), key=lambda e: str(e["entity_id"])):
        a = attrs(robot)
        given = str(a.get("reserva") or "").split()
        if given and a.get("modulo"):
            calls.append(
                {
                    "tool": ROBOT_STEP,
                    "args": {
                        "robo": str(robot["entity_id"]),
                        "modulo": str(a["modulo"]),
                        "argumentos": given,
                    },
                }
            )
    return calls


def plan_step(
    ticket: Mapping[str, Any],
    plan: str | Sequence[str] | None,
    project: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """No pedido do plano de um projeto (o M35), o script escreve o plano pronto da configuração
    dele (`plan`, só nos testes) ou, no projeto com especificação (o M37), um pedido por história.
    Uma lista traz um por rodada: o primeiro, e o dos ajustes."""
    a = attrs(ticket)
    if a.get("funcao") != PLAN_FUNCTION:
        return []
    if plan is None:
        plan = None if project is None else plan_of(project)
    if plan is None:
        return []
    if not isinstance(plan, str):
        plan = plan[1 if str(a.get("titulo") or "").startswith("Ajustes") else 0]
    path = f"docs/projetos/{str(a['projeto']).removeprefix('projeto-')}/plano.yaml"
    return [{"tool": "escrever", "args": {"path": path, "content": plan}}]


def design_step(ticket: Mapping[str, Any], dev: str | None) -> list[dict[str, Any]]:
    """No pedido de desenho (o M38), o script escreve um desenho curto, com as quatro partes, a
    partir do título: sem modelo, ele não lê o código."""
    a = attrs(ticket)
    if a.get("funcao") != DESIGN_FUNCTION or not dev:
        return []
    folder = f"docs/projetos/{str(a['projeto']).removeprefix('projeto-')}"
    title = str(a.get("titulo") or "").removeprefix("O desenho: ")
    text = (
        f"## O que eu faria\n{title}, na parte que me cabe, como o requisito pede.\n\n"
        f"## Os arquivos\nOs que o requisito em {folder}/requisito.md cita.\n\n"
        "## Os riscos\nNenhum que eu veja sem ler o código: sou o script de reserva.\n\n"
        "## O que fica de fora\nO que a especificação deixa de fora.\n"
    )
    return [{"tool": "escrever", "args": {"path": f"{folder}/desenhos/{dev}.md", "content": text}}]


def _project_of(ticket: Mapping[str, Any], view: View | None) -> Mapping[str, Any] | None:
    project = attrs(ticket).get("projeto")
    return None if view is None or not project else entity(view, str(project))


def workshop_session(
    ticket: Mapping[str, Any],
    view: View | None = None,
    plan: str | Sequence[str] | None = None,
) -> dict[str, Any]:
    """A sessão do dev-script na oficina (ADR-0080), o script de reserva: sem modelo, ele registra o
    pedido num arquivo, chama os robôs da bancada que têm argumentos para ele e entrega. O
    controlador a roda pela porta da oficina antes de propor a entrega, e a tira da proposta num
    mundo sem oficina."""
    a = attrs(ticket)
    number = int(a["numero"])
    lines = [
        f"# Pedido {number}: {a.get('titulo', '')}",
        "",
        str(a.get("descricao") or ""),
        "",
        f"**Teste de aceite:** {a.get('aceite') or '(nenhum)'}",
        "",
        "Registrado pelo dev-script na oficina, sem modelo: o script de reserva do escritório.",
        "",
    ]
    # O pedido de um projeto (o M35) sai da ponta do ramo dele, com a alçada que o plano lhe deu.
    project = a.get("projeto")
    branch: dict[str, Any] = {}
    if project:
        branch = {
            "branch": f"projeto/{str(project).removeprefix('projeto-')}",
            "clearance": str(a.get("alcada") or "").split(),
        }
    return {
        "ticket_id": str(ticket["entity_id"]),
        **branch,
        "steps": [
            {"tool": "ler", "args": {"path": "README.md", "start": 1, "end": 20}},
            {
                "tool": "escrever",
                "args": {
                    "path": f"docs/oficina/pedido-{number:03d}.md",
                    "content": "\n".join(lines),
                },
            },
            *plan_step(ticket, plan, _project_of(ticket, view)),
            *design_step(ticket, attrs(ticket).get("dono") or attrs(ticket).get("para")),
            *([] if view is None else bench_calls(view)),
            {"tool": "ver_mudancas", "args": {}},
            {"tool": "pronto", "args": {}},
        ],
    }


# Quantos minutos antes do almoço o dev avisa: o bloco de trabalho é de um minuto, então dois
# minutos garantem uma decisão na janela.
LUNCH_NOTICE_MINUTES = 2


@dataclass
class DevScript:
    """O dev-script (ADR-0078, decisão 11): o quadro, a mesa, a entrega e as frases prontas."""

    config: Mapping[str, Any]
    sizes: Mapping[str, int]
    announced: set[str] = field(default_factory=set[str])  # os pedidos já anunciados
    greeted: int = 0  # o dia do último bom-dia
    awake: bool = False  # já decidiu alguma vez neste processo
    lunched: int = 0  # o dia do último aviso do almoço
    routine: Routine | None = None
    # O que o dev prometeu na conversa e a rotina cumpre (ADR-0093, decisão 10): uma ação de
    # `WISHES`, que a mente põe aqui; a rotina anda até a coisa e faz, e o desejo some.
    wish: str | None = None
    # A mão levantada (o M29): os pedidos em que o dev já perguntou (uma vez por pedido, mesmo
    # recusada) e as respostas que ele já repetiu na sala. Com `asks_again` na configuração (o dev
    # do teste do laço), ele pergunta de novo a cada resposta, até a cota do kernel o recusar.
    asked: set[str] = field(default_factory=set[str])
    heard: set[str] = field(default_factory=set[str])
    # O pedido que ele tentou pegar e quando, em minutos do mundo: se continua "a fazer", o kernel o
    # recusou, e ele espera antes de tentar de novo (no exame da v0.5, foi a cada 4 segundos).
    tried: dict[str, int] = field(default_factory=dict[str, int])

    def __post_init__(self) -> None:
        if self.routine is None:
            self.routine = Routine(cast(Mapping[str, Any], self.config["routine"]))

    @classmethod
    def load(cls) -> DevScript:
        data = load_config()
        return cls(_with_meetings(data, "dev"), cast(Mapping[str, int], data["sizes"]))

    @property
    def controller_type(self) -> str:
        return "script"

    @property
    def controller_id(self) -> str:
        return str(self.config["id"])

    def _line(self, key: str, ticket: Mapping[str, Any] | None = None) -> str:
        text = str(self.config["lines"][key])
        if ticket is None:
            return text
        return text.format(number=attrs(ticket)["numero"], title=attrs(ticket)["titulo"])

    def decide(self, view: View) -> Proposal:
        mine, here = me(view), position(view)
        if not self.awake:
            self.awake = True
            if already_in(view):  # o processo subiu de novo com ele na sala: não chegou agora
                self.greeted = day_of(view)
        speech = heard_from_manager(view)
        manager = next(
            (e for e in entities(view, "avatar") if attrs(e).get("papel") == "gerente"), None
        )
        manager_id = None if manager is None else str(manager["entity_id"])
        if speech:
            last = speech[-1]
            hello = "bom dia" in str(last["text"]).lower() and self.greeted != day_of(view)
            if hello:
                self.greeted = day_of(view)
            line = self._line("morning" if hello else "noted")
            return say(line, str(last["avatar_id"]), "responder a quem falou comigo")
        if self.wish is not None:
            promised, done = wish_step(view, self.wish)
            if done:
                self.wish = None
            if promised is not None:
                return promised
        if manager_id is not None and present(view, manager_id) and self.greeted != day_of(view):
            self.greeted = day_of(view)
            return say(self._line("morning"), manager_id, "cumprimentar o gerente")
        # A reunião (o M37): quem já está na mesa fica nela; quem foi chamado vai, depois do almoço.
        about = cast(Mapping[str, Any], self.config["meetings"])
        if attending(view):
            talk = meeting_step(view, about)
            if talk is not None:
                return talk
        # O aviso do almoço, nos minutos antes da saída: sem ele, o dev sumia da sala ao meio-dia
        # (a primeira partida do usuário no escritório).
        lunch = minutes(str(self.config["lunch_at"]))
        if lunch - LUNCH_NOTICE_MINUTES <= minute_of(view) < lunch and self.lunched != day_of(view):
            self.lunched = day_of(view)
            listener = manager_id if manager_id is not None and present(view, manager_id) else None
            return say(self._line("lunch"), listener, "avisar que vou almoçar")
        board = next(iter(entities(view, "board")), None)
        desk = next((d for d in entities(view, "desk") if attrs(d).get("dono") == mine), None)
        chair = chair_by(view, desk)
        assert self.routine is not None
        lunch = self.routine.lunch(view)  # o almoço vem antes do trabalho simulado
        if lunch is not None:
            return lunch
        opening = meeting_step(view, about) or write_spec(view)
        if opening is not None:
            return opening
        doing = next(
            (
                t
                for t in tickets(view)
                if attrs(t)["estado"] == DOING and attrs(t).get("dono") == mine
            ),
            None,
        )
        if doing is not None:
            self.tried.pop(str(doing["entity_id"]), None)  # deu certo: se ele voltar, pega de novo
            if (
                str(doing["entity_id"]) not in self.announced
                and manager_id
                and present(view, manager_id)
            ):
                self.announced.add(str(doing["entity_id"]))
                return say(self._line("took", doing), manager_id, "avisar o pedido que peguei")
            if attrs(doing).get("mao") is not None:
                # A mão levantada (o M29): o dev fica no pedido sem trabalhar nele, e não pega
                # outro, até a resposta ou até a mão vencer (o adendo de 5/dez da ADR-0098).
                return self.routine.decide(view, chair, int(self.config["wait_seconds"]))
            hand = self._hand(view, doing, manager_id)
            if hand is not None:
                return hand
            total = int(self.sizes[str(attrs(doing)["tamanho"])]) * 60
            near_desk = desk is not None and adjacent(here, desk.get("position"))
            if not near_desk:
                return self._sit(chair, desk, "ir para a mesa trabalhar")
            if int(attrs(doing).get("trabalho", 0)) >= total:
                return {
                    "action": "deliver",
                    "params": {},
                    "intent": "entregar o pedido",
                    "workshop": workshop_session(doing, view, self.config.get("plan")),
                }
            chunk = int(self.config["chunk_seconds"])
            return {
                "action": "work",
                "params": {"seconds": chunk},
                "intent": f"trabalhar no pedido {attrs(doing)['numero']}",
            }
        delivered = [
            t
            for t in tickets(view)
            if attrs(t)["estado"] == DELIVERED
            and attrs(t).get("dono") == mine
            and f"entregue:{t['entity_id']}:{attrs(t).get('comentario')}" not in self.announced
        ]
        if delivered and manager_id and present(view, manager_id):
            done = delivered[0]
            self.announced.add(f"entregue:{done['entity_id']}:{attrs(done).get('comentario')}")
            return say(self._line("delivered", done), manager_id, "avisar a entrega")
        # Só o pedido dele ou o de ninguém (ADR-0093, decisão 8), da função dele e com as
        # dependências aceitas (o M35).
        now = day_of(view) * 24 * 60 + minute_of(view)
        self.tried = {t: at for t, at in self.tried.items() if now - at < RETRY_MINUTES}
        todo = [
            t
            for t in tickets(view)
            if attrs(t)["estado"] == TODO
            and str(t["entity_id"]) not in self.tried
            and ready(view, t, mine)
        ]
        if todo and board is not None:
            if not adjacent(here, board.get("position")):
                return go_near(str(board["entity_id"]), "ir ao quadro pegar um pedido")
            first = todo[0]
            self.tried[str(first["entity_id"])] = now
            return {
                "action": "take_ticket",
                "params": {"target": first["entity_id"]},
                "intent": f"pegar o pedido {attrs(first)['numero']}",
            }
        return self.routine.decide(view, chair, int(self.config["wait_seconds"]))

    def _hand(
        self, view: View, doing: Mapping[str, Any], manager_id: str | None
    ) -> Proposal | None:
        """A pergunta do pedido, uma vez, e a resposta repetida na sala, quando chega."""
        ticket_id = str(doing["entity_id"])
        question = None if ticket_id in self.asked else question_of(doing)
        if question is not None:
            self.asked.add(ticket_id)
            asked, options = question
            fallback = self._line("fallback").format(option=options[0] if options else "o pedido")
            return {
                "action": "raise_hand",
                "params": {"question": asked, "options": options, "fallback": fallback},
                "intent": f"perguntar ao gerente no pedido {attrs(doing)['numero']}",
            }
        answered = next(
            (
                h
                for h in entities(view, HAND)
                if attrs(h).get("pedido") == ticket_id
                and attrs(h).get("estado") == ANSWERED
                and str(h["entity_id"]) not in self.heard
            ),
            None,
        )
        if answered is None:
            return None
        self.heard.add(str(answered["entity_id"]))
        if self.config.get("asks_again"):
            self.asked.discard(ticket_id)
        line = self._line("answered").format(answer=attrs(answered).get("resposta"))
        listener = manager_id if manager_id is not None and present(view, manager_id) else None
        return say(line, listener, "dizer a resposta que recebi")

    def _sit(
        self, chair: Mapping[str, Any] | None, desk: Mapping[str, Any] | None, intent: str
    ) -> Proposal:
        if chair is not None:
            x, y = xy(chair)
            return go_to(x, y, intent)
        assert desk is not None
        return go_near(str(desk["entity_id"]), intent)


# ---------------------------------------------------------------------------------- o vigia


LIGHT_SWITCH = "light_switch"  # o interruptor da sala (ADR-0088)
DOOR = "door"  # a porta da rua, onde o mapa pode dizer a ronda (ADR-0107)


def tile(text: str) -> tuple[int, int]:
    """Um tile escrito "x,y" num atributo."""
    x, y = text.split(",")
    return int(x), int(y)


def light_request(text: str) -> bool | None:
    """O que pediram da luz numa fala: acender (`True`), apagar (`False`), ou nada."""
    low = text.lower()
    if "luz" not in low:
        return None
    return not any(word in low for word in ("apag", "deslig"))


@dataclass
class GuardScript:
    """O vigia: a ronda no começo de cada hora, e a cadeira no resto. Na ronda, ele passa por todos
    os pontos, em ordem, olha a sala em cada um e fica até a vez do próximo: antes, chegando ao
    ponto, voltava à cadeira e ia ao ponto de novo, e em tempo real ficava indo e vindo da porta a
    cada segundo (21/nov). Chegando atrasado, olha uma vez e segue: o ponto era o da vez no
    relógio, e a 720x ele chegava ao primeiro com a ronda acabada e voltava ao posto (5/dez).

    A luz (ADR-0088): quem fala com ele sobre a luz (com a menção, ou dizendo "vigia") ouve a
    resposta, e ele vai ao interruptor acender ou apagar. Na ronda, espera a sala esvaziar antes de
    apagar a luz."""

    config: Mapping[str, Any]
    wanted: bool | None = None  # a luz que pediram, até ele chegar ao interruptor
    waiting_light: tuple[int, int] | None = None  # a ronda (dia, hora) em que já esperou a luz
    round_of: tuple[int, int] | None = None  # a ronda em curso: o dia e a hora em que começou
    next_point: int = 0  # o ponto da ronda para onde ele vai, ou em que está
    looked: bool = False  # se já olhou a sala nesse ponto

    @property
    def controller_type(self) -> str:
        return "script"

    @property
    def controller_id(self) -> str:
        return str(self.config["id"])

    def decide(self, view: View) -> Proposal:
        now, here = minute_of(view), position(view)
        light = self._light(view, now, here)
        if light is not None:
            return light
        on_round = self._round(view, now, here)
        if on_round is not None:
            return on_round
        chair = self._beat(view)[1]
        if not at(here, int(chair[0]), int(chair[1])):
            return go_to(int(chair[0]), int(chair[1]), "voltar para a cadeira")
        return wait(int(self.config["wait_seconds"]), "vigiar")

    def _beat(self, view: View) -> tuple[Sequence[Sequence[int]], Sequence[int]]:
        """Os pontos da ronda e o posto: os que o mapa põe na porta dele (os atributos `ronda` e
        `posto`, em tiles "x,y"; ADR-0107), ou os da configuração."""
        for door in entities(view, DOOR):
            attributes = cast(Mapping[str, Any], door.get("attributes") or {})
            if attributes.get("ronda") and attributes.get("posto"):
                points = [tile(p) for p in str(attributes["ronda"]).split()]
                return points, tile(str(attributes["posto"]))
        points = [cast(Sequence[int], p) for p in self.config["points"]]
        return points, cast(Sequence[int], self.config["chair"])

    def _round(self, view: View, now: int, here: Mapping[str, int] | None) -> Proposal | None:
        """A ronda: o ponto da vez, olhar a sala nele, ou nada (fora da ronda, ou ela acabou)."""
        points = self._beat(view)[0]
        minute, span = now % 60, int(self.config["round_minutes"])
        hour = (day_of(view), now // 60)
        if minute < span and self.round_of != hour:
            self.round_of, self.next_point, self.looked = hour, 0, False
        if self.round_of != hour or minute >= int(self.config["round_ends_by_minute"]):
            return None
        turn = minute * len(points) // span  # o ponto da vez no relógio
        while self.next_point < len(points):
            x, y = int(points[self.next_point][0]), int(points[self.next_point][1])
            if not at(here, x, y):
                return go_to(x, y, "fazer a ronda")
            if not self.looked or turn <= self.next_point:
                self.looked = True
                return wait(int(self.config.get("look_seconds", 30)), "olhar a sala")
            self.next_point, self.looked = self.next_point + 1, False
        return None

    def _light(self, view: View, now: int, here: Mapping[str, int] | None) -> Proposal | None:
        """O pedido da luz, a ida ao interruptor e a sala vazia apagada na ronda; nada, senão."""
        mine = me(view)
        lines = cast(Mapping[str, str], self.config.get("lines") or {})
        switch = next(iter(entities(view, LIGHT_SWITCH)), None)
        for heard in reversed(heard_from_others(view)):
            text = str(heard["text"])
            asked = light_request(text)
            if asked is None or (heard.get("listener_id") != mine and "vigia" not in text.lower()):
                continue
            speaker = str(heard["avatar_id"])
            if switch is None:
                missing = lines.get("no_switch", "Aqui não tem interruptor.")
                return say(missing, speaker, "responder")
            self.wanted = asked
            self.waiting_light = None
            line = lines.get("light_on" if asked else "light_off", "Já vou.")
            return say(line, speaker, "responder sobre a luz")
        if switch is None:
            self.waiting_light = None
            return None
        lit = bool(attrs(switch).get("acesa"))
        others = [
            e
            for e in entities(view, "avatar")
            if e["entity_id"] != mine and e.get("position") is not None
        ]
        on_round = now % 60 < int(self.config["round_minutes"])
        if self.wanted is None:
            if lit and not others and on_round:
                hour = (day_of(view), now // 60)
                wait_seconds = int(self.config.get("light_wait_seconds", 25))
                if wait_seconds > 0 and self.waiting_light != hour:
                    self.waiting_light = hour
                    return wait(wait_seconds, "esperar todos saírem")
                self.waiting_light = None
                self.wanted = False  # na ronda, a sala vazia não fica acesa
            else:
                self.waiting_light = None
                return None
        if lit == self.wanted:
            self.wanted = None
            return None
        if not adjacent(here, cast(Mapping[str, int] | None, switch.get("position"))):
            return go_near(str(switch["entity_id"]), "ir ao interruptor")
        on, self.wanted = self.wanted, None
        return {
            "action": "light_on" if on else "light_off",
            "params": {},
            "intent": "acender a luz" if on else "apagar a luz",
        }


# ---------------------------------------------------------------------------------- o desejo

# O que o dev pode prometer na conversa e cumprir na hora (ADR-0093, decisão 10): a ação do kernel
# e a coisa da sala onde ela se faz (sem coisa, ali mesmo).
WISHES: Mapping[str, str | None] = {
    "go_home": None,
    "coffee": COFFEE,
    "tv": SOFA,
    "videogame": SOFA,
    "light_on": LIGHT_SWITCH,
    "light_off": LIGHT_SWITCH,
}
WISH_LABELS = {
    "go_home": "ir para casa",
    "coffee": "tomar um café",
    "tv": "ver TV",
    "videogame": "jogar videogame",
    "light_on": "acender a luz",
    "light_off": "apagar a luz",
}


def wish_step(view: View, wish: str) -> tuple[Proposal | None, bool]:
    """O passo do que o dev prometeu na conversa: andar até a coisa e fazer. Devolve a proposta e
    se ela é a última (a própria ação); sem a coisa na sala, ou um desejo que não existe, nada."""
    if wish not in WISHES:
        return None, True
    kind = WISHES[wish]
    label = WISH_LABELS[wish]
    done: Proposal = {"action": wish, "params": {}, "intent": f"prometi: {label}"}
    if kind is None:
        return done, True
    thing = next(iter(entities(view, kind)), None)
    if thing is None:
        return None, True
    here = position(view)
    if kind == SOFA:  # no tapete, logo abaixo do sofá, como as pausas da rotina
        spot = cast(Mapping[str, int], thing.get("position") or {})
        below = (int(spot.get("x", 0)), int(spot.get("y", 0)) + 1)
        if not at(here, *below):
            return go_to(*below, f"prometi: {label}"), False
    elif not adjacent(here, thing.get("position")):
        return go_near(str(thing["entity_id"]), f"prometi: {label}"), False
    return done, True


# ---------------------------------------------------------------------------------- o gerente


@dataclass
class ManagerScript:
    """O gerente-script, só para os testes e o soak (ADR-0078, decisão 17): o roteiro do dia. Com
    `phones` na configuração (o teste do laço e o soak com a linha, o M29), leva cada mão aberta ao
    telefone antes de tudo, como o telefonista."""

    config: Mapping[str, Any]
    greeted: int = 0  # o dia dos bons-dias de `greeted_devs`
    dev_came: int = 0  # o último dia em que um dev veio: sem ele, não é dia de escrever pedido
    # Os devs que já ganharam bom-dia hoje (ADR-0093: com vários devs, um bom-dia para cada).
    greeted_devs: set[str] = field(default_factory=set[str])

    @property
    def controller_type(self) -> str:
        return "script"

    @property
    def controller_id(self) -> str:
        return str(self.config["id"])

    def decide(self, view: View) -> Proposal:
        calling = call_next(view)
        if calling is not None:
            return calling
        now, here = minute_of(view), position(view)
        here_devs = [
            str(e["entity_id"])
            for e in entities(view, "avatar")
            if attrs(e).get("papel") == "dev" and present(view, str(e["entity_id"]))
        ]
        if here_devs:
            self.dev_came = day_of(view)
        if self.greeted != day_of(view):
            self.greeted, self.greeted_devs = day_of(view), set()
        # Um bom-dia para cada dev que chega, uma vez por dia (ADR-0093).
        hello = next((d for d in sorted(here_devs) if d not in self.greeted_devs), None)
        if hello is not None:
            self.greeted_devs.add(hello)
            return say(str(self.config["greeting"]), hello, "cumprimentar o dev")
        if self.config.get("phones"):
            phoned = phone_next(view)
            if phoned is not None:
                return phoned
        talk = meeting_step(view, cast(Mapping[str, Any], self.config["meetings"]))
        if talk is not None:
            return talk
        board = next(iter(entities(view, "board")), None)
        if board is None:
            return wait(int(self.config["wait_seconds"]), "sem quadro")
        near_board = adjacent(here, board.get("position"))
        written_today = self._written_today(view)
        script = cast(Sequence[Mapping[str, Any]], self.config["tickets"])
        # Só nos dias em que o dev veio: no feriado e no fim de semana, o gerente também não escreve
        # (o soak de 5 dias do M23 caiu num feriado, 20/11, e três pedidos ficaram para segunda).
        workday = self.dev_came == day_of(view)
        due = [t for t in script if workday and minutes(str(t["at"])) <= now]
        # Com o PR aberto (ADR-0083), o pedido se decide no GitHub: quem mescla é o humano.
        delivered = [
            t
            for t in tickets(view)
            if attrs(t)["estado"] == DELIVERED and attrs(t).get("pr_estado") != PR_OPEN
        ]
        project = self._project(view)
        if project is not None:
            return project if near_board else go_near(str(board["entity_id"]), "ir ao quadro")
        if delivered or len(due) > written_today:
            if not near_board:
                return go_near(str(board["entity_id"]), "ir ao quadro")
            if delivered:
                return self._review(delivered[0])
            plan = due[written_today]
            title = f"{plan['title']} (dia {day_of(view)})"
            params: dict[str, Any] = {
                "title": title,
                "description": str(plan["description"]),
                "acceptance": str(plan["acceptance"]),
                "size": str(plan["size"]),
            }
            # Quem programa e o modelo (ADR-0089), e para quem (ADR-0093), quando o roteiro escolhe.
            for key in ("harness", "model", "assignee"):
                if plan.get(key):
                    params[key] = str(plan[key])
            if plan.get("everyone"):
                params["everyone"] = True
            return {"action": "write_ticket", "params": params, "intent": "escrever um pedido"}
        return wait(int(self.config["wait_seconds"]), "esperar")

    def _project(self, view: View) -> Proposal | None:
        """O proprietário de um projeto (o M35), com `project` na configuração (só nos testes):
        abre o projeto, aprova o plano que chegou ao quadro e aceita cada entrega com o PR aberto,
        uma vez por commit. Quem mescla no ramo é o publicador. Com `adjust`, pede os ajustes uma
        vez, com o projeto homologado. Com `limits` (o M37), o projeto passa pela abertura: ele o
        pede, responde cada pergunta (`answers`, pelo item, ou a primeira opção) e põe o teto."""
        wanted = cast(Mapping[str, Any] | None, self.config.get("project"))
        if wanted is None or self.dev_came != day_of(view):
            return None
        found = next(iter(entities(view, "project")), None)
        limits = cast(Mapping[str, Any] | None, self.config.get("limits"))
        if found is None:
            action = "open_project" if limits is None else "request_project"
            return {"action": action, "params": dict(wanted), "intent": "abrir o projeto"}
        if limits is not None and attrs(found).get("estado") == "limites":
            return {
                "action": "set_limits",
                "params": {"target": str(found["entity_id"]), **limits},
                "intent": "pôr o teto do projeto",
            }
        asked = next(
            (q for q in entities(view, "question") if attrs(q)["estado"] == "aberta"), None
        )
        if asked is not None:
            answers = cast(Mapping[str, Any], self.config.get("answers") or {})
            answer = cast(Mapping[str, Any], answers.get(str(attrs(asked)["item"]), {"option": 1}))
            return {
                "action": "answer_question",
                "params": {"target": str(asked["entity_id"]), **answer},
                "intent": f"responder a pergunta {attrs(asked)['numero']}",
            }
        about, request = attrs(found), self.config.get("adjust")
        if request and about.get("estado") == "homologado" and not about.get("rodada"):
            return {
                "action": "adjust_project",
                "params": {"target": str(found["entity_id"]), "request": str(request)},
                "intent": "pedir ajustes no projeto",
            }
        for ticket in tickets(view):
            a = attrs(ticket)
            topped = a.get("pr_estado") == PR_OPEN and a.get("aceite_topo") != a.get("pr_topo")
            if a["estado"] != DELIVERED or not topped or a.get("escalado"):
                continue
            if a.get("funcao") == PLAN_FUNCTION:
                if attrs(found).get("plano") is None:
                    continue  # o plano ainda não chegou ao quadro
                return {
                    "action": "approve_plan",
                    "params": {"target": str(found["entity_id"])},
                    "intent": "aprovar o plano",
                }
            if a.get("revisao_topo") == a.get("pr_topo") and not a.get("revisao_graves"):
                return {
                    "action": "accept_ticket",
                    "params": {"target": str(ticket["entity_id"])},
                    "intent": f"aceitar o pedido {a['numero']}",
                }
        return None

    def _written_today(self, view: View) -> int:
        suffix = f"(dia {day_of(view)})"
        return sum(1 for t in tickets(view) if str(attrs(t)["titulo"]).endswith(suffix))

    def _review(self, ticket: Mapping[str, Any]) -> Proposal:
        """Devolve um de cada três, na primeira entrega; aceita o resto."""
        number = int(attrs(ticket)["numero"])
        first = attrs(ticket).get("comentario") is None
        if first and number % int(self.config["return_every"]) == 0:
            return {
                "action": "return_ticket",
                "params": {
                    "target": ticket["entity_id"],
                    "comment": str(self.config["return_comment"]),
                },
                "intent": f"devolver o pedido {number}",
            }
        return {
            "action": "accept_ticket",
            "params": {"target": ticket["entity_id"]},
            "intent": f"aceitar o pedido {number}",
        }


# ------------------------------------------------------------------------------ o telefonista

MEETING_CHAIR, BOARD = "meeting_chair", "board"


def phone_next(view: View) -> Proposal | None:
    """A mão aberta mais antiga que ainda não foi ao telefone, para o gerente ligar, ou nada."""
    waiting = [
        h
        for h in entities(view, HAND)
        if attrs(h).get("estado") == "aberta" and not attrs(h).get("ligada")
    ]
    if not waiting:
        return None
    hand = min(waiting, key=lambda h: int(attrs(h)["numero"]))
    number = attrs(hand)["pedido_numero"]
    return {
        "action": "phone_hand",
        "params": {"target": str(hand["entity_id"])},
        "intent": f"ligar para o celular com a mão do pedido {number}",
    }


def call_next(view: View) -> Proposal | None:
    """O primeiro dev que a regra do projeto manda convocar (o M35), ou nada."""
    mine = entity(view, me(view)) or {}
    given = cast(Mapping[str, Any], mine.get("attributes") or {})
    names = str(given.get("chamar") or "").split()
    if not names:
        return None
    return {
        "action": "summon",
        "params": {"target": names[0]},
        "intent": "convocar um dev para o projeto",
    }


@dataclass
class TelephonistScript:
    """O gerente sem ninguém nele (o M29, ADR-0098, o passo 4): leva cada mão aberta ao telefone,
    uma vez, e espera na mesa de reunião, na primeira cadeira livre de costas para a sala, que senta
    olhando para a mesa; no mapa sem a sala de reuniões, ao lado do quadro. Não fala nem escreve
    pedido: o expediente o põe na sala com os devs e o tira com eles. Só convoca quem a regra do
    projeto chama (o M35), também de fora da sala."""

    config: Mapping[str, Any]

    @property
    def controller_type(self) -> str:
        return "script"

    @property
    def controller_id(self) -> str:
        return str(self.config["id"])

    def decide(self, view: View) -> Proposal:
        calling = call_next(view)
        if calling is not None:
            return calling
        phoned = phone_next(view)
        if phoned is not None:
            return phoned
        talk = meeting_step(view, cast(Mapping[str, Any], self.config["meetings"]))
        if talk is not None:
            return talk
        here = position(view)
        seat = self._seat(view, here)
        if seat is not None:
            if not at(here, *seat):
                return go_to(*seat, "sentar à mesa de reunião")
        else:
            board = next(iter(entities(view, BOARD)), None)
            if board is not None and not adjacent(here, board.get("position")):
                return go_near(str(board["entity_id"]), "esperar perto do quadro")
        return wait(int(self.config["wait_seconds"]), "esperar uma mão levantada")

    def _seat(self, view: View, here: Mapping[str, int] | None) -> tuple[int, int] | None:
        """A cadeira da mesa de reunião: a de agora, se ele já está numa, ou a primeira livre."""
        mine = me(view)
        taken = {
            (int(e["position"]["x"]), int(e["position"]["y"]))
            for e in entities(view, "avatar")
            if e["entity_id"] != mine and e.get("position") is not None
        }
        chairs = sorted(
            (
                (int(c["position"]["x"]), int(c["position"]["y"]))
                for c in entities(view, MEETING_CHAIR)
                if attrs(c).get("virada") == "costas" and c.get("position") is not None
            ),
        )
        if here is not None and (here["x"], here["y"]) in chairs:
            return here["x"], here["y"]
        return next((spot for spot in chairs if spot not in taken), None)


def staff(avatar_id: str) -> GuardScript | TelephonistScript:
    """A fábrica do entry point `escritorio`: o vigia ou o telefonista, pelo id do avatar (o gerente
    sem ninguém nele, o M29)."""
    data = load_config()
    if avatar_id == "gerente":
        return TelephonistScript(_with_meetings(data, "telefonista"))
    return GuardScript(cast(Mapping[str, Any], data["vigia"]))


def staff_for_tests(avatar_id: str) -> GuardScript | ManagerScript:
    """A fábrica do entry point `escritorio_testes`: o vigia ou o gerente-script dos testes e do
    soak (ADR-0078, decisão 17), que escreve os pedidos do roteiro no lugar do humano."""
    data = load_config()
    if avatar_id == "gerente":
        return ManagerScript(_with_meetings(data, "gerente"))
    return GuardScript(cast(Mapping[str, Any], data["vigia"]))


def staff_with_line(avatar_id: str) -> GuardScript | ManagerScript:
    """A fábrica do entry point `escritorio_linha`: o vigia ou o gerente-script do soak com a linha
    falsa (o M29): o mesmo roteiro, com a pergunta de `gerente_linha` em cada pedido, e cada mão
    levada ao telefone."""
    data = load_config()
    if avatar_id != "gerente":
        return GuardScript(cast(Mapping[str, Any], data["vigia"]))
    config = _with_meetings(data, "gerente")
    line = cast(Mapping[str, Any], data["gerente_linha"])
    tickets = [
        {**t, "description": f"{t['description']}\n{line['question']}"}
        for t in cast(Sequence[Mapping[str, Any]], config["tickets"])
    ]
    return ManagerScript({**config, "tickets": tickets, "phones": True})
