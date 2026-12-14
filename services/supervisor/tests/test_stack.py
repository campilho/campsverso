"""As cópias dos dados para a volta e os processos que sobram de uma queda (ADR-0083). A pilha de
verdade sobe no ensaio do supervisor, fora do `make check`."""

import json
import signal
import subprocess
import sys
import threading
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from campsverso_supervisor.stack import (
    DirVault,
    ProcessStack,
    StackConfig,
    free_port,
    mind_names,
    reap,
    services_of,
)


def test_a_copia_guarda_e_devolve_os_dados_e_o_nats_sem_a_oficina(tmp_path: Path) -> None:
    data, store = tmp_path / "dados", tmp_path / "nats"
    (data / "office-01").mkdir(parents=True)
    (data / "office-01" / "world.sqlite").write_text("antes")
    (data / "oficina" / "office-01" / "pedido-001").mkdir(parents=True)
    store.mkdir()
    (store / "stream").write_text("antes")
    moments = iter(
        datetime(2026, 11, 21, 3, 0, tzinfo=UTC) + timedelta(minutes=m) for m in range(9)
    )
    vault = DirVault(data, store, tmp_path / "versoes", lambda: next(moments))
    backup = vault.backup("1" * 40)
    assert backup.name == "20261121-030000-1111111"
    assert not (backup / "dados" / "oficina").exists()  # os clones do dev não vão para a cópia
    # A versão nova mexe em tudo; a volta devolve o de antes e deixa a oficina como está.
    (data / "office-01" / "world.sqlite").write_text("depois")
    (data / "novo").mkdir()
    (store / "stream").write_text("depois")
    vault.restore(backup)
    assert (data / "office-01" / "world.sqlite").read_text() == "antes"
    assert not (data / "novo").exists()
    assert (data / "oficina" / "office-01" / "pedido-001").is_dir()
    assert (store / "stream").read_text() == "antes"
    for _ in range(4):
        vault.backup("2" * 40)
    (tmp_path / "versoes" / "supervisor.jsonl").write_text("{}\n")
    vault.prune(3)
    kept = sorted(p.name for p in (tmp_path / "versoes").iterdir())
    assert kept == [
        "20261121-030200-2222222",
        "20261121-030300-2222222",
        "20261121-030400-2222222",
        "supervisor.jsonl",  # o diário fica
    ]


def test_os_processos_de_uma_queda_saem_so_os_do_escritorio(tmp_path: Path) -> None:
    marker = str(tmp_path / "vivo")
    ours = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", marker])
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    pids = tmp_path / "pids.json"
    pids.write_text(f'{{"vivo-a": {{"kernel": {ours.pid}, "gateway": {other.pid}}}}}')
    try:
        assert reap(pids, marker) == [ours.pid]
        assert ours.wait(timeout=5) != 0
        assert other.poll() is None  # o número herdado por outro processo não morre
        assert pids.read_text().strip() == "{}"
    finally:
        other.kill()
        other.wait()


async def test_o_aviso_vai_ao_gateway_da_pilha_e_nunca_derruba(tmp_path: Path) -> None:
    """A parte 5 do M25: o supervisor avisa as telas pelo `POST /aviso` do gateway da pilha."""
    received: list[dict[str, object]] = []

    class Gateway(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers["Content-Length"])
            received.append(json.loads(self.rfile.read(length)))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        def log_message(self, format: str, *args: object) -> None:
            pass

    server = HTTPServer(("127.0.0.1", 0), Gateway)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        config = StackConfig(
            world="w.yaml",
            data=tmp_path,
            archive=tmp_path,
            nats_store=tmp_path,
            logs=tmp_path,
            nats_bin=tmp_path / "nats-server",
            nats_port=1,
            gateway_port=server.server_address[1],
            environ={},
            pids=tmp_path / "pids.json",
        )

        def stack(port: int) -> ProcessStack:
            return ProcessStack(
                tmp_path,
                config,
                None,
                data=tmp_path,
                archive=tmp_path,
                nats_store=tmp_path,
                nats_port=1,
                gateway_port=port,
                label="vivo-a",
            )

        notice = {"kind": "troca", "text": "agora"}
        assert await stack(int(server.server_address[1])).notify(notice, tries=1)
        assert received == [notice]
        assert not await stack(free_port()).notify(notice, tries=2)  # ninguém ouvindo: só avisa
    finally:
        server.shutdown()


