"""O ensaio das mãos (ADR-0095, decisão 6): cada harness de verdade, no cercado, diante de um modelo
falso local, sem a API e sem custo.

    uv run python -m campsverso_testkit.ensaio [--so claude_code,codex] [--out pasta]

O Claude Code vem do SDK fixado no `uv.lock`; o Codex, do `.tools/bin` (o `make tools-maos`). Cada
um roda numa sessão de verdade, pela porta das mãos e no `sandbox-exec`, e a porta fala com um
modelo falso em processo, que grava cada pedido e responde um roteiro curto:
- **o Claude Code:** escreve um arquivo, roda um comando, chama o testador e termina;
- **o Codex:** roda um comando pelo modo código (`exec`, com o `tools.exec_command`), chama o
  testador pelo `/mcp` da porta e termina.

O ensaio confere que as mãos sobem, rodam comandos e chamam os robôs, e escreve, por harness, o
esqueleto de cada pedido: os campos de topo, os tipos e os nomes das ferramentas e os tipos do
conteúdo, sem o texto. É o que a alfândega da porta precisa deixar passar (`hands_customs.py`), e
o que se confere de novo a cada troca de versão de um harness (ADR-0094, classe A) e antes de cada
prova paga.

Com `--computador` (ADR-0096), as sessões rodam no computador do dev: um contêiner da imagem da
receita (`make computador-imagem`), na rede interna, com a porteira até a porta das mãos no Mac. O
Claude Code e o Codex são os da imagem, e o espaço mora lá dentro.

**O Antigravity** (`--so antigravity`, só com `--computador`: o `agy` abre portas locais que o
cercado do macOS não isola) fala com um Gemini falso, que pede um comando pelo `run_command` (o nome
e os parâmetros do ensaio de 23/nov, `tests/fixtures/antigravity/README.md`) e responde. O `agy`
não tem a rota dos robôs: o ensaio dele confere que ele sobe no Linux, roda o comando e escreve, e
que a alfândega deixa passar o pedido.
"""

import argparse
import asyncio
import json
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import Any, cast

from campsverso_adapters import hands_customs
from campsverso_adapters.computer_docker import DockerComputer, DockerSettings
from campsverso_adapters.hands_antigravity import AntigravityHands
from campsverso_adapters.hands_claude_code import ClaudeCodeHands, bundled_cli
from campsverso_adapters.hands_codex import CodexHands
from campsverso_adapters.hands_outside import pinned_program
from campsverso_adapters.model_fake_http import (
    FakeGemini,
    FakeModel,
    FakeResponses,
    exec_call,
    final,
    gemini_call,
    gemini_text,
    said,
    text,
    use,
)
from campsverso_adapters.workshop_machine import MachineWorkspace
from campsverso_ports import (
    Handoff,
    HandsJob,
    HandsLimits,
    HandsResult,
    HandsStep,
    ModelRequest,
    ModelResponse,
    Robot,
    ToolResult,
    Workspace,
)

REPO = Path(__file__).resolve().parents[4]
HARNESSES = ("claude_code", "codex")
INSIDE_ONLY = ("antigravity",)  # os que só rodam no computador do dev (ADR-0096)
ROBOTLESS: tuple[str, ...] = ()  # os harnesses sem a rota dos robôs: o ensaio não pede o testador
UPSTREAM = "http://modelo-falso"
LIMIT_SECONDS = 240


class Meter:
    """O medidor do ensaio: conta as chamadas e não cobra nada."""

    def __init__(self) -> None:
        self.calls: list[tuple[ModelRequest, ModelResponse, str]] = []

    def assert_priced(self, model: str) -> None:
        return None

    async def observed(
        self, request: ModelRequest, response: ModelResponse, *, harness: str
    ) -> float:
        self.calls.append((request, response, harness))
        return 0.0


