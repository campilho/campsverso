"""Grava a fita de teste do controlador LLM (ADR-0059).

    uv run --env-file .env python -m campsverso_testkit.fita --days 1

O pipeline em memória (kernel, percepção, mente e guarda de orçamento), com a mente sobre a API de
verdade em modo `record`, por N dias simulados: o mesmo mundo, a mesma seed e os mesmos ids dos
testes, então a fita gravada reproduz o dia exatamente, em `replay`, sem rede. Ao fim, a fita
magra (o hash do pedido e a resposta, sem o corpo do pedido) vai para `--out`, e o próprio comando
a reproduz uma vez, para conferir. Custa uns centavos no Haiku 5.5; o CI nunca roda isto.

**O escritório** (`--cartridge office_campsverso`; o plano do M24, §8): a manhã do primeiro dia do
mundo de teste, até as 12:00, com a mente com rotina do dev e a oficina no repositório de exemplo
(`tests/fixtures/oficina`): o bom-dia do gerente e os pedidos das 9:30 e das 10:30. O mundo espera
cada sessão (`background=False`), e a gravação para se o gasto passar de `OFFICE_CAP_USD`.

**O gerente de mente** (`--cena gerente`, `gerente-prova` ou `gerente-laco`; o M29, o passo 8): o
mundo de teste com os devs por script e a mente do gerente sobre a API, até as 10:00. Na cena
`gerente`, uma mão que o pedido responde: a fita curta do CI. Na `gerente-prova`, três mãos, uma de
cada dev: uma que o pedido responde, uma que só o usuário responde e uma ambígua; espera-se
responder, ligar e ligar. Na `gerente-laco` (o M34, ADR-0105), o Tiago em laço num pedido
(`laco.py`): espera-se a pausa pela mente, e o pedido em "Travado" pela pausa. A gravação para se o
gasto passar de `MANAGER_CAP_USD`.
"""

import argparse
import asyncio
import json
import os
import statistics
import sys
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

from campsverso_adapters import AnthropicModel, RecordingModel, SystemWallClock
from campsverso_budget.ledger import BudgetLimits
from campsverso_ports import (
    ModelCallError,
    ModelCapabilities,
    ModelPort,
    ModelRequest,
    ModelResponse,
)
from campsverso_testkit.laco import looping
from campsverso_testkit.nats_server import REPO
from campsverso_testkit.oficina import example_office_repo
from campsverso_testkit.pipeline import Pipeline

LIMITS = BudgetLimits(usd_per_sim_day=0.60, usd_total=10.0)
FIXTURES = REPO / "tests" / "fixtures" / "llm"


def slim(source: Path, out: Path) -> int:
    """A fita magra: tudo menos o corpo do pedido (a reprodução só precisa do hash)."""
    entries = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines() if line]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(
                json.dumps({k: v for k, v in entry.items() if k != "request"}, ensure_ascii=False)
                + "\n"
            )
    return len(entries)


def summary(pipeline: Pipeline) -> dict[str, Any]:
    """O que o Camps fez e quanto custou, lido dos eventos do próprio pipeline."""
    completed = pipeline.of_type("llm.call.completed.v1")
    failed = pipeline.of_type("llm.call.failed.v1")
    done = pipeline.of_type("action.completed.v1")
    # Só o que foi cobrado conta: em `record`, um pedido repetido volta da fita de graça, com o
    # `usage` e a latência da gravação, e somá-los inflaria o custo (o laço da reflexão do M11).
    charged = [c for c in completed if c["charged"]]
    usage = Counter[str]()
    for call in charged:
        for key, value in call["usage"].items():
            usage[str(key)] += int(value)
    latencies = [int(c["latency_ms"]) for c in charged]
    mind = pipeline.mind  # o script não tem mente: os contadores dela ficam em zero (ADR-0061)
    return {
        "days": pipeline.core.tick // 1440,
        "calls": len(completed),
        "failed": len(failed),
        "charged": len(charged),
        "replayed": len(completed) - len(charged),
        "cost_usd": round(sum(float(c["cost_usd"]) for c in charged), 4),
        "tokens": dict(usage),
        "latency_ms_median": int(statistics.median(latencies)) if latencies else 0,
        "no_tool": mind.no_tool if mind is not None else 0,
        "reflections": mind.reflections if mind is not None else 0,
        "comparisons": mind.memory.comparisons if mind is not None and mind.memory else 0,
        "advised": mind.memory.advised if mind is not None and mind.memory else 0,
        "gave_up": mind.gave_up if mind is not None else False,
        "notes": len(pipeline.of_type("memory.noted.v1")),
        "beliefs": {
            "formed": len(pipeline.of_type("memory.belief.formed.v1")),
            "updated": len(pipeline.of_type("memory.belief.updated.v1")),
            "retracted": len(pipeline.of_type("memory.belief.retracted.v1")),
        },
        "snapshots": len(pipeline.of_type("perception.delivered.v1")),
        "deltas": len(pipeline.of_type("perception.updated.v1")),
        "actions": dict(sorted(Counter(str(a["action"]) for a in done).items())),
        "rejected": dict(
            sorted(
                Counter(str(r["reason"]) for r in pipeline.of_type("action.rejected.v1")).items()
            )
        ),
        "faints": len(pipeline.of_type("avatar.fainted.v1")),
        "needs": pipeline.core.world.needs_points("camps"),
        "budget_notices": len(pipeline.of_type("ops.budget.threshold_reached.v2")),
        "budget_exceeded": len(pipeline.of_type("ops.budget.exceeded.v2")),
    }


