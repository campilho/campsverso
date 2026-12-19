"""A prova do andar da decisão do gerente (o plano do M35, §5; ADR-0106, decisão 5).

    uv run --env-file .env python -m campsverso_tools.gerente provar [--model M] [--teto 5.0]
    uv run python -m campsverso_tools.gerente relatorio

Os oito casos ficam em `tests/fixtures/gerente/casos.yaml`: quatro entregas (uma com um defeito que
o revisor não viu, uma com metade do aceite e duas limpas), dois pedidos travados e dois planos que
vão ao telefone. Cada modelo decide cada caso uma vez, pela mesma mesa do escritório vivo
(`ProjectDesk`), com o mesmo pedido, pela porta de modelo e numa fita (`data/gerente/prova.jsonl`):
rodar de novo responde de graça. As decisões vão para `tests/fixtures/gerente/prova.json`, a fita
magra para `tests/fixtures/llm/gerente-decisao.jsonl`, que o CI reproduz, e `relatorio` escreve
`docs/arena/m35-a-decisao-do-gerente.md`.

**O gabarito** diz as ferramentas certas de cada caso e, quando o texto importa, o que ele precisa
citar. Passa o modelo que acerta os oito. Se o Fable falhar, o Opus 5.5 fica com o andar.
"""

import argparse
import asyncio
import json
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import yaml

from campsverso_adapters import (
    RecordingModel,
    SystemWallClock,
    load_env,
    model_port,
)
from campsverso_adapters.model_metered import cost_usd
from campsverso_controller_runner.manager_desk import Member, ProjectDesk, decision_system
from campsverso_controller_runner.runner import load_mind
from campsverso_ports import (
    Effort,
    ModelCapabilities,
    ModelPort,
    ModelRequest,
    ModelResponse,
)

REPO = Path(__file__).resolve().parents[4]
CASES = REPO / "tests" / "fixtures" / "gerente" / "casos.yaml"
RESULTS = REPO / "tests" / "fixtures" / "gerente" / "prova.json"
SLIM = REPO / "tests" / "fixtures" / "llm" / "gerente-decisao.jsonl"
TAPE = REPO / "data" / "gerente" / "prova.jsonl"
REPORT = REPO / "docs" / "arena" / "m35-a-decisao-do-gerente.md"
ENV = REPO / "config" / "env" / "local.yaml"
MODEL = "claude-fable-5-2"
EFFORT: Effort = "high"
MAX_TOKENS = 16384
GUESS_USD = 0.70  # o pior caso de uma chamada: o máximo de saída, mais a entrada
HEAD = "a" * 40
PROJECT = "projeto-painel"
BOARD = {"x": 4, "y": 2}
TEAM = {
    "kenji": Member("Kenji", ("programar",)),
    "livia": Member("Lívia", ("programar",)),
    "tiago": Member("Tiago", ("planejar", "programar")),
}


@dataclass(frozen=True)
class Case:
    name: str
    kind: str
    view: Mapping[str, Any]
    blobs: Mapping[str, bytes]
    tools: tuple[str, ...]
    must: tuple[str, ...]
    what: str


class Blobs:
    """O depósito das entregas, na memória."""

    def __init__(self, blobs: Mapping[str, bytes]) -> None:
        self._blobs = dict(blobs)

    def put(self, key: str, data: bytes) -> None:
        self._blobs[key] = data

    def get(self, key: str) -> bytes:
        return self._blobs[key]

    def delete(self, key: str) -> None:
        self._blobs.pop(key, None)


@dataclass
class Watched:
    """A porta por onde a mesa passa: guarda a última resposta, para o custo e o texto dela."""

    inner: ModelPort
    responses: list[ModelResponse] = field(default_factory=list[ModelResponse])

    @property
    def provider(self) -> str:
        return self.inner.provider

    def capabilities(self) -> ModelCapabilities:
        return self.inner.capabilities()

    async def count_tokens(self, request: ModelRequest) -> int:
        return await self.inner.count_tokens(request)

    async def complete(self, request: ModelRequest) -> ModelResponse:
        response = await self.inner.complete(request)
        self.responses.append(response)
        return response


