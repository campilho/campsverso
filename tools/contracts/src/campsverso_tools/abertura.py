"""A prova da abertura de um projeto (o plano do M37, §6; ADR-0108).

    uv run --env-file .env python -m campsverso_tools.abertura provar [--case C] [--teto 5.0]
    uv run python -m campsverso_tools.abertura relatorio

Os quatro pedidos ficam em `tests/fixtures/abertura/casos.yaml`, cada um com o que já responde e o
que esconde de propósito. Cada pedido passa pela reunião inteira: os três devs, na ordem da sala e
com o modelo da ficha de cada um, falam pela mesma voz do escritório vivo (`MeetingVoice`); o dono
responde pelo arquivo; e o Tiago escreve a especificação. As chamadas vão numa fita
(`data/abertura/prova.jsonl`): rodar de novo responde de graça. O resultado vai para
`tests/fixtures/abertura/prova.json`, a fita magra para `tests/fixtures/llm/abertura.jsonl`, que o
CI reproduz, e `relatorio` escreve `docs/arena/m37-a-abertura.md`.

**A nota sai por código.** Cada pedido: perguntou sobre o que falta; não perguntou sobre o que o
pedido já diz; ficou dentro do máximo, com opções e uma recomendada; e a especificação passa no
schema, com critério em toda história. Passa quem acerta os dois primeiros em três dos quatro
pedidos, e os outros dois em todos.
"""

import argparse
import asyncio
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import yaml

from campsverso_adapters import RecordingModel, SystemWallClock, load_env, model_port
from campsverso_adapters.model_metered import cost_usd
from campsverso_contracts.models import DataEspecificacaoV1
from campsverso_controller_runner.meeting_voice import MeetingVoice
from campsverso_controller_runner.runner import load_mind
from campsverso_ports import Effort, ModelCapabilities, ModelPort, ModelRequest, ModelResponse

REPO = Path(__file__).resolve().parents[4]
FOLDER = REPO / "tests" / "fixtures" / "abertura"
CASES, RESULTS = FOLDER / "casos.yaml", FOLDER / "prova.json"
SLIM = REPO / "tests" / "fixtures" / "llm" / "abertura.jsonl"
TAPE = REPO / "data" / "abertura" / "prova.jsonl"
REPORT = REPO / "docs" / "arena" / "m37-a-abertura.md"
ENV = REPO / "config" / "env" / "local.yaml"
FICHAS = REPO / "cartridges" / "office_campsverso" / "fichas"
OFFICE = REPO / "cartridges" / "office" / "sim" / "src" / "campsverso_office_sim" / "data"
DEVS, PLANNER = ("kenji", "livia", "tiago"), "tiago"
PROJECT, MEETING = "projeto-prova", "reuniao-001"
QUESTIONS_MAX = 5  # o teto do projeto no office.yaml
GUESS_USD = 0.75  # o pior caso de um pedido: três falas e a especificação, com a saída inteira
CHECKS = (
    ("asked", "perguntou o que falta"),
    ("quiet", "não perguntou o que já foi dito"),
    ("form", "as perguntas no formato"),
    ("spec", "a especificação vale"),
)
MOST = ("asked", "quiet")  # em três dos quatro pedidos; os outros, em todos
ENOUGH = 3


@dataclass(frozen=True)
class Case:
    name: str
    title: str
    model: str
    request: str
    says: tuple[str, ...]
    missing: tuple[tuple[str, ...], ...]
    answers: Mapping[str, str]
    most: int
    what: str


@dataclass(frozen=True)
class Member:
    name: str
    model: str
    effort: Effort
    functions: str


@dataclass
class Watched:
    """A porta por onde a voz passa: guarda as respostas, para o custo."""

    inner: ModelPort
    responses: list[tuple[str, ModelResponse]] = field(
        default_factory=list[tuple[str, ModelResponse]]
    )

    @property
    def provider(self) -> str:
        return self.inner.provider

    def capabilities(self) -> ModelCapabilities:
        return self.inner.capabilities()

    async def count_tokens(self, request: ModelRequest) -> int:
        return await self.inner.count_tokens(request)

    async def complete(self, request: ModelRequest) -> ModelResponse:
        response = await self.inner.complete(request)
        self.responses.append((request.model, response))
        return response


