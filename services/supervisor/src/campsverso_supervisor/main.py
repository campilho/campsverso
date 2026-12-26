"""Raiz de composição do supervisor do escritório vivo (ADR-0083).

    make escritorio   # uv run --env-file .env python -m campsverso_supervisor.main

O mundo (`--world`) e as mentes (`--mind`) ficam no `estado.json`: sem eles, a subida repete os da
última. Um mundo diferente só sobe com `--trocar-mundo`, e `--sem-mente` desliga as mentes.

O escritório vivo roda numa pasta só dele, `--home` (padrão: `../campsverso-vivo`, ao lado do
repositório de trabalho), que o git e a pasta de trabalho não tocam:

    a/ b/        as duas worktrees, presas num commit do origin/main; uma é a viva
    dados/       o mundo: o estado do kernel, a memória do dev, o gateway, a guarda, o publicador
    arquivo/     o registro histórico, que nunca se reescreve
    nats/        o JetStream
    versoes/     as três últimas cópias para a volta e o diário da troca (supervisor.jsonl)
    logs/        um log por processo de cada pilha
    homologacao/ a foto de cada ponta do ramo de um projeto que passou na homologação (o M35)
    estado.json  qual worktree está viva, o commit, os recusados e a troca em andamento

O supervisor só troca para um commit com o CI verde no GitHub, que ele lê pelo App do dev (a chave
em `privado/`, que só o `openssl` lê). Sem a chave, ele não sobe: `--sem-ci` desliga o portão, para
o ensaio com um repositório local no papel do GitHub.

As senhas do NATS são geradas a cada subida. O `.env` chega pelo ambiente (`--env-file`), para a
mente que chama o modelo; o supervisor não o lê. A chave do App fica em `privado/`, e os programas
fixados (o `nats-server` e as mãos de fora, ADR-0093) em `.tools/`; cada worktree vê as duas pastas
por um link.
"""

import argparse
import asyncio
import os
import signal
import sys
import time
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path

from campsverso_adapters import (
    GitHubCodeHost,
    JsonTelemetry,
    WorldSettings,
    load_env,
    load_world,
    newest_office,
    world_with_minds,
)
from campsverso_adapters.homologation_docker import (
    DockerHomologation,
    Failed,
    HomologationSettings,
)
from campsverso_supervisor.cycle import CiCheck, Settings, Supervisor
from campsverso_supervisor.homologacao import Homologator, Scene, Verdict
from campsverso_supervisor.receita import ENV
from campsverso_supervisor.releases import GitReleases
from campsverso_supervisor.stack import DirVault, ProcessStacks, StackConfig, reap
from campsverso_supervisor.state import Journal, OtherWorldError, State, remember

# O que fica fora do git e vale para todas as versões: a chave do App e os programas fixados, como o
# Codex das mãos do Kenji, que a mente procura no `.tools/bin` da worktree viva (ADR-0093).
LINKS = ("privado", ".tools")


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="campsverso_supervisor.main")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="o repositório de trabalho")
    parser.add_argument("--home", type=Path, help="a pasta do escritório vivo")
    parser.add_argument("--world", help="o mundo (padrão: o da última subida, ou o mais novo)")
    parser.add_argument(
        "--trocar-mundo", action="store_true", help="sobe um mundo diferente do da última subida"
    )
    parser.add_argument("--port", type=int, default=8765, help="a porta do gateway")
    parser.add_argument("--nats-port", type=int, default=4232, help="a porta do NATS da pilha")
    parser.add_argument("--poll", type=float, default=60.0, help="segundos entre as voltas")
    parser.add_argument("--health", type=float, default=120.0, help="segundos de saúde na troca")
    parser.add_argument("--smoke", type=float, default=50.0, help="segundos de fumaça na cópia")
    parser.add_argument(
        "--mind",
        help="as mentes dos devs, que chamam o modelo, separadas por vírgula (padrão: as da"
        " última subida; sem nenhuma, o dev-script)",
    )
    parser.add_argument("--sem-mente", action="store_true", help="desliga as mentes: o dev-script")
    parser.add_argument(
        "--login",
        choices=["sim", "nao"],
        help="a entrada com a senha no gateway (o M33, ADR-0104); lembrada como as mentes",
    )
    parser.add_argument(
        "--rede",
        choices=["sim", "nao"],
        help="a rede de casa, por HTTPS, só com o login (o M33); lembrada como as mentes",
    )
    parser.add_argument(
        "--so-lembrar",
        action="store_true",
        help="só anota o mundo, as mentes, o login e a rede no estado.json, e sai",
    )
    parser.add_argument(
        "--offline", action="store_true", help="preparar as worktrees sem rede (uv e pnpm)"
    )
    parser.add_argument(
        "--sem-ci", action="store_true", help="troca sem olhar o CI (o ensaio com um repo local)"
    )
    parser.add_argument(
        "--servico",
        action="store_true",
        help="sob o launchd ou o systemd (o M32): a configuração errada sai com 0, para não voltar",
    )
    return parser.parse_args(argv)


