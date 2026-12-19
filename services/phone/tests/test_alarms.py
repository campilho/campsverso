"""Os alarmes da linha (o M29, ADR-0098; o plano, §5): o teto de gasto, pelo sinal da guarda, e a
troca recusada, a volta e o laço de quedas, pelo diário do supervisor."""

from typing import Any

from campsverso_phone.alarms import Alarm, budget_alarms, supervisor_alarm, ticket_number, usd


def _pulse(*exceeded: str, **extra: Any) -> dict[str, Any]:  # o `near` vem no extra
    return {
        "type": "campsverso.live.budget.v1",
        "worldid": "office-campsverso-04",
        "limits": {"usd_per_sim_day": 12.0, "usd_per_ticket": 3.0, "usd_total": 40.0},
        "spent_total_usd": 40.5,
        "spent_day_usd": 12.4,
        "day": 4,
        "exceeded": list(exceeded),
        "pulse_seconds": 5,
        "sent_at": "2026-12-05T13:00:00.000Z",
    } | extra


def test_os_dolares_e_o_numero_do_pedido_como_a_tela_os_diz() -> None:
    assert (usd(12.4), usd(0), usd(40)) == ("US$ 12,40", "US$ 0,00", "US$ 40,00")
    assert (ticket_number("pedido-004"), ticket_number("pedido-120")) == ("4", "120")
    assert ticket_number("outro") == "outro"


def test_cada_teto_estourado_e_um_alarme_com_a_chave_dele() -> None:
    day, total, ticket = budget_alarms(_pulse("day", "total", "pedido-004"))
    assert day == Alarm(
        "teto:dia:4:12.0",
        "Bateu o teto do dia: US$ 12,40 de US$ 12,00. As mentes ficam desligadas até amanhã, e a "
        "rotina conduz os devs.",
    )
    assert total.key == "teto:total:40.0"
    assert "US$ 40,50 de US$ 40,00" in total.text
    assert ticket == Alarm(
        "teto:pedido-004:3.0",
        "Bateu o teto do pedido 4 (US$ 3,00 por pedido): o dev o estacionou. Para seguir, suba o"
        " teto do pedido na tela do operador e solte o pedido 4 no quadro; para encerrar, arquive.",
    )
    assert budget_alarms(_pulse()) == []


def test_no_escritorio_que_para_as_sessoes_o_teto_do_dia_diz_isso() -> None:
    """O M32, §5 (`pause_sessions`): as sessões param, e a conversa segue."""
    day, total = budget_alarms(_pulse("day", "total"), hold=True)
    assert day.text.endswith("As sessões dos devs param até amanhã, e a conversa segue.")
    assert total.text.endswith("As sessões dos devs param até o teto subir, na tela do operador.")


def test_aos_80_por_cento_cada_teto_avisa_uma_vez_com_o_que_fazer() -> None:
    day, total, ticket = budget_alarms(_pulse(near=["day", "total", "pedido-004"]))
    assert day == Alarm(
        "quase:dia:4:12.0",
        "O gasto do dia chegou a US$ 12,40 de US$ 12,00 (80%). Para subir o teto, use a tela do"
        " operador; o /parar desliga as mentes.",
    )
    assert total.key == "quase:total:40.0"
    assert ticket.key == "quase:pedido-004:3.0"
    assert ticket.text.startswith("O pedido 4 passou de 80% do teto dele (US$ 3,00), sem entrega.")


def test_o_teto_que_sobe_e_estoura_de_novo_e_outra_chave() -> None:
    (before,) = budget_alarms(_pulse("total"))
    (after,) = budget_alarms(_pulse("total", limits={"usd_per_sim_day": 12.0, "usd_total": 60.0}))
    assert before.key != after.key


def test_a_troca_recusada_diz_onde_e_nao_diz_o_motivo() -> None:
    entry = {
        "at": "2026-12-05T10:00:00-03:00",
        "step": "recusou",
        "commit": "4be1c0ffee",
        "at_step": "fumaca",
        "reason": "Traceback ... /Users/alguem/segredo",
    }
    assert supervisor_alarm(entry) == Alarm(
        "supervisor:recusou:4be1c0f",
        "A versão 4be1c0f foi recusada na fumaça, e o escritório segue na versão de antes.",
    )


