"""A sessão como fato do mundo (o plano do M32, §1; ADR-0103): o dev abre e fecha cada sessão de
trabalho no kernel, que guarda a nota de passagem no pedido e confere os freios."""

import hashlib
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
DESK = {"x": 4, "y": 5}  # ao lado da mesa do Tiago, como no teste do PR
TICKET = "pedido-001"


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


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


def _open(core: KernelCore, **params: Any) -> list[Fact]:
    return _act(core, "tiago", "open_session", {"harness": "api", **params}, DEV)


def _close(core: KernelCore, ending: str, **params: Any) -> list[Fact]:
    return _act(core, "tiago", "close_session", {"ending": ending, **params}, DEV)


def _attrs(core: KernelCore) -> dict[str, Any]:
    return dict(core.world.entity_map[TICKET].attributes)


def _reflect(core: KernelCore, choice: str = "outro_jeito", **params: Any) -> list[Fact]:
    given = {"choice": choice, "reason": "Fiquei no mesmo lugar.", **params}
    if choice == "outro_jeito":
        given.setdefault("path", "Outro caminho.")
    return _act(core, "tiago", "reflect", given, DEV)


def _rejected(facts: Sequence[Fact]) -> dict[str, Any]:
    (rejected,) = _only(facts, "action.rejected")
    return rejected


def test_a_sessao_abre_e_fecha_com_a_nota_no_pedido() -> None:
    core = _doing()
    opened = _only(_open(core, model="claude-sonnet-5-5"), "office.session.opened")
    assert opened == [
        {
            "ticket_id": TICKET,
            "number": 1,
            "dev": "tiago",
            "session": 1,
            "harness": "api",
            "model": "claude-sonnet-5-5",
        }
    ]
    assert (_attrs(core)["sessoes"], _attrs(core)["sessao"]) == (1, 1)
    note = {"did": "O robô lê.", "left": "Os testes.", "next": "O teste vazio.", "tried": ""}
    facts = _close(core, "pausa", note=note, diff_sha256=_sha("a"), tests_passed=3, turns=40)
    (closed,) = _only(facts, "office.session.closed")
    assert closed["ending"] == "pausa"
    assert closed["changed"] is True
    assert closed["note"] == {"did": "O robô lê.", "left": "Os testes.", "next": "O teste vazio."}
    assert "blocked" not in closed
    attrs = _attrs(core)
    assert attrs["sessao"] is None
    assert attrs["nota_proximo"] == "O teste vazio."
    assert (attrs["nota_sessao"], attrs["nota_mecanica"]) == (1, False)
    assert attrs["estado"] == "fazendo"  # a pausa não entrega: a próxima sessão continua
    assert _only(_open(core), "office.session.opened")[0]["session"] == 2


def test_uma_sessao_por_vez_e_so_no_pedido_em_andamento() -> None:
    core = _doing()
    _open(core)
    assert _rejected(_open(core))["reason"] == "session_open"
    _close(core, "pausa", diff_sha256=_sha("a"))
    assert _rejected(_close(core, "pausa"))["reason"] == "no_session"
    assert _rejected(_open(core, target="pedido-009"))["reason"] == "invalid_params"
    assert _rejected(_open(core, harness=""))["reason"] == "invalid_params"
    assert _rejected(_open(core, effort="muito"))["reason"] == "invalid_params"
    assert _rejected(_open(core, profile="pensar"))["reason"] == "invalid_params"


def test_a_sessao_registra_o_esforco_e_o_perfil() -> None:
    """O M38 (ADR-0110): o esforço e o perfil das mãos vão no fato de abrir e no de fechar."""
    core = _doing()
    (opened,) = _only(_open(core, effort="xhigh", profile="planejar"), "office.session.opened")
    assert (opened["effort"], opened["profile"]) == ("xhigh", "planejar")
    facts = _close(core, "pausa", diff_sha256=_sha("a"), effort="xhigh", profile="planejar")
    (closed,) = _only(facts, "office.session.closed")
    assert (closed["effort"], closed["profile"]) == ("xhigh", "planejar")
    (plain,) = _only(_open(core), "office.session.opened")
    assert "effort" not in plain
    assert "profile" not in plain


def test_a_sessao_sem_mudanca_impede_a_proxima() -> None:
    core = _doing()
    _open(core)
    _close(core, "pausa", diff_sha256=_sha("a"), tests_passed=2)
    _open(core)
    facts = _close(core, "falha", diff_sha256=_sha("a"), tests_passed=2)
    (closed,) = _only(facts, "office.session.closed")
    assert (closed["changed"], closed["blocked"]) == (False, "sessao_sem_mudanca")
    (stopped,) = _only(facts, "office.limit.reached")
    assert stopped == {
        "limit": "sessao_sem_mudanca",
        "who": "tiago",
        "outcome": "parou",
        "value": 2,
        "about": TICKET,
    }
    assert _only(facts, "office.ticket.stuck")[0]["signal"] == "sem_mudanca"
    assert _rejected(_open(core))["reason"] == "stuck"  # a trava pede a reflexão antes
    _reflect(core, "perguntar")  # a reflexão tira a trava, e a resposta é a novidade
    assert _attrs(core)["bloqueio"] is None
    assert _only(_open(core), "office.session.opened")[0]["session"] == 3


def test_o_freio_da_mudanca_sem_trava_recusa_a_abertura() -> None:
    core = _doing()
    _open(core)
    _close(core, "pausa", diff_sha256=_sha("a"))
    _open(core)
    _close(core, "pausa", diff_sha256=_sha("a"))
    _reflect(core, "outro_jeito")
    core.world.entity_map[TICKET].attributes["bloqueio"] = "sessao_sem_mudanca"  # o freio só
    facts = _open(core)
    assert _rejected(facts)["reason"] == "blocked"
    assert _only(facts, "office.limit.reached")[0]["outcome"] == "recusou"