def ci_check(args: argparse.Namespace, repo: Path) -> tuple[CiCheck, GitHubCodeHost] | None:
    """O CI de um commit pelo App do dev, ou None quando o mundo não fala com o GitHub."""
    settings = load_world(repo / args.world, repo).codehost
    if settings is None or settings.host != "github" or settings.key is None:
        return None
    if not settings.key.is_file() or settings.app_id is None or settings.installation_id is None:
        return None
    host = GitHubCodeHost.connect(
        settings.repo, settings.app_id, settings.installation_id, settings.key
    )
    return host.commit_ci, host


def _home(args: argparse.Namespace) -> Path:
    return (args.home or args.repo.resolve().parent / "campsverso-vivo").resolve()


def settle(args: argparse.Namespace) -> None:
    """O mundo e as mentes desta subida, lembrados da última no `estado.json`, que os guarda."""
    path = _home(args) / "estado.json"
    state = State.load(path)
    world = args.world
    if world is None and state.world is None:  # a primeira subida: o escritório mais novo
        repo = args.repo.resolve()
        world = newest_office(repo / "config" / "worlds").relative_to(repo).as_posix()
    remember(
        state,
        world,
        args.mind,
        switch=args.trocar_mundo,
        no_mind=args.sem_mente,
        login=_yes(args.login),
        lan=_yes(args.rede),
    )
    state.save(path)
    args.world, args.mind = state.world, state.mind
    args.login, args.rede = state.login, state.lan


def _yes(answer: str | None) -> bool | None:
    return None if answer is None else answer == "sim"


def world_source(home: Path, repo: Path, world: str) -> Path:
    """O arquivo do mundo de onde saem as chaves das pilhas (o script, a guarda, o publicador e o
    telefone): o da worktree viva, a versão que sobe, e o do repositório de trabalho só antes da
    primeira, sem worktree. O repositório de trabalho pode estar atrás do origin/main: em 6/dez,
    o checkout principal não tinha a seção `phone`, e a central ficou de fora."""
    live = home / State.load(home / "estado.json").live / world
    return live if live.is_file() else repo / world


class DockerBox:
    """O computador da homologação (o M35) como o laço dela o vê."""

    def __init__(self, docker: DockerHomologation) -> None:
        self._docker = docker
        self.url = docker.url

    async def judge(self, branch: str, head: str, final: bool, scene: Scene) -> Verdict:
        found = await self._docker.homologate(
            branch, head, final=final, world=scene.world, tests=scene.tests
        )
        if isinstance(found, Failed):
            return Verdict(step=found.step, report=found.report)
        return Verdict(photo=None if found.photo is None else str(found.photo))

    async def reopen(self, branch: str, head: str, scene: Scene) -> None:
        await self._docker.reopen(branch, head, world=scene.world)

    async def answering(self) -> bool:
        return await self._docker.answering()

    def gabarito(self, branch: str) -> str:
        return self._docker.gabarito_stamp(branch)

    async def remove(self) -> None:
        await self._docker.remove()


