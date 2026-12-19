"""A oficina local (ADR-0055, ADR-0080; o plano do M24, §3): um clone raso do repositório por
pedido, em `data/oficina/<mundo>/<pedido>/`, com as oito ferramentas e os limites delas.

- **O clone é isolado:** tem o próprio `.git` (um `git clone` pelo `file://`, e não uma worktree,
  que dividiria o `.git` com o repositório de verdade). Nele não há `.env`, `data/` nem `privado/`,
  que estão fora do git.
- **O ambiente Python** sai do cache do `uv`, sem rede (`uv sync --offline --frozen`).
- **Os caminhos:** toda ferramenta resolve o caminho e recusa o que sai do espaço, inclusive por
  link simbólico, e o que entra no `.git`.
- **Os testes** rodam sob o `sandbox-exec` do macOS: sem rede, escrita só no espaço, e um ambiente
  sem segredos (só o `PATH` e um `HOME` dentro do espaço).
"""

import asyncio
import contextlib
import os
import re
import shutil
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from campsverso_adapters import workshop_files as files
from campsverso_adapters.workshop_base import Moved, branch_tip, move_base
from campsverso_ports import Patch, PatchSummary, ToolResult, WorkshopError

MAX_TEST_LINES = 60
MAX_WHOLE_LINES = 400  # a saída inteira de um robô, quando o controlador a lê (o briefing)
MAX_DIFF_LINES = 400
TEST_SECONDS = 120.0
# O que fica do espaço fora do diff: a casa e o temporário dos testes.
LOCAL = ".oficina"
# Os robôs da bancada (o plano do M24, §4): um módulo Python, com poucos argumentos curtos.
ROBOT_MODULE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")
MAX_ROBOT_ARGS = 20
MAX_ROBOT_ARG = 300
_SUMMARY = re.compile(r"(\d+) (passed|failed|error|errors|skipped|xfailed|xpassed)")
_PLURAL = {"passed": "passaram", "failed": "falharam", "error": "erro", "errors": "erros"}
# O tempo que o pytest mede ("2 passed in 0.03s", ou "in 61.00s (0:01:01)"). Ele sai do que a
# ferramenta devolve, como o da própria oficina: o texto do mesmo passo fica igual de uma vez para
# outra, e a fita do escritório reproduz o dia (20/nov). O tempo vai no fato do passo.
_TOOK = re.compile(r" in \d+(?:\.\d+)?s(?: \(\d+:\d\d:\d\d\))?")


def steady(output: str) -> str:
    """A saída sem os tempos medidos: igual a cada vez que o mesmo código roda."""
    return _TOOK.sub("", output)


def robot_sandbox_profile(workspace: Path, temp: Path) -> str:
    """O perfil do `sandbox-exec`: tudo, menos a rede, a escrita fora do espaço e abrir um programa
    de fora pelo `open`, que rodaria sem o cercado (ADR-0095): o testador roda o código do dev."""
    return (
        "(version 1)\n"
        "(allow default)\n"
        "(deny network*)\n"
        "(deny lsopen)\n"
        "(deny file-write*)\n"
        f'(allow file-write* (subpath "{workspace}") (subpath "{temp}")'
        ' (literal "/dev/null") (literal "/dev/tty") (subpath "/dev/fd"))\n'
    )


# Onde o uv da máquina guarda o cache e os Pythons. O setup-uv do CI põe os dois fora do HOME e
# avisa por estas variáveis; sem elas, o `uv sync --offline` do espaço não achava nada, o
# controlador caía e o teste do escritório no navegador falhava só no CI (19/nov). Uma lista
# fechada: variáveis como UV_PROJECT_ENVIRONMENT mandariam o espaço instalar no ambiente da máquina.
UV_PLACES = (
    "UV_CACHE_DIR",
    "UV_PYTHON_INSTALL_DIR",
    "UV_PYTHON_CACHE_DIR",
    "XDG_CACHE_HOME",
    "XDG_DATA_HOME",
)


