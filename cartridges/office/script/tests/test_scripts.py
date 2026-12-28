"""Os scripts do escritório (ADR-0078): a decisão de cada um a partir de uma foto."""

from typing import Any

from campsverso_office_script import (
    DevScript,
    GuardScript,
    ManagerScript,
    TelephonistScript,
    scripts,
    staff,
    staff_for_tests,
    staff_with_line,
)
from campsverso_office_script.scripts import question_of


def _ticket(number: int, estado: str, dono: str | None = None, trabalho: int = 0) -> dict[str, Any]:
    return {
        "entity_id": f"pedido-{number:03d}",
        "kind": "ticket",
        "container_id": "quadro",
        "attributes": {
            "numero": number,
            "titulo": f"Pedido {number}",
            "estado": estado,
            "dono": dono,
            "tamanho": "P",
            "trabalho": trabalho,
            "comentario": None,
        },
    }


def _view(
    me: str = "camps",
    at: tuple[int, int] = (3, 2),  # ao lado do quadro, na parede (ADR-0082)
    hhmm: str = "10:00",
    tickets: list[dict[str, Any]] | None = None,
    heard: list[dict[str, Any]] | None = None,
    manager_in: bool = True,
    copa: bool = False,
    day: int = 1,
) -> dict[str, Any]:
    entities: list[dict[str, Any]] = [
        {"entity_id": "quadro", "kind": "board", "position": {"x": 3, "y": 1}, "attributes": {}},
        {
            "entity_id": "mesa",
            "kind": "desk",
            "position": {"x": 4, "y": 4},
            "attributes": {"dono": "camps"},
        },
        {"entity_id": "cadeira", "kind": "chair", "position": {"x": 4, "y": 5}, "attributes": {}},
        {
            "entity_id": "camps",
            "kind": "avatar",
            "position": {"x": at[0], "y": at[1]},
            "attributes": {"papel": "dev"},
        },
        {
            "entity_id": "gerente",
            "kind": "avatar",
            **({"position": {"x": 3, "y": 2}} if manager_in else {}),
            "attributes": {"papel": "gerente"},
        },
        *(tickets or []),
        *(COPA if copa else []),
    ]
    view: dict[str, Any] = {
        "clock": {
            "tick": 0,
            "sim_time": f"2026-11-16T{hhmm}:00-03:00",
            "day": day,
            "phase": "manha",
        },
        "weather": {"condition": "desconhecido", "day": 1},
        "self": {
            "entity_id": me,
            "position": {"x": at[0], "y": at[1]},
            "needs": {},
            "asleep": False,
        },
        "containers": [],
        "entities": entities,
    }
    if heard:
        view["heard"] = heard
    return view


def _thing(entity_id: str, kind: str, x: int, y: int) -> dict[str, Any]:
    return {"entity_id": entity_id, "kind": kind, "position": {"x": x, "y": y}, "attributes": {}}


# A copa e o banheiro na planta nova (ADR-0082): a linha da cozinha na linha 9, as mesinhas com as
# cadeiras de lado na 11, e as portas do banheiro na parede de baixo, para o corredor.
COPA: list[dict[str, Any]] = [
    _thing("lixeira", "trash", 12, 9),
    _thing("maquina-cafe", "coffee_machine", 13, 9),
    _thing("micro-ondas", "microwave", 16, 9),
    _thing("geladeira", "fridge", 17, 9),
    _thing("bebedouro", "water_cooler", 18, 9),
    _thing("mesa-copa-1", "copa_table", 13, 11),
    _thing("cadeira-copa-1", "copa_chair", 12, 11),
    _thing("porta-banheiro", "restroom_door", 2, 13),
    _thing("sofa", "sofa", 16, 5),
]


def _dev() -> DevScript:
    script = DevScript.load()
    script.greeted = 1  # o bom-dia já foi
    return script


def test_o_dev_nao_responde_a_outro_dev() -> None:
    # A emenda de 28/nov da ADR-0093: dois devs que se respondem não param mais.
    heard = [{"tick": 5, "avatar_id": "kenji", "text": "Até já!", "listener_id": "camps"}]
    view = _view(heard=heard, tickets=[_ticket(1, "a_fazer")])
    view["entities"].append(
        {
            "entity_id": "kenji",
            "kind": "avatar",
            "position": {"x": 4, "y": 9},
            "attributes": {"papel": "dev"},
        }
    )
    proposal = _dev().decide(view)
    assert proposal["action"] != "say"


def test_o_bom_dia_e_de_quem_chega_e_nao_de_quem_ja_estava_na_troca_de_versao() -> None:
    """Na troca de versão, o processo sobe de novo e esquece: os quatro diziam bom dia outra vez."""
    door = _thing("porta", "door", 9, 13)

    def first(at: tuple[int, int]) -> dict[str, Any]:
        view = _view(at=at)
        view["entities"].append(door)
        return dict(DevScript.load().decide(view))

    assert first((9, 15))["params"] == {"text": "Bom dia!", "to": "gerente"}
    assert first((4, 5))["action"] != "say"


