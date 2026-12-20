"""O mapa, a arte e a tela de cada cartucho, achados pela pasta dele (ADR-0109).

Até o M38, o `config/env/local.yaml` listava tudo à mão: um cartucho novo pedia uma mudança num
arquivo que o dev da oficina não pode tocar. As duas listas abaixo são as de então.
"""

from pathlib import Path

import pytest

from campsverso_adapters.cartridge_files import CartridgeFiles
from campsverso_kernel.loader import discover, resolve_chain

REPO = Path(__file__).parents[3]
FILES = CartridgeFiles(REPO / "cartridges")


def _data(cartridge: str) -> str:
    return f"{cartridge}/sim/src/campsverso_{cartridge}_sim/data"


OLD_MAPS = {
    "farm_camps": f"{_data('farm_camps')}/map.tmj",
    "farm_boavista": f"{_data('farm_boavista')}/map.tmj",
    "farm_morada_do_sol": f"{_data('farm_morada_do_sol')}/map.tmj",
    "farm_morada_do_sol-b": f"{_data('farm_morada_do_sol')}/maps/b.tmj",
    "farm_morada_do_sol-c": f"{_data('farm_morada_do_sol')}/maps/c.tmj",
    "farm_morada_do_sol-d": f"{_data('farm_morada_do_sol')}/maps/d.tmj",
    "office_campsverso": f"{_data('office_campsverso')}/map.tmj",
    "office_campsverso-reforma": f"{_data('office_campsverso')}/maps/reforma.tmj",
    "office_campsverso-fos": f"{_data('office_campsverso')}/maps/fos.tmj",
}
OLD_ART = {
    "farm_camps": ["farm", "farm_camps"],
    "farm_boavista": ["farm", "farm_camps", "farm_boavista"],
    "farm_morada_do_sol": ["farm", "farm_camps", "farm_boavista", "farm_morada_do_sol"],
    "office_campsverso": ["office", "office_campsverso"],
}


def test_os_mapas_sao_os_da_lista_antiga() -> None:
    found = FILES.maps()
    assert {k: found[k] for k in OLD_MAPS} == {
        k: REPO / "cartridges" / path for k, path in OLD_MAPS.items()
    }


@pytest.mark.parametrize("cartridge", sorted(OLD_ART))
def test_a_arte_e_a_da_lista_antiga_na_mesma_ordem(cartridge: str) -> None:
    assert FILES.art(cartridge) == tuple(
        (layer, REPO / "cartridges" / layer / "art") for layer in OLD_ART[cartridge]
    )


@pytest.mark.parametrize("cartridge", sorted(discover()))
def test_o_cartucho_yaml_diz_a_mesma_cadeia_do_codigo(cartridge: str) -> None:
    """O kernel lê o manifesto do código e o gateway, o `cartucho.yaml`: os dois carregam as mesmas
    camadas, na mesma ordem."""
    chain = [c.manifest.id for c in resolve_chain(cartridge, discover())]
    assert list(FILES.chain(cartridge)) == chain
    assert (REPO / "cartridges" / cartridge / "cartucho.yaml").is_file()


def test_a_tela_vem_do_genero() -> None:
    assert FILES.screen("office_campsverso") == {"frame": "office", "panel": "board"}
    assert FILES.screen("farm_morada_do_sol") == {"frame": "farm", "panel": "farm"}


# ------------------------------------------------------------- um cartucho novo, e os errados


def _cartridge(root: Path, name: str, manifest: str | None, *, maps: tuple[str, ...] = ()) -> Path:
    base = root / name
    data = base / "sim" / "src" / f"campsverso_{name}_sim" / "data"
    (data / "maps").mkdir(parents=True)
    (base / "art").mkdir()
    for path in maps:
        (data / path).write_text("{}", encoding="utf-8")
    if manifest is not None:
        (base / "cartucho.yaml").write_text(manifest, encoding="utf-8")
    return base


def test_um_cartucho_novo_abre_so_com_a_pasta_dele(tmp_path: Path) -> None:
    _cartridge(tmp_path, "office", "extends: []\nscreen: {frame: office, panel: board}\n")
    novo = "extends: [office]\nscreen: {frame: office, panel: catalogo}\n"
    base = _cartridge(tmp_path, "office_novo", novo, maps=("map.tmj", "maps/b.tmj"))
    files = CartridgeFiles(tmp_path)
    assert sorted(files.maps()) == ["office_novo", "office_novo-b"]
    assert [name for name, _ in files.art("office_novo")] == ["office", "office_novo"]
    assert files.art("office_novo")[1][1] == base / "art"
    assert files.screen("office_novo") == {"frame": "office", "panel": "catalogo"}


def test_um_atalho_para_fora_da_pasta_nao_e_servido(tmp_path: Path) -> None:
    """O ramo de um projeto diz o que o gateway serve: um link simbólico não leva a outro lugar."""
    outside = tmp_path / "fora"
    outside.mkdir()
    (outside / "segredo.tmj").write_text("{}", encoding="utf-8")
    folder = tmp_path / "cartridges"
    base = _cartridge(folder, "office_novo", "extends: []\n")
    data = base / "sim" / "src" / "campsverso_office_novo_sim" / "data"
    (data / "map.tmj").symlink_to(outside / "segredo.tmj")
    (base / "art").rmdir()
    (base / "art").symlink_to(outside)
    files = CartridgeFiles(folder)
    assert files.maps() == {}
    assert files.art("office_novo") == ()


@pytest.mark.parametrize(
    ("manifest", "reason"),
    [
        ("- office\n", "pede os campos"),
        ("extends: office\n", "pede uma lista"),
        ("extends: [../office]\n", "não é o nome de um cartucho"),
        ("extends: []\ntela: {}\n", "campo desconhecido: tela"),
        ("screen: {frame: office}\n", "pede frame e panel"),
        ("screen: {frame: office, panel: 3}\n", "pede frame e panel"),
        ("extends: [office_novo]\n", "ciclo"),
    ],
)
def test_um_cartucho_yaml_errado_diz_o_que_esta_errado(
    tmp_path: Path, manifest: str, reason: str
) -> None:
    _cartridge(tmp_path, "office_novo", manifest)
    with pytest.raises(ValueError, match=reason):
        CartridgeFiles(tmp_path).screen("office_novo")


def test_sem_a_pasta_nao_ha_mapa(tmp_path: Path) -> None:
    assert CartridgeFiles(tmp_path / "nada").maps() == {}
