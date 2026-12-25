"""A reunião e a abertura de um projeto (o M37, ADR-0108): o pedido em texto livre, a reunião que o
kernel conduz e que sempre acaba, as perguntas ao proprietário, a especificação e os limites."""

import json
from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from campsverso_kernel.core import KernelCore, WorldConfig
from campsverso_kernel.facts import Fact
from campsverso_kernel.loader import build_world
from campsverso_office_sim.openings import forecast

SAO_PAULO = timezone(timedelta(hours=-3))
MONDAY = datetime(2026, 11, 16, tzinfo=SAO_PAULO)
HUMAN = {"type": "human", "id": "human/camps-browser"}
DEV = "script/dev"
DEVS = ("kenji", "livia", "tiago")  # a ordem da fala: a dos ids
PROJECT = "projeto-ficha-na-tela"
REQUEST: dict[str, Any] = {
    "slug": "ficha-na-tela",
    "title": "A tela da ficha",
    "request": "Quero clicar numa pessoa e ver quem ela é.",
    "model": "funcionalidade",
    "people": ["livia", "tiago", "kenji"],
}
MINUTE = 240  # ticks, a 250 ms


def _ask(item: str, question: str = "O que o convidado vê?") -> dict[str, Any]:
    return {
        "item": item,
        "question": question,
        "why": "Muda o teste de permissão.",
        "options": ["Só a ficha", "A ficha e as instruções"],
        "recommended": 2,
    }


def _only(facts: Sequence[Fact], event: str) -> list[dict[str, Any]]:
    return [dict(f.data) for f in facts if f.type == f"campsverso.office.{event}.v1"]


def _submit(core: KernelCore, avatar: str, action: str, params: Mapping[str, Any]) -> None:
    core.submit(
        {
            "id": f"cmd-{avatar}-{action}-{core.tick}",
            "type": "campsverso.cmd.action.propose.v1",
            "controllerid": HUMAN["id"] if avatar == "gerente" else DEV,
            "data": {"avatar_id": avatar, "action": action, "params": dict(params)},
        }
    )


def _act(core: KernelCore, avatar: str, action: str, **params: Any) -> list[Fact]:
    """A ação do começo ao fim, com os fatos dela."""
    _submit(core, avatar, action, params)
    for _ in range(20 * MINUTE):
        core.step()
        if core.world.avatar_map[avatar].action is None:
            break
    return core.drain()


def _refused(facts: Sequence[Fact]) -> str | None:
    found = [f for f in facts if f.type == "campsverso.action.rejected.v1"]
    return None if not found else str(found[0].data["reason"])


def _core(map_variant: str | None = None) -> KernelCore:
    """A segunda, às 9:02, com o humano no gerente, no quadro, e os três devs na sala."""
    core = KernelCore(
        build_world("office_campsverso", map_variant=map_variant),
        WorldConfig("office-teste", 1, MONDAY),
        (),
        "test",
    )
    core.start()
    core.advance(core.world.ticks_until("09:02"), jump=True)
    core.submit(
        {
            "id": "cmd-assumir",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": HUMAN},
        }
    )
    _act(core, "gerente", "move", near="quadro")
    assert all(core.world.present(dev) for dev in DEVS)
    return core


def _requested(**changes: Any) -> tuple[KernelCore, list[Fact]]:
    core = _core()
    facts = _act(core, "gerente", "request_project", **{**REQUEST, **changes})
    assert _refused(facts) is None
    return core, facts


def _join(core: KernelCore, *who: str) -> list[Fact]:
    return [f for dev in who for f in _act(core, dev, "join_meeting")]


def _state(core: KernelCore, entity_id: str = PROJECT) -> Mapping[str, Any]:
    return core.world.entity(entity_id).attributes


def _minutes(core: KernelCore, minutes: int) -> list[Fact]:
    core.advance(minutes * MINUTE)
    return core.drain()


def _deliver(core: KernelCore, ticket: str, dev: str) -> None:
    """O dev pega o pedido, trabalha e entrega."""
    desk = next(e.entity_id for e in core.world.entities("desk") if e.attributes.get("dono") == dev)
    _act(core, dev, "move", near="quadro")
    assert _refused(_act(core, dev, "take_ticket", target=ticket)) is None
    _act(core, dev, "move", near=desk)
    for _ in range(12):
        if _refused(_act(core, dev, "work")) == "done":
            break
    assert _refused(_act(core, dev, "deliver")) is None


