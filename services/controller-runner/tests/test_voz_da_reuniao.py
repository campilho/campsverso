"""A voz de uma mente na reunião e a especificação (o M37, ADR-0108): o que o modelo lê, o que o
kernel recebe, a falha que nunca segura a reunião e o custo, que é do projeto."""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import pytest

from campsverso_adapters import InMemoryBus, MemoryBlobStore, MemoryTelemetry, load_env
from campsverso_adapters.model_metered import cost_usd
from campsverso_adapters.workshop_local import LocalWorkshop
from campsverso_controller_runner.knowledge import KnowledgeLine, subject
from campsverso_controller_runner.manager_desk import Member, ProjectDesk, decision_system, matters
from campsverso_controller_runner.manager_mind import ManagerMind
from campsverso_controller_runner.meeting_voice import (
    QUESTIONS_PER_TURN,
    REASON_MAX,
    REQUEST_MAX,
    SAY_TOKENS,
    SPEC_PAUSE_SECONDS,
    SPEC_TOKENS,
    TEXT_MAX,
    MeetingVoice,
)
from campsverso_controller_runner.office_mind import OfficeMind
from campsverso_controller_runner.runner import load_controller, load_mind
from campsverso_controller_runner.workshop import WorkshopSession
from campsverso_office_mind import meetings
from campsverso_ports import (
    ModelCallError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
)

REPO = Path(__file__).resolve().parents[3]
PROJECT, MEETING = "projeto-diario", "reuniao-001"
ITEMS = "objetivo quem_usa escopo caminho dados qualidades erros aceite"
REQUEST = "Um diário do que acontece na sala, por dia."
NAMES = {"kenji": "Kenji", "livia": "Lívia", "tiago": "Tiago", "gerente": "Camps"}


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
        return ModelResponse(
            content=[dict(b) for b in answer],
            stop_reason="tool_use" if answer else "refusal",
            usage=ModelUsage(10, 5),
            model=request.model,
            latency_ms=1,
        )


def _use(name: str, **given: Any) -> list[dict[str, Any]]:
    return [{"type": "tool_use", "id": f"t-{name}", "name": name, "input": given}]


def _question(item: str = "quem_usa", **changes: Any) -> dict[str, Any]:
    return {
        "item": item,
        "pergunta": "Quem vai ler o diário?",
        "porque": "Muda o acesso.",
        "opcoes": ["Só eu", "Todos"],
        "recomendada": 2,
        **changes,
    }


def _said(*questions: dict[str, Any], **changes: Any) -> list[dict[str, Any]]:
    given = {"fala": "Falta saber quem lê.", "cobre": ["objetivo"], "perguntas": list(questions)}
    return _use("falar", **{**given, **changes})


def _avatar(avatar_id: str) -> dict[str, Any]:
    role = "gerente" if avatar_id == "gerente" else "dev"
    functions = {"tiago": "planejar programar", "gerente": None}.get(avatar_id, "programar")
    return {
        "entity_id": avatar_id,
        "kind": "avatar",
        "display_name": NAMES[avatar_id],
        "position": {"x": 20, "y": 4},
        "attributes": {"papel": role, "funcoes": functions},
    }


def _entity(entity_id: str, kind: str, **attributes: Any) -> dict[str, Any]:
    return {"entity_id": entity_id, "kind": kind, "attributes": attributes}


def _project(**changes: Any) -> dict[str, Any]:
    base = {"titulo": "O diário da sala", "requisito": REQUEST, "modelo": "funcionalidade"}
    return _entity(PROJECT, "project", **{**base, "itens": ITEMS, "estado": "abertura", **changes})


def _meeting(turn: str = "livia", **changes: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "numero": 1,
        "tipo": "abertura",
        "projeto": PROJECT,
        "pauta": "Abrir o projeto.",
        "convidados": "kenji livia tiago",
        "presentes": "kenji livia tiago",
        "estado": "andamento",
        "rodada": 1,
        "rodadas": 1,
        "vez": turn,
    }
    return _entity(MEETING, "meeting", **{**base, **changes})


def _speech(order: int, who: str, text: str, **changes: Any) -> dict[str, Any]:
    about = {"reuniao": MEETING, "ordem": order, "quem": who, "rodada": 1, "texto": text}
    return _entity(f"fala-001-{order:02d}", "meeting_speech", **about, **changes)


