"""Telefone: confere uma mensagem do dev ao usuário e a põe na caixa de saída.

Uso: python -m tools.robos.telefone <mensagem.json> --caixa <pasta> [--palavras <arquivo>]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

from campsverso_adapters import workshop_review

MAX_TEXT_LENGTH = 1000
MAX_OPTIONS = 4
MAX_OPTION_LENGTH = 80
MAX_OUTPUT_LINES = 5

_SECRET_PATTERN: re.Pattern[str] = workshop_review._SECRET


@dataclass(frozen=True)
class Message:
    dev: str
    pedido: str | int
    texto: str
    opcoes: tuple[str, ...] = ()

    @property
    def mao(self) -> bool:
        return bool(self.opcoes)

    def to_dict(self) -> dict[str, object]:
        return {
            "dev": self.dev,
            "pedido": self.pedido,
            "texto": self.texto,
            "opcoes": list(self.opcoes),
            "mao": self.mao,
        }


def load_words(path: Path) -> list[str]:
    """Lê a lista de palavras proibidas (uma por linha); pode ficar fora do clone."""
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _collect_texts(raw: Mapping[object, object]) -> list[str]:
    texts: list[str] = []
    for key in ("dev", "pedido", "texto"):
        value = raw.get(key)
        if isinstance(value, str):
            texts.append(value)
    options = raw.get("opcoes")
    if isinstance(options, list):
        for item in options:
            if isinstance(item, str):
                texts.append(item)
    return texts


def check_message(
    raw: object,
    forbidden: Sequence[str] = (),
) -> tuple[Message | None, list[str]]:
    """Confere formato, limites, segredos e palavras proibidas.

    Nunca inclui a palavra proibida encontrada nos motivos devolvidos.
    """
    if not isinstance(raw, Mapping):
        return None, ["a mensagem precisa ser um objeto JSON"]

    reasons: list[str] = []
    dev = raw.get("dev")
    if not isinstance(dev, str) or not dev.strip():
        reasons.append("campo dev ausente ou inválido")

    pedido = raw.get("pedido")
    valid_pedido = (isinstance(pedido, str) and bool(pedido.strip())) or (
        isinstance(pedido, int) and not isinstance(pedido, bool)
    )
    if not valid_pedido:
        reasons.append("campo pedido ausente ou inválido")

    texto = raw.get("texto")
    if not isinstance(texto, str) or not texto.strip():
        reasons.append("campo texto ausente ou vazio")
    elif len(texto) > MAX_TEXT_LENGTH:
        reasons.append(f"texto muito longo ({len(texto)} caracteres; limite {MAX_TEXT_LENGTH})")

    raw_options = raw.get("opcoes")
    options: list[str] = []
    if raw_options is not None:
        if not isinstance(raw_options, list):
            reasons.append("campo opcoes precisa ser uma lista")
        else:
            if len(raw_options) > MAX_OPTIONS:
                reasons.append(f"opções demais ({len(raw_options)}; limite {MAX_OPTIONS})")
            for idx, item in enumerate(raw_options, start=1):
                if not isinstance(item, str) or not item.strip():
                    reasons.append(f"opção {idx} inválida ou vazia")
                elif len(item) > MAX_OPTION_LENGTH:
                    reasons.append(
                        f"opção {idx} muito longa ({len(item)} caracteres; "
                        f"limite {MAX_OPTION_LENGTH})"
                    )
                else:
                    options.append(item)

    texts = _collect_texts(raw)
    if any(_SECRET_PATTERN.search(part) for part in texts):
        reasons.append("parece trazer uma chave ou um segredo")

    words = [w.strip().lower() for w in forbidden if w.strip()]
    if words:
        haystack = "\n".join(texts).lower()
        if any(word in haystack for word in words):
            reasons.append("tem uma palavra da lista proibida")

    if reasons:
        return None, list(dict.fromkeys(reasons))

    assert isinstance(dev, str)
    assert isinstance(pedido, (str, int))
    assert not isinstance(pedido, bool)
    assert isinstance(texto, str)
    return Message(dev=dev.strip(), pedido=pedido, texto=texto, opcoes=tuple(options)), []


def write_outbox(message: Message, outbox: Path) -> Path:
    """Grava a mensagem na caixa de saída, um arquivo novo por mensagem, sem sobrescrever."""
    outbox.mkdir(parents=True, exist_ok=True)
    safe_dev = re.sub(r"[^a-z0-9_-]+", "-", message.dev.lower()).strip("-") or "dev"
    payload = json.dumps(message.to_dict(), ensure_ascii=False, indent=2) + "\n"
    seq = 1
    while True:
        candidate = outbox / f"{seq:04d}-{safe_dev}.json"
        try:
            with candidate.open("x", encoding="utf-8") as handle:
                handle.write(payload)
            return candidate
        except FileExistsError:
            seq += 1


class _ParseError(Exception):
    pass


class _CompactParser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        raise _ParseError(message)


def _build_parser() -> _CompactParser:
    parser = _CompactParser(prog="python -m tools.robos.telefone", add_help=False)
    parser.add_argument("mensagem", help="caminho do arquivo JSON da mensagem")
    parser.add_argument("--caixa", required=True, help="pasta da caixa de saída")
    parser.add_argument("--palavras", default=None, help="arquivo com palavras proibidas")
    return parser


def _print_lines(lines: Sequence[str]) -> None:
    for line in lines[:MAX_OUTPUT_LINES]:
        print(line)


def main(argv: Sequence[str]) -> int:
    parser = _build_parser()
    try:
        args = parser.parse_args(list(argv))
    except _ParseError as err:
        _print_lines(
            [
                f"erro: {err}",
                "uso: python -m tools.robos.telefone <mensagem.json> "
                "--caixa <pasta> [--palavras <arquivo>]",
            ]
        )
        return 2

    message_path = Path(args.mensagem)
    try:
        raw: object = json.loads(message_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        _print_lines([f"erro ao ler mensagem: {err}"])
        return 2

    words: list[str] = []
    if args.palavras is not None:
        try:
            words = load_words(Path(args.palavras))
        except OSError as err:
            _print_lines([f"erro ao ler lista de palavras: {err}"])
            return 2

    message, reasons = check_message(raw, words)
    if reasons or message is None:
        _print_lines([f"recusada: {reason}" for reason in reasons])
        return 1

    saved = write_outbox(message, Path(args.caixa))
    _print_lines(
        [
            "ok: mensagem colocada na caixa de saída",
            f"arquivo: {saved}",
            f"mao: {'true' if message.mao else 'false'}",
        ]
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
