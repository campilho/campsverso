# Critérios de aceite da v0.5

> **Rascunho de 26/dez/2026, depois do exame.** O estado de cada critério é o de hoje, lido do arquivo do escritório vivo, dos relatórios e dos testes. Os números finais entram no fechamento, no código da tag. Onde está escrito "falta", ainda não há prova.

Cada critério é o "feito quando" de um marco do [plano macro](planos/v0.5-macro.md), mais um para os princípios e um para o custo.

**Hoje:** dos 11 critérios, 5 estão ok e 6 estão em parte. Em 26/dez, o usuário tirou duas provas da versão: a instalação numa máquina limpa e o sono no meio de uma sessão ([ADR-0116](decisoes/0116-o-que-sai-da-v0-5-e-o-mundo-mais-novo.md)). Em 27/dez, ele enxugou o que faltava ([ADR-0119](decisoes/0119-o-fechamento-enxuto-da-v0-5.md)): a janela das versões e o iPad saíram, e a semana sem reinício não se repete.

- **Os testes automáticos** (o `make check` do código de 26/dez à noite, já com a tela 6): 2.350 testes em Python (1 pulado), 448 da tela e 3 dos contratos; 16 contratos de arquitetura mantidos; 166 tipos de contrato (138 eventos e 28 comandos), com 211 exemplos válidos e 49 inválidos recusados nos dois validadores. *Repetir no código final.*
- **O `make ui-e2e`:** 48 de 48, no Mac e no Linux, já com a tela 6. *Repetir no código final.*
- **Os soaks:** *faltam.* Os últimos são os da v0.4.
- **Os dias com modelo** rodaram no escritório vivo, em tempo real, nos mundos 04, 05 e 06.