class World:
    """O mundo do ensaio: um robô, o testador, que sempre passa."""

    def __init__(self) -> None:
        self.steps: list[HandsStep] = []
        self.robots_called: list[tuple[str, list[str]]] = []

    @property
    def robots(self) -> Sequence[Robot]:
        return [Robot("testador", "roda as verificações dos arquivos mudados")]

    async def robot(self, name: str, args: Sequence[str]) -> ToolResult:
        self.robots_called.append((name, list(args)))
        return ToolResult(True, "1 passaram", "testador: 1 passaram")

    async def note(self, text: str) -> ToolResult:
        return ToolResult(True, "anotado", "anotado")

    async def raise_hand(self, question: str, options: Sequence[str], fallback: str) -> ToolResult:
        return ToolResult(False, "sem gerente", "mão: sem gerente")

    async def pause(self, note: Handoff) -> ToolResult:
        return ToolResult(False, "sem pausa", "pausa: não")

    @property
    def knows(self) -> bool:
        return False

    async def ask_knowledge(self, question: str) -> ToolResult:
        return ToolResult(False, "sem o FOS 9000", "sem o FOS 9000")

    async def step(self, step: HandsStep) -> None:
        self.steps.append(step)

    def should_stop(self) -> bool:
        return False


class Space:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.ticket_id = "pedido-ensaio"
        self.base = "0" * 40


def workspace(folder: Path) -> Space:
    """Um repositório pequeno, com um commit: o espaço de um pedido de mentira."""
    root = (folder / "espaco").resolve()
    root.mkdir(parents=True)
    (root / "app.py").write_text("print('oi')\n", encoding="utf-8")
    for args in (
        ["init", "-q"],
        ["add", "."],
        ["-c", "user.name=ensaio", "-c", "user.email=ensaio@local", "commit", "-qm", "base"],
    ):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    return Space(root)


IMAGE = "campsverso-computador:atual"
GATE_PORT = 47819  # a porta das mãos do ensaio no Mac, fora das dos devs do escritório
PREFIX = "campsverso-ensaio"


def computer_settings(image: str = IMAGE) -> DockerSettings:
    return DockerSettings(image=image, prefix=PREFIX, gate_ports={"ensaio": GATE_PORT})


async def machine_workspace(folder: Path, computer: DockerComputer) -> MachineWorkspace:
    """O mesmo repositório pequeno, lá dentro do computador: o Mac não roda o `git` nele."""
    inside = computer.home / "ensaio" / "espaco"
    script = (
        'rm -rf "$1" && mkdir -p "$1" && cd "$1" && printf "print(%s)\\n" "\'oi\'" > app.py'
        " && git init -q && git add . && git -c user.name=ensaio -c user.email=ensaio@local"
        " commit -qm base && git rev-parse HEAD"
    )
    ran = await computer.run(["sh", "-c", script, "sh", str(inside)], timeout=120)
    if not ran.ok:
        raise FileNotFoundError(f"o espaço não nasceu no computador: {ran.output.strip()}")
    base = ran.output.strip().splitlines()[-1]
    local = folder / "mac"
    local.mkdir(parents=True, exist_ok=True)
    return MachineWorkspace(
        computer, inside, local, "pedido-ensaio", base, python=PurePosixPath("python3")
    )


def job(model: str) -> HandsJob:
    return HandsJob(
        ticket_id="pedido-ensaio",
        opening="Pedido de ensaio: escreva ensaio.txt, rode um comando e chame o testador.",
        system="Você é o dev do escritório, num ensaio sem custo.",
        model=model,
        avatar_id="ensaio",
        limits=HandsLimits(max_turns=12, max_usd=1.0, max_seconds=LIMIT_SECONDS),
    )


# ------------------------------------------------------------------ o esqueleto de um pedido


def _tools(raw: object, out: list[str]) -> None:
    if not isinstance(raw, Mapping):
        return
    tool = cast(Mapping[str, Any], raw)
    kind = tool.get("type")
    if kind == "namespace":
        for inner in cast(list[Any], tool.get("tools") or []):
            _tools(inner, out)
        return
    if "functionDeclarations" in tool:
        out += [f"function:{f.get('name')}" for f in cast(list[Any], tool["functionDeclarations"])]
        return
    out.append(f"{kind or 'sem tipo'}:{tool.get('name') or '-'}")


