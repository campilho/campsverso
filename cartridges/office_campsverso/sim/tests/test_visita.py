"""A visita pelo telefone (o M29, ADR-0098, decisão 12): o `/abrir` traz o gerente e os devs fora
do expediente, e o `/fechar` os manda embora. As travas: uma de cada vez, duas por dia, só na janela
da convocação, nunca no expediente e nunca com o gerente na tela."""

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
TICKS_PER_MINUTE = 240  # o tick de 250 ms (ADR-0081)
OPEN = "campsverso.cmd.office.visit.open.v1"
CLOSE = "campsverso.cmd.office.visit.close.v1"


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
    facts: list[Fact] = []
    for _ in range(round(count * TICKS_PER_MINUTE)):
        core.step()
        facts += core.drain()
    return facts


def _jump(core: KernelCore, minutes: int) -> list[Fact]:
    core.advance(minutes * TICKS_PER_MINUTE, jump=True)
    return core.drain()


def _phone(core: KernelCore, kind: str, **data: Any) -> list[Fact]:
    core.submit(
        {
            "id": f"cmd-telefone-{kind}-{core.tick}-{len(core.drain())}",
            "type": kind,
            "actor": "system/phone",
            "data": data,
        }
    )
    return core.drain()


def _rejected(facts: Sequence[Fact]) -> tuple[str, str]:
    (rejected,) = _only(facts, "world.command.rejected")
    return rejected["reason"], rejected["detail"]


def _present(core: KernelCore, avatar: str) -> bool:
    return core.world.avatar_map[avatar].present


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
            "actor": "human/operator",
            "data": {"avatar_id": "gerente"},
        }
    )


def test_o_abrir_traz_o_gerente_e_o_tiago_e_o_fechar_os_manda_embora() -> None:
    core = _core()
    assert not _present(core, "gerente")
    facts = _phone(core, OPEN)
    assert _only(facts, "office.visit.opened") == [
        {"by": "gerente", "devs": ["tiago"], "opening": 1}
    ]
    (summoned,) = _only(facts, "office.staff.summoned")
    # O fato v1 só conhece `entrada` e `gerente`: quem liga é o gerente.
    assert (summoned["avatar_id"], summoned["by"], summoned["origin"]) == (
        "tiago",
        "gerente",
        "gerente",
    )
    entered = [(d["avatar_id"], d["reason"]) for d in _only(facts, "avatar.entered")]
    assert entered == [("gerente", "telefone")]
    assert core.world.entity_map["gerente"].attributes["aberto_pelo_telefone"] is True
    assert core.world.entity_map["tiago"].attributes["convocado_origem"] == "telefone"
    _minutes(core, 3.1)
    assert _present(core, "tiago")
    assert _present(core, "gerente")  # o telefonista fica enquanto há um dev
    assert not _present(core, "vigia")
    facts = _phone(core, OPEN)
    assert _rejected(facts) == ("wrong_state", "o escritório já está aberto pelo telefone")
    assert [d["limit"] for d in _only(facts, "office.limit.reached")] == ["abrir_uma_por_vez"]
    facts = _phone(core, CLOSE)
    assert _only(facts, "office.staff.dismissed") == [
        {"avatar_id": "tiago", "reason": "dispensado", "by": "gerente"}
    ]
    assert _only(facts, "office.visit.closed") == [{"by": "gerente", "reason": "fechado"}]
    assert not _present(core, "tiago")
    facts = _minutes(core, 1.1)  # no minuto seguinte, a sala sem dev: o gerente sai, o vigia entra
    left = [(d["avatar_id"], d["reason"]) for d in _only(facts, "avatar.left")]
    assert left == [("gerente", "telefone")]
    assert _present(core, "vigia")
    assert _rejected(_phone(core, CLOSE)) == (
        "wrong_state",
        "o escritório não está aberto pelo telefone",
    )


def test_com_nomes_vem_so_quem_foi_chamado_e_cada_um_pelo_acordo_dele() -> None:
    core = _core()
    facts = _phone(core, OPEN, devs=["livia", "kenji"])
    (opened,) = _only(facts, "office.visit.opened")
    assert opened["devs"] == ["kenji", "livia"]
    assert sorted(d["avatar_id"] for d in _only(facts, "office.staff.summoned")) == [
        "kenji",
        "livia",
    ]
    _minutes(core, 3.1)
    assert (_present(core, "kenji"), _present(core, "livia"), _present(core, "tiago")) == (
        True,
        True,
        False,
    )
    _phone(core, CLOSE)
    _minutes(core, 1.1)
    assert not any(_present(core, a) for a in ("gerente", "kenji", "livia"))
    other = _core()
    assert _rejected(_phone(other, OPEN, devs=["vigia"])) == (
        "invalid_params",
        "não são devs do elenco: vigia",
    )


