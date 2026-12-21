"""Raiz de composição do serviço do FOS 9000 (o M36, ADR-0107).

    uv run python -m campsverso_knowledge.main --env config/env/local.yaml \
        --world config/worlds/office-campsverso-demo.yaml

Num mundo sem `organization`, o processo só espera. A senha do NATS vem de
`NATS_KNOWLEDGE_PASSWORD`.

A organização mora em `<pasta>/<nome>/`, fora do repositório e dos dados do mundo, porque vai de um
mundo para o outro e a volta de versão não a desfaz (a decisão 3):
- `acervo.sqlite`: as fichas, os trechos, a busca e o registro;
- `originais/`: os arquivos carregados, pelo hash;
- `entrada/`: onde o gateway deixa o arquivo que acabou de chegar.

Sem `--modelo`, o serviço não chama modelo nenhum: a busca, a Revisão e o Registro funcionam, e uma
pergunta é recusada com o motivo. Com ele, precisa de `ANTHROPIC_API_KEY`.

Ao subir, o serviço lê os documentos do repositório em que roda (`repository.py`), que é o da versão
no ar, e atualiza o que mudou.
"""

import argparse
import asyncio
import contextlib
import os
import re
import signal
import sqlite3
import sys
from collections.abc import Awaitable, Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from campsverso_adapters import (
    AnthropicModel,
    ArchivedFacts,
    DiskBlobStore,
    EnvSettings,
    JsonTelemetry,
    MeteredModel,
    NatsBus,
    ProcessDocumentReader,
    SqliteKnowledge,
    SystemWallClock,
    Uuid7Ids,
    cost_usd,
    load_env,
    load_world,
)
from campsverso_adapters.contract_validation import message_validator
from campsverso_adapters.document_parse import markdown_sections
from campsverso_knowledge.answer import Asker, Desk
from campsverso_knowledge.intake import Intake
from campsverso_knowledge.library import Library, stamp
from campsverso_knowledge.memories import PREFIX, memory_drafts
from campsverso_knowledge.minutes import DESIGNS, MEETINGS, QUESTIONS, minutes_drafts
from campsverso_knowledge.repository import repository_drafts
from campsverso_knowledge.service import ASK, PULSE, REPLY, KnowledgeService, Valid
from campsverso_ports import Draft, EventBus, KnowledgeError, ModelPort, ModelResponse, WallClock

TIMEZONE = ZoneInfo("America/Sao_Paulo")
MEMORIES_SECONDS = 1800.0  # as memórias mudam uma vez por dia, na revisão da manhã
MINUTES_SECONDS = 300.0  # a ata chega à Revisão até cinco minutos depois da reunião
CONTROLLER = {"type": "llm", "id": "llm/fos"}  # quem fez a chamada, nos `llm.call.*`


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="campsverso_knowledge.main")
    parser.add_argument("--env", type=Path, default=Path("config/env/local.yaml"))
    parser.add_argument(
        "--world", type=Path, default=Path("config/worlds/office-campsverso-demo.yaml")
    )
    parser.add_argument("--nats-url", help="substitui nats.url do ambiente")
    parser.add_argument(
        "--organization-dir", type=Path, help="substitui knowledge.dir do ambiente (o sandbox)"
    )
    parser.add_argument(
        "--archive-dir", type=Path, help="o arquivo dos fatos, para as memórias (archive.dir)"
    )
    parser.add_argument(
        "--modelo", dest="model", action="store_true", help="responde às perguntas, chamando a API"
    )
    return parser.parse_args(argv)


def validators() -> Valid:
    """A conferência estrita das mensagens do acervo, pelo tipo de cada uma."""
    by_type = {
        ASK: message_validator("contracts://live/knowledge.ask.v1"),
        REPLY: message_validator("contracts://live/knowledge.reply.v1"),
        PULSE: message_validator("contracts://live/knowledge.v1"),
    }

    def valid(message: Mapping[str, Any]) -> bool:
        check = by_type.get(str(message.get("type")))
        return check is not None and not check(message)

    return valid


