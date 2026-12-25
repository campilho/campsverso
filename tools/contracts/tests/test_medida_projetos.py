"""O nível de autonomia e as intervenções de um projeto, dos fatos e da lista à mão (ADR-0109)."""

from pathlib import Path
from typing import Any

import pytest

from campsverso_tools.medida import collect, main, render
from campsverso_tools.medida_projetos import Project, read_interventions

OFFICE = "campsverso.office."
NAME = "projeto-ficha"
A, B, C = "a" * 40, "b" * 40, "c" * 40


def _fact(kind: str, at: str, /, **data: Any) -> dict[str, Any]:
    hour, minute = at.split(":")
    tick = int(hour) * 60 + int(minute)
    simtime = f"2026-12-21T{at}:00-03:00"
    return {"type": kind, "simtime": simtime, "time": "x", "tick": tick, "data": data}


def _office(kind: str, at: str, /, **data: Any) -> dict[str, Any]:
    return _fact(OFFICE + kind, at, **data)


def _ticket(number: int) -> dict[str, Any]:
    return {"ticket_id": f"pedido-{number:03d}", "number": number}


def _seat(human: bool, at: str) -> dict[str, Any]:
    controller = {"type": "human", "id": "human/ana"} if human else {"type": "llm", "id": "llm/x"}
    kind = "possessed" if human else "released"
    return _fact(f"campsverso.avatar.{kind}.v1", at, avatar_id="gerente", controller=controller)


def _start(via: str) -> list[dict[str, Any]]:
    """Da abertura ao plano aprovado, com um pedido criado."""
    opened = {"project_id": NAME, "title": "A ficha", "budget_usd": 25}
    return [
        _office("ticket.created.v1", "09:00", **_ticket(1), project=NAME, function="planejar"),
        _office("project.opened.v1", "09:00", **opened),
        _office("ticket.delivered.v1", "09:30", **_ticket(1)),
        _office("ticket.pr_opened.v1", "09:31", **_ticket(1), head=A),
        _office("ticket.approved.v1", "09:40", **_ticket(1), by="gerente"),
        _office("ticket.created.v1", "09:40", **_ticket(2), project=NAME, function="programar"),
        _office("project.planned.v1", "09:40", project_id=NAME, by="gerente", via=via),
    ]


def _delivered(*, by_hand: bool = False) -> list[dict[str, Any]]:
    """O pedido 2, da entrega ao ramo do projeto."""
    accepted = _office("ticket.approved.v1", "10:10", **_ticket(2), by="gerente")
    return [
        _office("ticket.delivered.v1", "10:00", **_ticket(2)),
        _office("ticket.pr_opened.v1", "10:01", **_ticket(2), head=B),
        _office("ticket.pr_updated.v1", "10:05", **_ticket(2), head=B, ci="success"),
        *([_seat(True, "10:09"), accepted, _seat(False, "10:11")] if by_hand else [accepted]),
        _office("ticket.pr_merged.v1", "10:12", **_ticket(2)),
        _office("ticket.accepted.v1", "10:12", **_ticket(2), by="gerente"),
    ]


PROMOTED = _office("project.promoted.v1", "18:00", project_id=NAME, pull_request=9)


def _only(events: list[dict[str, Any]]) -> Project:
    (project,) = collect(events).projects.values()
    return project


def test_o_plano_pelo_telefone_e_nada_a_mao_e_o_n3() -> None:
    spent = {"cost_usd": 1.5, "charged": True}
    events = [
        *_start("telefone"),
        _fact("campsverso.llm.call.completed.v1", "09:50", ticket_id="pedido-002", **spent),
        _fact("campsverso.llm.call.completed.v1", "09:51", project_id=NAME, **spent),
        _fact("campsverso.llm.call.completed.v1", "09:52", ticket_id="pedido-099", **spent),
        _office("hand.answered.v1", "09:55", **_ticket(2), by="gerente", channel="phone"),
        _office("ticket.delivered.v1", "09:56", **_ticket(2)),
        _office("ticket.returned.v2", "09:57", **_ticket(2), by="gerente", via="revisor"),
        *_delivered(),
        PROMOTED,
    ]
    project = _only(events)
    assert (project.level, project.interventions) == ("N3", [])
    assert (project.tickets, project.returns, project.cost) == (1, 1, 3.0)
    report = render("w", Path("arquivo"), collect(events))
    row = "| ficha | N3 | promovido | telefone | 1 | 0 | 1 | 0 | US$ 3,00 | US$ 25,00 | 9 h |"
    assert row in report
    assert "As intervenções" not in report


def test_o_plano_aprovado_na_tela_e_o_n2() -> None:
    assert _only([_seat(True, "08:00"), *_start("tela")]).level == "N2"
    assert "| ficha | N2 até aqui |" in render("w", Path("x"), collect(_start("tela")))


def test_antes_do_plano_aprovado_nao_ha_nivel() -> None:
    assert _only(_start("tela")[:-1]).level is None


@pytest.mark.parametrize(
    ("events", "what"),
    [
        (_delivered(by_hand=True), "aceitou o pedido 2"),
        (
            [*_delivered()[:2], _office("ticket.pr_updated.v1", "10:08", **_ticket(2), head=C)],
            "um commit no ramo do pedido 2, sem uma entrega do dev",
        ),
        (
            [*_delivered()[:3], _office("ticket.pr_merged.v1", "10:12", **_ticket(2))],
            "mesclou à mão o PR do pedido 2",
        ),
        (
            [
                _seat(True, "10:00"),
                _office("ticket.returned.v2", "10:01", **_ticket(2), by="gerente", comment="x"),
            ],
            "devolveu o pedido 2",
        ),
    ],
)
def test_mexer_no_trabalho_leva_ao_n1(events: list[dict[str, Any]], what: str) -> None:
    project = _only([*_start("telefone"), *events])
    assert [i.what for i in project.interventions] == [what]
    assert project.level == "N1"


