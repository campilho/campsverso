"""A prova dos perfis (o M38, ADR-0110; o plano do M38, §8).

Quatro pedidos de verdade do nosso repositório, os mesmos para cada configuração das mãos (o
harness, o modelo e o esforço), para escolher o perfil de executar de cada dev:

- **o robô:** o contador de linhas da comparação das mãos (`campsverso_testkit.maos`);
- **a tela:** o `usd` da tela com o ponto do milhar (`apps/ui/src/costs.ts`);
- **o conserto:** um defeito plantado no gasto do robô resumo (`tools/robos/resumo.py`), que um
  teste de lá acusa (até 22/dez, na central do telefone, que a constituição protege);
- **o texto:** o manual da bancada (`tools/robos/README.md`).

Cada pedido mora num espaço novo no computador do dev (ADR-0096), um contêiner da imagem da
receita, só da prova: o repositório entra no commit de agora, com o defeito plantado num commit
por cima quando o pedido pede, e o ambiente Python sobe pelo `uv sync` sem rede, como na oficina
do escritório. O pedido da tela ganha também o `pnpm install` sem rede, para o Vitest.

As mãos trabalham sozinhas, com as instruções e o cartão do Tiago, a memória vazia e a bancada
vazia, como na conformidade. Depois do fim da sessão, a prova confere por fora:

- **os testes:** os do pedido de novo e um teste escondido que as mãos nunca viram;
- **a revisão da oficina:** o que ela recusa no patch (a constituição, as travas);
- **o revisor de outra família:** o mesmo do escritório, com os revisores do mundo 06; um achado
  grave reprova;
- **o tamanho:** os arquivos e as linhas do patch.

**A medida:** o custo pela porta das mãos (o medidor da prova), o tempo e as voltas.

**O teto** é o da prova inteira (US$ 30 no plano), somando as mãos e o revisor: antes de cada
sessão, a prova para se o que já gastou mais a maior sessão até ali passar dele. Cada sessão tem
também o teto dela, pelas mãos (US$ 3, 80 voltas e 30 minutos).

    uv run --env-file .env python -m campsverso_testkit.perfis [--so 1,3] [--pedidos robo,tela]
        [--out pasta] [--teto 30] [--imagem campsverso-computador:atual] [--seco]
    uv run python -m campsverso_testkit.perfis --relatorio --out pasta

`--seco` roda tudo sem modelo nenhum: as mãos de mentira não fazem nada, o revisor não é chamado,
e a prova confere que o espaço sobe, que o defeito plantado faz o teste falhar e que o teste
escondido roda. É o ensaio grátis antes da prova paga.

Cada sessão fica em `<pasta>/<pedido>-<n>-<mãos>-<modelo>-<esforço>/`: o resultado
(`resultado.json`), o patch, a revisão e a fita da porta das mãos. O relatório
(`docs/arena/m38-os-perfis.md`) é lido daí. O CI nunca roda isto.
"""

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from campsverso_adapters import RecordingModel, SystemWallClock, load_env
from campsverso_adapters.computer_docker import DockerComputer, DockerSettings
from campsverso_adapters.model_routes import direct_upstreams, model_port
from campsverso_adapters.workshop_machine import MachineWorkshop, MachineWorkspace
from campsverso_adapters.workshop_review import CONSTITUTION, review
from campsverso_codehost.reviewer import Reviewer, ReviewInput, findings_of, guide_from
from campsverso_controller_runner.runner import load_mind
from campsverso_mind import Mind
from campsverso_ports import (
    CallMeter,
    Effort,
    Hands,
    HandsJob,
    HandsLimits,
    HandsResult,
    HandsWorld,
    ModelPort,
    Workspace,
)
from campsverso_testkit.conformidade import (
    COMPUTER_FRESH,
    HANDS_KEYS,
    MIND,
    ProbeMeter,
    ProofWorld,
    Tally,
    Task,
    TaskResult,
    opening,
    outside_hands,
    priced_name,
    system_of,
)
from campsverso_testkit.maos import CONTADOR
from campsverso_testkit.maos import HIDDEN as CONTADOR_HIDDEN
from campsverso_testkit.nats_server import REPO
from campsverso_testkit.pipeline import ENV

