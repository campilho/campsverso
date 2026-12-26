"""A convocação do dev fora do expediente (a parte 5 do M25): ao entrar, pelo botão, a dispensa, a
saída do gerente, o teto, a janela do dia e o expediente que assume."""

import re
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from campsverso_cartridge_api import Position, SpawnDef
from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world

SAO_PAULO = timezone(timedelta(hours=-3))
SATURDAY = datetime(2026, 11, 21, 10, 0, tzinfo=SAO_PAULO)
HUMAN = {"type": "human", "id": "human/camps-browser"}
TICKS_PER_MINUTE = 240  # o tick de 250 ms (ADR-0081)


def _core(start: datetime = SATURDAY) -> KernelCore:
    core = KernelCore(
        build_world("office_campsverso"), WorldConfig("office-teste", 1, start), (), "test"
    )
    core.start()
    core.drain()
    return core


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    wanted = f"campsverso.{event}" if re.search(r"\.v\d+$", event) else f"campsverso.{event}.v1"
    return [dict(f.data) for f in facts if f.type == wanted]


def _minutes(core: KernelCore, count: float) -> list[Fact]:
    """Roda tantos minutos, tick a tick, conferindo que o dev e o vigia nunca estão juntos."""
    facts: list[Fact] = []
    for _ in range(round(count * TICKS_PER_MINUTE)):
        core.step()
        facts += core.drain()
        inside = {a for a in ("tiago", "vigia") if core.world.avatar_map[a].present}
        assert inside != {"tiago", "vigia"}, f"os dois no escritório no tick {core.tick}"
    return facts


def _jump(core: KernelCore, minutes: int) -> list[Fact]:
    core.advance(minutes * TICKS_PER_MINUTE, jump=True)
    return core.drain()


def _possess(core: KernelCore) -> None:
    core.submit(
        {
            "id": f"cmd-assumir-{core.tick}",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": HUMAN},
        }
    )


def _release(core: KernelCore) -> None:
    core.submit(
        {
            "id": f"cmd-devolver-{core.tick}",
            "type": "campsverso.cmd.avatar.release.v1",
            "actor": HUMAN["id"],  # quem está no assento solta (o M33)
            "data": {"avatar_id": "gerente"},
        }
    )


def _propose(core: KernelCore, action: str, dev: str = "tiago") -> None:
    """O gerente convoca ou dispensa um dev pelo chip dele: com dois devs, o alvo vai sempre."""
    core.submit(
        {
            "id": f"cmd-gerente-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": HUMAN["id"],
            "data": {"avatar_id": "gerente", "action": action, "params": {"target": dev}},
        }
    )


def _present(core: KernelCore, avatar: str) -> bool:
    return core.world.avatar_map[avatar].present


def test_o_gerente_entra_no_sabado_e_o_tiago_vem_pelo_chamado() -> None:
    core = _core()
    assert _present(core, "vigia")
    _possess(core)
    facts = _minutes(core, 1.1)
    (summoned,) = _only(facts, "office.staff.summoned")
    assert (summoned["avatar_id"], summoned["by"], summoned["origin"]) == (
        "tiago",
        "gerente",
        "entrada",
    )
    assert summoned["arrives_tick"] - core.tick <= 2 * TICKS_PER_MINUTE  # o deslocamento
    assert summoned["until_tick"] - summoned["arrives_tick"] == 6 * 60 * TICKS_PER_MINUTE - (
        2 * TICKS_PER_MINUTE
    )
    assert not _present(core, "tiago")  # ainda a caminho
    facts = _minutes(core, 2)
    entered = [d for d in _only(facts, "avatar.entered") if d["avatar_id"] == "tiago"]
    assert [d["reason"] for d in entered] == ["convocacao"]
    left = _only(facts, "avatar.left")
    assert [(d["avatar_id"], d["reason"]) for d in left] == [("vigia", "plantao")]
    assert _present(core, "tiago")
    assert not _present(core, "vigia")


def test_dispensado_ele_vai_embora_e_so_o_botao_o_chama_de_novo() -> None:
    core = _core()
    _possess(core)
    _minutes(core, 3.1)
    assert _present(core, "tiago")
    _propose(core, "dismiss")
    facts = _minutes(core, 1.1)
    (dismissed,) = _only(facts, "office.staff.dismissed")
    assert dismissed == {"avatar_id": "tiago", "reason": "dispensado", "by": "gerente"}
    assert [(d["avatar_id"], d["reason"]) for d in _only(facts, "avatar.left")] == [
        ("tiago", "convocacao")
    ]
    assert _present(core, "vigia")  # o vigia volta
    _jump(core, 30)
    assert not _present(core, "tiago")  # com o gerente lá, ele não volta sozinho
    _propose(core, "summon")
    facts = _minutes(core, 3.1)
    (summoned,) = _only(facts, "office.staff.summoned")
    assert summoned["origin"] == "gerente"
    assert _present(core, "tiago")
    _propose(core, "summon")  # de novo: já está convocado
    (rejected,) = _only(_minutes(core, 0.1), "action.rejected")
    assert rejected["detail"] == "o Tiago já foi convocado"
    # A Lívia (ADR-0096) vem só pelo botão, e a fala concorda com ela.
    _propose(core, "summon", "livia")
    _minutes(core, 0.1)
    _propose(core, "summon", "livia")
    (rejected,) = _only(_minutes(core, 0.1), "action.rejected")
    assert rejected["detail"] == "a Lívia já foi convocada"
    _propose(core, "dismiss", "livia")
    _minutes(core, 0.1)
    _propose(core, "dismiss", "livia")
    (rejected,) = _only(_minutes(core, 0.1), "action.rejected")
    assert rejected["detail"] == "a Lívia não está convocada"


