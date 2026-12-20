"""A receita dos serviços de uma versão (ADR-0100, decisão 1): a linha de comando de cada serviço
sai da própria versão, e não do código do supervisor."""

import dataclasses
import json
import stat
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters.computer_image import image_tag
from campsverso_supervisor import receita
from campsverso_supervisor.stack import (
    COLIMA_PROFILE,
    RECIPE,
    Need,
    ProcessStack,
    ProcessStacks,
    StackConfig,
    check_needs,
    needs_of,
    start_colima,
)

PARAMS: dict[str, Any] = {
    "env": "config/env/local.yaml",
    "nats_url": "nats://127.0.0.1:4232",
    "world": "config/worlds/office-campsverso-04.yaml",
    "data_dir": "/vivo/dados",
    "archive_dir": "/vivo/arquivo",
    "gateway_port": 8765,
    "scale": None,
    "script": "dev",
    "budget": True,
    "codehost": True,
    "key": None,
    "phone": True,
    "journal": "/vivo/versoes/supervisor.jsonl",
    "minds": ["tiago_escritorio", "gerente_escritorio"],
    "organization_dir": "/vivo/organizacao",
}


def test_a_receita_da_os_comandos_de_hoje_e_marca_a_borda() -> None:
    """Os mesmos comandos que o supervisor montava até o `64da067`, agora na versão; a borda é a
    central, o publicador, o FOS 9000 e as mentes."""
    found = {s["name"]: s for s in receita.services(PARAMS)}
    assert list(found) == [
        "kernel",
        "perception",
        "controller",
        "helpers",
        "gateway",
        "budget",
        "codehost",
        "phone",
        "knowledge",
        "mind-tiago_escritorio",
        "mind-gerente_escritorio",
        "archiver",
    ]
    base = ["--env", "config/env/local.yaml", "--nats-url", "nats://127.0.0.1:4232"]
    world = ["--world", PARAMS["world"], "--data-dir", "/vivo/dados"]
    assert found["kernel"]["argv"] == ["-m", "campsverso_kernel.main", *base, *world]
    assert found["phone"]["argv"] == [
        "-m",
        "campsverso_phone.main",
        *base,
        *world,
        "--supervisor-journal",
        "/vivo/versoes/supervisor.jsonl",
        "--archive-dir",
        "/vivo/arquivo",
    ]
    assert found["archiver"]["argv"] == [
        "-m",
        "campsverso_archiver.main",
        *base,
        "--archive-dir",
        "/vivo/arquivo",
    ]
    folder = ["--organization-dir", "/vivo/organizacao"]  # fora dos dados do mundo (ADR-0107)
    assert found["knowledge"]["argv"] == [
        "-m",
        "campsverso_knowledge.main",
        *base,
        "--world",
        PARAMS["world"],
        *folder,
        "--archive-dir",
        "/vivo/arquivo",  # as memórias dos devs saem dele
        "--modelo",  # com as mentes no ar; a fumaça sobe sem elas, e ele só busca
    ]
    quiet = {s["name"]: s for s in receita.services({**PARAMS, "minds": []})}
    assert "--modelo" not in quiet["knowledge"]["argv"]
    assert found["gateway"]["argv"][-2:] == folder
    edge = sorted(name for name, s in found.items() if s["edge"])
    minds = ["mind-gerente_escritorio", "mind-tiago_escritorio"]
    assert edge == ["codehost", "knowledge", *minds, "phone"]
    # As mentes pausam a sessão com o SIGUSR1 da troca (o M32); os outros, não.
    pause = sorted(name for name, s in found.items() if s.get("pause"))
    assert pause == ["mind-gerente_escritorio", "mind-tiago_escritorio"]


