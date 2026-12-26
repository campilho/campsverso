"""A reunião dos scripts (o M37, ADR-0108): ir à mesa, falar na vez e escrever sem modelo."""

from typing import Any, cast

import yaml

from campsverso_office_script.meetings import meeting_step, plan_of, write_spec
from campsverso_office_script.scripts import load_config

CONFIG = cast(dict[str, Any], load_config()["meetings"])


def _avatar(name: str, at: tuple[int, int], role: str = "dev", does: str = "programar") -> Any:
    return {
        "entity_id": name,
        "kind": "avatar",
        "position": {"x": at[0], "y": at[1]},
        "attributes": {"papel": role, "funcoes": does},
    }


def _thing(name: str, kind: str, at: tuple[int, int] | None = None, **about: Any) -> dict[str, Any]:
    spot = {} if at is None else {"position": {"x": at[0], "y": at[1]}}
    return {"entity_id": name, "kind": kind, **spot, "attributes": about}


def _view(me: str, *more: dict[str, Any], at: tuple[int, int] = (9, 9)) -> dict[str, Any]:
    room = [
        _avatar("kenji", (2, 2)),
        _avatar("tiago", (9, 9), does="planejar programar"),
        _avatar("gerente", (8, 8), role="gerente"),
        _thing("mesa", "meeting_table", (3, 3)),
        _thing("c1", "meeting_chair", (2, 2)),
        _thing("c2", "meeting_chair", (4, 2)),
    ]
    for one in room:
        if one["entity_id"] == me:
            one["position"] = {"x": at[0], "y": at[1]}
    return {
        "self": {"entity_id": me, "position": {"x": at[0], "y": at[1]}},
        "entities": [*room, *more],
    }


def _meeting(kind: str, state: str, came: str = "", turn: str | None = None) -> dict[str, Any]:
    return _thing(
        "reuniao-001",
        "meeting",
        tipo=kind,
        estado=state,
        projeto="projeto-x",
        convidados="kenji tiago gerente",
        presentes=came or None,
        vez=turn,
    )


def _step(view: dict[str, Any]) -> dict[str, Any]:
    found = meeting_step(view, CONFIG)
    assert found is not None
    return found


def test_quem_foi_chamado_vai_a_mesa_senta_e_espera() -> None:
    called = _meeting("abertura", "chamada")
    walk = _step(_view("tiago", called))
    assert walk["params"] == {"target": {"x": 4, "y": 2}}  # a outra cadeira é do Kenji
    assert _step(_view("tiago", called, at=(4, 2)))["action"] == "join_meeting"
    there = _meeting("abertura", "chamada", came="tiago")
    assert _step(_view("tiago", there, at=(4, 2)))["action"] == "wait"


def test_cada_um_vai_a_sua_cadeira_antes_de_alguem_chegar() -> None:
    """No exame da v0.5, os quatro escolheram a primeira livre e ficaram um em cima do outro."""
    called = _meeting("abertura", "chamada")
    away = {"kenji": (7, 7), "tiago": (9, 9), "gerente": (8, 8)}
    going: dict[str, Any] = {}
    for name in away:
        view = _view(name, called, at=away[name])
        for one in view["entities"]:
            if one["entity_id"] in away:
                x, y = away[one["entity_id"]]
                one["position"] = {"x": x, "y": y}
        going[name] = _step(view)["params"]
    assert going == {
        "kenji": {"target": {"x": 2, "y": 2}},
        "tiago": {"target": {"x": 4, "y": 2}},
        "gerente": {"near": "mesa"},  # passou do número de cadeiras: ao lado da mesa
    }


def test_quem_nao_foi_chamado_ou_chegou_tarde_segue_o_dia() -> None:
    assert meeting_step(_view("livia", _meeting("abertura", "chamada")), CONFIG) is None
    late = _meeting("abertura", "andamento", came="kenji", turn="kenji")
    assert meeting_step(_view("tiago", late), CONFIG) is None
    busy = _thing("pedido-001", "ticket", numero=1, estado="fazendo", dono="tiago", sessao="s")
    assert meeting_step(_view("tiago", _meeting("abertura", "chamada"), busy), CONFIG) is None