def test_o_gerente_sai_e_a_convocacao_acaba() -> None:
    core = _core()
    _possess(core)
    _minutes(core, 3.1)
    _release(core)
    facts = _minutes(core, 1.1)
    assert _only(facts, "office.staff.dismissed") == [{"avatar_id": "tiago", "reason": "saida"}]
    # Devolvido, o gerente fica até o minuto seguinte, e sai com o dev: sem ninguém nele, é o
    # telefonista (o M29), que só fica na sala enquanto há um dev lá dentro.
    left = [(d["avatar_id"], d["reason"]) for d in _only(facts, "avatar.left")]
    assert left == [("gerente", "telefone"), ("tiago", "convocacao")]
    assert not _present(core, "tiago")
    assert not _present(core, "gerente")
    assert _present(core, "vigia")
    _possess(core)  # a visita nova chama de novo, mesmo depois de uma dispensa
    _minutes(core, 3.1)
    assert _present(core, "tiago")


def _do(core: KernelCore, avatar: str, action: str, params: dict[str, Any]) -> list[Fact]:
    """Uma ação até o fim, do gerente (o humano) ou do dev (o script)."""
    core.submit(
        {
            "id": f"cmd-{avatar}-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": HUMAN["id"] if avatar == "gerente" else "script/dev",
            "data": {"avatar_id": avatar, "action": action, "params": params},
        }
    )
    facts = _minutes(core, 1)
    assert not _only(facts, "action.rejected"), _only(facts, "action.rejected")
    return facts


def _ticket(core: KernelCore, title: str) -> None:
    text = {"title": title, "description": "x", "acceptance": "y", "size": "G"}
    _do(core, "gerente", "write_ticket", {**text, "assignee": "tiago"})


def _working() -> KernelCore:
    """O Tiago convocado com o pedido 1 em "fazendo", e o 2 à espera dele."""
    core = _core()
    _possess(core)
    _minutes(core, 3.1)
    _do(core, "gerente", "move", {"near": "quadro"})
    _ticket(core, "O primeiro")
    _ticket(core, "O segundo")
    _do(core, "tiago", "move", {"near": "quadro"})
    _do(core, "tiago", "take_ticket", {})
    return core


def test_sem_o_gerente_o_dev_termina_o_pedido_e_vai_embora() -> None:
    """ADR-0113: em 24/dez, soltar o gerente mandou a turma para casa no meio do pedido."""
    core = _working()
    _release(core)
    facts = _minutes(core, 30)
    assert not _only(facts, "office.staff.dismissed")
    assert _present(core, "tiago")
    assert _present(core, "gerente")  # o telefonista fica com ele, para as perguntas
    core.world.entity_map["pedido-001"].attributes["estado"] = "entregue"
    facts = _minutes(core, 1.1)
    assert _only(facts, "office.staff.dismissed") == [{"avatar_id": "tiago", "reason": "saida"}]
    assert not _present(core, "tiago")


def test_sem_o_gerente_o_pedido_seguinte_nao_segura_o_dev() -> None:
    core = _working()
    _release(core)
    _minutes(core, 1.1)
    tickets = core.world.entity_map
    tickets["pedido-001"].attributes["estado"] = "entregue"
    tickets["pedido-002"].attributes.update({"estado": "fazendo", "dono": "tiago"})
    facts = _minutes(core, 1.1)
    assert _only(facts, "office.staff.dismissed") == [{"avatar_id": "tiago", "reason": "saida"}]


def test_o_gerente_que_volta_encontra_a_turma_e_a_conta_recomeca() -> None:
    core = _working()
    _release(core)
    _minutes(core, 1.1)
    _possess(core)
    _minutes(core, 1.1)
    tickets = core.world.entity_map
    tickets["pedido-001"].attributes["estado"] = "entregue"
    tickets["pedido-002"].attributes.update({"estado": "fazendo", "dono": "tiago"})
    assert not _only(_minutes(core, 1.1), "office.staff.dismissed")
    _release(core)  # agora é o segundo que ele termina
    assert not _only(_minutes(core, 5), "office.staff.dismissed")
    assert _present(core, "tiago")


