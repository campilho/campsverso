"""Qual adaptador atende um modelo (ADR-0074, decisão 10): a OpenRouter, quando a tabela do
ambiente dá ao modelo um provedor fixo nela (`openrouter:`); um provedor direto que fala o formato
da Anthropic noutro endereço (`direct:`, a DeepSeek desde o M38, ADR-0110); a API da Anthropic, se
não. Com `patient`, a OpenRouter tenta mais vezes e espera mais: é a rota do flex (decisão 28); com
`fallback`, a tabela normal, esgotado o flex a chamada vai ao provedor normal (decisão 31)."""

import os
from collections.abc import Mapping
from dataclasses import dataclass

from campsverso_adapters.model_anthropic import AnthropicModel
from campsverso_adapters.model_openrouter import (
    KEY_VARIABLE,
    PATIENT_RETRIES,
    PATIENT_WAIT_SECONDS,
    OpenRouterModel,
)
from campsverso_ports import WallClock

ANTHROPIC_KEY = "ANTHROPIC_API_KEY"
ANTHROPIC_URL = "https://api.anthropic.com"


@dataclass(frozen=True, slots=True)
class Direct:
    """Um provedor direto: o endereço no formato da Anthropic e a variável da chave no `.env`."""

    url: str
    key: str


# A DeepSeek no formato da Anthropic (a documentação de 21/dez/2026:
# https://api-docs.deepseek.com/guides/anthropic_api). A chave vai no `x-api-key`.
DIRECT: Mapping[str, Direct] = {
    "deepseek": Direct("https://api.deepseek.com/anthropic", "DEEPSEEK_API_KEY"),
}


def provider_of(
    model: str, routes: Mapping[str, str], direct: Mapping[str, str] | None = None
) -> str:
    """Quem atende o modelo: `openrouter`, o nome do provedor direto ou `anthropic`."""
    if model in routes:
        return "openrouter"
    found = (direct or {}).get(model)
    if found is not None:
        if found not in DIRECT:
            raise ValueError(f"provedor direto desconhecido: {found!r} (use {list(DIRECT)})")
        return found
    return "anthropic"


def model_port(
    model: str,
    *,
    routes: Mapping[str, str],
    clock: WallClock,
    patient: bool = False,
    fallback: Mapping[str, str] | None = None,
    direct: Mapping[str, str] | None = None,
) -> AnthropicModel | OpenRouterModel:
    """O adaptador do modelo; os dois têm `aclose`, para quem roda várias corridas."""
    provider = provider_of(model, routes, direct)
    if provider == "openrouter":
        if patient:
            return OpenRouterModel(
                routes,
                clock=clock,
                max_retries=PATIENT_RETRIES,
                max_wait_seconds=PATIENT_WAIT_SECONDS,
                fallback_routes=fallback,
            )
        return OpenRouterModel(routes, clock=clock)
    if provider != "anthropic":
        found = DIRECT[provider]
        return AnthropicModel(
            clock=clock,
            base_url=found.url,
            api_key=os.environ.get(found.key, ""),
            provider=provider,
        )
    return AnthropicModel(clock=clock)


def key_variable(
    model: str, routes: Mapping[str, str], direct: Mapping[str, str] | None = None
) -> str:
    """A variável de ambiente com a chave de quem atende o modelo."""
    provider = provider_of(model, routes, direct)
    if provider == "openrouter":
        return KEY_VARIABLE
    return ANTHROPIC_KEY if provider == "anthropic" else DIRECT[provider].key


def direct_upstreams(direct: Mapping[str, str]) -> dict[str, tuple[str, str]]:
    """Para a porta das mãos do Claude Code: o endereço e a chave de cada modelo direto que tem
    a chave no ambiente. Sem a chave, o modelo fica de fora, e o pedido dele cai no padrão."""
    found: dict[str, tuple[str, str]] = {}
    for model, provider in sorted(direct.items()):
        place = DIRECT.get(provider)
        key = "" if place is None else os.environ.get(place.key, "")
        if place is not None and key:
            found[model] = (place.url, key)
    return found