def test_as_mentes_dos_devs_vem_pela_virgula() -> None:
    """ADR-0093: `--mind tiago_escritorio,kenji_escritorio` sobe uma mente por dev."""
    assert mind_names(None) == []
    assert mind_names("tiago_escritorio") == ["tiago_escritorio"]
    assert mind_names("tiago_escritorio, kenji_escritorio,") == [
        "tiago_escritorio",
        "kenji_escritorio",
    ]


async def test_a_central_do_telefone_sobe_so_na_pilha_viva(tmp_path: Path) -> None:
    """O M29: a pilha viva sobe a central, com o diário do supervisor para os alarmes da troca; a
    fumaça (`phone=False`) não, porque duas centrais com o mesmo bot roubariam as respostas uma da
    outra."""
    journal = tmp_path / "versoes" / "supervisor.jsonl"
    config = StackConfig(
        world="w.yaml",
        data=tmp_path,
        archive=tmp_path,
        nats_store=tmp_path,
        logs=tmp_path,
        nats_bin=tmp_path / "nats-server",
        nats_port=1,
        gateway_port=1,
        environ={},
        pids=tmp_path / "pids.json",
        journal=journal,
    )

    class Recorded(ProcessStack):
        names: list[str]

        async def start_nats(self) -> None:
            self.names = []

        def _spawn(self, name: str, args: Sequence[str]) -> None:
            self.names.append(name)
            if name == "phone":
                calls[name] = list(args)

    calls: dict[str, list[str]] = {}
    seen: dict[str, list[str]] = {}
    for label, phone in (("vivo", True), ("fumaca", False)):
        stack = Recorded(
            tmp_path,
            config,
            None,
            data=tmp_path,
            archive=tmp_path,
            nats_store=tmp_path,
            nats_port=1,
            gateway_port=1,
            label=label,
            codehost=phone,
            phone=phone,
        )
        await stack.start(archiver=False)
        seen[label] = stack.names
    assert "phone" in seen["vivo"]
    assert calls["phone"][-4:] == [
        "--supervisor-journal",
        str(journal),
        "--archive-dir",
        str(tmp_path),
    ]
    assert "phone" not in seen["fumaca"]
    assert "codehost" not in seen["fumaca"]


