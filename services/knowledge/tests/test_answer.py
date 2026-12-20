"""As perguntas ao FOS 9000 (o M36, ADR-0107), com um modelo falso: o que chega a ele, as fontes
conferidas por código, os limites, o teto do mês e o que fica guardado. Os textos são inventados."""

from collections.abc import Callable, Mapping, Sequence
from typing import Any, cast
from zoneinfo import ZoneInfo

import pytest

from campsverso_adapters import (
    FakeWallClock,
    MemoryTelemetry,
    SequentialUuid7Ids,
    SqliteKnowledge,
)
from campsverso_adapters.contract_validation import message_validator
from campsverso_knowledge.answer import EXCERPTS, SEARCHES, Asker, Desk
from campsverso_knowledge.library import DEV_RIGHTS, Library
from campsverso_ports import (
    Draft,
    ModelCallError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    Origin,
    Section,
)

OWNER = frozenset(
    [
        "ask",
        "read",
        "read_reserved",
        "pending",
        "propose",
        "approve",
        "approve_rule",
        "reserve",
        "discard",
        "log",
    ]
)
PLAYER = frozenset({"ask", "read", "propose"})
REPLY = message_validator("contracts://live/knowledge.reply.v1")

type Turn = Callable[[ModelRequest], ModelResponse]


def said(*blocks: Mapping[str, Any], stop: str = "end_turn") -> ModelResponse:
    return ModelResponse(blocks, stop, ModelUsage(1000, 100), "modelo-falso", 10)


def text(words: str, *sources: str, quote: str = "") -> Mapping[str, Any]:
    found = [{"type": "search_result_location", "source": s, "cited_text": quote} for s in sources]
    return {"type": "text", "text": words, **({"citations": found} if found else {})}


def use(name: str, **values: Any) -> ModelResponse:
    block = {"type": "tool_use", "id": "toolu_1", "name": name, "input": values}
    return said({"type": "text", "text": "Vou procurar."}, block, stop="tool_use")


class Scripted:
    """Um modelo que segue um roteiro e guarda o que recebeu."""

    provider = "teste"

    def __init__(self, *turns: Turn | ModelResponse) -> None:
        self.turns, self.seen = list(turns), list[ModelRequest]()

    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities()

    async def count_tokens(self, request: ModelRequest) -> int:
        return 0

    async def complete(self, request: ModelRequest) -> ModelResponse:
        self.seen.append(request)
        turn = self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]
        return turn(request) if callable(turn) else turn


def blocks(request: ModelRequest) -> list[Mapping[str, Any]]:
    """Os trechos entregues num pedido, os da pergunta e os das ferramentas."""
    found: list[Mapping[str, Any]] = []
    for message in request.messages:
        for block in message["content"]:
            inside: Any = block.get("content") if block.get("type") == "tool_result" else [block]
            if isinstance(inside, list):
                given = cast(list[Mapping[str, Any]], inside)
                found += [b for b in given if b["type"] == "search_result"]
    return found