def homologator(
    repo: Path, home: Path, world: WorldSettings, journal: Journal
) -> Homologator | None:
    """A homologação do projeto aberto: só num mundo com o GitHub e com o computador dos devs, de
    onde vêm o motor do Docker e a imagem."""
    computer = load_env(repo / ENV, repo).computer
    if world.codehost is None or world.codehost.host != "github" or computer is None:
        return None
    settings = HomologationSettings(
        image=computer.image,
        repo=repo,
        photos=home / "homologacao",
        gabaritos=repo / "data/gabaritos",
        docker=tuple(computer.docker),
    )
    return Homologator(
        DockerBox(DockerHomologation(settings)), journal, time.monotonic, folder=settings.photos
    )


def compose(args: argparse.Namespace, ci: CiCheck | None = None) -> Supervisor:
    repo = args.repo.resolve()
    home = _home(args)
    world = load_world(world_source(home, repo, args.world), repo)
    journal = home / "versoes" / "supervisor.jsonl"
    config = StackConfig(
        world=args.world,
        data=home / "dados",
        archive=home / "arquivo",
        nats_store=home / "nats",
        logs=home / "logs",
        nats_bin=repo / ".tools" / "bin" / "nats-server",
        nats_port=args.nats_port,
        gateway_port=args.port,
        environ=dict(os.environ),
        pids=home / "pids.json",
        script=world.script,
        budget=world.budget is not None,
        codehost=world.codehost is not None,
        phone=world.phone is not None,
        journal=journal,
        organization=home / "organizacao",
        mind=args.mind,
        login=bool(args.login),
        lan=bool(args.rede),
        world_for=world_with_minds,  # o gerente de mente (o M29): a mente dele vira o padrão
        smoke_seconds=args.smoke,
    )
    releases = GitReleases(repo, links={name: repo / name for name in LINKS}, offline=args.offline)

    def now() -> datetime:
        return datetime.now().astimezone()

    diary = Journal(journal, now)
    return Supervisor(
        home,
        releases,
        ProcessStacks(home, config),
        DirVault(config.data, config.nats_store, home / "versoes", now),
        diary,
        Settings(poll_seconds=args.poll, health_seconds=args.health),
        ci=ci,
        homologator=homologator(repo, home, world, diary),
    )


async def run(args: argparse.Namespace) -> int:
    telemetry = JsonTelemetry("supervisor")
    # Uma configuração errada não se conserta sozinha: no terminal, sai com 2; como serviço, com 0,
    # e o launchd (o KeepAlive com SuccessfulExit falso) não a repete em laço (o plano do M32, §3).
    wrong = 0 if args.servico else 2
    try:
        settle(args)
    except OtherWorldError as error:
        telemetry.error("supervisor.other_world", hint=str(error))
        return wrong
    if args.so_lembrar:
        telemetry.info(
            "supervisor.remembered", world=args.world, mind=args.mind, login=args.login,
            lan=args.rede,
        )  # fmt: skip
        return 0
    gate = None if args.sem_ci else ci_check(args, args.repo.resolve())
    if gate is None and not args.sem_ci:
        telemetry.error(
            "supervisor.no_ci",
            hint="sem o codehost do GitHub e a chave do App, não há CI; --sem-ci desliga",
        )
        return wrong
    supervisor = compose(args, None if gate is None else gate[0])
    if killed := reap(supervisor.home / "pids.json", str(supervisor.home)):
        telemetry.warning("supervisor.reaped", pids=killed)
    stop = asyncio.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(signum, stop.set)
    telemetry.info(
        "supervisor.running",
        home=str(supervisor.home),
        port=args.port,
        ci=gate is not None,
        world=args.world,
        mind=args.mind,
        login=args.login,
        lan=args.rede,
    )
    try:
        await supervisor.run(stop)
    except Exception as error:
        telemetry.error("supervisor.failed", error=repr(error))
        return 1
    finally:
        if gate is not None:
            await gate[1].aclose()
    telemetry.info("supervisor.stopped", commit=supervisor.state.commit)
    return 0


def main() -> None:
    sys.exit(asyncio.run(run(_parse(sys.argv[1:]))))


if __name__ == "__main__":
    main()
