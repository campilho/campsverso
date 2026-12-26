"""O escritório no kernel (M23, ADR-0078): o expediente, o pedido no quadro e quem pode o quê."""

import json
import re
from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
import yaml

from campsverso_adapters.fichas import locale_of_fichas, read_fichas
from campsverso_adapters.settings import world_fichas
from campsverso_cartridge_api import Position
from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world
from campsverso_office_campsverso_sim.cartridge import robots
from campsverso_office_sim import roles
from campsverso_office_sim.config import bench_slots

SAO_PAULO = timezone(timedelta(hours=-3))
MONDAY = datetime(2026, 11, 16, tzinfo=SAO_PAULO)
HUMAN = {"type": "human", "id": "human/camps-browser"}
DEV = "script/dev"
TICKS_PER_SECOND = 4  # o tick de 250 ms (ADR-0081)
TICKS_PER_HOUR = 3600 * TICKS_PER_SECOND


def _core(start: datetime = MONDAY) -> KernelCore:
    core = KernelCore(
        build_world("office_campsverso"), WorldConfig("office-teste", 1, start), (), "test"
    )
    core.start()
    return core


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    wanted = f"campsverso.{event}" if re.search(r"\.v\d+$", event) else f"campsverso.{event}.v1"
    return [dict(f.data) for f in facts if f.type == wanted]


def _until(core: KernelCore, hhmm: str) -> list[Fact]:
    """Salta até o próximo HH:MM do relógio do mundo e roda esse tick: os fatos do caminho."""
    core.drain()
    core.advance(core.world.ticks_until(hhmm) + 1, jump=True)
    return core.drain()


def _act(
    core: KernelCore, avatar: str, action: str, params: dict[str, Any], controller: str
) -> list[Fact]:
    """Propõe a ação e roda até ela acabar (ou ser recusada)."""
    facts = core.drain()
    core.submit(
        {
            "id": f"cmd-{avatar}-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": controller,
            "data": {"avatar_id": avatar, "action": action, "params": params},
        }
    )
    for _ in range(4 * TICKS_PER_HOUR):
        core.step()
        facts += core.drain()
        if core.world.avatar_map[avatar].action is None:
            break
    return facts


def _manager_in(core: KernelCore) -> None:
    core.submit(
        {
            "id": "cmd-assumir",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": HUMAN},
        }
    )
    core.drain()


def _write(core: KernelCore, title: str = "Busca por nome", size: str = "P") -> list[Fact]:
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    params = {
        "title": title,
        "description": "Achar um arquivo.",
        "acceptance": "Acha o CLAUDE.md.",
        "size": size,
    }
    return _act(core, "gerente", "write_ticket", params, HUMAN["id"])


# ------------------------------------------------------------------ o expediente


def test_o_dia_util_do_dev_e_do_vigia() -> None:
    core = _core()
    assert core.world.avatar_map["vigia"].present  # meia-noite de segunda: o plantão
    assert not core.world.avatar_map["tiago"].present
    facts = _until(core, "09:00")
    # Os três devs do elenco (ADR-0093, ADR-0096) entram pela porta no expediente, e o gerente sem
    # ninguém nele, o telefonista do M29, entra com eles.
    door = {"x": 9, "y": 15}
    assert _only(facts, "avatar.entered") == [
        {"avatar_id": "gerente", "position": door, "reason": "telefone"},
        *(
            {"avatar_id": dev, "position": door, "reason": "expediente"}
            for dev in ("kenji", "livia", "tiago")
        ),
    ]
    assert _only(facts, "avatar.left")[0]["avatar_id"] == "vigia"
    assert not _only(_until(core, "12:00"), "avatar.left")  # o almoço é na copa (ADR-0080)
    assert core.world.avatar_map["tiago"].present
    assert not core.world.avatar_map["vigia"].present  # o vigia não vem no almoço
    facts = _until(core, "18:00")
    left = _only(facts, "avatar.left")
    assert [d["avatar_id"] for d in left] == ["gerente", "kenji", "livia", "tiago"]
    assert left[0]["reason"] == "telefone"
    assert left[3] == {"avatar_id": "tiago", "reason": "expediente", "position": door}
    assert _only(facts, "avatar.entered")[0]["avatar_id"] == "vigia"


def test_o_humano_assume_o_telefonista_e_ao_devolver_o_gerente_fica() -> None:
    """O M29: no expediente, o gerente já está na sala; o humano o assume sem entrar pela porta e,
    ao devolvê-lo, o gerente não sai: o telefonista volta a ele."""
    core = _core()
    _until(core, "10:00")
    gerente = core.world.avatar_map["gerente"]
    assert gerente.present
    assert not core.world.possessed("gerente")
    _manager_in(core)
    assert core.world.possessed("gerente")
    core.submit(
        {
            "id": "cmd-devolver",
            "type": "campsverso.cmd.avatar.release.v1",
            "actor": HUMAN["id"],  # quem está no assento solta (o M33)
            "data": {"avatar_id": "gerente"},
        }
    )
    facts = core.drain() + _until(core, "10:05")
    assert not _only(facts, "avatar.left")
    assert not _only(facts, "avatar.entered")
    assert gerente.present
    assert gerente.controller.id == "script/gerente-telefonista"


