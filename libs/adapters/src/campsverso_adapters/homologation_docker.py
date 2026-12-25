"""O computador da homologação no motor do Docker (o M35, ADR-0106, decisão 10): a ponta do ramo de
um projeto, de pé, num contêiner da mesma imagem dos devs.

- **O contêiner** nasce de novo a cada ponta, sem internet, sem chave, sem pasta do Mac e com os
  mesmos freios do computador do dev (`computer_docker.py`). O código entra por um `git archive` do
  commit, pela entrada padrão.
- **O que roda lá dentro,** em ordem: a preparação (o `uv sync`, o `pnpm install` e a tela, do cache
  da imagem), os testes da tela do escritório (o Playwright, com a pilha própria deles), os testes
  da tela do projeto, se o plano os diz, o gabarito do projeto, quando todos os pedidos dele estão
  na ponta, e o mundo de demonstração, sem modelo, que fica de pé para o proprietário testar.
- **O mundo** é o que o plano aprovado diz (ADR-0109) ou, sem ele, o demo do escritório. Até o
  arquivo dele entrar no ramo, sobe o demo; na ponta final, a falta dele é uma falha.
- **A tela** sai por uma porta só, em `127.0.0.1`, pela entrada (`homologation_gate.py`), que tira
  os cookies do escritório vivo de cada pedido.

O que falha lá dentro é do ramo (`Failed`). O que falha em volta, como o Docker parado ou a imagem
de outras travas, não é (`HomologationUnavailableError`): o supervisor tenta de novo depois.
"""

import asyncio
import base64
import contextlib
import hashlib
import inspect
import json
import re
import shlex
import urllib.request
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from campsverso_adapters import computer_porteira, homologation_gate
from campsverso_adapters.computer_image import LOCKS, lock_digest

HOME = "/home/dev"
PROJECT = f"{HOME}/projeto"
USER = "1000:1000"
GATE_USER = "65534:65534"
DEMO_PORT = 8765  # o gateway do mundo de demonstração, só dentro do contêiner
INNER_PORT = 8766  # o repasse de dentro, para a entrada alcançar o gateway
LABEL = "campsverso.homologacao=1"
REPORT_MAX = 600

# O código chega sem o `.git`, e a oficina do dev-script abre clonando o repositório: o commit é só
# deste contêiner.
PREPARE = """
set -e
cd ~/projeto
git init -q -b main && git add -A
git -c user.name=homologacao -c user.email=homologacao@localhost commit -q -m ponta
mkdir -p ~/.cache/uv && cp -a /opt/campsverso/uv-cache/. ~/.cache/uv/
uv sync --offline --frozen
pnpm install --frozen-lockfile --frozen-store
pnpm -s --filter @campsverso/ui build
mkdir -p .tools/bin && ln -sf "$(command -v nats-server)" .tools/bin/nats-server
"""
TESTS = """
cd ~/projeto/apps/ui
CI=1 CAMPSVERSO_E2E_SO=escritorio pnpm exec playwright test --reporter list --max-failures 1
"""
DEMO_WORLD = "office-campsverso-demo"


def own_tests(group: str) -> str:
    """Os testes da tela do projeto, no grupo que o plano diz."""
    return f"""
cd ~/projeto/apps/ui
CI=1 CAMPSVERSO_E2E_SO={shlex.quote(group)} pnpm exec playwright test --reporter list \\
  --max-failures 1
"""


def gabarito_screen(world: str) -> str:
    return f"""
cd ~/projeto/apps/ui
export CI=1 CAMPSVERSO_E2E_SO=gabarito CAMPSVERSO_E2E_MUNDO={shlex.quote(world)}
pnpm exec playwright test --project gabarito --reporter list --max-failures 1
"""


def gabarito_script(world: str) -> str:
    return f"""
cd ~/projeto
CAMPSVERSO_E2E_MUNDO={shlex.quote(world)} uv run --locked python ~/gabarito.py
"""


