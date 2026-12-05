"""Raiz de composição da central do telefone (o M29, ADR-0098; o plano, §3).

    uv run python -m campsverso_phone.main --env config/env/local.yaml \
        --world config/worlds/office-campsverso-04.yaml

Num mundo sem a seção `phone`, ou sem o token do bot no `.env` (`TELEGRAM_BOT_TOKEN`), o processo só
espera, como o publicador sem o `codehost`: o escritório segue, e as mãos ficam na tela. A senha do
NATS vem de `NATS_PHONE_PASSWORD`, que o `make secrets` gera (o supervisor gera a dele).

O que a central guarda fica em `<dados>/phone/<mundo>/`, fora do git e do snapshot do mundo:
- `telefone.sqlite`, o livro da linha: a conversa pareada, o próximo update a ler e cada mensagem;
- `pareamento.txt`, só enquanto nenhum telefone está pareado: o código de uma vez, que vale 10
  minutos e é trocado quando vence. Só o dono do arquivo o lê, e o código nunca vai ao registro.
- `mundo.json`, o mundo montado dos fatos `world` (a projeção comum), para o `/estado`.

Duas voltas correm juntas: a fila, a cada segundo, e a leitura da linha, com a espera longa do
Telegram. O token só aparece no endereço das chamadas, dentro do adaptador. Na pilha viva, o
supervisor passa o diário dele (`--supervisor-journal`), e uma terceira volta o relê quando ele
muda: a troca recusada, a volta e o laço de quedas viram alarmes.
"""

import argparse
import asyncio
import contextlib
import json
import os
import signal
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, cast

from campsverso_adapters import (
    DiskBlobStore,
    JsonTelemetry,
    NatsBus,
    RobotPhoneCheck,
    SqlitePhoneLedger,
    SystemWallClock,
    TelegramPhone,
    Uuid7Ids,
    load_env,
    load_world,
)
from campsverso_phone.central import PhoneCentral
from campsverso_ports import PhoneError, Telemetry

PUMP_SECONDS = 1.0
BACKOFF_SECONDS = 5.0  # a linha que não respondeu: a leitura espera antes de tentar de novo
JOURNAL_SECONDS = 15.0  # de quanto em quanto a central olha o diário do supervisor


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="campsverso_phone.main")
    parser.add_argument("--env", type=Path, default=Path("config/env/local.yaml"))
    parser.add_argument(
        "--world", type=Path, default=Path("config/worlds/office-campsverso-04.yaml")
    )
    parser.add_argument("--data-dir", type=Path, help="substitui data_dir do ambiente (o sandbox)")
    parser.add_argument("--nats-url", help="substitui nats.url do ambiente")
    parser.add_argument(
        "--supervisor-journal", type=Path, help="o diário do supervisor, para os alarmes da troca"
    )
    return parser.parse_args(argv)


