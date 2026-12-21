"""O andar da decisão do gerente (o M35, ADR-0106, decisão 5): os assuntos de um projeto que ele
acha no quadro, o que o modelo lê, o ato de cada ferramenta e a falha, que nunca aceita."""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters import DiskBlobStore, MemoryTelemetry
from campsverso_controller_runner.manager_desk import (
    DIFF_MAX,
    Member,
    ProjectDesk,
    decision_system,
    matters,
)
from campsverso_controller_runner.manager_mind import ManagerMind
from campsverso_controller_runner.runner import load_controller, load_mind
from campsverso_ports import (
    ModelCallError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
)

HEAD = "a" * 40
REF = "office-teste/pedido-002/x.patch"
DIFF = "diff --git a/docs/a.md b/docs/a.md\n+# O título\n"
TEAM = {
    "kenji": Member("Kenji", ("programar",)),
    "livia": Member("Lívia", ("programar",)),
    "tiago": Member("Tiago", ("planejar", "programar")),
}
BOARD = {"x": 4, "y": 2}
FAR = {"x": 16, "y": 9}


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


def _ticket(**attributes: Any) -> dict[str, Any]:
    return {
        "entity_id": "pedido-002",
        "kind": "ticket",
        "attributes": {
            "numero": 2,
            "titulo": "A rota",
            "descricao": "A rota da ficha.",
            "aceite": "Responde 404 sem a pessoa.",
            "tamanho": "P",
            "estado": "entregue",
            "dono": "kenji",
            "projeto": "projeto-x",
            "funcao": "programar",
            "patch": REF,
            "pr": 2,
            "pr_estado": "aberto",
            "pr_topo": HEAD,
            "pr_ci": "success",
            "revisao_topo": HEAD,
            "revisao_graves": 0,
            "revisao_veredito": "mesclar",
            "revisao_texto": "1. **leve** · docs/a.md:1 · o nome.",
            **attributes,
        },
    }


def _plan_ticket(**attributes: Any) -> dict[str, Any]:
    return {**_ticket(numero=1, titulo="O plano", funcao="planejar", **attributes)}


def _project(**attributes: Any) -> dict[str, Any]:
    return {
        "entity_id": "projeto-x",
        "kind": "project",
        "attributes": {
            "titulo": "A tela da ficha",
            "requisito": "A tela só de leitura de cada pessoa.",
            "estado": "em_andamento",
            **attributes,
        },
    }


def _item(order: int, title: str) -> dict[str, Any]:
    return {
        "entity_id": f"plano-001-{order:02d}",
        "kind": "plan_item",
        "attributes": {
            "projeto": "projeto-x",
            "ordem": order,
            "titulo": title,
            "aceite": "Pronto.",
            "tamanho": "P",
            "funcao": "programar",
        },
    }


def _view(*entities: dict[str, Any], at: dict[str, int] = FAR) -> dict[str, Any]:
    return {
        "clock": {"tick": 5, "sim_time": "2026-12-21T10:00:00-03:00", "day": 1},
        "self": {"entity_id": "gerente", "position": at},
        "entities": [
            {"entity_id": "gerente", "kind": "avatar", "position": at},
            {"entity_id": "quadro", "kind": "board", "position": BOARD},
            *entities,
        ],
        "containers": [],
    }


def _desk(port: Scripted, tmp_path: Path, diff: str = DIFF) -> tuple[ProjectDesk, MemoryTelemetry]:
    store, telemetry = DiskBlobStore(tmp_path), MemoryTelemetry()
    store.put(REF, diff.encode())
    about = {"summary": "entregar o pedido 2: fiz a rota"}
    store.put(REF.removesuffix(".patch") + ".json", json.dumps(about).encode())
    mind = load_mind("gerente_escritorio")
    desk = ProjectDesk(
        port,
        avatar_id="gerente",
        model="claude-fable-5-2",
        system=decision_system(mind),
        tools=mind.decision,
        team=TEAM,
        deliveries=store,
        telemetry=telemetry,
    )
    return desk, telemetry


