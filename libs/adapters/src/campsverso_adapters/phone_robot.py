"""A régua da mensagem antes de ela sair (o M29, ADR-0098; o plano, §3): o robô `telefone`.

O robô é a criação do M28 (`tools/robos/telefone.py`, o pedido 1 do mundo 04): confere o dev, o
pedido, o texto (até 1.000 caracteres), as opções (até quatro, de até 64), os segredos e as palavras
proibidas. A central o roda de novo, a versão desta pasta (a do `main`), como a revisão da oficina
confere o patch de novo: o veredito que vem do computador do dev não vale.

As ferramentas não entram no sistema por import (o import-linter), então o robô roda como um
processo, com o Python desta pasta e um ambiente mínimo: nenhum segredo do `.env` chega a ele. A
caixa de saída dele é uma pasta temporária, que some; a fila da central é o livro da linha.
"""

import asyncio
import json
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

TEXT_MAX = 1000


class RobotPhoneCheck:
    def __init__(
        self,
        root: Path,
        *,
        python: str = sys.executable,
        words: Path | None = None,
        timeout: float = 30.0,
    ) -> None:
        self._root, self._python, self._words, self._timeout = root, python, words, timeout

    async def check(self, dev: str, ticket: int, text: str, options: Sequence[str]) -> str | None:
        with tempfile.TemporaryDirectory(prefix="telefone-") as temp:
            folder = Path(temp)
            message = folder / "mensagem.json"
            body = {"dev": dev, "pedido": ticket, "texto": text, "opcoes": list(options)}
            message.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")
            args = [self._python, "-m", "tools.robos.telefone", str(message)]
            args += ["--caixa", str(folder / "caixa")]
            if self._words is not None and self._words.is_file():
                args += ["--palavras", str(self._words)]
            environ = {
                "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                "HOME": temp,
                "LANG": "C.UTF-8",
            }
            process = await asyncio.create_subprocess_exec(
                *args,
                cwd=self._root,
                env=environ,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
            try:
                out, _ = await asyncio.wait_for(process.communicate(), self._timeout)
            except TimeoutError:
                process.kill()
                await process.wait()
                return "o robô telefone não respondeu"
        if process.returncode == 0:
            return None
        lines = out.decode("utf-8", errors="replace").strip().splitlines()
        return lines[-1][:200] if lines else f"o robô telefone saiu com {process.returncode}"


class MemoryPhoneCheck:
    """A régua em memória, para os testes da central: o limite do texto e as palavras."""

    def __init__(self, refuse: Sequence[str] = ()) -> None:
        self._words = [w.casefold() for w in refuse]
        self.checked: list[tuple[str, int, str, tuple[str, ...]]] = []

    async def check(self, dev: str, ticket: int, text: str, options: Sequence[str]) -> str | None:
        self.checked.append((dev, ticket, text, tuple(options)))
        if not text.strip() or len(text) > TEXT_MAX:
            return "recusado: o texto deve ter de 1 a 1.000 caracteres"
        values = [dev, text, *options]
        if any(word in value.casefold() for word in self._words for value in values):
            return "recusado: palavra da lista proibida na mensagem"
        return None
