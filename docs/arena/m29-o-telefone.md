# O telefone (6/dez/2026)

**O que é:** o relatório do M29 (ADR-0098; o plano em `docs/planos/m29-o-telefone.md`). O escritório ganhou uma linha de Telegram até o celular do usuário: o dev levanta a mão no mundo, o gerente leva a pergunta ao telefone, e a resposta volta ao dev. Aqui, o teste do laço, que não custou nada, e o dia vivo de domingo, 6/dez, com o "Para todos" do robô `resumo`. As travas vêm do `make travas`, lido do arquivo; os custos, dos fatos `llm.call.completed` de cada chamada.

## O "pronto quando" do plano

| O que o plano pediu | Como ficou |
|---|---|
| No escritório vivo, com o usuário fora do mundo, um dev levanta a mão, a pergunta chega ao Telegram, a resposta volta e o dev segue | **Sim, três vezes.** Os três devs perguntaram no dia vivo, o gerente levou cada pergunta ao telefone, o usuário respondeu da rua por um botão, e cada dev seguiu e entregou. |
| O teste do laço passa | **Sim** (`tests/e2e/test_laco.py`): a cota da hora para cada dev na terceira mão, e o fusível abre uma vez, com um alarme só. |
| O `/parar` desliga as mentes, e o `/religar` as volta | **Sim, nos testes** (o laço e a central). No dia vivo, ninguém precisou. |
| O `/abrir` fora do expediente traz o gerente e os devs, e o `/fechar` os manda embora | **Sim, no vivo:** o `/abrir`, às 16:28, trouxe os três, e o `/fechar`, às 17:09, os mandou embora. |
| O `make travas` mostra as travas do laço e as do dia vivo | **Sim.** O laço tem a tabela dele, conferida no teste; o dia vivo não disparou nenhuma trava. |
| O alarme chega ao telefone: o teto de gasto, o fusível e a troca recusada | **Sim.** O teto e o fusível, nos testes. A troca recusada, no vivo, sem querer: às 17:08, o supervisor recusou o `4f971a7`, e o alarme chegou ao celular (abaixo, "O que deu errado"). |

## O teste do laço (5/dez, de graça)

O laço de 24/nov de propósito: três devs que perguntam de novo a cada resposta, o gerente-script que leva cada mão ao telefone e um usuário falso que responde na hora e manda um recado a cada resposta, numa manhã em memória, no modo máximo (`tests/e2e/test_laco.py`).

- **A cota da hora** (`mao_por_hora`, 3) recusou a quarta mão de cada dev às 09:38 do mundo: 9 mãos, 9 respostas.
- **O fusível de saída** abriu uma vez, com um alarme só, e fechou no `/religar`, que soltou as mãos que esperavam.
- **A cota do dia** (20 mensagens) nunca foi atingida, e nenhuma mensagem foi largada por tentativas.
- **Os 9 recados** ficaram na tela do gerente, e nenhum chegou à percepção de um dev.

**Com o gerente de mente** (`tests/e2e/test_laco_da_mente.py`, 6/dez): as mesmas 9 mãos, todas respondidas na sala pela mente, com uma chamada ao modelo falso cada, e o telefone não tocou.

## O dia vivo (domingo, 6/dez)

O usuário escreveu o pedido como o Camps, "Para todos", às 16:19: os pedidos 4 (Kenji), 5 (Lívia) e 6 (Tiago). Depois saiu e convocou os devs da rua, pelo `/abrir tiago, kenji, livia`, às 16:28.

| Hora | O que aconteceu |
|---|---|
| 16:19 | os pedidos 4, 5 e 6 no quadro |
| 16:20 | o gerente, solto pelo usuário, vai embora: sem dev na sala, o telefonista sai (o esperado) |
| 16:28 | o `/abrir` pelo telefone; o gerente volta e convoca os três |
| 16:31 | os três entram, e o vigia sai |
| 16:32 a 16:37 | as primeiras sessões falham: o Colima estava desligado, e o computador de cada dev não subia |
| 16:37 | o Colima ligado, a pilha reiniciada com o ok do usuário |
| 16:38 | as sessões começam de verdade |
| 16:39 a 16:44 | as três mãos, cada uma levada ao telefone pelo gerente em menos de 30 s |
| 16:41 a 16:45 | as três respostas, por botão, da rua |
| 16:44 a 16:47 | as três entregas e os PRs #11, #12 e #13 |
| 16:52 a 16:55 | o CI: vermelho no #11 e no #12, verde no #13 |
| 16:59 | o usuário mescla o #13, da Lívia; o pedido 5 é aceito |
| 17:08 | os pedidos 4 e 6 arquivados; o publicador fecha o #11 e o #12 |
| 17:09 | o `/fechar` pelo telefone; os três vão para casa |

### As três mãos

As três perguntaram a mesma coisa, com palavras diferentes: o robô `resumo` deve entrar na lista `robos:` do `escritorio.yaml`? A bancada tem três apoios, todos ocupados, e mudar o registro mexe na fita do escritório. O usuário respondeu as três pelo botão: fica fora do registro por enquanto, e o robô roda pela linha de comando.

