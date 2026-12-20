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
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from campsverso_adapters import (
    DiskBlobStore,
    JsonTelemetry,
    NatsBus,
    ProcessDocumentReader,
    SqliteKnowledge,
    SystemWallClock,
    load_env,
    load_world,
)
from campsverso_adapters.contract_validation import message_validator
from campsverso_adapters.document_parse import markdown_sections
from campsverso_knowledge.intake import Intake
from campsverso_knowledge.library import Library, stamp
from campsverso_knowledge.repository import repository_drafts
from campsverso_knowledge.service import ASK, PULSE, REPLY, KnowledgeService, Valid
from campsverso_ports import KnowledgeError

TIMEZONE = ZoneInfo("America/Sao_Paulo")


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
    changed = _Later()
    library = Library(
        port,
        clock,
        TIMEZONE,
        organization=world.organization,
        cap_usd=env.knowledge.usd_per_month,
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
    service = KnowledgeService(
        world.worldid, bus, library, intake, blobs, clock, telemetry, validators()
    )
    changed.call, receiving.call = service.changed, service.working
    drafts = repository_drafts(
        Path.cwd(), stamp(clock.now()), markdown_sections, commit_of(os.environ)
    )
    beating: asyncio.Task[None] | None = None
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
        )
        beating = asyncio.create_task(service.beat(stop))
        while not stop.is_set() and not beating.done():
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), 1.0)
        if beating.done() and beating.exception() is not None:
            telemetry.error("knowledge.failed", error=repr(beating.exception()))
            return 1
        telemetry.info("knowledge.stopped")
    finally:
        if beating is not None:
            beating.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await beating
        await service.stop()
        await bus.close()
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


def main() -> None:
    sys.exit(asyncio.run(run(_parse(sys.argv[1:]))))


if __name__ == "__main__":
    main()
