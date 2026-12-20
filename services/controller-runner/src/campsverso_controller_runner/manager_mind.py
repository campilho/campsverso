"""A mente com rotina do gerente do escritório (o M29, o passo 8; ADR-0098, o adendo de 6/dez).

A rotina é o telefonista do passo 4: senta à mesa de reunião e leva cada mão aberta ao telefone. O
modelo entra só antes de ligar, uma vez por mão. Se um pedido do quadro já diz a resposta, a mente
responde sozinha, com o trecho que diz, e o telefone não toca. Se não, ela liga, e a central manda a
pergunta tirada do fato, como o dev a escreveu: o modelo no meio não muda a pergunta.

- **A resposta só vale com a citação.** O modelo dá o número do pedido e o trecho, e a mente confere
  o trecho no título, no que fazer, no aceite e na devolução daquele pedido. Um trecho que não está
  lá, uma opção fora das da mão, um pedido que não existe ou qualquer falha do modelo viram a
  ligação.
- **O gasto conta na guarda do mundo** (ADR-0080, decisão 15). No teto do dia ou do total, sem o
  sinal da guarda, ou com o freio do telefone (o `/parar`), a mente desliga, e a rotina liga para
  toda mão.
- **Para o kernel é um controlador só,** `llm`, o padrão do gerente no arquivo do mundo: a mente não
  assume o avatar. Quando o humano o assume, a vez é dele; quando ele solta, a vez volta à mente.
- **A resposta decidida chega.** Um dev que fala com o gerente cancela a ação dele no meio, e a
  resposta também (o teste do laço, 6/dez). A mente guarda a resposta e a propõe de novo, sem outra
  chamada ao modelo, até `ANSWER_TRIES` vezes; a recusa do kernel, ou a última tentativa, vira a
  ligação. A mão olhada e não respondida vai ao telefone pela mente, também de novo se a ligação
  não subiu.

**O dev em laço** (o M34, ADR-0105): um pedido em "fazendo" que travou de novo depois de uma
reflexão (`LOOP_STUCK` travas, contando as reflexões feitas e a trava aberta) vai ao modelo, uma vez
a cada trava nova. Ele pausa (`pausar`, a mesma ação do "Pausar a sessão" da tela, que a ficha dá à
mente) ou deixa o dev seguir (`deixar_seguir`). Decidida a pausa, a mente vai ao quadro e a pede,
mesmo que o dev já tenha refletido de novo: o pedido vai para "Travado" quando a sessão fechar. A
falha do modelo deixa o dev seguir: o kernel estaciona sozinho no máximo de reflexões.

**Os assuntos de um projeto** (o M35, ADR-0106): sem mão aberta e sem laço, a mesa da decisão
(`manager_desk.py`) olha o que espera o gerente num projeto, com um modelo mais forte. Sem o
`decision` na ficha ou no mundo, ela não existe, e o projeto espera o proprietário na tela.

Ela não arquiva, não escreve pedidos, não abre projetos nem aprova planos: a ficha não dá essas
ações ao controlador `llm`, e o kernel recusa. No pedido solto, também não aceita nem devolve. Não
fala na sala e não lê o recado do usuário: o
recado é `observer`, e nenhuma mente o vê (o princípio 5).
"""

import time
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any, cast

from campsverso_controller_runner import instructions
from campsverso_controller_runner.knowledge import HouseRules, KnowledgeLine
from campsverso_controller_runner.manager_desk import ProjectDesk
from campsverso_controller_runner.meeting_voice import MeetingVoice, my_meeting
from campsverso_controller_runner.runner import Controller
from campsverso_mind import Mind
from campsverso_ports import Effort, ModelCallError, ModelPort, ModelRequest, Telemetry
from campsverso_world_view import apply_delta

