"""Telefone: confere a mensagem do dev ao usuário e a põe na caixa de saída (o plano do M28, §7).

Uso: python -m tools.robos.telefone <mensagem.json> --caixa <pasta> [--palavras <arquivo>]

A mensagem é um JSON com `dev`, `pedido`, `texto` e, opcionais, até 4 `opcoes`. O robô confere o
tamanho, os segredos (o padrão da revisão da oficina) e as palavras da lista, e grava a mensagem
aprovada na caixa, um arquivo por mensagem, sem sobrescrever; com opções, ela vai com `mao: true`.
Sem rede e sem modelo: a linha que lê a caixa vem no M29. Devolve até 5 linhas, como o testador.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

MAX_TEXT = 1000
MAX_OPTIONS = 4
MAX_OPTION = 60
_REPO_ROOT = Path(__file__).resolve().parents[2]
_REVIEW = _REPO_ROOT / "libs/adapters/src/campsverso_adapters/workshop_review.py"
_SAFE = re.compile(r"[^a-z0-9_-]+")


def _secret_pattern() -> re.Pattern[str]:
    """O `_SECRET` da revisão da oficina, lido do arquivo dela: um padrão só, sem cópia.

    O arquivo é só da biblioteca padrão; carregá-lo pelo caminho não puxa os adaptadores inteiros.
    """
    spec = importlib.util.spec_from_file_location("_workshop_review", _REVIEW)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"não achei a revisão da oficina em {_REVIEW}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pattern: re.Pattern[str] = module._SECRET  # o padrão da revisão, o mesmo objeto
    return pattern


SECRET = _secret_pattern()


class MessageError(ValueError):
    """A mensagem não é um JSON no formato do telefone."""


def parse(raw: str) -> dict[str, Any]:
    """Lê a mensagem e confere a forma: dev, pedido e texto obrigatórios; opções, uma lista."""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as error:
        raise MessageError(f"a mensagem não é um JSON: {error.msg}") from error
    if not isinstance(data, dict):
        raise MessageError("a mensagem não é um objeto JSON")
    message: dict[str, Any] = dict(data)
    dev, pedido, texto = message.get("dev"), message.get("pedido"), message.get("texto")
    if not isinstance(dev, str) or not dev.strip():
        raise MessageError("falta o dev")
    if isinstance(pedido, bool) or not isinstance(pedido, (int, str)) or str(pedido) == "":
        raise MessageError("falta o pedido")
    if not isinstance(texto, str) or not texto.strip():
        raise MessageError("falta o texto")
    opcoes = message.get("opcoes", [])
    if not isinstance(opcoes, list) or not all(isinstance(o, str) for o in opcoes):
        raise MessageError("as opções são uma lista de textos")
    return {"dev": dev, "pedido": pedido, "texto": texto, "opcoes": list(opcoes)}


def check(message: dict[str, Any], words: Sequence[str] = ()) -> list[str]:
    """Os motivos para barrar a mensagem; vazio se ela passa. Nunca cita a palavra achada."""
    texto: str = message["texto"]
    opcoes: list[str] = message["opcoes"]
    reasons: list[str] = []
    if len(texto) > MAX_TEXT:
        reasons.append(f"o texto tem {len(texto)} caracteres (o teto é {MAX_TEXT})")
    if len(opcoes) > MAX_OPTIONS:
        reasons.append(f"são {len(opcoes)} opções (o teto é {MAX_OPTIONS})")
    long_options = [i + 1 for i, o in enumerate(opcoes) if len(o) > MAX_OPTION or not o.strip()]
    if long_options:
        which = ", ".join(str(i) for i in long_options)
        reasons.append(f"opção vazia ou longa (o teto é {MAX_OPTION} caracteres): {which}")
    parts = [texto, *opcoes]
    if any(SECRET.search(part) for part in parts):
        reasons.append("a mensagem parece trazer uma chave ou um segredo")
    haystack = "\n".join(parts).lower()
    if any(word in haystack for word in words):
        reasons.append("a mensagem tem uma palavra da lista proibida")
    return reasons


def read_words(path: Path, repo_root: Path | None = None) -> list[str]:
    """A lista de palavras, uma por linha, em minúsculas. O arquivo fica fora do clone."""
    resolved = path.resolve()
    if resolved.is_relative_to((repo_root or _REPO_ROOT).resolve()):
        raise MessageError("a lista de palavras fica fora do clone")
    lines = resolved.read_text(encoding="utf-8").splitlines()
    return [w for w in (line.strip().lower() for line in lines) if w and not w.startswith("#")]


def deliver(message: dict[str, Any], outbox: Path) -> Path:
    """Grava a mensagem na caixa, um arquivo novo por mensagem; nunca sobrescreve."""
    outbox.mkdir(parents=True, exist_ok=True)
    record = {**message, "mao": bool(message["opcoes"])}
    dev = _SAFE.sub("-", str(message["dev"]).lower())
    stem = f"{dev}-pedido-{_SAFE.sub('-', str(message['pedido']).lower())}"
    body = json.dumps(record, ensure_ascii=False, indent=2) + "\n"
    n = 1
    while True:
        target = outbox / f"{stem}-{n:03d}.json"
        try:
            with target.open("x", encoding="utf-8") as out:
                out.write(body)
        except FileExistsError:
            n += 1
            continue
        return target


def _arg(argv: list[str], flag: str) -> str | None:
    if flag not in argv:
        return None
    i = argv.index(flag)
    if i + 1 >= len(argv):
        raise MessageError(f"falta o valor de {flag}")
    value = argv[i + 1]
    del argv[i : i + 2]
    return value


def main(argv: Sequence[str]) -> int:
    args = list(argv)
    try:
        outbox = _arg(args, "--caixa")
        words_file = _arg(args, "--palavras")
        if outbox is None or len(args) != 1:
            print(
                "uso: python -m tools.robos.telefone <mensagem.json> --caixa <pasta>"
                " [--palavras <arquivo>]"
            )
            return 2
        words = read_words(Path(words_file)) if words_file else []
        message = parse(Path(args[0]).read_text(encoding="utf-8"))
    except (MessageError, OSError) as error:
        print(f"recusado: {error}")
        return 2
    reasons = check(message, words)
    if reasons:
        print("barrada: a mensagem não foi para a caixa")
        for reason in reasons[:4]:
            print(f"- {reason}")
        return 1
    target = deliver(message, Path(outbox))
    lines = [
        "aprovada: a mensagem está na caixa de saída",
        f"arquivo: {target.name}",
        f"mão levantada: {'sim' if message['opcoes'] else 'não'}",
    ]
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
