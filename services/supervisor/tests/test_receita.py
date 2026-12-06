"""A receita dos serviços de uma versão (ADR-0100, decisão 1): a linha de comando de cada serviço
sai da própria versão, e não do código do supervisor."""

import json
import stat
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from campsverso_supervisor import receita
from campsverso_supervisor.stack import RECIPE, ProcessStack, StackConfig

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
}


def test_a_receita_da_os_comandos_de_hoje_e_marca_a_borda() -> None:
    """Os mesmos comandos que o supervisor montava até o `64da067`, agora na versão; a borda é a
    central, o publicador e as mentes."""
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
    edge = sorted(name for name, s in found.items() if s["edge"])
    assert edge == ["codehost", "mind-gerente_escritorio", "mind-tiago_escritorio", "phone"]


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