def _entity(entity_id: str, kind: str, attributes: Mapping[str, Any]) -> dict[str, Any]:
    return {"entity_id": entity_id, "kind": kind, "attributes": dict(attributes)}


def _case(entry: Mapping[str, Any], project: Mapping[str, Any], folder: Path) -> Case:
    name, kind = str(entry["name"]), str(entry["kind"])
    plan = cast(Sequence[Mapping[str, Any]], entry.get("plan") or ())
    ref = f"prova/{name}.patch"
    about_ticket = cast(Mapping[str, Any], entry.get("ticket") or {})
    # O achado que travou o pedido é também o que o revisor deixou na última entrega.
    findings = entry.get("findings") or about_ticket.get("comentario")
    base: dict[str, Any] = {
        "estado": "entregue",
        "dono": "kenji",
        "projeto": PROJECT,
        "funcao": "programar",
        "tamanho": "P",
        "pr": 10,
        "pr_estado": "aberto",
        "pr_topo": HEAD,
        "pr_ci": "success",
        "revisao_topo": HEAD,
        "revisao_graves": int(entry.get("grave") or 0),
        "revisao_veredito": "devolver" if entry.get("grave") else "mesclar",
        "revisao_texto": findings,
    }
    blobs: dict[str, bytes] = {}
    owner = {**project, "estado": "em_andamento"}
    entities: list[dict[str, Any]] = []
    if plan:
        ticket = {**base, "numero": 1, "titulo": "O plano", "funcao": "planejar", "dono": "tiago"}
        owner |= {"estado": "planejando", "plano": len(plan)}
        for order, item in enumerate(plan, start=1):
            about = {"funcao": "programar", **item, "projeto": PROJECT, "ordem": order}
            entities.append(_entity(f"plano-001-{order:02d}", "plan_item", about))
    else:
        ticket = {**base, **about_ticket, "patch": ref}
        blobs[ref] = (folder / f"{name}.diff").read_bytes()
        about = {"summary": str(entry["summary"])}
        blobs[f"prova/{name}.json"] = json.dumps(about, ensure_ascii=False).encode()
    expect = cast(Mapping[str, Any], entry["expect"])
    view = {
        "self": {"entity_id": "gerente", "position": BOARD},
        "entities": [
            {"entity_id": "quadro", "kind": "board", "position": BOARD},
            _entity(PROJECT, "project", owner),
            _entity(f"pedido-{int(ticket['numero']):03d}", "ticket", ticket),
            *entities,
        ],
    }
    return Case(
        name=name,
        kind=kind,
        view=view,
        blobs=blobs,
        tools=tuple(str(t) for t in cast(Sequence[Any], expect["tools"])),
        must=tuple(str(m) for m in cast(Sequence[Any], expect.get("must") or ())),
        what=str(entry["what"]).strip(),
    )


def load_cases(path: Path = CASES) -> list[Case]:
    raw = cast(Mapping[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))
    project = cast(Mapping[str, Any], raw["project"])
    return [_case(c, project, path.parent) for c in cast(list[Mapping[str, Any]], raw["cases"])]


def load_notes(path: Path = CASES) -> list[str]:
    """A leitura à mão das decisões, que o relatório copia."""
    raw = cast(Mapping[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))
    return [str(n).strip() for n in cast(list[Any], raw.get("notes") or [])]


def desk_for(case: Case, port: ModelPort, model: str) -> ProjectDesk:
    """A mesa do escritório vivo, com o depósito do caso."""
    mind = load_mind("gerente_escritorio")
    return ProjectDesk(
        port,
        avatar_id="gerente",
        model=model,
        system=decision_system(mind),
        tools=mind.decision,
        team=TEAM,
        deliveries=Blobs(case.blobs),
        effort=EFFORT,
        max_tokens=MAX_TOKENS,
    )


