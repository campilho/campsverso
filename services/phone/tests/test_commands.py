"""Os comandos do usuário pela linha (o M29, o passo 5): o que começa com uma barra."""

from campsverso_phone.commands import HELP, QUIET_HOURS, Command, parse, plain

NAMES = {"tiago": "Tiago", "kenji": "Kenji", "livia": "Lívia", "gerente": "Camps"}


def test_o_que_nao_comeca_com_barra_e_um_recado() -> None:
    assert parse("oi, tudo bem?") is None
    assert parse("  ") is None
    assert parse("e o /estado?") is None


def test_os_comandos_simples_e_os_apelidos() -> None:
    for name in ("estado", "parar", "religar", "fechar", "ajuda"):
        assert parse(f"/{name}") == Command(name)
    assert parse("/Estado@campsverso_bot") == Command("estado")
    assert parse("/start") == Command("ajuda")
    assert parse("/help") == Command("ajuda")


def test_o_comando_que_nao_existe_vira_a_ajuda_com_o_problema() -> None:
    assert parse("/dormir") == Command("ajuda", problem="não conheço o /dormir")
    assert parse("/") == Command("ajuda", problem="não entendi o comando")
    assert "/quieto 2" in HELP


def test_o_quieto_quer_as_horas() -> None:
    assert parse("/quieto") == Command("quieto", hours=QUIET_HOURS)
    assert parse("/quieto 3") == Command("quieto", hours=3.0)
    assert parse("/quieto 1,5h") == Command("quieto", hours=1.5)
    assert parse("/quieto 0") == Command("quieto", hours=0.0)
    for wrong in ("/quieto 25", "/quieto -1", "/quieto muito"):
        found = parse(wrong)
        assert found is not None, wrong
        assert found.name == "ajuda", wrong


def test_o_abrir_le_os_nomes_pelo_id_ou_pelo_nome_da_tela() -> None:
    assert parse("/abrir", NAMES) == Command("abrir")
    assert parse("/abrir tiago,livia", NAMES) == Command("abrir", devs=("tiago", "livia"))
    assert parse("/abrir Lívia  Kenji, lívia", NAMES) == Command("abrir", devs=("livia", "kenji"))
    # O nome que a central não conhece segue como veio, e o kernel o recusa.
    assert parse("/abrir joana", NAMES) == Command("abrir", devs=("joana",))
    assert parse("/abrir a/b", NAMES) == Command("ajuda", problem="não conheço 'a/b'")
    assert plain(" Lívia ") == "livia"


def test_o_pausar_quer_um_dev_so() -> None:
    assert parse("/pausar Lívia", NAMES) == Command("pausar", devs=("livia",))
    assert parse("/pausar", NAMES) == Command("ajuda", problem="o /pausar quer o nome de um dev")
    two = parse("/pausar tiago livia", NAMES)
    assert two == Command("ajuda", problem="o /pausar quer o nome de um dev")
    assert parse("/pausar a/b", NAMES) == Command("ajuda", problem="não conheço 'a/b'")


def test_o_teto_quer_os_dolares_do_projeto() -> None:
    assert parse("/teto 40") == Command("teto", usd=40.0)
    assert parse("/teto US$ 32,50") == Command("teto", usd=32.5)
    for bad in ("/teto", "/teto muito", "/teto -5", "/teto 1e2", "/teto 40 50"):
        found = parse(bad)
        assert found is not None
        assert found.problem == "o /teto quer os dólares do projeto, como /teto 40"
    for far in ("/teto 400", "/teto 0"):
        found = parse(far)
        assert found is not None
        assert found.problem is not None
        assert "até 100 dólares" in found.problem
