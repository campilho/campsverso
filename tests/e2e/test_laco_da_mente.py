"""O laço com o gerente de mente (o M29, o passo 8; o plano, §13): o teste do laço do passo 6, agora
com a mente do gerente no lugar do telefonista por script.

Três devs que perguntam de novo a cada resposta e um modelo falso que responde toda mão sozinho,
citando o pedido. Sem o telefone no meio, a resposta volta na hora, e o laço só para nas cotas das
mãos do kernel. Em memória, no relógio contínuo (o modo máximo é só de script e replay), e de graça:
o modelo é de mentira. Confere que cada dev para na cota da hora, que toda resposta é da mente,
marcada no fato, e que o telefone não toca."""

import asyncio
import re

import pytest

from campsverso_ports import ModelCapabilities, ModelRequest, ModelResponse, ModelUsage
from campsverso_testkit.pipeline import Pipeline

DEVS = ("tiago", "kenji", "livia")
SAYS = "Guardar os recados do dia num arquivo"
TICKETS = [
    {
        "at": "09:30",
        "title": f"Os recados de {dev}",
        "description": f"{SAYS}.\nPergunta: um arquivo por dia, ou um só? (Um por dia/Um só)",
        "acceptance": "Os recados de hoje no arquivo.",
        "size": "M",
        "assignee": dev,
    }
    for dev in DEVS
]
UNTIL = "13:00"


class AnswersEverything:
    """O modelo falso do gerente: responde toda mão sozinho, pela primeira opção, citando o pedido
    da mão com um trecho que está nele."""

    def __init__(self) -> None:
        self.requests: list[ModelRequest] = []

    @property
    def provider(self) -> str:
        return "roteiro"

    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities()

    async def count_tokens(self, request: ModelRequest) -> int:
        return 0

    async def complete(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        asked = str(request.messages[0]["content"][0]["text"])
        found = re.search(r"levantou a mão no pedido (\d+)", asked)
        assert found is not None, asked
        said = {"resposta": "Um por dia.", "pedido": int(found[1]), "trecho": SAYS, "opcao": 1}
        use = {"type": "tool_use", "id": f"t-{len(self.requests)}", "name": "responder_mao"}
        return ModelResponse(
            content=[{**use, "input": said}],
            stop_reason="tool_use",
            usage=ModelUsage(6000, 300),
            model=request.model,
            latency_ms=1,
        )


async def _loop() -> tuple[Pipeline, AnswersEverything]:
    port = AnswersEverything()
    pipeline = Pipeline(
        cartridge="office_campsverso",
        dev_config={"asks_again": True},
        helper_config={"gerente": {"tickets": TICKETS}},
        manager_port=port,
    )
    await pipeline.start()
    minute = pipeline.core.calendar.ticks_per_minute
    until = pipeline.core.tick + minute * (int(UNTIL[:2]) * 60 + int(UNTIL[3:]))
    await pipeline.run_until(until)
    return pipeline, port


@pytest.fixture(scope="module")
def loop() -> tuple[Pipeline, AnswersEverything]:
    """Uma manhã do laço, rodada uma vez para os testes do módulo, que só leem os fatos."""
    return asyncio.run(_loop())


def test_a_mente_responde_toda_mao_e_o_laco_para_nas_cotas(
    loop: tuple[Pipeline, AnswersEverything],
) -> None:
    pipeline, port = loop
    raised = pipeline.of_type("office.hand.raised.v1")
    answered = pipeline.of_type("office.hand.answered.v1")
    # Cada dev pergunta de novo a cada resposta, e a cota da hora (3) o para: a quarta é recusada.
    for dev in DEVS:
        assert sum(1 for h in raised if h["avatar_id"] == dev) == 3, dev
    assert len(answered) == len(raised) == 9
    limits = pipeline.of_type("office.limit.reached.v1")
    refused = sorted(d["who"] for d in limits if d["limit"] == "mao_por_hora")
    assert refused == sorted(DEVS)
    # Uma chamada ao modelo por mão, e toda resposta é da mente, pela tela, com a citação.
    assert len(port.requests) == 9
    mind = {"type": "llm", "id": "llm/gerente"}
    assert all(a["controller"] == mind and a["channel"] == "screen" for a in answered)
    assert all(a["option"] == 1 and f"diz: “{SAYS}”" in a["answer"] for a in answered)
    assert pipeline.manager_mind is not None
    assert (pipeline.manager_mind.answered, pipeline.manager_mind.called) == (9, 0)


def test_o_telefone_nao_toca_e_a_mente_paga_pela_guarda(
    loop: tuple[Pipeline, AnswersEverything],
) -> None:
    pipeline, port = loop
    assert pipeline.of_type("office.hand.phoned.v1") == []
    assert pipeline.of_type("office.hand.expired.v1") == []
    calls = pipeline.of_type("llm.call.completed.v1")
    assert len(calls) == len(port.requests)
    assert {(c["controller"]["id"], c["purpose"]) for c in calls} == {
        ("llm/gerente", "switchboard")
    }