@pytest.mark.parametrize(
    "day", [datetime(2026, 11, 21, tzinfo=SAO_PAULO), datetime(2026, 11, 20, tzinfo=SAO_PAULO)]
)
def test_no_fim_de_semana_e_no_feriado_o_dev_nao_vem(day: datetime) -> None:
    """Um sábado, e a sexta-feira da Consciência Negra."""
    core = _core(day)
    _until(core, "10:00")
    assert not core.world.avatar_map["tiago"].present
    assert core.world.avatar_map["vigia"].present


# ------------------------------------------------------------------ o pedido


def test_o_gerente_escreve_o_pedido_no_quadro() -> None:
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    facts = _write(core)
    (created,) = _only(facts, "office.ticket.created")
    assert created == {
        "ticket_id": "pedido-001",
        "number": 1,
        "title": "Busca por nome",
        "description": "Achar um arquivo.",
        "acceptance": "Acha o CLAUDE.md.",
        "size": "P",
        "author": "gerente",
    }
    ticket = core.world.entity_map["pedido-001"]
    assert ticket.container_id == "quadro"
    assert ticket.attributes["estado"] == "a_fazer"
    # Sem escolha na prancheta, o pedido é o de antes do M26: o padrão do mundo programa.
    assert "maos" not in ticket.attributes
    assert "modelo" not in ticket.attributes


def test_o_pedido_leva_o_produto_e_os_parametros() -> None:
    """ADR-0109: o gênero confere a forma; que produtos existem é regra do cenário que os tem."""
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    given = {"praca": "Vila Exemplo", "cnae": "1091-1/02", "concorrentes": 5, "com_fontes": True}
    wanted = {"title": "x", "product": "mercado_por_cnae", "parameters": given}
    facts = _act(core, "gerente", "write_ticket", wanted, HUMAN["id"])
    (created,) = _only(facts, "office.ticket.created")
    assert (created["product"], created["parameters"]) == ("mercado_por_cnae", given)
    attributes = core.world.entity_map["pedido-001"].attributes
    assert attributes["produto"] == "mercado_por_cnae"
    # Um atributo é um valor simples: os parâmetros são um JSON, com as chaves em ordem.
    assert attributes["parametros"] == json.dumps(given, ensure_ascii=False, sort_keys=True)
    # Sem o produto, o pedido é em texto livre, como antes.
    free: dict[str, Any] = {"title": "x", "product": "", "parameters": {}}
    facts = _act(core, "gerente", "write_ticket", free, HUMAN["id"])
    assert {"product", "parameters"}.isdisjoint(_only(facts, "office.ticket.created")[0])
    alone = _act(core, "gerente", "write_ticket", {"title": "x", "product": "p"}, HUMAN["id"])
    assert "parameters" not in _only(alone, "office.ticket.created")[0]
    for wrong in (
        {"parameters": {"cnae": "1"}},  # os parâmetros vêm com o produto
        {"product": "Mercado por CNAE"},
        {"product": 3},
        {"product": "p", "parameters": ["cnae"]},
        {"product": "p", "parameters": {"CNAE": "1"}},
        {"product": "p", "parameters": {"cnae": None}},
        {"product": "p", "parameters": {"cnae": {"a": 1}}},
        {"product": "p", "parameters": {"cnae": float("nan")}},
        {"product": "p", "parameters": {"cnae": "1" * 201}},
        {"product": "p", "parameters": {f"c{n}": n for n in range(13)}},
    ):
        refused = _act(core, "gerente", "write_ticket", {"title": "x", **wrong}, HUMAN["id"])
        assert _only(refused, "action.rejected")[0]["reason"] == "invalid_params", wrong