async def _step(
    desk: ProjectDesk, view: dict[str, Any], *, rejected: bool = False, money: Any = None
) -> dict[str, Any] | None:
    return await desk.step(view, rejected=rejected, money=money or {})


def test_as_instrucoes_levam_o_cartao_a_alcada_e_as_cinco_ferramentas() -> None:
    mind = load_mind("gerente_escritorio")
    system = decision_system(mind)
    assert "Você é o Camps" in system
    assert "**Nunca:**\n- mesclar no main" in system
    names = [t["name"] for t in mind.decision]
    assert names == ["aceitar", "devolver", "dividir", "perguntar", "levar_plano"]


@pytest.mark.parametrize(
    ("ticket", "project", "kind"),
    [
        ({}, {}, "entrega"),
        ({"pr_ci": "pending"}, {}, None),  # o CI ainda roda: nem se gasta a chamada
        ({"revisao_topo": None}, {}, None),
        ({"revisao_graves": 1}, {}, None),
        ({"aceite_topo": HEAD}, {}, None),  # já aceita, espera a mesclagem
        ({"com_dono": True}, {}, None),
        ({"estado": "fazendo"}, {}, None),
        ({"pr_estado": None}, {}, None),  # o PR ainda não abriu
        ({"pr_estado": None, "patch": None}, {}, "entrega"),
        ({}, {"estado": "pausado"}, None),
        ({"escalado": "revisor", "revisao_graves": 1}, {}, "travado"),
        ({"projeto": None}, {}, None),
        ({"funcao": "planejar"}, {"estado": "planejando", "plano": None}, None),
        ({"funcao": "planejar"}, {"estado": "planejando", "plano": 3}, "plano"),
    ],
)
def test_o_que_espera_o_gerente(
    ticket: dict[str, Any], project: dict[str, Any], kind: str | None
) -> None:
    found = matters(_view(_ticket(**ticket), _project(**project)))
    assert [m.kind for m in found] == ([] if kind is None else [kind])


def test_o_assunto_que_ja_foi_ao_telefone_espera_o_proprietario() -> None:
    hand = {
        "entity_id": "mao-001",
        "kind": "hand",
        "attributes": {"pedido": "pedido-002", "assunto": "entrega", "estado": "aberta"},
    }
    assert matters(_view(_ticket(), _project(), hand)) == []


async def test_o_modelo_le_a_entrega_inteira_e_a_mente_aceita_no_quadro(tmp_path: Path) -> None:
    port = Scripted(_use("aceitar", motivo="A rota está em docs/a.md."))
    desk, _ = _desk(port, tmp_path)
    view = _view(_ticket(), _project())
    first = await _step(desk, view)
    assert first is not None
    assert (first["action"], first["params"]) == ("move", {"near": "quadro"})
    second = await _step(desk, _view(_ticket(), _project(), at=BOARD))
    assert second is not None
    assert (second["action"], second["params"]) == ("accept_ticket", {"target": "pedido-002"})
    (request,) = port.requests  # uma chamada só, com o modelo e o dono do gasto
    assert (request.model, request.purpose) == ("claude-fable-5-2", "manager_decision")
    assert request.ticket_id == "pedido-002"
    said = str(request.messages[0]["content"][0]["text"])
    for piece in (
        "A tela só de leitura",
        "Responde 404 sem a pessoa.",
        "fiz a rota",
        "O CI: verde",
        "docs/a.md:1 · o nome",
        "+# O título",
        "Lívia (id livia): programar",
    ):
        assert piece in said
    assert await _step(desk, _view(_ticket(aceite_topo=HEAD), _project(), at=BOARD)) is None


async def test_o_diff_grande_vai_cortado_e_diz_que_foi(tmp_path: Path) -> None:
    port = Scripted(_use("perguntar", pergunta="O diff não coube."))
    desk, _ = _desk(port, tmp_path, "x" * (DIFF_MAX + 7))
    await _step(desk, _view(_ticket(), _project()))
    said = str(port.requests[0].messages[0]["content"][0]["text"])
    assert "o diff foi cortado aqui: faltam 7 caracteres" in said


