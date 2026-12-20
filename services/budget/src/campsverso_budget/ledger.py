"""O livro-caixa da guarda (ADR-0058): quanto já se gastou por dia simulado, por pedido do
escritório (ADR-0080), por projeto (ADR-0106) e no total, e quais avisos já saíram. Função pura do
que entrou; serializável em JSON, para voltar depois de uma queda.

Cada limiar avisa uma vez. O teto é diferente: depois de estourado, toda chamada cobrada devolve o
aviso de novo, marcado `repeated`, para a guarda pausar outra vez (ou lembrar a mente de que está
desligada). Sem isso, o operador retomava o mundo e o gasto seguia sem limite.

Os tetos vêm do arquivo do mundo até o operador mudá-los com o mundo vivo (`cmd.ops.budget.set`);
daí em diante, os do comando ficam gravados aqui e valem também depois de uma queda. Um teto que
sobe acima do gasto deixa de estar estourado, e os avisos acima do gasto voltam a valer.

O projeto (o M35) nasce com o teto dele, escolhido na abertura. O gasto de um projeto é a soma dos
pedidos dele, e não uma conta à parte: o pedido que a guarda só liga ao projeto depois da primeira
chamada conta inteiro. A reunião de abertura e a especificação vêm antes de haver pedido (o M37,
ADR-0108): a chamada delas traz o projeto, e o teto é o da abertura até o proprietário escolher o
do projeto. O projeto arquivado ou promovido sai do sinal de vida, e a conta fica.

O freio das mentes (o M29, `cmd.ops.minds.switch`) também fica aqui: puxado pelo `/parar` do
telefone, ele vale depois de uma queda, até o `/religar`."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, replace
from typing import Any, Literal

THRESHOLDS: tuple[int, ...] = (50, 80, 100)
NEAR = 80  # o aviso antes do teto (o M32): o telefone avisa aqui e no 100
MAX_SEEN = 2000  # ids recentes, para não contar duas vezes uma reentrega
type Scope = Literal["day", "ticket", "project", "total"]


@dataclass(frozen=True, slots=True)
class BudgetLimits:
    usd_per_sim_day: float
    usd_total: float
    usd_per_ticket: float | None = None  # sem ele, o gasto por pedido só é somado

    def changed(self, changes: Mapping[str, Any]) -> BudgetLimits:
        """Os tetos com o que o comando trouxe; o que não veio fica."""
        fields = ("usd_per_sim_day", "usd_total", "usd_per_ticket")
        return replace(self, **{k: float(changes[k]) for k in fields if changes.get(k) is not None})

    def export(self) -> dict[str, float]:
        out = {"usd_per_sim_day": self.usd_per_sim_day, "usd_total": self.usd_total}
        if self.usd_per_ticket is not None:
            out["usd_per_ticket"] = self.usd_per_ticket
        return out

    @classmethod
    def load(cls, raw: Mapping[str, Any]) -> BudgetLimits:
        ticket = raw.get("usd_per_ticket")
        return cls(
            float(raw["usd_per_sim_day"]),
            float(raw["usd_total"]),
            None if ticket is None else float(ticket),
        )


@dataclass(frozen=True, slots=True)
class Notice:
    scope: Scope
    day: int | None
    threshold_pct: int
    spent_usd: float
    limit_usd: float
    repeated: bool = False  # o teto já tinha estourado: pausa de novo, sem limiar novo
    ticket_id: str | None = None
    project_id: str | None = None

    @property
    def exceeded(self) -> bool:
        return self.threshold_pct >= 100


class BudgetLedger:
    def __init__(self, limits: BudgetLimits, state: Mapping[str, Any] | None = None) -> None:
        raw: Mapping[str, Any] = state or {}
        changed = raw.get("limits")
        self.limits = limits if changed is None else BudgetLimits.load(changed)
        self.limits_changed = changed is not None
        self.by_day: dict[str, float] = {k: float(v) for k, v in raw.get("by_day", {}).items()}
        self.by_ticket: dict[str, float] = {
            k: float(v) for k, v in raw.get("by_ticket", {}).items()
        }
        self.total: float = float(raw.get("total", 0.0))
        self.reached: dict[str, list[int]] = {
            k: [int(p) for p in v] for k, v in raw.get("reached", {}).items()
        }
        self.seen: list[str] = [str(i) for i in raw.get("seen", [])]
        last = raw.get("last_day")
        self.last_day: int | None = None if last is None else int(last)
        # O passo do mundo, guardado: o `session.started` só chega uma vez a cada subida do kernel,
        # e a guarda pode subir sem ele (28/nov).
        tick_ms = raw.get("tick_ms")
        self.tick_ms: int | None = None if tick_ms is None else int(tick_ms)
        # O último instante do mundo que a guarda viu: o comando da tela não traz o passo, e o fato
        # que ele causa precisa de um (28/nov).
        at = raw.get("at")
        self.at: dict[str, Any] | None = None if at is None else dict(at)
        # Os projetos (o M35): o teto de cada um e se ele ainda está aberto; e o projeto de cada
        # pedido.
        self.projects: dict[str, float] = {k: float(v) for k, v in raw.get("projects", {}).items()}
        self.closed: set[str] = {str(p) for p in raw.get("closed", [])}
        self.project_of: dict[str, str] = {k: str(v) for k, v in raw.get("project_of", {}).items()}
        # O que se gastou em nome de um projeto, sem um pedido, e os que ainda estão na abertura,
        # com o teto dela (o M37).
        self.by_project: dict[str, float] = {
            k: float(v) for k, v in raw.get("by_project", {}).items()
        }
        self.opening: set[str] = {str(p) for p in raw.get("opening", [])}
        # O freio das mentes (o M29): o `/parar` do telefone, até o `/religar`.
        self.stopped: bool = bool(raw.get("stopped", False))

    def export(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "by_day": self.by_day,
            "by_ticket": self.by_ticket,
            "total": self.total,
            "reached": self.reached,
            "seen": self.seen[-MAX_SEEN:],
            "last_day": self.last_day,
        }
        if self.tick_ms is not None:
            out["tick_ms"] = self.tick_ms
        if self.at is not None:
            out["at"] = self.at
        if self.limits_changed:
            out["limits"] = self.limits.export()
        if self.projects:
            out["projects"] = self.projects
            out["closed"] = sorted(self.closed)
            out["project_of"] = self.project_of
        if self.by_project:
            out["by_project"] = self.by_project
        if self.opening:
            out["opening"] = sorted(self.opening)
        if self.stopped:
            out["stopped"] = True
        return out

    # ------------------------------------------------------------- os projetos (o M35)

    def open_project(self, project_id: str, limit_usd: float) -> None:
        """O projeto abriu, com o teto escolhido na abertura. Uma reentrega não desfaz o teto que o
        operador já subiu. O que vinha da reunião de abertura troca o teto dela por este."""
        if project_id in self.opening:
            self.opening.discard(project_id)
            self.projects[project_id] = limit_usd
            self._settle()
            return
        self.projects.setdefault(project_id, limit_usd)

    def request_project(self, project_id: str, limit_usd: float) -> None:
        """O projeto foi pedido (o M37): até os limites, vale o teto da abertura."""
        if project_id not in self.projects:
            self.projects[project_id] = limit_usd
            self.opening.add(project_id)

    def close_project(self, project_id: str) -> None:
        """O projeto foi arquivado ou promovido: o teto dele não segura mais nada."""
        self.closed.add(project_id)

    def assign(self, ticket_id: str, project_id: str) -> None:
        self.project_of[ticket_id] = project_id

    def project_spent(self, project_id: str) -> float:
        """O gasto do projeto: a soma dos pedidos dele e o que se gastou em nome dele sem um."""
        mine = (t for t, p in self.project_of.items() if p == project_id)
        direct = self.by_project.get(project_id, 0.0)
        return round(direct + sum(self.by_ticket.get(t, 0.0) for t in mine), 8)

    def open_projects(self) -> dict[str, dict[str, float]]:
        """O gasto e o teto de cada projeto aberto, para o sinal de vida."""
        return {
            p: {"spent_usd": self.project_spent(p), "limit_usd": limit}
            for p, limit in sorted(self.projects.items())
            if p not in self.closed
        }

    def set_projects(self, changes: Mapping[str, Any]) -> list[str]:
        """Os tetos novos dos projetos abertos; devolve os que a guarda não conhece."""
        unknown = [p for p in changes if p not in self.projects or p in self.closed]
        self.projects.update({p: float(v) for p, v in changes.items() if p not in unknown})
        self._settle()
        return sorted(unknown)

    def record(
        self,
        event_id: str,
        day: int,
        cost_usd: float,
        ticket_id: str | None = None,
        project_id: str | None = None,
    ) -> list[Notice]:
        """Soma uma chamada cobrada e devolve os avisos novos, do menor limiar ao maior: o dia, o
        pedido, o projeto, o total. O projeto da chamada só conta sem um pedido: com ele, o projeto
        é o do pedido, e nada soma duas vezes. Com um teto já estourado, devolve o aviso dele de
        novo (`repeated`)."""
        if event_id in self.seen:
            return []
        self.seen.append(event_id)
        del self.seen[:-MAX_SEEN]
        key = str(day)
        # O revisor carimba o último instante que o publicador viu (o M35): uma chamada atrasada
        # conta no dia dela, sem levar a guarda de volta a ele.
        self.last_day = day if self.last_day is None else max(day, self.last_day)
        self.by_day[key] = round(self.by_day.get(key, 0.0) + cost_usd, 8)
        self.total = round(self.total + cost_usd, 8)
        notices: list[Notice] = []
        notices += self._notices("day", key, self.by_day[key], self.limits.usd_per_sim_day)
        if ticket_id is not None:
            spent = round(self.by_ticket.get(ticket_id, 0.0) + cost_usd, 8)
            self.by_ticket[ticket_id] = spent
            if self.limits.usd_per_ticket is not None:
                notices += self._notices("ticket", ticket_id, spent, self.limits.usd_per_ticket)
            project_id = self.project_of.get(ticket_id)
        elif project_id is not None:
            spent = round(self.by_project.get(project_id, 0.0) + cost_usd, 8)
            self.by_project[project_id] = spent
        if project_id in self.projects and project_id not in self.closed:
            notices += self._notices(
                "project", project_id, self.project_spent(project_id), self.projects[project_id]
            )
        notices += self._notices("total", "", self.total, self.limits.usd_total)
        return notices

    def set_limits(self, limits: BudgetLimits) -> None:
        """Os tetos novos do operador. Os avisos que o gasto de agora não alcança mais voltam a
        valer: subir o teto acima do gasto desfaz o estouro."""
        self.limits = limits
        self.limits_changed = True
        self._settle()

    def _settle(self) -> None:
        for key, announced in self.reached.items():
            spent, limit = self._spent_and_limit(key)
            announced[:] = [p for p in announced if limit is not None and spent >= limit * p / 100]

    def exceeded_now(self) -> list[str]:
        """Os tetos estourados agora: o do último dia (`day`), `total`, e os pedidos e os projetos
        abertos, pelo id."""
        out: list[str] = []
        if self.last_day is not None and THRESHOLDS[-1] in self.reached.get(
            f"day:{self.last_day}", []
        ):
            out.append("day")
        if THRESHOLDS[-1] in self.reached.get("total", []):
            out.append("total")
        return out + self._owners(lambda announced: THRESHOLDS[-1] in announced)

    def near_now(self) -> list[str]:
        """Os tetos em 80% ou mais, sem estourar: os mesmos nomes do `exceeded_now`."""
        out: list[str] = []
        keys = ([("day", f"day:{self.last_day}")] if self.last_day is not None else []) + [
            ("total", "total")
        ]
        for name, key in keys:
            announced = self.reached.get(key, [])
            if NEAR in announced and THRESHOLDS[-1] not in announced:
                out.append(name)
        return out + self._owners(
            lambda announced: NEAR in announced and THRESHOLDS[-1] not in announced
        )

    def _owners(self, when: Callable[[list[int]], bool]) -> list[str]:
        """Os pedidos e os projetos abertos cujos avisos passam no teste, pelo id."""
        found: list[str] = []
        for key, announced in self.reached.items():
            scope, _, which = key.partition(":")
            if scope in ("ticket", "project") and which not in self.closed and when(announced):
                found.append(which)
        return sorted(found)

    def _spent_and_limit(self, key: str) -> tuple[float, float | None]:
        scope, _, which = key.partition(":")
        if scope == "day":
            return self.by_day.get(which, 0.0), self.limits.usd_per_sim_day
        if scope == "ticket":
            return self.by_ticket.get(which, 0.0), self.limits.usd_per_ticket
        if scope == "project":
            return self.project_spent(which), self.projects.get(which)
        return self.total, self.limits.usd_total

    def _notices(self, scope: Scope, which: str, spent: float, limit: float) -> list[Notice]:
        """Os avisos novos de um teto; `which` é o dia, o id do pedido ou o do projeto."""
        announced = self.reached.setdefault(scope if scope == "total" else f"{scope}:{which}", [])

        def notice(pct: int, *, repeated: bool = False) -> Notice:
            return Notice(
                scope,
                int(which) if scope == "day" else None,
                pct,
                spent,
                limit,
                repeated,
                ticket_id=which if scope == "ticket" else None,
                project_id=which if scope == "project" else None,
            )

        if THRESHOLDS[-1] in announced:  # o gasto só cresce: o teto continua estourado
            return [notice(THRESHOLDS[-1], repeated=True)]
        crossed = [p for p in THRESHOLDS if p not in announced and spent >= limit * p / 100]
        announced += crossed
        return [notice(p) for p in crossed]
