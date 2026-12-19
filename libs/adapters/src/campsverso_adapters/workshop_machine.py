"""A oficina no computador do dev (ADR-0096, decisões 7 e 8): o espaço de cada pedido mora lá
dentro, e o Mac só fala com ele pela porta do computador.

- **O repositório do dev é um só,** na casa dele (`~/campsverso`). Entra por um pacote do git
  (`git bundle`), que o Mac faz do próprio repositório e manda pela entrada padrão; numa base nova,
  um pacote novo e um `git fetch` lá dentro.
- **Cada pedido é uma worktree** desse repositório (`~/oficina/<mundo>/<pedido>`), no commit de
  base, que é o mesmo commit do Mac: o patch sai contra ele.
- **O ambiente Python** sai do cache do `uv` da imagem, sem rede (`uv sync --offline --frozen`).
- **As ferramentas de arquivo** rodam lá dentro, com o mesmo código da oficina local
  (`workshop_files.py`): os caminhos e os links simbólicos são resolvidos no computador.
- **Os testes e os robôs** rodam lá dentro, no computador sem internet: ele é o cercado, e o
  `sandbox-exec` do Mac sai do caminho.
- **O patch sai como texto** (`git diff` lá dentro). O Mac nunca roda o `git` num repositório do
  computador: um `.git/config` plantado rodaria comandos de quem o lê.

`root` é uma pasta do pedido no Mac, só com o que é da sessão (a conversa de um harness); o código
mora em `inside`, no computador.
"""

import asyncio
import inspect
import json
import re
import shutil
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath

from campsverso_adapters import workshop_files
from campsverso_adapters.workshop_base import Moved, branch_tip, move_base
from campsverso_adapters.workshop_local import (
    LOCAL,
    TEST_SECONDS,
    diff_result,
    numstat,
    robot_refusal,
    robot_result,
    steady,
    tests_result,
)
from campsverso_ports import Computer, Patch, PatchSummary, ToolResult, WorkshopError

FILES_SOURCE = inspect.getsource(workshop_files)
FILES_SECONDS = 60.0
# A semente do cache do uv (a imagem da receita, tools/computador/Dockerfile): o uv não abre um
# cache só de leitura, então a casa recebe uma cópia na primeira vez e quando as travas mudam.
UV_SEED = """
seed=/opt/campsverso/uv-cache
mark="${UV_CACHE_DIR:-$HOME/.cache/uv}/.campsverso-travas"
if [ -d "$seed" ] && ! cmp -s /opt/campsverso/travas.sha256 "$mark"; then
  mkdir -p "$(dirname "$mark")" && cp -a "$seed/." "$(dirname "$mark")/" &&
  cp /opt/campsverso/travas.sha256 "$mark"
fi
"""
_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")