def test_na_abertura_cada_um_faz_a_primeira_pergunta_que_falta() -> None:
    project = _thing("projeto-x", "project", modelo="defeito")
    turn = _meeting("abertura", "andamento", came="kenji tiago", turn="tiago")
    asked = [
        _thing(f"pergunta-{n}", "question", projeto="projeto-x", item=item)
        for n, item in enumerate(("reproduzir", "nao_muda", "aceite"))
    ]
    said = _step(_view("tiago", project, turn, asked[0]))
    assert said["action"] == "say_meeting"
    assert [q["item"] for q in said["params"]["questions"]] == ["nao_muda"]
    assert _step(_view("tiago", project, turn, *asked))["action"] == "pass_meeting"


def test_no_repasse_o_gerente_reparte_o_que_ninguem_pegou() -> None:
    turn = _meeting("repasse", "andamento", came="kenji tiago gerente", turn="gerente")
    mine: dict[str, Any] = {"projeto": "projeto-x"}
    board = [
        _thing("pedido-004", "ticket", numero=4, estado="fazendo", dono="kenji", **mine),
        _thing("pedido-005", "ticket", numero=5, estado="a_fazer", para="kenji", **mine),
        _thing("pedido-006", "ticket", numero=6, estado="a_fazer", **mine),
        _thing("pedido-007", "ticket", numero=7, estado="a_fazer", **mine),
        _thing("pedido-008", "ticket", numero=8, estado="a_fazer"),  # de fora do projeto
    ]
    order = _step(_view("gerente", turn, *board))["params"]["order"]
    assert order == [
        {"ticket_number": 6, "avatar_id": "kenji"},
        {"ticket_number": 7, "avatar_id": "tiago"},
    ]
    kenji = _meeting("repasse", "andamento", came="kenji tiago gerente", turn="kenji")
    assert _step(_view("kenji", kenji, *board))["params"]["text"] == "Sigo no pedido 4."


def test_na_de_rota_o_script_apoia_devolver() -> None:
    turn = _meeting("rota", "andamento", came="kenji", turn="kenji")
    assert _step(_view("kenji", turn))["params"]["choice"] == "devolver"


def test_quem_planeja_escreve_a_especificacao_e_o_plano_a_cobre() -> None:
    about: dict[str, Any] = {"titulo": "O x", "requisito": "Um x.\nCom y.", "modelo": "defeito"}
    waiting = _thing("projeto-x", "project", estado="especificando", **about)
    said: dict[str, Any] = {"projeto": "projeto-x", "numero": 1}
    answer = _thing("pergunta-001", "question", pergunta="Sempre?", resposta="Sempre", **said)
    assert write_spec(_view("kenji", waiting)) is None  # quem planeja é o Tiago
    found = write_spec(_view("tiago", waiting, answer))
    assert found is not None
    spec = found["params"]["specification"]
    assert spec["objective"] == "Um x. Com y."
    assert spec["stories"][0]["criteria"][1] == "DEVE seguir a resposta: Sempre? Sempre"
    stuck = _thing("projeto-x", "project", estado="especificando", espec_parada="tempo", **about)
    assert write_spec(_view("tiago", stuck)) is None

    stories = [{"id": f"h{n}", **spec["stories"][0]} for n in (1, 2)]
    written = yaml.safe_dump({**spec, "stories": stories})
    plan = yaml.safe_load(str(plan_of(_thing("projeto-x", "project", especificacao=written))))
    assert [t["stories"] for t in plan["tickets"]] == [["h1"], ["h2"]]
    assert plan["tickets"][1]["depends"] == ["h1"]
    assert plan_of(_thing("projeto-x", "project")) is None