def _asked(item: str, number: int = 1, **changes: Any) -> dict[str, Any]:
    about = {"numero": number, "projeto": PROJECT, "item": item, "pergunta": f"E {item}?"}
    return _entity(f"pergunta-{number:03d}", "question", **about, **changes)


def _ticket(number: int, **changes: Any) -> dict[str, Any]:
    base = {
        "numero": number,
        "titulo": f"A parte {number}",
        "descricao": "O que fazer.",
        "aceite": "Os testes passam.",
        "tamanho": "P",
        "estado": "a_fazer",
        "projeto": PROJECT,
        "funcao": "programar",
    }
    return _entity(f"pedido-{number:03d}", "ticket", **{**base, **changes})


def _view(*entities: dict[str, Any], me: str = "livia", at: str = "10:00:00") -> dict[str, Any]:
    return {
        "clock": {"tick": 5, "sim_time": f"2026-12-21T{at}-03:00", "day": 1},
        "self": {"entity_id": me, "position": {"x": 20, "y": 4}},
        "entities": [*(_avatar(a) for a in NAMES), *entities],
        "containers": [],
    }


def _voice(port: Scripted, me: str = "livia", **extra: Any) -> MeetingVoice:
    doc, model = meetings(), "claude-opus-5-5"
    return MeetingVoice(port, doc, avatar_id=me, model=model, identity="Você é a Lívia.", **extra)


SCRIPT_SAYS: dict[str, Any] = {
    "action": "say_meeting",
    "params": {"target": MEETING, "text": "A frase pronta."},
}
SCRIPT_WRITES: dict[str, Any] = {
    "action": "write_spec",
    "params": {"target": PROJECT, "specification": {}},
}


async def _speak(voice: MeetingVoice, view: dict[str, Any], **extra: Any) -> dict[str, Any]:
    said = await voice.step(view, SCRIPT_SAYS, **extra)
    assert said is not None
    return said


def _text(request: ModelRequest) -> str:
    return str(request.messages[0]["content"][0]["text"])


# ----------------------------------------------------------------------------- a abertura


async def test_a_fala_da_abertura_leva_os_itens_e_as_perguntas_no_formato_do_kernel() -> None:
    port = Scripted(_said(_question(), cobre=["objetivo", "quem_usa", "inventado"]))
    view = _view(_project(), _meeting(), _speech(1, "kenji", "O pedido é curto."), _asked("escopo"))
    said = await _speak(_voice(port), view)
    assert said["action"] == "say_meeting"
    assert said["params"] == {
        "target": MEETING,
        "text": "Falta saber quem lê.",
        "covered": ["objetivo"],  # o item perguntado não está coberto, e o inventado não existe
        "questions": [
            {
                "item": "quem_usa",
                "question": "Quem vai ler o diário?",
                "why": "Muda o acesso.",
                "options": ["Só eu", "Todos"],
                "recommended": 2,
            }
        ],
    }
    (request,) = port.requests
    # O custo é do projeto: a reunião não tem pedido.
    assert (request.project_id, request.ticket_id) == (PROJECT, None)
    assert (request.purpose, request.avatar_id) == ("meeting", "livia")
    read = _text(request)
    assert REQUEST in read
    assert "- Kenji: O pedido é curto." in read
    assert "E escopo?" in read
    fields = request.tools[0]["input_schema"]["properties"]
    assert fields["cobre"]["items"]["enum"] == ITEMS.split()
    # Um item que já tem pergunta não volta a ser oferecido.
    left = fields["perguntas"]["items"]["properties"]["item"]["enum"]
    assert left == [i for i in ITEMS.split() if i != "escopo"]


@pytest.mark.parametrize(
    ("questions", "kept"),
    [
        ([_question(), _question()], ["quem_usa"]),  # uma por item
        ([_question("escopo")], []),  # outro dev já perguntou
        ([_question("reproduzir")], []),  # não vale neste modelo de projeto
        ([_question(opcoes=["Sim", "Sim"])], []),  # uma opção só
        ([_question(pergunta="  ")], []),
        ([_question(), _question("dados"), _question("erros")], ["quem_usa", "dados"]),
        (["texto solto", None], []),
        ("nada", []),
    ],
)
async def test_a_pergunta_que_o_kernel_recusaria_sai_e_a_fala_fica(
    questions: Any, kept: list[str]
) -> None:
    port = Scripted(_said(perguntas=questions))
    said = await _speak(_voice(port), _view(_project(), _meeting(), _asked("escopo")))
    assert said["params"]["text"] == "Falta saber quem lê."
    assert [q["item"] for q in said["params"]["questions"]] == kept
    assert len(kept) <= QUESTIONS_PER_TURN