SPEC: dict[str, Any] = {
    "objective": "Ver quem é cada pessoa sem abrir o arquivo.",
    "stories": [
        {
            "title": "Ver a ficha de uma pessoa",
            "priority": 1,
            "criteria": [
                "QUANDO alguém clica no nome, O SISTEMA DEVE abrir a ficha.",
                "QUANDO a ficha abre, O SISTEMA DEVE mostrar o cartão.",
            ],
        },
        {
            "title": "Ver só o que o meu papel permite",
            "criteria": ["QUANDO um convidado abre a ficha, O SISTEMA DEVE esconder as memórias."],
        },
    ],
    "out_of_scope": ["Editar a ficha."],
}


def _specified(**changes: Any) -> KernelCore:
    """O projeto com a especificação pronta, sem nenhuma pergunta."""
    core, _ = _requested(people=["tiago"], **changes)
    _join(core, "tiago")
    _act(core, "tiago", "say_meeting", text="O pedido diz tudo.", covered=["objetivo"])
    facts = _act(core, "tiago", "write_spec", target=PROJECT, specification=SPEC)
    assert _refused(facts) is None
    return core


class TestAbrir:
    def test_o_pedido_chama_a_reuniao_sem_pedidos_nem_teto(self) -> None:
        core, facts = _requested()
        [asked] = _only(facts, "project.requested")
        assert asked["people"] == list(DEVS)
        assert asked["opening_budget_usd"] == 2
        [called] = _only(facts, "meeting.called")
        assert called["kind"] == "abertura"
        assert called["people"] == list(DEVS)
        assert _only(facts, "project.opened") == []
        assert _only(facts, "ticket.created") == []
        assert _state(core)["estado"] == "abertura"

    def test_um_projeto_por_vez_ja_na_abertura(self) -> None:
        core, _ = _requested()
        assert _refused(_act(core, "gerente", "request_project", **{**REQUEST, "slug": "b"}))

    def test_o_pedido_torto_e_recusado(self) -> None:
        core = _core()
        cases: tuple[dict[str, Any], ...] = (
            {"people": ["fulano"]},
            {"people": []},
            {"model": "sistema"},
            {"request": ""},
            {"slug": "Com Espaço"},
        )
        for wrong in cases:
            facts = _act(core, "gerente", "request_project", **{**REQUEST, **wrong})
            assert _refused(facts) == "invalid_params", wrong


class TestReuniao:
    def test_comeca_quando_todos_chegam_e_acaba_depois_de_uma_rodada(self) -> None:
        core, _ = _requested()
        assert _only(_join(core, "tiago", "livia"), "meeting.started") == []
        [started] = _only(_join(core, "kenji"), "meeting.started")
        assert started["people"] == list(DEVS)
        facts = _act(core, "kenji", "say_meeting", text="Falta saber quem usa.")
        facts += _act(core, "livia", "pass_meeting")
        facts += _act(core, "tiago", "say_meeting", text="Nada a somar.")
        [closed] = _only(facts, "meeting.closed")
        assert (closed["reason"], closed["spoke"]) == ("completa", ["kenji", "tiago"])
        assert [p["reason"] for p in _only(facts, "meeting.passed")] == ["nada"]
        assert _state(core, "reuniao-001")["estado"] == "encerrada"

    def test_ninguem_fala_fora_da_vez(self) -> None:
        core, _ = _requested()
        _join(core, *DEVS)
        assert _refused(_act(core, "tiago", "say_meeting", text="Eu!")) == "not_your_turn"
        _act(core, "kenji", "say_meeting", text="Comecei.")
        assert _refused(_act(core, "kenji", "say_meeting", text="Mais uma.")) == "not_your_turn"

    def test_a_vez_de_quem_nao_fala_vence(self) -> None:
        core, _ = _requested()
        _join(core, *DEVS)
        facts = _minutes(core, 4)
        assert [(p["avatar_id"], p["reason"]) for p in _only(facts, "meeting.passed")] == [
            ("kenji", "tempo")
        ]
        assert _state(core, "reuniao-001")["vez"] == "livia"

    def test_comeca_com_quem_veio_e_diz_quem_faltou(self) -> None:
        core, _ = _requested()
        _join(core, "kenji")
        [started] = _only(_minutes(core, 11), "meeting.started")
        assert (started["people"], started["missing"]) == (["kenji"], ["livia", "tiago"])

    def test_sem_ninguem_a_abertura_acaba_e_o_projeto_segue(self) -> None:
        core, _ = _requested()
        facts = _minutes(core, 62)
        [closed] = _only(facts, "meeting.closed")
        assert closed["reason"] == "ninguem"
        assert _state(core)["estado"] == "especificando"

    def test_o_proprietario_encerra(self) -> None:
        core, _ = _requested()
        _join(core, *DEVS)
        [closed] = _only(_act(core, "gerente", "close_meeting"), "meeting.closed")
        assert closed["reason"] == "encerrada"

    def test_quem_nao_foi_chamado_nao_entra(self) -> None:
        core, _ = _requested(people=["tiago"])
        assert _refused(_join(core, "kenji")) == "not_allowed"

    def test_arquivar_o_projeto_acaba_com_a_reuniao_e_as_perguntas(self) -> None:
        core, _ = _requested(people=["tiago", "kenji"])
        _join(core, "tiago", "kenji")
        _act(core, "kenji", "say_meeting", text="Uma dúvida.", questions=[_ask("quem_usa")])
        facts = _act(core, "gerente", "archive_project", target=PROJECT)
        assert [c["reason"] for c in _only(facts, "meeting.closed")] == ["cancelada"]
        assert _state(core, "pergunta-001")["estado"] == "cancelada"
        assert _state(core)["estado"] == "arquivado"


