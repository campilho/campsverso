# Pedido de tela: o projeto (rascunho, 19/12, revisão 2)

Pedido do usuário em 19/12, revisto por ele no mesmo dia. É um rascunho de desenho, feito enquanto o M35 anda na outra sessão.

- **De onde parte:** da ADR-0106 (o projeto, o M35) e do plano macro da v0.5 (a reunião, o M37).
- **O que não faz:** não muda contrato, schema nem ADR. O que pede coisa nova do mundo está em "O que isto pede".
- **Onde está:** na página 19 do canvas, com 25 quadros. Os prints estão em [projeto/](projeto/); a arte nova, em [projeto/arte/](projeto/arte/).

## O pedido do usuário

- **O assunto:** os agentes trabalhando de forma mais autônoma em tarefas múltiplas ou complexas. O escritório passa a ter um projeto, e não só os pedidos na prancheta.
- **A base:** o setup (página 11), as fichas dos personagens, o Oráculo e o FOS 9000 (páginas 15 e 16).
- **O que mostrar:** a visualização, o setup, os ajustes e o acompanhamento do projeto.
- **A referência:** a lista de tarefas do Claude Code, que marca o que está feito, o que está em andamento e conta o tempo.
  - Vale para cada dev e para o projeto inteiro.
  - Tarefas claras: quantas feitas, quantas abertas, o que falta, quem faz, o tempo e o custo.
- **Genérico:** o Research Studio e o CampsCast têm de poder usar o mesmo desenho.
- **A sala de reuniões:** os agentes se reúnem para mostrar o status, repassar o plano do dia e decidir mudanças de rota.
  - Uma janela nova abre quando eles vão para a sala.
  - O humano pode estar no controle do gerente nessa hora.
- **O estilo:** retrô, sempre.

## A revisão do usuário

Seis pontos, depois da primeira versão.

1. **A Lívia sentava virada para a parede** na sala de reuniões. Corrigido em todas as cenas; o gerente também passou a olhar para a mesa.
2. **Abrir ficou mais simples.** O nome, um campo de texto grande com o que se espera e um modelo de projeto; depois, quem vai à reunião de planejamento. E acabou.
   - O projeto pode ser grande, e não precisa ser do Campsverso.
   - Os modelos: uma funcionalidade nova, corrigir um defeito, só especificar, um sistema novo.
3. **Na reunião de abertura, os devs perguntam** ao dono o que falta para melhorar o pedido.
   - Há um padrão de perguntas mínimas, de todo projeto de software.
   - O caminho é o do Spec-Driven Development (SDD).
   - Só depois vêm os limites, já com sugestões; então roda o planejamento, e o plano aparece para aprovar.
4. **Aprovado o plano, cada tarefa vira uma ficha no mural.** Os devs pegam, fazem e, na dúvida, perguntam.
5. **Uma vez por dia, uma reunião repassa o plano:** o que está pronto, o que falta, com todos os devs. O gerente, ou o dono, muda o que for preciso.
   - No começo, nenhum projeto passa de um dia; talvez nem de uma hora.
6. **A aba "Quadro" é o kanban de sempre,** e há um jeito de trocar entre o projeto e as tarefas soltas.

## O ciclo de um projeto

| | O passo | O que acontece |
|---|---|---|
| 1 | O pedido | um nome e um texto livre, do dono; um modelo e quem vai à reunião |
| 2 | A abertura | os devs perguntam o que falta; sai a especificação |
| 3 | Os limites | o teto, o prazo e a autonomia, já com a sugestão |
| 4 | O plano | quem planeja escreve; o dono aprova; cada tarefa vira uma ficha no mural |
| 5 | O trabalho | cada um pega, faz e pergunta; uma vez por dia, o repasse |
| 6 | A entrega | a homologação, os ajustes e a promoção, num clique do dono |

## O caminho do Spec-Driven Development

Existe guia, e são dois os mais usados: o Spec Kit, do GitHub, e as specs do Kiro, da AWS. Os dois dizem o mesmo: primeiro o quê e o porquê, depois as dúvidas, e só então o como e as tarefas.

| O passo | No Spec Kit | No Kiro | No Campsverso |
|---|---|---|---|
| Os princípios da casa | `constitution` | steering | a constituição do repositório, que já é uma das quatro travas |
| O quê e o porquê | `specify` | `requirements.md`: histórias e critérios em EARS | a especificação, que sai da reunião de abertura |
| Tirar as dúvidas | `clarify`: até 5 perguntas, com opções e uma recomendada | a revisão dos requisitos | as perguntas dos devs ao dono, na reunião |
| O como | `plan` | `design.md` | o plano, de quem planeja, depois dos limites |
| As tarefas | `tasks` | `tasks.md`, com as dependências | as fichas no mural |
| Fazer e conferir | `implement` e `analyze` | as tarefas rodam, em ondas | os devs pegam as fichas; as travas e a homologação conferem |

