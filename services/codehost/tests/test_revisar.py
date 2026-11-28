"""O revisor à mão (ADR-0083, parte 3): a escolha de um dos revisores do mundo."""

from pathlib import Path

import pytest

from campsverso_adapters import load_world
from campsverso_codehost.main import dev_models
from campsverso_codehost.revisar import choose, dev_model

ROOT = Path(__file__).resolve().parents[3]
WORLD = ("openai/gpt-6.2-astra", "google/gemini-4-neon")


def test_sem_escolha_valem_os_revisores_do_mundo_na_ordem() -> None:
    assert choose(WORLD, None) == WORLD


def test_o_revisor_escolhido_e_o_unico() -> None:
    # O Kenji programa com o Astra: o revisor de outra família é o Gemini (28/nov).
    assert choose(WORLD, "google/gemini-4-neon") == ("google/gemini-4-neon",)


def test_um_revisor_fora_do_mundo_e_recusado() -> None:
    with pytest.raises(ValueError, match="não é um revisor do mundo"):
        choose(WORLD, "anthropic/claude-haiku-5.5")


def test_o_modelo_do_dev_vem_da_ficha_ou_do_padrao_do_mundo() -> None:
    models = {"kenji": "gpt-6.2-astra", "tiago": "claude-opus-5-5"}
    assert dev_model({}, "kenji", models) == "gpt-6.2-astra"
    assert dev_model({"model": "claude-opus-5-5"}, "kenji", models) == "claude-opus-5-5"
    assert dev_model({}, None, models) is None  # uma entrega publicada antes de 28/nov


def test_o_padrao_de_cada_dev_e_o_modelo_das_maos_ou_o_da_mente() -> None:
    world = load_world(ROOT / "config/worlds/office-campsverso-03.yaml")
    assert dev_models(world.minds) == {"tiago": "claude-opus-5-5", "kenji": "gpt-6.2-astra"}