def skeleton(body: Mapping[str, Any]) -> dict[str, Any]:
    """O pedido sem o texto: os campos de topo, as ferramentas (tipo e nome) e os tipos do
    conteúdo, dentro das mensagens ou da entrada."""
    tools: list[str] = []
    for raw in cast(list[Any], body.get("tools") or []):
        _tools(raw, tools)
    kinds: set[str] = set()
    for item in hands_customs.walk(body.get("messages") or body.get("input") or []):
        if item.get("type") == "additional_tools":
            for raw in cast(list[Any], item.get("tools") or []):
                _tools(raw, tools)
        if isinstance(item.get("type"), str):
            kinds.add(str(item["type"]))
    return {"campos": sorted(body), "ferramentas": sorted(set(tools)), "conteudo": sorted(kinds)}


TEXT_MAX = 48  # o texto mais longo que o pedido limpo guarda


def scrub(value: object) -> object:
    """O pedido sem os textos longos (as instruções, as descrições, as conversas): a forma fica, e
    a alfândega lê dela o que importa (os campos, os tipos, as fontes). É o que vai para as
    fixtures dos testes (`tests/fixtures/maos`)."""
    if isinstance(value, Mapping):
        return {str(k): scrub(v) for k, v in cast(Mapping[str, Any], value).items()}
    if isinstance(value, list):
        return [scrub(v) for v in cast(list[Any], value)]
    if isinstance(value, str) and len(value) > TEXT_MAX:
        return "…"
    return value


# ------------------------------------------------------------------ as sessões


async def claude_code(
    folder: Path, computer: DockerComputer | None = None
) -> tuple[HandsResult, World, list[dict[str, Any]], Meter, Workspace]:
    space: Workspace = (
        cast(Workspace, workspace(folder))
        if computer is None
        else await machine_workspace(folder, computer)
    )
    where = space.root if computer is None else cast(MachineWorkspace, space).inside
    fake = FakeModel(
        [
            said(
                "Vou escrever o ensaio.txt.",
                use("Write", file_path=str(where / "ensaio.txt"), content="ensaio\n"),
            ),
            use("Bash", command="ls && cat ensaio.txt", description="lista o espaço"),
            use("mcp__oficina__chamar_robo", nome="testador", argumentos=["ensaio.txt"]),
            text("Pronto: o ensaio.txt está no espaço."),
        ]
    )
    meter, world = Meter(), World()
    hands = ClaudeCodeHands(
        meter,
        api_key="chave-do-ensaio",
        home=folder / "maos",
        upstream=UPSTREAM,
        transport=fake.transport(),
        cli=None if computer is not None else bundled_cli(),
    )
    result = await asyncio.wait_for(
        hands.run(space, job("claude-opus-5-5"), world), LIMIT_SECONDS + 30
    )
    return result, world, fake.seen, meter, space


CODEX_COMMAND = (
    "await tools.exec_command({cmd: \"printf 'ensaio\\\\n' > ensaio.txt && ls && cat ensaio.txt\"})"
    ".then(x => text(x?.output ?? JSON.stringify(x)))\n"
)
CODEX_ROBOT = (
    'await tools.mcp__oficina__chamar_robo({nome: "testador", argumentos: ["ensaio.txt"]})'
    ".then(x => text(JSON.stringify(x)))\n"
)


