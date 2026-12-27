# A nova meta da v0.5: um segundo projeto pequeno no lugar do Research Studio

**Proposta e aprovada pelo usuário em 25/dez/2026,** com as sete decisões como recomendadas ([ADR-0114](../decisoes/0114-a-nova-meta-da-v0-5.md)). Muda as partes 3 e 4 do [plano do M39](m39-o-exame-e-o-fechamento.md).

**Feito em 26/dez/2026:** o exame chegou ao **N3**, em 5 pedidos, 1 h 56 e US$ 6,60 ([relatório](../arena/m39-o-exame.md)).

**Em uma frase:** o exame da v0.5 passa a ser um segundo projeto pequeno, os ajustes da ficha, comparado com o primeiro; o Camps Research Studio abre a v0.6; e, antes do exame, o escritório ganha três ajustes que atacam o que o primeiro projeto desperdiçou.

## 1. Por que mudar

A tela da ficha funcionou, mas custou caro para o tamanho dela: umas 630 linhas de tela e 1.110 de testes. Os números saem do arquivo do mundo 06 e do GitHub, e completam o [relatório do ensaio](../arena/m39-o-ensaio.md).

**O dinheiro: US$ 20,62**

| Para quê | Custo | Parte |
|---|---:|---:|
| A abertura, os quatro desenhos e o plano | US$ 4,45 | 22% |
| A primeira versão dos 5 pedidos | US$ 8,11 | 39% |
| As devoluções dos pedidos 6 e 8 | US$ 1,61 | 8% |
| Os pedidos 11 e 12, causados por um erro nosso no gabarito | US$ 6,45 | 31% |

**O tempo: 11h18,** sem contar a noite, das 20:29 às 09:06

| Onde foi | Tempo | Parte |
|---|---:|---:|
| Alguma IA trabalhando | 1h58 | 17% |
| Só esperando o CI | 3h19 | 29% |
| Só esperando a homologação | 31 min | 5% |
| Parado por defeito, telefone ou crédito | 4h05 | 36% |
| O almoço do Tiago, com o pedido devolvido na mão | 44 min | 6% |
| A abertura, as decisões do gerente e as trocas | 41 min | 6% |

*Pela tabela do `make medida`, feita depois:* a IA (1h58) e a homologação (31 min) dão o mesmo. O CI dá 3h05, porque o do PR final tem coluna própria. O total "com dev na sala" é de 13h03, porque a Lívia ficou até as 23h com o pedido parado pelo crédito, e a conta acima parava às 20:29. A comparação com o exame usa a tabela, dos dois lados.

**As 4h05 paradas,** uma a uma:

| A causa | Tempo | Hoje |
|---|---:|---|
| O CI vermelho que ninguém devolvia | 1h51 | consertado (ADR-0112) |
| O teto do Google, até a Lívia voltar ao pedido | 1h12 | o proprietário é avisado na hora (ADR-0112); pôr crédito continua com ele |
| O veredito do revisor recusado por uma leitura atrasada | 46 min | consertado (`62ea6dd9`) |
| O plano à espera do telefone, que não estava pareado | 16 min | consertado (`5d9deb04`) |

**O Research Studio nesse ritmo:** de 15 a 20 pedidos dariam de US$ 62 a 82 e de 34 a 45 horas de expediente. O limite dele é de US$ 80 e cinco dias. A conta é grosseira, e os pedidos lá tendem a ser maiores. O exame provavelmente pararia no teto e mediria de novo os defeitos que já conhecemos.

## 2. O novo exame: os ajustes da ficha

**O quê:** a sua lista de ajustes na tela da ficha, escrita numa página, como a primeira. *A lista chegou em 25/dez, e a página é o [m39-requisito-dos-ajustes-da-ficha.md](m39-requisito-dos-ajustes-da-ficha.md) (ADR-0115).*

**Como:** um projeto novo, com a abertura, o plano, os pedidos, a homologação e o PR final. A rodada de ajustes (`adjust_project`) não serve: o kernel só a aceita num projeto em andamento ou homologado, e o da ficha já foi promovido. O caminho inteiro também é o que dá para comparar.

**O tamanho:** até 5 pedidos, só em `apps/ui`. O que pedir servidor, contrato ou desenho novo sai da lista e vai para a v0.6.

**A meta:**

| O quê | A ficha | O exame |
|---|---|---|
| O nível | N1 | **N3** é a meta, com o plano pelo seu telefone; **N2** é o mínimo |
| Ajuda nossa no trabalho | 2 | **nenhuma** |
| Custo | US$ 20,62 | **até US$ 10,** que é também o teto do projeto |
| Tempo | 11h18 | **no mesmo expediente** |
| Parado por defeito | 36% | medido, sem meta |
| Devoluções | 6 em 12 pedidos | medidas, sem meta |