def test_a_volta_diz_so_a_causa_antes_dos_dois_pontos() -> None:
    entry = {
        "at": "2026-12-05T10:05:00-03:00",
        "step": "voltou",
        "commit": "4be1c0ffee",
        "to": "9d3e2a1bad",
        "reason": "não subiu: OSError /Users/alguem/x",
    }
    alarm = supervisor_alarm(entry)
    assert alarm is not None
    assert alarm.text == (
        "A versão 4be1c0f falhou ao subir (não subiu), e o escritório voltou para a 9d3e2a1."
    )
    assert alarm.key == "supervisor:voltou:4be1c0f:2026-12-05T10:05:00-03:00"


def test_o_laco_de_quedas_avisa_e_o_resto_do_diario_nao() -> None:
    loop = supervisor_alarm(
        {"at": "2026-12-05T10:00:00-03:00", "step": "laco_de_quedas", "window": 600.0}
    )
    assert loop is not None
    assert "por 10 minutos" in loop.text
    quiet = ("caiu", "reiniciou", "trocou", "subiu", "ci_vermelho", "sem_origem", "servico_caiu")
    for step in quiet:
        assert supervisor_alarm({"at": "2026-12-05T10:00:00-03:00", "step": step}) is None


def test_o_servico_fora_e_a_dependencia_avisam_com_o_texto_do_supervisor() -> None:
    """ADR-0100: o texto vem da linha do diário, o mesmo das telas. A queda da própria central e a
    falta leve ficam só nas telas."""
    at = "2026-12-07T22:00:00-03:00"
    out = supervisor_alarm(
        {"at": at, "step": "servico_fora", "service": "codehost", "text": "O publicador caiu."}
    )
    assert out == Alarm(f"supervisor:fora:codehost:{at}", "O publicador caiu.")
    own = {"at": at, "step": "servico_fora", "service": "phone", "text": "A central caiu."}
    assert supervisor_alarm(own) is None
    missing = {"at": at, "step": "faltou", "what": "docker", "text": "O Docker não responde."}
    assert supervisor_alarm(missing) == Alarm(
        f"supervisor:faltou:docker:{at}", "O Docker não responde."
    )
    back = {"at": at, "step": "voltou_a_ter", "what": "docker", "text": "O Docker voltou."}
    assert supervisor_alarm(back) == Alarm(
        f"supervisor:voltou_a_ter:docker:{at}", "O Docker voltou."
    )
    light = {**missing, "what": "telegram", "light": True}
    assert supervisor_alarm(light) is None
    assert supervisor_alarm({"at": at, "step": "faltou", "what": "docker"}) is None  # sem texto


def test_o_teto_do_projeto_avisa_aos_80_e_aos_100_com_o_gasto() -> None:
    """O M35 (ADR-0106, decisão 9)."""
    money = {"projeto-ficha": {"spent_usd": 20.5, "limit_usd": 25.0}}
    (near,) = budget_alarms(_pulse(near=["projeto-ficha"], projects=money))
    assert near == Alarm(
        "quase:projeto-ficha:25.0",
        "O projeto ficha chegou a US$ 20,50 de US$ 25,00 (80%). Aos 100%, as sessões dele param."
        " Para subir o teto do projeto, mande /teto 40, com o valor em dólares.",
    )
    money = {"projeto-ficha": {"spent_usd": 25.2, "limit_usd": 25.0}}
    (over,) = budget_alarms(_pulse("projeto-ficha", projects=money))
    assert over.key == "teto:projeto-ficha:25.0"
    assert over.text.startswith("Bateu o teto do projeto ficha: US$ 25,20 de US$ 25,00.")


def test_a_homologacao_vai_ao_telefone_com_a_foto_ou_com_o_passo_que_falhou() -> None:
    about = {"at": "2026-12-19T10:00:00-03:00", "project": "projeto-ficha", "title": "A ficha"}
    passed = supervisor_alarm(
        {
            **about,
            "step": "homologou",
            "head": "abcdef0123",
            "url": "http://127.0.0.1:8767",
            "photo": "/fotos/a.png",
        }
    )
    assert passed == Alarm(
        "homologacao:passou:abcdef0",
        "O projeto A ficha passou na homologação (abcdef0). Para testar, abra "
        "http://127.0.0.1:8767 no Mac do escritório.",
        "/fotos/a.png",
    )
    failed = supervisor_alarm(
        {
            **about,
            "step": "nao_homologou",
            "head": "abcdef0123",
            "failed_step": "os testes da tela",
            "report": "segredo de um comando",
        }
    )
    assert failed is not None
    assert "falhou em os testes da tela" in failed.text
    assert "segredo" not in failed.text
    assert failed.photo is None
