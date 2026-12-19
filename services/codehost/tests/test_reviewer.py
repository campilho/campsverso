"""O revisor de outra família sem a API (ADR-0083, parte 3): o pedido, a resposta, a reserva e a
fita. As respostas reais da calibração estão em `tests/fixtures/revisor/calibracao.json`."""

import json
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters import (
    FakeWallClock,
    InMemoryBus,
    MeteredModel,
    ModelPrices,
    RecordingModel,
    Uuid7Ids,
    ValidatingBus,
)
from campsverso_codehost.main import REVIEWER
from campsverso_codehost.reviewer import (
    MAX_DIFF_CHARS,
    Review,
    Reviewer,
    ReviewInput,
    comment_body,
    family,
    findings_of,
    for_dev,
    guide_from,
    parse,
    review_request,
)
from campsverso_ports import (
    ErrorKind,
    ModelCallError,
    ModelCapabilities,
    ModelPort,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    request_sha256,
)

CALIBRATION = Path(__file__).resolve().parents[3] / "tests/fixtures/revisor/calibracao.json"
ITEM = ReviewInput(
    9, "Sexta curta", "O expediente acaba às 17h.", "Sai às 17h.", "diff\n", "c" * 40
)
GOOD = """Veredito: devolver

A sexta caiu na quinta.

1. **grave** · cartridges/office/sim/src/campsverso_office_sim/config.py:84 · `== 4` é \
quinta. O dev sai cedo no dia errado.
2. **leve** · services/kernel/tests/test_sexta_curta.py:27 · o comentário diz sexta, mas 19/nov é \
quinta."""


class Scripted:
    """Uma porta que responde o texto dado, ou falha com o tipo dado."""

    def __init__(self, text: str | None, kind: ErrorKind = "server") -> None:
        self.text = text
        self.kind: ErrorKind = kind
        self.requests: list[ModelRequest] = []

    @property
    def provider(self) -> str:
        return "falso"

    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities(tool_use=False)

    async def complete(self, request: ModelRequest) -> ModelResponse:
        self.requests.append(request)
        if self.text is None:
            raise ModelCallError(self.kind, "falhou")
        return ModelResponse(
            content=[{"type": "text", "text": self.text}],
            stop_reason="end_turn",
            usage=ModelUsage(1000, 500, cost_usd=0.0125),
            model=request.model,
            latency_ms=10,
            served_by="Google AI Studio",
        )

    async def count_tokens(self, request: ModelRequest) -> int:
        return 0


def _reviewer(ports: dict[str, ModelPort], models: Sequence[str]) -> Reviewer:
    return Reviewer(ports.__getitem__, models, "## Princípios\n- um", ["CLAUDE.md", "config/"])


def test_o_veredito_vem_da_primeira_linha_e_os_achados_da_lista() -> None:
    verdict, body, findings = parse(GOOD)
    assert verdict == "devolver"
    assert body.startswith("A sexta caiu na quinta.")
    assert findings == 2
    assert [s for s, _ in findings_of(body)] == ["grave", "leve"]
    assert parse("**Veredito:** Mesclar\n\nNada a apontar.")[:2] == ("mesclar", "Nada a apontar.")
    assert parse("Achei pouca coisa.")[0] is None


def test_as_regras_sao_as_secoes_do_claude_md_que_valem_para_um_diff() -> None:
    claude = "# T\n\n## Stack\nPython\n\n## Princípios inegociáveis\n1. um\n\n## Nunca faça\n- x\n"
    guide = guide_from(claude)
    assert "1. um" in guide
    assert "- x" in guide
    assert "Python" not in guide
    assert guide_from("sem seções") == "sem seções"