async def test_a_recomendada_segue_a_opcao_quando_uma_repetida_sai() -> None:
    port = Scripted(_said(_question(opcoes=["A", "A", "B"], recomendada=3)))
    said = await _speak(_voice(port), _view(_project(), _meeting()))
    (question,) = said["params"]["questions"]
    assert (question["options"], question["recommended"]) == (["A", "B"], 2)


async def test_os_textos_longos_sao_cortados_nos_limites() -> None:
    port = Scripted(
        _said(
            _question(pergunta="p" * 900, porque="q" * 900, opcoes=["a" * 90, "b"]), fala="f" * 9000
        )
    )
    said = await _speak(_voice(port), _view(_project(), _meeting()))
    (question,) = said["params"]["questions"]
    assert len(said["params"]["text"]) == TEXT_MAX
    assert (len(question["question"]), len(question["why"])) == (300, 200)
    assert len(question["options"][0]) == 60


# ----------------------------------------------------------------------------- uma chamada por vez


async def test_uma_chamada_por_vez_de_falar_e_depois_de_duas_tentativas_passa() -> None:
    port = Scripted(_said(), _said(fala="Na segunda rodada."))
    voice, view = _voice(port), _view(_project(), _meeting())
    first = await _speak(voice, view)
    assert await _speak(voice, view) == first  # não subiu: de novo, sem outra chamada
    assert (await _speak(voice, view))["action"] == "pass_meeting"
    assert len(port.requests) == 1
    again = await _speak(voice, _view(_project(), _meeting(rodada=2)))
    assert again["params"]["text"] == "Na segunda rodada."


@pytest.mark.parametrize(
    "answer",
    [ModelCallError("server", "caiu"), [], [{"type": "text", "text": "Oi."}], _use("falar")],
)
async def test_a_falha_do_modelo_passa_a_vez(answer: Any) -> None:
    voice = _voice(Scripted(answer), telemetry=MemoryTelemetry())
    said = await _speak(voice, _view(_project(), _meeting()))
    assert (said["action"], said["params"]) == ("pass_meeting", {})


@pytest.mark.parametrize("stop", [{"silent": True}, {"exceeded": {PROJECT}}])
async def test_com_o_teto_estourado_ele_passa_a_vez_sem_chamar(stop: dict[str, Any]) -> None:
    port = Scripted()
    said = await _speak(_voice(port), _view(_project(), _meeting()), **stop)
    assert said["action"] == "pass_meeting"
    waits = await _voice(port, "tiago").step(_view(_project()), SCRIPT_WRITES, **stop)
    assert waits is not None
    assert waits["action"] == "wait"
    assert port.requests == []


async def test_o_que_nao_e_da_reuniao_segue_com_a_rotina() -> None:
    port = Scripted()
    join = {"action": "join_meeting", "params": {"target": MEETING}}
    assert await _voice(port).step(_view(_project(), _meeting()), join) is None
    assert port.requests == []


# ----------------------------------------------------------------------------- o repasse e a rota


async def test_no_repasse_o_gerente_fecha_com_a_ordem_so_dos_pedidos_livres() -> None:
    order = [
        {"pedido": 2, "dev": "livia"},
        {"pedido": 2, "dev": "kenji"},  # repetido
        {"pedido": 3, "dev": "kenji"},  # em andamento
        {"pedido": 4, "dev": "ana"},  # não existe
        {"pedido": 9, "dev": "kenji"},
    ]
    port = Scripted(_use("fechar", fala="A Lívia pega o 2.", ordem=order))
    daily = _meeting("gerente", tipo="repasse", convidados="kenji livia gerente", pauta="Livres: 2")
    tickets = [_ticket(2), _ticket(3, estado="fazendo", dono="kenji"), _ticket(4, depende="3")]
    view = _view(_project(), daily, *tickets, me="gerente")
    said = await _speak(_voice(port, "gerente"), view)
    assert said["params"] == {
        "target": MEETING,
        "text": "A Lívia pega o 2.",
        "order": [{"ticket_number": 2, "avatar_id": "livia"}],
    }
    read = _text(port.requests[0])
    assert "- 3. A parte 3 (fazendo; função programar; tamanho P; com Kenji)" in read
    assert "- Tiago (id tiago): planejar, programar" in read


