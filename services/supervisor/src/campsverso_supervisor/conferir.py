"""O `make conferir` (ADR-0102, decisão 9): o que a instalação tem e o que falta, nível por nível.

    uv run python -m campsverso_supervisor.conferir [--nivel 2] [--mundo <mundo>]

Os quatro níveis do README: (1) sem chave nenhuma, (2) com um modelo, (3) o computador do dev e
(4) o escritório vivo. Cada linha diz o que foi conferido e, se falta, o comando do conserto, ou
que o passo é da pessoa (criar uma conta ou uma chave, escrever no `.env`).

Só confere: não chama modelo nem rede, não escreve nada. Das chaves, diz só o nome e se está no
`.env` ou no ambiente; nunca lê um valor para mostrar. O nível 4 é a mesma lista que o supervisor
confere antes de subir uma versão (a receita, ADR-0100), no mundo que o escritório vivo roda ou, se
ele nunca subiu, no mais novo.

Sai com 1 quando falta algo obrigatório até o `--nivel` pedido (1, por padrão).
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from campsverso_supervisor.receita import ENV, needs
from campsverso_supervisor.servico import installed
from campsverso_supervisor.state import State

# Um comando local, com o prazo: (o código de saída, a saída); 127 sem o programa, 124 no prazo.
type Run = Callable[[Sequence[str], float], tuple[int, str]]

SECONDS = 20.0
COLIMA_PROFILE = "campsverso"  # o perfil do Colima do computador do dev (ADR-0096)
MODEL_KEYS = ("ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY")
PERSON = "passo seu: "  # o agente para e diz o que a pessoa precisa fazer


def run_command(argv: Sequence[str], timeout: float) -> tuple[int, str]:
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except OSError:
        return 127, f"sem o programa {argv[0]}"
    except subprocess.TimeoutExpired:
        return 124, "não respondeu"
    return done.returncode, (done.stdout + done.stderr).strip()


@dataclass(frozen=True)
class Item:
    what: str
    ok: bool
    fix: str = ""  # o conserto, quando falta
    optional: bool = False  # a falta não impede o nível


@dataclass
class Level:
    number: int
    title: str
    items: list[Item] = field(default_factory=list[Item])

    @property
    def ready(self) -> bool:
        return all(i.ok or i.optional for i in self.items)


def env_names(path: Path, environ: Mapping[str, str]) -> set[str]:
    """Os nomes com valor no `.env` ou no ambiente. O valor nunca sai daqui."""
    found = {name for name, value in environ.items() if value}
    if path.is_file():
        for line in path.read_text().splitlines():
            name, sep, value = line.strip().partition("=")
            if sep and value.strip() and re.fullmatch(r"[A-Z][A-Z0-9_]*", name):
                found.add(name)
    return found


def _version(run: Run, argv: Sequence[str]) -> str | None:
    code, out = run(argv, SECONDS)
    found = re.search(r"\d+\.\d+\.\d+", out) if code == 0 else None
    return found.group(0) if found else None


def _tool(run: Run, name: str, argv: Sequence[str], wanted: str, fix: str) -> Item:
    found = _version(run, argv)
    if found is None:
        return Item(f"o {name} {wanted}", False, fix)
    if found != wanted:
        return Item(f"o {name} {wanted} (achou o {found})", False, fix)
    return Item(f"o {name} {found}", True)


def level_1(root: Path, names: set[str], run: Run) -> Level:
    level = Level(1, "sem chave nenhuma")
    pyproject = tomllib.loads((root / "pyproject.toml").read_text())
    uv = str(pyproject["tool"]["uv"]["required-version"]).lstrip("=")
    package = json.loads((root / "package.json").read_text())
    pnpm = str(package["packageManager"]).split("@", 1)[1]
    level.items += [
        _tool(run, "uv", ["uv", "--version"], uv, f"instalar o uv {uv} (docs.astral.sh/uv)"),
        _tool(run, "pnpm", ["pnpm", "--version"], pnpm, f"instalar o pnpm {pnpm} (pnpm.io)"),
        Item("o openssl", run(["openssl", "version"], SECONDS)[0] == 0, "instalar o openssl"),
        Item("as dependências do Python", (root / ".venv/bin/python").exists(), "make setup"),
        Item("as dependências do TypeScript", (root / "node_modules").is_dir(), "make setup"),
        Item("o nats-server", (root / ".tools/bin/nats-server").exists(), "make tools"),
    ]
    makefile = (root / "Makefile").read_text()
    roles = re.search(r"^NATS_ROLES := (.+)$", makefile, re.M)
    wanted = [f"NATS_{r}_PASSWORD" for r in (roles.group(1).split() if roles else [])]
    missing = [n for n in wanted if n not in names]
    what = f"as {len(wanted)} senhas do NATS no .env"
    level.items.append(Item(what, not missing, "make secrets"))
    ui = (root / "apps/ui/dist/index.html").exists()
    level.items.append(Item("a tela compilada", ui, "make ui-build"))
    return level


def level_2(names: set[str]) -> Level:
    level = Level(2, "com um modelo")
    fix = PERSON + "criar a chave na console.anthropic.com e escrever ANTHROPIC_API_KEY= no .env"
    level.items.append(Item("a chave ANTHROPIC_API_KEY", "ANTHROPIC_API_KEY" in names, fix))
    for name in MODEL_KEYS[1:]:
        fix = PERSON + f"criar a chave e escrever {name}= no .env, se for usar"
        level.items.append(Item(f"a chave {name}", name in names, fix, optional=True))
    return level


def _colima(run: Run) -> Item:
    code, out = run(["colima", "list", "--json"], SECONDS)
    if code == 127:
        return Item("o Colima", False, "instalar o Colima (brew install colima docker)")
    profiles: dict[str, str] = {}
    for line in out.splitlines():
        try:
            entry = cast(dict[str, Any], json.loads(line))
        except ValueError:
            continue
        profiles[str(entry.get("name"))] = str(entry.get("status", "")).lower()
    if COLIMA_PROFILE not in profiles:
        create = f"colima start --profile {COLIMA_PROFILE} --cpu 6 --memory 8 --mount none"
        return Item(f"o perfil {COLIMA_PROFILE} do Colima", False, create)
    running = profiles[COLIMA_PROFILE] == "running"
    fix = f"colima start --profile {COLIMA_PROFILE}"
    return Item(f"o perfil {COLIMA_PROFILE} do Colima ligado", running, fix)


def level_3(docker: Sequence[str], image: str, run: Run, platform: str) -> Level:
    level = Level(3, "o computador do dev")
    if platform == "darwin":
        level.items.append(_colima(run))
    engine = run([*docker, "info", "--format", "{{.ServerVersion}}"], SECONDS)[0] == 0
    fix = "ligar o Colima" if platform == "darwin" else "ligar o Docker"
    level.items.append(Item("o motor do Docker", engine, fix))
    found = engine and run([*docker, "image", "inspect", image], SECONDS)[0] == 0
    level.items.append(Item(f"a imagem {image}", found, "make computador-imagem"))
    return level


def level_4(
    root: Path,
    world: str,
    names: set[str],
    service: bool | None = None,
    certificate: Path | None = None,
) -> Level:
    level = Level(4, f"o escritório vivo (o mundo {world})")
    path = root / "config" / "worlds" / f"{world}.yaml"
    if not path.is_file():
        level.items.append(Item(f"o mundo {world}", False, f"config/worlds/{world}.yaml"))
        return level
    minds = _minds(root, path)
    params = {"env": str(root / ENV), "world": str(path), "minds": minds}
    for need in needs(params):
        light = bool(need["light"])
        told = str(need.get("fix") or "")  # o conserto que a receita diz (o M33)
        if need["kind"] == "env":
            name = str(need["name"])
            fix = told or PERSON + f"escrever {name}= no .env"
            what = f"a chave {name}, para {need['why']}"
            level.items.append(Item(what, name in names, fix, optional=light))
        elif need["kind"] == "file":
            app = Path(str(need["path"]))
            found = (app if app.is_absolute() else root / app).is_file()
            if need["name"] == "app":
                fix = PERSON + "baixar a chave do GitHub App e guardá-la em privado/"
                level.items.append(Item("o arquivo da chave do App", found, fix, optional=light))
            else:
                what = f"o arquivo de {need['why']}"
                level.items.append(Item(what, found, told, optional=light))
        # o docker é o nível 3
    level.items.append(home_network(root, certificate))
    # O serviço é opcional: o make escritorio numa aba do terminal também sobe o escritório (o M32).
    on = installed() if service is None else service
    level.items.append(Item("o supervisor como serviço", on, "make escritorio-instalar", True))
    return level


def home_network(root: Path, folder: Path | None = None, now: datetime | None = None) -> Item:
    """O certificado da rede de casa (o M33, ADR-0104): obrigatório só com o `gateway.lan`
    ligado; avisa um mês antes de vencer."""
    from campsverso_adapters.certificate import WARN_DAYS, CertificateError, read_server
    from campsverso_adapters.settings import load_env

    gateway = load_env(root / ENV, root).gateway
    try:
        made = read_server(folder or gateway.certificate)
    except CertificateError:
        what = "o certificado da rede de casa"
        return Item(what, False, "make certificado", optional=not gateway.lan)
    days = made.days_left(now or datetime.now(UTC))
    until = f"{made.expires:%d/%m/%Y}"
    if days <= 0:
        what = f"o certificado da rede de casa (venceu em {until})"
        return Item(what, False, "make certificado", optional=not gateway.lan)
    if days <= WARN_DAYS:
        what = f"o certificado da rede de casa (vence em {until}, daqui a {int(days)} dias)"
        return Item(what, False, "make certificado (a mesma autoridade)", optional=True)
    return Item(f"o certificado da rede de casa (vale até {until})", True)


def office_world(root: Path, home: Path | None = None) -> str:
    """O mundo que o escritório vivo roda, anotado em `home` pelo supervisor, ou o mais novo."""
    from campsverso_adapters.settings import newest_office  # como na receita

    lived = None if home is None else State.load(home / "estado.json").world
    return Path(lived).stem if lived else newest_office(root / "config" / "worlds").stem


def _minds(root: Path, world: Path) -> list[str]:
    from campsverso_adapters.settings import load_world  # como na receita

    return sorted({m.mind for m in load_world(world, root).minds.values()})


def _docker(root: Path) -> tuple[tuple[str, ...], str]:
    from campsverso_adapters.settings import load_env

    env = load_env(root / ENV, root)
    if env.computer is None:
        return ("docker",), "campsverso-computador:atual"
    return tuple(env.computer.docker), env.computer.image


def check(
    root: Path,
    environ: Mapping[str, str],
    run: Run,
    platform: str = sys.platform,
    world: str | None = None,
    env_file: Path | None = None,
    service: bool | None = None,
    certificate: Path | None = None,
) -> list[Level]:
    names = env_names(env_file or root / ".env", environ)
    docker, image = _docker(root)
    return [
        level_1(root, names, run),
        level_2(names),
        level_3(docker, image, run, platform),
        level_4(root, world or office_world(root), names, service, certificate),
    ]


def report(levels: Sequence[Level]) -> str:
    lines: list[str] = []
    for level in levels:
        state = "pronto" if level.ready else "falta"
        lines.append(f"nível {level.number}, {level.title}: {state}")
        for item in level.items:
            mark = "ok   " if item.ok else ("opc. " if item.optional else "falta")
            tail = "" if item.ok else f"  → {item.fix}"
            lines.append(f"  {mark} {item.what}{tail}")
    ready = [str(level.number) for level in levels if level.ready]
    lines.append(f"níveis prontos: {', '.join(ready) or 'nenhum'}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="o que a instalação tem e o que falta")
    parser.add_argument("--nivel", type=int, default=1, choices=[1, 2, 3, 4])
    parser.add_argument("--mundo", help="o mundo do nível 4 (padrão: o vivo, ou o mais novo)")
    parser.add_argument("--env-file", type=Path, help="o .env (padrão: o da raiz)")
    args = parser.parse_args(argv)
    root = Path.cwd()
    world = args.mundo or office_world(root, root.parent / "campsverso-vivo")
    levels = check(root, os.environ, run_command, world=world, env_file=args.env_file)
    print(report(levels))
    return 0 if all(level.ready for level in levels[: args.nivel]) else 1


if __name__ == "__main__":
    sys.exit(main())
