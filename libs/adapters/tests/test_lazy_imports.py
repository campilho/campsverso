"""O pacote dos adaptadores importa cada nome só quando alguém o pede (PEP 562)."""

import ast
import subprocess
import sys
from importlib import import_module
from pathlib import Path

import pytest

import campsverso_adapters

# Os programas que não chamam modelos. O codehost, o FOS 9000 e os controladores chamam.
WITHOUT_MODELS = (
    "campsverso_kernel.main",
    "campsverso_perception.main",
    "campsverso_archiver.main",
    "campsverso_budget.main",
    "campsverso_phone.main",
    "campsverso_gateway.main",
    "campsverso_supervisor.main",
)


def _typed_imports() -> dict[str, str]:
    """De que módulo o pyright lê cada nome: os imports dentro do `if TYPE_CHECKING`."""
    tree = ast.parse(Path(campsverso_adapters.__file__).read_text(encoding="utf-8"))
    return {
        alias.name: node.module
        for block in tree.body
        if isinstance(block, ast.If)
        for node in block.body
        if isinstance(node, ast.ImportFrom) and node.module
        for alias in node.names
    }


@pytest.mark.parametrize("program", WITHOUT_MODELS)
def test_o_programa_abre_sem_o_sdk_da_anthropic(program: str) -> None:
    code = f"import sys, {program}; print('anthropic' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, timeout=60, check=False
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "False"


@pytest.mark.parametrize("name", campsverso_adapters.__all__)
def test_todo_nome_do_pacote_abre_e_e_o_mesmo_que_o_pyright_ve(name: str) -> None:
    module = import_module(_typed_imports()[name])
    assert getattr(campsverso_adapters, name) is getattr(module, name)


def test_os_imports_dos_tipos_e_o_all_tem_os_mesmos_nomes() -> None:
    assert set(_typed_imports()) == set(campsverso_adapters.__all__)


def test_um_nome_que_nao_existe_da_o_erro_de_sempre() -> None:
    name = "NaoExiste"
    with pytest.raises(AttributeError, match=name):
        getattr(campsverso_adapters, name)