def test_a_receita_ignora_o_que_nao_conhece_e_usa_o_padrao_do_que_falta() -> None:
    """Um supervisor mais novo manda parâmetros que a versão não conhece; um mais velho não manda
    os que ela conhece. Os dois funcionam."""
    newer = {**PARAMS, "uma_opcao_do_futuro": 42}
    assert receita.services(newer) == receita.services(PARAMS)
    older = {k: PARAMS[k] for k in ("nats_url", "world", "data_dir", "archive_dir", "gateway_port")}
    names = [s["name"] for s in receita.services(older)]
    # Sem os parâmetros, vale o padrão de cada serviço: a guarda, o publicador e a central ligados,
    # o script do dev e nenhuma mente.
    assert names == [
        "kernel",
        "perception",
        "controller",
        "helpers",
        "gateway",
        "budget",
        "codehost",
        "phone",
        "archiver",
    ]
    (controller,) = [s for s in receita.services(older) if s["name"] == "controller"]
    assert controller["argv"][-2:] == ["--controller", "dev"]
    (kernel,) = [s for s in receita.services({**PARAMS, "scale": 72.0}) if s["name"] == "kernel"]
    assert kernel["argv"][-2:] == ["--scale", "72.0"]


def _config(tmp_path: Path) -> StackConfig:
    return StackConfig(
        world="config/worlds/w.yaml",
        data=tmp_path / "dados",
        archive=tmp_path / "arquivo",
        nats_store=tmp_path / "nats",
        logs=tmp_path / "logs",
        nats_bin=tmp_path / "nats-server",
        nats_port=4232,
        gateway_port=8765,
        environ={"ANTHROPIC_API_KEY": "segredo"},
        pids=tmp_path / "pids.json",
        journal=tmp_path / "versoes" / "supervisor.jsonl",
    )


class Recorded(ProcessStack):
    spawned: dict[str, list[str]]

    async def start_nats(self) -> None:
        self.spawned = {}

    def _spawn(self, name: str, args: Sequence[str]) -> None:
        self.spawned[name] = list(args)


def _slot(tmp_path: Path, script: str) -> Path:
    """Uma worktree com a receita e um "Python" que é o script dado."""
    slot = tmp_path / "a"
    (slot / RECIPE).parent.mkdir(parents=True)
    (slot / RECIPE).write_text("# a receita da versão\n")
    python = slot / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.write_text(script)
    python.chmod(python.stat().st_mode | stat.S_IEXEC)
    return slot


def _stack(slot: Path, tmp_path: Path, *, mind: str | None = None) -> Recorded:
    return Recorded(
        slot,
        _config(tmp_path),
        None,
        data=tmp_path / "dados",
        archive=tmp_path / "arquivo",
        nats_store=tmp_path / "nats",
        nats_port=4232,
        gateway_port=8765,
        label="vivo-a",
        mind=mind,
    )


async def test_a_pilha_pede_a_receita_ao_python_da_versao(tmp_path: Path) -> None:
    """A receita de verdade, pelo Python da versão: os parâmetros vão em JSON pela entrada, sem as
    chaves do ambiente, e os comandos voltam pela saída."""
    seen = tmp_path / "visto.json"
    script = (
        f'#!/bin/sh\ntee "{seen}" | "{sys.executable}" "$@"\nenv > "{tmp_path / "ambiente.txt"}"\n'
    )
    slot = _slot(tmp_path, script)
    stack = _stack(slot, tmp_path, mind="tiago_escritorio")
    await stack.start(archiver=True)
    assert not stack.embedded_recipe
    python = str(slot.resolve() / ".venv" / "bin" / "python")
    assert stack.spawned["phone"][:3] == [python, "-m", "campsverso_phone.main"]
    assert list(stack.spawned) == [
        "kernel",
        "perception",
        "controller",
        "helpers",
        "gateway",
        "budget",
        "codehost",
        "phone",
        "mind",
        "archiver",
    ]
    asked = json.loads(seen.read_text())
    assert asked["minds"] == ["tiago_escritorio"]
    assert asked["archive_dir"] == str(tmp_path / "arquivo")
    assert stack.edge("phone")
    assert stack.edge("mind")
    assert not stack.edge("kernel")
    assert "segredo" not in (tmp_path / "ambiente.txt").read_text()


