"""As instruções que a mente dá ao modelo, como fato (o M34, ADR-0105, decisão 7): a mente monta
as partes e as publica ao subir, com o hash do todo, e a ficha da tela mostra o que o modelo recebe
de fato, e não uma cópia montada de outro jeito."""

import hashlib
from collections.abc import Sequence
from typing import Any

PUBLISHED = "campsverso.cognition.instructions.published.v1"


def digest(parts: Sequence[tuple[str, str]]) -> str:
    """O sha256 das partes, cada uma como o nome e o texto, em ordem."""
    h = hashlib.sha256()
    for name, text in parts:
        h.update(name.encode("utf-8") + b"\0" + text.encode("utf-8") + b"\0")
    return h.hexdigest()


def published(avatar_id: str, parts: Sequence[tuple[str, str]]) -> dict[str, Any]:
    """O fato das instruções, no formato do `drain_events` (`{type, data}`)."""
    kept = [(name, text) for name, text in parts if text.strip()]
    return {
        "type": PUBLISHED,
        "data": {
            "avatar_id": avatar_id,
            "parts": [{"name": name, "text": text} for name, text in kept],
            "sha256": digest(kept),
        },
    }
