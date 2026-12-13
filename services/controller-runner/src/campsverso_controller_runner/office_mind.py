"""A mente com rotina do dev do escritório (ADR-0080, decisão 18; o plano do M24, §2.5 e §3.4).

Uma versão híbrida do harness: o modelo pensa quando há trabalho, e a rotina conduz o resto, de
graça. Para o kernel é um controlador só, `llm`.

- **A rotina** é o dev-script: anda pela sala, pega o pedido, senta, faz as pausas, almoça e avisa.
  Ela recebe a foto inteira, refeita dos deltas da percepção (`apply_delta`).
- **O trabalho de um pedido** é uma sessão do modelo na oficina (`WorkSession`), em segundo plano:
  quando a rotina propõe trabalhar, a sessão começa, e o dev fica na mesa trabalhando enquanto ela
  corre. No `pronto`, o patch é revisado e a entrega sai na hora, sem esperar um pedido de decisão:
  com o patch, o kernel não espera o tempo simulado do pedido (ADR-0080).
- **Fora do mundo vivo** (os testes e a fita, `background=False`): o mundo espera a sessão e a
  revisão, que rodam dentro da decisão; assim a mesma fita reproduz o mesmo dia.
- **O gerente, quando fala com o dev,** recebe a resposta do modelo, numa chamada curta, com o que
  ele está fazendo. O dev nunca responde a outro dev: na terça, 24/nov, o Tiago e o Kenji se
  responderam por seis horas (a emenda de 28/nov da ADR-0093). E um fusível segura qualquer laço
  que sobrar: no máximo `REPLIES_PER_HOUR` respostas do modelo por hora do mundo, e, depois de uma
  falha do modelo, a rotina responde por `REPLY_PAUSE_SECONDS`.

Se o modelo falha na conversa, a rotina responde. Uma sessão que não chega ao `pronto` vira uma
fala com o motivo, e o pedido fica em "fazendo": o dev não recomeça sozinho.

**A memória** (o plano do M24, §2.2 e §2.3), quando ligada: cada entrega vira episódios, pelo
perfil do escritório; cada sessão na oficina vira uma linha; a ferramenta `anotar` guarda o que o
modelo quer lembrar. Ao chegar, o dev revê os dias de trabalho ainda não revistos, numa chamada em
segundo plano, e a sessão de um pedido espera a revisão acabar. A memória vem antes do pedido, na
sessão, e na conversa.

**A mão levantada** (o plano do M29, §2): na sessão, o dev pergunta ao gerente o que não é dele
decidir. A sessão para, com o espaço como está, e a mente propõe a mão ao kernel. Enquanto ela está
aberta, a rotina não trabalha no pedido. A resposta (ou a mão vencida com o "se ninguém responder")
abre a próxima sessão, no mesmo espaço, com a pergunta e a resposta no pedido. A mão vencida sem
plano larga o pedido, como uma sessão que não chega ao fim; a mão recusada pelo kernel (as cotas)
vai à próxima sessão como um aviso.

**As mãos** (ADR-0089): quem programa o pedido é o nosso harness (`api`) ou umas mãos de fora, como
o Claude Code, escolhidas na prancheta junto com o modelo; sem escolha, o padrão do mundo. O robô
do briefing, quando está na bancada, abre a sessão nas duas mãos; se ele falha, a sessão abre com a
memória e o pedido, como antes. No fim, o `workshop.session_finished.v1` diz as mãos, o modelo, as
voltas, os passos, o custo e o tempo.
"""

import asyncio
import contextlib
import time
from collections import deque
from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, cast

from campsverso_controller_runner.hands import (
    ApiHands,
    BenchRobot,
    OfficeHandsWorld,
    RaisedHand,
)
from campsverso_controller_runner.runner import Controller
from campsverso_controller_runner.workshop import WorkshopSession
from campsverso_mind import Clock, Memory, Mind
from campsverso_ports import (
    ComputerError,
    Effort,
    Hands,
    HandsJob,
    HandsLimits,
    HandsResult,
    ModelCallError,
    ModelPort,
    ModelRequest,
    Telemetry,
    Workspace,
)
from campsverso_world_view import apply_delta

type Propose = Callable[[Mapping[str, Any]], Awaitable[None]]

API = "api"  # o nosso harness, sempre presente
BRIEFING = "briefing"  # o robô da bancada que abre a sessão (ADR-0089, decisão 4)
BRIEFING_INPUTS = (".oficina/pedido.md", ".oficina/notas.md")
# Como a memória diz as mãos de uma sessão, na voz do dev.
HANDS_SAID = {
    API: "com as ferramentas de sempre",
    "claude_code": "pelo Claude Code",
    "codex": "pelo Codex",
    "antigravity": "pelo Antigravity",
}