def metered(
    inner: ModelPort, env: EnvSettings, bus: EventBus, worldid: str, cartridge: str
) -> ModelPort:
    """O modelo do FOS, com o custo de cada chamada no barramento: a guarda do mundo o soma."""
    return MeteredModel(
        inner,
        bus=bus,
        worldid=worldid,
        cartridge=cartridge,
        controller=CONTROLLER,
        prices=env.models,
        clock=SystemWallClock(),
        ids=Uuid7Ids(),
        service="knowledge",
    )


def cost_of(env: EnvSettings) -> Callable[[ModelResponse, str], float]:
    def cost(response: ModelResponse, model: str) -> float:
        if response.replayed:
            return 0.0
        paid = response.usage.cost_usd
        return cost_usd(response.usage, env.models[model]) if paid is None else paid

    return cost


def model_of(
    env: EnvSettings, environ: Mapping[str, str], clock: WallClock
) -> AnthropicModel | None:
    """A porta do modelo, quando há um escolhido, com preço, e a chave dele."""
    settings = env.knowledge
    names = [name for name in (settings.model, settings.writer) if name]
    if not names or not environ.get("ANTHROPIC_API_KEY"):
        return None
    for name in names:
        if name not in env.models:
            raise LookupError(f"modelo sem preço na tabela do ambiente: {name}")
    return AnthropicModel(clock=clock)


def commit_of(environ: Mapping[str, str]) -> str | None:
    """O commit da versão no ar, que o supervisor diz; sem ele, a origem é só o caminho."""
    commit = environ.get("CAMPSVERSO_COMMIT", "")
    return commit if re.fullmatch(r"[0-9a-f]{7,64}", commit) else None