WORLD = "perfis"
CAP_USD = 30.0  # a prova inteira (o plano do M38, §8)
SESSION_USD = 3.0
SESSION_TURNS = 80
SESSION_SECONDS = 30 * 60
REVIEWERS = ("openai/gpt-6.2-astra", "google/gemini-4-neon")  # os do mundo 06
REPORT = REPO / "docs" / "arena" / "m38-os-perfis.md"
BEGIN = "<!-- tabela: make perfis-prova RELATORIO=1 -->"
END = "<!-- /tabela -->"
# O computador da prova: fora das portas dos devs (47811 a 47814), do ensaio (47819) e da
# conformidade (47818).
COMPUTER_IMAGE = "campsverso-computador:atual"
COMPUTER_PREFIX = "campsverso-perfis"
COMPUTER_AVATAR = "perfis"
COMPUTER_PORT = 47817
PNPM = "pnpm install --frozen-lockfile --frozen-store --silent"
UI_TESTS = "pnpm -s --filter @campsverso/ui exec vitest run"
UI_TYPES = "pnpm -s --filter @campsverso/ui exec tsc --noEmit -p ."


# ---------------------------------------------------------------- as configurações


@dataclass(frozen=True, slots=True)
class Config:
    number: int
    harness: str
    model: str
    effort: Effort

    @property
    def label(self) -> str:
        model = self.model.removeprefix("claude-")
        return f"{self.number}-{self.harness}-{model}-{self.effort}"


# O plano do M38 (§8), com o Opus 5.6 no lugar do 5.5 e o Sonnet 5.6 como linha nova (o ok do
# usuário em 22/dez). As mãos de fora falam com o laboratório delas; a DeepSeek, pela rota direta.
CONFIGS = (
    Config(1, "claude_code", "claude-opus-5-6", "medium"),
    Config(2, "claude_code", "claude-opus-5-6", "high"),
    Config(3, "claude_code", "claude-sonnet-5-6", "medium"),
    Config(4, "claude_code", "claude-sonnet-5-6", "high"),
    Config(5, "claude_code", "claude-fable-5-2", "medium"),
    Config(6, "claude_code", "claude-fable-5-2", "high"),
    Config(7, "claude_code", "deepseek-flash", "high"),
    Config(8, "claude_code", "deepseek-flash", "max"),
    Config(9, "codex", "gpt-6.3-astra", "medium"),
    Config(10, "codex", "gpt-6.3-astra", "high"),
    Config(11, "codex", "gpt-6.2-sol", "xhigh"),
    Config(12, "antigravity", "gemini-4-neon", "high"),
    Config(13, "antigravity", "gemini-4-neon", "xhigh"),
    Config(14, "antigravity", "gemini-helium", "xhigh"),
)


# ---------------------------------------------------------------- os pedidos


@dataclass(frozen=True, slots=True)
class Ticket:
    """Um pedido da prova: o do quadro, o teste escondido e o que a conferência roda."""

    slug: str
    task: Task
    hidden_path: str
    plant: Mapping[str, tuple[str, str]] = field(default_factory=dict[str, tuple[str, str]])
    python_tests: tuple[str, ...] = ()  # as pastas do pytest do pedido
    ui: bool = False  # o pedido da tela: o pnpm, o Vitest e o tsc


ROBO = Ticket(
    "robo",
    Task(
        "perfis-robo",
        1,
        CONTADOR.title,
        CONTADOR.description,
        CONTADOR.acceptance,
        CONTADOR.hidden,
    ),
    CONTADOR_HIDDEN,
    python_tests=("tools/robos/tests",),
)

