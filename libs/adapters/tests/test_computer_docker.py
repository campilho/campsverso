"""O computador do dev no Docker de verdade (ADR-0096, decisões 4, 5 e 7; o plano do M28, §10).

A sonda de rede roda dentro do contêiner do dev, como no ensaio de 28/nov: nem o DNS de fora, nem a
internet, nem o host, nem o outro dev; só a porta das mãos, pela porteira. Depois, a oficina com o
repositório que entra por um pacote do git, e a casa que fica quando o computador desliga.

Roda onde houver um motor do Docker: no Mac, com a máquina do Colima ligada; no CI, sempre.
"""

import contextlib
import json
import secrets
import socketserver
import subprocess
import sys
import threading
from collections.abc import Iterator
from pathlib import Path, PurePosixPath

import pytest

from campsverso_adapters.computer_docker import DockerComputer, DockerSettings
from campsverso_adapters.workshop_machine import MachineWorkshop


def _docker_ready() -> bool:
    try:
        return (
            subprocess.run(
                ["docker", "info", "--format", "{{.ServerVersion}}"],
                capture_output=True,
                timeout=30,
                check=False,
            ).returncode
            == 0
        )
    except FileNotFoundError, subprocess.TimeoutExpired:
        return False


pytestmark = pytest.mark.skipif(not _docker_ready(), reason="sem um motor do Docker")

FIXTURE = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "computador"
IMAGE = "campsverso-computador-teste:1"
BODY = b"porta das maos falsa\n"

PROBE = """\
import json, os, socket, sys, urllib.request

def attempt(go):
    try:
        go()
        return True
    except Exception:
        return False

def tcp(host, port):
    return lambda: socket.create_connection((host, port), timeout=3).close()

def gate():
    body = urllib.request.urlopen(sys.argv[1], timeout=10).read()
    assert body == b"porta das maos falsa\\n", body

def write(path):
    def go():
        with open(path, "w") as f:
            f.write("x")
    return go

hosts = json.loads(sys.argv[2])
cap = [l.split()[1] for l in open("/proc/self/status") if l.startswith("CapEff")][0]
print(json.dumps({
    "dns": attempt(lambda: socket.getaddrinfo("pypi.org", 443)),
    "fora": attempt(tcp("1.1.1.1", 443)),
    "porta": attempt(gate),
    "host": {f"{h}:{p}": attempt(tcp(h, p)) for h in hosts for p in (22, 53, int(sys.argv[3]))},
    "outro_dev": attempt(tcp(sys.argv[4], 9000)),
    "soquete_docker": os.path.exists("/var/run/docker.sock"),
    "usuario": os.getuid(),
    "capacidades": cap,
    "raiz": attempt(write("/usr/local/escrito")),
    "casa": attempt(write(os.path.expanduser("~/escrito"))),
}))
"""


@pytest.fixture(scope="module")
def image() -> str:
    subprocess.run(
        ["docker", "build", "-q", "-t", IMAGE, str(FIXTURE)],
        check=True,
        capture_output=True,
        timeout=900,
    )
    return IMAGE


