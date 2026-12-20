"""O processo que abre um arquivo de fora e devolve só o texto dele (o M36, ADR-0107).

    python -I document_parse.py <caminho> <extensão>

Um arquivo de fora é dado hostil até prova em contrário, e por isso este processo é outro: quem o
chama (`documents.py`) lhe dá um prazo, um teto de memória e um ambiente vazio, sem chave nenhuma.
Ele lê um arquivo, escreve um JSON na saída e termina. Não abre rede, não escreve em disco e não
resolve entidades de XML: um `docx`, um `xlsx` e um `pptx` são XML dentro de um zip, lidos pela
biblioteca padrão, e o documento que declara um DOCTYPE é recusado antes de ser lido.

O PDF é do `pypdf` (a decisão 6). Uma página sem texto é uma imagem; um PDF todo assim volta vazio,
e a pessoa escreve a descrição à mão.
"""

import csv
import io
import json
import posixpath
import re
import sys
import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import NoReturn
from xml.etree import ElementTree
from xml.parsers import expat

TEXT_MAX = 4_000_000  # caracteres de texto que um arquivo pode dar
PART_MAX = 40_000_000  # bytes de uma parte do zip, já aberta: contra o zip que cresce sem fim
PARTS_MAX = 5_000
SECTIONS_MAX = 5_000
ROWS_PER_SECTION = 60  # as linhas de uma planilha em cada seção, com o cabeçalho repetido

_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
_S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

type Sections = list[tuple[str, str]]


class UnreadableError(Exception):
    """O arquivo não se lê, e a mensagem diz por quê, para a pessoa."""


def parse(path: Path, extension: str) -> Sections:
    readers = {
        "txt": _plain,
        "md": _markdown,
        "csv": _csv,
        "tsv": _csv,
        "yaml": _plain,
        "yml": _plain,
        "docx": _docx,
        "xlsx": _xlsx,
        "pptx": _pptx,
        "pdf": _pdf,
    }
    reader = readers.get(extension)
    if reader is None:
        raise UnreadableError(f"não leio arquivos .{extension}")
    found: Sections = []
    total = 0
    for place, text in reader(path):
        clean = _clean(text)
        if not clean:
            continue
        total += len(clean)
        if total > TEXT_MAX or len(found) >= SECTIONS_MAX:
            raise UnreadableError("o texto do arquivo é grande demais")
        found.append((_clean(place)[:200], clean))
    return found


def _clean(text: str) -> str:
    """Sem os caracteres de controle, que não são texto."""
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", text.replace("\r\n", "\n")).strip()


# ------------------------------------------------------------- texto


def _text(path: Path) -> str:
    data = path.read_bytes()
    for encoding in (
        ("utf-8-sig", "utf-16")
        if data[:2] in (b"\xff\xfe", b"\xfe\xff")
        else (
            "utf-8-sig",
            "cp1252",
        )
    ):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise UnreadableError("o arquivo não é texto")


def _plain(path: Path) -> Iterator[tuple[str, str]]:
    yield "", _text(path)


def _markdown(path: Path) -> Iterator[tuple[str, str]]:
    yield from markdown_sections(_text(path))


def markdown_sections(text: str) -> Iterator[tuple[str, str]]:
    """Uma seção por título, com o caminho dos títulos de cima; o que está num bloco de código não
    é título."""
    titles: list[str] = []
    lines: list[str] = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        heading = None if fenced else re.match(r"(#{1,6})\s+(.+?)\s*#*$", line)
        if heading is None:
            lines.append(line)
            continue
        yield " > ".join(t for t in titles if t), "\n".join(lines)
        lines = []
        level = len(heading[1])
        titles = [*titles[: level - 1], *[""] * (level - 1 - len(titles)), heading[2]]
    yield " > ".join(t for t in titles if t), "\n".join(lines)