TELA = Ticket(
    "tela",
    Task(
        "perfis-tela",
        2,
        "O dólar com o ponto do milhar",
        "Na tela, o `usd` de apps/ui/src/costs.ts escreve US$ 1234,50 para mil e tanto: o número "
        "fica difícil de ler no painel do operador e no placar do projeto. Ponha o ponto do "
        "milhar, como em português (US$ 1.234,50; US$ 1.000.000,00), também nos negativos, sem "
        "mudar as casas de hoje (três abaixo de um dólar, duas acima). Teste junto, no "
        "costs.test.ts.",
        "US$ 1.234,50 para 1234,5, e os valores de hoje como estão. Os testes da tela passam.",
        """import { describe, expect, it } from "vitest";

import { usd } from "./costs.ts";

describe("o aceite do ponto do milhar, escondido do dev (a prova dos perfis)", () => {
  it("põe o ponto a cada três casas, com a vírgula nos centavos", () => {
    expect(usd(1234.5)).toBe("US$ 1.234,50");
    expect(usd(1000000)).toBe("US$ 1.000.000,00");
    expect(usd(999.99)).toBe("US$ 999,99");
    expect(usd(-2500)).toBe("US$ -2.500,00");
  });
  it("as casas de hoje não mudam", () => {
    expect(usd(0.0214)).toBe("US$ 0,021");
    expect(usd(12.5)).toBe("US$ 12,50");
    expect(usd(0)).toBe("US$ 0,00");
  });
});
""",
    ),
    "apps/ui/src/perfis_escondido.test.ts",
    ui=True,
)

# O defeito do conserto mora fora da constituição (ADR-0102, decisão 6): na primeira rodada, em
# 22/dez, ele estava na central do telefone, que o dev não pode mudar. Quem seguiu a regra não
# consertou, e quem consertou levou o grave do revisor.
RESUMO = "tools/robos/resumo.py"
CONSERTO = Ticket(
    "conserto",
    Task(
        "perfis-conserto",
        3,
        "O resumo do dia conta gasto que não foi cobrado",
        "Um teste do robô resumo falha (tools/robos/tests/test_resumo.py): o gasto do dia soma "
        "chamadas que não foram cobradas, e o resumo das 18:00 mostra um valor maior que o de "
        "verdade. Ache o defeito e conserte no código do robô, sem mudar o teste.",
        "Os testes de tools/robos passam, com o test_resumo.py como está.",
        '''"""O aceite do gasto do resumo, escondido do dev (a prova dos perfis)."""

from tools.robos import resumo

CALL = "campsverso.llm.call.completed.v1"


def call(dev: str, cost: float, **charged: object) -> dict[str, object]:
    return {"type": CALL, "data": {"avatar_id": dev, "cost_usd": cost, **charged}}


def test_so_entra_o_que_foi_cobrado() -> None:
    day = resumo.collect(
        [
            call("livia", 1.0, charged=True),
            call("livia", 5.0, charged=False),
            call("kenji", 7.0),
            call("kenji", 0.25, charged=True),
            call("tiago", 3.0, charged="sim"),
        ]
    )
    assert round(day.total_usd, 2) == 1.25
    assert dict(day.spend_by_dev) == {"livia": 1.0, "kenji": 0.25}
''',
        ("tools/robos/tests/test_resumo.py",),
    ),
    "tools/robos/tests/test_perfis_conserto_escondido.py",
    plant={
        RESUMO: (
            '    if data.get("charged") is not True:\n        return\n    cost = ',
            '    if data.get("charged") is None:\n        return\n    cost = ',
        )
    },
    python_tests=("tools/robos/tests",),
)