async def test_devolver_leva_o_comentario_e_so_um_dev_da_funcao(tmp_path: Path) -> None:
    for dev, kept in (("livia", "livia"), ("vigia", None), ("", None)):
        port = Scripted(_use("devolver", comentario="Falta o 404.", dev=dev))
        desk, _ = _desk(port, tmp_path)
        found = await _step(desk, _view(_ticket(), _project(), at=BOARD))
        assert found is not None
        assert found["action"] == "return_ticket"
        assert found["params"].get("assignee") == kept
        assert found["params"]["comment"] == "Falta o 404."


@pytest.mark.parametrize(
    "answer",
    [
        ModelCallError("timeout", "demorou"),
        [],  # a recusa do modelo, sem conteúdo
        [{"type": "text", "text": "Aceite."}],
        _use("dividir", partes=[]),  # não serve a uma entrega
        _use("levar_plano", resumo="O plano."),
        _use("devolver", comentario="  "),
        _use("inventada"),
    ],
)
async def test_a_falha_nunca_aceita_pergunta_ao_proprietario(
    answer: list[dict[str, Any]] | Exception, tmp_path: Path
) -> None:
    desk, _ = _desk(Scripted(answer), tmp_path)
    found = await _step(desk, _view(_ticket(), _project()))
    assert found is not None
    assert (found["action"], found["params"]["target"]) == ("ask_owner", "pedido-002")
    assert "Não consegui decidir" in found["params"]["question"]


async def test_o_ato_recusado_vira_a_pergunta_e_a_pergunta_recusada_encerra(tmp_path: Path) -> None:
    port = Scripted(_use("aceitar", motivo="Tudo lá."))
    desk, _ = _desk(port, tmp_path)
    view = _view(_ticket(), _project(), at=BOARD)
    first = await _step(desk, view)
    assert first is not None
    assert first["action"] == "accept_ticket"
    again = await _step(desk, view)  # cancelada no meio, não recusada: de novo, sem outra chamada
    assert again is not None
    assert again["action"] == "accept_ticket"
    asked = await _step(desk, view, rejected=True)
    assert asked is not None
    assert asked["action"] == "ask_owner"
    assert await _step(desk, view, rejected=True) is None
    assert await _step(desk, view) is None
    assert len(port.requests) == 1


async def test_o_travado_se_divide_com_as_partes_inteiras(tmp_path: Path) -> None:
    part = {"titulo": "A rota", "descricao": "Só ela.", "aceite": "Responde.", "tamanho": "P"}
    stuck = _ticket(escalado="conflito", comentario="O ramo andou.")
    port = Scripted(_use("dividir", partes=[part, part]))
    desk, _ = _desk(port, tmp_path)
    found = await _step(desk, _view(stuck, _project(), at=BOARD))
    assert found is not None
    assert found["action"] == "split_ticket"
    assert found["params"]["parts"][0] == {
        "title": "A rota",
        "description": "Só ela.",
        "acceptance": "Responde.",
        "size": "P",
    }
    said = str(port.requests[0].messages[0]["content"][0]["text"])
    assert "O último motivo (conflito):\nO ramo andou." in said
    long = {**part, "aceite": "x" * 501}  # um aceite cortado mudaria o pedido
    desk, _ = _desk(Scripted(_use("dividir", partes=[part, long])), tmp_path)
    found = await _step(desk, _view(stuck, _project(), at=BOARD))
    assert found is not None
    assert found["action"] == "ask_owner"


