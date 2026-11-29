"""O computador falso (ADR-0096, decisão 3): os comandos rodam numa pasta local, no lugar do
`docker exec`. Para os testes de unidade da oficina do computador e das mãos, sem o Docker.

A "casa" do computador é uma pasta de verdade, e os caminhos de dentro são os mesmos de fora: o
código que fala com o computador não sabe a diferença. Não isola nada.
"""

import asyncio
import contextlib
import os
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath

from campsverso_ports import ComputerState, Ran


class FakeComputer:
    def __init__(self, root: Path, name: str = "falso") -> None:
        self._root = root.resolve()
        self._home = self._root / "home"
        self._home.mkdir(parents=True, exist_ok=True)
        self._name = name
        self._on = False
        self.commands: list[list[str]] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def home(self) -> PurePosixPath:
        return PurePosixPath(self._home)

    @property
    def gate_port(self) -> int:
        return 0

    @property
    def gate_url(self) -> str:
        return ""

    async def start(self) -> None:
        self._on = True

    async def stop(self) -> None:
        self._on = False

    async def state(self) -> ComputerState:
        return "ligado" if self._on else "desligado"

    def _environment(self, env: Mapping[str, str] | None) -> dict[str, str]:
        return {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(self._home),
            **(env or {}),
        }

    async def run(
        self,
        argv: Sequence[str],
        *,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
        stdin: bytes | None = None,
        timeout: float | None = None,
    ) -> Ran:
        self.commands.append(list(argv))
        process = await asyncio.create_subprocess_exec(
            *argv,
            cwd=str(workdir or self._home),
            env=self._environment(env),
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

    def command(
        self,
        argv: Sequence[str],
        *,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
    ) -> list[str]:
        assignments = [f"{k}={v}" for k, v in sorted(self._environment(env).items())]
        where = str(workdir or self._home)
        return [
            "/bin/sh",
            "-c",
            'cd "$1" && shift && exec "$@"',
            "sh",
            where,
            "/usr/bin/env",
            "-i",
            *assignments,
            *argv,
        ]

    async def reap(self) -> None:
        return None
