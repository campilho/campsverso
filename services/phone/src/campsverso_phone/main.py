"""Raiz de composição da central do telefone (o M29, ADR-0098; o plano, §3).

    uv run python -m campsverso_phone.main --env config/env/local.yaml \
        --world config/worlds/<mundo>.yaml

Num mundo sem a seção `phone`, ou sem o token do bot no `.env` (`TELEGRAM_BOT_TOKEN`), o processo só
espera, como o publicador sem o `codehost`: o escritório segue, e as mãos ficam na tela. A senha do
NATS vem de `NATS_PHONE_PASSWORD`, que o `make secrets` gera (o supervisor gera a dele).

Cada bot tem uma central só (o adendo do sandbox com telefone): o escritório vivo lê o
`TELEGRAM_BOT_TOKEN`, e o sandbox passa `--token-env TELEGRAM_BOT_TOKEN_TESTE`, o do bot de testes.

O que a central guarda fica em `<dados>/phone/<mundo>/`, fora do git e do snapshot do mundo:
- `telefone.sqlite`, o livro da linha: a conversa pareada, o próximo update a ler e cada mensagem;
- `mundo.json`, o mundo montado dos fatos `world` (a projeção comum), para o `/estado`;
- `travas.json`, as travas do dia, para o `/estado`.

O código de pareamento não fica em disco: o "Ligar o telefone" da tela do operador o pede, e a
central o mostra só no sinal de vida dela (o passo 7). O `pareamento.txt` dos passos 2 a 6, se
sobrou, é apagado na subida.

Três voltas correm juntas: a fila, a cada segundo, a leitura da linha, com a espera longa do
Telegram, e o sinal de vida, a cada 5 segundos. O token só aparece no endereço das chamadas, dentro
do adaptador. Na pilha viva, o supervisor passa o diário dele (`--supervisor-journal`), e uma
quarta volta o relê quando ele muda: a troca recusada, a volta e o laço de quedas viram alarmes.

O resumo do dia (o robô `resumo`, a criação do M29) lê o arquivo dos fatos do mundo: o de
`--archive-dir` (o supervisor passa o da pilha viva), ou o `archive.dir` do ambiente.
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
    RobotDaySummary,
    RobotPhoneCheck,
    SqlitePhoneLedger,
    SystemWallClock,
    TelegramPhone,
    Uuid7Ids,
    load_env,
    load_world,
    newest_office,
)
from campsverso_phone.central import PULSE_SECONDS, PhoneCentral
from campsverso_ports import PhoneError, Telemetry

PUMP_SECONDS = 1.0
BACKOFF_SECONDS = 5.0  # a linha que não respondeu: a leitura espera antes de tentar de novo
JOURNAL_SECONDS = 15.0  # de quanto em quanto a central olha o diário do supervisor


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="campsverso_phone.main")
    parser.add_argument("--env", type=Path, default=Path("config/env/local.yaml"))
    parser.add_argument("--world", type=Path, help="o mundo (padrão: o escritório mais novo)")
    parser.add_argument("--data-dir", type=Path, help="substitui data_dir do ambiente (o sandbox)")
    parser.add_argument("--nats-url", help="substitui nats.url do ambiente")
    parser.add_argument(
        "--supervisor-journal", type=Path, help="o diário do supervisor, para os alarmes da troca"
    )
    parser.add_argument(
        "--archive-dir", type=Path, help="o arquivo dos fatos, para o resumo do dia (archive.dir)"
    )
    parser.add_argument(
        "--token-env",
        default="TELEGRAM_BOT_TOKEN",
        help="a variável com o token do bot (o sandbox usa a do bot de testes)",
    )
    args = parser.parse_args(argv)
    args.world = args.world or newest_office()
    return args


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


async def _pump(central: PhoneCentral, stop: asyncio.Event, telemetry: Telemetry) -> None:
    while not stop.is_set():
        try:
            await central.pump()
        except PhoneError as error:  # o `_send` já trata; aqui, só o que escapar
            telemetry.warning("phone.pump_failed", error=str(error))
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), PUMP_SECONDS)


async def _listen(
    central: PhoneCentral, stop: asyncio.Event, wait: int, telemetry: Telemetry
) -> None:
    while not stop.is_set():
        try:
            await central.listen(wait)
        except PhoneError as error:  # a rede caiu, ou outra central lê com o mesmo token (409)
            telemetry.warning("phone.listen_failed", error=str(error))
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(stop.wait(), BACKOFF_SECONDS)


async def _announce(central: PhoneCentral, stop: asyncio.Event) -> None:
    while not stop.is_set():
        await central.announce()
        with contextlib.suppress(TimeoutError):
            await asyncio.wait_for(stop.wait(), PULSE_SECONDS)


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
    settings, token = world.phone, os.environ.get(args.token_env)
    if settings is None or not token:
        hint = "o mundo não tem `phone`" if settings is None else f"falta {args.token_env} no .env"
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
    (home / "pareamento.txt").unlink(missing_ok=True)  # o código em arquivo, antes do passo 7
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
        caller_names={c: world.fichas[c].name for c in settings.callers if c in world.fichas},
        blobs=DiskBlobStore(home),
        summary=RobotDaySummary(Path.cwd(), (args.archive_dir or env.archive_dir) / world.worldid),
        hold_on_cap=world.budget is not None and world.budget.on_exceeded == "pause_sessions",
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
            asyncio.create_task(_listen(central, stop, settings.wait_seconds, telemetry)),
            asyncio.create_task(_announce(central, stop)),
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
