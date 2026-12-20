"""O ensaio da homologação (o M35, ADR-0106): a ponta de um ramo deste repositório, no contêiner de
verdade, como o supervisor faz com o ramo de um projeto. Não chama modelo nem o GitHub.

Usa a imagem do computador do dev (`make computador-imagem`) e outra porta e outros nomes, para não
tocar na homologação do escritório vivo. A foto fica em `data/homologacao/`. No fim, a tela fica de
pé até o Ctrl+C, e o contêiner sai.

    uv run python -m campsverso_testkit.homologacao [--ramo main] [--imagem TAG] [--final] [--sair]
"""

import argparse
import asyncio
import subprocess
import time
from pathlib import Path

from campsverso_adapters import load_env
from campsverso_adapters.homologation_docker import (
    DockerHomologation,
    Failed,
    HomologationSettings,
    HomologationUnavailableError,
)

ROOT = Path(__file__).resolve().parents[4]
PORT = 8768


async def rehearse(
    branch: str,
    image: str | None,
    *,
    final: bool,
    leave: bool,
    world: str | None = None,
    tests: str | None = None,
) -> int:
    computer = load_env(ROOT / "config/env/local.yaml", ROOT).computer
    if computer is None:
        print("O config/env/local.yaml não tem o computador do dev.")
        return 1
    argv = ["git", "-C", str(ROOT), "rev-parse", f"{branch}^{{commit}}"]
    head = subprocess.run(argv, check=True, capture_output=True, text=True).stdout.strip()
    box = DockerHomologation(
        HomologationSettings(
            image=image or computer.image,
            repo=ROOT,
            photos=ROOT / "data/homologacao",
            gabaritos=ROOT / "data/gabaritos",
            port=PORT,
            remote=".",
            name="campsverso-homologacao-ensaio",
            docker=tuple(computer.docker),
        )
    )
    started = time.monotonic()
    print(f"Homologando {head[:7]} ({branch})...", flush=True)
    try:
        found = await box.homologate(branch, head, final=final, world=world, tests=tests)
    except HomologationUnavailableError as error:
        print(f"Não pôde julgar, e não é do ramo: {error}")
        return 1
    seconds = time.monotonic() - started
    if isinstance(found, Failed):
        print(f"Falhou em {found.step}, em {seconds:.0f} s:\n{found.report}")
        return 1
    print(f"Passou em {seconds:.0f} s. A foto: {found.photo}")
    try:
        if not leave:
            print(f"A tela: {box.url} (Ctrl+C para sair)", flush=True)
            await asyncio.Event().wait()
    finally:
        await box.remove()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="homologacao")
    parser.add_argument("--ramo", default="HEAD")
    parser.add_argument("--imagem", help="outra imagem; sem ela, a do config/env/local.yaml")
    parser.add_argument("--final", action="store_true", help="roda também o gabarito do projeto")
    parser.add_argument("--sair", action="store_true", help="não deixa a tela de pé")
    parser.add_argument("--mundo", help="o mundo do projeto, como no plano (ADR-0109)")
    parser.add_argument("--testes", help="o grupo de testes da tela do projeto, como no plano")
    args = parser.parse_args()
    try:
        return asyncio.run(
            rehearse(
                args.ramo,
                args.imagem,
                final=args.final,
                leave=args.sair,
                world=args.mundo,
                tests=args.testes,
            )
        )
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
