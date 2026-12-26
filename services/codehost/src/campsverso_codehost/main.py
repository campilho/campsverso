"""Raiz de composição do publicador e do vigia do GitHub (ADR-0083).

    uv run python -m campsverso_codehost.main --env config/env/local.yaml \
        --world config/worlds/<mundo>.yaml [--key privado/<chave>.pem]

Num mundo sem `codehost`, o processo só espera, como os ajudantes num mundo sem ajudantes. Com o
GitHub, a chave do App fica num arquivo fora do git, que só o `openssl` lê para assinar, e a lista
de palavras proibidas é obrigatória: o PR é público. Sem uma das duas, o processo avisa e só espera:
o escritório segue, e as entregas ficam no depósito, como no M24 (o honcho derrubaria todos os
processos com um que saísse). A senha do NATS vem de NATS_CODEHOST_PASSWORD, gerada por
`make secrets`. O patch de cada entrega se aplica sobre um clone deste repositório.

O revisor de outra família (`codehost.reviewers`) chama os modelos pela OpenRouter, com a chave de
OPENROUTER_API_KEY, numa fita (`<dados>/codehost/<mundo>/revisor.jsonl`): uma revisão paga e
interrompida antes do comentário responde de graça na volta. Cada chamada sai medida no barramento
(`llm.call.completed`, com o pedido), e a guarda a soma no dia, no pedido e no projeto. Sem a
chave, o publicador segue sem revisor, com um aviso. As regras que o revisor lê saem do
`CLAUDE.md` desta pasta.
"""

import argparse
import asyncio
import contextlib
import functools
import os
import signal
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from campsverso_adapters import (
    DiskBlobStore,
    EnvSettings,
    GitHubCodeHost,
    JsonTelemetry,
    MemoryCodeHost,
    MeteredModel,
    MindSettings,
    NatsBus,
    RecordingModel,
    SystemWallClock,
    Uuid7Ids,
    files_after_patch,
    for_world,
    key_variable,
    load_env,
    load_world,
    model_port,
    newest_office,
)
from campsverso_adapters.plan_yaml import parse_plan
from campsverso_adapters.workshop_review import CONSTITUTION, review
from campsverso_codehost.reviewer import Reviewer, guide_from
from campsverso_codehost.service import CodeHostService
from campsverso_ports import ModelPort, Telemetry, WallClock


def _parse(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="campsverso_codehost.main")
    parser.add_argument("--env", type=Path, default=Path("config/env/local.yaml"))
    parser.add_argument("--world", type=Path, help="o mundo (padrão: o escritório mais novo)")
    parser.add_argument("--data-dir", type=Path, help="substitui data_dir do ambiente (o sandbox)")
    parser.add_argument("--nats-url", help="substitui nats.url do ambiente")
    parser.add_argument("--key", type=Path, help="substitui a chave do App do arquivo do mundo")
    args = parser.parse_args(argv)
    args.world = args.world or newest_office()
    return args


async def _wait(stop: asyncio.Event) -> None:
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(stop.wait(), 0.5)


REVIEWER = {"type": "llm", "id": "llm/revisor"}


class ReviewerPorts:
    """Uma porta por modelo do revisor, na fita do serviço, medida por `meter` (o `make revisar`
    roda sem ele, fora do barramento); fecha as conexões no fim."""

    def __init__(
        self,
        env: EnvSettings,
        tape: Path,
        clock: WallClock,
        meter: Callable[[ModelPort], ModelPort] | None = None,
    ) -> None:
        self._env, self._tape, self._clock = env, tape, clock
        self._meter = meter
        self._ports: dict[str, ModelPort] = {}
        self._inner: list[Any] = []

    def __call__(self, model: str) -> ModelPort:
        if model not in self._ports:
            inner = model_port(
                model, routes=self._env.routes, clock=self._clock, direct=self._env.direct
            )
            self._inner.append(inner)
            port = RecordingModel(inner, self._tape, "record", clock=self._clock)
            self._ports[model] = port if self._meter is None else self._meter(port)
        return self._ports[model]

    async def aclose(self) -> None:
        for inner in self._inner:
            await inner.aclose()


def dev_models(minds: Mapping[str, MindSettings]) -> dict[str, str]:
    """O modelo padrão das mãos de cada dev: o `hands_model` ou, sem ele, o da mente (ADR-0093,
    decisão 18). É a família que o revisor evita (ADR-0083)."""
    return {dev: mind.hands_model or mind.model for dev, mind in minds.items()}


def reviewer_for(
    models: Sequence[str],
    env: EnvSettings,
    tape: Path,
    clock: WallClock,
    telemetry: Telemetry,
    root: Path,
    meter: Callable[[ModelPort], ModelPort] | None = None,
) -> tuple[Reviewer, ReviewerPorts] | None:
    """O revisor do mundo, ou None (sem modelos, sem preço ou sem a chave), com o aviso."""
    if not models:
        return None
    unpriced = [m for m in models if m not in env.models]
    keys = sorted({key_variable(m, env.routes, env.direct) for m in models})
    missing = [k for k in keys if not os.environ.get(k)]
    if unpriced or missing:
        telemetry.warning("codehost.reviewer_off", unpriced=unpriced, missing_keys=missing)
        return None
    ports = ReviewerPorts(env, tape, clock, meter)
    guide = guide_from((root / "CLAUDE.md").read_text(encoding="utf-8"))
    return Reviewer(ports, models, guide, CONSTITUTION), ports


