"""Raiz de composição do gateway (ADR-0050).

    uv run python -m campsverso_gateway.main --env config/env/local.yaml \\
        --world config/worlds/farm-camps-01.yaml

Serve o WebSocket da UI em ws://127.0.0.1:8765/ws (porta em `gateway` no ambiente). A senha do NATS
vem de NATS_GATEWAY_PASSWORD (gerada por `make secrets` em .env).
"""

import argparse
import asyncio
import contextlib
import os
import signal
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from campsverso_adapters import (
    ContractValidator,
    DiskBlobStore,
    JsonTelemetry,
    NatsBus,
    SystemWallClock,
    Uuid7Ids,
    load_env,
    load_roles,
    load_world,
)
from campsverso_adapters.access import (
    LOCAL_OWNER,
    Access,
    AccessError,
    SessionSigner,
    session_key,
)
from campsverso_adapters.certificate import CertificateError, read_server
from campsverso_adapters.identity_file import FileIdentity, IdentityFileError

# Fora do __init__ dos adaptadores: só o gateway carrega o FastAPI.
from campsverso_adapters.realtime_fastapi import FastApiRealtime, FichaRoutes, Lan
from campsverso_adapters.realtime_knowledge import KnowledgeRoutes
from campsverso_gateway.service import GatewayService
from campsverso_gateway.watch import WatchService


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="campsverso_gateway.main")
    parser.add_argument("--env", type=Path, default=Path("config/env/local.yaml"))
    parser.add_argument("--world", type=Path, default=Path("config/worlds/farm-camps-01.yaml"))
    parser.add_argument("--data-dir", type=Path, help="substitui data_dir do ambiente")
    parser.add_argument(
        "--organization-dir", type=Path, help="substitui knowledge.dir do ambiente (o M36)"
    )
    parser.add_argument("--nats-url", help="substitui nats.url do ambiente")
    parser.add_argument("--port", type=int, help="substitui gateway.port do ambiente")
    parser.add_argument(
        "--avatar", help="avatar acompanhado pela UI (padrão: a cadeira do jogador do mundo)"
    )
    parser.add_argument(
        "--watch", type=Path, help="assistir as corridas de uma rodada da arena (ADR-0068)"
    )
    parser.add_argument(
        "--login",
        action="store_true",
        help="pede o login e a senha, mesmo com gateway.login falso (o M33, ADR-0104)",
    )
    parser.add_argument("--pessoas", type=Path, help="substitui gateway.people do ambiente")
    parser.add_argument(
        "--rede",
        action="store_true",
        help="escuta também na rede de casa, por HTTPS, mesmo com gateway.lan falso (o M33)",
    )
    parser.add_argument(
        "--certificado", type=Path, help="substitui gateway.certificate do ambiente"
    )
    parser.add_argument(
        "--papeis",
        type=Path,
        default=Path("config/papeis.yaml"),
        help="os papéis: a visão e os comandos de cada um (o M33, ADR-0104)",
    )
    parser.add_argument(
        "--relogio-do-jogador",
        action="store_true",
        help="o jogador pausa e muda a velocidade (o sandbox; ADR-0074)",
    )
    return parser.parse_args(argv)


async def watch(args: argparse.Namespace) -> int:
    """O modo de assistir: sem NATS, a tela lê os arquivos de eventos de uma rodada (ADR-0068)."""
    telemetry = JsonTelemetry("gateway")
    env = load_env(args.env)
    service = WatchService(args.watch, Uuid7Ids(), telemetry)
    cartridge = service.cartridge() or load_world(args.world).cartridge
    settings = env.gateway
    port = args.port or settings.port
    realtime = FastApiRealtime(
        settings.host,
        port,
        settings.cartridges.maps(),
        settings.ui_dir,
        settings.cartridges.art(cartridge),
        runs=service.runs,
    )
    stop = asyncio.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(signum, stop.set)
    await service.start()
    server = asyncio.create_task(realtime.serve(service.handle))
    telemetry.info("gateway.watching", folder=str(args.watch), url=f"http://{settings.host}:{port}")
    try:
        while not stop.is_set() and service.failure is None and not server.done():
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), 0.5)
    finally:
        await realtime.stop()
        with contextlib.suppress(Exception):
            await asyncio.wait_for(server, 5)
        await service.stop()
    return 1 if service.failure is not None else 0


def _build(environ: Mapping[str, str]) -> dict[str, str] | None:
    """A versão que o supervisor do escritório vivo diz ao subir a pilha (ADR-0083), para a placa;
    sem supervisor, nenhuma."""
    commit, date = environ.get("CAMPSVERSO_COMMIT", ""), environ.get("CAMPSVERSO_COMMIT_DATE", "")
    return {"commit": commit, "date": date} if commit and date else None


def access(login: bool, people: Path, environ: Mapping[str, str]) -> Access:
    """A entrada (o M33, ADR-0104): sem login, toda tela é o proprietário local; com ele, as
    pessoas do arquivo e a chave da sessão do `.env`. Levanta AccessError se faltar uma delas."""
    if not login:
        return Access.open()
    identity = FileIdentity(people)
    try:
        if not identity.people():
            raise AccessError(f"nenhuma pessoa em {people}; make pessoa QUEM=<login> PAPEL=owner")
    except IdentityFileError as error:
        raise AccessError(str(error)) from error
    return Access(identity, SessionSigner(session_key(environ.get("GATEWAY_SESSION_KEY"))))