class Rig:
    def __init__(self, *turns: Turn | ModelResponse, cap: float = 10.0) -> None:
        self.clock, self.model = FakeWallClock(), Scripted(*turns)
        self.library = Library(
            SqliteKnowledge(":memory:"),
            self.clock,
            ZoneInfo("America/Sao_Paulo"),
            organization="exemplo",
            cap_usd=cap,
        )
        self.facts: list[Mapping[str, Any]] = []
        asker = Asker(self.library, self.model, "modelo-falso", lambda _r, _m: 0.02)
        self.desk = Desk(
            self.library,
            asker,
            SequentialUuid7Ids().new_id,
            MemoryTelemetry(),
            monotonic=self.clock.monotonic,
            writer=asker,
            asked=self._asked,
        )

    async def _asked(self, data: Mapping[str, Any]) -> None:
        self.facts.append(data)

    def add(self, title: str, words: str, **more: Any) -> str:
        ask = {"who": "rosa", "op": "propose", "title": title, "text": words, **more}
        item = self.library.serve(ask, OWNER)["item"]["item_id"]
        ask = {"who": "rosa", "op": "approve", "item_id": item}
        assert self.library.serve(ask, OWNER)["ok"]
        return str(item)

    def serve(
        self, op: str, who: str = "ana", rights: frozenset[str] = PLAYER, **more: Any
    ) -> dict[str, Any]:
        by = "dev" if who == "kenji" else "person"
        reply = self.desk.serve({"op": op, "who": who, **more}, rights, by)
        envelope = {"type": "campsverso.live.knowledge.reply.v1", "worldid": "w", **reply}
        assert REPLY(envelope) == []
        return reply

    async def ask(
        self, words: str, who: str = "ana", rights: frozenset[str] = PLAYER, **more: Any
    ) -> dict[str, Any]:
        opened = self.serve("question", who, rights, text=words, **more)
        assert opened["ok"], opened
        assert opened["answer"]["state"] == "pending"
        await self.desk.settle()
        asked = opened["answer"]["question_id"]
        return self.serve("answer", who, rights, question_id=asked)["answer"]


async def test_a_resposta_cita_o_trecho_de_onde_saiu() -> None:
    rig = Rig(said(text("Até as 8h.", "trecho-1", quote="entregas até as 8h"), text(" Só isso.")))
    item = rig.add("Padaria Aurora", "A padaria recebe entregas até as 8h.")
    answer = await rig.ask("Até que horas a padaria recebe entregas?")
    assert answer["state"] == "answered"
    assert answer["parts"] == [
        {"text": "Até as 8h.", "sources": [1]},
        {"text": " Só isso.", "sources": []},
    ]
    assert [s["item_id"] for s in answer["sources"]] == [item]
    assert "unsourced" not in answer
    (block,) = blocks(rig.model.seen[0])
    assert block["source"] == "trecho-1"
    assert block["title"].startswith("Padaria Aurora, aprovado em")
    assert rig.facts == [
        {
            "who": "ana",
            "by": "person",
            "outcome": "answered",
            "sources": 1,
            "hidden": 0,
            "usd": 0.02,
            "ms": 0,
        }
    ]
    assert "padaria" not in str(rig.facts).lower()  # o fato não diz o que se perguntou


@pytest.mark.parametrize(
    ("source", "quote"), [("trecho-99", ""), ("trecho-1", "entregas até as 9h"), ("", "")]
)
async def test_uma_fonte_que_nao_confere_cai(source: str, quote: str) -> None:
    rig = Rig(said(text("Até as 9h.", source, quote=quote)))
    rig.add("Padaria Aurora", "A padaria recebe entregas até as 8h.")
    answer = await rig.ask("Horário da padaria?")
    assert answer["unsourced"]
    assert answer["sources"] == []


async def test_o_modelo_busca_de_novo_ate_os_limites() -> None:
    def again(request: ModelRequest) -> ModelResponse:
        result = request.messages[-1]["content"][0]
        done = result.get("type") == "tool_result" and "Acabaram" in str(result["content"])
        return said(text("Pronto.")) if done else use("buscar", palavras="feira mel queijo")

    rig = Rig(again)
    for number in range(30):
        rig.add(f"Nota {number}", f"A feira {number} vende mel e queijo.")
    await rig.ask("Como é a feira?")
    last = rig.model.seen[-1]
    assert len(rig.model.seen) <= SEARCHES + 1
    assert len(blocks(last)) <= EXCERPTS
    sources = [b["source"] for b in blocks(last)]
    assert len(sources) == len(set(sources))  # o mesmo trecho não vai duas vezes
    for message in last.messages:  # num resultado com fontes, só fontes (a regra da API)
        for block in message["content"]:
            if isinstance(content := block.get("content"), list) and block["type"] == "tool_result":
                assert {b["type"] for b in cast(list[Mapping[str, Any]], content)} == {
                    "search_result"
                }


