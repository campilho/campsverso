"""A equipe que o mundo escolhe (o M38, ADR-0110): os parâmetros do arquivo do mundo dizem os devs,
as funções e as mesas; sem eles, o mundo nasce com os de sempre."""

from typing import Any

import pytest

from campsverso_kernel.loader import build_world
from campsverso_office_campsverso_sim.cartridge import team_of

SIX: dict[str, Any] = {
    "elenco": ["tiago", "rafael", "livia", "mei"],
    "funcoes": {"tiago": ["programar", "testar", "tela"], "rafael": ["planejar", "programar"]},
    "mesas": {"rafael": "mesa-3", "mei": "mesa-7"},
}


def test_sem_parametros_nasce_a_equipe_de_sempre() -> None:
    definition = build_world("office_campsverso", map_variant="fos")
    assert sorted(definition.avatars) == ["gerente", "kenji", "livia", "tiago", "vigia"]
    assert definition.data["office"]["functions"]["tiago"] == ["planejar", "programar"]


def test_o_mundo_escolhe_os_devs_as_funcoes_e_as_mesas() -> None:
    definition = build_world("office_campsverso", map_variant="fos", parameters=SIX)
    assert sorted(definition.avatars) == ["gerente", "livia", "mei", "rafael", "tiago", "vigia"]
    functions = definition.data["office"]["functions"]
    assert functions["tiago"] == ["programar", "testar", "tela"]
    assert functions["rafael"] == ["planejar", "programar"]
    assert functions["mei"] == ["programar"]  # da ficha, que o mundo não troca
    owners = {
        k: v.attributes.get("dono") for k, v in definition.spawns.items() if k.startswith("mesa-")
    }
    assert owners["mesa-3"] == "rafael"  # a mesa do Kenji
    assert owners["mesa-7"] == "mei"
    assert definition.spawns["mesa"].attributes["dono"] == "tiago"
    assert definition.spawns["mesa-3"].display_name == "Mesa do Rafael"
    assert definition.spawns["mesa-7"].display_name == "Mesa da Mei"
    assert "dono" not in definition.spawns["mesa-6"].attributes


@pytest.mark.parametrize(
    ("parameters", "message"),
    [
        ({"elenco": []}, "lista dos devs"),
        ({"elenco": ["tiago", "ana"]}, "não são devs do elenco"),
        ({"elenco": ["tiago"], "funcoes": {"livia": ["tela"]}}, "quem não está no elenco"),
        ({"elenco": ["tiago"], "cor": "azul"}, "desconhecidos"),
    ],
)
def test_os_parametros_errados_param_a_carga(parameters: dict[str, Any], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        build_world("office_campsverso", map_variant="fos", parameters=parameters)


def test_os_parametros_vazios_sao_a_equipe_de_sempre() -> None:
    assert not team_of({}).chosen