class _Gate(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        self.request.recv(65536)
        head = f"HTTP/1.1 200 OK\r\nContent-Length: {len(BODY)}\r\nConnection: close\r\n\r\n"
        self.request.sendall(head.encode() + BODY)


@pytest.fixture
def gate() -> Iterator[int]:
    """A porta das mãos falsa, no host: em `127.0.0.1` no Mac (a máquina do Colima a alcança pelo
    `host.lima.internal`); no Linux, em todas as interfaces, só no teste."""
    host = "127.0.0.1" if sys.platform == "darwin" else "0.0.0.0"
    server = socketserver.ThreadingTCPServer((host, 0), _Gate)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield int(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()


def _clean(prefix: str) -> None:
    def ids(*args: str) -> list[str]:
        out = subprocess.run(["docker", *args], capture_output=True, text=True, check=False)
        return out.stdout.split()

    containers = ids("ps", "-aq", "--filter", f"name={prefix}")
    if containers:
        subprocess.run(["docker", "rm", "-f", *containers], capture_output=True, check=False)
    for network in ids("network", "ls", "-q", "--filter", f"name={prefix}"):
        subprocess.run(["docker", "network", "rm", network], capture_output=True, check=False)
    for volume in ids("volume", "ls", "-q", "--filter", f"name={prefix}"):
        subprocess.run(["docker", "volume", "rm", volume], capture_output=True, check=False)


@pytest.fixture
def settings(image: str, gate: int) -> Iterator[DockerSettings]:
    prefix = f"cvteste{secrets.token_hex(3)}"
    on_mac = sys.platform == "darwin"
    yield DockerSettings(
        image=image,
        gate_host="host.lima.internal" if on_mac else "host.docker.internal",
        add_host=None if on_mac else "host.docker.internal:host-gateway",
        memory="512m",
        cpus="1",
        prefix=prefix,
        gate_ports={"tiago": gate, "kenji": gate},
    )
    _clean(prefix)


def _inspect(*args: str) -> str:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, check=True
    ).stdout.strip()


async def test_a_rede_do_dev_so_alcanca_a_porta_das_maos(
    settings: DockerSettings, gate: int
) -> None:
    tiago = DockerComputer(settings, "mundo", "tiago")
    kenji = DockerComputer(settings, "mundo", "kenji")
    await tiago.start()
    await kenji.start()
    # O Kenji escuta numa porta, para a sonda saber que a falha é da rede e não de quem escuta.
    await kenji.run(
        ["sh", "-c", "nohup python3 -m http.server 9000 --directory /tmp >/dev/null 2>&1 &"],
        timeout=30,
    )
    network = f"{settings.prefix}-mundo-kenji-interna"
    template = f'{{{{(index .NetworkSettings.Networks "{network}").IPAddress}}}}'
    other = _inspect("inspect", "-f", template, kenji.name)
    outside = _inspect(
        "network", "inspect", "-f", "{{(index .IPAM.Config 0).Gateway}}", f"{settings.prefix}-saida"
    )
    # O tipo dito: no Linux, o pyright acha o ramo do macOS inalcançável e perde o tipo da lista.
    mac: list[str] = ["192.168.5.1", "192.168.5.2"] if sys.platform == "darwin" else []
    hosts = [outside, *mac]
    ran = await tiago.run(
        ["python3", "-I", "-c", PROBE, tiago.gate_url, json.dumps(hosts), str(gate), other],
        timeout=120,
    )
    assert ran.ok, ran.output
    got = json.loads(ran.output.strip().splitlines()[-1])
    assert got["porta"] is True
    assert not any(got["host"].values()), got["host"]
    assert {k: got[k] for k in ("dns", "fora", "outro_dev", "soquete_docker", "raiz")} == {
        "dns": False,
        "fora": False,
        "outro_dev": False,
        "soquete_docker": False,
        "raiz": False,
    }
    assert got["usuario"] == 1000
    assert int(got["capacidades"], 16) == 0
    assert got["casa"] is True


async def test_a_oficina_no_computador_e_a_casa_que_fica(
    settings: DockerSettings, tmp_path: Path
) -> None:
    repo = tmp_path / "repo"
    (repo / "tools").mkdir(parents=True)
    (repo / "tools" / "soma.py").write_text("def soma(a, b):\n    return a + b\n")
    (repo / ".env").write_text("SEGREDO=nao\n")
    (repo / ".gitignore").write_text(".env\n")
    git = ["git", "-c", "user.name=T", "-c", "user.email=t@e", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    subprocess.run([*git, "-C", str(repo), "add", "-A"], check=True)
    subprocess.run([*git, "-C", str(repo), "commit", "-q", "-m", "base"], check=True)
    computer = DockerComputer(settings, "mundo", "tiago")
    shop = MachineWorkshop(
        computer, repo, tmp_path / "mac", python_env=False, python=PurePosixPath("python3")
    )
    space = await shop.open("mundo", "pedido-001")
    assert await computer.state() == "ligado"
    assert (await space.list_files()).text.splitlines() == [".gitignore", "tools/soma.py"]
    assert (await space.edit("tools/soma.py", "a + b", "b + a")).ok
    patch = await space.patch()
    assert patch.summary.files == ("tools/soma.py",)
    assert "+    return b + a" in patch.text
    robot = await space.run_robot("platform")
    assert robot.ok
    assert "Linux" in robot.text
    await computer.stop()
    assert await computer.state() == "desligado"
    await computer.remove()  # a imagem nova: o computador nasce de novo, com a mesma casa
    again = await shop.open("mundo", "pedido-001")
    assert "return b + a" in (await again.read("tools/soma.py")).text
    with contextlib.suppress(Exception):
        await computer.remove()


async def test_o_fim_da_sessao_encerra_o_que_ficou_e_o_computador_continua(
    settings: DockerSettings,
) -> None:
    """Parar o `docker exec` no Mac não para o processo de lá dentro: o `reap` o encerra, e o
    computador continua ligado (o `init` e o `sleep` que o seguram ficam)."""
    computer = DockerComputer(settings, "mundo", "tiago")
    await computer.start()
    await computer.run(["sh", "-c", "nohup sleep 300 >/dev/null 2>&1 &"], timeout=30)
    show = (
        "import os\n"
        "for n in os.listdir('/proc'):\n"
        "    if n.isdigit():\n"
        "        try: print(open(f'/proc/{n}/cmdline','rb').read().replace(b'\\0',b' ').decode())\n"
        "        except OSError: pass\n"
    )
    before = (await computer.run(["python3", "-c", show], timeout=30)).output
    assert "sleep 300" in before
    await computer.reap()
    after = (await computer.run(["python3", "-c", show], timeout=30)).output
    assert "sleep 300" not in after
    assert "sleep infinity" in after
    assert await computer.state() == "ligado"
