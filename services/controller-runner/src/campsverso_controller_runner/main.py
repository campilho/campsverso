"""Raiz de composição do controller-runner.

    uv run python -m campsverso_controller_runner.main --controller farmer
    uv run python -m campsverso_controller_runner.main --replay data/archive/farm-camps-01
    uv run python -m campsverso_controller_runner.main --mind camps
    uv run python -m campsverso_controller_runner.main --helpers --world config/worlds/<morada>.yaml

O script vem de um entry point do grupo `campsverso.controllers` (ADR-0011); a mente, do grupo
`campsverso.minds`, com o modelo, o esforço e a fita lidos de `minds.<avatar>` no arquivo do mundo
(ADR-0059), e a porta de modelo montada aqui: adaptador da Anthropic, fita e medidor (ADR-0058).
O replay lê as propostas de um arquivo de eventos gravado. Os ajudantes (ADR-0072) são vários
avatares num processo, um script de cada um, com a lista em `helpers.avatars` no arquivo do mundo;
sem ajudantes no mundo, o processo só espera. A mente do gerente (o M29, o passo 8) tem o
telefonista dos ajudantes como rotina e não assume o avatar: o arquivo do mundo a põe como o padrão
dele. A senha do NATS vem de NATS_CONTROLLER_PASSWORD
(script e replay), NATS_MIND_PASSWORD (a mente) ou NATS_HELPERS_PASSWORD (os ajudantes).
"""

import argparse
import asyncio
import contextlib
import os
import signal
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from campsverso_adapters import (
    DiskBlobStore,
    JsonTelemetry,
    MeteredModel,
    NatsBus,
    RecordingModel,
    SqliteMemory,
    SystemWallClock,
    Uuid7Ids,
    ValidatingBus,
    direct_upstreams,
    for_world,
    key_variable,
    load_env,
    load_world,
    model_port,
    provider_of,
    read_world_archive,
)
from campsverso_adapters.computer_docker import DockerComputers, DockerSettings
from campsverso_adapters.hands_outside import OUTSIDE_KEYS, outside_hands
from campsverso_adapters.settings import EnvSettings, MindSettings, WorldSettings
from campsverso_adapters.workshop_local import LocalWorkshop
from campsverso_adapters.workshop_machine import MachineWorkshop
from campsverso_adapters.workshop_review import review
from campsverso_controller_runner import memories
from campsverso_controller_runner.knowledge import KnowledgeLine
from campsverso_controller_runner.manager_desk import ProjectDesk, decision_system, team_of
from campsverso_controller_runner.manager_mind import ManagerMind
from campsverso_controller_runner.office_mind import OfficeMind
from campsverso_controller_runner.replay import ReplayRunner, recorded_proposals
from campsverso_controller_runner.runner import (
    ControllerRunner,
    SimTime,
    load_controller,
    load_mind,
)
from campsverso_controller_runner.workshop import WorkshopSession
from campsverso_mind import LlmController, Memory, MemoryProfile, MemorySettings, Mind
from campsverso_ports import (
    EventBus,
    Hands,
    HandsLimits,
    ModelPort,
    Subscription,
    Telemetry,
    WorkshopPort,
)


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="campsverso_controller_runner.main")
    parser.add_argument("--env", type=Path, default=Path("config/env/local.yaml"))
    parser.add_argument("--world", type=Path, default=Path("config/worlds/farm-camps-01.yaml"))
    parser.add_argument(
        "--avatar", help="o avatar conduzido (padrão: o `avatar` do arquivo do mundo; ADR-0092)"
    )
    parser.add_argument("--nats-url", help="substitui nats.url do ambiente")
    parser.add_argument(
        "--data-dir",
        type=Path,
        help="substitui data_dir do ambiente para a oficina e a memória (ADR-0080): o sandbox",
    )
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--controller", help="nome do controlador (entry point), ex.: farmer")
    which.add_argument("--replay", type=Path, help="pasta do arquivo de eventos da sessão")
    which.add_argument(
        "--mind", help="nome da mente (entry point campsverso.minds), ex.: camps (ADR-0059)"
    )
    which.add_argument(
        "--helpers", action="store_true", help="os ajudantes do mundo, um script cada (ADR-0072)"
    )
    parser.add_argument("--replay-id", default="replay/sessao", help="controllerid do replay")
    return parser.parse_args(argv)