def home_network(on: bool, login: bool, port: int, folder: Path, now: datetime) -> Lan | None:
    """A rede de casa (o M33, ADR-0104): só com o login e com um certificado que ainda vale.
    Levanta AccessError com o motivo e o conserto, para o gateway recusar subir."""
    if not on:
        return None
    if not login:
        raise AccessError("a rede de casa só com o login: gateway.login: true e make pessoa")
    try:
        made = read_server(folder)
    except CertificateError as error:
        raise AccessError(str(error)) from error
    if made.days_left(now) <= 0:
        raise AccessError(f"o certificado venceu em {made.expires:%d/%m/%Y}; make certificado")
    hosts = (*made.names.dns, *(str(ip) for ip in made.names.ips))
    return Lan(port, made.cert, made.key, hosts)


def names(login: bool, people: Path) -> Callable[[], dict[str, str]]:
    """O nome de cada pessoa pelo login, para a tela dizer com quem está o gerente."""
    if not login:
        return lambda: {LOCAL_OWNER.login: LOCAL_OWNER.name}
    identity = FileIdentity(people)
    return lambda: {person.login: person.name for person in identity.people()}


async def run(args: argparse.Namespace) -> int:
    if args.watch is not None:
        return await watch(args)
    telemetry = JsonTelemetry("gateway")
    env, world = load_env(args.env), load_world(args.world)
    login, people = env.gateway.login or bool(args.login), args.pessoas or env.gateway.people
    try:
        entry = access(login, people, os.environ)
    except AccessError as error:
        telemetry.error("gateway.no_login", reason=str(error))
        return 2
    settings = env.gateway
    try:
        lan = home_network(
            settings.lan or bool(args.rede),
            login,
            settings.lan_port,
            args.certificado or settings.certificate,
            datetime.now(UTC),
        )
    except AccessError as error:
        telemetry.error("gateway.no_lan", reason=str(error))
        return 2
    password = os.environ.get("NATS_GATEWAY_PASSWORD")
    if not password:
        telemetry.error("gateway.no_credentials", hint="rode `make secrets`")
        return 2
    nats = await NatsBus.connect(
        args.nats_url or env.nats.url,
        user="gateway",
        password=password,
        name=f"gateway-{world.worldid}",
        streams=env.nats.streams,
        telemetry=telemetry,
    )
    data_dir: Path = args.data_dir or env.data_dir
    roles = load_roles(args.papeis)
    service = GatewayService(
        world.worldid,
        args.avatar or world.player,
        world.cartridge,
        nats,
        DiskBlobStore(data_dir / "gateway"),
        SystemWallClock(),
        Uuid7Ids(),
        telemetry,
        ContractValidator(),
        player_clock=args.relogio_do_jogador,
        build=_build(os.environ),
        screen=env.gateway.cartridges.screen(world.cartridge),
        # No escritório (o mundo com a oficina), o gerente sem tela ou sem uso volta à mente (o
        # M32, §7; ADR-0103); fora dele, nunca.
        release_after=(env.gateway.release_after_seconds or None) if world.workshop else None,
        idle_release_seconds=(
            (round(env.gateway.release_idle_minutes * 60) or None) if world.workshop else None
        ),
        roles=roles,
        names=names(login, people),
        login_required=entry.required,
    )
    # A ficha de cada pessoa na tela (o M34, ADR-0105): o que cada papel vê está nos papéis.
    fichas = FichaRoutes(
        people={k: f.model_dump(mode="json", exclude_none=True) for k, f in world.fichas.items()},
        sees=lambda person: roles[person.role].fichas,
        instructions=service.instructions,
        memories=service.memories,
    )
    knowledge = None
    if world.organization is not None:
        knowledge = KnowledgeRoutes(
            folder=(args.organization_dir or env.knowledge.dir) / world.organization,
            ask=service.knowledge,
            sends=lambda person: "propose" in roles[person.role].fos,
        )
    port = args.port or settings.port
    # As entregas da oficina (ADR-0080), para o "ver o patch" do gerente: as do sandbox ficam na
    # pasta dele, como a oficina do controlador.
    deliveries = None
    if world.workshop and env.workshop is not None:
        deliveries = env.workshop.deliveries if args.data_dir is None else data_dir / "entregas"
    realtime = FastApiRealtime(
        settings.host,
        port,
        settings.cartridges.maps(),
        settings.ui_dir,
        settings.cartridges.art(world.cartridge),
        deliveries=deliveries,
        status=service.health,
        notice=service.notice,
        alert=service.alert,
        homologation=service.homologation,
        access=entry,
        telemetry=telemetry,
        lan=lan,
        fichas=fichas if world.fichas else None,
        knowledge=knowledge,
    )
    stop = asyncio.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(signum, stop.set)
    server: asyncio.Task[None] | None = None
    try:
        await service.start()
        server = asyncio.create_task(realtime.serve(service.handle))
        telemetry.info(
            "gateway.running",
            worldid=world.worldid,
            url=f"ws://{settings.host}:{port}/ws",
            login=entry.required,
            lan=None if lan is None else f"https://{lan.names[0]}:{lan.port}/",
        )
        while not stop.is_set() and service.failure is None and not server.done():
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), 0.5)
        if service.failure is not None:
            telemetry.error("gateway.failed", error=repr(service.failure))
            return 1
        if server.done() and not stop.is_set() and server.exception() is not None:
            telemetry.error("gateway.server_failed", error=repr(server.exception()))
            return 1
        telemetry.info("gateway.stopped")
    finally:
        await realtime.stop()
        if server is not None:
            with contextlib.suppress(Exception):
                await asyncio.wait_for(server, 5)
        await service.stop()
        await nats.close()
    return 0


def main() -> None:
    sys.exit(asyncio.run(run(_parse(sys.argv[1:]))))


if __name__ == "__main__":
    main()