async def test_a_versao_manda_nas_opcoes_dos_servicos_dela(tmp_path: Path) -> None:
    """O caso de 6/dez ao contrário: a versão no ar diz como a central dela sobe, sem a opção que o
    supervisor conhece e ela não; e um serviço novo dela sobe sem o supervisor saber o que é."""
    answer = {
        "version": 1,
        "services": [
            {"name": "kernel", "argv": ["-m", "campsverso_kernel.main"], "edge": False},
            {"name": "phone", "argv": ["-m", "campsverso_phone.main", "--velha"], "edge": True},
            {"name": "novo", "argv": ["-m", "campsverso_novo.main"], "edge": True},
            {"name": "archiver", "argv": ["-m", "campsverso_archiver.main"], "edge": False},
        ],
    }
    slot = _slot(tmp_path, f"#!/bin/sh\ncat > /dev/null\necho '{json.dumps(answer)}'\n")
    stack = _stack(slot, tmp_path)
    await stack.start(archiver=False)
    assert list(stack.spawned) == ["kernel", "phone", "novo"]
    assert stack.spawned["phone"][1:] == ["-m", "campsverso_phone.main", "--velha"]
    assert "--archive-dir" not in stack.spawned["phone"]


async def test_uma_receita_que_falha_impede_a_subida(tmp_path: Path) -> None:
    """Uma versão com a receita quebrada não sobe: na fumaça, ela é recusada."""
    slot = _slot(tmp_path, "#!/bin/sh\necho 'ImportError: quebrou' >&2\nexit 1\n")
    stack = _stack(slot, tmp_path)
    with pytest.raises(RuntimeError, match="a receita da versão falhou: ImportError: quebrou"):
        await stack.start(archiver=False)


async def test_a_versao_sem_receita_usa_a_do_supervisor(tmp_path: Path) -> None:
    """As versões de antes da ADR-0100 não têm a receita: vale a do supervisor, como antes."""
    slot = tmp_path / "velha"
    slot.mkdir()
    stack = _stack(slot, tmp_path)
    await stack.start(archiver=False)
    assert stack.embedded_recipe
    assert "phone" in stack.spawned
    assert "archiver" not in stack.spawned


def test_a_receita_diz_do_que_o_mundo_04_precisa() -> None:
    """ADR-0100, decisão 3: o motor do Docker (o mundo pede o computador), a chave de cada mente
    pelo modelo dela, as das mãos e do revisor como leves, a chave do App e o token do bot."""
    params = {**PARAMS, "world": "config/worlds/office-campsverso-04.yaml", "key": "/vivo/app.pem"}
    params["minds"] = ["tiago_escritorio", "kenji_escritorio", "gerente_escritorio"]
    found = {n["name"]: n for n in receita.needs(params)}
    assert found["docker"]["kind"] == "docker"
    assert found["docker"]["image"] == "campsverso-computador:atual"
    assert found["docker"]["expected"] == image_tag(Path())  # as fontes da versão (o M32)
    assert not found["ANTHROPIC_API_KEY"]["light"]  # a mente do Tiago e a do gerente
    assert not found["OPENROUTER_API_KEY"]["light"]  # a mente do Kenji
    assert found["OPENAI_API_KEY"]["light"]  # as mãos do Codex: o dev usa outro sistema
    assert found["GEMINI_API_KEY"]["light"]
    assert found["app"] == {
        "name": "app",
        "kind": "file",
        "why": "o publicador",
        "light": False,
        "path": "/vivo/app.pem",
    }
    assert found["TELEGRAM_BOT_TOKEN"]["light"]
    quiet: dict[str, Any] = {**params, "minds": [], "codehost": False, "phone": False}
    assert [n["name"] for n in receita.needs(quiet)] == ["docker"]