**De onde vêm os US$ 10.** Dos US$ 20,62, tirando a refação (US$ 8,06) e os desenhos (US$ 2,86), sobram US$ 9,70. Com o pedido do navegador a US$ 1,50, em vez dos US$ 4,52 da Lívia, seriam uns US$ 7. O resto é folga para uma ou duas devoluções.

**De onde vem o mesmo expediente.** Um pedido leva uns 5 min de trabalho, 8 min e meio de CI e 3 de decisão. Cinco em fila, com a abertura e a homologação, dão pouco mais de duas horas, e umas quatro com devoluções.

**Quando parar:** o teto, dois consertos seguidos da homologação que falham, ou dois dias de expediente. A versão fecha com o nível alcançado e os números escritos, como a ADR-0109 já dizia.

## 3. Os três ajustes antes do exame

### Ajuste 1: mais de um dev ao mesmo tempo

**O que aconteceu:** do plano em diante, foram 20 sessões, e nenhuma ao mesmo tempo que outra. O plano pôs os 5 pedidos em fila, cada um à espera do anterior.

**O que muda:** o pedido do plano passa a dizer que um pedido só depende de outro quando usa o que ele cria, e que o plano separa o que mexe em arquivos diferentes. O kernel já entrega pedidos independentes a devs diferentes, e a entrega que conflita já volta sozinha. É só texto.

**O que saiu do que eu sugeri:** começar o pedido seguinte enquanto o CI do anterior roda. Lendo o código, isso mexe no kernel (hoje o pedido espera o outro ser aceito), na base do espaço do dev (que só parte do ramo do projeto) e no publicador. O ganho encolheu, porque o CI caiu de 14 para 8 min e meio: num projeto de 5 pedidos, seriam uns 35 min. E, se o primeiro volta, o segundo é refeito. Fica para a v0.6.

### Ajuste 2: projeto pequeno sem os quatro desenhos

**O que aconteceu:** cada dev escreveu um desenho antes do plano. Custaram US$ 2,86, 14% do projeto, para 5 pedidos.

**O que muda:** com o teto do projeto abaixo de US$ 15, o plano sai direto da especificação. O número fica no `office.yaml`, e a previsão do custo acompanha. Um projeto grande, como o Research Studio, continua com os desenhos.

### Ajuste 3: os testes de navegador com outros devs

**O que aconteceu:** a Lívia custou US$ 11,25, e só 5 das 12 sessões dela terminaram. Ela rodou os testes de navegador 20 vezes, por uns 31 min. Três dessas rodadas foram do grupo inteiro do escritório, com 6 min cada uma, e o CI o roda de novo de qualquer jeito. *Em favor dela:* ela ficou com o trabalho mais difícil, e os pedidos 11 e 12 nem deviam ter existido.

**O que muda:**
- a função `tela` passa da Lívia para a Mei, e continua com o Tiago. Na [prova dos perfis](../arena/m38-os-perfis.md), os três passaram nas quatro tarefas, mas a preços diferentes: US$ 0,14 a Mei, US$ 0,50 o Tiago e US$ 1,58 a Lívia, que também foi a mais lenta. O motivo é o custo e o tempo, e não o acerto. Ela continua com `programar`;
- o pedido do plano diz para usar a função `tela` no que mexe na tela. Na ficha, todos saíram como `programar`, que qualquer dev pega;
- as instruções das mãos dizem como rodar só o grupo de testes que a mudança toca. Hoje elas só falam do `pytest`.

A troca das funções é no arquivo do mundo 06 e vale na próxima subida, sem mundo novo.

### E um cuidado nosso, sem código no produto

**O gabarito passa antes por uma tela de referência.** O nosso erro custou US$ 6,45, mais que qualquer outro desperdício. Desta vez, cada item aponta a frase da página que o justifica, aceita as formas que a página não fixa e roda contra uma tela certa, descartável, antes de o projeto abrir.

**O `make medida` ganha a tabela do tempo,** a da §1, tirada só dos fatos do mundo. Sem ela, a comparação com a ficha seria feita à mão.

## 4. O que acontece com o resto

- **O Research Studio abre a v0.6.** A [página](m39-requisito-do-research-studio.md) já aprovada e o gabarito ficam guardados como estão. O plano da v0.6 refaz o teto com os números do segundo projeto.
- **O que a troca perde.** A v0.5 deixa de provar que o escritório faz um cartucho novo sozinho. As notas da versão dizem isso: ela prova um projeto de tela, pequeno, de ponta a ponta.
- **O pedido grande do M32** seria provado no Research Studio. Proponho aceitar o pedido 10 da ficha: ele atravessou quatro sessões, cada uma com a nota da anterior, e foi entregue.
- **A semana útil do M32** passa a ser a de 4 a 8/jan, com o exame dentro dela.
- **O uso do FOS 9000 por um dev** (o M36) continua dependendo de alguém perguntar. Se ninguém perguntar no exame, fazemos um pedido solto só para isso.
- **A tela 6** (a barra, o quadro, a conversa e o celular) fica conosco, depois do exame e antes da tag. Ela mexe no lugar que abre a ficha, e os dois trabalhos juntos conflitariam. *Emenda de 25/dez (ADR-0115): ela começa já, no ramo `tela-6`, e só entra no `main` depois do exame.*
- **A janela das versões** passa para depois do exame. Com os mesmos modelos e as mesmas ferramentas da ficha, a comparação é limpa. Uma correção de segurança continua entrando.
- **As outras provas** (os aparelhos, o sono do Mac, a instalação por outra pessoa) não mudam. *Emenda de 26/dez (ADR-0116): o sono e a instalação saem da v0.5; ficam os aparelhos.*