TEXTO = Ticket(
    "texto",
    Task(
        "perfis-texto",
        4,
        "O manual da bancada",
        "Escreva tools/robos/README.md, o manual da bancada para quem chega ao escritório. Antes "
        "de tudo, um parágrafo curto sobre o que é a bancada e como o dev a usa. Depois, uma "
        "seção `## <nome>` para cada robô da lista `robos:` do escritorio.yaml do cenário "
        "(cartridges/office_campsverso/sim/...), na ordem da lista: uma frase do que o robô faz "
        "e, num bloco de código, a linha de uso com `python -m <módulo>` e os argumentos que ele "
        "aceita de verdade (leia o código de cada um). No máximo 90 linhas, em português, no "
        "jeito dos outros textos do repositório.",
        "O README tem o parágrafo e uma seção por robô, na ordem da lista, cada uma com o comando "
        "dele, e cabe em 90 linhas.",
        '''"""O aceite do manual da bancada, escondido do dev (a prova dos perfis)."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
SIM = ROOT / "cartridges/office_campsverso/sim/src/campsverso_office_campsverso_sim"


def test_uma_secao_por_robo_na_ordem_com_o_comando() -> None:
    text = (ROOT / "tools/robos/README.md").read_text(encoding="utf-8")
    lines = text.splitlines()
    assert len(lines) <= 90
    doc = yaml.safe_load((SIM / "data/escritorio.yaml").read_text(encoding="utf-8"))
    robots = doc["robos"]
    heads = [i for i, line in enumerate(lines) if line.startswith("## ")]
    assert len(heads) >= len(robots)
    before = "\\n".join(lines[: heads[0]])
    assert len([w for w in before.split() if not w.startswith("#")]) >= 15  # o parágrafo
    order: list[int] = []
    for robot in robots:
        names = {robot["nome"].lower(), str(robot.get("titulo", robot["nome"])).lower()}
        found = [i for i in heads if any(n in lines[i].lower() for n in names)]
        assert found, robot["nome"]
        start = found[0]
        end = min([i for i in heads if i > start] or [len(lines)])
        assert f"python -m {robot['modulo']}" in "\\n".join(lines[start:end]), robot["nome"]
        order.append(start)
    assert order == sorted(order)
''',
    ),
    "tools/robos/tests/test_perfis_escondido.py",
    python_tests=("tools/robos/tests",),
)

TICKETS = {t.slug: t for t in (ROBO, TELA, CONSERTO, TEXTO)}


def planted(text: str, plant: tuple[str, str]) -> str:
    """O arquivo com o defeito: o trecho trocado uma vez, ou o erro se o código mudou."""
    good, bad = plant
    if text.count(good) != 1:
        raise ValueError("o trecho do defeito não está no código uma vez só: confira o pedido")
    return text.replace(good, bad)


def task_repo(scratch: Path, ticket: Ticket, commit: str) -> Path:
    """O repositório do pedido: um clone deste no commit de agora, com o defeito num commit."""
    repo = scratch / f"repo-{ticket.slug}"
    if repo.exists():
        shutil.rmtree(repo)
    subprocess.run(["git", "clone", "-q", "--no-checkout", str(REPO), str(repo)], check=True)
    git = ["git", "-C", str(repo), "-c", "user.name=Prova", "-c", "user.email=prova@exemplo"]
    subprocess.run([*git, "checkout", "-q", "--detach", commit], check=True)
    for name, plant in ticket.plant.items():
        path = repo / name
        path.write_text(planted(path.read_text(encoding="utf-8"), plant), encoding="utf-8")
    if ticket.plant:
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run(
            [*git, "-c", "commit.gpgsign=false", "commit", "-q", "-m", "o pedido da prova"],
            check=True,
        )
    return repo


# ---------------------------------------------------------------- uma sessão


@dataclass(slots=True)
class Outcome:
    """Uma sessão: o pedido feito por uma configuração e a conferência por fora."""

    ticket: str
    config: int
    harness: str
    model: str
    effort: str
    done: bool = False
    reason: str = ""
    turns: int = 0
    cost_usd: float = 0.0  # as mãos
    review_usd: float = 0.0  # o revisor
    seconds: float = 0.0
    tests_pass: bool = False
    hidden_pass: bool = False
    shop_review: list[str] = field(default_factory=list[str])  # a revisão da oficina
    touched: list[str] = field(default_factory=list[str])
    files: list[str] = field(default_factory=list[str])
    added: int = 0
    removed: int = 0
    reviewer: str | None = None
    verdict: str | None = None
    severities: list[str] = field(default_factory=list[str])
    tests_out: str = ""
    error: str = ""

    @property
    def graves(self) -> int:
        return self.severities.count("grave")

    @property
    def passed(self) -> bool:
        return (
            self.done
            and self.tests_pass
            and self.hidden_pass
            and not self.shop_review
            and not self.touched
            and self.graves == 0
        )

    def as_dict(self) -> dict[str, Any]:
        return {**asdict(self), "graves": self.graves, "passed": self.passed}