class TestPerguntas:
    def test_uma_por_item_e_ate_cinco(self) -> None:
        core, _ = _requested()
        _join(core, *DEVS)
        said = (("quem_usa", "escopo"), ("quem_usa", "erros"), ("dados", "aceite"))
        facts: list[Fact] = []
        for dev, items in zip(DEVS, said, strict=True):
            asks = [_ask(i, f"{i}?") for i in items]
            facts += _act(core, dev, "say_meeting", text="Perguntas.", questions=asks)
        raised = _only(facts, "question.raised")
        assert [q["item"] for q in raised] == ["quem_usa", "escopo", "erros", "dados", "aceite"]
        assert _only(facts, "meeting.closed")[0]["questions"] == 5
        assert _state(core)["estado"] == "perguntas"

    def test_as_perguntas_tortas_sao_recusadas(self) -> None:
        core, _ = _requested(people=["tiago"])
        _join(core, "tiago")
        for wrong in (
            [_ask("reproduzir")],  # só no modelo defeito
            [{**_ask("escopo"), "options": ["Uma só"]}],
            [{**_ask("escopo"), "recommended": 3}],
            [_ask("escopo"), _ask("erros"), _ask("dados")],
        ):
            facts = _act(core, "tiago", "say_meeting", text="Oi.", questions=wrong)
            assert _refused(facts) == "invalid_params", wrong

    def test_as_quatro_respostas_e_a_especificacao_so_depois_da_ultima(self) -> None:
        core, _ = _requested(people=["tiago", "kenji"])
        _join(core, "tiago", "kenji")
        _act(
            core, "kenji", "say_meeting", text="Duas.", questions=[_ask("quem_usa"), _ask("escopo")]
        )
        _act(core, "tiago", "say_meeting", text="Duas.", questions=[_ask("erros"), _ask("aceite")])
        facts = _act(core, "gerente", "answer_question", target="pergunta-001", option=1)
        facts += _act(core, "gerente", "answer_question", target="pergunta-002", text="Tudo.")
        facts += _act(core, "gerente", "answer_question", target="pergunta-003", how="delegada")
        assert _state(core)["estado"] == "perguntas"
        core.submit(
            {
                "id": "cmd-telefone",
                "type": "campsverso.cmd.office.question.answer.v1",
                "data": {"question_id": "pergunta-004", "how": "pulada"},
            }
        )
        facts += _minutes(core, 1)
        answered = _only(facts, "question.answered")
        assert [(a["how"], a.get("answer"), a["channel"]) for a in answered] == [
            ("opcao", "Só a ficha", "screen"),
            ("texto", "Tudo.", "screen"),
            ("delegada", "A ficha e as instruções", "screen"),
            ("pulada", None, "phone"),
        ]
        assert _state(core)["estado"] == "especificando"
        again = _act(core, "gerente", "answer_question", target="pergunta-001", option=2)
        assert _refused(again) == "wrong_state"
        facts = _act(core, "tiago", "write_spec", target=PROJECT, specification=SPEC)
        [done] = _only(facts, "project.specified")
        assert done["specification"]["open"] == ["O que o convidado vê?"]  # a pulada


