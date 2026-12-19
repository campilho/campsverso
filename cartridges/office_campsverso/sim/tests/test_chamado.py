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
