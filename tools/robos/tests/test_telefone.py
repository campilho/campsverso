from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tools.robos import telefone

# Uma chave no formato da do GitHub, inventada: o padrão da revisão a reconhece.
FAKE_KEY = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1"


def _message(tmp_path: Path, **fields: Any) -> Path:
    data: dict[str, Any] = {"dev": "tiago", "pedido": 3, "texto": "Posso seguir assim?"}
    data.update(fields)
    path = tmp_path / "mensagem.json"
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def _clone_elsewhere(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Na oficina, o tmp_path fica dentro do clone; a lista de palavras dos testes fica "fora" dele.
    monkeypatch.setattr(telefone, "_REPO_ROOT", tmp_path_factory.mktemp("clone"))


def _run(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    code = telefone.main(argv)
    return code, capsys.readouterr().out


def test_o_padrao_de_segredo_e_o_da_revisao_da_oficina() -> None:
    from campsverso_adapters import workshop_review

    assert telefone.SECRET.pattern == workshop_review._SECRET.pattern


def test_texto_longo_e_barrado(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    msg = _message(tmp_path, texto="a" * 1001)
    code, out = _run([str(msg), "--caixa", str(tmp_path / "caixa")], capsys)
    assert code == 1
    assert "1001 caracteres" in out
    assert not (tmp_path / "caixa").exists()
    assert len(out.splitlines()) <= 5


def test_texto_de_mil_caracteres_passa() -> None:
    message = {"dev": "tiago", "pedido": 3, "texto": "a" * 1000, "opcoes": []}
    assert telefone.check(message) == []


def test_a_quinta_opcao_e_barrada(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    msg = _message(tmp_path, opcoes=["a", "b", "c", "d", "e"])
    code, out = _run([str(msg), "--caixa", str(tmp_path / "caixa")], capsys)
    assert code == 1
    assert "5 opções" in out


def test_opcao_longa_e_barrada() -> None:
    message = {"dev": "tiago", "pedido": 3, "texto": "Qual?", "opcoes": ["sim", "x" * 61]}
    assert any("opção" in r and ": 2" in r for r in telefone.check(message))


def test_um_segredo_e_barrado(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    msg = _message(tmp_path, texto=f"A chave é {FAKE_KEY}")
    code, out = _run([str(msg), "--caixa", str(tmp_path / "caixa")], capsys)
    assert code == 1
    assert "segredo" in out
    assert FAKE_KEY not in out
    assert not (tmp_path / "caixa").exists()


def test_um_segredo_numa_opcao_e_barrado() -> None:
    message = {"dev": "tiago", "pedido": 3, "texto": "Qual?", "opcoes": [FAKE_KEY]}
    assert telefone.check(message)


def test_palavra_da_lista_e_barrada_sem_aparecer(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    words = tmp_path / "palavras.txt"
    words.write_text("# a lista\nAbacaxi\n", encoding="utf-8")
    msg = _message(tmp_path, texto="O ABACAXI chegou.")
    code, out = _run(
        [str(msg), "--caixa", str(tmp_path / "caixa"), "--palavras", str(words)], capsys
    )
    assert code == 1
    assert "palavra da lista" in out
    assert "abacaxi" not in out.lower()
    assert not (tmp_path / "caixa").exists()


def test_lista_de_palavras_dentro_do_clone_e_recusada(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    inside = repo / "palavras.txt"
    inside.write_text("abacaxi\n", encoding="utf-8")
    with pytest.raises(telefone.MessageError, match="fora do clone"):
        telefone.read_words(inside, repo_root=repo)


def test_mensagem_boa_vai_para_a_caixa(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    words = tmp_path / "palavras.txt"
    words.write_text("abacaxi\n", encoding="utf-8")
    msg = _message(tmp_path, texto="Sigo com o plano A ou o B?", opcoes=["Plano A", "Plano B"])
    caixa = tmp_path / "caixa"
    code, out = _run([str(msg), "--caixa", str(caixa), "--palavras", str(words)], capsys)
    assert code == 0
    assert len(out.splitlines()) <= 5
    files = sorted(caixa.iterdir())
    assert [f.name for f in files] == ["tiago-pedido-3-001.json"]
    saved = json.loads(files[0].read_text(encoding="utf-8"))
    assert saved == {
        "dev": "tiago",
        "pedido": 3,
        "texto": "Sigo com o plano A ou o B?",
        "opcoes": ["Plano A", "Plano B"],
        "mao": True,
    }


def test_a_caixa_nunca_sobrescreve(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    msg = _message(tmp_path)
    caixa = tmp_path / "caixa"
    assert _run([str(msg), "--caixa", str(caixa)], capsys)[0] == 0
    assert _run([str(msg), "--caixa", str(caixa)], capsys)[0] == 0
    names = sorted(f.name for f in caixa.iterdir())
    assert names == ["tiago-pedido-3-001.json", "tiago-pedido-3-002.json"]
    saved = json.loads((caixa / names[0]).read_text(encoding="utf-8"))
    assert saved["mao"] is False


def test_mensagem_malformada_e_recusada(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "m.json"
    path.write_text('{"dev": "tiago", "texto": "oi"}', encoding="utf-8")
    code, out = _run([str(path), "--caixa", str(tmp_path / "caixa")], capsys)
    assert code == 2
    assert "pedido" in out


def test_sem_caixa_mostra_o_uso(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    code, out = _run([str(_message(tmp_path))], capsys)
    assert code == 2
    assert out.startswith("uso:")