def test_a_prancheta_escolhe_quem_programa_e_o_modelo() -> None:
    """ADR-0089 e ADR-0093, decisão 18: o sistema do pedido, o harness com um modelo da língua
    dele, entre os que o cartucho oferece."""
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    chosen = {"title": "Conector do Codex", "harness": "claude_code", "model": "claude-sonnet-5-5"}
    facts = _act(core, "gerente", "write_ticket", chosen, HUMAN["id"])
    (created,) = _only(facts, "office.ticket.created")
    assert (created["harness"], created["model"]) == ("claude_code", "claude-sonnet-5-5")
    attributes = core.world.entity_map["pedido-001"].attributes
    assert (attributes["maos"], attributes["modelo"]) == ("claude_code", "claude-sonnet-5-5")
    # O harness sem o modelo leva o padrão dele, o primeiro da lista.
    codex = _act(core, "gerente", "write_ticket", {"title": "x", "harness": "codex"}, HUMAN["id"])
    assert _only(codex, "office.ticket.created")[0]["model"] == "gpt-6.2-astra"
    # O Antigravity, o da Lívia (ADR-0096), com o Gemini 4 Neon.
    gemini = {"title": "x", "harness": "antigravity"}
    agy = _act(core, "gerente", "write_ticket", gemini, HUMAN["id"])
    assert _only(agy, "office.ticket.created")[0]["model"] == "gemini-4-neon"
    # Vazio é o padrão do dev; o que o cartucho não oferece, o kernel recusa.
    empty = _act(core, "gerente", "write_ticket", {"title": "x", "harness": ""}, HUMAN["id"])
    assert "harness" not in _only(empty, "office.ticket.created")[0]
    assert "model" not in _only(empty, "office.ticket.created")[0]
    for wrong in (
        {"harness": "antigravity", "model": "gpt-6.2-astra"},  # o Antigravity fala só o Gemini
        {"harness": "cursor"},  # o que o cartucho não oferece
        {"harness": "codex", "model": "claude-opus-5-5"},  # o par não fecha
        {"model": "claude-opus-5-5"},  # o modelo vem com o harness
        {"harness": "claude_code", "model": "gpt-qualquer"},
        {"harness": 3},
        {"profile": "pensar"},  # o perfil é um dos dois da ficha (o M38)
    ):
        refused = _act(core, "gerente", "write_ticket", {"title": "x", **wrong}, HUMAN["id"])
        assert _only(refused, "action.rejected")[0]["reason"] == "invalid_params"
    # O perfil das mãos (o M38, ADR-0110): o de planejar, escolhido na prancheta.
    up = {"title": "x", "profile": "planejar"}
    planned = _act(core, "gerente", "write_ticket", up, HUMAN["id"])
    (created,) = _only(planned, "office.ticket.created")
    assert created["profile"] == "planejar"
    assert core.world.entity_map[created["ticket_id"]].attributes["perfil"] == "planejar"
    assert "profile" not in _only(empty, "office.ticket.created")[0]


def test_a_tela_mostra_as_escolhas_que_o_cartucho_oferece() -> None:
    """As escolhas da prancheta no locale do gênero são as do office.yaml, na mesma ordem: os
    harnesses, os modelos de cada um e todos os modelos, para os nomes."""
    office = Path(__file__).parents[3] / "office"
    config = yaml.safe_load(
        (office / "sim/src/campsverso_office_sim/data/office.yaml").read_text(encoding="utf-8")
    )
    locale = json.loads((office / "locale/pt-BR.json").read_text(encoding="utf-8"))
    systems: dict[str, list[str]] = config["ticket"]["systems"]
    assert list(locale["choices"]["hands"]) == list(systems)
    for harness, models in systems.items():
        assert list(locale["choices"][f"models.{harness}"]) == models
    every = list(dict.fromkeys(m for models in systems.values() for m in models))
    assert list(locale["choices"]["models"]) == every


def test_o_para_quem_da_tela_e_o_elenco_dos_devs() -> None:
    """ADR-0093, decisão 8: o "para quem" da prancheta são os devs do elenco, na mesma ordem e com
    os mesmos nomes. Desde o M34 (ADR-0105), os nomes e a ordem vêm das fichas, e o gateway os põe
    na tradução do cenário."""
    scenario = Path(__file__).parents[2]
    data = scenario / "sim/src/campsverso_office_campsverso_sim/data/escritorio.yaml"
    cast = yaml.safe_load(data.read_text(encoding="utf-8"))["cast"]
    fichas = read_fichas(scenario / "fichas")
    assert [m["id"] for m in cast] == list(fichas)  # o elenco na ordem das fichas
    # O "para quem" de cada mundo tem só os devs dele (o M38, ADR-0110).
    five = world_fichas(fichas, ("tiago", "kenji", "livia"), {})
    locale = locale_of_fichas({}, five)
    assert locale["choices"]["assignee"] == {"tiago": "Tiago", "kenji": "Kenji", "livia": "Lívia"}
    assert list(locale["choices"]["assignee"]) == ["tiago", "kenji", "livia"]
    # O artigo de cada nome (ADR-0096): o da ficha, nas falas do kernel e na tela.
    assert locale["articles"] == {"livia": "a"}
    six = locale_of_fichas({}, world_fichas(fichas, ("tiago", "rafael", "livia", "mei"), {}))
    assert list(six["choices"]["assignee"]) == ["tiago", "rafael", "livia", "mei"]
    assert six["articles"] == {"livia": "a", "mei": "a"}


def test_cada_papel_faz_o_que_e_dele_e_perto_do_lugar_certo() -> None:
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    # Da porta, longe do quadro.
    far = _act(core, "gerente", "write_ticket", {"title": "x"}, HUMAN["id"])
    assert _only(far, "action.rejected")[0]["reason"] == "not_adjacent"
    _write(core)
    # Quem pode o quê está na tabela dos papéis, e o kernel confere pela ficha (o M34, ADR-0105).
    taken = _act(core, "gerente", "take_ticket", {}, HUMAN["id"])
    assert _only(taken, "action.rejected")[0]["reason"] == "not_permitted"
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    wrote = _act(core, "tiago", "write_ticket", {"title": "x"}, DEV)
    (rejected,) = _only(wrote, "action.rejected")
    assert (rejected["reason"], rejected["detail"]) == (
        "not_permitted",
        "a ficha de tiago não dá write_ticket ao controlador script",
    )


