"""O que a instalação promete: o `.env.example` e o que fica fora do git (ADR-0102)."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Onde o código lê o ambiente. Os testes ficam de fora: põem variáveis falsas de propósito.
CODE = ["libs", "services", "cartridges", "tools", "tests/support", "config", "apps/ui/src"]
SECRET = re.compile(r"\b[A-Z][A-Z0-9_]*_(?:API_KEY|BOT_TOKEN(?:_[A-Z]+)?|PASSWORD)\b")
SUFFIXES = {".py", ".ts", ".yaml", ".yml", ".toml", ".conf", ".sh"}


def _example() -> set[str]:
    text = (ROOT / ".env.example").read_text()
    return {line.split("=", 1)[0] for line in text.splitlines() if re.match(r"[A-Z]", line)}


def _source_files() -> list[Path]:
    found = [ROOT / "Makefile"]
    for folder in CODE:
        for path in (ROOT / folder).rglob("*"):
            parts = set(path.relative_to(ROOT).parts)
            if path.suffix in SUFFIXES and not parts & {"tests", "node_modules", "__pycache__"}:
                found.append(path)
    return found


def test_toda_chave_lida_pelo_codigo_esta_no_exemplo() -> None:
    read = {name for path in _source_files() for name in SECRET.findall(path.read_text())}
    roles = re.search(r"^NATS_ROLES := (.+)$", (ROOT / "Makefile").read_text(), re.M)
    assert roles is not None
    read |= {f"NATS_{role}_PASSWORD" for role in roles.group(1).split()}
    assert read - _example() == set()


def test_o_exemplo_nao_traz_valor_nenhum() -> None:
    for line in (ROOT / ".env.example").read_text().splitlines():
        if re.match(r"[A-Z]", line):
            assert line.endswith("="), line


def test_os_segredos_e_o_privado_ficam_fora_do_git() -> None:
    assert "/privado/" in (ROOT / ".gitignore").read_text().splitlines()  # não só no exclude local
    for path in [".env", ".env.local", "privado/chave.pem", "data/x.sqlite"]:
        ignored = subprocess.run(
            ["git", "check-ignore", "--no-index", "-q", path], cwd=ROOT, check=False
        )
        assert ignored.returncode == 0, path
    exemplo = subprocess.run(
        ["git", "check-ignore", "--no-index", "-q", ".env.example"], cwd=ROOT, check=False
    )
    assert exemplo.returncode == 1
