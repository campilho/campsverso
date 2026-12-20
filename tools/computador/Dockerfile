# GERADO por `uv run python -m tools.computador.imagem` a partir de
# tools/computador/receita.yaml e tools/computador/downloads.yaml. Não edite à mão:
# mude a receita ou os downloads e gere de novo (o --check, no make check, compara).
# ADR-0096, decisão 6.
#
# A imagem do computador do dev. `make computador-imagem` a constrói, e é o único momento
# com internet: o contêiner roda sem rede, com a raiz só de leitura (--read-only --tmpfs
# /tmp), sem capacidades, com no-new-privileges e como o usuário dev (1000:1000). A casa,
# /home/dev, é um volume do dev, com o repositório e os caches.
#
# Sem rede, com o que a imagem traz (o ensaio de 29/nov):
# - o uv: o cache com tudo o que o uv.lock pede fica em /opt/campsverso/uv-cache, mas
#   o uv não abre um cache só de leitura (escreve nele até no `uv sync --offline`). É a
#   semente: quem liga o computador a copia para o UV_CACHE_DIR da casa na primeira vez
#   e quando /opt/campsverso/travas.sha256 muda (`cp -a /opt/campsverso/uv-cache/. ~/.cache/uv/`);
#   depois, o `uv sync --offline --frozen` de um clone funciona.
# - o pnpm: o armazém e os metadados ficam em /opt/campsverso/pnpm-store e em
#   /opt/campsverso/pnpm-cache, e o pnpm os usa só de leitura, sem cópia:
#   `pnpm install --frozen-lockfile --frozen-store`. O --frozen-store só vale na linha
#   de comando; o resto vem do ambiente, no fim deste arquivo.
# Para conferir num clone se as travas são as dos caches: `sha256sum -c /opt/campsverso/travas.sha256`.
#
# A base é o Debian slim, com a glibc que as rodas manylinux pedem, fixado pelo digest
# do índice (o mesmo FROM serve o arm64 do Mac e o amd64 do CI). O Python não vem da
# base: vem do uv, como no Mac, e o uv confere o download com o hash que traz dentro
# dele. Os pacotes do Debian (o git, o make e o ps) vêm da versão da base, sem data
# fixada.
#
# O navegador dos testes da tela (o M35, ADR-0106) é o Chromium sem janela do
# Playwright da trava, em /opt/campsverso/navegadores. O contêiner não deixa o Chromium
# montar o cercado dele, que pede privilégios: o cercado é o próprio contêiner, e o
# navegador só abre a tela que roda ali dentro.

