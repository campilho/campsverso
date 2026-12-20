"""As pessoas de um mundo novo nas permissões do NATS (ADR-0109)."""

from pathlib import Path

import pytest

from campsverso_adapters.nats_cast import cast_of, render

CONF, WORLDS = Path("config/nats/nats.conf"), Path("config/worlds")


def _world(folder: Path, text: str) -> Path:
    (folder / "novo.yaml").write_text(text, encoding="utf-8")
    return folder


def test_os_mundos_de_hoje_nao_mudam_o_nats_conf() -> None:
    assert render(CONF, WORLDS) == CONF.read_text(encoding="utf-8")


def test_a_pessoa_nova_ganha_as_linhas_do_vizinho_so_no_papel_dela(tmp_path: Path) -> None:
    _world(tmp_path, "avatar: rita\nhelpers: {avatars: [porteiro]}\nminds: {rita: {}}\n")
    before, after = CONF.read_text(encoding="utf-8"), render(CONF, tmp_path)
    # Duas linhas por papel: criar o consumidor e ouvir. A Rita tem dois papéis.
    assert (after.count(".agent.rita.>"), after.count(".agent.porteiro.>")) == (4, 2)
    blocks = {b.split("\n", 1)[0].strip(): b for b in after.split("user: ")[1:]}
    assert "rita" in blocks["controller"]
    assert "rita" in blocks["mind"]
    assert "rita" not in blocks["helpers"]
    assert "porteiro" in blocks["helpers"]
    # Só entraram linhas do `agent` das duas: sem elas, o texto é o de antes.
    for name in ("rita", "porteiro"):
        for subject in ("$JS.API.CONSUMER.CREATE.AGENT.*.campsverso.*", "campsverso.*"):
            after = after.replace(f', "{subject}.agent.{name}.>"', "")
    assert after == before


@pytest.mark.parametrize("name", ["'*'", "'>'", "'a.b'", "'x\"'"])
def test_um_curinga_no_lugar_de_um_nome_e_recusado(tmp_path: Path, name: str) -> None:
    with pytest.raises(ValueError, match="não é o id de um avatar"):
        cast_of(_world(tmp_path, f"avatar: {name}\n"))