def test_o_teto_e_a_mao_na_tela_contam_e_nao_baixam_o_nivel() -> None:
    limits = "campsverso.ops.budget.limits_changed.v1"
    events = [
        *_start("telefone"),
        _fact(limits, "10:00", usd_total=30, projects={NAME: 25}),  # o mesmo teto
        _fact(limits, "10:01", usd_total=30, projects={NAME: 40, "projeto-outro": 3}),
        _seat(True, "10:02"),
        _office("hand.answered.v1", "10:03", **_ticket(2), by="gerente", channel="screen"),
        _office("session.pause_requested.v1", "10:04", **_ticket(2), by="gerente", via="tela"),
    ]
    project = _only(events)
    assert [i.what for i in project.interventions] == [
        "trocou o teto de US$ 25,00 para US$ 40,00",
        "respondeu na tela a mão do pedido 2",
        "pausou o pedido 2 na tela",
    ]
    assert (project.level, project.budget) == ("N3", 40)


def test_arquivar_o_projeto_nao_conta_cada_pedido_arquivado() -> None:
    events = [
        *_start("telefone"),
        _seat(True, "11:00"),
        _office("ticket.archived.v1", "11:05", **_ticket(2), by="gerente"),
        _office("project.archived.v1", "11:05", project_id=NAME, by="gerente"),
    ]
    project = _only(events)
    assert (project.interventions, project.state) == ([], "arquivado")


def test_o_desenho_que_o_kernel_aceita_nao_e_uma_intervencao() -> None:
    drawing = _office("ticket.created.v1", "09:05", **_ticket(3), project=NAME, function="desenhar")
    events = [
        *_start("telefone"),
        _seat(True, "09:01"),
        drawing,
        _office("ticket.delivered.v1", "09:20", **_ticket(3)),
        _office("ticket.accepted.v1", "09:20", **_ticket(3), by="gerente"),
    ]
    assert _only(events).interventions == []
    # Devolver o desenho à mão continua contando.
    returned = _office("ticket.returned.v2", "09:30", **_ticket(3), by="gerente", comment="x")
    assert [i.what for i in _only([*events, returned]).interventions] == ["devolveu o pedido 3"]


def test_um_topo_velho_que_volta_nao_e_um_commit() -> None:
    events = [
        *_start("telefone"),
        *_delivered()[:3],
        _office("ticket.returned.v2", "10:20", **_ticket(2), by="gerente", via="revisor"),
        _office("ticket.delivered.v1", "10:40", **_ticket(2)),
        _office("ticket.pr_updated.v1", "10:41", **_ticket(2), head=C),
        _office("ticket.pr_updated.v1", "10:42", **_ticket(2), head=B),
        _office("ticket.pr_updated.v1", "10:43", **_ticket(2), head=C),
    ]
    assert _only(events).interventions == []


def test_o_topo_velho_relatado_antes_do_novo_nao_gasta_a_entrega() -> None:
    events = [
        *_start("telefone"),
        *_delivered()[:3],
        _office("ticket.returned.v2", "10:20", **_ticket(2), by="gerente", via="revisor"),
        _office("ticket.delivered.v1", "10:40", **_ticket(2)),
        _office("ticket.pr_updated.v1", "10:41", **_ticket(2), head=B),
        _office("ticket.pr_updated.v1", "10:42", **_ticket(2), head=C),
    ]
    assert _only(events).interventions == []


WRITTEN = """
- projeto: ficha
  quando: 2026-12-21 10:30
  o_que: um conserto | no main
  por_que: o App não mesclava
  mexeu_no_trabalho: true
- projeto: de-outro-mundo
  quando: 2026-12-21 10:30
  o_que: x
  por_que: y
  mexeu_no_trabalho: false
"""


def test_a_lista_escrita_a_mao_entra_na_conta(tmp_path: Path) -> None:
    path = tmp_path / "intervencoes.yaml"
    path.write_text(WRITTEN, encoding="utf-8")
    measure = collect(_start("telefone"), interventions=read_interventions(path))
    assert measure.projects[NAME].level == "N1"
    report = render("w", Path("x"), measure)
    assert "| 2026-12-21 10:30 | um conserto / no main | sim | o App não mesclava |" in report
    assert "de-outro-mundo" not in report


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        ("projeto: ficha", "pede uma lista"),
        ("- {projeto: ficha}", "a 1ª pede projeto"),
        (WRITTEN.replace("10:30", "cedo", 1), "AAAA-MM-DD"),
        (WRITTEN.replace("true", "talvez"), "true ou false"),
    ],
)
def test_uma_intervencao_mal_escrita_nao_some_da_conta(
    tmp_path: Path, text: str, reason: str
) -> None:
    path = tmp_path / "intervencoes.yaml"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=reason):
        read_interventions(path)
    assert main([str(tmp_path), "--intervencoes", str(path)]) == 2


def test_a_lista_do_repositorio_se_le() -> None:
    read_interventions(Path(__file__).parents[3] / "docs/arena/intervencoes.yaml")


def test_o_periodo_escolhe_o_projeto_e_o_conta_inteiro() -> None:
    assert collect(_start("tela"), since="2026-12-22").projects == {}
    assert collect(_start("tela"), since="2026-12-21").projects[NAME].level == "N2"
