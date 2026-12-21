"""As fichas das pessoas (o M34, ADR-0105): a leitura estrita e as fichas do escritório."""

from pathlib import Path

import pytest

from campsverso_adapters.fichas import dev_names, fichas_dir, read_ficha, read_fichas

ROOT = Path(__file__).resolve().parents[3]
OFFICE = fichas_dir(ROOT, "office_campsverso")

TIAGO = """\
type: campsverso.data.ficha.v1
id: tiago
name: Tiago
role: dev
"""


def test_as_fichas_do_escritorio_passam_pelo_schema() -> None:
    fichas = read_fichas(OFFICE)
    assert sorted(fichas) == ["gerente", "kenji", "livia", "mei", "rafael", "tiago", "vigia"]
    assert {key: f.role for key, f in fichas.items()} == {
        "gerente": "gerente",
        "kenji": "dev",
        "livia": "dev",
        "mei": "dev",  # o Rafael e a Mei, do mundo 06 (o M38)
        "rafael": "dev",
        "tiago": "dev",
        "vigia": "vigia",
    }
    assert fichas["livia"].article == "a"
    assert fichas["tiago"].article == "o"  # o padrão do schema
    assert fichas["vigia"].card is None  # ninguém com modelo assume o vigia


def test_o_nome_de_cada_dev_vem_da_ficha() -> None:
    assert dev_names(read_fichas(OFFICE)) == {
        "kenji": "Kenji",
        "livia": "Lívia",
        "mei": "Mei",
        "rafael": "Rafael",
        "tiago": "Tiago",
    }


def test_um_campo_com_erro_de_digitacao_nao_sobe(tmp_path: Path) -> None:
    path = tmp_path / "tiago.yaml"
    path.write_text(TIAGO + "mind: {model: claude-opus-5-5, efort: medium}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="efort"):
        read_ficha(path)


def test_o_id_e_o_nome_do_arquivo(tmp_path: Path) -> None:
    path = tmp_path / "kenji.yaml"
    path.write_text(TIAGO, encoding="utf-8")
    with pytest.raises(ValueError, match="nome do arquivo"):
        read_ficha(path)


def test_sem_a_pasta_nenhuma_ficha(tmp_path: Path) -> None:
    assert read_fichas(tmp_path / "fichas") == {}
    assert read_fichas(fichas_dir(ROOT, "farm_camps")) == {}  # as fazendas não têm fichas
