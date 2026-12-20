"""Gera o Dockerfile do computador do dev a partir da receita (ADR-0096, decisão 6).

    uv run python -m tools.computador.imagem             # escreve tools/computador/Dockerfile
    uv run python -m tools.computador.imagem --check     # falha se o Dockerfile gravado divergir
    uv run python -m tools.computador.imagem --etiqueta  # campsverso-computador:<hash das fontes>
    uv run python -m tools.computador.imagem --contexto -    # o tar da construção, na saída

As versões vêm da receita (`receita.yaml`); as URLs, os hashes e a base, de `downloads.yaml`. O
gerador confere os dois um com o outro e com as travas: a roda do Claude Code é a do `uv.lock`, e o
Node e o pnpm têm o hash do `pnpm-lock.yaml`.

O contexto da construção é um tar só com os arquivos que o Dockerfile copia, e não a pasta do
repositório: o construtor antigo do Docker (sem o buildx) manda o contexto inteiro para a máquina do
Colima, e assim o `.env`, o `privado/` e o `data/` nunca vão junto.
"""

import argparse
import base64
import hashlib
import io
import re
import sys
import tarfile
import textwrap
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import IO, Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from campsverso_adapters import computer_image
from tools.robos.receita import RECIPE, Recipe

DOWNLOADS = Path("tools/computador/downloads.yaml")
DOCKERFILE = Path("tools/computador/Dockerfile")
BIN = Path("tools/computador/bin")
IMAGE = computer_image.IMAGE
# O nome da arquitetura no downloads.yaml e no dpkg (o mesmo do TARGETARCH do buildx).
ARCHES = {"linux-arm64": "arm64", "linux-amd64": "amd64"}
_WHEEL_TAGS = {"linux-arm64": "manylinux_2_17_aarch64", "linux-amd64": "manylinux_2_17_x86_64"}
_NPM_CPUS = {"linux-arm64": "arm64", "linux-amd64": "x64"}

OPT = "/opt/campsverso"
TOOLS = f"{OPT}/tools"
TOOLS_BIN = f"{TOOLS}/bin"
PYTHONS = f"{OPT}/python"
UV_SEED = f"{OPT}/uv-cache"
PNPM_SEED = f"{OPT}/pnpm-store"
PNPM_CACHE_SEED = f"{OPT}/pnpm-cache"
LOCKS = f"{OPT}/travas.sha256"
BROWSERS = f"{OPT}/navegadores"
# O que o Chromium sem janela pede no Debian 13: a lista do Playwright para o debian13 e o deb.deps
# do próprio navegador. As fontes são as dos textos da tela e os emojis.
BROWSER_LIBS = (
    "fonts-liberation fonts-noto-color-emoji libfontconfig1 libfreetype6",
    "libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64 libcairo2 libcups2t64",
    "libdbus-1-3 libdrm2 libgbm1 libglib2.0-0t64 libnspr4 libnss3 libpango-1.0-0 libx11-6",
    "libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2",
)
HOME = "/home/dev"
PATH = f"{OPT}/bin:{TOOLS_BIN}:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
# Os arquivos da raiz que o estágio dos caches copia, além dos pyproject.toml e package.json do
# workspace.
ROOT_FILES = (
    ".python-version",
    "pyproject.toml",
    "uv.lock",
    "package.json",
    "pnpm-lock.yaml",
    "pnpm-workspace.yaml",
)

# Os manifestos dos pacotes do workspace vão no contexto dentro desta pasta, com o caminho deles: um
# pacote novo entra na imagem sem mudar o Dockerfile (ADR-0109).
MANIFESTS = "manifestos"

_HEX_LENGTH = {"sha256": 64, "sha512": 128}
# Sem espaços, aspas, `$` nem crase: a URL vai crua para dentro do shell do Dockerfile.
_URL = re.compile(r"https://[A-Za-z0-9._~/%@+-]+")
_VERSION = r"^[0-9A-Za-z][0-9A-Za-z.+-]*$"


