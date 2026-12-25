"""A mente com rotina do dev do escritório (ADR-0080): a rotina conduz, o modelo trabalha na
oficina numa sessão em segundo plano e responde a quem fala; a entrega sai sem pedido de decisão."""

import copy
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any, cast

import pytest
import yaml

import campsverso_office_campsverso_mind
import campsverso_office_mind as office_mind
from campsverso_adapters import InMemoryBus, MemoryBlobStore, MemoryTelemetry, SqliteMemory
from campsverso_adapters.settings import MindSettings
from campsverso_adapters.workshop_local import LocalWorkshop
from campsverso_adapters.workshop_review import review
from campsverso_contracts.models import CognitionInstructionsPublishedV1, LiveMemoriesV1
from campsverso_controller_runner import instructions, memories
from campsverso_controller_runner.knowledge import KnowledgeLine, subject
from campsverso_controller_runner.main import hands_limits
from campsverso_controller_runner.office_mind import (
    LIMIT_REACHED,
    REPLIES_PER_HOUR,
    REPLY_PAUSE_SECONDS,
    OfficeMind,
    _moved_line,  # pyright: ignore[reportPrivateUsage]
    actions_now,
    brief,
)
from campsverso_controller_runner.runner import load_mind
from campsverso_controller_runner.workshop import WorkshopSession
from campsverso_mind import Memory, MemorySettings, Mind
from campsverso_office_mind import hand_tool as office_hand_tool
from campsverso_office_mind import pause_tool as office_pause_tool
from campsverso_office_mind import reflect_tool as office_reflect_tool
from campsverso_ports import (
    ComputerError,
    Episode,
    HandsJob,
    HandsLimits,
    HandsResult,
    HandsStep,
    HandsWorld,
    ModelCallError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
    Note,
    Workspace,
)

GIT = [
    "git",
    "-c",
    "user.name=Teste",
    "-c",
    "user.email=teste@exemplo",
    "-c",
    "commit.gpgsign=false",
]
TOOLS: list[dict[str, Any]] = [
    {"name": "escrever", "description": "x", "input_schema": {"type": "object", "properties": {}}},
    {"name": "pronto", "description": "x", "input_schema": {"type": "object", "properties": {}}},
]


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


class Routine:
    """A rotina de mentira: trabalha no pedido em fazendo; sem pedido, espera."""

    controller_type = "script"
    controller_id = "script/dev"

    def __init__(self) -> None:
        self.views: list[Mapping[str, Any]] = []
        self.wish: str | None = None  # o que o dev combinou na conversa (ADR-0093)

    def decide(self, view: Mapping[str, Any]) -> Mapping[str, Any]:
        self.views.append(view)
        doing = [e for e in view["entities"] if e.get("attributes", {}).get("estado") == "fazendo"]
        if doing and doing[0]["attributes"].get("mao") is None:  # com a mão levantada, espera
            return {
                "action": "work",
                "params": {"seconds": 60},
                "intent": "trabalhar",
                "workshop": {},
            }
        return {"action": "wait", "params": {"seconds": 60}, "intent": "rotina: esperar"}


SPEAKERS: list[dict[str, Any]] = [
    {
        "entity_id": "gerente",
        "kind": "avatar",
        "position": {"x": 3, "y": 2},
        "attributes": {"papel": "gerente"},
    },
    {
        "entity_id": "kenji",
        "kind": "avatar",
        "position": {"x": 4, "y": 9},
        "attributes": {"papel": "dev"},
    },
]


def _use(name: str, **given: Any) -> dict[str, Any]:
    return {"type": "tool_use", "id": f"t-{name}", "name": name, "input": given}


def _snapshot(
    *,
    heard: list[dict[str, Any]] | None = None,
    estado: str = "fazendo",
    day: int = 1,
    extra: Sequence[dict[str, Any]] = (),
    chosen: Mapping[str, str] | None = None,
    session: int | None = 1,
    **attributes: Any,
) -> dict[str, Any]:
    """A foto do pedido 1 do Tiago. Em "fazendo", com a sessão `session` aberta pelo kernel (o
    M32): a mente dos testes já a pediu (`_mind`), e a sessão começa na primeira decisão."""
    opened = {"sessoes": session, "sessao": session} if session is not None else {}
    ticket = {
        "entity_id": "pedido-001",
        "kind": "ticket",
        "attributes": {
            "numero": 1,
            "titulo": "Testador",
            "descricao": "Rodar os testes.",
            "estado": estado,
            "dono": "tiago",
            **(opened if estado == "fazendo" else {}),
            **(chosen or {}),  # as mãos e o modelo da prancheta (ADR-0089)
            **attributes,
        },
    }
    view: dict[str, Any] = {
        "clock": {"tick": 5, "sim_time": "2026-11-16T10:00:00-03:00", "day": day},
        "self": {"entity_id": "tiago", "position": {"x": 4, "y": 5}},
        "weather": {},
        "entities": [ticket, *extra],
        "containers": [],
    }
    if heard:
        view["heard"] = heard
        view["entities"].extend(SPEAKERS)  # quem fala: o gerente e o outro dev, na sala
    return {
        "avatar_id": "tiago",
        "decision": {"reason": "action_completed"},
        "as_of_tick": 5,
        "view": view,
    }


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    (root / "README.md").write_text("Um repositório de exemplo.\n")
    subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
    subprocess.run([*GIT, "-C", str(root), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(root), "commit", "-q", "-m", "base"], check=True)
    return root


def _mind(
    port: Scripted,
    repo: Path,
    tmp_path: Path,
    memory: Memory | None = None,
    robot_tool: Mapping[str, Any] | None = None,
    hand_tool: Mapping[str, Any] | None = None,
    pause_tool: Mapping[str, Any] | None = None,
    reflect_tool: Mapping[str, Any] | None = None,
    background: bool = True,
    events: list[tuple[str, Mapping[str, Any]]] | None = None,
    model: str = "claude-sonnet-5-5",
    card: str = "Você é o Camps.",
    **extra: Any,
) -> tuple[OfficeMind, list[Mapping[str, Any]], list[str]]:
    proposed: list[Mapping[str, Any]] = []
    steps: list[str] = []

    async def propose(proposal: Mapping[str, Any]) -> None:
        proposed.append(proposal)

    async def publish(kind: str, data: Mapping[str, Any]) -> None:
        if events is not None:
            events.append((kind, data))
        if "tool" in data:
            steps.append(str(data["tool"]))
        elif "robot_id" in data:
            steps.append(f"{kind}:{data['robot_id']}")
        else:  # o fim da sessão (ADR-0089), com as mãos e o motivo
            steps.append(f"fim:{data['harness']}:{data['reason']}")

    shop = WorkshopSession(
        "office-teste",
        "tiago",
        LocalWorkshop(repo, tmp_path / "oficina", python_env=False, python=Path(sys.executable)),
        MemoryBlobStore(),
        lambda diff, clearance: review(diff, [], clearance),
        publish,
    )
    mind = OfficeMind(
        Routine(),
        Mind(
            "office",
            card=card,
            notes="O escritório.",
            tools=(),
            robot_tool=robot_tool,
            hand_tool=hand_tool,
            pause_tool=pause_tool,
            reflect_tool=reflect_tool,
        ),
        port,
        shop,
        controller_id="llm/tiago",
        avatar_id="tiago",
        model=model,
        session_tools=TOOLS,
        session_instructions="Trabalhe.",
        chat_instructions="Responda curto.",
        memory=memory,
        background=background,
        **extra,
    )
    mind.propose = propose
    # O kernel abriu a sessão 1 que a mente pediu (o M32): a primeira decisão a começa.
    mind._open_asked = ("pedido-001", 1)  # pyright: ignore[reportPrivateUsage]
    return mind, proposed, steps


def _closed(close: Mapping[str, Any], **attributes: Any) -> dict[str, Any]:
    """A foto depois de o kernel aplicar o fechamento: a sessão fechada, com o jeito dela."""
    assert close["action"] == "close_session", close
    params = cast(Mapping[str, Any], close["params"])
    session = int(params["session"])
    return _snapshot(
        session=None,
        sessoes=session,
        sessao=None,
        sessao_jeito=params["ending"],
        **attributes,
    )


def _closing(delivery: Mapping[str, Any], close: Mapping[str, Any]) -> dict[str, Any]:
    """A mesma foto depois de o kernel aplicar o fechamento, com as contas dele."""
    assert close["action"] == "close_session", close
    params = cast(Mapping[str, Any], close["params"])
    shown = copy.deepcopy(dict(delivery))
    for entity in shown["view"]["entities"]:
        if entity["entity_id"] != params["target"]:
            continue
        a = entity["attributes"]
        ending = params["ending"]
        failures = int(a.get("falhas") or 0)
        a.update(
            sessao=None,
            sessoes=params["session"],
            sessao_jeito=ending,
            falhas=failures + 1
            if ending == "falha"
            else failures
            if ending == "interrupcao"
            else 0,
            interrupcoes=int(a.get("interrupcoes") or 0) + 1 if ending == "interrupcao" else 0,
        )
    return shown


async def _decide(mind: OfficeMind, delivery: Mapping[str, Any]) -> dict[str, Any]:
    """A decisão que não pode ser nenhuma."""
    decided = await mind.decide(delivery)
    assert decided is not None
    return decided


async def _through(mind: OfficeMind, delivery: Mapping[str, Any]) -> Any:
    """A decisão fora do mundo vivo e, se ela é o fechamento, o que vem depois dele."""
    result = await mind.decide(delivery)
    if result is not None and result["action"] == "close_session":
        result = await mind.decide(_closing(delivery, result))
    return result


async def _then(mind: OfficeMind, close: Mapping[str, Any], **attributes: Any) -> Any:
    """O que a mente propõe quando a foto mostra a sessão fechada: a entrega, a mão, a fala."""
    return await mind.decide(_closed(close, **attributes))


