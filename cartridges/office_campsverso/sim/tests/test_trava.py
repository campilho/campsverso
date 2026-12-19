"""A trava, a reflexão e os freios do gerente (o plano do M32, §2; ADR-0103): o detector no
fechamento, as saídas da reflexão, o estado `travado`, o soltar e a pausa pela ficha e pelo
telefone."""

from typing import Any

from hypothesis import given
from hypothesis import strategies as st

from campsverso_kernel.core import KernelCore
from campsverso_office_sim.stuck import detect

from .test_sessao import (
    DEV,
    HUMAN,
    TICKET,
    _act,  # pyright: ignore[reportPrivateUsage]
    _attrs,  # pyright: ignore[reportPrivateUsage]
    _close,  # pyright: ignore[reportPrivateUsage]
    _doing,  # pyright: ignore[reportPrivateUsage]
    _only,  # pyright: ignore[reportPrivateUsage]
    _open,  # pyright: ignore[reportPrivateUsage]
    _reflect,  # pyright: ignore[reportPrivateUsage]
    _rejected,  # pyright: ignore[reportPrivateUsage]
    _sha,  # pyright: ignore[reportPrivateUsage]
)

ENDINGS = st.sampled_from(["pronto", "mao", "pausa", "interrupcao", "falha"])


@given(ENDINGS, st.booleans(), st.integers(min_value=1, max_value=9))
def test_o_detector_e_uma_funcao_pura_e_nunca_dispara_no_pronto_na_mao_ou_na_interrupcao(
    ending: str, changed: bool, times: int
) -> None:
    signal = detect(ending, changed, same_error=3, times=times)
    assert signal == detect(ending, changed, same_error=3, times=times)
    if ending in ("pronto", "mao", "interrupcao"):
        assert signal is None
    elif ending == "pausa":
        assert signal == (None if changed else "sem_mudanca")
    else:
        assert signal in ("mesmo_erro", "sem_mudanca", "falha")
        assert (signal == "mesmo_erro") == (times >= 3)


def _fail(core: KernelCore, n: int, **params: Any) -> list[Any]:
    _open(core)
    return _close(core, "falha", diff_sha256=_sha(str(n)), reason="testes quebrados", **params)


def test_a_mesma_falha_pela_terceira_vez_e_o_mesmo_erro() -> None:
    core = _doing()
    signals: list[str] = []
    for n in range(3):
        facts = _fail(core, n, tests_passed=4)
        signals.append(_only(facts, "office.ticket.stuck")[0]["signal"])
        if n < 2:
            _reflect(core, "perguntar")
    assert signals == ["falha", "falha", "mesmo_erro"]
    assert _attrs(core)["assinatura_vezes"] == 3


def test_outro_jeito_abre_a_proxima_sessao_pelo_caminho_novo_ate_duas_vezes() -> None:
    core = _doing()
    _fail(core, 0)
    facts = _reflect(core, "outro_jeito", path="Injetar o relógio.", model="claude-sonnet-5-5")
    (chosen,) = _only(facts, "office.reflection.chosen")
    assert chosen == {
        "ticket_id": TICKET,
        "number": 1,
        "dev": "tiago",
        "reflection": 1,
        "signal": "falha",
        "choice": "outro_jeito",
        "reason": "Fiquei no mesmo lugar.",
        "path": "Injetar o relógio.",
        "model": "claude-sonnet-5-5",
    }
    attrs = _attrs(core)
    assert (attrs["trava"], attrs["nota_proximo"], attrs["outros_jeitos"]) == (
        None,
        "Injetar o relógio.",
        1,
    )
    assert _only(_open(core), "office.session.opened")[0]["session"] == 2
    _close(core, "falha", diff_sha256=_sha("b"))
    _reflect(core, "outro_jeito")
    _fail(core, 2)
    facts = _reflect(core, "outro_jeito")  # o terceiro outro jeito é recusado
    assert _rejected(facts)["reason"] == "limit"
    assert _only(facts, "office.limit.reached")[0]["limit"] == "outro_jeito_por_pedido"
    assert _attrs(core)["trava"] == "falha"


def test_sem_trava_nao_ha_reflexao_e_a_saida_confere_os_campos() -> None:
    core = _doing()
    assert _rejected(_reflect(core))["reason"] == "not_stuck"
    _open(core)
    _close(core, "pausa", diff_sha256=_sha("a"))
    assert _rejected(_reflect(core))["reason"] == "not_stuck"
    _fail(core, 1)
    for params in ({"choice": "dividir"}, {"choice": "outro_jeito", "path": ""}):
        given_params = {"reason": "x", **params}
        facts = _act(core, "tiago", "reflect", given_params, DEV)
        assert _rejected(facts)["reason"] == "invalid_params"


