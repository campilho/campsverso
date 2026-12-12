"""O computador do dev no motor do Docker (ADR-0096, decisões 3 a 5 e 10), pelo comando `docker`.

Para cada dev num mundo, quatro coisas com nomes estáveis (`<prefixo>-<mundo>-<dev>`):
- **o contêiner do dev:** sem privilégios (`--cap-drop ALL`, `no-new-privileges`, o usuário 1000),
  com a raiz só de leitura, o `/tmp` na memória, os tetos de memória, de CPU e de processos, e
  nenhuma pasta do Mac nem o soquete do Docker;
- **a casa:** um volume com nome, montado em `/home/dev`, que fica quando o contêiner para ou nasce
  de novo de uma imagem nova;
- **a rede interna:** `--internal` e com o modo `isolated`, sem rota para fora e sem o endereço da
  máquina (o ensaio de 28/nov achou o SSH da máquina do Colima numa rede interna comum);
- **a porteira:** um contêiner pequeno, também sem privilégios, ligado à rede interna (com o nome
  `porteira`) e à rede de saída, que repassa uma porta só para a porta das mãos daquele dev.

No Mac, o motor roda na máquina virtual do Colima, e a porteira chega à porta das mãos em
`127.0.0.1` pelo `host.lima.internal`. No Linux, por um nome do host (`--add-host`).

Um comando lá dentro roda pelo `docker exec`, com um limite de tempo também lá dentro (o
`timeout`), porque parar o `docker exec` no Mac não para o processo do contêiner.
"""

import asyncio
import contextlib
import inspect
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath

from campsverso_adapters import computer_porteira
from campsverso_ports import ComputerError, ComputerState, Ran

HOME = PurePosixPath("/home/dev")
USER = "1000:1000"
PORTEIRA_USER = "65534:65534"
PORTEIRA_PORT = 8080
PORTEIRA_ALIAS = "porteira"
# O que o `timeout` de dentro devolve quando para o comando (o TERM, e o KILL depois de 5 s).
TIMED_OUT = {124, 137}
# Quanto esperar a mais, no Mac, pelo `docker exec` de um comando que o `timeout` de dentro parou.
SLACK_SECONDS = 15.0
LABEL = "campsverso.computador=1"
# O que encerra os processos lá dentro: todos, menos o 1, quem roda isto e o `sleep infinity` que
# segura o contêiner ligado (filho do `init`).
REAP = """
import os, signal
me = os.getpid()
for name in os.listdir("/proc"):
    if not name.isdigit() or int(name) in (1, me):
        continue
    pid = int(name)
    try:
        cmd = open(f"/proc/{pid}/cmdline", "rb").read()
        ppid = int(open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        continue
    if ppid == 1 and cmd == b"sleep\\0infinity\\0":
        continue
    try:
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass
"""


@dataclass(frozen=True, slots=True)
class DockerSettings:
    """Como o escritório liga os computadores: a imagem, os tetos e onde a porteira acha a porta
    das mãos. `docker` é o comando (com o `--context`, se preciso)."""

    image: str
    gate_host: str = "host.lima.internal"
    add_host: str | None = None  # no Linux: "host.docker.internal:host-gateway"
    memory: str = "3g"
    cpus: str = "4"
    pids: int = 2048
    tmp_size: str = "1g"
    prefix: str = "campsverso"
    docker: tuple[str, ...] = ("docker",)
    gate_ports: Mapping[str, int] = field(default_factory=dict[str, int])


def _name(*parts: str) -> str:
    return "-".join(parts)


