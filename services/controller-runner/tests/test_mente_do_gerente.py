"""O gerente de mente (o M29, o passo 8; ADR-0098, o adendo de 6/dez): a rotina é o telefonista, e
o modelo olha cada mão uma vez. Responde sozinho só com o trecho de um pedido do quadro, conferido;
o resto vai ao telefone, com a pergunta como o dev a escreveu."""

from collections.abc import Mapping, Sequence
from typing import Any

import pytest

from campsverso_adapters import InMemoryBus, MemoryTelemetry
from campsverso_controller_runner.knowledge import KnowledgeLine, subject
from campsverso_controller_runner.manager_mind import ManagerMind, loops, quoted, stuck_times
from campsverso_controller_runner.runner import load_controller, load_mind
from campsverso_ports import (
    ModelCallError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
)

QUESTION = "O robô grava um arquivo por dia ou um só?"
SAYS = "Um arquivo por dia, com a data no nome."


class Scripted:
    """Uma porta de modelo de mentira: as respostas na ordem, e os pedidos guardados."""

    def __init__(self, *answers: Sequence[Mapping[str, Any]] | Exception) -> None:
        self.answers = list(answers)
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
        answer = self.answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        uses = [b for b in answer if b.get("type") == "tool_use"]
        return ModelResponse(
            content=[dict(b) for b in answer],
            stop_reason="tool_use" if uses else "end_turn",
            usage=ModelUsage(10, 5),
            model=request.model,
            latency_ms=1,
        )


def _use(name: str, **given: Any) -> list[dict[str, Any]]:
    return [{"type": "tool_use", "id": f"t-{name}", "name": name, "input": given}]


def _hand(number: int = 1, ticket: int = 3, **attributes: Any) -> dict[str, Any]:
    return {
        "entity_id": f"mao-{number:03d}",
        "kind": "hand",
        "attributes": {
            "numero": number,
            "dev": "kenji",
            "pedido": f"pedido-{ticket:03d}",
            "pedido_numero": ticket,
            "pergunta": QUESTION,
            "opcoes": None,
            "se_ninguem_responder": None,
            "estado": "aberta",
            "ligada": None,
            **attributes,
        },
    }


def _ticket(number: int, description: str, estado: str = "fazendo") -> dict[str, Any]:
    return {
        "entity_id": f"pedido-{number:03d}",
        "kind": "ticket",
        "attributes": {
            "numero": number,
            "titulo": f"Pedido de teste {number}",
            "descricao": description,
            "aceite": "Os testes passam.",
            "estado": estado,
            "dono": "kenji",
        },
    }


def _delivery(*entities: dict[str, Any]) -> dict[str, Any]:
    view: dict[str, Any] = {
        "clock": {"tick": 5, "sim_time": "2026-12-07T10:00:00-03:00", "day": 1},
        "self": {"entity_id": "gerente", "position": {"x": 16, "y": 4}},
        "weather": {},
        "entities": [
            {"entity_id": "gerente", "kind": "avatar", "position": {"x": 16, "y": 4}},
            {"entity_id": "kenji", "kind": "avatar", "display_name": "Kenji"},
            *entities,
        ],
        "containers": [],
    }
    return {
        "avatar_id": "gerente",
        "decision": {"reason": "action_completed"},
        "as_of_tick": 5,
        "view": view,
    }


def _mind(
    port: Scripted, knowledge: KnowledgeLine | None = None
) -> tuple[ManagerMind, MemoryTelemetry]:
    telemetry = MemoryTelemetry()
    mind = ManagerMind(
        load_controller("escritorio", "gerente"),  # o telefonista, a rotina
        load_mind("gerente_escritorio"),
        port,
        controller_id="llm/gerente",
        avatar_id="gerente",
        model="claude-sonnet-5-5",
        knowledge=knowledge,
        telemetry=telemetry,
    )
    return mind, telemetry


def test_a_mente_do_gerente_tem_so_a_mesa() -> None:
    mind = load_mind("gerente_escritorio")
    assert [t["name"] for t in mind.switchboard] == [
        "responder_mao",
        "ligar",
        "pausar",
        "deixar_seguir",
    ]
    assert "Camps" in mind.card
    assert mind.workshop == ()
    assert mind.tools == ()
    assert mind.memory is None


