"""O chamado do projeto (o M35, ADR-0106): a regra, sem modelo, que convoca um dev fora do
expediente quando um projeto que permite tem um pedido pronto para ele."""

import re
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world

SAO_PAULO = timezone(timedelta(hours=-3))
SATURDAY = datetime(2026, 11, 21, 10, 0, tzinfo=SAO_PAULO)
HUMAN = {"type": "human", "id": "human/camps-browser"}
MINUTE = 240  # o tick de 250 ms (ADR-0081)
PROJECT = "projeto-ficha-na-tela"


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    wanted = f"campsverso.{event}" if re.search(r"\.v\d+$", event) else f"campsverso.{event}.v1"
    return [dict(f.data) for f in facts if f.type == wanted]


def _run(core: KernelCore, minutes: float) -> list[Fact]:
    facts: list[Fact] = []
    for _ in range(round(minutes * MINUTE)):
        core.step()
        facts += core.drain()
    return facts


def _act(
    core: KernelCore, avatar: str, action: str, params: dict[str, Any], who: str
) -> list[Fact]:
    core.submit(
        {
            "id": f"cmd-{avatar}-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": who,
            "data": {"avatar_id": avatar, "action": action, "params": params},
        }
    )
    facts: list[Fact] = []
    for _ in range(4 * 3600 * 4):
        core.step()
        facts += core.drain()
        if core.world.avatar_map[avatar].action is None:
            break
    return facts


def _seat(core: KernelCore, verb: str) -> None:
    data: dict[str, Any] = {"avatar_id": "gerente"}
    if verb == "possess":
        data["controller"] = HUMAN
    core.submit(
        {
            "id": f"cmd-{verb}-{core.tick}",
            "type": f"campsverso.cmd.avatar.{verb}.v1",
            "actor": "human/operator" if verb == "possess" else HUMAN["id"],
            "data": data,
        }
    )


def _script(core: KernelCore, avatar: str) -> str:
    return core.world.avatar_map[avatar].default_controller.id


def _opened(*, off_hours: bool = True) -> KernelCore:
    """Sábado de manhã: o humano abre o projeto, dispensa o Tiago, que veio com ele, e sai."""
    core = KernelCore(
        build_world("office_campsverso"), WorldConfig("office-teste", 1, SATURDAY), (), "test"
    )
    core.start()
    _seat(core, "possess")
    _run(core, 1)
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    facts = _act(
        core,
        "gerente",
        "open_project",
        {
            "slug": "ficha-na-tela",
            "title": "A tela da ficha",
            "requirement": "A tela só de leitura de cada pessoa.",
            "budget_usd": 25,
            "off_hours": off_hours,
        },
        HUMAN["id"],
    )
    assert _only(facts, "office.project.opened")
    return core


def _called(core: KernelCore) -> object:
    return core.world.entity("gerente").attributes.get("chamar")


def _asked(facts: Sequence[Fact]) -> list[dict[str, Any]]:
    asked = _only(facts, "avatar.decision_requested")
    return [d for d in asked if d["avatar_id"] == "gerente"]


def test_o_gerente_de_fora_chama_quem_tem_o_pedido_pronto() -> None:
    core = _opened()
    assert _called(core) is None  # com o humano no gerente, quem decide é ele
    _seat(core, "release")
    facts = _run(core, 2.1)  # o Tiago, que veio ao entrar, sai com o humano, e a regra o chama
    assert _only(facts, "office.staff.dismissed")[0]["reason"] == "saida"
    assert not core.world.present("gerente")
    assert _called(core) == "tiago"  # o pedido do plano é de quem planeja, e só ele
    (asked,) = _asked([f for f in facts if f.type.endswith("decision_requested.v1")][-1:])
    assert asked["reason"] == "woke_up"
    facts = _act(core, "gerente", "summon", {"target": "tiago"}, _script(core, "gerente"))
    (summoned,) = _only(facts, "office.staff.summoned")
    assert (summoned["by"], summoned["origin"]) == ("gerente", "gerente")
    _run(core, 3.1)
    assert core.world.present("tiago")
    assert core.world.present("gerente")  # o telefonista entra com o dev
    assert _called(core) is None
    _run(core, 5)
    assert core.world.present("tiago")  # a convocação do projeto não depende do humano


def test_sem_a_licenca_do_projeto_ninguem_e_chamado() -> None:
    core = _opened(off_hours=False)
    _seat(core, "release")
    _run(core, 2.1)
    assert _called(core) is None
    facts = _act(core, "gerente", "summon", {"target": "tiago"}, _script(core, "gerente"))
    (rejected,) = _only(facts, "action.rejected")
    assert (rejected["reason"], rejected["detail"]) == (
        "not_needed",
        "nenhum projeto precisa do Tiago agora",
    )


def test_o_chamado_que_ninguem_atende_se_repete_de_meia_em_meia_hora() -> None:
    core = _opened()
    _seat(core, "release")
    _run(core, 2.1)
    assert _asked(_run(core, 28)) == []
    assert len(_asked(_run(core, 3))) == 1


