import json
import shutil
from pathlib import Path

from campsverso_tools.contracts import catalog, checks


def test_contratos_do_repositorio_seguem_as_convencoes(contracts: catalog.Contracts) -> None:
    assert checks.check_conventions(contracts) == []


def test_exemplos_do_repositorio_validam_e_cobrem_todos_os_tipos(
    contracts: catalog.Contracts,
) -> None:
    assert checks.check_examples(contracts) == []


def test_catalogo_tem_77_eventos_e_11_comandos(contracts: catalog.Contracts) -> None:
    """Os 38 da v0.1, os dois de sono v2 (ADR-0042), o delta da percepção (ADR-0056), os quatro de
    modelo e orçamento (ADR-0058), os cinco de memória (ADR-0060), a entidade guardada
    (ADR-0062), a entidade removida, a troca de estação e a planta comida (ADR-0067), a entrada
    e a saída do avatar e os três do contrato de trabalho (ADR-0072), a fala, o relógio que
    alcança o real, com o comando dele, e os cinco do pedido do escritório (ADR-0078), e os dois
    avisos do orçamento na v2, os tetos mudados e o comando deles (ADR-0080), e a sessão com o
    tick em milissegundos (ADR-0081), e o passo na oficina e o robô da bancada, que começa e
    termina (ADR-0080), e os quatro do PR do dev, com o comando do vigia (ADR-0083, ADR-0084), e a
    troca de versão, com o comando dela (ADR-0083), e os dois da convocação (a parte 5 do M25), e a
    luz da sala (ADR-0088), e o passo das mãos e o fim da sessão (ADR-0089), e a devolução maior
    (ADR-0092), e o pedido arquivado (a emenda da ADR-0093 de 28/nov), e o computador do dev
    (ADR-0096), e os três da mão levantada (ADR-0098), com o comando da resposta pelo telefone (o
    adendo da central), e a mão ligada (o gerente liga), e o freio das mentes, com o comando dele,
    e a visita aberta e fechada pelo telefone, com os dois comandos dela, e o recado, com o comando
    dele (o passo 5 do M29), e a trava atingida e as mensagens mandada e recebida pela linha (o
    passo 6), e o pedido do código do telefone pela tela (o passo 7), e a sessão aberta e
    fechada, a trava, a reflexão, o pedido estacionado e solto e a pausa do gerente, com o comando
    do `/pausar` (o M32, ADR-0103), e as instruções da mente (o M34, ADR-0105), e os quatro do
    projeto, com o comando do plano (o M35, ADR-0106), e os oito e os quatro da integração no
    ramo do projeto, da homologação e do PR final, e o pedido dividido e a rodada
    de ajustes, e a homologação que falha, com o comando dela,
    e a pergunta ao FOS 9000 (o M36, ADR-0107), e os nove da abertura de um projeto e da reunião,
    com o comando da resposta pelo telefone (o M37, ADR-0108), e o desenho de um dev, com o
    comando do publicador (o M38, ADR-0110)."""
    kinds = [f.kind for f in contracts.by_type.values()]
    assert kinds.count("event") == 138
    assert kinds.count("command") == 28


def test_exemplo_invalido_em_valid_quebra_o_check(contracts_copy: Path) -> None:
    """Critério de aceite do M0: um exemplo inválido quebra o CI."""
    invalid = contracts_copy / "examples" / "invalid" / "04-regra-oculta-como-world.json"
    event = json.loads(invalid.read_text(encoding="utf-8"))["event"]
    target = contracts_copy / "examples" / "valid" / f"{event['type']}--intruso.json"
    target.write_text(json.dumps(event), encoding="utf-8")

    codes = {p.code for p in checks.check_examples(catalog.load(contracts_copy))}

    assert codes == {"valid_example_fails"}


def test_tipo_sem_exemplo_quebra_o_check(contracts_copy: Path) -> None:
    (contracts_copy / "examples" / "valid" / "campsverso.world.clock.paused.v1.json").unlink()

    problems = checks.check_examples(catalog.load(contracts_copy))

    assert [p.code for p in problems] == ["missing_example"]


def test_exemplo_invalido_que_passa_quebra_o_check(contracts_copy: Path) -> None:
    valid = contracts_copy / "examples" / "valid" / "campsverso.world.clock.paused.v1.json"
    document = {
        "expect_error": "payload_schema",
        "event": json.loads(valid.read_text(encoding="utf-8")),
    }
    (contracts_copy / "examples" / "invalid" / "99-passa.json").write_text(
        json.dumps(document), encoding="utf-8"
    )

    problems = checks.check_examples(catalog.load(contracts_copy))

    assert [p.code for p in problems] == ["invalid_example_passes"]


def test_schema_com_campo_camel_case_quebra_as_convencoes(contracts_copy: Path) -> None:
    path = contracts_copy / "events" / "world" / "clock.paused.v1.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    schema["properties"]["pausedBy"] = {"type": "string"}
    path.write_text(json.dumps(schema), encoding="utf-8")

    codes = {p.code for p in checks.check_conventions(catalog.load(contracts_copy))}

    assert codes == {"field_name"}


def test_comando_com_visibilidade_diferente_de_observer_quebra_as_convencoes(
    contracts_copy: Path,
) -> None:
    path = contracts_copy / "commands" / "clock" / "pause.v1.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    schema["x-visibility"] = "agent"
    path.write_text(json.dumps(schema), encoding="utf-8")

    codes = {p.code for p in checks.check_conventions(catalog.load(contracts_copy))}

    assert "visibility" in codes


def test_schema_fora_do_lugar_quebra_as_convencoes(contracts_copy: Path) -> None:
    source = contracts_copy / "events" / "world" / "clock.paused.v1.schema.json"
    shutil.move(source, contracts_copy / "events" / "action" / "clock.paused.v1.schema.json")

    codes = {p.code for p in checks.check_conventions(catalog.load(contracts_copy))}

    assert {"schema_id", "type_name"} <= codes


def test_o_produtor_e_um_papel_ou_uma_lista_de_papeis(contracts_copy: Path) -> None:
    """O M29 (ADR-0098): o registro das travas sai de três processos, e o contrato diz os três."""
    path = contracts_copy / "events" / "world" / "clock.paused.v1.schema.json"
    schema = json.loads(path.read_text(encoding="utf-8"))
    for producer, ok in (
        (["kernel", "phone"], True),
        (["kernel"], False),  # a lista tem pelo menos dois
        (["kernel", "kernel"], False),
        (["kernel", "alguem"], False),
        ("alguem", False),
    ):
        schema["x-producer"] = producer
        path.write_text(json.dumps(schema), encoding="utf-8")
        codes = {p.code for p in checks.check_conventions(catalog.load(contracts_copy))}
        assert ("producer" not in codes) is ok, producer
