"""A mão levantada (o plano do M29, §2; ADR-0098, decisão 6 e o adendo de 5/dez): o dev pergunta ao
gerente o que não é dele decidir, e espera no pedido até a resposta, ou até a mão vencer."""

import importlib
import re
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from campsverso_contracts import CONTRACT_TYPES
from campsverso_contracts.models import DataFichaLimitsV1, DataFichaV1
from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.errors import WorldRuleError
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world

SAO_PAULO = timezone(timedelta(hours=-3))
MONDAY = datetime(2026, 11, 16, tzinfo=SAO_PAULO)
HUMAN = {"type": "human", "id": "human/camps-browser"}
DEV = "script/dev"
# O módulo do cartucho do cenário (o pacote exporta o cartucho com o mesmo nome).
scenario = importlib.import_module("campsverso_office_campsverso_sim.cartridge")
QUESTION = "O robô grava a mensagem num arquivo novo por dia ou num só?"
DESK = {"x": 4, "y": 5}  # ao lado da mesa do Tiago, como no teste do PR


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    wanted = f"campsverso.{event}" if re.search(r"\.v\d+$", event) else f"campsverso.{event}.v1"
    return [dict(f.data) for f in facts if f.type == wanted]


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
    for _ in range(4 * 3600 * 4):
        core.step()
        if core.world.avatar_map[avatar].action is None:
            break
    return core.drain()


def _rejected(facts: Sequence[Fact]) -> dict[str, Any]:
    (rejected,) = _only(facts, "action.rejected")
    return rejected


def _answer(core: KernelCore, **params: Any) -> list[Fact]:
    return _act(core, "gerente", "answer_hand", {"target": "mao-001", **params}, HUMAN["id"])


def _doing() -> KernelCore:
    """O Tiago com o pedido 1 em "fazendo", ao lado da mesa, às 9 da segunda; o gerente na sala."""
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
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    ticket = {"title": "Recados", "description": "O robô.", "acceptance": "Passa.", "size": "G"}
    _act(core, "gerente", "write_ticket", ticket, HUMAN["id"])
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": DESK}, DEV)
    core.drain()
    return core


def _raise(core: KernelCore, **params: Any) -> list[Fact]:
    return _act(core, "tiago", "raise_hand", {"question": QUESTION, **params}, DEV)


def _attrs(core: KernelCore, entity_id: str) -> dict[str, Any]:
    return dict(core.world.entity_map[entity_id].attributes)


def test_o_dev_levanta_a_mao_no_pedido_que_esta_fazendo() -> None:
    core = _doing()
    facts = _raise(core, options=["um por dia", " um  só "], fallback="Faço um por dia.")
    (raised,) = _only(facts, "office.hand.raised")
    assert raised == {
        "hand_id": "mao-001",
        "number": 1,
        "avatar_id": "tiago",
        "ticket_id": "pedido-001",
        "ticket_number": 1,
        "question": QUESTION,
        "options": ["um por dia", "um só"],  # numa linha, sem os espaços de sobra
        "fallback": "Faço um por dia.",
    }
    hand = _attrs(core, "mao-001")
    assert hand["estado"] == "aberta"
    assert hand["opcoes"] == "um por dia\num só"
    ticket = _attrs(core, "pedido-001")
    assert ticket["mao"] == "mao-001"
    assert ticket["estado"] == "fazendo"  # o pedido continua com o dev (o adendo de 5/dez)
    # A contagem do vencimento é oculta: não sai nos fatos.
    assert "restam" not in hand
    assert core.world.entity_map["mao-001"].hidden["restam"] == 240


def test_com_a_mao_levantada_o_dev_nao_trabalha_nem_entrega() -> None:
    core = _doing()
    _raise(core)
    assert _rejected(_act(core, "tiago", "work", {"seconds": 60}, DEV))["reason"] == "hand_open"
    assert _rejected(_act(core, "tiago", "deliver", {}, DEV))["reason"] == "hand_open"
    _answer(core, text="Um por dia.")
    facts = _act(core, "tiago", "work", {"seconds": 60}, DEV)
    assert not _only(facts, "action.rejected")