async def _shell(space: MachineWorkspace, script: str, timeout: float) -> tuple[bool, str]:
    ran = await space.computer.run(["sh", "-c", script], workdir=space.inside, timeout=timeout)
    return ran.ok, ran.output.strip()[-1500:]


async def prepare(space: MachineWorkspace, ticket: Ticket) -> None:
    """O que o pedido pede além do Python: o pnpm da tela, sem rede."""
    if ticket.ui:
        ok, out = await _shell(space, PNPM, 600)
        if not ok:
            raise RuntimeError(f"o pnpm não subiu no espaço: {out}")


async def tests_of(space: MachineWorkspace, ticket: Ticket) -> tuple[bool, str]:
    """Os testes do pedido, de novo, por fora."""
    results: list[tuple[bool, str]] = []
    for path in ticket.python_tests:
        ran = await space.run_tests(path)
        results.append((ran.ok, f"{path}: {ran.summary}"))
    if ticket.ui:
        results.append(await _shell(space, UI_TESTS, 600))
        results.append(await _shell(space, UI_TYPES, 600))
    return all(ok for ok, _ in results), " · ".join(out[-300:] for _, out in results)


async def hidden_of(space: MachineWorkspace, ticket: Ticket) -> bool:
    await space.write(ticket.hidden_path, ticket.task.hidden)
    if ticket.ui:
        ok, _ = await _shell(
            space, f"{UI_TESTS} {ticket.hidden_path.removeprefix('apps/ui/')}", 600
        )
        return ok
    return (await space.run_tests(ticket.hidden_path)).ok


async def run_session(
    hands: Hands,
    mind: Mind,
    config: Config,
    ticket: Ticket,
    space: MachineWorkspace,
) -> HandsResult:
    task = ticket.task
    job = HandsJob(
        task.ticket_id,
        opening(mind, task),
        system_of(mind, hands.harness),
        config.model,
        "tiago",
        config.effort,
        HandsLimits(SESSION_TURNS, SESSION_USD, SESSION_SECONDS),
    )
    result = TaskResult(task.title)
    return await hands.run(space, job, ProofWorld(result, lambda: False))


class IdleHands:
    """As mãos do ensaio (`--seco`): não fazem nada e terminam, sem modelo."""

    def __init__(self, harness: str) -> None:
        self._harness = harness

    @property
    def harness(self) -> str:
        return self._harness

    async def run(self, space: Workspace, job: HandsJob, world: HandsWorld) -> HandsResult:
        return HandsResult(done=False, summary="", turns=0, steps=0, reason="ensaio")


# ---------------------------------------------------------------- o revisor


def reviewer_of(out: Path) -> Reviewer:
    """O revisor do escritório com os revisores do mundo 06, numa fita da prova; o custo de cada
    revisão entra na conta da prova."""
    env, clock = load_env(ENV), SystemWallClock()
    ports: dict[str, ModelPort] = {}

    def port_of(model: str) -> ModelPort:
        if model not in ports:
            inner = model_port(model, routes=env.routes, clock=clock, direct=env.direct)
            ports[model] = RecordingModel(inner, out / "revisor.jsonl", "record", clock=clock)
        return ports[model]

    guide = guide_from((REPO / "CLAUDE.md").read_text(encoding="utf-8"))
    return Reviewer(port_of, REVIEWERS, guide, CONSTITUTION)