class Commands:
    """Os comandos de fora, falsos: o código de saída de cada um pelo começo dele."""

    def __init__(self, codes: dict[str, int], out: str = "") -> None:
        self.codes, self.out, self.ran = codes, out, list[list[str]]()

    async def __call__(self, argv: Sequence[str], timeout: float) -> tuple[int, str]:
        self.ran.append(list(argv))
        line = " ".join(argv)
        code = next((c for start, c in self.codes.items() if line.startswith(start)), 0)
        return code, self.out


async def test_a_conferencia_olha_o_ambiente_o_arquivo_e_o_motor_sem_ler_valor(
    tmp_path: Path,
) -> None:
    key = tmp_path / "app.pem"
    needs = [
        Need("docker", "docker", "o computador dos devs", image="img:atual"),
        Need("ANTHROPIC_API_KEY", "env", "a mente tiago_escritorio"),
        Need("OPENAI_API_KEY", "env", "as mãos codex", light=True),
        Need("app", "file", "o publicador", path=str(key)),
    ]
    environ = {"ANTHROPIC_API_KEY": "segredo", "OPENAI_API_KEY": ""}
    stopped = Commands({"docker info": 1})
    found = await check_needs(needs, environ, stopped)
    assert [(m.name, m.light, m.engine) for m in found] == [
        ("docker", False, True),
        ("OPENAI_API_KEY", True, False),
        ("app", False, False),
    ]
    assert all("segredo" not in m.text + m.back for m in found)
    assert found[1].text == "Falta a chave OPENAI_API_KEY no .env, para as mãos codex."
    assert stopped.ran == [["docker", "info", "--format", "{{.ServerVersion}}"]]  # sem a imagem
    key.write_text("x")
    no_image = Commands({"docker image inspect": 1})
    found = await check_needs(needs[:1] + needs[3:], environ, no_image)
    assert [m.name for m in found] == ["imagem"]
    assert "img:atual" in found[0].text


class Images:
    """O `docker image inspect` falso: o Id de cada imagem que existe."""

    def __init__(self, ids: dict[str, str]) -> None:
        self.ids = ids

    async def __call__(self, argv: Sequence[str], timeout: float) -> tuple[int, str]:
        if argv[1:3] != ["image", "inspect"]:
            return 0, "27.0"
        found = self.ids.get(argv[-1])
        return (1, "") if found is None else (0, found + "\n")


async def test_a_imagem_do_computador_tem_de_ser_a_das_travas_da_versao() -> None:
    """O plano do M32, §7: em 12/dez, o uv.lock mudou sem a receita mudar, a :atual ficou com o
    cache offline velho, e a `.venv` da Lívia não subiu. A conferência compara a :atual com a
    imagem das fontes da versão."""
    need = Need("docker", "docker", "o computador dos devs", image="img:atual", expected="img:abc")
    assert (
        await check_needs([need], {}, Images({"img:atual": "sha256:1", "img:abc": "sha256:1"}))
        == []
    )
    old = await check_needs([need], {}, Images({"img:atual": "sha256:0", "img:abc": "sha256:1"}))
    assert [m.name for m in old] == ["imagem"]
    assert "img:abc" in old[0].text
    missing = await check_needs([need], {}, Images({"img:atual": "sha256:0"}))
    assert [m.name for m in missing] == ["imagem"]
    before = Need("docker", "docker", "o computador dos devs", image="img:atual")  # sem a fonte
    assert await check_needs([before], {}, Images({"img:atual": "sha256:0"})) == []


async def test_o_colima_liga_so_no_mac_e_so_com_o_perfil_do_escritorio() -> None:
    profile = Commands({}, out=f'{{"name": "{COLIMA_PROFILE}", "status": "Stopped"}}\n')
    assert await start_colima(profile, platform="darwin")
    assert profile.ran[-1] == ["colima", "start", "--profile", COLIMA_PROFILE]
    assert not await start_colima(profile, platform="linux")
    other = Commands({}, out='{"name": "default", "status": "Stopped"}\n')
    assert not await start_colima(other, platform="darwin")
    assert other.ran == [["colima", "list", "--json"]]
    failing = Commands({"colima start": 1}, out=profile.out)
    assert not await start_colima(failing, platform="darwin")


