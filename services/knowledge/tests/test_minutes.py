"""As atas das reuniões na Revisão do FOS 9000 (o M37, ADR-0108). As falas são inventadas."""

from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from campsverso_adapters import FakeWallClock, SqliteKnowledge
from campsverso_knowledge.library import Library
from campsverso_knowledge.minutes import minutes_drafts
from campsverso_ports import Reader

W = "office-1"
NAMES = {"kenji": "Kenji", "livia": "Lívia"}
OWNER = Reader("ana", reserved=True, pending=True)


def fact(kind: str, /, **data: Any) -> dict[str, Any]:
    return {
        "type": f"campsverso.office.{kind}.v1",
        "worldid": W,
        "simtime": "2026-12-21T09:20:00-03:00",
        "data": data,
    }


def meeting(number: int, kind: str, *said: dict[str, Any], **more: Any) -> list[dict[str, Any]]:
    about = {"meeting_id": f"reuniao-{number:03d}"}
    head = {**about, "kind": kind, "project_id": "projeto-agenda", **more}
    return [
        fact("meeting.called", **head, agenda="O que falta saber.", people=["kenji", "livia"]),
        *(fact("meeting.said", **about, round=1, **s) for s in said),
        fact("meeting.closed", **head, reason="completa", spoke=[s["avatar_id"] for s in said]),
    ]


def asked(number: int, question: str) -> dict[str, Any]:
    return fact(
        "question.raised",
        question_id=f"pergunta-{number:03d}",
        meeting_id="reuniao-001",
        question=question,
        options=["Todos", "Só o gerente"],
        recommended=1,
    )


def replied(number: int, how: str, **more: Any) -> dict[str, Any]:
    return fact("question.answered", question_id=f"pergunta-{number:03d}", how=how, **more)


OPENING = [
    *meeting(
        1,
        "abertura",
        {"avatar_id": "kenji", "text": "Falta saber quem reserva."},
        {"avatar_id": "livia", "text": "E quem cancela."},
    ),
    asked(1, "Quem reserva?"),
    asked(2, "Quem cancela?"),
    asked(3, "Com aviso?"),
]
ANSWERS = [
    replied(1, "delegada", option=1),
    replied(2, "texto", answer="Quem reservou."),
    replied(3, "pulada"),
]


def test_a_ata_da_abertura_espera_a_ultima_resposta() -> None:
    assert minutes_drafts([*OPENING, *ANSWERS[:2]], NAMES) == []
    (draft,) = minutes_drafts([*OPENING, *ANSWERS], NAMES)
    assert draft.title == "Reunião de abertura do projeto agenda, 21/12/2026"
    assert (draft.kind, draft.project, draft.origin.source) == (
        "record",
        "agenda",
        "reuniao/office-1/reuniao-001",
    )
    assert draft.summary == (
        "A ata, montada dos fatos. Falaram: Kenji, Lívia."
        " Perguntas respondidas pelo proprietário: 3."
    )
    assert [s.place for s in draft.sections] == [
        "a pauta",
        "o que cada um disse",
        "as perguntas e as respostas",
    ]
    assert draft.sections[2].text == (
        "Quem reserva?\nOs devs decidiram: Todos\n\n"
        "Quem cancela?\nO dono: Quem reservou.\n\n"
        "Com aviso?\nPulada: ficou em aberto."
    )


def test_a_de_rota_diz_a_saida_de_cada_um_e_o_repasse_nao_vira_ata() -> None:
    route = meeting(
        2,
        "rota",
        {"avatar_id": "kenji", "text": "São duas coisas.", "choice": "dividir"},
        ticket_id="pedido-007",
    )
    daily = meeting(3, "repasse", {"avatar_id": "kenji", "text": "Sigo no teste."})
    nobody = meeting(4, "rota", ticket_id="pedido-008")
    running = meeting(5, "rota", {"avatar_id": "kenji", "text": "x"})[:-1]
    (draft,) = minutes_drafts([*route, *daily, *nobody, *running], NAMES)
    assert draft.title == "Reunião de rota do pedido 007, do projeto agenda, 21/12/2026"
    assert draft.sections[1].text == "Kenji: São duas coisas. (apoia dividir o pedido)"


def test_a_ata_passa_pela_revisao_uma_vez_so() -> None:
    port = SqliteKnowledge(":memory:")
    clock = FakeWallClock(datetime(2026, 12, 21, 13, tzinfo=UTC))
    library = Library(port, clock, ZoneInfo("America/Sao_Paulo"), organization="x", cap_usd=1)
    secret = {"avatar_id": "kenji", "text": "O CPF é 529.982.247-25."}
    drafts = minutes_drafts([*OPENING, *ANSWERS, *meeting(2, "rota", secret)], NAMES)
    assert port.sync_minutes(drafts, library.now()) == 2
    (held,) = port.items(OWNER, statuses=("held",))  # um dado sensível retém a ata
    (item,) = port.items(OWNER, statuses=("proposed",))
    assert "rota" in held.title
    assert port.items(OWNER) == []  # nada entra no acervo sem uma pessoa
    port.discard(item.item_id, "ana", library.now(), library.now())
    assert [i.item_id for i in port.purge(library.now())] == [item.item_id]
    assert port.sync_minutes(drafts, library.now()) == 0  # o descarte não a traz de volta


def test_o_desenho_de_cada_dev_vira_um_documento_do_projeto() -> None:
    """O M38 (ADR-0110): o desenho que um dev escreve antes do plano entra na Revisão, sem esperar
    reunião nenhuma."""
    text = "## O que eu faria\nA agenda num calendário.\n\n## Os riscos\nO fuso."
    designed = fact(
        "project.designed",
        project_id="projeto-agenda",
        ticket_id="pedido-004",
        number=4,
        by="livia",
        text=text,
    )
    (draft,) = minutes_drafts([designed], NAMES)
    assert draft.title == "O desenho de Lívia no projeto agenda, 21/12/2026"
    assert (draft.kind, draft.project, draft.size) == ("document", "agenda", len(text))
    assert draft.origin.source == "desenho/office-1/pedido-004"
    assert draft.sections[0].text == text
    assert draft.held == ()