def test_sem_mais_trabalho_o_dev_vai_embora_e_o_dispensado_nao_volta_no_dia() -> None:
    core = _opened()
    _seat(core, "release")
    _run(core, 2.1)
    _act(core, "gerente", "summon", {"target": "tiago"}, _script(core, "gerente"))
    _run(core, 3.1)
    core.world.set_attributes(PROJECT, visible={"estado": "pausado"})  # o teto do projeto
    facts = _run(core, 1.1)
    assert _only(facts, "office.staff.dismissed") == [
        {"avatar_id": "tiago", "reason": "dispensado", "by": "gerente"}
    ]
    assert not core.world.present("tiago")
    core.world.set_attributes(PROJECT, visible={"estado": "planejando"})
    _run(core, 1.1)
    assert _called(core) == "tiago"  # o projeto andou de novo: a regra o chama
    _act(core, "gerente", "summon", {"target": "tiago"}, _script(core, "gerente"))
    _run(core, 3.1)
    _act(core, "gerente", "dismiss", {"target": "tiago"}, _script(core, "gerente"))
    _run(core, 1.1)
    assert _called(core) is None  # dispensado por uma pessoa, descansa até amanhã


def _plan() -> dict[str, Any]:
    item = {"id": "rota", "title": "A rota", "acceptance": "Pronta.", "size": "P"}
    tickets = [{**item, "function": "programar"}]
    return {"type": "campsverso.data.plano.v1", "project": PROJECT, "tickets": tickets}


def _planned_alone(*, off_hours: bool = True) -> KernelCore:
    """O exame da v0.5: o humano solta o gerente com o dev planejando, e o plano é entregue."""
    core = _opened(off_hours=off_hours)
    _run(core, 3.1)
    assert core.world.present("tiago")  # veio com o humano
    script = _script(core, "tiago")
    _act(core, "tiago", "move", {"near": "quadro"}, script)
    _act(core, "tiago", "take_ticket", {"target": "pedido-001"}, script)
    _seat(core, "release")
    _run(core, 2.1)
    assert core.world.present("tiago")  # termina o pedido antes de ir (ADR-0113)
    desk = next(
        e.entity_id
        for e in core.world.entity_map.values()
        if e.kind == "desk" and e.attributes.get("dono") == "tiago"
    )
    _act(core, "tiago", "move", {"near": desk}, script)
    _act(core, "tiago", "work", {}, script)
    _act(core, "tiago", "deliver", {}, script)
    core.submit(
        {
            "id": "cmd-plano",
            "type": "campsverso.cmd.office.project.plan.v1",
            "data": {"ticket_id": "pedido-001", "plan": _plan()},
        }
    )
    _run(core, 1.1)
    assert core.world.entity(PROJECT).attributes.get("plano") == 1
    return core


def test_o_plano_entregue_segura_o_gerente_na_sala_ate_ele_perguntar() -> None:
    core = _planned_alone()
    assert not core.world.present("tiago")
    _run(core, 5)
    assert core.world.present("gerente")
    ask = {"target": "pedido-001", "question": "Um pedido só. Aprova?"}
    facts = _act(core, "gerente", "ask_owner", ask, _script(core, "gerente"))
    assert _only(facts, "action.rejected") == []
    assert len(_only(facts, "office.hand.phoned")) == 1
    _run(core, 1.1)
    assert not core.world.present("gerente")  # agora quem decide é o proprietário


def test_a_decisao_a_espera_traz_o_gerente_de_volta_e_a_noite_o_manda_embora() -> None:
    core = _planned_alone()
    core.world.set_attributes("pedido-001", visible={"com_dono": True})
    _run(core, 1.1)
    assert not core.world.present("gerente")
    core.world.set_attributes("pedido-001", visible={"com_dono": None})
    facts = _run(core, 1.1)
    assert core.world.present("gerente")
    assert _asked(facts)  # ao entrar, a mente dele é chamada a decidir
    core.advance(core.world.ticks_until("23:00") + 2 * MINUTE, jump=True)
    assert not core.world.present("gerente")  # a janela da convocação fechou


def test_sem_a_licenca_do_projeto_o_gerente_sai_com_o_ultimo_dev() -> None:
    core = _planned_alone(off_hours=False)
    _run(core, 1.1)
    assert not core.world.present("gerente")


def test_o_mundo_retomado_ganha_as_funcoes_da_equipe_no_minuto_seguinte() -> None:
    """No exame da v0.5, a Lívia ainda tinha a função que o arquivo do mundo já lhe tirara."""
    core = _opened()
    right = core.world.entity("livia").attributes["funcoes"]
    core.world.set_attributes("livia", visible={"funcoes": "tela"})  # como veio do snapshot
    _run(core, 1.1)
    assert core.world.entity("livia").attributes["funcoes"] == right
