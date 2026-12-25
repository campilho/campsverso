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

Se o modelo falha na conversa, a rotina responde.

**A sessão como fato do mundo** (o plano do M32, §1; ADR-0103): antes de abrir a oficina, a mente
propõe `open_session`, e o kernel confere os freios; no fim, `close_session`, com o jeito de
terminar (`pronto`, `mao`, `pausa`, `interrupcao` ou `falha`), a nota de passagem (a do `pausar`, ou
a mecânica que a mente escreve), o hash do diff e os testes. A entrega ou a mão vêm depois de o
fechamento aparecer na foto. A próxima sessão abre com a nota, lida do pedido. O que decide se e
quando a próxima sessão abre está no pedido, no kernel (o bloqueio, as falhas e as interrupções
seguidas), e não na memória do processo: depois de um reinício, a mente fecha a sessão que ficou
aberta como interrupção e segue. Depois de uma falha, a próxima espera 10, 30 e 60 minutos do mundo,
e na quarta falha seguida o dev para; depois de uma interrupção, 1, 2, 5, 10 e 30 minutos, e daí a
cada 30.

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
import copy
import hashlib
import re
import time
from collections import deque
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, cast

from campsverso_controller_runner import instructions
from campsverso_controller_runner.hands import (
    ApiHands,
    BenchRobot,
    OfficeHandsWorld,
    RaisedHand,
)
from campsverso_controller_runner.knowledge import INSTRUCTIONS as FOS_INSTRUCTIONS
from campsverso_controller_runner.knowledge import HouseRules, KnowledgeLine, shared
from campsverso_controller_runner.meeting_voice import MeetingVoice
from campsverso_controller_runner.runner import Controller
from campsverso_controller_runner.workshop import (
    WorkshopSession,
    clearance_of,
    design_path,
    project_branch,
)
from campsverso_mind import Clock, Memory, Mind
from campsverso_ports import (
    BranchUnavailableError,
    ComputerError,
    Effort,
    Handoff,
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
# O teto de gasto com que o dev estaciona um pedido (`park_ticket`).
TICKET_CAP, PROJECT_CAP = "teto_do_pedido", "teto_do_projeto"
# A conta do laboratório sem crédito (a ADR-0112): o dev estaciona o pedido na hora, em vez de
# tentar de novo de meia em meia hora, e o kernel pergunta ao proprietário.
NO_CREDIT = "sem_credito"
CREDIT = "credit"
ACCOUNTS = {
    "anthropic": "da Anthropic",
    "openai": "da OpenAI",
    "google": "do Google",
    "deepseek": "da DeepSeek",
    "openrouter": "da OpenRouter",
}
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
# A interrupção (o plano do M32, §1): o que parou a sessão veio de fora (o computador do dev fora
# do ar, ADR-0100, decisão 5; a mente que desligou ou reiniciou). A próxima sessão espera tantos
# minutos do mundo, e daí a cada 30, sem chamar modelo. Só no expediente, porque só nele a rotina
# trabalha no pedido. O alarme no telefone vem do supervisor, que confere o motor do Docker.
INTERRUPTED_RETRY_MINUTES = (1, 2, 5, 10, 30)
# A sessão que acabou em falha volta sozinha, até três vezes, depois destes minutos do mundo
# (12/dez: a oficina que não subiu e a entrega recusada deixavam o pedido em "fazendo" até a mente
# reiniciar, e o dev em blocos de trabalho sem abrir a oficina). As falhas seguidas são do pedido,
# no kernel (`falhas`), e sobrevivem a um reinício.
FAILED_RETRY_MINUTES = (10, 30, 60)
# Os motivos de fim das mãos que são um teto da sessão: viram uma pausa com a nota mecânica.
CAPS = frozenset(
    {"limite de voltas", "limite de passos", "limite de tempo", "teto da sessão", "teto de custo"}
)
NOTE_MAX = 600  # cada campo da nota de passagem, como o kernel confere
# A reflexão do pedido travado (o plano do M32, §2): o que cada sinal do detector quer dizer, as
# saídas e o máximo de "outro jeito" por pedido (o `other_ways_per_ticket` do `office.yaml`; o
# kernel confere de novo).
SIGNALS = {
    "sem_mudanca": "a última sessão não mudou o código nem passou mais testes",
    "mesmo_erro": "a mesma falha veio pela terceira vez seguida",
    "falha": "a última sessão acabou em falha",
}
REFLECT_CHOICES = ("outro_jeito", "perguntar", "estacionar", "devolver")
OTHER_WAYS_MAX = 2
REFLECT_INSTRUCTIONS = (
    "O pedido em que você trabalha travou, e a próxima sessão só abre depois de você decidir a"
    " saída. Leia o pedido, a nota de passagem e o sinal, e chame `refletir` uma vez. Prefira"
    " outro jeito quando há um caminho diferente do que já foi tentado; pergunte ao gerente quando"
    " falta uma decisão dele; estacione quando o pedido depende de algo que você não tem; devolva"
    " quando ele não dá para fazer como está escrito."
)
# A falha do provedor, como o dev a diz (o M32).
OUTAGES = {
    "rate_limit": "o limite de chamadas",
    "server": "o servidor do provedor",
    "connection": "a conexão",
    "timeout": "o tempo de resposta",
}
OPENED_LINE = "abrir a sessão {session} do pedido {number}"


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
    só convocado, sem sessão e sem pedido em andamento; uma pausa, sem pedido em andamento; a luz,
    para o lado contrário ao dela. (24/dez: a Lívia, convocada para o pedido 10 entre duas sessões,
    ouviu "pode iniciar o trabalho do card #10", disse "Combinado." e foi para casa.)"""
    mine = _me(view)
    myself = next((e for e in _entities(view) if e.get("entity_id") == mine), None)
    attrs = cast(Mapping[str, Any], (myself or {}).get("attributes") or {})
    found: dict[str, str] = {}
    free = doing_ticket(view) is None and not working
    if attrs.get("convocado_por") is not None and free:
        found["ir_para_casa"] = "go_home"
    if free:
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


HANDS_LIMITS = HandsLimits()  # os tetos da porta, quando a ficha e o mundo não dizem (o M34)

# Os perfis das mãos (o M38, ADR-0110), com os nomes que o kernel confere no pedido e na sessão.
EXECUTE_PROFILE = "executar"
PLAN_PROFILE = "planejar"
# As funções que pedem o perfil de planejar: o plano de um projeto e o desenho antes dele.
PLAN_FUNCTIONS = frozenset({"planejar", "desenhar"})


def profile_of(attributes: Mapping[str, Any]) -> str:
    """O perfil do pedido: o que a prancheta ou a volta além da conta deu, ou o da função."""
    given = attributes.get("perfil")
    if given in (EXECUTE_PROFILE, PLAN_PROFILE):
        return str(given)
    return PLAN_PROFILE if attributes.get("funcao") in PLAN_FUNCTIONS else EXECUTE_PROFILE


@dataclass(frozen=True, slots=True)
class Chosen:
    """O que a sessão de um pedido usa: as mãos, o modelo, o esforço e o perfil."""

    harness: str
    model: str
    effort: Effort | None
    profile: str

    def params(self) -> dict[str, Any]:
        """Os campos da sessão no kernel, ao abrir e ao fechar."""
        found: dict[str, Any] = {"harness": self.harness, "model": self.model}
        if self.effort is not None:
            found["effort"] = self.effort
        found["profile"] = self.profile
        return found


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


def handoff_lines(attributes: Mapping[str, Any]) -> list[str]:
    """A nota de passagem que ficou no pedido (o M32), para a sessão seguinte: a do `pausar`, ou a
    mecânica, que a mente escreveu quando a sessão acabou sem ela."""
    fields = (
        ("nota_feito", "O que foi feito"),
        ("nota_falta", "O que falta"),
        ("nota_proximo", "O próximo passo"),
        ("nota_tentado", "O que foi tentado e não deu"),
    )
    given = [(label, attributes.get(key)) for key, label in fields if attributes.get(key)]
    if not given:
        return []
    who = (
        "escrita pela mente: a sessão acabou sem a sua nota"
        if attributes.get("nota_mecanica")
        else "a sua"
    )
    lines = ["", f"A nota de passagem da sessão {attributes.get('nota_sessao', '?')} ({who}):"]
    lines += [f"- {label}: {text}" for label, text in given]
    return lines


BACK = "O gerente devolveu o pedido, com este comentário"


def brief(ticket: Mapping[str, Any], hands: Sequence[Mapping[str, Any]] = ()) -> str:
    """O pedido como ele chega à sessão: o número, o título, o que fazer, o aceite, a devolução,
    as mãos levantadas nele e, da segunda sessão em diante, o número dela e a nota de passagem."""
    a = cast(Mapping[str, Any], ticket.get("attributes") or {})
    lines = [
        f"Pedido {a.get('numero')}: {a.get('titulo', '')}",
        "",
        f"O que fazer: {a.get('descricao') or '(sem descrição)'}",
        f"Teste de aceite: {a.get('aceite') or '(nenhum)'}",
    ]
    if a.get("comentario"):
        # A volta sozinha (o M35) não é do gerente: é do revisor, do ramo ou da constituição.
        back = "A entrega voltou a você, com este motivo" if a.get("voltas") else BACK
        lines.append(f"{back}: {a['comentario']}")
    clearance = clearance_of(ticket)
    if clearance:
        paths = ", ".join(f"`{path}`" for path in clearance)
        lines.append(
            f"O plano do projeto dá a este pedido a alçada para {paths}: você pode criar ou mudar "
            "estes caminhos, que de outro modo são da constituição."
        )
    lines += hand_lines([h for h in hands if not dropped(h)])
    session = a.get("sessao")
    if isinstance(session, int) and session > 1:
        lines += ["", f"Esta é a sessão {session} deste pedido, no mesmo espaço das anteriores."]
        lines += handoff_lines(a)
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
        limits: HandsLimits = HANDS_LIMITS,
        telemetry: Telemetry | None = None,
        memory: Memory | None = None,
        background: bool = True,
        hands: Mapping[str, Hands] | None = None,
        default_harness: str = API,
        hands_model: str | None = None,
        hands_effort: Effort | None = None,
        plan_model: str | None = None,
        plan_effort: Effort | None = None,
        hands_instructions: str = "",
        model_ok: Callable[[str], bool] | None = None,
        spent: Callable[[str], float] | None = None,
        hold_on_cap: bool = False,
        knowledge: KnowledgeLine | None = None,
    ) -> None:
        self._script = script
        # O teto do dia e o total (o M32, §5; `budget.on_exceeded: pause_sessions`): as sessões
        # das mãos param, e a conversa segue. Sem ele, a mente desliga, como antes.
        self._hold_on_cap = hold_on_cap
        self._said_held = False
        self._no_credit: dict[str, str] = {}  # o pedido parado e o laboratório sem crédito
        self._park_asked: str | None = None  # o pedido no teto de gasto, estacionado pelo dev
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
        self._reflect_tool = mind.reflect_tool
        self._session_system = f"{self._identity}\n\n{session_instructions.strip()}"
        self._chat_system = f"{self._identity}\n\n{chat_instructions.strip()}"
        self._effort: Effort | None = effort
        self._limits = limits  # os tetos de cada sessão, da ficha e do mundo (o M34)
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
                pause_tool=mind.pause_tool,
                ask_tool=mind.ask_tool,
            ),
            **dict(hands or {}),
        }
        self._default_harness = default_harness
        # O sistema padrão do dev (ADR-0093, decisão 18): o harness e o modelo dele, que pode não
        # ser o da mente (o Kenji conversa pelo Astra da OpenRouter e programa pelo do Codex).
        self._hands_model = hands_model or model
        # Os perfis das mãos (o M38, ADR-0110): o de executar, de cada pedido, e o de planejar, do
        # desenho, do plano e da volta que passou da conta, no mesmo sistema. Sem o esforço das
        # mãos, o da mente; sem o perfil de planejar, o de executar.
        self._hands_effort: Effort | None = hands_effort or effort
        self._plan_model = plan_model or self._hands_model
        self._plan_effort: Effort | None = plan_effort or self._hands_effort
        self._hands_system = f"{self._identity}\n\n{hands_instructions.strip()}"
        self._knowledge = knowledge  # o FOS 9000 (o M36), no mundo que o tem
        self._rules = None if knowledge is None else HouseRules(knowledge)
        self._model_ok: Callable[[str], bool] = model_ok or _any_model
        self._spent = spent
        self._session_model = model
        self._telemetry = telemetry
        self._view: dict[str, Any] | None = None
        self._task: asyncio.Task[None] | None = None
        self._working_on: str | None = None
        self._stop = False
        # A sessão como fato (o M32): a abertura à espera do kernel (o pedido e o número), o
        # fechamento proposto e o que sai depois dele (a entrega, a mão ou uma fala).
        self._open_asked: tuple[str, int] | None = None
        self._closing: dict[str, Any] | None = None
        self._after_close: dict[str, Any] | None = None
        # A espera antes da próxima sessão de um pedido, contada uma vez por sessão fechada: até
        # quando, na hora do mundo. Depois de um reinício, a espera recomeça; a contagem fica no
        # kernel.
        self._wait_until: dict[tuple[str, int], datetime] = {}
        self._closed_at: dict[tuple[str, int], datetime] = {}  # quando a foto mostrou o fechamento
        self._said_stuck: set[tuple[str, int]] = set()  # o pedido parado já foi dito
        # A reflexão proposta e à espera do kernel (o pedido e a reflexão seguinte), a recusa dela
        # e a pergunta que vem depois do "perguntar".
        # A troca de versão pediu a pausa (o plano do M32, §4; o `SIGUSR1` do supervisor): a sessão
        # fecha no próximo passo, com a nota, e nenhuma abre até a troca, que sobe outro processo.
        self.yielding = False
        self._reflect_asked: tuple[str, int] | None = None
        self._reflect_refused: dict[str, str] = {}
        self._question: dict[str, RaisedHand] = {}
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
        # As instruções como o modelo as recebe, para a ficha da tela (o M34, ADR-0105).
        # A voz da reunião e a especificação (o M37, ADR-0108): uma chamada por vez de falar.
        self._voice = (
            None
            if mind.meetings is None
            else MeetingVoice(
                port,
                mind.meetings,
                avatar_id=avatar_id,
                model=model,
                identity=self._identity,
                effort=effort,
                ruled=self._ruled,
                telemetry=telemetry,
            )
        )
        self._publish_instructions()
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
        bateu no teto dele ou no do projeto, o gerente o arquivou (o cancelar, ADR-0103, decisão
        14) ou pediu a pausa dele (o M32)."""
        return (
            self._stop
            or self.yielding
            or self.held
            or self._over(ticket_id) is not None
            or self._archived(ticket_id)
            or self._pause_asked(ticket_id)
        )

    def yield_sessions(self) -> None:
        """A troca de versão pede a pausa (o plano do M32, §4): a sessão em voo para no próximo
        passo e fecha como interrupção, com a nota mecânica, e a próxima abre na versão nova."""
        if not self.yielding:
            self.yielding = True
            if self._telemetry is not None:
                self._telemetry.info("mind.yielding", working=self.working)

    def _attributes(self, ticket_id: str) -> Mapping[str, Any]:
        """Os atributos do pedido na última foto."""
        entities = cast(Sequence[Mapping[str, Any]], (self._view or {}).get("entities") or ())
        found = next((e for e in entities if e.get("entity_id") == ticket_id), None)
        return cast(Mapping[str, Any], (found or {}).get("attributes") or {})

    def _over(self, ticket_id: str, attributes: Mapping[str, Any] | None = None) -> str | None:
        """O teto de gasto que segura o pedido agora: o dele, o do projeto dele (o M35) ou None."""
        if ticket_id in self._exceeded:
            return TICKET_CAP
        known = self._attributes(ticket_id) if attributes is None else attributes
        return PROJECT_CAP if known.get("projeto") in self._exceeded else None

    def _archived(self, ticket_id: str) -> bool:
        """Se o pedido está arquivado na última foto."""
        return self._attributes(ticket_id).get("estado") == "arquivado"

    def _pause_asked(self, ticket_id: str) -> bool:
        """Se o gerente pediu a pausa do pedido (a ficha ou o `/pausar`)."""
        return bool(self._attributes(ticket_id).get("pausa_pedida"))

    @property
    def held(self) -> bool:
        """As sessões paradas pelo teto do dia ou pelo total, com a conversa viva (o M32, §5)."""
        return self._hold_on_cap and bool(self._exceeded & {"day", "total"})

    def _held_line(self) -> dict[str, Any] | None:
        """A fala, uma vez, quando o teto do dia ou o total para as sessões."""
        if self._said_held:
            return None
        self._said_held = True
        self._warn("mind.sessions_held", exceeded=sorted(self._exceeded))
        if "total" in self._exceeded:
            return _say(
                "Parei as sessões: o teto total de gasto do mundo estourou. Sigo na conversa, e"
                " volto ao pedido quando o teto subir."
            )
        return _say(
            "Parei as sessões: o teto de gasto do dia estourou. Sigo na conversa, e volto ao"
            " pedido amanhã."
        )

    def _park_over_budget(self, ticket: Mapping[str, Any]) -> dict[str, Any] | None:
        """O pedido no teto de gasto dele (o M32, §5) ou do projeto (o M35): sem sessão aberta, o
        dev o estaciona, uma vez; o gerente sobe o teto na tela do operador e o solta. No do
        projeto, o kernel pausa o projeto junto."""
        ticket_id = str(ticket["entity_id"])
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        over = self._over(ticket_id, attributes)
        if over is None or attributes.get("sessao") is not None:
            return self._park_no_credit(ticket_id, attributes)
        if self._park_asked == ticket_id:
            return {"action": "wait", "params": {"seconds": 5}, "intent": "estacionando o pedido"}
        self._park_asked = ticket_id
        number = attributes.get("numero", "?")
        spent = None if self._spent is None else self._spent(ticket_id)
        cost = "" if spent is None else f" (US$ {spent:.2f})".replace(".", ",")
        if over == TICKET_CAP:
            reason = (
                f"O teto de gasto do pedido {number} estourou{cost}. Para seguir, suba o teto do"
                " pedido na tela do operador e solte o pedido."
            )
        else:
            reason = (
                "O teto de gasto do projeto estourou, e o projeto parou. Para seguir, suba o teto"
                f" do projeto na tela do operador e solte o pedido {number}."
            )
        self._warn("mind.ticket_over_budget", ticket=ticket_id, limit=over)
        return {
            "action": "park_ticket",
            "params": {"target": ticket_id, "limit": over, "reason": reason},
            "intent": f"estacionar o pedido {number}: o teto de gasto",
        }

    def _park_no_credit(
        self, ticket_id: str, attributes: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """O pedido cuja última sessão, ou reflexão, parou na conta sem crédito: o dev o estaciona
        uma vez. O pedido que alguém soltou (a conta das sessões recomeçou) tenta de novo."""
        account = self._no_credit.get(ticket_id)
        if account is None or attributes.get("sessao") is not None:
            return None
        if int(attributes.get("sessoes") or 0) == int(attributes.get("sessoes_base") or 0):
            del self._no_credit[ticket_id]
            self._park_asked = None
            return None
        if self._park_asked == ticket_id:
            return {"action": "wait", "params": {"seconds": 5}, "intent": "estacionando o pedido"}
        self._park_asked = ticket_id
        number = attributes.get("numero", "?")
        self._warn("mind.no_credit", ticket=ticket_id, account=account)
        return {
            "action": "park_ticket",
            "params": {
                "target": ticket_id,
                "limit": NO_CREDIT,
                "account": account,
                "reason": f"A conta {ACCOUNTS.get(account, account)} ficou sem crédito.",
            },
            "intent": f"estacionar o pedido {number}: a conta sem crédito",
        }

    def _update_off(self) -> None:
        silent = (
            self._guard_at is not None and time.monotonic() - self._guard_at > GUARD_SILENCE_SECONDS
        )
        capped = bool(self._exceeded & {"day", "total"}) and not self._hold_on_cap
        off = silent or capped or self._stopped
        if not self.held:
            self._said_held = False
        if off and not self.off:
            self._stop = True
            exceeded = sorted(self._exceeded)
            self._warn("mind.off", exceeded=exceeded, silent=silent, stopped=self._stopped)
        if not off and self.off:
            self._said_off = False  # o operador subiu o teto: a mente volta e pode avisar de novo
            self._stop = False
        self.off = off

    # ------------------------------------------------------------- a decisão

    @property
    def failed(self) -> set[str]:
        """Os pedidos do dev cuja última sessão acabou em falha, pela foto."""
        mine = _me(self._view) if self._view is not None else None
        return {
            str(e["entity_id"])
            for e in _entities(self._view or {})
            if e.get("kind") == "ticket"
            and cast(Mapping[str, Any], e.get("attributes") or {}).get("dono") == mine
            and cast(Mapping[str, Any], e.get("attributes") or {}).get("estado") == DOING
            and cast(Mapping[str, Any], e.get("attributes") or {}).get("sessao_jeito") == "falha"
        }

    async def decide(self, delivery: Mapping[str, Any]) -> dict[str, Any] | None:
        view = self._track(delivery)
        if view is None:
            return {"action": "wait", "params": {"seconds": 5}, "intent": "rotina: esperar a foto"}
        decision = cast(Mapping[str, Any], delivery.get("decision") or {})
        view = {**view, "decision": decision}
        if self._memory is not None:
            self._memory.observe(delivery)
        self._settled(delivery)
        closing = self._after_closing(view)
        if closing is not None:
            return closing
        self._update_off()
        if not self.working:
            orphan = self._orphan(view)
            if orphan is not None:
                return orphan
        if self.off:
            if not self._said_off:
                self._said_off = True
                return _say(STOPPED_LINE if self._stopped else OFF_LINE)
            proposal = dict(self._script.decide(view))
            proposal.pop("workshop", None)
            spoken = await self._meet(view, proposal, silent=True)
            return spoken or self._no_bare_delivery(proposal, view)
        if not self.held:  # a revisão da manhã chama o modelo: o teto a segura também
            await self._maybe_review()
            await self._read_rules(view)
        heard = heard_from_manager(view)
        if heard and self._may_reply(_sim_now(view)):
            reply = await self._reply(view, heard)
            if reply is not None:
                return reply
        if self.working:
            return self._keep_working(view, delivery)
        proposal = dict(self._script.decide(view))
        proposal.pop("workshop", None)  # a sessão fixa do script é só da reserva sem modelo
        spoken = await self._meet(view, proposal, silent=self.held)
        if spoken is not None:
            return spoken
        ticket = doing_ticket(view)
        # Passado o tamanho simulado do pedido, a rotina propõe a entrega; com a mente, o pedido
        # segue na oficina enquanto a entrega não sai dela (24/dez: o pedido P de 15 minutos parou
        # depois de três sessões interrompidas, e nenhuma sessão nova abria).
        if proposal.get("action") not in ("work", "deliver") or ticket is None:
            return self._no_bare_delivery(proposal, view)
        ticket_id = str(ticket["entity_id"])
        if self._park_asked is not None and self._park_asked != ticket_id:
            self._park_asked = None  # o pedido estacionado saiu do dev: outro teto, outra vez
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        session = attributes.get("sessao")
        if isinstance(session, int) and self._open_asked == (ticket_id, session):
            self._open_asked = None  # o kernel abriu a sessão que a mente pediu: a oficina abre
            self._begin(ticket_id)
            if not self._background:
                return await self._inline(ticket, session)  # o mundo espera a sessão
            self._task = asyncio.create_task(self._run_session(ticket, session))
            return self._keep_working(view, delivery)
        if self._open_asked is not None and self._open_asked[0] == ticket_id:
            return {"action": "wait", "params": {"seconds": 5}, "intent": "abrindo a sessão"}
        if ticket_id == self._asked:  # a mão a caminho do kernel: nada de sessão nova
            return {"action": "wait", "params": {"seconds": 5}, "intent": "esperar a mão subir"}
        given_up = self._hand_dropped(view, ticket)
        if given_up is not None:
            return given_up
        parking = self._park_over_budget(ticket)
        if parking is not None:
            return parking
        if self.held and attributes.get("sessao") is None:  # nem sessão nem reflexão: o teto
            held = self._held_line()
            return held if held is not None else self._no_bare_delivery(proposal, view)
        # O pedido no teto de gasto, dele ou do projeto, não chama o modelo, nem para refletir.
        over = self._over(ticket_id, attributes)
        unstuck = None if over is not None else await self._unstick(ticket, view)
        if unstuck is not None:
            return unstuck
        if over is not None or not self._may_open(ticket, view):
            stuck = self._stuck_line(ticket)
            return stuck if stuck is not None else self._no_bare_delivery(proposal, view)
        chosen = self._choose(ticket)
        number = attributes.get("numero", "?")
        following = int(attributes.get("sessoes") or 0) + 1
        self._open_asked = (ticket_id, following)
        return {
            "action": "open_session",
            "params": {"target": ticket_id, **chosen.params()},
            "intent": OPENED_LINE.format(session=following, number=number),
        }

    async def _meet(
        self, view: Mapping[str, Any], proposal: Mapping[str, Any], *, silent: bool
    ) -> dict[str, Any] | None:
        """A vez de falar e a especificação com a voz do modelo (o M37); nada quando a rotina
        propôs outra coisa. Com um teto estourado, o do projeto incluído, ele passa a vez."""
        if self._voice is None:
            return None
        self._voice.settle(view)
        return await self._voice.step(view, proposal, silent=silent, exceeded=self._exceeded)

    # ------------------------------------------------------------- a sessão como fato (o M32)

    def _settled(self, delivery: Mapping[str, Any]) -> None:
        """A abertura recusada pelo kernel (um freio, a mão, o dev ocupado): a mente esquece a
        abertura e decide de novo pela foto. E a mão proposta que subiu ou foi recusada."""
        self._hand_settled(delivery)
        for event in cast(Sequence[Mapping[str, Any]], delivery.get("events") or ()):
            data = cast(Mapping[str, Any], event.get("data") or {})
            if event.get("type") != REJECTED or data.get("avatar_id") != self._avatar:
                continue
            if data.get("action") == "close_session" and self._closing is not None:
                self._bare_close(data)
            if self._voice is not None:
                self._voice.refused(data)
            if data.get("action") == "reflect" and self._reflect_asked is not None:
                ticket_id = self._reflect_asked[0]
                detail = str(data.get("detail") or data.get("reason") or "recusada")
                self._warn("mind.reflection_refused", ticket=ticket_id, detail=detail)
                self._reflect_refused[ticket_id] = detail
                self._question.pop(ticket_id, None)
                self._reflect_asked = None
            if data.get("action") == "open_session" and self._open_asked is not None:
                ticket_id = self._open_asked[0]
                self._warn("mind.session_refused", ticket=ticket_id, reason=data.get("reason"))
                self._open_asked = None
                return

    def _bare_close(self, data: Mapping[str, Any]) -> None:
        """O fechamento recusado pelo kernel (um campo fora do formato): a mente o repete só com o
        essencial, que o kernel sempre aceita com a sessão aberta. Sem isto, ele voltaria para
        sempre."""
        closing = cast(dict[str, Any], self._closing)
        params = cast(Mapping[str, Any], closing["params"])
        bare = {k: params[k] for k in ("target", "session", "ending") if k in params}
        if dict(params) == bare:
            return
        self._warn(
            "mind.session_close_refused", reason=data.get("reason"), detail=data.get("detail")
        )
        self._closing = {**closing, "params": bare}

    def _after_closing(self, view: Mapping[str, Any]) -> dict[str, Any] | None:
        """O fechamento proposto: enquanto a sessão está aberta na foto, a mente o propõe de novo
        (o kernel recusa o repetido); fechada, sai o que vinha depois (a entrega, a mão, a fala)."""
        closing = self._closing
        if closing is None:
            return None
        params = cast(Mapping[str, Any], closing["params"])
        ticket_id = str(params["target"])
        found = next((e for e in _entities(view) if e.get("entity_id") == ticket_id), None)
        attributes = cast(Mapping[str, Any], (found or {}).get("attributes") or {})
        still_open = (
            attributes.get("estado") == DOING
            and attributes.get("dono") == _me(view)
            and attributes.get("sessao") == params.get("session")
        )
        if still_open:
            return dict(closing)
        self._closing = None
        now = _sim_now(view)
        if now is not None:  # a espera da próxima sessão conta daqui
            self._closed_at[(ticket_id, int(params["session"]))] = now
        after, self._after_close = self._after_close, None
        if after is None or attributes.get("estado") != DOING:
            return None  # o pedido saiu de "fazendo" (o arquivo, ADR-0103): nada a entregar
        return after

    def _orphan(self, view: Mapping[str, Any]) -> dict[str, Any] | None:
        """A sessão aberta no kernel que nenhuma sessão da mente está fazendo (a mente reiniciou no
        meio, ou desligou entre a abertura e a oficina): fecha como interrupção, com a nota
        mecânica, e a próxima abre sem o freio da mudança."""
        ticket = doing_ticket(view)
        if ticket is None or self._closing is not None:
            return None
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        session = attributes.get("sessao")
        if not isinstance(session, int):
            return None
        ticket_id = str(ticket["entity_id"])
        if self._open_asked == (ticket_id, session) and not self.off:
            return None  # a abertura desta mente: a sessão começa nesta decisão
        self._open_asked = None
        self._warn("mind.session_orphan", ticket=ticket_id, session=session)
        did = f"A sessão {session} não fechou: a mente parou ou reiniciou no meio dela."
        close = {
            "action": "close_session",
            "params": {
                "target": ticket_id,
                "session": session,
                "ending": "interrupcao",
                "note": {"did": did, "mechanical": True},
                "reason": "sessão órfã",
            },
            "intent": f"fechar a sessão {session} do pedido {attributes.get('numero', '?')}",
        }
        self._closing, self._after_close = close, None
        return dict(close)

    def _may_open(self, ticket: Mapping[str, Any], view: Mapping[str, Any]) -> bool:
        """Se a próxima sessão do pedido pode abrir agora, pelo que está no pedido: sem o bloqueio
        do kernel, sem a última mão largada, com menos de quatro falhas seguidas e depois da espera
        da falha ou da interrupção."""
        ticket_id = str(ticket["entity_id"])
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        if attributes.get("bloqueio") or self.yielding or self.held:
            return False
        hands = hands_of(view, ticket_id)
        if hands and dropped(hands[-1]):
            return False
        failures = int(attributes.get("falhas") or 0)
        interruptions = int(attributes.get("interrupcoes") or 0)
        if failures > len(FAILED_RETRY_MINUTES):
            return False
        if interruptions:  # a última sessão foi interrompida: a espera dela
            minutes = INTERRUPTED_RETRY_MINUTES[
                min(interruptions, len(INTERRUPTED_RETRY_MINUTES)) - 1
            ]
        elif failures:
            minutes = FAILED_RETRY_MINUTES[failures - 1]
        else:
            return True
        now = _sim_now(view)
        if now is None:
            return True
        key = (ticket_id, int(attributes.get("sessoes") or 0))
        since = self._closed_at.get(key, now)
        until = self._wait_until.setdefault(key, since + timedelta(minutes=minutes))
        if now < until:
            return False
        if key not in self._said_stuck:  # a volta depois da espera, uma vez por sessão fechada
            self._said_stuck.add(key)
            self._warn("mind.session_retry", ticket=ticket_id, failures=failures)
        return True

    # ------------------------------------------------------------- a reflexão (o M32, §2)

    async def _unstick(
        self, ticket: Mapping[str, Any], view: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """O pedido travado: a reflexão, uma vez por trava; e, depois do "perguntar" aplicado, a
        mão ao gerente. None quando não há nada disso."""
        ticket_id = str(ticket["entity_id"])
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        number = attributes.get("numero", "?")
        reflections = int(attributes.get("reflexoes") or 0)
        if not attributes.get("trava"):
            if self._reflect_asked is not None and self._reflect_asked[0] == ticket_id:
                self._reflect_asked = None  # o kernel aplicou a reflexão
            question = self._question.pop(ticket_id, None)
            if question is not None:
                return self._hand_proposal(ticket, question, number)
            return None
        if self._reflect_asked == (ticket_id, reflections + 1):
            return {"action": "wait", "params": {"seconds": 5}, "intent": "pensando no pedido"}
        refused = self._reflect_refused.pop(ticket_id, None)
        if refused is not None:
            chosen = _mechanical_park(f"A reflexão foi recusada: {refused}")
        else:
            reflected = await self._reflection(ticket, view)
            if reflected is None:
                return self._park_no_credit(ticket_id, attributes)
            chosen = reflected
        params = {"target": ticket_id, **chosen}
        self._reflect_asked = (ticket_id, reflections + 1)
        return {
            "action": "reflect",
            "params": params,
            "intent": f"refletir sobre o pedido {number}: {chosen['choice']}",
        }

    async def _reflection(
        self, ticket: Mapping[str, Any], view: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        """A chamada curta do modelo da mente, com `refletir` só; se ela falha, estacionar. None
        quando a conta está sem crédito: o pedido estaciona por ela (a ADR-0112)."""
        ticket_id = str(ticket["entity_id"])
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        if self._reflect_tool is None:
            return _mechanical_park("A mente deste dev não reflete: o pedido espera o gerente.")
        tool = _reflect_offer(self._reflect_tool, int(attributes.get("outros_jeitos") or 0))
        signal = str(attributes.get("trava"))
        sessions = int(attributes.get("sessoes") or 0) - int(attributes.get("sessoes_base") or 0)
        lines = [
            brief(ticket, hands_of(view, ticket_id)),
            "",
            f"O pedido travou: {SIGNALS.get(signal, signal)}.",
            f"Sessões até aqui: {sessions}; a última acabou em {attributes.get('sessao_jeito')}.",
            f"Reflexões antes desta: {int(attributes.get('reflexoes') or 0)}.",
            *handoff_lines(attributes),
            "",
            "Escolha a saída com `refletir`.",
        ]
        request = ModelRequest(
            model=self._model,
            messages=[{"role": "user", "content": [{"type": "text", "text": "\n".join(lines)}]}],
            system=[{"type": "text", "text": f"{self._identity}\n\n{REFLECT_INSTRUCTIONS}"}],
            tools=[tool],
            max_tokens=1024,
            effort="low",
            purpose="stuck",
            avatar_id=self._avatar,
            ticket_id=ticket_id,
        )
        try:
            response = await self._port.complete(request)
        except ModelCallError as error:
            self._warn("mind.reflection_failed", ticket=ticket_id, kind=error.kind)
            if error.credit:
                self._no_credit[ticket_id] = self._port.provider
                return None
            return _mechanical_park(f"Não consegui refletir sobre o pedido: {error.kind}.")
        use = next((u for u in response.tool_uses() if u.get("name") == tool["name"]), None)
        given = cast(Mapping[str, Any], (use or {}).get("input") or {})
        chosen = _chosen(given, ticket_id, self._question)
        if chosen is None:
            self._warn("mind.reflection_failed", ticket=ticket_id, kind="sem saída")
            return _mechanical_park("A reflexão não escolheu uma saída: o pedido espera o gerente.")
        return {**chosen, "model": self._model}

    def _stuck_line(self, ticket: Mapping[str, Any]) -> dict[str, Any] | None:
        """A fala, uma vez por sessão fechada, quando o pedido fica parado: o bloqueio do kernel ou
        as falhas seguidas. A espera de uma volta não fala."""
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        number = attributes.get("numero", "?")
        blocked = attributes.get("bloqueio")
        failures = int(attributes.get("falhas") or 0)
        if blocked == "sessoes_por_pedido":
            why = f"o pedido {number} já teve {attributes.get('sessoes')} sessões, o máximo"
        elif blocked:
            why = f"a última sessão do pedido {number} não mudou o código nem os testes"
        elif failures > len(FAILED_RETRY_MINUTES):
            why = f"o pedido {number} falhou {failures} vezes seguidas"
        else:
            return None
        key = (str(ticket["entity_id"]), -int(attributes.get("sessoes") or 0) - 1)
        if key in self._said_stuck:
            return None
        self._said_stuck.add(key)
        self._warn("mind.session_stuck", ticket=str(ticket["entity_id"]), why=why)
        return _say(f"Parei: {why}. Fico neste pedido até o gerente decidir.")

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

    async def _run_session(self, ticket: Mapping[str, Any], session: int) -> None:
        """A sessão em segundo plano: o fechamento sai na hora, pelo runner, e o que vem depois
        dele (a entrega, a mão, a fala) sai na decisão em que a foto mostra a sessão fechada."""
        close, outcome = await self._session(ticket, session)
        if close is None:
            if outcome is not None and self.propose is not None:
                await self.propose(outcome)
            return
        self._closing, self._after_close = close, outcome
        if self.propose is not None:
            await self.propose(close)

    async def _inline(self, ticket: Mapping[str, Any], session: int) -> dict[str, Any] | None:
        """Fora do mundo vivo, a sessão roda dentro da decisão, e a decisão é o fechamento."""
        close, outcome = await self._session(ticket, session)
        if close is None:
            return outcome
        self._closing, self._after_close = close, outcome
        return dict(close)

    def _choose(self, ticket: Mapping[str, Any]) -> Chosen:
        """O sistema do pedido (ADR-0089; ADR-0093, decisão 18): o da prancheta, que o kernel já
        conferiu como par, ou o padrão do dev. Qualquer dev usa qualquer sistema. Mãos que não
        estão ligadas viram o padrão do dev (ou o nosso harness, com o modelo da mente), e um
        modelo que a porta não atende no nosso harness vira o da mente, com um aviso. O perfil (o
        M38) diz o modelo padrão e o esforço: o do pedido, ou o da função."""
        a = cast(Mapping[str, Any], ticket.get("attributes") or {})
        ticket_id = str(ticket["entity_id"])
        profile = profile_of(a)
        planning = profile == PLAN_PROFILE
        own_model = self._plan_model if planning else self._hands_model
        effort = self._plan_effort if planning else self._hands_effort
        harness = str(a.get("maos") or self._default_harness)
        model = str(a.get("modelo") or own_model)
        if harness not in self._hands:
            self._warn("mind.hands_unavailable", ticket=ticket_id, hands=harness)
            fallback = self._default_harness in self._hands and harness != self._default_harness
            harness = self._default_harness if fallback else API
            model = own_model if fallback else self._model
            effort = effort if fallback else self._effort
        if harness == API and model != self._model and not self._model_ok(model):
            self._warn("mind.model_unavailable", ticket=ticket_id, model=model)
            model = self._model
        return Chosen(harness, model, effort, profile)

    def _system(self, harness: str) -> str:
        """As instruções da sessão; a do FOS 9000 e as regras da casa só entram no mundo que o
        tem."""
        text = self._session_system if harness == API else self._hands_system
        return text if self._knowledge is None else self._ruled(f"{text}\n\n{FOS_INSTRUCTIONS}")

    def _ruled(self, system: str) -> str:
        return system if self._rules is None else self._rules.add_to(system)

    def _publish_instructions(self) -> None:
        self._events.append(
            instructions.published(
                self._avatar,
                (
                    ("sessao", self._session_system),
                    ("maos", self._hands_system),
                    ("conversa", self._chat_system),
                    ("reuniao", "" if self._voice is None else self._voice.instructions),
                    ("fos", "" if self._knowledge is None else FOS_INSTRUCTIONS),
                    ("regras", "" if self._rules is None else self._rules.text),
                ),
            )
        )

    async def _session(
        self, ticket: Mapping[str, Any], session: int
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """A sessão de um pedido na oficina, pelas mãos: devolve o fechamento (o jeito de
        terminar, a nota e a medida) e o que sai depois dele (a entrega com o patch, a mão, a fala
        com o motivo). Sem fechamento quando o pedido foi arquivado no meio: o kernel já a
        fechou."""
        ticket_id = str(ticket["entity_id"])
        number = cast(Mapping[str, Any], ticket.get("attributes") or {}).get("numero", "?")
        chosen = self._choose(ticket)
        harness, model = chosen.harness, chosen.model
        self._session_model = model
        limits = self._limits
        await self._await_review()
        robots = robots_in(self._view or {})
        close: dict[str, Any] = {"target": ticket_id, "session": session, **chosen.params()}
        started = time.monotonic()
        capped = False
        try:
            branch = project_branch(ticket)
            space = await self._workshop.begin(ticket_id, branch)
            before = None if self._spent is None else self._spent(ticket_id)

            def stop() -> bool:
                # O teto de custo do nosso harness, pela guarda; as de fora medem o delas.
                nonlocal capped
                if harness == API and before is not None and self._spent is not None:
                    capped = capped or self._spent(ticket_id) - before > limits.max_usd
                return capped or self._must_stop(ticket_id)

            world = OfficeHandsWorld(
                self._workshop,
                space,
                robots,
                self._memory,
                stop,
                harness=harness,
                model=model,
                knowledge=self._knowledge,
                ticket_id=ticket_id,
            )
            opening = await self._opening(ticket, space, robots)
            moved = _moved_line(getattr(getattr(space, "moved", None), "state", None), branch)
            if moved is not None:
                opening = f"{opening}\n\n{moved}"
            job = HandsJob(
                ticket_id=ticket_id,
                opening=opening,
                system=self._system(harness),
                model=model,
                avatar_id=self._avatar,
                effort=chosen.effort,
                limits=limits,  # os mesmos tetos para todas as mãos (o M32, §1)
            )
            await self._workshop.computer("trabalhando", running=harness, ticket_id=ticket_id)
            try:
                result = await self._hands[harness].run(space, job, world)
            finally:
                await self._workshop.computer("ligado")
            cost = (
                result.cost_usd
                if before is None or self._spent is None
                else (self._spent(ticket_id) - before)
            )
            duration = int((time.monotonic() - started) * 1000)
            await self._workshop.finished(
                space, result, harness=harness, model=model, cost_usd=cost, duration_ms=duration
            )
            reason = "teto de custo" if capped and not result.done else result.reason
            close.update(
                turns=result.turns,
                duration_ms=duration,
                reason=reason[:80] or "sem motivo",
                **({} if cost is None else {"cost_usd": round(max(cost, 0.0), 6)}),
                **(await _measure(space, result.tests)),
            )
            if world.raised is not None:
                ending, outcome = "mao", self._hand_proposal(ticket, world.raised, number)
            elif world.paused is not None:
                ending, outcome = "pausa", None
                close["note"] = _handoff(world.paused)
            elif result.done:
                outcome = await self._outcome(space, result, ticket, session)
                ending = "pronto" if outcome.get("action") == "deliver" else "falha"
            elif (over := self._over(ticket_id)) is not None:  # o teto de gasto: vem de fora
                ending = "interrupcao"
                whose = "dele" if over == TICKET_CAP else "do projeto"
                outcome = _say(f"Parei o pedido {number}: o teto de gasto {whose} estourou.")
                close["reason"] = "o teto de gasto do " + (
                    "pedido" if over == TICKET_CAP else "projeto"
                )
            elif self.held:  # o teto do dia ou o total: a conversa segue, e a sessão para
                ending, outcome = "interrupcao", self._held_line()
                close["reason"] = "o teto de gasto " + (
                    "total" if "total" in self._exceeded else "do dia"
                )
            elif self._pause_asked(ticket_id):  # o gerente pausou: o kernel estaciona o pedido
                ending, outcome = "pausa", None
                reason = "o gerente pediu a pausa"
                close["reason"] = reason
            elif self.yielding:  # a troca de versão: vem de fora, e a versão nova continua
                ending, outcome = "interrupcao", None
                reason = "o escritório vai trocar de versão"
                close["reason"] = reason
            elif self._stop:
                ending, outcome = "interrupcao", None  # a mente desligou: a fala é a do desligar
            elif result.outage == CREDIT:  # a conta sem crédito: o pedido vai estacionar
                ending = "interrupcao"
                account = result.account or self._port.provider
                self._no_credit[ticket_id] = account
                whose = ACCOUNTS.get(account, account)
                outcome = _say(
                    f"Parei o pedido {number}: a conta {whose} ficou sem crédito. O proprietário"
                    " precisa ver isso."
                )
                close["reason"] = f"a conta {whose} sem crédito"
            elif result.outage is not None:  # o provedor do modelo fora do ar: vem de fora
                ending = "interrupcao"
                self._warn("mind.provider_outage", ticket=ticket_id, kind=result.outage)
                outcome = self._outage_line(
                    ticket,
                    f"Parei o pedido {number}: o modelo não respondeu"
                    f" ({OUTAGES.get(result.outage, result.outage)}). Tento de novo daqui a pouco.",
                )
                close["reason"] = f"o provedor fora do ar: {result.outage}"
            elif reason in CAPS:
                ending, outcome = "pausa", None
            else:
                ending = "falha"
                self._warn("mind.session_unfinished", reason=result.reason, steps=result.turns)
                outcome = _say(f"Não consegui terminar o pedido {number}: {result.reason}.")
            self._remember_session(
                ticket_id, number, outcome, result.turns, result.tests, harness, model, cost
            )
            if "note" not in close and ending != "pronto":
                close["note"] = _mechanical(session, reason, close, result, outcome)
        except BranchUnavailableError as error:  # o ramo do projeto não chegou: espera também
            self._warn("mind.branch_unavailable", ticket=ticket_id, error=repr(error)[:300])
            ending = "interrupcao"
            outcome = self._outage_line(
                ticket,
                f"Não consegui trazer o ramo do projeto do pedido {number}. Tento de novo daqui a"
                " pouco.",
            )
            close.update(reason="o ramo do projeto não chegou")
            close["note"] = {"did": "O ramo do projeto não chegou à oficina.", "mechanical": True}
        except ComputerError as error:  # o computador fora do ar: espera, sem desistir do pedido
            self._warn("mind.computer_down", ticket=ticket_id, error=repr(error)[:300])
            ending = "interrupcao"
            outcome = self._outage_line(
                ticket,
                f"Não consegui abrir o meu computador para o pedido {number}: ele está fora do"
                " ar. Tento de novo daqui a pouco.",
            )
            close.update(reason="o computador do dev fora do ar")
            close["note"] = {"did": "O computador do dev não ligou.", "mechanical": True}
        except Exception as error:  # a oficina caiu: o dev diz, e a próxima volta espera
            self._warn("mind.session_failed", ticket=ticket_id, error=repr(error))
            ending = "falha"
            outcome = _say(f"Não consegui trabalhar no pedido {number}: a oficina falhou.")
            close.update(reason="a oficina falhou")
            close["note"] = {"did": f"A oficina falhou: {repr(error)[:300]}", "mechanical": True}
        if self._archived(ticket_id):  # cancelado no meio: o kernel já fechou a sessão
            return None, _say(f"O pedido {number} foi arquivado: parei o trabalho nele.")
        close["ending"] = ending
        close.pop("files", None)  # só para a nota mecânica
        proposal = {
            "action": "close_session",
            "params": close,
            "intent": f"fechar a sessão {session} do pedido {number}: {ending}",
        }
        return proposal, outcome

    def _outage_line(self, ticket: Mapping[str, Any], text: str) -> dict[str, Any] | None:
        """O que está fora do ar (o computador do dev, o provedor do modelo): o dev diz uma vez,
        na primeira interrupção seguida; nas outras, só espera."""
        attributes = cast(Mapping[str, Any], ticket.get("attributes") or {})
        if int(attributes.get("interrupcoes") or 0) > 0:
            return None
        return _say(text)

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
        outcome: Mapping[str, Any] | None,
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
        given = outcome or {}
        params = cast(Mapping[str, Any], given.get("params") or {})
        delivered = given.get("action") == "deliver"
        if outcome is None:
            what = "parei a sessão com uma nota para a próxima"
        elif given.get("action") == "raise_hand":
            what = "parei para levantar a mão ao gerente"
        elif delivered:
            what = f"terminei: {str(given.get('intent', '')).split(': ', 1)[-1]}"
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
        self, space: Workspace, result: HandsResult, ticket: Mapping[str, Any], session: int
    ) -> dict[str, Any]:
        number, summary = cast(Mapping[str, Any], ticket["attributes"])["numero"], result.summary
        if not result.done:
            self._warn("mind.session_unfinished", reason=result.reason, steps=result.turns)
            return _say(f"Não consegui terminar o pedido {number}: {result.reason}.")
        intent = (
            f"entregar o pedido {number}: {summary}" if summary else f"entregar o pedido {number}"
        )
        deliver: dict[str, Any] = {"action": "deliver", "params": {}, "intent": intent[:500]}
        # O dev e o número da sessão no pedido, que o kernel conta: um nome só por entrega, mesmo
        # com o pedido passando a outro dev ou a mente recomeçando (a ADR-0112).
        stamp = f"{space.base[:12]}-{self._avatar}-{session}"
        only = design_path(ticket, self._avatar)  # o desenho leva só o arquivo dele (o M38)
        return await self._workshop.finish(space, deliver, stamp, clearance_of(ticket), only)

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

    async def _read_rules(self, view: Mapping[str, Any]) -> None:
        """As regras da casa (o M36), na manhã e com a mesa livre."""
        now = _sim_now(view)
        if self._rules is not None and await self._rules.refresh(
            None if now is None else now.date(), busy=doing_ticket(view) is not None
        ):
            self._publish_instructions()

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
        if self._knowledge is not None and (found := shared(response)) is not None:
            await self._knowledge.propose(*found)  # espera na Revisão: um humano decide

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
                {
                    "type": "text",
                    "text": self._ruled(self._chat_system),
                    "cache_control": {"type": "ephemeral"},
                }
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


def _moved_line(state: object, branch: str | None = None) -> str | None:
    """A linha da sessão sobre a base do espaço (o plano do M32, §4): a oficina o trouxe para a
    base nova da troca de versão, ou o deixou na velha por um conflito. Nada quando não mudou. Num
    projeto (o M35), a base é a ponta do ramo dele, que anda quando outro pedido entra."""
    if branch is not None and state == "movida":
        return (
            f"O ramo do projeto (`{branch}`) andou desde a sua última sessão: o seu espaço foi"
            " trazido para a ponta dele, com as suas mudanças por cima. Rode os testes antes de"
            " seguir."
        )
    if branch is not None and state == "conflito":
        return (
            f"O ramo do projeto (`{branch}`) andou desde a sua última sessão, e as suas mudanças"
            " conflitam com ele: o espaço ficou na base de antes, como estava. Refaça as suas"
            " mudanças de um jeito que não mexa nas mesmas linhas, se puder."
        )
    if state == "movida":
        return (
            "O escritório trocou de versão desde a sua última sessão: o seu espaço foi trazido para"
            " a base nova, com as suas mudanças por cima. Rode os testes antes de seguir."
        )
    if state == "conflito":
        return (
            "O escritório trocou de versão desde a sua última sessão, e as suas mudanças conflitam"
            " com a base nova: o espaço ficou na base de antes, como estava. Termine o pedido"
            " nela; o PR pode precisar de um ajuste na mesclagem."
        )
    return None


def _mechanical_park(reason: str) -> dict[str, Any]:
    """A saída sem o modelo: estacionar, com o motivo."""
    return {"choice": "estacionar", "reason": reason[:NOTE_MAX], "mechanical": True}


def _reflect_offer(template: Mapping[str, Any], other_ways: int) -> dict[str, Any]:
    """A ferramenta `refletir`, sem o `outro_jeito` quando o pedido já gastou os dele."""
    tool = copy.deepcopy(dict(template))
    if other_ways >= OTHER_WAYS_MAX:
        exit_field = tool["input_schema"]["properties"]["saida"]
        exit_field["enum"] = [c for c in exit_field["enum"] if c != "outro_jeito"]
    return tool


def _chosen(
    given: Mapping[str, Any], ticket_id: str, questions: dict[str, RaisedHand]
) -> dict[str, Any] | None:
    """A saída que o modelo escolheu, pronta para o kernel; a pergunta do "perguntar" fica para a
    mão de depois. None quando a resposta não serve."""
    choice = given.get("saida")
    reason = " ".join(str(given.get("motivo") or "").split())
    if choice not in REFLECT_CHOICES or not reason:
        return None
    chosen: dict[str, Any] = {"choice": choice, "reason": _clip(reason)}
    if choice == "outro_jeito":
        chosen["path"] = _clip(str(given.get("caminho") or "") or reason)
    if choice == "perguntar":
        raw = given.get("opcoes")
        options = tuple(
            str(o)[:60] for o in (cast(list[Any], raw) if isinstance(raw, list) else [])[:4]
        )
        question = " ".join(str(given.get("pergunta") or reason).split())[:1000]
        fallback = " ".join(str(given.get("se_ninguem_responder") or "").split())[:1000]
        questions[ticket_id] = RaisedHand(question, options, fallback)
    return chosen


PASSED = re.compile(r"(\d+) passed")
DIFF_FILE = re.compile(r"^diff --git a/(\S+) b/", re.MULTILINE)


async def _measure(space: Workspace, tests: str) -> dict[str, Any]:
    """O hash do diff do espaço e os testes que passavam na última rodada, para o fechamento: o
    kernel compara com a sessão anterior (a sessão sem mudança, o M32)."""
    found: dict[str, Any] = {}
    with contextlib.suppress(Exception):
        diff = await space.diff()
        if diff.ok:
            found["diff_sha256"] = hashlib.sha256(diff.text.encode("utf-8")).hexdigest()
            found["files"] = sorted(set(DIFF_FILE.findall(diff.text)))
    passed = PASSED.search(tests)
    if passed is not None:
        found["tests_passed"] = int(passed.group(1))
    return found


def _clip(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= NOTE_MAX else line[: NOTE_MAX - 1].rstrip() + "…"


def _handoff(note: Handoff) -> dict[str, Any]:
    fields = {"did": note.did, "left": note.left, "next": note.next, "tried": note.tried}
    return {k: _clip(v) for k, v in fields.items() if v}


def _mechanical(
    session: int,
    reason: str,
    close: Mapping[str, Any],
    result: HandsResult,
    outcome: Mapping[str, Any] | None,
) -> dict[str, Any]:
    """A nota de passagem que a mente escreve quando a sessão acaba sem a do `pausar` (o M32): o
    motivo, os arquivos do diff, a última linha dos testes e o resumo das mãos."""
    files = cast(Sequence[str], close.get("files") or ())
    did = f"A sessão {session} acabou: {reason}."
    if files:
        did += f" O diff toca {', '.join(files[:8])}" + (" e outros." if len(files) > 8 else ".")
    note: dict[str, Any] = {"did": _clip(did), "mechanical": True}
    if result.summary:
        note["left"] = _clip(f"O resumo das mãos: {result.summary}")
    said = cast(Mapping[str, Any], (outcome or {}).get("params") or {}).get("text")
    tried = [f"Os últimos testes: {result.tests}" if result.tests else "", str(said or "")]
    if any(tried):
        note["tried"] = _clip(" ".join(t for t in tried if t))
    return note


def _rejected_done(delivery: Mapping[str, Any]) -> bool:
    """A última proposta foi recusada porque o trabalho simulado do pedido acabou."""
    decision = cast(Mapping[str, Any], delivery.get("decision") or {})
    if decision.get("reason") != "action_rejected":
        return False
    for event in reversed(cast(Sequence[Mapping[str, Any]], delivery.get("events") or ())):
        if event.get("type") == "campsverso.action.rejected.v1":
            return cast(Mapping[str, Any], event.get("data") or {}).get("reason") == "done"
    return False
