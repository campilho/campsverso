"""A leitura dos arquivos do acervo (o M36, ADR-0107): num processo à parte, com prazo e teto, sem o
ambiente de quem chama. Os arquivos são montados aqui; os nomes e os textos são inventados."""

import os
import zipfile
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from campsverso_adapters import documents
from campsverso_adapters.document_parse import markdown_sections
from campsverso_adapters.documents import ProcessDocumentReader
from campsverso_ports import Section, UnreadableDocumentError

WORD = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
SHEET = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
LINKS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def read(path: Path, name: str | None = None) -> tuple[Section, ...]:
    return ProcessDocumentReader().read(path, name or path.name)


def package(path: Path, parts: dict[str, str]) -> Path:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as file:
        for name, text in parts.items():
            file.writestr(name, text)
    return path


def pdf(path: Path, *pages: str, password: str | None = None) -> Path:
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(300, 300)
        if text:
            font = DictionaryObject(
                {
                    NameObject("/Type"): NameObject("/Font"),
                    NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica"),
                }
            )
            fonts = DictionaryObject({NameObject("/F1"): font})
            page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): fonts})
            stream = DecodedStreamObject()
            stream.set_data(f"BT /F1 12 Tf 20 200 Td ({text}) Tj ET".encode("latin-1"))
            page[NameObject("/Contents")] = stream
    if password is not None:
        writer.encrypt(password, algorithm="RC4-128")
    with path.open("wb") as file:
        writer.write(file)
    return path


def test_o_markdown_vira_uma_secao_por_titulo() -> None:
    text = (
        "antes\n# Feira\nabre às 8\n```\n# não é título\n```\n### Pão\nna sexta\n## Mel\nna terça"
    )
    assert list(markdown_sections(text)) == [
        ("", "antes"),
        ("Feira", "abre às 8\n```\n# não é título\n```"),
        ("Feira > Pão", "na sexta"),
        ("Feira > Mel", "na terça"),
    ]


def test_o_texto_se_le_em_utf8_e_no_do_windows(tmp_path: Path) -> None:
    for encoding in ("utf-8", "utf-8-sig", "utf-16", "cp1252"):
        path = tmp_path / f"{encoding}.txt"
        path.write_bytes("O pão é às terças".encode(encoding))
        assert read(path) == (Section("", "O pão é às terças"),)


def test_a_planilha_repete_o_cabecalho_em_cada_parte(tmp_path: Path) -> None:
    path = tmp_path / "precos.csv"
    path.write_text("\n".join(["item;preço", *(f"pão {n};{n}" for n in range(70))]), "utf-8")
    first, second = read(path)
    assert (first.place, second.place) == ("linhas 2 a 61", "linhas 62 a 71")
    assert second.text.splitlines()[:2] == ["item | preço", "pão 60 | 60"]


def test_o_word_o_excel_e_o_powerpoint(tmp_path: Path) -> None:
    def paragraph(text: str, style: str = "") -> str:
        mark = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f"<w:p>{mark}<w:r><w:t>{text}</w:t></w:r></w:p>"

    cells = "".join(f"<w:tc>{paragraph(text)}</w:tc>" for text in ("dia", "terça"))
    table = f"<w:tbl><w:tr>{cells}</w:tr></w:tbl>"
    body = paragraph("Entregas", "Heading1") + paragraph("O mel chega cedo.") + table
    word = package(
        tmp_path / "ata.docx",
        {"word/document.xml": f"<w:document {WORD}><w:body>{body}</w:body></w:document>"},
    )
    assert read(word) == (Section("Entregas", "O mel chega cedo.\n\ndia | terça"),)

    sheet = package(
        tmp_path / "contas.xlsx",
        {
            "xl/workbook.xml": f'<workbook {SHEET} xmlns:r="{LINKS}"><sheets>'
            '<sheet name="Maio" r:id="rId1"/></sheets></workbook>',
            "xl/_rels/workbook.xml.rels": '<Relationships xmlns="http://schemas.openxmlformats.org/'
            'package/2006/relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/>'
            "</Relationships>",
            "xl/sharedStrings.xml": f"<sst {SHEET}><si><t>item</t></si><si><t>valor</t></si></sst>",
            "xl/worksheets/sheet1.xml": f'<worksheet {SHEET}><sheetData><row><c r="A1" t="s"><v>0'
            '</v></c><c r="C1" t="s"><v>1</v></c></row><row><c r="A2" t="inlineStr"><is><t>mel</t>'
            '</is></c><c r="C2"><v>12.5</v></c></row></sheetData></worksheet>',
        },
    )
    (found,) = read(sheet)
    assert found == Section("Maio, linhas 2 a 2", "item |  | valor\nmel |  | 12.5")

    drawing = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
    slides = package(
        tmp_path / "fala.pptx",
        {
            f"ppt/slides/slide{n}.xml": f"<s {drawing}><a:p><a:r><a:t>{text}</a:t></a:r></a:p></s>"
            for n, text in ((10, "fim"), (2, "começo"))
        },
    )
    assert [s.text for s in read(slides)] == ["começo", "fim"]