HAND, TICKET, BOARD = "hand", "ticket", "board"
OPEN = "aberta"
ARCHIVED, DOING = "arquivado", "fazendo"
ANSWER, CALL = "responder_mao", "ligar"
PAUSE, LEAVE = "pausar", "deixar_seguir"
LOOP_STUCK = 2  # as travas de um pedido a partir das quais o gerente olha o laço
PAUSE_STEPS = 20  # as propostas (ir ao quadro e pausar) antes de desistir de uma pausa
BOARD_MAX = 12  # os pedidos do quadro que vão ao modelo, além do da mão: os mais novos
QUOTE_MIN = 8  # o trecho mais curto que vale como citação, sem as aspas
TEXT_MAX = 1000  # o limite do texto da resposta no cartucho (`ticket.comment_max`)
# Os campos do pedido em que o trecho pode estar, com o nome que o modelo lê.
FIELDS = (("titulo", "Título"), ("descricao", "O que fazer"), ("aceite", "Aceite"))
RETURNED = ("comentario", "Devolução")
# Sem o sinal de vida da guarda por este tempo, a mente desliga, como a do dev (ADR-0080).
GUARD_SILENCE_SECONDS = 15.0
SUMMONS = "chamar"  # no gerente: os devs que os projetos precisam agora (o M35)
ANSWER_TRIES = 3  # quantas vezes a mente propõe a mesma resposta antes de ligar
# As aspas e o ponto em volta do trecho, que a conferência ignora (as curvas simples em código).
_QUOTES = " \t\n\"'“”\u2018\u2019«»."


def _attrs(entity: Mapping[str, Any]) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], entity.get("attributes") or {})


