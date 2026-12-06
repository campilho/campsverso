"""Os robôs da central do telefone (o M29, ADR-0098): a régua da mensagem antes de ela sair (o
robô `telefone`, o plano, §3) e o resumo do dia (o robô `resumo`, a criação do marco).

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
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

from campsverso_ports import SummaryError

TEXT_MAX = 1000


def _bare(home: str) -> dict[str, str]:
    """O ambiente do robô: o PATH, uma casa vazia e a língua; nenhum segredo do `.env`."""
    return {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": home, "LANG": "C.UTF-8"}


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
            environ = _bare(temp)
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


class RobotDaySummary:
    """O resumo do dia pelo robô `resumo` (`tools/robos/resumo.py`, o pedido 5 do mundo 04, o PR #13
    da Lívia), da versão desta pasta, como o robô `telefone`: um processo com o Python dela e um
    ambiente mínimo. Ele lê o arquivo dos fatos do dia (`<pasta>/<AAAA-MM-DD>.jsonl`, ou o `.gz`
    depois da compactação) e escreve o texto na saída. O dia sem arquivo é o dia sem fatos: o robô
    recebe um arquivo vazio e diz isso do jeito dele."""

    def __init__(
        self, root: Path, archive: Path, *, python: str = sys.executable, timeout: float = 30.0
    ) -> None:
        self._root, self._archive, self._python, self._timeout = root, archive, python, timeout

    def _file(self, day: date) -> Path | None:
        plain = self._archive / f"{day.isoformat()}.jsonl"
        packed = plain.with_name(plain.name + ".gz")
        return plain if plain.is_file() else packed if packed.is_file() else None

    async def summary(self, day: date) -> str:
        with tempfile.TemporaryDirectory(prefix="resumo-") as temp:
            path = self._file(day)
            if path is None:
                path = Path(temp) / f"{day.isoformat()}.jsonl"
                path.write_text("", encoding="utf-8")
            process = await asyncio.create_subprocess_exec(
                self._python,
                "-m",
                "tools.robos.resumo",
                str(path),
                cwd=self._root,
                env=_bare(temp),
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
            )
            try:
                out, _ = await asyncio.wait_for(process.communicate(), self._timeout)
            except TimeoutError:
                process.kill()
                await process.wait()
                raise SummaryError("o robô resumo não respondeu") from None
        text = out.decode("utf-8", errors="replace").strip()
        if process.returncode != 0:
            last = text.splitlines()[-1][:200] if text else ""
            raise SummaryError(last or f"o robô resumo saiu com {process.returncode}")
        if not text:
            raise SummaryError("o robô resumo não escreveu nada")
        return text[:TEXT_MAX]


class MemoryDaySummary:
    """O resumo em memória, para os testes da central: o texto de cada dia, ou a falha."""

    def __init__(self, texts: Mapping[date, str] | None = None, fail: str | None = None) -> None:
        self._texts, self._fail = dict(texts or {}), fail
        self.asked: list[date] = []

    async def summary(self, day: date) -> str:
        self.asked.append(day)
        if self._fail is not None:
            raise SummaryError(self._fail)
        return self._texts.get(day, "Resumo do dia:\nNenhum fato.")
