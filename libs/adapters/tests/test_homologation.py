"""O computador da homologação (o M35, ADR-0106): a entrada que tira os cookies e o que volta de um
passo que falhou. O contêiner de verdade é do `make ensaio-homologacao`, fora do CI."""

import asyncio
import contextlib
import re
import socket
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from campsverso_adapters.computer_image import LOCKS, lock_digest
from campsverso_adapters.homologation_docker import (
    REPORT_MAX,
    DockerHomologation,
    Failed,
    HomologationSettings,
    HomologationUnavailableError,
    Passed,
    readable,
)
from campsverso_adapters.homologation_gate import REQUEST_DROP, clean, serve


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def test_o_cabecalho_sai_sem_o_cookie_e_com_uma_conexao_por_pedido() -> None:
    head = (
        b"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:8767\r\nCOOKIE: campsverso=segredo;\r\n  mais=1\r\n"
        b"Connection: keep-alive\r\nAuthorization: Bearer x\r\nAccept: */*\r\n\r\n"
    )
    assert clean(head, REQUEST_DROP, close=True) == (
        b"GET /ws HTTP/1.1\r\nHost: 127.0.0.1:8767\r\nAccept: */*\r\nConnection: close\r\n\r\n"
    )
    upgrade = b"GET /ws HTTP/1.1\r\nConnection: Upgrade\r\nUpgrade: websocket\r\nCookie: a\r\n\r\n"
    assert clean(upgrade, REQUEST_DROP, close=True) == (
        b"GET /ws HTTP/1.1\r\nConnection: Upgrade\r\nUpgrade: websocket\r\n\r\n"
    )


@dataclass
class Branch:
    """O gateway do ramo, que tenta ler e gravar um cookie."""

    port: int
    heard: list[bytes] = field(default_factory=list[bytes])


