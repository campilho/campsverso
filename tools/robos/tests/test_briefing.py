from __future__ import annotations

from pathlib import Path

import pytest

from tools.robos import briefing

ACCEPT = "Teste de aceite: o robô aparece na bancada e   devolve o resumo."
REQUEST = f"""Pedido 1: Testador da bancada

O que fazer: ajustar o robô testador para resumir os testes.
{ACCEPT}
"""
NOTES = """- O testador fica em tools/robos.
- O gerente gosta de commits pequenos.
- A chave está no .env do testador.
- Veja data/testador para o testador.
"""
REPO_ROOT = Path(__file__).resolve().parents[3]


def _build() -> str:
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    return briefing.build(REQUEST, NOTES, claude_md, REPO_ROOT)


def _write_files(root: Path, *paths: str) -> None:
    for path in paths:
        file = root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.touch()


def _cited_files(text: str) -> list[str]:
    section = text.split("## Arquivos prováveis\n\n")[1].split("\n\n")[0]
    return [
        line[3:-1] for line in section.splitlines() if line.startswith("- `") and line.endswith("`")
    ]


def test_briefing_is_short_and_keeps_acceptance_verbatim() -> None:
    text = _build()
    assert len(text.splitlines()) <= 150
    assert ACCEPT in text


def test_briefing_cites_an_existing_file(tmp_path: Path) -> None:
    _write_files(tmp_path, "tools/robos/testador.py", "README.md")
    text = briefing.build(REQUEST, NOTES, "", tmp_path)
    assert _cited_files(text) == ["tools/robos/testador.py"]


def test_briefing_has_only_rules_sections() -> None:
    text = _build()
    assert "Módulos só se conhecem por contrato" in text
    assert "**Idioma:**" in text
    assert "Nunca faça" not in text
    assert "## Stack" not in text


def test_briefing_leaves_out_secrets() -> None:
    text = _build()
    notes_part = text.split("## Notas da memória")[1]
    assert "commits pequenos" not in notes_part
    assert "tools/robos" in notes_part
    assert ".env" not in notes_part
    assert "data/" not in notes_part
    files_part = text.split("## Arquivos prováveis")[1].split("## Notas")[0]
    assert "privado/" not in files_part
    assert ".env" not in files_part


def test_briefing_truncates_rules_not_request() -> None:
    long_request = REQUEST + "\n".join(f"linha {i}" for i in range(120))
    claude_md = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    text = briefing.build(long_request, NOTES, claude_md, REPO_ROOT)
    assert len(text.splitlines()) <= 150
    assert ACCEPT in text


def test_briefing_caps_lines_even_without_rules() -> None:
    long_request = REQUEST + "\n".join(f"linha {i}" for i in range(120))
    notes = "\n".join(f"- testador nota {i}" for i in range(15))
    text = briefing.build(long_request, notes, "", REPO_ROOT)
    assert len(text.splitlines()) <= 150
    assert ACCEPT in text


def test_briefing_refuses_request_too_long_alone() -> None:
    huge = REQUEST + "\n".join(f"linha {i}" for i in range(200))
    with pytest.raises(briefing.RequestTooLongError):
        briefing.build(huge, NOTES, "", REPO_ROOT)


def test_forbidden_is_by_path_from_root_not_substring() -> None:
    assert briefing._forbidden_path("data/x.txt")
    assert briefing._forbidden_path("./privado/a")
    assert briefing._forbidden_path(".env.local")
    assert not briefing._forbidden_path("tools/metadata/x.py")
    assert not briefing._forbidden_path("tools/robos/data_utils.py")
    notes = "- tools/metadata/testador.py guarda o testador.\n- veja data/testador."
    kept = briefing.relevant_notes(notes, ["testador"])
    assert kept == ["- tools/metadata/testador.py guarda o testador."]


def test_find_files_prunes_heavy_and_forbidden_dirs(tmp_path: Path) -> None:
    for folder in ("node_modules", ".venv", "data", ".oficina", "src"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "robo.py").write_text("x", encoding="utf-8")
    assert briefing.find_files(tmp_path, ["robo"]) == ["src/robo.py"]


def test_find_files_prunes_generated_dirs_at_any_depth(tmp_path: Path) -> None:
    _write_files(
        tmp_path,
        "dist/robo.py",
        ".hypothesis/robo.py",
        "apps/ui/dist/robo.py",
        "apps/ui/.hypothesis/robo.py",
        "apps/ui/robo.py",
    )
    assert briefing.find_files(tmp_path, ["robo"]) == ["apps/ui/robo.py"]