def test_o_dev_responde_a_quem_falou_com_ele_antes_de_tudo() -> None:
    heard = [{"tick": 5, "avatar_id": "gerente", "text": "Tudo certo?", "listener_id": "camps"}]
    proposal = _dev().decide(_view(heard=heard, tickets=[_ticket(1, "a_fazer")]))
    assert proposal["action"] == "say"
    assert proposal["params"] == {"text": "Anotado.", "to": "gerente"}


def test_o_dev_pega_o_pedido_mais_antigo_no_quadro() -> None:
    view = _view(tickets=[_ticket(2, "a_fazer"), _ticket(1, "a_fazer")])
    proposal = _dev().decide(view)
    assert proposal == {
        "action": "take_ticket",
        "params": {"target": "pedido-001"},
        "intent": "pegar o pedido 1",
    }
    far = _dev().decide(_view(at=(4, 5), tickets=[_ticket(1, "a_fazer")]))
    assert far["action"] == "move"
    assert far["params"] == {"near": "quadro"}


def test_o_pedido_que_o_kernel_recusou_espera_antes_de_outra_tentativa() -> None:
    """No exame da v0.5, uma dev recusada tentou pegar o mesmo pedido a cada quatro segundos."""
    dev = _dev()
    board = [_ticket(1, "a_fazer")]
    assert dev.decide(_view(hhmm="10:00", tickets=board))["action"] == "take_ticket"
    assert dev.decide(_view(hhmm="10:01", tickets=board))["action"] != "take_ticket"
    other = dev.decide(_view(hhmm="10:01", tickets=[*board, _ticket(2, "a_fazer")]))
    assert other["params"] == {"target": "pedido-002"}  # os outros não esperam
    assert dev.decide(_view(hhmm="10:05", tickets=board))["params"] == {"target": "pedido-001"}
    # O que ele pegou e voltou ao quadro não foi recusado: pega de novo na hora.
    dev.decide(_view(hhmm="10:06", tickets=[_ticket(1, "fazendo", dono="camps")]))
    assert dev.decide(_view(hhmm="10:07", tickets=board))["params"] == {"target": "pedido-001"}


def test_o_dev_so_pega_o_pedido_dele_ou_o_de_ninguem() -> None:
    """ADR-0093, decisão 8: o pedido 1 é de outro dev; o dev-script pega o 2, que é de ninguém."""
    other = {**_ticket(1, "a_fazer")}
    other["attributes"] = {**other["attributes"], "para": "kenji"}
    proposal = _dev().decide(_view(tickets=[other, _ticket(2, "a_fazer")]))
    assert proposal["params"] == {"target": "pedido-002"}
    mine = {**_ticket(1, "a_fazer")}
    mine["attributes"] = {**mine["attributes"], "para": "camps"}
    assert _dev().decide(_view(tickets=[mine]))["params"] == {"target": "pedido-001"}


def test_o_dev_cumpre_o_que_prometeu_na_conversa() -> None:
    """ADR-0093, decisão 10: o café prometido na conversa: andar até a máquina e tomar; ir para casa
    é na hora; sem a coisa na sala, o desejo some."""
    dev = _dev()
    machine = {"entity_id": "cafeteira", "kind": "coffee_machine", "position": {"x": 12, "y": 3}}
    far = _view(at=(4, 5))
    far["entities"].append(machine)
    dev.wish = "coffee"
    walk = dev.decide(far)
    assert (walk["action"], walk["params"]) == ("move", {"near": "cafeteira"})
    assert dev.wish == "coffee"
    near = _view(at=(11, 3))
    near["entities"].append(machine)
    coffee = dev.decide(near)
    assert coffee["action"] == "coffee"
    assert dev.wish is None
    dev.wish = "go_home"
    assert dev.decide(_view(at=(4, 5)))["action"] == "go_home"
    dev.wish = "videogame"  # sem sofá na sala
    assert dev.decide(_view(at=(4, 5)))["action"] != "videogame"
    assert dev.wish is None


def test_o_dev_avisa_trabalha_em_blocos_e_entrega() -> None:
    dev = _dev()
    doing = [_ticket(1, "fazendo", "camps")]
    assert dev.decide(_view(at=(4, 5), tickets=doing))["action"] == "say"  # avisa que pegou
    work = dev.decide(_view(at=(4, 5), tickets=doing))
    assert work["action"] == "work"
    assert work["params"] == {"seconds": 60}
    walk = dev.decide(_view(at=(3, 2), tickets=doing))
    assert walk["action"] == "move"
    assert walk["params"] == {"target": {"x": 4, "y": 5}}
    done = [_ticket(1, "fazendo", "camps", trabalho=900)]
    deliver = dev.decide(_view(at=(4, 5), tickets=done))
    assert deliver["action"] == "deliver"
    # A sessão na oficina (ADR-0080): o controlador a roda antes de propor a entrega.
    session = deliver["workshop"]
    assert session["ticket_id"] == "pedido-001"
    assert [step["tool"] for step in session["steps"]] == [
        "ler",
        "escrever",
        "ver_mudancas",
        "pronto",
    ]
    assert session["steps"][1]["args"]["path"] == "docs/oficina/pedido-001.md"


