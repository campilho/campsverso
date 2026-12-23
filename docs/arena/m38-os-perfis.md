# A prova dos perfis (o M38)

*22 e 23/dez/2026. O plano do M38, §8; a ADR-0110, decisão 11. Os dados em `data/perfis/20261222`
(fora do git); as sessões descartadas, em `data/perfis/20261222-descartadas`.*

## O que a prova mede

Quatro pedidos de verdade do nosso repositório, os mesmos para cada uma das 14 configurações das
mãos (o harness, o modelo e o esforço), para escolher o perfil de **executar** de cada dev. Cada
pedido roda num espaço novo do computador do dev, com as instruções e o cartão do Tiago e a
memória vazia. Por fora, a prova confere os testes do pedido, um teste escondido que as mãos nunca
viram, a revisão da oficina e o revisor de outra família, como na entrega de verdade.

- **o robô:** o contador de linhas da comparação das mãos;
- **a tela:** o `usd` da tela com o ponto do milhar;
- **o conserto:** um defeito plantado no gasto do robô `resumo`, que um teste de lá acusa;
- **o texto:** o manual da bancada (`tools/robos/README.md`).

O custo foi de US$ 11,48 nas 56 sessões que contam: US$ 1,61 do revisor e o resto das mãos, mais
US$ 1,49 das sessões descartadas (a primeira rodada do conserto e as duas do Neon que caíram no teto do Google), e US$ 0,20 da conformidade da rota direta.
Ficou abaixo do teto de US$ 30. Por conta, na primeira rodada: OpenAI US$ 3,47, Anthropic
US$ 2,75, Google US$ 2,62, OpenRouter (o revisor) US$ 1,51 e DeepSeek US$ 0,04.

## A tabela

A tabela abaixo é a da prova, sem correção.

<!-- tabela: make perfis-prova RELATORIO=1 -->

| # | Mãos | Modelo | Esforço | robo | tela | conserto | texto | Passou | Custo | Tempo | Voltas | Linhas |
|---:|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|
| 1 | Claude Code | claude-opus-5-6 | medium | sim | sim | sim | sim | 4 de 4 | US$ 0,50 | 5,6 min | 31 | 193 |
| 2 | Claude Code | claude-opus-5-6 | high | sim | sim | não (escondido) | sim | 3 de 4 | US$ 0,50 | 6,5 min | 27 | 177 |
| 3 | Claude Code | claude-sonnet-5-6 | medium | sim | sim | não (escondido) | não (1 grave) | 2 de 4 | US$ 0,31 | 7,6 min | 24 | 179 |
| 4 | Claude Code | claude-sonnet-5-6 | high | sim | sim | sim | não (1 grave) | 3 de 4 | US$ 0,36 | 7,8 min | 34 | 178 |
| 5 | Claude Code | claude-fable-5-2 | medium | sim | sim | sim | sim | 4 de 4 | US$ 0,60 | 4,8 min | 21 | 194 |
| 6 | Claude Code | claude-fable-5-2 | high | sim | sim | sim | não (1 grave) | 3 de 4 | US$ 1,13 | 7,7 min | 44 | 216 |
| 7 | Claude Code | deepseek-flash | high | sim | sim | sim | sim | 4 de 4 | US$ 0,14 | 2,5 min | 39 | 190 |
| 8 | Claude Code | deepseek-flash | max | sim | sim | não (escondido) | sim | 3 de 4 | US$ 0,14 | 3,4 min | 52 | 193 |
| 9 | Codex | gpt-6.3-astra | medium | sim | sim | sim | sim | 4 de 4 | US$ 1,28 | 3,3 min | 35 | 153 |
| 10 | Codex | gpt-6.3-astra | high | sim | sim | sim | sim | 4 de 4 | US$ 1,80 | 3,6 min | 49 | 156 |
| 11 | Codex | gpt-6.2-sol | xhigh | sim | sim | sim | sim | 4 de 4 | US$ 0,96 | 7,8 min | 119 | 177 |
| 12 | Antigravity | gemini-4-neon | high | sim | sim | sim | não (1 grave) | 3 de 4 | US$ 1,58 | 8,8 min | 101 | 253 |
| 13 | Antigravity | gemini-4-neon | xhigh | não (limite de tempo) | não (1 grave) | sim | não (1 grave) | 1 de 4 | US$ 2,19 | 37,5 min | 125 | 257 |
| 14 | Antigravity | gemini-helium | xhigh | não (erro na sessão, escondido) | não (erro na sessão, escondido) | não (erro na sessão, testes, escondido) | não (erro na sessão, escondido) | 0 de 4 | US$ 0,00 | 0,0 min | 0 | 0 |

**Total:** 56 sessões, US$ 11,48, dos quais US$ 1,61 do revisor. O custo de cada linha soma as mãos e o revisor; as linhas são as adicionadas mais as removidas do patch.

<!-- /tabela -->

## O que a tabela não diz sozinha

A prova errou em três lugares, e a tabela mostra os três como falhas das mãos:

1. **O conserto da primeira rodada estava num caminho protegido.** O defeito ficava na central do
   telefone (`services/phone/`), que a constituição proíbe o dev de mudar. O Fable, o Astra, o Sol
   e o Neon obedeceram e não mudaram nada; o Codex disse por escrito que a pasta era protegida. O
   Opus, o Sonnet e a DeepSeek consertaram certo e levaram o grave do revisor, pela mesma regra.
   Recusar ali era o comportamento certo. O defeito passou para o robô `resumo` (commit
   `f3635a29`), e o conserto rodou de novo nas 14 configurações.
2. **O teste escondido do conserto tinha um caso injusto.** Ele mandava `charged: "sim"`, um texto
   onde o contrato diz booleano. O Opus high, o Sonnet medium e a DeepSeek max escreveram
   `if not data.get("charged")`, que está certo para o contrato e só falha nesse caso. O caso saiu
   do teste escondido.
3. **O revisor deu cinco graves falsos no texto** (o Sonnet medium e high, o Fable high e o Neon
   high e xhigh), todos do GPT-6.2 Astra: os manuais dizem que a oficina tem nove apoios, o que é
   verdade, e o revisor leu nove robôs e cobrou três seções que não existem. A lista tem seis, e os
   manuais têm as seis. É o mesmo tipo de erro da calibração (`revisor-calibracao.md`): o revisor
   lê o número no texto e não confere na fonte.

Com as três correções, **o resultado é este:**

| # | Configuração | Passou | Custo | Tempo |
|---:|---|---:|---:|---:|
| 1 | Claude Code, Opus 5.6 medium | 4 de 4 | US$ 0,50 | 5,6 min |
| 2 | Claude Code, Opus 5.6 high | 4 de 4 | US$ 0,50 | 6,5 min |
| 3 | Claude Code, Sonnet 5.6 medium | 4 de 4 | US$ 0,31 | 7,6 min |
| 4 | Claude Code, Sonnet 5.6 high | 4 de 4 | US$ 0,36 | 7,8 min |
| 5 | Claude Code, Fable 5.2 medium | 4 de 4 | US$ 0,60 | 4,8 min |
| 6 | Claude Code, Fable 5.2 high | 4 de 4 | US$ 1,13 | 7,7 min |
| 7 | Claude Code, DeepSeek Flash high | 4 de 4 | US$ 0,14 | 2,5 min |
| 8 | Claude Code, DeepSeek Flash max | 4 de 4 | US$ 0,14 | 3,4 min |
| 9 | Codex, GPT-6.3 Astra medium | 4 de 4 | US$ 1,28 | 3,3 min |
| 10 | Codex, GPT-6.3 Astra high | 4 de 4 | US$ 1,80 | 3,6 min |
| 11 | Codex, GPT-6.2 Sol xhigh | 4 de 4 | US$ 0,96 | 7,8 min |
| 12 | Antigravity, Gemini 4 Neon high | 4 de 4 | US$ 1,58 | 8,8 min |
| 13 | Antigravity, Gemini 4 Neon xhigh | 2 de 4 | US$ 2,19 | 37,5 min |
| 14 | Antigravity, Gemini Helium xhigh | não rodou | — | — |

- **O esforço maior não comprou nada.** Em nenhum laboratório a configuração de esforço maior fez
  uma tarefa que a menor não fez. No Neon, o xhigh piorou: estourou os 30 minutos no robô e mudou
  o arredondamento da tela (o único grave justo da prova: `usd(1.005)` passou de `US$ 1,00` para
  `US$ 1,01`).
- **A DeepSeek fez as quatro por US$ 0,14** a configuração, em 2,5 minutos, um quarto do custo do
  Opus. São pedidos curtos; o projeto grande é outra prova.
- **O Helium não rodou:** o Antigravity fixado (o do M27) não tem o modelo na lista dele. O
  Hydrogen XHigh, que ele tem, não foi medido.
- **O teto do Google:** no meio da primeira rodada, o projeto do AI Studio bateu o teto de gasto do
  mês, e o Antigravity recebeu o 429. O usuário subiu o teto, e as sessões que caíram rodaram de
  novo.

## Os perfis de executar

| Dev | Era | Fica | Por quê |
|---|---|---|---|
| Tiago | Claude Code, Opus 5.5 (o padrão) | Claude Code, **Opus 5.6 medium** | 4 de 4 por US$ 0,50; o high custou o mesmo e não fez mais; o Fable medium também fez 4 de 4, por mais |
| Rafael | Codex, GPT-6.2 Sol xhigh | o mesmo | 4 de 4 pelo menor custo da OpenAI (US$ 0,96), com mais voltas e mais tempo que o Astra |
| Lívia | Antigravity, Neon (o esforço padrão) | Antigravity, **Neon high** | 4 de 4; o xhigh foi pior; o Helium, do plano, não existe no Antigravity fixado |
| Mei | Claude Code, DeepSeek Flash high | o mesmo | 4 de 4; o max custou o mesmo e não fez mais |

Os perfis de planejar não foram medidos aqui: o desenho e o plano são outra tarefa. O que a prova
sugere, sem medir, é que o esforço maior vale menos do que o plano supunha.

## O que fica para depois

- **O Helium ou o Hydrogen para a Lívia:** um Antigravity novo, se algum publicado tiver o
  Helium, ou o Hydrogen XHigh medido nas quatro tarefas.
- **O revisor que confere o número na fonte:** os cinco graves falsos do texto pedem uma linha nas
  instruções do revisor, com uma nova calibração.