async def _docker(
    settings: DockerSettings,
    *args: str,
    stdin: bytes | None = None,
    timeout: float | None = None,
) -> Ran:
    process = await asyncio.create_subprocess_exec(
        *settings.docker,
        *args,
        stdin=asyncio.subprocess.DEVNULL if stdin is None else asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    try:
        out, _ = await asyncio.wait_for(process.communicate(stdin), timeout)
    except TimeoutError:
        with contextlib.suppress(ProcessLookupError):
            process.kill()
        await process.wait()
        return Ran(-1, "")
    return Ran(int(process.returncode or 0), out.decode("utf-8", errors="replace"))


async def _must(settings: DockerSettings, *args: str) -> str:
    ran = await _docker(settings, *args, timeout=120)
    if not ran.ok:
        raise ComputerError(f"docker {args[0]} {args[1] if len(args) > 1 else ''}: {ran.output}")
    return ran.output


def porteira_source() -> str:
    """O código da porteira, que roda no contêiner dela."""
    return inspect.getsource(computer_porteira)


class DockerComputer:
    """O computador de um dev num mundo, num contêiner."""

    def __init__(self, settings: DockerSettings, worldid: str, dev: str) -> None:
        self._settings = settings
        self._dev = dev
        base = _name(settings.prefix, worldid, dev)
        self._container = base
        self._volume = _name(base, "casa")
        self._network = _name(base, "interna")
        self._porteira = _name(base, "porteira")
        self._outside = _name(settings.prefix, "saida")
        if dev not in settings.gate_ports:
            raise ComputerError(f"o dev {dev} não tem a porta das mãos na configuração")
        self._gate_port = settings.gate_ports[dev]

    @property
    def name(self) -> str:
        return self._container

    @property
    def home(self) -> PurePosixPath:
        return HOME

    @property
    def gate_port(self) -> int:
        """A porta das mãos deste dev no Mac, para onde a porteira repassa."""
        return self._gate_port

    @property
    def gate_url(self) -> str:
        """O endereço da porta das mãos visto de dentro do computador."""
        return f"http://{PORTEIRA_ALIAS}:{PORTEIRA_PORT}"

    # ------------------------------------------------------------- ligar e desligar

    async def _exists(self, kind: str, name: str) -> bool:
        return (await _docker(self._settings, kind, "inspect", name, timeout=60)).ok

    async def _running(self, name: str) -> bool:
        ran = await _docker(
            self._settings, "container", "inspect", "-f", "{{.State.Running}}", name, timeout=60
        )
        return ran.ok and ran.output.strip() == "true"

    async def _networks(self) -> None:
        if not await self._exists("network", self._outside):
            await _must(self._settings, "network", "create", "--label", LABEL, self._outside)
        if not await self._exists("network", self._network):
            await _must(
                self._settings,
                "network",
                "create",
                "--internal",
                "-o",
                "com.docker.network.bridge.gateway_mode_ipv4=isolated",
                "--label",
                LABEL,
                self._network,
            )

    async def _home(self) -> None:
        """A casa do dev: um volume com nome; novo, ganha o dono 1000 por um contêiner de passagem,
        que só tem a capacidade de trocar o dono."""
        if await self._exists("volume", self._volume):
            return
        await _must(self._settings, "volume", "create", "--label", LABEL, self._volume)
        await _must(
            self._settings,
            "run",
            "--rm",
            "--network",
            "none",
            "--cap-drop",
            "ALL",
            "--cap-add",
            "CHOWN",
            "--user",
            "0:0",
            "-v",
            f"{self._volume}:{HOME}",
            "--entrypoint",
            "chown",
            self._settings.image,
            "1000:1000",
            str(HOME),
        )

    def _hardening(self) -> list[str]:
        s = self._settings
        return [
            # O `init` recolhe os processos órfãos de cada sessão: sem ele, viravam zumbis do
            # `sleep` e, com o tempo, esgotavam o teto de processos.
            "--init",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--read-only",
            "--tmpfs",
            f"/tmp:rw,exec,nosuid,nodev,size={s.tmp_size}",  # noqa: S108 — o /tmp do contêiner, em memória
            "--label",
            LABEL,
        ]

    async def _create_porteira(self) -> None:
        s = self._settings
        extra = [] if s.add_host is None else ["--add-host", s.add_host]
        await _must(
            s,
            "create",
            "--name",
            self._porteira,
            "--user",
            PORTEIRA_USER,
            *self._hardening(),
            "--memory",
            "128m",
            "--pids-limit",
            "64",
            "--network",
            self._outside,
            *extra,
            "--entrypoint",
            "python3",
            s.image,
            "-I",
            "-c",
            porteira_source(),
            str(PORTEIRA_PORT),
            s.gate_host,
            str(self._gate_port),
        )
        await _must(
            s, "network", "connect", "--alias", PORTEIRA_ALIAS, self._network, self._porteira
        )

    async def _create_computer(self) -> None:
        s = self._settings
        await _must(
            s,
            "create",
            "--name",
            self._container,
            "--hostname",
            self._dev,
            "--user",
            USER,
            *self._hardening(),
            "--memory",
            s.memory,
            "--cpus",
            s.cpus,
            "--pids-limit",
            str(s.pids),
            "--network",
            self._network,
            "-v",
            f"{self._volume}:{HOME}",
            "-e",
            f"HOME={HOME}",
            # Sem o `-w`: o Docker cria a pasta de trabalho como root, e a casa nova (o volume)
            # perdia o dono 1000 (o teste de 29/nov); cada comando diz a pasta dele no `exec`.
            "--entrypoint",
            "sleep",
            s.image,
            "infinity",
        )

    async def _outdated(self, name: str) -> bool:
        """O contêiner existe e nasceu de outra imagem que não a de agora: a receita mudou desde
        que ele foi criado (em 12/dez, os computadores de 3/dez ainda tinham o uv velho)."""
        have = await _docker(
            self._settings, "container", "inspect", "-f", "{{.Image}}", name, timeout=60
        )
        want = await _docker(
            self._settings, "image", "inspect", "-f", "{{.Id}}", self._settings.image, timeout=60
        )
        return have.ok and want.ok and have.output.strip() != want.output.strip()

    async def start(self) -> None:
        await self._networks()
        await self._home()
        for name in (self._container, self._porteira):  # a imagem nova: o computador renasce
            if await self._outdated(name):
                await _must(self._settings, "rm", "-f", name)
        if not await self._exists("container", self._porteira):
            await self._create_porteira()
        if not await self._running(self._porteira):
            await _must(self._settings, "start", self._porteira)
        if not await self._exists("container", self._container):
            await self._create_computer()
        if not await self._running(self._container):
            await _must(self._settings, "start", self._container)

    async def stop(self) -> None:
        for name in (self._container, self._porteira):
            if await self._running(name):
                await _must(self._settings, "stop", "-t", "5", name)

    async def state(self) -> ComputerState:
        return "ligado" if await self._running(self._container) else "desligado"

    async def remove(self) -> None:
        """Apaga o contêiner, a porteira e a rede interna; a casa fica (o volume tem a memória do
        trabalho). Para quando a imagem muda: o computador nasce de novo com a mesma casa."""
        for name in (self._container, self._porteira):
            if await self._exists("container", name):
                await _must(self._settings, "rm", "-f", name)
        if await self._exists("network", self._network):
            await _must(self._settings, "network", "rm", self._network)

    # ------------------------------------------------------------- os comandos

    def _exec(
        self,
        workdir: PurePosixPath | None,
        env: Mapping[str, str] | None,
        interactive: bool,
    ) -> list[str]:
        args = ["exec"]
        if interactive:
            args.append("-i")
        args += ["-w", str(workdir or HOME)]
        for key, value in sorted((env or {}).items()):
            args += ["-e", f"{key}={value}"]
        return [*args, self._container]

    async def run(
        self,
        argv: Sequence[str],
        *,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
        stdin: bytes | None = None,
        timeout: float | None = None,
    ) -> Ran:
        inside = list(argv)
        if timeout is not None:
            inside = ["timeout", "-k", "5", str(max(1, int(timeout))), *inside]
        started = time.monotonic()
        ran = await _docker(
            self._settings,
            *self._exec(workdir, env, stdin is not None),
            *inside,
            stdin=stdin,
            timeout=None if timeout is None else timeout + SLACK_SECONDS,
        )
        if timeout is not None and (
            ran.code == -1 or (ran.code in TIMED_OUT and time.monotonic() - started >= timeout)
        ):
            return Ran(-1, ran.output)
        return ran

    def command(
        self,
        argv: Sequence[str],
        *,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
    ) -> list[str]:
        return [*self._settings.docker, *self._exec(workdir, env, True), *argv]

    async def reap(self) -> None:
        """Encerra tudo o que o dev deixou rodando lá dentro (um servidor, uma sessão que caiu),
        menos o próprio computador: o processo 1 (o `init`) e o `sleep infinity` filho dele."""
        await self.run(["python3", "-I", "-c", REAP], timeout=30)


class DockerComputers:
    """Os computadores do escritório, um por dev em cada mundo."""

    def __init__(self, settings: DockerSettings) -> None:
        self._settings = settings

    def computer(self, worldid: str, dev: str) -> DockerComputer:
        return DockerComputer(self._settings, worldid, dev)


async def docker_ready(settings: DockerSettings) -> bool:
    """O motor responde (no Mac, a máquina do Colima está ligada)."""
    return (await _docker(settings, "info", "--format", "{{.ServerVersion}}", timeout=30)).ok
