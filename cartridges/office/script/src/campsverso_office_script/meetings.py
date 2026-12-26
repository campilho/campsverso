"""A reunião e a abertura de um projeto para quem não tem modelo (o M37, ADR-0108).

O script vai à mesa quando é chamado, fala na vez dele com frases e perguntas prontas da
configuração, e quem planeja escreve uma especificação e um plano que só repetem o pedido e as
respostas. Serve ao demo, aos testes e ao dia em que a mente falha: o projeto anda do mesmo jeito.
"""

from collections.abc import Mapping, Sequence
from typing import Any, cast

import yaml

from campsverso_office_script.view import (
    Proposal,
    View,
    adjacent,
    at,
    attrs,
    entities,
    entity,
    go_to,
    me,
    position,
    tickets,
    wait,
    xy,
)

MEETING, QUESTION, TABLE, CHAIR = "meeting", "question", "meeting_table", "meeting_chair"
PLAN = "planejar"
TODO, DOING = "a_fazer", "fazendo"
SEP = "\n"  # entre as opções de uma pergunta, no atributo dela


def _words(value: object) -> list[str]:
    return str(value or "").split()


def live_meeting(view: View) -> Mapping[str, Any] | None:
    """A reunião de agora para a qual este avatar foi chamado."""
    mine = me(view)
    for found in entities(view, MEETING):
        a = attrs(found)
        if a.get("estado") != "encerrada" and mine in _words(a.get("convidados")):
            return found
    return None


def busy(view: View) -> bool:
    """Uma sessão aberta num pedido: a reunião não a para."""
    mine = me(view)
    return any(
        attrs(t).get("estado") == DOING and attrs(t).get("dono") == mine and attrs(t).get("sessao")
        for t in tickets(view)
    )


def free_chair(view: View) -> tuple[int, int] | None:
    """A cadeira da mesa de reunião: a de agora, se já está numa; ou a da posição deste avatar na
    lista de quem foi chamado, que todos leem igual (escolhendo a primeira livre, os quatro devs
    foram à mesma, antes de o primeiro chegar). Quem passa do número de cadeiras fica em pé ao lado
    da mesa; com a dele ocupada por quem não foi chamado, a primeira que não é de ninguém."""
    mine, here = me(view), position(view)
    chairs = sorted(xy(c) for c in entities(view, CHAIR) if c.get("position") is not None)
    if here is not None and (here["x"], here["y"]) in chairs:
        return here["x"], here["y"]
    taken = {
        xy(e)
        for e in entities(view, "avatar")
        if e["entity_id"] != mine and e.get("position") is not None
    }
    found = live_meeting(view)
    invited = [] if found is None else _words(attrs(found).get("convidados"))
    seats = dict(zip(invited, chairs, strict=False))
    own = seats.pop(mine, None)
    if own is not None and own not in taken:
        return own
    return next((c for c in chairs if c not in taken and c not in seats.values()), None)


def _to_table(view: View) -> Proposal | None:
    """Andar até a mesa de reunião; nada quando já está nela, ou quando a sala não tem uma."""
    table = next(iter(entities(view, TABLE)), None)
    if table is None:
        return None
    seat, here = free_chair(view), position(view)
    if seat is None:
        if adjacent(here, table.get("position")):
            return None
        return {
            "action": "move",
            "params": {"near": table["entity_id"]},
            "intent": "ir à mesa de reunião",
        }
    return None if at(here, *seat) else go_to(*seat, "ir à mesa de reunião")


def attending(view: View) -> bool:
    """Já está na mesa de uma reunião que não acabou."""
    found = live_meeting(view)
    return found is not None and me(view) in _words(attrs(found).get("presentes"))


def meeting_step(view: View, config: Mapping[str, Any]) -> Proposal | None:
    """O que fazer pela reunião agora: ir à mesa, sentar, falar na vez, ou esperar; ou nada."""
    found = live_meeting(view)
    if found is None or busy(view):
        return None
    a, mine = attrs(found), me(view)
    there = mine in _words(a.get("presentes"))
    if a["estado"] == "chamada":
        if there:
            return wait(int(config["wait_seconds"]), "esperar a reunião começar")
        return _to_table(view) or {
            "action": "join_meeting",
            "params": {"target": str(found["entity_id"])},
            "intent": "sentar à mesa de reunião",
        }
    if not there:
        return None  # começou sem ele: segue o dia
    if a.get("vez") == mine:
        return _speech(view, found, config)
    return wait(int(config["wait_seconds"]), "ouvir a reunião")


def _speech(view: View, found: Mapping[str, Any], config: Mapping[str, Any]) -> Proposal:
    """A fala pronta de cada tipo de reunião."""
    kind = attrs(found)["tipo"]
    lines = cast(Mapping[str, str], config["lines"])
    params: dict[str, Any] = {"target": str(found["entity_id"])}
    if kind == "abertura":
        question = _next_question(view, attrs(found), config)
        if question is None:
            return {"action": "pass_meeting", "params": {}, "intent": "não tenho pergunta"}
        params |= {"text": lines["opening"], "questions": [question]}
    elif kind == "rota":
        params |= {"text": lines["route"], "choice": "devolver"}
    else:
        params |= _daily(view, str(attrs(found)["projeto"]), lines)
    return {"action": "say_meeting", "params": params, "intent": "falar na reunião"}