def test_find_files_prefers_a_mentioned_file(tmp_path: Path) -> None:
    _write_files(tmp_path, "aaa/robo.py", "src/2.md", "src/2.md.py", "lib/robo.py")
    request = "Ajuste o robô em (./src/2.md). Consulte também `lib/`."
    text = briefing.build(request, "", "", tmp_path)
    assert _cited_files(text) == ["src/2.md", "lib/robo.py", "aaa/robo.py"]


def test_find_files_prefers_a_mentioned_directory(tmp_path: Path) -> None:
    _write_files(tmp_path, "src/12/1.py", "src/123/robo_rotina.py", "rotina/robo_rotina.py")
    request = "Ajuste a rotina do robô em src/12."
    text = briefing.build(request, "", "", tmp_path)
    assert _cited_files(text) == ["src/12/1.py", "rotina/robo_rotina.py", "src/123/robo_rotina.py"]


def test_find_files_prefers_keywords_in_the_filename(tmp_path: Path) -> None:
    _write_files(tmp_path, "aaa/robo/rotina/acao.py", "zzz/robo.yaml")
    assert briefing.find_files(tmp_path, ["robô", "rotina"]) == [
        "zzz/robo.yaml",
        "aaa/robo/rotina/acao.py",
    ]


def test_find_files_breaks_ties_by_file_type(tmp_path: Path) -> None:
    _write_files(tmp_path, "a/robo.WEBP", "b/robo.md", "c/robo.yaml", "d/robo.py", "e/test_robo.ts")
    assert briefing.find_files(tmp_path, ["robo"]) == [
        "d/robo.py",
        "e/test_robo.ts",
        "b/robo.md",
        "c/robo.yaml",
        "a/robo.WEBP",
    ]


def test_find_files_limits_and_orders_equal_matches(tmp_path: Path) -> None:
    files = [f"src/robo{i}.py" for i in range(10)]
    _write_files(tmp_path / "ascending", *files)
    _write_files(tmp_path / "descending", *reversed(files))
    assert briefing.find_files(tmp_path / "ascending", ["robo"]) == files[:8]
    assert briefing.find_files(tmp_path / "descending", ["robo"]) == files[:8]


def test_briefing_cites_the_guard_script_before_art_and_profiles(tmp_path: Path) -> None:
    script = "cartridges/office/script/src/campsverso_office_script/scripts.py"
    profile = "cartridges/office_campsverso/fichas/vigia.yaml"
    art = "cartridges/office_campsverso/art/vigia.png"
    _write_files(tmp_path, art, profile, script)
    request = (
        "Pedido 21 (exemplo): Corrigir o vigia do office_campsverso\n\n"
        "O que fazer: revisar a ronda no script em `cartridges/office/script/`. "
        "A ficha do vigia serve de referência."
    )
    text = briefing.build(request, "", "", tmp_path)
    assert _cited_files(text) == [script, profile, art]


def test_find_files_skips_another_checkout_inside_the_tree(tmp_path: Path) -> None:
    # A raiz é um repositório e é varrida; as cópias dentro dela, não.
    (tmp_path / ".git").mkdir()
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "robo.py").write_text("x", encoding="utf-8")
    # Um worktree tem um arquivo `.git`, e o `data/` dele não fica na raiz.
    worktree = tmp_path / ".claude" / "worktrees" / "copia"
    (worktree / "data" / "robo").mkdir(parents=True)
    (worktree / ".git").write_text("gitdir: /outro/lugar\n", encoding="utf-8")
    (worktree / "robo.py").write_text("x", encoding="utf-8")
    (worktree / "data" / "robo" / "robo.py").write_text("x", encoding="utf-8")
    # Um clone tem a pasta `.git`.
    clone = tmp_path / "fora" / "clone"
    (clone / ".git").mkdir(parents=True)
    (clone / "robo.py").write_text("x", encoding="utf-8")
    assert briefing.find_files(tmp_path, ["robo"]) == ["src/robo.py"]


def test_main_refuses_forbidden_inputs(tmp_path: Path) -> None:
    forbidden = REPO_ROOT / "data" / "pedido_x.md"
    assert briefing._read_input(str(forbidden)) is None
    ok = tmp_path / "p.md"
    ok.write_text("oi", encoding="utf-8")
    assert briefing._read_input(str(ok)) == "oi"


def test_main_requires_two_arguments(capsys: object) -> None:
    assert briefing.main([]) == 2
