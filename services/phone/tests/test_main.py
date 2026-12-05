"""A raiz de composição da central (o M29, ADR-0098): o arquivo do código de pareamento e o mundo
sem a linha, que só espera."""

import asyncio
import stat
from pathlib import Path

import pytest

from campsverso_phone.main import _parse, run, write_code  # pyright: ignore[reportPrivateUsage]


def test_o_codigo_fica_num_arquivo_so_do_dono_e_some_no_pareamento(tmp_path: Path) -> None:
    path = tmp_path / "phone" / "office-campsverso-04" / "pareamento.txt"
    write_code(path, "AJ9YAJ9Y")
    assert path.read_text(encoding="utf-8") == "/start AJ9YAJ9Y\n"
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    write_code(path, "BBBBBBBB")  # o vencido é trocado
    assert path.read_text(encoding="utf-8") == "/start BBBBBBBB\n"
    write_code(path, None)
    assert not path.exists()
    write_code(path, None)  # já apagado: nada a fazer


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