def demo(world: str) -> str:
    return f"""
cd ~/projeto
exec uv run --locked python -m campsverso_testkit.sandbox \\
  --world {shlex.quote(f"config/worlds/{world}.yaml")} --out ~/demo --port {DEMO_PORT} \\
  > ~/demo.log 2>&1
"""


PHOTO = f"""
import {{ chromium }} from "@playwright/test";
const browser = await chromium.launch({{ args: ["--enable-unsafe-swiftshader"] }});
try {{
  const page = await browser.newPage({{ viewport: {{ width: 1300, height: 900 }} }});
  await page.goto("http://127.0.0.1:{DEMO_PORT}/");
  await page.locator("canvas").first().waitFor({{ timeout: 45000 }});
  const understood = page.getByRole("button", {{ name: "Entendi" }});
  await understood.click({{ timeout: 5000 }}).catch(() => undefined);
  await page.waitForTimeout(4000);
  console.log("FOTO:" + (await page.screenshot({{ type: "png" }})).toString("base64"));
}} finally {{
  await browser.close();
}}
"""
_WORLD = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")  # o nome de um arquivo de config/worlds/
_TESTS = re.compile(r"[a-z][a-z0-9_]*")
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


class HomologationUnavailableError(Exception):
    """O computador da homologação não pôde julgar a ponta: o motivo não é do ramo."""


SCREEN_GABARITO, SCRIPT_GABARITO = "gabarito.spec.ts", "gabarito.py"


@dataclass(frozen=True, slots=True)
class HomologationSettings:
    image: str
    repo: Path  # o repositório de trabalho, de onde sai o commit
    photos: Path  # a foto de cada ponta que passou
    # <projeto>/gabarito.spec.ts, na tela, e gabarito.py, um roteiro: um, outro ou os dois. Ficam
    # fora do git: os devs não os veem.
    gabaritos: Path | None = None
    port: int = 8767
    remote: str = "origin"
    name: str = "campsverso-homologacao"
    memory: str = "3g"
    cpus: str = "3"
    docker: tuple[str, ...] = ("docker",)
    prepare_seconds: float = 900.0
    tests_seconds: float = 1200.0
    ready_seconds: float = 180.0


@dataclass(frozen=True, slots=True)
class Failed:
    """O passo que falhou, e o que ele disse, para quem conserta."""

    step: str
    report: str


@dataclass(frozen=True, slots=True)
class Passed:
    photo: Path | None  # sem foto, a homologação vale do mesmo jeito


def readable(output: str, limit: int = REPORT_MAX) -> str:
    """O fim da saída de um passo, sem as cores; a dos testes, a partir da primeira falha."""
    text = _ANSI.sub("", output).replace("\r", "")
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    first = next((i for i, line in enumerate(lines) if re.match(r"\s*1\) ", line)), None)
    if first is not None:
        return "\n".join(line.strip() for line in lines[first:])[:limit].strip()
    return "\n".join(lines)[-limit:].strip()


