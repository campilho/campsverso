"""O acervo em SQLite (o M36, ADR-0107): a vida de um item, quem vê o quê e a busca por palavras.
Os nomes e os textos são inventados."""

import sqlite3
from dataclasses import replace
from pathlib import Path

import pytest

from campsverso_adapters.knowledge_sqlite import SqliteKnowledge, match_words, split_excerpts
from campsverso_ports import Draft, Item, KnowledgeError, Origin, Reader, Section

OWNER = Reader("rosa", reserved=True, memories=True, pending=True)
PLAYER = Reader("ana")
T0, T1, T2 = "2026-12-19T10:00:00Z", "2026-12-19T11:00:00Z", "2026-12-20T09:00:00Z"
TODAY = "2026-12-19"


def draft(title: str, text: str = "Um texto qualquer.", by: str = "ana") -> Draft:
    return Draft(title, "document", Origin(by, T0, "conversa"), (Section("Início", text),))


def add(base: SqliteKnowledge, given: Draft) -> Item:
    return base.approve(base.propose(given).item_id, "rosa", T1)


@pytest.fixture
def base() -> SqliteKnowledge:
    return SqliteKnowledge(":memory:")


def titles(base: SqliteKnowledge, text: str, reader: Reader = PLAYER) -> list[str]:
    return [e.title for e in base.search(text, reader, today=TODAY).excerpts]


def test_so_o_aprovado_entra_na_busca(base: SqliteKnowledge) -> None:
    item = base.propose(draft("Contrato do mel", "O mel é entregue às terças."))
    assert (item.item_id, item.status) == ("item-0001", "proposed")
    assert titles(base, "quando entregam o mel?") == []
    done = base.approve(item.item_id, "rosa", T1)
    assert (done.status, done.origin.by, done.origin.approved_by) == ("approved", "ana", "rosa")
    assert titles(base, "quando entregam o mel?") == ["Contrato do mel"]
    base.archive(item.item_id, "rosa", T2)
    assert titles(base, "mel") == []
    assert base.restore(item.item_id, "rosa", T2).status == "approved"
    assert titles(base, "mel") == ["Contrato do mel"]


def test_a_busca_ignora_os_acentos_e_acha_o_plural(base: SqliteKnowledge) -> None:
    add(base, draft("Férias", "A solicitação é feita no formulário azul."))
    for words in ("solicitacao", "SOLICITAÇÃO", "formulário azul", "ferias"):
        assert titles(base, words) == ["Férias"]
    add(base, draft("Viagens", "Os relatórios vão à pasta."))
    assert titles(base, "relatório") == ["Viagens"]  # a palavra da busca é o começo da do texto
    assert titles(base, "o de para com") == []  # só palavras comuns
    assert titles(base, '"mel" OR * NEAR(') == []  # os sinais do FTS5 são texto


def test_o_titulo_pesa_mais_que_o_texto(base: SqliteKnowledge) -> None:
    add(base, draft("Ata de maio", "Falamos do orçamento, de passagem."))
    add(base, draft("Orçamento de 2027", "Os números do ano."))
    assert titles(base, "orçamento")[0] == "Orçamento de 2027"


def test_o_reservado_nao_sai_para_quem_nao_pode_e_a_busca_avisa(base: SqliteKnowledge) -> None:
    add(base, replace(draft("Salários", "A tabela dos salários."), reserved=True))
    add(base, draft("Horário", "Os salários caem no dia 5."))
    found = base.search("salários", PLAYER, today=TODAY)
    assert ([e.title for e in found.excerpts], found.hidden) == (["Horário"], 1)
    secret = base.search("salários", OWNER, today=TODAY)
    assert ({e.title for e in secret.excerpts}, secret.hidden) == ({"Salários", "Horário"}, 0)
    hidden = next(e for e in secret.excerpts if e.title == "Salários")
    assert base.excerpt(hidden.excerpt_id, PLAYER) is None
    assert base.item(hidden.item_id, PLAYER) is None
    assert base.sections(hidden.item_id, PLAYER) == []
    assert [i.title for i in base.items(PLAYER)] == ["Horário"]


def test_o_que_nunca_sai_aparece_so_pelo_titulo(base: SqliteKnowledge) -> None:
    add(base, replace(draft("Senha do cofre", "A senha é azul-claro."), restricted=True))
    for reader in (PLAYER, OWNER):
        (found,) = base.search("senha do cofre", reader, today=TODAY).excerpts
        assert (found.title, found.text, found.restricted) == ("Senha do cofre", "", True)


def test_a_proposta_so_aparece_para_quem_revisa_e_para_quem_propos(base: SqliteKnowledge) -> None:
    item = base.propose(draft("Ideia", by="ana"))
    assert base.item(item.item_id, PLAYER) is not None
    assert base.item(item.item_id, Reader("beto")) is None
    assert base.item(item.item_id, OWNER) is not None


def test_o_retido_so_se_aprova_depois_de_liberado(base: SqliteKnowledge) -> None:
    item = base.propose(replace(draft("Cadastro"), held=("um CPF na linha 3",)))
    assert item.status == "held"
    with pytest.raises(KnowledgeError, match="held"):
        base.approve(item.item_id, "rosa", T1)
    assert base.release(item.item_id, "rosa", T1).status == "proposed"
    assert base.approve(item.item_id, "rosa", T2).held == ("um CPF na linha 3",)