| # | Critério | Evidência | Estado em 26/dez |
|---|---|---|---|
| C1 | **M31, a base:** o `make dependencias` diz o que está fixado e o que tem aviso; os avisos do GitHub ligados e triados; o README em níveis, escrito para um agente | o §13 do [plano](planos/m31-a-base.md); `tools/dependencias/registro.yaml`; o PR #14; o `make conferir` | **ok.** Em 26/dez, nenhum aviso aberto no GitHub e um moderado no `make dependencias` (o `semver`, só do desenvolvimento). A instalação por outra pessoa foi para a v0.6 (ADR-0116) |
| C2 | **M32, o escritório que não para:** (a) um pedido grande atravessa três sessões, cada uma com a nota da anterior, e é entregue; (b) uma semana útil sem reinício à mão; (c) cada freio vira um fato, e a medida sai do arquivo | o [plano](planos/m32-o-escritorio-que-nao-para.md); o [ensaio](arena/m39-o-ensaio.md); o `make travas` e o `make medida`; o diário do supervisor | **em parte.** (a) ok: o pedido 10 da ficha, em quatro sessões (a decisão 7 da ADR-0114 o aceita como o pedido grande). (c) ok. **Falta (b):** o maior trecho sem reinício à mão foi de 21/dez, às 21:21, a 26/dez, às 9:06: três dias de expediente e o Natal, com 9 trocas de versão e o ensaio inteiro. A prova é de segunda, 28/dez, a segunda, 4/jan, cinco dias de expediente com o feriado no meio. Ela não se repete: se algo a interromper, o critério fecha com os dois trechos, e as notas dizem o que parou (ADR-0119). Prova que o serviço fica de pé, e não que o escritório trabalha uma semana sozinho. O sono no meio de uma sessão saiu da versão (ADR-0116): o Mac dormiu e acordou 34 vezes desde 14/dez, e o escritório voltou em todas, sem nenhuma sessão aberta no momento |
| C3 | **M33, as pessoas e as portas:** o operador no Mac e o jogador no tablet e no celular; um convidado só assiste; duas pessoas não assumem o gerente ao mesmo tempo; o endereço não dá mais a visão do operador | o [plano](planos/m33-as-pessoas-e-as-portas.md); `test_o_convidado_so_assiste`, `test_a_segunda_pessoa_nao_toma_o_assento_sem_take`, `test_ninguem_fica_com_o_assento_sem_te_lo_assumido_por_ultimo`; o `pessoas.spec.ts` | **em parte.** O login e a rede de casa estão ligados no escritório vivo desde 16/dez, e o Mac e um celular Android entraram. O convidado e o assento estão provados nos testes, também no navegador. **Falta** nos aparelhos: o iPhone, e dois logins ao mesmo tempo mais o convidado, que podem ser o usuário sozinho, no Mac e no celular. O iPad saiu (ADR-0119): usa o mesmo Safari, e as notas dizem que ele não foi testado |
| C4 | **M34, a ficha:** a ficha diz o que cada um pode, e o kernel recusa o resto; o gerente pausa um dev em laço, e um dev não pausa outro | o §13 do [plano](planos/m34-a-ficha.md); a fita `gerente-laco` | **ok.** O convocar, que tinha ficado para o M35, também está feito. A tela da ficha é a do projeto do ensaio |
| C5 | **M35, o projeto:** o primeiro projeto vai do requisito ao ramo homologado, e o usuário promove com um clique; quatro travas no lugar da mesclagem à mão; ninguém do escritório mescla no `main`; duas classes de constituição; o gerente de dois andares; o teto do projeto; o nível medido, **no mínimo o N2** | o [ensaio](arena/m39-o-ensaio.md); [a decisão do gerente](arena/m35-a-decisao-do-gerente.md); o PR [#25](https://github.com/campilho/campsverso/pull/25) | **ok.** A tela da ficha fez o caminho inteiro, com o App mesclando no ramo, o achado grave voltando sozinho e os avisos do teto. O ensaio deu N1, e [o exame](arena/m39-o-exame.md), o **N3**. **Só nos testes:** o gerente chamar um dev sozinho, fora do expediente; nos dois projetos, quem chamou foi o proprietário ou o `/abrir` |
| C6 | **M36, o FOS 9000:** a sala com a máquina; uma pessoa carrega um arquivo e o encontra; uma pergunta volta com as fontes; um dev pergunta no meio de um pedido; uma regra da casa chega às instruções na manhã seguinte; a prova de perguntas; tudo no escritório vivo | [a prova](arena/m36-as-perguntas-do-fos.md); o acervo e o arquivo do escritório vivo | **em parte.** A sala, a pergunta com as fontes (20/dez) e a prova (39 de 40) estão ok; o proprietário já aprovou 7 itens na Revisão. **Faltam três usos:** um arquivo carregado, um dev que pergunte num pedido e uma regra da casa (os dois ensinamentos aprovados são registros, e nenhuma instrução publicada traz regra ainda) |
| C7 | **M37, a reunião e a meta:** o projeto abre com um texto livre; até cinco perguntas; as respostas viram a especificação; o plano cobre todas as histórias; o painel do projeto; a reunião de rota; toda reunião acaba | [a prova da abertura](arena/m37-a-abertura.md); o [ensaio](arena/m39-o-ensaio.md); `test_qualquer_sequencia_acaba_dentro_dos_tetos` | **em parte.** As aberturas de verdade foram em 24 e 26/dez: o texto livre, os quatro devs, a especificação e o plano que cobre cada história; na segunda, duas perguntas ao proprietário, respondidas na tela. **Só nos testes:** o repasse da manhã e a reunião de rota (abaixo) |
| C8 | **M38, a equipagem:** a prova dos perfis nas nossas tarefas e o mundo 06 com os quatro devs | [a prova dos perfis](arena/m38-os-perfis.md); o §15 do [plano](planos/m38-a-equipagem.md) | **ok,** sem o lote da noite, que o usuário adiou em 22/dez |
| C9 | **M39, o exame:** os ajustes da ficha, um projeto de até 5 pedidos e US$ 10, com a meta no N3 e o mínimo no N2 | [o exame](arena/m39-o-exame.md) | **ok.** Em 26/dez: o **N3**, com 5 pedidos, US$ 6,60 e 1 h 56, a homologação final de primeira e nenhuma ajuda no trabalho |
| C10 | **Os princípios continuam valendo:** a arquitetura, os contratos, o determinismo e o replay; as fazendas intactas | o `make check` e o `make compat`; os testes de determinismo e de replay; a fumaça do supervisor, que reexecuta o diário do escritório vivo antes de cada troca | **em parte.** Verde no push de 26/dez, e a fumaça passou nas 24 trocas da versão. **Faltam** os soaks das quatro fazendas e do escritório e o replay, no código final |
| C11 | **O custo:** cada projeto dentro do teto dele, e a conta da versão escrita | a tabela abaixo | **em parte.** Cerca de US$ 55 até 26/dez, e os dois projetos ficaram abaixo do teto (US$ 20,62 de US$ 25 e US$ 6,60 de US$ 10). A janela das versões foi para a v0.6 (ADR-0119). **Falta** a conta final, com o pedido dos bonecos |

## O que falta, e com quem

| O quê | Quem | Quando |
|---|---|---|
| A semana útil sem reinício (C2) | ninguém: o `make medida` lê | 28/dez a 4/jan |
| O arquivo carregado e uma regra da casa no FOS 9000 (C6) | o usuário | 27/dez |
| Um dev que pergunte ao FOS 9000 (C6): [o pedido dos bonecos](planos/m39-pedido-dos-bonecos.md) | o escritório | 28/dez a 4/jan |
| O iPhone, e o usuário com dois logins e o de convidado (C3) | o usuário | 27/dez, ou na volta |
| O PR dos bonecos | o usuário mescla | na volta |
| O conserto da foto da percepção que sai um fato atrasada | nós | depois de 4/jan, antes dos testes longos |
| Os soaks, o replay, o `make check` e a tela no código final (C10) | nós | a partir de 5/jan |
| O fechamento do M32, do M33, do M35, do M36 e do M37, num lote só | nós | a partir de 5/jan |
| A tag `v0.5.0` | nós, com o ok do usuário | quando o resto estiver pronto |

**A troca de versão não conta como reinício à mão** na semana útil: o supervisor troca os serviços e continua o mesmo processo. A leitura final da prova diz as trocas que houve.

## Por que a reunião de rota não aconteceu no ensaio

O plano do M37 diz "uma tarefa que voltou duas vezes". A regra no código é mais estreita, desde o M38: contam só as voltas sozinhas (o CI vermelho e o achado grave do revisor), duas no perfil de executar e mais uma no de planejar. Só depois delas o pedido sobe, e a reunião nasce. No ensaio, o pedido 8 voltou sozinho duas vezes, e o 6 voltou duas pelo gerente, que não contam. A regra está certa para o custo; o texto do plano é que ficou para trás, e se acerta no fechamento do M37.

## O custo até 26/dez

Uma soma aproximada, em dólar, dos planos, dos diários e do arquivo dos mundos 04 a 06:

| O quê | Custo |
|---|---:|
| M31: a prova da janela e o "Para todos" do robô `dependencias` | 6,99 |
| M34: as fitas do gerente | 0,02 |
| M35: a prova da decisão do gerente e as fitas | 0,89 |
| M36: a prova das perguntas e o uso | 1,88 |
| M37: a prova da abertura | 0,45 |
| M38: a prova dos perfis e as conformidades | 14,20 |
| O ensaio, a tela da ficha | 20,62 |
| O exame, os ajustes da ficha | 6,60 |
| As provas e as fitas gravadas de novo em 25/dez | 0,93 |
| A rotina do escritório vivo (as mentes, fora dos projetos) | 2,22 |
| **Total** | **cerca de 55** |

A fita do escritório gravada em 13/dez, no M32, não tem o custo anotado; as outras do mesmo tipo custaram centavos.

## Os soaks

*Falta: a tabela do escritório e das quatro fazendas, como na [v0.4](aceite-v0.4.md#os-soaks), no código final.*

## A resposta às perguntas da v0.5

O plano macro perguntou duas coisas: **o escritório recebe um requisito de uma página e entrega sozinho um pacote novo do mundo, rodando? E o que precisa existir para ele trabalhar por dias sem ninguém na operação?**

*O que já se pode dizer, com os dois projetos feitos:*

- **A primeira pergunta mudou de tamanho.** Pela ADR-0114, o exame foi um segundo projeto pequeno de tela, e não um cartucho novo. A v0.5 provou um projeto de tela de ponta a ponta; o pacote novo do mundo fica para a v0.6, com o Camps Research Studio.
- **Na primeira vez, o caminho inteiro andou com ajuda.** A tela da ficha saiu de uma página para o `main` em um dia, por US$ 20,62, e o único clique no código foi o da promoção. Foi o N1, porque uma devolução teve de ser nossa.
- **O que parou o projeto quase nunca foi o código dos devs.** Foram o CI vermelho que não voltava sozinho, o crédito de um laboratório que acabou, o telefone sem parear e um erro nosso no gabarito. Os três primeiros foram consertados, e nenhum voltou no exame.
- **Na segunda vez, o escritório chegou ao N3.** O proprietário escreveu a página, respondeu duas perguntas, aprovou o plano pelo telefone e promoveu; o resto foi do escritório. Foi um projeto menor que o primeiro, e o gerente ainda precisou de um `/abrir` nosso para voltar à sala, o defeito consertado no mesmo dia.

*Falta:* a segunda pergunta, os dias sem ninguém na operação, e a frase final. A semana de 28/dez a 4/jan responde só uma parte: se o escritório fica de pé, com um pedido pequeno no quadro. Vários dias de trabalho seguidos sem ninguém ficam para a v0.6.