def test_antes_de_entregar_o_dev_chama_o_robo_que_tem_reserva() -> None:
    """O testador na bancada, com os argumentos do registro (`reserva`): o dev-script o chama
    depois de escrever. O robô sem reserva fica na bancada (só a mente sabe o que pedir a ele)."""
    done = [_ticket(1, "fazendo", "camps", trabalho=900)]
    tester = {
        "entity_id": "robo-testador",
        "kind": "robot",
        "position": {"x": 7, "y": 4},
        "attributes": {"nome": "testador", "modulo": "tools.robos.testador", "reserva": "a b"},
    }
    reviewer = {
        "entity_id": "robo-revisor",
        "kind": "robot",
        "position": {"x": 8, "y": 4},
        "attributes": {"nome": "revisor", "modulo": "tools.robos.revisor"},
    }
    view = _view(at=(4, 5), tickets=[*done, reviewer, tester])
    dev = _dev()
    dev.announced.add("pedido-001")
    session = dev.decide(view)["workshop"]
    assert [step["tool"] for step in session["steps"]] == [
        "ler",
        "escrever",
        "chamar_robo",
        "ver_mudancas",
        "pronto",
    ]
    assert session["steps"][2]["args"] == {
        "robo": "robo-testador",
        "modulo": "tools.robos.testador",
        "argumentos": ["a", "b"],
    }


def test_o_dev_avisa_que_vai_almocar_uma_vez_nos_minutos_antes() -> None:
    dev = _dev()
    doing = [_ticket(1, "fazendo", "camps")]
    dev.announced.add("pedido-001")
    assert dev.decide(_view(at=(4, 5), hhmm="11:57", tickets=doing))["action"] == "work"
    notice = dev.decide(_view(at=(4, 5), hhmm="11:58", tickets=doing))
    assert notice["action"] == "say"
    assert notice["params"] == {"text": "Hora do almoço. Vou para a copa.", "to": "gerente"}
    assert dev.decide(_view(at=(4, 5), hhmm="11:59", tickets=doing))["action"] == "work"
    alone = _dev().decide(_view(at=(4, 5), hhmm="11:59", manager_in=False))
    assert alone["params"] == {
        "text": "Hora do almoço. Vou para a copa."
    }  # sem o gerente, para a sala


def test_com_a_mao_levantada_o_dev_nao_trabalha_nem_pega_outro_pedido() -> None:
    """A mão fica no pedido (o M29, o adendo de 5/dez da ADR-0098): a rotina, até a resposta."""
    dev = _dev()
    dev.announced.add("pedido-001")  # o aviso do pedido que pegou já foi
    waiting = _ticket(1, "fazendo", "camps", trabalho=120)
    waiting["attributes"]["mao"] = "mao-001"
    tickets = [waiting, _ticket(2, "a_fazer")]
    proposal = dev.decide(_view(at=(4, 5), tickets=tickets))
    assert proposal["action"] == "wait"
    assert proposal["params"] == {"seconds": 60}
    waiting["attributes"]["mao"] = None  # respondida: volta ao trabalho
    assert dev.decide(_view(at=(4, 5), tickets=tickets))["action"] == "work"


def test_a_pergunta_do_pedido_vem_da_linha_pergunta() -> None:
    def ask(text: str) -> tuple[str, list[str]] | None:
        ticket = _ticket(1, "fazendo", "camps")
        ticket["attributes"]["descricao"] = text
        return question_of(ticket)

    text = "O robô dos recados.\nPergunta: um arquivo por dia ou um só? (um por dia / um só)\n"
    assert ask(text) == ("um arquivo por dia ou um só?", ["um por dia", "um só"])
    assert ask("Pergunta: posso apagar os antigos?") == ("posso apagar os antigos?", [])
    assert ask("O robô dos recados. Um por dia ou um só?") is None  # sem a linha, nada
    assert ask("") is None


def test_o_dev_script_levanta_a_mao_uma_vez_e_repete_a_resposta() -> None:
    """O demo e a tela (o M29): a linha "Pergunta:" do pedido vira a mão; a resposta, uma fala."""
    dev = _dev()
    dev.announced.add("pedido-001")
    doing = _ticket(1, "fazendo", "camps")
    doing["attributes"]["descricao"] = (
        "Recados.\nPergunta: um por dia ou um só? (um por dia / um só)"
    )
    raised = dev.decide(_view(at=(4, 5), tickets=[doing]))
    assert raised == {
        "action": "raise_hand",
        "params": {
            "question": "um por dia ou um só?",
            "options": ["um por dia", "um só"],
            "fallback": "Sigo por: um por dia.",
        },
        "intent": "perguntar ao gerente no pedido 1",
    }
    # Recusada ou vencida, a mão não volta: o dev trabalha no pedido.
    assert dev.decide(_view(at=(4, 5), tickets=[doing]))["action"] == "work"
    hand = {
        "entity_id": "mao-001",
        "kind": "hand",
        "attributes": {"pedido": "pedido-001", "estado": "respondida", "resposta": "um só"},
    }
    said = dev.decide(_view(at=(4, 5), tickets=[doing, hand]))
    assert said["action"] == "say"
    assert said["params"] == {"text": "Certo: um só.", "to": "gerente"}
    assert dev.decide(_view(at=(4, 5), tickets=[doing, hand]))["action"] == "work"


