"""Onde foi o tempo de cada projeto no `make medida` (a ADR-0114), sem modelo e só dos fatos.

Cada minuto do projeto, do pedido à promoção, conta uma vez só, na primeira destas que vale nele:

1. **a IA:** alguma sessão das mãos aberta (os desenhos, o plano e os pedidos);
2. **o CI:** o de um pedido, do commit novo no ramo ao resultado;
3. **a homologação:** da entrada no ramo do projeto ao resultado;
4. **o PR final:** do PR aberto à promoção; o CI dele e o clique do proprietário não se separam nos
   fatos;
5. **sem dev na sala:** a noite, o fim de semana e o feriado;
6. **o resto:** a abertura, as decisões do gerente, o almoço e o que ficou parado.

As sessões ao mesmo tempo são uma conta à parte, dentro do tempo da IA: quantos minutos tiveram duas
ou mais, sem os desenhos, que são sempre juntos.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from itertools import pairwise

SESSION = "ia"
CI = "ci"
HOMOLOGATION = "homologacao"
FINAL = "pr_final"
EMPTY = "sem_dev"
REST = "resto"
KINDS: tuple[str, ...] = (
    SESSION,
    CI,
    HOMOLOGATION,
    FINAL,
    EMPTY,
)  # na ordem de quem fica com o minuto
WORK = "trabalho"  # as sessões sem os desenhos: só para contar as que andaram juntas

Span = tuple[datetime, datetime]


@dataclass
class Stretches:
    """Os trechos de cada espera, abertos e fechados pelos fatos, na ordem."""

    spans: dict[str, list[Span]] = field(default_factory=dict[str, list[Span]])
    _open: dict[tuple[str, str], datetime] = field(default_factory=dict[tuple[str, str], datetime])

    def begin(self, kind: str, key: str, at: datetime) -> None:
        """Um trecho novo; o que estava aberto com a mesma chave acaba aqui."""
        self.end(kind, key, at)
        self._open[(kind, key)] = at

    def end(self, kind: str, key: str, at: datetime) -> None:
        since = self._open.pop((kind, key), None)
        if since is not None and at > since:
            self.spans.setdefault(kind, []).append((since, at))

    def of(self, kind: str, until: datetime) -> list[Span]:
        """Os trechos de um tipo; o que segue aberto vai até o fim da conta."""
        still = [(at, until) for (k, _), at in self._open.items() if k == kind and at < until]
        return [*self.spans.get(kind, []), *still]


@dataclass(frozen=True)
class Times:
    total: timedelta
    by: Mapping[str, timedelta]
    together: timedelta  # duas ou mais sessões, sem os desenhos


def split(
    first: datetime, last: datetime, stretches: Stretches, empty: Sequence[Span] = ()
) -> Times:
    """Reparte o tempo do projeto: cada minuto vai para um lugar só."""
    spans = {kind: stretches.of(kind, last) for kind in KINDS}
    spans[EMPTY] = list(empty)
    work = stretches.of(WORK, last)
    edges = {first, last}
    for some in (*spans.values(), work):
        edges.update(at for span in some for at in span if first < at < last)
    points = sorted(edges)
    by: dict[str, timedelta] = dict.fromkeys((*KINDS, REST), timedelta())
    together = timedelta()
    for since, until in pairwise(points):
        kind = next((k for k in KINDS if _covering(spans[k], since, until)), REST)
        by[kind] += until - since
        if _covering(work, since, until) > 1:
            together += until - since
    return Times(last - first, by, together)


def _covering(spans: Sequence[Span], since: datetime, until: datetime) -> int:
    return sum(a <= since and until <= b for a, b in spans)


def _span(value: timedelta) -> str:
    minutes = round(value.total_seconds() / 60)
    return f"{minutes} min" if minutes < 60 else f"{minutes // 60} h {minutes % 60:02d}"


def render_times(times: Mapping[str, Times]) -> list[str]:
    """A tabela do tempo; a parte de cada um é do tempo com algum dev na sala."""
    if not times:
        return []
    lines = [
        "### Onde foi o tempo",
        "",
        "| Projeto | Com dev na sala | A IA | O CI | A homologação | O PR final | O resto"
        " | Dois devs juntos | Sem dev na sala |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name, t in times.items():
        staffed = t.total - t.by[EMPTY]

        def cell(value: timedelta, whole: timedelta = staffed) -> str:
            return _span(value) + (f" ({value / whole:.0%})" if whole else "")

        cells = [cell(t.by[k]) for k in (SESSION, CI, HOMOLOGATION, FINAL, REST)]
        lines.append(
            f"| {name.removeprefix('projeto-')} | {_span(staffed)} | {' | '.join(cells)}"
            f" | {_span(t.together)} | {_span(t.by[EMPTY])} |"
        )
    return [
        *lines,
        "",
        "Cada minuto conta uma vez, na primeira coluna que vale nele: a IA, o CI, a homologação, o"
        " PR final (o CI dele e o clique). O resto é a abertura, as decisões, o almoço e o que"
        " ficou parado. Os dois devs juntos já estão no tempo da IA, sem contar os desenhos.",
        "",
    ]