def test_uma_mao_aberta_por_dev() -> None:
    core = _doing()
    _raise(core)
    assert _rejected(_raise(core))["reason"] == "hand_open"


def test_sem_pedido_em_andamento_nao_ha_mao() -> None:
    core = _doing()
    facts = _act(core, "kenji", "raise_hand", {"question": QUESTION}, DEV)
    assert _rejected(facts)["reason"] == "no_ticket"


def test_o_gerente_nao_levanta_a_mao() -> None:
    core = _doing()
    facts = _act(core, "gerente", "raise_hand", {"question": QUESTION}, HUMAN["id"])
    assert _rejected(facts)["reason"] == "not_permitted"  # a ficha (o M34, ADR-0105)


def test_a_pergunta_e_as_opcoes_cabem_nos_limites() -> None:
    core = _doing()
    for wrong in (
        {"options": ["só uma"]},
        {"options": ["a", "b", "c", "d", "e"]},
        {"options": ["x" * 61, "y"]},
        {"options": ["igual", "igual"]},
        {"options": "um, outro"},
        {"question": " "},
        {"question": "x" * 1001},
        {"fallback": "x" * 1001},
    ):
        assert _rejected(_raise(core, **wrong))["reason"] == "invalid_params", wrong
    assert not _only(core.drain(), "office.hand.raised")


def test_o_gerente_responde_por_um_botao_e_o_pedido_volta_ao_dev() -> None:
    core = _doing()
    _raise(core, options=["um por dia", "um só"])
    (answered,) = _only(_answer(core, option=2), "office.hand.answered")
    assert answered == {
        "hand_id": "mao-001",
        "number": 1,
        "avatar_id": "tiago",
        "ticket_id": "pedido-001",
        "ticket_number": 1,
        "by": "gerente",
        "channel": "screen",
        "answer": "um só",
        "option": 2,
        "controller": HUMAN,
    }
    hand = _attrs(core, "mao-001")
    assert (hand["estado"], hand["resposta"], hand["opcao"], hand["por"]) == (
        "respondida",
        "um só",
        2,
        "gerente",
    )
    assert _attrs(core, "pedido-001")["mao"] is None
    # Respondida, não se responde de novo.
    assert _rejected(_answer(core, text="Outro."))["reason"] == "wrong_state"


def test_o_gerente_responde_em_texto_ou_com_um_comentario_no_botao() -> None:
    core = _doing()
    _raise(core)
    assert _rejected(_answer(core, option=1))["reason"] == "invalid_params"  # sem opções
    assert _rejected(_answer(core))["reason"] == "invalid_params"  # sem nada
    (answered,) = _only(_answer(core, text="Um só."), "office.hand.answered")
    assert answered["answer"] == "Um só."
    assert "option" not in answered
    _act(core, "tiago", "raise_hand", {"question": QUESTION, "options": ["sim", "não"]}, DEV)
    facts = _act(
        core,
        "gerente",
        "answer_hand",
        {"target": "mao-002", "option": 1, "text": "mas com o dia no nome"},
        HUMAN["id"],
    )
    (answered,) = _only(facts, "office.hand.answered")
    assert (answered["answer"], answered["option"]) == ("sim: mas com o dia no nome", 1)