# ---- a base comum: o Debian, os programas que o dev usa (o git, o make e o ps) e as
# bibliotecas do navegador
FROM docker.io/library/debian:trixie-20261104-slim@sha256:a72b4433de1cf7d6bae0c4cee74d0547f58601a643b3375f070c51600d63b6b2 AS base
RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates git make procps \
      fonts-liberation fonts-noto-color-emoji libfontconfig1 libfreetype6 \
      libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64 libcairo2 libcups2t64 \
      libdbus-1-3 libdrm2 libgbm1 libglib2.0-0t64 libnspr4 libnss3 libpango-1.0-0 libx11-6 \
      libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 \
    && \
    rm -rf /var/lib/apt/lists/*

# ---- a construção: baixa cada ferramenta, confere o hash e enche os caches
FROM base AS build
# O buildx preenche o TARGETARCH; o construtor antigo do Docker (o comando do Homebrew no
# Mac, sem o buildx) não, e o dpkg da base dá a mesma resposta.
ARG TARGETARCH
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl unzip && \
    rm -rf /var/lib/apt/lists/* && \
    mkdir -p /opt/campsverso/tools/bin

# uv 0.13.13. O hash: o `.sha256` ao lado de cada arquivo na release do GitHub da Astral.
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://github.com/astral-sh/uv/releases/download/0.13.13/uv-aarch64-unknown-linux-gnu.tar.gz; hash=0fde2c32458c8679c6abfd391a99a3c313527d777859ac2331aa9882bff0aa9e; check=sha256sum ;; \
      amd64) url=https://github.com/astral-sh/uv/releases/download/0.13.13/uv-x86_64-unknown-linux-gnu.tar.gz; hash=f5721ccf97321af0b405ca7d615a830a332848e3dfb293bcd93e95c829ab37a9; check=sha256sum ;; \
      *) echo "uv: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/uv.tar.gz; d=/opt/campsverso/tools/uv; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner; \
    ln -s "$d/uv" "$d/uvx" /opt/campsverso/tools/bin/; \
    rm -f "$f"

# node 24.23.0. O hash: o SHASUMS256.txt da release do Node, o mesmo hash do node@runtime do
# pnpm-lock.yaml.
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://nodejs.org/download/release/v24.23.0/node-v24.23.0-linux-arm64.tar.gz; hash=bf65da170e4379961830989f2ae8e56cc537797ff836568da955ea66a267a7fd; check=sha256sum ;; \
      amd64) url=https://nodejs.org/download/release/v24.23.0/node-v24.23.0-linux-x64.tar.gz; hash=87245483164e626bcc267117435d5642609c53df37a26cc51d9545cc9956b49a; check=sha256sum ;; \
      *) echo "node: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/node.tar.gz; d=/opt/campsverso/tools/node; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner; \
    ln -s "$d/bin/node" "$d/bin/npm" "$d/bin/npx" /opt/campsverso/tools/bin/; \
    rm -f "$f"

# pnpm 12.27.0. O hash: o programa sozinho do pnpm no registro do npm (o dist.integrity), o mesmo do
# pnpm-lock.yaml.
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://registry.npmjs.org/@pnpm/exe.linux-arm64/-/exe.linux-arm64-12.27.0.tgz; hash=881422b4bf321cc807499ab486fd132e771e325f9893a5a96ef3dfb8f15a45b2196f5346e9aec7c7e357498b5e6b537b7e22cfef321878653508648d4e329e24; check=sha512sum ;; \
      amd64) url=https://registry.npmjs.org/@pnpm/exe.linux-x64/-/exe.linux-x64-12.27.0.tgz; hash=b27c0d1a77f6bf23be75ccb4d701e3ede3dc18e5dabe6ed0086021a7371f5b514b9261cdedad8cdcb0f69d0b504ab99b5e66e807df899140e3a87935c5110077; check=sha512sum ;; \
      *) echo "pnpm: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/pnpm.tgz; d=/opt/campsverso/tools/pnpm; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner package/pnpm; \
    ln -s "$d/pnpm" /opt/campsverso/tools/bin/; \
    rm -f "$f"

# nats-server 2.14.10. O hash: o SHA256SUMS da release do GitHub da NATS, como o make tools.
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://github.com/nats-io/nats-server/releases/download/v2.14.10/nats-server-v2.14.10-linux-arm64.tar.gz; hash=d86b596f7fb232e3ba297b5fb9d342d72af1e51feb37d9f777e54f3e02906451; check=sha256sum ;; \
      amd64) url=https://github.com/nats-io/nats-server/releases/download/v2.14.10/nats-server-v2.14.10-linux-amd64.tar.gz; hash=464f118a8aecf293e405514c1ab2c197a5d9209e58e36a5d05ad9577e5ee9b99; check=sha256sum ;; \
      *) echo "nats-server: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/nats-server.tar.gz; d=/opt/campsverso/tools/nats-server; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    tar -xzf "$f" -C "$d" --strip-components=1 --no-same-owner; \
    ln -s "$d/nats-server" /opt/campsverso/tools/bin/; \
    rm -f "$f"

# claude-code 2.1.332. O hash: a roda do claude-agent-sdk para Linux, com a URL e o sha256 do
# uv.lock; o programa vem de claude_agent_sdk/_bundled/claude, o CLI que o SDK traz (a receita o
# fixa assim).
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://files.pythonhosted.org/packages/94/d4/860af1e681d1521941072f37c44d1d0547ecd8629c586ec4db36f60f4ab2/claude_agent_sdk-0.2.189-py3-none-manylinux_2_17_aarch64.whl; hash=7e89e56f968a2f2b09e1a86cb66a937f004fc33948faad66425df847b07c5769; check=sha256sum ;; \
      amd64) url=https://files.pythonhosted.org/packages/34/80/6c8478d1947276686aafac14ad86baa0cfc12b361c11fba4d03f2d046976/claude_agent_sdk-0.2.189-py3-none-manylinux_2_17_x86_64.whl; hash=b26a6a30a4e2cb025a6f5c95e1ce4469b38fcc51015c392f627bea7c948d67ad; check=sha256sum ;; \
      *) echo "claude-code: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/claude-agent-sdk.whl; d=/opt/campsverso/tools/claude-code; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    unzip -q -j "$f" claude_agent_sdk/_bundled/claude claude_agent_sdk/_bundled/claude.version -d "$d"; \
    read -r version _ < "$d/claude.version"; \
    test "$version" = 2.1.332; \
    chmod 0755 "$d/claude"; \
    ln -s "$d/claude" /opt/campsverso/tools/bin/; \
    rm -f "$f"

# codex 0.174.0. O hash: o digest de cada arquivo na release do GitHub da OpenAI; o pacote completo
# (o codex-package), com o modo código, como o make tools-maos.
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://github.com/openai/codex/releases/download/rust-v0.174.0/codex-package-aarch64-unknown-linux-musl.tar.gz; hash=9f1bb312a958178ac3e08a1cadb39a9f1a7eaa8db49de69108e53c4500a5e90a; check=sha256sum ;; \
      amd64) url=https://github.com/openai/codex/releases/download/rust-v0.174.0/codex-package-x86_64-unknown-linux-musl.tar.gz; hash=c354d08714521549f1b7f68de00c1eceab1672ef621f421e803ba056a7a51013; check=sha256sum ;; \
      *) echo "codex: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/codex.tar.gz; d=/opt/campsverso/tools/codex; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    tar -xzf "$f" -C "$d" --no-same-owner; \
    program="$(find "$d" -type f -path '*/bin/codex' -perm -u+x | head -n 1)"; \
    host="$(find "$d" -type f -path '*/bin/codex-code-mode-host' -perm -u+x | head -n 1)"; \
    test -n "$program"; test -n "$host"; \
    ln -s "$program" /opt/campsverso/tools/bin/codex; \
    rm -f "$f"

