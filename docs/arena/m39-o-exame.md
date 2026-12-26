# O exame: os ajustes da ficha (26/dez/2026)

O exame da v0.5 e o segundo projeto de verdade do escritório vivo, no mundo `office-campsverso-06`. A meta está na [ADR-0114](../decisoes/0114-a-nova-meta-da-v0-5.md), e o requisito é o [m39-requisito-dos-ajustes-da-ficha.md](../planos/m39-requisito-dos-ajustes-da-ficha.md). Os números saem do `make medida` (sem modelo) e do arquivo do mundo. A ajuda nossa está em [intervencoes.yaml](intervencoes.yaml).

**Em uma frase:** o escritório fez os ajustes da ficha em 5 pedidos, do texto livre à promoção em 1 h 56, por US$ 6,60 de um teto de US$ 10, com o plano aprovado pelo telefone e sem ninguém de fora mexer no trabalho. **O nível foi o N3, a meta da versão.**

O proprietário mesclou o PR final (o [#33](https://github.com/campilho/campsverso/pull/33)) às 19:07, e o escritório vivo trocou para ele às 19:13.

## 1. A meta e o que saiu

| O quê | O ensaio | A meta do exame | O exame |
|---|---|---|---|
| O nível | N1 | N3, com o N2 no mínimo | **N3** |
| Ajuda nossa que mexeu no trabalho | 2 | nenhuma | **nenhuma** |
| Custo | US$ 20,62 | até US$ 10 | **US$ 6,60** |
| Tempo com um dev na sala | 13 h 03 | no mesmo expediente | **1 h 56** |
| Pedidos | 12 | até 5 no plano | 5, mais o do plano |
| Devoluções | 6 | sem meta | 1, pelo gerente |
| Consertos nascidos da homologação | 2 | sem meta | nenhum: passou de primeira |

**O que a comparação não diz.** O exame era menor de propósito: só na tela, sem servidor, sem os quatro desenhos e com uma página mais precisa. A diferença junta o tamanho, os consertos feitos depois do ensaio e a troca de quem faz a tela. Os números não separam uma coisa da outra. São dois projetos, e não uma média.

## 2. O caminho

| Hora | O quê |
|---|---|
| 17:11 | o proprietário cola a página na janela "Projeto" |
| 17:12–17:13 | a reunião de abertura, com os quatro devs: duas perguntas sobre a ficha do gerente, que o proprietário responde na tela com as opções recomendadas |
| 17:15 | a especificação, pelo Rafael (GPT-6.3 Astra) |
| 17:15 | o teto de US$ 10, com o "Pode andar fora do expediente" (era sábado) |
| 17:16–17:19 | o plano, pelo Rafael: 5 pedidos, três deles sem depender de outro |
| 17:20 | o último dev vai embora, e o gerente sai junto, no meio da decisão (o defeito 1) |
| 17:21 | o proprietário manda `/abrir` pelo telefone, a nosso pedido; a pergunta sobre o plano chega em segundos |
| **17:23** | **o proprietário aprova o plano pelo telefone** |
| 17:32–18:01 | os pedidos 14, 15 e 16 entram no ramo; o 14 volta uma vez |
| 18:03–18:46 | os pedidos 17 e 18, em fila |
| 18:57 | a homologação final passa, com o gabarito, e o PR final abre sozinho |
| 19:07 | o proprietário aprova e mescla; o projeto vira `promoted` |
| 19:13 | o escritório vivo está na versão nova, depois de 15 s parado |

## 3. Por pedido

| Pedido | O quê | Dev | Sessões | Devoluções | Custo | Tempo |
|---:|---|---|---:|---:|---:|---:|
| 13 | o plano | Rafael | 1 | 0 | US$ 1,48 | 13 min |
| 14 | o cartão com o Markdown seguro | Tiago | 2 | 1 | US$ 2,17 | 38 min |
| 15 | a ordem das conversas e o começo comum | Tiago | 1 | 0 | US$ 0,61 | 15 min |
| 16 | os medidores de tamanho | Tiago | 1 | 0 | US$ 0,32 | 13 min |
| 17 | as instruções por conversa | Tiago | 1 | 0 | US$ 1,10 | 23 min |
| 18 | as crenças e a leitura nas três abas | Tiago | 1 | 0 | US$ 0,74 | 19 min |

O custo de cada pedido inclui o gerente e o revisor. A abertura completa os US$ 6,60.

**Para onde foi o dinheiro:**

| O quê | Modelo | Custo | Parte |
|---|---|---:|---:|
| Programar | Opus 5.6 médio (Claude Code) | US$ 2,36 | 36% |
| As decisões do gerente | Fable 5.2, 7 chamadas | US$ 2,30 | 35% |
| Planejar | GPT-6.3 Astra alto (Codex) | US$ 1,18 | 18% |
| O revisor | GPT-6.2 Astra e Gemini 4 Neon, 7 leituras | US$ 0,58 | 9% |
| A abertura | os quatro devs e a especificação | US$ 0,18 | 3% |

**Para onde foi o tempo** (1 h 56, com um dev na sala; cada minuto conta uma vez):

| Onde | O exame | O ensaio |
|---|---:|---:|
| Alguma IA trabalhando | 43 min (37%) | 1 h 58 (15%) |
| O CI | 37 min (32%) | 3 h 05 (24%) |
| A homologação | 16 min (14%) | 31 min (4%) |
| O PR final, com o CI dele e o clique | 9 min (8%) | 26 min (3%) |
| O resto: a abertura, as decisões e o que ficou parado | 11 min (9%) | 7 h 03 (54%) |

O CI de um PR de dev levou de 7 min e meio a 9 min, contra uma mediana de 14 no ensaio, com as fatias da [ADR-0111](../decisoes/0111-o-ci-em-fatias.md).

## 4. O que deu certo

- **O caminho do N3 andou inteiro pela primeira vez.** O gerente leu o plano, levou a pergunta ao telefone, e a resposta criou os cinco pedidos.
- **A abertura perguntou o que faltava.** A página não dizia o que fazer com a ficha do gerente, que não tem a parte de programar. Foram as primeiras perguntas de verdade ao proprietário.
- **O gerente achou o que os testes não viam.** No pedido 14, com o CI verde, ele apontou três textos em que o Markdown saía errado, disse o que esperava em cada um e o que não era para mexer. O conserto passou.
- **A homologação passou em todas as pontas** e, no fim, com o gabarito, de primeira.
- **Nada ficou parado por um defeito que já conhecíamos.** O CI vermelho, o crédito e o telefone, que pararam o ensaio, não apareceram.

## 5. O que tropeçou

| # | O quê | O efeito | O conserto |
|---:|---|---|---|
| 1 | **O gerente foi embora antes de perguntar sobre o plano.** Ele saía com o último dev, e a pergunta que estava pensando foi recusada por ele não estar lá | sem o `/abrir`, o projeto pararia ali | feito em 26/dez: enquanto um projeto espera por ele, o gerente fica na sala ou volta |
| 2 | **O mundo retomado guardou as funções antigas.** A Lívia ainda se via com a função `tela`, e a Mei não | a Lívia tentou pegar pedidos de tela e foi recusada 199 vezes, sem custo; a Mei não pegou nenhum, e o Tiago fez os cinco | feito em 26/dez: as funções são conferidas de minuto em minuto, e o dev recusado espera 5 minutos |
| 3 | **Os quatro devs na mesma cadeira da reunião** | só visual: um em cima do outro | feito em 26/dez: cada um tem a sua cadeira |
| 4 | **O pedido do projeto esperava a TV do gerente acabar,** e um clique no chão o apagou | o proprietário teve de pedir de novo | feito em 26/dez: ele interrompe a TV, como os passos do quadro |
| 5 | **O "Bom dia" repetido depois da troca de versão** | só visual | feito em 26/dez: quem já estava na sala não cumprimenta de novo |
| 6 | **A página aberta continuou a de antes** depois da troca, sem dizer que era preciso recarregar | o proprietário viu a ficha velha até recarregar | feito em 26/dez: o aviso da versão nova traz o botão "Recarregar a tela" |
| 7 | **O CodeQL marcou dois avisos altos no PR final,** numa linha de teste que prova que a ficha não abre endereços de fora | nenhum: não é obrigatório, e os dois são falsos | nada no código |

Nenhum desses consertos entrou durante o exame.

## 6. A ajuda nossa e o nível

| Quando | O quê | Mexeu no trabalho |
|---|---|---|
| 17:21 | o `/abrir` pelo telefone, para o gerente voltar à sala e fazer a pergunta do plano | não |

O N3 pede duas coisas: que ninguém de fora mexa no trabalho e que o plano seja aprovado pelo telefone. As duas valeram. **Mas o `/abrir` foi uma ideia nossa:** sem ela, o proprietário veria a sala vazia e nenhuma pergunta. O conserto 1 tira essa dependência, e só o próximo projeto fora do expediente vai provar isso no escritório vivo.

## 7. O que o exame não provou

- **Dois devs ao mesmo tempo.** O plano tinha três pedidos independentes, mas o defeito 2 deixou um dev só para os cinco. O ganho de separar os pedidos continua sem medida.
- **O FOS 9000 no meio de um pedido.** Nenhum dev perguntou: falta o pedido solto que a ADR-0114 previa.
- **O gerente chamar um dev sozinho.** Pela regra, um projeto que anda fora do expediente traz o dev de volta sem ninguém pedir. Aqui, as 12 convocações do dia vieram do proprietário ou do `/abrir`, que chamou os quatro de uma vez. A regra só rodou nos testes.
- **A reunião de rota.** Nenhum pedido voltou sozinho.
- **Um projeto com servidor ou um pacote novo do mundo.** Isso é da v0.6.