def test_as_cotas_de_mao_por_hora() -> None:
    core = _doing()
    for n in (1, 2, 3):
        _raise(core)
        target = f"mao-{n:03d}"
        _act(core, "gerente", "answer_hand", {"target": target, "text": "Ok."}, HUMAN["id"])
    facts = _raise(core)
    rejected = _rejected(facts)
    assert rejected["reason"] == "quota"
    assert "anote no pedido e siga" in rejected["detail"]
    # A trava atingida fica registrada (o passo 6 do M29), logo depois da recusa e pela mesma causa.
    (record,) = [f for f in facts if f.type == "campsverso.office.limit.reached.v1"]
    (refusal,) = [f for f in facts if f.type == "campsverso.action.rejected.v1"]
    assert dict(record.data) == {
        "limit": "mao_por_hora",
        "who": "tiago",
        "outcome": "recusou",
        "threshold": 3,
        "value": 3,
        "about": "pedido-001",
    }
    assert record.seq == refusal.seq + 1
    assert record.caused_by == refusal.caused_by
    assert CONTRACT_TYPES[record.type].visibility == "observer"


def test_a_mao_vence_depois_de_quatro_horas_do_dev_na_sala() -> None:
    core = _doing()
    _raise(core, fallback="Faço um por dia.")
    core.advance(core.world.ticks_until("12:30"), jump=True)
    assert not _only(core.drain(), "office.hand.expired")
    # A hora do almoço não conta: a mão levantada às 09:00 vence às 14:00, e não às 13:00.
    core.advance(core.world.ticks_until("13:58"), jump=True)
    assert not _only(core.drain(), "office.hand.expired")
    core.advance(core.world.ticks_until("14:02"), jump=True)
    (expired,) = _only(core.drain(), "office.hand.expired")
    assert expired == {
        "hand_id": "mao-001",
        "number": 1,
        "avatar_id": "tiago",
        "ticket_id": "pedido-001",
        "ticket_number": 1,
        "outcome": "fallback",
    }
    assert _attrs(core, "mao-001")["estado"] == "vencida"
    assert _attrs(core, "pedido-001")["mao"] is None
    assert _rejected(_answer(core, text="Tarde."))["reason"] == "wrong_state"


def test_sem_o_se_ninguem_responder_o_dev_larga_o_pedido() -> None:
    core = _doing()
    _raise(core)
    core.advance(core.world.ticks_until("14:02"), jump=True)
    (expired,) = _only(core.drain(), "office.hand.expired")
    assert expired["outcome"] == "dropped"


def test_os_fatos_da_mao_cabem_no_contrato() -> None:
    from campsverso_adapters import ContractValidator

    core = _doing()
    facts = _raise(core, options=["a", "b"], fallback="Sigo.")
    facts += _act(core, "gerente", "phone_hand", {"target": "mao-001"}, HUMAN["id"])
    facts += _answer(core, option=1, text="com cuidado")
    _raise(core)
    core.advance(core.world.ticks_until("14:02"), jump=True)
    facts += core.drain()
    validator = ContractValidator()
    hands = [f for f in facts if ".hand." in f.type]
    assert {f.type.split(".")[3] for f in hands} == {"raised", "phoned", "answered", "expired"}
    for n, fact in enumerate(hands):
        kind = fact.type.removeprefix("campsverso.office.")
        envelope = {
            "specversion": "1.0",
            "id": f"01a12d2b-6c90-7a00-8b16-1a2b3c4d5e{n:02d}",
            "source": "/kernel/office-teste",
            "type": fact.type,
            "time": "2026-11-16T12:00:00Z",
            "datacontenttype": "application/json",
            "dataschema": f"contracts://events/office/{kind}",
            "worldid": "office-teste",
            "cartridge": "office_campsverso",
            "tick": core.tick,
            "simtime": "2026-11-16T09:00:00-03:00",
            "seq": n + 1,
            "provenance": "simulated",
            "visibility": "world",
            "data": dict(fact.data),
        }
        assert list(validator.validate(envelope)) == [], fact.type


# ------------------------------------------- a resposta pelo telefone (o passo 3 do plano)