def test_a_lista_da_receita_e_o_erro_dela() -> None:
    answer = {"needs": [{"name": "app", "kind": "file", "why": "o publicador", "path": "/k"}]}
    assert needs_of(answer) == [Need("app", "file", "o publicador", path="/k")]
    assert needs_of({}) == []
    with pytest.raises(RuntimeError, match="KeyError"):
        needs_of({"needs_error": "KeyError: 'world'"})


def test_o_gateway_com_o_login_e_a_rede_de_casa() -> None:
    """O M33 (ADR-0104): a receita põe o `--login` e o `--rede` no gateway, e uma versão sem eles
    nos parâmetros (um supervisor mais velho) sobe o gateway como antes."""

    def gateway(params: dict[str, Any]) -> list[str]:
        params = {k: v for k, v in params.items() if k != "organization_dir"}
        return next(s["argv"] for s in receita.services(params) if s["name"] == "gateway")

    assert "--login" not in gateway(PARAMS)
    assert gateway({**PARAMS, "login": True})[-1] == "--login"
    assert gateway({**PARAMS, "login": True, "lan": True})[-2:] == ["--login", "--rede"]


def test_com_o_login_a_versao_precisa_da_chave_da_sessao_e_das_pessoas() -> None:
    quiet: dict[str, Any] = {**PARAMS, "minds": [], "codehost": False, "phone": False}
    found = {n["name"]: n for n in receita.needs({**quiet, "login": True, "lan": True})}
    assert found["GATEWAY_SESSION_KEY"]["fix"] == "make secrets"
    assert not found["GATEWAY_SESSION_KEY"]["light"]  # sem ela, o gateway não sobe
    assert found["pessoas"]["path"].endswith("privado/pessoas.json")
    assert found["certificado"]["path"].endswith("privado/certificado/gateway.crt")
    assert found["certificado"]["fix"] == "make certificado"
    assert "pessoas" not in {n["name"] for n in receita.needs(quiet)}


async def test_a_falta_das_pessoas_diz_o_conserto(tmp_path: Path) -> None:
    needs = [
        Need("GATEWAY_SESSION_KEY", "env", "a sessão de quem entra", fix="make secrets"),
        Need(
            "pessoas",
            "file",
            "a entrada com a senha",
            path=str(tmp_path / "p.json"),
            fix="make pessoa QUEM=<login> PAPEL=owner",
        ),
    ]
    found = await check_needs(needs, {}, Commands({}))
    assert (
        found[0].text
        == "Falta a chave GATEWAY_SESSION_KEY no .env, para a sessão de quem entra (make secrets)."
    )
    assert found[1].text.endswith(
        "para a entrada com a senha (make pessoa QUEM=<login> PAPEL=owner)."
    )
    assert "App" not in found[1].text


def test_a_rede_de_casa_so_na_pilha_viva(tmp_path: Path) -> None:
    """A porta da rede de casa é fixa: a fumaça, ao lado da pilha viva, sobe só com o login."""
    config = dataclasses.replace(_config(tmp_path), login=True, lan=True)
    live = ProcessStack(
        tmp_path, config, None, data=tmp_path, archive=tmp_path, nats_store=tmp_path,
        nats_port=4232, gateway_port=8765, label="vivo-a", lan=True,
    )  # fmt: skip
    smoke = ProcessStacks(tmp_path, config)._stack(  # pyright: ignore[reportPrivateUsage]
        tmp_path, None, tmp_path, tmp_path, "fumaca"
    )
    assert (live.params()["login"], live.params()["lan"]) == (True, True)
    assert (smoke.params()["login"], smoke.params()["lan"]) == (True, False)
    off = ProcessStack(
        tmp_path, _config(tmp_path), None, data=tmp_path, archive=tmp_path, nats_store=tmp_path,
        nats_port=4232, gateway_port=8765, label="vivo-a", lan=True,
    )  # fmt: skip
    assert (off.params()["login"], off.params()["lan"]) == (False, False)
