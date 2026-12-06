"""O `/estado` (o M29, o passo 5): o escritório numa mensagem, só com nomes, números e estados."""

from datetime import datetime
from typing import Any

from campsverso_phone.line import SAO_PAULO
from campsverso_phone.status import LineState, day_left, limits_line, spent_today, status_text
from campsverso_world_view import Projection

NOW = datetime(2026, 12, 5, 20, 4, tzinfo=SAO_PAULO)  # um sábado
NAMES = {"tiago": "Tiago", "livia": "Lívia"}


def _avatar(name: str, inside: bool, **attributes: Any) -> dict[str, Any]:
    entity: dict[str, Any] = {"kind": "avatar", "display_name": name, "attributes": attributes}
    if inside:
        entity["position"] = {"x": 3, "y": 4}
    return entity


def _world(**entities: dict[str, Any]) -> Projection:
    return Projection({"simtime": "2026-12-05T20:04:00-03:00", "day": 12, "entities": entities})


def _guard(**extra: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "type": "campsverso.live.budget.v1",
        "limits": {"usd_per_sim_day": 12.0, "usd_total": 40.0},
        "spent_total_usd": 20.0,
        "spent_day_usd": 1.2,
        "day": 12,
        "exceeded": [],
    }
    return base | extra


def _ticket(state: str, number: int) -> dict[str, Any]:
    return {"kind": "ticket", "attributes": {"estado": state, "numero": number, "titulo": "x"}}


def test_o_estado_diz_quem_esta_os_pedidos_as_maos_o_gasto_e_a_linha() -> None:
    world = _world(
        gerente=_avatar("Camps", True, aberto_pelo_telefone=True),
        tiago=_avatar("Tiago", True),
        livia=_avatar("Lívia", False),
        vigia=_avatar("Vigia", False),
        **{
            "pedido-001": _ticket("a_fazer", 1),
            "pedido-002": _ticket("a_fazer", 2),
            "pedido-003": _ticket("fazendo", 3),
            "pedido-004": _ticket("entregue", 4),
            "pedido-005": _ticket("aceito", 5),
            "mao-001": {
                "kind": "hand",
                "attributes": {"estado": "aberta", "dev": "tiago", "pedido_numero": 3},
            },
            "mao-000": {"kind": "hand", "attributes": {"estado": "respondida", "dev": "livia"}},
        },
    )
    line = LineState(5, 20, quiet=datetime(2026, 12, 5, 22, 0, tzinfo=SAO_PAULO))
    text = status_text(world, _guard(), line, names=NAMES, zone=SAO_PAULO, now=NOW)
    assert text.splitlines() == [
        "Escritório, sábado 05/12 às 20:04.",
        "Na sala: Camps, Tiago.",
        "Aberto pelo telefone: o /fechar manda embora quem ele chamou.",
        "Pedidos: 2 a fazer, 1 fazendo, 1 entregue.",
        "Mãos levantadas: pedido 3 (Tiago).",
        "Gasto do dia: US$ 1,20 de US$ 12,00.",
        "Linha: 5 de 20 mensagens hoje. Quieta até 22:00.",
    ]
    assert "x" not in text.split("\n")[3]  # o título do pedido não vai ao telefone


def test_o_estado_vazio_os_tetos_o_freio_e_o_fusivel() -> None:
    world = _world(vigia=_avatar("Vigia", True))
    guard = _guard(exceeded=["day"], stopped=True)
    blown = LineState(20, 20, blown=NOW)
    text = status_text(world, guard, blown, names=NAMES, zone=SAO_PAULO, now=NOW)
    assert "Na sala: Vigia." in text
    assert "Nenhum pedido aberto no quadro." in text
    assert "Nenhuma mão levantada." in text
    assert (
        "Gasto do dia: US$ 1,20 de US$ 12,00. O teto do dia foi batido: as mentes estão "
        "desligadas. As mentes estão paradas pelo /parar."
    ) in text
    assert text.endswith(
        "Linha: 20 de 20 mensagens hoje. O fusível está aberto: só o /religar a volta."
    )
    silent = status_text(_world(), None, LineState(0, 20), names=NAMES, zone=SAO_PAULO, now=NOW)
    assert "Ninguém na sala." in silent
    assert "Gasto do dia: ainda sem sinal da guarda." in silent


def test_o_estado_conta_as_maos_que_a_mente_do_gerente_respondeu_hoje() -> None:
    """O passo 8: as respondidas pela tela com o controlador `llm`, só as do dia de hoje."""

    def hand(day: int, controller: str | None) -> dict[str, Any]:
        attrs = {"estado": "respondida", "dev": "tiago", "dia": day, "controlador": controller}
        return {"kind": "hand", "attributes": attrs}

    world = _world(
        **{
            "mao-001": hand(12, "llm"),
            "mao-002": hand(12, "llm"),
            "mao-003": hand(12, "human"),
            "mao-004": hand(12, None),  # pelo telefone
            "mao-005": hand(11, "llm"),  # ontem
        }
    )
    text = status_text(world, _guard(), LineState(0, 20), names=NAMES, zone=SAO_PAULO, now=NOW)
    assert "Nenhuma mão levantada. A mente do gerente respondeu 2 mãos hoje." in text
    one = _world(**{"mao-001": hand(12, "llm")})
    text = status_text(one, _guard(), LineState(0, 20), names=NAMES, zone=SAO_PAULO, now=NOW)
    assert "A mente do gerente respondeu 1 mão hoje." in text


def test_o_gasto_de_ontem_nao_conta_hoje() -> None:
    assert spent_today(_guard(day=11), 12) == 0.0
    assert spent_today(_guard(), 12) == 1.2
    assert day_left(_guard(), 12) == 10.8
    assert day_left(_guard(spent_day_usd=13.0), 12) == 0.0
    assert day_left(None, 12) is None


def test_as_travas_do_dia_contam_as_vezes_e_dizem_de_quem() -> None:
    names = {"tiago": "Tiago", "livia": "Lívia"}
    assert limits_line({}, names) == "Nenhuma trava atingida hoje."
    counts = {
        ("mao_por_hora", "livia"): 2,
        ("mao_por_hora", "tiago"): 1,
        ("fusivel_saida", "linha"): 1,
        ("trava_nova", "linha"): 1,
    }
    # A mais vezes primeiro; no empate, pelo nome da trava; a que a central não conhece sai pelo id.
    assert limits_line(counts, names) == (
        "Travas atingidas hoje:\n"
        "- mão acima da cota da hora, 3 vezes (Lívia, Tiago)\n"
        "- fusível da linha, de saída, 1 vez\n"
        "- trava_nova, 1 vez"
    )