DOING = "fazendo"
# Sem o sinal de vida da guarda por este tempo, a mente desliga (ADR-0080, decisão 16): três sinais
# perdidos, como a tela faz com o pulso do kernel.
GUARD_SILENCE_SECONDS = 15.0
OFF_LINE = "Fiquei sem bateria: não consigo mais programar hoje."
# O freio do telefone (o M29): o `/parar` desliga a mente como o teto, até o `/religar`.
STOPPED_LINE = "O gerente pediu para eu parar: sigo só na rotina até ele religar."
WORK_BLOCK_SECONDS = 60
THINK_SECONDS = 60
SAY_MAX = 280
MANAGER = "gerente"  # o papel de quem o dev responde com o modelo (a emenda de 28/nov da ADR-0093)
REPLIES_PER_HOUR = 20  # o fusível da conversa: as respostas do modelo numa hora do mundo
# O registro da trava (o M29, ADR-0098, decisão 7): o fusível que dispara vira um fato observer.
LIMIT_REACHED = "campsverso.office.limit.reached.v1"
REPLY_PAUSE_SECONDS = 600  # depois de uma falha do modelo na conversa, a rotina responde
REVIEW_WAIT_SECONDS = 120.0  # quanto a sessão de um pedido espera a revisão da manhã acabar
# O computador do dev fora do ar (ADR-0100, decisão 5): o pedido não vira falha, e o dev tenta de
# novo depois de tantos minutos do mundo, e daí a cada 15. Só no expediente, porque só nele a rotina
# trabalha no pedido. O alarme no telefone vem do supervisor, que confere o motor do Docker.
COMPUTER_RETRY_MINUTES = (2, 5, 10, 15)
# A sessão que não chegou à entrega volta sozinha, até três vezes, depois destes minutos do mundo
# (12/dez: a oficina que não subiu e a entrega recusada deixavam o pedido em "fazendo" até a mente
# reiniciar, e o dev em blocos de trabalho sem abrir a oficina).
FAILED_RETRY_MINUTES = (10, 30, 60)


def _me(view: Mapping[str, Any]) -> str:
    return str(cast(Mapping[str, Any], view["self"])["entity_id"])


