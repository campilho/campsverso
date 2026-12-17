"""O projeto no quadro (o M35, ADR-0106): abrir, o pedido do plano para quem planeja, o plano que
chega do publicador, a aprovação na tela, a fila com as funções e as dependências, e o arquivar."""

import re
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world

SAO_PAULO = timezone(timedelta(hours=-3))
MONDAY = datetime(2026, 11, 16, tzinfo=SAO_PAULO)
HUMAN = {"type": "human", "id": "human/camps-browser"}
DEV = "script/dev"
PLAN = "campsverso.cmd.office.project.plan.v1"
PROJECT = "projeto-ficha-na-tela"
OPEN = {
    "slug": "ficha-na-tela",
    "title": "A tela da ficha",
    "requirement": "A tela só de leitura de cada pessoa, com a ficha, as instruções e as memórias.",
    "budget_usd": 25,
    "off_hours": False,
}


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    wanted = f"campsverso.{event}" if re.search(r"\.v\d+$", event) else f"campsverso.{event}.v1"
    return [dict(f.data) for f in facts if f.type == wanted]


def _act(core: KernelCore, avatar: str, action: str, params: dict[str, Any], who: str) -> None:
    core.submit(
        {
            "id": f"cmd-{avatar}-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": who,
            "data": {"avatar_id": avatar, "action": action, "params": params},
        }
    )
    for _ in range(4 * 3600 * 4):
        core.step()
        if core.world.avatar_map[avatar].action is None:
            break


def _manager(core: KernelCore, action: str, params: dict[str, Any]) -> list[Fact]:
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    core.drain()
    _act(core, "gerente", action, params, HUMAN["id"])
    return core.drain()


def _desk(core: KernelCore, dev: str) -> str:
    return next(
        e.entity_id
        for e in sorted(core.world.entity_map.values(), key=lambda e: e.entity_id)
        if e.kind == "desk" and e.attributes.get("dono") == dev
    )


def _take(core: KernelCore, dev: str, target: str | None = None) -> list[Fact]:
    _act(core, dev, "move", {"near": "quadro"}, DEV)
    core.drain()
    _act(core, dev, "take_ticket", {} if target is None else {"target": target}, DEV)
    return core.drain()


def _deliver(core: KernelCore, dev: str) -> None:
    _act(core, dev, "move", {"near": _desk(core, dev)}, DEV)
    _act(core, dev, "work", {}, DEV)
    _act(core, dev, "deliver", {}, DEV)
    core.drain()


def _opened() -> tuple[KernelCore, list[Fact]]:
    """O projeto aberto pelo gerente, que o humano assume, às 9 da segunda."""
    core = KernelCore(
        build_world("office_campsverso"), WorldConfig("office-teste", 1, MONDAY), (), "test"
    )
    core.start()
    core.advance(core.world.ticks_until("09:00") + 1, jump=True)
    core.submit(
        {
            "id": "cmd-assumir",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": HUMAN},
        }
    )
    core.drain()
    return core, _manager(core, "open_project", OPEN)


def _plan(*items: dict[str, Any], project: str = PROJECT) -> dict[str, Any]:
    return {"type": "campsverso.data.plano.v1", "project": project, "tickets": list(items)}


def _item(key: str, *depends: str, function: str = "programar") -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": key,
        "title": f"O pedido {key}",
        "acceptance": f"O {key} pronto.",
        "size": "P",
        "function": function,
    }
    if depends:
        item["depends"] = list(depends)
    return item


THREE = _plan(_item("rota"), _item("abas", "rota"), _item("testes", "abas"))


def _report(core: KernelCore, plan: dict[str, Any]) -> list[Fact]:
    core.submit(
        {
            "id": f"cmd-plano-{core.tick}",
            "type": PLAN,
            "data": {"ticket_id": "pedido-001", "plan": plan},
        }
    )
    return core.drain()


def _planned() -> KernelCore:
    """O plano de três pedidos em fila, entregue pelo Tiago e aprovado na tela."""
    core, _ = _opened()
    _take(core, "tiago")
    _deliver(core, "tiago")
    _report(core, THREE)
    _manager(core, "approve_plan", {"target": PROJECT})
    return core


def test_abrir_o_projeto_cria_o_pedido_do_plano_para_quem_planeja() -> None:
    core, facts = _opened()
    (opened,) = _only(facts, "office.project.opened")
    assert opened == {
        "project_id": PROJECT,
        "title": "A tela da ficha",
        "requirement": OPEN["requirement"],
        "budget_usd": 25.0,
        "off_hours": False,
        "plan_ticket": 1,
        "by": "gerente",
    }
    (created,) = _only(facts, "office.ticket.created")
    assert (created["project"], created["function"], created["size"]) == (PROJECT, "planejar", "M")
    assert "docs/projetos/ficha-na-tela/plano.yaml" in created["description"]
    project = core.world.entity_map[PROJECT].attributes
    assert (project["estado"], project["ramo"], project["pedido_plano"]) == (
        "planejando",
        "projeto/ficha-na-tela",
        1,
    )
    # O Kenji só programa: o plano não é dele, e o kernel diz por quê.
    (rejected,) = _only(_take(core, "kenji", "pedido-001"), "action.rejected")
    assert (rejected["reason"], rejected["detail"]) == (
        "not_ready",
        "o pedido 1 é de quem tem a função planejar",
    )
    # Sem alvo, o Kenji não acha pedido para ele; o Tiago, que planeja, pega o plano.
    assert _only(_take(core, "kenji"), "action.rejected")[0]["reason"] == "no_ticket"
    assert _only(_take(core, "tiago"), "office.ticket.taken")[0]["by"] == "tiago"