def _entities(view: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return list(cast(Sequence[Mapping[str, Any]], view.get("entities") or ()))


def open_hands(view: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """As mãos abertas que ninguém levou ao telefone, da mais antiga à mais nova."""
    waiting = [
        e
        for e in _entities(view)
        if e.get("kind") == HAND and _attrs(e).get("estado") == OPEN and not _attrs(e).get("ligada")
    ]
    return sorted(waiting, key=lambda e: int(_attrs(e).get("numero") or 0))


def tickets(view: Mapping[str, Any]) -> dict[int, Mapping[str, Any]]:
    """Os pedidos do quadro pelo número, sem os arquivados."""
    found: dict[int, Mapping[str, Any]] = {}
    for entity in _entities(view):
        attrs = _attrs(entity)
        if entity.get("kind") == TICKET and attrs.get("estado") != ARCHIVED:
            found[int(attrs.get("numero") or 0)] = entity
    return found


def options_of(hand: Mapping[str, Any]) -> list[str]:
    raw = _attrs(hand).get("opcoes")
    return [] if not raw else str(raw).split("\n")


def _plain(text: str) -> str:
    return " ".join(text.split()).casefold()


def quoted(ticket: Mapping[str, Any], excerpt: str) -> bool:
    """O trecho está no pedido, palavra por palavra (sem contar espaços, maiúsculas e as aspas em
    volta), e é longo o bastante para ser uma citação."""
    wanted = _plain(excerpt.strip(_QUOTES))
    if len(wanted) < QUOTE_MIN:
        return False
    attrs = _attrs(ticket)
    names = [name for name, _ in FIELDS] + [RETURNED[0]]
    return any(wanted in _plain(str(attrs.get(name) or "")) for name in names)


def ticket_text(ticket: Mapping[str, Any]) -> str:
    """O pedido como o modelo o lê: o número, o estado, quem o faz e os campos que podem ser
    citados."""
    a = _attrs(ticket)
    owner = a.get("dono") or a.get("para")
    head = f"Pedido {a.get('numero')} ({a.get('estado')}" + (f", de {owner})" if owner else ")")
    lines = [head]
    for name, label in (*FIELDS, RETURNED):
        value = a.get(name)
        if value:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def hand_text(hand: Mapping[str, Any], dev: str) -> str:
    a = _attrs(hand)
    lines = [f"{dev} levantou a mão no pedido {a.get('pedido_numero')}:", str(a.get("pergunta"))]
    options = options_of(hand)
    if options:
        lines.append("Opções: " + "; ".join(f"{i}. {o}" for i, o in enumerate(options, 1)))
    plan = a.get("se_ninguem_responder")
    if plan:
        lines.append(f"Se ninguém responder: {plan}")
    return "\n".join(lines)


def _name(view: Mapping[str, Any], avatar_id: str) -> str:
    found = next((e for e in _entities(view) if e.get("entity_id") == avatar_id), None)
    return str((found or {}).get("display_name") or avatar_id)


def stuck_times(ticket: Mapping[str, Any]) -> int:
    """Quantas vezes o pedido travou: as reflexões feitas, mais a trava aberta."""
    a = _attrs(ticket)
    reflections = a.get("reflexoes")
    done = reflections if isinstance(reflections, int) and not isinstance(reflections, bool) else 0
    return done + (1 if a.get("trava") else 0)


def loops(view: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Os pedidos em "fazendo" que travaram de novo depois de uma reflexão, sem a pausa pedida, do
    mais antigo ao mais novo."""
    found = [
        e
        for e in _entities(view)
        if e.get("kind") == TICKET
        and _attrs(e).get("estado") == DOING
        and not _attrs(e).get("pausa_pedida")
        and stuck_times(e) >= LOOP_STUCK
    ]
    return sorted(found, key=lambda e: int(_attrs(e).get("numero") or 0))


# O que o modelo lê do laço, além do pedido: os números e as notas que a reflexão deixou.
LOOP_FIELDS = (
    ("sessoes", "Sessões abertas"),
    ("reflexoes", "Reflexões feitas"),
    ("outros_jeitos", "Outros jeitos tentados"),
    ("trava", "A trava agora"),
    ("nota_tentado", "O que ele disse que tentou"),
    ("nota_proximo", "O caminho que ele escolheu agora"),
)


def loop_text(ticket: Mapping[str, Any], dev: str) -> str:
    a = _attrs(ticket)
    lines = [
        f"{dev} travou {stuck_times(ticket)} vezes no pedido {a.get('numero')}, "
        "e a reflexão não resolveu."
    ]
    lines += [f"{label}: {a.get(name)}" for name, label in LOOP_FIELDS if a.get(name)]
    return "\n".join(lines)


def _near(a: Mapping[str, Any] | None, b: Mapping[str, Any] | None) -> bool:
    if a is None or b is None:
        return False
    return max(abs(int(a["x"]) - int(b["x"])), abs(int(a["y"]) - int(b["y"]))) <= 1


def phone(hand: Mapping[str, Any]) -> dict[str, Any]:
    number = _attrs(hand).get("pedido_numero")
    return {
        "action": "phone_hand",
        "params": {"target": str(hand["entity_id"])},
        "intent": f"ligar para o celular com a mão do pedido {number}",
    }


def summon(view: Mapping[str, Any], avatar_id: str) -> dict[str, Any] | None:
    """A convocação que a regra do projeto pede (o M35, ADR-0106): o primeiro dev do atributo
    `chamar` do gerente, que o kernel escreve, ou nada. Não usa modelo."""
    me = next((e for e in _entities(view) if e.get("entity_id") == avatar_id), None)
    names = str(_attrs(me or {}).get(SUMMONS) or "").split()
    if not names:
        return None
    return {
        "action": "summon",
        "params": {"target": names[0]},
        "intent": f"convocar {_name(view, names[0])} para o projeto",
    }


def _without_call(view: Mapping[str, Any], avatar_id: str) -> dict[str, Any]:
    """A foto sem o chamado do projeto: com a guarda estourada ou o `/parar`, a rotina por script
    segue com o resto e não convoca ninguém."""
    entities = [
        {**e, "attributes": {**_attrs(e), SUMMONS: None}} if e.get("entity_id") == avatar_id else e
        for e in _entities(view)
    ]
    return {**view, "entities": entities}


def outside(view: Mapping[str, Any], avatar_id: str) -> bool:
    """O gerente está fora da sala: só uma ação à distância vale."""
    me = next((e for e in _entities(view) if e.get("entity_id") == avatar_id), None)
    return me is not None and me.get("position") is None


class ManagerMind:
    controller_type = "llm"

    def __init__(
        self,
        script: Controller,
        mind: Mind,
        port: ModelPort,
        *,
        controller_id: str,
        avatar_id: str,
        model: str,
        effort: Effort | None = "low",
        max_tokens: int = 1024,
        desk: ProjectDesk | None = None,
        knowledge: KnowledgeLine | None = None,
        telemetry: Telemetry | None = None,
    ) -> None:
        if not mind.switchboard:
            raise ValueError(f"a mente {mind.name!r} não tem a mesa do gerente")
        self._script = script
        self._port = port
        self._controller_id = controller_id
        self._avatar = avatar_id
        self._model = model
        self._effort: Effort | None = effort
        self._max_tokens = max_tokens
        self._telemetry = telemetry
        self._system = f"{mind.card.strip()}\n\n{mind.switchboard_session.strip()}"
        # As instruções como o modelo as recebe, para a ficha da tela (o M34, ADR-0105).
        self._desk = desk
        self._rules = None if knowledge is None else HouseRules(knowledge)
        self._events: list[dict[str, Any]] = []
        self._voice = (  # o fecho do repasse (o M37)
            None
            if mind.meetings is None
            else MeetingVoice(
                port,
                mind.meetings,
                avatar_id=avatar_id,
                model=model,
                identity=mind.card,
                ruled=lambda text: text if self._rules is None else self._rules.add_to(text),
                telemetry=telemetry,
            )
        )
        self._publish_instructions()
        self._tools = [dict(t) for t in mind.switchboard]
        self._view: dict[str, Any] | None = None
        self._considered: set[str] = set()  # as mãos que o modelo já olhou: uma vez por mão
        # As respostas decididas que ainda não subiram, com as tentativas, e a mão da última
        # resposta proposta: a recusa do kernel a leva ao telefone.
        self._answers: dict[str, tuple[dict[str, Any], int]] = {}
        self._pending: str | None = None
        self.answered = 0  # as mãos que a mente respondeu sozinha
        self.called = 0  # as que ela levou ao telefone depois de olhar
        self.gave_up = False  # a mente nunca desiste: sem o modelo, a rotina liga
        # O laço (o M34): as travas já olhadas, por (pedido, vezes), e a pausa decidida em curso.
        self._looked: set[tuple[str, int]] = set()
        self._pausing: str | None = None
        self._pause_steps = 0
        self.paused = 0  # os pedidos que a mente decidiu pausar
        # O orçamento (ADR-0080, decisão 15) e o freio do telefone, como na mente do dev.
        self.off = False
        self._exceeded: set[str] = set()
        self._stopped = False
        self._guard_at: float | None = None
        self._money: Mapping[str, Any] = {}  # o gasto e o teto de cada projeto aberto, da guarda

    @property
    def controller_id(self) -> str:
        return self._controller_id

    @property
    def model(self) -> str:
        return self._model

    # ------------------------------------------------------------- as instruções

    def _publish_instructions(self) -> None:
        desk, rules = self._desk, self._rules
        parts = (
            ("mesa", self._system),
            ("decisao", "" if desk is None else desk.system),
            ("reuniao", "" if self._voice is None else self._voice.instructions),
            ("regras", "" if rules is None else rules.text),
        )
        self._events.append(instructions.published(self._avatar, parts))

    def _ruled(self) -> list[dict[str, Any]]:
        """As instruções com as regras da casa, guardadas no cache do modelo."""
        text = self._system if self._rules is None else self._rules.add_to(self._system)
        return [{"type": "text", "text": text, "cache_control": {"type": "ephemeral"}}]

    async def _read_rules(self, view: Mapping[str, Any]) -> None:
        """As regras da casa (o M36), na manhã do gerente; o andar da decisão as lê também."""
        raw = cast(Mapping[str, Any], view.get("clock") or {}).get("sim_time")
        try:
            today = None if not raw else datetime.fromisoformat(str(raw)).date()
        except ValueError:
            return
        if self._rules is not None and await self._rules.refresh(today, busy=False):
            if self._desk is not None:
                self._desk.rules = self._rules.text
            self._publish_instructions()

    # ------------------------------------------------------------- a foto e a guarda

    def _track(self, delivery: Mapping[str, Any]) -> dict[str, Any] | None:
        if "view" in delivery:
            self._view = dict(cast(Mapping[str, Any], delivery["view"]))
        elif self._view is not None:
            self._view = apply_delta(self._view, delivery)
        return self._view

    def observe(self, delivery: Mapping[str, Any]) -> None:
        self._track(delivery)

    def on_budget(self, message: Mapping[str, Any]) -> None:
        """O sinal de vida da guarda (`live.budget.v1`): o que está estourado e o freio."""
        self._guard_at = time.monotonic()
        self._exceeded = {str(x) for x in cast(Sequence[Any], message.get("exceeded") or ())}
        self._stopped = bool(message.get("stopped"))
        self._money = cast(Mapping[str, Any], message.get("projects") or {})
        self._update_off()

    def _update_off(self) -> None:
        silent = (
            self._guard_at is not None and time.monotonic() - self._guard_at > GUARD_SILENCE_SECONDS
        )
        off = silent or bool(self._exceeded & {"day", "total"}) or self._stopped
        if off and not self.off:
            self._warn("mind.off", exceeded=sorted(self._exceeded), silent=silent)
        self.off = off

    # ------------------------------------------------------------- a decisão

    async def decide(self, delivery: Mapping[str, Any]) -> dict[str, Any] | None:
        view = self._track(delivery)
        if view is None:
            return {"action": "wait", "params": {"seconds": 5}, "intent": "rotina: esperar a foto"}
        decision = cast(Mapping[str, Any], delivery.get("decision") or {})
        view = {**view, "decision": decision}
        pending, self._pending = self._pending, None
        if pending is not None and decision.get("reason") == "action_rejected":
            self._answers.pop(pending, None)  # o kernel recusou a resposta: a mão vai ao telefone
            self._warn("mind.switchboard_refused", hand=pending)
        waiting = open_hands(view)
        still = {str(h["entity_id"]) for h in waiting}
        self._answers = {k: v for k, v in self._answers.items() if k in still}
        self._update_off()
        calling = None if self.off else summon(view, self._avatar)
        if calling is not None or outside(view, self._avatar):
            return calling  # de fora da sala, sem ninguém a chamar, não há o que propor
        if self.off:
            return dict(self._script.decide(_without_call(view, self._avatar)))
        await self._read_rules(view)
        talk = await self._meet(view, waiting)
        if talk is not None:
            return talk
        if not waiting:
            rejected = decision.get("reason") == "action_rejected"
            mine = await self._loop(view)
            if mine is None and self._desk is not None:
                mine = await self._desk.step(view, rejected=rejected, money=self._money)
            return dict(self._script.decide(view)) if mine is None else mine
        hand = waiting[0]
        hand_id = str(hand["entity_id"])
        if hand_id in self._answers:  # a resposta decidida não subiu: de novo, ou a ligação
            proposal, tries = self._answers[hand_id]
            if tries >= ANSWER_TRIES:
                del self._answers[hand_id]
                return self._call(hand, "a resposta não subiu")
            self._answers[hand_id] = (proposal, tries + 1)
            self._pending = hand_id
            return dict(proposal)
        if hand_id in self._considered:
            return phone(hand)  # olhada e não respondida: a ligação, de novo se a outra não subiu
        self._considered.add(hand_id)
        proposal = await self._consider(view, hand)
        if proposal["action"] == "answer_hand":
            self._answers[hand_id] = (proposal, 1)
            self._pending = hand_id
        return dict(proposal)

    async def _meet(
        self, view: Mapping[str, Any], waiting: Sequence[Mapping[str, Any]]
    ) -> dict[str, Any] | None:
        """A reunião do gerente (o M37): a rotina o leva à mesa e o segura nela; na vez dele, o
        modelo fecha o repasse. Uma mão aberta vem antes, menos na vez dele."""
        found = None if self._voice is None else my_meeting(view, self._avatar)
        if self._voice is None or found is None:
            return None
        a = _attrs(found)
        here = a.get("estado") == "chamada" or self._avatar in str(a.get("presentes")).split()
        if not here or (waiting and a.get("vez") != self._avatar):
            return None
        calm = {**view, "entities": [e for e in _entities(view) if e.get("kind") != HAND]}
        proposal = dict(self._script.decide(calm))
        return await self._voice.step(view, proposal, exceeded=self._exceeded) or proposal

    async def _consider(self, view: Mapping[str, Any], hand: Mapping[str, Any]) -> dict[str, Any]:
        """O modelo olha a mão uma vez: a resposta com a citação conferida, ou a ligação."""
        board = tickets(view)
        number = int(_attrs(hand).get("pedido_numero") or 0)
        own = board.get(number)
        others = sorted((n for n in board if n != number), reverse=True)[:BOARD_MAX]
        parts = [hand_text(hand, _name(view, str(_attrs(hand).get("dev"))))]
        parts.append("O pedido da mão:\n" + (ticket_text(own) if own else "(não está no quadro)"))
        if others:
            parts.append(
                "Os outros pedidos do quadro:\n\n"
                + "\n\n".join(ticket_text(board[n]) for n in others)
            )
        request = ModelRequest(
            model=self._model,
            messages=[{"role": "user", "content": [{"type": "text", "text": "\n\n".join(parts)}]}],
            system=self._ruled(),
            tools=self._tools,
            max_tokens=self._max_tokens,
            effort=self._effort,
            purpose="switchboard",
            avatar_id=self._avatar,
            ticket_id=str(own["entity_id"]) if own else None,  # o custo é do pedido, e do projeto
        )
        try:
            response = await self._port.complete(request)
        except ModelCallError as error:
            self._warn("mind.switchboard_failed", kind=error.kind, hand=str(hand["entity_id"]))
            return self._call(hand, "falha do modelo")
        use = next(
            (u for u in response.tool_uses() if u.get("name") in (ANSWER, CALL)),
            None,
        )
        if use is None or use.get("name") == CALL:
            return self._call(hand, "o modelo ligou" if use else "sem ferramenta")
        return self._answer(hand, board, cast(Mapping[str, Any], use.get("input") or {}))

    def _answer(
        self,
        hand: Mapping[str, Any],
        board: Mapping[int, Mapping[str, Any]],
        said: Mapping[str, Any],
    ) -> dict[str, Any]:
        reply = " ".join(str(said.get("resposta") or "").split())
        excerpt = " ".join(str(said.get("trecho") or "").split()).strip(_QUOTES)
        raw_number = said.get("pedido")
        number = (
            raw_number if isinstance(raw_number, int) and not isinstance(raw_number, bool) else 0
        )
        ticket = board.get(number)
        if not reply or ticket is None or not quoted(ticket, excerpt):
            return self._call(hand, "sem citação conferida")
        options = options_of(hand)
        raw_option = said.get("opcao")
        cite = f"o pedido {number} diz: “{excerpt}”"
        params: dict[str, Any] = {"target": str(hand["entity_id"])}
        if options and raw_option is not None:
            if not isinstance(raw_option, int) or isinstance(raw_option, bool):
                return self._call(hand, "opção inválida")
            if not 1 <= raw_option <= len(options):
                return self._call(hand, "opção fora da mão")
            chosen = options[raw_option - 1]
            params["option"] = raw_option
            params["text"] = cite[: TEXT_MAX - len(chosen) - 2]
        else:
            params["text"] = f"{reply} ({cite})"[:TEXT_MAX]
        self.answered += 1
        self._info("mind.switchboard_answered", hand=str(hand["entity_id"]), ticket=number)
        return {
            "action": "answer_hand",
            "params": params,
            "intent": f"responder a mão do pedido {_attrs(hand).get('pedido_numero')} pelo quadro",
        }

    # ------------------------------------------------------------- o laço

    async def _loop(self, view: Mapping[str, Any]) -> dict[str, Any] | None:
        """A pausa decidida em curso, ou o próximo laço que o modelo ainda não olhou nesta trava."""
        if self._pausing is not None:
            found = next((e for e in _entities(view) if e.get("entity_id") == self._pausing), None)
            a = _attrs(found or {})
            if found is None or a.get("estado") != DOING or a.get("pausa_pedida"):
                self._pausing = None  # pedida, ou o pedido saiu de "fazendo": acabou
            elif self._pause_steps >= PAUSE_STEPS:
                self._warn("mind.pause_gave_up", ticket=self._pausing)
                self._pausing = None
            else:
                return self._pause_step(view, found)
        for ticket in loops(view):
            key = (str(ticket["entity_id"]), stuck_times(ticket))
            if key in self._looked:
                continue
            self._looked.add(key)
            if await self._consider_loop(view, ticket):
                self._pausing, self._pause_steps = key[0], 0
                return self._pause_step(view, ticket)
        return None

    def _pause_step(self, view: Mapping[str, Any], ticket: Mapping[str, Any]) -> dict[str, Any]:
        """Ir ao quadro, e lá pedir a pausa."""
        self._pause_steps += 1
        number = _attrs(ticket).get("numero")
        board = next((e for e in _entities(view) if e.get("kind") == BOARD), None)
        here = cast(Mapping[str, Any], view.get("self") or {}).get("position")
        if board is not None and not _near(here, board.get("position")):
            return {
                "action": "move",
                "params": {"near": str(board["entity_id"])},
                "intent": f"ir ao quadro pausar o pedido {number}",
            }
        return {
            "action": "pause_ticket",
            "params": {"target": str(ticket["entity_id"])},
            "intent": f"pausar o pedido {number}: o dev está em laço",
        }

    async def _consider_loop(self, view: Mapping[str, Any], ticket: Mapping[str, Any]) -> bool:
        """O modelo olha o laço uma vez nesta trava: pausar, ou deixar o dev seguir."""
        ticket_id = str(ticket["entity_id"])
        dev = _name(view, str(_attrs(ticket).get("dono")))
        parts = [loop_text(ticket, dev), "O pedido:\n" + ticket_text(ticket)]
        request = ModelRequest(
            model=self._model,
            messages=[{"role": "user", "content": [{"type": "text", "text": "\n\n".join(parts)}]}],
            system=self._ruled(),
            tools=self._tools,
            max_tokens=self._max_tokens,
            effort=self._effort,
            purpose="switchboard",
            avatar_id=self._avatar,
            ticket_id=ticket_id,
        )
        try:
            response = await self._port.complete(request)
        except ModelCallError as error:
            self._warn("mind.loop_failed", kind=error.kind, ticket=ticket_id)
            return False
        use = next((u for u in response.tool_uses() if u.get("name") in (PAUSE, LEAVE)), None)
        said = cast(Mapping[str, Any], (use or {}).get("input") or {})
        if use is None or use.get("name") == LEAVE:
            self._info("mind.loop_left", ticket=ticket_id, tool=bool(use))
            return False
        self.paused += 1
        self._info("mind.loop_paused", ticket=ticket_id, why=str(said.get("motivo") or "")[:300])
        return True

    def _call(self, hand: Mapping[str, Any], why: str) -> dict[str, Any]:
        self.called += 1
        self._info("mind.switchboard_called", hand=str(hand["entity_id"]), why=why)
        return phone(hand)

    # ------------------------------------------------------------- o resto do contrato

    async def after_proposal(self) -> None:
        return None

    def drain_events(self) -> list[dict[str, Any]]:
        own, self._events = self._events, []
        return own

    def _info(self, event: str, **fields: Any) -> None:
        if self._telemetry is not None:
            self._telemetry.info(event, **fields)

    def _warn(self, event: str, **fields: Any) -> None:
        if self._telemetry is not None:
            self._telemetry.warning(event, **fields)