def test_o_dev_do_teste_do_laco_pergunta_de_novo_a_cada_resposta() -> None:
    """O dev do teste do laço (o M29): com `asks_again`, a resposta repetida e outra mão."""
    dev = _dev()
    dev.config = {**dev.config, "asks_again": True}
    dev.announced.add("pedido-001")
    doing = _ticket(1, "fazendo", "camps")
    doing["attributes"]["descricao"] = "Recados.\nPergunta: um por dia ou um só? (um / outro)"
    assert dev.decide(_view(at=(4, 5), tickets=[doing]))["action"] == "raise_hand"
    hand = {
        "entity_id": "mao-001",
        "kind": "hand",
        "attributes": {"pedido": "pedido-001", "estado": "respondida", "resposta": "um"},
    }
    assert dev.decide(_view(at=(4, 5), tickets=[doing, hand]))["action"] == "say"
    assert dev.decide(_view(at=(4, 5), tickets=[doing, hand]))["action"] == "raise_hand"


def test_sem_pedido_o_dev_espera_na_mesa() -> None:
    proposal = _dev().decide(_view(at=(4, 5)))
    assert proposal["action"] == "wait"
    assert proposal["params"] == {"seconds": 60}


def test_o_vigia_faz_a_ronda_no_comeco_da_hora_e_senta_no_resto() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    rounds = guard.decide(_view(me="vigia", at=(11, 14), hhmm="22:02"))
    assert rounds["action"] == "move"
    assert rounds["intent"] == "fazer a ronda"
    seated = guard.decide(_view(me="vigia", at=(11, 14), hhmm="22:30"))  # o posto, no corredor
    assert seated["action"] == "wait"
    # No ponto da vez, ele fica olhando a sala; antes, voltava à cadeira e ia de novo ao ponto,
    # indo e vindo da porta a cada segundo (o escritório vivo, 21/nov às 11:00).
    looking = guard.decide(_view(me="vigia", at=(9, 12), hhmm="11:00"))
    assert (looking["action"], looking["intent"]) == ("wait", "olhar a sala")
    following = guard.decide(_view(me="vigia", at=(9, 12), hhmm="11:02"))
    assert (following["action"], following["intent"]) == ("move", "fazer a ronda")


def test_atrasado_o_vigia_faz_a_ronda_inteira_em_ordem() -> None:
    """O achado do usuário no sandbox a 720x (5/dez): o ponto era o da vez no relógio, e o vigia,
    que levava minutos do mundo para andar, chegava ao primeiro com a ronda acabada e voltava ao
    posto. Agora ele passa por todos os pontos, em ordem: atrasado, olha uma vez e segue."""
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    points = [(9, 12), (11, 3), (12, 6), (7, 10), (15, 10)]
    first = guard.decide(_view(me="vigia", at=(11, 14), hhmm="03:00"))
    assert first["params"] == {"target": {"x": 9, "y": 12}}
    minute = 3
    for index, (x, y) in enumerate(points):
        hhmm = f"03:{minute:02d}"
        looking = guard.decide(_view(me="vigia", at=(x, y), hhmm=hhmm))
        assert (looking["action"], looking["intent"]) == ("wait", "olhar a sala")
        leaving = guard.decide(_view(me="vigia", at=(x, y), hhmm=f"03:{minute + 1:02d}"))
        if index + 1 < len(points):  # a vez do ponto seguinte já passou: segue para ele
            nx, ny = points[index + 1]
            assert leaving["params"] == {"target": {"x": nx, "y": ny}}
        else:  # o último: a ronda acabou, e ele volta ao posto
            assert leaving["intent"] == "voltar para a cadeira"
        minute += 5  # cada trecho leva uns minutos do mundo
    assert guard.decide(_view(me="vigia", at=(11, 14), hhmm="03:28"))["intent"] == "vigiar"
    # Na hora seguinte, outra ronda, do primeiro ponto.
    again = guard.decide(_view(me="vigia", at=(11, 14), hhmm="04:01"))
    assert again["params"] == {"target": {"x": 9, "y": 12}}


def test_a_ronda_que_nao_acabou_na_meia_hora_fica_para_a_hora_seguinte() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    assert guard.decide(_view(me="vigia", at=(11, 14), hhmm="05:00"))["intent"] == "fazer a ronda"
    late = guard.decide(_view(me="vigia", at=(12, 12), hhmm="05:30"))
    assert late["intent"] == "voltar para a cadeira"