async def test_no_repasse_sem_modelo_fica_a_frase_do_script() -> None:
    voice = _voice(Scripted(ModelCallError("timeout", "lento")))
    assert await _speak(voice, _view(_project(), _meeting(tipo="repasse"))) == SCRIPT_SAYS


async def test_na_rota_cada_um_apoia_uma_saida_e_o_custo_e_do_pedido() -> None:
    stuck = _ticket(2, estado="entregue", dono="livia", voltas=2, comentario="m" * 9000)
    port = Scripted(_use("opinar", fala="Junta duas coisas.", saida="dividir"))
    view = _view(_project(), _meeting(tipo="rota", pedido="pedido-002"), stuck)
    said = await _speak(_voice(port), view)
    assert said["params"] == {"target": MEETING, "text": "Junta duas coisas.", "choice": "dividir"}
    (request,) = port.requests
    assert (request.ticket_id, request.project_id) == ("pedido-002", PROJECT)
    assert "O pedido 2, seu: A parte 2" in _text(request)
    assert "m" * REASON_MAX in _text(request)
    assert "m" * (REASON_MAX + 1) not in _text(request)
    bad = Scripted(_use("opinar", fala="Não sei.", saida="desistir"))
    assert (await _speak(_voice(bad), view))["action"] == "pass_meeting"


# ----------------------------------------------------------------------------- a especificação

SPEC = {
    "objetivo": "Saber o que houve na sala em cada dia.",
    "historias": [
        {
            "titulo": "Ler o dia",
            "prioridade": 1,
            "criterios": ["QUANDO abro o diário, DEVE mostrar hoje."],
        }
    ],
    "fora": ["Procurar por palavra."],
    "em_aberto": [],
}


def _specifying(**changes: Any) -> dict[str, Any]:
    return _project(estado="especificando", **changes)


async def _write(voice: MeetingVoice, view: dict[str, Any]) -> dict[str, Any]:
    voice.settle(view)
    written = await voice.step(view, SCRIPT_WRITES)
    assert written is not None
    return written


async def test_a_especificacao_leva_as_respostas_do_dono() -> None:
    port = Scripted(_use("especificar", **SPEC))
    answers = [
        _asked("quem_usa", 1, estado="resolvida", como="opcao", resposta="Só eu"),
        _asked("aceite", 2, estado="resolvida", como="pulada"),
    ]
    written = await _write(_voice(port, "tiago"), _view(_specifying(), *answers, me="tiago"))
    assert written["params"] == {
        "target": PROJECT,
        "specification": {
            "objective": SPEC["objetivo"],
            "stories": [
                {
                    "title": "Ler o dia",
                    "priority": 1,
                    "criteria": ["QUANDO abro o diário, DEVE mostrar hoje."],
                }
            ],
            "out_of_scope": ["Procurar por palavra."],
        },
    }
    (request,) = port.requests
    assert (request.purpose, request.project_id) == ("specification", PROJECT)
    assert "E quem_usa?\n  Resposta: Só eu" in _text(request)
    assert "E aceite?\n  Resposta: o dono pulou: fica em aberto" in _text(request)


async def test_a_recusa_do_kernel_volta_ao_modelo_uma_vez_e_depois_ele_espera() -> None:
    port = Scripted(_use("especificar", **SPEC), _use("especificar", **SPEC))
    voice, view = _voice(port, "tiago"), _view(_specifying(), me="tiago")
    first = await _write(voice, view)
    assert await _write(voice, view) == first  # sem a resposta do kernel: de novo, sem chamada
    voice.refused({"action": "write_spec", "reason": "bad_params", "detail": "falta o critério"})
    assert (await _write(voice, view))["action"] == "write_spec"
    assert "recusada: falta o critério" in _text(port.requests[1])
    voice.refused({"action": "write_spec", "reason": "bad_params"})
    assert (await _write(voice, view))["action"] == "wait"
    assert len(port.requests) == 2
    # O kernel parou a especificação, e o proprietário mandou tentar de novo: a contagem recomeça.
    voice.settle(_view(_specifying(espec_parada="prazo"), me="tiago"))
    port.answers.append(_use("especificar", **SPEC))
    assert (await _write(voice, view))["action"] == "write_spec"