def sync_env(environ: Mapping[str, str]) -> dict[str, str]:
    """O ambiente do `uv sync` do espaço: o PATH, o HOME e onde o uv guarda o cache e os Pythons."""
    env = {"PATH": environ.get("PATH", "/usr/bin:/bin"), "HOME": str(Path.home())}
    env.update({name: environ[name] for name in UV_PLACES if name in environ})
    return env


def tests_result(code: int, output: str, path: str, seconds: float) -> ToolResult:
    """O resultado do `pytest`, a partir da saída já sem os tempos e sem as pastas da máquina:
    a linha do resumo e as falhas (ou o começo da saída), até 60 linhas."""
    if code == -1:
        text = f"os testes passaram de {int(seconds)} s e foram parados"
        return ToolResult(False, text, "rodando os testes: tempo esgotado", path)
    lines = output.splitlines()
    # A linha do resumo do pytest ("1 failed, 2 passed in 0.1s"), a última que aparece; o `-q`
    # do repositório e um outro somados a escondiam.
    last = next((line for line in reversed(lines) if _SUMMARY.search(line)), "")
    counts = {kind: int(n) for n, kind in _SUMMARY.findall(last)}
    failures = [line for line in lines if line.startswith(("FAILED", "ERROR", "E "))]
    tail = "\n".join((failures or lines)[:MAX_TEST_LINES])
    parts = [f"{n} {_PLURAL.get(kind, kind)}" for kind, n in counts.items()]
    summary = "rodando os testes: " + (", ".join(parts) or f"saída {code}")
    text = f"{summary}\n{tail}".rstrip()
    return ToolResult(code == 0, text, summary, path)


def robot_refusal(module: str, args: Sequence[str]) -> ToolResult | None:
    """A recusa de um robô antes de rodar: o módulo que não é um nome Python, ou argumentos
    demais ou longos demais."""
    line = f"chamando o robô {module}"
    if not ROBOT_MODULE.fullmatch(module):
        return ToolResult(False, f"{module!r} não é um módulo Python", f"{line}: recusado")
    if len(args) > MAX_ROBOT_ARGS or any(len(a) > MAX_ROBOT_ARG or "\0" in a for a in args):
        text = f"até {MAX_ROBOT_ARGS} argumentos, de até {MAX_ROBOT_ARG} caracteres"
        return ToolResult(False, text, f"{line}: recusado")
    return None


def robot_result(module: str, code: int, output: str, whole: bool, seconds: float) -> ToolResult:
    """O resultado de um robô: a saída inteira até 60 linhas, ou as últimas, onde fica o resumo;
    com `whole`, as primeiras 400."""
    line = f"chamando o robô {module}"
    if code == -1:
        text = f"o robô passou de {int(seconds)} s e foi parado"
        return ToolResult(False, text, f"{line}: tempo esgotado")
    lines = output.splitlines()
    if whole:
        shown = lines[:MAX_WHOLE_LINES]
    else:
        shown = lines if len(lines) <= MAX_TEST_LINES else lines[-MAX_TEST_LINES:]
    summary = f"{line}: saída {code}"
    text = f"{summary}\n" + "\n".join(shown)
    return ToolResult(code == 0, text.rstrip(), summary)


def numstat(base: str, out: str) -> PatchSummary:
    """O resumo de uma entrega, lido do `git diff --numstat`."""
    names: list[str] = []
    added = removed = 0
    for row in out.splitlines():
        plus, minus, name = row.split("\t", 2)
        names.append(name)
        added += int(plus) if plus.isdigit() else 0
        removed += int(minus) if minus.isdigit() else 0
    return PatchSummary(base, tuple(names), added, removed)


def diff_result(text: str, summary: PatchSummary) -> ToolResult:
    """O `ver_mudancas`: o diff até 400 linhas e a linha da tela com as contagens."""
    lines = text.splitlines()
    shown = "\n".join(lines[:MAX_DIFF_LINES])
    more = f"\n... o diff tem {len(lines)} linhas" if len(lines) > MAX_DIFF_LINES else ""
    counts = f"{len(summary.files)} arquivo(s), +{summary.added} -{summary.removed}"
    return ToolResult(True, (shown + more) or "nenhuma mudança", f"vendo as mudanças: {counts}")


