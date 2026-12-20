"""A revisão da entrega da oficina (o plano do M24, §3.6; ADR-0080, decisão 12): o que recusa um
patch antes de ele chegar ao gerente, de novo no `make aplicar` e no publicador do GitHub, e uma
terceira vez no CI de cada PR do dev (ADR-0083).

Função pura do texto do diff e da lista de palavras: sem git, sem disco, e só da biblioteca padrão.
No CI, o arquivo roda sozinho, tirado do `main` e não do PR, para que o dev não mude a regra no
mesmo PR que ela confere: `git diff origin/main...HEAD | python workshop_review.py`.

**As duas classes** (o M35, ADR-0106). A primeira, "nunca pela oficina", é a constituição e o resto
desta lista. A segunda, "só com alçada", é um contrato novo, um mundo novo, um manifesto (uma
dependência ou um cartucho novo) e a receita do computador: passa quando o plano aprovado pelo
proprietário declarou o caminho para aquele pedido (`clearance`). Quem confere a segunda é a oficina
e o publicador, que conhecem o pedido; o CI confere a primeira e só avisa da segunda. Fora de um
projeto, nada muda: a segunda classe é recusada como a primeira.
"""

import re
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import PurePosixPath

# A constituição: o que o dev nunca muda. Os caminhos são prefixos, a partir da raiz do repositório.
CONSTITUTION = (
    "CLAUDE.md",
    "contracts/",
    ".github/",
    "Makefile",
    "services/budget/",
    "config/",
    "data/archive/",
    # O caminho até o GitHub (ADR-0083): o publicador, o App e esta regra.
    "services/codehost/",
    "libs/adapters/src/campsverso_adapters/codehost_",
    "libs/adapters/src/campsverso_adapters/workshop_review.py",
    # O que a v0.4 deixou de fora (ADR-0102, decisão 6): o escritório vivo, o telefone e a tela,
    # a porta das mãos com a alfândega e o cercado, o computador do dev e as dependências.
    "services/supervisor/",
    "services/phone/",
    "services/knowledge/",
    "services/gateway/",
    "libs/adapters/src/campsverso_adapters/hands_gate.py",
    "libs/adapters/src/campsverso_adapters/hands_customs.py",
    "libs/adapters/src/campsverso_adapters/hands_fence.py",
    "libs/adapters/src/campsverso_adapters/hands_outside.py",
    "libs/adapters/src/campsverso_adapters/computer_",
    "libs/adapters/src/campsverso_adapters/phone_",
    "tools/computador/",
    "tools/dependencias/",
    # As permissões do NATS das pessoas de um mundo novo (ADR-0109), como o nats.conf.
    "libs/adapters/src/campsverso_adapters/nats_cast.py",
    # As fichas (o M34, ADR-0105): o dev não muda a própria ficha nem a de outro.
    "cartridges/office_campsverso/fichas/",
    "libs/adapters/src/campsverso_adapters/fichas.py",
)
# Os manifestos e as travas, pelo nome, em qualquer pasta (ADR-0102, decisão 6): o dev não troca
# uma versão nem traz uma dependência. Numa pasta `fixtures/`, são só dados de um teste.
MANIFESTS = (
    "pyproject.toml",
    "uv.lock",
    "package.json",
    "pnpm-lock.yaml",
    "pnpm-workspace.yaml",
    ".python-version",
)
# A segunda classe (o M35): o contrato novo, com o que o acompanha (o changelog e o AsyncAPI, que é
# gerado), o mundo novo e a receita do computador com o Dockerfile gerado dela.
CONTRACTS, WORLDS = "contracts/", "config/worlds/"
CONTRACT_COMPANIONS = ("contracts/CHANGELOG.md", "contracts/asyncapi.yaml")
# O que acompanha um pacote novo que o plano declarou (o `pyproject.toml` dele): a trava do uv, que
# o `uv lock` gera (o ensaio do encaixe do M38, ADR-0109).
PACKAGE_COMPANIONS = ("uv.lock",)
# Numa trava, uma linha que sai com a versão ou com o arquivo de um pacote fixado é uma troca, e a
# troca tem a janela dela (ADR-0094). Com alçada, a trava só ganha linhas.
LOCKFILES = ("uv.lock", "pnpm-lock.yaml")
_PINNED = re.compile(r"^\s*(version = |sdist = |\{ url = |resolution: |version: )")
RECIPE = ("tools/computador/receita.yaml", "tools/computador/Dockerfile")
# As ADRs aceitas não mudam; uma ADR nova pode entrar.
ADRS = "docs/decisoes/"
# O que desliga uma verificação, numa linha nova.
DISABLES = (
    "pytest.mark.skip",
    "pytest.skip(",
    "pytest.mark.xfail",
    "noqa",
    "type: ignore",
    "pyright: ignore",
    "eslint-disable",
    "@ts-ignore",
    "@ts-expect-error",
)
# Uma chave ou um segredo numa linha nova (ADR-0089, decisão 6): a das APIs de modelo, a do GitHub,
# a do Slack e uma chave privada. A chave da sessão de um harness (`sessao-…`) não vale fora dela.
_SECRET = re.compile(
    r"(sk-ant-|sk-or-v1-|sk-proj-|ghp_|github_pat_|xox[abp]-)[A-Za-z0-9_\-]{16,}"
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
)
_TEST_DEF = re.compile(r"^\s*(async\s+)?def\s+test_\w*|^\s*(it|test)\(")