class Artifact(BaseModel):
    """Um arquivo para baixar: a URL e um hash só, o sha256 ou o sha512."""

    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)

    url: str
    sha256: str | None = None
    sha512: str | None = None

    @model_validator(mode="after")
    def _one_hash(self) -> Artifact:
        if not _URL.fullmatch(self.url):
            raise ValueError(f"a url precisa ser https, sem espaços nem aspas: {self.url}")
        given = {name: value for name, value in self.hashes().items() if value is not None}
        if len(given) != 1:
            raise ValueError(f"{self.url}: um hash só, o sha256 ou o sha512")
        ((name, value),) = given.items()
        if not re.fullmatch(f"[0-9a-f]{{{_HEX_LENGTH[name]}}}", value):
            raise ValueError(f"{self.url}: o {name} tem {_HEX_LENGTH[name]} dígitos hexadecimais")
        return self

    def hashes(self) -> dict[str, str | None]:
        return {"sha256": self.sha256, "sha512": self.sha512}

    @property
    def algorithm(self) -> str:
        return "sha256" if self.sha256 is not None else "sha512"

    @property
    def digest(self) -> str:
        return self.sha256 if self.sha256 is not None else str(self.sha512)


class Tool(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)

    version: str = Field(alias="versao", pattern=_VERSION)
    source: str = Field(alias="origem", min_length=1)
    arm64: Artifact = Field(alias="linux-arm64")
    amd64: Artifact = Field(alias="linux-amd64")

    def artifacts(self) -> dict[str, Artifact]:
        return {"linux-arm64": self.arm64, "linux-amd64": self.amd64}


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)

    image: str = Field(alias="imagem", pattern=r"^[a-z0-9][a-z0-9./_-]*:[A-Za-z0-9._-]+$")
    digest: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")


class Playwright(BaseModel):
    """O Playwright da trava e a revisão do navegador que ele procura (o browsers.json dele)."""

    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)

    version: str = Field(alias="versao", pattern=_VERSION)
    revision: str = Field(alias="revisao", pattern=r"^[0-9]+$")


class Downloads(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, hide_input_in_errors=True, frozen=True)

    base: Base
    playwright: Playwright
    tools: dict[str, Tool] = Field(alias="baixar")


@dataclass(frozen=True)
class Install:
    """Como uma ferramenta entra na imagem: o nome do arquivo baixado em /tmp e os comandos do sh,
    com `$f` (o arquivo), `$d` (a pasta da ferramenta), `{version}` (a versão da receita) e
    `{revision}` (a revisão do navegador que o Playwright procura)."""

    file: str
    steps: tuple[str, ...]


INSTALLS: dict[str, Install] = {
    "uv": Install(
        "uv.tar.gz",
        (
            'tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner;',
            f'ln -s "$d/uv" "$d/uvx" {TOOLS_BIN}/;',
        ),
    ),
    "node": Install(
        "node.tar.gz",
        (
            'tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner;',
            f'ln -s "$d/bin/node" "$d/bin/npm" "$d/bin/npx" {TOOLS_BIN}/;',
        ),
    ),
    "pnpm": Install(
        "pnpm.tgz",
        (
            'tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner package/pnpm;',
            f'ln -s "$d/pnpm" {TOOLS_BIN}/;',
        ),
    ),
    "nats-server": Install(
        "nats-server.tar.gz",
        (
            'tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner;',
            f'ln -s "$d/nats-server" {TOOLS_BIN}/;',
        ),
    ),
    "claude-code": Install(
        "claude-agent-sdk.whl",
        (
            'unzip -q -j "$f" claude_agent_sdk/_bundled/claude'
            ' claude_agent_sdk/_bundled/claude.version -d "$d";',
            'read -r version _ < "$d/claude.version";',
            'test "$version" = {version};',
            'chmod 0755 "$d/claude";',
            f'ln -s "$d/claude" {TOOLS_BIN}/;',
        ),
    ),
    "codex": Install(
        "codex.tar.gz",
        (
            'tar -xzf "$f" -C "$d" --no-same-owner;',
            'program="$(find "$d" -type f -path \'*/bin/codex\' -perm -u+x | head -n 1)";',
            'host="$(find "$d" -type f -path \'*/bin/codex-code-mode-host\' -perm -u+x'
            ' | head -n 1)";',
            'test -n "$program"; test -n "$host";',
            f'ln -s "$program" {TOOLS_BIN}/codex;',
        ),
    ),
    "agy": Install(
        "agy.tar.gz",
        (
            'tar -xzf "$f" -C "$d" --no-same-owner;',
            'test -f "$d/antigravity";',
            'chmod 0755 "$d/antigravity";',
            f'ln -s "$d/antigravity" {TOOLS_BIN}/agy;',
        ),
    ),
    # Na pasta e com a marca que o Playwright procura: com o PLAYWRIGHT_BROWSERS_PATH, ele o acha
    # sem baixar nada.
    "chromium": Install(
        "chromium.zip",
        (
            'unzip -q "$f" -d "$d";',
            'program="$(find "$d" -type f -name chrome-headless-shell -perm -u+x)";',
            'test -n "$program";',
            'touch "$d/INSTALLATION_COMPLETE";',
            f"mkdir -p {BROWSERS};",
            f'ln -s "$d" {BROWSERS}/chromium_headless_shell-{{revision}};',
            f'ln -s "$program" {TOOLS_BIN}/chrome-headless-shell;',
        ),
    ),
}

