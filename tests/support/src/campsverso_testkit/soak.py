"""Resistência (A3) com processos de verdade: NATS, kernel em modo máximo, percepção, script e
arquivador, sem intervenção, por N dias simulados (ADR-0047, decisão 3).

    uv run python -m campsverso_testkit.soak --days 30 [--out data/soak/agora]

Ao fim, mostra o tempo real, a memória máxima de cada processo e as métricas da bíblia §13, lidas
do arquivo JSONL da própria execução; num mundo do escritório, os invariantes dele (o plano do M24,
§8; `campsverso_testkit.escritorio`). Nada vai para o mundo oficial: tudo fica na pasta `--out`.

Com `--linha`, no escritório (o M29, ADR-0098): o gerente-script põe uma pergunta em cada pedido e
leva cada mão ao telefone, e o soak hospeda a central da linha, com o usuário do NATS dela, o
Telegram falso e um usuário falso que responde e manda um recado. Ao fim, confere a linha no
arquivo: cada mão saiu uma vez e voltou respondida, e nenhuma trava da linha disparou.
"""

import argparse
import asyncio
import contextlib
import json
import os
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

import yaml

from campsverso_adapters import NatsBus, Uuid7Ids, load_env, load_world
from campsverso_kernel.loader import build_world, discover
from campsverso_ports import Envelope
from campsverso_testkit.escritorio import office_report
from campsverso_testkit.linha import FakeLine, line_report
from campsverso_testkit.nats_server import REPO, NatsServer, nats_server
from campsverso_tools.metrics import compute, read_archive

ENV = REPO / "config" / "env" / "local.yaml"
WORLD = REPO / "config" / "worlds" / "farm-camps-01.yaml"
DAY = 1440
STALL_SECONDS = 60  # sem nenhum tick novo por este tempo, é travamento


@dataclass
class SoakResult:
    days: int
    ok: bool
    reason: str
    real_seconds: float
    ticks: int
    max_rss_mb: dict[str, float] = field(default_factory=dict[str, float])
    metrics: dict[str, Any] = field(default_factory=dict[str, Any])
    out: str = ""


def _world_file(out: Path, river_bonus: bool, source: Path = WORLD, line: bool = False) -> Path:
    world = yaml.safe_load(source.read_text(encoding="utf-8"))
    world["clock"] = {"mode": "max", "paused": False}
    if line:
        helpers = cast(dict[str, Any], world.get("helpers") or {})
        if "gerente" not in cast(list[str], helpers.get("avatars", [])):
            raise ValueError("a linha falsa é do escritório com o gerente-script nos ajudantes")
        helpers["script"] = "escritorio_linha"  # o gerente-script que liga as mãos
    if not river_bonus:
        rules = discover()[str(world["cartridge"])].rules_file()
        assert rules is not None, "o cenário não tem arquivo de regras"
        flags = yaml.safe_load(rules.read_text(encoding="utf-8"))
        for rule in flags["rules"].values():
            rule["enabled"] = False
        (out / "rules.yaml").write_text(yaml.safe_dump(flags), encoding="utf-8")
        world["rules_file"] = str(out / "rules.yaml")
    path = out / "world.yaml"
    path.write_text(yaml.safe_dump(world, allow_unicode=True), encoding="utf-8")
    return path


async def _archive_settled(folder: Path, quiet: float = 1.0, limit: float = 20.0) -> None:
    """Espera o arquivador alcançar: os arquivos param de crescer por `quiet` segundos."""
    deadline, size, since = time.monotonic() + limit, -1, time.monotonic()
    while time.monotonic() < deadline:
        now = sum(p.stat().st_size for p in folder.rglob("*.jsonl*")) if folder.exists() else 0
        if now != size:
            size, since = now, time.monotonic()
        elif time.monotonic() - since >= quiet:
            return
        await asyncio.sleep(0.2)


class Processes:
    def __init__(self, nats: NatsServer, out: Path, world: Path) -> None:
        self.nats, self.out, self.world = nats, out, world
        self.running: dict[str, subprocess.Popen[bytes]] = {}
        self.max_rss: dict[str, float] = {}

    def spawn(self, name: str, module: str, *args: str) -> None:
        with (self.out / f"{name}.log").open("ab") as log:
            self.running[name] = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    module,
                    "--env",
                    str(ENV),
                    "--nats-url",
                    self.nats.url,
                    *args,
                ],
                cwd=REPO,
                env={**os.environ, **self.nats.env()},
                stdout=log,
                stderr=subprocess.STDOUT,
            )

    def start(self) -> None:
        world, data = str(self.world), str(self.out / "data")
        self.spawn(
            "archiver", "campsverso_archiver.main", "--archive-dir", str(self.out / "archive")
        )
        self.spawn("perception", "campsverso_perception.main", "--world", world, "--data-dir", data)
        self.spawn(
            "controller",
            "campsverso_controller_runner.main",
            "--world",
            world,
            "--controller",
            load_world(self.world).script,  # o fazendeiro-script do mundo (bíblia 2, §11)
            "--data-dir",  # a oficina e as entregas do dev, no escritório (ADR-0080)
            data,
        )
        if load_world(self.world).helpers:  # os ajudantes da Morada do Sol (ADR-0072)
            self.spawn(
                "helpers", "campsverso_controller_runner.main", "--world", world, "--helpers"
            )
        self.spawn("kernel", "campsverso_kernel.main", "--world", world, "--data-dir", data)

    def dead(self) -> list[str]:
        return [name for name, p in self.running.items() if p.poll() is not None]

    def sample_memory(self) -> None:
        for name, process in self.running.items():
            probe = subprocess.run(
                ["ps", "-o", "rss=", "-p", str(process.pid)],
                capture_output=True,
                text=True,
                check=False,
            )
            if probe.stdout.strip():
                rss = int(probe.stdout.strip()) / 1024
                self.max_rss[name] = round(max(self.max_rss.get(name, 0.0), rss), 1)

    def stop(self, *names: str) -> None:
        for name in names or tuple(self.running):
            process = self.running[name]
            process.terminate()
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


