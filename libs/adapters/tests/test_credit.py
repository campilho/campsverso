"""A conta sem crédito (o defeito 8 do ensaio do M39, ADR-0112): os textos e os códigos de cada
laboratório, e o que não é falta de crédito."""

from typing import Any

import pytest

from campsverso_adapters.credit import account_of, out_of_credit

# Os dois do Google são os do ensaio de 24/dez.
GOOGLE_CAP = (
    "Your project is temporarily rate-limited to prevent exceeding its monthly spending cap."
    " Please raise your project spend cap or wait before retrying."
)
GOOGLE_EMPTY = "Your prepayment credits are depleted. Please go to AI Studio."


def _error(**fields: Any) -> dict[str, Any]:
    return {"error": fields}


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (429, _error(code=429, message=GOOGLE_CAP, status="RESOURCE_EXHAUSTED")),
        (429, [_error(code=429, message=GOOGLE_EMPTY, status="RESOURCE_EXHAUSTED")]),
        (402, _error(code=402, message=GOOGLE_EMPTY, status="RESOURCE_EXHAUSTED")),
        (429, _error(type="insufficient_quota", code="insufficient_quota", message="x")),
        (429, _error(type="insufficient_quota", code="project_spend_limit_exceeded", message="x")),
        (402, _error(message="Insufficient Balance")),
        (402, _error(type="billing_error", message="x")),
        (
            429,
            _error(
                type="rate_limit_error",
                message="You have reached your API usage limits: ...",
                details={"error_code": "enforced_spend_limit_reached"},
            ),
        ),
        (400, _error(type="invalid_request_error", message="Your credit balance is too low to")),
        (402, b"sem JSON"),
        (429, b'{"error": {"code": "insufficient_quota"}}'),
    ],
)
def test_a_falta_de_credito_de_cada_laboratorio(status: int, body: Any) -> None:
    assert out_of_credit(status, body)


@pytest.mark.parametrize(
    ("status", "body"),
    [
        (429, _error(code="rate_limit_exceeded", type="requests", message="Rate limit reached")),
        (429, _error(type="rate_limit_error", message="This request would exceed the limit")),
        (
            402,
            _error(code=402, message="x", metadata={"limit_source": "openrouter_in_flight_budget"}),
        ),
        (400, _error(type="invalid_request_error", message="messages: at least one message")),
        (401, _error(message="invalid x-api-key")),
        (500, _error(message="spending cap")),
        (429, b""),
        (429, None),
        (429, []),
    ],
)
def test_o_que_nao_e_falta_de_credito(status: int, body: Any) -> None:
    assert not out_of_credit(status, body)


def test_a_conta_sai_do_endereco() -> None:
    assert account_of("https://api.deepseek.com/anthropic") == "deepseek"
    assert account_of("https://generativelanguage.googleapis.com/v1beta") == "google"
    assert account_of("https://api.anthropic.com") == "anthropic"
    assert account_of("https://notopenai.com") is None
    assert account_of("http://modelo-falso") is None
