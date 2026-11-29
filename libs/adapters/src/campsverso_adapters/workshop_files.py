"""As ferramentas de arquivo da oficina (ADR-0080; o plano do M24, §3): ver, ler, buscar, escrever e
editar, com os limites de cada uma.

Só a biblioteca padrão, de propósito: a oficina local importa este módulo, e a do computador do dev
(ADR-0096) manda o mesmo código para rodar lá dentro (`python3 -I -c`, com a ferramenta e os
argumentos em JSON), e lê o resultado em JSON. Assim as duas oficinas têm as mesmas regras, e o Mac
não toca nos arquivos do computador: os caminhos e os links simbólicos são resolvidos lá dentro.

Toda ferramenta resolve o caminho e recusa o que sai do espaço, inclusive por link simbólico, e o
que entra no `.git`.
"""

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

MAX_NAMES = 200
MAX_READ_LINES = 300
MAX_RESULTS = 50
MAX_WRITE_LINES = 2000
SKIPPED_DIRS = {".git", ".venv", "__pycache__", "node_modules", ".oficina", ".pytest_cache"}

# O resultado de uma ferramenta: ok, o texto para quem chamou, a linha da tela e o caminho.
type Result = tuple[bool, str, str, str | None]


def _one_line(text: str, limit: int = 120) -> str:
    line = " ".join(text.split())
    return line if len(line) <= limit else line[: limit - 1] + "…"


def resolve(root: Path, path: str) -> Path | None:
    """O caminho dentro do espaço, ou None se ele sai dele (por `..`, absoluto ou por um link
    simbólico) ou entra no `.git`."""
    target = (root / path).resolve()
    if target != root and root not in target.parents:
        return None
    relative = target.relative_to(root)
    if relative.parts and relative.parts[0] == ".git":
        return None
    return target


def _relative(root: Path, path: Path) -> str:
    return str(path.relative_to(root)) or "."


def _refuse(path: str) -> Result:
    return False, f"{path}: fora do espaço de trabalho", f"recusado: {path}", path


def list_files(root: Path, path: str = ".") -> Result:
    where = resolve(root, path)
    if where is None:
        return _refuse(path)
    if not where.exists():
        return False, f"{path}: não existe", f"ver_arquivos {path}: não existe", path
    if where.is_file():
        return True, _relative(root, where), f"ver_arquivos {path}", path
    names: list[str] = []
    total = 0
    for current, dirs, files in os.walk(where):
        dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS)
        for name in sorted(files):
            if name == ".git":  # numa worktree, o `.git` é um arquivo
                continue
            total += 1
            if len(names) < MAX_NAMES:
                names.append(_relative(root, Path(current) / name))
    more = f"\n... e mais {total - len(names)} arquivo(s)" if total > len(names) else ""
    return True, "\n".join(names) + more, f"vendo {path}: {total} arquivo(s)", path


def read(root: Path, path: str, start: int = 1, end: int | None = None) -> Result:
    where = resolve(root, path)
    if where is None:
        return _refuse(path)
    if not where.is_file():
        return False, f"{path}: não é um arquivo", f"lendo {path}: não existe", path
    lines = where.read_text(encoding="utf-8", errors="replace").splitlines()
    first = max(1, start)
    last = min(len(lines), end if end is not None else len(lines), first + MAX_READ_LINES - 1)
    body = "\n".join(f"{n:>5}| {lines[n - 1]}" for n in range(first, last + 1))
    more = f"\n... o arquivo tem {len(lines)} linhas" if last < len(lines) else ""
    return True, body + more, f"lendo {path} ({first}-{last})", path


def search(root: Path, pattern: str, path: str = ".") -> Result:
    where = resolve(root, path)
    if where is None:
        return _refuse(path)
    try:
        expression = re.compile(pattern)
    except re.error as error:
        return False, f"expressão inválida: {error}", "buscando: inválida", path
    found: list[str] = []
    files = [where] if where.is_file() else []
    if where.is_dir():
        for current, dirs, names in os.walk(where):
            dirs[:] = sorted(d for d in dirs if d not in SKIPPED_DIRS)
            files += [Path(current) / name for name in sorted(names) if name != ".git"]
    for file in files:
        try:
            text = file.read_text(encoding="utf-8")
        except UnicodeDecodeError, OSError:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            if expression.search(line):
                found.append(f"{_relative(root, file)}:{number}: {line.strip()[:200]}")
                if len(found) >= MAX_RESULTS:
                    break
        if len(found) >= MAX_RESULTS:
            break
    summary = f"buscando {_one_line(pattern, 40)}: {len(found)} resultado(s)"
    return True, "\n".join(found) or "nenhum resultado", summary, path


def write(root: Path, path: str, content: str) -> Result:
    where = resolve(root, path)
    if where is None or where == root:
        return _refuse(path)
    lines = content.count("\n") + (0 if content.endswith("\n") or not content else 1)
    if lines > MAX_WRITE_LINES:
        text = f"{path}: {lines} linhas, mais que {MAX_WRITE_LINES}"
        return False, text, f"escrevendo {path}: grande demais", path
    where.parent.mkdir(parents=True, exist_ok=True)
    where.write_text(content, encoding="utf-8")
    return True, f"{path}: {lines} linha(s)", f"escrevendo {path}", path


def edit(root: Path, path: str, old: str, new: str) -> Result:
    where = resolve(root, path)
    if where is None:
        return _refuse(path)
    if not where.is_file():
        return False, f"{path}: não é um arquivo", f"editando {path}: não existe", path
    text = where.read_text(encoding="utf-8")
    count = text.count(old) if old else 0
    if count != 1:
        why = "não aparece" if count == 0 else f"aparece {count} vezes"
        return False, f"{path}: o trecho {why}", f"editando {path}: {why}", path
    where.write_text(text.replace(old, new, 1), encoding="utf-8")
    return True, f"{path}: trocado", f"editando {path}", path


def locate(root: Path, path: str = ".") -> Result:
    """O caminho relativo ao espaço (o texto), ou a recusa: antes de rodar os testes nele."""
    where = resolve(root, path)
    if where is None:
        return _refuse(path)
    return True, _relative(root, where), "", path


TOOLS = {
    "locate": locate,
    "list_files": list_files,
    "read": read,
    "search": search,
    "write": write,
    "edit": edit,
}


def call(root: Path, tool: str, args: dict[str, Any]) -> Result:
    """Uma ferramenta pelo nome, com os argumentos de quem chamou."""
    return TOOLS[tool](root.resolve(), **args)


def main(argv: list[str]) -> int:
    """Lá dentro do computador: `python3 -I -c <este código> <espaço> <ferramenta>`, com os
    argumentos em JSON na entrada padrão; o resultado sai em JSON."""
    root, tool = Path(argv[1]), argv[2]
    args: dict[str, Any] = json.loads(sys.stdin.read() or "{}")
    ok, text, summary, path = call(root, tool, args)
    sys.stdout.write(json.dumps({"ok": ok, "text": text, "summary": summary, "path": path}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
