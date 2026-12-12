"""O computador renasce quando a imagem muda (12/dez): os contêineres de 3/dez ainda tinham o uv
velho, e a oficina nova não subia. Um `docker` falso, que anota os comandos, no lugar do motor."""

import sys
from pathlib import Path

import pytest

from campsverso_adapters.computer_docker import DockerComputer, DockerSettings

FAKE = """\
import sys
args = sys.argv[2:]
open(sys.argv[1], "a").write(" ".join(args) + "\\n")
if args[:4] == ["container", "inspect", "-f", "{{.Image}}"]:
    print("sha256:velha")
elif args[:4] == ["image", "inspect", "-f", "{{.Id}}"]:
    print("sha256:" + IMAGEM)
elif args[:4] == ["container", "inspect", "-f", "{{.State.Running}}"]:
    print("true")
"""


def _computer(tmp_path: Path, imagem: str) -> tuple[DockerComputer, Path]:
    script, log = tmp_path / "docker.py", tmp_path / "docker.log"
    script.write_text(f"IMAGEM = {imagem!r}\n" + FAKE)
    settings = DockerSettings(
        image="campsverso-computador:atual",
        docker=(sys.executable, str(script), str(log)),
        prefix="cv",
        gate_ports={"tiago": 9100},
    )
    return DockerComputer(settings, "mundo", "tiago"), log


@pytest.mark.parametrize(("imagem", "renasce"), [("nova", True), ("velha", False)])
async def test_o_computador_renasce_so_quando_a_imagem_muda(
    tmp_path: Path, imagem: str, renasce: bool
) -> None:
    computer, log = _computer(tmp_path, imagem)
    await computer.start()
    comandos = log.read_text().splitlines()
    apagados = [c for c in comandos if c.startswith("rm -f ")]
    esperado = ["rm -f cv-mundo-tiago", "rm -f cv-mundo-tiago-porteira"]
    assert apagados == (esperado if renasce else [])
