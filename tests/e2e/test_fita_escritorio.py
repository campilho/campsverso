"""A manhã do escritório com o dev pensando com o modelo, reproduzida da fita (o plano do M24, §8).

A fita foi gravada de novo em 21/dez com `make fita CARTUCHO=office_campsverso`, com o Sonnet 5.5
(12 chamadas, US$ 0,049), no M38 (ADR-0110): o que vai ao modelo mudou com a equipagem, e a fita de
17/dez deixou de bater. A de 17/dez, na parte 1 do M35 (ADR-0106), com a função de planejar do
Tiago nas instruções da sessão dele, tinha 14 chamadas (US$ 0,036). A de 7/dez tinha 13
chamadas. A de 5/dez, no
passo 1 do M29 (ADR-0098), com a ferramenta `levantar_mao` e o parágrafo "Quando a decisão não é
sua", tinha 14 (US$ 0,050); o Tiago não levantou a mão nos dois pedidos, que não deixam dúvida. A
de 3/dez, no PR #8 do mundo 04, com o
robô telefone na bancada (a criação do M28, ADR-0096), tinha 13 chamadas (US$ 0,027). A de
29/nov, com a Lívia na sala, parada nesta manhã como o Kenji, tinha 13 chamadas (US$ 0,029). A de
23/nov, do M27 (ADR-0093), com o Kenji, o bom-dia a cada dev e a ferramenta `agir`, tinha 13
chamadas; a de 22/nov, com o Tiago e o Camps (ADR-0092), 14; a de 21/nov, 14, e a de 20/nov, 17.
É o bom-dia do gerente e os pedidos das 9:30 e das 10:30 do mundo de teste, com a oficina no
repositório de exemplo (`tests/fixtures/oficina`). O CI só a reproduz: os mesmos pedidos ao modelo,
na mesma ordem, sem rede e sem custo. Se a mente, a oficina ou o mundo mudarem o que vai ao modelo,
a fita deixa de bater, e é preciso gravar de novo (uns centavos).
"""

from campsverso_adapters import RecordingModel
from campsverso_testkit.fita import FIXTURES, run_office

TAPE = FIXTURES / "escritorio-manha.jsonl"


async def test_a_manha_do_escritorio_com_o_modelo_reproduz_da_fita() -> None:
    summary = await run_office(RecordingModel(None, TAPE, "replay"))
    assert (summary["calls"], summary["replayed"], summary["charged"]) == (12, 12, 0)
    assert summary["failed"] == 0  # nenhum pedido fora da fita
    assert summary["replies"] == 1  # o bom-dia do gerente
    assert summary["sessions"] == 2
    assert summary["unfinished"] == []
    assert summary["delivered"] == ["pedido-001", "pedido-002"]
    assert summary["patches"] == 2
    # A busca virou um robô irmão do testador, com o teste rodado; o resumo do diário, lido. Com o
    # briefing apontando os arquivos, o dev olhou menos pastas (eram 4 `ver_arquivos`; na de 3/dez,
    # 2; na de 5/dez, 3; na de 7/dez, com a constituição maior nas notas, 2; na de 17/dez, 3; na
    # de 21/dez, 2). Na de 21/dez, o Tiago escreveu dois arquivos e não editou nenhum; na de 17/dez,
    # escreveu dois e editou um, como na de 29/nov (na de 23/nov e na de 7/dez, escreveu os três).
    assert summary["steps"] == {
        "buscar": 1,
        "escrever": 2,
        "ler": 3,
        "pronto": 2,
        "rodar_testes": 1,
        "ver_arquivos": 2,
    }
    assert summary["robots"] == 2  # o briefing, que abriu cada uma das duas sessões
