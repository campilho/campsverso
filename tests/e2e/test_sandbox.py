"""O arquivo do mundo do sandbox; o começo parado é da rodada do humano (ADR-0066), e a retomada,
do ano dela em várias noites (ADR-0074)."""

import json
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import cast

import pytest
import yaml

from campsverso_adapters import FileIdentity, load_world
from campsverso_testkit import sandbox
from campsverso_testkit.nats_server import REPO
from campsverso_testkit.pessoas import TEST_PEOPLE, write_test_people

BOAVISTA = Path(__file__).parents[2] / "config" / "worlds" / "farm-boavista-01.yaml"


def test_o_sandbox_pausado_comeca_com_o_relogio_parado(tmp_path: Path) -> None:
    write = sandbox._world_file  # pyright: ignore[reportPrivateUsage]
    parado = yaml.safe_load(write(tmp_path, source=BOAVISTA, paused=True).read_text("utf-8"))
    assert parado["clock"] == {"mode": "continuous", "scale": 72, "paused": True}
    assert not parado.get("minds")  # sem mente, nenhuma mente sobe
    andando = yaml.safe_load(write(tmp_path, source=BOAVISTA).read_text("utf-8"))
    assert andando["clock"]["paused"] is False


def test_o_sandbox_com_github_publica_em_ramos_so_dele(tmp_path: Path) -> None:
    demo = Path(__file__).parents[2] / "config" / "worlds" / "office-campsverso-demo.yaml"
    out = tmp_path / "20261121-103000"
    out.mkdir()
    write = sandbox._world_file  # pyright: ignore[reportPrivateUsage]
    world = yaml.safe_load(write(out, source=demo, github=True).read_text("utf-8"))
    assert world["codehost"]["repo"] == "campilho/campsverso"  # o do escritório vivo
    assert world["codehost"]["branch_prefix"] == "dev/sandbox-20261121-103000/"


def test_o_sandbox_do_escritorio_vivo_nao_publica_nem_liga_sem_pedir(tmp_path: Path) -> None:
    live = Path(__file__).parents[2] / "config" / "worlds" / "office-campsverso-05.yaml"
    write = sandbox._world_file  # pyright: ignore[reportPrivateUsage]
    world = yaml.safe_load(write(tmp_path, source=live).read_text("utf-8"))
    assert not {"codehost", "phone"} & set(world)
    assert {"codehost", "phone"} <= set(yaml.safe_load(live.read_text("utf-8")))


def test_o_sandbox_com_telefone_liga_a_linha_so_ao_bot_de_testes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """O M29 (ADR-0098, o adendo do sandbox com telefone): a seção `phone` vem do mundo 04, e o
    nome dos devs, das fichas (o M34); a central do sandbox só sobe com o bot de testes, e nunca
    com o do vivo."""
    repo = Path(__file__).parents[2]
    demo = repo / "config" / "worlds" / "office-campsverso-demo.yaml"
    write = sandbox._world_file  # pyright: ignore[reportPrivateUsage]
    written = write(tmp_path, source=demo, phone=True)
    world = yaml.safe_load(written.read_text("utf-8"))
    assert world["phone"]["callers"] == ["gerente"]
    line = load_world(written, root=repo).phone
    assert line is not None
    assert line.names["livia"] == "Lívia"
    assert "phone" not in yaml.safe_load(write(tmp_path, source=demo).read_text("utf-8"))
    with pytest.raises(ValueError, match="telefonista"):
        write(tmp_path, source=BOAVISTA, phone=True)  # a fazenda não tem quem ligue
    problem = sandbox.phone_token_problem
    assert problem({"TELEGRAM_BOT_TOKEN_TESTE": "1:teste", "TELEGRAM_BOT_TOKEN": "2:vivo"}) is None
    assert "falta TELEGRAM_BOT_TOKEN_TESTE" in str(problem({"TELEGRAM_BOT_TOKEN": "2:vivo"}))
    same = {"TELEGRAM_BOT_TOKEN_TESTE": "2:vivo", "TELEGRAM_BOT_TOKEN": "2:vivo"}
    assert "escritório vivo" in str(problem(same))
    assert "2:vivo" not in str(problem(same))  # o token nunca aparece na mensagem
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN_TESTE", raising=False)
    assert sandbox.run(tmp_path / "sem", source=demo, phone=True) == 2  # nem sobe
    assert not (tmp_path / "sem").exists()


