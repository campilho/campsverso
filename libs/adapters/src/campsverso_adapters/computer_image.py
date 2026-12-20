"""A etiqueta da imagem do computador do dev (ADR-0096; o plano do M32, §7).

A etiqueta é o nome da imagem e 12 dígitos de um sha256 das fontes dela: a receita, os downloads e
as duas travas. Até 13/dez era só o da receita, e em 12/dez o `uv.lock` mudou sem a receita mudar:
a imagem ficou com o cache offline velho, e a `.venv` da Lívia não subiu. O gerador da imagem
(`tools/computador/imagem.py`) a usa para construir, e o supervisor, para conferir antes de trocar
de versão que a imagem da versão nova existe. Só a biblioteca padrão.

**Das travas, só o que vem de fora** (o ensaio do encaixe do M38, ADR-0109): a imagem guarda os
pacotes da internet, e um pacote do próprio repositório, como um cartucho novo, muda a trava sem
mudar nada disso. Com o hash do arquivo inteiro, a homologação de um projeto que traz um cartucho
ficava à espera de uma imagem que só existiria depois da promoção dele.
"""

import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import Any, cast

IMAGE = "campsverso-computador"
UV_LOCK, PNPM_LOCK = "uv.lock", "pnpm-lock.yaml"
LOCKS = (UV_LOCK, PNPM_LOCK)
# As fontes da imagem, na ordem do hash: mudou uma, a imagem é outra.
SOURCES = (
    "tools/computador/receita.yaml",
    "tools/computador/downloads.yaml",
    *LOCKS,
)
# Um pacote do próprio repositório, no uv.lock: a origem é uma pasta, e não a internet.
_OURS = ("editable", "virtual", "directory")
# Os pacotes de cada documento do pnpm-lock.yaml: da linha `packages:` até a próxima chave da raiz.
_PNPM_PACKAGES = re.compile(r"^packages:\n(.*?)(?=^\S|\Z)", re.MULTILINE | re.DOTALL)


def lock_digest(name: str, content: bytes) -> str:
    """O sha256 do que a trava pede de fora: os pacotes, com a versão e os hashes dos arquivos."""
    text = content.decode("utf-8")
    if name == PNPM_LOCK:
        outside = "\n".join(_PNPM_PACKAGES.findall(text))
        if not outside:
            raise ValueError(f"{name}: sem a lista dos pacotes")
        return hashlib.sha256(outside.encode()).hexdigest()
    packages = cast(list[dict[str, Any]], tomllib.loads(text)["package"])
    found = [
        {key: package.get(key) for key in ("name", "version", "source", "sdist", "wheels")}
        for package in packages
        if not any(kind in package["source"] for kind in _OURS)
    ]
    return hashlib.sha256(json.dumps(found, sort_keys=True).encode()).hexdigest()


def image_tag(root: Path) -> str:
    """`campsverso-computador:<12 dígitos>`, das fontes em `root`. Falta uma fonte: OSError."""
    digest = hashlib.sha256()
    for name in SOURCES:
        content = (root / name).read_bytes()
        one = lock_digest(name, content) if name in LOCKS else hashlib.sha256(content).hexdigest()
        digest.update(f"{name} {one}\n".encode())
    return f"{IMAGE}:{digest.hexdigest()[:12]}"