async def test_o_pedido_diz_e_a_mente_responde_pelo_botao_citando() -> None:
    port = Scripted(_use("responder_mao", resposta="Um por dia.", pedido=3, trecho=SAYS, opcao=1))
    mind, _ = _mind(port)
    hand = _hand(opcoes="um por dia\num só", se_ninguem_responder="Sigo com um por dia.")
    proposal = await mind.decide(_delivery(hand, _ticket(3, f"O robô dos recados. {SAYS}")))
    assert proposal == {
        "action": "answer_hand",
        "params": {
            "target": "mao-001",
            "option": 1,
            "text": f"o pedido 3 diz: “{SAYS.rstrip('.')}”",
        },
        "intent": "responder a mão do pedido 3 pelo quadro",
    }
    (request,) = port.requests
    assert (request.model, request.effort, request.purpose) == (
        "claude-sonnet-5-5",
        "low",
        "switchboard",
    )
    assert [t["name"] for t in request.tools] == [
        "responder_mao",
        "ligar",
        "pausar",
        "deixar_seguir",
    ]
    system = request.system
    assert isinstance(system, list)
    assert "Camps" in str(system[0]["text"])
    asked = str(request.messages[0]["content"][0]["text"])
    assert "Kenji levantou a mão no pedido 3" in asked
    assert QUESTION in asked
    assert "1. um por dia; 2. um só" in asked
    assert "Se ninguém responder: Sigo com um por dia." in asked
    assert f"O que fazer: O robô dos recados. {SAYS}" in asked
    assert mind.answered == 1


