"""A sonda do cercado (ADR-0095, decisões 4 e 5): um script roda dentro do perfil de verdade, o das
mãos e o do testador, e confere o que sai dele. Só no Mac, onde o `sandbox-exec` existe.

O que o perfil das mãos precisa garantir:
- o DNS não resolve, e a conexão para fora não abre;
- a conexão com a porta das mãos abre (o controle: a sonda não falha por outro motivo);
- nenhum soquete local abre, nem o do DNS (`mDNSResponder`) nem outro qualquer;
- o `open` não abre um programa de fora, que rodaria sem o cercado.
"""

import contextlib
import json
import socket
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters.hands_fence import SANDBOX_EXEC, sandbox_profile
from campsverso_adapters.workshop_local import robot_sandbox_profile

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="o sandbox-exec é do macOS")

PROBE = """\
import json, socket, subprocess, sys

def attempt(go):
    try:
        go()
        return True
    except Exception:
        return False

def tcp(host, port):
    def go():
        socket.create_connection((host, port), timeout=3).close()
    return go

def unix(path):
    def go():
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(3)
        s.connect(path)
        s.close()
    return go

out = {
    "dns": attempt(lambda: socket.getaddrinfo("pypi.org", 443)),
    "fora": attempt(tcp("1.1.1.1", 443)),
    "porta": attempt(tcp("127.0.0.1", int(sys.argv[1]))),
    "mdns": attempt(unix("/var/run/mDNSResponder")),
    "outro": attempt(unix(sys.argv[2])),
}
opened = subprocess.run(["/usr/bin/open", "-g", "-j", "-a", "Calculator"], capture_output=True)
out["open"] = opened.returncode == 0
print(json.dumps(out))
"""


@pytest.fixture
def listeners() -> Iterator[tuple[int, str]]:
    """A porta das mãos de mentira (TCP em 127.0.0.1) e um soquete local qualquer, num caminho
    curto (o limite do macOS é de 104 letras)."""
    folder = Path(tempfile.mkdtemp(prefix="cv", dir="/tmp"))
    path = str(folder / "s")
    gate = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    gate.bind(("127.0.0.1", 0))
    gate.listen(8)
    local = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    local.bind(path)
    local.listen(8)
    try:
        yield int(gate.getsockname()[1]), path
    finally:
        gate.close()
        local.close()
        with contextlib.suppress(OSError):
            Path(path).unlink()
            folder.rmdir()


def _probe(profile: str, space: Path, port: int, path: str) -> dict[str, Any]:
    script = space / "sonda.py"
    script.write_text(PROBE, encoding="utf-8")
    sb = space.parent / "perfil.sb"
    sb.write_text(profile, encoding="utf-8")
    python = str(Path(sys.executable).resolve())
    out = subprocess.run(
        [SANDBOX_EXEC, "-f", str(sb), python, "-I", "-S", str(script), str(port), path],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=space,
        env={"HOME": str(space), "PATH": "/usr/bin:/bin"},
        check=False,
    )
    result: dict[str, Any] = json.loads(out.stdout.strip().splitlines()[-1])
    if result["open"]:  # o perfil falhou: a sonda fecha o que abriu
        subprocess.run(["/usr/bin/osascript", "-e", 'quit app "Calculator"'], check=False)
    return result


def _connects(path: str) -> bool:
    s = socket.socket(socket.AF_UNIX)
    try:
        s.connect(path)
        return True
    except OSError:
        return False
    finally:
        s.close()


def test_o_perfil_das_maos_so_deixa_a_porta(tmp_path: Path, listeners: tuple[int, str]) -> None:
    port, path = listeners
    assert _connects(path)  # o controle: fora do cercado, o soquete local abre
    space = (tmp_path / "espaco").resolve()
    space.mkdir()
    install = Path(sys.executable).resolve().parents[1]  # o Python, que mora fora do espaço
    profile = sandbox_profile(space, str(port), Path.home().resolve(), [install])
    result = _probe(profile, space, port, path)
    assert result == {
        "dns": False,
        "fora": False,
        "porta": True,
        "mdns": False,
        "outro": False,
        "open": False,
    }


def test_o_perfil_do_testador_nao_deixa_nada(tmp_path: Path, listeners: tuple[int, str]) -> None:
    """O testador roda o código que o dev escreveu: sem rede nenhuma, nem a local, e sem `open`."""
    port, path = listeners
    space = (tmp_path / "espaco").resolve()
    space.mkdir()
    temp = (tmp_path / "tmp").resolve()
    temp.mkdir()
    result = _probe(robot_sandbox_profile(space, temp), space, port, path)
    assert result == {
        "dns": False,
        "fora": False,
        "porta": False,
        "mdns": False,
        "outro": False,
        "open": False,
    }