def test_a_resposta_diz_se_foi_a_mente_do_gerente() -> None:
    """O passo 8: a mente do gerente responde pela tela, e o fato diz que foi ela. O telefone não
    diz quem: é sempre o usuário, em nome do gerente."""
    core = _doing()
    mind = {"type": "llm", "id": "llm/gerente"}
    core.submit(
        {
            "id": "cmd-a-mente",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": mind},
        }
    )
    core.step()
    core.drain()
    _raise(core)
    facts = _act(
        core, "gerente", "answer_hand", {"target": "mao-001", "text": "Um só."}, mind["id"]
    )
    (answered,) = _only(facts, "office.hand.answered")
    assert (answered["answer"], answered["controller"]) == ("Um só.", mind)
    assert _attrs(core, "mao-001")["controlador"] == "llm"  # para o `/estado` contar


ANSWER = "campsverso.cmd.office.hand.answer.v1"


def _phone(core: KernelCore, **data: Any) -> list[Fact]:
    core.submit(
        {
            "id": f"cmd-telefone-{core.tick}-{len(core.drain())}",
            "type": ANSWER,
            "actor": "system/phone",
            "data": {"hand_id": "mao-001", **data},
        }
    )
    return core.drain()


def test_o_toque_no_telefone_responde_em_nome_do_gerente() -> None:
    core = _doing()
    _raise(core, options=["um por dia", "um só"])
    (answered,) = _only(_phone(core, option=2), "office.hand.answered")
    assert (answered["by"], answered["channel"], answered["answer"], answered["option"]) == (
        "gerente",
        "phone",
        "um só",
        2,
    )
    assert "controller" not in answered
    assert _attrs(core, "pedido-001")["mao"] is None
    # A mão respondida (pela tela, ou por outro toque) recusa o toque atrasado, como a tela.
    (rejected,) = _only(_phone(core, option=1), "world.command.rejected")
    assert rejected["reason"] == "wrong_state"


def test_a_resposta_citando_a_pergunta_vale_como_texto() -> None:
    core = _doing()
    _raise(core)
    (answered,) = _only(_phone(core, text="Um só, com a data no nome."), "office.hand.answered")
    assert (answered["answer"], answered["channel"]) == ("Um só, com a data no nome.", "phone")
    assert "option" not in answered


def test_o_telefone_tem_a_mesma_conferencia_da_tela() -> None:
    core = _doing()
    _raise(core, options=["a", "b"])
    for wrong in ({"option": 3}, {}, {"hand_id": "mao-009", "option": 1}):
        (rejected,) = _only(_phone(core, **wrong), "world.command.rejected")
        assert rejected["reason"] == "invalid_params", wrong
    assert _attrs(core, "mao-001")["estado"] == "aberta"
    assert not _only(core.drain(), "office.hand.answered")


# ---------------------------------------------------------- o gerente liga (o passo 4 do plano)

TELEPHONIST = "script/gerente-telefonista"


def _release(core: KernelCore) -> None:
    """O humano devolve o gerente: sem ninguém nele, é o telefonista, e ele fica na sala."""
    core.submit(
        {
            "id": f"cmd-devolver-{core.tick}",
            "type": "campsverso.cmd.avatar.release.v1",
            "actor": HUMAN["id"],  # quem está no assento solta (o M33)
            "data": {"avatar_id": "gerente"},
        }
    )
    core.drain()


def test_o_telefonista_liga_uma_vez_com_a_pergunta_inteira() -> None:
    core = _doing()
    _raise(core, options=["um por dia", "um só"], fallback="Faço um por dia.")
    _release(core)
    assert core.world.avatar_map["gerente"].present
    facts = _act(core, "gerente", "phone_hand", {"target": "mao-001"}, TELEPHONIST)
    (phoned,) = _only(facts, "office.hand.phoned")
    assert phoned == {
        "hand_id": "mao-001",
        "number": 1,
        "avatar_id": "tiago",
        "ticket_id": "pedido-001",
        "ticket_number": 1,
        "by": "gerente",
        "question": QUESTION,
        "options": ["um por dia", "um só"],
        "fallback": "Faço um por dia.",
    }
    assert _attrs(core, "mao-001")["ligada"] == "gerente"
    again = _rejected(_act(core, "gerente", "phone_hand", {"target": "mao-001"}, TELEPHONIST))
    assert (again["reason"], again["detail"]) == (
        "wrong_state",
        "a mão do pedido 1 já foi ao telefone",
    )
    # A ligação não responde: a mão segue aberta, e o dev, esperando.
    assert _attrs(core, "mao-001")["estado"] == "aberta"