def test_o_sandbox_com_duas_mentes_da_uma_fita_a_cada_uma(tmp_path: Path) -> None:
    """ADR-0093: no mundo 03, `MENTE=tiago_escritorio,kenji_escritorio` sobe as duas mentes, cada
    uma com a fita dela; com uma só, o outro dev fica com o dev-script."""
    office = Path(__file__).parents[2] / "config" / "worlds" / "office-campsverso-03.yaml"
    write = sandbox._world_file  # pyright: ignore[reportPrivateUsage]
    both = yaml.safe_load(
        write(tmp_path, "tiago_escritorio,kenji_escritorio", source=office).read_text("utf-8")
    )
    tapes = {a: Path(m["cassette"]["path"]).name for a, m in both["minds"].items()}
    assert tapes == {"tiago": "llm-tiago.jsonl", "kenji": "llm-kenji.jsonl"}
    one = yaml.safe_load(write(tmp_path, "kenji_escritorio", source=office).read_text("utf-8"))
    assert list(one["minds"]) == ["kenji"]
    assert Path(one["minds"]["kenji"]["cassette"]["path"]).name == "llm.jsonl"
    assert sandbox.mind_names(" tiago_escritorio, kenji_escritorio ,") == [
        "tiago_escritorio",
        "kenji_escritorio",
    ]


def test_o_gerente_de_mente_vira_o_padrao_e_sai_dos_ajudantes(tmp_path: Path) -> None:
    """O M29, o passo 8: com `MENTE=…,gerente_escritorio`, a mente é o padrão do gerente no mundo
    do sandbox, e o processo dos ajudantes fica só com o vigia. Sem ela, nada muda."""
    demo = Path(__file__).parents[2] / "config" / "worlds" / "office-campsverso-demo.yaml"
    write = sandbox._world_file  # pyright: ignore[reportPrivateUsage]
    world = yaml.safe_load(
        write(tmp_path, "tiago_escritorio,gerente_escritorio", source=demo, phone=True).read_text(
            "utf-8"
        )
    )
    assert world["helpers"]["avatars"] == ["vigia"]
    assert world["controllers"]["gerente"] == {"type": "llm", "id": "llm/gerente", "default": True}
    assert Path(world["minds"]["gerente"]["cassette"]["path"]).name == "llm-gerente.jsonl"
    assert world["phone"]["callers"] == ["gerente"]  # quem liga continua o gerente
    plain = yaml.safe_load(write(tmp_path, "tiago_escritorio", source=demo).read_text("utf-8"))
    assert plain["helpers"]["avatars"] == ["vigia", "gerente"]
    assert "gerente" not in plain.get("controllers", {})
    assert list(plain["minds"]) == ["tiago"]


def test_retomar_pede_uma_pasta_com_mundo(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="não tem um mundo"):
        sandbox.world_of(tmp_path, resume=True)


def _start(out: Path, *extra: str) -> subprocess.Popen[bytes]:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = int(sock.getsockname()[1])
    command = [sys.executable, "-m", "campsverso_testkit.sandbox", "--out", str(out)]
    return subprocess.Popen(
        [*command, "--port", str(port), *extra],
        cwd=REPO,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _stop(process: subprocess.Popen[bytes]) -> None:
    process.send_signal(signal.SIGINT)  # como o Ctrl+C: o kernel grava o último snapshot
    process.wait(timeout=60)


def _wait_for(log: Path, event: str, timeout: float = 60) -> dict[str, object]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if log.is_file():
            for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
                if f'"event": "{event}"' in line:
                    return cast(dict[str, object], json.loads(line))
        time.sleep(0.2)
    raise AssertionError(f"{event} não apareceu em {log}")


def test_o_sandbox_parado_e_retomado_continua_do_mesmo_mundo(tmp_path: Path) -> None:
    """ADR-0074, decisão 16: o humano joga um ano em várias noites."""
    out = tmp_path / "sandbox"
    first = _start(out)
    try:
        _wait_for(out / "kernel.log", "kernel.running")
        time.sleep(3)  # uns ticks a 72x
    finally:
        _stop(first)
    world = (out / "world.yaml").read_text(encoding="utf-8")
    second = _start(out, "--retomar")
    try:
        recovered = _wait_for(out / "kernel.log", "kernel.recovered")
    finally:
        _stop(second)
    assert (out / "world.yaml").read_text(encoding="utf-8") == world  # o arquivo não se regrava
    assert int(cast(int, recovered["to_tick"])) > 0  # continua de onde parou, não do zero


def test_as_pessoas_de_teste_entram_e_a_chave_descartavel_so_entra_se_faltar(
    tmp_path: Path,
) -> None:
    """O M33: o sandbox com o login ligado escreve as pessoas de teste na pasta dele."""
    environ: dict[str, str] = {}
    path = write_test_people(tmp_path, environ)

    identity = FileIdentity(path)
    for login, _name, role, password in TEST_PEOPLE:
        person = identity.check(login, password)
        assert person is not None
        assert person.role == role
    key = environ["GATEWAY_SESSION_KEY"]
    assert len(bytes.fromhex(key)) == 32
    write_test_people(tmp_path, environ)
    assert environ["GATEWAY_SESSION_KEY"] == key
