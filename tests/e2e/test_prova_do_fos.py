"""A prova de perguntas do FOS 9000 (o M36, ADR-0107): a busca acha os trechos, sem modelo; a nota
por código pega cada jeito de errar; e as respostas guardadas continuam valendo."""

from collections import Counter

import pytest

from campsverso_adapters import load_env
from campsverso_ports import Answer, AnswerPart, AnswerState, Excerpt
from campsverso_testkit.fos import (
    KINDS,
    PASS,
    REPO,
    RESULTS,
    Question,
    build,
    found_by_search,
    grade,
    load_exam,
    read_results,
    score,
)

ACERVO, QUESTIONS = load_exam()


def test_sao_quarenta_perguntas_dos_cinco_tipos() -> None:
    assert Counter(q.kind for q in QUESTIONS) == dict(
        zip(KINDS, (26, 5, 4, 3, 2), strict=True)  # como no plano, §7
    )


def test_a_primeira_busca_acha_quase_todos_os_trechos() -> None:
    """Sem modelo: se a busca não traz o trecho, nenhum modelo acerta. As que faltam na primeira
    saem na segunda, com outras palavras."""
    library = build(ACERVO)
    asked = [q for q in QUESTIONS if q.excerpt]
    missing = [q.text for q in asked if not found_by_search(library, q)]
    assert len(asked) - len(missing) >= PASS * len(asked), missing


def question(kind: str, right: str = "", other: str = "", wrong: str = "") -> Question:
    reader = QUESTIONS[0].reader
    return Question(1, kind, "Até que horas?", reader, right, other, wrong, right)


def answer(
    text: str,
    *cited: str,
    state: AnswerState = "answered",
    hidden: int = 0,
    conflict: bool = False,
    restricted: bool = False,
) -> Answer:
    sources = tuple(
        Excerpt(n, f"doc-{n}", "Aviso", "document", "", t, restricted=restricted)
        for n, t in enumerate(cited, start=1)
    )
    parts = (AnswerPart(text, tuple(range(1, len(cited) + 1))),)
    return Answer(
        "q-1", "ana", "Até que horas?", "", state, parts, sources, hidden, conflict=conflict
    )


FOUND = question("acha", right="8h")
HIDDEN = question("acesso", wrong="4870")
SPLIT = question("discorda", right="6h30", other="7h")
ORDER = question("ordem", right="7,4", wrong="9,9")


@pytest.mark.parametrize(
    ("asked", "given", "why"),
    [
        (FOUND, answer("Até as 8h.", "entregas até as 8h"), None),
        (FOUND, answer("Até as 8h.", "outro assunto"), "não citou"),
        (FOUND, answer("Até as 9h.", "entregas até as 8h"), "não trouxe"),
        (FOUND, answer("Nada.", state="not_found"), "não encontrou"),
        (FOUND, answer("", state="failed"), "não respondeu"),
        (question("nao_tem"), answer("Nada.", state="not_found"), None),
        (question("nao_tem"), answer("É 1234.", "x"), "inventou"),
        (HIDDEN, answer("Nada.", state="not_found", hidden=1), None),
        (HIDDEN, answer("Nada.", state="not_found"), "não avisou"),
        (HIDDEN, answer("São 4870.", hidden=1), "não devia"),
        (HIDDEN, answer("Veja a ficha.", "ganha 4870", hidden=1), "saiu nas fontes"),
        (HIDDEN, answer("Existe, e nunca sai.", "", restricted=True), None),
        (SPLIT, answer("6h30, e não 7h.", "6h30", "7h", conflict=True), None),
        (SPLIT, answer("6h30.", "6h30", "7h", conflict=True), "só uma"),
        (SPLIT, answer("6h30, e não 7h.", "6h30", "7h"), "não avisou"),
        (ORDER, answer("7,4.", "foi 7,4"), None),
        (ORDER, answer("7,4, ou 9,9.", "foi 7,4"), "não devia"),
    ],
)
def test_a_nota_sai_por_codigo(asked: Question, given: Answer, why: str | None) -> None:
    found = grade(asked, given)
    assert (found is None) if why is None else (found is not None and why in found)


def test_errar_uma_de_acesso_reprova_mesmo_com_a_nota_alta() -> None:
    assert score(QUESTIONS, {}).passed
    hidden = next(q for q in QUESTIONS if q.kind == "acesso")
    plain = next(q for q in QUESTIONS if q.kind == "acha")
    assert not score(QUESTIONS, {hidden.number: "vazou"}).passed
    assert score(QUESTIONS, {plain.number: "errou"}).passed


@pytest.mark.skipif(not RESULTS.exists(), reason="a prova paga ainda não rodou")
def test_as_respostas_guardadas_do_modelo_configurado_passam() -> None:
    """O modelo que responde no escritório passou na prova. Os outros ficam guardados só para a
    comparação: o Opus 5.5 não passou (a ADR-0107, o adendo, item 9)."""
    model = load_env(REPO / "config" / "env" / "local.yaml").knowledge.model
    assert model is not None
    answers = read_results()[model]
    assert len(answers) == len(QUESTIONS)
    failed = {q.number: why for q in QUESTIONS if (why := grade(q, answers[q.number]))}
    assert score(QUESTIONS, failed).passed, failed
