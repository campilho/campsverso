"""A leitura de um arquivo de fora (o M36, ADR-0107): chama `document_parse.py` num processo à
parte, com prazo, teto de memória e o ambiente vazio, e devolve o texto em seções.

O teto de memória é conferido daqui, pela memória residente do processo: o `RLIMIT_AS` não vale no
macOS. O processo é morto ao passar do prazo ou do teto, e o arquivo vira "não li", com o motivo.
"""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, cast

from campsverso_ports import Section, UnreadableDocumentError

SECONDS = 60.0
MEMORY_MB = 1_024
LOOK_EVERY = 0.2
ANSWER_MAX = 40_000_000  # bytes da resposta
SCRIPT = Path(__file__).with_name("document_parse.py")
# O que se lê; a imagem entra só com a descrição que a pessoa escrever.
TEXTS = frozenset({"txt", "md", "csv", "tsv", "yaml", "yml", "docx", "xlsx", "pptx", "pdf"})
IMAGES = frozenset({"png", "jpg", "jpeg", "webp", "gif"})


def extension(filename: str) -> str:
    return Path(filename).suffix.lower().removeprefix(".")


class ProcessDocumentReader:
    def __init__(self, seconds: float = SECONDS, memory_mb: int = MEMORY_MB) -> None:
        self._seconds, self._memory_mb = seconds, memory_mb

    def read(self, path: Path, filename: str) -> tuple[Section, ...]:
        kind = extension(filename)
        if kind in IMAGES:
            return ()
        if kind not in TEXTS:
            raise UnreadableDocumentError(f"não leio arquivos .{kind}" if kind else "sem extensão")
        with tempfile.TemporaryFile() as out:
            # O Python sem o ambiente de quem chama, e sem as pastas dele: nenhuma chave vai junto.
            process = subprocess.Popen(
                [sys.executable, "-I", str(SCRIPT), str(path.resolve()), kind],
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=subprocess.DEVNULL,
                env={},
                cwd=path.resolve().parent,
            )
            try:
                self._wait(process)
            finally:
                if process.poll() is None:
                    process.kill()
                process.wait()
            size = out.seek(0, 2)
            out.seek(0)
            answer = _answer(out.read()) if process.returncode == 0 and size < ANSWER_MAX else None
        if answer is None:
            raise UnreadableDocumentError("a leitura do arquivo falhou")
        if "error" in answer:
            raise UnreadableDocumentError(str(answer["error"]))
        sections = cast(list[list[str]], answer.get("sections", []))
        return tuple(Section(str(place), str(text)) for place, text in sections)

    def _wait(self, process: subprocess.Popen[bytes]) -> None:
        deadline = time.monotonic() + self._seconds
        while True:
            try:
                process.wait(LOOK_EVERY)
                return
            except subprocess.TimeoutExpired:
                pass
            if time.monotonic() > deadline:
                raise UnreadableDocumentError("a leitura do arquivo passou do prazo")
            if resident_mb(process.pid) > self._memory_mb:
                raise UnreadableDocumentError("a leitura do arquivo passou do teto de memória")


def resident_mb(pid: int) -> float:
    """A memória residente de um processo, em MB; 0 se ele já terminou."""
    found = subprocess.run(
        ["/bin/ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True, check=False
    )
    text = found.stdout.strip()
    return int(text) / 1024 if text.isdigit() else 0.0


def _answer(data: bytes) -> dict[str, Any] | None:
    try:
        found = json.loads(data)
    except ValueError:
        return None
    return cast(dict[str, Any], found) if isinstance(found, dict) else None