async def test_a_falha_do_provedor_espera_e_nao_gasta_a_tentativa() -> None:
    down = ModelCallError("rate_limit", "cheio")
    port = Scripted(down, down, down, _use("especificar", **SPEC))
    voice = _voice(port, "tiago")
    for step in range(3):
        at = f"10:{step * SPEC_PAUSE_SECONDS // 60:02d}:00"
        view = _view(_specifying(), me="tiago", at=at)
        assert (await _write(voice, view))["action"] == "wait"
        assert (await _write(voice, view))["action"] == "wait"  # na espera, nem chama
        assert len(port.requests) == step + 1
    view = _view(_specifying(), me="tiago", at="10:30:00")
    assert (await _write(voice, view))["action"] == "write_spec"


@pytest.mark.parametrize(
    "broken", [{"objetivo": " "}, {"historias": []}, {"historias": [{"titulo": "x"}]}]
)
async def test_uma_especificacao_sem_o_essencial_nao_sobe(broken: dict[str, Any]) -> None:
    port = Scripted(_use("especificar", **{**SPEC, **broken}))
    written = await _write(_voice(port, "tiago"), _view(_specifying(), me="tiago"))
    assert written["action"] == "wait"


# ----------------------------------------------------------------------------- dentro das mentes


def _office_mind(port: Scripted, tmp_path: Path, routine: Any) -> OfficeMind:
    async def publish(kind: str, data: Mapping[str, Any]) -> None: ...

    shop = WorkshopSession(
        "w",
        "livia",
        LocalWorkshop(tmp_path, tmp_path / "oficina", python_env=False),
        MemoryBlobStore(),
        lambda diff, clearance: [],
        publish,
    )
    mind = load_mind("livia_escritorio")
    return OfficeMind(
        routine,
        mind,
        port,
        shop,
        controller_id="llm/livia",
        avatar_id="livia",
        model="claude-sonnet-5-5",
        session_tools=mind.workshop,
        session_instructions=mind.session,
        chat_instructions=mind.conversation,
        hold_on_cap=True,
    )