def _yaml(path: Path) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))


def _texts(raw: object) -> tuple[str, ...]:
    return tuple(str(x) for x in cast(Sequence[Any], raw or ()))


def load_cases(path: Path = CASES) -> list[Case]:
    return [
        Case(
            name=str(c["name"]),
            title=str(c["title"]),
            model=str(c["model"]),
            request=str(c["request"]).strip(),
            says=_texts(c.get("says")),
            missing=tuple(_texts(group) for group in cast(Sequence[Any], c.get("missing") or ())),
            answers=cast(Mapping[str, str], c.get("answers") or {}),
            most=int(c.get("max_questions") or QUESTIONS_MAX),
            what=str(c["what"]).strip(),
        )
        for c in cast(Sequence[Mapping[str, Any]], _yaml(path)["cases"])
    ]


def load_notes(path: Path = CASES) -> list[str]:
    """A leitura à mão das respostas, que o relatório copia."""
    return [str(n).strip() for n in cast(Sequence[Any], _yaml(path).get("notes") or ())]


def load_team() -> dict[str, Member]:
    """Os devs com o modelo e o esforço da ficha de cada um, na ordem da fala."""
    team: dict[str, Member] = {}
    for dev in DEVS:
        ficha = _yaml(FICHAS / f"{dev}.yaml")
        mind = cast(Mapping[str, Any], ficha["mind"])
        team[dev] = Member(
            str(ficha["name"]),
            str(mind["model"]),
            cast(Effort, mind.get("effort") or "medium"),
            " ".join(_texts(ficha.get("functions"))),
        )
    return team


def items_of(model: str) -> list[str]:
    """Os itens que valem num modelo de projeto, do `office.yaml`."""
    meetings = cast(Mapping[str, Any], _yaml(OFFICE / "office.yaml")["meetings"])
    items = cast(Mapping[str, Sequence[str]], meetings["items"])
    return [item for item, models in items.items() if model in models]


def _entity(entity_id: str, kind: str, **attributes: Any) -> dict[str, Any]:
    return {"entity_id": entity_id, "kind": kind, "attributes": attributes}


def view_of(
    case: Case,
    team: Mapping[str, Member],
    me: str,
    speeches: Sequence[Mapping[str, Any]],
    questions: Sequence[Mapping[str, Any]],
    *,
    state: str = "abertura",
) -> dict[str, Any]:
    """A foto da sala para quem fala agora, com os atributos que o kernel mostra."""
    avatars = [
        {
            **_entity(dev, "avatar", papel="dev", funcoes=m.functions),
            "display_name": m.name,
            "position": {"x": 20, "y": 4},
        }
        for dev, m in team.items()
    ]
    project = _entity(
        PROJECT,
        "project",
        titulo=case.title,
        requisito=case.request,
        modelo=case.model,
        itens=" ".join(items_of(case.model)),
        estado=state,
    )
    people = " ".join(team)
    meeting = _entity(
        MEETING,
        "meeting",
        tipo="abertura",
        projeto=PROJECT,
        convidados=people,
        presentes=people,
        estado="andamento" if state == "abertura" else "encerrada",
        rodada=1,
        vez=me,
    )
    said = [_entity(f"fala-001-{n:02d}", "meeting_speech", **s) for n, s in enumerate(speeches, 1)]
    asked = [_entity(f"pergunta-{q['numero']:03d}", "question", **q) for q in questions]
    return {
        "self": {"entity_id": me},
        "entities": [*avatars, project, meeting, *said, *asked],
    }


def answered(case: Case, question: Mapping[str, Any]) -> dict[str, Any]:
    """A pergunta com a resposta do dono: a do arquivo, ou a recomendada."""
    written = case.answers.get(str(question["item"]))
    if written is not None:
        return {**question, "estado": "resolvida", "como": "texto", "resposta": written}
    options = cast(Sequence[str], question["opcoes_lista"])
    chosen = options[int(question["recomendada"]) - 1]
    return {**question, "estado": "resolvida", "como": "delegada", "resposta": chosen}