async def test_abrir_um_trecho_traz_os_vizinhos_do_mesmo_documento() -> None:
    rig = Rig(use("abrir_trecho", trecho=2), said(text("Com fermento.")))
    long = "\n\n".join(
        (f"{'massa ' * 190}.", f"O segredo do bolo é o limão. {'x ' * 500}", f"{'forno ' * 190}.")
    )
    rig.add("Receita", long)
    rig.add("Outra", "Outro texto.")
    await rig.ask("Qual é o segredo do limão?")
    assert {b["source"] for b in blocks(rig.model.seen[0])} == {"trecho-2"}
    assert {b["source"] for b in blocks(rig.model.seen[1])} == {"trecho-1", "trecho-2", "trecho-3"}


async def test_so_se_abre_o_que_a_pergunta_recebeu() -> None:
    rig = Rig(use("abrir_trecho", trecho=2), said(text("Nada.")))
    rig.add("Feira", "A feira abre cedo.")
    rig.add("Salário", "O salário é segredo.", reserved=True)
    await rig.ask("Quando abre a feira?")
    assert "segredo" not in str(rig.model.seen[-1].messages)


async def test_o_reservado_nao_chega_ao_modelo_e_a_resposta_avisa() -> None:
    rig = Rig(said(text("NÃO ENCONTREI\nNada sobre salários.")))
    rig.add("Salários", "O salário da padaria é de mil moedas.", reserved=True)
    answer = await rig.ask("Qual é o salário da padaria?")
    assert (answer["state"], answer["hidden"]) == ("not_found", 1)
    assert answer["parts"][0]["text"] == "Nada sobre salários."
    assert blocks(rig.model.seen[0]) == []
    assert "mil moedas" not in str(rig.model.seen)
    owner = await rig.ask("Qual é o salário da padaria?", "rosa", OWNER)
    assert "hidden" not in owner
    assert "mil moedas" in str(rig.model.seen[-1].messages)


async def test_o_que_nunca_sai_vai_so_com_o_titulo() -> None:
    rig = Rig(said(text("Existe, e nunca sai.", "trecho-1", quote="Este documento nunca sai")))
    rig.add("Contrato da Aurora", "A multa é de cem moedas.", restricted=True)
    answer = await rig.ask("Qual é a multa do contrato?", "rosa", OWNER)
    assert "cem moedas" not in str(rig.model.seen) + str(answer)
    assert answer["sources"][0]["title"] == "Contrato da Aurora"
    assert answer["sources"][0]["restricted"]


async def test_duas_fontes_que_discordam() -> None:
    rig = Rig(said(text("**DISCORDAM**\n"), text("8h ou 7h.", "trecho-1", "trecho-2")))
    rig.add("Aviso", "A padaria abre às 8h.")
    rig.add("Aviso novo", "A padaria abre às 7h.")
    answer = await rig.ask("Que horas a padaria abre?")
    assert answer["conflict"]
    assert sorted(answer["parts"][-1]["sources"]) == [1, 2]


async def test_no_teto_do_mes_o_modelo_nao_e_chamado() -> None:
    rig = Rig(said(text("Sim.")), cap=0.02)
    assert (await rig.ask("Um?"))["state"] == "answered"
    answer = await rig.ask("Dois?")
    assert (answer["state"], len(rig.model.seen)) == ("capped", 1)
    assert rig.facts[-1]["outcome"] == "capped"
    state = rig.library.serve({"op": "state", "who": "rosa"}, OWNER)["state"]
    assert (state["asked"], state["spent_usd"]) == (2, 0.02)


@pytest.mark.parametrize("kind", ["refusal", "error", "bug", "loop"])
async def test_uma_falha_termina_a_pergunta_com_o_motivo(kind: str) -> None:
    def broken(_: ModelRequest) -> ModelResponse:
        if kind == "error":
            raise ModelCallError("timeout", "demorou")
        if kind == "bug":
            raise RuntimeError("um erro nosso")
        return use("inventada") if kind == "loop" else said(stop="refusal")

    rig = Rig(broken)
    answer = await rig.ask("Que horas?")
    assert answer["state"] == "failed"
    assert answer["why"]
    assert "um erro nosso" not in answer["why"]
    assert (await rig.ask("De novo?"))["state"] == "failed"  # a mesa segue aberta