async def run(
    days: int,
    out: Path,
    *,
    river_bonus: bool = True,
    quiet: bool = False,
    source: Path = WORLD,
    line: bool = False,
) -> SoakResult:
    out.mkdir(parents=True, exist_ok=True)
    world = _world_file(out, river_bonus, source, line)
    worldid = str(yaml.safe_load(source.read_text(encoding="utf-8"))["worldid"])
    # Um dia em ticks pelo relógio do cartucho: 1.440 na fazenda, 345.600 no escritório (ADR-0081).
    cartridge = str(yaml.safe_load(source.read_text(encoding="utf-8"))["cartridge"])
    per_day = DAY * 60_000 // round(build_world(cartridge).clock.tick_seconds * 1000)
    target = days * per_day
    with nats_server(out) as nats:
        bus = await NatsBus.connect(
            nats.url,
            user="operator",
            password=nats.passwords["operator"],
            name="soak",
            streams=load_env(ENV, root=REPO).nats.streams,
            manage_streams=True,
        )
        latest = {"tick": -1}

        async def watch(batch: Sequence[tuple[str, Envelope]]) -> None:
            for _, envelope in batch:
                tick = envelope.get("tick")
                if isinstance(tick, int) and tick > latest["tick"]:
                    latest["tick"] = tick

        await bus.consume("campsverso.*.world.>", "soak-world", watch)
        processes = Processes(nats, out, world)
        started = time.monotonic()
        result = SoakResult(days, False, "", 0.0, 0, out=str(out))
        phone: NatsBus | None = None
        fake: FakeLine | None = None
        if line:  # a central da linha, com o usuário dela no NATS (as permissões contam)
            phone = await NatsBus.connect(
                nats.url,
                user="phone",
                password=nats.passwords["phone"],
                name="soak-linha",
                streams=load_env(ENV, root=REPO).nats.streams,
            )
            fake = FakeLine(worldid, phone, Uuid7Ids(), names={})
            await fake.start()
        processes.start()
        try:
            last_tick, last_change, reported = -1, time.monotonic(), 0
            while latest["tick"] < target:
                await asyncio.sleep(0.5)
                if fake is not None:
                    await fake.turn()
                processes.sample_memory()
                if dead := processes.dead():
                    result.reason = f"processo caiu: {', '.join(dead)} (veja os .log em {out})"
                    break
                if latest["tick"] != last_tick:
                    last_tick, last_change = latest["tick"], time.monotonic()
                elif time.monotonic() - last_change > STALL_SECONDS:
                    result.reason = f"travou no tick {last_tick}"
                    break
                day = latest["tick"] // per_day
                if not quiet and day > reported:
                    reported = day
                    print(f"dia {day:3d} em {time.monotonic() - started:7.1f} s", flush=True)
            else:
                result.ok, result.reason = True, "ok"
        finally:
            result.real_seconds = round(time.monotonic() - started, 1)
            result.ticks = latest["tick"]
            processes.stop("kernel")  # parada elegante primeiro: o último snapshot vai ao arquivo
            await _archive_settled(out / "archive")
            processes.stop(*[n for n in ("helpers",) if n in processes.running])
            processes.stop("controller", "perception", "archiver")
            if fake is not None:
                await fake.stop()
            for opened in (phone, bus):
                if opened is not None:
                    with contextlib.suppress(Exception):
                        await opened.close()
        result.max_rss_mb = processes.max_rss
    folder = out / "archive" / worldid
    if folder.exists():
        office = build_world(cartridge).data.get("office")
        if office is None:
            result.metrics = compute(read_archive(folder)).totals()
        else:  # o escritório: os invariantes do plano do M24, §8, no lugar das métricas da fazenda
            report = office_report(read_archive(folder), office["schedule"])
            result.metrics = {
                "dias_de_expediente": report.workdays,
                "pedidos": report.created,
                "entregues": report.delivered,
                "pausas": report.pauses,
                "almocos": report.lunches,
                "problemas": report.problems,
            }
            if result.ok and not report.ok:
                result.ok, result.reason = False, f"invariantes do escritório: {report.problems[0]}"
            if line:
                calls = line_report(read_archive(folder))
                result.metrics["linha"] = {
                    "ligadas": calls.phoned,
                    "mandadas": dict(calls.sent),
                    "respondidas": calls.answered,
                    "recados": calls.noted,
                    "travas": dict(calls.limits),
                    "problemas": calls.problems,
                }
                if result.ok and (not calls.ok or not calls.phoned):
                    why = calls.problems[0] if calls.problems else "nenhuma mão foi ao telefone"
                    result.ok, result.reason = False, f"a linha: {why}"
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_testkit.soak")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--out", type=Path, help="pasta da execução (padrão: uma pasta temporária)")
    parser.add_argument("--sem-regra", action="store_true", help="desliga a regra oculta R-001")
    parser.add_argument("--world", type=Path, default=WORLD, help="o arquivo do mundo")
    parser.add_argument(
        "--linha", action="store_true", help="no escritório, a central com a linha falsa (M29)"
    )
    args = parser.parse_args(argv)
    out = args.out or Path(tempfile.mkdtemp(prefix="campsverso-soak-"))
    result = asyncio.run(
        run(
            args.days,
            out,
            river_bonus=not args.sem_regra,
            source=args.world,
            line=bool(args.linha),
        )
    )
    print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
    return 0 if result.ok else 1


if __name__ == "__main__":
    sys.exit(main())