async def _run(
    args: Sequence[str],
    cwd: Path,
    env: dict[str, str] | None = None,
    timeout: float | None = None,
) -> tuple[int, str]:
    process = await asyncio.create_subprocess_exec(
        *args,
        cwd=cwd,
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    try:
        out, _ = await asyncio.wait_for(process.communicate(), timeout)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            process.kill()
        await process.wait()
        return -1, ""
    return int(process.returncode or 0), out.decode("utf-8", errors="replace")


class LocalWorkspace:
    """Um espaço de trabalho aberto: o clone de um pedido."""

    def __init__(
        self,
        root: Path,
        ticket_id: str,
        base: str,
        *,
        python: Path | None = None,
        sandbox: bool = True,
        test_seconds: float = TEST_SECONDS,
        moved: Moved | None = None,
    ) -> None:
        self._root = root.resolve()
        self._ticket_id = ticket_id
        self._base = base
        self.moved = moved  # a base nova na abertura (o plano do M32, §4)
        self._python = python or self._root / ".venv" / "bin" / "python"
        self._sandbox = sandbox
        self._test_seconds = test_seconds
        # Os caminhos desta máquina que a saída de um processo pode trazer (um traceback): o espaço
        # vira `.`, e o Python de fora do espaço, `<python>`. A saída fica igual em outra máquina e
        # em outra pasta (a fita do escritório), e o modelo não vê as pastas de quem roda.
        prefixes = {self._python.parent.parent, Path(sys.prefix), Path(sys.base_prefix)}
        self._hidden = [(f"{self._root}/", ""), (str(self._root), ".")] + [
            (f"{path}/", "<python>/")
            for prefix in sorted(prefixes, key=lambda p: -len(str(p)))
            for path in dict.fromkeys((prefix.resolve(), prefix))
        ]

    def _plain(self, output: str) -> str:
        """A saída de um processo sem os tempos medidos e sem as pastas desta máquina."""
        text = steady(output)
        for path, shown in self._hidden:
            text = text.replace(path, shown)
        return text

    @property
    def ticket_id(self) -> str:
        return self._ticket_id

    @property
    def base(self) -> str:
        return self._base

    @property
    def root(self) -> Path:
        return self._root

    # ------------------------------------------------------------- os caminhos

    def _resolve(self, path: str) -> Path | None:
        return files.resolve(self._root, path)

    def _relative(self, path: Path) -> str:
        return str(path.relative_to(self._root)) or "."

    def _refuse(self, path: str) -> ToolResult:
        return ToolResult(False, f"{path}: fora do espaço de trabalho", f"recusado: {path}", path)

    # ------------------------------------------------------------- as ferramentas

    async def list_files(self, path: str = ".") -> ToolResult:
        return ToolResult(*files.list_files(self._root, path))

    async def read(self, path: str, start: int = 1, end: int | None = None) -> ToolResult:
        return ToolResult(*files.read(self._root, path, start, end))

    async def search(self, pattern: str, path: str = ".") -> ToolResult:
        return ToolResult(*files.search(self._root, pattern, path))

    async def write(self, path: str, content: str) -> ToolResult:
        return ToolResult(*files.write(self._root, path, content))

    async def edit(self, path: str, old: str, new: str) -> ToolResult:
        return ToolResult(*files.edit(self._root, path, old, new))

    async def run_tests(self, path: str = ".") -> ToolResult:
        where = self._resolve(path)
        if where is None:
            return self._refuse(path)
        home, temp = self._root / LOCAL / "home", self._root / LOCAL / "tmp"
        home.mkdir(parents=True, exist_ok=True)
        temp.mkdir(parents=True, exist_ok=True)
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(home),
            "TMPDIR": str(temp),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TZ": "UTC",
            # Largo: o resumo do pytest corta a mensagem na largura, e um caminho cortado escapava
            # da troca por `.` (`_plain`).
            "COLUMNS": "240",
        }
        command = [
            str(self._python),
            "-m",
            "pytest",
            self._relative(where),
            "-p",
            "no:cacheprovider",
            "--no-header",
            "--maxfail=20",
        ]
        if self._sandbox:
            command = [
                "/usr/bin/sandbox-exec",
                "-p",
                robot_sandbox_profile(self._root, temp),
                *command,
            ]
        code, out = await _run(command, self._root, env, self._test_seconds)
        return tests_result(code, self._plain(out), path, self._test_seconds)

    async def run_robot(
        self, module: str, args: Sequence[str] = (), *, whole: bool = False
    ) -> ToolResult:
        """Um robô da bancada: `python -m <module> <args>`, no espaço, sem rede e sem escrever
        fora dele, até o limite de tempo dos testes. A saída volta inteira até 60 linhas; mais
        que isso, as últimas, onde fica o resumo. Com `whole`, as primeiras 400."""
        given = [str(a) for a in args]
        refused = robot_refusal(module, given)
        if refused is not None:
            return refused
        home, temp = self._root / LOCAL / "home", self._root / LOCAL / "tmp"
        home.mkdir(parents=True, exist_ok=True)
        temp.mkdir(parents=True, exist_ok=True)
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(home),
            "TMPDIR": str(temp),
            "PYTHONDONTWRITEBYTECODE": "1",
            "TZ": "UTC",
            # Largo: o resumo do pytest corta a mensagem na largura, e um caminho cortado escapava
            # da troca por `.` (`_plain`).
            "COLUMNS": "240",
            # O pyright de um robô não pergunta ao PyPI por uma versão nova (ADR-0090).
            "PYRIGHT_PYTHON_IGNORE_WARNINGS": "1",
        }
        command = [str(self._python), "-m", module, *given]
        if self._sandbox:
            command = [
                "/usr/bin/sandbox-exec",
                "-p",
                robot_sandbox_profile(self._root, temp),
                *command,
            ]
        code, out = await _run(command, self._root, env, self._test_seconds)
        return robot_result(module, code, self._plain(out), whole, self._test_seconds)

    async def _git(self, *args: str) -> str:
        code, out = await _run(["git", "-C", str(self._root), *args], self._root)
        if code != 0:
            raise WorkshopError(f"git {' '.join(args)}: {out.strip()}")
        return out

    async def diff(self) -> ToolResult:
        return diff_result(await self._full_diff(), await self._numstat())

    async def _full_diff(self) -> str:
        await self._git("add", "-A", "-N")  # os arquivos novos entram no diff
        return await self._git("diff", "--no-color", "--no-ext-diff", self._base)

    async def _numstat(self) -> PatchSummary:
        await self._git("add", "-A", "-N")
        return numstat(self._base, await self._git("diff", "--numstat", self._base))

    async def patch(self) -> Patch:
        return Patch(await self._full_diff(), await self._numstat())