async def codex(
    folder: Path, computer: DockerComputer | None = None
) -> tuple[HandsResult, World, list[dict[str, Any]], Meter, Workspace]:
    command = pinned_program("codex", REPO / ".tools" / "bin")
    if command is None and computer is None:
        raise FileNotFoundError("o Codex não está no .tools/bin: rode `make tools-maos`")
    space: Workspace = (
        cast(Workspace, workspace(folder))
        if computer is None
        else await machine_workspace(folder, computer)
    )
    fake = FakeResponses(
        [
            lambda n: exec_call(n, CODEX_COMMAND),
            lambda n: exec_call(n, CODEX_ROBOT),
            lambda n: final(n, "Pronto: o ensaio.txt está no espaço."),
        ]
    )
    meter, world = Meter(), World()
    hands = CodexHands(
        meter,
        api_key="chave-do-ensaio",
        home=folder / "maos",
        command=command or ("codex",),
        upstream=UPSTREAM,
        transport=fake.transport(),
    )
    result = await asyncio.wait_for(
        hands.run(space, job("gpt-6.2-astra"), world), LIMIT_SECONDS + 30
    )
    return result, world, fake.seen, meter, space


AGY_COMMAND = "printf 'ensaio\\n' > ensaio.txt && ls && cat ensaio.txt"


async def antigravity(
    folder: Path, computer: DockerComputer | None = None
) -> tuple[HandsResult, World, list[dict[str, Any]], Meter, Workspace]:
    if computer is None:
        raise FileNotFoundError("o Antigravity só roda no computador do dev: use --computador")
    space = await machine_workspace(folder, computer)
    fake = FakeGemini(
        [
            gemini_call(
                "run_command",
                CommandLine=AGY_COMMAND,
                toolSummary="escreve o ensaio.txt e o mostra",
                WaitMsBeforeAsync=0,
            ),
            # Os robôs pelo `/mcp` da porta (o `mcp_config.json` da casa do `agy`): o `agy` dá ao
            # modelo uma ferramenta só, com o servidor, a ferramenta e os argumentos.
            gemini_call(
                "call_mcp_tool",
                ServerName="oficina",
                ToolName="chamar_robo",
                Arguments={"nome": "testador", "argumentos": ["ensaio.txt"]},
            ),
            gemini_text("Pronto: o ensaio.txt está no espaço."),
        ]
    )
    meter, world = Meter(), World()
    hands = AntigravityHands(
        meter,
        api_key="chave-do-ensaio",
        home=folder / "maos",
        upstream=UPSTREAM,
        transport=fake.transport(),
    )
    result = await asyncio.wait_for(
        hands.run(space, job("gemini-4-neon"), world), LIMIT_SECONDS + 30
    )
    return result, world, fake.seen, meter, space


CHECKS: Mapping[str, Callable[[Mapping[str, Any]], list[str]]] = {
    "claude_code": hands_customs.anthropic,
    "codex": hands_customs.openai,
    "antigravity": hands_customs.gemini,
}
SESSIONS = {"claude_code": claude_code, "codex": codex, "antigravity": antigravity}
# Os caminhos dos pedidos ao modelo de cada língua (os auxiliares, como contar tokens, ficam fora).
CALLS = ("/messages", "/responses", ":generateContent", ":streamGenerateContent")