def read_journal(path: Path) -> list[dict[str, Any]]:
    """As linhas do diário do supervisor; uma linha cortada no meio (ele escrevia) fica para a
    próxima leitura."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return []
    entries: list[dict[str, Any]] = []
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict):
            entries.append(cast(dict[str, Any], entry))
    return entries


def write_code(path: Path, code: str | None) -> None:
    """Grava o código de pareamento num arquivo que só o dono lê, ou o apaga (`None`)."""
    if code is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".novo")
    fresh.unlink(missing_ok=True)
    descriptor = os.open(fresh, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        handle.write(f"/start {code}\n")
    fresh.replace(path)


async def _pump(central: PhoneCentral, stop: asyncio.Event, telemetry: Telemetry) -> None:
    while not stop.is_set():
        try:
            await central.pump()
        except PhoneError as error:  # o `_send` já trata; aqui, só o que escapar
            telemetry.warning("phone.pump_failed", error=str(error))
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), PUMP_SECONDS)


async def _listen(
    central: PhoneCentral, stop: asyncio.Event, wait: int, code: Path, telemetry: Telemetry
) -> None:
    while not stop.is_set():
        fresh = central.pairing_code()
        if fresh is not None:
            write_code(code, fresh)
            telemetry.info("phone.pairing_file", path=str(code))
        elif central.paired and code.exists():
            write_code(code, None)
        try:
            await central.listen(wait)
        except PhoneError as error:  # a rede caiu, ou outra central lê com o mesmo token (409)
            telemetry.warning("phone.listen_failed", error=str(error))
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), BACKOFF_SECONDS)


async def _journal(
    central: PhoneCentral, path: Path, stop: asyncio.Event, telemetry: Telemetry
) -> None:
    seen: tuple[int, int] | None = None  # o tamanho e a hora do diário na última leitura
    while not stop.is_set():
        try:
            info = path.stat()
            now = (info.st_size, info.st_mtime_ns)
        except FileNotFoundError:
            now = (0, 0)
        if now != seen:
            seen = now
            try:
                central.on_journal(read_journal(path))
            except OSError as error:
                telemetry.warning("phone.journal_failed", error=str(error))
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), JOURNAL_SECONDS)


async def run(args: argparse.Namespace) -> int:
    telemetry = JsonTelemetry("phone")
    env, world = load_env(args.env), load_world(args.world)
    stop = asyncio.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(signum, stop.set)
    settings, token = world.phone, os.environ.get("TELEGRAM_BOT_TOKEN")
    if settings is None or not token:
        hint = "o mundo não tem `phone`" if settings is None else "falta TELEGRAM_BOT_TOKEN no .env"
        telemetry.info("phone.idle", worldid=world.worldid, hint=hint)
        await stop.wait()
        return 0
    password = os.environ.get("NATS_PHONE_PASSWORD")
    if not password:
        telemetry.error("phone.no_credentials", hint="rode `make secrets`")
        await stop.wait()
        return 0
    data_dir: Path = args.data_dir or env.data_dir
    home = data_dir / "phone" / world.worldid
    names = {**(world.codehost.names if world.codehost is not None else {}), **settings.names}
    words = None if env.workshop is None else env.workshop.forbidden_words
    ledger = SqlitePhoneLedger(home / "telefone.sqlite")
    phone = TelegramPhone.connect(token)
    bus = await NatsBus.connect(
        args.nats_url or env.nats.url,
        user="phone",
        password=password,
        name=f"phone-{world.worldid}",
        streams=env.nats.streams,
        telemetry=telemetry,
    )
    central = PhoneCentral(
        world.worldid,
        bus,
        phone,
        ledger,
        RobotPhoneCheck(Path.cwd(), words=words),
        SystemWallClock(),
        Uuid7Ids(),
        telemetry,
        names=names,
        callers=settings.callers,
        blobs=DiskBlobStore(home),
    )
    tasks: list[asyncio.Task[None]] = []
    try:
        await central.start()
        telemetry.info(
            "phone.running",
            worldid=world.worldid,
            paired=central.paired,
            queued=len(ledger.queued()),
            blown=central.line.blown is not None,
        )
        tasks = [
            asyncio.create_task(_pump(central, stop, telemetry)),
            asyncio.create_task(
                _listen(central, stop, settings.wait_seconds, home / "pareamento.txt", telemetry)
            ),
        ]
        if args.supervisor_journal is not None:
            journal = _journal(central, args.supervisor_journal, stop, telemetry)
            tasks.append(asyncio.create_task(journal))
        while not stop.is_set() and central.failure is None:
            done, _ = await asyncio.wait(tasks, timeout=1.0, return_when="FIRST_COMPLETED")
            crashed = [t.exception() for t in done if t.exception() is not None]
            if crashed:
                telemetry.error("phone.crashed", error=repr(crashed[0]))
                return 1
        if central.failure is not None:
            telemetry.error("phone.failed", error=repr(central.failure))
            return 1
        telemetry.info("phone.stopped", queued=len(ledger.queued()))
    finally:
        stop.set()
        for task in tasks:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await task
        await central.stop()
        await bus.close()
        await phone.aclose()
        ledger.close()
    return 0


def main() -> None:
    sys.exit(asyncio.run(run(_parse(sys.argv[1:]))))


if __name__ == "__main__":
    main()
