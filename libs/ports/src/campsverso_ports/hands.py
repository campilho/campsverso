"""A porta das mãos (ADR-0089): quem programa no espaço de um pedido.

O dev tem uma mente só, que decide no mundo pela porta de modelo. As mãos são quem trabalha no
espaço da oficina: o nosso harness (a `WorkSession`, com as oito ferramentas) ou um harness de
fora, como o Claude Code. Do patch em diante, nada depende de quem programou: a revisão da oficina,
o depósito de entregas, o PR e o revisor seguem iguais.

As mãos recebem o pedido (`HandsJob`) e o que o mundo oferece a elas (`HandsWorld`): chamar um robô
da bancada, anotar na memória, levantar a mão ao gerente (o M29), mostrar um passo na tela e saber
se é hora de parar.

Quando quem chama o modelo é um harness de fora, a chamada passa pela porta das mãos (`CallMeter`):
ela mede cada resposta como a porta de modelo mede as nossas, e a guarda soma como sempre.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from campsverso_ports.model import Effort, ModelRequest, ModelResponse
from campsverso_ports.workshop import ToolResult, Workspace

# As mãos que a plataforma conhece, pelo nome dos contratos (o campo `harness`): o nosso harness, o
# Claude Code (M26), o Codex e o Antigravity (ADR-0093). O que cada escritório oferece ao pedido é o
# catálogo dos sistemas do cartucho; o Antigravity entra no M28 (a emenda da ADR-0093).
HARNESSES = ("api", "claude_code", "codex", "antigravity")


@dataclass(frozen=True, slots=True)
class HandsLimits:
    """Os tetos de uma sessão (ADR-0089, decisão 8): as voltas, o custo estimado pelo harness e
    o relógio. O teto do pedido e o do dia são da guarda."""

    max_turns: int = 80
    max_usd: float = 4.0
    max_seconds: float = 45 * 60


@dataclass(frozen=True, slots=True)
class HandsJob:
    """O trabalho de um pedido: o texto que abre a sessão (o briefing), as instruções de quem é o
    dev e das regras do escritório, o modelo, o esforço e os tetos."""

    ticket_id: str
    opening: str
    system: str
    model: str
    avatar_id: str
    effort: Effort | None = "medium"
    limits: HandsLimits = HandsLimits()


# A mão levantada (o plano do M29, §2; ADR-0098, decisão 6): a pergunta e o "se ninguém responder"
# do tamanho da devolução, e até quatro opções curtas, que viram botões. O kernel confere de novo.
HAND_TEXT_MAX = 1000
HAND_OPTIONS_MAX = 4
HAND_OPTION_MAX = 60

# A nota de passagem (o plano do M32, §1; ADR-0103): a ferramenta `pausar` termina a sessão com
# quatro campos curtos, que o kernel guarda no pedido e a próxima sessão lê ao abrir.
HANDOFF_MAX = 600


@dataclass(frozen=True, slots=True)
class Handoff:
    """A nota de passagem: o que fiz, o que falta, o próximo passo e o que tentei e não deu."""

    did: str = ""
    left: str = ""
    next: str = ""
    tried: str = ""


def handoff(did: str, left: str, next_step: str, tried: str) -> Handoff | str:
    """A nota como o modelo a deu, conferida como o kernel confere; ou o motivo da recusa."""
    fields = [" ".join(f.split()) for f in (did, left, next_step, tried)]
    if not any(fields):
        return "a nota veio vazia: diga ao menos o que fez e o próximo passo"
    if any(len(f) > HANDOFF_MAX for f in fields):
        return f"cada campo tem até {HANDOFF_MAX} caracteres"
    return Handoff(*fields)


# O texto do modelo entre os passos (ADR-0093, decisão 12): até 200 letras, numa linha.
NOTE_MAX = 200


def note_of(text: str | None) -> str | None:
    """O que o modelo escreveu antes de um passo, numa linha e no tamanho do contrato; sem texto,
    nada."""
    line = " ".join((text or "").split())
    if not line:
        return None
    return line if len(line) <= NOTE_MAX else line[: NOTE_MAX - 1].rstrip() + "…"


@dataclass(frozen=True, slots=True)
class HandsStep:
    """Um passo das mãos, para a tela: a ferramenta pelo nome que o harness usa e, quando há, o
    que o modelo escreveu antes dele (`note`)."""

    tool: str
    summary: str
    ok: bool
    duration_ms: int
    path: str | None = None
    note: str | None = None


@dataclass(frozen=True, slots=True)
class HandsResult:
    """Como a sessão acabou. `done` é o fim normal (o `pronto`, ou a resposta final do harness);
    `summary` é o resumo do dev para a entrega; `cost_usd` é o que as mãos mediram, quando medem
    (o custo que vale é o da guarda); `tests` é a primeira linha dos últimos testes, quando as mãos
    os rodam por uma ferramenta própria. `outage` é o tipo da última falha do provedor (o
    `rate_limit`, o `server`, a `connection` ou o `timeout`) quando a sessão acabou sem o fim
    normal e a falha veio de fora: a sessão foi interrompida, e não falhou (o M32). O `credit` é a
    conta sem crédito (a ADR-0112), e `account` diz de qual laboratório, quando as mãos sabem."""

    done: bool
    summary: str
    turns: int
    steps: int
    reason: str
    cost_usd: float | None = None
    tests: str = ""
    outage: str | None = None
    account: str | None = None


@dataclass(frozen=True, slots=True)
class Robot:
    """Um robô da bancada, como as mãos o oferecem ao modelo."""

    name: str
    description: str


class HandsWorld(Protocol):
    """O que o mundo oferece às mãos, de um pedido."""

    @property
    def robots(self) -> Sequence[Robot]: ...

    async def robot(self, name: str, args: Sequence[str]) -> ToolResult:
        """Chama um robô da bancada no espaço; a bancada anima na tela."""
        ...

    async def note(self, text: str) -> ToolResult:
        """Anota na memória do dev (sem memória ligada, recusa)."""
        ...

    async def raise_hand(self, question: str, options: Sequence[str], fallback: str) -> ToolResult:
        """Levanta a mão ao gerente (o M29): a sessão para depois disso, e a resposta abre a
        próxima. Uma por sessão; o kernel confere as cotas."""
        ...

    async def pause(self, note: Handoff) -> ToolResult:
        """Pausa a sessão com a nota de passagem (o M32): a sessão para depois disso, e a próxima
        abre com a nota. Uma por sessão."""
        ...

    @property
    def knows(self) -> bool:
        """O mundo tem um FOS 9000, a memória da empresa, a quem o dev pode perguntar (o M36)."""
        ...

    async def ask_knowledge(self, question: str) -> ToolResult:
        """Pergunta ao FOS 9000 e espera a resposta, com as fontes; até cinco por sessão."""
        ...

    async def step(self, step: HandsStep) -> None:
        """Mostra um passo na tela e no diário."""
        ...

    def should_stop(self) -> bool:
        """O teto do pedido ou do dia, ou a mente desligada: parar entre um passo e outro."""
        ...


class Hands(Protocol):
    @property
    def harness(self) -> str:
        """O nome das mãos, um de `HARNESSES`."""
        ...

    async def run(self, space: Workspace, job: HandsJob, world: HandsWorld) -> HandsResult: ...


class CallMeter(Protocol):
    """Quem mede as chamadas que um harness de fora faz ao modelo: o mesmo evento e a mesma guarda
    da porta de modelo (ADR-0058, ADR-0089)."""

    def assert_priced(self, model: str) -> None: ...

    async def observed(
        self, request: ModelRequest, response: ModelResponse, *, harness: str
    ) -> float:
        """Publica a chamada como a porta de modelo publica as nossas e devolve o custo dela."""
        ...