def test_nenhum_humano_assume_o_dev() -> None:
    core = _core()
    core.submit(
        {
            "id": "cmd-dev",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "tiago", "controller": HUMAN},
        }
    )
    assert _only(core.drain(), "world.command.rejected")[0]["reason"] == "controller_not_allowed"


def test_pegar_trabalhar_parar_para_o_almoco_na_copa_e_entregar() -> None:
    core = _core()
    _until(core, "11:40")
    _manager_in(core)
    _write(core, size="P")  # 15 minutos de trabalho
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    before = core.tick
    (taken,) = _only(_act(core, "tiago", "take_ticket", {}, DEV), "office.ticket.taken")
    began = core.world.entity_map["pedido-001"].attributes["fazendo_desde"]
    assert isinstance(began, int)
    assert before <= began <= core.tick  # a ficha diz "começou há 26 min" (a tela 6)
    assert taken["number"] == 1
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)  # a cadeira, junto da mesa
    core.submit(
        {
            "id": "cmd-work",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": DEV,
            "data": {"avatar_id": "tiago", "action": "work", "params": {}},
        }
    )
    for _ in range(5 * 60 * TICKS_PER_SECOND):  # cinco minutos de trabalho
        core.step()
    _act(core, "tiago", "move", {"near": "mesa-copa-1"}, DEV)  # para: o trabalho fica guardado
    worked = core.world.entity_map["pedido-001"].attributes["trabalho"]
    assert isinstance(worked, int)
    assert 0 < worked < 900
    _until(core, "12:00")
    (lunch,) = _only(_act(core, "tiago", "lunch", {}, DEV), "action.accepted")
    assert lunch["duration_ticks"] == TICKS_PER_HOUR - 5 * 60 * TICKS_PER_SECOND  # até 12:55
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    early = _act(core, "tiago", "deliver", {}, DEV)
    assert _only(early, "action.rejected")[0]["reason"] == "not_done"
    (rest,) = _only(_act(core, "tiago", "work", {}, DEV), "action.accepted")
    assert rest["duration_ticks"] == (900 - worked) * TICKS_PER_SECOND  # só o que faltava
    (delivered,) = _only(_act(core, "tiago", "deliver", {}, DEV), "office.ticket.delivered")
    assert delivered["worked_seconds"] == 900


def test_as_pausas_da_rotina_ao_lado_de_cada_coisa() -> None:
    """ADR-0080: ilustrativas, de qualquer um, ao lado da coisa; o almoço só na hora dele."""
    core = _core()
    _until(core, "09:00")
    far = _act(core, "tiago", "coffee", {}, DEV)
    assert _only(far, "action.rejected")[0]["reason"] == "not_adjacent"
    for thing, action, seconds in (
        ("bebedouro", "drink", 30),
        ("maquina-cafe", "coffee", 120),
        ("geladeira", "fridge", 15),
        ("micro-ondas", "microwave", 90),
        ("lixeira", "trash", 5),
        ("porta-banheiro", "restroom", 240),
    ):
        _act(core, "tiago", "move", {"near": thing}, DEV)
        facts = _act(core, "tiago", action, {}, DEV)
        (accepted,) = _only(facts, "action.accepted")
        assert accepted["duration_ticks"] == seconds * TICKS_PER_SECOND
        assert _only(facts, "action.completed")
    _act(core, "tiago", "move", {"near": "mesa-copa-1"}, DEV)
    early = _act(core, "tiago", "lunch", {}, DEV)
    assert _only(early, "action.rejected")[0]["reason"] == "invalid_params"  # fora da hora


def test_o_banheiro_fica_fora_da_sala() -> None:
    """ADR-0082: as portas do banheiro dão para o corredor. Da mesa, o dev sai pela porta da sala,
    vai pelo corredor até a porta do banheiro e volta pelo mesmo caminho."""
    core = _core()
    _until(core, "09:00")
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    facts = _act(core, "tiago", "move", {"near": "porta-banheiro"}, DEV)
    (moved,) = _only(facts, "world.entity.moved")
    corners = [(p["x"], p["y"]) for p in moved["waypoints"]]
    assert (9, 13) in corners or any(y >= 14 for _, y in corners)  # pela porta, pelo corredor
    here = core.world.position_of("tiago")
    assert here is not None
    assert here.y == 14  # no corredor, diante da porta do banheiro
    assert _only(_act(core, "tiago", "restroom", {}, DEV), "action.completed")