def test_o_pdf_com_texto_so_de_imagem_e_com_senha(tmp_path: Path) -> None:
    found = read(pdf(tmp_path / "a.pdf", "O mel chega na terca", "", "Fim"))
    assert found == (Section("página 1", "O mel chega na terca"), Section("página 3", "Fim"))
    assert read(pdf(tmp_path / "foto.pdf", "")) == ()  # a pessoa escreve a descrição
    with pytest.raises(UnreadableDocumentError, match="senha"):
        read(pdf(tmp_path / "b.pdf", "segredo", password="azul"))
    broken = tmp_path / "c.pdf"
    broken.write_bytes(b"nada de PDF aqui")
    with pytest.raises(UnreadableDocumentError):
        read(broken)


def test_o_arquivo_hostil_e_recusado_com_o_motivo(tmp_path: Path) -> None:
    bomb = '<!DOCTYPE w [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]>'
    document = f"{bomb}<w:document {WORD}><w:body><w:p/></w:body></w:document>"
    with pytest.raises(UnreadableDocumentError, match="entidades"):
        read(package(tmp_path / "x.docx", {"word/document.xml": document}))
    utf16 = tmp_path / "y.docx"
    with zipfile.ZipFile(utf16, "w") as file:
        file.writestr(
            "word/document.xml",
            f'<?xml version="1.0" encoding="utf-16"?>{document}'.encode("utf-16"),
        )
    with pytest.raises(UnreadableDocumentError, match="entidades"):
        read(utf16)
    with pytest.raises(UnreadableDocumentError, match="cresce demais"):
        read(package(tmp_path / "z.docx", {"word/document.xml": " " * 41_000_000}))
    with pytest.raises(UnreadableDocumentError, match="quebrado"):
        read(_written(tmp_path / "w.xlsx", b"PK nada"))
    with pytest.raises(UnreadableDocumentError, match=r"não leio arquivos \.exe"):
        read(_written(tmp_path / "v.exe", b"MZ"))


def _written(path: Path, data: bytes) -> Path:
    path.write_bytes(data)
    return path


def test_a_imagem_entra_so_com_a_descricao(tmp_path: Path) -> None:
    assert read(_written(tmp_path / "foto.PNG", b"\x89PNG")) == ()


def test_o_leitor_nao_recebe_o_ambiente_e_respeita_o_prazo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("UMA_CHAVE", "azul")
    spy = _written(
        tmp_path / "espia.py",
        b"import json, os, sys\n"
        b"json.dump({'sections': [['', ' '.join(sorted(os.environ))]]}, sys.stdout)\n",
    )
    monkeypatch.setattr(documents, "SCRIPT", spy)
    path = _written(tmp_path / "a.txt", b"x")
    assert "UMA_CHAVE" in os.environ
    (seen,) = read(path)
    assert "UMA_CHAVE" not in seen.text
    monkeypatch.setattr(
        documents, "SCRIPT", _written(tmp_path / "lento.py", b"import time\ntime.sleep(30)\n")
    )
    with pytest.raises(UnreadableDocumentError, match="prazo"):
        ProcessDocumentReader(seconds=0.5).read(path, "a.txt")
    hungry = b"import time\nx = bytearray(80_000_000)\ntime.sleep(30)\n"
    monkeypatch.setattr(documents, "SCRIPT", _written(tmp_path / "fome.py", hungry))
    with pytest.raises(UnreadableDocumentError, match="memória"):
        ProcessDocumentReader(memory_mb=40).read(path, "a.txt")