def check_spec(spec: Mapping[str, Any] | None) -> str | None:
    """O que está errado na especificação, pelo schema do contrato; nada quando ela vale."""
    if spec is None:
        return "não veio"
    stories = [
        {"id": f"h{n}", **s}
        for n, s in enumerate(cast(Sequence[Mapping[str, Any]], spec["stories"]), 1)
    ]
    body = {
        "type": "campsverso.data.especificacao.v1",
        "project": PROJECT,
        **spec,
        "stories": stories,
    }
    try:
        DataEspecificacaoV1.model_validate(body)
    except ValueError as error:  # o ValidationError do pydantic é um
        return " ".join(str(error).split())[:200]
    return None


def grade(
    case: Case, questions: Sequence[Mapping[str, Any]], spec: Mapping[str, Any] | None
) -> dict[str, Any]:
    """A nota de um pedido: os quatro itens, e o porquê do que não passou."""
    items = [str(q["item"]) for q in questions]
    unasked = [" ou ".join(g) for g in case.missing if not set(g) & set(items)]
    again = [i for i in items if i in case.says]
    shaped = all(
        2 <= len(cast(Sequence[str], q["opcoes_lista"])) <= 4
        and 1 <= int(q["recomendada"]) <= len(cast(Sequence[str], q["opcoes_lista"]))
        for q in questions
    )
    problem = check_spec(spec)
    why: list[str] = []
    if unasked:
        why.append("não perguntou: " + "; ".join(unasked))
    if again:
        why.append("perguntou o que o pedido diz: " + ", ".join(again))
    if len(items) > case.most:
        why.append(f"{len(items)} perguntas, e cabiam {case.most}")
    if not shaped:
        why.append("uma pergunta sem opções ou sem recomendada")
    if problem is not None:
        why.append(f"a especificação: {problem}")
    return {
        "asked": not unasked,
        "quiet": not again,
        "form": shaped and len(items) <= case.most,
        "spec": problem is None,
        "why": why,
    }


def passed(results: Sequence[Mapping[str, Any]]) -> bool:
    """A prova inteira: os dois primeiros itens em três dos quatro, e os outros em todos."""
    if len(results) < ENOUGH + 1:
        return False
    marks = [cast(Mapping[str, Any], r["grade"]) for r in results]
    return all(
        sum(1 for m in marks if m[name]) >= (ENOUGH if name in MOST else len(marks))
        for name, _ in CHECKS
    )


async def open_project(
    case: Case, team: Mapping[str, Member], ports: Mapping[str, ModelPort]
) -> dict[str, Any]:
    """A abertura de um pedido do começo ao fim: as falas, as perguntas e a especificação."""
    doc = load_mind(f"{PLANNER}_escritorio").meetings
    assert doc is not None
    voices: dict[str, MeetingVoice] = {}
    for dev, member in team.items():
        mind = load_mind(f"{dev}_escritorio")
        voices[dev] = MeetingVoice(
            ports[member.model],
            doc,
            avatar_id=dev,
            model=member.model,
            identity=f"{mind.card.strip()}\n\n{mind.notes.strip()}",
            effort=member.effort,
        )
    speeches: list[dict[str, Any]] = []
    questions: list[dict[str, Any]] = []
    spoke: list[dict[str, Any]] = []
    turn = {"action": "say_meeting", "params": {"target": MEETING}}
    for dev in team:
        said = await voices[dev].step(view_of(case, team, dev, speeches, questions), turn)
        params = cast(Mapping[str, Any], (said or {}).get("params") or {})
        spoke.append(
            {"who": dev, "text": params.get("text"), "covered": params.get("covered") or []}
        )
        if not params:
            continue  # passou a vez
        speeches.append(
            {"reuniao": MEETING, "ordem": len(speeches) + 1, "quem": dev, "texto": params["text"]}
        )
        for q in cast(Sequence[Mapping[str, Any]], params.get("questions") or ()):
            if len(questions) >= QUESTIONS_MAX:
                break  # o kernel fica com as cinco primeiras
            options = [str(o) for o in cast(Sequence[Any], q["options"])]
            questions.append(
                {
                    "numero": len(questions) + 1,
                    "projeto": PROJECT,
                    "item": q["item"],
                    "pergunta": q["question"],
                    "porque": q.get("why"),
                    "opcoes_lista": options,
                    "recomendada": q["recommended"],
                    "quem": dev,
                }
            )
    resolved = [answered(case, q) for q in questions]
    view = view_of(case, team, PLANNER, speeches, resolved, state="especificando")
    write = {"action": "write_spec", "params": {"target": PROJECT}}
    written = await voices[PLANNER].step(view, write)
    params = cast(Mapping[str, Any], (written or {}).get("params") or {})
    spec = cast(Mapping[str, Any] | None, params.get("specification"))
    return {
        "case": case.name,
        "speeches": spoke,
        "questions": resolved,
        "specification": spec,
        "grade": grade(case, questions, spec),
    }