def test_o_pedido_leva_o_pedido_as_regras_a_constituicao_e_o_diff_sem_ferramentas() -> None:
    request = review_request("google/gemini-4-neon", ITEM, "REGRAS", ["config/", "CLAUDE.md"])
    text = request.messages[0]["content"][0]["text"]
    assert "# O pedido 9: Sexta curta" in text
    assert "**Aceite:** Sai às 17h." in text
    assert "REGRAS" in text
    assert "- `config/`" in text
    assert "```diff\ndiff\n```" in text
    assert request.tools == ()
    assert request.purpose == "review"
    huge = ReviewInput(1, "t", "", "", "x" * (MAX_DIFF_CHARS + 10), "h")
    cut = review_request("m", huge, "", []).messages[0]["content"][0]["text"]
    assert f"aqui vão só os primeiros {MAX_DIFF_CHARS}" in cut
    assert "x" * (MAX_DIFF_CHARS + 1) not in cut


async def test_o_plano_b_revisa_quando_o_a_falha() -> None:
    first, second = Scripted(None, "timeout"), Scripted(GOOD)
    reviewer = _reviewer({"a": first, "b": second}, ["a", "b"])
    review = await reviewer.review(ITEM)
    assert review is not None
    assert (review.model, review.verdict, review.findings) == ("b", "devolver", 2)
    assert review.failed == (("a", "timeout"),)
    comment = comment_body(review, ITEM)
    assert comment.startswith("### Revisão do pedido 9: devolva ao dev")
    assert "antes, `a` falhou (timeout)" in comment
    assert "US$ 0,013" in comment
    assert "servido por Google AI Studio" in comment


ASTRA, NEON = "openai/gpt-6.2-astra", "google/gemini-4-neon"


def test_a_familia_vem_do_prefixo_da_openrouter_ou_do_nome() -> None:
    assert family(ASTRA) == family("gpt-6.2-astra") == "openai"
    assert family(NEON) == family("gemini-4-neon") == "google"
    assert family("claude-opus-5-5") == "anthropic"
    assert family("modelo-novo") == "modelo-novo"
    assert for_dev([ASTRA, NEON], "gpt-6.2-astra") == (NEON, ASTRA)
    assert for_dev([ASTRA, NEON], "claude-opus-5-5") == (ASTRA, NEON)
    assert for_dev([ASTRA, NEON], None) == (ASTRA, NEON)


async def test_a_entrega_de_um_dev_da_openai_vai_primeiro_a_outra_familia() -> None:
    """O Kenji programa com o Astra (ADR-0093): o revisor dele é o Gemini; o do Tiago, o Astra."""
    astra, neon = Scripted(GOOD), Scripted(GOOD)
    reviewer = _reviewer({ASTRA: astra, NEON: neon}, [ASTRA, NEON])
    kenji = replace(ITEM, dev_model="gpt-6.2-astra")
    review = await reviewer.review(kenji)
    assert review is not None
    assert review.model == NEON
    assert astra.requests == []
    assert "O revisor é de outra família" in comment_body(review, kenji)
    tiago = await reviewer.review(replace(ITEM, dev_model="claude-opus-5-5"))
    assert tiago is not None
    assert tiago.model == ASTRA


async def test_sem_outra_familia_a_mesma_revisa_e_o_comentario_diz() -> None:
    reviewer = _reviewer({ASTRA: Scripted(GOOD), NEON: Scripted(None)}, [ASTRA, NEON])
    kenji = replace(ITEM, dev_model="gpt-6.2-astra")
    review = await reviewer.review(kenji)
    assert review is not None
    assert (review.model, review.failed) == (ASTRA, ((NEON, "server"),))
    comment = comment_body(review, kenji)
    assert "é da mesma família do modelo do dev" in comment
    assert "de outra família" not in comment


async def test_sem_resposta_de_nenhum_nao_ha_revisao() -> None:
    reviewer = _reviewer({"a": Scripted(None), "b": Scripted("   ")}, ["a", "b"])
    assert await reviewer.review(ITEM) is None