class TestEspecificacao:
    def test_a_especificacao_vira_os_limites_com_a_sugestao(self) -> None:
        core = _specified()
        a = _state(core)
        assert a["estado"] == "limites"
        assert [s["id"] for s in json.loads(a["especificacao"])["stories"]] == ["h1", "h2"]
        # três critérios: dois pedidos de 1,5 e o plano de 1; com a folga, 7. É um projeto pequeno,
        # e a conta não tem os desenhos (ADR-0114)
        assert json.loads(a["previsao"]) == {
            "tickets": 2,
            "usd": 4.0,
            "minutes": 40,
            "suggested_usd": 7.0,
        }

    @pytest.mark.parametrize(
        ("criteria", "expected"),
        [
            # 5 pedidos: 8,5 sem os desenhos, e a sugestão de 14 fica abaixo dos 15
            (10, {"tickets": 5, "usd": 8.5, "minutes": 85, "suggested_usd": 14.0}),
            # 6 pedidos: 10 sem os desenhos já sugeririam 16; os dois desenhos entram na conta
            (11, {"tickets": 6, "usd": 11.0, "minutes": 120, "suggested_usd": 18.0}),
        ],
    )
    def test_a_previsao_so_conta_os_desenhos_de_um_projeto_grande(
        self, criteria: int, expected: dict[str, Any]
    ) -> None:
        spec = {"stories": [{"criteria": ["Pronto."] * criteria}]}
        assert forecast(_core(None).world, spec, designers=2) == expected

    def test_so_quem_planeja_a_escreve_e_uma_historia_tem_criterio(self) -> None:
        core, _ = _requested(people=["tiago"])
        _join(core, "tiago")
        _act(core, "tiago", "pass_meeting")
        facts = _act(core, "kenji", "write_spec", target=PROJECT, specification=SPEC)
        assert _refused(facts) == "not_allowed"
        empty: dict[str, Any] = {**SPEC, "stories": [{"title": "Sem critério", "criteria": []}]}
        facts = _act(core, "tiago", "write_spec", target=PROJECT, specification=empty)
        assert _refused(facts) == "invalid_params"

    def test_a_que_nao_vem_para_o_projeto_e_o_proprietario_tenta_de_novo(self) -> None:
        core, _ = _requested(people=["tiago"])
        _join(core, "tiago")
        _act(core, "tiago", "pass_meeting")
        facts = _minutes(core, 62)
        assert _state(core)["espec_parada"] == "tempo"
        assert [r["limit"] for r in _only(facts, "limit.reached")] == ["especificacao_tempo"]
        facts = _act(core, "tiago", "write_spec", target=PROJECT, specification=SPEC)
        assert _refused(facts) == "wrong_state"
        _act(core, "gerente", "retry_spec", target=PROJECT)
        facts = _act(core, "tiago", "write_spec", target=PROJECT, specification=SPEC)
        assert _refused(facts) is None