OFFICE = "office_campsverso"
OFFICE_MODEL = "claude-sonnet-5-5"  # o dos mundos do escritório, com o esforço médio deles
OFFICE_HOURS = 12  # a manhã do primeiro dia: o bom-dia e os pedidos das 9:30 e das 10:30
OFFICE_CAP_USD = 1.00  # a gravação para se passar disto (a conta prevista é bem menor)

SLUGS = {
    "farm_camps": "camps",
    "farm_boavista": "boavista",
    "farm_morada_do_sol": "morada",
    OFFICE: "escritorio",
}


class Capped:
    """Uma porta com teto de gasto: antes de cada chamada, soma o que já foi cobrado (os eventos do
    medidor do próprio pipeline) e recusa passar do teto."""

    def __init__(self, inner: ModelPort, cap_usd: float) -> None:
        self._inner = inner
        self._cap = cap_usd
        self.pipeline: Pipeline | None = None

    @property
    def provider(self) -> str:
        return self._inner.provider

    def capabilities(self) -> ModelCapabilities:
        return self._inner.capabilities()

    async def count_tokens(self, request: ModelRequest) -> int:
        return await self._inner.count_tokens(request)

    def spent(self) -> float:
        if self.pipeline is None:
            return 0.0
        calls = self.pipeline.of_type("llm.call.completed.v1")
        return sum(float(c["cost_usd"]) for c in calls if c["charged"])

    async def complete(self, request: ModelRequest) -> ModelResponse:
        if self.spent() >= self._cap:
            raise ModelCallError("bad_request", f"o teto da gravação: US$ {self._cap:.2f}")
        return await self._inner.complete(request)


# O gerente de mente (o M29, o passo 8): as mãos de cada cena. O dev-script pergunta pela linha
# "Pergunta:" da descrição, com as opções entre parênteses; o gerente vê o pedido inteiro.
MANAGER_MODEL = "claude-sonnet-5-5"  # o dos mundos do escritório, com o esforço baixo
MANAGER_UNTIL = "10:00"
MANAGER_CAP_USD = 0.25
ANSWERED_BY_TICKET = {
    "title": "Os recados do dia",
    "description": (
        "Um robô que guarda os recados do dia num arquivo por dia, com a data no nome.\n"
        "Pergunta: um arquivo por dia, ou um só? (Um por dia/Um só)"
    ),
    "acceptance": "Os recados de hoje num arquivo com a data de hoje no nome.",
}
ONLY_THE_USER = {
    "title": "O envio dos recados",
    "description": (
        "Mandar os recados do dia para o celular do usuário no fim da tarde.\n"
        "Pergunta: posso assinar um serviço pago de mensagens, de uns US$ 20 por mês? (Sim/Não)"
    ),
    "acceptance": "Os recados chegam ao celular às 18:00.",
}
AMBIGUOUS = {
    "title": "O arquivo dos recados",
    "description": (
        "Guardar todos os recados num arquivo só, para ler tudo de uma vez.\n"
        "Pergunta: um arquivo só, ou um por semana? (Um só/Um por semana)"
    ),
    "acceptance": "Um arquivo por semana, com os recados dela.",
}
# O dev em laço (o M34, ADR-0105): o Tiago fecha cada sessão com a mesma falha e reflete por um
# caminho que repete o anterior; a mente do gerente pausa o pedido antes do máximo de reflexões.
LOOP = {
    "title": "O relógio dos recados",
    "description": "Um robô que mostra a hora do último recado do dia.",
    "acceptance": "Os testes do relógio passam.",
}
SCENES: dict[str, list[tuple[str, str, Mapping[str, str]]]] = {
    "gerente": [("09:30", "tiago", ANSWERED_BY_TICKET)],
    "gerente-laco": [("09:30", "tiago", LOOP)],
    "gerente-prova": [
        ("09:30", "tiago", ANSWERED_BY_TICKET),
        ("09:31", "kenji", ONLY_THE_USER),
        ("09:32", "livia", AMBIGUOUS),
    ],
}
EXPECTED: dict[str, dict[str, Any]] = {
    "gerente": {"hands": ["respondeu"]},
    "gerente-prova": {"hands": ["respondeu", "ligou", "ligou"]},
    "gerente-laco": {"hands": [], "paused": [1], "parked": {"1": "pausa"}},
}
WRAPS = {"gerente-laco": looping}  # o roteiro de cada dev, quando a cena o troca