SWITCH = {"entity_id": "interruptor", "kind": "light_switch", "position": {"x": 10, "y": 13}}


def _night(
    at: tuple[int, int], hhmm: str, lit: bool, heard: list[dict[str, Any]] | None = None
) -> dict[str, Any]:
    """A foto do vigia à noite, sozinho na sala (sem o dev e sem o gerente), com o interruptor."""
    view = _view(me="vigia", at=at, hhmm=hhmm, heard=heard, manager_in=False)
    view["entities"] = [
        e for e in view["entities"] if e["kind"] != "avatar" or e["entity_id"] == "vigia"
    ]
    view["entities"].append(
        {
            "entity_id": "vigia",
            "kind": "avatar",
            "position": {"x": at[0], "y": at[1]},
            "attributes": {"papel": "vigia"},
        }
    )
    view["entities"].append({**SWITCH, "attributes": {"acesa": lit}})
    return view


def test_o_vigia_atende_o_pedido_da_luz_e_vai_acender_no_interruptor() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    asked = [
        {
            "avatar_id": "gerente",
            "listener_id": "vigia",
            "text": "@Vigia pode acender a luz da sala?",
        }
    ]
    reply = guard.decide(_night((11, 14), "22:30", lit=False, heard=asked))
    assert (reply["action"], reply["params"]) == (
        "say",
        {"text": "Já vou acender a luz.", "to": "gerente"},
    )
    going = guard.decide(_night((15, 10), "22:30", lit=False))  # na copa: vai ao interruptor
    assert (going["action"], going["params"]) == ("move", {"near": "interruptor"})
    switching = guard.decide(_night((10, 12), "22:30", lit=False))
    assert switching["action"] == "light_on"
    back = guard.decide(_night((10, 12), "22:30", lit=True))
    assert back["intent"] == "voltar para a cadeira"  # acesa: volta ao posto


def test_o_vigia_so_atende_a_luz_quando_falam_com_ele() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    other = [{"avatar_id": "gerente", "listener_id": "camps", "text": "Acende a luz, Camps?"}]
    assert guard.decide(_night((11, 14), "22:30", lit=False, heard=other))["action"] == "wait"
    named = [{"avatar_id": "gerente", "text": "Vigia, apaga a luz por favor."}]
    reply = guard.decide(_night((11, 14), "22:30", lit=True, heard=named))
    assert reply["params"]["text"] == "Já vou apagar a luz."
    assert guard.wanted is False


def test_na_ronda_o_vigia_apaga_a_sala_vazia_e_com_gente_deixa_acesa() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    waiting = guard.decide(_night((9, 12), "23:00", lit=True))
    assert (waiting["action"], waiting["params"]) == ("wait", {"seconds": 25})
    empty = guard.decide(_night((9, 12), "23:00", lit=True))
    assert (empty["action"], empty["params"]) == ("light_off", {})  # ao lado do interruptor
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    busy = _night((9, 12), "23:00", lit=True)
    busy["entities"].append(
        {
            "entity_id": "gerente",
            "kind": "avatar",
            "position": {"x": 5, "y": 6},
            "attributes": {"papel": "gerente"},
        }
    )
    assert guard.decide(busy)["action"] != "light_off"


def test_na_ronda_o_vigia_espera_uma_vez_so_antes_de_ir_ao_interruptor() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    waiting = guard.decide(_night((15, 10), "18:00", lit=True))
    assert (waiting["action"], waiting["params"]) == ("wait", {"seconds": 25})
    going = guard.decide(_night((15, 10), "18:00", lit=True))
    assert (going["action"], going["params"]) == ("move", {"near": "interruptor"})
    midway = guard.decide(_night((12, 12), "18:00", lit=True))  # no caminho: não espera de novo
    assert (midway["action"], midway["params"]) == ("move", {"near": "interruptor"})
    switching = guard.decide(_night((10, 12), "18:00", lit=True))
    assert (switching["action"], switching["params"]) == ("light_off", {})


def test_se_alguem_entrar_durante_a_espera_o_vigia_deixa_a_luz_acesa() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    waiting = guard.decide(_night((9, 12), "18:00", lit=True))
    assert (waiting["action"], waiting["params"]) == ("wait", {"seconds": 25})
    arrived = _night((9, 12), "18:00", lit=True)
    arrived["entities"].append(
        {
            "entity_id": "gerente",
            "kind": "avatar",
            "position": {"x": 9, "y": 15},
            "attributes": {"papel": "gerente"},
        }
    )
    stay = guard.decide(arrived)
    assert stay["action"] != "light_off"
    assert stay["intent"] == "olhar a sala"
    # Se a pessoa sair de novo na mesma hora, o vigia espera outra vez antes de apagar.
    again = guard.decide(_night((9, 12), "18:01", lit=True))
    assert (again["action"], again["params"]) == ("wait", {"seconds": 25})


