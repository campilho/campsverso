"""A sessão do dev na oficina (ADR-0080): os passos que o controlador roda pela porta antes de
propor a entrega, um `workshop.step.v2` por passo (com as mãos e o modelo, ADR-0089), o fim da
sessão (`workshop.session_finished.v1`) e o patch revisado no depósito de entregas.

Quem pede os passos é o controlador do dev: o dev-script de reserva, com uma sessão fixa, e a mente,
na parte 3 do M24. O kernel nunca vê a oficina: ele recebe a proposta de entrega com o resumo do
patch, e a tela e o `make aplicar` buscam o patch pela referência.
"""

import json
import re
import time
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any, cast

from campsverso_ports import (
    TOOLS,
    BlobStore,
    HandsResult,
    HandsStep,
    Patch,
    PatchSummary,
    ToolResult,
    WorkshopError,
    WorkshopPort,
    Workspace,
    note_of,
)

# A revisão do patch, com os caminhos da segunda classe que o plano deu ao pedido (o M35); None num
# pedido solto.
type Review = Callable[[str, Sequence[str] | None], list[str]]
type Publish = Callable[[str, Mapping[str, Any]], Awaitable[None]]

STEP = "campsverso.workshop.step.v2"
SESSION_FINISHED = "campsverso.workshop.session_finished.v1"
SCRIPT = "script"  # as mãos da sessão fixa da reserva, sem modelo
ROBOT_STARTED = "campsverso.workshop.robot_started.v1"
ROBOT_CALLED = "campsverso.workshop.robot_called.v1"
COMPUTER_CHANGED = "campsverso.workshop.computer.changed.v1"
MAX_STEPS = 200  # o limite de passos de uma sessão (o plano do M24, §3.4)
ROBOT_STEP = "chamar_robo"  # o passo de uma sessão fixa que chama um robô (o nome da ferramenta)


async def call(space: Workspace, tool: str, args: Mapping[str, Any]) -> ToolResult:
    """Uma ferramenta da oficina pelo nome que a mente vê; argumento errado vira uma recusa."""
    try:
        match tool:
            case "ver_arquivos":
                return await space.list_files(str(args.get("path", ".")))
            case "ler":
                end = args.get("end")
                return await space.read(
                    str(args["path"]),
                    int(args.get("start", 1)),
                    None if end is None else int(end),
                )
            case "buscar":
                return await space.search(str(args["pattern"]), str(args.get("path", ".")))
            case "escrever":
                return await space.write(str(args["path"]), str(args["content"]))
            case "editar":
                return await space.edit(str(args["path"]), str(args["old"]), str(args["new"]))
            case "rodar_testes":
                return await space.run_tests(str(args.get("path", ".")))
            case "ver_mudancas":
                return await space.diff()
            case "pronto":
                return ToolResult(True, "pronto", "pronto para entregar")
            case _:
                return ToolResult(
                    False, f"ferramenta desconhecida: {tool}", f"{tool}: desconhecida"
                )
    except (KeyError, TypeError, ValueError) as error:
        return ToolResult(False, f"argumentos inválidos: {error}", f"{tool}: argumentos inválidos")


def project_branch(ticket: Mapping[str, Any]) -> str | None:
    """O ramo do projeto do pedido (o M35, ADR-0106), de onde o espaço sai: `projeto-x` vira
    `projeto/x`. None no pedido solto, que sai da versão que roda."""
    project = cast(Mapping[str, Any], ticket.get("attributes") or {}).get("projeto")
    return f"projeto/{str(project).removeprefix('projeto-')}" if project else None


DESIGN_FUNCTION = "desenhar"  # o desenho antes do plano (o M38, ADR-0110)
DESIGN_MAX = 3000  # os caracteres de um desenho