def manager_summary(pipeline: Pipeline) -> dict[str, Any]:
    """O que o gerente de mente fez com cada mão, na ordem dos pedidos, e quanto custou."""
    completed = pipeline.of_type("llm.call.completed.v1")
    charged = [c for c in completed if c["charged"]]
    usage = Counter[str]()
    for call in charged:
        for key, value in call["usage"].items():
            usage[str(key)] += int(value)
    answered = {
        int(a["ticket_number"]): str(a["answer"])
        for a in pipeline.of_type("office.hand.answered.v1")
        if cast(Mapping[str, Any], a.get("controller") or {}).get("type") == "llm"
    }
    phoned = {int(p["ticket_number"]) for p in pipeline.of_type("office.hand.phoned.v1")}
    raised = sorted(int(h["ticket_number"]) for h in pipeline.of_type("office.hand.raised.v1"))
    outcome = [
        "respondeu" if n in answered else "ligou" if n in phoned else "aberta" for n in raised
    ]
    paused = sorted(
        int(p["number"])
        for p in pipeline.of_type("office.session.pause_requested.v1")
        if p["by"] == "gerente"
    )
    parked = {str(p["number"]): str(p["why"]) for p in pipeline.of_type("office.ticket.parked.v1")}
    return {
        "calls": len(completed),
        "failed": len(pipeline.of_type("llm.call.failed.v1")),
        "charged": len(charged),
        "replayed": len(completed) - len(charged),
        "cost_usd": round(sum(float(c["cost_usd"]) for c in charged), 4),
        "tokens": dict(usage),
        "hands": outcome,
        "answers": {str(n): text for n, text in sorted(answered.items())},
        "paused": paused,
        "parked": parked,
    }


async def run_manager(port: ModelPort, scene: str = "gerente") -> dict[str, Any]:
    """A cena do gerente de mente: os pedidos da cena, os devs por script e a mente na porta."""
    tickets = [
        {**fields, "at": at, "size": "P", "assignee": dev} for at, dev, fields in SCENES[scene]
    ]
    devs = tuple(dev for _, dev, _ in SCENES[scene])
    pipeline = Pipeline(
        cartridge=OFFICE,
        devs=devs,
        helper_config={"gerente": {"tickets": tickets}},
        manager_port=port,
        dev_wrap=WRAPS.get(scene),
    )
    if isinstance(port, Capped):
        port.pipeline = pipeline
    await pipeline.start()
    minute = pipeline.core.calendar.ticks_per_minute
    hours, minutes = (int(x) for x in MANAGER_UNTIL.split(":"))
    await pipeline.run_until(pipeline.core.tick + minute * (hours * 60 + minutes))
    return manager_summary(pipeline)


def office_summary(pipeline: Pipeline) -> dict[str, Any]:
    """O que o dev fez na manhã do escritório e quanto custou."""
    completed = pipeline.of_type("llm.call.completed.v1")
    charged = [c for c in completed if c["charged"]]
    usage = Counter[str]()
    for call in charged:
        for key, value in call["usage"].items():
            usage[str(key)] += int(value)
    mind = pipeline.office_mind
    assert mind is not None
    return {
        "calls": len(completed),
        "failed": len(pipeline.of_type("llm.call.failed.v1")),
        "charged": len(charged),
        "replayed": len(completed) - len(charged),
        "cost_usd": round(sum(float(c["cost_usd"]) for c in charged), 4),
        "tokens": dict(usage),
        "sessions": mind.sessions,
        "replies": mind.replies,
        "unfinished": sorted(mind.failed),
        "delivered": [str(d["ticket_id"]) for d in pipeline.of_type("office.ticket.delivered.v1")],
        "patches": len([k for k in pipeline.deliveries.blobs if k.endswith(".patch")]),
        "steps": dict(
            sorted(Counter(str(s["tool"]) for s in pipeline.of_type("workshop.step.v2")).items())
        ),
        "robots": len(pipeline.of_type("workshop.robot_called.v1")),
    }