async def run(args: argparse.Namespace) -> int:
    telemetry = JsonTelemetry("codehost")
    env, world = load_env(args.env), load_world(args.world)
    env = for_world(env, world)  # os modelos que o mundo chama direto (ADR-0110, decisão 16)
    stop = asyncio.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(signum, stop.set)
    settings = world.codehost
    if settings is None or env.workshop is None:
        telemetry.info("codehost.idle", worldid=world.worldid, hint="o mundo não tem `codehost`")
        await stop.wait()
        return 0
    password = os.environ.get("NATS_CODEHOST_PASSWORD")
    if not password:
        telemetry.error("codehost.no_credentials", hint="rode `make secrets`")
        return 2
    path = env.workshop.forbidden_words
    words: list[str] = []
    if path is not None and path.is_file():
        words = [w.strip() for w in path.read_text(encoding="utf-8").splitlines() if w.strip()]
    if settings.host == "github":
        key = args.key or settings.key
        missing = None
        if key is None or not key.is_file():
            missing = "a chave do App, em privado/ (ADR-0083)"
        elif not words:
            missing = "a lista de palavras proibidas, em privado/: o PR é público"
        if missing is not None:
            telemetry.error("codehost.disabled", worldid=world.worldid, missing=missing)
            await stop.wait()
            return 0
        assert key is not None
        assert settings.app_id is not None
        assert settings.installation_id is not None
        host: GitHubCodeHost | MemoryCodeHost = GitHubCodeHost.connect(
            settings.repo, settings.app_id, settings.installation_id, key
        )
    else:
        host = MemoryCodeHost()
    data_dir: Path = args.data_dir or env.data_dir
    deliveries = env.workshop.deliveries if args.data_dir is None else data_dir / "entregas"
    bus = await NatsBus.connect(
        args.nats_url or env.nats.url,
        user="codehost",
        password=password,
        name=f"codehost-{world.worldid}",
        streams=env.nats.streams,
        telemetry=telemetry,
    )
    clock = SystemWallClock()
    tape = data_dir / "codehost" / world.worldid / "revisor.jsonl"
    ids = Uuid7Ids()

    def meter(inner: ModelPort) -> ModelPort:
        """O custo do revisor no barramento, no último instante do mundo que o serviço viu."""
        return MeteredModel(
            inner,
            bus=bus,
            worldid=world.worldid,
            cartridge=world.cartridge,
            controller=REVIEWER,
            prices=env.models,
            clock=clock,
            ids=ids,
            sim_clock=lambda: service.at,
            service="codehost",
        )

    built = reviewer_for(settings.reviewers, env, tape, clock, telemetry, Path.cwd(), meter)
    service = CodeHostService(
        world.worldid,
        bus,
        host,
        DiskBlobStore(deliveries),
        DiskBlobStore(data_dir / "codehost"),
        functools.partial(files_after_patch, Path.cwd()),
        lambda diff, clearance: review(diff, words, clearance),
        words,
        clock,
        ids,
        telemetry,
        reviewer=None if built is None else built[0].review,
        branch_prefix=settings.branch_prefix,
        branch_by_dev=settings.branch_by_dev,
        dev_models=dev_models(world.minds),
        dev_names=settings.names,
        plan_parse=parse_plan,
    )
    reviewing: asyncio.Task[int] | None = None
    try:
        await service.start()
        telemetry.info(
            "codehost.running",
            worldid=world.worldid,
            host=settings.host,
            repo=settings.repo,
            open=len(service.open),
            poll_seconds=settings.poll_seconds,
            reviewers=list(settings.reviewers) if built is not None else [],
        )
        next_watch = 0.0
        while not stop.is_set() and service.failure is None:
            if clock.monotonic() >= next_watch:
                next_watch = clock.monotonic() + settings.poll_seconds
                await service.retry_pending()  # a entrega que a rede derrubou (21/nov)
                await service.watch()
                await service.settle_ci()  # o CI vermelho: de novo, ou de volta ao dev (ADR-0112)
                await service.integrate()  # as entregas de projeto que passaram pelas travas
            if reviewing is not None and reviewing.done():
                if not reviewing.cancelled() and reviewing.exception() is not None:
                    telemetry.error("codehost.review_crashed", error=repr(reviewing.exception()))
                reviewing = None
            if reviewing is None and service.reviews:  # a revisão leva minutos: fora do laço
                reviewing = asyncio.create_task(service.review_pending())
            await _wait(stop)
        if service.failure is not None:
            telemetry.error("codehost.failed", error=repr(service.failure))
            return 1
        telemetry.info("codehost.stopped", open=len(service.open))
    finally:
        if reviewing is not None:
            reviewing.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await reviewing
        if built is not None:
            await built[1].aclose()
        await service.stop()
        await bus.close()
        if isinstance(host, GitHubCodeHost):
            await host.aclose()
    return 0


def main() -> None:
    sys.exit(asyncio.run(run(_parse(sys.argv[1:]))))


if __name__ == "__main__":
    main()