# agy 1.5.14. O hash: o build 1.5.14-5302690847260672 do make tools-maos. O do amd64 é o sha512 do
# Makefile; o do arm64 foi calculado por nós ao baixar em 29/nov (o md5 conferiu com o x-goog-hash
# do Google), porque o manifesto da 1.5.14 hoje aponta para outro build (1.5.14-5799134742052864).
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.14-5302690847260672/linux-arm/cli_linux_arm64.tar.gz; hash=c9b29bba475f63a1a80161ae93ba72b221c7a586d9851e4d0061546704bab66d6b2760b25d716d191724fc7564f3246456ee151e28aa37af48dbcd72bdc6c463; check=sha512sum ;; \
      amd64) url=https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.14-5302690847260672/linux-x64/cli_linux_x64.tar.gz; hash=83311d3f354567612dc16c1ae2ea9b503d6f6833aa4e138d39aa229da3f3bb99b0e4d7cca0bce4796b0060d6a51d8113eb7449ed5dc0e7900bf217107ea5bff9; check=sha512sum ;; \
      *) echo "agy: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/agy.tar.gz; d=/opt/campsverso/tools/agy; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    tar -xzf "$f" -C "$d" --no-same-owner; \
    test -f "$d/antigravity"; \
    chmod 0755 "$d/antigravity"; \
    ln -s "$d/antigravity" /opt/campsverso/tools/bin/agy; \
    rm -f "$f"

# chromium 159.0.8154.6. O hash: o chrome-headless-shell do Chrome for Testing, o arquivo que o
# Playwright baixa; o Google publica o md5 (o x-goog-hash), que conferiu nas duas arquiteturas, e o
# sha256 foi calculado por nós ao baixar em 19/dez.
RUN set -eu; \
    case "${TARGETARCH:-$(dpkg --print-architecture)}" in \
      arm64) url=https://storage.googleapis.com/chrome-for-testing-public/159.0.8154.6/linux-arm64/chrome-headless-shell-linux-arm64.zip; hash=e1262e9f4f244c441dcb54aa0e9abe4cf7b266ab02dc666fd975bd55aba9b3dc; check=sha256sum ;; \
      amd64) url=https://storage.googleapis.com/chrome-for-testing-public/159.0.8154.6/linux64/chrome-headless-shell-linux64.zip; hash=77a6442fd3c8acd3bef9e1067fc26f5ef464277d22f0e8cb58dc3e4077a3e458; check=sha256sum ;; \
      *) echo "chromium: sem download para esta arquitetura" >&2; exit 1 ;; \
    esac; \
    f=/tmp/chromium.zip; d=/opt/campsverso/tools/chromium; \
    curl -fsSL --proto '=https' --tlsv1.2 --retry 3 -o "$f" "$url"; \
    echo "$hash  $f" | "$check" -c -; \
    mkdir -p "$d"; \
    unzip -q "$f" -d "$d"; \
    program="$(find "$d" -type f -name chrome-headless-shell -perm -u+x)"; \
    test -n "$program"; \
    touch "$d/INSTALLATION_COMPLETE"; \
    mkdir -p /opt/campsverso/navegadores; \
    ln -s "$d" /opt/campsverso/navegadores/chromium_headless_shell-1255; \
    ln -s "$program" /opt/campsverso/tools/bin/chrome-headless-shell; \
    rm -f "$f"