def test_um_projeto_por_vez_e_o_nome_unico() -> None:
    core, _ = _opened()
    other = {**OPEN, "slug": "outro"}
    (rejected,) = _only(_manager(core, "open_project", other), "action.rejected")
    assert rejected["reason"] == "busy"
    bad = {**OPEN, "slug": "Com Espaço"}
    (rejected,) = _only(_manager(core, "open_project", bad), "action.rejected")
    assert rejected["reason"] == "invalid_params"


def test_o_dev_nao_abre_projeto() -> None:
    core, _ = _opened()
    _act(core, "kenji", "move", {"near": "quadro"}, DEV)
    core.drain()
    _act(core, "kenji", "open_project", {**OPEN, "slug": "do-kenji"}, DEV)
    (rejected,) = _only(core.drain(), "action.rejected")
    assert rejected["reason"] == "not_permitted"


def test_o_plano_so_chega_entregue_e_conferido() -> None:
    core, _ = _opened()
    (rejected,) = _only(_report(core, THREE), "world.command.rejected")
    assert rejected["reason"] == "wrong_state"  # o plano ainda não foi entregue
    _take(core, "tiago")
    _deliver(core, "tiago")
    forward = _plan(_item("abas", "rota"), _item("rota"))
    (rejected,) = _only(_report(core, forward), "world.command.rejected")
    assert (rejected["reason"], rejected["detail"]) == (
        "bad_plan",
        "o item abas depende de rota, que não vem antes dele no plano",
    )
    nobody = _plan(_item("tela", function="tela"))
    (rejected,) = _only(_report(core, nobody), "world.command.rejected")
    assert rejected["detail"] == "o item tela é da função tela, que ninguém da equipe tem"
    elsewhere = _plan(_item("rota"), project="projeto-outro")
    assert _only(_report(core, elsewhere), "world.command.rejected")[0]["reason"] == "bad_plan"
    (proposed,) = _only(_report(core, THREE), "office.project.plan_proposed")
    assert proposed == {"project_id": PROJECT, "ticket_id": "pedido-001", "tickets": 3}
    assert core.world.entity_map[PROJECT].attributes["plano"] == 3
    items = sorted(e.entity_id for e in core.world.entity_map.values() if e.kind == "plan_item")
    assert items == ["plano-001-01", "plano-001-02", "plano-001-03"]
    assert core.world.entity_map["plano-001-02"].attributes["depende"] == "rota"


def test_aprovar_cria_os_pedidos_em_ordem_com_as_dependencias() -> None:
    core, _ = _opened()
    (rejected,) = _only(_manager(core, "approve_plan", {"target": PROJECT}), "action.rejected")
    assert rejected["reason"] == "no_plan"
    _take(core, "tiago")
    _deliver(core, "tiago")
    _report(core, THREE)
    facts = _manager(core, "approve_plan", {"target": PROJECT})
    created = _only(facts, "office.ticket.created")
    assert [(c["number"], c.get("depends")) for c in created] == [(2, None), (3, [2]), (4, [3])]
    assert {c["project"] for c in created} == {PROJECT}
    assert _only(facts, "office.project.planned") == [
        {"project_id": PROJECT, "by": "gerente", "via": "tela", "numbers": [2, 3, 4]}
    ]
    # O pedido do plano, sem PR, é aceito na aprovação.
    assert _only(facts, "office.ticket.accepted") == [
        {"ticket_id": "pedido-001", "number": 1, "by": "gerente"}
    ]
    project = core.world.entity_map[PROJECT].attributes
    assert (project["estado"], project["pedidos"]) == ("em_andamento", "2 3 4")
    assert core.world.entity_map["pedido-003"].attributes["depende"] == "2"
    # Os itens do plano viraram pedidos e saíram do quadro.
    assert not [e for e in core.world.entity_map.values() if e.kind == "plan_item"]


def test_a_fila_espera_as_dependencias_serem_aceitas() -> None:
    core = _planned()
    # O 3 espera o 2: o Kenji não o pega, nem pelo nome.
    (rejected,) = _only(_take(core, "kenji", "pedido-003"), "action.rejected")
    assert (rejected["reason"], rejected["detail"]) == (
        "not_ready",
        "o pedido 3 espera o pedido 2 ser aceito",
    )
    assert _only(_take(core, "kenji"), "office.ticket.taken")[0]["number"] == 2
    # Com o 2 só pego, a Lívia não acha pedido pronto.
    assert _only(_take(core, "livia"), "action.rejected")[0]["reason"] == "no_ticket"
    _deliver(core, "kenji")
    _manager(core, "accept_ticket", {"target": "pedido-002"})
    assert _only(_take(core, "livia"), "office.ticket.taken")[0]["number"] == 3


def test_arquivar_o_projeto_leva_os_pedidos_abertos() -> None:
    core = _planned()
    _take(core, "kenji")
    facts = _manager(core, "archive_project", {"target": PROJECT, "comment": "Mudou o requisito."})
    archived = _only(facts, "office.ticket.archived")
    assert [a["number"] for a in archived] == [2, 3, 4]
    assert _only(facts, "office.project.archived") == [
        {"project_id": PROJECT, "by": "gerente", "comment": "Mudou o requisito."}
    ]
    assert core.world.entity_map["pedido-001"].attributes["estado"] == "aceito"  # o plano fica
    # Arquivado, um projeto novo pode abrir.
    other = {**OPEN, "slug": "outro"}
    assert _only(_manager(core, "open_project", other), "office.project.opened")


def test_as_funcoes_da_ficha_estao_no_avatar() -> None:
    core, _ = _opened()
    functions = {
        dev: core.world.entity_map[dev].attributes.get("funcoes")
        for dev in ("tiago", "kenji", "livia")
    }
    assert functions == {"tiago": "planejar programar", "kenji": "programar", "livia": "programar"}