# As versões conferidas ainda na construção. O Claude Code, o Codex e o agy só rodam no contêiner
# sem rede: aqui, com internet, um deles poderia se atualizar sozinho por cima do que foi conferido.
VERSION_CHECKS: dict[str, tuple[str, str]] = {
    "uv": ("uv --version", "uv {version}"),
    "node": ("node --version", "v{version}"),
    "pnpm": ("pnpm --version", "{version}"),
    "nats-server": ("nats-server --version", "v{version}"),
}


def _yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text())


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _integrity_hex(integrity: str) -> tuple[str, str]:
    """O `sha512-<base64>` do npm como (algoritmo, hexadecimal)."""
    algorithm, encoded = integrity.split("-", 1)
    return algorithm, base64.b64decode(encoded).hex()


@dataclass(frozen=True)
class Sources:
    recipe: Recipe
    downloads: Downloads


def load(root: Path) -> Sources:
    """Lê a receita e os downloads e confere um com o outro e com as travas."""
    recipe = Recipe.model_validate(_yaml(root / RECIPE))
    downloads = Downloads.model_validate(_yaml(root / DOWNLOADS))
    expected = {name for name in recipe.install if name != "python"}
    if downloads.tools.keys() != expected:
        raise ValueError("downloads.yaml precisa de " + ", ".join(sorted(expected)))
    for name, tool in downloads.tools.items():
        if tool.version != recipe.install[name]:
            raise ValueError(f"{name}: a receita fixa {recipe.install[name]}, e não {tool.version}")
        if name not in INSTALLS:
            raise ValueError(f"{name}: o gerador não sabe instalar esta ferramenta")
    _check_uv_lock(root, downloads.tools["claude-code"])
    _check_pnpm_lock(root, downloads)
    return Sources(recipe, downloads)


def _check_uv_lock(root: Path, claude: Tool) -> None:
    """A roda do Claude Code é a do claude-agent-sdk do uv.lock, a mesma URL e o mesmo sha256."""
    with (root / "uv.lock").open("rb") as stream:
        packages = tomllib.load(stream)["package"]
    (sdk,) = [package for package in packages if package["name"] == "claude-agent-sdk"]
    wheels = {wheel["url"]: wheel["hash"] for wheel in sdk["wheels"]}
    for arch, artifact in claude.artifacts().items():
        name = artifact.url.rsplit("/", 1)[-1]
        if (
            wheels.get(artifact.url) != f"{artifact.algorithm}:{artifact.digest}"
            or not name.startswith(f"claude_agent_sdk-{sdk['version']}-")
            or _WHEEL_TAGS[arch] not in name
        ):
            raise ValueError(
                f"claude-code, {arch}: precisa ser a roda {_WHEEL_TAGS[arch]} do claude-agent-sdk "
                f"{sdk['version']} do uv.lock, com a URL e o hash de lá"
            )