def test_estacionar_tira_o_pedido_do_dev_e_o_gerente_solta() -> None:
    core = _doing()
    _open(core)
    note = {"did": "O leitor.", "next": "O teste vazio."}
    _close(core, "falha", diff_sha256=_sha("a"), note=note)
    facts = _reflect(core, "estacionar", reason="Depende de rede, e não há.")
    (parked,) = _only(facts, "office.ticket.parked")
    assert parked == {
        "ticket_id": TICKET,
        "number": 1,
        "by": "tiago",
        "why": "estacionar",
        "reason": "Depende de rede, e não há.",
    }
    attrs = _attrs(core)
    assert (attrs["estado"], attrs["dono"], attrs["trava"]) == ("travado", "tiago", None)
    assert attrs["nota_proximo"] == "O teste vazio."  # a nota fica guardada
    assert _rejected(_open(core))["reason"] == "no_ticket"
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    comment = {"target": TICKET, "comment": "Use a resposta gravada."}
    (released,) = _only(
        _act(core, "gerente", "release_ticket", comment, HUMAN["id"]), "office.ticket.released"
    )
    assert released == {
        "ticket_id": TICKET,
        "number": 1,
        "by": "gerente",
        "comment": "Use a resposta gravada.",
    }
    attrs = _attrs(core)
    assert (attrs["estado"], attrs["dono"], attrs["reflexoes"], attrs["falhas"]) == (
        "a_fazer",
        None,
        0,
        0,
    )
    assert (attrs["sessoes"], attrs["sessoes_base"]) == (1, 1)  # a conta recomeça daqui
    assert attrs["nota_proximo"] == "O teste vazio."
    released_again = _act(core, "gerente", "release_ticket", {"target": TICKET}, HUMAN["id"])
    assert _rejected(released_again)["reason"] == "wrong_state"


def test_sem_reflexao_sobrando_o_kernel_estaciona_direto() -> None:
    core = _doing()
    for n in range(3):
        _fail(core, n)
        _reflect(core, "perguntar")
    facts = _fail(core, 3)
    (stuck,) = _only(facts, "office.ticket.stuck")
    assert (stuck["reflections"], stuck["parked"]) == (3, True)
    assert _only(facts, "office.ticket.parked")[0]["why"] == "reflexoes"
    assert _only(facts, "office.limit.reached")[-1]["limit"] == "reflexoes_por_pedido"
    assert _attrs(core)["estado"] == "travado"


def test_o_gerente_pausa_sem_sessao_e_o_pedido_estaciona_na_hora() -> None:
    core = _doing()
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    facts = _act(core, "gerente", "pause_ticket", {"target": TICKET}, HUMAN["id"])
    (asked,) = _only(facts, "office.session.pause_requested")
    assert asked == {
        "ticket_id": TICKET,
        "number": 1,
        "by": "gerente",
        "dev": "tiago",
        "via": "tela",
        "parked": True,
    }
    assert _only(facts, "office.ticket.parked")[0]["why"] == "pausa"
    assert _attrs(core)["estado"] == "travado"


def test_com_a_sessao_aberta_a_pausa_espera_o_fechamento() -> None:
    core = _doing()
    _open(core)
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    facts = _act(core, "gerente", "pause_ticket", {"target": TICKET}, HUMAN["id"])
    assert _only(facts, "office.session.pause_requested")[0]["parked"] is False
    assert _attrs(core)["pausa_pedida"] is True
    again = _act(core, "gerente", "pause_ticket", {"target": TICKET}, HUMAN["id"])
    assert _rejected(again)["reason"] == "wrong_state"
    note = {"did": "A sessão parou a pedido do gerente.", "mechanical": True}
    facts = _close(core, "pausa", diff_sha256=_sha("a"), note=note)
    assert _only(facts, "office.ticket.parked")[0]["by"] == "gerente"
    attrs = _attrs(core)
    assert (attrs["estado"], attrs["pausa_pedida"]) == ("travado", None)


def test_com_a_pausa_pedida_o_pronto_entrega_mesmo_assim() -> None:
    core = _doing()
    _open(core)
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    _act(core, "gerente", "pause_ticket", {"target": TICKET}, HUMAN["id"])
    facts = _close(core, "pronto", diff_sha256=_sha("a"))
    assert _only(facts, "office.ticket.parked") == []
    attrs = _attrs(core)
    assert (attrs["estado"], attrs["pausa_pedida"]) == ("fazendo", None)


def _phone(core: KernelCore, dev: str) -> list[Any]:
    core.submit(
        {
            "id": f"cmd-pausar-{core.tick}",
            "type": "campsverso.cmd.office.session.pause.v1",
            "actor": "system/phone",
            "data": {"dev": dev},
        }
    )
    core.step()
    return core.drain()