class LocalWorkshop:
    """A oficina na máquina: os espaços em `root/<mundo>/<pedido>/`, clonados de `repo`."""

    def __init__(
        self,
        repo: Path,
        root: Path,
        *,
        python_env: bool = True,
        python: Path | None = None,
        sandbox: bool | None = None,
        test_seconds: float = TEST_SECONDS,
        remote: str | None = None,
    ) -> None:
        self._repo = repo.resolve()
        # De onde vem o ramo de um projeto (o M35): `origin`, num mundo que fala com o GitHub. Sem
        # ele (o demo, os testes), o pedido do projeto sai da versão que roda, como os outros.
        self._remote = remote
        # Absoluto: o clone roda a partir da pasta do mundo, e um caminho relativo (o `--data-dir`
        # do sandbox) criava o espaço aninhado dentro dela.
        self._root = root.resolve()
        self._python_env = python_env
        self._python = python
        # O `sandbox-exec` é do macOS; noutro sistema, os testes rodam sem ele (o CI).
        self._sandbox = sys.platform == "darwin" if sandbox is None else sandbox
        self._test_seconds = test_seconds

    def _where(self, worldid: str, ticket_id: str) -> Path:
        for part in (worldid, ticket_id):
            if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", part):
                raise WorkshopError(f"nome inválido para a oficina: {part!r}")
        return self._root / worldid / ticket_id

    async def open(self, worldid: str, ticket_id: str, branch: str | None = None) -> LocalWorkspace:
        where = self._where(worldid, ticket_id)
        moved: Moved | None = None
        tip: tuple[str, str] | None = None
        if branch is not None and self._remote is not None:
            tip = await branch_tip(self._repo, branch, self._remote)
        if (where / ".git").is_dir():
            moved = await self._follow(where, tip)
        else:
            where.parent.mkdir(parents=True, exist_ok=True)
            code, out = await _run(
                ["git", "clone", "--quiet", "--depth", "1", f"file://{self._repo}", str(where)],
                where.parent,
            )
            if code == 0 and tip is not None:  # a ponta do ramo do projeto
                code, out = await _run(
                    ["git", "fetch", "--quiet", "--depth", "1", f"file://{self._repo}", tip[0]],
                    where,
                )
                if code == 0:
                    code, out = await _run(
                        ["git", "checkout", "--quiet", "--detach", tip[1]], where
                    )
            if code != 0:
                shutil.rmtree(where, ignore_errors=True)  # a próxima volta começa do zero
                raise WorkshopError(f"o clone falhou: {out.strip()}")
            exclude = where / ".git" / "info" / "exclude"
            exclude.parent.mkdir(parents=True, exist_ok=True)
            with exclude.open("a", encoding="utf-8") as file:
                file.write(f"\n{LOCAL}/\n.venv/\n")
        # O ambiente confere o Python, e não só o `.git` (o plano do M32, §7): um sync que falhou
        # não deixa o espaço sem a `.venv` nas aberturas seguintes.
        stale = moved is not None and moved.sync  # a base nova trouxe outra trava
        if self._python_env and (stale or not (where / ".venv" / "bin" / "python").exists()):
            code, out = await _run(
                ["uv", "sync", "--offline", "--frozen", "--quiet"],
                where,
                sync_env(os.environ),
                600,
            )
            if code != 0:
                raise WorkshopError(f"o ambiente Python não subiu: {out.strip()[-500:]}")
        code, out = await _run(["git", "-C", str(where), "rev-parse", "HEAD"], where)
        if code != 0:
            raise WorkshopError(f"o espaço não tem commit: {out.strip()}")
        return LocalWorkspace(
            where,
            ticket_id,
            out.strip(),
            python=self._python,
            sandbox=self._sandbox,
            test_seconds=self._test_seconds,
            moved=moved,
        )

    async def _follow(self, where: Path, tip: tuple[str, str] | None = None) -> Moved | None:
        """O espaço que já existe vai para a base do repositório agora, se ela mudou (a troca de
        versão; o plano do M32, §4), ou para a ponta do ramo do projeto (`tip`). None quando não dá
        para saber a base nova."""
        ref = "HEAD" if tip is None else tip[0]
        code, out = await _run(["git", "-C", str(self._repo), "rev-parse", ref], self._repo)
        if code != 0:
            return None
        new = out.strip()

        async def git(args: Sequence[str]) -> tuple[bool, str]:
            code, out = await _run(["git", "-C", str(where), *args], where)
            return code == 0, out

        ok, base = await git(["rev-parse", "HEAD"])
        if not ok or base.strip() == new:
            return None
        ok, _ = await git(["fetch", "--quiet", "--depth", "1", f"file://{self._repo}", ref])
        if not ok:
            return None
        return await move_base(git, base.strip(), new)

    async def close(self, worldid: str, ticket_id: str) -> None:
        shutil.rmtree(self._where(worldid, ticket_id), ignore_errors=True)
