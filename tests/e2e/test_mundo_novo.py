"""`make mundo-novo` (ADR-0094; ADR-0096, decisões 12 e 11 do adendo): a memória do Tiago e do Kenji
passa do mundo 03 para o 04 com a data de cada lembrança, e a cópia vale uma vez."""

from pathlib import Path

import pytest

from campsverso_adapters import SqliteMemory, load_world
from campsverso_ports import Episode
from campsverso_testkit import mundo_novo

WEEK = 7 * 24 * 3600 * 4  # sete dias em ticks de 250 ms


def test_do_mundo_03_para_o_04_a_memoria_anda_sete_dias() -> None:
    old = load_world(mundo_novo.WORLDS / "office-campsverso-03.yaml")
    new = load_world(mundo_novo.WORLDS / "office-campsverso-04.yaml")
    assert mundo_novo.shift(old, new) == (-WEEK, -7)
    assert mundo_novo.shift(old, old) == (0, 0)


def test_do_mundo_04_para_o_05_com_a_sala_do_fos() -> None:
    old = load_world(mundo_novo.WORLDS / "office-campsverso-04.yaml")
    new = load_world(mundo_novo.WORLDS / "office-campsverso-05.yaml")
    assert mundo_novo.shift(old, new) == (-3 * WEEK, -21)
    assert (new.map, new.organization, old.organization) == ("fos", "campsverso", None)
    assert new.memories_from[-1] == old.worldid  # o FOS lê o que eles aprenderam antes
    assert new.devs == old.devs


def test_a_copia_de_quem_continua_e_so_uma_vez(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    for dev in ("tiago", "kenji"):
        memory = SqliteMemory(tmp_path / "office-campsverso-03" / "memory" / f"{dev}.sqlite")
        # Terça, 24/nov, às 09:00 no mundo 03 (que começa na segunda, 16/nov): o dia 9.
        tick = (8 * 24 + 9) * 3600 * 4
        memory.record(Episode(tick, 9, f"{dev} chegou", 3, "x", (), "2026-11-24T09:00:00-03:00"))
        memory.close()
    worlds = ["--de", "office-campsverso-03", "--para", "office-campsverso-04"]
    argv = [*worlds, "--quem", "tiago,kenji"]
    assert mundo_novo.main([*argv, "--data-dir", str(tmp_path)]) == 0
    assert "-2419200 ticks, -7 dias" in capsys.readouterr().out
    moved = SqliteMemory(tmp_path / "office-campsverso-04" / "memory" / "kenji.sqlite")
    (episode,) = moved.episodes(2)  # no mundo 04, que começa em 23/nov, a terça é o dia 2
    assert (episode.tick, episode.text) == ((24 + 9) * 3600 * 4, "kenji chegou")
    moved.close()
    assert not (tmp_path / "office-campsverso-04" / "memory" / "livia.sqlite").exists()
    with pytest.raises(SystemExit, match="vale uma vez"):
        mundo_novo.main([*argv, "--data-dir", str(tmp_path)])
    with pytest.raises(SystemExit, match="sem a memória de origem"):
        mundo_novo.main([*worlds, "--quem", "livia", "--data-dir", str(tmp_path)])