@dataclass
class _File:
    path: str
    old_path: str | None = None
    created: bool = False
    deleted: bool = False
    added: list[str] = field(default_factory=list[str])
    removed: list[str] = field(default_factory=list[str])


def _files(diff: str) -> list[_File]:
    files: list[_File] = []
    current: _File | None = None
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            parts = line.split(" ")
            old = parts[2][2:] if len(parts) > 2 else ""
            new = parts[3][2:] if len(parts) > 3 else old
            current = _File(new, old)
            files.append(current)
        elif current is None:
            continue
        elif line.startswith("new file mode"):
            current.created = True
        elif line.startswith("deleted file mode"):
            current.deleted = True
        elif line.startswith("+++ ") or line.startswith("--- "):
            continue
        elif line.startswith("+"):
            current.added.append(line[1:])
        elif line.startswith("-"):
            current.removed.append(line[1:])
    return files


def _is_test(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return (
        name.startswith("test_")
        or name.endswith("_test.py")
        or ".test." in name
        or ".spec." in name
        or "/tests/" in f"/{path}"
    )


def _is_manifest(path: str) -> bool:
    return path.rsplit("/", 1)[-1] in MANIFESTS and "/fixtures/" not in f"/{path}"


def _first_class(path: str) -> bool:
    return any(path == c or path.startswith(c) for c in CONSTITUTION)


def _second_class(f: _File, path: str, new_contract: bool) -> bool:
    """Um caminho da segunda classe: o que só entra com a alçada do plano. Um contrato ou um mundo
    que já existe, e qualquer arquivo apagado ou movido, ficam na primeira."""
    if f.deleted or (f.old_path or f.path) != f.path:
        return False
    if path.startswith(CONTRACTS):
        new = f.created and path.endswith(".json")
        return new or (path in CONTRACT_COMPANIONS and new_contract)
    if path.startswith(WORLDS):
        return f.created
    # O manifesto de uma pasta da primeira classe (o do publicador, o do supervisor) é dela.
    return path in RECIPE or (_is_manifest(path) and not _first_class(path))


def cleared(path: str, clearance: Sequence[str]) -> bool:
    """O plano declarou este caminho: ele mesmo, a pasta dele (com a barra no fim) ou um glob."""
    return any(
        path.startswith(c) if c.endswith("/") else PurePosixPath(path).full_match(c)
        for c in clearance
    )


def _new_package(files: Sequence[_File], clearance: Sequence[str]) -> bool:
    """O patch traz um pacote novo que a alçada declara: é o que deixa entrar a trava do uv."""
    return any(
        f.created and f.path.endswith("/pyproject.toml") and cleared(f.path, clearance)
        for f in files
    )


def _new_contract(files: Sequence[_File], clearance: Sequence[str] | None) -> bool:
    """O patch traz um contrato novo; com a alçada, um que ela declara. É o que deixa entrar o
    changelog e o AsyncAPI, que o acompanham."""
    return any(
        f.created
        and f.path.startswith(CONTRACTS)
        and f.path.endswith(".json")
        and (clearance is None or cleared(f.path, clearance))
        for f in files
    )


def second_class(diff: str) -> list[str]:
    """Os caminhos da segunda classe que o patch toca: o que o CI conta, sem recusar."""
    files = _files(diff)
    new_contract = _new_contract(files, None)
    return [f.path for f in files if _second_class(f, f.path, new_contract)]


def review(
    diff: str, forbidden: Sequence[str] = (), clearance: Sequence[str] | None = None
) -> list[str]:
    """Os motivos para recusar o patch, em português; vazio quando ele pode ir ao gerente.

    `clearance` são os caminhos da segunda classe que o plano aprovado deu ao pedido; None, num
    pedido solto, que não tem plano: as duas classes são recusadas."""
    reasons: list[str] = []
    words = [w.strip().lower() for w in forbidden if w.strip()]
    files = _files(diff)
    new_contract = clearance is not None and _new_contract(files, clearance)
    companions = CONTRACT_COMPANIONS
    if clearance is not None and _new_package(files, clearance):
        companions += PACKAGE_COMPANIONS
    for f in files:
        if f.path in LOCKFILES and any(_PINNED.match(line) for line in f.removed):
            reasons.append(f"{f.path}: troca ou tira um pacote fixado, e isso tem a janela própria")
        for path in {f.path, f.old_path or f.path}:
            if clearance is not None and _second_class(f, path, new_contract):
                if path not in companions and not cleared(path, clearance):
                    reasons.append(f"{path}: só com alçada, e o plano não a deu a este pedido")
            elif _first_class(path):
                reasons.append(f"{path}: a constituição não muda pela oficina")
            elif _is_manifest(path):
                reasons.append(f"{path}: um manifesto ou uma trava não muda pela oficina")
            if path.startswith(ADRS) and not f.created:
                reasons.append(f"{path}: uma ADR aceita não muda")
        if f.deleted and _is_test(f.path):
            reasons.append(f"{f.path}: um teste apagado")
        elif _is_test(f.path):
            gone = sum(1 for line in f.removed if _TEST_DEF.match(line))
            new = sum(1 for line in f.added if _TEST_DEF.match(line))
            if gone > new:
                reasons.append(f"{f.path}: {gone - new} teste(s) a menos")
        for line in f.added:
            hit = next((d for d in DISABLES if d in line), None)
            if hit is not None:
                reasons.append(f"{f.path}: desliga uma verificação ({hit})")
                break
        if any(_SECRET.search(line) for line in f.added):
            reasons.append(f"{f.path}: parece trazer uma chave ou um segredo")
        haystack = "\n".join([f.path, *f.added]).lower()
        if any(word in haystack for word in words):
            reasons.append(f"{f.path}: tem uma palavra da lista proibida")
    return list(dict.fromkeys(reasons))


def main() -> int:
    """O passo do CI nos PRs do dev: o diff na entrada, os motivos na saída, e 1 se houver algum. A
    segunda classe sai como um aviso: quem a confere é o publicador, com o plano do projeto."""
    diff = sys.stdin.read()
    second = second_class(diff)
    for path in second:
        print(f"::notice title=só com alçada::{path}: o publicador conferiu com o plano do projeto")
    reasons = review(diff, clearance=second)
    for reason in reasons:
        print(f"::error title=constituição::{reason}")
    print("a constituição está inteira" if not reasons else f"{len(reasons)} motivo(s)")
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main())
