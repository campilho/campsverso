"""`make mundo-novo` (ADR-0094; ADR-0096, decisões 12 e 11 do adendo): a memória de quem continua,
copiada de um mundo para o seguinte antes da primeira subida dele.

    uv run python -m campsverso_testkit.mundo_novo --de office-campsverso-03 \
        --para office-campsverso-04 --quem tiago,kenji [--data-dir ../campsverso-vivo/dados]

A memória de cada dev mora em `<dados>/<mundo>/memory/<dev>.sqlite`. A cópia anda o tempo do mundo
pela diferença entre os começos dos dois mundos (`start` de cada arquivo em `config/worlds/`): o
tick e o dia de cada lembrança passam a contar do começo do mundo novo, e a data fica a mesma. A
memória de origem não muda, e uma de destino que já existe é recusada: a cópia vale uma vez, na
criação do mundo. Quem não está em `--quem` começa o mundo novo sem memória.
"""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from campsverso_adapters import WorldSettings, load_world, moved_copy
from campsverso_kernel.calendar import Calendar
from campsverso_kernel.loader import build_world

REPO = Path(__file__).resolve().parents[4]
WORLDS = REPO / "config" / "worlds"


def _calendar(world: WorldSettings) -> Calendar:
    definition = build_world(world.cartridge, map_variant=world.map, parameters=world.parameters)
    return Calendar.create(world.start, definition.clock, definition.year)


def shift(old: WorldSettings, new: WorldSettings) -> tuple[int, int]:
    """Quanto anda o tempo de uma lembrança do mundo `old` no mundo `new`: os ticks e os dias.
    Os dois mundos precisam do mesmo passo e da mesma virada do dia (o mesmo cartucho, em geral)."""
    before, after = _calendar(old), _calendar(new)
    if (before.tick_ms, before.day_starts_at) != (after.tick_ms, after.day_starts_at):
        raise SystemExit("os dois mundos contam o tempo de jeitos diferentes: o passo ou o dia")
    elapsed_ms = round((old.start - new.start).total_seconds() * 1000)
    if elapsed_ms % before.tick_ms != 0:
        raise SystemExit("a diferença entre os começos não é um número inteiro de ticks")
    ticks = elapsed_ms // before.tick_ms
    days = after.day(ticks) - before.day(0)
    # O mesmo deslocamento vale para qualquer lembrança: confere num dia longe do começo.
    later = 40 * before.ticks_per_day
    if after.day(later + ticks) - before.day(later) != days:
        raise SystemExit("os dias dos dois mundos não andam juntos")
    return ticks, days


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    parser.add_argument("--de", required=True, help="o mundo de onde a memória sai")
    parser.add_argument("--para", required=True, help="o mundo novo, antes da primeira subida")
    parser.add_argument("--quem", required=True, help="os devs que continuam: tiago,kenji")
    parser.add_argument("--data-dir", type=Path, default=REPO.parent / "campsverso-vivo" / "dados")
    args = parser.parse_args(argv)
    old = load_world(WORLDS / f"{args.de}.yaml")
    new = load_world(WORLDS / f"{args.para}.yaml")
    who = [name.strip() for name in str(args.quem).split(",") if name.strip()]
    if not who:
        raise SystemExit("--quem: ninguém para copiar")
    ticks, days = shift(old, new)
    print(f"{old.worldid} -> {new.worldid}: {ticks:+d} ticks, {days:+d} dias")
    sources = {dev: args.data_dir / old.worldid / "memory" / f"{dev}.sqlite" for dev in who}
    missing = [str(path) for path in sources.values() if not path.is_file()]
    if missing:
        raise SystemExit(f"sem a memória de origem: {', '.join(missing)}")
    for dev, source in sources.items():
        target = args.data_dir / new.worldid / "memory" / f"{dev}.sqlite"
        try:
            counts = moved_copy(source, target, ticks=ticks, days=days)
        except FileExistsError as error:
            raise SystemExit(f"{error}: a cópia vale uma vez, antes da primeira subida") from error
        lines = ", ".join(f"{table} {count}" for table, count in counts.items() if count)
        print(f"{dev}: {target} ({lines or 'vazia'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