def test_aprovar_o_novo_arquiva_o_que_ele_substitui(base: SqliteKnowledge) -> None:
    old = add(base, draft("Preço do mel", "O pote custa 20."))
    new = add(base, replace(draft("Preço do mel, novo", "O pote custa 25."), replaces=old.item_id))
    (gone,) = base.items(OWNER, statuses=["archived"])
    assert (gone.item_id, gone.replaced_by) == (old.item_id, new.item_id)
    assert titles(base, "pote") == ["Preço do mel, novo"]


def test_o_vencido_sai_da_busca_e_das_regras(base: SqliteKnowledge) -> None:
    rule = replace(draft("Datas", "A data vai por extenso."), kind="rule", valid_until=TODAY)
    add(base, rule)
    assert [r.title for r in base.rules(TODAY)] == ["Datas"]
    assert base.rules("2026-12-20") == []
    assert base.search("extenso", OWNER, today="2026-12-20").excerpts == ()


def test_o_descarte_espera_a_hora_e_apaga_o_texto_e_o_registro(base: SqliteKnowledge) -> None:
    item = add(base, draft("Rascunho do mel", "Um segredo do mel."))
    base.discard(item.item_id, "rosa", T1, "2026-12-26T11:00:00Z")
    assert titles(base, "segredo") == []
    assert base.purge("2026-12-26T10:59:59Z") == []
    assert base.restore(item.item_id, "rosa", T2).status == "approved"
    base.discard(item.item_id, "rosa", T2, "2026-12-27T09:00:00Z")
    (gone,) = base.purge("2026-12-27T09:00:00Z")
    assert gone.item_id == item.item_id
    assert base.item(item.item_id, OWNER) is None
    assert all("mel" not in entry.detail for entry in base.log())
    assert base.log()[0].action == "discarded"
    assert base.propose(draft("Outro")).item_id == "item-0002"  # o número não volta


def test_a_ficha_muda_sem_mudar_o_texto(base: SqliteKnowledge) -> None:
    item = add(base, replace(draft("Titulo velho", "O corpo."), project="horta"))
    new = base.amend(item.item_id, "rosa", T2, title="Girassol", project="", reserved=True)
    assert (new.title, new.project, new.reserved) == ("Girassol", None, True)
    assert titles(base, "girassol", OWNER) == ["Girassol"]
    assert titles(base, "velho", OWNER) == []


def test_o_repositorio_entra_aprovado_e_se_atualiza(base: SqliteKnowledge) -> None:
    def doc(path: str, sha: str, text: str) -> Draft:
        origin = Origin("repositorio", T0, path, commit="abc1234")
        return Draft(path, "document", origin, (Section("Início", text),), sha256=sha)

    first = [doc("docs/a.md", "1", "O tick de girassol."), doc("docs/b.md", "2", "Outro.")]
    assert base.sync_repository(first, "versão abc1234", T0) == 2
    assert base.sync_repository(first, "versão abc1234", T1) == 0
    (item,) = [i for i in base.items(PLAYER) if i.title == "docs/a.md"]
    assert (item.status, item.origin.commit) == ("approved", "abc1234")
    assert base.sync_repository([doc("docs/a.md", "3", "O tick de margarida.")], "v2", T2) == 2
    assert [i.title for i in base.items(PLAYER)] == ["docs/a.md"]
    assert titles(base, "girassol") == []
    assert titles(base, "margarida") == ["docs/a.md"]


def test_o_gasto_do_mes_soma_e_o_registro_pagina(base: SqliteKnowledge) -> None:
    assert base.spend("2026-12", 0.25) == 0.25
    assert base.spend("2026-12", 0.5) == 0.75
    assert base.spend("2027-01", 0.0) == 0.0
    for n in range(5):
        base.note("ana", T0, "asked", None, f"pergunta {n}")
    newest = base.log(limit=2)
    assert [e.detail for e in newest] == ["pergunta 4", "pergunta 3"]
    assert [e.detail for e in base.log(limit=2, before=newest[-1].entry_id)] == [
        "pergunta 2",
        "pergunta 1",
    ]


def test_o_acervo_reabre_e_recusa_um_formato_mais_novo(tmp_path: Path) -> None:
    path = tmp_path / "acervo" / "acervo.sqlite"
    base = SqliteKnowledge(path)
    add(base, draft("Guardado", "Fica no disco."))
    base.close()
    again = SqliteKnowledge(path)
    assert titles(again, "disco") == ["Guardado"]
    again.close()
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA user_version = 99")
    db.close()
    with pytest.raises(KnowledgeError, match="formato 99"):
        SqliteKnowledge(path)


def test_os_trechos_cortam_entre_paragrafos_e_nada_se_perde() -> None:
    text = "\n\n".join(f"Parágrafo {n} " + "palavra " * 40 for n in range(12))
    pieces = split_excerpts(text, 900)
    assert all(len(p) <= 900 for p in pieces)
    assert " ".join(pieces).split() == text.split()
    assert "".join(split_excerpts("x" * 2_500, 1_000)) == "x" * 2_500
    assert split_excerpts("   ") == []


def test_as_palavras_da_busca() -> None:
    assert match_words("Quem aprova a regra?") == '"aprova"* OR "regra"*'
    assert match_words("o M36") == '"m36"'