def _csv(path: Path) -> Iterator[tuple[str, str]]:
    text = _text(path)
    try:
        dialect = csv.Sniffer().sniff(text[:20_000], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    yield from _table("", [list(row) for row in csv.reader(io.StringIO(text), dialect)])


def _table(name: str, rows: list[list[str]]) -> Iterator[tuple[str, str]]:
    """As linhas em grupos, cada um com o cabeçalho: o trecho achado pela busca se lê sozinho."""
    rows = [row for row in rows if any(cell.strip() for cell in row)]
    if not rows:
        return
    header, body = " | ".join(rows[0]), rows[1:]
    if not body:
        yield name, header
        return
    for first in range(0, len(body), ROWS_PER_SECTION):
        part = body[first : first + ROWS_PER_SECTION]
        where = f"linhas {first + 2} a {first + 1 + len(part)}"
        text = "\n".join([header, *(" | ".join(row) for row in part)])
        yield f"{name}, {where}" if name else where, text


# ------------------------------------------------------------- XML dentro de um zip


class _Package:
    def __init__(self, path: Path) -> None:
        try:
            self._zip = zipfile.ZipFile(path)
        except zipfile.BadZipFile as error:
            raise UnreadableError("o arquivo está quebrado, ou não é do tipo que diz") from error
        if len(self._zip.namelist()) > PARTS_MAX:
            raise UnreadableError("o arquivo tem partes demais")

    def names(self, pattern: str) -> list[str]:
        found = [n for n in self._zip.namelist() if re.fullmatch(pattern, n)]
        return sorted(found, key=lambda n: [int(d) for d in re.findall(r"\d+", n)])

    def xml(self, name: str) -> ElementTree.Element | None:
        try:
            with self._zip.open(name) as part:
                data = part.read(PART_MAX + 1)
        except KeyError:
            return None
        except (RuntimeError, zipfile.BadZipFile) as error:  # com senha, ou quebrado
            raise UnreadableError("o arquivo tem senha ou está quebrado") from error
        if len(data) > PART_MAX:
            raise UnreadableError("o arquivo cresce demais ao abrir")
        try:
            _refuse_doctype(data)
            return ElementTree.fromstring(data)  # noqa: S314 (sem DOCTYPE, conferido acima)
        except (ElementTree.ParseError, expat.ExpatError) as error:
            raise UnreadableError("o arquivo está quebrado") from error


def _refuse_doctype(data: bytes) -> None:
    """Nenhum arquivo do Office declara um DOCTYPE, e sem ele não há entidade que se expanda. Quem
    confere é o próprio expat, numa passada antes da árvore: ele lê na codificação que o arquivo
    declara, que uma busca pelos bytes não veria."""

    def refuse(*_: object) -> None:
        raise UnreadableError("o arquivo declara entidades de XML")

    parser = expat.ParserCreate()
    parser.StartDoctypeDeclHandler = refuse
    parser.EntityDeclHandler = refuse
    parser.Parse(data, True)


def _docx(path: Path) -> Iterator[tuple[str, str]]:
    root = _Package(path).xml("word/document.xml")
    body = None if root is None else root.find(f"{_W}body")
    if body is None:
        raise UnreadableError("o arquivo não é um documento do Word")
    title = ""
    lines: list[str] = []
    for block in body:
        if block.tag == f"{_W}tbl":
            lines += [
                " | ".join(_words(cell) for cell in row.iter(f"{_W}tc"))
                for row in block.iter(f"{_W}tr")
            ]
            continue
        text = _words(block)
        style = block.find(f"{_W}pPr/{_W}pStyle")
        name = "" if style is None else style.get(f"{_W}val", "")
        if text and re.match(r"(heading|t[ií]tulo|title)", name, re.IGNORECASE):
            yield title, "\n\n".join(lines)
            title, lines = text, []
        elif text:
            lines.append(text)
    yield title, "\n\n".join(lines)


def _words(element: ElementTree.Element) -> str:
    parts: list[str] = []
    for node in element.iter():
        if node.tag == f"{_W}t":
            parts.append(node.text or "")
        elif node.tag in (f"{_W}tab", f"{_W}br"):
            parts.append(" ")
    return "".join(parts).strip()


def _pptx(path: Path) -> Iterator[tuple[str, str]]:
    package = _Package(path)
    slides = package.names(r"ppt/slides/slide\d+\.xml")
    if not slides:
        raise UnreadableError("o arquivo não é uma apresentação do PowerPoint")
    for number, name in enumerate(slides, 1):
        root = package.xml(name)
        if root is None:
            continue
        lines = [
            "".join(t.text or "" for t in paragraph.iter(f"{_A}t"))
            for paragraph in root.iter(f"{_A}p")
        ]
        yield f"slide {number}", "\n".join(line for line in lines if line.strip())


def _xlsx(path: Path) -> Iterator[tuple[str, str]]:
    package = _Package(path)
    book = package.xml("xl/workbook.xml")
    links = package.xml("xl/_rels/workbook.xml.rels")
    if book is None or links is None:
        raise UnreadableError("o arquivo não é uma planilha do Excel")
    strings = package.xml("xl/sharedStrings.xml")
    shared = (
        []
        if strings is None
        else ["".join(t.text or "" for t in si.iter(f"{_S}t")) for si in strings.iter(f"{_S}si")]
    )
    targets = {link.get("Id", ""): link.get("Target", "") for link in links}
    for sheet in book.iter(f"{_S}sheet"):
        target = targets.get(sheet.get(f"{_R}id", ""), "")
        name = target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target)
        root = package.xml(posixpath.normpath(name)) if target else None
        if root is not None:
            rows = [_cells(row, shared) for row in root.iter(f"{_S}row")]
            yield from _table(sheet.get("name", ""), rows)


def _cells(row: ElementTree.Element, shared: list[str]) -> list[str]:
    cells: list[str] = []
    for cell in row.iter(f"{_S}c"):
        column = _column(cell.get("r", ""))
        while column is not None and len(cells) < min(column, 500):
            cells.append("")  # uma célula vazia não aparece no arquivo
        kind, value = cell.get("t", ""), cell.find(f"{_S}v")
        text = "" if value is None else value.text or ""
        if kind == "s":
            text = shared[int(text)] if text.isdigit() and int(text) < len(shared) else ""
        elif kind == "inlineStr":
            text = "".join(t.text or "" for t in cell.iter(f"{_S}t"))
        cells.append(text.replace("\n", " "))
    return cells


def _column(reference: str) -> int | None:
    letters = re.match(r"[A-Z]{1,3}", reference)
    if letters is None:
        return None
    number = 0
    for letter in letters[0]:
        number = number * 26 + ord(letter) - 64
    return number - 1


# ------------------------------------------------------------- PDF


def _pdf(path: Path) -> Iterator[tuple[str, str]]:
    from pypdf import PdfReader
    from pypdf.errors import PyPdfError

    try:
        reader = PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            raise UnreadableError("o PDF tem senha")
        for number, page in enumerate(reader.pages, 1):
            yield f"página {number}", page.extract_text()
    except PyPdfError as error:
        raise UnreadableError("o PDF está quebrado") from error


def main() -> NoReturn:
    _, path, extension = sys.argv
    try:
        answer: dict[str, object] = {"sections": parse(Path(path), extension)}
    except UnreadableError as error:
        answer = {"error": str(error)}
    except RecursionError, ValueError, LookupError, OSError, MemoryError, ArithmeticError:
        answer = {"error": "o arquivo está quebrado"}
    json.dump(answer, sys.stdout)
    sys.exit(0)


if __name__ == "__main__":
    main()