async def test_o_modelo_trabalha_na_oficina_e_a_entrega_sai_sozinha(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted(
        [
            {"type": "thinking", "thinking": "vou escrever", "signature": "s"},
            _use("escrever", path="tools/testador.py", content="OK = 1\n"),
        ],
        [_use("pronto", resumo="Escrevi o testador.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path)
    first = await mind.decide(_snapshot())
    assert first is not None
    assert (first["action"], first["intent"]) == (
        "work",
        "pensando no pedido 1 (claude-sonnet-5-5)",
    )
    assert "workshop" not in first  # a sessão fixa do script não sai
    assert mind._task is not None  # pyright: ignore[reportPrivateUsage]
    await mind._task  # pyright: ignore[reportPrivateUsage]
    (close,) = proposed  # o fechamento sai primeiro (o M32), com a medida da sessão
    assert close["params"]["ending"] == "pronto"
    assert (close["params"]["session"], close["params"]["harness"]) == (1, "api")
    assert len(close["params"]["diff_sha256"]) == 64
    assert "note" not in close["params"]
    deliver = await _then(mind, close)  # e a entrega, quando a foto o mostra
    assert deliver["action"] == "deliver"
    assert deliver["intent"] == "entregar o pedido 1: Escrevi o testador."
    assert deliver["params"]["patch"]["files"] == ["tools/testador.py"]
    assert steps == ["escrever", "pronto", "fim:api:pronto"]  # o fim da sessão (ADR-0089)
    # O pedido da sessão leva o do quadro, o ticket para a guarda e o resultado da ferramenta.
    assert "Pedido 1: Testador" in port.requests[0].messages[0]["content"][0]["text"]
    assert {r.ticket_id for r in port.requests} == {"pedido-001"}
    assert port.requests[1].messages[-1]["content"][0]["type"] == "tool_result"


async def test_fora_do_mundo_vivo_o_mundo_espera_a_sessao(repo: Path, tmp_path: Path) -> None:
    """Os testes e a fita do escritório (`background=False`): a sessão roda dentro da decisão, e a
    entrega com o patch é a própria decisão; a mesma fita reproduz o mesmo dia (20/nov)."""
    port = Scripted(
        [_use("escrever", path="tools/testador.py", content="OK = 1\n")],
        [_use("pronto", resumo="Escrevi o testador.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path, background=False)
    close = await mind.decide(_snapshot())
    assert close is not None
    assert close["action"] == "close_session"  # a decisão é o fechamento, e depois a entrega
    deliver = await _then(mind, close)
    assert deliver is not None
    assert deliver["action"] == "deliver"
    assert deliver["params"]["patch"]["files"] == ["tools/testador.py"]
    assert steps == ["escrever", "pronto", "fim:api:pronto"]
    assert not mind.working
    assert proposed == []  # nada sai por fora da decisão
    assert mind.sessions == 1


async def test_o_dev_combina_na_conversa_e_a_rotina_faz(repo: Path, tmp_path: Path) -> None:
    """ADR-0093, decisão 10: o dev convocado, à noite, sem pedido: o gerente diz que ele pode ir, e
    ele responde e vai. A ferramenta só oferece o que cabe agora."""
    go = {"type": "tool_use", "id": "t-agir", "name": "agir", "input": {"acao": "ir_para_casa"}}
    port = Scripted([{"type": "text", "text": "Valeu, até amanhã!"}, go])
    mind, _, _ = _mind(port, repo, tmp_path)
    me = {"entity_id": "tiago", "kind": "avatar", "attributes": {"papel": "dev"}}
    summoned = {**me, "attributes": {"papel": "dev", "convocado_por": "gerente"}}
    switch = {"entity_id": "interruptor", "kind": "light_switch", "attributes": {"acesa": True}}
    heard = [
        {"tick": 4, "avatar_id": "gerente", "text": "Pode ir para casa.", "listener_id": "tiago"}
    ]
    reply = await mind.decide(_snapshot(heard=heard, estado="a_fazer", extra=[summoned, switch]))
    assert reply is not None
    assert reply["params"] == {"text": "Valeu, até amanhã!", "to": "gerente"}
    routine = cast(Routine, mind._script)  # pyright: ignore[reportPrivateUsage]
    assert routine.wish == "go_home"
    (tool,) = port.requests[0].tools
    offered = tool["input_schema"]["properties"]["acao"]["enum"]
    assert offered == ["apagar_luz", "cafe", "ir_para_casa", "tv", "videogame"]


async def test_com_pedido_em_andamento_nao_ha_pausa_e_so_quem_foi_convocado_vai_para_casa(
    repo: Path, tmp_path: Path
) -> None:
    me = {"entity_id": "tiago", "kind": "avatar", "attributes": {"papel": "dev"}}
    working = _snapshot(extra=[me])["view"]
    assert actions_now(working, working=False) == {}  # pedido em fazendo e luz nenhuma
    free = _snapshot(estado="a_fazer", extra=[me])["view"]
    assert set(actions_now(free, working=False)) == {"cafe", "tv", "videogame"}
    assert actions_now(free, working=True) == {}
    summoned = {**me, "attributes": {"papel": "dev", "convocado_por": "gerente"}}
    called = _snapshot(extra=[summoned])["view"]  # convocado para o pedido em fazendo (24/dez)
    assert actions_now(called, working=False) == {}
    assert set(actions_now(_snapshot(estado="a_fazer", extra=[summoned])["view"], False)) == {
        "cafe",
        "ir_para_casa",
        "tv",
        "videogame",
    }


async def test_quem_fala_com_o_dev_recebe_a_resposta_do_modelo(repo: Path, tmp_path: Path) -> None:
    port = Scripted(
        [{"type": "text", "text": "Tudo certo, já estou\\n nisso."}],
        ModelCallError("server", "caiu"),
    )
    mind, _, _ = _mind(port, repo, tmp_path)
    heard = [
        {"tick": 4, "avatar_id": "gerente", "text": "Como vai o testador?", "listener_id": "tiago"}
    ]
    reply = await mind.decide(_snapshot(heard=heard, estado="a_fazer"))
    assert reply == {
        "action": "say",
        "params": {"text": "Tudo certo, já estou\\n nisso.", "to": "gerente"},
        "intent": "responder a quem falou comigo",
    }
    assert "Como vai o testador?" in port.requests[0].messages[0]["content"][0]["text"]
    fallback = await mind.decide(_snapshot(heard=heard, estado="a_fazer"))
    assert fallback is not None
    assert fallback["action"] == "wait"  # o modelo caiu: a rotina decide


async def test_o_dev_nunca_responde_a_outro_dev_com_o_modelo(repo: Path, tmp_path: Path) -> None:
    # Na terça, 24/nov, o Tiago e o Kenji se responderam por seis horas, uma fala a cada 1,5 s,
    # até o teto total desligar as mentes (a emenda de 28/nov da ADR-0093).
    port = Scripted([{"type": "text", "text": "Combinado."}])
    mind, _, _ = _mind(port, repo, tmp_path)
    heard = [{"tick": 4, "avatar_id": "kenji", "text": "Até já, Tiago!", "listener_id": "tiago"}]
    proposal = await mind.decide(_snapshot(heard=heard, estado="a_fazer"))
    assert port.requests == []  # nenhuma chamada ao modelo
    assert proposal is not None
    assert proposal["action"] == "wait"
    to_all = [{"tick": 4, "avatar_id": "kenji", "text": "Hora do almoço.", "listener_id": None}]
    await mind.decide(_snapshot(heard=to_all, estado="a_fazer"))
    assert port.requests == []


def _at(hhmm: str, heard: list[dict[str, Any]]) -> dict[str, Any]:
    delivery = _snapshot(heard=heard, estado="a_fazer")
    delivery["view"]["clock"]["sim_time"] = f"2026-11-16T{hhmm}:00-03:00"
    return delivery


async def test_o_fusivel_da_conversa_segura_as_respostas_numa_hora(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted(*[[{"type": "text", "text": "Sim."}]] * (REPLIES_PER_HOUR + 1))
    telemetry = MemoryTelemetry()
    mind, _, _ = _mind(port, repo, tmp_path, telemetry=telemetry)
    asked = [{"tick": 4, "avatar_id": "gerente", "text": "Tudo certo?", "listener_id": "tiago"}]
    for minute in range(REPLIES_PER_HOUR):
        reply = await mind.decide(_at(f"10:{minute:02d}", asked))
        assert reply is not None
        assert reply["params"]["text"] == "Sim."
    blown = await mind.decide(_at("10:30", asked))
    assert blown is not None
    assert blown["action"] == "wait"
    assert len(port.requests) == REPLIES_PER_HOUR
    assert "mind.reply_fuse" in telemetry.events("warning")
    # A trava atingida vira um fato (o passo 6 do M29), uma vez por disparo, sem a fala de ninguém.
    limits = [e for e in mind.drain_events() if e["type"] == LIMIT_REACHED]
    assert [e["data"] for e in limits] == [
        {
            "limit": "respostas_dev",
            "who": "tiago",
            "outcome": "rotina",
            "threshold": REPLIES_PER_HOUR,
            "value": REPLIES_PER_HOUR,
        }
    ]
    await mind.decide(_at("10:31", asked))
    assert not [e for e in mind.drain_events() if e["type"] == LIMIT_REACHED]
    back = await mind.decide(_at("11:00", asked))  # uma hora depois da primeira resposta
    assert back is not None
    assert back["params"]["text"] == "Sim."


async def test_depois_de_uma_falha_a_rotina_responde_por_um_tempo(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted(ModelCallError("auth", "sem crédito"), [{"type": "text", "text": "Voltei."}])
    mind, _, _ = _mind(port, repo, tmp_path)
    asked = [{"tick": 4, "avatar_id": "gerente", "text": "Tudo certo?", "listener_id": "tiago"}]
    await mind.decide(_at("10:00", asked))
    for hhmm in ("10:01", "10:05", "10:09"):
        await mind.decide(_at(hhmm, asked))
    assert len(port.requests) == 1  # na pausa, nenhuma chamada
    reply = await mind.decide(_at(f"10:{REPLY_PAUSE_SECONDS // 60:02d}", asked))
    assert reply is not None
    assert reply["params"]["text"] == "Voltei."


async def test_a_sessao_que_nao_chega_ao_pronto_vira_uma_fala(repo: Path, tmp_path: Path) -> None:
    port = Scripted(*[[{"type": "text", "text": "hum"}]] * 3)
    mind, proposed, _ = _mind(port, repo, tmp_path)
    await mind.decide(_snapshot())
    assert mind._task is not None  # pyright: ignore[reportPrivateUsage]
    await mind._task  # pyright: ignore[reportPrivateUsage]
    (close,) = proposed
    assert close["params"]["ending"] == "falha"
    note = close["params"]["note"]  # a nota mecânica: o motivo e o que a sessão disse
    assert note["mechanical"] is True
    assert note["did"] == "A sessão 1 acabou: sem ferramenta."
    assert "Não consegui terminar" in note["tried"]
    said = await _then(mind, close, falhas=1)
    assert said["action"] == "say"
    assert said["params"]["text"] == "Não consegui terminar o pedido 1: sem ferramenta."
    assert mind.failed == {"pedido-001"}
    again = await mind.decide(_closed(close, falhas=1))
    assert again is not None
    assert again["action"] == "work"  # a rotina trabalha, sem recomeçar a sessão
    assert mind.sessions == 1


def _later(minutes: int, snapshot: dict[str, Any] | None = None) -> dict[str, Any]:
    """A foto do pedido (ou a dada), `minutes` minutos depois das 10:00."""
    snapshot = snapshot or _snapshot()
    hour, minute = divmod(minutes, 60)
    snapshot["view"]["clock"]["sim_time"] = f"2026-11-16T{10 + hour:02d}:{minute:02d}:00-03:00"
    return snapshot


async def test_o_pedido_que_falhou_volta_a_oficina_tres_vezes(repo: Path, tmp_path: Path) -> None:
    """12/dez: a sessão que não chega à entrega volta sozinha depois de 10, 30 e 60 minutos do
    mundo; na quarta falha seguida, o dev para e diz. As falhas seguidas são do pedido, no kernel
    (o M32), e a espera conta de quando a foto mostrou o fechamento."""
    port = Scripted(*[[{"type": "text", "text": "hum"}]] * 12)
    telemetry = MemoryTelemetry()
    mind, proposed, _ = _mind(port, repo, tmp_path, telemetry=telemetry)
    minute = 0
    await mind.decide(_later(minute))
    await _finish(mind)
    for failures, wait in enumerate((10, 30, 60), start=1):
        close = proposed[-1]
        assert close["params"]["ending"] == "falha"
        said = await _decide(mind, _later(minute, _closed(close, falhas=failures)))
        assert said["action"] == "say"  # o que a sessão disse sai depois do fechamento
        early = await _decide(mind, _later(minute + wait - 1, _closed(close, falhas=failures)))
        assert early["action"] == "work"  # antes da hora: a rotina, sem sessão
        opened = await _decide(mind, _later(minute + wait, _closed(close, falhas=failures)))
        assert opened["action"] == "open_session"
        assert opened["intent"] == f"abrir a sessão {failures + 1} do pedido 1"
        minute += wait
        await mind.decide(_later(minute, _snapshot(session=failures + 1, falhas=failures)))
        await _finish(mind)
    assert mind.sessions == 4
    close = proposed[-1]
    await mind.decide(_later(minute, _closed(close, falhas=4)))  # a fala da sessão
    stuck = await _decide(mind, _later(minute + 600, _closed(close, falhas=4)))
    assert stuck["params"]["text"] == (
        "Parei: o pedido 1 falhou 4 vezes seguidas. Fico neste pedido até o gerente decidir."
    )
    later = await _decide(mind, _later(minute + 700, _closed(close, falhas=4)))
    assert later["action"] == "work"  # dito uma vez; a rotina segue, sem sessão
    assert mind.sessions == 4
    assert telemetry.events("warning").count("mind.session_retry") == 3


async def test_o_teto_estourado_desliga_a_mente_e_o_dev_avisa_uma_vez(
    repo: Path, tmp_path: Path
) -> None:
    """ADR-0080, decisão 15: no escritório, o teto do dia desliga a mente, a rotina conduz e o dev
    avisa uma vez; o teto subido a liga de novo. O teto de um pedido para a sessão dele."""
    port = Scripted()
    mind, _, _ = _mind(port, repo, tmp_path)
    limits = {"usd_per_sim_day": 3.0, "usd_total": 30.0}
    mind.on_budget({"type": "campsverso.live.budget.v1", "limits": limits, "exceeded": ["day"]})
    said = await mind.decide(_snapshot(estado="a_fazer"))
    assert said == {
        "action": "say",
        "params": {"text": "Fiquei sem bateria: não consigo mais programar hoje."},
        "intent": "avisar sobre o pedido",
    }
    routine = await mind.decide(_snapshot(session=None))  # com pedido: a rotina, sem modelo
    assert routine is not None
    assert routine["action"] == "work"
    assert port.requests == []
    assert mind.sessions == 0
    mind.on_budget({"type": "campsverso.live.budget.v1", "limits": limits, "exceeded": []})
    assert not mind.off


def _other_ticket() -> dict[str, Any]:
    """A foto com outro pedido em fazendo, o 2."""
    snapshot = _snapshot()
    ticket = snapshot["view"]["entities"][0]
    ticket["entity_id"] = "pedido-002"
    ticket["attributes"]["numero"] = 2
    return snapshot


async def test_o_teto_de_um_pedido_para_so_a_sessao_dele(repo: Path, tmp_path: Path) -> None:
    """O plano do M32, §7: até 13/dez, o teto de um pedido ligava o freio da mente inteira, e toda
    sessão seguinte, de qualquer pedido, parava no primeiro passo."""
    port = Scripted(
        [_use("escrever", path="tools/b.py", content="B = 1\n")],
        [_use("pronto", resumo="Escrevi o b.")],
    )
    mind, proposed, _ = _mind(port, repo, tmp_path)
    limits = {"usd_per_sim_day": 3.0, "usd_total": 30.0}
    await mind.decide(_snapshot())
    mind.on_budget(
        {"type": "campsverso.live.budget.v1", "limits": limits, "exceeded": ["pedido-001"]}
    )
    await _finish(mind, proposed)
    close, said = proposed
    assert close["params"]["ending"] == "interrupcao"  # o pedido 1 parou no teto dele
    assert said["params"]["text"] == "Parei o pedido 1: o teto de gasto dele estourou."
    again = await mind.decide(_closing(_snapshot(), close))
    assert again is not None
    assert again["action"] == "park_ticket"  # o M32, §5: o dev estaciona o pedido no teto
    assert again["params"]["limit"] == "teto_do_pedido"
    assert again["params"]["reason"].startswith("O teto de gasto do pedido 1 estourou")
    waiting = await mind.decide(_closing(_snapshot(), close))
    assert waiting is not None
    assert waiting["action"] == "wait"  # uma vez só, à espera do kernel
    assert mind.sessions == 1  # e não volta à oficina enquanto o teto dele estiver estourado
    other = _other_ticket()
    mind._open_asked = ("pedido-002", 1)  # pyright: ignore[reportPrivateUsage]
    await mind.decide(other)
    await _finish(mind, proposed, other)
    assert proposed[-1]["action"] == "deliver"  # o pedido 2 trabalha normalmente
    assert proposed[-1]["params"]["patch"]["files"] == ["tools/b.py"]


async def test_o_pedido_arquivado_no_meio_para_a_sessao_sem_entrega(
    repo: Path, tmp_path: Path
) -> None:
    """O cancelar (ADR-0103, decisão 14): o gerente arquiva o pedido em "fazendo", a sessão para
    no próximo passo, o dev diz, e o pedido não volta à oficina."""
    port = Scripted(
        [_use("escrever", path="tools/a.py", content="A = 1\n")],
        [_use("pronto", resumo="Escrevi o a.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path)
    await mind.decide(_snapshot())
    mind.observe(_snapshot(estado="arquivado"))  # o gerente arquivou antes do primeiro passo
    await _finish(mind)
    assert proposed == [
        {
            "action": "say",
            "params": {"text": "O pedido 1 foi arquivado: parei o trabalho nele."},
            "intent": "avisar sobre o pedido",
        }
    ]
    assert "pronto" not in steps
    assert mind.failed == set()
    await mind.decide(_snapshot(estado="arquivado"))
    assert mind.sessions == 1
    assert mind._closing is None  # pyright: ignore[reportPrivateUsage]  # o kernel já fechou


class _Delivering:
    """A rotina no fim do tempo simulado do pedido: propõe a entrega sem patch."""

    controller_type = "script"
    controller_id = "script/dev"

    def decide(self, view: Mapping[str, Any]) -> Mapping[str, Any]:
        return {"action": "deliver", "params": {}, "intent": "entregar o pedido 1"}


async def test_com_a_mente_a_rotina_nao_entrega_sem_patch(repo: Path, tmp_path: Path) -> None:
    """O plano do M32, §7: o pedido que falhou, ou com a mente desligada, não sai "entregue" sem
    código; o dev fica pensando, à espera da oficina."""
    port = Scripted(*[[{"type": "text", "text": "hum"}]] * 3)
    mind, proposed, _ = _mind(port, repo, tmp_path)
    await mind.decide(_snapshot())
    await _finish(mind, proposed)
    closed = _closing(_snapshot(), proposed[0])
    assert mind.failed == {"pedido-001"}
    mind._script = _Delivering()  # pyright: ignore[reportPrivateUsage, reportAttributeAccessIssue]
    waiting = await mind.decide(closed)
    assert waiting == {
        "action": "wait",
        "params": {"seconds": 60},
        "intent": "pensando no pedido 1: a entrega só sai da oficina",
    }
    limits = {"usd_per_sim_day": 3.0, "usd_total": 30.0}
    mind.on_budget({"type": "campsverso.live.budget.v1", "limits": limits, "exceeded": ["day"]})
    said = await mind.decide(closed)
    assert said is not None
    assert said["action"] == "say"
    off = await mind.decide(closed)  # desligada, a rotina conduz, sem entregar sem patch
    assert off is not None
    assert off["action"] == "wait"


async def test_o_freio_do_telefone_desliga_a_mente_ate_religar(repo: Path, tmp_path: Path) -> None:
    """O M29: o `/parar` puxa o freio na guarda, e o sinal dela traz `stopped`; a mente desliga
    como no teto, o dev diz por que, e o `/religar` a liga de novo."""
    port = Scripted()
    mind, _, _ = _mind(port, repo, tmp_path)
    pulse: dict[str, Any] = {
        "type": "campsverso.live.budget.v1",
        "limits": {"usd_per_sim_day": 3.0, "usd_total": 30.0},
        "exceeded": [],
        "stopped": True,
    }
    mind.on_budget(pulse)
    assert mind.off
    said = await mind.decide(_snapshot(estado="a_fazer"))
    assert said is not None
    assert said["params"]["text"] == (
        "O gerente pediu para eu parar: sigo só na rotina até ele religar."
    )
    routine = await mind.decide(_snapshot(session=None))
    assert routine is not None
    assert routine["action"] == "work"
    assert port.requests == []
    mind.on_budget(pulse | {"stopped": False})
    assert not mind.off


# ---------------------------------------------------------------- a memória (o plano do M24, §2.3)

ROOT = Path(__file__).resolve().parents[3]
LESSON = {
    "id": "",
    "statement": "O gerente devolve o pedido que não cobre o caso vazio.",
    "confidence": 0.7,
    "evidence": ["o pedido 1, devolvido às 17:00"],
    "status": "new",
    "reason": "",
}


def _memory(*, sharing: bool = False) -> Memory:
    """A memória do dev com o perfil do escritório, e o dia 1 com um pedido devolvido."""
    profile = load_mind("tiago_escritorio").memory
    assert profile is not None
    settings = MemorySettings(profile=profile.sharing(sharing))
    memory = Memory(SqliteMemory(":memory:"), "tiago", settings)
    memory.port.record(
        Episode(100, 1, "17:00 gerente devolveu o pedido 1: falta o caso vazio", 9, "returned")
    )
    return memory


def test_o_perfil_do_escritorio_tem_o_tick_e_as_ferramentas_do_escritorio() -> None:
    profile = load_mind("tiago_escritorio").memory
    assert profile is not None
    office = ROOT / "cartridges/office/sim/src/campsverso_office_sim/data/office.yaml"
    sim = yaml.safe_load(office.read_text(encoding="utf-8"))
    assert profile.tick_seconds == sim["clock"]["tick_seconds"]
    assert not profile.places
    assert profile.note_tool is not None
    assert profile.note_tool["name"] == "anotar"
    assert profile.review_tool is not None
    assert profile.review_tool["name"] == "revisar"
    # A rotina inteira fica quieta: cada ação do escritório que ela faz está na lista.
    assert {"work", "coffee", "lunch", "videogame"} <= profile.quiet_actions
    assert set(profile.quiet_actions) <= set(sim["actions"]) | {"move", "wait", "say"}


async def test_ao_chegar_o_dev_reve_a_vespera_e_a_sessao_comeca_com_a_memoria(
    repo: Path, tmp_path: Path
) -> None:
    memory = _memory()
    port = Scripted(
        [
            _use(
                "revisar",
                summary="O gerente devolveu o pedido 1.",
                plan="Cobrir o caso vazio.",
                beliefs=[LESSON],
            )
        ],
        [_use("anotar", texto="O gerente sempre pede o caso vazio.")],
        [_use("escrever", path="tools/testador.py", content="OK = 1\n")],
        [_use("pronto", resumo="Escrevi o testador.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path, memory)
    await mind.decide(_snapshot(day=2))
    await _finish(mind, proposed, _snapshot(day=2))
    assert mind.reviews == 1
    review_request, opening = port.requests[0], port.requests[1]
    assert review_request.purpose == "reflection"
    assert [t["name"] for t in review_request.tools] == ["revisar"]
    assert "Dia 1. O que aconteceu, na ordem:" in review_request.messages[0]["content"][0]["text"]
    # A sessão espera a revisão e abre com a memória antes do pedido; anotar é dela.
    text = opening.messages[0]["content"][0]["text"]
    assert text.startswith("## O que você lembra\nDia 1, na revisão: O gerente devolveu")
    assert "Plano: Cobrir o caso vazio." in text
    assert "O gerente devolve o pedido que não cobre o caso vazio." in text
    assert text.index("## O que você lembra") < text.index("Pedido 1: Testador")
    assert "anotar" in [t["name"] for t in opening.tools]
    assert steps == ["escrever", "pronto", "fim:api:pronto"]  # a anotação não passa pela oficina
    assert proposed[-1]["action"] == "deliver"
    (note,) = memory.port.notes(2)
    assert note.text == "O gerente sempre pede o caso vazio."
    (line,) = memory.port.episodes(2)
    assert line.text.startswith(
        "10:00 trabalhei no pedido 1 na oficina com as ferramentas de sempre"
        " (claude-sonnet-5-5), em "
    )
    assert line.text.endswith("passos; terminei: Escrevi o testador.")
    kinds = [e["type"] for e in mind.drain_events()]
    assert kinds == [
        "campsverso.memory.reflected.v1",
        "campsverso.memory.belief.formed.v1",
        "campsverso.memory.noted.v1",
        "campsverso.cognition.instructions.published.v1",  # as instruções, ao subir (o M34)
    ]
    # No mesmo dia, nada a rever de novo.
    await mind.decide(_snapshot(day=2, estado="aceito"))
    assert mind.reviews == 1


async def test_com_o_fos_as_regras_e_o_que_vale_para_todos(repo: Path, tmp_path: Path) -> None:
    """O M36 (ADR-0107): as regras da casa entram na sessão, e a revisão da manhã pode propor uma
    lição, que vai à Revisão."""
    heard: list[Mapping[str, Any]] = []

    async def fos(_: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        heard.append(message)
        rules = [{"summary": "Nada sai sem teste."}] if message["op"] == "rules" else []
        return {"ok": True, "items": rules}

    bus = InMemoryBus()
    await bus.answer(subject("w", "tiago"), fos)
    memory = _memory(sharing=True)
    found = {"title": "O caso vazio", "text": "O gerente devolve sem ele."}
    port = Scripted(
        [_use("revisar", summary="Um dia.", plan="", beliefs=[LESSON], para_todos=found)],
        [_use("escrever", path="tools/testador.py", content="OK = 1\n")],
        [_use("pronto", resumo="Escrevi o testador.")],
    )
    line = KnowledgeLine(bus, "w", "tiago")
    mind, proposed, _ = _mind(port, repo, tmp_path, memory, knowledge=line)
    await mind.decide(_snapshot(day=2))
    await _finish(mind, proposed, _snapshot(day=2))
    review, opening = port.requests[0], port.requests[1]
    schema = review.tools[0]["input_schema"]
    assert "para_todos" in schema["required"]
    assert "`para_todos`" in str(review.system)
    assert str(opening.system).count("- Nada sai sem teste.") == 1
    assert "FOS 9000" in str(opening.system)
    assert {m["op"] for m in heard} == {"rules", "propose"}
    assert next(m["title"] for m in heard if m["op"] == "propose") == "O caso vazio"
    shown = [e["data"]["parts"] for e in mind.drain_events() if "instructions" in e["type"]]
    assert [p["name"] for p in shown[-1]][-2:] == ["fos", "regras"]


async def test_a_revisao_que_falha_nao_segura_o_trabalho(repo: Path, tmp_path: Path) -> None:
    memory = _memory()
    port = Scripted(ModelCallError("server", "caiu"), [_use("pronto", resumo="Feito.")])
    mind, proposed, _ = _mind(port, repo, tmp_path, memory)
    await mind.decide(_snapshot(day=2))
    await _finish(mind, proposed, _snapshot(day=2))
    assert mind.reviews == 0
    assert proposed[-1]["action"] == "deliver"
    opening = port.requests[1].messages[0]["content"][0]["text"]
    assert "Dia 1, na revisão" not in opening  # sem revisão, a memória ainda vem, sem o resumo
    assert "17:00 gerente devolveu" not in opening  # os momentos são só os de hoje
    assert len(port.requests) == 2  # e não tenta de novo no mesmo dia


async def test_a_conversa_leva_a_memoria(repo: Path, tmp_path: Path) -> None:
    memory = _memory()
    port = Scripted([{"type": "text", "text": "Já vi o caso vazio."}])
    mind, _, _ = _mind(port, repo, tmp_path, memory)
    heard = [{"tick": 4, "avatar_id": "gerente", "text": "E o caso vazio?", "listener_id": "tiago"}]
    mind._review_day = 1  # pyright: ignore[reportPrivateUsage]  # sem revisão neste teste
    reply = await mind.decide(_snapshot(heard=heard, estado="a_fazer"))
    assert reply is not None
    assert reply["action"] == "say"
    asked = port.requests[0].messages[0]["content"][0]["text"]
    assert asked.startswith("## O que você lembra")
    assert asked.index("## O que você lembra") < asked.index("E o caso vazio?")


# ---------------------------------------------------------------- a bancada (o plano do M24, §4)

ROBOT = {
    "entity_id": "robo-eco",
    "kind": "robot",
    "position": {"x": 7, "y": 4},
    "attributes": {"nome": "eco", "modulo": "tools.eco", "descricao": "Repete os argumentos."},
}


async def test_o_dev_chama_o_robo_da_bancada_na_oficina(repo: Path, tmp_path: Path) -> None:
    (repo / "tools").mkdir()
    (repo / "tools" / "__init__.py").write_text("")
    (repo / "tools" / "eco.py").write_text("import sys\n\nprint('eco:', *sys.argv[1:])\n")
    subprocess.run([*GIT, "-C", str(repo), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(repo), "commit", "-q", "-m", "eco"], check=True)
    template = load_mind("tiago_escritorio").robot_tool
    assert template is not None
    port = Scripted(
        [_use("chamar_robo", nome="eco", argumentos=["tools", "tests"])],
        [_use("chamar_robo", nome="sumido", argumentos=[])],
        [_use("pronto", resumo="Chamei o eco.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path, robot_tool=template)
    await mind.decide(_snapshot(extra=[ROBOT]))
    await _finish(mind, proposed, _snapshot(extra=[ROBOT]))
    offered = {t["name"]: t for t in port.requests[0].tools}
    bench = offered["chamar_robo"]
    assert bench["input_schema"]["properties"]["nome"]["enum"] == ["eco"]
    assert "eco: Repete os argumentos." in bench["description"]
    first = port.requests[1].messages[-1]["content"][0]
    assert first["type"] == "tool_result"
    assert "eco: tools tests" in first["content"]
    second = port.requests[2].messages[-1]["content"][0]
    assert second["is_error"] is True
    assert "não há robô 'sumido' na bancada" in second["content"]
    called = steps.index("campsverso.workshop.robot_called.v1:robo-eco")
    assert steps[called - 1] == "campsverso.workshop.robot_started.v1:robo-eco"  # antes de rodar
    assert proposed[-1]["action"] == "deliver"


async def test_sem_robo_na_bancada_nao_ha_chamar_robo(repo: Path, tmp_path: Path) -> None:
    template = load_mind("tiago_escritorio").robot_tool
    port = Scripted([_use("pronto", resumo="Nada.")])
    mind, _, _ = _mind(port, repo, tmp_path, robot_tool=template)
    await mind.decide(_snapshot())
    assert mind._task is not None  # pyright: ignore[reportPrivateUsage]
    await mind._task  # pyright: ignore[reportPrivateUsage]
    assert "chamar_robo" not in {t["name"] for t in port.requests[0].tools}


# ---------------------------------------------------------------- as mãos (ADR-0089)


class FakeHands:
    """Umas mãos de fora de mentira: escrevem um arquivo, mostram um passo e terminam."""

    def __init__(self, harness: str = "claude_code") -> None:
        self.harness = harness
        self.jobs: list[HandsJob] = []

    async def run(self, space: Workspace, job: HandsJob, world: HandsWorld) -> HandsResult:
        self.jobs.append(job)
        (space.root / "ola.py").write_text("print('olá')\n")
        await world.step(HandsStep("Write", "Write: ola.py", True, 12, "ola.py"))
        return HandsResult(True, f"Escrevi o ola.py pelo {self.harness}.", 3, 1, "pronto", 0.42)


class DownHands(FakeHands):
    """Mãos num computador que está fora do ar nas primeiras vezes (o Colima desligado)."""

    def __init__(self, failures: int) -> None:
        super().__init__()
        self.failures = failures

    async def run(self, space: Workspace, job: HandsJob, world: HandsWorld) -> HandsResult:
        if self.failures > 0:
            self.failures -= 1
            raise ComputerError("docker network create: failed to connect to the docker API")
        return await super().run(space, job, world)


def _minute(minutes: int) -> dict[str, Any]:
    snapshot = _snapshot(chosen={"maos": "claude_code"})
    clock = snapshot["view"]["clock"]
    clock["sim_time"] = f"2026-11-16T10:{minutes:02d}:00-03:00"
    return snapshot


async def test_o_computador_fora_do_ar_nao_vira_falha_e_o_dev_tenta_de_novo(
    repo: Path, tmp_path: Path
) -> None:
    """ADR-0100, decisão 5, e o M32: o erro do computador é uma interrupção, não uma falha. A
    sessão fecha com a nota mecânica, o dev diz uma vez e tenta de novo depois de 1 e de 2
    minutos do mundo; quando o computador volta, a sessão anda como sempre."""
    hands = DownHands(failures=2)
    mind, _, _ = _mind(Scripted(), repo, tmp_path, background=False, hands={"claude_code": hands})
    close = await mind.decide(_minute(0))
    assert close is not None
    assert close["params"]["ending"] == "interrupcao"
    assert close["params"]["note"] == {"did": "O computador do dev não ligou.", "mechanical": True}
    closed = _closing(_minute(0), close)
    said = await mind.decide(closed)
    assert said is not None
    assert said["params"]["text"].startswith("Não consegui abrir o meu computador para o pedido 1")
    assert mind.failed == set()
    assert (await mind.decide(closed) or {})["action"] == "work"  # dentro da espera
    opened = await mind.decide(_later_minute(closed, 1))
    assert opened is not None
    assert opened["action"] == "open_session"
    second = await mind.decide(_opened(_minute(1), 2, interrupcoes=1))
    assert second is not None
    assert second["params"]["ending"] == "interrupcao"
    closed = _closing(_opened(_minute(1), 2, interrupcoes=1), second)
    quiet = await mind.decide(closed)  # a segunda só espera, sem outra fala: agora 2 minutos
    assert quiet is not None
    assert quiet["action"] == "work"
    assert mind.sessions == 2
    assert (await mind.decide(_later_minute(closed, 2)) or {})["action"] == "work"
    assert (await mind.decide(_later_minute(closed, 3)) or {})["action"] == "open_session"
    deliver = await _through(mind, _opened(_minute(3), 3, interrupcoes=2))
    assert deliver is not None
    assert deliver["action"] == "deliver"
    assert mind.sessions == 3
    assert mind.failed == set()


async def test_passado_o_tamanho_do_pedido_a_sessao_interrompida_volta(
    repo: Path, tmp_path: Path
) -> None:
    """24/dez, no ensaio da tela da ficha: o pedido P (15 minutos simulados) passou do tamanho
    durante sessões interrompidas pelo provedor, e a rotina passou a propor a entrega. A mente não
    entrega sem patch, mas também não abria sessão nova: o dev ficou pensando para sempre. Agora a
    entrega da rotina conta como trabalho enquanto o pedido está na oficina: dentro da espera, ele
    pensa; depois dela, abre a sessão."""
    hands = DownHands(failures=1)
    mind, _, _ = _mind(Scripted(), repo, tmp_path, background=False, hands={"claude_code": hands})
    close = await mind.decide(_minute(0))
    assert close is not None
    assert close["params"]["ending"] == "interrupcao"
    closed = _closing(_minute(0), close)
    await mind.decide(closed)  # a fala da primeira interrupção
    mind._script = _Delivering()  # pyright: ignore[reportPrivateUsage, reportAttributeAccessIssue]
    waiting = await mind.decide(closed)
    assert waiting == {
        "action": "wait",
        "params": {"seconds": 60},
        "intent": "pensando no pedido 1: a entrega só sai da oficina",
    }
    opened = await mind.decide(_later_minute(closed, 1))
    assert opened is not None
    assert opened["action"] == "open_session"
    deliver = await _through(mind, _opened(_minute(1), 2, interrupcoes=1))
    assert deliver is not None
    assert deliver["action"] == "deliver"
    assert deliver["params"]["patch"] is not None
    assert mind.sessions == 2


async def test_cada_entrega_tem_o_nome_dela(repo: Path, tmp_path: Path) -> None:
    """24/dez, no ensaio: a Mei, depois do Rafael, gravou o patch por cima do dele, porque o nome
    só tinha a base e o contador da mente. O nome leva o dev e a sessão que o kernel conta, e a
    mente que recomeça não repete."""
    port = Scripted(
        [_use("escrever", path="tools/testador.py", content="OK = 1\n")],
        [_use("pronto", resumo="Escrevi o testador.")],
    )
    mind, _, _ = _mind(port, repo, tmp_path, background=False)
    mind._open_asked = ("pedido-001", 4)  # pyright: ignore[reportPrivateUsage]
    deliver = await _through(mind, _opened(_snapshot(), 4))
    assert deliver is not None
    assert mind.sessions == 1
    ref = str(deliver["params"]["patch"]["ref"])
    assert ref.endswith("-tiago-4.patch")


def _later_minute(delivery: Mapping[str, Any], minutes: int) -> dict[str, Any]:
    shown = copy.deepcopy(dict(delivery))
    shown["view"]["clock"]["sim_time"] = f"2026-11-16T10:{minutes:02d}:00-03:00"
    return shown


def _opened(delivery: Mapping[str, Any], session: int, **attributes: Any) -> dict[str, Any]:
    """A foto com a sessão `session` aberta pelo kernel, a pedido da mente."""
    shown = copy.deepcopy(dict(delivery))
    ticket = shown["view"]["entities"][0]
    ticket["attributes"].update(sessao=session, sessoes=session, **attributes)
    return shown


async def test_o_pedido_escolhe_as_maos_e_o_modelo(repo: Path, tmp_path: Path) -> None:
    hands = FakeHands()
    events: list[tuple[str, Mapping[str, Any]]] = []
    mind, _, steps = _mind(
        Scripted(),
        repo,
        tmp_path,
        background=False,
        events=events,
        hands={"claude_code": hands},
        hands_instructions="Termine com um resumo.",
    )
    chosen = {"maos": "claude_code", "modelo": "claude-opus-5-5"}
    deliver = await _through(mind, _snapshot(chosen=chosen))
    assert deliver is not None
    assert deliver["action"] == "deliver"
    assert deliver["params"]["patch"]["files"] == ["ola.py"]
    (job,) = hands.jobs
    assert job.model == "claude-opus-5-5"
    assert job.system.endswith("Termine com um resumo.")  # as instruções das mãos de fora
    assert "Trabalhe." not in job.system
    assert job.limits.max_turns == 80  # os tetos da sessão (ADR-0089, decisão 8)
    assert steps == ["Write", "fim:claude_code:pronto"]
    step = dict(events[0][1])
    assert (events[0][0], step["harness"], step["model"]) == (
        "campsverso.workshop.step.v2",
        "claude_code",
        "claude-opus-5-5",
    )
    kind, finished = events[-1]
    assert kind == "campsverso.workshop.session_finished.v1"
    assert (finished["turns"], finished["steps"], finished["cost_usd"]) == (3, 1, 0.42)
    assert finished["model"] == "claude-opus-5-5"


def _not_outside(model: str) -> bool:
    return model != "gpt-de-fora"


async def test_maos_que_nao_estao_ligadas_viram_o_sistema_padrao_do_dev(
    repo: Path, tmp_path: Path
) -> None:
    """O Codex escolhido sem a chave da OpenAI: o pedido vai ao sistema padrão do dev, com o modelo
    dele, e nunca ao par que não fecha (o Claude Code com o Astra)."""
    hands = FakeHands()
    telemetry = MemoryTelemetry()
    mind, _, steps = _mind(
        Scripted(),
        repo,
        tmp_path,
        background=False,
        telemetry=telemetry,
        hands={"claude_code": hands},
        default_harness="claude_code",
        hands_model="claude-opus-5-5",
    )
    deliver = await _through(mind, _snapshot(chosen={"maos": "codex", "modelo": "gpt-6.2-astra"}))
    assert deliver is not None
    assert deliver["action"] == "deliver"
    assert hands.jobs[0].model == "claude-opus-5-5"
    assert steps[-1] == "fim:claude_code:pronto"
    assert "mind.hands_unavailable" in set(telemetry.events())


async def test_o_perfil_do_pedido_escolhe_o_modelo_e_o_esforco_das_maos(
    repo: Path, tmp_path: Path
) -> None:
    """O M38 (ADR-0110): cada pedido no perfil de executar; o plano, o desenho e a volta além da
    conta no de planejar, com o modelo e o esforço dele. A escolha da prancheta vale por cima do
    modelo, e o esforço segue o perfil."""
    cases: list[tuple[dict[str, Any], tuple[str, str | None]]] = [
        ({}, ("claude-opus-5-5", "high")),
        ({"funcao": "planejar"}, ("claude-fable-5-2", "xhigh")),
        ({"funcao": "desenhar"}, ("claude-fable-5-2", "xhigh")),
        ({"funcao": "programar", "perfil": "planejar"}, ("claude-fable-5-2", "xhigh")),
        ({"funcao": "planejar", "perfil": "executar"}, ("claude-opus-5-5", "high")),
        (
            {"perfil": "planejar", "maos": "claude_code", "modelo": "claude-sonnet-5-5"},
            ("claude-sonnet-5-5", "xhigh"),
        ),
    ]
    for turn, (attributes, expected) in enumerate(cases):
        hands = FakeHands()
        mind, _, _ = _mind(
            Scripted(),
            repo,
            tmp_path / str(turn),
            background=False,
            hands={"claude_code": hands},
            default_harness="claude_code",
            hands_model="claude-opus-5-5",
            hands_effort="high",
            plan_model="claude-fable-5-2",
            plan_effort="xhigh",
        )
        closing = await mind.decide(_snapshot(**attributes))
        assert closing is not None
        assert closing["action"] == "close_session"
        job = hands.jobs[0]
        assert (job.model, job.effort) == expected, attributes
        planned = "planejar" if expected[1] == "xhigh" else "executar"
        assert (closing["params"]["effort"], closing["params"]["profile"]) == (
            expected[1],
            planned,
        )


async def test_sem_os_perfis_vale_o_modelo_das_maos_e_o_esforco_da_mente(
    repo: Path, tmp_path: Path
) -> None:
    """Uma ficha sem os perfis (o M38): o plano usa o modelo e o esforço de sempre."""
    hands = FakeHands()
    mind, _, _ = _mind(
        Scripted(),
        repo,
        tmp_path,
        background=False,
        hands={"claude_code": hands},
        default_harness="claude_code",
        hands_model="claude-opus-5-5",
    )
    assert await mind.decide(_snapshot(funcao="planejar")) is not None
    assert (hands.jobs[0].model, hands.jobs[0].effort) == ("claude-opus-5-5", "medium")


async def test_sem_o_padrao_ligado_o_nosso_harness_com_o_modelo_da_mente(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted([_use("escrever", path="a.py", content="A = 1\n")], [_use("pronto")])
    telemetry = MemoryTelemetry()
    mind, _, steps = _mind(
        port, repo, tmp_path, background=False, telemetry=telemetry, default_harness="codex"
    )
    deliver = await _through(mind, _snapshot())
    assert deliver is not None
    assert steps == ["escrever", "pronto", "fim:api:pronto"]
    assert port.requests[0].model == "claude-sonnet-5-5"
    assert "mind.hands_unavailable" in set(telemetry.events())


async def test_um_modelo_que_a_porta_nao_atende_vira_o_da_mente(repo: Path, tmp_path: Path) -> None:
    port = Scripted([_use("escrever", path="a.py", content="A = 1\n")], [_use("pronto")])
    telemetry = MemoryTelemetry()
    mind, _, steps = _mind(
        port, repo, tmp_path, background=False, telemetry=telemetry, model_ok=_not_outside
    )
    deliver = await _through(mind, _snapshot(chosen={"maos": "api", "modelo": "gpt-de-fora"}))
    assert deliver is not None
    assert steps == ["escrever", "pronto", "fim:api:pronto"]
    assert port.requests[0].model == "claude-sonnet-5-5"
    assert "mind.model_unavailable" in set(telemetry.events())


async def test_o_texto_do_modelo_antes_da_ferramenta_vai_no_passo(
    repo: Path, tmp_path: Path
) -> None:
    """ADR-0093, decisão 12: no nosso harness, o texto da resposta vai no passo da primeira
    ferramenta dela, como o comentário da tela do dev."""
    said = {"type": "text", "text": "Vou criar o a.py\ncom a constante."}
    port = Scripted([said, _use("escrever", path="a.py", content="A = 1\n")], [_use("pronto")])
    events: list[tuple[str, Mapping[str, Any]]] = []
    mind, _, _ = _mind(port, repo, tmp_path, background=False, events=events)
    deliver = await _through(mind, _snapshot())
    assert deliver is not None
    notes = [d.get("note") for kind, d in events if kind == "campsverso.workshop.step.v2"]
    assert notes == ["Vou criar o a.py com a constante.", None]


# O elenco do M27 e um dev só de teste, cada um com a mente e o sistema padrão dele.
DEVS: dict[str, dict[str, Any]] = {
    "tiago": {"model": "claude-opus-5-5", "default_harness": "claude_code"},
    "kenji": {
        "model": "openai/gpt-6.2-astra",
        "default_harness": "codex",
        "hands_model": "gpt-6.2-astra",
    },
}
# Os sistemas do catálogo do escritório (o office.yaml), e o padrão do dev (None).
SYSTEMS: list[tuple[str, str] | None] = [
    None,
    ("api", "claude-sonnet-5-5"),
    ("claude_code", "claude-opus-5-5"),
    ("codex", "gpt-6.2-astra"),
]


@pytest.mark.parametrize("system", SYSTEMS, ids=lambda s: "padrao" if s is None else s[0])
@pytest.mark.parametrize("dev", list(DEVS))
async def test_cada_dev_programa_com_cada_sistema(
    repo: Path, tmp_path: Path, dev: str, system: tuple[str, str] | None
) -> None:
    """A ADR-0093, decisão 18: o dev e o sistema são independentes. Cada dev, com a mente e o
    cartão dele, programa por qualquer sistema do catálogo; sem escolha, pelo padrão dele."""
    settings = DEVS[dev]
    outside = {"claude_code": FakeHands("claude_code"), "codex": FakeHands("codex")}
    port = Scripted([_use("escrever", path="a.py", content="A = 1\n")], [_use("pronto")])
    card = f"Você é o {dev.capitalize()}."
    mind, _, steps = _mind(
        port, repo, tmp_path, background=False, card=card, hands=outside, **settings
    )
    chosen = None if system is None else {"maos": system[0], "modelo": system[1]}
    deliver = await _through(mind, _snapshot(chosen=chosen))
    assert deliver is not None
    assert deliver["action"] == "deliver"
    default = (settings["default_harness"], settings.get("hands_model", settings["model"]))
    harness, model = default if system is None else system
    assert steps[-1] == f"fim:{harness}:pronto"
    for name, hands in outside.items():
        assert len(hands.jobs) == (1 if name == harness else 0)
    if harness == "api":
        assert port.requests[0].model == model
        assert card in str(port.requests[0].system)
    else:
        (job,) = outside[harness].jobs
        assert job.model == model
        assert job.system.startswith(card)
        assert port.requests == []


BRIEFING_ROBOT = {
    "entity_id": "robo-briefing",
    "kind": "robot",
    "position": {"x": 8, "y": 4},
    "attributes": {
        "nome": "briefing",
        "modulo": "tools.briefing",
        "descricao": "Monta o briefing.",
    },
}


def _briefing(repo: Path, body: str) -> None:
    (repo / "tools").mkdir(exist_ok=True)
    (repo / "tools" / "__init__.py").write_text("")
    (repo / "tools" / "briefing.py").write_text(body)
    subprocess.run([*GIT, "-C", str(repo), "add", "-A"], check=True)
    subprocess.run([*GIT, "-C", str(repo), "commit", "-q", "-m", "briefing"], check=True)


async def test_o_briefing_abre_a_sessao(repo: Path, tmp_path: Path) -> None:
    _briefing(
        repo,
        "import sys\nfrom pathlib import Path\n\n"
        "print('# Briefing')\nprint(Path(sys.argv[1]).read_text())\n"
        "print('## Notas da memória')\nprint(Path(sys.argv[2]).read_text())\n",
    )
    port = Scripted([_use("pronto", resumo="Feito.")])
    mind, _, steps = _mind(port, repo, tmp_path, background=False)
    await mind.decide(_snapshot(extra=[BRIEFING_ROBOT]))
    opening = port.requests[0].messages[0]["content"][0]["text"]
    assert opening.startswith("# Briefing\nPedido 1: Testador")
    assert "chamando o robô" not in opening  # a linha da tela não entra
    assert steps[:2] == [
        "campsverso.workshop.robot_started.v1:robo-briefing",
        "campsverso.workshop.robot_called.v1:robo-briefing",
    ]
    space = tmp_path / "oficina" / "office-teste" / "pedido-001"
    assert (space / ".oficina" / "pedido.md").read_text().startswith("Pedido 1: Testador")


async def test_se_o_briefing_falha_a_sessao_abre_como_antes(repo: Path, tmp_path: Path) -> None:
    _briefing(repo, "raise SystemExit('quebrado')\n")
    port = Scripted([_use("pronto", resumo="Feito.")])
    telemetry = MemoryTelemetry()
    mind, _, _ = _mind(port, repo, tmp_path, background=False, telemetry=telemetry)
    await mind.decide(_snapshot(extra=[BRIEFING_ROBOT]))
    assert port.requests[0].messages[0]["content"][0]["text"].startswith("Pedido 1: Testador")
    assert "mind.briefing_failed" in telemetry.events("warning")


# ---------------------------------------------------------------- a mão levantada (o M29)

QUESTION = "Um arquivo por dia ou um só?"


def _hand(estado: str, **attributes: Any) -> dict[str, Any]:
    """A mão do Tiago no pedido 1, como a percepção a mostra."""
    return {
        "entity_id": "mao-001",
        "kind": "hand",
        "attributes": {
            "numero": 1,
            "dev": "tiago",
            "pedido": "pedido-001",
            "pedido_numero": 1,
            "pergunta": QUESTION,
            "estado": estado,
            **attributes,
        },
    }


def _raised() -> dict[str, Any]:
    return {
        "type": "campsverso.office.hand.raised.v1",
        "data": {"hand_id": "mao-001", "avatar_id": "tiago", "ticket_id": "pedido-001"},
    }


def _waiting(extra: Sequence[dict[str, Any]] = (), mao: str | None = None) -> dict[str, Any]:
    """A foto depois da sessão 1, que fechou com a mão (o M32)."""
    snapshot = _snapshot(extra=extra, session=None, sessoes=1, sessao_jeito="mao")
    ticket = snapshot["view"]["entities"][0]
    ticket["attributes"]["mao"] = mao
    return snapshot


async def _finish(
    mind: OfficeMind,
    proposed: list[Any] | None = None,
    delivery: Mapping[str, Any] | None = None,
) -> None:
    """Espera a sessão em segundo plano acabar; com `proposed`, mostra o fechamento na foto (a
    dada, ou a de sempre) e junta o que a mente propõe depois dele."""
    task = mind._task  # pyright: ignore[reportPrivateUsage]
    assert task is not None
    await task
    if proposed and proposed[-1]["action"] == "close_session":
        after = await mind.decide(_closing(delivery or _snapshot(), proposed[-1]))
        if after is not None:
            proposed.append(after)


def _asking_port(*after: Sequence[Mapping[str, Any]]) -> Scripted:
    """Uma sessão que escreve, levanta a mão e tenta mais um passo, que não roda."""
    asked = _use(
        "levantar_mao",
        pergunta=QUESTION,
        opcoes=["um por dia", "um só"],
        se_ninguem_responder="Faço um por dia.",
    )
    return Scripted(
        [_use("escrever", path="tools/recados.py", content="OK = 1\n")],
        [asked, _use("escrever", path="tools/outro.py", content="")],
        *after,
    )


async def test_a_sessao_levanta_a_mao_e_a_mente_a_propoe_ao_kernel(
    repo: Path, tmp_path: Path
) -> None:
    port = _asking_port()
    mind, proposed, steps = _mind(port, repo, tmp_path, hand_tool=office_hand_tool())
    await mind.decide(_snapshot())
    await _finish(mind, proposed)
    close, hand = proposed  # a sessão fecha com a mão, e a mão sobe depois
    assert close["params"]["ending"] == "mao"
    assert hand == {
        "action": "raise_hand",
        "params": {
            "target": "pedido-001",
            "question": QUESTION,
            "options": ["um por dia", "um só"],
            "fallback": "Faço um por dia.",
        },
        "intent": "perguntar sobre o pedido 1",
    }
    # A sessão para depois da mão, sem outra chamada, e o passo de depois não roda.
    assert steps == ["escrever", "fim:api:parada"]
    assert len(port.requests) == 2
    assert "levantar_mao" in {str(t["name"]) for t in port.requests[0].tools}
    assert mind.failed == set()  # a mão não é falha: o pedido continua do dev
    # Até a mão subir, nada de sessão nova no pedido.
    waiting = await mind.decide(_waiting())
    assert waiting is not None
    assert waiting["action"] == "wait"
    assert mind.sessions == 1
    # A mão subiu: a rotina espera com ela aberta, sem chamar o modelo.
    up = {**_waiting([_hand("aberta")], mao="mao-001"), "events": [_raised()]}
    routine = await mind.decide(up)
    assert routine is not None
    assert routine["intent"] == "rotina: esperar"
    assert mind.sessions == 1


async def test_a_resposta_abre_a_proxima_sessao_no_mesmo_espaco(repo: Path, tmp_path: Path) -> None:
    port = _asking_port([_use("pronto", resumo="Um arquivo só, como o gerente disse.")])
    mind, proposed, _ = _mind(port, repo, tmp_path, hand_tool=office_hand_tool())
    await mind.decide(_snapshot())
    await _finish(mind, proposed)
    await mind.decide({**_waiting([_hand("aberta")], mao="mao-001"), "events": [_raised()]})
    answered = _hand("respondida", resposta="um só", opcao=2, por="gerente")
    opening_asked = await mind.decide(_waiting([answered]))
    assert opening_asked is not None
    assert opening_asked["action"] == "open_session"
    await mind.decide(_opened(_waiting([answered]), 2))
    assert mind.sessions == 2
    await _finish(mind, proposed, _opened(_waiting([answered]), 2))
    opening = port.requests[2].messages[0]["content"][0]["text"]
    assert f"Você levantou a mão neste pedido: {QUESTION}" in opening
    assert "O gerente respondeu: um só" in opening
    assert "Esta é a sessão 2 deste pedido" in opening
    deliver = proposed[-1]
    assert deliver["action"] == "deliver"
    # O espaço é o mesmo: o arquivo da primeira sessão está no patch da segunda.
    assert deliver["params"]["patch"]["files"] == ["tools/recados.py"]


async def test_a_mao_vencida_segue_pelo_que_o_dev_escreveu(repo: Path, tmp_path: Path) -> None:
    port = _asking_port([_use("pronto", resumo="Fiz um por dia.")])
    mind, proposed, _ = _mind(port, repo, tmp_path, hand_tool=office_hand_tool())
    await mind.decide(_snapshot())
    await _finish(mind, proposed)
    await mind.decide({**_waiting([_hand("aberta")], mao="mao-001"), "events": [_raised()]})
    expired = _hand("vencida", se_ninguem_responder="Faço um por dia.")
    await mind.decide(_waiting([expired]))
    await mind.decide(_opened(_waiting([expired]), 2))
    await _finish(mind)
    opening = port.requests[2].messages[0]["content"][0]["text"]
    assert "Ninguém respondeu a tempo. Siga pelo que você escreveu: Faço um por dia." in opening


async def test_sem_o_se_ninguem_responder_o_dev_larga_o_pedido_e_avisa(
    repo: Path, tmp_path: Path
) -> None:
    port = _asking_port()
    mind, proposed, _ = _mind(port, repo, tmp_path, hand_tool=office_hand_tool())
    await mind.decide(_snapshot())
    await _finish(mind, proposed)
    await mind.decide({**_waiting([_hand("aberta")], mao="mao-001"), "events": [_raised()]})
    said = await mind.decide(_waiting([_hand("vencida")]))
    assert said is not None
    assert said["action"] == "say"
    assert "larguei o pedido" in said["params"]["text"]
    routine = await mind.decide(_waiting([_hand("vencida")]))
    assert routine is not None
    assert routine["action"] == "work"  # a rotina, sem sessão nova e sem avisar de novo
    assert mind.sessions == 1


async def test_a_mao_recusada_pelo_kernel_vai_a_proxima_sessao(repo: Path, tmp_path: Path) -> None:
    port = _asking_port([_use("pronto", resumo="Decidi por um por dia.")])
    mind, _, _ = _mind(port, repo, tmp_path, hand_tool=office_hand_tool())
    await mind.decide(_snapshot())
    await _finish(mind)  # o fechamento subiu; a mão sai na foto de depois
    await mind.decide(_waiting())
    refused: dict[str, Any] = {
        "type": "campsverso.action.rejected.v1",
        "data": {
            "avatar_id": "tiago",
            "action": "raise_hand",
            "params": {},
            "reason": "quota",
            "detail": "já são 3 mãos nesta hora: anote no pedido e siga",
        },
    }
    asked = await mind.decide({**_waiting(), "events": [refused]})
    assert asked is not None
    assert asked["action"] == "open_session"
    await mind.decide(_opened(_waiting(), 2))
    assert mind.sessions == 2
    await _finish(mind)
    opening = port.requests[2].messages[0]["content"][0]["text"]
    assert "A sua mão não subiu: já são 3 mãos nesta hora: anote no pedido e siga." in opening


# ---------------------------------------------------------------- a sessão como fato (o M32, §1)


async def test_a_sessao_pausada_deixa_a_nota_e_a_proxima_abre_com_ela(
    repo: Path, tmp_path: Path
) -> None:
    """O dev pausa com a nota de passagem: o fechamento a leva ao pedido, a próxima sessão abre
    sem espera (a pausa não é falha) e começa pela nota, lida da foto."""
    paused = _use(
        "pausar",
        feito="Escrevi o leitor.",
        falta="O teste do caso vazio.",
        proximo="Escrever o teste vazio.",
        tentado="",
    )
    port = Scripted(
        [_use("escrever", path="tools/leitor.py", content="L = 1\n")],
        [paused],
        [_use("pronto", resumo="Terminei o leitor.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path, pause_tool=office_pause_tool())
    await mind.decide(_snapshot())
    await _finish(mind, proposed)
    close = proposed[0]
    assert close["params"]["ending"] == "pausa"
    assert close["params"]["note"] == {
        "did": "Escrevi o leitor.",
        "left": "O teste do caso vazio.",
        "next": "Escrever o teste vazio.",
    }
    assert steps == ["escrever", "fim:api:parada"]
    assert "pausar" in {t["name"] for t in port.requests[0].tools}
    assert proposed[1]["action"] == "open_session"  # sem espera, e sem fala
    assert proposed[1]["intent"] == "abrir a sessão 2 do pedido 1"
    note: dict[str, Any] = {
        "nota_feito": "Escrevi o leitor.",
        "nota_falta": "O teste do caso vazio.",
        "nota_proximo": "Escrever o teste vazio.",
        "nota_sessao": 1,
    }
    second = _opened(_snapshot(**note), 2)
    await mind.decide(second)
    await _finish(mind, proposed, second)
    opening = port.requests[2].messages[0]["content"][0]["text"]
    assert "Esta é a sessão 2 deste pedido, no mesmo espaço das anteriores." in opening
    assert "A nota de passagem da sessão 1 (a sua):" in opening
    assert "- O próximo passo: Escrever o teste vazio." in opening
    assert proposed[-1]["action"] == "deliver"
    assert proposed[-1]["params"]["patch"]["files"] == ["tools/leitor.py"]


async def test_o_teto_de_voltas_vira_pausa_com_a_nota_mecanica(repo: Path, tmp_path: Path) -> None:
    port = Scripted([_use("escrever", path="tools/a.py", content="A = 1\n")])
    mind, proposed, _ = _mind(port, repo, tmp_path, limits=HandsLimits(max_turns=1))
    await mind.decide(_snapshot())
    await _finish(mind)
    (close,) = proposed
    params = close["params"]
    assert (params["ending"], params["turns"], params["reason"]) == ("pausa", 1, "limite de passos")
    assert params["note"]["mechanical"] is True
    assert params["note"]["did"] == ("A sessão 1 acabou: limite de passos. O diff toca tools/a.py.")
    assert len(params["diff_sha256"]) == 64
    assert "files" not in params


async def test_a_sessao_que_ficou_aberta_fecha_como_interrupcao(repo: Path, tmp_path: Path) -> None:
    """A mente reiniciou no meio da sessão 3: na primeira foto, ela fecha a sessão órfã, com a nota
    mecânica, e a próxima abre depois de 1 minuto, a espera da interrupção."""
    telemetry = MemoryTelemetry()
    mind, _, _ = _mind(Scripted(), repo, tmp_path, telemetry=telemetry)
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]  # a mente nova não pediu nada
    orphan = _opened(_snapshot(), 3)
    close = await _decide(mind, orphan)
    assert close == {
        "action": "close_session",
        "params": {
            "target": "pedido-001",
            "session": 3,
            "ending": "interrupcao",
            "note": {
                "did": "A sessão 3 não fechou: a mente parou ou reiniciou no meio dela.",
                "mechanical": True,
            },
            "reason": "sessão órfã",
        },
        "intent": "fechar a sessão 3 do pedido 1",
    }
    assert "mind.session_orphan" in telemetry.events("warning")
    assert await mind.decide(orphan) == close  # até a foto mostrar fechada
    closed = _closing(orphan, close)
    assert (await mind.decide(closed) or {})["action"] == "work"  # a espera de 1 minuto
    again = await mind.decide(_later_minute(closed, 1))
    assert again is not None
    assert again["intent"] == "abrir a sessão 4 do pedido 1"


async def test_o_bloqueio_do_kernel_para_o_dev_e_ele_diz_uma_vez(
    repo: Path, tmp_path: Path
) -> None:
    mind, _, _ = _mind(Scripted(), repo, tmp_path)
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]
    blocked = _snapshot(session=None, sessoes=3, bloqueio="sessao_sem_mudanca")
    said = await mind.decide(blocked)
    assert said is not None
    assert said["params"]["text"] == (
        "Parei: a última sessão do pedido 1 não mudou o código nem os testes."
        " Fico neste pedido até o gerente decidir."
    )
    routine = await mind.decide(blocked)
    assert routine is not None
    assert routine["action"] == "work"  # sem sessão e sem dizer de novo
    full = _snapshot(session=None, sessoes=8, bloqueio="sessoes_por_pedido")
    said = await mind.decide(full)
    assert said is not None
    assert "o pedido 1 já teve 8 sessões, o máximo" in said["params"]["text"]


async def test_a_abertura_recusada_pelo_kernel_volta_a_decisao(repo: Path, tmp_path: Path) -> None:
    telemetry = MemoryTelemetry()
    mind, _, _ = _mind(Scripted(), repo, tmp_path, telemetry=telemetry)
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]
    fresh = _snapshot(session=None)
    asked = await mind.decide(fresh)
    assert asked is not None
    assert asked["action"] == "open_session"
    assert asked["params"]["harness"] == "api"
    waiting = await mind.decide(fresh)
    assert waiting is not None
    assert waiting["intent"] == "abrindo a sessão"
    refused: dict[str, Any] = {
        "type": "campsverso.action.rejected.v1",
        "data": {"avatar_id": "tiago", "action": "open_session", "params": {}, "reason": "busy"},
    }
    again = await mind.decide({**fresh, "events": [refused]})
    assert again is not None
    assert again["action"] == "open_session"  # esquecida a abertura, a mente pede de novo
    assert "mind.session_refused" in telemetry.events("warning")


async def test_o_fechamento_recusado_volta_so_com_o_essencial(repo: Path, tmp_path: Path) -> None:
    port = Scripted([_use("pronto", resumo="Feito.")])
    mind, _, _ = _mind(port, repo, tmp_path, background=False)
    close = await _decide(mind, _snapshot())
    assert "duration_ms" in close["params"]
    refused: dict[str, Any] = {
        "type": "campsverso.action.rejected.v1",
        "data": {"avatar_id": "tiago", "action": "close_session", "params": {}, "reason": "bad"},
    }
    bare = await _decide(mind, {**_snapshot(), "events": [refused]})
    assert bare["params"] == {"target": "pedido-001", "session": 1, "ending": "pronto"}
    deliver = await _decide(mind, _closing(_snapshot(), bare))
    assert deliver["action"] == "deliver"


async def test_o_provedor_fora_do_ar_e_uma_interrupcao_e_o_dev_diz_uma_vez(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted(*(ModelCallError("server", "529") for _ in range(6)))
    telemetry = MemoryTelemetry()
    mind, _, _ = _mind(port, repo, tmp_path, background=False, telemetry=telemetry)
    close = await _decide(mind, _snapshot())
    params = close["params"]
    assert (params["ending"], params["reason"]) == ("interrupcao", "o provedor fora do ar: server")
    assert params["note"]["mechanical"] is True
    closed = _closing(_snapshot(), close)
    said = await _decide(mind, closed)
    assert said["params"]["text"] == (
        "Parei o pedido 1: o modelo não respondeu (o servidor do provedor)."
        " Tento de novo daqui a pouco."
    )
    assert mind.failed == set()
    assert "mind.provider_outage" in telemetry.events("warning")
    assert (await _decide(mind, _later_minute(closed, 1)))["action"] == "open_session"
    again = await _decide(mind, _opened(_later_minute(_snapshot(), 1), 2, interrupcoes=1))
    assert again["params"]["ending"] == "interrupcao"
    quiet = await _decide(mind, _closing(_opened(_snapshot(), 2, interrupcoes=1), again))
    assert quiet["action"] == "work"  # a segunda interrupção seguida só espera


async def test_a_conta_sem_credito_estaciona_o_pedido_em_vez_de_tentar_de_novo(
    repo: Path, tmp_path: Path
) -> None:
    """O defeito 8 do ensaio (a ADR-0112): no dia 24/dez, a sessão voltou de meia em meia hora."""
    port = Scripted(ModelCallError("rate_limit", "spending cap", credit=True))
    telemetry = MemoryTelemetry()
    mind, _, _ = _mind(port, repo, tmp_path, background=False, telemetry=telemetry)
    close = await _decide(mind, _snapshot())
    assert len(port.requests) == 1  # nem a mesma sessão repete
    params = close["params"]
    assert (params["ending"], params["reason"]) == ("interrupcao", "a conta roteiro sem crédito")
    closed = _closing(_snapshot(), close)
    closed["view"]["entities"][0]["attributes"].update(sessoes=1, sessoes_base=0)
    said = await _decide(mind, closed)
    assert "ficou sem crédito" in said["params"]["text"]
    parked = await _decide(mind, closed)
    assert parked["action"] == "park_ticket"
    assert parked["params"] == {
        "target": "pedido-001",
        "limit": "sem_credito",
        "account": "roteiro",
        "reason": "A conta roteiro ficou sem crédito.",
    }
    assert (await _decide(mind, closed))["action"] == "wait"  # uma vez só, à espera do kernel
    assert "mind.no_credit" in telemetry.events("warning")
    # Alguém pôs crédito e soltou o pedido: a mente tenta de novo.
    freed = _snapshot(session=None, sessoes=1, sessoes_base=1)
    assert (await _decide(mind, freed))["action"] == "open_session"


async def test_a_reflexao_sem_credito_estaciona_pela_conta(repo: Path, tmp_path: Path) -> None:
    port = Scripted(ModelCallError("auth", "402", credit=True))
    mind, _, _ = _mind(port, repo, tmp_path, background=False, reflect_tool=office_reflect_tool())
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]
    parked = await _decide(mind, _stuck())
    assert (parked["action"], parked["params"]["limit"]) == ("park_ticket", "sem_credito")


# ---------------------------------------------------------------- a trava e a reflexão (o M32, §2)


def _stuck(**attributes: Any) -> dict[str, Any]:
    """A foto do pedido 1 travado pelo detector, depois da sessão 2."""
    given: dict[str, Any] = {
        "sessoes": 2,
        "sessao_jeito": "falha",
        "trava": "sem_mudanca",
        "reflexoes": 0,
        "nota_feito": "O leitor.",
        "nota_sessao": 2,
        **attributes,
    }
    return _snapshot(session=None, **given)


async def test_o_pedido_travado_pede_a_reflexao_e_o_outro_jeito_abre_a_proxima(
    repo: Path, tmp_path: Path
) -> None:
    chose = _use(
        "refletir",
        saida="outro_jeito",
        motivo="Repeti o mesmo teste.",
        caminho="Injetar o relógio.",
    )
    port = Scripted([chose])
    mind, _, _ = _mind(port, repo, tmp_path, reflect_tool=office_reflect_tool())
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]
    reflect = await _decide(mind, _stuck())
    assert reflect == {
        "action": "reflect",
        "params": {
            "target": "pedido-001",
            "choice": "outro_jeito",
            "reason": "Repeti o mesmo teste.",
            "path": "Injetar o relógio.",
            "model": "claude-sonnet-5-5",
        },
        "intent": "refletir sobre o pedido 1: outro_jeito",
    }
    (request,) = port.requests
    assert (request.purpose, [t["name"] for t in request.tools]) == ("stuck", ["refletir"])
    text = request.messages[0]["content"][0]["text"]
    assert "O pedido travou: a última sessão não mudou o código nem passou mais testes." in text
    assert "- O que foi feito: O leitor." in text
    assert (await _decide(mind, _stuck()))["intent"] == "pensando no pedido"  # uma vez só
    applied = _stuck(trava=None, reflexoes=1, nota_proximo="Injetar o relógio.")
    opened = await _decide(mind, applied)
    assert opened["intent"] == "abrir a sessão 3 do pedido 1"
    assert len(port.requests) == 1


async def test_perguntar_leva_a_mao_ao_gerente_depois_da_reflexao(
    repo: Path, tmp_path: Path
) -> None:
    chose = _use(
        "refletir",
        saida="perguntar",
        motivo="O pedido é grande para um dev.",
        pergunta="Divido o pedido em dois?",
        opcoes=["sim", "não"],
        se_ninguem_responder="Sigo num só.",
    )
    mind, _, _ = _mind(Scripted([chose]), repo, tmp_path, reflect_tool=office_reflect_tool())
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]
    reflect = await _decide(mind, _stuck())
    assert reflect["params"]["choice"] == "perguntar"
    hand = await _decide(mind, _stuck(trava=None, reflexoes=1))
    assert hand["action"] == "raise_hand"
    assert hand["params"] == {
        "target": "pedido-001",
        "question": "Divido o pedido em dois?",
        "options": ["sim", "não"],
        "fallback": "Sigo num só.",
    }


async def test_sem_reflexao_possivel_o_dev_estaciona_sem_o_modelo(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted(ModelCallError("server", "529"), [_use("refletir", saida="dividir")])
    telemetry = MemoryTelemetry()
    mind, _, _ = _mind(
        port, repo, tmp_path, reflect_tool=office_reflect_tool(), telemetry=telemetry
    )
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]
    failed = await _decide(mind, _stuck())
    assert failed["params"] == {
        "target": "pedido-001",
        "choice": "estacionar",
        "reason": "Não consegui refletir sobre o pedido: server.",
        "mechanical": True,
    }
    assert "mind.reflection_failed" in telemetry.events("warning")
    refused: dict[str, Any] = {
        "type": "campsverso.action.rejected.v1",
        "data": {
            "avatar_id": "tiago",
            "action": "reflect",
            "params": {},
            "reason": "limit",
            "detail": "o pedido 1 já tentou 2 outros jeitos",
        },
    }
    again = await _decide(mind, {**_stuck(), "events": [refused]})
    assert (
        again["params"]["reason"] == "A reflexão foi recusada: o pedido 1 já tentou 2 outros jeitos"
    )
    assert len(port.requests) == 1  # a recusa não chama o modelo de novo
    # A resposta que não serve (uma saída fora da lista) também estaciona.
    mind._reflect_asked = None  # pyright: ignore[reportPrivateUsage]
    odd = await _decide(mind, _stuck(reflexoes=1))
    assert odd["params"]["mechanical"] is True


async def test_sem_outro_jeito_sobrando_a_ferramenta_nao_o_oferece(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted([_use("refletir", saida="estacionar", motivo="Não há saída.")])
    mind, _, _ = _mind(port, repo, tmp_path, reflect_tool=office_reflect_tool())
    mind._open_asked = None  # pyright: ignore[reportPrivateUsage]
    await _decide(mind, _stuck(outros_jeitos=2))
    (tool,) = port.requests[0].tools
    assert tool["input_schema"]["properties"]["saida"]["enum"] == [
        "perguntar",
        "estacionar",
        "devolver",
    ]


async def test_a_pausa_do_gerente_para_a_sessao_e_fecha_como_pausa(
    repo: Path, tmp_path: Path
) -> None:
    port = Scripted(
        [_use("escrever", path="tools/a.py", content="A = 1\n")],
        [_use("pronto", resumo="Feito.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path)
    await mind.decide(_snapshot())
    mind.observe(_snapshot(pausa_pedida=True))  # o gerente pediu a pausa antes do primeiro passo
    await _finish(mind)
    (close,) = proposed
    params = close["params"]
    assert (params["ending"], params["reason"]) == ("pausa", "o gerente pediu a pausa")
    assert params["note"]["did"] == "A sessão 1 acabou: o gerente pediu a pausa."
    assert "pronto" not in steps


async def test_a_troca_de_versao_fecha_a_sessao_como_interrupcao_e_nao_abre_outra(
    repo: Path, tmp_path: Path
) -> None:
    """O plano do M32, §4: o SIGUSR1 do supervisor. A sessão para no próximo passo, fecha como
    interrupção (vem de fora: não dispara a trava), com a nota, e nenhuma abre até a troca."""
    port = Scripted(
        [_use("escrever", path="tools/a.py", content="A = 1\n")],
        [_use("pronto", resumo="Feito.")],
    )
    mind, proposed, steps = _mind(port, repo, tmp_path)
    await mind.decide(_snapshot())
    mind.yield_sessions()
    await _finish(mind)
    (close,) = proposed
    params = close["params"]
    assert (params["ending"], params["reason"]) == (
        "interrupcao",
        "o escritório vai trocar de versão",
    )
    assert params["note"]["mechanical"] is True
    assert "pronto" not in steps
    view = _snapshot(session=None, sessoes=1, interrupcoes=1)["view"]
    ticket = next(e for e in view["entities"] if e["kind"] == "ticket")
    assert not mind._may_open(ticket, view)  # pyright: ignore[reportPrivateUsage]


def test_a_sessao_diz_ao_dev_se_o_espaco_mudou_de_base() -> None:
    """O plano do M32, §4: a abertura depois de uma troca de versão."""
    assert _moved_line(None) is None
    assert _moved_line("mesma") is None
    moved = _moved_line("movida")
    assert moved is not None
    assert "trazido para a base nova" in moved
    conflict = _moved_line("conflito")
    assert conflict is not None
    assert "ficou na base de antes" in conflict


async def test_no_teto_do_dia_as_sessoes_param_e_a_conversa_segue(
    repo: Path, tmp_path: Path
) -> None:
    """O M32, §5 (`on_exceeded: pause_sessions`): o teto do dia para a sessão em voo, que fecha
    como interrupção, e nenhuma abre; a mente não desliga, e o dev diz uma vez."""
    port = Scripted(
        [_use("escrever", path="tools/b.py", content="B = 1\n")],
        [_use("pronto", resumo="Escrevi o b.")],
    )
    mind, proposed, _ = _mind(port, repo, tmp_path, hold_on_cap=True)
    limits = {"usd_per_sim_day": 3.0, "usd_total": 30.0}
    await mind.decide(_snapshot())
    mind.on_budget({"type": "campsverso.live.budget.v1", "limits": limits, "exceeded": ["day"]})
    assert not mind.off
    await _finish(mind, proposed)
    close, said = proposed
    assert close["params"]["ending"] == "interrupcao"
    assert close["params"]["reason"] == "o teto de gasto do dia"
    assert said["params"]["text"].startswith("Parei as sessões: o teto de gasto do dia estourou.")
    routine = await mind.decide(_closing(_snapshot(), close))
    assert routine is not None
    assert routine["action"] == "work"  # dito uma vez; nenhuma sessão nem reflexão
    assert mind.sessions == 1
    mind.on_budget({"type": "campsverso.live.budget.v1", "limits": limits, "exceeded": []})
    assert not mind.held


def test_as_funcoes_da_ficha_entram_nas_instrucoes_da_sessao() -> None:
    """O M34 (ADR-0105, decisão 6): `programar` é o que a sessão já diz; as outras funções somam o
    texto delas, na ordem da ficha. O Kenji e a Lívia só programam, e a sessão deles não muda; o
    Tiago também planeja (o M35, ADR-0106), e a dele ganha o texto do plano."""
    base = office_mind.session_instructions()
    hands_base = office_mind.hands_session_instructions()
    for dev in ("kenji", "livia"):
        assert campsverso_office_campsverso_mind.functions_of(dev) == ("programar",)
        loaded = campsverso_office_campsverso_mind.load(dev)
        assert (loaded.session, loaded.hands_session) == (base, hands_base)
    assert campsverso_office_campsverso_mind.functions_of("tiago") == ("planejar", "programar")
    tiago = campsverso_office_campsverso_mind.load("tiago")
    assert tiago.hands_session.startswith(hands_base)
    assert "docs/projetos/<projeto>/plano.yaml" in tiago.hands_session
    catalog = office_mind.function_catalog()
    assert set(catalog) == {"planejar", "programar", "testar", "tela"}
    both = office_mind.session_instructions(("testar", "planejar"))
    assert both.startswith(base)
    testing, planning = str(catalog["testar"]["text"]), str(catalog["planejar"]["text"])
    assert both.index(testing) < both.index(planning)
    with pytest.raises(ValueError, match="fora do catálogo"):
        office_mind.functions_text(("cozinhar",))


def test_os_tetos_da_sessao_saem_das_configuracoes() -> None:
    """O M34 (ADR-0105): os tetos de cada sessão das mãos, da ficha e do mundo; o que nenhum dos
    dois diz é o padrão da porta."""
    base = MindSettings(
        id="llm/tiago",
        mind="tiago_escritorio",
        model="m",
        effort="low",
        max_tokens=1,
        cassette_path=Path("x.jsonl"),
        cassette_mode="live",
    )
    assert hands_limits(base) == HandsLimits()
    own = replace(base, hands_turns=25, hands_usd=2.0, hands_minutes=30)
    assert hands_limits(own) == HandsLimits(max_turns=25, max_usd=2.0, max_seconds=1800.0)


def test_a_mente_publica_as_instrucoes_como_o_modelo_as_recebe(repo: Path, tmp_path: Path) -> None:
    """O M34 (ADR-0105, decisão 7): ao subir, a mente publica as três partes que ela dá ao modelo,
    com o hash; o fato vale pelo contrato, e sai uma vez só."""
    mind, _, _ = _mind(Scripted([]), repo, tmp_path)
    (event,) = mind.drain_events()
    assert event["type"] == instructions.PUBLISHED
    data = event["data"]
    names = [p["name"] for p in data["parts"]]
    assert names == ["sessao", "maos", "conversa"]
    session = data["parts"][0]["text"]
    assert session.startswith("Você é o Camps.")
    assert session.endswith("Trabalhe.")
    assert data["sha256"] == instructions.digest([(p["name"], p["text"]) for p in data["parts"]])
    CognitionInstructionsPublishedV1.model_validate(data)
    assert mind.drain_events() == []


async def test_a_mente_responde_a_pergunta_das_memorias_pelo_contrato(tmp_path: Path) -> None:
    """O M34 (ADR-0105, decisão 7): o gateway pergunta pelo barramento, e a mente responde do
    caderno, no contrato; a pergunta de outro avatar ou sem o dia recebe o erro."""
    memory = Memory(SqliteMemory(tmp_path / "tiago.sqlite"), "tiago")
    memory.port.note(
        Note(10, 2, "O gerente sempre pede o caso vazio.", "2026-12-16T09:10:00-03:00")
    )
    memory.port.record(Episode(5, 2, "09:05 cheguei", 2, "proposal"))
    bus = InMemoryBus()
    subject = memories.subject("office-teste", "tiago")
    await bus.answer(subject, memories.responder("office-teste", memory))
    ask = {"type": memories.ASK, "worldid": "office-teste", "avatar_id": "tiago", "day": 2}
    reply = await bus.ask(subject, ask, timeout=1)
    LiveMemoriesV1.model_validate(reply)
    assert [n["text"] for n in reply["notes"]] == ["O gerente sempre pede o caso vazio."]
    assert [e["text"] for e in reply["episodes"]] == ["09:05 cheguei"]
    assert (reply["day"], reply["beliefs"], reply["truncated"]) == (2, [], False)
    for wrong in ({**ask, "avatar_id": "kenji"}, {**ask, "day": True}, {**ask, "day": None}):
        assert await bus.ask(subject, wrong, timeout=1) == {"error": "pergunta fora do contrato"}


def test_o_pedido_de_um_projeto_diz_a_alcada_e_por_que_voltou() -> None:
    """O M35 (ADR-0106): a alçada que o plano deu entra no pedido da sessão; a volta sozinha não é
    do gerente. O pedido solto chega como antes."""
    loose = {"numero": 2, "titulo": "A rota", "aceite": "Abre.", "comentario": "Falta o teste."}
    text = brief({"attributes": loose})
    assert "O gerente devolveu o pedido, com este comentário: Falta o teste." in text
    assert "alçada" not in text
    paths = {"projeto": "projeto-x", "alcada": "contracts/events/office/ package.json", "voltas": 1}
    text = brief({"attributes": {**loose, **paths}})
    assert "A entrega voltou a você, com este motivo: Falta o teste." in text
    assert "`contracts/events/office/`, `package.json`" in text


async def test_o_teto_do_projeto_para_a_sessao_do_pedido_dele(repo: Path, tmp_path: Path) -> None:
    """O M35 (ADR-0106, decisão 9): a sessão para no próximo passo, o dev estaciona o pedido pelo
    teto do projeto, e um pedido fora do projeto trabalha."""
    port = Scripted(
        [_use("escrever", path="tools/b.py", content="B = 1\n")],
        [_use("pronto", resumo="Escrevi o b.")],
    )
    mind, proposed, _ = _mind(port, repo, tmp_path)
    limits = {"usd_per_sim_day": 3.0, "usd_total": 30.0}

    def snapshot() -> dict[str, Any]:
        found = _snapshot()
        found["view"]["entities"][0]["attributes"]["projeto"] = "projeto-x"
        return found

    await mind.decide(snapshot())
    mind.on_budget(
        {"type": "campsverso.live.budget.v1", "limits": limits, "exceeded": ["projeto-x"]}
    )
    await _finish(mind, proposed, snapshot())
    close, said = proposed
    assert close["params"]["ending"] == "interrupcao"
    assert close["params"]["reason"] == "o teto de gasto do projeto"
    assert said["params"]["text"] == "Parei o pedido 1: o teto de gasto do projeto estourou."
    parked = await mind.decide(_closing(snapshot(), close))
    assert parked is not None
    assert (parked["action"], parked["params"]["limit"]) == ("park_ticket", "teto_do_projeto")
    assert parked["params"]["reason"].startswith("O teto de gasto do projeto estourou")
    assert mind.off is False
    other = _other_ticket()
    mind._open_asked = ("pedido-002", 1)  # pyright: ignore[reportPrivateUsage]
    await mind.decide(other)
    await _finish(mind, proposed, other)
    assert proposed[-1]["action"] == "deliver"


def test_o_mundo_da_outras_funcoes_e_as_instrucoes_mudam_com_elas() -> None:
    """O M38 (ADR-0110): no mundo 06, quem planeja é o Rafael, e o Tiago testa e cuida da tela. A
    mente do dev se refaz com as funções que o mundo dá, as mesmas que o kernel põe no avatar."""
    tiago = campsverso_office_campsverso_mind.load("tiago")
    assert tiago.with_functions is not None
    world = tiago.with_functions(["programar", "testar", "tela"])
    assert "docs/projetos/<projeto>/plano.yaml" not in world.hands_session
    assert "**Você também testa.**" in world.hands_session
    assert world.card == tiago.card
    rafael = campsverso_office_campsverso_mind.rafael
    assert "docs/projetos/<projeto>/plano.yaml" in rafael.hands_session
    assert "Você é o Rafael" in rafael.card
    assert "Você é a Mei" in campsverso_office_campsverso_mind.mei.card
