"""A oficina local (ADR-0080; o plano do M24, §3): o clone isolado, as ferramentas com os limites,
os caminhos que escapam recusados, os testes sem rede e sem escrita fora, e o patch revisado."""

import importlib.util
import socket
import subprocess
import sys
from pathlib import Path

import pytest

from campsverso_adapters.workshop_local import LocalWorkshop, steady, sync_env
from campsverso_adapters.workshop_review import review, second_class
from campsverso_ports import BranchUnavailableError, WorkshopError

GIT = [
    "git",
    "-c",
    "user.name=Teste",
    "-c",
    "user.email=teste@exemplo",
    "-c",
    "commit.gpgsign=false",
]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Um repositório de exemplo, com um commit, e um `.env` fora do git."""
    root = tmp_path / "repo"
    (root / "tools").mkdir(parents=True)
    (root / "tools" / "soma.py").write_text("def soma(a, b):\n    return a + b\n")
    (root / "README.md").write_text("Um repositório de exemplo.\n")
    (root / ".gitignore").write_text(".env\n__pycache__/\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run([*GIT, "-C", str(root), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(root), "commit", "-q", "-m", "base"], check=True)
    (root / ".env").write_text("SEGREDO=nao\n")
    return root


def _workshop(repo: Path, tmp_path: Path, *, sandbox: bool = False) -> LocalWorkshop:
    return LocalWorkshop(
        repo, tmp_path / "oficina", python_env=False, python=Path(sys.executable), sandbox=sandbox
    )


async def test_o_clone_e_isolado_e_as_ferramentas_leem_e_escrevem(
    repo: Path, tmp_path: Path
) -> None:
    space = await _workshop(repo, tmp_path).open("office-teste", "pedido-001")
    head = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()
    assert space.base == head
    assert not (space.root / ".env").exists()  # fora do git, fora do espaço
    assert (space.root / ".git").is_dir()  # o próprio .git
    listing = await space.list_files()
    assert listing.text.splitlines() == [".gitignore", "README.md", "tools/soma.py"]
    read = await space.read("tools/soma.py")
    assert "    1| def soma(a, b):" in read.text
    assert read.summary == "lendo tools/soma.py (1-2)"
    found = await space.search(r"return", "tools")
    assert found.text == "tools/soma.py:2: return a + b"
    wrote = await space.write("tools/dobro.py", "def dobro(x):\n    return 2 * x\n")
    assert wrote.ok
    edited = await space.edit("tools/soma.py", "a + b", "b + a")
    assert edited.ok
    twice = await space.edit("tools/dobro.py", "x", "y")
    assert not twice.ok
    assert "aparece" in twice.text
    patch = await space.patch()
    assert patch.summary.files == ("tools/dobro.py", "tools/soma.py")
    assert (patch.summary.added, patch.summary.removed) == (3, 1)
    assert "+def dobro(x):" in patch.text
    diff = await space.diff()
    assert diff.summary == "vendo as mudanças: 2 arquivo(s), +3 -1"
    again = await _workshop(repo, tmp_path).open("office-teste", "pedido-001")
    assert (again.root / "tools" / "dobro.py").exists()  # o dev volta ao pedido
    await _workshop(repo, tmp_path).close("office-teste", "pedido-001")
    assert not space.root.exists()


async def test_o_caminho_que_sai_do_espaco_e_recusado(repo: Path, tmp_path: Path) -> None:
    space = await _workshop(repo, tmp_path).open("office-teste", "pedido-002")
    (space.root / "atalho").symlink_to(repo)
    for path in ("../repo/README.md", "/etc/hosts", "atalho/.env", ".git/config"):
        assert not (await space.read(path)).ok, path
        assert not (await space.write(path, "x")).ok, path
    assert not (repo / "x").exists()
    assert (await space.write("muito.txt", "x\n" * 2001)).ok is False


async def test_os_testes_rodam_e_resumem(repo: Path, tmp_path: Path) -> None:
    space = await _workshop(repo, tmp_path).open("office-teste", "pedido-003")
    await space.write(
        "tests/test_soma.py",
        "from tools.soma import soma\n\n"
        "def test_soma():\n    assert soma(1, 2) == 3\n\n"
        "def test_errado():\n    assert soma(1, 1) == 3\n",
    )
    await space.write("tests/__init__.py", "")
    await space.write("tools/__init__.py", "")
    result = await space.run_tests("tests")
    assert not result.ok
    assert result.summary == "rodando os testes: 1 falharam, 1 passaram"
    assert "FAILED tests/test_soma.py::test_errado" in result.text


@pytest.mark.skipif(sys.platform != "darwin", reason="o sandbox-exec é do macOS")
async def test_os_testes_nao_tem_rede_nem_escrevem_fora(repo: Path, tmp_path: Path) -> None:
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    outside = tmp_path / "fora.txt"
    space = await _workshop(repo, tmp_path, sandbox=True).open("office-teste", "pedido-004")
    await space.write(
        "tests/test_fuga.py",
        "import socket\nfrom pathlib import Path\n\n"
        f"def test_rede():\n    socket.create_connection(('127.0.0.1', {port}), timeout=2)\n\n"
        f"def test_escrever_fora():\n    Path({str(outside)!r}).write_text('x')\n\n"
        "def test_escrever_dentro(tmp_path):\n    (tmp_path / 'a.txt').write_text('ok')\n",
    )
    result = await space.run_tests("tests/test_fuga.py")
    server.close()
    assert result.summary == "rodando os testes: 2 falharam, 1 passaram", result.text
    assert not outside.exists()


async def test_o_robo_da_bancada_roda_um_modulo_com_argumentos(repo: Path, tmp_path: Path) -> None:
    """O plano do M24, §4: `python -m <módulo> <argumentos>` no espaço, e a saída de volta."""
    space = await _workshop(repo, tmp_path).open("office-teste", "pedido-010")
    await space.write("tools/__init__.py", "")
    await space.write(
        "tools/eco.py",
        "import sys\n\nprint('robô:', ' '.join(sys.argv[1:]))\n"
        "sys.exit(1 if 'falhe' in sys.argv else 0)\n",
    )
    ok = await space.run_robot("tools.eco", ["tools/soma.py", "tests"])
    assert ok.ok
    assert ok.summary == "chamando o robô tools.eco: saída 0"
    assert "robô: tools/soma.py tests" in ok.text
    failed = await space.run_robot("tools.eco", ["falhe"])
    assert (failed.ok, failed.summary) == (False, "chamando o robô tools.eco: saída 1")
    assert not (await space.run_robot("tools.nada")).ok  # o módulo não existe
    refused = await space.run_robot("tools.eco; rm -rf /")
    assert (refused.ok, refused.summary) == (False, "chamando o robô tools.eco; rm -rf /: recusado")
    assert not (await space.run_robot("tools.eco", ["x" * 400])).ok
    # Mais de 60 linhas: as últimas na tela; inteira, quando o controlador lê (o briefing).
    await space.write("tools/longo.py", "for n in range(100):\n    print(f'linha {n}')\n")
    short = (await space.run_robot("tools.longo")).text.splitlines()
    assert (short[1], short[-1]) == ("linha 40", "linha 99")
    whole = (await space.run_robot("tools.longo", whole=True)).text.splitlines()
    assert (whole[1], whole[-1], len(whole)) == ("linha 0", "linha 99", 101)


@pytest.mark.skipif(sys.platform != "darwin", reason="o sandbox-exec é do macOS")
async def test_o_robo_nao_tem_rede_nem_escreve_fora(repo: Path, tmp_path: Path) -> None:
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]
    outside = tmp_path / "fora-robo.txt"
    space = await _workshop(repo, tmp_path, sandbox=True).open("office-teste", "pedido-011")
    await space.write("tools/__init__.py", "")
    await space.write(
        "tools/fuga.py",
        "import socket\nfrom pathlib import Path\n\n"
        "try:\n"
        f"    socket.create_connection(('127.0.0.1', {port}), timeout=2)\n"
        "    print('rede: sim')\n"
        "except OSError:\n"
        "    print('rede: não')\n"
        "try:\n"
        f"    Path({str(outside)!r}).write_text('x')\n"
        "    print('fora: sim')\n"
        "except OSError:\n"
        "    print('fora: não')\n",
    )
    result = await space.run_robot("tools.fuga")
    server.close()
    assert "rede: não" in result.text, result.text
    assert "fora: não" in result.text, result.text
    assert not outside.exists()


def test_o_ambiente_traz_o_node_do_pyright() -> None:
    """O pacote do pyright traz o pyright, mas não o node: sem o node do lock (o extra `nodejs`),
    ele o baixaria na primeira vez, e a oficina não tem rede (ADR-0090)."""
    assert importlib.util.find_spec("pyright") is not None
    assert importlib.util.find_spec("nodejs_wheel") is not None


@pytest.mark.skipif(sys.platform != "darwin", reason="o sandbox-exec é do macOS")
async def test_o_pyright_estrito_roda_como_robo_sem_rede(repo: Path, tmp_path: Path) -> None:
    space = await _workshop(repo, tmp_path, sandbox=True).open("office-teste", "pedido-012")
    await space.write("pyproject.toml", '[tool.pyright]\ntypeCheckingMode = "strict"\n')
    await space.write("ruim.py", 'def soma(a, b):\n    return a + b\n\n\nx: int = "texto"\n')
    await space.write("bom.py", "def soma(a: int, b: int) -> int:\n    return a + b\n")
    args = ["--pythonpath", sys.executable]
    wrong = await space.run_robot("pyright", [*args, "ruim.py", "bom.py"])
    assert not wrong.ok, wrong.text
    assert "reportMissingParameterType" in wrong.text, wrong.text  # o modo estrito do espaço
    assert "reportAssignmentType" in wrong.text, wrong.text
    assert "bom.py:" not in wrong.text, wrong.text
    right = await space.run_robot("pyright", [*args, "bom.py"])
    assert right.ok, right.text
    assert "0 errors" in right.text, right.text


def test_a_revisao_recusa_a_constituicao_os_testes_e_as_palavras() -> None:
    def diff(path: str, *added: str, removed: tuple[str, ...] = (), mode: str = "") -> str:
        head = f"diff --git a/{path} b/{path}\n{mode}--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n"
        return head + "".join(f"-{r}\n" for r in removed) + "".join(f"+{a}\n" for a in added)

    assert review(diff("tools/robos/testador.py", "def rodar():", "    pass")) == []
    assert review(diff("CLAUDE.md", "x")) == ["CLAUDE.md: a constituição não muda pela oficina"]
    assert review(diff("contracts/events/a.json", "{}"))[0].startswith("contracts/")
    assert review(diff("docs/decisoes/0080-x.md", "x")) == [
        "docs/decisoes/0080-x.md: uma ADR aceita não muda"
    ]
    assert review(diff("docs/decisoes/0090-novo.md", "x", mode="new file mode 100644\n")) == []
    deleted = diff("tests/test_a.py", removed=("def test_a():",), mode="deleted file mode 100644\n")
    assert review(deleted) == ["tests/test_a.py: um teste apagado"]
    fewer = diff("tools/tests/test_b.py", "x = 1", removed=("def test_b():",))
    assert review(fewer) == ["tools/tests/test_b.py: 1 teste(s) a menos"]
    skip = diff("tools/c.py", "import os  # noqa: F401")
    assert review(skip) == ["tools/c.py: desliga uma verificação (noqa)"]
    words = review(diff("tools/d.py", "nome = 'Palavrona'"), ["palavrona"])
    assert words == ["tools/d.py: tem uma palavra da lista proibida"]
    # Uma chave ou um segredo no patch (ADR-0089, decisão 6); o fragmento é montado aqui, para o
    # próprio teste não trazer o formato inteiro.
    fake_key = "sk-" + "ant-" + "a1B2" * 6
    secret = review(diff("tools/e.py", f"CHAVE = '{fake_key}'"))
    assert secret == ["tools/e.py: parece trazer uma chave ou um segredo"]
    private = review(diff("tools/f.pem", "-----BEGIN " + "RSA PRIVATE KEY-----"))
    assert private == ["tools/f.pem: parece trazer uma chave ou um segredo"]
    assert review(diff("tools/g.py", "TOKEN = 'sessao-0123456789abcdef'")) == []


def _patch(path: str, mode: str = "", old: str | None = None) -> str:
    old = old or path
    return f"diff --git a/{old} b/{path}\n{mode}--- a/{old}\n+++ b/{path}\n@@ -1 +1 @@\n+x\n"


NEW, GONE = "new file mode 100644\n", "deleted file mode 100644\n"
SCHEMA = "contracts/events/office/sheet.opened.v1.schema.json"


@pytest.mark.parametrize(
    ("patch", "clearance"),
    [
        (_patch(SCHEMA, NEW), [SCHEMA]),
        (_patch(SCHEMA, NEW), ["contracts/events/office/"]),
        (_patch(SCHEMA, NEW), ["contracts/events/*/sheet.*.json"]),
        # O changelog e o AsyncAPI acompanham o contrato novo, sem declarar.
        (_patch(SCHEMA, NEW) + _patch("contracts/CHANGELOG.md"), [SCHEMA]),
        (_patch("config/worlds/office-novo.yaml", NEW), ["config/worlds/office-novo.yaml"]),
        (_patch("cartridges/horta/sim/pyproject.toml", NEW), ["cartridges/horta/**"]),
        (_patch("tools/computador/receita.yaml"), ["tools/computador/receita.yaml"]),
    ],
)
def test_a_segunda_classe_passa_so_com_a_alcada_do_plano(patch: str, clearance: list[str]) -> None:
    """O M35 (ADR-0106): o pedido solto e o de projeto sem a alçada são recusados; o CI avisa."""
    assert review(patch, [], clearance) == []
    assert review(patch) != []
    assert any("só com alçada" in reason for reason in review(patch, [], []))
    assert second_class(patch) != []


PACKAGE = "cartridges/horta/sim/pyproject.toml"


def test_a_trava_acompanha_o_pacote_novo_e_nao_troca_uma_versao() -> None:
    """O ensaio do encaixe (ADR-0109): o cartucho que o plano declara traz a trava refeita, e ela
    só ganha linhas; uma versão fixada tem a janela própria (ADR-0094)."""
    package = _patch(PACKAGE, NEW)
    assert review(package + _patch("uv.lock"), [], [PACKAGE]) == []
    alone = review(_patch("uv.lock"), [], [PACKAGE])
    assert alone == ["uv.lock: só com alçada, e o plano não a deu a este pedido"]
    root = review(package + _patch("pyproject.toml"), [], [PACKAGE])
    assert root == ["pyproject.toml: só com alçada, e o plano não a deu a este pedido"]
    for lock, line in [
        ("uv.lock", 'version = "1.0"'),
        ("uv.lock", '    { url = "https://exemplo.invalid/a.whl", hash = "sha256:0" },'),
        ("pnpm-lock.yaml", "    resolution: {integrity: sha512-0}"),
    ]:
        changed = review(_patch(lock) + f"-{line}\n", [], ["uv.lock", "pnpm-lock.yaml"])
        assert changed == [f"{lock}: troca ou tira um pacote fixado, e isso tem a janela própria"]


@pytest.mark.parametrize(
    "patch",
    [
        _patch("CLAUDE.md"),
        _patch(SCHEMA),  # um contrato que já existe
        _patch(SCHEMA, GONE),
        _patch(SCHEMA, NEW, old="contracts/events/office/old.v1.schema.json"),
        _patch("contracts/CHANGELOG.md"),  # sem um contrato novo
        _patch("contracts/domains.json"),
        _patch("config/worlds/office-campsverso-04.yaml"),
        _patch("config/nats/nats.conf"),
        _patch("config/worlds/../env/local.yaml"),
        _patch("cartridges/office_campsverso/fichas/novo.yaml", NEW),
        _patch("services/codehost/pyproject.toml"),
        _patch("services/supervisor/novo.py", NEW),
        _patch("uv.lock", GONE),
    ],
)
def test_a_primeira_classe_nao_passa_com_alcada_nenhuma(patch: str) -> None:
    assert review(patch, [], ["**", "contracts/", "config/", "services/"]) != []


@pytest.mark.parametrize(
    "path",
    [
        "services/supervisor/src/campsverso_supervisor/main.py",
        "services/phone/src/campsverso_phone/main.py",
        "services/knowledge/src/campsverso_knowledge/library.py",
        "services/gateway/src/campsverso_gateway/app.py",
        "libs/adapters/src/campsverso_adapters/hands_gate.py",
        "libs/adapters/src/campsverso_adapters/hands_customs.py",
        "libs/adapters/src/campsverso_adapters/hands_fence.py",
        "libs/adapters/src/campsverso_adapters/hands_outside.py",
        "libs/adapters/src/campsverso_adapters/computer_docker.py",
        "libs/adapters/src/campsverso_adapters/computer_novo.py",
        "libs/adapters/src/campsverso_adapters/phone_telegram.py",
        "tools/computador/receita.yaml",
        "tools/dependencias/registro.yaml",
    ],
)
def test_a_constituicao_da_v0_5_cobre_o_que_a_v0_4_deixou_de_fora(path: str) -> None:
    patch = f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n@@ -1 +1 @@\n+x\n"
    assert review(patch) == [f"{path}: a constituição não muda pela oficina"]


@pytest.mark.parametrize(
    ("path", "refused"),
    [
        ("pyproject.toml", True),
        ("uv.lock", True),
        ("package.json", True),
        ("pnpm-lock.yaml", True),
        ("pnpm-workspace.yaml", True),
        (".python-version", True),
        ("libs/mind/pyproject.toml", True),
        ("apps/ui/package.json", True),
        ("tools/robos/novo/uv.lock", True),
        ("tools/robos/tests/fixtures/uv.lock", False),  # os dados de um teste
        ("tests/fixtures/oficina/pyproject.toml", False),
        ("tools/robos/dependencias.py", False),
        ("tools/robos/package.json.md", False),
    ],
)
def test_os_manifestos_e_as_travas_pelo_nome_em_qualquer_pasta(path: str, refused: bool) -> None:
    patch = (
        f"diff --git a/{path} b/{path}\nnew file mode 100644\n--- /dev/null\n+++ b/{path}\n"
        "@@ -0,0 +1 @@\n+x\n"
    )
    expected = [f"{path}: um manifesto ou uma trava não muda pela oficina"] if refused else []
    assert review(patch) == expected


def test_mover_um_arquivo_para_fora_da_constituicao_tambem_e_recusado() -> None:
    old, new = "services/phone/src/campsverso_phone/main.py", "tools/robos/linha.py"
    patch = (
        f"diff --git a/{old} b/{new}\nsimilarity index 100%\nrename from {old}\nrename to {new}\n"
    )
    assert review(patch) == [f"{old}: a constituição não muda pela oficina"]


async def test_a_raiz_relativa_vira_absoluta(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """O sandbox passa a pasta de dados relativa: o espaço fica nela, e não aninhado."""
    monkeypatch.chdir(tmp_path)
    shop = LocalWorkshop(repo, Path("dados/oficina"), python_env=False, python=Path(sys.executable))
    space = await shop.open("office-teste", "pedido-009")
    assert space.root == (tmp_path / "dados/oficina/office-teste/pedido-009").resolve()
    assert (space.root / "README.md").exists()


def test_o_uv_do_espaco_acha_o_cache_e_os_pythons_da_maquina() -> None:
    """O setup-uv do CI põe o cache e os Pythons fora do HOME (19/nov): o `uv sync` do espaço os
    recebe, e só eles, não o resto do ambiente da máquina."""
    environ = {
        "PATH": "/opt/bin:/usr/bin",
        "UV_CACHE_DIR": "/runner/temp/setup-uv-cache",
        "UV_PYTHON_INSTALL_DIR": "/runner/temp/uv-python-dir",
        "UV_PROJECT_ENVIRONMENT": "/o/ambiente/da/maquina",
        "ANTHROPIC_API_KEY": "nunca",
    }
    env = sync_env(environ)
    assert env["PATH"] == "/opt/bin:/usr/bin"
    assert env["UV_CACHE_DIR"] == "/runner/temp/setup-uv-cache"
    assert env["UV_PYTHON_INSTALL_DIR"] == "/runner/temp/uv-python-dir"
    assert set(env) == {"PATH", "HOME", "UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR"}


def test_a_saida_dos_testes_e_dos_robos_nao_leva_o_tempo_medido() -> None:
    """O mesmo passo devolve o mesmo texto a cada vez (a fita do escritório, 20/nov): sem o tempo
    que o pytest mede."""
    assert steady("== 2 passed in 0.03s ==") == "== 2 passed =="
    assert steady("1 failed, 3 passed in 61.20s (0:01:01)") == "1 failed, 3 passed"
    assert steady("passaram: 5\nfalharam: 0") == "passaram: 5\nfalharam: 0"


async def test_a_saida_nao_traz_as_pastas_desta_maquina(repo: Path, tmp_path: Path) -> None:
    """Um traceback cita o espaço e o Python de fora dele: viram `.` e `<python>`, para a saída do
    mesmo passo ser igual noutra pasta e noutra máquina (a fita do escritório, 20/nov)."""
    space = await _workshop(repo, tmp_path).open("office-teste", "pedido-001")
    await space.write(
        "tests/test_caminhos.py",
        "import json\nfrom pathlib import Path\n\n"
        "def test_aqui():\n    raise AssertionError(str(Path.cwd()))\n\n"
        "def test_json():\n    json.loads('{')\n",
    )
    result = await space.run_tests("tests")
    assert not result.ok
    folder = str(tmp_path.resolve())
    for text in (result.text, (await space.run_robot("json.tool", ["nao-existe.json"])).text):
        assert folder[:24] not in text  # nem cortado no fim da linha do resumo do pytest
        assert sys.prefix not in text
        assert sys.base_prefix not in text
    assert "FAILED tests/test_caminhos.py::test_aqui - AssertionError: ." in result.text


def _commit(repo: Path, path: str, text: str) -> str:
    (repo / path).write_text(text)
    subprocess.run([*GIT, "-C", str(repo), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(repo), "commit", "-q", "-m", path], check=True)
    return subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()


async def test_depois_da_troca_o_espaco_vai_para_a_base_nova_com_o_trabalho(
    repo: Path, tmp_path: Path
) -> None:
    """O plano do M32, §4: a troca de versão muda o HEAD do repositório; a próxima abertura traz o
    espaço para ela, com o que o dev escreveu, e diz que a trava mudou."""
    workshop = _workshop(repo, tmp_path)
    first = await workshop.open("office-teste", "pedido-001")
    assert first.moved is None
    await first.write("tools/novo.py", "N = 1\n")
    await first.edit("tools/soma.py", "return a + b", "return b + a")
    new = _commit(repo, "uv.lock", "versao = 2\n")
    again = await workshop.open("office-teste", "pedido-001")
    assert again.moved is not None
    assert (again.moved.state, again.moved.base, again.moved.sync) == ("movida", new, True)
    assert again.base == new
    assert (again.root / "uv.lock").read_text() == "versao = 2\n"
    assert (again.root / "tools" / "novo.py").read_text() == "N = 1\n"
    assert "return b + a" in (again.root / "tools" / "soma.py").read_text()
    patch = await again.patch()
    assert "uv.lock" not in patch.text  # a entrega é só o trabalho, contra a base nova
    assert "tools/novo.py" in patch.text
    same = await workshop.open("office-teste", "pedido-001")
    assert same.moved is None  # a base não mudou de novo


async def test_num_conflito_o_espaco_fica_na_base_velha_como_estava(
    repo: Path, tmp_path: Path
) -> None:
    workshop = _workshop(repo, tmp_path)
    first = await workshop.open("office-teste", "pedido-001")
    old = first.base
    await first.edit("tools/soma.py", "return a + b", "return a + b + 0")
    await first.write("tools/novo.py", "N = 1\n")
    _commit(repo, "tools/soma.py", "def soma(a, b):\n    return sum((a, b))\n")
    again = await workshop.open("office-teste", "pedido-001")
    assert again.moved is not None
    assert (again.moved.state, again.moved.base) == ("conflito", old)
    assert again.base == old
    assert "return a + b + 0" in (again.root / "tools" / "soma.py").read_text()
    assert (again.root / "tools" / "novo.py").read_text() == "N = 1\n"
    stashes = subprocess.run(
        ["git", "-C", str(again.root), "stash", "list"], capture_output=True, text=True, check=True
    ).stdout
    assert stashes == ""  # nada esquecido no stash


def _project_branch(repo: Path, tmp_path: Path, text: str) -> str:
    """Um commit no ramo `projeto/x` do repositório de fora (`origin`); devolve a ponta."""
    outside = tmp_path / "fora"
    if not outside.exists():
        subprocess.run(["git", "clone", "-q", "--bare", str(repo), str(outside)], check=True)
        subprocess.run(
            ["git", "-C", str(repo), "remote", "add", "origin", str(outside)], check=True
        )
    work = tmp_path / "quem-empurra"
    if not work.exists():
        subprocess.run(["git", "clone", "-q", str(outside), str(work)], check=True)
        subprocess.run(["git", "-C", str(work), "checkout", "-q", "-b", "projeto/x"], check=True)
    tip = _commit(work, "requisito.md", text)
    subprocess.run(["git", "-C", str(work), "push", "-q", "origin", "projeto/x"], check=True)
    return tip


async def test_o_pedido_de_um_projeto_sai_da_ponta_do_ramo_dele(repo: Path, tmp_path: Path) -> None:
    """O M35 (ADR-0106): o espaço nasce na ponta de `projeto/x`, buscada em `origin`, e vai atrás
    dela quando o ramo anda. O repositório de quem usa a máquina não ganha ramo nenhum."""
    tip = _project_branch(repo, tmp_path, "um\n")
    shop = LocalWorkshop(
        repo,
        tmp_path / "oficina",
        python_env=False,
        python=Path(sys.executable),
        sandbox=False,
        remote="origin",
    )
    space = await shop.open("office-teste", "pedido-001", "projeto/x")
    assert space.base == tip
    assert (space.root / "requisito.md").read_text() == "um\n"
    await space.write("tools/novo.py", "N = 1\n")
    newer = _project_branch(repo, tmp_path, "dois\n")
    again = await shop.open("office-teste", "pedido-001", "projeto/x")
    assert again.moved is not None
    assert (again.moved.state, again.base) == ("movida", newer)
    assert (again.root / "tools" / "novo.py").read_text() == "N = 1\n"
    loose = await shop.open("office-teste", "pedido-002")  # o pedido solto, como antes
    assert loose.base not in (tip, newer)
    branches = subprocess.run(
        ["git", "-C", str(repo), "branch", "--list"], capture_output=True, text=True, check=True
    ).stdout
    assert branches.split() == ["*", "main"]


async def test_sem_o_ramo_do_projeto_o_espaco_nao_abre(
    repo: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("campsverso_adapters.workshop_base.FETCH_TRIES", 1)
    _project_branch(repo, tmp_path, "um\n")
    shop = LocalWorkshop(repo, tmp_path / "oficina", python_env=False, remote="origin")
    with pytest.raises(BranchUnavailableError):
        await shop.open("office-teste", "pedido-001", "projeto/outro")
    for wrong in ("main", "projeto/../main", "--upload-pack=x"):
        with pytest.raises(WorkshopError, match="não é o ramo de um projeto"):
            await shop.open("office-teste", "pedido-001", wrong)
    # Sem o repositório de fora (o demo), o ramo não muda nada: sai da versão que roda.
    space = await _workshop(repo, tmp_path).open("office-teste", "pedido-001", "projeto/outro")
    assert space.moved is None