def _yield_sessions(runners: Sequence[ControllerRunner | ReplayRunner]) -> None:
    for runner in runners:
        controller = getattr(runner, "controller", None)
        pause = getattr(controller, "yield_sessions", None)
        if callable(pause):
            pause()


async def _until_stopped(
    runners: Sequence[ControllerRunner | ReplayRunner],
) -> BaseException | None:
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for signum in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(signum, stop.set)
    # A troca de versão pede a pausa (o plano do M32, §4): o supervisor manda o `SIGUSR1` às
    # mentes, e cada uma fecha a sessão em voo no próximo passo, com a nota.
    loop.add_signal_handler(signal.SIGUSR1, _yield_sessions, runners)
    while not stop.is_set():
        failed = next((r.failure for r in runners if r.failure is not None), None)
        if failed is not None:
            return failed
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), 0.5)
    return None


async def run(args: argparse.Namespace) -> int:
    telemetry = JsonTelemetry("controller-runner")
    env, world = load_env(args.env), load_world(args.world)
    env = for_world(env, world)  # os modelos que o mundo chama direto (ADR-0110, decisão 16)
    # Os avatares do processo: o dado; a mente, o dela na seção `minds` (ADR-0093); o script, os
    # devs do mundo, um runner para cada; sem nada disso, o avatar do mundo (ADR-0092).
    chosen = args.avatar
    if chosen is None and args.mind is not None:
        chosen = next((a for a, m in world.minds.items() if m.mind == args.mind), None)
    devs = [chosen] if chosen is not None else list(world.devs or (world.avatar,))
    args.avatar = chosen or world.avatar
    if args.helpers and not world.helpers:
        # O Procfile sobe o processo em todo mundo; sem ajudantes, ele só espera o fim.
        telemetry.info("helpers.none", world=world.worldid)
        await _until_stopped(())
        return 0
    user = "mind" if args.mind is not None else "helpers" if args.helpers else "controller"
    password = os.environ.get(f"NATS_{user.upper()}_PASSWORD")
    if not password:
        telemetry.error("controller.no_credentials", user=user, hint="rode `make secrets`")
        return 2
    nats = await NatsBus.connect(
        args.nats_url or env.nats.url,
        user=user,
        password=password,
        name=f"{user}-{world.worldid}-{'ajudantes' if args.helpers else args.avatar}",
        streams=env.nats.streams,
        telemetry=telemetry,
    )
    bus: EventBus = ValidatingBus(nats) if env.validate_events else nats
    clock, ids = SystemWallClock(), Uuid7Ids()
    runners: list[ControllerRunner | ReplayRunner] = []
    listing: Memory | None = None  # a memória que responde à ficha da tela (o M34)
    if args.helpers:
        runners = [
            ControllerRunner(
                world.worldid,
                avatar,
                load_controller(world.helper_script, avatar),
                bus,
                ids,
                clock,
                telemetry,
            )
            for avatar in world.helpers
        ]
        telemetry.info("helpers.loaded", avatars=list(world.helpers), script=world.helper_script)
    elif args.replay is not None:
        recording = recorded_proposals(read_world_archive(args.replay), args.avatar)
        runners = [
            ReplayRunner(
                world.worldid, args.avatar, args.replay_id, recording, bus, ids, clock, telemetry
            )
        ]
        telemetry.info("replay.loaded", proposals=len(recording), source=str(args.replay))
    elif args.mind is not None:
        settings = world.minds.get(args.avatar)
        if settings is None or settings.mind != args.mind:
            telemetry.error(
                "mind.not_configured",
                avatar=args.avatar,
                mind=args.mind,
                hint=f"minds.{args.avatar}.mind no arquivo do mundo (ADR-0059)",
            )
            await nats.close()
            return 2
        # A Anthropic, a OpenRouter (ADR-0074) ou a DeepSeek (o M38).
        key = key_variable(settings.model, env.routes, env.direct)
        if settings.cassette_mode != "replay" and not os.environ.get(key):
            telemetry.error("mind.no_api_key", hint=f"{key} no .env (ADR-0058)")
            await nats.close()
            return 2
        sim_time = SimTime()
        ref = {"type": "llm", "id": settings.id}
        # Em replay a fita basta: nem chave nem rede.
        inner: ModelPort | None = (
            None
            if settings.cassette_mode == "replay"
            else model_port(settings.model, routes=env.routes, clock=clock, direct=env.direct)
        )
        recorder = RecordingModel(
            inner, settings.cassette_path, settings.cassette_mode, clock=clock
        )
        port = MeteredModel(
            recorder,
            bus=bus,
            worldid=world.worldid,
            cartridge=world.cartridge,
            controller=ref,
            prices=env.models,
            clock=clock,
            ids=ids,
            sim_clock=sim_time,
        )
        port.assert_priced(settings.model)
        if settings.reflection_model is not None:
            port.assert_priced(settings.reflection_model)
        if settings.decision_model is not None:
            port.assert_priced(settings.decision_model)
        mind = load_mind(args.mind)
        ficha = world.fichas.get(args.avatar)
        if ficha is not None and mind.with_functions is not None:
            # As funções do mundo (o M38, ADR-0110): as mesmas que o kernel dá ao avatar.
            mind = mind.with_functions([f.root for f in ficha.functions or ()])
        if mind.switchboard and world.default_controllers.get(args.avatar) != ("llm", settings.id):
            # A mente do gerente não assume: sem ser o padrão, a vez nunca chegaria a ela.
            telemetry.error(
                "mind.not_default",
                avatar=args.avatar,
                hint=f"controllers.{args.avatar}: {{type: llm, id: {settings.id}, default: true}}",
            )
            await nats.close()
            return 2
        # O FOS 9000 (o M36, ADR-0107): só no mundo que tem uma organização.
        line = (
            None
            if world.organization is None
            else KnowledgeLine(bus, world.worldid, args.avatar, telemetry)
        )
        memory: Memory | None = None
        if settings.memory_enabled:  # o caderno (ADR-0060): um arquivo por avatar, fora do snapshot
            memory_path = settings.memory_path or (
                (args.data_dir or env.data_dir) / world.worldid / "memory" / f"{args.avatar}.sqlite"
            )
            memory = Memory(
                SqliteMemory(memory_path),
                args.avatar,
                MemorySettings(
                    reflection_model=settings.reflection_model,
                    reflection_effort=settings.reflection_effort,
                    reflection_max_tokens=settings.reflection_max_tokens,
                    # O perfil do mundo (o plano do M24, §2.2): sem ele, o da fazenda.
                    profile=(mind.memory or MemoryProfile()).sharing(line is not None),
                ),
            )
            telemetry.info("mind.memory", path=str(memory_path))
        workshop = _workshop(env, world, args.avatar, args.data_dir) if mind.workshop else None
        if workshop is not None:
            # A mente com rotina do escritório (ADR-0080): a rotina é o script do mundo, e o
            # modelo trabalha na oficina e conversa.
            brain: LlmController | OfficeMind | ManagerMind = OfficeMind(
                load_controller(world.script, args.avatar),
                mind,
                port,
                workshop,
                controller_id=settings.id,
                avatar_id=args.avatar,
                model=settings.model,
                session_tools=mind.workshop,
                session_instructions=mind.session,
                chat_instructions=mind.conversation,
                effort=settings.effort,
                telemetry=telemetry,
                memory=memory,
                # As mãos (ADR-0089): o pedido escolhe na prancheta; sem escolha, o padrão do mundo.
                hands=_outside_hands(
                    settings,
                    port,
                    (args.data_dir or env.data_dir) / world.worldid,
                    telemetry,
                    env.direct,
                ),
                default_harness=settings.hands,
                hands_model=settings.hands_model,
                hands_effort=settings.hands_effort,
                plan_model=settings.plan_model,
                plan_effort=settings.plan_effort,
                hands_instructions=mind.hands_session,
                model_ok=lambda model: (
                    model in env.models
                    and provider_of(model, env.routes, env.direct)
                    == provider_of(settings.model, env.routes, env.direct)
                ),
                spent=port.ticket_cost,
                hold_on_cap=world.budget is not None
                and world.budget.on_exceeded == "pause_sessions",
                limits=hands_limits(settings),
                # O FOS 9000 (o M36, ADR-0107): o dev pergunta da mesa, no mundo que tem o acervo.
                knowledge=line,
            )
        elif mind.switchboard:
            # O gerente de mente (o M29, o passo 8): a rotina é o telefonista dos ajudantes, e o
            # modelo olha cada mão aberta uma vez, antes de ligar.
            brain = ManagerMind(
                load_controller(world.helper_script, args.avatar),
                mind,
                port,
                controller_id=settings.id,
                avatar_id=args.avatar,
                model=settings.model,
                effort=settings.effort,
                max_tokens=settings.max_tokens,
                desk=_project_desk(env, world, settings, mind, port, args, telemetry),
                knowledge=line,
                telemetry=telemetry,
            )
        else:
            brain = LlmController(
                mind,
                port,
                controller_id=settings.id,
                avatar_id=args.avatar,
                model=settings.model,
                effort=settings.effort,
                max_tokens=settings.max_tokens,
                telemetry=telemetry,
                memory=memory,
            )
        runner = ControllerRunner(
            world.worldid,
            args.avatar,
            brain,
            bus,
            ids,
            clock,
            telemetry,
            cartridge=world.cartridge,
            possess=not isinstance(brain, ManagerMind),  # o gerente de mente já é o padrão
            sim_time=sim_time,
        )
        if isinstance(brain, OfficeMind) and workshop is not None:
            brain.propose = runner.propose_now
            workshop.publish = runner.publish_observed
        runners = [runner]
        listing = memory  # a resposta à pergunta das memórias, para a ficha da tela (o M34)
        telemetry.info(
            "mind.loaded",
            mind=args.mind,
            model=settings.model,
            effort=settings.effort,
            cassette=str(settings.cassette_path),
            mode=settings.cassette_mode,
        )
    else:
        for dev in devs:
            controller = load_controller(args.controller, dev)
            session = _workshop(env, world, dev, args.data_dir)
            runner = ControllerRunner(
                world.worldid, dev, controller, bus, ids, clock, telemetry, workshop=session
            )
            if session is not None:
                session.publish = runner.publish_observed
                telemetry.info("controller.workshop", world=world.worldid, avatar=dev)
            runners.append(runner)
    answering: Subscription | None = None
    try:
        for each in runners:
            await each.start()
        if listing is not None:
            answering = await bus.answer(
                memories.subject(world.worldid, args.avatar),
                memories.responder(world.worldid, listing, telemetry),
            )
        telemetry.info("controller.running", avatars=[r.avatar_id for r in runners])
        failure = await _until_stopped(runners)
        if failure is not None:
            telemetry.error("controller.failed", error=repr(failure))
            return 1
        telemetry.info("controller.stopped")
    finally:
        if answering is not None:
            await answering.unsubscribe()
        for each in runners:
            await each.stop()
        await nats.close()
    return 0