def test_no_maximo_duas_aberturas_por_dia() -> None:
    core = _core()
    for opening in (1, 2):
        (opened,) = _only(_phone(core, OPEN), "office.visit.opened")
        assert opened["opening"] == opening
        _minutes(core, 3.1)
        _phone(core, CLOSE)
        _minutes(core, 1.1)
    facts = _phone(core, OPEN)
    assert _rejected(facts) == (
        "quota",
        "o escritório já abriu 2 vezes hoje pelo telefone, o máximo do dia",
    )
    assert _only(facts, "office.limit.reached") == [
        {
            "limit": "abrir_por_dia",
            "who": "telefone",
            "outcome": "recusou",
            "threshold": 2,
            "value": 2,
        }
    ]
    _jump(core, 24 * 60)  # o domingo conta do zero
    (opened,) = _only(_phone(core, OPEN), "office.visit.opened")
    assert opened["opening"] == 1


def test_no_expediente_fora_da_janela_e_com_o_gerente_na_tela_o_abrir_e_recusado() -> None:
    weekday = _core(datetime(2026, 11, 23, 10, 0, tzinfo=SAO_PAULO))  # segunda, no expediente
    assert _rejected(_phone(weekday, OPEN)) == ("office_hours", "o escritório está no expediente")
    late = _core(datetime(2026, 11, 21, 23, 30, tzinfo=SAO_PAULO))  # sábado, depois da janela
    facts = _phone(late, OPEN)
    assert _rejected(facts) == (
        "outside_window",
        "o escritório abre pelo telefone das 08:00 às 23:00",
    )
    assert [d["limit"] for d in _only(facts, "office.limit.reached")] == ["abrir_janela"]
    held = _core()
    _possess(held)
    _minutes(held, 3.1)
    assert _rejected(_phone(held, OPEN)) == (
        "wrong_state",
        "o gerente já está no escritório, pela tela",
    )


def test_o_humano_que_entra_e_sai_nao_encerra_a_visita_do_telefone() -> None:
    """A convocação acaba quando quem a abriu sai (decisão 4): o telefone, só pelo `/fechar`."""
    core = _core()
    _phone(core, OPEN)
    _minutes(core, 3.1)
    _possess(core)
    _minutes(core, 1.1)
    _release(core)
    facts = _minutes(core, 1.1)
    assert not _only(facts, "office.staff.dismissed")
    assert not _only(facts, "office.visit.closed")
    assert _present(core, "tiago")
    assert _present(core, "gerente")


def test_a_janela_que_acaba_fecha_a_visita() -> None:
    core = _core(datetime(2026, 11, 21, 22, 50, tzinfo=SAO_PAULO))
    _phone(core, OPEN)
    _minutes(core, 3.1)
    facts = _jump(core, 10)
    assert _only(facts, "office.staff.dismissed") == [{"avatar_id": "tiago", "reason": "janela"}]
    assert _only(facts, "office.visit.closed") == [{"by": "gerente", "reason": "janela"}]
    _minutes(core, 1.1)
    assert not _present(core, "tiago")
    assert not _present(core, "gerente")
    assert core.world.entity_map["gerente"].attributes["aberto_pelo_telefone"] is False


def test_a_dispensa_pela_tela_fecha_a_visita_quando_o_ultimo_dev_sai() -> None:
    core = _core()
    _phone(core, OPEN, devs=["tiago", "kenji"])
    _minutes(core, 3.1)
    _possess(core)
    _minutes(core, 1.1)
    for dev in ("tiago", "kenji"):
        core.submit(
            {
                "id": f"cmd-gerente-dismiss-{dev}-{core.tick}",
                "type": "campsverso.cmd.action.propose.v1",
                "controllerid": HUMAN["id"],
                "data": {"avatar_id": "gerente", "action": "dismiss", "params": {"target": dev}},
            }
        )
        facts = _minutes(core, 1.1)
        closed = _only(facts, "office.visit.closed")
        assert closed == ([] if dev == "tiago" else [{"by": "gerente", "reason": "dispensado"}])