| Mão | Dev | Levantada | Levada ao telefone | Respondida | A resposta |
|---|---|---|---|---|---|
| mão 1 | Kenji, pedido 4 | 16:39:41 | 16:39:57 | 16:41:59 | Manter resumo só pela CLI |
| mão 2 | Lívia, pedido 5 | 16:40:24 | 16:40:45 | 16:42:06 | Deixar fora do escritorio.yaml por enquanto |
| mão 3 | Tiago, pedido 6 | 16:44:22 | 16:44:30 | 16:45:36 | Entregar sem registrar o robô |

Nenhuma mão foi respondida pela mente do gerente: as três dependiam de uma decisão que o pedido não tinha, e a mente as levou ao telefone, como deve.

### Os três PRs

| | Kenji, #11 | Tiago, #12 | Lívia, #13 |
|---|---|---|---|
| Sistema e modelo | Codex, GPT-6.2 Astra (OpenRouter) | Claude Code, Opus 5.5 (Anthropic) | Antigravity, Gemini 4 Neon (OpenRouter) |
| Linhas | +271 | +414 | +743 −1 |
| Sessões (antes e depois da mão) | 2, 39 voltas | 2, 23 voltas | 2, 70 voltas |
| Tempo das sessões | 2,3 min | 6,0 min | 5,9 min |
| Tokens das mãos (entrada / cache lido / saída) | 92 mil / 787 mil / 7 mil | 38 / 884 mil / 15 mil | 160 mil / 1,32 milhão / 30 mil |
| Custo das mãos | US$ 1,35 | US$ 0,48 | US$ 1,13 |
| Com a reflexão e o revisor | US$ 1,52 | US$ 0,68 | US$ 1,28 |
| CI | vermelho | vermelho | verde |
| Resultado | arquivado | arquivado | **mesclado** |

O custo do OpenRouter vem da resposta (`usage.cost`); o da Anthropic, da tabela de preços em `config/env/local.yaml`. A mente do gerente gastou US$ 0,03 em 3 chamadas do Sonnet 5.5. **O "Para todos" custou uns US$ 3,51**, perto dos US$ 2,02 do M28.

O CI do #11 e do #12 ficou vermelho num teste frágil do robô `briefing` (os empates na ordem alfabética), que já estava no `main`. A Lívia o consertou no #13, e foi isso que o deixou verde.

### As travas do dia vivo

`make travas MUNDO=office-campsverso-04 DE=2026-12-04`:

> Domingo, 06/12/2026: nenhuma trava disparou. A linha: 7 mensagens mandadas (3 mãos, 3 respostas, 1 alarme) e 5 recebidas.

As 3 respostas são a do `/abrir`, a do `/fechar` e a do pareamento, de manhã; o alarme é o da troca recusada. As 5 recebidas: o `/abrir`, os três botões e o `/fechar`.

## O que deu errado

- **O Colima desligado.** O mundo 04 pede o computador do dev, e com o motor do Docker parado cada sessão falhava. A mente marca o pedido que falhou e não tenta de novo: o dev ficaria parado até a pilha reiniciar. Foi o que fizemos, às 16:37. No `futuro.md`: a conferência das dependências ao subir o escritório (o motor, a imagem, as chaves, o GitHub App), com aviso na tela e no telefone, e a mente que tenta de novo com espera.
- **Os devs parados do lado de fora.** Depois da convocação, e de novo depois da reinicialização, os devs ficaram mais de um minuto perto da porta. A mente nova espera a primeira foto da percepção, que só sai na primeira entrega, numa mudança de controlador ou a cada 20 deltas. No `futuro.md`: a foto na chegada.
- **A troca recusada.** A mesclagem do #13 não chegou ao vivo: o supervisor a recusou na fumaça, por "determinismo quebrado". Desde o passo 8, o vivo grava o diário com o gerente sob a mente dele, num mundo derivado; a fumaça subia sem mente, com o telefonista, e a reexecução divergia. Toda troca seria recusada. O conserto, no fechamento: a fumaça usa o mundo da pilha viva, sem subir as mentes.
- **O revisor sem as respostas das mãos.** O revisor do #13 chamou de grave o robô fora do registro `robos:`, que foi justamente a resposta do usuário à mão. Ele lê o pedido e o patch, e não a conversa. Fica para o M30: o revisor recebe as perguntas e as respostas das mãos do pedido.
- **A tela, em dois prints do usuário:**
  - o cartão da mão vazava do painel numa janela baixa. Agora ele cabe: as falas encolhem primeiro, e o quadro mostra só o cabeçalho enquanto há mão aberta;
  - a resposta não dizia a quem ia. Agora diz: "Camps → Kenji · ✋ pedido 4".
- **Na tela também:** o CI vermelho só aparecia no fim da ficha; agora ele fica no cabeçalho, embaixo do carimbo. E a aba "Arquivado" saiu do quadro, que fica com as quatro colunas da parede.

## Depois da mesclagem: o resumo no telefone

O robô `resumo` do #13 entrou na central, como o robô `telefone`: um processo com o Python da versão do `main`, sem os segredos do `.env`, com o arquivo dos fatos do dia.
- **Às 18:00,** nos dias em que um dev entrou pelo expediente: a central não conhece os feriados do cartucho, então decide pelos fatos. Ela tenta até as 22:00, quando a linha fecha.
- **O `/resumo`** pede o resumo de hoje até agora, a qualquer hora.
- **O resumo conta na cota** como uma resposta. O que falha avisa no lugar dele, uma vez.

O primeiro resumo das 18:00 de verdade é o de segunda, 7/dez, se o vivo trocar para a versão nova antes.