def _outside_hands(
    settings: MindSettings,
    meter: MeteredModel,
    data: Path,
    telemetry: Telemetry,
    direct_models: Mapping[str, str] | None = None,
) -> dict[str, Hands]:
    """As mãos de fora (ADR-0089; ADR-0093): o Claude Code, o Codex e o Antigravity, cada um com a
    chave do laboratório dele, que só a porta das mãos vê, e o programa fixado no `.tools/bin`
    desta pasta. Sem a chave, aquela mão fica de fora, e o pedido que a escolher vai ao sistema
    padrão do dev. A conversa de cada sessão fica em `<dados>/maos/`; com a fita do mundo, a da
    porta de cada mão fica ao lado dela (a do Claude Code em `<fita>-maos.jsonl`, as outras em
    `<fita>-maos-<harness>.jsonl`), e na reprodução ela basta."""
    mode = settings.cassette_mode
    stem = settings.cassette_path.stem
    built: dict[str, Hands] = {}
    missing: list[str] = []

    def warn(event: str, fields: Mapping[str, Any]) -> None:
        telemetry.warning(event, **fields)

    direct = direct_upstreams(direct_models or {})
    for harness, variable in OUTSIDE_KEYS.items():
        key = os.environ.get(variable, "")
        if not key and mode != "replay":
            missing.append(variable)
            continue
        suffix = "maos" if harness == "claude_code" else f"maos-{harness}"
        tape = settings.cassette_path.with_name(f"{stem}-{suffix}.jsonl")
        # O Claude Code leva também os modelos dos provedores diretos (a DeepSeek, o M38).
        extra: dict[str, Any] = {"direct": direct} if harness == "claude_code" else {}
        built[harness] = outside_hands(
            harness,
            meter,
            api_key=key,
            home=data / "maos",
            tools=Path.cwd() / ".tools" / "bin",
            tape=None if mode == "live" else tape,
            tape_mode=None if mode == "live" else mode,
            warn=warn,
            **extra,
        )
    telemetry.info("mind.hands", available=["api", *built], missing=missing)
    return built