async def test_o_plano_vai_ao_telefone_com_o_resumo_de_onde_o_gerente_esta(tmp_path: Path) -> None:
    ticket, project = _plan_ticket(), _project(estado="planejando", plano=2)
    items = (_item(1, "A rota"), _item(2, "As abas"))
    port = Scripted(_use("levar_plano", resumo="Dois pedidos: a rota e as abas."))
    desk, _ = _desk(port, tmp_path)
    found = await _step(desk, _view(ticket, project, *items))
    assert found is not None
    assert found["action"] == "ask_owner"
    assert found["params"]["question"] == "Dois pedidos: a rota e as abas."
    desk, _ = _desk(Scripted(ModelCallError("timeout", "demorou")), tmp_path)
    found = await _step(desk, _view(ticket, project, *items))
    assert found is not None
    assert found["params"]["question"].endswith("com 2 pedidos:\n1. A rota\n2. As abas")


async def test_o_teto_subiu_e_a_mesa_solta_o_pedido_sem_modelo(tmp_path: Path) -> None:
    parked = _ticket(estado="travado", travado_por="estacionar")
    view = _view(parked, _project(estado="pausado"), at=BOARD)
    desk, _ = _desk(Scripted(), tmp_path)
    over = {"projeto-x": {"spent_usd": 25.1, "limit_usd": 25.0}}
    assert await _step(desk, view, money=over) is None
    room = {"projeto-x": {"spent_usd": 25.1, "limit_usd": 40.0}}
    found = await _step(desk, view, money=room)
    assert found is not None
    assert (found["action"], found["params"]) == ("release_ticket", {"target": "pedido-002"})


async def test_na_mente_a_mao_vem_antes_e_o_teto_do_dia_desliga_a_mesa(tmp_path: Path) -> None:
    port = Scripted(_use("ligar"), _use("aceitar", motivo="Tudo lá."))
    desk, telemetry = _desk(port, tmp_path)
    mind = ManagerMind(
        load_controller("escritorio", "gerente"),
        load_mind("gerente_escritorio"),
        port,
        controller_id="llm/gerente",
        avatar_id="gerente",
        model="claude-sonnet-5-5",
        desk=desk,
        telemetry=telemetry,
    )
    parts = mind.drain_events()[0]["data"]["parts"]
    assert [p["name"] for p in parts] == ["mesa", "decisao", "reuniao"]
    hand = {
        "entity_id": "mao-001",
        "kind": "hand",
        "attributes": {
            "numero": 1,
            "dev": "livia",
            "pedido": "pedido-003",
            "pedido_numero": 3,
            "pergunta": "Qual cor?",
            "estado": "aberta",
        },
    }

    def seen(*entities: dict[str, Any]) -> dict[str, Any]:
        decision = {"reason": "action_completed"}
        view: dict[str, Any] = {**_view(*entities, at=BOARD), "weather": {}}
        return {"avatar_id": "gerente", "decision": decision, "as_of_tick": 5, "view": view}

    first = await mind.decide(seen(hand, _ticket(), _project()))
    assert first is not None
    assert first["action"] == "phone_hand"
    mind.on_budget({"exceeded": ["day"]})
    off = await mind.decide(seen(_ticket(), _project()))
    assert off is None or off["action"] != "accept_ticket"
    mind.on_budget({"exceeded": []})
    second = await mind.decide(seen(_ticket(), _project()))
    assert second is not None
    assert second["action"] == "accept_ticket"
    assert [r.model for r in port.requests] == ["claude-sonnet-5-5", "claude-fable-5-2"]


def test_a_equipe_le_as_funcoes_da_ficha_pelo_nome() -> None:
    """A função da ficha é um modelo com `root`: a equipe guarda o nome, e não "root='planejar'"
    (o defeito achado no M38, em 21/dez)."""
    from campsverso_contracts.models import DataFichaV1
    from campsverso_controller_runner.manager_desk import team_of

    ficha = DataFichaV1.model_validate(
        {
            "type": "campsverso.data.ficha.v1",
            "id": "ana",
            "name": "Ana",
            "role": "dev",
            "functions": ["planejar", "programar"],
        }
    )
    assert team_of({"ana": ficha})["ana"].functions == ("planejar", "programar")
