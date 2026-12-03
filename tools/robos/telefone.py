"""Uso: python -m tools.robos.telefone <mensagem.json> --caixa <pasta> [--palavras <arquivo>].

A mensagem tem dev, pedido, texto e, se houver uma decisão, opcoes (até 4 de 64 caracteres).
A lista externa tem uma palavra por linha.
"""

import argparse
import json
import re
import runpy
import sys
from collections.abc import Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import cast

# A revisão roda sozinha também no CI. Carregá-la do clone dispensa os SDKs dos adaptadores.
_REVIEW = (
    Path(__file__).resolve().parents[2] / "libs/adapters/src/campsverso_adapters/workshop_review.py"
)
_SECRET = cast(re.Pattern[str], runpy.run_path(str(_REVIEW))["_SECRET"])


class MessageError(ValueError):
    """Uma recusa que pode ser mostrada ao dev."""


def _message(data: object, words: Sequence[str]) -> dict[str, object]:
    if not isinstance(data, dict):
        raise MessageError("a mensagem precisa ser um objeto JSON")
    fields = cast(dict[str, object], data)
    dev, ticket, text = fields.get("dev"), fields.get("pedido"), fields.get("texto")
    if not isinstance(dev, str) or not dev.strip():
        raise MessageError("falta o dev")
    if not (type(ticket) is int or (isinstance(ticket, str) and ticket.strip())):
        raise MessageError("falta o pedido")
    if not isinstance(text, str) or not text.strip() or len(text) > 1000:
        raise MessageError("o texto deve ter de 1 a 1.000 caracteres")
    options = fields.get("opcoes", [])
    if not isinstance(options, list):
        raise MessageError("opcoes deve ser uma lista")
    items = cast(list[object], options)
    if len(items) > 4:
        raise MessageError("opcoes deve ser uma lista com até quatro itens")
    labels: list[str] = []
    for option in items:
        if not isinstance(option, str) or not option.strip() or len(option) > 64:
            raise MessageError("cada opção deve ter de 1 a 64 caracteres")
        labels.append(option)

    values = [dev, str(ticket), text, *labels]
    if any(_SECRET.search(value) for value in values):
        raise MessageError("possível segredo na mensagem")
    folded = [value.casefold() for value in values]
    if any(word in value for word in words for value in folded):
        raise MessageError("palavra da lista proibida na mensagem")
    return {"dev": dev, "pedido": ticket, "texto": text, "opcoes": labels, "mao": bool(labels)}


def _enqueue(box: Path, message: dict[str, object]) -> None:
    box.mkdir(parents=True, exist_ok=True)
    # O leitor só vê o .json completo. O link exclusivo preserva um destino já existente.
    with NamedTemporaryFile(dir=box, prefix=".", mode="w", encoding="utf-8") as pending:
        json.dump(message, pending, ensure_ascii=False)
        pending.flush()
        path = Path(pending.name)
        (box / f"{path.name[1:]}.json").hardlink_to(path)


def main(argv: Sequence[str]) -> int:
    usage = "python -m tools.robos.telefone mensagem.json --caixa PASTA [--palavras ARQUIVO]"
    parser = argparse.ArgumentParser(usage=usage, add_help=False, exit_on_error=False)
    parser.add_argument("-h", "--help", action="version", version=f"uso: {usage}")
    parser.add_argument("mensagem", type=Path)
    parser.add_argument("--caixa", type=Path, required=True)
    parser.add_argument("--palavras", type=Path)
    try:
        args = parser.parse_args(argv)
    except argparse.ArgumentError:
        print(f"uso: {usage}")
        return 2
    try:
        words: list[str] = []
        if args.palavras is not None:
            lines = args.palavras.read_text(encoding="utf-8").splitlines()
            words = [line.strip().casefold() for line in lines if line.strip()]
        data = json.loads(args.mensagem.read_text(encoding="utf-8"))
        _enqueue(args.caixa, _message(data, words))
    except MessageError as error:
        print(f"recusado: {error}")
        return 1
    except OSError, ValueError, RecursionError:
        print("erro ao ler a mensagem, consultar a lista ou gravar na caixa")
        return 1
    print("mensagem na caixa de saída")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
