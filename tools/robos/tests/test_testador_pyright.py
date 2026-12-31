import json
import subprocess
import tempfile
from collections.abc import Sequence
from pathlib import Path

import pytest

from tools.robos import testador
from tools.robos.testador import _matches, pyright_files, pyright_summary

_ROOT = Path(__file__).resolve().parents[3]
_LIB_FILE = _ROOT / "libs/ports/src/campsverso_ports/hands.py"
_ROBOT_FILE = _ROOT / "tools/robos/testador.py"


def _report(*errors: tuple[Path, int, str]) -> str:
    diagnostics = [
        {
            "file": str(file),
            "severity": "error",
            "rule": rule,
            "range": {"start": {"line": line, "character": 0}},
        }
        for file, line, rule in errors
    ]
    return json.dumps({"generalDiagnostics": diagnostics})


def test_pyright_gives_line_of_type_error() -> None:
    seen: list[Sequence[str]] = []

    def runner(files: Sequence[str]) -> tuple[int, str]:
        seen.append(files)
        return 1, _report((_LIB_FILE, 9, "reportAssignmentType"))

    result = pyright_summary([str(_LIB_FILE)], runner)
    assert result == (
        "pyright: 1 erro(s); primeiro: "
        "libs/ports/src/campsverso_ports/hands.py:10 reportAssignmentType"
    )
    assert seen == [[str(_LIB_FILE)]]


def test_pyright_passes_clean_file() -> None:
    assert pyright_summary([str(_LIB_FILE)], lambda files: (0, _report())) == "pyright: passou"


def test_pyright_skips_files_outside_include() -> None:
    def runner(files: Sequence[str]) -> tuple[int, str]:
        raise AssertionError("não devia rodar")

    assert pyright_files([str(_ROBOT_FILE)]) == []
    assert pyright_summary([str(_ROBOT_FILE)], runner) == "pyright: nenhum arquivo coberto"


def test_pyright_skips_excluded_fixture() -> None:
    fixture = _ROOT / "tests/fixtures/oficina/tools/robos/testador.py"
    assert pyright_files([str(fixture)]) == []


def test_pyright_never_passes_on_garbage_output() -> None:
    result = pyright_summary([str(_LIB_FILE)], lambda files: (1, "boom"))
    assert result.startswith("pyright: não consegui rodar")


def test_pyright_never_passes_on_nonzero_exit() -> None:
    result = pyright_summary([str(_LIB_FILE)], lambda files: (3, _report()))
    assert result != "pyright: passou"


def test_pyright_ignores_stderr_warning_when_stdout_is_valid_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    warning = "DeprecationWarning: aviso qualquer no stderr\n"
    responses = iter(
        [
            subprocess.CompletedProcess([], 0, stdout=_report(), stderr=warning),
            subprocess.CompletedProcess(
                [],
                1,
                stdout=_report((_LIB_FILE, 9, "reportAssignmentType")),
                stderr=warning,
            ),
        ]
    )

    def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        return next(responses)

    monkeypatch.setattr(testador.subprocess, "run", fake_run)

    assert pyright_summary([str(_LIB_FILE)]) == "pyright: passou"
    assert pyright_summary([str(_LIB_FILE)]) == (
        "pyright: 1 erro(s); primeiro: "
        "libs/ports/src/campsverso_ports/hands.py:10 reportAssignmentType"
    )


def test_pyright_failure_shows_start_of_stderr_when_json_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    long_err = "erro " * 50
    responses = iter(
        [
            subprocess.CompletedProcess(
                [], 2, stdout="", stderr="No module named pyright\ndetalhe na segunda linha\n"
            ),
            subprocess.CompletedProcess([], 2, stdout="", stderr=long_err),
        ]
    )

    def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        return next(responses)

    monkeypatch.setattr(testador.subprocess, "run", fake_run)

    result = pyright_summary([str(_LIB_FILE)])
    assert result == (
        "pyright: não consegui rodar (código 2): No module named pyright detalhe na segunda linha"
    )

    truncated = pyright_summary([str(_LIB_FILE)])
    assert truncated.startswith("pyright: não consegui rodar (código 2): erro erro")
    assert truncated.endswith("…")
    assert "\n" not in truncated


def test_pyright_real_flags_type_error_and_passes_clean_file() -> None:
    with tempfile.TemporaryDirectory(dir=_ROOT / "tests", prefix="_tmp_pyright_") as tmp:
        tmp_dir = Path(tmp)
        bad = tmp_dir / "bad.py"
        bad.write_text('ok: int = 1\nbad: int = "errado"\n')
        clean = tmp_dir / "clean.py"
        clean.write_text("def double(n: int) -> int:\n    return n * 2\n")

        rel_bad = bad.relative_to(_ROOT).as_posix()
        assert pyright_summary([str(bad)]) == (
            f"pyright: 1 erro(s); primeiro: {rel_bad}:2 reportAssignmentType"
        )
        assert pyright_summary([str(clean)]) == "pyright: passou"

    assert not tmp_dir.exists()


def test_matches_double_star_with_wildcard() -> None:
    assert _matches("x/a.py", "**/x/*.py")
    assert _matches("a/x/b.py", "**/x/*.py")
    assert _matches("a/b/x/c.py", "**/x/*.py")
    assert not _matches("a/x/sub/b.py", "**/x/*.py")
    assert not _matches("a/y/b.py", "**/x/*.py")
    assert not _matches("a/x/b.txt", "**/x/*.py")


def test_matches_single_star() -> None:
    assert _matches("libs/foo.py", "libs/*.py")
    assert _matches("libs/ports/tests/a.py", "libs/*/tests")
    assert not _matches("libs/sub/foo.py", "libs/*.py")
    assert not _matches("libs/ports/sub/tests/a.py", "libs/*/tests")


def test_matches_question_mark() -> None:
    assert _matches("libs/a1.py", "libs/a?.py")
    assert not _matches("libs/a12.py", "libs/a?.py")
    assert not _matches("libs/a.py", "libs/a?.py")
    assert not _matches("libs/a/1.py", "libs/a?.py")


def test_matches_prefix_and_middle_double_star() -> None:
    assert _matches("libs/ports/hands.py", "libs")
    assert not _matches("libs2/ports/hands.py", "libs")
    assert _matches("a/b.py", "a/**/b.py")
    assert _matches("a/c/d/b.py", "a/**/b.py")
    assert not _matches("a/bxpy", "a/b.py")


def test_matches_dot_and_dot_slash() -> None:
    assert _matches("libs/ports/hands.py", ".")
    assert _matches("libs/ports/hands.py", "./")
    assert _matches("libs/ports/hands.py", "././")
    assert _matches("libs/ports/hands.py", "./libs/")
    assert not _matches("", ".")
    assert not _matches("", "./")
    assert not _matches("libs/ports/hands.py", "")