class TestLimitesEPlano:
    def _open(self) -> tuple[KernelCore, list[Fact]]:
        core = _specified()
        facts = _act(core, "gerente", "set_limits", target=PROJECT, budget_usd=15, off_hours=False)
        return core, facts

    def _plan(self, *stories: list[str]) -> dict[str, Any]:
        return {
            "type": "campsverso.data.plano.v1",
            "project": PROJECT,
            "tickets": [
                {
                    "id": f"item-{n}",
                    "title": f"O item {n}",
                    "acceptance": "Pronto.",
                    "size": "P",
                    "function": "programar",
                    "phase": "A tela",
                    "stories": mine,
                }
                for n, mine in enumerate(stories, start=1)
            ],
        }

    def _proposed(self, core: KernelCore, plan: dict[str, Any]) -> list[Fact]:
        _designed(core, "pedido-001", "tiago")
        _deliver(core, "pedido-002", "tiago")
        core.submit(
            {
                "id": f"cmd-plano-{core.tick}",
                "type": "campsverso.cmd.office.project.plan.v1",
                "data": {"ticket_id": "pedido-002", "plan": plan},
            }
        )
        return _minutes(core, 1)

    def test_o_teto_abre_o_projeto_como_no_m35(self) -> None:
        core, facts = self._open()
        [opened] = _only(facts, "project.opened")
        assert opened["budget_usd"] == 15
        assert opened["requirement"] == REQUEST["request"]
        assert opened["model"] == "funcionalidade"
        assert len(opened["specification"]["stories"]) == 2
        # O desenho do único dev chamado nasce antes do plano, e o plano espera por ele (o M38).
        [design, plan] = _only(facts, "ticket.created")
        assert (design["function"], design["assignee"], design["profile"]) == (
            "desenhar",
            "tiago",
            "planejar",
        )
        assert "docs/projetos/ficha-na-tela/desenhos/tiago.md" in design["description"]
        assert plan["function"] == "planejar"
        assert plan["depends"] == [design["number"]]
        assert "especificacao.yaml" in plan["description"]
        assert "desenhos/" in plan["description"]
        assert (_state(core)["estado"], _state(core)["teto"]) == ("planejando", 15)

    def test_o_projeto_pequeno_vai_direto_ao_plano(self) -> None:
        core = _specified()
        facts = _act(core, "gerente", "set_limits", target=PROJECT, budget_usd=14.99)
        [plan] = _only(facts, "ticket.created")
        assert plan["function"] == "planejar"
        assert not plan.get("depends")
        assert "desenhos/" not in plan["description"]
        assert "especificacao.yaml" in plan["description"]
        # O plano está livre no quadro: ninguém espera por um desenho que não vem.
        _act(core, "tiago", "move", near="quadro")
        assert _refused(_act(core, "tiago", "take_ticket", target="pedido-001")) is None

    def test_o_plano_cobre_toda_historia(self) -> None:
        core, _ = self._open()
        [back] = [
            f.data
            for f in self._proposed(core, self._plan(["h1"]))
            if f.type == "campsverso.office.ticket.returned.v2"
        ]
        assert "h2" in str(back["comment"])

    def test_a_fase_e_as_historias_vao_para_os_pedidos(self) -> None:
        core, _ = self._open()
        self._proposed(core, self._plan(["h1"], ["h1", "h2"]))
        facts = _act(core, "gerente", "approve_plan", target=PROJECT)
        created = _only(facts, "ticket.created")
        assert [(c["phase"], c["stories"]) for c in created] == [
            ("A tela", ["h1"]),
            ("A tela", ["h1", "h2"]),
        ]
        assert _state(core, "pedido-004")["historias"] == "h1 h2"


DESIGN = (
    "## O que eu faria\nA janela da ficha.\n\n## Os arquivos\napps/ui.\n\n"
    "## Os riscos\nO celular.\n\n## O que fica de fora\nEditar."
)


def _design(core: KernelCore, ticket: str, text: str = DESIGN) -> list[Fact]:
    core.submit(
        {
            "id": f"cmd-desenho-{ticket}-{core.tick}",
            "type": "campsverso.cmd.office.project.design.v1",
            "data": {"ticket_id": ticket, "text": text, "commit": "c" * 40},
        }
    )
    return _minutes(core, 1)


def _designed(core: KernelCore, ticket: str, dev: str) -> list[Fact]:
    """O dev entrega o desenho, e o publicador o lê da entrega."""
    _deliver(core, ticket, dev)
    return _design(core, ticket)