def design_path(ticket: Mapping[str, Any], dev: str) -> str | None:
    """O arquivo do desenho do dev, quando o pedido é um desenho (o M38): só ele sai na entrega."""
    a = cast(Mapping[str, Any], ticket.get("attributes") or {})
    project = a.get("projeto")
    if not project or a.get("funcao") != DESIGN_FUNCTION:
        return None
    return f"docs/projetos/{str(project).removeprefix('projeto-')}/desenhos/{dev}.md"


def only_file(patch: Patch, path: str) -> tuple[Patch, str] | None:
    """O patch só com um arquivo, e o texto dele depois da mudança; None quando ele não mudou. O
    desenho não muda código: o resto do que as mãos mexeram fica de fora."""
    blocks = re.split(r"(?m)^(?=diff --git )", patch.text)
    head = f"diff --git a/{path} b/{path}\n"
    found = next((b for b in blocks if b.startswith(head)), None)
    if found is None:
        return None
    lines = found.splitlines()
    added = sum(1 for line in lines if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in lines if line.startswith("-") and not line.startswith("---"))
    hunks = "\n".join(
        lines[next((i for i, x in enumerate(lines) if x.startswith("@@")), len(lines)) :]
    )
    text = "\n".join(
        line[1:]
        for line in hunks.splitlines()
        if line[:1] in ("+", " ") and not line.startswith("+++")
    )
    return Patch(found, PatchSummary(patch.summary.base, (path,), added, removed)), text


def clearance_of(ticket: Mapping[str, Any]) -> list[str] | None:
    """Os caminhos da segunda classe da constituição que o plano aprovado deu ao pedido (o M35,
    ADR-0106). None no pedido solto, que não tem plano."""
    a = cast(Mapping[str, Any], ticket.get("attributes") or {})
    return str(a.get("alcada") or "").split() if a.get("projeto") else None


