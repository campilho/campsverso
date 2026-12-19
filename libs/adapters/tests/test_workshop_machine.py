"""A oficina no computador do dev (ADR-0096, decisões 7 e 8), contra o computador falso: o
repositório entra por um pacote do git, cada pedido é uma worktree no commit do Mac, as
ferramentas de arquivo rodam lá dentro com as regras da oficina local, e o patch sai como texto."""

import ast
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath

import pytest

from campsverso_adapters.computer_fake import FakeComputer
from campsverso_adapters.workshop_machine import MachineWorkshop
from campsverso_ports import Ran, WorkshopError

GIT = [
    "git",
    "-c",
    "user.name=Teste",
    "-c",
    "user.email=teste@exemplo",
    "-c",
    "commit.gpgsign=false",
]


def _commit(root: Path, message: str) -> str:
    subprocess.run([*GIT, "-C", str(root), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(root), "commit", "-q", "-m", message], check=True)
    return subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """O repositório do Mac, com um commit, e um `.env` fora do git."""
    root = tmp_path / "repo"
    (root / "tools").mkdir(parents=True)
    (root / "tools" / "soma.py").write_text("def soma(a, b):\n    return a + b\n")
    (root / "README.md").write_text("Um repositório de exemplo.\n")
    (root / ".gitignore").write_text(".env\n__pycache__/\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    _commit(root, "base")
    (root / ".env").write_text("SEGREDO=nao\n")
    return root


def _shop(repo: Path, tmp_path: Path) -> tuple[MachineWorkshop, FakeComputer]:
    computer = FakeComputer(tmp_path / "computador")
    shop = MachineWorkshop(
        computer,
        repo,
        tmp_path / "mac",
        python_env=False,
        python=PurePosixPath(sys.executable),
    )
    return shop, computer


async def test_o_espaco_nasce_do_pacote_no_commit_do_mac_e_as_ferramentas_rodam_la_dentro(
    repo: Path, tmp_path: Path
) -> None:
    shop, computer = _shop(repo, tmp_path)
    space = await shop.open("office-teste", "pedido-001")
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert space.base == head
    assert await computer.state() == "ligado"  # abrir o espaço liga o computador
    inside = Path(space.inside)
    assert inside == Path(computer.home) / "oficina" / "office-teste" / "pedido-001"
    assert not (inside / ".env").exists()  # fora do git, fora do computador
    listing = await space.list_files()
    assert listing.text.splitlines() == [".gitignore", "README.md", "tools/soma.py"]
    read = await space.read("tools/soma.py")
    assert "    1| def soma(a, b):" in read.text
    found = await space.search(r"return", "tools")
    assert found.text == "tools/soma.py:2: return a + b"
    assert (await space.write("tools/dobro.py", "def dobro(x):\n    return 2 * x\n")).ok
    assert (await space.edit("tools/soma.py", "a + b", "b + a")).ok
    twice = await space.edit("tools/dobro.py", "x", "y")
    assert not twice.ok
    assert "aparece" in twice.text
    patch = await space.patch()
    assert patch.summary.files == ("tools/dobro.py", "tools/soma.py")
    assert (patch.summary.added, patch.summary.removed) == (3, 1)
    assert patch.summary.base == head
    diff = await space.diff()
    assert diff.summary == "vendo as mudanças: 2 arquivo(s), +3 -1"
    # As ferramentas de arquivo rodaram lá dentro, pelo mesmo código da oficina local.
    assert any(c[:3] == ["python3", "-I", "-c"] for c in computer.commands)
    again = await shop.open("office-teste", "pedido-001")
    assert (await again.read("tools/dobro.py")).ok  # o dev volta ao pedido
    await shop.close("office-teste", "pedido-001")
    assert not inside.exists()
    assert not space.root.exists()


async def test_os_caminhos_que_escapam_sao_recusados_la_dentro(repo: Path, tmp_path: Path) -> None:
    shop, _ = _shop(repo, tmp_path)
    space = await shop.open("office-teste", "pedido-001")
    outside = tmp_path / "fora.txt"
    outside.write_text("segredo\n")
    (Path(space.inside) / "atalho").symlink_to(outside)
    for path in ("../../../../fora.txt", "atalho", ".git/config", str(outside)):
        assert not (await space.read(path)).ok, path
    assert not (await space.write("../fora.txt", "x")).ok
    assert not (await space.run_tests("../..")).ok
    assert outside.read_text() == "segredo\n"


async def test_os_testes_rodam_la_dentro_e_a_saida_nao_mostra_as_pastas(
    repo: Path, tmp_path: Path
) -> None:
    shop, _ = _shop(repo, tmp_path)
    space = await shop.open("office-teste", "pedido-001")
    test = "from tools.soma import soma\n\n\ndef test_soma():\n    assert soma(1, 2) == 3\n"
    await space.write("tests/test_soma.py", test)
    ok = await space.run_tests("tests")
    assert ok.ok
    assert ok.summary == "rodando os testes: 1 passaram"
    await space.write("tests/test_quebra.py", "def test_quebra():\n    assert 1 == 2\n")
    broken = await space.run_tests("tests")
    assert not broken.ok
    assert "1 falharam" in broken.summary
    assert str(space.inside) not in broken.text
    refused = await space.run_robot("tools.soma; rm -rf /")
    assert not refused.ok
    assert refused.summary.endswith("recusado")


async def test_uma_base_nova_chega_por_um_pacote_novo(repo: Path, tmp_path: Path) -> None:
    shop, computer = _shop(repo, tmp_path)
    first = await shop.open("office-teste", "pedido-001")
    (repo / "NOVO.md").write_text("Um commit novo no Mac.\n")
    newer = _commit(repo, "novo")
    second = await shop.open("office-teste", "pedido-002")
    assert second.base == newer != first.base
    assert (await second.read("NOVO.md")).ok
    assert not (await first.read("NOVO.md")).ok  # o pedido antigo fica na base dele
    fetched = [c for c in computer.commands if c[:1] == ["git"] and "fetch" in c]
    assert len(fetched) == 2  # um pacote por base nova, e nenhum para a que já estava lá
    # Reaberto depois da base nova (o M32, §4), o pedido antigo vai para ela, sem pacote novo.
    again = await shop.open("office-teste", "pedido-001")
    assert len([c for c in computer.commands if c[:1] == ["git"] and "fetch" in c]) == 2
    assert again.moved is not None
    assert (again.moved.state, again.base) == ("movida", newer)
    assert (await again.read("NOVO.md")).ok


class _SyncingComputer(FakeComputer):
    """O computador falso em que o `uv sync` falha da primeira vez e, nas outras, cria a `.venv`."""

    def __init__(self, root: Path) -> None:
        super().__init__(root)
        self.syncs = 0

    async def run(
        self,
        argv: Sequence[str],
        *,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
        stdin: bytes | None = None,
        timeout: float | None = None,
    ) -> Ran:
        if list(argv[:2]) != ["uv", "sync"]:
            return await super().run(argv, workdir=workdir, env=env, stdin=stdin, timeout=timeout)
        self.commands.append(list(argv))
        self.syncs += 1
        if self.syncs == 1:
            return Ran(1, "o uv.lock está mais novo que o cache offline da imagem")
        assert workdir is not None
        python = Path(workdir) / ".venv" / "bin" / "python"
        python.parent.mkdir(parents=True)
        python.write_text("#!/bin/sh\n")
        python.chmod(0o755)
        return Ran(0, "")


async def test_o_espaco_sem_a_venv_ganha_o_ambiente_na_abertura_seguinte(
    repo: Path, tmp_path: Path
) -> None:
    """O plano do M32, §7: em 12/dez, o sync falhou no nascimento do espaço, o `.git` ficou, e as
    aberturas seguintes não rodavam o sync de novo; o briefing saía com 127."""
    computer = _SyncingComputer(tmp_path / "computador")
    shop = MachineWorkshop(computer, repo, tmp_path / "mac", python_env=True)
    with pytest.raises(WorkshopError, match="o ambiente Python não subiu"):
        await shop.open("office-teste", "pedido-001")
    space = await shop.open("office-teste", "pedido-001")
    assert computer.syncs == 2
    assert space.base
    await shop.open("office-teste", "pedido-001")
    assert computer.syncs == 2  # com a `.venv`, nada de sync de novo


async def test_nomes_invalidos_sao_recusados(repo: Path, tmp_path: Path) -> None:
    shop, _ = _shop(repo, tmp_path)
    with pytest.raises(Exception, match="nome inválido"):
        await shop.open("office-teste", "../fora")


def test_o_que_vai_para_dentro_do_computador_so_usa_a_biblioteca_padrao() -> None:
    """A porteira e as ferramentas de arquivo rodam lá dentro sem o projeto instalado."""
    from campsverso_adapters import computer_porteira, workshop_files

    for module in (computer_porteira, workshop_files):
        tree = ast.parse(Path(str(module.__file__)).read_text(encoding="utf-8"))
        imported = {
            alias.name.split(".")[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        } | {
            str(node.module).split(".")[0]
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
        }
        assert imported <= set(sys.stdlib_module_names), module.__name__


async def test_o_ramo_do_projeto_chega_ao_computador_pelo_pacote(
    repo: Path, tmp_path: Path
) -> None:
    """O M35 (ADR-0106): o Mac busca a ponta do ramo do projeto em `origin` e a manda no pacote."""
    outside, work = tmp_path / "fora", tmp_path / "quem-empurra"
    subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(outside)], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", str(outside)], check=True)
    subprocess.run(["git", "clone", "-q", str(outside), str(work)], check=True)
    subprocess.run(["git", "-C", str(work), "checkout", "-q", "-b", "projeto/x"], check=True)
    tips: list[str] = []
    shop = MachineWorkshop(
        FakeComputer(tmp_path / "computador"),
        repo,
        tmp_path / "mac",
        python_env=False,
        python=PurePosixPath(sys.executable),
        remote="origin",
    )
    for text in ("um\n", "dois\n"):  # nasce na ponta, e vai atrás dela
        (work / "requisito.md").write_text(text)
        tips.append(_commit(work, text))
        subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "projeto/x"], check=True)
        space = await shop.open("office-teste", "pedido-001", "projeto/x")
        assert space.base == tips[-1]
        assert text.strip() in (await space.read("requisito.md")).text
    assert space.moved is not None
    assert space.moved.state == "movida"