@pytest.fixture
async def branch() -> AsyncIterator[tuple[int, Branch]]:
    found = Branch(_free_port())

    async def answer(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        found.heard.append(await reader.readuntil(b"\r\n\r\n"))
        found.heard.append(await reader.readexactly(4))
        writer.write(b"HTTP/1.1 200 OK\r\nSet-Cookie: campsverso=troca\r\nX: 1\r\n\r\nfim")
        await writer.drain()
        writer.close()

    server = await asyncio.start_server(answer, "127.0.0.1", found.port)
    listen = _free_port()
    gate = asyncio.create_task(serve(listen, "127.0.0.1", found.port, "127.0.0.1"))
    yield listen, found
    gate.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await gate
    server.close()


async def test_nenhum_cookie_passa_pela_entrada_em_nenhum_sentido(
    branch: tuple[int, Branch],
) -> None:
    port, found = branch
    async with asyncio.timeout(10):
        while True:
            try:
                reader, writer = await asyncio.open_connection("127.0.0.1", port)
                break
            except OSError:
                await asyncio.sleep(0.02)
        writer.write(b"POST / HTTP/1.1\r\nCookie: campsverso=segredo\r\nContent-Length: 4\r\n\r\n")
        writer.write(b"oi!!")
        answer = await reader.read()
        writer.close()
    assert found.heard == [
        b"POST / HTTP/1.1\r\nContent-Length: 4\r\nConnection: close\r\n\r\n",
        b"oi!!",
    ]
    assert answer == b"HTTP/1.1 200 OK\r\nX: 1\r\n\r\nfim"


def test_o_relato_comeca_na_primeira_falha_dos_testes_sem_as_cores() -> None:
    output = (
        "Running 10 tests\n  ✓ 1 entra\n\x1b[31m  1) [escritorio] a ficha\x1b[39m\n\n"
        "    Error: falta o botão\n" + "x" * 2000
    )
    said = readable(output)
    assert said.startswith("1) [escritorio] a ficha\nError: falta o botão\n")
    assert len(said) <= REPORT_MAX
    assert readable("linha\n" * 500 + "o erro no fim").endswith("o erro no fim")


class Rehearsed(DockerHomologation):
    """A homologação sem o Docker: anota o que entraria no contêiner e os passos, na ordem."""

    def __init__(
        self, settings: HomologationSettings, *, gabarito_passes: bool, tip: tuple[str, ...] = ()
    ) -> None:
        super().__init__(settings)
        self.tip = tip  # o que está na ponta do ramo
        self.worlds: list[str] = []
        self.gabarito_passes = gabarito_passes
        self.done: list[str] = []
        self.entered: list[bytes] = []

    async def _git(self, *args: str) -> bytes:
        return args[-1].encode() if args[0] == "ls-tree" and args[-1] in self.tip else b""

    async def _check_image(self, head: str) -> None: ...

    async def _create(self, head: str) -> None: ...

    async def _docker(self, *args: str, stdin: bytes | None = None, timeout: float = 120.0) -> str:
        if stdin is not None:
            self.entered.append(stdin)
        return ""

    async def _step(self, script: str, seconds: float) -> tuple[bool, str]:
        found = re.search(r"CAMPSVERSO_E2E_SO=(\w+)", script)
        step = "roteiro" if "gabarito.py" in script else found.group(1) if found else "preparo"
        self.done.append(step)
        if world := re.search(r"CAMPSVERSO_E2E_MUNDO=(\S+)", script):
            self.worlds.append(world.group(1))
        return step not in ("gabarito", "roteiro") or self.gabarito_passes, "  1) falta a aba"

    async def _open(self, world: str) -> None:
        self.done.append("mundo")
        self.worlds.append(world)

    async def _smoke(self) -> Failed | None:
        return None

    async def _photo(self, head: str) -> Path | None:
        return None

    async def remove(self) -> None:
        self.done.append("tira")


async def test_o_gabarito_so_entra_na_ponta_final_e_depois_dos_outros_testes(
    tmp_path: Path,
) -> None:
    folder = tmp_path / "ficha"
    folder.mkdir()
    (folder / "gabarito.spec.ts").write_text("o gabarito")
    settings = HomologationSettings(image="x", repo=tmp_path, photos=tmp_path, gabaritos=tmp_path)
    early = Rehearsed(settings, gabarito_passes=False)
    assert isinstance(await early.homologate("projeto/ficha", "a" * 40), Passed)
    assert (early.done, early.entered) == (["preparo", "escritorio", "mundo"], [])

    final = Rehearsed(settings, gabarito_passes=False)
    found = await final.homologate("projeto/ficha", "a" * 40, final=True)
    assert isinstance(found, Failed)
    assert found.step == "o gabarito do projeto"
    assert "falta a aba" in found.report
    assert final.done == ["preparo", "escritorio", "gabarito", "tira"]
    assert final.entered == [b"o gabarito"]

    other = Rehearsed(settings, gabarito_passes=False)  # um projeto sem gabarito passa sem ele
    assert isinstance(await other.homologate("projeto/outro", "a" * 40, final=True), Passed)


def test_a_marca_do_gabarito_muda_com_o_conteudo(tmp_path: Path) -> None:
    settings = HomologationSettings(image="x", repo=tmp_path, photos=tmp_path, gabaritos=tmp_path)
    box = DockerHomologation(settings)
    assert box.gabarito_stamp("projeto/ficha") == ""
    (tmp_path / "ficha").mkdir()
    (tmp_path / "ficha" / "gabarito.py").write_text("um")
    first = box.gabarito_stamp("projeto/ficha")
    assert first == box.gabarito_stamp("projeto/ficha") != ""
    (tmp_path / "ficha" / "gabarito.py").write_text("dois")
    assert box.gabarito_stamp("projeto/ficha") != first


DEMO = "office-campsverso-demo"
NOVO = "office-novo-demo"
NOVO_FILES = (f"config/worlds/{NOVO}.yaml", "apps/ui/e2e/novo.spec.ts")


async def test_o_projeto_sobe_no_mundo_dele_quando_ele_entra_no_ramo(tmp_path: Path) -> None:
    """ADR-0109: o plano diz o mundo e os testes. Os primeiros pedidos chegam antes deles."""
    folder = tmp_path / "novo"
    folder.mkdir()
    (folder / "gabarito.spec.ts").write_text("na tela")
    (folder / "gabarito.py").write_text("o roteiro")
    settings = HomologationSettings(image="x", repo=tmp_path, photos=tmp_path, gabaritos=tmp_path)

    early = Rehearsed(settings, gabarito_passes=True)
    assert isinstance(
        await early.homologate("projeto/novo", "a" * 40, world=NOVO, tests="novo"), Passed
    )
    assert (early.done, early.worlds) == (["preparo", "escritorio", "mundo"], [DEMO])

    final = Rehearsed(settings, gabarito_passes=True, tip=NOVO_FILES)
    found = await final.homologate("projeto/novo", "a" * 40, final=True, world=NOVO, tests="novo")
    assert isinstance(found, Passed)
    # Os testes do escritório rodam sempre, antes dos do projeto.
    assert final.done == ["preparo", "escritorio", "novo", "gabarito", "roteiro", "mundo"]
    assert final.entered == [b"na tela", b"o roteiro"]
    assert final.worlds == [NOVO, NOVO, NOVO]

    again = Rehearsed(settings, gabarito_passes=True, tip=NOVO_FILES)
    await again.reopen("projeto/novo", "a" * 40, world=NOVO)
    assert (again.done, again.worlds) == (["preparo", "mundo"], [NOVO])


@pytest.mark.parametrize(
    ("tip", "step"),
    [((), "o mundo do projeto"), (NOVO_FILES[:1], "os testes do projeto")],
)
async def test_na_ponta_final_o_mundo_e_os_testes_do_plano_tem_de_existir(
    tmp_path: Path, tip: tuple[str, ...], step: str
) -> None:
    settings = HomologationSettings(image="x", repo=tmp_path, photos=tmp_path)
    box = Rehearsed(settings, gabarito_passes=True, tip=tip)
    found = await box.homologate("projeto/novo", "a" * 40, final=True, world=NOVO, tests="novo")
    assert isinstance(found, Failed)
    assert found.step == step
    assert box.done == ["tira"]  # nem chega a subir o contêiner


@pytest.mark.parametrize("wrong", [{"world": "../x"}, {"world": "a; rm"}, {"tests": "a b"}])
async def test_um_nome_estranho_nao_chega_ao_conteiner(
    tmp_path: Path, wrong: dict[str, str]
) -> None:
    settings = HomologationSettings(image="x", repo=tmp_path, photos=tmp_path)
    box = Rehearsed(settings, gabarito_passes=True)
    with pytest.raises(HomologationUnavailableError, match="não é o nome"):
        await box.homologate("projeto/novo", "a" * 40, **wrong)  # pyright: ignore[reportArgumentType]
    assert box.done == ["tira"]


class Locked(DockerHomologation):
    """Só a conferência da imagem, com as travas do ramo e as da imagem."""

    def __init__(self, settings: HomologationSettings, uv_lock: bytes) -> None:
        super().__init__(settings)
        self.uv_lock = uv_lock

    async def check(self) -> None:
        await self._check_image("a" * 40)

    async def _git(self, *args: str) -> bytes:
        return (
            self.uv_lock if args[-1].endswith(":uv.lock") else Path("pnpm-lock.yaml").read_bytes()
        )

    async def _docker(self, *args: str, stdin: bytes | None = None, timeout: float = 120.0) -> str:
        found = [f"{lock_digest(name, Path(name).read_bytes())}  {name}" for name in LOCKS]
        return "\n".join([*found, "/opt/campsverso/tools/bin/chrome-headless-shell"])


async def test_um_cartucho_novo_no_ramo_serve_na_imagem_que_ja_existe(tmp_path: Path) -> None:
    """O ensaio do encaixe (ADR-0109): o pacote é do repositório, e os de fora são os mesmos."""
    package = '\n[[package]]\nname = "{}"\nversion = "1"\nsource = {{ {} }}\n'
    lock = Path("uv.lock").read_text(encoding="utf-8")
    ours = package.format("campsverso-novo", 'editable = "cartridges/novo/sim"')
    outside = package.format("de-fora", 'registry = "https://pypi.org/simple"')
    settings = HomologationSettings(image="x", repo=tmp_path, photos=tmp_path)
    await Locked(settings, (lock + ours).encode()).check()
    with pytest.raises(HomologationUnavailableError, match=r"de outro uv\.lock"):
        await Locked(settings, (lock + outside).encode()).check()