def test_o_pedido_falado_para_apagar_a_luz_nao_espera() -> None:
    guard = staff("vigia")
    assert isinstance(guard, GuardScript)
    asked = [{"avatar_id": "gerente", "listener_id": "vigia", "text": "@Vigia apaga a luz."}]
    reply = guard.decide(_night((15, 10), "18:00", lit=True, heard=asked))
    assert (reply["action"], reply["params"]) == (
        "say",
        {"text": "Já vou apagar a luz.", "to": "gerente"},
    )
    going = guard.decide(_night((15, 10), "18:00", lit=True))
    assert (going["action"], going["params"]) == ("move", {"near": "interruptor"})
    switching = guard.decide(_night((10, 12), "18:00", lit=True))
    assert (switching["action"], switching["params"]) == ("light_off", {})


def test_o_gerente_script_escreve_o_que_venceu_e_devolve_um_de_cada_tres() -> None:
    manager = staff_for_tests("gerente")
    assert isinstance(manager, ManagerScript)
    manager.greeted, manager.greeted_devs = 1, {"camps"}  # o bom-dia de hoje já foi
    write = manager.decide(_view(me="gerente", at=(3, 2), hhmm="09:31"))
    assert write["action"] == "write_ticket"
    assert write["params"]["title"] == "Ferramenta de busca no código (dia 1)"
    third = [_ticket(3, "entregue", "camps")]
    returned = manager.decide(_view(me="gerente", at=(3, 2), hhmm="09:00", tickets=third))
    assert returned["action"] == "return_ticket"
    first = [_ticket(1, "entregue", "camps")]
    accepted = manager.decide(_view(me="gerente", at=(3, 2), hhmm="09:00", tickets=first))
    assert accepted["action"] == "accept_ticket"


def test_o_gerente_script_com_a_linha_liga_a_mao_antes_do_quadro() -> None:
    """O teste do laço e o soak com a linha (o M29): com `phones`, o gerente-script também liga."""
    manager = staff_for_tests("gerente")
    assert isinstance(manager, ManagerScript)
    manager.greeted, manager.greeted_devs = 1, {"camps"}  # o bom-dia de hoje já foi
    view = _view(me="gerente", at=(3, 2), hhmm="09:31")
    view["entities"] += [_hand(1, ligada="gerente"), _hand(2)]
    assert manager.decide(view)["action"] == "write_ticket"  # sem a linha, a mão fica na tela
    manager.config = {**manager.config, "phones": True}
    assert manager.decide(view) == {
        "action": "phone_hand",
        "params": {"target": "mao-002"},
        "intent": "ligar para o celular com a mão do pedido 5",
    }


def test_o_gerente_do_soak_com_a_linha_pergunta_em_cada_pedido_e_liga() -> None:
    manager = staff_with_line("gerente")
    assert isinstance(manager, ManagerScript)
    assert manager.config["phones"] is True
    plain = staff_for_tests("gerente")
    assert isinstance(plain, ManagerScript)
    for ticket, base in zip(manager.config["tickets"], plain.config["tickets"], strict=True):
        assert ticket["description"].startswith(base["description"])
        assert question_of({"attributes": {"descricao": ticket["description"]}}) == (
            "entrego hoje ou deixo para amanhã?",
            ["Hoje", "Amanhã"],
        )
    assert isinstance(staff_with_line("vigia"), GuardScript)


def test_o_gerente_script_da_bom_dia_a_cada_dev_uma_vez_por_dia() -> None:
    """ADR-0093: com dois devs na sala, um bom-dia para cada um, na ordem dos ids, e só uma vez."""
    manager = staff_for_tests("gerente")
    assert isinstance(manager, ManagerScript)
    view = _view(me="gerente", at=(3, 2), hhmm="09:05")
    kenji = {"entity_id": "kenji", "kind": "avatar", "position": {"x": 4, "y": 8}}
    view["entities"].append({**kenji, "attributes": {"papel": "dev"}})
    said = [manager.decide(view) for _ in range(3)]
    assert [(s["action"], s["params"].get("to")) for s in said[:2]] == [
        ("say", "camps"),
        ("say", "kenji"),
    ]
    assert said[2]["action"] != "say"


def test_o_gerente_script_nao_escreve_no_dia_em_que_o_dev_nao_veio() -> None:
    """No feriado e no fim de semana o dev não vem, e os pedidos ficariam para o dia útil seguinte
    (o soak de 5 dias do M23 caiu no 20/11)."""
    manager = staff_for_tests("gerente")
    assert isinstance(manager, ManagerScript)
    manager.greeted, manager.greeted_devs = 1, {"camps"}  # o bom-dia de hoje já foi
    holiday = _view(me="gerente", at=(3, 2), hhmm="09:31")
    for item in holiday["entities"]:
        if item["entity_id"] == "camps":
            del item["position"]
    assert manager.decide(holiday)["action"] == "wait"
    assert manager.decide(_view(me="gerente", at=(3, 2), hhmm="09:31"))["action"] == "write_ticket"