ENV PATH=/opt/campsverso/tools/bin:$PATH
RUN set -eu; \
    uv --version | grep -qF -- 'uv 0.13.13'; \
    node --version | grep -qF -- 'v24.23.0'; \
    pnpm --version | grep -qF -- '12.27.0'; \
    nats-server --version | grep -qF -- 'v2.14.10'

# O Python 3.14 pelo uv: o uv 0.13.13 escolhe o patch.
ENV UV_PYTHON_INSTALL_DIR=/opt/campsverso/python \
    UV_PYTHON_BIN_DIR=/opt/campsverso/tools/bin \
    UV_PYTHON_PREFERENCE=only-managed \
    UV_CACHE_DIR=/opt/campsverso/uv-cache
RUN uv python install 3.14 && \
    ln -s python3.14 /opt/campsverso/tools/bin/python3 && \
    ln -s python3.14 /opt/campsverso/tools/bin/python

# Os caches: só as travas e os manifestos do workspace, sem o código. O uv instala tudo
# menos os pacotes do próprio workspace, que o `uv sync` do dev constrói sem rede.
WORKDIR /tmp/projeto
COPY .python-version .python-version
COPY pyproject.toml pyproject.toml
COPY uv.lock uv.lock
COPY package.json package.json
COPY pnpm-lock.yaml pnpm-lock.yaml
COPY pnpm-workspace.yaml pnpm-workspace.yaml
COPY cartridges/farm/mind/pyproject.toml cartridges/farm/mind/pyproject.toml
COPY cartridges/farm/script/pyproject.toml cartridges/farm/script/pyproject.toml
COPY cartridges/farm/sim/pyproject.toml cartridges/farm/sim/pyproject.toml
COPY cartridges/farm_boavista/mind/pyproject.toml cartridges/farm_boavista/mind/pyproject.toml
COPY cartridges/farm_boavista/sim/pyproject.toml cartridges/farm_boavista/sim/pyproject.toml
COPY cartridges/farm_camps/mind/pyproject.toml cartridges/farm_camps/mind/pyproject.toml
COPY cartridges/farm_camps/sim/pyproject.toml cartridges/farm_camps/sim/pyproject.toml
COPY cartridges/farm_morada_do_sol/mind/pyproject.toml cartridges/farm_morada_do_sol/mind/pyproject.toml
COPY cartridges/farm_morada_do_sol/sim/pyproject.toml cartridges/farm_morada_do_sol/sim/pyproject.toml
COPY cartridges/office/mind/pyproject.toml cartridges/office/mind/pyproject.toml
COPY cartridges/office/script/pyproject.toml cartridges/office/script/pyproject.toml
COPY cartridges/office/sim/pyproject.toml cartridges/office/sim/pyproject.toml
COPY cartridges/office_campsverso/mind/pyproject.toml cartridges/office_campsverso/mind/pyproject.toml
COPY cartridges/office_campsverso/sim/pyproject.toml cartridges/office_campsverso/sim/pyproject.toml
COPY libs/adapters/pyproject.toml libs/adapters/pyproject.toml
COPY libs/cartridge-api/pyproject.toml libs/cartridge-api/pyproject.toml
COPY libs/climate/pyproject.toml libs/climate/pyproject.toml
COPY libs/economy/pyproject.toml libs/economy/pyproject.toml
COPY libs/mind/pyproject.toml libs/mind/pyproject.toml
COPY libs/ports/pyproject.toml libs/ports/pyproject.toml
COPY libs/world-view/pyproject.toml libs/world-view/pyproject.toml
COPY packages/contracts-py/pyproject.toml packages/contracts-py/pyproject.toml
COPY services/archiver/pyproject.toml services/archiver/pyproject.toml
COPY services/budget/pyproject.toml services/budget/pyproject.toml
COPY services/codehost/pyproject.toml services/codehost/pyproject.toml
COPY services/controller-runner/pyproject.toml services/controller-runner/pyproject.toml
COPY services/gateway/pyproject.toml services/gateway/pyproject.toml
COPY services/kernel/pyproject.toml services/kernel/pyproject.toml
COPY services/knowledge/pyproject.toml services/knowledge/pyproject.toml
COPY services/perception/pyproject.toml services/perception/pyproject.toml
COPY services/phone/pyproject.toml services/phone/pyproject.toml
COPY services/supervisor/pyproject.toml services/supervisor/pyproject.toml
COPY tests/support/pyproject.toml tests/support/pyproject.toml
COPY tools/contracts/pyproject.toml tools/contracts/pyproject.toml
COPY apps/ui/package.json apps/ui/package.json
COPY packages/contracts-ts/package.json packages/contracts-ts/package.json
COPY tools/contracts-ts/package.json tools/contracts-ts/package.json
RUN uv sync --frozen --no-install-workspace && \
    rm -rf .venv