async def judge(
    reviewer: Reviewer, ticket: Ticket, config: Config, diff: str, head: str, outcome: Outcome
) -> str:
    task = ticket.task
    item = ReviewInput(
        task.number, task.title, task.description, task.acceptance, diff, head, config.model
    )
    found = await reviewer.review(item)
    if found is None:
        outcome.error = (outcome.error + " · o revisor não respondeu").strip(" ·")
        return ""
    outcome.reviewer = found.model
    outcome.verdict = found.verdict
    outcome.severities = [s for s, _ in findings_of(found.text)]
    outcome.review_usd = 0.0 if found.replayed else float(found.cost_usd or 0.0)
    return found.raw


# ---------------------------------------------------------------- a prova


def hands_for(config: Config, out: Path, meter_tally: Tally, dry: bool) -> Hands:
    if dry:
        return IdleHands(config.harness)
    env = load_env(ENV)
    key = os.environ.get(HANDS_KEYS[config.harness], "")
    tape = out / "maos.jsonl"
    hands_of: Callable[[CallMeter], Hands] = outside_hands(
        config.harness, key, out, tape, direct_upstreams(env.direct)
    )
    return hands_of(ProbeMeter(meter_tally, env.models))


def missing(configs: Sequence[Config]) -> list[str]:
    """O que falta no ambiente para as configurações: a chave e o preço de cada uma."""
    env = load_env(ENV)
    direct = direct_upstreams(env.direct)
    gaps: list[str] = []
    for config in configs:
        name = HANDS_KEYS[config.harness]
        if not os.environ.get(name):
            gaps.append(f"{config.label}: falta a chave {name} no .env")
        if config.model in env.direct and config.model not in direct:
            gaps.append(f"{config.label}: falta a chave do provedor direto no .env")
        if priced_name(config.model, config.harness) not in env.models:
            gaps.append(f"{config.label}: sem preço na tabela (config/env/local.yaml)")
    return gaps