# ------------------------------------------------------------------ a rotina (ADR-0080)


def test_as_pausas_do_dia_saem_de_um_sorteio_que_se_repete() -> None:
    routine = _dev().routine
    assert routine is not None
    plan = routine.plan("camps", 3)
    assert plan == routine.plan("camps", 3)  # o mesmo dia, as mesmas pausas
    assert plan != routine.plan("camps", 4)
    assert sorted({action for _, action in plan}) == ["coffee", "drink", "restroom", "videogame"]
    assert all(9 * 60 + 20 <= minute <= 17 * 60 + 40 for minute, _ in plan)


def test_sem_pedido_a_rotina_vai_ate_a_coisa_e_faz_a_pausa() -> None:
    dev = _dev()
    assert dev.routine is not None
    first, action = dev.routine.plan("camps", 1)[0]
    hhmm = f"{first // 60:02d}:{first % 60:02d}"
    place = {"drink": "bebedouro", "coffee": "maquina-cafe", "restroom": "porta-banheiro"}[action]
    walk = dev.decide(_view(at=(4, 5), hhmm=hhmm, copa=True))
    assert walk["action"] == "move"
    assert walk["params"] == {"near": place}
    assert walk["intent"].startswith("rotina:")
    spot = next(e["position"] for e in COPA if e["entity_id"] == place)
    beside = (spot["x"], spot["y"] + 1)  # ao lado, para a conta do script
    done = dev.decide(_view(at=beside, hhmm=hhmm, copa=True))
    assert done["action"] == action
    again = dev.decide(_view(at=beside, hhmm=hhmm, copa=True))
    assert again["action"] != action  # cada pausa uma vez


def test_o_dev_convocado_nao_faz_as_pausas_que_ficaram_e_a_pausa_velha_fica_para_outro_dia() -> (
    None
):
    """O primeiro pedido do dev convocado (21/nov): ele chegou à noite e fez as pausas do dia que
    tinham ficado para trás, o videogame com elas, antes de olhar o quadro."""
    dev = _dev()
    assert dev.routine is not None
    plan = dev.routine.plan("camps", 1)
    night = _view(at=(4, 5), hhmm="20:30", copa=True)
    summoned = next(e for e in night["entities"] if e["entity_id"] == "camps")
    summoned["attributes"] = {**summoned["attributes"], "convocado_por": "gerente"}
    stay = dev.decide(night)
    assert not stay["intent"].startswith("rotina: ir"), stay  # nada de pausa: espera o pedido
    # Num dia normal, à noite sem convocação, as pausas do dia já passaram da hora: nenhuma vale.
    late = dev.decide(_view(at=(4, 5), hhmm="20:30", copa=True))
    assert not late["intent"].startswith("rotina: ir"), late
    assert dev.routine.done[1] == set(range(len(plan)))  # e ficam para outro dia


def test_na_hora_do_almoco_o_dev_vai_para_a_copa_mesmo_com_pedido() -> None:
    """O almoço em etapas (ADR-0082): a geladeira, o micro-ondas, a mesinha (sentado na cadeira de
    lado) e o lixo; depois, de volta ao pedido."""
    dev = _dev()
    dev.announced.add("pedido-001")
    doing = [_ticket(1, "fazendo", "camps")]

    def step(at: tuple[int, int], hhmm: str = "12:05") -> dict[str, Any]:
        return dev.decide(_view(at=at, hhmm=hhmm, tickets=doing, copa=True))

    assert step((4, 5))["params"] == {"near": "geladeira"}
    fridge = step((17, 10))
    assert (fridge["action"], fridge["intent"]) == ("fridge", "rotina: pegar o almoço na geladeira")
    assert step((17, 10))["action"] == "microwave"  # o micro-ondas fica ao lado, na diagonal
    assert step((17, 10))["params"] == {"target": {"x": 12, "y": 11}}  # a cadeira da copa
    eat = step((12, 11), "12:08")
    assert eat == {"action": "lunch", "params": {}, "intent": "rotina: almoçar na copa"}
    assert step((12, 11), "12:55")["params"] == {"near": "lixeira"}
    assert step((12, 10), "12:55")["action"] == "trash"
    back = step((12, 10), "12:56")
    assert back["params"] == {"target": {"x": 4, "y": 5}}  # de volta ao pedido


def test_a_rotina_joga_videogame_no_sofa_a_tarde() -> None:
    """ADR-0082: uma partida por dia, depois do almoço, do tapete logo abaixo do sofá."""
    dev = _dev()
    assert dev.routine is not None
    games = [m for m, action in dev.routine.plan("camps", 1) if action == "videogame"]
    assert len(games) == 1
    assert 13 * 60 <= games[0] <= 17 * 60 + 40
    dev.routine.done[1] = {
        i for i, (_, a) in enumerate(dev.routine.plan("camps", 1)) if a != "videogame"
    }
    hhmm = f"{games[0] // 60:02d}:{games[0] % 60:02d}"
    walk = dev.decide(_view(at=(4, 5), hhmm=hhmm, copa=True))
    assert walk["params"] == {"target": {"x": 16, "y": 6}}
    play = dev.decide(_view(at=(16, 6), hhmm=hhmm, copa=True))
    assert play["action"] == "videogame"