async def _local(args: Sequence[str], cwd: Path) -> tuple[int, bytes]:
    """Um comando no Mac (só o `git` do repositório de verdade, nunca num do computador)."""
    process = await asyncio.create_subprocess_exec(
        *args, cwd=cwd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    out, err = await process.communicate()
    return int(process.returncode or 0), out if process.returncode == 0 else err


class MachineWorkspace:
    """O espaço de um pedido, aberto no computador do dev."""

    def __init__(
        self,
        computer: Computer,
        inside: PurePosixPath,
        root: Path,
        ticket_id: str,
        base: str,
        *,
        python: PurePosixPath,
        prefixes: Sequence[str] = (),
        test_seconds: float = TEST_SECONDS,
        moved: Moved | None = None,
    ) -> None:
        self._computer = computer
        self._inside = inside
        self._root = root
        self._ticket_id = ticket_id
        self._base = base
        self.moved = moved  # a base nova na abertura (o plano do M32, §4)
        self._python = python
        self._test_seconds = test_seconds
        # As pastas de lá de dentro que a saída de um processo pode trazer: o espaço vira `.`, e o
        # Python de fora dele, `<python>` (como na oficina local).
        self._hidden = [(f"{inside}/", ""), (str(inside), ".")] + [
            (f"{prefix}/", "<python>/") for prefix in sorted(set(prefixes), key=lambda p: -len(p))
        ]

    @property
    def ticket_id(self) -> str:
        return self._ticket_id

    @property
    def base(self) -> str:
        return self._base

    @property
    def root(self) -> Path:
        return self._root

    @property
    def inside(self) -> PurePosixPath:
        """A pasta do espaço lá dentro do computador."""
        return self._inside

    @property
    def computer(self) -> Computer:
        return self._computer

    @property
    def python(self) -> PurePosixPath:
        return self._python

    def _plain(self, output: str) -> str:
        text = steady(output)
        for path, shown in self._hidden:
            text = text.replace(path, shown)
        return text

    # ------------------------------------------------------------- as ferramentas de arquivo

    async def _files(self, tool: str, **args: object) -> ToolResult:
        ran = await self._computer.run(
            ["python3", "-I", "-c", FILES_SOURCE, str(self._inside), tool],
            stdin=json.dumps(args).encode("utf-8"),
            timeout=FILES_SECONDS,
        )
        try:
            data = json.loads(ran.output)
        except json.JSONDecodeError:
            line = f"{tool}: o computador não respondeu"
            return ToolResult(False, ran.output.strip()[-500:] or line, line)
        return ToolResult(bool(data["ok"]), str(data["text"]), str(data["summary"]), data["path"])

    async def list_files(self, path: str = ".") -> ToolResult:
        return await self._files("list_files", path=path)

    async def read(self, path: str, start: int = 1, end: int | None = None) -> ToolResult:
        return await self._files("read", path=path, start=start, end=end)

    async def search(self, pattern: str, path: str = ".") -> ToolResult:
        return await self._files("search", pattern=pattern, path=path)

    async def write(self, path: str, content: str) -> ToolResult:
        return await self._files("write", path=path, content=content)

    async def edit(self, path: str, old: str, new: str) -> ToolResult:
        return await self._files("edit", path=path, old=old, new=new)

    # ------------------------------------------------------------- os testes e os robôs

    async def _environment(self, extra: Mapping[str, str] | None = None) -> dict[str, str]:
        local = self._inside / LOCAL
        home, temp = local / "home", local / "tmp"
        await self._computer.run(["mkdir", "-p", str(home), str(temp)], timeout=FILES_SECONDS)
        return {
            "HOME": str(home),
            "TMPDIR": str(temp),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TZ": "UTC",
            # Largo: o resumo do pytest corta a mensagem na largura (como na oficina local).
            "COLUMNS": "240",
            **(extra or {}),
        }

    async def run_tests(self, path: str = ".") -> ToolResult:
        located = await self._files("locate", path=path)
        if not located.ok:
            return located
        command = [
            str(self._python),
            "-m",
            "pytest",
            located.text,
            "-p",
            "no:cacheprovider",
            "--no-header",
            "--maxfail=20",
        ]
        ran = await self._computer.run(
            command,
            workdir=self._inside,
            env=await self._environment(),
            timeout=self._test_seconds,
        )
        return tests_result(ran.code, self._plain(ran.output), path, self._test_seconds)

    async def run_robot(
        self, module: str, args: Sequence[str] = (), *, whole: bool = False
    ) -> ToolResult:
        given = [str(a) for a in args]
        refused = robot_refusal(module, given)
        if refused is not None:
            return refused
        # O pyright de um robô não pergunta ao PyPI por uma versão nova (ADR-0090).
        env = await self._environment({"PYRIGHT_PYTHON_IGNORE_WARNINGS": "1"})
        ran = await self._computer.run(
            [str(self._python), "-m", module, *given],
            workdir=self._inside,
            env=env,
            timeout=self._test_seconds,
        )
        return robot_result(module, ran.code, self._plain(ran.output), whole, self._test_seconds)

    # ------------------------------------------------------------- as mudanças

    async def _git(self, *args: str) -> str:
        ran = await self._computer.run(
            ["git", "-C", str(self._inside), *args], timeout=FILES_SECONDS
        )
        if not ran.ok:
            raise WorkshopError(f"git {' '.join(args)}: {ran.output.strip()}")
        return ran.output

    async def _full_diff(self) -> str:
        await self._git("add", "-A", "-N")  # os arquivos novos entram no diff
        return await self._git("diff", "--no-color", "--no-ext-diff", self._base)

    async def _numstat(self) -> PatchSummary:
        await self._git("add", "-A", "-N")
        return numstat(self._base, await self._git("diff", "--numstat", self._base))

    async def diff(self) -> ToolResult:
        return diff_result(await self._full_diff(), await self._numstat())

    async def patch(self) -> Patch:
        return Patch(await self._full_diff(), await self._numstat())


class MachineWorkshop:
    """A oficina de um dev no computador dele: os espaços em `~/oficina/<mundo>/<pedido>/`,
    worktrees do repositório que mora na casa dele, vindo de `repo` (o repositório do Mac)."""

    def __init__(
        self,
        computer: Computer,
        repo: Path,
        root: Path,
        *,
        python_env: bool = True,
        python: PurePosixPath | None = None,
        test_seconds: float = TEST_SECONDS,
        sync_env: Mapping[str, str] | None = None,
        remote: str | None = None,
    ) -> None:
        self._computer = computer
        self._repo = repo.resolve()
        self._remote = remote  # de onde vem o ramo de um projeto (o M35), como na oficina local
        self._root = root.resolve()
        self._python_env = python_env
        self._python = python
        self._test_seconds = test_seconds
        self._sync_env = dict(sync_env or {})

    @property
    def computer(self) -> Computer:
        return self._computer

    @property
    def repository(self) -> PurePosixPath:
        """O repositório do dev, na casa dele."""
        return self._computer.home / "campsverso"

    def _inside(self, worldid: str, ticket_id: str) -> PurePosixPath:
        for part in (worldid, ticket_id):
            if not _NAME.fullmatch(part):
                raise WorkshopError(f"nome inválido para a oficina: {part!r}")
        return self._computer.home / "oficina" / worldid / ticket_id

    async def _run(
        self,
        argv: Sequence[str],
        what: str,
        *,
        timeout: float = 120,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
        stdin: bytes | None = None,
    ) -> str:
        ran = await self._computer.run(argv, workdir=workdir, env=env, stdin=stdin, timeout=timeout)
        if not ran.ok:
            raise WorkshopError(f"{what}: {ran.output.strip()[-500:]}")
        return ran.output

    async def _head(self) -> str:
        code, out = await _local(["git", "-C", str(self._repo), "rev-parse", "HEAD"], self._repo)
        if code != 0:
            raise WorkshopError(f"o repositório não tem commit: {out.decode(errors='replace')}")
        return out.decode().strip()

    async def _bring(self, commit: str, ref: str = "HEAD") -> None:
        """Põe o commit no repositório do dev, por um pacote do git, se ele ainda não está lá."""
        repo = self.repository
        # Na casa, e não no /tmp: no computador falso, o /tmp é o do Mac, dividido entre os testes.
        bundle_path = self._computer.home / ".campsverso.bundle"
        has = await self._computer.run(
            ["git", "-C", str(repo), "cat-file", "-e", f"{commit}^{{commit}}"], timeout=60
        )
        if has.ok:
            return
        code, bundle = await _local(
            ["git", "-C", str(self._repo), "bundle", "create", "--quiet", "-", ref], self._repo
        )
        if code != 0:
            raise WorkshopError(f"o pacote do git falhou: {bundle.decode(errors='replace')}")
        await self._run(
            ["sh", "-c", 'cat > "$1"', "sh", str(bundle_path)], "o pacote não entrou", stdin=bundle
        )
        exists = await self._computer.run(["test", "-d", str(repo / ".git")], timeout=60)
        if not exists.ok:
            await self._run(["git", "init", "-q", str(repo)], "o repositório não nasceu")
            exclude = repo / ".git" / "info" / "exclude"
            await self._run(
                [
                    "sh",
                    "-c",
                    'mkdir -p "$(dirname "$1")" && printf "%s\\n" "$2" "$3" >> "$1"',
                    "sh",
                    str(exclude),
                    f"{LOCAL}/",
                    ".venv/",
                ],
                "o exclude não foi escrito",
            )
        await self._run(
            ["git", "-C", str(repo), "fetch", "--quiet", str(bundle_path), ref],
            "o pacote não foi lido",
            timeout=600,
        )
        await self._computer.run(["rm", "-f", str(bundle_path)], timeout=60)

    async def _prefixes(self, python: PurePosixPath) -> list[str]:
        ran = await self._computer.run(
            [str(python), "-I", "-c", "import sys; print(sys.prefix); print(sys.base_prefix)"],
            timeout=60,
        )
        return [line for line in ran.output.splitlines() if line.startswith("/")] if ran.ok else []

    async def open(
        self, worldid: str, ticket_id: str, branch: str | None = None
    ) -> MachineWorkspace:
        inside = self._inside(worldid, ticket_id)
        tip: tuple[str, str] | None = None
        if branch is not None and self._remote is not None:  # o ramo do projeto (o M35)
            tip = await branch_tip(self._repo, branch, self._remote)
        await self._computer.start()
        there = await self._computer.run(["test", "-e", str(inside / ".git")], timeout=60)
        moved: Moved | None = None
        if there.ok:
            moved = await self._follow(inside, tip)
        else:
            ref, commit = tip or ("HEAD", await self._head())
            await self._bring(commit, ref)
            await self._run(["mkdir", "-p", str(inside.parent)], "a pasta da oficina não nasceu")
            await self._run(
                [
                    "git",
                    "-C",
                    str(self.repository),
                    "worktree",
                    "add",
                    "--quiet",
                    "--detach",
                    str(inside),
                    commit,
                ],
                "o espaço não nasceu",
            )
        # O ambiente confere o Python, e não só o `.git` (o plano do M32, §7): em 12/dez, um sync
        # que falhou deixou o espaço sem a `.venv`, e toda abertura seguinte pulava o sync; os
        # robôs da bancada saíam com 127.
        if self._python_env:
            venv = await self._computer.run(
                ["test", "-x", str(inside / ".venv" / "bin" / "python")], timeout=60
            )
            if not venv.ok or (
                moved is not None and moved.sync
            ):  # ou a base nova trouxe outra trava
                await self._run(["sh", "-c", UV_SEED], "a semente do cache do uv não entrou")
                await self._run(
                    ["uv", "sync", "--offline", "--frozen", "--quiet"],
                    "o ambiente Python não subiu (a imagem pode precisar ser reconstruída)",
                    timeout=600,
                    workdir=inside,
                    env=self._sync_env,
                )
        base = await self._run(["git", "-C", str(inside), "rev-parse", "HEAD"], "sem commit")
        local = self._root / worldid / ticket_id
        local.mkdir(parents=True, exist_ok=True)
        python = self._python or (
            inside / ".venv" / "bin" / "python" if self._python_env else PurePosixPath("python3")
        )
        return MachineWorkspace(
            self._computer,
            inside,
            local,
            ticket_id,
            base.strip(),
            python=python,
            prefixes=await self._prefixes(python),
            test_seconds=self._test_seconds,
            moved=moved,
        )

    async def _follow(
        self, inside: PurePosixPath, tip: tuple[str, str] | None = None
    ) -> Moved | None:
        """O espaço que já existe vai para a base do repositório agora, se ela mudou (a troca de
        versão; o plano do M32, §4), ou para a ponta do ramo do projeto (`tip`): o commit novo
        entra no repositório do dev pelo pacote."""

        async def git(args: Sequence[str]) -> tuple[bool, str]:
            ran = await self._computer.run(["git", "-C", str(inside), *args], timeout=120)
            return ran.ok, ran.output

        ok, base = await git(["rev-parse", "HEAD"])
        ref, new = tip or ("HEAD", await self._head())
        if not ok or base.strip() == new:
            return None
        await self._bring(new, ref)
        return await move_base(git, base.strip(), new)

    async def close(self, worldid: str, ticket_id: str) -> None:
        inside = self._inside(worldid, ticket_id)
        await self._computer.run(
            ["git", "-C", str(self.repository), "worktree", "remove", "--force", str(inside)],
            timeout=120,
        )
        await self._computer.run(["rm", "-rf", str(inside)], timeout=120)
        shutil.rmtree(self._root / worldid / ticket_id, ignore_errors=True)