def _project_desk(
    env: EnvSettings,
    world: WorldSettings,
    settings: MindSettings,
    mind: Mind,
    port: ModelPort,
    args: argparse.Namespace,
    telemetry: Telemetry,
) -> ProjectDesk | None:
    """O andar da decisão do gerente (o M35, ADR-0106), quando a ficha ou o mundo dizem o modelo. O
    diff de cada entrega vem do mesmo depósito em que as oficinas o gravam."""
    if settings.decision_model is None or not mind.decision:
        return None
    deliveries = None
    if env.workshop is not None:
        folder = env.workshop.deliveries if args.data_dir is None else args.data_dir / "entregas"
        deliveries = DiskBlobStore(folder)
    return ProjectDesk(
        port,
        avatar_id=args.avatar,
        model=settings.decision_model,
        system=decision_system(mind),
        tools=mind.decision,
        team=team_of(world.fichas),
        deliveries=deliveries,
        effort=settings.decision_effort,
        max_tokens=settings.decision_max_tokens,
        telemetry=telemetry,
    )


def _workshop(
    env: EnvSettings, world: WorldSettings, avatar: str, data_dir: Path | None
) -> WorkshopSession | None:
    """A oficina do dev (ADR-0080), num mundo que a pede (`workshop: true`): o clone sai deste
    repositório, e a revisão lê a lista de palavras proibidas, quando ela existe. Com `data_dir`
    (o sandbox), os espaços e as entregas ficam nele."""
    if not world.workshop or env.workshop is None:
        return None
    root = env.workshop.root if data_dir is None else data_dir / "oficina"
    deliveries = env.workshop.deliveries if data_dir is None else data_dir / "entregas"
    path = env.workshop.forbidden_words
    words: list[str] = []
    if path is not None and path.is_file():
        words = [w.strip() for w in path.read_text(encoding="utf-8").splitlines() if w.strip()]
    return WorkshopSession(
        world.worldid,
        avatar,
        _shop(env, world, avatar, root),
        DiskBlobStore(deliveries),
        lambda diff, clearance: review(diff, words, clearance),
    )


