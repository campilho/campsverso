"""A raiz de composição do supervisor (ADR-0083)."""

from campsverso_supervisor.main import LINKS


def test_cada_worktree_ve_a_chave_e_os_programas_fixados() -> None:
    # As pilhas rodam dentro da worktree viva, e a mente procura as mãos de fora no `.tools/bin`
    # dela (ADR-0093): sem o link, o Kenji não acharia o Codex.
    assert LINKS == ("privado", ".tools")
