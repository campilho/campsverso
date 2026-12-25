"""Onde foi o tempo de um projeto, só dos fatos (a ADR-0114)."""

from datetime import timedelta
from pathlib import Path
from typing import Any

from campsverso_tools.medida import collect, render
from campsverso_tools.medida_projetos import Project
from campsverso_tools.medida_tempo import CI, EMPTY, FINAL, HOMOLOGATION, REST, SESSION, Times

NAME = "projeto-ficha"
A, B, C = "a" * 40, "b" * 40, "c" * 40


def _fact(kind: str, at: str, /, day: int = 21, **data: Any) -> dict[str, Any]:
    simtime = f"2026-12-{day}T{at}:00-03:00"
    return {"type": f"campsverso.{kind}", "simtime": simtime, "time": "x", "data": data}


def _ticket(number: int) -> dict[str, Any]:
    return {"ticket_id": f"pedido-{number:03d}", "number": number}


def _created(number: int, at: str, function: str = "programar") -> dict[str, Any]:
    return _fact("office.ticket.created.v1", at, **_ticket(number), project=NAME, function=function)


def _session(number: int, since: str, until: str) -> list[dict[str, Any]]:
    return [
        _fact("office.session.opened.v1", since, **_ticket(number), session=1, dev="mei"),
        _fact("office.session.closed.v1", until, **_ticket(number), session=1, ending="pronto"),
    ]


def _pr(number: int, at: str, /, kind: str = "updated", **data: Any) -> dict[str, Any]:
    return _fact(f"office.ticket.pr_{kind}.v1", at, **_ticket(number), **data)


def _project(events: list[dict[str, Any]]) -> Project:
    events = sorted(events, key=lambda e: str(e["simtime"]))
    (project,) = collect(events).projects.values()
    return project


def _times(events: list[dict[str, Any]]) -> Times:
    times = _project(events).times
    assert times is not None
    assert sum(times.by.values(), timedelta()) == times.total  # nenhum minuto some nem conta duas
    return times


def _minutes(times: Times) -> dict[str, int]:
    return {k: int(v.total_seconds() // 60) for k, v in times.by.items() if v}


REQUESTED = _fact("office.project.requested.v1", "09:00", project_id=NAME, title="A ficha")
PROMOTED = _fact("office.project.promoted.v1", "12:00", project_id=NAME, pull_request=9)


def test_cada_minuto_vai_para_um_lugar_so() -> None:
    integrated = _fact(
        "office.project.integrated.v1", "10:00", project_id=NAME, **_ticket(1), head=C
    )
    times = _times(
        [
            REQUESTED,
            _created(1, "09:10"),
            _created(2, "09:10"),
            *_session(1, "09:10", "09:20"),
            _pr(1, "09:21", kind="opened", head=A),
            _pr(1, "09:50", ci="success"),
            _pr(1, "10:00", kind="merged"),
            integrated,
            # O pedido 2 trabalha enquanto a ponta é homologada: os minutos são da IA.
            *_session(2, "10:01", "10:06"),
            _fact("office.project.homologated.v1", "10:09", project_id=NAME, head=C),
            _fact("office.project.pr_opened.v1", "11:00", project_id=NAME, pull_request=9),
            PROMOTED,
            _fact("office.project.archived.v1", "15:00", project_id=NAME),  # já não conta
        ]
    )
    assert times.total == timedelta(hours=3)
    # O resto: 10 antes da primeira sessão, 1 até o PR, 10 até a mesclagem e 51 até o PR final.
    assert _minutes(times) == {SESSION: 15, CI: 29, HOMOLOGATION: 4, FINAL: 60, REST: 72}


def test_um_topo_novo_recomeca_o_ci_e_um_velho_nao() -> None:
    times = _times(
        [
            REQUESTED,
            _created(1, "09:00"),
            _pr(1, "09:10", kind="opened", head=A),
            _pr(1, "09:20", ci="failure"),  # vermelho e sem ninguém: é o resto
            _pr(1, "10:00", head=B),
            _pr(1, "10:01", head=A),  # a leitura atrasada do vigia
            _pr(1, "10:15", ci="pending"),
            _pr(1, "10:20", ci="success"),
            _pr(1, "11:00", head=A),
            PROMOTED,
        ]
    )
    assert _minutes(times)[CI] == 30


def test_as_sessoes_juntas_contam_sem_os_desenhos() -> None:
    times = _times(
        [
            REQUESTED,
            *(_created(n, "09:00", "desenhar") for n in (1, 2)),
            *(_created(n, "09:00") for n in (3, 4)),
            *_session(1, "09:10", "09:20"),
            *_session(2, "09:10", "09:20"),
            *_session(3, "10:00", "10:30"),
            *_session(4, "10:20", "10:50"),
            PROMOTED,
        ]
    )
    assert _minutes(times)[SESSION] == 60
    assert times.together == timedelta(minutes=10)


def test_a_noite_sem_dev_na_sala_fica_a_parte() -> None:
    def door(kind: str, who: str, at: str, why: str, day: int = 21) -> dict[str, Any]:
        return _fact(f"avatar.{kind}.v1", at, day, avatar_id=who, reason=why)

    events = [
        door("entered", "mei", "08:00", "expediente"),
        door("entered", "tiago", "08:00", "expediente"),
        REQUESTED,
        door("left", "tiago", "17:00", "expediente"),
        door("left", "mei", "18:00", "expediente"),
        door("entered", "vigia", "18:00", "plantao"),
        door("entered", "gerente", "19:00", "possessed"),  # sem dev, a sala continua parada
        door("entered", "mei", "09:00", "expediente", 22),
        _fact("office.project.promoted.v1", "10:00", 22, project_id=NAME, pull_request=9),
    ]
    times = _times(events)
    assert _minutes(times) == {EMPTY: 15 * 60, REST: 10 * 60}
    report = render("w", Path("arquivo"), collect(events))
    assert "| ficha | 10 h 00 | 0 min (0%) | 0 min (0%) |" in report
    assert "| 10 h 00 (100%) | 0 min | 15 h 00 |" in report


def test_o_que_segue_aberto_vai_ate_o_ultimo_fato() -> None:
    times = _times(
        [
            REQUESTED,
            _created(1, "09:10"),
            _created(2, "09:10"),
            _session(1, "09:20", "10:00")[0],
            _created(3, "09:50"),
        ]
    )
    assert _minutes(times) == {SESSION: 30, REST: 20}


def test_um_projeto_de_um_fato_so_nao_tem_tempo() -> None:
    assert _project([REQUESTED]).times is None
    assert "Onde foi o tempo" not in render("w", Path("x"), collect([REQUESTED]))