async def test_a_pilha_com_o_gerente_de_mente_sobe_com_o_mundo_derivado(tmp_path: Path) -> None:
    """O gerente de mente (o M29, o passo 8): a pilha viva com a mente dele dá aos processos a
    cópia do mundo com ela como o padrão do gerente, que a raiz de composição escreve; a pilha com
    só as mentes dos devs usa o arquivo da worktree. A fumaça usa o mundo da viva, sem as mentes:
    com o arquivo da worktree, o kernel dela retomava o diário com o telefonista no lugar do
    gerente de mente, e a troca era recusada por determinismo (6/dez)."""
    asked: list[tuple[Path, Path, list[str]]] = []

    def world_for(source: Path, out: Path, minds: Sequence[str]) -> Path | None:
        asked.append((source, out, list(minds)))
        return out if "gerente_escritorio" in minds else None

    config = StackConfig(
        world="config/worlds/w.yaml",
        data=tmp_path,
        archive=tmp_path,
        nats_store=tmp_path,
        logs=tmp_path / "logs",
        nats_bin=tmp_path / "nats-server",
        nats_port=1,
        gateway_port=1,
        environ={},
        pids=tmp_path / "pids.json",
        world_for=world_for,
    )

    class Recorded(ProcessStack):
        worlds: dict[str, str]

        async def start_nats(self) -> None:
            self.worlds = {}

        def _spawn(self, name: str, args: Sequence[str]) -> None:
            if "--world" in args:
                self.worlds[name] = args[list(args).index("--world") + 1]

    def stack(label: str, mind: str | None, run_minds: bool = True) -> Recorded:
        return Recorded(
            tmp_path / "b",
            config,
            None,
            data=tmp_path,
            archive=tmp_path,
            nats_store=tmp_path,
            nats_port=1,
            gateway_port=1,
            label=label,
            mind=mind,
            run_minds=run_minds,
        )

    live = stack("vivo-b", "tiago_escritorio,gerente_escritorio")
    await live.start(archiver=False)
    derived = str(tmp_path / "logs" / "vivo-b-mundo.yaml")
    assert set(live.worlds.values()) == {derived}
    assert {"kernel", "helpers", "mind-gerente_escritorio"} <= set(live.worlds)
    devs = stack("vivo-b", "tiago_escritorio")
    await devs.start(archiver=False)
    assert set(devs.worlds.values()) == {"config/worlds/w.yaml"}
    smoke = stack("fumaca", "tiago_escritorio,gerente_escritorio", run_minds=False)
    await smoke.start(archiver=False)
    assert set(smoke.worlds.values()) == {str(tmp_path / "logs" / "fumaca-mundo.yaml")}
    assert not any(name.startswith("mind") for name in smoke.worlds)  # nem chama o modelo
    # Uma pergunta por pilha com mente, do arquivo da worktree dela.
    assert asked == [
        (
            tmp_path / "b" / "config/worlds/w.yaml",
            tmp_path / "logs" / "vivo-b-mundo.yaml",
            ["tiago_escritorio", "gerente_escritorio"],
        ),
        (
            tmp_path / "b" / "config/worlds/w.yaml",
            tmp_path / "logs" / "vivo-b-mundo.yaml",
            ["tiago_escritorio"],
        ),
        (
            tmp_path / "b" / "config/worlds/w.yaml",
            tmp_path / "logs" / "fumaca-mundo.yaml",
            ["tiago_escritorio", "gerente_escritorio"],
        ),
    ]


async def test_a_pausa_da_troca_vai_so_as_mentes_vivas_que_a_receita_marca(tmp_path: Path) -> None:
    """O plano do M32, §4: o `SIGUSR1` derrubaria um processo sem o tratador, então só vai aos
    serviços com o `pause` da receita, e só aos vivos."""
    config = StackConfig(
        world="w.yaml",
        data=tmp_path,
        archive=tmp_path,
        nats_store=tmp_path,
        logs=tmp_path,
        nats_bin=tmp_path / "nats-server",
        nats_port=1,
        gateway_port=1,
        environ={},
        pids=tmp_path / "pids.json",
    )
    stack = ProcessStack(
        tmp_path,
        config,
        None,
        data=tmp_path,
        archive=tmp_path,
        nats_store=tmp_path,
        nats_port=1,
        gateway_port=1,
        label="vivo",
    )

    class Process:
        def __init__(self, alive: bool) -> None:
            self.alive = alive
            self.signals: list[int] = []

        def poll(self) -> int | None:
            return None if self.alive else 0

        def send_signal(self, signum: int) -> None:
            self.signals.append(signum)

    recipe = {
        "services": [
            {"name": "kernel", "argv": ["-m", "k"]},
            {"name": "mind-tiago", "argv": ["-m", "m"], "edge": True, "pause": True},
            {"name": "mind-kenji", "argv": ["-m", "m"], "edge": True, "pause": True},
            {"name": "mind-velha", "argv": ["-m", "m"], "edge": True},
        ]
    }
    stack._recipe = services_of(recipe)  # pyright: ignore[reportPrivateUsage]
    processes = {
        "kernel": Process(True),
        "mind-tiago": Process(True),
        "mind-kenji": Process(False),
        "mind-velha": Process(True),
    }
    stack.processes = processes  # pyright: ignore[reportAttributeAccessIssue]
    assert await stack.pause_sessions() == ["mind-tiago"]
    assert processes["mind-tiago"].signals == [signal.SIGUSR1]
    assert processes["kernel"].signals == processes["mind-velha"].signals == []
