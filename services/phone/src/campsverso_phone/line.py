"""As regras da linha (o M29, ADR-0098; o plano, §3 e §4): o que a central manda, quando e quanto.

Função pura do que já saiu, do que chegou e da hora que a central passa: nada aqui lê o relógio, a
rede ou o disco. A central pergunta antes de mandar, faz o que a regra diz e conta o que saiu.

- **O horário:** as mãos saem das 08:00 às 22:00 de São Paulo; fora disso, esperam até as 08:00. A
  resposta a um comando do usuário (um `/estado`) e os alarmes passam sempre.
- **A cota do escritório:** 20 mensagens por dia de São Paulo, sem contar os alarmes. Acima dela, a
  mensagem não sai: a mão segue aberta na tela do escritório e vence com o plano dela.
- **O fusível:** mais de 6 mensagens saindo em 10 minutos, de qualquer tipo, ou mais de 30 chegando
  do usuário (seria um robô respondendo por ele) abrem o fusível. A central para de mandar, manda
  **um** alarme e só volta com o `/religar`, que zera as contas da janela. Aberto, ele segue aberto
  depois de uma subida: o livro da linha guarda a hora em que abriu.
- **A linha quieta** (o `/quieto`): até a hora que o usuário pediu, as mãos esperam; os alarmes e
  as respostas aos comandos passam.
- **As tentativas:** uma falha espera (o que a linha pediu, ou 5, 10 s) e tenta de novo, no máximo
  três vezes ao todo; depois, a mensagem falhou.
- **Quem é ouvido:** só a conversa pareada, e nunca um bot.
"""

from collections import Counter, deque
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone, tzinfo
from typing import Literal

from campsverso_ports import OutgoingKind, OutgoingRow, PhoneUpdate

# O relógio do usuário, sem horário de verão desde 2019, como o do escritório.
SAO_PAULO = timezone(timedelta(hours=-3), "America/Sao_Paulo")

type Verdict = Literal["send", "wait", "drop"]
type Reason = Literal["ok", "hours", "quiet", "fuse", "quota", "attempts", "retry"]
type Side = Literal["out", "in"]


@dataclass(frozen=True, slots=True)
class LineRules:
    daily: int = 20  # mensagens por dia, sem os alarmes
    out_burst: int = 6  # mais do que isto saindo na janela abre o fusível
    in_burst: int = 30  # mais do que isto chegando na janela abre o fusível
    window: timedelta = timedelta(minutes=10)
    opens: time = time(8, 0)
    closes: time = time(22, 0)
    attempts: int = 3
    backoff: timedelta = timedelta(seconds=5)  # a espera da primeira falha; dobra a cada uma
    zone: tzinfo = SAO_PAULO
    # Sem rede (o plano do M32, §3): a mensagem espera a rede voltar, com a espera dobrando até
    # `offline_cap`, e só é largada depois de `offline_keep` sem conseguir.
    offline_cap: timedelta = timedelta(minutes=5)
    offline_keep: timedelta = timedelta(hours=24)


@dataclass(frozen=True, slots=True)
class Fuse:
    """O fusível que acabou de abrir: de que lado, quantas mensagens na janela e quando."""

    side: Side
    count: int
    at: datetime
    minutes: int

    def alarm(self) -> str:
        moving = "saindo" if self.side == "out" else "chegando"
        return (
            f"Fusível aberto: {self.count} mensagens {moving} em {self.minutes} min. "
            "A linha fica parada até o /religar."
        )


@dataclass(frozen=True, slots=True)
class Decision:
    """O que fazer com uma mensagem: mandar, esperar (até `until`, se há hora certa) ou largar.
    `opened` é o fusível que esta decisão abriu: a central manda o alarme dele, uma vez."""

    verdict: Verdict
    reason: Reason
    until: datetime | None = None
    opened: Fuse | None = None


def _aware(at: datetime) -> datetime:
    if at.tzinfo is None:
        raise ValueError("a linha só conta horas com fuso")
    return at


def in_hours(now: datetime, rules: LineRules) -> bool:
    """A hora está dentro do horário das mãos (a abertura conta; o fechamento, não)."""
    local = _aware(now).astimezone(rules.zone).time()
    return rules.opens <= local < rules.closes


def next_open(now: datetime, rules: LineRules) -> datetime:
    """A próxima abertura da linha, depois de `now`: a de hoje, se ainda não chegou, ou a de
    amanhã."""
    local = _aware(now).astimezone(rules.zone)
    today = local.replace(hour=rules.opens.hour, minute=rules.opens.minute, second=0, microsecond=0)
    return today if local < today else today + timedelta(days=1)


def from_user(update: PhoneUpdate, paired: int | None) -> bool:
    """O update é do usuário: da conversa pareada, e não de um bot. O resto é registrado e
    ignorado."""
    return paired is not None and update.chat_id == paired and not update.from_bot