class TestDesenho:
    """O desenho antes do plano (o M38, ADR-0110): cada dev chamado escreve o que faria."""

    def _open(self, people: Sequence[str] = ("tiago",)) -> KernelCore:
        core, _ = _requested(people=list(people))
        _join(core, *people)
        for dev in people:
            _act(core, dev, "say_meeting", text="O pedido diz tudo.", covered=["objetivo"])
        written = _act(core, "tiago", "write_spec", target=PROJECT, specification=SPEC)
        assert _refused(written) is None
        _act(core, "gerente", "set_limits", target=PROJECT, budget_usd=15, off_hours=False)
        return core

    def test_o_desenho_de_cada_dev_e_so_dele(self) -> None:
        core = self._open(("livia", "tiago"))
        assert [_state(core, t)["para"] for t in ("pedido-001", "pedido-002")] == ["livia", "tiago"]
        assert _state(core, "pedido-003")["depende"] == "1 2"
        _act(core, "tiago", "move", near="quadro")
        assert _refused(_act(core, "tiago", "take_ticket", target="pedido-001")) == "not_allowed"
        # A Lívia não tem a função desenhar na ficha, e pega o desenho dela assim mesmo.
        _act(core, "livia", "move", near="quadro")
        assert _refused(_act(core, "livia", "take_ticket", target="pedido-001")) is None

    def test_o_plano_espera_o_desenho_e_o_desenho_chega_aceito(self) -> None:
        core = self._open()
        _act(core, "tiago", "move", near="quadro")
        assert _refused(_act(core, "tiago", "take_ticket", target="pedido-002")) == "not_ready"
        facts = _designed(core, "pedido-001", "tiago")
        [designed] = _only(facts, "project.designed")
        assert (designed["by"], designed["number"], designed["text"]) == ("tiago", 1, DESIGN)
        ticket = _state(core, "pedido-001")
        assert (ticket["estado"], ticket["desenho"]) == ("aceito", DESIGN)
        _act(core, "tiago", "move", near="quadro")
        assert _refused(_act(core, "tiago", "take_ticket", target="pedido-002")) is None

    def test_o_desenho_grande_demais_volta_ao_dev(self) -> None:
        core = self._open()
        _deliver(core, "pedido-001", "tiago")
        facts = _design(core, "pedido-001", "x" * 3000 + "y")
        assert not _only(facts, "project.designed")
        [back] = [f.data for f in facts if f.type == "campsverso.office.ticket.returned.v2"]
        assert "3001 caracteres" in str(back["comment"])
        assert _state(core, "pedido-001")["estado"] == "a_fazer"

    def test_sem_o_desenho_o_plano_segue_numa_hora_de_expediente(self) -> None:
        core = self._open(("livia", "tiago"))
        _designed(core, "pedido-002", "tiago")
        facts = _minutes(core, 61)
        assert _state(core, "pedido-001")["estado"] == "arquivado"
        assert [r["limit"] for r in _only(facts, "limit.reached")] == ["desenho_tempo"]
        plan = _state(core, "pedido-003")
        assert plan["depende"] == "2"  # o desenho que chegou continua; o que faltou sai
        assert "da Lívia não chegaram" in str(plan["descricao"])
        assert _state(core)["desenhos_faltaram"] == "livia"
        _act(core, "tiago", "move", near="quadro")
        assert _refused(_act(core, "tiago", "take_ticket", target="pedido-003")) is None


