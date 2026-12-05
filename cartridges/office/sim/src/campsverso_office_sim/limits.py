"""O registro das travas do escritório (o M29, ADR-0098, decisão 7): cada trava que o kernel guarda
recusa o pedido e deixa o fato `office.limit.reached.v1`, publicado logo depois da recusa, com o
comando como causa. As outras travas são da central do telefone e da mente do dev.

As do kernel:
- `mao_por_hora` e `mao_por_dia`: a cota de mãos de cada dev;
- `abrir_uma_por_vez`, `abrir_por_dia` e `abrir_janela`: as do `/abrir`.
"""

from typing import Any

from campsverso_cartridge_api import Rejection

LIMIT_REACHED = "campsverso.office.limit.reached.v1"


def limited(
    rejection: Rejection,
    limit: str,
    who: str,
    *,
    threshold: int | None = None,
    value: int | None = None,
    about: str | None = None,
) -> Rejection:
    """A recusa com o registro da trava que ela atingiu."""
    data: dict[str, Any] = {"limit": limit, "who": who, "outcome": "recusou"}
    if threshold is not None:
        data["threshold"] = threshold
    if value is not None:
        data["value"] = value
    if about is not None:
        data["about"] = about
    return Rejection(rejection.reason, rejection.detail, ((LIMIT_REACHED, data),))