- **O que vem do Spec Kit:** a mecânica das perguntas. Um mapa por categoria (claro, parcial, em falta), no máximo cinco perguntas, cada uma com opções e uma recomendada.
- **O que vem do Kiro:** o critério de aceite em EARS ("QUANDO isto, O SISTEMA DEVE aquilo") e o tipo de projeto na entrada (funcionalidade ou defeito).
- **As fontes:** [o guia rápido do Spec Kit](https://github.github.io/spec-kit/quickstart.html), [o comando clarify](https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/clarify.md), [os conceitos das specs do Kiro](https://kiro.dev/docs/specs/concepts) e [o EARS](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax).

## Abrir: dois passos

- **1 · O pedido**
  - **O modelo:** uma funcionalidade nova, corrigir um defeito, só especificar ou um sistema novo. Cada um diz o que sai no fim.
  - **O nome** do projeto.
  - **O que se espera:** um campo grande, de texto livre. Escreve-se como se fala; o que faltar, a reunião pergunta.
  - Dá para anexar um arquivo.
- **2 · Quem vai à reunião de abertura**
  - Os devs, com as funções da ficha de cada um. Para algo pequeno, um só.
  - A escolha é de quem planeja, não de quem trabalha: depois do plano, qualquer um com a função certa pega as fichas.
  - Quem conduz é o gerente; as perguntas chegam ao dono de qualquer jeito.
- **Ao abrir,** o gerente chama os escolhidos para a sala.

## A reunião de abertura: as perguntas

A janela da reunião, com a sala em 2× à esquerda.
- **No alto:** a pauta (o pedido lido, as perguntas, a especificação, o fecho), o relógio, a conta das perguntas e o custo.
- **No meio:** a pergunta de agora, com quem pergunta, o item a que ela pertence, as opções e a recomendada. O dono clica, escreve, devolve aos devs ou pula.
- **Embaixo dela:** as perguntas mínimas, com o estado de cada uma.
- **À direita:** a especificação sendo escrita: o objetivo, as histórias, os critérios de aceite, o que fica de fora e o que está em aberto.

**As oito perguntas mínimas**

| | A pergunta | Funcionalidade | Defeito | Só especificar | Sistema novo |
|---|---|---|---|---|---|
| 1 | O objetivo: para quê, e como saber que deu certo | sim | sim | sim | sim |
| 2 | Quem usa, e em que papel | sim | | sim | sim |
| 3 | O que entra e o que fica de fora | sim | | sim | sim |
| 4 | O caminho principal, passo a passo | sim | | sim | sim |
| 5 | Os erros e as bordas: vazio, sem permissão, falha | sim | sim | sim | sim |
| 6 | Os dados e as integrações | sim | | sim | sim |
| 7 | As qualidades: segurança, desempenho, acesso | sim | | sim | sim |
| 8 | O aceite: como se confere que está pronto | sim | sim | sim | sim |

- **E mais, pelo modelo:** o defeito pergunta como reproduzir e o que não pode mudar; o sistema novo, onde roda, com que tecnologia e onde fica o código. "Só especificar" para na especificação.

**As regras**
- O que o pedido já responde não se pergunta.
- No máximo cinco perguntas por reunião, as que mais mudam o plano. O resto fica com o padrão da casa.
- Cada pergunta traz de duas a quatro opções e uma recomendada.
- A resposta entra na especificação na hora. O que ficar sem resposta vira "em aberto" e aparece no plano.

**A especificação**
- Histórias com prioridade ("H2 · Ver só o que o meu papel permite").
- Critérios de aceite em forma fixa: "QUANDO alguém sem permissão pede as memórias pela rota, O SISTEMA DEVE recusar o pedido."
- O que fica de fora, e o que ficou em aberto.

## Os limites e o plano

- **Os limites vêm depois da reunião,** já preenchidos, cada um com a sugestão e o motivo.
  - O teto, o prazo, a autonomia (N1, N2 ou N3), a hora do repasse e o que avisar no telefone.
  - Ao lado, o resumo da especificação, com "Ler inteira".
  - O botão é "Planejar": quem planeja escreve o plano, e ele volta para aprovar.
- **O plano para aprovar**
  - As tarefas por fase, com a função, o tamanho (P, M ou G), a história que cada uma atende e do que depende.
  - Ao lado: o total, o tempo e o custo previstos, quem deve pegar o quê e o aviso de que cada tarefa atende a especificação.
  - O botão é "Aprovar e pôr no mural".

## O mural

A aba "Quadro" é o kanban de sempre: as quatro colunas (A fazer, Fazendo, Entregue, Aceito) e as fichas quadradas na cortiça.

- **Sem projeto:** o painel é o quadro de hoje, igual. Só ganha o botão "Abrir projeto".
- **Com projeto:** uma chave no alto do painel troca entre "Projeto" e "Pedidos soltos".
  - Em "Projeto", as abas são Plano, Pessoas e Quadro. A aba Quadro mostra as tarefas do plano como fichas.
  - Em "Pedidos soltos", volta o quadro de sempre, sem fechar o projeto.
- **A ficha de uma tarefa** é a de hoje, com três marcas a mais:
  - a prancheta, que diz que ela é de um projeto;
  - "espera #46", quando depende de outra;
  - "devolvido 2×", quando o revisor mandou de volta duas vezes.
- **Como o trabalho anda:** o dev pega a ficha livre da função dele. Na dúvida, levanta a mão: a pergunta chega à conversa, com opções.
- **Nada se perde:** a ficha quadrada, a prancheta de escrever pedido e a ficha aberta com o PR são as mesmas.

## Três listas e as marcas

| A lista | De quem é | O que tem |
|---|---|---|
| O plano do projeto | de quem planeja; o dono aprova | as tarefas, que viram fichas |
| A lista de cada dev | do próprio dev, na tarefa de agora | os passos, com o tempo correndo |
| O plano do dia | do repasse | quem faz o quê hoje, e em que ordem |

| A marca | O que diz |
|---|---|
| círculo cheio com o visto | feita |
| anel âmbar com três pontos | fazendo, com o tempo correndo |
| anel tracejado escuro | a fazer, livre para pegar |
| anel tracejado claro | a fazer, espera outra tarefa |
| círculo vermelho com "!" | travada: voltou ou parou |
| círculo âmbar com "?" | espera o dono |
| círculo com duas barras | pausada |

## O exemplo dos quadros

O primeiro projeto do plano do M35, "A tela da ficha", com teto de US$ 25. Os números são de exemplo.

- **O tamanho:** um projeto curto, de umas três horas de trabalho. Abre no fim de uma tarde e termina no meio da manhã seguinte, o que deixa mostrar o repasse.
- **Na quinta, 18/12:** o pedido às 16:40, a reunião de abertura das 16:45 às 16:58, os limites às 17:00, o plano aprovado às 17:14 e quatro tarefas feitas até as 18:00.
- **Na sexta, 19/12:** o repasse às 09:00. Às 09:30, são 5 feitas, 3 andando (uma travada) e 4 a fazer.
- **O gasto:** 1:49 de trabalho, de umas 3:00 previstas, e US$ 11,80. A previsão é fechar em US$ 17,90, às 10:35.
- **Os tamanhos:** P é 10 minutos, M é 15 e G é 30.
- **A trava:** a #47, a aba "Memórias", voltou do revisor duas vezes. É ela que leva à reunião de rota das 09:35.

## Acompanhar

- **O chip do projeto:** no alto, ao lado do nome. Mostra as feitas sobre o total, o gasto e uma barra em segmentos.
- **A aba Plano:** o resumo e as tarefas por fase. As fases fechadas encolhem numa linha.
- **A aba Pessoas:** um cartão por dev, com a tarefa de agora, os passos, o que vem depois e o total do dia.
- **No mapa:** o placar na parede e um balão de lista sobre cada dev.
- **A janela do dev:** a lista dele num visor de fósforo verde, e ao lado as tarefas dele, o tempo e o gasto.
- **A janela do projeto** tem seis abas. Três foram desenhadas:
  - **Visão geral:** quatro números, o gráfico do andamento, o que acontece agora, o que precisa do dono e as últimas entregas com as quatro travas.
  - **Linha do tempo:** uma pista por pessoa, só com o expediente. As reuniões são marcos.
  - **Tempo e custo:** o dinheiro contra o teto, por tipo de gasto, por pessoa e por tarefa.

## Ajustar

- **A tarefa aberta:** o caminho da entrega pelas quatro travas, o que aconteceu e o que dá para fazer.
  - Dentro da alçada do gerente: dar a outro dev, dividir em duas, devolver com uma nota, levar à reunião de rota.
  - Pede o dono: tirar algo da especificação.
- **Ajustar o plano:** a lista com as mudanças marcadas, e ao lado o efeito na entrega, no custo e no teto.
- **Os avisos:** a pergunta da abertura, o plano para aprovar, a mão levantada, a tarefa que voltou duas vezes, o teto em 80%, a homologação que falhou e o projeto homologado.

## A sala de reuniões

O mecanismo é o do M37: rodadas com ordem de fala, teto de falas e de rodadas, o gerente fecha, e a ata vira fatos do mundo.

| A reunião | Quando | O que sai dela | O limite |
|---|---|---|---|
| A abertura | logo depois de abrir, com quem o dono escolheu | a especificação | até 5 perguntas, 15 min |
| O repasse do dia | uma vez por dia, no começo do expediente, com todos | o plano do dia, e todos com a visão do projeto inteiro | 2 rodadas, 10 min |
| A de rota | quando algo trava | o plano ajustado, ou uma pergunta ao dono | 3 rodadas, 15 min |
| A de entrega | com a homologação verde | o pedido de promoção, ou uma rodada de ajustes | 2 rodadas, 10 min |
| A de fecho | depois da promoção | as lições, numa ficha do FOS 9000 | 1 rodada, 5 min |

- **Projeto curto, poucas reuniões:** o que cabe num dia tem a abertura e a entrega. O repasse só existe quando o projeto atravessa a noite.
- **O repasse do dia:** o mundo monta o projeto inteiro (o que está pronto, o que está livre, o que espera). Cada um diz o que pega e o que pode travar. O plano do dia é de arrastar, e o que muda vai para a ata.
- **A de rota:** três saídas lado a lado, com o tempo, o custo e quem apoia cada uma. O efeito sai do plano, não do modelo.
- **A ata** vai para quatro lugares: o mundo (os fatos), o plano e o mural (as fichas), o FOS 9000 (uma ficha de decisão) e o telefone (o resumo).
- **Quando o gerente não é o dono:** uma faixa no alto da tela avisa da reunião, com "Assistir" e "Assumir o gerente". Longe, o dono recebe as perguntas no telefone.

## Para todo cartucho

Nada no painel fala de código. O gênero do cartucho dá os modelos, as perguntas, as funções, as travas e os nomes da entrega.

| De todo cartucho | No escritório de programação | No Research Studio | No CampsCast |
|---|---|---|---|
| O modelo de abrir | funcionalidade, defeito, só especificar, sistema novo | um produto do catálogo | o episódio do dia, uma série |
| As perguntas mínimas | o objetivo, quem usa, o escopo, o aceite | a pergunta, o recorte, as fontes, o prazo | o assunto, o tom, a duração, as fontes |
| A tarefa e a função | planejar, programar, tela, testar | recortar, coletar, analisar, redigir | pautar, pesquisar, roteirizar, gravar |
| As travas | o CI, a constituição, o revisor, o aceite | as fontes, os números, o revisor, o aceite | os fatos, a duração, o revisor, o aceite |
| A homologação | a tela na porta 8767 | a prévia do relatório | a prévia do áudio |
| A promoção | o merge no main | o envio ao cliente | a publicação |
| O teto | dólares | dólares e consultas pagas | dólares e minutos de voz |

## A arte nova

Seis folhas, todas no grupo "o projeto". As 111 folhas de antes não mudaram nenhum pixel.

| A folha | O tamanho | O que é |
|---|---|---|
| `placar_projeto` | 32 × 64, de parede | o placar: um quadro por estado (planejando, andando, esperando, travado, pausado, pronto) |
| `placar_digitos` | 8 × 12 | os cartões de 0 a 9 do placar |
| `placa_rodadas` | 32 × 64, de parede | as três luzes das rodadas e a barra do tempo de quem fala |
| `balao_lista` | 24 × 24 | o balão sobre o dev: fazendo, esperando, travado, pronto, planejando |
| `vez` | 16 × 16 | o marcador de quem está com a palavra |
| `icone_projeto` | 16 × 16 | o ícone do chip, do painel e da ficha de projeto |

- **No mapa:** o placar fica na parede, na coluna 5; a placa das rodadas, na parede da sala de reuniões, na coluna 15.
- **A cortiça dos quadros** é a da tela de hoje (`apps/ui/public/tela/cortica.png`).
- **Os arquivos:** as folhas em [projeto/arte/folhas-novas/](projeto/arte/folhas-novas/), as oito cenas em [projeto/arte/cenas/](projeto/arte/cenas/) e o motor em [projeto/arte/escritorio-arte-projeto.html](projeto/arte/escritorio-arte-projeto.html).

## O que isto pede

O que a ADR-0106 já dá: o projeto e os estados, os campos do pedido (o projeto, a dependência, a função, a classe), o plano aprovado, o ramo, as quatro travas, o teto, a homologação, a rodada de ajustes e a pergunta ao dono. A mão levantada já existe (ADR-0098).

O que este desenho acrescenta, e que ainda não existe:
- **O modelo do projeto** e o pedido em texto livre.
- **A especificação** como artefato do projeto, com as histórias e os critérios.
- **As perguntas mínimas,** por modelo, como dados do cartucho.
- **A fase, o tamanho e a história atendida** de cada tarefa, no plano.
- **O prazo** e **a previsão** de tempo e de custo.
- **A lista de passos de um dev,** como fato do mundo.
- **A reunião** com tipo, pauta, pergunta, fala, decisão e fecho (o M37), e **o plano do dia.**

## Em aberto

Oito perguntas, com a recomendação do rascunho.

1. **Quem não foi à abertura pode pegar ficha?** Sim. A escolha é de quem planeja; o repasse dá a visão do todo a quem não foi.
2. **A especificação pede aprovação em separado?** Não. Ela aparece nos limites, e o plano mostra que cada tarefa a atende. Uma aprovação só: a do plano.
3. **Onde vive o código de um projeto que não é do Campsverso?** Num repositório ao lado, criado na abertura, com o mesmo ramo e as mesmas travas. Fica para depois do M38.
4. **De onde vem a lista de passos?** Do harness, quando tem. Sem lista, a tela mostra só a tarefa e o cronômetro.
5. **Quanto custa uma reunião?** Teto de US$ 0,50, falas curtas e, no repasse, duas rodadas.
6. **De onde sai a previsão?** Da média do próprio escritório, por tamanho e por função. No primeiro projeto, de uma tabela fixa.
7. **O que chama a reunião de rota sozinha?** Quatro gatilhos: duas voltas do revisor, 80% do teto, o prazo estourado na previsão e uma tarefa no dobro do previsto.
8. **Os projetos curtos precisam de tudo isto?** Não. O mínimo primeiro: abrir, a reunião de perguntas, o plano e o mural.

Uma ordem para construir:
- **Com o M35:** abrir em dois passos, o plano para aprovar, as fichas do projeto no mural e a chave Projeto / Pedidos soltos.
- **Depois:** o chip, a aba Plano com as marcas, a aba das pessoas e a janela do dev.
- **Com o M37:** a reunião de abertura com as perguntas, a especificação, o repasse, a placa das rodadas e a ata.
- **Por último:** a linha do tempo, o tempo e o custo por tarefa e a previsão, que pedem histórico.

## Os quadros

| O print | O quadro |
|---|---|
| [00](projeto/00-a-ideia.webp) | a ideia: o ciclo, as três listas e as marcas |
| [10](projeto/10-abrir-o-pedido.webp), [11](projeto/11-abrir-quem-vai-a-reuniao.webp) | abrir: o pedido, e quem vai à reunião |
| [12](projeto/12-reuniao-de-abertura.webp) | a reunião de abertura: as perguntas |
| [13](projeto/13-limites.webp), [14](projeto/14-plano-para-aprovar.webp) | os limites, com a sugestão, e o plano para aprovar |
| [15](projeto/15-perguntas-minimas.webp) | as perguntas mínimas e o caminho do SDD |
| [20](projeto/20-mural.webp), [21](projeto/21-aba-quadro.webp) | o mural e os dois modos; a aba Quadro e a mão levantada |
| [22](projeto/22-aba-plano.webp), [23](projeto/23-aba-pessoas.webp), [24](projeto/24-lista-do-dev.webp) | a aba Plano, a aba Pessoas e a lista do dev |
| [30](projeto/30-janela-visao-geral.webp), [31](projeto/31-linha-do-tempo.webp), [32](projeto/32-tempo-e-custo.webp) | a janela do projeto: visão geral, linha do tempo, tempo e custo |
| [40](projeto/40-tarefa-e-travas.webp), [41](projeto/41-ajustar-o-plano.webp), [42](projeto/42-avisos.webp) | a tarefa e as travas, ajustar o plano, os avisos |
| [50](projeto/50-reunioes.webp) | as reuniões: os tipos, as regras e o mapa |
| [51](projeto/51-repasse-do-dia.webp), [52](projeto/52-reuniao-de-rota.webp), [53](projeto/53-ata.webp) | o repasse do dia, a reunião de rota e a ata |
| [60](projeto/60-outros-cartuchos.webp), [61](projeto/61-arte.webp), [62](projeto/62-em-aberto.webp) | os outros cartuchos, a arte, em aberto |
