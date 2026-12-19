"""Ações, sistemas e regras que um cartucho registra no kernel."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal, Protocol, runtime_checkable

from campsverso_cartridge_api.model import ControllerRef, Direction, EntityView, Scalar
from campsverso_cartridge_api.world import WorldOps, WorldView

type Record = tuple[str, Mapping[str, Any]]
"""Um fato `observer` do cartucho: o tipo, declarado em contracts/, e o payload."""


@dataclass(frozen=True, slots=True)
class Rejection:
    reason: str  # legível por máquina: not_adjacent, missing_item, closed...
    detail: str | None = None
    # O registro da recusa (o M29, ADR-0098): fatos `observer` do cartucho que o kernel publica logo
    # depois dela, com o comando como causa, como a trava que a recusa atingiu. A recusa não muda o
    # mundo, então o registro só pode ser `observer`: nenhuma mente o lê.
    records: tuple[Record, ...] = ()


type Interrupt = Literal["never", "cancel", "partial"]
"""O que um comando novo do mesmo controlador faz com a ação em andamento (ADR-0052):
`never` recusa com `busy`; `cancel` cancela, e nada da ação acontece; `partial` interrompe, e o
cartucho grava o trabalho feito (`ActionSpec.interrupted`)."""


@dataclass(frozen=True, slots=True)
class Accepted:
    duration_ticks: int  # pelo menos 1 (ADR-0038)
    interrupt: Interrupt = "never"  # decidida na validação, com os dados do mundo (ADR-0052)
    # A duração em segundos simulados, que o kernel converte em ticks pelo relógio do cartucho
    # (ADR-0078): um mundo de tick curto declara o tempo em segundos, e não em ticks. Com ela, o
    # `duration_ticks` não conta (use 0).
    seconds: float | None = None


type Validation = Rejection | Accepted


@dataclass(frozen=True, slots=True)
class ActionContext:
    avatar_id: str
    action_id: str
    params: Mapping[str, Any]
    view: WorldView
    # Quem propôs a ação (o M29, o passo 8): o gerente de mente e o humano no mesmo avatar. A
    # conclusão leva o de quando a ação foi aceita, mesmo que o avatar troque de mãos no meio.
    controller: ControllerRef | None = None


class ActionSpec(Protocol):
    @property
    def name(self) -> str: ...

    def validate(self, ctx: ActionContext) -> Validation:
        """Pré-condições na hora da proposta. Não muda o mundo."""
        ...

    def complete(self, ctx: ActionContext, ops: WorldOps) -> None:
        """Efeitos na conclusão, inclusive o custo (ADR-0038)."""
        ...

    def interrupted(self, ctx: ActionContext, ops: WorldOps, elapsed_ticks: int) -> None:
        """Só nas ações `partial`: grava o trabalho feito em `elapsed_ticks` (ADR-0052)."""
        ...


@dataclass(frozen=True, slots=True)
class CommandContext:
    command_id: str
    data: Mapping[str, Any]
    view: WorldView


class CommandSpec(Protocol):
    """Um comando que o cartucho declara (ADR-0084): o que vem de fora do mundo e não é a ação de
    um avatar, como a mudança num PR, que o vigia do GitHub relata. O kernel o encaminha pelo tipo,
    na hora em que chega, como um comando de controle, e o diário o guarda para o replay. O tipo é
    do domínio do cartucho (`campsverso.cmd.office....`) e está declarado em `contracts/`."""

    @property
    def type(self) -> str: ...

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        """Confere e, se vale, muda o mundo pelas primitivas. Confere antes de mudar: uma recusa
        vira `world.command.rejected` e não pode deixar nada pela metade."""
        ...


@runtime_checkable
class Remote(Protocol):
    """Uma ação que pode dizer que não pede presença (o M35, ADR-0106, decisão 8): com `remote`, o
    kernel deixa um avatar fora do mundo propô-la, com a mesma conferência da ficha. Sem ela, quem
    está fora não propõe nada (`absent`)."""

    @property
    def remote(self) -> bool: ...


@runtime_checkable
class Rechecked(Protocol):
    """Uma ação que, na conclusão, confere se outro avatar não a desfez no meio (ADR-0072): o
    canteiro que ele colheu antes, a semente que ele plantou no mesmo lugar, o item que ele tirou
    do baú. Se não vale mais, o kernel publica `action.failed` (`precondition_lost`) em vez de
    concluir. Só o que outro avatar pode mudar: o que muda com a hora não entra aqui."""

    def recheck(self, ctx: ActionContext) -> Rejection | None: ...


@dataclass(frozen=True, slots=True)
class DailyAt:
    times: tuple[str, ...]  # "HH:MM"


@dataclass(frozen=True, slots=True)
class OnThreshold:
    need: str
    value: float
    direction: Direction


@dataclass(frozen=True, slots=True)
class OnSessionStart:
    pass


@dataclass(frozen=True, slots=True)
class EveryMinutes:
    """A cada `minutes` minutos do dia, a partir da meia-noite (a parte 5 do M25): o que depende
    de um prazo contado em minutos, como a chegada do dev convocado e o teto da convocação."""

    minutes: int


type Trigger = DailyAt | OnThreshold | OnSessionStart | EveryMinutes


@dataclass(frozen=True, slots=True)
class SystemContext:
    view: WorldView
    trigger: Trigger
    avatar_id: str | None = None  # quem cruzou o limiar, em OnThreshold


class SystemSpec(Protocol):
    """Sistema do mundo: função de estado, tick e RNG nomeado (princípio 4)."""

    @property
    def name(self) -> str: ...

    @property
    def stage(self) -> str:
        """Etapa do tick em que roda (ADR-0037)."""
        ...

    @property
    def priority(self) -> int: ...

    @property
    def triggers(self) -> tuple[Trigger, ...]: ...

    def run(self, ctx: SystemContext, ops: WorldOps) -> None: ...


class RuleImpl(Protocol):
    """Implementação de regra; a instância (ligada, parâmetros, oculta) vem das flags."""

    @property
    def name(self) -> str: ...

    @property
    def target(self) -> str:
        """O que a regra modifica, ex.: growth_points."""
        ...

    def apply(
        self, view: WorldView, entity: EntityView, value: float, params: Mapping[str, Scalar]
    ) -> float: ...