def test_a_mao_respondida_nao_vai_ao_telefone_e_o_dev_nao_liga() -> None:
    core = _doing()
    _raise(core)
    assert _rejected(_act(core, "tiago", "phone_hand", {"target": "mao-001"}, DEV))["reason"] == (
        "not_permitted"
    )
    _answer(core, text="Um só.")
    _release(core)
    late = _rejected(_act(core, "gerente", "phone_hand", {"target": "mao-001"}, TELEPHONIST))
    assert late["reason"] == "wrong_state"
    assert not _only(core.drain(), "office.hand.phoned")


# ---------------------------------------------------------------- o recado (o passo 5 do plano)

NOTE = "campsverso.cmd.office.phone.note.v1"


def test_o_recado_do_telefone_vira_um_fato_que_nenhuma_mente_ve() -> None:
    core = _doing()
    core.submit(
        {
            "id": f"cmd-recado-{core.tick}",
            "type": NOTE,
            "actor": "system/phone",
            "data": {"text": "  Amanhã eu olho o PR.  "},
        }
    )
    facts = core.drain()
    (noted,) = _only(facts, "office.phone.noted")
    assert noted == {"by": "gerente", "text": "Amanhã eu olho o PR."}
    (fact,) = [f for f in facts if f.type == "campsverso.office.phone.noted.v1"]
    assert CONTRACT_TYPES[fact.type].visibility == "observer"
    core.submit(
        {
            "id": f"cmd-recado-vazio-{core.tick}",
            "type": NOTE,
            "actor": "system/phone",
            "data": {"text": "   "},
        }
    )
    (rejected,) = _only(core.drain(), "world.command.rejected")
    assert rejected["reason"] == "invalid_params"


def test_o_registro_de_uma_recusa_so_pode_ser_observer() -> None:
    """A recusa não muda o mundo (o passo 6 do M29): o kernel não publica um registro `world`."""
    core = _doing()
    with pytest.raises(WorldRuleError, match="só pode ser observer"):
        core.world.record("campsverso.office.hand.expired.v1", {"hand_id": "mao-001"})
    with pytest.raises(WorldRuleError, match="domínio"):
        core.world.record("campsverso.ops.minds.switched.v1", {"on": True, "reason": "x"})


def test_a_ficha_troca_as_cotas_do_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    """O M34 (ADR-0105): os limites da ficha valem por cima do padrão do gênero, só para a pessoa
    dela. Com uma mão por hora na ficha do Tiago, a segunda é recusada."""
    own: DataFichaV1 = scenario.ficha_of("tiago").model_copy(
        update={"limits": DataFichaLimitsV1.model_validate({"hands": {"per_hour": 1}})}
    )
    real = scenario.ficha_of

    def ficha_of(avatar_id: str) -> DataFichaV1:
        return own if avatar_id == "tiago" else real(avatar_id)

    monkeypatch.setattr(scenario, "ficha_of", ficha_of)
    world = build_world("office_campsverso")
    assert world.data["office"]["limits"] == {"tiago": {"hands": {"per_hour": 1}}}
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
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    ticket = {"title": "Recados", "description": "O robô.", "acceptance": "Passa.", "size": "G"}
    _act(core, "gerente", "write_ticket", ticket, HUMAN["id"])
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": DESK}, DEV)
    _raise(core)
    _act(core, "gerente", "answer_hand", {"target": "mao-001", "text": "Ok."}, HUMAN["id"])
    (record,) = _only(_raise(core), "office.limit.reached")
    assert (record["limit"], record["threshold"]) == ("mao_por_hora", 1)