def test_o_pausar_do_telefone_pausa_o_pedido_do_dev() -> None:
    core = _doing()
    _open(core)
    facts = _phone(core, "tiago")
    (asked,) = _only(facts, "office.session.pause_requested")
    assert (asked["via"], asked["by"], asked["parked"]) == ("telefone", "gerente", False)
    refused = _only(_phone(core, "tiago"), "world.command.rejected")
    assert "já foi pedida" in refused[0]["detail"]
    nobody = _only(_phone(core, "kenji"), "world.command.rejected")
    assert nobody[0]["detail"] == "O Kenji não está fazendo nenhum pedido"
    stranger = _only(_phone(core, "ninguem"), "world.command.rejected")
    assert stranger[0]["reason"] == "invalid_params"


def test_o_gerente_arquiva_o_pedido_travado() -> None:
    core = _doing()
    _fail(core, 0)
    _reflect(core, "devolver", reason="O pedido pede rede.")
    _act(core, "gerente", "move", {"near": "quadro"}, HUMAN["id"])
    _act(core, "gerente", "archive_ticket", {"target": TICKET}, HUMAN["id"])
    assert _attrs(core)["estado"] == "arquivado"


def _park(core: KernelCore, **params: Any) -> list[Any]:
    given = {"limit": "teto_do_pedido", "reason": "O teto de gasto do pedido estourou.", **params}
    return _act(core, "tiago", "park_ticket", given, DEV)


def test_o_dev_estaciona_o_pedido_no_teto_de_gasto_sem_sessao_aberta() -> None:
    """O teto que pausa (o M32, §5): o kernel não vê o gasto; o dev estaciona, com o fato."""
    core = _doing()
    _open(core)
    assert _rejected(_park(core))["reason"] == "session_open"
    _close(core, "interrupcao", reason="o teto de gasto do pedido")
    assert _rejected(_park(core, limit="outro"))["reason"] == "invalid_params"
    facts = _park(core)
    (parked,) = _only(facts, "office.ticket.parked")
    assert (parked["why"], parked["by"]) == ("estacionar", "tiago")
    assert parked["reason"] == "O teto de gasto do pedido estourou."
    (limit,) = _only(facts, "office.limit.reached")
    assert limit == {
        "limit": "teto_do_pedido",
        "who": "tiago",
        "outcome": "estacionou",
        "about": TICKET,
        "detail": "O teto de gasto do pedido estourou.",
    }
    assert _attrs(core)["estado"] == "travado"
    assert _attrs(core)["dono"] == "tiago"
    assert _rejected(_park(core))["reason"] == "no_ticket"  # já estacionado


def test_um_dev_nao_pausa_outro() -> None:
    """O critério do M34 (ADR-0105): pausar é do gerente, pela ficha; o kernel recusa ao dev, com
    o motivo, antes de olhar o pedido. O Kenji não pausa o pedido do Tiago, nem o Tiago o dele."""
    core = _doing()
    for dev in ("kenji", "tiago"):
        facts = _act(core, dev, "pause_ticket", {"target": TICKET}, DEV)
        rejected = _rejected(facts)
        assert (rejected["reason"], rejected["detail"]) == (
            "not_permitted",
            f"a ficha de {dev} não dá pause_ticket ao controlador script",
        )
    assert _only(core.drain(), "office.session.pause_requested") == []
    assert _attrs(core)["estado"] == "fazendo"


def test_a_mente_do_gerente_pausa_e_nao_aceita_nem_escreve() -> None:
    """O critério do M34 (ADR-0105, decisão 5): a mente do gerente pausa um dev dentro da alçada,
    e o kernel recusa a ela arquivar, escrever pedidos e aprovar planos, que ficam com o humano.
    Aceitar e devolver, desde o M35, só num projeto (`test_projeto.py`)."""
    core = _doing()
    mind = {"type": "llm", "id": "llm/gerente"}
    core.submit(
        {
            "id": "cmd-mente",
            "type": "campsverso.cmd.avatar.possess.v1",
            "actor": "human/operator",
            "data": {"avatar_id": "gerente", "controller": mind, "take": True},
        }
    )
    core.drain()
    for action, params in (
        ("approve_plan", {"target": "projeto-x"}),
        ("archive_ticket", {"target": TICKET}),
        ("write_ticket", {"title": "x"}),
    ):
        rejected = _rejected(_act(core, "gerente", action, params, mind["id"]))
        assert (rejected["reason"], rejected["detail"]) == (
            "not_permitted",
            f"a ficha de gerente não dá {action} ao controlador llm",
        )
    facts = _act(core, "gerente", "pause_ticket", {"target": TICKET}, mind["id"])
    assert _only(facts, "office.session.pause_requested")[0]["by"] == "gerente"
    assert _attrs(core)["estado"] == "travado"