def _delivery(view: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {"view": view, "events": [], "decision": {"reason": "idle"}, **extra}


async def _turn(mind: OfficeMind, view: dict[str, Any]) -> Mapping[str, Any]:
    """A decisão na vez dele, depois do bom-dia ao gerente."""
    for _ in range(2):
        said = await mind.decide(_delivery(view))
        assert said is not None
        if said["action"] != "say":
            return said
    raise AssertionError("ele não falou na reunião")


async def test_o_dev_fala_com_o_modelo_na_vez_dele_e_cala_com_o_teto_do_dia(tmp_path: Path) -> None:
    port = Scripted(_said(_question()))
    mind = _office_mind(port, tmp_path, load_controller("dev", "livia"))
    said = await _turn(mind, _view(_project(), _meeting()))
    assert said["action"] == "say_meeting"
    assert said["params"]["questions"][0]["item"] == "quem_usa"
    assert "Você é a Lívia" in str(cast(Any, port.requests[0].system)[0]["text"])
    parts = mind.drain_events()[0]["data"]["parts"]
    assert "reuniao" in [p["name"] for p in parts]
    other = _office_mind(Scripted(), tmp_path, load_controller("dev", "livia"))
    for exceeded in (["day"], [PROJECT]):
        other.on_budget({"exceeded": exceeded})
        said = await _turn(other, _view(_project(), _meeting(numero=2)))
        assert said["action"] == "pass_meeting", exceeded


def _manager(port: Scripted, desk: ProjectDesk | None = None, **extra: Any) -> ManagerMind:
    return ManagerMind(
        load_controller("escritorio", "gerente"),
        load_mind("gerente_escritorio"),
        port,
        controller_id="llm/gerente",
        avatar_id="gerente",
        model="claude-sonnet-5-5",
        desk=desk,
        **extra,
    )


async def test_o_gerente_fecha_o_repasse_antes_de_atender_a_mao() -> None:
    port = Scripted(_use("fechar", fala="Cada um no seu.", ordem=[]))
    hand = _entity("mao-001", "hand", numero=1, dev="kenji", pedido_numero=2, estado="aberta")
    daily = _meeting(
        "gerente", tipo="repasse", presentes="kenji gerente", convidados="kenji gerente"
    )
    mind = _manager(port)
    said = await mind.decide(_delivery(_view(_project(), daily, hand, _ticket(2), me="gerente")))
    assert said is not None
    assert (said["action"], said["params"]["order"]) == ("say_meeting", [])
    assert port.requests[0].purpose == "meeting"


async def test_as_regras_da_casa_entram_na_fala_do_gerente() -> None:
    async def fos(_: str, message: Mapping[str, Any]) -> Mapping[str, Any]:
        return {"ok": True, "items": [{"summary": "Nada sai sem teste."}]}

    bus = InMemoryBus()
    await bus.answer(subject("w", "gerente"), fos)
    port = Scripted(_use("fechar", fala="Cada um no seu.", ordem=[]))
    daily = _meeting("gerente", tipo="repasse", presentes="gerente", convidados="gerente")
    mind = _manager(port, knowledge=KnowledgeLine(bus, "w", "gerente"))
    await mind.decide(_delivery(_view(_project(), daily, me="gerente")))
    assert "- Nada sai sem teste." in str(cast(Any, port.requests[0].system)[0]["text"])


def _stuck(**changes: Any) -> dict[str, Any]:
    about = {"estado": "entregue", "dono": "livia", "escalado": "ci", "comentario": "O CI caiu."}
    return _ticket(2, **{**about, **changes})


async def test_a_decisao_espera_a_reuniao_de_rota_e_le_o_que_a_equipe_disse() -> None:
    project = _project(estado="em_andamento")
    live = _meeting(tipo="rota", pedido="pedido-002")
    ended = _meeting(tipo="rota", pedido="pedido-002", estado="encerrada")
    assert matters(_view(project, _stuck(rota="pendente"))) == []
    assert matters(_view(project, live, _stuck(rota=MEETING))) == []
    for route in ("sem", None, "reuniao-999"):  # sem reunião, ou já fora do mundo: decide
        assert len(matters(_view(project, _stuck(rota=route)))) == 1
    said = _speech(1, "kenji", "Junta duas coisas.", saida="dividir")
    view = _view(project, ended, said, _stuck(rota=MEETING), me="gerente")
    (matter,) = matters(view)
    mind = load_mind("gerente_escritorio")
    desk = ProjectDesk(
        Scripted(),
        avatar_id="gerente",
        model="claude-fable-5-2",
        system=decision_system(mind),
        tools=mind.decision,
        team={"livia": Member("Lívia", ("programar",))},
    )
    assert "- Kenji apoia `dividir`: Junta duas coisas." in desk.brief(view, matter)
    alone = desk.brief(_view(project, _stuck(), me="gerente"), matter)
    assert "reunião de rota" not in alone  # sem reunião, o texto é o de antes: as fitas valem


# ----------------------------------------------------------------------------- o pior caso


def test_o_pior_caso_de_uma_reuniao_cabe_nos_cinquenta_centavos() -> None:
    """Os três devs e o gerente com os modelos das fichas, cada um com o maior texto que pode ler e
    a saída inteira. Conta-se um token a cada três caracteres, folgado para o português."""
    prices = load_env(REPO / "config" / "env" / "local.yaml").models
    models = {
        "kenji": "openai/gpt-6.2-astra",
        "livia": "google/gemini-4-neon",
        "tiago": "claude-opus-5-5",
    }
    doc = meetings()
    tools = len(json.dumps(doc["tools"]["opening"], ensure_ascii=False))
    heard = len(models) * (TEXT_MAX + QUESTIONS_PER_TURN * 300)
    items = len(json.dumps(doc["items"], ensure_ascii=False))
    total = 0.0
    for who, model in models.items():
        mind = load_mind(f"{who}_escritorio")
        system = len(mind.card) + len(mind.notes) + len(doc["meeting"]) + len(doc["opening"])
        read = (system + tools + items + REQUEST_MAX + heard) // 3
        total += cost_usd(ModelUsage(read, SAY_TOKENS), prices[model])
    assert total <= 0.50, f"US$ {total:.2f}"
    planner = cost_usd(
        ModelUsage((REQUEST_MAX + 12_000) // 3, SPEC_TOKENS), prices["claude-opus-5-5"]
    )
    assert planner <= 0.25, f"US$ {planner:.2f}"
