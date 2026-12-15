"""O `make pessoa` (o M33, ADR-0104): a senha pelo terminal, nunca por argumento."""

from collections.abc import Callable
from pathlib import Path

import pytest

from campsverso_adapters import FileIdentity, ScryptCost
from campsverso_gateway.pessoa import run

SMALL = ScryptCost(n=2**10)


def small(path: Path) -> FileIdentity:
    return FileIdentity(path, cost=SMALL)


def asker(*answers: str) -> Callable[[str], str]:
    queue = list(answers)
    return lambda _prompt: queue.pop(0)


def test_cria_a_pessoa_com_a_senha_duas_vezes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    path = tmp_path / "pessoas.json"

    code = run(
        ["ana", "--papel", "player", "--arquivo", str(path)],
        ask=asker("uma senha comprida", "uma senha comprida"),
        identity=small,
    )

    assert code == 0
    assert "criada: ana" in capsys.readouterr().out
    person = small(path).check("ana", "uma senha comprida")
    assert person is not None
    assert (person.name, person.role) == ("Ana", "player")


def test_a_senha_curta_e_pedida_de_novo(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "pessoas.json"

    code = run(
        ["ana", "--papel", "guest", "--arquivo", str(path)],
        ask=asker(
            "curta", "uma senha comprida", "outra coisa", "uma senha comprida", "uma senha comprida"
        ),
        identity=small,
    )

    assert code == 0
    err = capsys.readouterr().err
    assert "12 caracteres" in err
    assert "não conferem" in err


def test_tres_tentativas_erradas_desistem(tmp_path: Path) -> None:
    path = tmp_path / "pessoas.json"

    code = run(
        ["ana", "--papel", "guest", "--arquivo", str(path)],
        ask=asker("curta", "curta", "curta"),
        identity=small,
    )

    assert code == 1
    assert small(path).people() == []


def test_a_pessoa_nova_sem_papel_e_recusada(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        run(["ana", "--arquivo", str(tmp_path / "p.json")], ask=asker(), identity=small)


def test_muda_o_papel_e_sai_de_todos_sem_pedir_senha(tmp_path: Path) -> None:
    path = tmp_path / "pessoas.json"
    small(path).add("ana", "Ana", "guest", "uma senha comprida")

    code = run(
        ["ana", "--papel", "player", "--sair", "--arquivo", str(path)], ask=asker(), identity=small
    )

    assert code == 0
    person = small(path).person("ana")
    assert person is not None
    assert (person.role, person.generation) == ("player", 2)


def test_a_lista_nao_mostra_o_hash(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "pessoas.json"
    small(path).add("camps", "Camps", "owner", "uma senha comprida")

    assert run(["--arquivo", str(path)], ask=asker(), identity=small) == 0

    out = capsys.readouterr().out
    assert "camps" in out
    assert "proprietário" in out
    assert "scrypt" not in out


def test_remover(tmp_path: Path) -> None:
    path = tmp_path / "pessoas.json"
    small(path).add("ana", "Ana", "guest", "uma senha comprida")

    assert run(["ana", "--remover", "--arquivo", str(path)], ask=asker(), identity=small) == 0
    assert small(path).people() == []
    assert run(["ana", "--remover", "--arquivo", str(path)], ask=asker(), identity=small) == 1