def test_terminar_o_pedido_nao_passa_do_teto_de_horas() -> None:
    core = _working()
    _release(core)
    facts = _jump(core, 6 * 60)
    assert _only(facts, "office.staff.dismissed") == [{"avatar_id": "tiago", "reason": "teto"}]


def test_o_teto_de_horas_encerra_a_convocacao() -> None:
    core = _core(datetime(2026, 11, 21, 8, 0, tzinfo=SAO_PAULO))
    _possess(core)
    _minutes(core, 3.1)
    facts = _jump(core, 6 * 60)
    assert _only(facts, "office.staff.dismissed") == [{"avatar_id": "tiago", "reason": "teto"}]
    assert not _present(core, "tiago")
    _jump(core, 60)
    assert not _present(core, "tiago")  # o teto não chama de novo sozinho


def test_a_janela_do_dia_comeca_as_8_e_acaba_as_23() -> None:
    core = _core(datetime(2026, 11, 21, 22, 50, tzinfo=SAO_PAULO))
    _possess(core)
    _minutes(core, 3.1)
    assert _present(core, "tiago")
    until = core.world.entity_map["tiago"].attributes["convocado_ate"]
    assert isinstance(until, int)
    assert (until - core.tick) // TICKS_PER_MINUTE == 6  # a tela diz 23:00, e não 04:50
    facts = _jump(core, 10)
    assert _only(facts, "office.staff.dismissed") == [{"avatar_id": "tiago", "reason": "janela"}]
    assert not _present(core, "tiago")
    _propose(core, "summon")
    (rejected,) = _only(_minutes(core, 0.1), "action.rejected")
    assert rejected["detail"] == "a convocação vale das 08:00 às 23:00"
    late = _core(datetime(2026, 11, 22, 6, 0, tzinfo=SAO_PAULO))  # domingo cedo, fora da janela
    _possess(late)
    _minutes(late, 3.1)
    assert not _present(late, "tiago")


def test_no_dia_util_o_botao_espera_o_fim_do_expediente_e_o_expediente_assume() -> None:
    weekday = _core(datetime(2026, 11, 23, 10, 0, tzinfo=SAO_PAULO))  # segunda, no expediente
    _possess(weekday)
    _jump(weekday, 1)
    _propose(weekday, "summon")
    (rejected,) = _only(_minutes(weekday, 0.1), "action.rejected")
    assert rejected["detail"] == "o Tiago está no expediente"
    early = _core(datetime(2026, 11, 23, 8, 0, tzinfo=SAO_PAULO))  # segunda cedo
    _possess(early)
    _minutes(early, 3.1)
    assert _present(early, "tiago")
    facts = _jump(early, 60)  # as 09:00: o expediente assume, e o dev fica
    assert _only(facts, "office.staff.dismissed") == [
        {"avatar_id": "tiago", "reason": "expediente"}
    ]
    assert not [d for d in _only(facts, "avatar.left") if d["avatar_id"] == "tiago"]
    assert _present(early, "tiago")


def test_a_bancada_segue_o_registro_num_mundo_retomado() -> None:
    """O escritório vivo retomado de um snapshot não ganhava o robô que o registro ganhou numa
    versão nova (o briefing do PR #2, 21/nov): agora a bancada o põe em um minuto, e tira o que
    saiu do registro."""
    core = _core()
    robots = sorted(e.entity_id for e in core.world.entities("robot"))
    assert robots == ["robo-briefing", "robo-telefone", "robo-testador"]
    with core.world.context(cause="teste"):
        core.world.despawn("robo-briefing", "o mundo de antes do PR #2")
        core.world.spawn(SpawnDef("robo-velho", "robot", position=Position(9, 4)))
    core.drain()
    facts = _minutes(core, 1.1)
    assert [d["entity_id"] for d in _only(facts, "world.entity.spawned")] == ["robo-briefing"]
    assert [d["entity_id"] for d in _only(facts, "world.entity.despawned")] == ["robo-velho"]
    assert core.world.position_of("robo-briefing") == Position(8, 4)
    assert core.world.entity_map["robo-briefing"].attributes["modulo"] == "tools.robos.briefing"
    assert not _only(_minutes(core, 1.1), "world.entity.spawned")  # em dia: nada mais muda


def test_o_dev_convocado_vai_para_casa_por_conta_dele() -> None:
    """ADR-0093, decisão 10: o dev convocado se dispensa, com ele no `by`; sem convocação, não."""
    core = _core()
    _possess(core)
    _minutes(core, 3.1)
    assert _present(core, "tiago")
    core.submit(
        {
            "id": f"cmd-tiago-go_home-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": "script/dev",
            "data": {"avatar_id": "tiago", "action": "go_home", "params": {}},
        }
    )
    facts = _minutes(core, 1.1)
    (dismissed,) = _only(facts, "office.staff.dismissed")
    assert dismissed == {"avatar_id": "tiago", "reason": "dispensado", "by": "tiago"}
    assert [(d["avatar_id"], d["reason"]) for d in _only(facts, "avatar.left")] == [
        ("tiago", "convocacao")
    ]
    assert not _present(core, "tiago")