# ---------------------------------------------------------------------------------- o telefonista


def _meeting(*sitting: tuple[int, int]) -> list[dict[str, Any]]:
    """A mesa de reunião da reforma (ADR-0097): as cadeiras dos lados e as duas de costas, e quem
    já está sentado nelas."""
    chairs = [
        ("cadeira-reuniao-1", (15, 3), "direita"),
        ("cadeira-reuniao-2", (18, 3), "esquerda"),
        ("cadeira-reuniao-3", (16, 4), "costas"),
        ("cadeira-reuniao-4", (17, 4), "costas"),
    ]
    return [
        *(
            {
                "entity_id": name,
                "kind": "meeting_chair",
                "position": {"x": x, "y": y},
                "attributes": {"virada": facing},
            }
            for name, (x, y), facing in chairs
        ),
        *(
            {
                "entity_id": f"outro-{n}",
                "kind": "avatar",
                "position": {"x": x, "y": y},
                "attributes": {"papel": "dev"},
            }
            for n, (x, y) in enumerate(sitting)
        ),
    ]


def _hand(number: int, estado: str = "aberta", ligada: str | None = None) -> dict[str, Any]:
    return {
        "entity_id": f"mao-{number:03d}",
        "kind": "hand",
        "attributes": {
            "numero": number,
            "pedido_numero": number + 3,
            "estado": estado,
            "ligada": ligada,
        },
    }


def _telephonist_view(
    at: tuple[int, int], *extra: dict[str, Any], meeting: bool = True
) -> dict[str, Any]:
    view = _view(me="gerente", at=at)
    entities = [e for e in view["entities"] if e["entity_id"] != "gerente"]
    view["entities"] = [
        *entities,
        {
            "entity_id": "gerente",
            "kind": "avatar",
            "position": {"x": at[0], "y": at[1]},
            "attributes": {"papel": "gerente"},
        },
        *(_meeting() if meeting else []),
        *extra,
    ]
    return view


def test_o_telefonista_liga_a_mao_aberta_mais_antiga_que_ninguem_ligou() -> None:
    teller = staff("gerente")
    assert isinstance(teller, TelephonistScript)
    assert teller.controller_id == "script/gerente-telefonista"
    view = _telephonist_view(
        (16, 4), _hand(3), _hand(1, ligada="gerente"), _hand(2), _hand(4, estado="respondida")
    )
    assert teller.decide(view) == {
        "action": "phone_hand",
        "params": {"target": "mao-002"},
        "intent": "ligar para o celular com a mão do pedido 5",
    }


def test_sem_mao_o_telefonista_senta_de_costas_na_mesa_de_reuniao() -> None:
    teller = staff("gerente")
    walking = teller.decide(_telephonist_view((9, 15)))
    assert walking == {
        "action": "move",
        "params": {"target": {"x": 16, "y": 4}},
        "intent": "sentar à mesa de reunião",
    }
    seated = teller.decide(_telephonist_view((16, 4)))
    assert (seated["action"], seated["params"]) == ("wait", {"seconds": 20})
    # A cadeira de costas ocupada: a outra; já sentado na segunda, ele fica nela.
    view = _telephonist_view((9, 15), *_meeting((16, 4))[4:])
    assert teller.decide(view)["params"] == {"target": {"x": 17, "y": 4}}
    assert teller.decide(_telephonist_view((17, 4)))["action"] == "wait"


def test_no_mapa_sem_sala_de_reunioes_o_telefonista_espera_ao_lado_do_quadro() -> None:
    teller = staff("gerente")
    away = teller.decide(_telephonist_view((9, 15), meeting=False))
    assert (away["action"], away["params"]) == ("move", {"near": "quadro"})
    near = teller.decide(_telephonist_view((3, 2), meeting=False))
    assert near["action"] == "wait"


def test_o_mapa_pode_dizer_a_ronda_e_o_posto_do_vigia_na_porta() -> None:
    """A planta do FOS 9000 tem a porta em outro lugar (ADR-0107): os pontos vêm com o mapa; sem
    eles, valem os da configuração."""
    script = GuardScript(scripts.load_config()["vigia"])
    door: dict[str, Any] = {"entity_id": "porta", "kind": "door", "attributes": {}}
    assert script._beat({"entities": [door]})[1] == [11, 14]  # pyright: ignore[reportPrivateUsage]
    door["attributes"] = {"ronda": "13,12 17,3", "posto": "15,14"}
    beat = script._beat({"entities": [door]})  # pyright: ignore[reportPrivateUsage]
    assert beat == ([(13, 12), (17, 3)], (15, 14))