def test_o_trabalho_em_blocos_soma_cada_bloco() -> None:
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _write(core, size="P")
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    for done in (60, 120, 180):
        _act(core, "tiago", "work", {"seconds": 60}, DEV)
        assert core.world.entity_map["pedido-001"].attributes["trabalho"] == done


def test_um_titulo_longo_cabe_no_nome_da_ficha() -> None:
    """O título vai até 80 caracteres, e o nome da entidade no contrato, até 64: o nome sai
    abreviado, e o título inteiro fica no atributo (o kernel parava com o evento inválido)."""
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    title = "Um relatório da semana no quadro com os pedidos aceitos, devolvidos e o tempo"
    assert 64 < len(title) <= 80
    facts = _write(core, title=title)
    (spawned,) = _only(facts, "world.entity.spawned")
    assert len(spawned["display_name"]) <= 64
    assert spawned["display_name"].endswith("…")
    assert core.world.entity_map["pedido-001"].attributes["titulo"] == title
    assert _only(facts, "office.ticket.created")[0]["title"] == title


def test_o_gerente_aceita_ou_devolve_com_o_comentario() -> None:
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _write(core, size="P")
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    _act(core, "tiago", "work", {}, DEV)
    _act(core, "tiago", "deliver", {}, DEV)
    empty = _act(
        core, "gerente", "return_ticket", {"target": "pedido-001", "comment": " "}, HUMAN["id"]
    )
    assert _only(empty, "action.rejected")[0]["reason"] == "invalid_params"
    # A devolução maior (ADR-0092): até 1.000 caracteres, o mesmo da descrição; acima, recusa.
    too_long = {"target": "pedido-001", "comment": "x" * 1001}
    long = _act(core, "gerente", "return_ticket", too_long, HUMAN["id"])
    assert _only(long, "action.rejected")[0]["reason"] == "invalid_params"
    comment = "Falta achar sem diferenciar maiúsculas. " * 20
    comment = comment[:1000].strip()
    returned = _act(
        core, "gerente", "return_ticket", {"target": "pedido-001", "comment": comment}, HUMAN["id"]
    )
    assert _only(returned, "office.ticket.returned.v2")[0]["comment"] == comment
    assert _only(returned, "office.ticket.returned.v1") == []
    attributes = core.world.entity_map["pedido-001"].attributes
    assert (attributes["estado"], attributes["dono"], attributes["trabalho"]) == (
        "a_fazer",
        None,
        0,
    )
    again = _act(core, "gerente", "accept_ticket", {"target": "pedido-001"}, HUMAN["id"])
    rejected = _only(again, "action.rejected")[0]
    assert (rejected["reason"], rejected["detail"]) == (
        "wrong_state",
        "o pedido 1 ainda não foi entregue",
    )


def test_a_devolucao_pode_trocar_quem_programa_a_volta() -> None:
    """ADR-0093, decisão 12: o gerente devolve e escolhe outro sistema, como um par que o kernel
    confere; sem escolha, fica o de antes."""
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _write(core, size="P")
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    _act(core, "tiago", "work", {}, DEV)
    _act(core, "tiago", "deliver", {}, DEV)
    wrong = {"target": "pedido-001", "comment": "De novo.", "harness": "codex", "model": "x"}
    refused = _act(core, "gerente", "return_ticket", wrong, HUMAN["id"])
    assert _only(refused, "action.rejected")[0]["reason"] == "invalid_params"
    swap = {"target": "pedido-001", "comment": "Tente pelo Codex.", "harness": "codex"}
    facts = _act(core, "gerente", "return_ticket", swap, HUMAN["id"])
    (returned,) = _only(facts, "office.ticket.returned.v2")
    assert (returned["harness"], returned["model"]) == ("codex", "gpt-6.2-astra")
    attributes = core.world.entity_map["pedido-001"].attributes
    assert (attributes["maos"], attributes["modelo"]) == ("codex", "gpt-6.2-astra")
    assert attributes.get("perfil") is None
    # A volta no perfil de planejar (o M38, ADR-0110); um perfil que a ficha não tem, não.
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    _act(core, "tiago", "work", {}, DEV)
    _act(core, "tiago", "deliver", {}, DEV)
    odd = {"target": "pedido-001", "comment": "De novo.", "profile": "pensar"}
    refused = _act(core, "gerente", "return_ticket", odd, HUMAN["id"])
    assert _only(refused, "action.rejected")[0]["reason"] == "invalid_params"
    up = {"target": "pedido-001", "comment": "Pense antes.", "profile": "planejar"}
    (returned,) = _only(
        _act(core, "gerente", "return_ticket", up, HUMAN["id"]), "office.ticket.returned.v2"
    )
    assert returned["profile"] == "planejar"
    assert core.world.entity_map["pedido-001"].attributes["perfil"] == "planejar"