async def prove(cases: Sequence[Case], ceiling: float) -> float:
    """Os pedidos, um por um, na fita; para antes de passar do teto. Devolve o gasto."""
    env, clock = load_env(ENV), SystemWallClock()
    team, saved, spent = load_team(), _load(), 0.0
    inner = {
        m.model: model_port(m.model, routes=env.routes, clock=clock, direct=env.direct)
        for m in team.values()
    }
    tapes = {m: RecordingModel(port, TAPE, "record", clock=clock) for m, port in inner.items()}
    try:
        for case in cases:
            if spent + GUESS_USD > ceiling:
                print(f"teto de US$ {ceiling:.2f}: parei antes de {case.name}")
                break
            watched = {m: Watched(tape) for m, tape in tapes.items()}
            entry = await open_project(case, team, watched)
            calls = [c for w in watched.values() for c in w.responses]
            costs = [(r, _cost(env.models[model], r)) for model, r in calls]
            spent += sum(cost for r, cost in costs if not r.replayed)
            entry["cost_usd"] = round(sum(cost for _, cost in costs), 4)
            others = cast(list[Mapping[str, Any]], saved["results"])
            saved["results"] = [r for r in others if r["case"] != case.name] + [entry]
            saved["date"] = datetime.now(UTC).isoformat(timespec="seconds")
            saved["models"] = {dev: m.model for dev, m in team.items()}
            _store(saved)
            why = "; ".join(entry["grade"]["why"]) or "tudo certo"
            print(f"{case.name}: {why} · US$ {entry['cost_usd']:.4f}", flush=True)
    finally:
        for port in inner.values():
            await port.aclose()
    return spent


def _cost(price: Any, response: ModelResponse) -> float:
    """O que o provedor disse ter cobrado (a OpenRouter), ou a conta pela tabela."""
    said = response.usage.cost_usd
    return said if said is not None else cost_usd(response.usage, price)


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


