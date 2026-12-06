"""A raiz de composição da central (o M29, ADR-0098): o mundo sem a linha, que só espera, e o diário
do supervisor."""

import asyncio
from pathlib import Path

import pytest

from campsverso_phone.main import (
    _parse,  # pyright: ignore[reportPrivateUsage]
    read_journal,
    run,
)


@pytest.mark.parametrize("world", ["farm-camps-01", "office-campsverso-04"])
async def test_sem_a_linha_ou_sem_o_token_a_central_so_espera(
    world: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    args = _parse(["--world", f"config/worlds/{world}.yaml"])
    task = asyncio.create_task(run(args))
    await asyncio.sleep(0.2)
    assert not task.done()  # não derruba o honcho nem a pilha
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task


async def test_a_central_le_so_a_variavel_do_token_pedida(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """O sandbox liga a central ao bot de testes (`--token-env`): com só o token do escritório vivo
    no ambiente, ela espera e diz qual variável falta, sem usar o do vivo."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:vivo")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN_TESTE", raising=False)
    world = "config/worlds/office-campsverso-04.yaml"
    args = _parse(["--world", world, "--token-env", "TELEGRAM_BOT_TOKEN_TESTE"])
    task = asyncio.create_task(run(args))
    await asyncio.sleep(0.2)
    assert not task.done()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    logged = capsys.readouterr().err
    assert "falta TELEGRAM_BOT_TOKEN_TESTE no .env" in logged
    assert "123:vivo" not in logged


def test_o_diario_do_supervisor_e_lido_linha_a_linha(tmp_path: Path) -> None:
    path = tmp_path / "versoes" / "supervisor.jsonl"
    assert read_journal(path) == []  # sem supervisor, nada
    path.parent.mkdir()
    path.write_text(
        '{"at": "2026-12-05T10:00:00-03:00", "step": "recusou"}\n'
        "[1, 2]\n"
        '{"at": "2026-12-05T10:05:00-03:00", "step": "vol',  # cortada: ele ainda escrevia
        encoding="utf-8",
    )
    assert read_journal(path) == [{"at": "2026-12-05T10:00:00-03:00", "step": "recusou"}]