def test_um_teste_a_mais_conta_como_mudanca() -> None:
    core = _doing()
    _open(core)
    _close(core, "pausa", diff_sha256=_sha("a"), tests_passed=2)
    _open(core)
    (closed,) = _only(
        _close(core, "pausa", diff_sha256=_sha("a"), tests_passed=3), "office.session.closed"
    )
    assert (closed["changed"], closed.get("blocked")) == (True, None)


def test_depois_da_mao_ou_da_interrupcao_a_proxima_abre_sem_mudanca() -> None:
    core = _doing()
    for ending in ("interrupcao", "mao"):
        _open(core)
        (closed,) = _only(_close(core, ending), "office.session.closed")
        assert (closed["changed"], closed.get("blocked")) == (False, None)
        if ending == "mao":
            assert _attrs(core)["interrupcoes"] == 0
        else:
            assert _attrs(core)["interrupcoes"] == 1
    assert _only(_open(core), "office.session.opened")[0]["session"] == 3


def test_a_oitava_sessao_sem_o_pronto_estaciona_o_pedido() -> None:
    core = _doing()
    for n in range(7):
        _open(core)
        _close(core, "pausa", diff_sha256=_sha(str(n)))
    _open(core)
    facts = _close(core, "pausa", diff_sha256=_sha("7"))
    assert _only(facts, "office.ticket.parked")[0]["why"] == "sessoes"
    assert _only(facts, "office.limit.reached") == [
        {
            "limit": "sessoes_por_pedido",
            "who": "tiago",
            "outcome": "estacionou",
            "threshold": 8,
            "value": 8,
            "about": TICKET,
        }
    ]
    attrs = _attrs(core)
    assert (attrs["estado"], attrs["travado_por"]) == ("travado", "sessoes")
    assert _rejected(_open(core))["reason"] == "no_ticket"  # o dev está livre para o próximo


def test_as_falhas_seguidas_se_contam_no_pedido() -> None:
    core = _doing()
    for n in range(2):
        _open(core)
        _close(core, "falha", diff_sha256=_sha(str(n)))
        _reflect(core, "perguntar")  # a falha trava: a reflexão a solta
    assert _attrs(core)["falhas"] == 2
    _open(core)
    _close(core, "interrupcao")  # a interrupção veio de fora: as falhas ficam
    assert (_attrs(core)["falhas"], _attrs(core)["interrupcoes"]) == (2, 1)
    _open(core)
    _close(core, "pausa", diff_sha256=_sha("x"))
    assert (_attrs(core)["falhas"], _attrs(core)["interrupcoes"]) == (0, 0)


def test_sem_nota_fica_a_da_sessao_anterior() -> None:
    core = _doing()
    _open(core)
    _close(core, "pausa", note={"next": "Escrever o teste."}, diff_sha256=_sha("a"))
    _open(core)
    _close(core, "interrupcao")
    assert (_attrs(core)["nota_proximo"], _attrs(core)["nota_sessao"]) == ("Escrever o teste.", 1)


def test_o_fechamento_confere_os_campos() -> None:
    core = _doing()
    _open(core)
    for params in (
        {"ending": "cancelada"},
        {"ending": "pausa", "diff_sha256": "xyz"},
        {"ending": "pausa", "tests_passed": -1},
        {"ending": "pausa", "note": {"did": "x" * 601}},
        {"ending": "pausa", "session": 2},
    ):
        assert _rejected(_act(core, "tiago", "close_session", params, DEV))["reason"] in (
            "invalid_params",
            "wrong_state",
        )
    assert _attrs(core)["sessao"] == 1


def test_arquivar_e_devolver_limpam_a_sessao_e_o_bloqueio() -> None:
    core = _doing()
    _open(core)
    _act(core, "gerente", "archive_ticket", {"target": TICKET}, HUMAN["id"])
    attrs = _attrs(core)
    assert (attrs["estado"], attrs["sessao"]) == ("arquivado", None)
    assert _rejected(_close(core, "pausa"))["reason"] == "no_ticket"


def test_os_fatos_da_sessao_cabem_no_contrato() -> None:
    from campsverso_adapters import ContractValidator

    core = _doing()
    facts = _open(core, model="claude-opus-5-5")
    _close(core, "pausa", diff_sha256=_sha("a"), tests_passed=1)
    _open(core)
    note = {"did": "Nada mudou.", "mechanical": True}
    facts += _close(
        core, "falha", note=note, diff_sha256=_sha("a"), tests_passed=1, cost_usd=0.5, reason="x"
    )
    facts += _reflect(core, "estacionar", model="claude-sonnet-5-5")
    validator = ContractValidator()
    checked = [f for f in facts if f.type.startswith("campsverso.office.")]
    assert {f.type for f in checked} == {
        "campsverso.office.session.opened.v1",
        "campsverso.office.session.closed.v1",
        "campsverso.office.limit.reached.v1",
        "campsverso.office.ticket.stuck.v1",
        "campsverso.office.reflection.chosen.v1",
        "campsverso.office.ticket.parked.v1",
    }
    for n, fact in enumerate(checked):
        kind = fact.type.removeprefix("campsverso.office.")
        envelope = {
            "specversion": "1.0",
            "id": f"01a12d2b-6c90-7a00-8b16-1a2b3c4d5f{n:02d}",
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
            "visibility": "observer" if ".limit." in fact.type else "world",
            "data": dict(fact.data),
        }
        assert list(validator.validate(envelope)) == [], fact.type