class TestRepasseERota:
    """As duas reuniões que o kernel chama sozinho, só no mapa que as liga (o `fos`)."""

    def _running(self, map_variant: str | None = "fos", items: int = 3) -> KernelCore:
        core = _core(map_variant)
        _act(
            core,
            "gerente",
            "open_project",
            slug="ficha-na-tela",
            title="A tela da ficha",
            requirement="A tela.",
            budget_usd=25,
        )
        _deliver(core, "pedido-001", "tiago")
        plan = {
            "type": "campsverso.data.plano.v1",
            "project": PROJECT,
            "tickets": [
                {
                    "id": f"i{n}",
                    "title": f"O item {n}",
                    "acceptance": "Pronto.",
                    "size": "P",
                    "function": "programar",
                }
                for n in range(items)
            ],
        }
        core.submit(
            {
                "id": "cmd-plano",
                "type": "campsverso.cmd.office.project.plan.v1",
                "data": {"ticket_id": "pedido-001", "plan": plan},
            }
        )
        _minutes(core, 1)
        _act(core, "gerente", "move", near="quadro")
        assert _refused(_act(core, "gerente", "approve_plan", target=PROJECT)) is None
        return core

    def _next_morning(self, core: KernelCore) -> list[Fact]:
        core.advance(core.world.ticks_until("09:11"), jump=True)
        return core.drain()

    def test_o_repasse_vem_na_manha_seguinte_e_o_gerente_da_a_ordem(self) -> None:
        core = self._running()
        assert _only(_minutes(core, 30), "meeting.called") == []  # no mesmo dia, não
        [called] = _only(self._next_morning(core), "meeting.called")
        assert (called["kind"], called["people"]) == ("repasse", [*DEVS, "gerente"])
        assert called["agenda"] == "feitos: 1; andando: nenhum; livres: 2, 3, 4; esperam: nenhum"
        for who in (*DEVS, "gerente"):
            _act(core, who, "move", near="mesa-reuniao")
            assert _refused(_act(core, who, "join_meeting")) is None
        for who in DEVS:
            _act(core, who, "say_meeting", text="Pego o meu.")
        order = [{"ticket_number": 3, "avatar_id": "livia"}]
        facts = _act(core, "gerente", "say_meeting", text="A ordem.", order=order)
        assert _only(facts, "meeting.said")[0]["order"] == order
        assert _only(facts, "meeting.closed")[0]["reason"] == "completa"
        assert _state(core, "pedido-003")["para"] == "livia"
        assert _only(_minutes(core, 60), "meeting.called") == []  # uma vez por dia

    def test_sem_a_chave_do_mapa_nada_se_chama(self) -> None:
        core = self._running(None)
        assert _only(self._next_morning(core), "meeting.called") == []

    def test_um_pedido_so_nao_pede_repasse(self) -> None:
        core = self._running(items=1)
        assert _only(self._next_morning(core), "meeting.called") == []

    def _stuck(self, map_variant: str | None = "fos") -> tuple[KernelCore, list[Fact]]:
        """O revisor devolve o pedido 2 até o kernel passá-lo ao gerente."""
        core = self._running(map_variant)
        facts: list[Fact] = []
        for turn in range(4):  # duas voltas, a do perfil de planejar (o M38) e o gerente
            _deliver(core, "pedido-002", "kenji")
            core.submit(
                {
                    "id": f"cmd-volta-{turn}",
                    "type": "campsverso.cmd.office.delivery.send_back.v1",
                    "data": {
                        "ticket_id": "pedido-002",
                        "why": "conflito",
                        "comment": "Conflito.",
                    },
                }
            )
            facts += _minutes(core, 2)
        assert _only(facts, "ticket.escalated")
        return core, facts

    def test_a_de_rota_ouve_as_saidas(self) -> None:
        core, stuck = self._stuck()
        [called] = _only(stuck, "meeting.called")
        assert (called["kind"], called["ticket_id"]) == ("rota", "pedido-002")
        assert _state(core, "pedido-002")["rota"] == called["meeting_id"]
        for who in DEVS:
            _act(core, who, "move", near="mesa-reuniao")
            _act(core, who, "join_meeting")
        assert _refused(_act(core, "kenji", "say_meeting", text="Sei lá.")) == "invalid_params"
        facts: list[Fact] = []
        for who in DEVS:
            facts += _act(core, who, "say_meeting", text="Dividir.", choice="dividir")
        assert {s["choice"] for s in _only(facts, "meeting.said")} == {"dividir"}
        assert _only(facts, "meeting.closed")[0]["ticket_id"] == "pedido-002"

    def test_sem_a_chave_a_entrega_vai_direto_ao_gerente(self) -> None:
        core, facts = self._stuck(None)
        assert _only(facts, "meeting.called") == []
        assert _state(core, "pedido-002").get("rota") is None


# ------------------------------------------------------------------------ toda reunião acaba

STEP = st.one_of(
    st.tuples(st.just("join_meeting"), st.sampled_from(DEVS)),
    st.tuples(st.just("say_meeting"), st.sampled_from(DEVS)),
    st.tuples(st.just("pass_meeting"), st.sampled_from(DEVS)),
    st.tuples(st.just("wait"), st.integers(1, 12)),
)


@settings(max_examples=25, deadline=None)
@given(st.lists(STEP, max_size=14))
def test_qualquer_sequencia_acaba_dentro_dos_tetos(steps: list[tuple[str, Any]]) -> None:
    """Falas, silêncios e faltas ao acaso: a reunião acaba, ninguém fala fora da vez, cada um fala
    uma vez no máximo e as perguntas não passam de cinco."""
    core, facts = _requested()
    for what, who in steps:
        if what == "wait":
            facts += _minutes(core, int(who))
            continue
        extra: dict[str, Any] = (
            {"text": "Uma dúvida.", "questions": [_ask("escopo"), _ask("erros")]}
            if what == "say_meeting"
            else {}
        )
        turn = _state(core, "reuniao-001").get("vez")
        said = _act(core, str(who), what, **extra)
        assert not _only(said, "meeting.said") or turn == who
        facts += said
    facts += _minutes(core, 60 + 10 + 15 + 2)  # a espera, a chegada e a reunião
    [closed] = _only(facts, "meeting.closed")
    spoke = [s["avatar_id"] for s in _only(facts, "meeting.said")]
    assert len(set(spoke)) == len(spoke)
    assert closed["spoke"] == spoke
    assert len(_only(facts, "question.raised")) <= 5
    assert _state(core)["estado"] in ("perguntas", "especificando")