class DockerHomologation:
    def __init__(self, settings: HomologationSettings) -> None:
        self._s = settings
        self._volume = f"{settings.name}-casa"
        self._inside = f"{settings.name}-interna"
        self._outside = f"{settings.name}-saida"
        self._gate = f"{settings.name}-entrada"

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._s.port}"

    # ------------------------------------------------------------- os comandos

    async def _run(
        self, argv: Sequence[str], *, stdin: bytes | None = None, timeout: float = 120.0
    ) -> tuple[int, bytes]:
        process = await asyncio.create_subprocess_exec(
            *argv,
            stdin=asyncio.subprocess.DEVNULL if stdin is None else asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        try:
            out, _ = await asyncio.wait_for(process.communicate(stdin), timeout)
        except (TimeoutError, asyncio.CancelledError) as error:
            with contextlib.suppress(ProcessLookupError):
                process.kill()
            await process.wait()
            if isinstance(error, asyncio.CancelledError):
                raise
            return 124, b""
        return int(process.returncode or 0), out

    async def _docker(self, *args: str, stdin: bytes | None = None, timeout: float = 120.0) -> str:
        code, out = await self._run([*self._s.docker, *args], stdin=stdin, timeout=timeout)
        if code != 0:
            said = out.decode(errors="replace").strip()[-300:]
            raise HomologationUnavailableError(f"docker {args[0]}: {said or 'não respondeu'}")
        return out.decode(errors="replace")

    async def _git(self, *args: str) -> bytes:
        code, out = await self._run(["git", "-C", str(self._s.repo), *args], timeout=300)
        if code != 0:
            raise HomologationUnavailableError(
                f"git {args[0]}: {out.decode(errors='replace')[-300:]}"
            )
        return out

    async def _step(self, script: str, seconds: float) -> tuple[bool, str]:
        """Um passo lá dentro, com o limite também lá dentro: parar o `docker exec` no Mac não para
        o processo do contêiner."""
        inside = ["timeout", "-k", "10", str(int(seconds)), "bash", "-s"]
        argv = [*self._s.docker, "exec", "-i", self._s.name, *inside]
        code, out = await self._run(argv, stdin=script.encode(), timeout=seconds + 30)
        text = out.decode(errors="replace")
        if code != 0 and not await self._running():
            raise HomologationUnavailableError("o contêiner da homologação parou no meio")
        if code in (124, 137):
            text += f"\npassou de {seconds / 60:.0f} minutos"
        return code == 0, text

    async def _running(self) -> bool:
        with contextlib.suppress(HomologationUnavailableError):
            state = await self._docker("inspect", "-f", "{{.State.Running}}", self._s.name)
            return state.strip() == "true"
        return False

    # ------------------------------------------------------------- o contêiner

    async def _check_image(self, head: str) -> None:
        """A imagem tem o navegador e os pacotes das travas do commit: sem isso, a preparação
        falharia sem internet, e a culpa não seria do ramo. Um pacote do próprio repositório, como
        o cartucho que o projeto traz, não pede outra imagem (`lock_digest`)."""
        show = "cat /opt/campsverso/travas.sha256; command -v chrome-headless-shell"
        said = await self._docker(
            "run", "--rm", "--network", "none", "--entrypoint", "sh", self._s.image, "-c", show
        )
        if "chrome-headless-shell" not in said:
            raise HomologationUnavailableError("a imagem do computador não tem o navegador")
        for name in LOCKS:
            wanted = lock_digest(name, await self._git("show", f"{head}:{name}"))
            if f"{wanted}  {name}" not in said:
                raise HomologationUnavailableError(f"a imagem do computador é de outro {name}")

    def _hardening(self, user: str) -> list[str]:
        return [
            "--user", user, "--init", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--read-only", "--label", LABEL,
        ]  # fmt: skip

    async def remove(self) -> None:
        """Tira a homologação inteira: os contêineres, a casa e as redes, só os dela."""
        for args in (
            ("rm", "-f", self._s.name, self._gate),
            ("volume", "rm", "-f", self._volume),
            ("network", "rm", self._inside),
            ("network", "rm", self._outside),
        ):
            with contextlib.suppress(HomologationUnavailableError):
                await self._docker(*args)

    async def _create(self, head: str) -> None:
        s = self._s
        await self.remove()
        await self._docker(
            "network", "create", "--internal", "--label", LABEL,
            "-o", "com.docker.network.bridge.gateway_mode_ipv4=isolated", self._inside,
        )  # fmt: skip
        await self._docker("network", "create", "--label", LABEL, self._outside)
        await self._docker("volume", "create", "--label", LABEL, self._volume)
        await self._docker(
            "run", "--rm", "--network", "none", "--cap-drop", "ALL", "--cap-add", "CHOWN",
            "--user", "0:0", "-v", f"{self._volume}:{HOME}", "--entrypoint", "chown", s.image,
            USER, HOME,
        )  # fmt: skip
        await self._docker(
            "run", "-d", "--name", s.name, *self._hardening(USER),
            "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=1g",  # noqa: S108 — o /tmp do contêiner
            "--memory", s.memory, "--cpus", s.cpus, "--pids-limit", "2048",
            "--network", self._inside, "-v", f"{self._volume}:{HOME}", "-e", f"HOME={HOME}",
            "--entrypoint", "sleep", s.image, "infinity",
        )  # fmt: skip
        code = await self._git("archive", "--format=tar", head)
        await self._docker("exec", s.name, "mkdir", "-p", PROJECT)
        await self._docker(
            "exec", "-i", s.name, "tar", "-x", "-C", PROJECT, stdin=code, timeout=300
        )

    async def _open(self, world: str) -> None:
        """Sobe o mundo de demonstração e a entrada dele em `127.0.0.1`."""
        s = self._s
        await self._docker("exec", "-d", s.name, "bash", "-c", demo(world))
        await self._docker(
            "exec", "-d", s.name, "python3", "-I", "-c", inspect.getsource(computer_porteira),
            str(INNER_PORT), "127.0.0.1", str(DEMO_PORT),
        )  # fmt: skip
        await self._docker(
            "create", "--name", self._gate, *self._hardening(GATE_USER),
            "--memory", "128m", "--pids-limit", "64",
            "--network", self._outside, "-p", f"127.0.0.1:{s.port}:{s.port}",
            "--entrypoint", "python3", s.image, "-I", "-c", inspect.getsource(homologation_gate),
            str(s.port), s.name, str(INNER_PORT),
        )  # fmt: skip
        await self._docker("network", "connect", self._inside, self._gate)
        await self._docker("start", self._gate)

    # ------------------------------------------------------------- a homologação

    async def _health(self) -> dict[str, Any] | None:
        def get() -> dict[str, Any] | None:
            try:
                with urllib.request.urlopen(f"{self.url}/health", timeout=3) as response:  # noqa: S310
                    return cast(dict[str, Any], json.loads(response.read()))
            except OSError, ValueError:
                return None

        return await asyncio.to_thread(get)

    async def answering(self) -> bool:
        return (await self._health()) is not None

    async def _smoke(self) -> Failed | None:
        """O mundo de demonstração responde pela entrada, e o tick anda."""
        first: int | None = None
        with contextlib.suppress(TimeoutError):
            async with asyncio.timeout(self._s.ready_seconds):
                while True:
                    tick = int((await self._health() or {}).get("tick") or 0)
                    if first is not None and tick > first:
                        return None
                    first = first or tick or None
                    await asyncio.sleep(2)
        _, log = await self._step("tail -c 2000 ~/demo.log", 30)
        return Failed("a fumaça", f"O mundo de demonstração não andou.\n{readable(log, 500)}")

    async def _photo(self, head: str) -> Path | None:
        script = f"cd ~/projeto/apps/ui && node --input-type=module - <<'FOTO'\n{PHOTO}\nFOTO\n"
        ok, out = await self._step(script, 120)
        found = re.search(r"^FOTO:([A-Za-z0-9+/=]+)$", out, re.MULTILINE)
        if not ok or found is None:
            return None
        self._s.photos.mkdir(parents=True, exist_ok=True)
        path = self._s.photos / f"{head}.png"
        path.write_bytes(base64.b64decode(found.group(1)))
        return path

    def _gabarito(self, branch: str, name: str) -> Path | None:
        if self._s.gabaritos is None:
            return None
        path = self._s.gabaritos / branch.removeprefix("projeto/") / name
        return path if path.is_file() else None

    def gabarito_stamp(self, branch: str) -> str:
        """A marca dos gabaritos do projeto como estão agora, para saber se mudaram; vazia, sem
        nenhum."""
        found = [
            (name, path.read_bytes())
            for name in (SCREEN_GABARITO, SCRIPT_GABARITO)
            if (path := self._gabarito(branch, name)) is not None
        ]
        if not found:
            return ""
        digest = hashlib.sha256()
        for name, content in found:
            digest.update(f"{name}\0{len(content)}\0".encode() + content)
        return digest.hexdigest()

    async def _has(self, head: str, path: str) -> bool:
        return bool((await self._git("ls-tree", "--name-only", head, "--", path)).strip())

    async def homologate(
        self,
        branch: str,
        head: str,
        *,
        final: bool = False,
        world: str | None = None,
        tests: str | None = None,
    ) -> Passed | Failed:
        """A ponta `head` do ramo, do zero: a preparação, os testes da tela, o mundo de pé e a foto.
        Com `final`, o gabarito do projeto, se houver um. `world` e `tests` são os do plano. Depois
        de uma falha, nada fica de pé."""
        try:
            found = await self._judge(branch, head, final, world, tests)
        except HomologationUnavailableError, asyncio.CancelledError:
            await self.remove()
            raise
        if isinstance(found, Failed):
            await self.remove()
        return found

    async def _world(self, head: str, world: str | None) -> str | None:
        """O mundo a subir: o do projeto, se já está na ponta; None, se ainda não está."""
        if world is None:
            return DEMO_WORLD
        if not _WORLD.fullmatch(world):
            raise HomologationUnavailableError(f"{world!r} não é o nome de um mundo")
        return world if await self._has(head, f"config/worlds/{world}.yaml") else None

    async def _judge(
        self, branch: str, head: str, final: bool, world: str | None, tests: str | None
    ) -> Passed | Failed:
        if tests is not None and not _TESTS.fullmatch(tests):
            raise HomologationUnavailableError(f"{tests!r} não é o nome de um grupo de testes")
        await self._git("fetch", "-q", self._s.remote, branch)
        shown = await self._world(head, world)
        if shown is None and final:
            return Failed("o mundo do projeto", f"Falta o config/worlds/{world}.yaml no ramo.")
        shown = shown or DEMO_WORLD
        own = tests is not None and await self._has(head, f"apps/ui/e2e/{tests}.spec.ts")
        if tests is not None and not own and final:
            return Failed("os testes do projeto", f"Falta o apps/ui/e2e/{tests}.spec.ts no ramo.")
        await self._check_image(head)
        await self._create(head)
        steps = [
            ("a preparação", PREPARE, self._s.prepare_seconds),
            ("os testes da tela", TESTS, self._s.tests_seconds),
        ]
        if tests is not None and own:
            steps.append(("os testes do projeto", own_tests(tests), self._s.tests_seconds))
        for step, script, seconds in steps:
            ok, out = await self._step(script, seconds)
            if not ok:
                return Failed(step, readable(out))
        for name, target, script in (
            (SCREEN_GABARITO, f"{PROJECT}/apps/ui/e2e/gabarito.spec.ts", gabarito_screen(shown)),
            (SCRIPT_GABARITO, f"{HOME}/gabarito.py", gabarito_script(shown)),
        ):
            gabarito = self._gabarito(branch, name) if final else None
            if gabarito is None:
                continue
            # Só agora entra no contêiner, e por cima do que o ramo tiver.
            text = gabarito.read_bytes()
            await self._docker(
                "exec", "-i", self._s.name, "sh", "-c", f"cat > {target}", stdin=text
            )
            ok, out = await self._step(script, self._s.tests_seconds)
            if not ok:
                return Failed("o gabarito do projeto", readable(out))
        await self._open(shown)
        return await self._smoke() or Passed(await self._photo(head))

    async def reopen(self, branch: str, head: str, *, world: str | None = None) -> None:
        """A ponta que já passou, de pé outra vez, sem os testes (o Mac reiniciou)."""
        await self._git("fetch", "-q", self._s.remote, branch)
        shown = await self._world(head, world) or DEMO_WORLD
        await self._check_image(head)
        await self._create(head)
        ok, out = await self._step(PREPARE, self._s.prepare_seconds)
        if not ok:
            raise HomologationUnavailableError(readable(out))
        await self._open(shown)