async def run(args: argparse.Namespace) -> int:
    telemetry = JsonTelemetry("knowledge")
    env, world = load_env(args.env), load_world(args.world)
    stop = asyncio.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(signum, stop.set)
    if world.organization is None:
        telemetry.info("knowledge.idle", worldid=world.worldid, hint="o mundo não tem organização")
        await stop.wait()
        return 0
    password = os.environ.get("NATS_KNOWLEDGE_PASSWORD")
    if not password:
        telemetry.error("knowledge.no_credentials", hint="rode `make secrets`")
        await stop.wait()
        return 0
    home: Path = (args.organization_dir or env.knowledge.dir) / world.organization
    inbox = home / "entrada"
    inbox.mkdir(parents=True, exist_ok=True)
    for left in inbox.iterdir():  # o que ficou de uma queda: a pessoa carrega de novo
        left.unlink()
    try:
        port = SqliteKnowledge(home / "acervo.sqlite")
    except (KnowledgeError, sqlite3.DatabaseError) as error:
        telemetry.error("knowledge.unreadable", error=str(error))
        return 2
    clock, blobs = SystemWallClock(), DiskBlobStore(home)
    changed, asked = _Later(), _LaterAsync()
    inner = model_of(env, os.environ, clock) if args.model else None
    library = Library(
        port,
        clock,
        TIMEZONE,
        organization=world.organization,
        cap_usd=env.knowledge.usd_per_month,
        model=env.knowledge.model or "" if inner is not None else "",
        changed=changed,
    )
    bus = await NatsBus.connect(
        args.nats_url or env.nats.url,
        user="knowledge",
        password=password,
        name=f"knowledge-{world.worldid}",
        streams=env.nats.streams,
        telemetry=telemetry,
    )
    receiving = _Later()
    intake = Intake(library, inbox, blobs, ProcessDocumentReader(), receiving)
    ids = Uuid7Ids()

    def asker(name: str | None) -> Asker | None:
        if inner is None or name is None:
            return None
        port = metered(inner, env, bus, world.worldid, world.cartridge)
        return Asker(library, port, name, cost_of(env))

    desk = Desk(
        library,
        asker(env.knowledge.model),
        ids.new_id,
        telemetry,
        monotonic=clock.monotonic,
        writer=asker(env.knowledge.writer),
        asked=asked,
        changed=changed,
    )
    service = KnowledgeService(
        world.worldid,
        bus,
        library,
        intake,
        blobs,
        desk,
        clock,
        ids,
        telemetry,
        world.cartridge,
        validators(),
    )
    changed.call, receiving.call, asked.call = service.changed, service.working, service.asked
    drafts = repository_drafts(
        Path.cwd(), stamp(clock.now()), markdown_sections, commit_of(os.environ)
    )
    archive = ArchivedFacts(args.archive_dir or env.archive_dir, PREFIX)
    worlds = (*world.memories_from, world.worldid)
    names = {who: str(ficha.name) for who, ficha in world.fichas.items()}

    def read_memories() -> list[Draft]:
        return memory_drafts((fact for w in worlds for fact in archive.read(w)), names)

    # Só as atas deste mundo: as reuniões começam com ele, e os de antes não tinham nenhuma.
    held_here = [
        ArchivedFacts(args.archive_dir or env.archive_dir, prefix)
        for prefix in (MEETINGS, QUESTIONS, DESIGNS)
    ]

    def read_minutes() -> list[Draft]:
        return minutes_drafts(
            (f for source in held_here for f in source.read(world.worldid)), names
        )

    async def take_minutes() -> None:
        while True:
            try:
                if added := service.minutes(await asyncio.to_thread(read_minutes)):
                    telemetry.info("knowledge.minutes", added=added)
            except (OSError, ValueError, LookupError) as error:  # tenta de novo na volta seguinte
                telemetry.error("knowledge.minutes_failed", error=repr(error))
            await asyncio.sleep(MINUTES_SECONDS)

    async def remember() -> None:
        while True:
            try:
                changed = service.remember(await asyncio.to_thread(read_memories))
                telemetry.info("knowledge.memories", changed=changed, worlds=len(worlds))
            except (OSError, ValueError, LookupError) as error:  # o acervo segue sem elas
                telemetry.error("knowledge.memories_failed", error=repr(error))
            await asyncio.sleep(MEMORIES_SECONDS)

    beating: asyncio.Task[None] | None = None
    remembering: asyncio.Task[None] | None = None
    minuting: asyncio.Task[None] | None = None
    try:
        updated = service.sync(drafts)
        await service.start()
        telemetry.info(
            "knowledge.running",
            worldid=world.worldid,
            organization=world.organization,
            repository=len(drafts),
            updated=updated,
            waiting=library.waiting(),
            model=library.model,
        )
        beating = asyncio.create_task(service.beat(stop))
        remembering = asyncio.create_task(remember())
        minuting = asyncio.create_task(take_minutes())
        while not stop.is_set() and not beating.done():
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), 1.0)
        if beating.done() and beating.exception() is not None:
            telemetry.error("knowledge.failed", error=repr(beating.exception()))
            return 1
        telemetry.info("knowledge.stopped")
    finally:
        for task in (beating, remembering, minuting):
            if task is not None:
                task.cancel()
                with contextlib.suppress(asyncio.CancelledError, Exception):
                    await task
        await service.stop()
        await bus.close()
        if inner is not None:
            await inner.aclose()
        port.close()
    return 0


def _nothing(*_: object) -> None:
    pass


class _Later:
    """Um aviso cujo destino só existe depois: o serviço é montado com as peças que o avisam."""

    def __init__(self) -> None:
        self.call: Callable[..., None] = _nothing

    def __call__(self, *args: Any) -> None:
        self.call(*args)


class _LaterAsync:
    def __init__(self) -> None:
        self.call: Callable[[Mapping[str, Any]], Awaitable[None]] | None = None

    async def __call__(self, data: Mapping[str, Any]) -> None:
        if self.call is not None:
            await self.call(data)


def main() -> None:
    sys.exit(asyncio.run(run(_parse(sys.argv[1:]))))


if __name__ == "__main__":
    main()