def test_o_pedido_para_um_dev_e_o_para_todos() -> None:
    """ADR-0093, decisão 8: o "para quem" é um dev do elenco; o "para todos" cria uma ficha por
    dev, ligadas pelo grupo; os dois juntos, não."""
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    mine = _act(core, "gerente", "write_ticket", {"title": "a", "assignee": "tiago"}, HUMAN["id"])
    assert _only(mine, "office.ticket.created")[0]["assignee"] == "tiago"
    assert core.world.entity_map["pedido-001"].attributes["para"] == "tiago"
    for wrong in (
        {"assignee": "gerente"},  # o gerente não é dev
        {"assignee": "ninguem"},
        {"assignee": "tiago", "everyone": True},
        {"everyone": "sim"},
    ):
        refused = _act(core, "gerente", "write_ticket", {"title": "x", **wrong}, HUMAN["id"])
        assert _only(refused, "action.rejected")[0]["reason"] == "invalid_params"
    everyone = _act(core, "gerente", "write_ticket", {"title": "b", "everyone": True}, HUMAN["id"])
    created = _only(everyone, "office.ticket.created")
    assert [(c["ticket_id"], c["assignee"], c["group"]) for c in created] == [
        ("pedido-002", "kenji", "grupo-002"),
        ("pedido-003", "livia", "grupo-002"),
        ("pedido-004", "tiago", "grupo-002"),
    ]
    assert {c["title"] for c in created} == {"b"}
    # O dev pega o dele e o de ninguém, nunca o do outro.
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    other = _act(core, "tiago", "take_ticket", {"target": "pedido-002"}, DEV)
    rejected = _only(other, "action.rejected")[0]
    assert (rejected["reason"], rejected["detail"]) == ("not_allowed", "o pedido 2 é do Kenji")
    other = _act(core, "tiago", "take_ticket", {"target": "pedido-003"}, DEV)
    assert _only(other, "action.rejected")[0]["detail"] == "o pedido 3 é da Lívia"  # o artigo dela
    taken = _act(core, "tiago", "take_ticket", {"target": "pedido-001"}, DEV)
    assert _only(taken, "office.ticket.taken")
    # Sem escolher, cada um pega o mais antigo que pode: o Kenji, o 2.
    _act(core, "kenji", "move", {"near": "quadro"}, DEV)
    kenji = _act(core, "kenji", "take_ticket", {}, DEV)
    assert _only(kenji, "office.ticket.taken")[0]["ticket_id"] == "pedido-002"
    # A Lívia (ADR-0096), o 3; o do Tiago não é dela.
    _act(core, "livia", "move", {"near": "quadro"}, DEV)
    other = _act(core, "livia", "take_ticket", {"target": "pedido-004"}, DEV)
    assert _only(other, "action.rejected")[0]["detail"] == "o pedido 4 é do Tiago"
    livia = _act(core, "livia", "take_ticket", {}, DEV)
    assert _only(livia, "office.ticket.taken")[0]["ticket_id"] == "pedido-003"


def test_aceitar_de_novo_diz_que_ja_foi_aceito() -> None:
    """Dois cliques em aceitar saíam juntos da fila da tela, e o segundo dizia "não foi entregue"
    (achado do usuário em 18/nov)."""
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _write(core, size="P")
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    _act(core, "tiago", "work", {}, DEV)
    _act(core, "tiago", "deliver", {}, DEV)
    accepted = _act(core, "gerente", "accept_ticket", {"target": "pedido-001"}, HUMAN["id"])
    assert _only(accepted, "office.ticket.accepted")
    again = _act(core, "gerente", "accept_ticket", {"target": "pedido-001"}, HUMAN["id"])
    rejected = _only(again, "action.rejected")[0]
    assert (rejected["reason"], rejected["detail"]) == ("wrong_state", "o pedido 1 já foi aceito")


def test_um_mundo_que_comeca_fora_de_uma_troca_de_fase_ja_sabe_a_fase() -> None:
    core = _core(datetime(2026, 11, 16, 8, 59, tzinfo=SAO_PAULO))
    phases = _only(core.drain(), "world.clock.phase_changed")
    assert phases == [{"phase": "manha", "day": 1}]


def test_a_sessao_do_escritorio_vai_na_v2_com_o_tick_de_250_ms() -> None:
    """ADR-0081: o tick menor que um segundo vai em milissegundos, no `session.started.v2`, com o
    passo de tela para o teclado da tela; a 1x, o avatar anda um tile por tick."""
    core = KernelCore(
        build_world("office_campsverso"), WorldConfig("office-teste", 1, MONDAY), (), "test"
    )
    core.start()
    (session,) = _only(core.drain(), "world.session.started.v2")
    assert (session["tick_ms"], session["screen_tiles_per_second"]) == (250, 4)
    assert "tick_seconds" not in session
    assert core.scale == 1
    assert core.tiles_per_tick() == 1.0