async def test_uma_pergunta_por_vez_e_cada_um_ve_so_as_suas() -> None:
    rig = Rig(said(text("Sim.")))
    first = rig.serve("question", text="Um?")["answer"]["question_id"]
    assert "anterior" in rig.serve("question", text="Dois?")["error"]
    assert rig.desk.state() == "consultando"
    await rig.desk.settle()
    assert rig.desk.state() == "respondendo"
    rig.clock.advance(60)
    assert rig.desk.state() is None
    assert rig.serve("answer", "ivo", question_id=first)["error"] == "não achei esta pergunta"
    assert [a["text"] for a in rig.serve("questions")["answers"]] == ["Um?"]
    assert rig.serve("questions", "ivo")["answers"] == []
    assert rig.serve("question", "gui", frozenset(), text="Oi?")["refused"]


async def test_a_resposta_some_com_a_fonte_dela() -> None:
    rig = Rig(said(text("Mil moedas.", "trecho-1", quote="mil moedas")))
    item = rig.add("Preço", "O preço é de mil moedas.")
    asked = (await rig.ask("Qual é o preço?"))["question_id"]
    rig.library.serve({"op": "amend", "who": "rosa", "item_id": item, "reserved": True}, OWNER)
    answer = rig.serve("answer", question_id=asked)["answer"]
    assert "Mil moedas" not in str(answer)
    discard = {"op": "discard", "who": "rosa", "item_id": item, "title": "Preço"}
    assert rig.library.serve(discard, OWNER)["ok"]
    rig.clock.advance(8 * 86_400)
    rig.library.purge()
    assert not rig.serve("answer", question_id=asked)["ok"]


async def test_o_custo_do_dev_conta_no_pedido_dele() -> None:
    rig = Rig(said(text("Sim.")))
    await rig.ask("Como se faz?", "kenji", DEV_RIGHTS, ticket_id="ticket-0012")
    assert rig.model.seen[0].ticket_id == "ticket-0012"
    assert (rig.facts[0]["by"], rig.facts[0]["ticket_id"]) == ("dev", "ticket-0012")


async def test_uma_queda_no_meio_vira_uma_falha_que_se_explica() -> None:
    rig = Rig(said(text("Sim.")))
    asked = rig.serve("question", text="Um?")["answer"]["question_id"]
    assert rig.desk.recover() == 1
    assert "reiniciou" in rig.serve("answer", question_id=asked)["answer"]["why"]
    await rig.desk.stop()


def documents(rig: Rig, status: Sequence[str] = ("proposed", "held")) -> dict[str, str]:
    ask = {"op": "items", "who": "rosa", "statuses": list(status)}
    return {i["title"]: i.get("summary", "") for i in rig.library.serve(ask, OWNER)["items"]}


async def test_o_resumo_da_ficha_e_so_do_documento_que_um_modelo_pode_ler() -> None:
    rig = Rig(said(text("O contrato  da padaria.")))
    port = rig.library.port
    for title, more in (
        ("Aberto", {}),
        ("Retido", {"held": ("um CPF",)}),
        ("Fechado", {"restricted": True}),
    ):
        origin = Origin("ana", rig.library.now())
        given: dict[str, Any] = {"summary": "Cru.", **more}
        item = port.propose(Draft(title, "document", origin, (Section("", "Texto."),), **given))
        rig.desk.describe(item.item_id)
    await rig.desk.settle()
    assert documents(rig) == {
        "Aberto": "O contrato da padaria.",
        "Retido": "Cru.",
        "Fechado": "Cru.",
    }
    assert len(rig.model.seen) == 1