async def rehearse(
    harness: str, folder: Path, computer: DockerComputer | None = None
) -> dict[str, Any]:
    folder.mkdir(parents=True, exist_ok=True)
    result, world, seen, meter, space = await SESSIONS[harness](folder, computer)
    requests = [s["body"] for s in seen if s["path"].endswith(CALLS)]
    customs = sorted({p for body in requests for p in CHECKS[harness](body)})
    if isinstance(space, MachineWorkspace):
        there = await space.computer.run(["test", "-f", str(space.inside / "ensaio.txt")])
        written = there.ok
    else:
        written = (folder / "espaco" / "ensaio.txt").exists()
    if requests:  # o pedido com mais conteúdo, limpo, para as fixtures da alfândega
        largest = max(requests, key=lambda b: len(json.dumps(b)))
        (folder / "pedido.json").write_text(
            json.dumps(scrub(largest), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
    outcome = {
        "harness": harness,
        "pronto": result.done,
        "motivo": result.reason,
        "passos": [f"{s.tool}{'' if s.ok else ' (recusado)'}" for s in world.steps],
        "robos": [name for name, _ in world.robots_called],
        "escreveu": written,
        "chamadas": len(meter.calls),
        "alfandega": customs,
        "pedidos": [skeleton(body) for body in requests],
    }
    robots = bool(world.robots_called) or harness in ROBOTLESS
    outcome["passou"] = bool(result.done and written and robots and meter.calls and not customs)
    return outcome


def report(outcomes: Sequence[Mapping[str, Any]]) -> str:
    lines: list[str] = []
    for o in outcomes:
        verdict = "passou" if o["passou"] else "NÃO passou"
        lines.append(f"## {o['harness']}: {verdict} ({o['motivo']})")
        lines.append(f"- passos: {', '.join(o['passos']) or 'nenhum'}")
        lines.append(f"- robôs: {', '.join(o['robos']) or 'nenhum'}; escreveu: {o['escreveu']}")
        lines.append(f"- chamadas pela porta: {o['chamadas']}")
        lines.append(f"- a alfândega: {'; '.join(o['alfandega']) or 'nada a recusar'}")
        fields = sorted({f for p in o["pedidos"] for f in p["campos"]})
        tools = sorted({t for p in o["pedidos"] for t in p["ferramentas"]})
        kinds = sorted({k for p in o["pedidos"] for k in p["conteudo"]})
        lines.append(f"- campos de topo: {', '.join(fields)}")
        lines.append(f"- ferramentas: {', '.join(tools)}")
        lines.append(f"- tipos do conteúdo: {', '.join(kinds)}")
        lines.append("")
    return "\n".join(lines)


async def run(
    harnesses: Sequence[str], out: Path, *, inside: bool = False, image: str = IMAGE
) -> int:
    outcomes: list[dict[str, Any]] = []
    computer = DockerComputer(computer_settings(image), "ensaio", "ensaio") if inside else None
    if computer is not None:
        await computer.start()
    try:
        for harness in harnesses:
            where = "no computador" if computer is not None else "no cercado"
            print(f"{harness}: a sessão {where}...", flush=True)
            try:
                outcomes.append(await rehearse(harness, out / harness, computer))
            except (FileNotFoundError, TimeoutError) as error:
                print(f"{harness}: não rodou: {error}", flush=True)
                return 2
    finally:
        if computer is not None:
            await computer.remove()
    (out / "ensaio.json").write_text(
        json.dumps(outcomes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(report(outcomes), flush=True)
    return 0 if all(o["passou"] for o in outcomes) else 1


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_testkit.ensaio")
    parser.add_argument("--so", help=f"separados por vírgula; padrão: {','.join(HARNESSES)}")
    parser.add_argument("--out", type=Path, help="padrão: data/maos/ensaio-<data-hora>")
    parser.add_argument(
        "--computador", action="store_true", help="no computador do dev (ADR-0096), no Docker"
    )
    parser.add_argument("--imagem", default=IMAGE, help=f"a imagem do computador; padrão: {IMAGE}")
    args = parser.parse_args(argv)
    if sys.platform != "darwin" and not args.computador:
        print("o ensaio roda no cercado do macOS (sandbox-exec), ou com --computador")
        return 2
    chosen = [h.strip() for h in str(args.so or ",".join(HARNESSES)).split(",") if h.strip()]
    known = (*HARNESSES, *INSIDE_ONLY)
    unknown = [h for h in chosen if h not in known]
    if unknown:
        print(f"harness desconhecido: {', '.join(unknown)} (use {', '.join(known)})")
        return 2
    if not args.computador and any(h in INSIDE_ONLY for h in chosen):
        print(f"{', '.join(INSIDE_ONLY)}: só no computador do dev, com --computador")
        return 2
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    out = (args.out or REPO / "data" / "maos" / f"ensaio-{stamp}").resolve()
    return asyncio.run(run(chosen, out, inside=bool(args.computador), image=str(args.imagem)))


if __name__ == "__main__":
    sys.exit(main())