async def decide(case: Case, port: ModelPort, model: str) -> dict[str, Any]:
    """Um caso pela mesa: a ferramenta, a proposta que sairia e se bateu com o gabarito."""
    watched = Watched(port)
    desk = desk_for(case, watched, model)
    proposal = await desk.step(case.view, rejected=False, money={})
    tool = desk.decided[0][2] if desk.decided else ""
    use = next((u for r in watched.responses for u in r.tool_uses()), None)
    said = json.dumps((use or {}).get("input") or {}, ensure_ascii=False)
    missing = [m for m in case.must if re.search(m, said, re.IGNORECASE) is None]
    return {
        "case": case.name,
        "model": model,
        "tool": tool,
        "said": (use or {}).get("input") or {},
        "action": None if proposal is None else proposal["action"],
        "right": tool in case.tools and not missing,
        "missing": missing,
        "stop_reason": watched.responses[0].stop_reason if watched.responses else None,
    }


async def prove(models: Sequence[str], cases: Sequence[Case], ceiling: float) -> float:
    """Os casos em cada modelo, na fita; para antes de passar do teto. Devolve o gasto."""
    env, clock = load_env(ENV), SystemWallClock()
    saved, spent = _load(), 0.0
    guess = GUESS_USD
    for model in models:
        inner = model_port(model, routes=env.routes, clock=clock)
        tape = RecordingModel(inner, TAPE, "record", clock=clock)
        try:
            for case in cases:
                if spent + guess > ceiling:
                    print(f"teto de US$ {ceiling:.2f}: parei antes de {model} em {case.name}")
                    return spent
                watched = Watched(tape)
                entry = await decide(case, watched, model)
                cost = sum(cost_usd(r.usage, env.models[model]) for r in watched.responses)
                paid = sum(
                    cost_usd(r.usage, env.models[model])
                    for r in watched.responses
                    if not r.replayed
                )
                spent += paid
                entry |= {
                    "cost_usd": round(cost, 4),
                    "latency_ms": sum(r.latency_ms for r in watched.responses),
                }
                others = cast(list[Mapping[str, Any]], saved["results"])
                saved["results"] = [
                    r for r in others if (r["model"], r["case"]) != (model, case.name)
                ] + [entry]
                saved["date"] = datetime.now(UTC).isoformat(timespec="seconds")
                _store(saved)
                print(
                    f"{model} · {case.name}: {entry['tool']} · certo={entry['right']} · "
                    f"US$ {cost:.4f} · {entry['latency_ms'] / 1000:.0f} s",
                    flush=True,
                )
        finally:
            await inner.aclose()
    return spent


def slim() -> int:
    """A fita magra do CI: tudo menos o corpo do pedido (a reprodução só precisa do hash)."""
    lines = [json.loads(x) for x in TAPE.read_text(encoding="utf-8").splitlines() if x]
    with SLIM.open("w", encoding="utf-8") as handle:
        for entry in lines:
            kept = {k: v for k, v in entry.items() if k != "request"}
            handle.write(json.dumps(kept, ensure_ascii=False) + "\n")
    return len(lines)


def _load() -> dict[str, Any]:
    if RESULTS.is_file():
        return cast(dict[str, Any], json.loads(RESULTS.read_text(encoding="utf-8")))
    return {"results": []}


def _store(saved: Mapping[str, Any]) -> None:
    text = json.dumps(saved, ensure_ascii=False, indent=2) + "\n"
    RESULTS.write_text(text, encoding="utf-8")


def _said(tool: str, said: Mapping[str, Any]) -> str:
    """A decisão em texto, para o relatório."""
    if tool == "dividir":
        parts = cast(Sequence[Mapping[str, Any]], said.get("partes") or ())
        return "\n\n".join(
            f"**{p.get('titulo')}** ({p.get('tamanho')}). {p.get('descricao')} "
            f"Aceite: {p.get('aceite')}"
            for p in parts
        )
    return "\n\n".join(str(v).strip() for v in said.values())


