"""As mãos do pedido no PR e na revisão (ADR-0100, decisão 6): os fatos entram, as linhas saem."""

from typing import Any

from campsverso_codehost.hands import ANSWERED, EXPIRED, RAISED, Hand, apply, written


def _hand(number: int, **extra: Any) -> dict[str, Any]:
    return {
        "hand_id": f"mao-{number:03d}",
        "number": number,
        "avatar_id": "kenji",
        "ticket_id": "pedido-013",
        "ticket_number": 13,
        **extra,
    }


def test_as_maos_respondidas_pelo_quadro_pelo_telefone_e_as_que_venceram() -> None:
    hands: dict[str, dict[str, Hand]] = {}
    question = "O resumo sai às 18:00\nou às 19:00?"
    apply(hands, RAISED, _hand(1, question=question, options=["18:00", "19:00"]))
    apply(hands, ANSWERED, _hand(1, by="gerente", channel="phone", answer="18:00", option=1))
    apply(hands, RAISED, _hand(2, question="Ponho os nomes da tela?", fallback="Ponho os ids."))
    apply(hands, EXPIRED, _hand(2, outcome="fallback"))
    apply(hands, RAISED, _hand(3, question="Apago o teste velho?"))
    apply(
        hands,
        ANSWERED,
        _hand(
            3,
            by="gerente",
            channel="screen",
            answer="Não apague.",
            controller={"type": "llm", "id": "llm/gerente"},
        ),
    )
    apply(hands, RAISED, _hand(4, question="Sigo sem o robô?"))
    apply(hands, EXPIRED, _hand(4, outcome="dropped"))
    apply(hands, RAISED, _hand(5, question="E o fuso?"))
    assert not apply(hands, "campsverso.office.hand.phoned.v1", _hand(5))  # não muda nada
    assert written(hands["pedido-013"], {"kenji": "Kenji"}) == [
        '1. Kenji perguntou: "O resumo sai às 18:00 ou às 19:00?" Opções: 18:00; 19:00.',
        '   Respondeu o gerente, pelo telefone: "18:00"',
        '2. Kenji perguntou: "Ponho os nomes da tela?"',
        '   Ninguém respondeu; seguiu por: "Ponho os ids."',
        '3. Kenji perguntou: "Apago o teste velho?"',
        '   Respondeu a mente do gerente, pelo quadro: "Não apague."',
        '4. Kenji perguntou: "Sigo sem o robô?"',
        "   Ninguém respondeu, e o dev largou o pedido.",
        '5. Kenji perguntou: "E o fuso?"',
        "   Sem resposta até a entrega.",
    ]


def test_a_resposta_sem_a_pergunta_fica_de_fora_e_sem_maos_nenhuma_linha() -> None:
    hands: dict[str, dict[str, Hand]] = {}
    apply(hands, ANSWERED, _hand(1, by="gerente", channel="screen", answer="Sim."))
    assert written(hands["pedido-013"]) == []
    assert written({}) == []