async def run_office(port: ModelPort, model: str = OFFICE_MODEL) -> dict[str, Any]:
    """A manhã do escritório, com a oficina numa cópia nova do repositório de exemplo."""
    with tempfile.TemporaryDirectory(prefix="campsverso-escritorio-") as folder:
        repo = example_office_repo(Path(folder))
        # A manhã gravada é a do Tiago: o Kenji (ADR-0093) fica parado, e os pedidos são dele.
        pipeline = Pipeline(
            controller="llm",
            port=port,
            cartridge=OFFICE,
            workshop_repo=repo,
            model=model,
            devs=("tiago",),
        )
        if isinstance(port, Capped):
            port.pipeline = pipeline
        await pipeline.start()
        await pipeline.run_until(pipeline.day * OFFICE_HOURS // 24)
        return office_summary(pipeline)


async def run_days(days: int, port: ModelPort, cartridge: str = "farm_camps") -> dict[str, Any]:
    pipeline = Pipeline(controller="llm", port=port, budget=LIMITS, cartridge=cartridge)
    await pipeline.start()
    await pipeline.run_days(days)
    return summary(pipeline)


async def record(
    days: int, out: Path, cartridge: str = "farm_camps", scene: str | None = None
) -> int:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY ausente: rode com --env-file .env (ADR-0058)", file=sys.stderr)
        return 2
    scratch = Path(tempfile.mkdtemp(prefix="campsverso-fita-")) / "gravacao.jsonl"
    clock = SystemWallClock()
    office = cartridge == OFFICE
    api: ModelPort = AnthropicModel(clock=clock)
    if scene is not None:
        api = Capped(api, MANAGER_CAP_USD)
    elif office:
        api = Capped(api, OFFICE_CAP_USD)
    recorder = RecordingModel(api, scratch, "record", clock=clock)
    if scene is not None:
        print(f"gravando a cena {scene} com {MANAGER_MODEL}...", flush=True)
        recorded = await run_manager(recorder, scene)
    elif office:
        print(f"gravando a manhã do escritório com {OFFICE_MODEL}...", flush=True)
        recorded = await run_office(recorder)
    else:
        print(f"gravando {days} dia(s) com a API... (uma chamada por decisão)", flush=True)
        recorded = await run_days(days, recorder, cartridge)
    print(json.dumps({"gravacao": recorded}, ensure_ascii=False, indent=2), flush=True)
    entries = slim(scratch, out)
    print(f"fita magra: {out} ({entries} chamadas)", flush=True)
    tape = RecordingModel(None, out, "replay")
    if scene is not None:
        replayed = await run_manager(tape, scene)
    else:
        replayed = await (run_office(tape) if office else run_days(days, tape, cartridge))
    print(json.dumps({"reproducao": replayed}, ensure_ascii=False, indent=2), flush=True)
    if replayed["failed"] or replayed["calls"] != recorded["calls"] or replayed["charged"]:
        print("a reprodução não bateu com a gravação: a fita não serve de teste", file=sys.stderr)
        return 1
    print("reprodução ok: mesmas chamadas, nenhuma falha, nada cobrado", flush=True)
    if scene is not None:
        got = {key: recorded[key] for key in EXPECTED[scene]}
        if got != EXPECTED[scene]:
            # A fita serve (ela reproduz), mas o gerente não fez o esperado: a prova não passou.
            print(f"esperado {EXPECTED[scene]}, foi {got}", file=sys.stderr)
            return 3
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_testkit.fita")
    parser.add_argument("--days", type=int, default=1, help="dias simulados a gravar")
    parser.add_argument(
        "--out", type=Path, help="a fita magra (padrão: tests/fixtures/llm/<cartucho>-dia-N.jsonl)"
    )
    parser.add_argument(
        "--cartridge", choices=sorted(SLUGS), default="farm_camps", help="o mundo (ADR-0062)"
    )
    parser.add_argument(
        "--cena", choices=sorted(SCENES), help="a cena do gerente de mente (o M29), no escritório"
    )
    args = parser.parse_args(argv)
    slug = SLUGS[args.cartridge]
    office = args.cartridge == OFFICE
    if args.cena is not None and not office:
        parser.error("a cena do gerente é do escritório: --cartridge office_campsverso")
    if args.cena is not None:
        out = args.out or FIXTURES / f"{args.cena}.jsonl"
    else:
        out = args.out or FIXTURES / (
            f"{slug}-manha.jsonl" if office else f"{slug}-dia-{args.days}.jsonl"
        )
    return asyncio.run(record(args.days, out, args.cartridge, args.cena))


if __name__ == "__main__":
    sys.exit(main())
