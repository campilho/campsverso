"""O projeto no quadro (o M35, ADR-0106): abrir, o pedido do plano para quem planeja, o plano que
chega do publicador, a aprovação na tela, a fila com as funções e as dependências, e o arquivar."""

import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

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


def _opened(parameters: Mapping[str, Any] | None = None) -> tuple[KernelCore, list[Fact]]:
    """O projeto aberto pelo gerente, que o humano assume, às 9 da segunda."""
    world = build_world("office_campsverso", parameters=parameters)
    core = KernelCore(world, WorldConfig("office-teste", 1, MONDAY), (), "test")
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


def _report(core: KernelCore, plan: dict[str, Any], ticket: str = "pedido-001") -> list[Fact]:
    core.submit(
        {
            "id": f"cmd-plano-{core.tick}",
            "type": PLAN,
            "data": {"ticket_id": ticket, "plan": plan},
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


def test_o_plano_so_chega_entregue() -> None:
    core, _ = _opened()
    (rejected,) = _only(_report(core, THREE), "world.command.rejected")
    assert rejected["reason"] == "wrong_state"  # o plano ainda não foi entregue
    _take(core, "tiago")
    _deliver(core, "tiago")
    (proposed,) = _only(_report(core, THREE), "office.project.plan_proposed")
    assert proposed == {"project_id": PROJECT, "ticket_id": "pedido-001", "tickets": 3}
    assert core.world.entity_map[PROJECT].attributes["plano"] == 3
    items = sorted(e.entity_id for e in core.world.entity_map.values() if e.kind == "plan_item")
    assert items == ["plano-001-01", "plano-001-02", "plano-001-03"]
    assert core.world.entity_map["plano-001-02"].attributes["depende"] == "rota"


def test_o_plano_diz_o_mundo_que_a_homologacao_sobe() -> None:
    """ADR-0109: o mundo e os testes ficam no projeto, e o plano que não os diz não os apaga."""
    core, _ = _opened()
    _take(core, "tiago")
    _deliver(core, "tiago")
    scene = {"world": "office-novo-demo", "tests": "novo"}
    _report(core, {**THREE, "homologation": scene})
    project = core.world.entity_map[PROJECT].attributes
    assert (project["mundo_demo"], project["testes_tela"]) == ("office-novo-demo", "novo")
    _report(core, THREE)
    project = core.world.entity_map[PROJECT].attributes
    assert (project["mundo_demo"], project["testes_tela"]) == ("office-novo-demo", "novo")


@pytest.mark.parametrize(
    ("plan", "problem"),
    [
        (
            _plan(_item("abas", "rota"), _item("rota")),
            "o item abas depende de rota, que não vem antes dele no plano",
        ),
        (
            _plan(_item("tela", function="tela")),
            "o item tela é da função tela, que ninguém da equipe tem",
        ),
        (
            _plan(_item("rota"), project="projeto-outro"),
            f"o plano é do projeto projeto-outro, e não de {PROJECT}",
        ),
    ],
)
def test_o_plano_que_nao_confere_volta_a_quem_planeja(plan: dict[str, Any], problem: str) -> None:
    core, _ = _opened()
    _take(core, "tiago")
    _deliver(core, "tiago")
    (returned,) = _only(_report(core, plan), "office.ticket.returned.v2")
    assert (returned["via"], returned["comment"]) == ("plano", f"O plano não confere: {problem}.")
    assert _state(core, "pedido-001") == "a_fazer"
    assert _state(core, PROJECT, "plano") is None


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


def test_o_aceite_do_plano_separa_o_que_pode_andar_junto() -> None:
    """A ADR-0114: a fila só para quem usa o que o outro cria; a tela, para quem cuida dela."""
    apart = "Um pedido só depende de outro se usa o que ele cria ou mexe no mesmo arquivo"
    screen = "O que muda a tela é da função `tela`."
    core, facts = _opened()
    (created,) = _only(facts, "office.ticket.created")
    assert apart in created["acceptance"]
    assert screen not in created["acceptance"]  # aqui ninguém tem a função: o pedido ficaria órfão
    team = {"elenco": ["tiago", "kenji", "livia"], "funcoes": {"livia": ["programar", "tela"]}}
    _, facts = _opened(team)
    (created,) = _only(facts, "office.ticket.created")
    assert created["acceptance"].endswith(screen)
    # A rodada de ajustes escreve outro plano, com a mesma regra.
    core = _homologated()
    ask = {"target": PROJECT, "request": "O nome está cortado no celular."}
    (created,) = _only(_manager(core, "adjust_project", ask), "office.ticket.created")
    assert apart in created["acceptance"]
    assert len(created["acceptance"]) <= 500  # o limite do contrato


def test_as_funcoes_da_ficha_estao_no_avatar() -> None:
    core, _ = _opened()
    functions = {
        dev: core.world.entity_map[dev].attributes.get("funcoes")
        for dev in ("tiago", "kenji", "livia")
    }
    assert functions == {"tiago": "planejar programar", "kenji": "programar", "livia": "programar"}


# ---------------------------------------------------------- a integração no ramo do projeto

HEAD, NEW_HEAD, TIP = "a" * 40, "b" * 40, "c" * 40
PATCH = {
    "ref": "office-teste/pedido/x.patch",
    "base": "d" * 40,
    "files": ["docs/a.md"],
    "added": 1,
    "removed": 0,
}


def _command(core: KernelCore, kind: str, data: dict[str, Any]) -> list[Fact]:
    core.submit(
        {
            "id": f"cmd-{kind}-{core.tick}-{len(data)}",
            "type": f"campsverso.cmd.office.{kind}.v1",
            "data": data,
        }
    )
    return core.drain()


def _refusal(facts: Sequence[Fact]) -> str | None:
    found = [f.data["reason"] for f in facts if f.type.endswith("rejected.v1")]
    return None if not found else str(found[0])


def _pull(core: KernelCore, ticket: str, pr: int, head: str = HEAD) -> None:
    """A entrega virou um PR, ou o PR que já existe ganhou um commit."""
    state = "updated" if core.world.entity_map[ticket].attributes.get("pr") == pr else "opened"
    data: dict[str, Any] = {"ticket_id": ticket, "pull_request": pr, "state": state, "head": head}
    if state == "opened":
        data |= {"url": f"https://github.com/x/y/pull/{pr}", "branch": "dev/kenji/pedido-2"}
    assert _refusal(_command(core, "pull_request.report", data)) is None


def _review(core: KernelCore, ticket: str, grave: int, head: str = HEAD, pr: int = 2) -> list[Fact]:
    return _command(
        core,
        "pull_request.review",
        {
            "ticket_id": ticket,
            "pull_request": pr,
            "head": head,
            "verdict": "devolver" if grave else "mesclar",
            "grave": grave,
            "findings": grave,
            "comment": "1. **grave** · docs/a.md:1 · falta o título.",
            "model": "openai/gpt-6.2-astra",
        },
    )


def _merge(core: KernelCore, ticket: str, pr: int, commit: str = TIP) -> list[Fact]:
    return _command(
        core,
        "pull_request.report",
        {"ticket_id": ticket, "pull_request": pr, "state": "merged", "merge_commit": commit},
    )


def _hand_over(core: KernelCore, dev: str) -> None:
    """O dev pega o pedido pronto e entrega um patch da oficina."""
    _take(core, dev)
    _act(core, dev, "move", {"near": _desk(core, dev)}, DEV)
    _act(core, dev, "deliver", {"patch": PATCH}, DEV)
    core.drain()


def _delivered() -> KernelCore:
    """O primeiro pedido do plano entregue pelo Kenji, com o PR #2 aberto."""
    core = _planned()
    _hand_over(core, "kenji")
    _pull(core, "pedido-002", 2)
    return core


def _state(core: KernelCore, entity: str, key: str = "estado") -> Any:
    return core.world.entity_map[entity].attributes.get(key)


def test_a_entrega_do_projeto_entra_com_o_aceite_preso_ao_commit() -> None:
    core = _delivered()
    (reviewed,) = _only(_review(core, "pedido-002", 0), "office.ticket.pr_reviewed")
    assert (reviewed["verdict"], reviewed["grave"], reviewed["head"]) == ("mesclar", 0, HEAD)
    facts = _manager(core, "accept_ticket", {"target": "pedido-002"})
    (approved,) = _only(facts, "office.ticket.approved")
    assert approved == {
        "ticket_id": "pedido-002",
        "number": 2,
        "by": "gerente",
        "pull_request": 2,
        "head": HEAD,
    }
    assert _state(core, "pedido-002") == "entregue"  # só a mesclagem no ramo o aceita
    again = _manager(core, "accept_ticket", {"target": "pedido-002"})
    assert _refusal(again) == "already_accepted"
    # Um commit novo desfaz o veredito e o aceite, que eram do velho.
    _pull(core, "pedido-002", 2, NEW_HEAD)
    assert _state(core, "pedido-002", "aceite_topo") is None
    assert _state(core, "pedido-002", "revisao_topo") is None
    assert _refusal(_review(core, "pedido-002", 0, HEAD)) == "stale_head"
    _manager(core, "accept_ticket", {"target": "pedido-002"})
    facts = _merge(core, "pedido-002", 2)
    assert _only(facts, "office.ticket.accepted") == [
        {"ticket_id": "pedido-002", "number": 2, "by": "gerente"}
    ]
    (integrated,) = _only(facts, "office.project.integrated")
    assert (integrated["head"], integrated["number"]) == (TIP, 2)
    assert _state(core, PROJECT, "topo") == TIP


def test_o_achado_grave_devolve_ao_mesmo_dev_tres_vezes_e_depois_espera_o_gerente() -> None:
    """Duas voltas no perfil do pedido, a terceira no de planejar (o M38, ADR-0110) e o gerente."""
    core = _delivered()
    heads = (HEAD, NEW_HEAD, "e" * 40, TIP)
    for turn in (1, 2, 3):
        (returned,) = _only(
            _review(core, "pedido-002", 1, heads[turn - 1]), "office.ticket.returned.v2"
        )
        assert (returned["via"], returned["by"]) == ("revisor", "gerente")
        assert "falta o título" in returned["comment"]
        assert returned.get("profile") == (None, None, "planejar")[turn - 1]
        assert _state(core, "pedido-002") == "a_fazer"
        assert _state(core, "pedido-002", "para") == "kenji"
        assert _state(core, "pedido-002", "voltas") == turn
        assert _state(core, "pedido-002", "perfil") == (None, None, "planejar")[turn - 1]
        _hand_over(core, "kenji")
        _pull(core, "pedido-002", 2, heads[turn])
    facts = _review(core, "pedido-002", 1, TIP)
    assert _only(facts, "office.ticket.returned.v2") == []
    (escalated,) = _only(facts, "office.ticket.escalated")
    assert (escalated["returns"], escalated["why"]) == (3, "revisor")
    assert _state(core, "pedido-002") == "entregue"
    # O aceite não passa por cima do achado grave; a devolução do gerente zera a conta, e o
    # pedido volta a quem fez (ADR-0113).
    refused = _manager(core, "accept_ticket", {"target": "pedido-002"})
    assert _refusal(refused) == "grave_finding"
    _manager(core, "return_ticket", {"target": "pedido-002", "comment": "Divida em dois."})
    assert _state(core, "pedido-002") == "a_fazer"
    assert _state(core, "pedido-002", "voltas") == 0
    assert _state(core, "pedido-002", "para") == "kenji"
    assert _state(core, "pedido-002", "escalado") is None
    assert _state(core, "pedido-002", "perfil") is None  # o gerente não escolheu: o da função


def test_o_conflito_devolve_na_mesma_conta_e_o_pedido_solto_fica_de_fora() -> None:
    core = _delivered()
    back = {"ticket_id": "pedido-002", "why": "conflito", "comment": "O ramo andou."}
    (returned,) = _only(_command(core, "delivery.send_back", back), "office.ticket.returned.v2")
    assert returned["via"] == "conflito"
    assert _state(core, "pedido-002", "voltas") == 1
    assert _refusal(_command(core, "delivery.send_back", back)) == "wrong_state"
    ticket = {"title": "Solto", "description": "", "acceptance": "Pronto.", "size": "P"}
    _manager(core, "write_ticket", ticket)
    loose = {"ticket_id": "pedido-005", "why": "conflito", "comment": "Nada."}
    assert _refusal(_command(core, "delivery.send_back", loose)) == "not_project"


def test_o_previsto_passa_a_ser_o_do_plano() -> None:
    """O defeito da tela no ensaio (a ADR-0112): ele ficava com a conta da abertura."""
    core, _ = _opened()
    _take(core, "tiago")
    _act(core, "tiago", "move", {"near": _desk(core, "tiago")}, DEV)
    _act(core, "tiago", "deliver", {"patch": PATCH}, DEV)
    core.drain()
    _report(core, THREE)
    found = json.loads(str(_state(core, PROJECT, "previsao")))
    assert (found["tickets"], found["usd"], found["minutes"], found["plan"]) == (3, 4.5, 45, True)
    assert found["suggested_usd"] > 0


def test_o_plano_com_pr_se_aprova_na_janela_e_o_revisor_so_comenta() -> None:
    core, _ = _opened()
    _take(core, "tiago")
    _act(core, "tiago", "move", {"near": _desk(core, "tiago")}, DEV)
    _act(core, "tiago", "deliver", {"patch": PATCH}, DEV)
    core.drain()
    pending = _manager(core, "accept_ticket", {"target": "pedido-001"})
    assert _refusal(pending) == "pr_pending"
    _pull(core, "pedido-001", 1)
    _report(core, THREE)
    facts = _review(core, "pedido-001", 1, pr=1)
    assert _only(facts, "office.ticket.pr_reviewed") != []
    assert _only(facts, "office.ticket.returned.v2") == []
    accepted = _manager(core, "accept_ticket", {"target": "pedido-001"})
    assert _refusal(accepted) == "plan_ticket"
    facts = _manager(core, "approve_plan", {"target": PROJECT})
    (approved,) = _only(facts, "office.ticket.approved")
    assert (approved["number"], approved["head"]) == (1, HEAD)
    assert _state(core, "pedido-001") == "entregue"
    # Aprovado, o plano não volta ao dev: não haveria quem o aprovasse de novo.
    returned = _manager(core, "return_ticket", {"target": "pedido-001", "comment": "Refaça."})
    assert _refusal(returned) == "wrong_state"
    _merge(core, "pedido-001", 1)
    assert _state(core, "pedido-001") == "aceito"


def test_a_homologacao_completa_o_pr_final_e_a_promocao() -> None:
    core = _planned()
    for number, dev in ((2, "kenji"), (3, "livia"), (4, "kenji")):
        ticket, tip = f"pedido-{number:03d}", str(number) * 40
        _hand_over(core, dev)
        _pull(core, ticket, number)
        _manager(core, "accept_ticket", {"target": ticket})
        _merge(core, ticket, number, tip)
        stale = {"project_id": PROJECT, "head": HEAD}
        assert _refusal(_command(core, "project.homologate", stale)) == "stale_head"
        facts = _command(core, "project.homologate", {"project_id": PROJECT, "head": tip})
        (passed,) = _only(facts, "office.project.homologated")
        assert passed["complete"] is (number == 4)
    assert _state(core, PROJECT) == "homologado"
    report = {
        "project_id": PROJECT,
        "pull_request": 9,
        "state": "opened",
        "url": "https://github.com/x/y/pull/9",
        "head": "4" * 40,
    }
    (opened,) = _only(_command(core, "project.report", report), "office.project.pr_opened")
    assert opened["pull_request"] == 9
    assert _refusal(_command(core, "project.report", report)) == "pr_exists"
    merged = {"project_id": PROJECT, "pull_request": 9, "state": "merged"}
    assert _only(_command(core, "project.report", merged), "office.project.promoted") == [
        {"project_id": PROJECT, "pull_request": 9}
    ]
    assert _state(core, PROJECT) == "promovido"


def _homologated() -> KernelCore:
    """Os três pedidos no ramo, a ponta homologada e o PR final aberto."""
    core = _planned()
    for number, dev in ((2, "kenji"), (3, "livia"), (4, "kenji")):
        ticket = f"pedido-{number:03d}"
        _hand_over(core, dev)
        _pull(core, ticket, number)
        _manager(core, "accept_ticket", {"target": ticket})
        _merge(core, ticket, number, str(number) * 40)
    _command(core, "project.homologate", {"project_id": PROJECT, "head": "4" * 40})
    url = "https://github.com/x/y/pull/9"
    report = {"project_id": PROJECT, "pull_request": 9, "state": "opened", "url": url}
    _command(core, "project.report", report | {"head": "4" * 40})
    return core


def _enter(core: KernelCore, number: int, dev: str) -> str:
    """Um pedido do projeto do quadro ao ramo; devolve a ponta nova."""
    ticket, tip = f"pedido-{number:03d}", f"{number:x}" * 40
    _hand_over(core, dev)
    _pull(core, ticket, number)
    _manager(core, "accept_ticket", {"target": ticket})
    _merge(core, ticket, number, tip)
    return tip


def test_a_homologacao_que_falha_abre_o_conserto_ate_o_maximo() -> None:
    core = _planned()
    tip = _enter(core, 2, "kenji")
    fail = {"project_id": PROJECT, "head": tip, "report": "Os testes da tela: falta o botão."}
    stale = fail | {"head": HEAD}
    assert _refusal(_command(core, "homologation.fail", stale)) == "stale_head"
    (failed,) = _only(
        _command(core, "homologation.fail", fail), "office.project.homologation_failed"
    )
    assert (failed["failures"], failed["last_ticket"], failed["repair_ticket"]) == (1, 2, 5)
    assert (_state(core, PROJECT, "falhou_topo"), _state(core, PROJECT, "homologado_topo")) == (
        tip,
        None,
    )
    assert _state(core, PROJECT, "pedidos") == "2 3 4 5"
    assert (_state(core, "pedido-005"), _state(core, "pedido-005", "projeto")) == (
        "a_fazer",
        PROJECT,
    )
    assert _state(core, "pedido-005", "funcao") == _state(core, "pedido-002", "funcao")
    assert "falta o botão" in _state(core, "pedido-005", "descricao")
    # A ponta nova desfaz a marca, e a conta das falhas segue até uma passar. Passada a conta, o
    # conserto vai no perfil de planejar (o M38, ADR-0110).
    for number, repair in ((3, 6), (4, 7), (5, None)):
        tip = _enter(core, number, "livia" if number == 3 else "kenji")
        assert _state(core, PROJECT, "falhou_topo") is None
        (failed,) = _only(
            _command(core, "homologation.fail", fail | {"head": tip}),
            "office.project.homologation_failed",
        )
        assert (failed["failures"], failed.get("repair_ticket")) == (number - 1, repair)
    assert (_state(core, "pedido-006", "perfil"), _state(core, "pedido-007", "perfil")) == (
        None,
        "planejar",
    )
    # Sem conserto automático, o projeto segue andando, à espera do proprietário.
    assert _state(core, PROJECT) == "em_andamento"
    _command(core, "project.homologate", {"project_id": PROJECT, "head": tip})
    assert (_state(core, PROJECT, "falhas"), _state(core, PROJECT, "falhou_texto")) == (None, None)


def _all_in() -> tuple[KernelCore, str]:
    core = _planned()
    for number, dev in ((2, "kenji"), (3, "livia"), (4, "kenji")):
        tip = _enter(core, number, dev)
    return core, tip


def test_a_ponta_que_passa_depois_de_falhar_tira_o_conserto_do_quadro() -> None:
    """O defeito 10 do ensaio (a ADR-0112): o gabarito estava errado, e nada tinha a consertar."""
    core, tip = _all_in()
    fail = {"project_id": PROJECT, "head": tip, "report": "O gabarito: falta a aba."}
    _command(core, "homologation.fail", fail)
    assert _state(core, "pedido-005", "conserta_topo") == tip
    facts = _command(core, "project.homologate", {"project_id": PROJECT, "head": tip})
    (passed,) = _only(facts, "office.project.homologated")
    assert passed["complete"] is True
    (archived,) = _only(facts, "office.ticket.archived")
    assert (archived["number"], _state(core, "pedido-005")) == (5, "arquivado")
    assert _state(core, PROJECT) == "homologado"
    assert _state(core, PROJECT, "falhas") is None


def test_o_conserto_de_outra_ponta_fica_no_quadro() -> None:
    core = _planned()
    old = _enter(core, 2, "kenji")
    _command(core, "homologation.fail", {"project_id": PROJECT, "head": old, "report": "x"})
    tip = _enter(core, 3, "livia")
    _command(core, "project.homologate", {"project_id": PROJECT, "head": tip})
    assert _state(core, "pedido-005") == "a_fazer"


def test_a_mesma_ponta_que_falha_de_novo_troca_o_motivo_e_nao_conta_outra() -> None:
    core, tip = _all_in()
    fail = {"project_id": PROJECT, "head": tip, "report": "O primeiro motivo."}
    _command(core, "homologation.fail", fail)
    facts = _command(core, "homologation.fail", fail | {"report": "O motivo certo."})
    (failed,) = _only(facts, "office.project.homologation_failed")
    assert (failed["failures"], failed["repair_ticket"]) == (1, 5)
    assert "O motivo certo." in str(_state(core, "pedido-005", "descricao"))
    assert "pedido-006" not in core.world.entity_map
    # Arquivado à mão, o conserto nasce outra vez se a ponta falhar de verdade.
    _manager(core, "archive_ticket", {"target": "pedido-005", "comment": "Era o gabarito."})
    (failed,) = _only(
        _command(core, "homologation.fail", fail), "office.project.homologation_failed"
    )
    assert (failed["failures"], failed["repair_ticket"]) == (1, 6)


def test_os_ajustes_abrem_mais_uma_rodada_no_mesmo_projeto() -> None:
    core = _homologated()
    ask = {"target": PROJECT, "request": "O nome está cortado no celular."}
    (adjusted,) = _only(_manager(core, "adjust_project", ask), "office.project.adjusted")
    assert (adjusted["round"], adjusted["plan_ticket"]) == (2, 5)
    assert (_state(core, PROJECT), _state(core, PROJECT, "plano")) == ("planejando", None)
    assert "O nome está cortado no celular." in _state(core, "pedido-005", "descricao")
    facts = _manager(core, "adjust_project", ask)  # uma rodada por vez
    assert _only(facts, "action.rejected")[0]["reason"] == "wrong_state"
    # A ponta homologada de novo no meio da rodada não promete o projeto pronto.
    again = {"project_id": PROJECT, "head": "4" * 40}
    assert _only(_command(core, "project.homologate", again), "office.project.homologated") == [
        {"project_id": PROJECT, "head": "4" * 40, "complete": False}
    ]
    _take(core, "tiago")
    _deliver(core, "tiago")
    _report(core, _plan(_item("nome")), "pedido-005")
    (planned,) = _only(
        _manager(core, "approve_plan", {"target": PROJECT}), "office.project.planned"
    )
    assert planned["numbers"] == [6]
    assert (_state(core, PROJECT), _state(core, PROJECT, "pedidos")) == ("em_andamento", "2 3 4 6")
    _hand_over(core, "kenji")
    _pull(core, "pedido-006", 10)
    _manager(core, "accept_ticket", {"target": "pedido-006"})
    _merge(core, "pedido-006", 10, "6" * 40)
    last = {"project_id": PROJECT, "head": "6" * 40}
    (passed,) = _only(_command(core, "project.homologate", last), "office.project.homologated")
    assert passed["complete"] is True
    assert _state(core, PROJECT) == "homologado"


def test_promover_no_meio_dos_ajustes_tira_do_quadro_o_que_nao_entrou() -> None:
    core = _homologated()
    _manager(core, "adjust_project", {"target": PROJECT, "request": "Mais um botão."})
    merged = {"project_id": PROJECT, "pull_request": 9, "state": "merged"}
    _only(_command(core, "project.report", merged), "office.project.promoted")
    assert (_state(core, PROJECT), _state(core, "pedido-005")) == ("promovido", "arquivado")


def test_os_ajustes_querem_um_texto_e_um_projeto_que_anda() -> None:
    core = _planning()
    ask = {"target": PROJECT, "request": "Outra cor."}
    (early,) = _only(_manager(core, "adjust_project", ask), "action.rejected")
    assert early["reason"] == "wrong_state"
    core = _planned()
    (empty,) = _only(_manager(core, "adjust_project", ask | {"request": " "}), "action.rejected")
    assert empty["reason"] == "invalid_params"
    facts = _mind(core, "adjust_project", ask)  # o escopo é do proprietário
    assert _only(facts, "action.rejected")[0]["reason"] == "not_permitted"


def _park(core: KernelCore, dev: str) -> list[Fact]:
    given = {"limit": "teto_do_projeto", "reason": "O teto de gasto do projeto estourou."}
    _act(core, dev, "park_ticket", given, DEV)
    return core.drain()


def test_o_teto_do_projeto_pausa_o_projeto_ate_o_gerente_soltar_o_pedido() -> None:
    """A decisão 9: o dev estaciona o pedido, nenhum outro do projeto sai do quadro, o pedido solto
    segue, e soltar o estacionado retoma o projeto."""
    core = _planned()
    _take(core, "kenji")
    (limit,) = _only(_park(core, "kenji"), "office.limit.reached")
    assert (limit["limit"], limit["outcome"], limit["about"]) == (
        "teto_do_projeto",
        "estacionou",
        "pedido-002",
    )
    assert _state(core, PROJECT) == "pausado"
    other = {**OPEN, "slug": "outro"}
    assert _refusal(_manager(core, "open_project", other)) == "busy"  # ele ainda ocupa o lugar
    _manager(core, "release_ticket", {"target": "pedido-002"})
    assert (_state(core, PROJECT), _state(core, PROJECT, "antes_da_pausa")) == (
        "em_andamento",
        None,
    )
    _take(core, "kenji")
    _park(core, "kenji")  # o teto continuou estourado
    _manager(core, "archive_ticket", {"target": "pedido-002"})
    assert _state(core, PROJECT) == "em_andamento"


def test_o_plano_no_teto_pausa_e_volta_ao_planejando_e_o_pedido_solto_nao_tem_projeto() -> None:
    core, _ = _opened()
    _take(core, "tiago")
    _park(core, "tiago")
    assert _state(core, PROJECT) == "pausado"
    _take(core, "tiago", "pedido-001")
    assert _state(core, "pedido-001") == "travado"
    loose = {"title": "Solto", "description": "x", "acceptance": "y", "size": "P"}
    _manager(core, "write_ticket", loose)
    _take(core, "kenji")
    assert _state(core, "pedido-002") == "fazendo"  # o resto do escritório segue
    assert _refusal(_park(core, "kenji")) == "invalid_params"
    _manager(core, "release_ticket", {"target": "pedido-001"})
    assert _state(core, PROJECT) == "planejando"


# --------------------------------------------------- a alçada do gerente (a decisão 5)

MIND = {"type": "llm", "id": "llm/gerente"}


def _mind(core: KernelCore, action: str, params: dict[str, Any]) -> list[Fact]:
    """A mente do gerente assume, vai ao quadro e propõe."""
    core.submit(
        {
            "id": f"cmd-mente-{core.tick}",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": MIND},
        }
    )
    _act(core, "gerente", "move", {"near": "quadro"}, MIND["id"])
    core.drain()
    _act(core, "gerente", action, params, MIND["id"])
    facts = core.drain()
    core.submit(
        {
            "id": f"cmd-volta-{core.tick}",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": HUMAN},
        }
    )
    core.drain()
    return facts


def _answer(core: KernelCore, hand: str = "mao-001", **said: Any) -> list[Fact]:
    return _command(core, "hand.answer", {"hand_id": hand, **said})


def _stuck() -> KernelCore:
    """O pedido 2 entregue, devolvido três vezes pelo revisor e escalado na quarta."""
    core = _delivered()
    heads = [HEAD, "b" * 40, "e" * 40, "f" * 40]
    for turn, head in enumerate(heads):
        _review(core, "pedido-002", 1, head)
        if turn < 3:
            _hand_over(core, "kenji")
            _pull(core, "pedido-002", 2, heads[turn + 1])
    assert _state(core, "pedido-002", "escalado") == "revisor"
    return core


def _planning() -> KernelCore:
    core, _ = _opened()
    _take(core, "tiago")
    _act(core, "tiago", "move", {"near": _desk(core, "tiago")}, "script/dev")
    _act(core, "tiago", "deliver", {"patch": PATCH}, "script/dev")
    core.drain()
    _pull(core, "pedido-001", 1)
    _report(core, THREE)
    return core


def test_a_mente_aceita_so_a_entrega_de_projeto_que_o_revisor_leu() -> None:
    core = _delivered()
    assert _refusal(_mind(core, "accept_ticket", {"target": "pedido-002"})) == "not_reviewed"
    _review(core, "pedido-002", 0)
    (approved,) = _only(
        _mind(core, "accept_ticket", {"target": "pedido-002"}), "office.ticket.approved"
    )
    assert (approved["by"], approved["head"]) == ("gerente", HEAD)
    assert _only(_merge(core, "pedido-002", 2), "office.ticket.accepted")


def test_o_pedido_solto_e_do_proprietario() -> None:
    core = _planned()
    loose = {"title": "Solto", "description": "", "acceptance": "Pronto.", "size": "P"}
    _manager(core, "write_ticket", {**loose, "assignee": "kenji"})
    _act(core, "kenji", "move", {"near": "quadro"}, "script/dev")
    core.drain()
    _act(core, "kenji", "take_ticket", {"target": "pedido-005"}, "script/dev")
    _act(core, "kenji", "move", {"near": _desk(core, "kenji")}, "script/dev")
    _act(core, "kenji", "work", {}, "script/dev")
    _act(core, "kenji", "deliver", {}, "script/dev")
    core.drain()
    assert _state(core, "pedido-005") == "entregue"
    assert _refusal(_mind(core, "accept_ticket", {"target": "pedido-005"})) == "not_allowed"
    back = {"target": "pedido-005", "comment": "Falta um teste."}
    assert _refusal(_mind(core, "return_ticket", back)) == "not_allowed"
    assert _only(
        _manager(core, "accept_ticket", {"target": "pedido-005"}), "office.ticket.accepted"
    )


@pytest.mark.parametrize(
    ("action", "params"),
    [
        ("approve_plan", {"target": PROJECT}),
        ("archive_project", {"target": PROJECT}),
        ("archive_ticket", {"target": "pedido-001"}),
        ("write_ticket", {"title": "Mais um", "acceptance": "Pronto.", "size": "P"}),
        ("open_project", {"slug": "outro"}),
    ],
)
def test_a_mente_nao_aprova_o_plano_nem_muda_o_escopo(action: str, params: dict[str, Any]) -> None:
    core = _planning()
    assert _refusal(_mind(core, action, params)) == "not_permitted"


def test_o_plano_vai_ao_telefone_e_o_botao_o_aprova() -> None:
    core = _planning()
    ask = {"target": "pedido-001", "question": "Três pedidos: a rota, as abas e os testes."}
    facts = _mind(core, "ask_owner", ask)
    (phoned,) = _only(facts, "office.hand.phoned")
    assert (phoned["avatar_id"], phoned["by"], phoned["about"]) == ("gerente", "gerente", "plano")
    assert phoned["options"] == ["Aprovar o plano", "Vejo na tela"]
    assert len(_only(facts, "office.hand.raised")) == 1
    # A mente não responde a própria pergunta, e não pergunta duas vezes.
    said = {"target": "mao-001", "option": 1}
    assert _refusal(_mind(core, "answer_hand", said)) == "not_allowed"
    assert _refusal(_mind(core, "ask_owner", ask)) == "already_asked"
    facts = _answer(core, option=1)
    (planned,) = _only(facts, "office.project.planned")
    assert (planned["via"], planned["numbers"]) == ("telefone", [2, 3, 4])
    (answered,) = _only(facts, "office.hand.answered")
    assert (answered["channel"], answered["answer"]) == ("phone", "Aprovar o plano")


def test_as_palavras_do_proprietario_devolvem_o_plano_a_quem_planejou() -> None:
    core = _planning()
    _mind(core, "ask_owner", {"target": "pedido-001", "question": "O plano está bom?"})
    facts = _answer(core, text="Junte a rota com as abas.")
    (returned,) = _only(facts, "office.ticket.returned.v2")
    said = "Junte a rota com as abas.\n\nA pergunta do gerente: O plano está bom?"
    assert (returned["comment"], returned["assignee"]) == (said, "tiago")
    assert _state(core, "pedido-001") == "a_fazer"


def test_vejo_na_tela_deixa_tudo_como_esta_e_nao_pergunta_de_novo() -> None:
    core = _planning()
    _mind(core, "ask_owner", {"target": "pedido-001", "question": "O plano está bom?"})
    assert _only(_answer(core, option=2), "office.project.planned") == []
    assert _state(core, PROJECT) == "planejando"
    again = _mind(core, "ask_owner", {"target": "pedido-001", "question": "E agora?"})
    assert _refusal(again) == "already_asked"
    assert _only(_manager(core, "approve_plan", {"target": PROJECT}), "office.project.planned")


def test_a_pergunta_resolvida_na_tela_e_cancelada_e_a_resposta_atrasada_recusada() -> None:
    core = _planning()
    _mind(core, "ask_owner", {"target": "pedido-001", "question": "O plano está bom?"})
    _manager(core, "approve_plan", {"target": PROJECT})
    assert _refusal(_answer(core, option=1)) is not None
    for _ in range(4 * 120):  # dois minutos, a 4 ticks por segundo
        core.step()
    assert _state(core, "mao-001") == "cancelada"
    assert len(_only(core.drain(), "office.project.planned")) == 0


def test_o_travado_vai_a_outro_dev_pela_mente() -> None:
    core = _stuck()
    back = {"target": "pedido-002", "comment": "O título falta no topo.", "assignee": "livia"}
    (returned,) = _only(_mind(core, "return_ticket", back), "office.ticket.returned.v2")
    assert returned["assignee"] == "livia"
    assert (_state(core, "pedido-002", "para"), _state(core, "pedido-002", "voltas")) == (
        "livia",
        0,
    )
    assert _only(_take(core, "kenji"), "action.rejected")[0]["reason"] == "no_ticket"
    assert _only(_take(core, "livia"), "office.ticket.taken")[0]["number"] == 2


def test_a_devolucao_volta_a_quem_fez() -> None:
    """ADR-0113: no ensaio, a devolução soltou o pedido, e outro dev o refez do zero."""
    core = _delivered()
    back = {"target": "pedido-002", "comment": "Falta o título."}
    _manager(core, "return_ticket", back)
    assert (_state(core, "pedido-002"), _state(core, "pedido-002", "para")) == ("a_fazer", "kenji")
    assert _refusal(_take(core, "livia", "pedido-002")) == "not_allowed"
    assert _only(_take(core, "kenji"), "office.ticket.taken")[0]["number"] == 2


def test_o_pedido_solto_tambem_volta_a_quem_fez() -> None:
    core = _planned()
    _loose(core, "Solto")
    _take(core, "livia", "pedido-005")
    _act(core, "livia", "move", {"near": _desk(core, "livia")}, DEV)
    _act(core, "livia", "deliver", {"patch": PATCH}, DEV)
    _manager(core, "return_ticket", {"target": "pedido-005", "comment": "Falta o título."})
    assert _state(core, "pedido-005", "para") == "livia"


def test_a_devolucao_vai_a_outro_se_quem_fez_ficou_sem_credito() -> None:
    core = _delivered()
    _loose(core, "Solto")
    _take(core, "kenji", "pedido-005")
    _manager(core, "return_ticket", {"target": "pedido-002", "comment": "Falta o título."})
    assert _state(core, "pedido-002", "para") == "kenji"
    _dry(core, "kenji")  # a conta seca com o pedido já devolvido: outro da função pode pegar
    assert _state(core, "pedido-002", "para") is None

    core = _delivered()
    _loose(core, "Solto")
    _take(core, "kenji", "pedido-005")
    _dry(core, "kenji")
    _manager(core, "return_ticket", {"target": "pedido-002", "comment": "Falta o título."})
    assert _state(core, "pedido-002", "para") is None  # já estava seca


def test_o_travado_se_divide_em_fila_e_quem_dependia_espera_o_ultimo() -> None:
    core = _stuck()
    parts = [
        {
            "title": "A rota vazia",
            "description": "Só a rota.",
            "acceptance": "Responde.",
            "size": "P",
        },
        {"title": "A rota cheia", "description": "Os dados.", "acceptance": "Mostra.", "size": "M"},
    ]
    facts = _mind(core, "split_ticket", {"target": "pedido-002", "parts": parts})
    (split,) = _only(facts, "office.ticket.split")
    assert (split["number"], split["into"]) == (2, [5, 6])
    created = _only(facts, "office.ticket.created")
    assert [(c["number"], c.get("depends"), c["function"]) for c in created] == [
        (5, None, "programar"),
        (6, [5], "programar"),
    ]
    assert _state(core, "pedido-002") == "arquivado"
    assert _state(core, "pedido-003", "depende") == "6"
    assert _state(core, PROJECT, "pedidos") == "2 3 4 5 6"
    assert _only(_take(core, "kenji"), "office.ticket.taken")[0]["number"] == 5


def test_so_o_travado_se_divide() -> None:
    core = _delivered()
    _review(core, "pedido-002", 0)
    part = {"title": "Parte", "acceptance": "Pronta.", "size": "P"}
    split = {"target": "pedido-002", "parts": [part, part]}
    assert _refusal(_mind(core, "split_ticket", split)) == "wrong_state"


def test_o_telefone_da_o_travado_a_outro_dev_ou_o_arquiva() -> None:
    core = _stuck()
    facts = _mind(core, "ask_owner", {"target": "pedido-002", "question": "Não anda."})
    (phoned,) = _only(facts, "office.hand.phoned")
    assert phoned["options"] == ["Dar a outro dev", "Arquivar o pedido", "Vejo na tela"]
    (returned,) = _only(_answer(core, option=1), "office.ticket.returned.v2")
    assert returned["assignee"] == "livia"  # o Kenji entregou; o Tiago vem depois na ordem
    core = _stuck()
    _mind(core, "ask_owner", {"target": "pedido-002", "question": "Não anda."})
    (archived,) = _only(_answer(core, option=2), "office.ticket.archived")
    assert (archived["number"], archived["pull_request"]) == (2, 2)


def test_a_mente_solta_so_o_que_o_teto_do_projeto_parou() -> None:
    core = _planned()
    _take(core, "kenji")
    _park(core, "kenji")
    assert _state(core, PROJECT) == "pausado"
    assert _only(_mind(core, "release_ticket", {"target": "pedido-002"}), "office.ticket.released")
    assert _state(core, PROJECT) == "em_andamento"
    _take(core, "kenji")
    given = {"limit": "teto_do_pedido", "reason": "O pedido passou do teto dele."}
    _act(core, "kenji", "park_ticket", given, "script/dev")
    core.drain()
    assert _refusal(_mind(core, "release_ticket", {"target": "pedido-002"})) == "not_allowed"


# --------------------------------------------------- a conta sem crédito (a ADR-0112)


def _dry(core: KernelCore, dev: str, account: str = "google") -> list[Fact]:
    given = {"limit": "sem_credito", "account": account, "reason": "A conta ficou sem crédito."}
    _act(core, dev, "park_ticket", given, DEV)
    return core.drain()


def _loose(core: KernelCore, title: str) -> None:
    _manager(
        core, "write_ticket", {"title": title, "description": "x", "acceptance": "y", "size": "P"}
    )


def _minute(core: KernelCore) -> list[Fact]:
    core.advance(4 * 60 + 1)  # ticks de 250 ms
    return core.drain()


def _two_dry() -> tuple[KernelCore, list[Fact]]:
    """O pedido 2, do projeto, com o Kenji, e o 5, solto, com a Lívia: a mesma conta secou."""
    core = _planned()
    _take(core, "kenji")
    _loose(core, "Solto")
    _take(core, "livia", "pedido-005")
    facts = _dry(core, "kenji")
    (limit,) = _only(facts, "office.limit.reached")
    assert (limit["limit"], limit["about"]) == ("sem_credito", "pedido-002")
    _dry(core, "livia")
    return core, _minute(core)


def test_a_conta_sem_credito_pergunta_ao_proprietario_uma_vez_por_laboratorio() -> None:
    core, facts = _two_dry()
    raised = _only(facts, "office.hand.raised")
    assert len(raised) <= 1  # a outra pode ter saído enquanto a Lívia estacionava
    hand = _state(core, "mao-001", "pergunta")
    assert "A conta do Google ficou sem crédito" in hand
    assert _state(core, "mao-001", "assunto") == "credito"
    assert _state(core, "mao-001", "ligada") == "gerente"  # já nasce no telefone
    assert _state(core, PROJECT) == "em_andamento"  # os outros devs seguem
    _minute(core)
    assert "mao-002" not in core.world.entity_map  # uma por laboratório
    # Quem tem a conta seca não estaciona o quadro inteiro.
    _loose(core, "Outro")
    assert _refusal(_take(core, "livia", "pedido-006")) == "not_ready"
    # A mente do gerente não responde nem solta: é do proprietário.
    asked = {"target": "mao-001", "option": 1}
    assert _refusal(_mind(core, "answer_hand", asked)) is not None
    assert _refusal(_mind(core, "release_ticket", {"target": "pedido-002"})) is not None


def test_ja_pus_credito_solta_todos_os_parados_pela_conta() -> None:
    core, _ = _two_dry()
    facts = _answer(core, option=1)
    assert {f["number"] for f in _only(facts, "office.ticket.released")} == {2, 5}
    for ticket in ("pedido-002", "pedido-005"):
        assert (_state(core, ticket), _state(core, ticket, "sem_credito")) == ("a_fazer", None)
    _take(core, "livia", "pedido-005")
    assert _state(core, "pedido-005") == "fazendo"


def test_dar_a_outro_dev_passa_o_pedido_a_quem_tem_credito() -> None:
    core = _planned()
    _loose(core, "Solto")
    _take(core, "livia", "pedido-005")
    _dry(core, "livia")
    _minute(core)
    options = str(_state(core, "mao-001", "opcoes")).split("\n")
    assert options == ["Já pus crédito", "Dar a outro dev", "Vejo na tela"]
    _answer(core, option=2)
    other = _state(core, "pedido-005", "para")
    assert other not in (None, "livia")
    assert _state(core, "pedido-005") == "a_fazer"
    _minute(core)
    assert "mao-002" not in core.world.entity_map
    assert _refusal(_take(core, "livia", "pedido-002")) == "not_ready"  # a conta dela segue seca


def test_vejo_na_tela_deixa_parado_e_nao_pergunta_de_novo() -> None:
    core, _ = _two_dry()
    _answer(core, option=len(str(_state(core, "mao-001", "opcoes")).split("\n")))
    _minute(core)
    assert "mao-002" not in core.world.entity_map
    assert _state(core, "pedido-005") == "travado"
    _manager(core, "release_ticket", {"target": "pedido-005"})  # soltar na tela também vale
    assert _state(core, "pedido-005", "com_dono") is None
    _take(core, "livia", "pedido-005")
    assert _state(core, "pedido-005") == "fazendo"


def test_a_conta_sem_credito_diz_de_qual_laboratorio() -> None:
    core = _planned()
    _take(core, "kenji")
    given = {"limit": "sem_credito", "reason": "A conta ficou sem crédito."}
    _act(core, "kenji", "park_ticket", given, DEV)
    assert _refusal(core.drain()) == "invalid_params"
