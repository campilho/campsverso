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

As duas foram gravadas de novo em 16/dez (o M34, ADR-0105), com as ferramentas do laço na mesa, e
o modelo fez o mesmo. A cena do laço (`CENA=gerente-laco`, 1 chamada, US$ 0,0067): o Tiago fecha
cada sessão com a mesma falha e reflete por um caminho que repete o anterior; o modelo pausou,
dizendo que o caminho novo repete o que já falhou, e o pedido foi para "Travado" pela pausa antes
do máximo de reflexões. O total das três gravações foi US$ 0,016.
"""

from campsverso_adapters import RecordingModel
from campsverso_testkit.fita import FIXTURES, run_manager

TAPE = FIXTURES / "gerente.jsonl"
PROOF = FIXTURES / "gerente-prova.jsonl"
LOOP = FIXTURES / "gerente-laco.jsonl"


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


async def test_a_mente_do_gerente_pausa_o_dev_em_laco_reproduz_da_fita() -> None:
    """O critério do M34 (ADR-0105): a mente do gerente pausa um dev em laço, pela ficha."""
    summary = await run_manager(RecordingModel(None, LOOP, "replay"), "gerente-laco")
    assert (summary["calls"], summary["replayed"], summary["charged"]) == (1, 1, 0)
    assert summary["failed"] == 0
    assert summary["hands"] == []
    assert summary["paused"] == [1]
    assert summary["parked"] == {"1": "pausa"}