def _check_pnpm_lock(root: Path, downloads: Downloads) -> None:
    """O Node e o pnpm têm os hashes que o pnpm-lock.yaml já guarda (o node@runtime e o programa
    sozinho do pnpm, o @pnpm/exe), e o navegador é o do Playwright da trava."""
    node, pnpm = downloads.tools["node"], downloads.tools["pnpm"]
    packages: dict[str, Any] = {}
    for document in yaml.safe_load_all((root / "pnpm-lock.yaml").read_text()):
        packages.update(document.get("packages") or {})
    wanted = downloads.playwright.version
    if f"playwright-core@{wanted}" not in packages:
        raise ValueError(
            f"chromium: o downloads.yaml é do Playwright {wanted}, e o pnpm-lock.yaml fixa outro; "
            "o navegador e a revisão estão no browsers.json do playwright-core novo"
        )
    runtime = packages[f"node@runtime:{node.version}"]["resolution"]["variants"]
    for arch, artifact in node.artifacts().items():
        variants = [
            variant["resolution"]
            for variant in runtime
            if {"os": "linux", "cpu": _NPM_CPUS[arch]} in variant["targets"]
        ]
        if len(variants) != 1 or variants[0]["url"] != artifact.url:
            raise ValueError(f"node, {arch}: a URL precisa ser a do node@runtime do pnpm-lock.yaml")
        if _integrity_hex(variants[0]["integrity"]) != (artifact.algorithm, artifact.digest):
            raise ValueError(f"node, {arch}: o hash diverge do pnpm-lock.yaml")
    for arch, artifact in pnpm.artifacts().items():
        package = packages[f"@pnpm/exe.linux-{_NPM_CPUS[arch]}@{pnpm.version}"]
        if _integrity_hex(package["resolution"]["integrity"]) != (
            artifact.algorithm,
            artifact.digest,
        ):
            raise ValueError(f"pnpm, {arch}: o hash diverge do @pnpm/exe do pnpm-lock.yaml")


def _globbed(root: Path, patterns: Iterable[str], manifest: str) -> list[str]:
    found = {
        path.relative_to(root).as_posix()
        for pattern in patterns
        for path in root.glob(f"{pattern}/{manifest}")
        if path.is_file()
    }
    return sorted(found)


def workspace_manifests(root: Path) -> list[str]:
    """Os pyproject.toml dos membros do workspace do uv e os package.json do workspace do pnpm."""
    with (root / "pyproject.toml").open("rb") as stream:
        workspace = tomllib.load(stream)["tool"]["uv"]["workspace"]
    excluded = set(_globbed(root, workspace.get("exclude", []), "pyproject.toml"))
    members = _globbed(root, workspace["members"], "pyproject.toml")
    members = [member for member in members if member not in excluded]
    packages = _globbed(root, _yaml(root / "pnpm-workspace.yaml")["packages"], "package.json")
    return members + packages


def bin_files(root: Path) -> list[str]:
    """Os arquivos de tools/computador/bin, que vão para /opt/campsverso/bin. Um link simbólico é
    recusado: poderia levar um arquivo de fora (o `.env`) para dentro do contexto."""
    files: list[str] = []
    for path in sorted((root / BIN).rglob("*")):
        if "__pycache__" in path.parts or path.suffix == ".pyc":
            continue
        if path.is_symlink():
            raise ValueError(f"{path.relative_to(root)}: link simbólico em {BIN}")
        if path.is_file():
            files.append(path.relative_to(root).as_posix())
    if not files:
        raise ValueError(f"{BIN} está vazia: o COPY do Dockerfile precisa de um arquivo (.gitkeep)")
    return files


def image_tag(root: Path) -> str:
    """O nome da imagem: campsverso-computador e 12 dígitos do hash da receita, dos downloads e
    das duas travas (o plano do M32, §7), o mesmo que o supervisor confere antes de trocar."""
    return computer_image.image_tag(root)


def _lock_digest(root: Path, name: str) -> str:
    return computer_image.lock_digest(name, (root / name).read_bytes())


def _comment(text: str) -> list[str]:
    lines = textwrap.wrap(" ".join(text.split()), 98, break_on_hyphens=False)
    return ["# " + line for line in lines]


def _run(fragments: Iterable[str]) -> list[str]:
    """Um RUN em várias linhas: cada fragmento traz o próprio `;` quando precisa."""
    items = list(fragments)
    lines = ["RUN " + items[0]] + ["    " + item for item in items[1:]]
    return [line + " \\" for line in lines[:-1]] + lines[-1:]


def _download(name: str, tool: Tool, revision: str) -> list[str]:
    install = INSTALLS[name]
    cases = [
        f"  {dpkg}) url={artifact.url}; hash={artifact.digest}; check={artifact.algorithm}sum ;;"
        for arch, dpkg in ARCHES.items()
        for artifact in [tool.artifacts()[arch]]
    ]
    steps = [
        step.replace("{version}", tool.version).replace("{revision}", revision)
        for step in install.steps
    ]
    return [
        *_comment(f"{name} {tool.version}. O hash: {tool.source}."),
        *_run(
            [
                "set -eu;",
                'case "${TARGETARCH:-$(dpkg --print-architecture)}" in',
                *cases,
                f'  *) echo "{name}: sem download para esta arquitetura" >&2; exit 1 ;;',
                "esac;",
                f"f=/tmp/{install.file}; d={TOOLS}/{name};",
                'curl -fsSL --proto \'=https\' --tlsv1.2 --retry 3 -o "$f" "$url";',
                'echo "$hash  $f" | "$check" -c -;',
                'mkdir -p "$d";',
                *steps,
                'rm -f "$f"',
            ]
        ),
        "",
    ]


