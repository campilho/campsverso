import hashlib
import io
import json
import tarfile
import tomllib
from pathlib import Path
from shutil import copyfile
from typing import Any

import pytest
import yaml

from campsverso_adapters.computer_image import lock_digest
from tools.computador import imagem
from tools.robos.receita import RECIPE, Recipe

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def clone(tmp_path: Path) -> Path:
    """Uma cópia só com o que o gerador lê, e um `.env` que nunca pode entrar no contexto."""
    for name in [
        RECIPE,
        imagem.DOWNLOADS,
        imagem.DOCKERFILE,
        *map(Path, imagem.context_files(ROOT)),
    ]:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / name, tmp_path / name)
    (tmp_path / ".env").write_text("SEGREDO=nao-pode-sair\n")
    return tmp_path


def _edit_downloads(clone: Path, change: dict[str, Any]) -> None:
    file = clone / imagem.DOWNLOADS
    data = yaml.safe_load(file.read_text())
    for path, value in change.items():
        *parents, last = path.split("/")
        node = data
        for key in parents:
            node = node[key]
        if value is None:
            del node[last]
        else:
            node[last] = value
    file.write_text(yaml.safe_dump(data))


def test_committed_dockerfile_is_what_the_recipe_generates(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert imagem.main(["--check"], root=ROOT) == 0
    assert "confere com a receita" in capsys.readouterr().out


def test_generator_is_deterministic(clone: Path) -> None:
    first = imagem.render(ROOT)
    assert imagem.render(ROOT) == first
    assert imagem.render(clone) == first  # outra pasta, o mesmo texto
    assert first.startswith("# GERADO por")


def test_every_download_has_both_architectures_and_a_full_hash() -> None:
    downloads = imagem.load(ROOT).downloads
    for name, tool in downloads.tools.items():
        artifacts = tool.artifacts()
        assert set(artifacts) == set(imagem.ARCHES), name
        assert artifacts["linux-arm64"].url != artifacts["linux-amd64"].url, name
        for artifact in artifacts.values():
            assert len(artifact.digest) == {"sha256": 64, "sha512": 128}[artifact.algorithm]
            assert artifact.url.startswith("https://")


def test_versions_agree_with_the_recipe() -> None:
    recipe = Recipe.model_validate(yaml.safe_load((ROOT / RECIPE).read_text()))
    downloads = imagem.load(ROOT).downloads
    assert set(downloads.tools) == set(recipe.install) - {"python"}
    for name, tool in downloads.tools.items():
        assert tool.version == recipe.install[name], name
        if name != "claude-code":  # a URL traz a versão do SDK, e não a do CLI
            for artifact in tool.artifacts().values():
                assert tool.version in artifact.url, name
    dockerfile = (ROOT / imagem.DOCKERFILE).read_text()
    assert f"uv python install {recipe.install['python']} " in dockerfile


def test_claude_wheels_are_the_ones_in_uv_lock() -> None:
    with (ROOT / "uv.lock").open("rb") as stream:
        packages = tomllib.load(stream)["package"]
    (sdk,) = [package for package in packages if package["name"] == "claude-agent-sdk"]
    locked = {wheel["url"]: wheel["hash"] for wheel in sdk["wheels"]}
    claude = imagem.load(ROOT).downloads.tools["claude-code"]
    for arch, artifact in claude.artifacts().items():
        assert locked[artifact.url] == f"sha256:{artifact.sha256}", arch
        assert f"claude_agent_sdk-{sdk['version']}-" in artifact.url
        assert "manylinux" in artifact.url


def test_base_is_pinned_by_digest() -> None:
    dockerfile = (ROOT / imagem.DOCKERFILE).read_text()
    froms = [line for line in dockerfile.splitlines() if line.startswith("FROM ")]
    assert froms[0].startswith("FROM docker.io/library/debian:")
    assert "@sha256:" in froms[0]
    assert froms[1:] == ["FROM base AS build", "FROM base"]


def test_recipe_version_drift_fails(clone: Path, capsys: pytest.CaptureFixture[str]) -> None:
    file = clone / RECIPE
    recipe = yaml.safe_load(file.read_text())
    recipe["instalar"]["codex"] = "0.172.0"
    file.write_text(yaml.safe_dump(recipe))
    assert imagem.main(["--check"], root=clone) == 1
    assert "codex: a receita fixa 0.172.0, e não 0.174.0" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"baixar/agy/linux-amd64": None}, "linux-amd64"),
        ({"baixar/uv/linux-arm64/sha256": "3ccfb6af"}, "o sha256 tem 64 dígitos"),
        ({"baixar/node/linux-arm64/sha512": "0" * 128}, "um hash só"),
        ({"baixar/pnpm/linux-arm64/url": "https://x.org/a'b.tgz"}, "sem espaços nem aspas"),
        ({"baixar/codex/linux-arm64/url": "http://x.org/codex.tgz"}, "precisa ser https"),
        ({"baixar/nats-server/linux-arm64/md5": "x"}, "Extra inputs are not permitted"),
        ({"base/digest": "latest"}, "String should match pattern"),
    ],
)
def test_invalid_downloads_fail(
    clone: Path, change: dict[str, Any], message: str, capsys: pytest.CaptureFixture[str]
) -> None:
    _edit_downloads(clone, change)
    assert imagem.main(["--check"], root=clone) == 1
    assert message in capsys.readouterr().err


