"""O gerente de mente diante de uma mão que o pedido responde, reproduzido da fita (o M29, o
passo 8; ADR-0098, o adendo de 6/dez).

A fita foi gravada em 6/dez com `make fita CARTUCHO=office_campsverso CENA=gerente`, com o Sonnet
5.5 no esforço baixo (1 chamada, uns US$ 0,006). O Tiago levanta a mão no pedido dos recados, que
já diz "um arquivo por dia, com a data no nome"; o modelo respondeu sozinho pelo botão 1, citando o
pedido, e a mente conferiu o trecho. O CI só a reproduz: o mesmo pedido ao modelo, sem rede e sem
custo. Se o cartão, a mesa, a cena ou o texto da mão mudarem o que vai ao modelo, a fita deixa de
bater, e é preciso gravar de novo (um centavo).

A prova das três mãos foi gravada em 6/dez com `CENA=gerente-prova` (3 chamadas, US$ 0,0072): a mão
que o pedido responde, a que só o humano sabe e a de um pedido que se contradiz (um arquivo só no
que fazer, um por semana no aceite). O modelo respondeu a primeira e ligou nas outras duas; na
terceira, apontou a contradição antes de ligar.
"""

from campsverso_adapters import RecordingModel
from campsverso_testkit.fita import FIXTURES, run_manager

TAPE = FIXTURES / "gerente.jsonl"
PROOF = FIXTURES / "gerente-prova.jsonl"


async def test_a_mente_do_gerente_responde_pelo_pedido_reproduz_da_fita() -> None:
    summary = await run_manager(RecordingModel(None, TAPE, "replay"), "gerente")
    assert (summary["calls"], summary["replayed"], summary["charged"]) == (1, 1, 0)
    assert summary["failed"] == 0  # nenhum pedido fora da fita
    assert summary["hands"] == ["respondeu"]
    (answer,) = summary["answers"].values()
    assert answer.startswith("Um por dia: o pedido 1 diz: “")
    assert "um arquivo por dia, com a data no nome" in answer


async def test_a_prova_das_tres_maos_reproduz_da_fita() -> None:
    summary = await run_manager(RecordingModel(None, PROOF, "replay"), "gerente-prova")
    assert (summary["calls"], summary["replayed"], summary["charged"]) == (3, 3, 0)
    assert summary["failed"] == 0
    # O pedido responde, só o humano sabe, o pedido se contradiz: uma resposta e duas ligações.
    assert summary["hands"] == ["respondeu", "ligou", "ligou"]
    assert list(summary["answers"]) == ["1"]