async def test_as_regras_da_casa_entram_nas_instrucoes_do_gerente() -> None:
    async def fos(_: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        assert message["op"] == "rules"
        return {"ok": True, "items": [{"summary": "Nada sai sem teste."}]}

    bus = InMemoryBus()
    await bus.answer(subject("w", "gerente"), fos)
    port = Scripted(_use("responder_mao", resposta="Um por dia.", pedido=3, trecho=SAYS, opcao=1))
    mind, _ = _mind(port, knowledge=KnowledgeLine(bus, "w", "gerente"))
    await mind.decide(_delivery(_hand(opcoes="um por dia\num só"), _ticket(3, SAYS)))
    (request,) = port.requests
    system = request.system
    assert isinstance(system, list)
    assert str(system[0]["text"]).endswith("- Nada sai sem teste.")
    shown = [[p["name"] for p in e["data"]["parts"]] for e in mind.drain_events()]
    assert shown == [["mesa", "reuniao"], ["mesa", "reuniao", "regras"]]


async def test_sem_opcoes_a_resposta_leva_o_texto_e_a_citacao() -> None:
    port = Scripted(_use("responder_mao", resposta="Um por dia.", pedido=2, trecho=f"“{SAYS}”"))
    mind, _ = _mind(port)
    proposal = await mind.decide(_delivery(_hand(), _ticket(3, "Outra coisa."), _ticket(2, SAYS)))
    assert proposal is not None
    assert proposal["params"] == {
        "target": "mao-001",
        "text": f"Um por dia. (o pedido 2 diz: “{SAYS.rstrip('.')}”)",
    }
    asked = str(port.requests[0].messages[0]["content"][0]["text"])
    assert "Os outros pedidos do quadro" in asked
    assert "Pedido 2 (fazendo, de kenji)" in asked


@pytest.mark.parametrize(
    "said",
    [
        {"resposta": "Um só.", "pedido": 3, "trecho": "um arquivo só, sempre"},  # não está lá
        {"resposta": "Um por dia.", "pedido": 9, "trecho": SAYS},  # o pedido não existe
        {"resposta": "Sim.", "pedido": 3, "trecho": "por dia"},  # curto demais
        {"resposta": "Um por dia.", "pedido": 3, "trecho": SAYS, "opcao": 3},  # fora da mão
        {"resposta": "", "pedido": 3, "trecho": SAYS},  # sem resposta
    ],
)
async def test_sem_a_citacao_conferida_a_mao_vai_ao_telefone(said: dict[str, Any]) -> None:
    port = Scripted(_use("responder_mao", **said))
    mind, telemetry = _mind(port)
    hand = _hand(opcoes="um por dia\num só")
    proposal = await mind.decide(_delivery(hand, _ticket(3, SAYS)))
    assert proposal is not None
    assert (proposal["action"], proposal["params"]) == ("phone_hand", {"target": "mao-001"})
    assert (mind.answered, mind.called) == (0, 1)
    assert "mind.switchboard_called" in telemetry.events("info")


async def test_o_modelo_liga_e_a_falha_tambem() -> None:
    port = Scripted(
        _use("ligar"), ModelCallError("server", "caiu"), [{"type": "text", "text": "?"}]
    )
    mind, _ = _mind(port)
    for number in (1, 2, 3):
        hands = [_hand(n) for n in range(number, 4)]
        proposal = await mind.decide(_delivery(*hands, _ticket(3, SAYS)))
        assert proposal is not None
        assert (proposal["action"], proposal["params"]) == (
            "phone_hand",
            {"target": f"mao-{number:03d}"},
        )
    assert (len(port.requests), mind.called) == (3, 3)


def _after(reason: str, *entities: dict[str, Any]) -> dict[str, Any]:
    """A entrega seguinte, com o motivo do pedido de decisão."""
    return _delivery(*entities) | {"decision": {"reason": reason}}


async def test_a_resposta_cancelada_vai_de_novo_sem_outra_chamada_ao_modelo() -> None:
    """Um dev que fala com o gerente cancela a resposta no meio (o laço de 6/dez): a mente a propõe
    de novo, igual, até três vezes, e na quarta liga."""
    port = Scripted(_use("responder_mao", resposta="Um por dia.", pedido=3, trecho=SAYS))
    mind, _ = _mind(port)
    entities = (_hand(), _ticket(3, SAYS))
    first = await mind.decide(_delivery(*entities))
    assert first is not None
    assert first["action"] == "answer_hand"
    for _ in range(2):
        assert await mind.decide(_after("action_interrupted", *entities)) == first
    last = await mind.decide(_after("action_interrupted", *entities))
    assert last is not None
    assert (last["action"], last["params"]) == ("phone_hand", {"target": "mao-001"})
    assert len(port.requests) == 1
    assert (mind.answered, mind.called) == (1, 1)


async def test_a_resposta_recusada_pelo_kernel_vira_a_ligacao() -> None:
    port = Scripted(_use("responder_mao", resposta="Um por dia.", pedido=3, trecho=SAYS))
    mind, telemetry = _mind(port)
    entities = (_hand(), _ticket(3, SAYS))
    first = await mind.decide(_delivery(*entities))
    assert first is not None
    assert first["action"] == "answer_hand"
    again = await mind.decide(_after("action_rejected", *entities))
    assert again is not None
    assert (again["action"], again["params"]) == ("phone_hand", {"target": "mao-001"})
    assert "mind.switchboard_refused" in telemetry.events("warning")
    # A ligação que não subiu vai de novo, sem o modelo.
    third = await mind.decide(_after("action_interrupted", *entities))
    assert third == again
    assert len(port.requests) == 1


async def test_sem_mao_aberta_o_modelo_nao_e_chamado() -> None:
    port = Scripted()
    mind, _ = _mind(port)
    phoned = _hand(1, ligada=True)
    answered = _hand(2, estado="respondida")
    proposal = await mind.decide(_delivery(phoned, answered, _ticket(3, SAYS)))
    assert proposal is not None
    assert proposal["action"] != "phone_hand"
    assert port.requests == []


async def test_no_teto_ou_com_o_freio_a_rotina_liga_toda_mao() -> None:
    port = Scripted()
    mind, _ = _mind(port)
    pulse: dict[str, Any] = {"type": "campsverso.live.budget.v1", "exceeded": [], "stopped": True}
    mind.on_budget(pulse)
    proposal = await mind.decide(_delivery(_hand(), _ticket(3, SAYS)))
    assert proposal is not None
    assert (proposal["action"], proposal["params"]) == ("phone_hand", {"target": "mao-001"})
    mind.on_budget(pulse | {"stopped": False, "exceeded": ["day"]})
    assert mind.off
    mind.on_budget(pulse | {"stopped": False})
    assert not mind.off
    assert port.requests == []


def test_a_citacao_ignora_espacos_maiusculas_e_aspas() -> None:
    ticket = _ticket(3, "Grave  UM ARQUIVO\npor dia, com a data.")
    assert quoted(ticket, "“um arquivo por dia”")
    assert quoted(ticket, "Os testes passam.")  # o aceite também vale
    assert not quoted(ticket, "um arquivo por mês")


# ------------------------------------------------------------------ o laço (o M34, ADR-0105)

BOARD = {"entity_id": "quadro", "kind": "board", "position": {"x": 16, "y": 3}}


def _stuck(
    reflections: int, stuck: str | None = "sem_mudanca", **attributes: Any
) -> dict[str, Any]:
    ticket = _ticket(3, "O robô dos recados.")
    ticket["attributes"] |= {
        "reflexoes": reflections,
        "trava": stuck,
        "sessoes": reflections + 1,
        "nota_tentado": "Rodei os testes de novo.",
        "nota_proximo": "Rodar os testes mais uma vez.",
        **attributes,
    }
    return ticket


def test_o_laco_e_a_trava_depois_de_uma_reflexao() -> None:
    first = _stuck(0)  # a primeira trava: o dev reflete antes
    again = _stuck(1)  # travou de novo depois de refletir
    reflected = _stuck(2, None)  # refletiu de novo: a trava não está aberta, mas foram duas
    paused = _stuck(2, pausa_pedida=True)
    done = _stuck(2, estado="travado")
    assert [stuck_times(t) for t in (first, again, reflected)] == [1, 2, 2]
    view = {"entities": [first, again, reflected, paused, done]}
    assert loops(view) == [again, reflected]


async def test_o_dev_em_laco_vai_ao_modelo_uma_vez_por_trava_e_a_mente_pausa_no_quadro() -> None:
    port = Scripted(_use("pausar", motivo="O caminho novo repete o que falhou."))
    mind, telemetry = _mind(port)
    far = _delivery(_stuck(1), BOARD)
    far["view"]["self"]["position"] = {"x": 10, "y": 8}
    proposal = await mind.decide(far)
    assert proposal == {
        "action": "move",
        "params": {"near": "quadro"},
        "intent": "ir ao quadro pausar o pedido 3",
    }
    (request,) = port.requests
    assert [t["name"] for t in request.tools][2:] == ["pausar", "deixar_seguir"]
    asked = str(request.messages[0]["content"][0]["text"])
    assert "Kenji travou 2 vezes no pedido 3, e a reflexão não resolveu." in asked
    assert "O caminho que ele escolheu agora: Rodar os testes mais uma vez." in asked
    assert "O que fazer: O robô dos recados." in asked
    # Perto do quadro, a pausa; o dev já refletiu de novo, e a decisão continua.
    proposal = await mind.decide(_delivery(_stuck(2, None), BOARD))
    assert proposal == {
        "action": "pause_ticket",
        "params": {"target": "pedido-003"},
        "intent": "pausar o pedido 3: o dev está em laço",
    }
    # A pausa pedida acaba a decisão, e a mesma trava não volta ao modelo.
    proposal = await mind.decide(_delivery(_stuck(2, None, pausa_pedida=True), BOARD))
    assert proposal is not None
    assert proposal["action"] != "pause_ticket"
    assert len(port.requests) == 1
    assert mind.paused == 1
    assert [e for e in telemetry.events() if e.startswith("mind.loop")] == ["mind.loop_paused"]


async def test_deixar_seguir_e_a_falha_nao_pausam_e_a_trava_nova_volta_ao_modelo() -> None:
    port = Scripted(_use("deixar_seguir"), ModelCallError("timeout", "lento"), _use("ligar"))
    mind, _ = _mind(port)
    for reflections in (
        1,
        1,
        2,
        3,
    ):  # a mesma trava (1) não volta; a 2 falha; a 3 erra a ferramenta
        proposal = await mind.decide(_delivery(_stuck(reflections), BOARD))
        assert proposal is not None
        assert proposal["action"] not in ("pause_ticket", "move")
    assert len(port.requests) == 3
    assert mind.paused == 0


async def test_a_mao_aberta_vem_antes_do_laco() -> None:
    port = Scripted(_use("ligar"))
    mind, _ = _mind(port)
    proposal = await mind.decide(_delivery(_hand(), _stuck(1), BOARD))
    assert proposal is not None
    assert proposal["action"] == "phone_hand"
    assert len(port.requests) == 1


def _calling(names: str | None, *, inside: bool) -> dict[str, Any]:
    """A foto do gerente com o chamado do projeto (o M35), dentro ou fora da sala."""
    delivery = _delivery()
    me = delivery["view"]["entities"][0]
    me["attributes"] = {"papel": "gerente", "chamar": names}
    if not inside:
        del me["position"]
    return delivery


async def test_o_chamado_do_projeto_vira_a_convocacao_sem_modelo() -> None:
    port = Scripted()
    mind, _ = _mind(port)
    summon = {
        "action": "summon",
        "params": {"target": "kenji"},
        "intent": "convocar Kenji para o projeto",
    }
    assert await mind.decide(_calling("kenji tiago", inside=False)) == summon
    assert await mind.decide(_calling("kenji", inside=True)) == summon
    assert await mind.decide(_calling(None, inside=False)) is None  # de fora, nada mais vale
    assert port.requests == []


async def test_com_o_teto_do_dia_ou_o_parar_a_mente_nao_convoca() -> None:
    port = Scripted()
    mind, _ = _mind(port)
    for pulse in ({"exceeded": ["day"]}, {"stopped": True}):
        mind.on_budget(pulse)
        assert await mind.decide(_calling("kenji", inside=False)) is None
        inside = await mind.decide(_calling("kenji", inside=True))
        assert inside is not None
        assert inside["action"] != "summon"  # a rotina segue com o resto
    assert port.requests == []
