"""A conta do laboratório sem crédito (o defeito 8 do ensaio do M39, ADR-0112): reconhecer a falta
pelo que cada laboratório responde.

Repetir não adianta e trocar a chave também não: alguém tem de pôr crédito ou subir um teto. O 402
diz isso em todos eles, menos no orçamento em voo da OpenRouter, que passa sozinho. O teto de gasto
chega como 400 ou 429, os mesmos de um pedido errado e do limite de chamadas: a OpenAI e a Anthropic
dão um código, e o Google só o texto. As fontes, lidas em 25/dez/2026:

- Anthropic: https://platform.claude.com/docs/en/api/errors (o 402, o 400 do teto da organização e
  o 429 com `enforced_spend_limit_reached`);
- OpenAI: https://developers.openai.com/api/docs/guides/error-codes;
- Google: https://ai.google.dev/gemini-api/docs/billing (o 402) e o 429 do ensaio de 24/dez;
- DeepSeek: https://api-docs.deepseek.com/quick_start/error_codes;
- OpenRouter: https://openrouter.ai/docs/api-reference/errors.

Na dúvida, não: um 429 que não se reconhece continua sendo o limite de chamadas, e a sessão volta.
"""

import json
from collections.abc import Mapping
from typing import Any, cast
from urllib.parse import urlsplit

CREDIT = "credit"  # o tipo da interrupção, no `HandsResult.outage`

CODES = frozenset(
    {
        "insufficient_quota",
        "organization_spend_limit_exceeded",
        "project_spend_limit_exceeded",
        "api_key_spend_limit_exceeded",
        "organization_usage_limit_exceeded",
        "enforced_spend_limit_reached",
        "billing_error",
    }
)
# Os textos de quem não manda código: o Google e os dois 400 da Anthropic.
SAID = (
    "spending cap",
    "spend cap",
    "prepayment credits",
    "credit balance is too low",
    "reached your specified api usage limits",
)
IN_FLIGHT = "openrouter_in_flight_budget"
# De quem é a conta, pelo endereço de fora da porta das mãos.
ACCOUNTS = (
    ("anthropic.com", "anthropic"),
    ("openai.com", "openai"),
    ("googleapis.com", "google"),
    ("deepseek.com", "deepseek"),
    ("openrouter.ai", "openrouter"),
)


def _mapping(value: Any) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], value) if isinstance(value, Mapping) else {}


def out_of_credit(status: int, body: Any) -> bool:
    """Se a resposta diz que a conta ficou sem crédito ou bateu num teto de gasto dela."""
    if isinstance(body, bytes | str):
        try:
            body = json.loads(body)
        except ValueError:
            body = {}
    if isinstance(body, list) and body:  # o Google manda o erro numa lista, em streaming
        body = cast(list[Any], body)[0]
    error = _mapping(_mapping(body).get("error"))
    if status == 402:
        return _mapping(error.get("metadata")).get("limit_source") != IN_FLIGHT
    if status not in (400, 403, 429):
        return False
    codes = (error.get("code"), error.get("type"), _mapping(error.get("details")).get("error_code"))
    if any(isinstance(code, str) and code in CODES for code in codes):
        return True
    said = str(error.get("message") or "").lower()
    return any(words in said for words in SAID)


def account_of(upstream: str) -> str | None:
    """O laboratório de um endereço (`https://api.deepseek.com/anthropic` é a `deepseek`)."""
    host = urlsplit(upstream).hostname or ""
    return next(
        (name for end, name in ACCOUNTS if host == end or host.endswith(f".{end}")),
        None,
    )