def _shop(env: EnvSettings, world: WorldSettings, avatar: str, root: Path) -> WorkshopPort:
    """A oficina no Mac, como até o M27, ou no computador do dev (ADR-0096), quando o mundo o pede:
    um contêiner do dev, com a casa num volume e a rede só até a porta das mãos."""
    # O ramo de um projeto (o M35) vem do repositório de fora, num mundo que fala com ele.
    remote = "origin" if world.codehost and world.codehost.host == "github" else None
    if not world.computer:
        return LocalWorkshop(Path.cwd(), root, remote=remote)
    box = env.computer
    if box is None:
        raise SystemExit(
            f"o mundo {world.worldid} pede o computador do dev, e o ambiente não tem a seção"
            " computador (ADR-0096)"
        )
    settings = DockerSettings(
        image=box.image,
        gate_host=box.gate_host,
        add_host=box.add_host,
        memory=box.memory,
        cpus=box.cpus,
        prefix=box.prefix,
        docker=box.docker,
        gate_ports=box.gate_ports,
    )
    computer = DockerComputers(settings).computer(world.worldid, avatar)
    return MachineWorkshop(computer, Path.cwd(), root / "computador", remote=remote)


def hands_limits(settings: MindSettings) -> HandsLimits:
    """Os tetos de cada sessão das mãos (o M34, ADR-0105): da ficha e do mundo, e o que nenhum
    dos dois diz é o padrão da porta."""
    base = HandsLimits()
    return HandsLimits(
        max_turns=settings.hands_turns or base.max_turns,
        max_usd=settings.hands_usd or base.max_usd,
        max_seconds=base.max_seconds
        if settings.hands_minutes is None
        else settings.hands_minutes * 60.0,
    )


def main() -> None:
    sys.exit(asyncio.run(run(_parse(sys.argv[1:]))))


if __name__ == "__main__":
    main()
