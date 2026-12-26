"""A raiz de composição do supervisor (ADR-0083)."""

import json
from pathlib import Path

import pytest

from campsverso_supervisor.main import (
    LINKS,
    _parse,  # pyright: ignore[reportPrivateUsage]
    settle,
    world_source,
)
from campsverso_supervisor.state import (
    LanWithoutLoginError,
    OtherWorldError,
    State,
    remember,
)


def test_cada_worktree_ve_a_chave_e_os_programas_fixados() -> None:
    # As pilhas rodam dentro da worktree viva, e a mente procura as mãos de fora no `.tools/bin`
    # dela (ADR-0093): sem o link, o Kenji não acharia o Codex.
    assert LINKS == ("privado", ".tools")


# ------------------------------------------------- o mundo e as mentes lembrados (o 5/dez)

W03, W04 = "config/worlds/office-campsverso-03.yaml", "config/worlds/office-campsverso-04.yaml"
MINDS = "tiago_escritorio,kenji_escritorio,livia_escritorio"


def _worlds(repo: Path, *names: str) -> Path:
    folder = repo / "config" / "worlds"
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        (folder / f"{name}.yaml").write_text(f"worldid: {name}\n")
    return repo


def test_a_primeira_subida_anota_o_mundo_mais_novo_e_as_mentes(tmp_path: Path) -> None:
    repo = _worlds(tmp_path / "repo", "office-campsverso-03", "office-campsverso-demo")
    argv = ["--repo", str(repo), "--home", str(tmp_path / "vivo")]
    args = _parse([*argv, "--mind", MINDS])
    settle(args)
    assert (args.world, args.mind) == (W03, MINDS)
    # Um mundo novo no repositório não troca o do escritório que já vive: ele fica no anotado.
    _worlds(repo, "office-campsverso-04")
    args = _parse(argv)
    settle(args)
    assert (args.world, args.mind) == (W03, MINDS)


def test_a_primeira_subida_sem_mundo_nenhum_e_recusada() -> None:
    with pytest.raises(ValueError, match="precisa de um mundo"):
        remember(State(), None, MINDS)


def test_a_subida_sem_nada_repete_a_ultima() -> None:
    # O 5/dez: depois do reinício, o `make escritorio` sem o mundo nem as mentes.
    state = State(commit="45ddef1", rejected=["d51ccb8"], world=W04, mind=MINDS)
    remember(state, None, None)
    assert (state.world, state.mind, state.rejected) == (W04, MINDS, ["d51ccb8"])


def test_outro_mundo_so_com_a_troca_pedida_que_zera_as_recusas() -> None:
    state = State(commit="45ddef1", rejected=["c61bdd6"], world=W04, mind=MINDS)
    with pytest.raises(OtherWorldError, match="roda o config/worlds/office-campsverso-04"):
        remember(state, W03, None)
    assert (state.world, state.rejected) == (W04, ["c61bdd6"])  # nada mudou
    remember(state, W03, None, switch=True)
    assert (state.world, state.mind, state.rejected) == (W03, MINDS, [])


def test_as_mentes_trocam_ou_desligam() -> None:
    state = State(world=W04, mind=MINDS)
    remember(state, W04, "tiago_escritorio")
    assert state.mind == "tiago_escritorio"
    remember(state, None, None, no_mind=True)
    assert state.mind is None
    remember(state, None, None)
    assert state.mind is None  # desligadas ficam desligadas


def test_a_subida_le_e_grava_o_estado(tmp_path: Path) -> None:
    home = tmp_path / "vivo"
    State(live="b", commit="45ddef1", world=W04, mind=MINDS).save(home / "estado.json")
    args = _parse(["--home", str(home)])
    settle(args)
    assert (args.world, args.mind) == (W04, MINDS)
    args = _parse(["--home", str(home), "--world", W03])
    with pytest.raises(OtherWorldError):
        settle(args)
    settle(_parse(["--home", str(home), "--world", W03, "--trocar-mundo", "--sem-mente"]))
    saved = State.load(home / "estado.json")
    assert (saved.live, saved.commit, saved.world, saved.mind) == ("b", "45ddef1", W03, None)


def test_as_chaves_das_pilhas_vem_do_mundo_da_worktree_viva(tmp_path: Path) -> None:
    """O 6/dez: o checkout principal, atrás do origin/main, não tinha a seção `phone`, e a central
    ficou de fora. O arquivo é o da worktree viva; sem ela, o do repositório de trabalho."""
    home, repo = tmp_path / "vivo", tmp_path / "repo"
    assert world_source(home, repo, W04) == repo / W04
    State(live="b", commit="2dc792e").save(home / "estado.json")
    assert world_source(home, repo, W04) == repo / W04  # a worktree b ainda não existe
    (home / "b" / W04).parent.mkdir(parents=True)
    (home / "b" / W04).write_text("worldid: office-campsverso-04\n")
    assert world_source(home, repo, W04) == home / "b" / W04


# ------------------------------------------------- o login e a rede de casa (o M33, ADR-0104)


def test_o_login_e_a_rede_ficam_desligados_e_lembrados() -> None:
    state = State(world=W04, mind=MINDS)
    remember(state, None, None)
    assert (state.login, state.lan) == (False, False)
    remember(state, None, None, login=True)
    remember(state, None, None)
    assert (state.login, state.lan) == (True, False)  # ligado fica ligado
    remember(state, None, None, lan=True)
    assert state.lan
    remember(state, None, None, login=False, lan=False)
    assert (state.login, state.lan) == (False, False)


def test_a_rede_de_casa_sem_o_login_e_uma_configuracao_errada() -> None:
    state = State(world=W04, mind=MINDS)
    with pytest.raises(LanWithoutLoginError, match="LOGIN=sim"):
        remember(state, None, None, lan=True)
    state = State(world=W04, login=True, lan=True)
    with pytest.raises(OtherWorldError):  # o serviço sai com 0, como no mundo errado
        remember(state, None, None, login=False)


def test_so_lembrar_anota_e_o_estado_antigo_nasce_desligado(tmp_path: Path) -> None:
    home = tmp_path / "vivo"
    path = home / "estado.json"
    State(live="b", commit="45ddef1", world=W04, mind=MINDS).save(path)
    raw = json.loads(path.read_text())
    del raw["login"], raw["lan"]  # o estado.json de antes do M33
    path.write_text(json.dumps(raw))
    args = _parse(["--home", str(home)])
    settle(args)
    assert (args.login, args.rede) == (False, False)
    settle(_parse(["--home", str(home), "--login", "sim", "--rede", "sim", "--so-lembrar"]))
    assert (State.load(path).login, State.load(path).lan) == (True, True)
    assert State.load(path).mind == MINDS