def _copy_lines(files: Iterable[str]) -> list[str]:
    return [f"COPY {file} {file}" for file in files]


def render(root: Path) -> str:
    """O Dockerfile inteiro, sempre o mesmo texto para as mesmas fontes."""
    sources = load(root)
    recipe, downloads = sources.recipe, sources.downloads
    tools = [name for name in recipe.install if name != "python"]
    checks = [
        f"{command} | grep -qF -- '{expected.replace('{version}', downloads.tools[name].version)}';"
        for name, (command, expected) in VERSION_CHECKS.items()
    ]
    python = recipe.install["python"]
    revision = downloads.playwright.revision
    chromium = downloads.tools["chromium"].version
    labels = {
        "org.opencontainers.image.title": IMAGE,
        "org.opencontainers.image.description": "O computador do dev do Campsverso (ADR-0096)",
        "org.opencontainers.image.base.name": downloads.base.image,
        "org.opencontainers.image.base.digest": downloads.base.digest,
        "campsverso.receita.sha256": _sha256(root / RECIPE),
        "campsverso.downloads.sha256": _sha256(root / DOWNLOADS),
        "campsverso.uv-lock.sha256": _lock_digest(root, "uv.lock"),
        "campsverso.pnpm-lock.sha256": _lock_digest(root, "pnpm-lock.yaml"),
    }
    base = f"{downloads.base.image}@{downloads.base.digest}"
    lines = [
        "# GERADO por `uv run python -m tools.computador.imagem` a partir de",
        "# tools/computador/receita.yaml e tools/computador/downloads.yaml. Não edite à mão:",
        "# mude a receita ou os downloads e gere de novo (o --check, no make check, compara).",
        "# ADR-0096, decisão 6.",
        "#",
        "# A imagem do computador do dev. `make computador-imagem` a constrói, e é o único momento",
        "# com internet: o contêiner roda sem rede, com a raiz só de leitura (--read-only --tmpfs",
        "# /tmp), sem capacidades, com no-new-privileges e como o usuário dev (1000:1000). A casa,",
        f"# {HOME}, é um volume do dev, com o repositório e os caches.",
        "#",
        "# Sem rede, com o que a imagem traz (o ensaio de 29/nov):",
        f"# - o uv: o cache com tudo o que o uv.lock pede fica em {UV_SEED}, mas",
        "#   o uv não abre um cache só de leitura (escreve nele até no `uv sync --offline`). É a",
        "#   semente: quem liga o computador a copia para o UV_CACHE_DIR da casa na primeira vez",
        f"#   e quando {LOCKS} muda (`cp -a {UV_SEED}/. ~/.cache/uv/`);",
        "#   depois, o `uv sync --offline --frozen` de um clone funciona.",
        f"# - o pnpm: o armazém e os metadados ficam em {PNPM_SEED} e em",
        f"#   {PNPM_CACHE_SEED}, e o pnpm os usa só de leitura, sem cópia:",
        "#   `pnpm install --frozen-lockfile --frozen-store`. O --frozen-store só vale na linha",
        "#   de comando; o resto vem do ambiente, no fim deste arquivo.",
        "# - um pacote novo do repositório (um cartucho): o `uv lock` fecha a trava com o índice",
        "#   do cache, sem trocar a versão de nada.",
        f"# O {LOCKS} guarda, de cada trava, o hash dos pacotes que vêm de fora",
        "# (`computer_image.lock_digest`). Um pacote do repositório não pede outra imagem.",
        "#",
        "# A base é o Debian slim, com a glibc que as rodas manylinux pedem, fixado pelo digest",
        "# do índice (o mesmo FROM serve o arm64 do Mac e o amd64 do CI). O Python não vem da",
        "# base: vem do uv, como no Mac, e o uv confere o download com o hash que traz dentro",
        "# dele. Os pacotes do Debian (o git, o make e o ps) vêm da versão da base, sem data",
        "# fixada.",
        "#",
        "# O navegador dos testes da tela (o M35, ADR-0106) é o Chromium sem janela do",
        f"# Playwright da trava, em {BROWSERS}. O contêiner não deixa o Chromium",
        "# montar o cercado dele, que pede privilégios: o cercado é o próprio contêiner, e o",
        "# navegador só abre a tela que roda ali dentro.",
        "",
        "# ---- a base comum: o Debian, os programas que o dev usa (o git, o make e o ps) e as",
        "# bibliotecas do navegador",
        f"FROM {base} AS base",
        *_run(
            [
                "apt-get update &&",
                "apt-get install -y --no-install-recommends ca-certificates git make procps",
                *[f"  {libs}" for libs in BROWSER_LIBS],
                "&&",
                "rm -rf /var/lib/apt/lists/*",
            ]
        ),
        "",
        "# ---- a construção: baixa cada ferramenta, confere o hash e enche os caches",
        "FROM base AS build",
        "# O buildx preenche o TARGETARCH; o construtor antigo do Docker (o comando do Homebrew no",
        "# Mac, sem o buildx) não, e o dpkg da base dá a mesma resposta.",
        "ARG TARGETARCH",
        *_run(
            [
                "apt-get update &&",
                "apt-get install -y --no-install-recommends curl unzip &&",
                "rm -rf /var/lib/apt/lists/* &&",
                f"mkdir -p {TOOLS_BIN}",
            ]
        ),
        "",
        *[line for name in tools for line in _download(name, downloads.tools[name], revision)],
        f"ENV PATH={TOOLS_BIN}:$PATH",
        *_run(["set -eu;", *checks[:-1], checks[-1].removesuffix(";")]),
        "",
        f"# O Python {python} pelo uv: o uv {downloads.tools['uv'].version} escolhe o patch.",
        f"ENV UV_PYTHON_INSTALL_DIR={PYTHONS} \\",
        f"    UV_PYTHON_BIN_DIR={TOOLS_BIN} \\",
        "    UV_PYTHON_PREFERENCE=only-managed \\",
        f"    UV_CACHE_DIR={UV_SEED}",
        *_run(
            [
                f"uv python install {python} &&",
                f"ln -s python{python} {TOOLS_BIN}/python3 &&",
                f"ln -s python{python} {TOOLS_BIN}/python",
            ]
        ),
        "",
        "# Os caches: só as travas e os manifestos do workspace, sem o código. O uv instala tudo",
        "# menos os pacotes do próprio workspace, que o `uv sync` do dev constrói sem rede.",
        "WORKDIR /tmp/projeto",
        *_copy_lines(ROOT_FILES),
        f"COPY {MANIFESTS}/ ./",
        *_run(["uv sync --frozen --no-install-workspace &&", "rm -rf .venv"]),
        "# O índice dos pacotes no cache: a resolução é forçada, e a trava tem de sair igual.",
        *_run(
            [
                "cp uv.lock /tmp/uv.lock &&",
                "uv lock --upgrade-package campsverso &&",
                "cmp uv.lock /tmp/uv.lock",
            ]
        ),
        f"RUN pnpm fetch --store-dir {PNPM_SEED} --config.cache-dir={PNPM_CACHE_SEED}",
        "",
        "# ---- o computador",
        "FROM base",
        *_run(
            [
                "groupadd --gid 1000 dev &&",
                "useradd --uid 1000 --gid 1000 --create-home",
                f"  --home-dir {HOME} --shell /bin/bash dev",
            ]
        ),
        f"COPY --from=build {OPT} {OPT}",
        f"COPY {BIN.as_posix()}/ {OPT}/bin/",
        "# Sem programa de rede: o curl e o unzip ficaram na construção, e o git veio sem o ssh.",
        *_run(
            [
                "for program in curl wget ssh scp; do",
                '  if command -v "$program" >/dev/null; then',
                '    echo "$program na imagem" >&2; exit 1;',
                "  fi;",
                "done",
            ]
        ),
        "# O navegador abre com as bibliotecas da base.",
        *_run([f"{TOOLS_BIN}/chrome-headless-shell --version |", f"  grep -qF -- '{chromium}'"]),
        "# O que as travas que encheram os caches pedem de fora.",
        *_run(
            [
                f"printf '%s  %s\\n' {_lock_digest(root, 'uv.lock')} uv.lock",
                f"  {_lock_digest(root, 'pnpm-lock.yaml')} pnpm-lock.yaml > {LOCKS}",
            ]
        ),
        "# O computador não tem internet: o uv e o pnpm já começam sem rede.",
        f"ENV PATH={PATH} \\",
        f"    HOME={HOME} \\",
        "    LANG=C.UTF-8 \\",
        f"    UV_PYTHON_INSTALL_DIR={PYTHONS} \\",
        "    UV_PYTHON_PREFERENCE=only-managed \\",
        "    UV_PYTHON_DOWNLOADS=never \\",
        "    UV_OFFLINE=1 \\",
        f"    UV_CACHE_DIR={HOME}/.cache/uv \\",
        f"    pnpm_config_store_dir={PNPM_SEED} \\",
        f"    pnpm_config_cache_dir={PNPM_CACHE_SEED} \\",
        "    pnpm_config_offline=true \\",
        f"    PLAYWRIGHT_BROWSERS_PATH={BROWSERS} \\",
        "    PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1",
        *[
            f'{"LABEL" if index == 0 else "     "} {key}="{value}"'
            + (" \\" if index < len(labels) - 1 else "")
            for index, (key, value) in enumerate(labels.items())
        ],
        "USER 1000:1000",
        f"WORKDIR {HOME}",
        "# Fica ligado até o dev ir embora; o `docker run --init` cuida dos processos órfãos.",
        'CMD ["sleep", "infinity"]',
    ]
    return "\n".join(lines) + "\n"


