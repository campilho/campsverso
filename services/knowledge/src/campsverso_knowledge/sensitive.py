"""O que um arquivo não deveria trazer (o M36, ADR-0107): o CPF, o CNPJ, o cartão e o que parece uma
chave de acesso, achados por regra e sem modelo. O item fica retido na Revisão até alguém liberar.

O aviso diz o tipo e o lugar, e nunca o dado: ele vai à tela e ao registro."""

import re
from collections.abc import Iterable

from campsverso_ports import Section

WARNINGS_MAX = 12

_CPF = re.compile(r"(?<![\w.])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\w-])")
# O CNPJ com letras, que a Receita emite desde julho de 2026, e o só de números.
_CNPJ = re.compile(
    r"(?<![\w.])[0-9A-Z]{2}\.?[0-9A-Z]{3}\.?[0-9A-Z]{3}/?[0-9A-Z]{4}-?\d{2}(?![\w-])"
)
_CARD = re.compile(r"(?<![\w.,-])(?:\d[ -]?){12,18}\d(?![\w-])")
_KEYS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\bsk-[A-Za-z0-9_-]{20,}"
    r"|\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"
    r"|\bgh[pousr]_[A-Za-z0-9]{30,}"
    r"|\bgithub_pat_[A-Za-z0-9_]{30,}"
    r"|\bxox[abprs]-[A-Za-z0-9-]{10,}"
    r"|\bAIza[0-9A-Za-z_-]{35}"
    r"|\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
)


def is_cpf(text: str) -> bool:
    digits = [int(c) for c in text if c.isdigit()]
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    for size in (9, 10):
        total = sum(d * (size + 1 - i) for i, d in enumerate(digits[:size]))
        if total * 10 % 11 % 10 != digits[size]:
            return False
    return True


def is_cnpj(text: str) -> bool:
    """A mesma conta vale para as letras: cada uma conta pelo código ASCII menos 48."""
    values = [ord(c) - 48 for c in text if c.isalnum()]
    if len(values) != 14 or len(set(values)) == 1:
        return False
    for size in (12, 13):
        weights = [(size - 1 - i) % 8 + 2 for i in range(size)]
        rest = sum(v * w for v, w in zip(values[:size], weights, strict=True)) % 11
        if (0 if rest < 2 else 11 - rest) != values[size]:
            return False
    return True


def is_card(text: str) -> bool:
    digits = [int(c) for c in text if c.isdigit()]
    if not 13 <= len(digits) <= 19 or digits[0] not in (2, 3, 4, 5, 6) or len(set(digits)) < 2:
        return False
    doubled = [d if i % 2 == 0 else (d * 2 - 9 if d > 4 else d * 2)
               for i, d in enumerate(reversed(digits))]  # fmt: skip
    return sum(doubled) % 10 == 0


def sensitive(sections: Iterable[Section]) -> tuple[str, ...]:
    """Um aviso por tipo e por lugar, na ordem do texto."""
    found: list[str] = []
    for section in sections:
        text = section.text
        kinds = (
            ("um CPF", any(is_cpf(m[0]) for m in _CPF.finditer(text))),
            ("um CNPJ", any(is_cnpj(m[0]) for m in _CNPJ.finditer(text))),
            ("um número de cartão", any(is_card(m[0]) for m in _CARD.finditer(text))),
            ("o que parece uma chave de acesso", _KEYS.search(text) is not None),
        )
        where = f", em {section.place}" if section.place else ""
        found += [f"{kind}{where}" for kind, yes in kinds if yes]
    return tuple(dict.fromkeys(found))[:WARNINGS_MAX]