def _entities(view: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return list(cast(Sequence[Mapping[str, Any]], view.get("entities") or ()))


def heard_from_manager(view: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """O que o gerente disse com este dev, ou perto dele. O que outro dev diz não pede resposta:
    dois devs que se respondem não param mais (a emenda de 28/nov da ADR-0093)."""
    mine = _me(view)
    managers = {
        str(e["entity_id"])
        for e in _entities(view)
        if e.get("kind") == "avatar"
        and cast(Mapping[str, Any], e.get("attributes") or {}).get("papel") == MANAGER
    }
    return [
        h
        for h in cast(Sequence[Mapping[str, Any]], view.get("heard") or ())
        if h["avatar_id"] != mine
        and h.get("listener_id") in (None, mine)
        and str(h["avatar_id"]) in managers
    ]


def _sim_now(view: Mapping[str, Any]) -> datetime | None:
    raw = cast(Mapping[str, Any], view.get("clock") or {}).get("sim_time")
    try:
        return datetime.fromisoformat(str(raw)) if raw else None
    except ValueError:
        return None


def doing_ticket(view: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """O pedido em que o dev trabalha: o dele em "fazendo"."""
    mine = _me(view)
    for entity in _entities(view):
        attrs = cast(Mapping[str, Any], entity.get("attributes") or {})
        if (
            entity.get("kind") == "ticket"
            and attrs.get("estado") == DOING
            and attrs.get("dono") == mine
        ):
            return entity
    return None


# A ferramenta da conversa (ADR-0093, decisão 10): o que o dev pode fazer agora na sala, quando
# combina na conversa. Cada ação vira o desejo que a rotina cumpre (o `wish` do dev-script).
AGIR = "agir"
AGREED = "Combinado."


def actions_now(view: Mapping[str, Any], working: bool) -> dict[str, str]:
    """As ações da conversa que cabem agora, do nome que o modelo vê à ação do kernel: ir para casa,
    só convocado e sem sessão; uma pausa, sem pedido em andamento; a luz, para o lado contrário ao
    dela."""
    mine = _me(view)
    myself = next((e for e in _entities(view) if e.get("entity_id") == mine), None)
    attrs = cast(Mapping[str, Any], (myself or {}).get("attributes") or {})
    found: dict[str, str] = {}
    if attrs.get("convocado_por") is not None and not working:
        found["ir_para_casa"] = "go_home"
    if doing_ticket(view) is None and not working:
        found.update({"cafe": "coffee", "tv": "tv", "videogame": "videogame"})
    switch = next((e for e in _entities(view) if e.get("kind") == "light_switch"), None)
    if switch is not None:
        lit = bool(cast(Mapping[str, Any], switch.get("attributes") or {}).get("acesa"))
        found["apagar_luz" if lit else "acender_luz"] = "light_off" if lit else "light_on"
    return found


def agir_tool(actions: Mapping[str, str]) -> dict[str, Any]:
    return {
        "name": AGIR,
        "description": (
            "Faz agora, na sala, o que você combinou na conversa: ir para casa, uma pausa ou a luz."
            " Use só quando for fazer de verdade; o que não está aqui, você não pode fazer agora."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"acao": {"type": "string", "enum": sorted(actions)}},
            "required": ["acao"],
        },
    }


def robots_in(view: Mapping[str, Any]) -> list[BenchRobot]:
    """Os robôs da bancada, na ordem dos apoios."""
    found: list[BenchRobot] = []
    for entity in _entities(view):
        attrs = cast(Mapping[str, Any], entity.get("attributes") or {})
        if entity.get("kind") == "robot" and attrs.get("nome") and attrs.get("modulo"):
            found.append(
                BenchRobot(
                    str(entity["entity_id"]),
                    str(attrs["nome"]),
                    str(attrs["modulo"]),
                    str(attrs.get("descricao") or ""),
                )
            )
    return sorted(found, key=lambda r: r.entity_id)


HAND = "hand"
HAND_ANSWERED, HAND_EXPIRED = "respondida", "vencida"
HAND_RAISED = "campsverso.office.hand.raised.v1"
REJECTED = "campsverso.action.rejected.v1"


def hands_of(view: Mapping[str, Any], ticket_id: str) -> list[Mapping[str, Any]]:
    """As mãos do dev num pedido, respondidas ou vencidas, na ordem em que subiram."""
    mine = _me(view)
    found = [
        cast(Mapping[str, Any], e.get("attributes") or {})
        for e in _entities(view)
        if e.get("kind") == HAND
    ]
    closed = [
        a
        for a in found
        if a.get("dev") == mine
        and a.get("pedido") == ticket_id
        and a.get("estado") in (HAND_ANSWERED, HAND_EXPIRED)
    ]
    return sorted(closed, key=lambda a: int(a.get("numero") or 0))


def dropped(hand: Mapping[str, Any]) -> bool:
    """A mão vencida sem o "se ninguém responder": o dev larga o pedido."""
    return hand.get("estado") == HAND_EXPIRED and not hand.get("se_ninguem_responder")


def hand_lines(hands: Sequence[Mapping[str, Any]]) -> list[str]:
    """A pergunta e a resposta de cada mão do pedido, para a sessão seguinte."""
    lines: list[str] = []
    for hand in hands:
        lines.append(f"Você levantou a mão neste pedido: {hand.get('pergunta', '')}")
        if hand.get("estado") == HAND_ANSWERED:
            lines.append(f"O gerente respondeu: {hand.get('resposta', '')}")
        else:
            plan = hand.get("se_ninguem_responder")
            lines.append(f"Ninguém respondeu a tempo. Siga pelo que você escreveu: {plan}")
    return lines


def brief(ticket: Mapping[str, Any], hands: Sequence[Mapping[str, Any]] = ()) -> str:
    """O pedido como ele chega à sessão: o número, o título, o que fazer, o aceite, a devolução e
    as mãos levantadas nele."""
    a = cast(Mapping[str, Any], ticket.get("attributes") or {})
    lines = [
        f"Pedido {a.get('numero')}: {a.get('titulo', '')}",
        "",
        f"O que fazer: {a.get('descricao') or '(sem descrição)'}",
        f"Teste de aceite: {a.get('aceite') or '(nenhum)'}",
    ]
    if a.get("comentario"):
        lines.append(f"O gerente devolveu o pedido, com este comentário: {a['comentario']}")
    lines += hand_lines([h for h in hands if not dropped(h)])
    return "\n".join(lines)


class OfficeMind:
    controller_type = "llm"

    def __init__(
        self,
        script: Controller,
        mind: Mind,
        port: ModelPort,
        workshop: WorkshopSession,
        *,
        controller_id: str,
        avatar_id: str,
        model: str,
        session_tools: Sequence[Mapping[str, Any]],
        session_instructions: str,
        chat_instructions: str,
        effort: Effort | None = "medium",
        max_steps: int = 60,
        telemetry: Telemetry | None = None,
        memory: Memory | None = None,
        background: bool = True,
        hands: Mapping[str, Hands] | None = None,
        default_harness: str = API,
        hands_model: str | None = None,
        hands_instructions: str = "",
        model_ok: Callable[[str], bool] | None = None,
        spent: Callable[[str], float] | None = None,
    ) -> None:
        self._script = script
        self._background = background
        self._port = port
        self._workshop = workshop
        self._controller_id = controller_id
        self._avatar = avatar_id
        self._model = model
        self._memory = memory
        note_tool = None if memory is None else memory.settings.profile.note_tool
        self._note = None if note_tool is None else str(note_tool["name"])
        self._tools = [dict(t) for t in session_tools] + (
            [] if note_tool is None else [dict(note_tool)]
        )
        self._identity = f"{mind.card.strip()}\n\n{mind.notes.strip()}"
        self._session_system = f"{self._identity}\n\n{session_instructions.strip()}"
        self._chat_system = f"{self._identity}\n\n{chat_instructions.strip()}"
        self._effort: Effort | None = effort
        self._max_steps = max_steps
        # As mãos (ADR-0089): o nosso harness sempre, e as de fora que a raiz de composição der. O
        # pedido escolhe; sem escolha, `default_harness`. As de fora leem as instruções delas.
        self._hands: dict[str, Hands] = {
            API: ApiHands(
                port,
                workshop,
                tools=self._tools,
                robot_tool=mind.robot_tool,
                note_tool=self._note,
                hand_tool=mind.hand_tool,
            ),
            **dict(hands or {}),
        }
        self._default_harness = default_harness
        # O sistema padrão do dev (ADR-0093, decisão 18): o harness e o modelo dele, que pode não
        # ser o da mente (o Kenji conversa pelo Astra da OpenRouter e programa pelo do Codex).
        self._hands_model = hands_model or model
        self._hands_system = f"{self._identity}\n\n{hands_instructions.strip()}"
        self._model_ok: Callable[[str], bool] = model_ok or _any_model
        self._spent = spent
        self._session_model = model
        self._telemetry = telemetry
        self._view: dict[str, Any] | None = None
        self._task: asyncio.Task[None] | None = None
        self._working_on: str | None = None
        self._stop = False
        self.failed: set[str] = set()  # pedidos cuja sessão não chegou ao pronto
        # As voltas de um pedido que falhou: quantas já houve e quando vem a próxima (None: nunca).
        self._retry: dict[str, tuple[int, datetime | None]] = {}
        # Os pedidos à espera do computador: quantas vezes ele falhou e até quando o dev espera.
        self._computer_down: dict[str, tuple[int, datetime | None]] = {}
        # A mão (o M29): a recusa do kernel, que vai à próxima sessão do pedido, e as mãos vencidas
        # sem plano já tratadas.
        self._refused: dict[str, str] = {}
        self._asked: str | None = None  # o pedido da última mão proposta
        self._dropped: set[str] = set()
        self._thinking: set[str] = set()  # pedidos cujo tempo simulado acabou: o dev pensa sentado
        self.propose: Propose | None = None  # a entrega fora de um pedido de decisão: o runner
        self.sessions = 0
        self.replies = 0
        self.gave_up = False
        # O fusível da conversa: quando o modelo respondeu, na hora do mundo, e até quando a rotina
        # responde depois de uma falha.
        self._reply_times: deque[datetime] = deque()
        self._reply_paused_until: datetime | None = None
        self._fuse_warned = False
        self._events: list[dict[str, Any]] = []  # o que a mente publica além do caderno
        # O orçamento (ADR-0080, decisão 15): o teto do dia ou do total desliga a mente, e a rotina
        # conduz o dev; o de um pedido para a sessão dele. Sem sinal da guarda, a mente desliga. O
        # freio da guarda (o `/parar` do telefone, o M29) também.
        self.off = False
        self._said_off = False
        self._exceeded: set[str] = set()
        self._stopped = False
        self._guard_at: float | None = None
        # A revisão da manhã: no máximo uma tentativa por dia do mundo, em segundo plano.
        self._review: asyncio.Task[None] | None = None
        self._review_day: int | None = None
        self.reviews = 0

    @property
    def controller_id(self) -> str:
        return self._controller_id

    @property
    def model(self) -> str:
        return self._model

    @property
    def working(self) -> bool:
        return self._task is not None and not self._task.done()

    # ------------------------------------------------------------- a foto

    def _track(self, delivery: Mapping[str, Any]) -> dict[str, Any] | None:
        if "view" in delivery:
            self._view = dict(cast(Mapping[str, Any], delivery["view"]))
        elif self._view is not None:
            self._view = apply_delta(self._view, delivery)
        return self._view

    def observe(self, delivery: Mapping[str, Any]) -> None:
        self._track(delivery)
        self._hand_settled(delivery)
        if self._memory is not None:
            self._memory.observe(delivery)

    # ------------------------------------------------------------- o orçamento

    def on_budget(self, message: Mapping[str, Any]) -> None:
        """O sinal de vida da guarda (`live.budget.v1`): o que está estourado agora."""
        self._guard_at = time.monotonic()
        self._exceeded = {str(x) for x in cast(Sequence[Any], message.get("exceeded") or ())}
        self._stopped = bool(message.get("stopped"))
        # O teto de um pedido para só a sessão dele, entre um passo e outro (`_must_stop`), e não
        # liga o `_stop`, que é da mente inteira: até 13/dez, ele ficava ligado e parava as
        # sessões de todos os pedidos seguintes (o plano do M32, §7).
        self._update_off()

    def _must_stop(self, ticket_id: str) -> bool:
        """Se a sessão do pedido para no próximo passo: a mente desligou ou está saindo, o pedido
        bateu no teto dele, ou o gerente o arquivou (o cancelar, ADR-0103, decisão 14)."""
        return self._stop or ticket_id in self._exceeded or self._archived(ticket_id)

    def _archived(self, ticket_id: str) -> bool:
        """Se o pedido está arquivado na última foto."""
        entities = cast(Sequence[Mapping[str, Any]], (self._view or {}).get("entities") or ())
        found = next((e for e in entities if e.get("entity_id") == ticket_id), None)
        attributes = cast(Mapping[str, Any], (found or {}).get("attributes") or {})
        return attributes.get("estado") == "arquivado"

    def _update_off(self) -> None:
        silent = (
            self._guard_at is not None and time.monotonic() - self._guard_at > GUARD_SILENCE_SECONDS
        )
        off = silent or bool(self._exceeded & {"day", "total"}) or self._stopped
        if off and not self.off:
            self._stop = True
            exceeded = sorted(self._exceeded)
            self._warn("mind.off", exceeded=exceeded, silent=silent, stopped=self._stopped)
        if not off and self.off:
            self._said_off = False  # o operador subiu o teto: a mente volta e pode avisar de novo
            self._stop = False
        self.off = off

    # ------------------------------------------------------------- a decisão

    async def decide(self, delivery: Mapping[str, Any]) -> dict[str, Any] | None:
        view = self._track(delivery)
        if view is None:
            return {"action": "wait", "params": {"seconds": 5}, "intent": "rotina: esperar a foto"}
        decision = cast(Mapping[str, Any], delivery.get("decision") or {})
        view = {**view, "decision": decision}
        if self._memory is not None:
            self._memory.observe(delivery)
        self._update_off()
        if self.off:
            if not self._said_off:
                self._said_off = True
                return _say(STOPPED_LINE if self._stopped else OFF_LINE)
            proposal = dict(self._script.decide(view))
            proposal.pop("workshop", None)
            return self._no_bare_delivery(proposal, view)
        await self._maybe_review()
        heard = heard_from_manager(view)
        if heard and self._may_reply(_sim_now(view)):
            reply = await self._reply(view, heard)
            if reply is not None:
                return reply
        self._hand_settled(delivery)
        if self.working:
            return self._keep_working(view, delivery)
        proposal = dict(self._script.decide(view))
        proposal.pop("workshop", None)  # a sessão fixa do script é só da reserva sem modelo
        ticket = doing_ticket(view)
        ticket_id = None if ticket is None else str(ticket["entity_id"])
        if ticket_id is not None:
            self._retry_due(ticket_id, view)
        if (
            proposal.get("action") == "work"
            and ticket is not None
            and ticket_id is not None
            and ticket_id not in self.failed
            and ticket_id not in self._exceeded
            and not self._waiting_computer(ticket_id, view)
        ):
            if ticket_id == self._asked:  # a mão a caminho do kernel: nada de sessão nova
                return {"action": "wait", "params": {"seconds": 5}, "intent": "esperar a mão subir"}
            given_up = self._hand_dropped(view, ticket)
            if given_up is not None:
                return given_up
            self._begin(ticket_id)
            if not self._background:
                return await self._session(ticket)  # o mundo espera: a entrega é a decisão
            self._task = asyncio.create_task(self._run_session(ticket))
            return self._keep_working(view, delivery)
        return self._no_bare_delivery(proposal, view)

    def _no_bare_delivery(
        self, proposal: dict[str, Any], view: Mapping[str, Any]
    ) -> dict[str, Any]:
        """A rotina não entrega sem patch: com a mente, só a oficina entrega. Quando o tempo
        simulado do pedido acaba, o dev-script propõe a entrega sem patch, que o kernel aceita (é a
        entrega do mundo sem modelo); aqui, o pedido que falhou ou estourou o teto sairia
        "entregue" sem código (o plano do M32, §7). O dev fica pensando, à espera da próxima volta
        da oficina."""
        if proposal.get("action") != "deliver":
            return proposal
        params = cast(Mapping[str, Any], proposal.get("params") or {})
        if params.get("patch") is not None:
            return proposal
        number = cast(Mapping[str, Any], (doing_ticket(view) or {}).get("attributes") or {}).get(
            "numero", "?"
        )
        intent = f"pensando no pedido {number}: a entrega só sai da oficina"
        return {"action": "wait", "params": {"seconds": THINK_SECONDS}, "intent": intent}

    def _keep_working(self, view: Mapping[str, Any], delivery: Mapping[str, Any]) -> dict[str, Any]:
        """Na mesa, enquanto a sessão corre: o trabalho em blocos e, depois do tamanho simulado do
        pedido, sentado, pensando."""
        number = cast(Mapping[str, Any], (doing_ticket(view) or {}).get("attributes") or {}).get(
            "numero", "?"
        )
        intent = f"pensando no pedido {number} ({self._session_model})"
        if self._working_on is not None and _rejected_done(delivery):
            self._thinking.add(self._working_on)
        if self._working_on in self._thinking:
            return {"action": "wait", "params": {"seconds": THINK_SECONDS}, "intent": intent}
        return {"action": "work", "params": {"seconds": WORK_BLOCK_SECONDS}, "intent": intent}

    # ------------------------------------------------------------- a mão levantada

    def _hand_settled(self, delivery: Mapping[str, Any]) -> None:
        """A mão proposta subiu (`office.hand.raised.v1`) ou o kernel a recusou (as cotas): até um
        dos dois, a sessão do pedido não recomeça. A recusa vai à próxima sessão, que segue sem a
        resposta."""
        if self._asked is None:
            return
        for event in cast(Sequence[Mapping[str, Any]], delivery.get("events") or ()):
            data = cast(Mapping[str, Any], event.get("data") or {})
            if data.get("avatar_id") != self._avatar:
                continue
            if event.get("type") == HAND_RAISED:
                self._asked = None
                return
            if event.get("type") == REJECTED and data.get("action") == "raise_hand":
                self._refused[self._asked] = str(data.get("detail") or data.get("reason"))
                self._asked = None
                return

    def _hand_dropped(
        self, view: Mapping[str, Any], ticket: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """A última mão do pedido venceu sem o "se ninguém responder": o dev larga o pedido, como
        uma sessão que não chega ao fim, e avisa."""
        ticket_id = str(ticket["entity_id"])
        hands = hands_of(view, ticket_id)
        last = hands[-1] if hands else None
        if last is None or not dropped(last) or str(last.get("numero")) in self._dropped:
            return None
        self._dropped.add(str(last.get("numero")))
        self.failed.add(ticket_id)
        number = cast(Mapping[str, Any], ticket.get("attributes") or {}).get("numero", "?")
        self._warn("mind.hand_dropped", ticket=ticket_id)
        return _say(
            f"Ninguém respondeu à minha pergunta no pedido {number}, e eu não tinha como seguir"
            " sem a resposta: larguei o pedido."
        )

    def _hand_proposal(
        self, ticket: Mapping[str, Any], hand: RaisedHand, number: object
    ) -> dict[str, Any]:
        """A mão que a sessão levantou, como proposta ao kernel."""
        params: dict[str, Any] = {"target": str(ticket["entity_id"]), "question": hand.question}
        if hand.options:
            params["options"] = list(hand.options)
        if hand.fallback:
            params["fallback"] = hand.fallback
        self._asked = str(ticket["entity_id"])
        return {
            "action": "raise_hand",
            "params": params,
            "intent": f"perguntar sobre o pedido {number}",
        }

    def _brief(self, ticket: Mapping[str, Any]) -> str:
        """O pedido com as mãos dele e, se o kernel recusou a última, o motivo."""
        ticket_id = str(ticket["entity_id"])
        text = brief(ticket, hands_of(self._view or {}, ticket_id))
        refused = self._refused.pop(ticket_id, None)
        if refused is not None:
            text += (
                f"\nA sua mão não subiu: {refused}. Siga sem a resposta e diga no resumo o que"
                " decidiu."
            )
        return text

    # ------------------------------------------------------------- a sessão

    def _begin(self, ticket_id: str) -> None:
        self._working_on = ticket_id
        self.sessions += 1

    async def _run_session(self, ticket: Mapping[str, Any]) -> None:
        """A sessão em segundo plano: o que ela devolve sai na hora, pelo runner."""
        outcome = await self._session(ticket)
        if self.propose is not None:
            await self.propose(outcome)

    def _choose(self, ticket: Mapping[str, Any]) -> tuple[str, str]:
        """O sistema do pedido (ADR-0089; ADR-0093, decisão 18): o da prancheta, que o kernel já
        conferiu como par, ou o padrão do dev. Qualquer dev usa qualquer sistema. Mãos que não
        estão ligadas viram o padrão do dev (ou o nosso harness, com o modelo da mente), e um
        modelo que a porta não atende no nosso harness vira o da mente, com um aviso."""
        a = cast(Mapping[str, Any], ticket.get("attributes") or {})
        ticket_id = str(ticket["entity_id"])
        harness = str(a.get("maos") or self._default_harness)
        model = str(a.get("modelo") or self._hands_model)
        if harness not in self._hands:
            self._warn("mind.hands_unavailable", ticket=ticket_id, hands=harness)
            fallback = self._default_harness in self._hands and harness != self._default_harness
            harness = self._default_harness if fallback else API
            model = self._hands_model if fallback else self._model
        if harness == API and model != self._model and not self._model_ok(model):
            self._warn("mind.model_unavailable", ticket=ticket_id, model=model)
            model = self._model
        return harness, model

    async def _session(self, ticket: Mapping[str, Any]) -> dict[str, Any]:
        """A sessão de um pedido na oficina, pelas mãos: devolve a entrega com o patch, ou a fala
        com o motivo."""
        ticket_id = str(ticket["entity_id"])
        number = cast(Mapping[str, Any], ticket.get("attributes") or {}).get("numero", "?")
        harness, model = self._choose(ticket)
        self._session_model = model
        tests = ""
        steps = 0
        cost: float | None = None
        await self._await_review()
        robots = robots_in(self._view or {})
        try:
            space = await self._workshop.begin(ticket_id)
            started = time.monotonic()
            before = None if self._spent is None else self._spent(ticket_id)
            world = OfficeHandsWorld(
                self._workshop,
                space,
                robots,
                self._memory,
                lambda: self._must_stop(ticket_id),
                harness=harness,
                model=model,
            )
            job = HandsJob(
                ticket_id=ticket_id,
                opening=await self._opening(ticket, space, robots),
                system=self._session_system if harness == API else self._hands_system,
                model=model,
                avatar_id=self._avatar,
                effort=self._effort,
                # O nosso harness segue com os passos dele; as de fora, com os tetos da sessão
                # (ADR-0089, decisão 8).
                limits=HandsLimits(max_turns=self._max_steps) if harness == API else HandsLimits(),
            )
            await self._workshop.computer("trabalhando", running=harness, ticket_id=ticket_id)
            try:
                result = await self._hands[harness].run(space, job, world)
            finally:
                await self._workshop.computer("ligado")
            steps = result.turns
            tests = result.tests
            cost = (
                result.cost_usd
                if before is None or self._spent is None
                else (self._spent(ticket_id) - before)
            )
            await self._workshop.finished(
                space,
                result,
                harness=harness,
                model=model,
                cost_usd=cost,
                duration_ms=int((time.monotonic() - started) * 1000),
            )
            raised = world.raised
            outcome = (
                self._hand_proposal(ticket, raised, number)
                if raised is not None
                else await self._outcome(space, result, number)
            )
        except ComputerError as error:  # o computador fora do ar: espera, sem desistir do pedido
            self._warn("mind.computer_down", ticket=ticket_id, error=repr(error)[:300])
            return self._computer_failed(ticket_id, number)
        except Exception as error:  # a oficina caiu: o dev diz, e o pedido fica em fazendo
            self._warn("mind.session_failed", ticket=ticket_id, error=repr(error))
            outcome = _say(f"Não consegui trabalhar no pedido {number}: a oficina falhou.")
        self._computer_down.pop(ticket_id, None)
        if self._archived(ticket_id):  # cancelado no meio: nada a entregar nem a tentar de novo
            outcome = _say(f"O pedido {number} foi arquivado: parei o trabalho nele.")
            self._remember_session(ticket_id, number, outcome, steps, tests, harness, model, cost)
            self._retry.pop(ticket_id, None)
            return dict(outcome)
        self._remember_session(ticket_id, number, outcome, steps, tests, harness, model, cost)
        if outcome.get("action") not in ("deliver", "raise_hand"):
            self._fail(ticket_id)
        else:
            self._retry.pop(ticket_id, None)
        return dict(outcome)

    def _fail(self, ticket_id: str) -> None:
        """A sessão não chegou à entrega: o pedido sai da oficina e volta depois da espera da vez,
        até acabarem as voltas."""
        self.failed.add(ticket_id)
        tries, _ = self._retry.get(ticket_id, (0, None))
        now = None if self._view is None else _sim_now(self._view)
        if tries >= len(FAILED_RETRY_MINUTES) or now is None:
            self._retry[ticket_id] = (tries, None)
            return
        self._retry[ticket_id] = (tries + 1, now + timedelta(minutes=FAILED_RETRY_MINUTES[tries]))

    def _retry_due(self, ticket_id: str, view: Mapping[str, Any]) -> None:
        """Chegou a hora da próxima volta de um pedido que falhou: ele volta à oficina."""
        _, when = self._retry.get(ticket_id, (0, None))
        now = _sim_now(view)
        if ticket_id in self.failed and when is not None and now is not None and now >= when:
            self.failed.discard(ticket_id)
            self._warn("mind.session_retry", ticket=ticket_id)

    def _waiting_computer(self, ticket_id: str, view: Mapping[str, Any]) -> bool:
        """Se o pedido espera o computador voltar (ADR-0100, decisão 5)."""
        down = self._computer_down.get(ticket_id)
        now = _sim_now(view)
        return down is not None and down[1] is not None and now is not None and now < down[1]

    def _computer_failed(self, ticket_id: str, number: object) -> dict[str, Any]:
        """O computador não ligou: a próxima tentativa fica para depois da espera, e o dev diz uma
        vez na conversa; nas outras, só espera."""
        tries, _ = self._computer_down.get(ticket_id, (0, None))
        minutes = COMPUTER_RETRY_MINUTES[min(tries, len(COMPUTER_RETRY_MINUTES) - 1)]
        now = None if self._view is None else _sim_now(self._view)
        until = None if now is None else now + timedelta(minutes=minutes)
        self._computer_down[ticket_id] = (tries + 1, until)
        if tries == 0:
            return _say(
                f"Não consegui abrir o meu computador para o pedido {number}: ele está fora do"
                " ar. Tento de novo daqui a pouco."
            )
        intent = f"esperar o computador voltar (pedido {number}, tentativa {tries + 1})"
        return {"action": "wait", "params": {"seconds": 5}, "intent": intent}

    def _plain_opening(self, ticket: Mapping[str, Any]) -> str:
        """A abertura sem o briefing: a memória, se ligada, e o pedido."""
        if self._memory is None or self._memory.clock is None:
            return self._brief(ticket)
        return f"{self._memory.block(self._memory.clock)}\n\n{self._brief(ticket)}"

    async def _opening(
        self, ticket: Mapping[str, Any], space: Workspace, robots: Sequence[BenchRobot]
    ) -> str:
        """O que abre a sessão (ADR-0089, decisão 4): o briefing, montado pelo robô da bancada a
        partir do pedido e da memória, que o controlador escreve na parte do espaço fora do diff.
        Sem o robô na bancada, ou se ele falha, a memória e o pedido, como antes."""
        plain = self._plain_opening(ticket)
        robot = next((r for r in robots if r.name == BRIEFING), None)
        if robot is None:
            return plain
        memory = self._memory
        notes = "" if memory is None or memory.clock is None else memory.block(memory.clock)
        # Pelo próprio espaço, e não pela pasta do Mac: no computador do dev (ADR-0096), o espaço
        # mora lá dentro.
        for name, content in (("pedido.md", self._brief(ticket)), ("notas.md", notes)):
            wrote = await space.write(f".oficina/{name}", content + "\n")
            if not wrote.ok:
                self._warn(
                    "mind.briefing_failed", ticket=str(ticket["entity_id"]), error=wrote.text
                )
                return plain
        result = await self._workshop.robot(
            space, robot.entity_id, robot.module, list(BRIEFING_INPUTS), whole=True
        )
        # A primeira linha é a do robô na tela ("chamando o robô ...: saída 0"); o resto é o texto.
        text = result.text.split("\n", 1)[1].strip() if "\n" in result.text else ""
        if not result.ok or not text:
            self._warn(
                "mind.briefing_failed", ticket=str(ticket["entity_id"]), summary=result.summary
            )
            return plain
        return text

    def _remember_session(
        self,
        ticket_id: str,
        number: object,
        outcome: Mapping[str, Any],
        steps: int,
        tests: str,
        harness: str,
        model: str,
        cost: float | None,
    ) -> None:
        """A sessão numa linha da memória: as mãos e o modelo, o que saiu dela, quantos passos, o
        custo e os últimos testes."""
        memory = self._memory
        if memory is None or memory.clock is None:
            return
        params = cast(Mapping[str, Any], outcome.get("params") or {})
        delivered = outcome.get("action") == "deliver"
        if outcome.get("action") == "raise_hand":
            what = "parei para levantar a mão ao gerente"
        elif delivered:
            what = f"terminei: {str(outcome.get('intent', '')).split(': ', 1)[-1]}"
        else:
            what = f"não entreguei: {params.get('text', '')}"
        detail = f"; testes: {tests}" if tests else ""
        hands = HANDS_SAID.get(harness, f"pelas mãos {harness}")
        spent = "" if cost is None else f", US$ {cost:.2f}".replace(".", ",")
        memory.record(
            memory.clock,
            f"trabalhei no pedido {number} na oficina {hands} ({model}), em {steps} passos{spent};"
            f" {what}{detail}",
            7 if delivered else 8,
            "workshop",
            (ticket_id,),
        )

    async def _outcome(
        self, space: Workspace, result: HandsResult, number: object
    ) -> dict[str, Any]:
        summary = result.summary
        if not result.done:
            self._warn("mind.session_unfinished", reason=result.reason, steps=result.turns)
            return _say(f"Não consegui terminar o pedido {number}: {result.reason}.")
        intent = (
            f"entregar o pedido {number}: {summary}" if summary else f"entregar o pedido {number}"
        )
        deliver: dict[str, Any] = {"action": "deliver", "params": {}, "intent": intent[:500]}
        stamp = f"{space.base[:12]}-{self.sessions}"
        return await self._workshop.finish(space, deliver, stamp)

    async def stop(self) -> None:
        """Para a sessão entre um passo e outro, e espera ela acabar; a revisão também."""
        self._stop = True
        for task in (self._task, self._review):
            if task is not None:
                with contextlib.suppress(Exception):
                    await asyncio.wait_for(task, 30)

    # ------------------------------------------------------------- a revisão da manhã

    async def _maybe_review(self) -> None:
        """Na primeira decisão de cada dia do mundo (o dev só decide dentro da sala), a revisão dos
        dias de trabalho ainda não revistos, até três, em segundo plano."""
        memory = self._memory
        clock = None if memory is None else memory.clock
        if memory is None or clock is None or self._review_day == clock.day:
            return
        self._review_day = clock.day
        days = memory.pending_days(clock)
        if days:
            if self._background:
                self._review = asyncio.create_task(self._run_review(clock, days))
            else:
                await self._run_review(clock, days)  # fora do mundo vivo, dentro da decisão

    async def _run_review(self, clock: Clock, days: Sequence[int]) -> None:
        memory = self._memory
        assert memory is not None
        memory.attempted(days[-1])
        request = memory.review_request(self._identity, clock, days, self._model)
        try:
            response = await self._port.complete(request)
        except ModelCallError as error:
            self._warn("mind.review_failed", kind=error.kind, days=list(days))
            return
        if memory.apply_reflection(request, response, clock, days[-1], days) is None:
            self._warn("mind.review_no_tool", days=list(days))
            return
        self.reviews += 1
        if self._telemetry is not None:
            self._telemetry.info("mind.reviewed", days=list(days))

    async def _await_review(self) -> None:
        """A sessão de um pedido começa depois da revisão, para ter o plano do dia."""
        if self._review is not None and not self._review.done():
            with contextlib.suppress(Exception):
                await asyncio.wait_for(asyncio.shield(self._review), REVIEW_WAIT_SECONDS)

    # ------------------------------------------------------------- a conversa

    def _may_reply(self, now: datetime | None) -> bool:
        """O fusível: a rotina responde quando o modelo já respondeu `REPLIES_PER_HOUR` vezes na
        última hora do mundo, ou na pausa depois de uma falha."""
        if now is None:
            return True
        if self._reply_paused_until is not None and now < self._reply_paused_until:
            return False
        while self._reply_times and now - self._reply_times[0] >= timedelta(hours=1):
            self._reply_times.popleft()
        if len(self._reply_times) < REPLIES_PER_HOUR:
            self._fuse_warned = False
            return True
        if not self._fuse_warned:
            self._fuse_warned = True
            self._warn("mind.reply_fuse", replies=len(self._reply_times), per_hour=REPLIES_PER_HOUR)
            self._events.append(
                {
                    "type": LIMIT_REACHED,
                    "data": {
                        "limit": "respostas_dev",
                        "who": self._avatar,
                        "outcome": "rotina",
                        "threshold": REPLIES_PER_HOUR,
                        "value": len(self._reply_times),
                    },
                }
            )
        return False

    async def _reply(
        self, view: Mapping[str, Any], heard: Sequence[Mapping[str, Any]]
    ) -> dict[str, Any] | None:
        """A resposta do modelo a quem falou; None (a rotina responde) se o modelo falha."""
        last = heard[-1]
        ticket = doing_ticket(view)
        status = (
            f"Você está trabalhando no pedido {brief(ticket).splitlines()[0]}"
            + (" (a sessão na oficina está correndo)." if self.working else ".")
            if ticket is not None
            else "Você não tem pedido em andamento."
        )
        said = "\n".join(f"{h['avatar_id']}: {h['text']}" for h in heard)
        clock = cast(Mapping[str, Any], view.get("clock") or {})
        user = f"Agora: {str(clock.get('sim_time', ''))[11:16]}. {status}\n\nOuviu:\n{said}"
        if self._memory is not None and self._memory.clock is not None:
            user = f"{self._memory.block(self._memory.clock)}\n\n{user}"
        actions = actions_now(view, self.working)
        request = ModelRequest(
            model=self._model,
            messages=[{"role": "user", "content": [{"type": "text", "text": user}]}],
            system=[
                {"type": "text", "text": self._chat_system, "cache_control": {"type": "ephemeral"}}
            ],
            tools=[agir_tool(actions)] if actions else [],
            max_tokens=1024,
            effort="low",
            purpose="conversation",
            avatar_id=self._avatar,
            ticket_id=None if ticket is None else str(ticket["entity_id"]),
        )
        now = _sim_now(view)
        if now is not None:
            self._reply_times.append(now)
        try:
            response = await self._port.complete(request)
        except ModelCallError as error:
            if now is not None:
                self._reply_paused_until = now + timedelta(seconds=REPLY_PAUSE_SECONDS)
            self._warn("mind.reply_failed", kind=error.kind, pause_seconds=REPLY_PAUSE_SECONDS)
            return None
        text = " ".join(response.text().split())
        # O que ele combinou e vai fazer (ADR-0093, decisão 10): o desejo que a rotina cumpre.
        chosen = next(
            (
                str(cast(Mapping[str, Any], use.get("input") or {}).get("acao") or "")
                for use in response.tool_uses()
                if use.get("name") == AGIR
            ),
            "",
        )
        if chosen in actions and hasattr(self._script, "wish"):
            routine: Any = self._script  # o dev-script, com o `wish` que ele cumpre
            routine.wish = actions[chosen]
            if self._telemetry is not None:
                self._telemetry.info("mind.agreed", action=actions[chosen])
            text = text or AGREED
        if not text:
            return None
        self.replies += 1
        return {
            "action": "say",
            "params": {"text": text[:SAY_MAX], "to": str(last["avatar_id"])},
            "intent": "responder a quem falou comigo",
        }

    # ------------------------------------------------------------- o resto do contrato

    async def after_proposal(self) -> None:
        return None

    def drain_events(self) -> list[dict[str, Any]]:
        """O caderno da mente e as travas que ela atingiu (o fusível de respostas, o M29)."""
        own, self._events = self._events, []
        return ([] if self._memory is None else self._memory.drain_events()) + own

    def _warn(self, event: str, **fields: Any) -> None:
        if self._telemetry is not None:
            self._telemetry.warning(event, **fields)


def _any_model(_model: str) -> bool:
    return True


def _say(text: str) -> dict[str, Any]:
    return {"action": "say", "params": {"text": text[:SAY_MAX]}, "intent": "avisar sobre o pedido"}


def _rejected_done(delivery: Mapping[str, Any]) -> bool:
    """A última proposta foi recusada porque o trabalho simulado do pedido acabou."""
    decision = cast(Mapping[str, Any], delivery.get("decision") or {})
    if decision.get("reason") != "action_rejected":
        return False
    for event in reversed(cast(Sequence[Mapping[str, Any]], delivery.get("events") or ())):
        if event.get("type") == "campsverso.action.rejected.v1":
            return cast(Mapping[str, Any], event.get("data") or {}).get("reason") == "done"
    return False