def _next_question(
    view: View, meeting: Mapping[str, Any], config: Mapping[str, Any]
) -> dict[str, Any] | None:
    """A primeira pergunta pronta do modelo do projeto que ninguém fez ainda."""
    project = entity(view, str(meeting["projeto"]))
    model = None if project is None else attrs(project).get("modelo")
    bank = cast(Mapping[str, Sequence[str]], config["by_model"]).get(str(model), ())
    asked = {
        attrs(q).get("item")
        for q in entities(view, QUESTION)
        if attrs(q).get("projeto") == meeting["projeto"]
    }
    ready = cast(Mapping[str, Mapping[str, Any]], config["questions"])
    item = next((i for i in bank if i not in asked), None)
    return None if item is None else {"item": item, **ready[item]}


def _daily(view: View, project_id: str, lines: Mapping[str, str]) -> dict[str, Any]:
    """O repasse: o dev diz em que está; o gerente reparte os pedidos que ninguém pegou."""
    mine = me(view)
    of_project = [t for t in tickets(view) if attrs(t).get("projeto") == project_id]
    myself = entity(view, mine)
    if myself is not None and attrs(myself).get("papel") == "gerente":
        devs = sorted(
            str(e["entity_id"])
            for e in entities(view, "avatar")
            if attrs(e).get("papel") == "dev" and e.get("position") is not None
        )
        free = [t for t in of_project if attrs(t)["estado"] == TODO and not attrs(t).get("para")]
        order = [
            {"ticket_number": int(attrs(t)["numero"]), "avatar_id": devs[i % len(devs)]}
            for i, t in enumerate(free[:10])
            if devs
        ]
        return {"text": lines["order" if order else "no_order"], "order": order}
    doing = next(
        (t for t in of_project if attrs(t)["estado"] == DOING and attrs(t).get("dono") == mine),
        None,
    )
    if doing is None:
        return {"text": lines["free"]}
    return {"text": lines["working"].format(number=attrs(doing)["numero"])}


# ------------------------------------------------------------------- a especificação e o plano


def _answers(view: View, project_id: str) -> list[tuple[str, str]]:
    """As perguntas respondidas do projeto, na ordem, com a resposta que vale."""
    mine = [q for q in entities(view, QUESTION) if attrs(q).get("projeto") == project_id]
    return [
        (str(attrs(q)["pergunta"]), str(attrs(q)["resposta"]))
        for q in sorted(mine, key=lambda q: int(attrs(q)["numero"]))
        if attrs(q).get("resposta")
    ]


def _line(text: str, limit: int) -> str:
    """O texto numa linha, cortado no limite."""
    flat = " ".join(text.split())
    return flat if len(flat) <= limit else f"{flat[: limit - 1].rstrip()}…"


def spec_of(view: View, project: Mapping[str, Any]) -> dict[str, Any]:
    """A especificação sem modelo: o pedido como objetivo, e uma história que pede o que o
    proprietário escreveu e respondeu."""
    a = attrs(project)
    criteria = ["QUANDO o projeto termina, DEVE fazer o que o pedido descreve."]
    for question, answer in _answers(view, str(project["entity_id"]))[:7]:
        criteria.append(_line(f"DEVE seguir a resposta: {question} {answer}", 300))
    story = {"title": _line(str(a["titulo"]), 120), "priority": 1, "criteria": criteria}
    return {"objective": _line(str(a["requisito"]), 1000), "stories": [story]}


def write_spec(view: View) -> Proposal | None:
    """O projeto à espera da especificação, para o primeiro de quem planeja que está na sala."""
    planners = sorted(
        str(e["entity_id"])
        for e in entities(view, "avatar")
        if attrs(e).get("papel") == "dev"
        and e.get("position") is not None
        and (not attrs(e).get("funcoes") or PLAN in _words(attrs(e)["funcoes"]))
    )
    if not planners or planners[0] != me(view):
        return None
    for project in entities(view, "project"):
        a = attrs(project)
        if a.get("estado") == "especificando" and not a.get("espec_parada"):
            return {
                "action": "write_spec",
                "params": {
                    "target": str(project["entity_id"]),
                    "specification": spec_of(view, project),
                },
                "intent": "escrever a especificação",
            }
    return None


def plan_of(project: Mapping[str, Any]) -> str | None:
    """O plano sem modelo: um pedido por história da especificação, um depois do outro."""
    raw = attrs(project).get("especificacao")
    if not raw:
        return None
    spec = cast(Mapping[str, Any], yaml.safe_load(str(raw)))  # o JSON também é YAML
    items: list[dict[str, Any]] = []
    for story in cast(Sequence[Mapping[str, Any]], spec["stories"]):
        items.append(
            {
                "id": str(story["id"]),
                "title": str(story["title"])[:80],
                "acceptance": _line(" ".join(story["criteria"]), 600),
                "size": "P",
                "function": "programar",
                "stories": [str(story["id"])],
                **({"depends": [items[-1]["id"]]} if items else {}),
            }
        )
    plan = {
        "type": "campsverso.data.plano.v1",
        "project": str(project["entity_id"]),
        "summary": "Um pedido por história, um depois do outro.",
        "tickets": items,
    }
    return yaml.safe_dump(plan, allow_unicode=True, sort_keys=False)