RUN pnpm fetch --store-dir /opt/campsverso/pnpm-store --config.cache-dir=/opt/campsverso/pnpm-cache

# ---- o computador
FROM base
RUN groupadd --gid 1000 dev && \
    useradd --uid 1000 --gid 1000 --create-home \
      --home-dir /home/dev --shell /bin/bash dev
COPY --from=build /opt/campsverso /opt/campsverso
COPY tools/computador/bin/ /opt/campsverso/bin/
# Sem programa de rede: o curl e o unzip ficaram na construção, e o git veio sem o ssh.
RUN for program in curl wget ssh scp; do \
      if command -v "$program" >/dev/null; then \
        echo "$program na imagem" >&2; exit 1; \
      fi; \
    done
# O navegador abre com as bibliotecas da base.
RUN /opt/campsverso/tools/bin/chrome-headless-shell --version | \
      grep -qF -- '159.0.8154.6'
# As travas que encheram os caches, no formato do sha256sum.
RUN printf '%s  %s\n' 60443af19c5403e99d918ed312c24303e615b92dfaa35fe7cc841ab35c02161c uv.lock \
      e15e08c62af16099560de40aaa117a2001638afa331289cc690916afbe2e1e5b pnpm-lock.yaml > /opt/campsverso/travas.sha256
# O computador não tem internet: o uv e o pnpm já começam sem rede.
ENV PATH=/opt/campsverso/bin:/opt/campsverso/tools/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    HOME=/home/dev \
    LANG=C.UTF-8 \
    UV_PYTHON_INSTALL_DIR=/opt/campsverso/python \
    UV_PYTHON_PREFERENCE=only-managed \
    UV_PYTHON_DOWNLOADS=never \
    UV_OFFLINE=1 \
    UV_CACHE_DIR=/home/dev/.cache/uv \
    pnpm_config_store_dir=/opt/campsverso/pnpm-store \
    pnpm_config_cache_dir=/opt/campsverso/pnpm-cache \
    pnpm_config_offline=true \
    PLAYWRIGHT_BROWSERS_PATH=/opt/campsverso/navegadores \
    PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
LABEL org.opencontainers.image.title="campsverso-computador" \
      org.opencontainers.image.description="O computador do dev do Campsverso (ADR-0096)" \
      org.opencontainers.image.base.name="docker.io/library/debian:trixie-20261104-slim" \
      org.opencontainers.image.base.digest="sha256:a72b4433de1cf7d6bae0c4cee74d0547f58601a643b3375f070c51600d63b6b2" \
      campsverso.receita.sha256="140fe0d5d2f63414d8fe2d828df64fe27408c5edd994c68471ec4a7e788879d8" \
      campsverso.downloads.sha256="c9cbcfa5c965fc3972cf0c2664242fcd9cf002287d7a13e8afd8b49b8928ee23" \
      campsverso.uv-lock.sha256="60443af19c5403e99d918ed312c24303e615b92dfaa35fe7cc841ab35c02161c" \
      campsverso.pnpm-lock.sha256="e15e08c62af16099560de40aaa117a2001638afa331289cc690916afbe2e1e5b"
USER 1000:1000
WORKDIR /home/dev
# Fica ligado até o dev ir embora; o `docker run --init` cuida dos processos órfãos.
CMD ["sleep", "infinity"]