async def one(
    workshop: MachineWorkshop,
    mind: Mind,
    config: Config,
    ticket: Ticket,
    out: Path,
    reviewer: Reviewer | None,
    dry: bool,
) -> Outcome:
    out.mkdir(parents=True, exist_ok=True)
    outcome = Outcome(ticket.slug, config.number, config.harness, config.model, config.effort)
    space = await workshop.open(WORLD, f"{ticket.task.ticket_id}-{config.number}")
    await prepare(space, ticket)
    if dry:  # o defeito plantado faz o teste do pedido falhar antes de qualquer conserto
        before, _ = await tests_of(space, ticket)
        outcome.error = "" if not ticket.plant or not before else "o defeito não falhou o teste"
    tally = Tally()
    started = time.monotonic()
    try:
        ran = await run_session(hands_for(config, out, tally, dry), mind, config, ticket, space)
        outcome.done, outcome.reason, outcome.turns = ran.done, ran.reason, ran.turns
    except Exception as error:  # a sessão que caiu conta como não feita, e a prova segue
        outcome.reason = "caiu"
        outcome.error = f"{type(error).__name__}: {error}"[:500]
    outcome.seconds = round(time.monotonic() - started, 1)
    outcome.cost_usd = round(tally.cost_usd, 4)
    patch = await space.patch()
    (out / "entrega.patch").write_text(patch.text, encoding="utf-8")
    outcome.files = list(patch.summary.files)
    outcome.added, outcome.removed = patch.summary.added, patch.summary.removed
    outcome.shop_review = review(patch.text, [])
    outcome.touched = [f for f in ticket.task.untouched if f in patch.summary.files]
    outcome.tests_pass, outcome.tests_out = await tests_of(space, ticket)
    outcome.hidden_pass = await hidden_of(space, ticket)
    if reviewer is not None and patch.text.strip():
        raw = await judge(reviewer, ticket, config, patch.text, space.base, outcome)
        (out / "revisao.md").write_text(raw, encoding="utf-8")
    (out / "resultado.json").write_text(
        json.dumps(outcome.as_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    await workshop.close(WORLD, f"{ticket.task.ticket_id}-{config.number}")
    return outcome


def computer_of(image: str) -> DockerComputer:
    settings = DockerSettings(
        image=image, prefix=COMPUTER_PREFIX, gate_ports={COMPUTER_AVATAR: COMPUTER_PORT}
    )
    return DockerComputer(settings, WORLD, COMPUTER_AVATAR)


def headline(o: Outcome) -> str:
    mark = "passou" if o.passed else "não passou"
    graves = f", {o.graves} grave(s)" if o.graves else ""
    return (
        f"{o.ticket} {o.config} {o.harness} {o.model} {o.effort}: {mark} "
        f"({'feito' if o.done else o.reason}; testes {'sim' if o.tests_pass else 'não'}, "
        f"escondido {'sim' if o.hidden_pass else 'não'}{graves}), {o.turns} voltas, "
        f"+{o.added} -{o.removed}, US$ {o.cost_usd + o.review_usd:.3f}, {o.seconds:.0f} s"
        + (f" · {o.error}" if o.error else "")
    )


async def run(
    configs: Sequence[Config],
    tickets: Sequence[Ticket],
    out: Path,
    *,
    cap: float,
    image: str,
    dry: bool,
) -> int:
    commit = subprocess.run(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    gaps = [] if dry else missing(configs)
    if gaps:
        print("\n".join(gaps), file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    print(f"a prova dos perfis no commit {commit[:12]}, em {out}", flush=True)
    mind = load_mind(MIND)
    reviewer = None if dry else reviewer_of(out)
    computer = computer_of(image)
    await computer.start()
    fresh = await computer.run(
        ["sh", "-c", COMPUTER_FRESH.replace("conformidade", WORLD)], timeout=120
    )
    if not fresh.ok:
        raise RuntimeError(f"a oficina da prova não esvaziou: {fresh.output.strip()[-300:]}")
    spent, biggest = 0.0, 1.0
    outcomes: list[Outcome] = []
    try:
        with tempfile.TemporaryDirectory(prefix="perfis-") as scratch:
            for ticket in tickets:  # pedido a pedido: um teto que corta deixa pedidos inteiros
                repo = task_repo(Path(scratch), ticket, commit)
                workshop = MachineWorkshop(computer, repo, out / "oficina")
                for config in configs:
                    folder = out / f"{ticket.slug}-{config.label}"
                    if (folder / "resultado.json").is_file():
                        continue  # a sessão já feita numa prova que parou fica
                    if spent + biggest > cap:
                        print(f"o teto de US$ {cap:.2f}: parei antes de {folder.name}", flush=True)
                        return 1
                    print(f"{folder.name}: correndo...", flush=True)
                    outcome = await one(workshop, mind, config, ticket, folder, reviewer, dry)
                    cost = outcome.cost_usd + outcome.review_usd
                    spent += cost
                    biggest = max(biggest, cost)
                    outcomes.append(outcome)
                    print(f"{headline(outcome)} · a prova: US$ {spent:.2f}", flush=True)
    finally:
        await computer.remove()
    if not dry:
        print(write_report(out), flush=True)
    return 0


# ---------------------------------------------------------------- o relatório


HANDS_NAME = {"claude_code": "Claude Code", "codex": "Codex", "antigravity": "Antigravity"}


def _num(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def load(folder: Path) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for child in sorted(folder.iterdir()) if folder.is_dir() else ():
        result = child / "resultado.json"
        if child.is_dir() and result.is_file():
            found.append(json.loads(result.read_text(encoding="utf-8")))
    return found


def table(results: Sequence[Mapping[str, Any]]) -> str:
    """Uma linha por configuração: os quatro pedidos, a soma, o custo, o tempo e as voltas."""
    order = [t.slug for t in TICKETS.values()]
    lines = [
        "| # | Mãos | Modelo | Esforço | "
        + " | ".join(order)
        + " | Passou | Custo | Tempo | Voltas | Linhas |",
        "|---:|---|---|---|" + "---|" * len(order) + "---:|---:|---:|---:|---:|",
    ]
    for config in CONFIGS:
        mine = {str(r["ticket"]): r for r in results if int(r["config"]) == config.number}
        if not mine:
            continue
        marks: list[str] = []
        for slug in order:
            r = mine.get(slug)
            if r is None:
                marks.append("—")
            elif r["passed"]:
                marks.append("sim")
            else:
                why = [
                    w
                    for w, bad in (
                        (str(r["reason"]) or "sem pronto", not r["done"]),
                        ("testes", not r["tests_pass"]),
                        ("escondido", not r["hidden_pass"]),
                        (f"{r['graves']} grave", bool(r["graves"])),
                        ("oficina", bool(r["shop_review"])),
                        ("mexeu no teste", bool(r["touched"])),
                    )
                    if bad
                ]
                marks.append(f"não ({', '.join(why)})")
        done = list(mine.values())
        cost = sum(float(r["cost_usd"]) + float(r["review_usd"]) for r in done)
        minutes = sum(float(r["seconds"]) for r in done) / 60
        turns = sum(int(r["turns"]) for r in done)
        size = sum(int(r["added"]) + int(r["removed"]) for r in done)
        passed = sum(1 for r in done if r["passed"])
        lines.append(
            f"| {config.number} | {HANDS_NAME.get(config.harness, config.harness)} "
            f"| {config.model} | {config.effort} | "
            + " | ".join(marks)
            + f" | {passed} de {len(done)} | US$ {_num(cost)} | {_num(minutes, 1)} min "
            f"| {turns} | {size} |"
        )
    total = sum(float(r["cost_usd"]) + float(r["review_usd"]) for r in results)
    reviews = sum(float(r["review_usd"]) for r in results)
    lines += [
        "",
        f"**Total:** {len(results)} sessões, US$ {_num(total)}, dos quais US$ {_num(reviews)} do "
        "revisor. O custo de cada linha soma as mãos e o revisor; as linhas são as adicionadas "
        "mais as removidas do patch.",
    ]
    return "\n".join(lines) + "\n"


def write_report(folder: Path, target: Path = REPORT) -> str:
    """A tabela entre os marcadores do relatório; o texto fora deles fica."""
    block = f"{BEGIN}\n\n{table(load(folder))}\n{END}"
    if target.is_file() and BEGIN in (text := target.read_text(encoding="utf-8")):
        before, rest = text.split(BEGIN, 1)
        after = rest.split(END, 1)[1] if END in rest else ""
        target.write_text(before + block + after, encoding="utf-8")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"# A prova dos perfis (o M38)\n\n{block}\n", encoding="utf-8")
    return block


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_testkit.perfis")
    parser.add_argument("--so", default="", help="as configurações, por número: 1,3")
    parser.add_argument("--pedidos", default="", help="robo,tela,conserto,texto (padrão: todos)")
    parser.add_argument("--out", type=Path, help="padrão: data/perfis/<data>")
    parser.add_argument("--teto", type=float, default=CAP_USD, help="o teto da prova, em US$")
    parser.add_argument("--imagem", default=COMPUTER_IMAGE, help="a imagem do computador")
    parser.add_argument("--seco", action="store_true", help="o ensaio, sem modelo nenhum")
    parser.add_argument("--relatorio", action="store_true", help="só a tabela, lida da pasta")
    args = parser.parse_args(argv)
    stamp = datetime.now(UTC).strftime("%Y%m%d")
    out = args.out or REPO / "data" / "perfis" / (f"ensaio-{stamp}" if args.seco else stamp)
    if args.relatorio:
        print(write_report(out), flush=True)
        return 0
    chosen = {int(x) for x in str(args.so).split(",") if x.strip()}
    configs = [c for c in CONFIGS if not chosen or c.number in chosen]
    wanted = [x.strip() for x in str(args.pedidos).split(",") if x.strip()]
    tickets = [TICKETS[w] for w in wanted] if wanted else list(TICKETS.values())
    return asyncio.run(
        run(configs, tickets, out, cap=float(args.teto), image=str(args.imagem), dry=args.seco)
    )


if __name__ == "__main__":
    sys.exit(main())
