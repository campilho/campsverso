"""O revisor à mão (ADR-0083, parte 3): a escolha de um dos revisores do mundo."""

import pytest

from campsverso_codehost.revisar import choose

WORLD = ("openai/gpt-6.2-astra", "google/gemini-4-neon")


def test_sem_escolha_valem_os_revisores_do_mundo_na_ordem() -> None:
    assert choose(WORLD, None) == WORLD


def test_o_revisor_escolhido_e_o_unico() -> None:
    # O Kenji programa com o Astra: o revisor de outra família é o Gemini (28/nov).
    assert choose(WORLD, "google/gemini-4-neon") == ("google/gemini-4-neon",)


def test_um_revisor_fora_do_mundo_e_recusado() -> None:
    with pytest.raises(ValueError, match="não é um revisor do mundo"):
        choose(WORLD, "anthropic/claude-haiku-5.5")
