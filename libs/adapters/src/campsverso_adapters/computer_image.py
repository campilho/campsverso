"""A etiqueta da imagem do computador do dev (ADR-0096; o plano do M32, §7).

A etiqueta é o nome da imagem e 12 dígitos de um sha256 das fontes dela: a receita, os downloads e
as duas travas. Até 13/dez era só o da receita, e em 12/dez o `uv.lock` mudou sem a receita mudar:
a imagem ficou com o cache offline velho, e a `.venv` da Lívia não subiu. O gerador da imagem
(`tools/computador/imagem.py`) a usa para construir, e o supervisor, para conferir antes de trocar
de versão que a imagem da versão nova existe. Só a biblioteca padrão.
"""

import hashlib
from pathlib import Path

IMAGE = "campsverso-computador"
# As fontes da imagem, na ordem do hash: mudou uma, a imagem é outra.
SOURCES = (
    "tools/computador/receita.yaml",
    "tools/computador/downloads.yaml",
    "uv.lock",
    "pnpm-lock.yaml",
)


def image_tag(root: Path) -> str:
    """`campsverso-computador:<12 dígitos>`, das fontes em `root`. Falta uma fonte: OSError."""
    digest = hashlib.sha256()
    for name in SOURCES:
        one = hashlib.sha256((root / name).read_bytes()).hexdigest()
        digest.update(f"{name} {one}\n".encode())
    return f"{IMAGE}:{digest.hexdigest()[:12]}"