def test_claude_wheel_must_come_from_uv_lock(
    clone: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _edit_downloads(clone, {"baixar/claude-code/linux-arm64/sha256": "0" * 64})
    assert imagem.main([], root=clone) == 1
    assert "claude-code, linux-arm64: precisa ser a roda" in capsys.readouterr().err


def test_node_and_pnpm_hashes_come_from_pnpm_lock(
    clone: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _edit_downloads(clone, {"baixar/node/linux-amd64/sha256": "0" * 64})
    assert imagem.main([], root=clone) == 1
    assert "node, linux-amd64: o hash diverge do pnpm-lock.yaml" in capsys.readouterr().err
    copyfile(ROOT / imagem.DOWNLOADS, clone / imagem.DOWNLOADS)
    _edit_downloads(clone, {"baixar/pnpm/linux-arm64/sha512": "0" * 128})
    assert imagem.main([], root=clone) == 1
    assert "pnpm, linux-arm64: o hash diverge" in capsys.readouterr().err


def test_the_browser_is_the_one_playwright_looks_for(
    clone: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Em 19/dez, o Chromium quase saiu de um Playwright velho, esquecido no node_modules."""
    downloads = imagem.load(ROOT).downloads
    core = ROOT / "apps/ui/node_modules/@playwright/test"
    wanted = json.loads((core / "package.json").read_text())["version"]
    assert downloads.playwright.version == wanted
    browsers = (core.resolve() / "../../playwright-core/browsers.json").resolve()
    if not browsers.is_file():  # o pnpm guarda cada pacote na pasta dele
        store = ROOT / f"node_modules/.pnpm/playwright-core@{wanted}/node_modules/playwright-core"
        browsers = store / "browsers.json"
    (shell,) = [
        browser
        for browser in json.loads(browsers.read_text())["browsers"]
        if browser["name"] == "chromium-headless-shell"
    ]
    assert shell["revision"] == downloads.playwright.revision
    assert shell["browserVersion"] == downloads.tools["chromium"].version

    lock = clone / "pnpm-lock.yaml"
    lock.write_text(lock.read_text().replace(f"playwright-core@{wanted}", "playwright-core@9.9.9"))
    assert imagem.main([], root=clone) == 1
    assert f"o downloads.yaml é do Playwright {wanted}" in capsys.readouterr().err


OUTSIDE = """
[[package]]
name = "pacote-de-fora"
version = "1.0"
source = { registry = "https://pypi.org/simple" }
"""
OURS = """
[[package]]
name = "campsverso-cartucho-novo"
version = "0.1.0.dev0"
source = { editable = "cartridges/novo/sim" }
"""


def _lock(clone: Path, package: str) -> None:
    with (clone / "uv.lock").open("a") as stream:
        stream.write(package)


def test_a_package_of_ours_asks_for_no_other_image(clone: Path) -> None:
    """O ensaio do encaixe (ADR-0109): com o hash da trava inteira, a homologação de um projeto que
    traz um cartucho esperava uma imagem que só existiria depois da promoção."""
    tag, dockerfile = imagem.image_tag(clone), imagem.render(clone)
    _lock(clone, OURS)
    with (clone / "pnpm-lock.yaml").open() as stream:
        pnpm = stream.read()
    importer = "\nimporters:\n\n  apps/nova:\n    dependencies: {}\n"
    (clone / "pnpm-lock.yaml").write_text(pnpm.replace("\nimporters:\n", importer, 1))
    assert (imagem.image_tag(clone), imagem.render(clone)) == (tag, dockerfile)


def test_check_fails_when_a_lock_changes(clone: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _lock(clone, OUTSIDE)
    assert imagem.main(["--check"], root=clone) == 1
    assert "não é o que a receita gera" in capsys.readouterr().out
    assert imagem.main([], root=clone) == 0
    assert imagem.main(["--check"], root=clone) == 0


def test_new_workspace_member_enters_the_image_and_not_the_dockerfile(clone: Path) -> None:
    member = clone / "libs" / "nova" / "pyproject.toml"
    member.parent.mkdir()
    member.write_text('[project]\nname = "campsverso-nova"\n')
    assert imagem.render(clone) == imagem.render(ROOT)
    with tarfile.open(fileobj=io.BytesIO(_context(clone))) as tar:
        assert "manifestos/libs/nova/pyproject.toml" in tar.getnames()


def _context(root: Path) -> bytes:
    stream = io.BytesIO()
    imagem.write_context(root, stream)
    return stream.getvalue()


def test_context_has_only_what_the_dockerfile_copies(clone: Path) -> None:
    data = _context(clone)
    assert _context(clone) == data  # o mesmo tar, byte a byte
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        members = tar.getmembers()
        files = {member.name for member in members if member.isfile()}
        dockerfile = tar.extractfile(imagem.DOCKERFILE.as_posix())
        assert dockerfile is not None
        assert dockerfile.read().decode() == imagem.render(clone)
    manifests = {f"manifestos/{name}" for name in imagem.workspace_manifests(clone)}
    plain = {*imagem.ROOT_FILES, *imagem.bin_files(clone)}
    assert files == {imagem.DOCKERFILE.as_posix(), *plain, *manifests}
    assert ".env" not in files
    assert not any(name.startswith("data/") for name in files)
    assert all(m.mtime == 0 and m.uid == 0 and m.gid == 0 and not m.uname for m in members)
    copied = {
        line.split()[1]
        for line in imagem.render(clone).splitlines()
        if line.startswith("COPY ") and "--from" not in line
    }
    assert copied == {*imagem.ROOT_FILES, "manifestos/", f"{imagem.BIN.as_posix()}/"}


def test_context_refuses_a_stale_dockerfile(
    clone: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (clone / imagem.DOCKERFILE).write_text("FROM scratch\n")
    assert imagem.main(["--contexto", str(clone / "contexto.tar")], root=clone) == 1
    assert "o Dockerfile gravado não é o que a receita gera" in capsys.readouterr().err


def test_symlink_in_bin_is_refused(clone: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (clone / imagem.BIN / "segredo").symlink_to(clone / ".env")
    assert imagem.main(["--contexto", str(clone / "contexto.tar")], root=clone) == 1
    assert "link simbólico" in capsys.readouterr().err


def test_tag_is_the_hash_of_the_recipe_the_downloads_and_the_locks(
    clone: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """O plano do M32, §7: a etiqueta muda quando o uv.lock muda, mesmo sem a receita mudar."""
    assert imagem.main(["--etiqueta"], root=clone) == 0
    before = capsys.readouterr().out.strip()
    assert before.startswith("campsverso-computador:")
    assert len(before.split(":")[1]) == 12
    _lock(clone, OUTSIDE)
    assert imagem.main(["--etiqueta"], root=clone) == 0
    after = capsys.readouterr().out.strip()
    assert after != before
    assert (clone / RECIPE).read_bytes() == (ROOT / RECIPE).read_bytes()


def test_labels_carry_the_hashes_of_the_sources() -> None:
    dockerfile = (ROOT / imagem.DOCKERFILE).read_text()
    for label, source in [
        ("campsverso.receita.sha256", RECIPE),
        ("campsverso.downloads.sha256", imagem.DOWNLOADS),
    ]:
        digest = hashlib.sha256((ROOT / source).read_bytes()).hexdigest()
        assert f'{label}="{digest}"' in dockerfile
    for label, name in [
        ("campsverso.uv-lock.sha256", "uv.lock"),
        ("campsverso.pnpm-lock.sha256", "pnpm-lock.yaml"),
    ]:
        digest = lock_digest(name, (ROOT / name).read_bytes())
        assert f'{label}="{digest}"' in dockerfile


def test_runtime_has_no_network_tools_and_runs_as_dev() -> None:
    dockerfile = (ROOT / imagem.DOCKERFILE).read_text()
    final = dockerfile.split("\nFROM base\n", 1)[1]
    assert "apt-get" not in final  # o curl e o unzip ficam no estágio da construção
    assert "RUN for program in curl wget ssh scp; do" in final  # e a imagem confere
    assert "USER 1000:1000" in final
    assert "UV_OFFLINE=1" in final
    assert "chrome-headless-shell --version" in final  # o navegador abre na imagem pronta
    assert f"PLAYWRIGHT_BROWSERS_PATH={imagem.BROWSERS}" in final