def test_acima_de_72x_o_andar_do_escritorio_custa_o_de_72x() -> None:
    """O adendo de 5/dez da ADR-0079: a 720x, um tile no passo de tela custava 3 minutos do mundo,
    e o vigia chegava ao primeiro ponto da ronda com ela já acabada. Agora custa os 18 s de 72x."""
    core = KernelCore(
        build_world("office_campsverso"), WorldConfig("office-teste", 1, MONDAY), (), "test"
    )
    core.configure_clock("continuous", 720, False)
    assert core.tiles_per_tick() == pytest.approx(1 / 72)  # um tile a cada 72 ticks, 18 s
    core.configure_clock("continuous", 24, False)
    assert core.tiles_per_tick() == pytest.approx(1 / 24)  # até 72x, o passo de tela de sempre


def test_a_entrega_com_o_patch_da_oficina() -> None:
    """ADR-0080: a entrega leva o resumo do patch; o pedido guarda a referência, para o quadro."""
    core = _core()
    _until(core, "09:00")
    _manager_in(core)
    _write(core, size="P")
    _act(core, "tiago", "move", {"near": "quadro"}, DEV)
    _act(core, "tiago", "take_ticket", {}, DEV)
    _act(core, "tiago", "move", {"target": {"x": 4, "y": 5}}, DEV)
    _act(core, "tiago", "work", {}, DEV)
    patch = {
        "ref": "office-teste/pedido-001/x.patch",
        "base": "a" * 40,
        "files": ["docs/oficina/pedido-001.md"],
        "added": 7,
        "removed": 0,
    }
    facts = _act(core, "tiago", "deliver", {"patch": patch}, DEV)
    (delivered,) = _only(facts, "office.ticket.delivered")
    assert delivered["patch"] == patch
    assert core.world.entity_map["pedido-001"].attributes["patch"] == patch["ref"]


def test_o_sofa_a_marmita_e_o_menu_de_pausas() -> None:
    """ADR-0082: a TV e o videogame no sofá, do tapete logo acima ou abaixo dele; a marmita na mão
    entre a geladeira e o lixo; e o menu das pausas para quem está no escritório."""
    core = KernelCore(
        build_world("office_campsverso"), WorldConfig("office-teste", 1, MONDAY), (), "test"
    )
    core.start()
    (session,) = _only(core.drain(), "world.session.started.v2")
    menu = {a["action"]: a["on"] for a in session["affordances"]}
    assert menu["videogame"] == ["sofa", "tv"]
    assert set(menu) >= {"drink", "coffee", "fridge", "microwave", "lunch", "trash", "restroom"}
    _until(core, "09:00")
    _act(core, "tiago", "move", {"target": {"x": 12, "y": 6}}, DEV)
    far = _act(core, "tiago", "videogame", {}, DEV)
    assert _only(far, "action.rejected")[0]["reason"] == "not_adjacent"
    _act(core, "tiago", "move", {"target": {"x": 16, "y": 6}}, DEV)
    (played,) = _only(_act(core, "tiago", "videogame", {}, DEV), "action.accepted")
    assert played["duration_ticks"] == 15 * 60 * TICKS_PER_SECOND
    _act(core, "tiago", "move", {"near": "geladeira"}, DEV)
    _act(core, "tiago", "fridge", {}, DEV)
    assert core.world.entity_map["tiago"].attributes["carregando"] == "marmita"
    _act(core, "tiago", "move", {"near": "lixeira"}, DEV)
    _act(core, "tiago", "trash", {}, DEV)
    assert core.world.entity_map["tiago"].attributes.get("carregando") is None


# ------------------------------------------------------------------ a bancada (o plano do M24, §4)


def test_a_bancada_fica_no_cubiculo_ao_lado_do_dev_com_o_testador() -> None:
    core = _core()
    bench = core.world.entity_map["bancada"]
    assert (bench.kind, core.world.position_of("bancada")) == ("bench", Position(8, 4))
    assert "cadeira-2" not in core.world.entity_map  # a cadeira do cubículo saiu
    # O primeiro robô, a criação do dev no pedido 1 (18/nov), no primeiro apoio.
    on_bench = [e for e in core.world.entity_map.values() if e.kind == "robot"]
    # O briefing veio depois, no segundo apoio.
    assert {e.entity_id: core.world.position_of(e.entity_id) for e in on_bench} == {
        "robo-testador": Position(7, 4),
        "robo-briefing": Position(8, 4),
        "robo-telefone": Position(9, 4),
    }


SLOTS = bench_slots([("bancada", Position(8, 4))])


def test_os_robos_do_registro_vao_para_os_apoios_da_bancada() -> None:
    entries = [
        {"nome": "testador", "modulo": "tools.robos.testador", "descricao": "Roda os testes."},
        {"nome": "revisor", "modulo": "tools.robos.revisor", "descricao": "Lê o patch."},
    ]
    spawned = robots(entries, SLOTS)
    assert [(r.entity_id, r.position) for r in spawned] == [
        ("robo-testador", Position(7, 4)),
        ("robo-revisor", Position(8, 4)),
    ]
    assert spawned[0].attributes == {
        "nome": "testador",
        "modulo": "tools.robos.testador",
        "descricao": "Roda os testes.",
    }
    assert not spawned[0].blocking
    for bad in (
        [{"nome": "Testador", "modulo": "tools.x"}],  # maiúscula
        [{"nome": "t", "modulo": "tools.x; rm -rf /"}],  # não é um módulo
        [{"nome": "t", "modulo": "a"}, {"nome": "t", "modulo": "b"}],  # repetido
        [{"nome": "t", "modulo": "a", "reserva": "tools/robos/tests"}],  # não é uma lista
        [{"nome": "t", "modulo": "a", "reserva": ["com espaco ruim"]}],  # um caminho com espaço
        [{"nome": "t", "modulo": "a", "reserva": [f"p{i}" for i in range(9)]}],  # até oito
    ):
        with pytest.raises(ValueError, match="robos"):
            robots(bad, SLOTS)