def context_files(root: Path) -> list[str]:
    """Os arquivos do repositório que vão no contexto da construção."""
    return [*ROOT_FILES, *workspace_manifests(root), *bin_files(root)]


def write_context(root: Path, stream: IO[bytes]) -> None:
    """O contexto da construção, um tar sempre igual para os mesmos arquivos: o Dockerfile
    gerado e só o que ele copia."""
    text = render(root)
    if (root / DOCKERFILE).read_text() != text:
        raise ValueError("o Dockerfile gravado não é o que a receita gera: rode o gerador")
    entries: list[tuple[str, bytes, int]] = [(DOCKERFILE.as_posix(), text.encode(), 0o644)]
    manifests = set(workspace_manifests(root))
    for name in context_files(root):
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"{name}: o contexto só leva arquivos comuns")
        place = f"{MANIFESTS}/{name}" if name in manifests else name
        entries.append((place, path.read_bytes(), 0o755 if path.stat().st_mode & 0o111 else 0o644))
    directories = sorted(
        {parent.as_posix() for name, _, _ in entries for parent in PurePosixPath(name).parents}
        - {"."}
    )
    with tarfile.open(fileobj=stream, mode="w|", format=tarfile.USTAR_FORMAT) as tar:
        for directory in directories:
            info = tarfile.TarInfo(directory)
            info.type, info.mode = tarfile.DIRTYPE, 0o755
            tar.addfile(info)
        for name, data, mode in sorted(entries):
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), mode
            tar.addfile(info, io.BytesIO(data))


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description="O Dockerfile do computador do dev pela receita.")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--check", action="store_true", help="falha se o Dockerfile divergir")
    action.add_argument("--etiqueta", action="store_true", help="imprime o nome da imagem")
    action.add_argument(
        "--contexto", metavar="ARQUIVO", help="escreve o tar da construção (- é a saída)"
    )
    args = parser.parse_args(argv)
    root = root or Path.cwd()
    try:
        if args.etiqueta:
            print(image_tag(root))
        elif args.contexto == "-":
            write_context(root, sys.stdout.buffer)
        elif args.contexto:
            with Path(args.contexto).open("wb") as stream:
                write_context(root, stream)
        elif args.check:
            if (root / DOCKERFILE).read_text() != render(root):
                print(
                    f"{DOCKERFILE} não é o que a receita gera: "
                    "rode `uv run python -m tools.computador.imagem`"
                )
                return 1
            print(f"{DOCKERFILE} confere com a receita.")
        else:
            (root / DOCKERFILE).write_text(render(root))
            print(f"{DOCKERFILE} gerado.")
    except (OSError, ValueError, KeyError, TypeError, ValidationError, yaml.YAMLError) as error:
        print(f"imagem: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
