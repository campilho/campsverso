"""O repositório como acervo (o M36, ADR-0107, decisão 4): os documentos da versão no ar entram já
aprovados, porque só o humano mescla no `main`.

A lista das pastas é fechada (`FOLDERS`): o que não está nela não entra. Os gabaritos, o `.env`, o
`privado/`, os relatórios da arena e os custos ficam de fora por não estarem aqui, e um link para
fora da pasta é ignorado.
"""

import hashlib
import re
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

from campsverso_ports import Draft, ItemKind, Origin, Section

REPOSITORY = "repositorio"
SUMMARY_MAX = 300
FILE_MAX = 2_000_000
STEP = " > "  # entre os títulos, no lugar de uma seção
FOLDERS: tuple[tuple[str, ItemKind], ...] = (
    ("docs/decisoes", "record"),
    ("docs/arquitetura", "document"),
    ("docs/versoes", "document"),
    ("docs/planos", "document"),
    ("docs/diario", "record"),
)


type Split = Callable[[str], Iterable[tuple[str, str]]]  # o Markdown em (lugar, texto)


def repository_drafts(root: Path, at: str, split: Split, commit: str | None = None) -> list[Draft]:
    """Um item por arquivo Markdown das pastas da lista, em ordem."""
    base = root.resolve()
    drafts: list[Draft] = []
    for folder, kind in FOLDERS:
        for path in sorted((base / folder).glob("*.md")):
            real = path.resolve()
            if not real.is_relative_to(base / folder) or real.stat().st_size > FILE_MAX:
                continue
            data = real.read_bytes()
            text = data.decode("utf-8", errors="replace")
            source = path.relative_to(base).as_posix()
            sections = [Section(_plain(place), body.strip()) for place, body in split(text)]
            sections = [section for section in sections if section.text]
            drafts.append(
                Draft(
                    title=title_of(sections) or path.stem,
                    kind=kind,
                    origin=Origin(REPOSITORY, at, source, commit),
                    sections=tuple(sections),
                    summary=summary_of(sections),
                    sha256=hashlib.sha256(data).hexdigest(),
                    filename=path.name,
                    size=len(data),
                )
            )
    return drafts


def title_of(sections: Sequence[Section]) -> str:
    """O primeiro título do documento."""
    for section in sections:
        if section.place:
            return section.place.split(STEP)[0][:200]
    return ""


def summary_of(sections: Sequence[Section]) -> str:
    """O primeiro parágrafo corrido, sem as marcas do Markdown; tabela e lista não servem."""
    for section in sections:
        for paragraph in re.split(r"\n\s*\n", section.text):
            text = _plain(" ".join(paragraph.split()))
            if len(text) > 40 and not re.match(r"[-*|>`#!\d]", text):
                return text if len(text) <= SUMMARY_MAX else f"{text[: SUMMARY_MAX - 1].rstrip()}…"
    return ""


def _plain(text: str) -> str:
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[*`]{1,3}", "", text).strip()