class WorkshopSession:
    """Roda a sessão de um pedido e devolve a proposta de entrega com o patch, ou a fala com o
    motivo da recusa."""

    def __init__(
        self,
        worldid: str,
        avatar_id: str,
        workshop: WorkshopPort,
        deliveries: BlobStore,
        review: Review,
        publish: Publish | None = None,
    ) -> None:
        self._worldid = worldid
        self._avatar = avatar_id
        self._workshop = workshop
        self._deliveries = deliveries
        self._review = review
        self.publish = publish  # quem publica os passos: o runner, que é montado depois
        self.delivered = 0
        self._computer_state: tuple[str, str | None, str | None] | None = None

    async def begin(self, ticket: str, branch: str | None = None) -> Workspace:
        """Abre o espaço do pedido (ou retoma o que já existe), na ponta de `branch` quando ele é
        de um projeto. No computador do dev (ADR-0096), abrir liga o computador, e a tela fica
        sabendo."""
        space = await self._workshop.open(self._worldid, ticket, branch)
        await self.computer("ligado")
        return space

    async def leave(self) -> None:
        """O dev foi embora (ADR-0096, decisão 10): o computador dele desliga, e a casa fica. Uma
        falha do motor não derruba o controlador: o computador liga de novo no próximo pedido."""
        machine = getattr(self._workshop, "computer", None)
        if machine is None:
            return
        try:
            await machine.stop()
        except Exception:
            return
        await self.computer("desligado")

    async def computer(
        self, state: str, *, running: str | None = None, ticket_id: str | None = None
    ) -> None:
        """O estado do computador do dev (`workshop.computer.changed.v1`), só quando ele muda e só
        na oficina que mora num computador."""
        machine = getattr(self._workshop, "computer", None)
        if machine is None or self.publish is None:
            return
        now = (state, running, ticket_id)
        if now == self._computer_state:
            return
        self._computer_state = now
        data: dict[str, Any] = {
            "avatar_id": self._avatar,
            "computer": str(machine.name)[:120],
            "state": state,
        }
        if running:
            data["running"] = running[:80]
        if ticket_id:
            data["ticket_id"] = ticket_id
        await self.publish(COMPUTER_CHANGED, data)

    async def step(
        self,
        space: Workspace,
        tool: str,
        args: Mapping[str, Any],
        *,
        harness: str,
        model: str | None = None,
        note: str | None = None,
    ) -> ToolResult:
        """Um passo do nosso harness (ou da sessão fixa): a ferramenta pela porta e o passo dele,
        com o que o modelo escreveu antes dele (`note`)."""
        started = time.monotonic()
        result = await call(space, tool, args)
        if tool in TOOLS:
            await self.shown(
                space,
                HandsStep(
                    tool,
                    result.summary or tool,
                    result.ok,
                    int((time.monotonic() - started) * 1000),
                    result.path,
                    note_of(note),
                ),
                harness=harness,
                model=model,
            )
        return result

    async def shown(
        self, space: Workspace, step: HandsStep, *, harness: str, model: str | None
    ) -> None:
        """Um passo na tela e no arquivo (`workshop.step.v2`): o das nossas ferramentas ou o de
        umas mãos de fora, pelo nome que elas usam."""
        if self.publish is None:
            return
        data: dict[str, Any] = {
            "avatar_id": self._avatar,
            "ticket_id": space.ticket_id,
            "harness": harness,
            "tool": step.tool[:64] or "?",
            "summary": (step.summary or step.tool or "?")[:200],
            "ok": step.ok,
            "duration_ms": max(0, int(step.duration_ms)),
        }
        if model:
            data["model"] = model[:128]
        if step.path:
            data["path"] = step.path[:300]
        if step.note:  # o texto do modelo antes do passo (ADR-0093, decisão 12)
            data["note"] = step.note[:200]
        await self.publish(STEP, data)

    async def finished(
        self,
        space: Workspace,
        result: HandsResult,
        *,
        harness: str,
        model: str,
        cost_usd: float | None,
        duration_ms: int,
    ) -> None:
        """O fim de uma sessão (`workshop.session_finished.v1`): a fonte da comparação das mãos."""
        if self.publish is None:
            return
        data: dict[str, Any] = {
            "avatar_id": self._avatar,
            "ticket_id": space.ticket_id,
            "harness": harness,
            "model": model[:128],
            "done": result.done,
            "reason": (result.reason or "?")[:80],
            "turns": max(0, result.turns),
            "steps": max(0, result.steps),
            "duration_ms": max(0, duration_ms),
        }
        if cost_usd is not None:
            data["cost_usd"] = round(max(0.0, cost_usd), 6)
        await self.publish(SESSION_FINISHED, data)

    async def robot(
        self,
        space: Workspace,
        robot_id: str,
        module: str,
        args: Sequence[str],
        *,
        whole: bool = False,
    ) -> ToolResult:
        """Um robô da bancada no espaço (o plano do M24, §4): o `workshop.robot_started.v1` antes de
        ele rodar, para a tela o animar trabalhando, e o `workshop.robot_called.v1` com o
        resultado."""
        given = [str(a) for a in args]
        if self.publish is not None:
            await self.publish(
                ROBOT_STARTED,
                {
                    "avatar_id": self._avatar,
                    "ticket_id": space.ticket_id,
                    "robot_id": robot_id,
                    "args": [a[:300] for a in given[:20]],
                },
            )
        started = time.monotonic()
        await self.computer("trabalhando", running=robot_id, ticket_id=space.ticket_id)
        try:
            result = await space.run_robot(module, given, whole=whole)
        finally:
            await self.computer("ligado")
        data: dict[str, Any] = {
            "avatar_id": self._avatar,
            "ticket_id": space.ticket_id,
            "robot_id": robot_id,
            "args": [a[:300] for a in given[:20]],
            "summary": (result.summary or module)[:200],
            "ok": result.ok,
            "duration_ms": int((time.monotonic() - started) * 1000),
        }
        if self.publish is not None:
            await self.publish(ROBOT_CALLED, data)
        return result

    async def finish(
        self,
        space: Workspace,
        proposal: Mapping[str, Any],
        stamp: str,
        clearance: Sequence[str] | None = None,
        only: str | None = None,
    ) -> dict[str, Any]:
        """O patch do espaço, revisado: a proposta de entrega com o resumo, ou a fala com o motivo
        da recusa. `clearance` é a alçada do pedido de um projeto (`clearance_of`); `only`, o único
        arquivo que sai, no desenho (o M38)."""
        patch = await space.patch()
        reasons: list[str] = []
        if only is not None:
            kept = only_file(patch, only)
            if kept is None:
                reasons.append(f"o desenho não está em {only}")
            else:
                patch, text = kept
                if len(text.strip()) > DESIGN_MAX:
                    size = len(text.strip())
                    reasons.append(f"o desenho tem {size} caracteres, e o limite é {DESIGN_MAX}")
        reasons = reasons or list(self._review(patch.text, clearance))
        if reasons:
            text = "Não posso entregar este pedido: " + "; ".join(reasons[:3]) + "."
            return {
                "action": "say",
                "params": {"text": text[:280]},
                "intent": "a revisão da oficina recusou a entrega",
            }
        self.delivered += 1
        ticket = space.ticket_id
        ref = f"{self._worldid}/{ticket}/{stamp.lower()}.patch"
        summary = patch.summary
        self._deliveries.put(ref, patch.text.encode("utf-8"))
        about = {
            "ticket_id": ticket,
            "base": summary.base,
            "files": list(summary.files),
            "added": summary.added,
            "removed": summary.removed,
            # O resumo do dev, para o gerente de mente ler com o diff (o M35).
            "summary": str(proposal.get("intent") or ""),
        }
        self._deliveries.put(ref.removesuffix(".patch") + ".json", json.dumps(about).encode())
        params = dict(cast(Mapping[str, Any], proposal.get("params") or {}))
        params["patch"] = {
            "ref": ref,
            "base": summary.base,
            "files": list(summary.files)[:200],
            "added": summary.added,
            "removed": summary.removed,
        }
        return {**proposal, "params": params}

    async def run(
        self, proposal: Mapping[str, Any], session: Mapping[str, Any], stamp: str
    ) -> dict[str, Any]:
        """Roda a sessão fixa de um script; `stamp` distingue as entregas de um mesmo pedido."""
        try:
            branch = session.get("branch")
            space = await self.begin(
                str(session["ticket_id"]), None if branch is None else str(branch)
            )
            steps = cast(Sequence[Mapping[str, Any]], session.get("steps") or ())
            ready = False
            for step in steps[:MAX_STEPS]:
                tool = str(step["tool"])
                args = cast(Mapping[str, Any], step.get("args") or {})
                if tool == ROBOT_STEP:
                    # Um robô da bancada que o script já achou na vista: o id e o módulo vêm no
                    # passo. O resultado não muda a entrega: o script não sabe ler o que ele disse.
                    robot, module = str(args.get("robo") or ""), str(args.get("modulo") or "")
                    given = cast(Sequence[Any], args.get("argumentos") or ())
                    if robot and module:
                        await self.robot(space, robot, module, [str(a) for a in given])
                    continue
                await self.step(space, tool, args, harness=SCRIPT)
                if tool == "pronto":
                    ready = True
                    break
            if not ready:
                return dict(proposal)  # a sessão acabou sem pronto: a entrega vai sem patch
            given = cast(Sequence[Any] | None, session.get("clearance"))
            clearance = None if given is None else [str(c) for c in given]
            return await self.finish(space, proposal, stamp, clearance)
        except (WorkshopError, OSError) as error:
            # A oficina caiu (o clone, o ambiente Python): o dev diz, como na sessão da mente, e o
            # mundo segue. Antes, o erro derrubava o controlador e, com ele, o sandbox (19/nov).
            why = " ".join(str(error).split())
            return {
                "action": "say",
                "params": {"text": "Não consegui trabalhar no pedido: a oficina falhou."},
                "intent": f"a oficina falhou: {why}"[:500],
            }