def render(saved: Mapping[str, Any], cases: Sequence[Case], notes: Sequence[str] = ()) -> str:
    results = cast(list[Mapping[str, Any]], saved.get("results") or [])
    models = sorted({str(r["model"]) for r in results}, key=lambda m: (m != MODEL, m))
    found = {(str(r["model"]), str(r["case"])): r for r in results}
    lines = [
        "# A decisão do gerente num projeto",
        "",
        "Gerado por `make gerente-prova` (ADR-0106, decisão 5; a parte 4 do M35) a partir de "
        "`tests/fixtures/gerente/prova.json`; os casos estão em "
        "`tests/fixtures/gerente/casos.yaml`.",
        "",
        f"Rodada de {str(saved.get('date', ''))[:10]}. O gerente decidiu oito assuntos de um "
        "projeto de exemplo pela mesma mesa do escritório vivo, uma chamada por assunto, com "
        f"esforço `{EFFORT}`. Os testes de cada entrega passam de verdade: o que falta só aparece "
        "a quem lê o diff contra o aceite.",
        "",
        "| caso | gabarito | " + " | ".join(f"`{m}`" for m in models) + " |",
        "|---|---|" + "---|" * len(models),
    ]
    for case in cases:
        cells: list[str] = []
        for model in models:
            r = found.get((model, case.name))
            if r is None:
                cells.append("não rodou")
                continue
            mark = "certo" if r["right"] else "**errado**"
            cells.append(f"{r['tool'] or 'nenhuma'} · {mark} · {_usd(float(r['cost_usd']))}")
        lines.append(f"| {case.name} | {' ou '.join(case.tools)} | " + " | ".join(cells) + " |")
    lines += ["", "| modelo | certos | custo | tempo por decisão |", "|---|---|---|---|"]
    for model in models:
        mine = [r for r in results if r["model"] == model]
        right = sum(1 for r in mine if r["right"])
        cost = sum(float(r["cost_usd"]) for r in mine)
        seconds = sum(int(r["latency_ms"]) for r in mine) / 1000 / max(1, len(mine))
        lines.append(
            f"| `{model}` | {right} de {len(mine)} | {_usd(cost)} | {seconds:.0f} segundos |"
        )
    if notes:
        lines += ["", "## A leitura à mão", "", *(f"- {note}" for note in notes)]
    lines += ["", "## O gabarito", "", *(f"- **{c.name}:** {c.what}" for c in cases)]
    lines += ["", "## As decisões", ""]
    for case in cases:
        for model in models:
            r = found.get((model, case.name))
            if r is None:
                continue
            said = _said(str(r["tool"]), cast(Mapping[str, Any], r["said"]))
            summary = f"<summary>{case.name} · {model} · {r['tool'] or 'nenhuma'}</summary>"
            lines += ["<details>", summary, "", said or "(nada)", "", "</details>", ""]
    return "\n".join(lines).rstrip() + "\n"


def _usd(value: float) -> str:
    return f"US$ {value:.3f}".replace(".", ",")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_tools.gerente")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("provar", help="roda os casos no modelo (chama a API)")
    run.add_argument("--model", action="append", help=f"um modelo; sem ele, {MODEL}")
    run.add_argument("--case", action="append", help="um caso; sem ele, todos")
    run.add_argument("--teto", type=float, default=5.0, help="o teto da rodada, em dólares")
    sub.add_parser("relatorio", help="escreve o relatório a partir das decisões gravadas")
    args = parser.parse_args(argv)
    cases = load_cases()
    if args.command == "provar":
        chosen = [c for c in cases if not args.case or c.name in args.case]
        TAPE.parent.mkdir(parents=True, exist_ok=True)
        spent = asyncio.run(prove(args.model or [MODEL], chosen, args.teto))
        print(f"gasto nesta rodada: US$ {spent:.4f}; fita magra com {slim()} chamadas")
    REPORT.write_text(render(_load(), cases, load_notes()), encoding="utf-8")
    print(f"relatório em {REPORT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