## 5. O calendário

| Quando | O quê | Quem |
|---|---|---|
| até 27/dez | a chave da Anthropic (*feita em 26/dez, vale até 1/jul/2027*); a lista dos ajustes da ficha (*chegou em 25/dez*) | você |
| até 3/jan | os três ajustes, a tabela do tempo, a página e o gabarito | nós |
| até 3/jan | o ok da página, que pode ser de viagem, e o reinício do supervisor | você |
| seg 4/jan | o exame, no expediente | o escritório |
| 5 a 8/jan | o relatório e a tela 6 | nós |
| 11 a 15/jan | as provas, os testes longos, os fechamentos dos marcos e as notas | nós e você |
| *emenda de 26/dez:* 26 e 27/dez | o exame, no fim de semana, com o "Pode andar fora do expediente" marcado; ele não espera mais 4/jan | o escritório |
| *emenda de 26/dez:* 26/dez, à noite | a tela 6 no `main`, antes da semana sem reinício, e não mais de 5 a 8/jan | nós |
| *emenda de 26/dez:* 28/dez a 4/jan | a prova do M32, sem reinício à mão: quatro dias de expediente, o feriado de 1º/jan e a segunda seguinte, que dá o quinto | o escritório |
| *a partir de 15/jan (ADR-0116)* | a tag `v0.5.0`, sem esperar a instalação por outra pessoa, que foi para a v0.6 | nós e você |
| *emenda de 27/dez (ADR-0119):* a partir de 5/jan | os testes longos, os fechamentos num lote só e a tag, sem a janela das versões, que abre a v0.6 | nós e você |

## 6. O custo

| O quê | Teto |
|---|---:|
| O exame | US$ 10 |
| Gravar de novo a fita da manhã do escritório: *não foi preciso* (a regra ficou no aceite do pedido do plano) | US$ 0 |
| A janela das versões, depois do exame: *foi para a v0.6 (ADR-0119)* | US$ 0 |
| *O pedido dos bonecos (ADR-0119)* | US$ 5 |

São uns US$ 15, no lugar dos US$ 85 que faltavam no plano de hoje. Cada passo pago continua pedindo o seu ok na hora.

*Em 26/dez, o Google AI Studio está sem teto de gasto mensal, com R$ 100,33 de crédito, informado pelo usuário (R$ 137,34 gastos em dezembro). O que segura o gasto da Lívia e do revisor do Google passa a ser o crédito, além dos tetos do escritório: US$ 5 por pedido e o do projeto. No ensaio, as mãos da Lívia custaram US$ 11,25.*

## 7. Os riscos

| Risco | A resposta |
|---|---|
| **A lista da ficha é grande demais** e o exame vira outro projeto caro | o corte de 5 pedidos, antes de abrir; o resto vai para a v0.6 |
| **Dois devs mexem na mesma janela** e conflitam | o plano separa por arquivo; se não der, a fila é a resposta certa, e a medida mostra |
| **A Mei erra a tela,** porque o modelo dela é o mais barato | o revisor, o CI e as voltas no perfil de planejar; o Tiago tem a mesma função |
| **A comparação engana,** porque o segundo projeto é mais fácil que o primeiro | o relatório compara por pedido e por linha, e não só o total |

## 8. As decisões

1. **O exame é os ajustes da ficha, e o Research Studio abre a v0.6.** *A alternativa,* manter o Research Studio, custa até US$ 80 e provavelmente para no teto.
2. **A meta é o N3, com N2 no mínimo, até US$ 10 e no mesmo expediente.**
3. **O paralelismo só pelo plano.** *A alternativa,* começar também durante o CI, mexe no kernel e no publicador por uns 35 min.
4. **Sem desenhos com o teto abaixo de US$ 15.** *A alternativa,* desligar para todos, tiraria a leitura dos quatro devs do Research Studio.
5. **A função `tela` fica com o Tiago e a Mei.** *A alternativa,* só com o Tiago, é mais segura e volta a pôr tudo em fila.
6. **A tela 6 e a janela das versões ficam para depois do exame.**
7. **O pedido 10 da ficha vale como o pedido grande do M32.**

*Recomendo as sete como estão.*