def test_o_robo_sem_apoio_no_mapa_fica_de_fora() -> None:
    """A bancada dos mapas de antes tem três apoios; a oficina do mapa `fos`, nove (ADR-0107)."""
    entries = [{"nome": f"r{i}", "modulo": "a"} for i in range(5)]
    assert [r.entity_id for r in robots(entries, SLOTS)] == ["robo-r0", "robo-r1", "robo-r2"]
    two = bench_slots([("b-2", Position(21, 9)), ("b-1", Position(18, 9))])
    assert [r.position.x for r in robots(entries, two) if r.position] == [17, 18, 19, 20, 21]


def test_a_reserva_do_registro_vai_no_robo_para_o_dev_script() -> None:
    """Os argumentos com que o script de reserva chama o robô: num atributo só, separados por
    espaço (os atributos de uma entidade são escalares)."""
    entry = {"nome": "testador", "modulo": "tools.robos.testador", "reserva": ["a/tests", "b"]}
    assert robots([entry], SLOTS)[0].attributes["reserva"] == "a/tests b"
    core = _core()
    assert core.world.entity_map["robo-testador"].attributes["reserva"] == "tools/robos/tests"


def test_o_elenco_vem_das_fichas_como_antes() -> None:
    """O M34 (ADR-0105): o nome, o papel, o artigo e o acordo de convocação de cada um saem da
    ficha, iguais aos do elenco de antes. Em 16/dez, o mundo construído e um dia do escritório
    (11.584 fatos) deram o mesmo hash no commit de antes da ficha e no de depois. Desde o M35
    (ADR-0106), os devs nascem também com as funções da ficha (`funcoes`)."""
    world = build_world("office_campsverso")
    avatars = {k: (s.display_name, dict(s.attributes)) for k, s in world.spawns.items()}
    assert {k: v for k, v in avatars.items() if k in world.avatars} == {
        "gerente": ("Camps", {"papel": "gerente"}),
        "kenji": ("Kenji", {"papel": "dev", "funcoes": "programar"}),
        "livia": ("Lívia", {"papel": "dev", "artigo": "a", "funcoes": "programar"}),
        "tiago": ("Tiago", {"papel": "dev", "funcoes": "planejar programar"}),
        "vigia": ("Vigia", {"papel": "vigia"}),
    }
    assert world.data["office"]["agreements"] == {
        "kenji": {"on_manager_enter": False},
        "livia": {"on_manager_enter": False},
    }


def test_a_tabela_dos_papeis_cobre_cada_acao_uma_vez() -> None:
    """O M34 (ADR-0105, decisão 4): cada ação do escritório está em uma linha da tabela dos papéis,
    e só uma; uma ação nova sem linha não seria de ninguém."""
    actions = set(build_world("office_campsverso").actions)
    rows = roles.table()
    listed = [a for row in rows.values() for a in row]
    assert sorted(listed) == sorted(actions)
    assert len(listed) == len(set(listed))
    assert rows["vigia"] == frozenset()


def test_as_permissoes_de_cada_um_saem_do_papel() -> None:
    world = build_world("office_campsverso")
    gerente = world.avatars["gerente"].traits
    assert gerente.permits("human", "accept_ticket")
    assert gerente.permits("llm", "accept_ticket")  # só num projeto: a ação confere (o M35)
    assert not gerente.permits("llm", "archive_ticket")  # a alçada: arquivar fica com o humano
    assert gerente.permits("llm", "pause_ticket")
    assert gerente.permits("replay", "accept_ticket")  # a união
    assert gerente.permits("script", "coffee")
    assert not gerente.permits("human", "work")
    tiago = world.avatars["tiago"].traits
    assert tiago.permits("llm", "work")
    assert not tiago.permits("llm", "pause_ticket")
    assert not world.avatars["vigia"].traits.permits("script", "work")
    # As permissões dadas numa ficha: o tipo que ela não diz não propõe nada.
    given = roles.permissions("gerente", {"llm": ["answer_hand", "coffee"], "human": ["papel"]})
    assert given["llm"] == {"answer_hand", "coffee"}
    assert "write_ticket" in given["human"]
    assert "coffee" in given["human"]
    assert given["script"] == frozenset()
    with pytest.raises(ValueError, match="tabela dos papéis"):
        roles.actions_of("faxineiro")
