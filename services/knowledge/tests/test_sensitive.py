"""O que fica retido na Revisão (o M36, ADR-0107). Os números são inventados ou de exemplo público:
passam na conta dos dígitos e não são de ninguém."""

import pytest

from campsverso_knowledge.sensitive import sensitive
from campsverso_ports import Section


@pytest.mark.parametrize(
    ("text", "warning"),
    [
        ("CPF 529.982.247-25", "um CPF"),
        ("cpf: 52998224725.", "um CPF"),
        ("CNPJ 11.222.333/0001-81", "um CNPJ"),
        ("CNPJ 12.ABC.345/01DE-35", "um CNPJ"),  # o de letras, o exemplo da Receita
        ("cartão 4111 1111 1111 1111", "um número de cartão"),
        ("AKIA" + "ABCDEFGHIJKLMNOP", "o que parece uma chave de acesso"),
        ("-----BEGIN " + "PRIVATE KEY-----", "o que parece uma chave de acesso"),
    ],
)
def test_o_dado_sensivel_e_achado_e_nao_aparece_no_aviso(text: str, warning: str) -> None:
    assert sensitive([Section("página 3", f"antes {text} depois")]) == (f"{warning}, em página 3",)
    assert sensitive([Section("", text)]) == (warning,)


@pytest.mark.parametrize(
    "text",
    [
        "529.982.247-26",  # o dígito não confere
        "111.111.111-11",
        "o telefone é 11 98888-7777",
        "o commit 8155b3334455667788990011223344556677889a",
        "2026-12-19T13:00:00 e 2026-12-20T13:00:00",
        "4111 1111 1111 1112",
        "o pedido 00000000000000",
    ],
)
def test_um_numero_qualquer_nao_retem(text: str) -> None:
    assert sensitive([Section("", text)]) == ()