class Line:
    """As contas da linha: o que saiu e o que chegou na janela, o que saiu no dia e o fusível."""

    def __init__(
        self,
        rules: LineRules | None = None,
        *,
        blown: datetime | None = None,
        quiet: datetime | None = None,
    ) -> None:
        self.rules = rules or LineRules()
        self._out: deque[datetime] = deque()
        self._in: deque[datetime] = deque()
        self._days: Counter[date] = Counter()
        self._blown = blown
        self._quiet = quiet

    @classmethod
    def restored(
        cls,
        rules: LineRules,
        sent: Iterable[OutgoingRow],
        *,
        blown: datetime | None = None,
        quiet: datetime | None = None,
    ) -> Line:
        """As contas de volta depois de uma subida, do que o livro diz que saiu no último dia."""
        line = cls(rules, blown=blown, quiet=quiet)
        done: list[tuple[datetime, OutgoingKind]] = [
            (row.sent_at, row.kind) for row in sent if row.sent_at is not None
        ]
        for at, kind in sorted(done, key=lambda pair: pair[0]):
            line.sent(kind, at)
        return line

    @property
    def blown(self) -> datetime | None:
        """Quando o fusível abriu, se está aberto."""
        return self._blown

    def quiet(self, now: datetime) -> datetime | None:
        """Até quando a linha fica quieta, se ainda está."""
        return self._quiet if self._quiet is not None and _aware(now) < self._quiet else None

    def hush(self, until: datetime | None) -> None:
        """O `/quieto`: as mãos esperam até `until`; nada (o `/quieto 0`) acaba o silêncio."""
        self._quiet = None if until is None else _aware(until)

    def _day(self, at: datetime) -> date:
        return _aware(at).astimezone(self.rules.zone).date()

    def _recent(self, times: deque[datetime], now: datetime) -> int:
        while times and times[0] <= now - self.rules.window:
            times.popleft()
        return len(times)

    def today(self, now: datetime) -> int:
        """Quantas mensagens da cota já saíram no dia de `now`."""
        return self._days[self._day(now)]

    def decide(self, kind: OutgoingKind, now: datetime) -> Decision:
        """Antes de mandar: a regra para a mensagem deste tipo, agora."""
        if self._blown is not None:
            return Decision("wait", "fuse")
        quiet = self.quiet(now)
        if kind == "hand" and quiet is not None:
            return Decision("wait", "quiet", quiet)
        if kind == "hand" and not in_hours(now, self.rules):
            return Decision("wait", "hours", next_open(now, self.rules))
        if kind != "alarm" and self.today(now) >= self.rules.daily:
            return Decision("drop", "quota")
        recent = self._recent(self._out, now)
        if recent >= self.rules.out_burst:
            self._blown = now
            fuse = Fuse("out", recent + 1, now, self._minutes())
            return Decision("wait", "fuse", opened=fuse)
        return Decision("send", "ok")

    def sent(self, kind: OutgoingKind, at: datetime) -> None:
        """Conta uma mensagem que saiu: na janela do fusível e, se não é alarme, na cota do dia."""
        self._out.append(_aware(at))
        if kind != "alarm":
            day = self._day(at)
            self._days[day] += 1
            for old in [d for d in self._days if d < day]:
                del self._days[old]

    def heard(self, now: datetime) -> Fuse | None:
        """Conta uma mensagem do usuário; acima do limite, abre o fusível de entrada."""
        self._in.append(_aware(now))
        recent = self._recent(self._in, now)
        if self._blown is None and recent > self.rules.in_burst:
            self._blown = now
            return Fuse("in", recent, now, self._minutes())
        return None

    def reset(self) -> None:
        """O `/religar`: fecha o fusível e zera as janelas. A cota do dia continua contada."""
        self._blown = None
        self._out.clear()
        self._in.clear()

    def retry(self, attempts: int, now: datetime, asked: float | None = None) -> Decision:
        """Depois da tentativa número `attempts` falhar: esperar e tentar de novo, ou largar."""
        if attempts >= self.rules.attempts:
            return Decision("drop", "attempts")
        wait = (
            timedelta(seconds=asked)
            if asked is not None
            else self.rules.backoff * 2 ** (attempts - 1)
        )
        return Decision("wait", "retry", _aware(now) + wait)

    def offline(self, tries: int, since: datetime, now: datetime) -> Decision:
        """Depois da tentativa sem rede número `tries`, a primeira em `since`: esperar a rede
        voltar, com a espera dobrando até o teto, ou largar depois de um dia inteiro."""
        if _aware(now) - _aware(since) >= self.rules.offline_keep:
            return Decision("drop", "attempts")
        wait = min(self.rules.backoff * 2 ** min(tries - 1, 16), self.rules.offline_cap)
        return Decision("wait", "retry", _aware(now) + wait)

    def _minutes(self) -> int:
        return int(self.rules.window.total_seconds() // 60)