async def test_a_fita_responde_de_graca_a_revisao_ja_paga(tmp_path: Path) -> None:
    tape = tmp_path / "revisor.jsonl"
    clock = FakeWallClock()
    paid = RecordingModel(Scripted(GOOD), tape, "record", clock=clock)
    first = await _reviewer({"a": paid}, ["a"]).review(ITEM)
    replay = RecordingModel(None, tape, "replay", clock=clock)
    again = await _reviewer({"a": replay}, ["a"]).review(ITEM)
    assert first is not None
    assert again is not None
    assert again.replayed
    assert not first.replayed
    assert (again.verdict, again.text) == (first.verdict, first.text)
    assert "reproduzida da fita, sem custo" in comment_body(again, ITEM)


@pytest.mark.skipif(not CALIBRATION.is_file(), reason="a calibração ainda não rodou")
def test_as_respostas_da_calibracao_se_leem_e_viram_comentario() -> None:
    saved: dict[str, Any] = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    for result in saved["results"]:
        verdict, body, findings = parse(str(result["raw"]))
        assert verdict == result["verdict"]
        assert findings == result["findings"]
        review = Review(result["model"], verdict, body, findings, None, True, None, "h")
        assert comment_body(review, ITEM).startswith("### Revisão do pedido 9: ")


def test_sem_maos_o_pedido_ao_revisor_e_o_de_antes_e_com_maos_elas_valem_como_pedido() -> None:
    """ADR-0100, decisão 6: um pedido sem mãos dá o mesmo prompt de antes (o hash do `64da067`), e
    as fitas e a calibração continuam valendo; com mãos, elas vão numa seção própria."""
    item = ReviewInput(
        13,
        "Resumo do dia",
        "O robô resumo.",
        "Manda às 18:00.",
        "diff --git a/x b/x\n+1\n",
        "a" * 40,
        "gpt-6.2-astra",
    )
    plain = review_request("openai/gpt-6.2-astra", item, "## Regras", ["contracts/"])
    assert request_sha256(plain) == (
        "f5971da77094c54180c71996b875eb37b2a1bba68297313d50c46f84f1af6ba7"
    )
    hands = ('1. Kenji perguntou: "Às 18:00?"', '   Respondeu o gerente, pelo telefone: "Sim."')
    asked = review_request(
        "openai/gpt-6.2-astra", replace(item, hands=hands), "## Regras", ["contracts/"]
    )
    text = asked.messages[0]["content"][0]["text"]
    assert "# As decisões do gerente no caminho" in text
    assert "seguir uma delas não é defeito" in text
    assert text.index("Respondeu o gerente") < text.index("# As regras do repositório")
    assert asked.system == plain.system  # as instruções não mudam


async def test_a_revisao_medida_leva_o_pedido_para_a_guarda_somar() -> None:
    """O custo do revisor entra no pedido e no projeto (o M35, o plano, §6): o medidor o publica no
    último instante do mundo que o publicador viu, em nome do publicador."""
    inner = InMemoryBus()
    meter = MeteredModel(
        Scripted(GOOD),
        bus=ValidatingBus(inner),
        worldid="office-campsverso-04",
        cartridge="office_campsverso",
        controller=REVIEWER,
        prices={ASTRA: ModelPrices(1, 2, 0, 0)},
        clock=FakeWallClock(),
        ids=Uuid7Ids(),
        sim_clock=lambda: (16230, "2026-11-16T09:01:00-03:00"),
        service="codehost",
    )
    reviewer = _reviewer({ASTRA: meter}, [ASTRA])
    assert await reviewer.review(replace(ITEM, ticket_id="pedido-009")) is not None
    ((where, event),) = inner.published
    assert where == "campsverso.office-campsverso-04.observer.llm.call.completed.v1"
    assert (event["actor"], event["source"]) == ("system/codehost", "/codehost/llm/revisor")
    assert event["tick"] == 16230
    assert (event["data"]["ticket_id"], event["data"]["cost_usd"]) == ("pedido-009", 0.0125)