def render(saved: Mapping[str, Any], cases: Sequence[Case], notes: Sequence[str] = ()) -> str:
    """O relatório: a tabela da nota, o que cada pedido escondia, as perguntas e a especificação."""
    found = {str(r["case"]): r for r in cast(Sequence[Mapping[str, Any]], saved["results"])}
    mine = [found[c.name] for c in cases if c.name in found]
    models = cast(Mapping[str, str], saved.get("models") or {})
    who = ", ".join(f"{dev} com `{m}`" for dev, m in models.items())
    total = sum(float(r.get("cost_usd") or 0) for r in mine)
    usd = f"{total:.2f}".replace(".", ",")
    lines = [
        "# A abertura de um projeto",
        "",
        "Gerado por `make abertura-prova` (o plano do M37, §6; ADR-0108) a partir de "
        "`tests/fixtures/abertura/prova.json`; os pedidos estão em "
        "`tests/fixtures/abertura/casos.yaml`.",
        "",
        f"Rodada de {str(saved.get('date', ''))[:10]}: {who}. Quatro pedidos passaram pela reunião "
        "inteira, pela mesma voz do escritório vivo, e a nota sai por código. **"
        f"{'Passou' if passed(mine) else 'Não passou'}**, por US$ {usd}.",
        "",
        "| pedido | " + " | ".join(label for _, label in CHECKS) + " | perguntas | custo |",
        "|---|" + "---|" * (len(CHECKS) + 2),
    ]
    for case in cases:
        r = found.get(case.name)
        if r is None:
            lines.append(f"| {case.name} | " + " | ".join("não rodou" for _ in CHECKS) + " | | |")
            continue
        marks = cast(Mapping[str, Any], r["grade"])
        cells = ["sim" if marks[name] else "**não**" for name, _ in CHECKS]
        cost = f"US$ {float(r.get('cost_usd') or 0):.3f}".replace(".", ",")
        asked = len(cast(Sequence[Any], r["questions"]))
        lines.append(f"| {case.name} | " + " | ".join(cells) + f" | {asked} | {cost} |")
    if notes:
        lines += ["", "## A leitura à mão", "", *(f"- {note}" for note in notes)]
    lines += [
        "",
        "## O que cada pedido escondia",
        "",
        *(f"- **{c.name}:** {c.what}" for c in cases),
    ]
    lines += ["", "## As reuniões", ""]
    for case in cases:
        if case.name in found:
            lines += _meeting(case, found[case.name])
    return "\n".join(lines).rstrip() + "\n"


def _meeting(case: Case, result: Mapping[str, Any]) -> list[str]:
    quoted = "\n".join(f"> {line}".rstrip() for line in case.request.splitlines())
    lines = ["<details>", f"<summary>{case.name}: {case.title}</summary>", "", quoted, ""]
    lines += [f"- {w}" for w in cast(Sequence[str], result["grade"]["why"])]
    for s in cast(Sequence[Mapping[str, Any]], result["speeches"]):
        lines.append(f"- **{s['who']}:** {s['text'] or '(passou a vez)'}")
    for q in cast(Sequence[Mapping[str, Any]], result["questions"]):
        options = " / ".join(str(o).rstrip(".") for o in cast(Sequence[str], q["opcoes_lista"]))
        lines += [
            "",
            f"**{q['numero']}. {q['pergunta']}** (`{q['item']}`, {q['quem']})",
            f"{options}. Recomendada: {q['recomendada']}. O dono: {q['resposta']}",
        ]
    spec = cast(Mapping[str, Any] | None, result["specification"])
    if spec is not None:
        lines += ["", f"**O objetivo.** {spec['objective']}"]
        for n, story in enumerate(cast(Sequence[Mapping[str, Any]], spec["stories"]), 1):
            lines += ["", f"**h{n}. {story['title']}** (prioridade {story['priority']})", ""]
            lines += [f"- {c}" for c in cast(Sequence[str], story["criteria"])]
        for name, label in (("out_of_scope", "Fica de fora"), ("open", "Em aberto")):
            if spec.get(name):
                lines += ["", f"**{label}:**", ""]
                lines += [f"- {item}" for item in cast(Sequence[str], spec[name])]
    return [*lines, "", "</details>", ""]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_tools.abertura")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("provar", help="roda os pedidos (chama a API)")
    run.add_argument("--case", action="append", help="um pedido; sem ele, os quatro")
    run.add_argument("--teto", type=float, default=5.0, help="o teto da rodada, em dólares")
    sub.add_parser("relatorio", help="escreve o relatório a partir das respostas gravadas")
    args = parser.parse_args(argv)
    cases = load_cases()
    if args.command == "provar":
        chosen = [c for c in cases if not args.case or c.name in args.case]
        TAPE.parent.mkdir(parents=True, exist_ok=True)
        spent = asyncio.run(prove(chosen, args.teto))
        print(f"gasto nesta rodada: US$ {spent:.4f}; fita magra com {slim()} chamadas")
    REPORT.write_text(render(_load(), cases, load_notes()), encoding="utf-8")
    print(f"relatório em {REPORT.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
