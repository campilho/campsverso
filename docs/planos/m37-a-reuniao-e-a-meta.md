# M37 — A reunião e a meta

**Aprovado em 20/dez/2026,** com as recomendações da §11, que estão na ADR-0108. O que mudou ao construir está no adendo dela.

**Em uma frase:** o proprietário escreve o que quer em texto livre, os devs se reúnem e perguntam o que falta, sai uma especificação, e o plano dela vira fichas no mural, com uma tela que mostra o projeto andar.

**O M37 está feito quando:**
- um projeto se abre com um nome e um texto livre, e os devs escolhidos vão à sala de reuniões;
- eles perguntam no máximo cinco coisas, cada uma com opções e uma recomendada, e nada que o pedido já responda;
- as respostas, na tela ou no telefone, viram uma especificação, com histórias e critérios de aceite;
- o plano cobre todas as histórias, conferido por código, e aprovado vira fichas no mural;
- o painel da direita mostra o plano, as pessoas e o quadro do projeto, e troca para os pedidos soltos;
- uma tarefa que voltou duas vezes leva à reunião de rota, e o gerente decide com a opinião dos devs;
- **toda reunião acaba, com qualquer modelo falhando ou repetindo,** provado por um teste de propriedade;
- tudo isso roda no escritório vivo, com a abertura de um projeto de verdade.

**De onde vem:** o plano macro (§9), a ADR-0101 (a emenda de 19/dez), a ADR-0106 (o projeto) e o desenho, em [briefing-projeto.md](../design/briefing-projeto.md), com os 25 quadros em [projeto/](../design/projeto/).

## O que o levantamento mostrou

**O que já existe e se aproveita:**
- **O projeto inteiro do M35:** o ramo, o plano em `plano.yaml`, a aprovação, as dependências, as quatro travas, o teto, a homologação, a rodada de ajustes e o PR final. O M37 muda o começo, e não o resto.
- **A tarefa já tem função, tamanho e dependências.** Faltam a fase e a história que ela atende.
- **A sala de reuniões está no mapa,** com a mesa, quatro cadeiras e a porta. São três devs e o gerente: cabem.
- **A pergunta com botões já existe,** na mão levantada, na tela e no telefone.
- **A mesa da decisão do gerente** já recebe a tarefa que voltou duas vezes e escolhe entre devolver, dar a outro dev, dividir ou ligar.
- **A arte está pronta:** a placa das rodadas, o marcador da vez, o placar, o balão e o ícone.

**O que falta:**
- **O projeto nasce com o teto e com o pedido do plano,** os dois obrigatórios no fato `project.opened.v1`. No desenho, o teto e o plano vêm depois da reunião. É um fato novo, o `v2`.
- **A mão levantada pede o número de um pedido.** A pergunta da abertura é do projeto, que ainda não tem pedidos.
- **O custo de uma chamada é de um pedido.** A reunião gasta em nome do projeto.
- **Os devs só respondem ao gerente,** desde o laço de 24/nov. Não existe conversa entre eles.
- **A lista de passos de um dev não é garantida.** O Claude Code só a liga por padrão nos modelos antigos; nos novos ela é opcional, e o modelo trabalha sem ela. O Codex publica o plano dele. No Antigravity falta conferir.

## 1. A reunião

**Uma entidade do mundo, conduzida pelo kernel.** Ele sabe o tipo, a pauta, quem está, de quem é a vez e quando acabou. O modelo só diz o conteúdo da fala.

| A reunião | Quando | Como anda | O que sai |
|---|---|---|---|
| **A abertura** | ao abrir um projeto, com quem o dono escolheu | cada um lê o pedido e propõe perguntas; o dono responde | a especificação |
| **O repasse** | uma vez por dia, se o projeto atravessou a noite | cada um diz o que pega e o que pode travar; o gerente fecha | a ordem do dia |
| **A de rota** | uma tarefa voltou duas vezes, ou o teto chegou a 80% | cada um opina sobre as saídas; o gerente decide | uma das ações que o gerente já tem |

**As regras, todas no kernel e nenhuma no modelo:**
1. Só fala quem está com a vez, uma vez por rodada, até 600 caracteres.
2. A ordem é fixa: a dos devs na ficha, e o gerente por último.
3. A vez vence em 3 minutos. Quem não falou passa, e a reunião segue.
4. Cada tipo tem um teto de rodadas (uma, nos três), de tempo (15 minutos, e 10 no repasse) e de custo (US$ 0,50). No primeiro que chegar, o kernel encerra com o que tem.
5. Uma reunião não chama outra. São no máximo quatro por dia no projeto.
6. Uma fala não acorda ninguém: fora da vez, a mente não responde. **Fora da reunião, o dev continua respondendo só ao gerente.**
7. Cada teto atingido vira o fato `office.limit.reached.v1`, e o `make travas` o mostra.

**Ninguém para uma sessão por causa de uma reunião.** Quem está livre vai à mesa. Ela espera até 10 minutos pelos outros e começa com quem veio; quem faltou recebe a ata. Parar uma sessão no meio custa mais do que a opinião dela vale.

**A ata** vira fatos (quem falou, o que se decidiu e por que acabou), aparece na janela do projeto e vai em resumo ao telefone. A da abertura e a de rota viram também uma proposta de ficha na Revisão do FOS 9000.

## 2. A abertura

**O pedido.** O dono escolhe o modelo, dá o nome, escreve o que espera e marca quem vai. São três modelos: funcionalidade nova, corrigir um defeito e só especificar.

**As perguntas mínimas** são dados do gênero (`perguntas.yaml`): as oito do desenho, cada uma com os modelos em que vale e o padrão da casa.

**Na sala:**
1. Cada dev, na vez dele, diz quais itens o pedido já responde e propõe até duas perguntas. Ele vê as que já foram feitas.
2. O kernel fica com cinco, no máximo, na ordem em que vieram, e recusa uma segunda sobre o mesmo item.
3. As perguntas chegam ao dono juntas, na tela e no telefone. Ele escolhe uma opção, escreve, diz "Decidam vocês" (vale a recomendada) ou pula (fica em aberto).
4. **O dono pode demorar.** Depois de 15 minutos, os devs voltam ao trabalho, e as perguntas esperam na janela e no telefone, sem vencer e sem gastar.

**A especificação.** Respondidas as perguntas, quem planeja a escreve numa chamada só: o objetivo, as histórias com prioridade, os critérios ("QUANDO isto, O SISTEMA DEVE aquilo"), o que fica de fora e o que ficou em aberto.
- O kernel confere o formato e que toda história tem ao menos um critério. Na segunda recusa, o projeto espera o dono.
- O publicador a grava no ramo, em `docs/projetos/<projeto>/especificacao.yaml`, ao lado do requisito.
- Ela não pede uma aprovação separada: o dono a lê nos limites. Num projeto "só especificar", é a entrega.

**Os limites.** A tela traz o teto já sugerido, com a conta à vista: o número de critérios dá uma estimativa de tarefas, e uma tabela fixa dá o custo de cada tamanho. O dono muda o que quiser e aperta "Planejar". Até esse ponto, o projeto tem um teto próprio da abertura, de US$ 2.

**O plano.** Segue como no M35, pelo Claude Code do Tiago, agora com a especificação ao lado. Cada tarefa ganha dois campos opcionais: a `fase` e as `historias` que atende. O kernel devolve o plano que deixa uma história prioritária sem tarefa, e diz qual.

## 3. O repasse e a rota

- **O repasse** acontece no começo do expediente, com o projeto aberto desde o dia anterior. O mundo monta a lista do que está pronto, livre e esperando. O gerente fecha com a ordem do dia, que só muda quem pega o quê primeiro: não cria, não tira e não muda tarefas.
- **A de rota** entra antes da decisão que o gerente já toma hoje. Os devs livres opinam, e o Fable 5.2 decide com as opiniões, dentro da mesma alçada. Se a reunião falha, ele decide sozinho, como hoje.
- **Pelo teto em 80%,** a rota só recomenda: subir o teto ou cortar tarefas continua do dono, pelo telefone.

## 4. As telas

**O painel da direita** ganha a chave "Projeto / Pedidos soltos". Sem projeto, fica como é hoje. Com projeto, são três abas:
- **Plano:** o resumo e as tarefas por fase, com as marcas (feita, fazendo, livre, espera outra, travada, espera o dono, pausada);
- **Pessoas:** um cartão por dev, com a tarefa de agora, o tempo correndo, a última ação e o que vem depois;
- **Quadro:** as quatro colunas de sempre, só com as fichas do projeto.

**As janelas:** abrir em dois passos, a reunião de abertura, os limites, o plano para aprovar, a tarefa com o caminho das quatro travas e a visão geral do projeto.

**No alto,** o chip do projeto: as feitas, o total e o gasto. **No mapa,** a placa das rodadas, o marcador da vez e o placar. A tela os desenha a partir do estado, e por isso **não é preciso um mundo novo.**

**No celular:** responder às perguntas, aprovar o plano e ver a aba Plano.

### O que entra e o que fica de fora

| Do desenho | No M37 |
|---|---|
| abrir, a abertura, os limites, o plano (10 a 15) | sim |
| o mural e as três abas (20 a 23) | sim |
| a lista de passos do dev (24) | se couber, no Claude Code e no Codex; é o primeiro corte |
| a visão geral (30) | sim, com os números que já existem |
| a linha do tempo, e o tempo e custo por tarefa (31 e 32) | não: pedem o histórico de um projeto inteiro |
| a tarefa e as travas, os avisos (40 e 42) | sim |
| editar o plano arrastando (41) | não: o dono devolve o plano com um comentário, ou pede ajustes |
| o repasse, a rota e a ata (51 a 53) | sim |
| as reuniões de entrega e de fecho | não: a homologação já manda a foto e abre o PR final |
| o prazo e os níveis N1 a N3 na tela | não: o que segura o projeto é o teto, e o projeto de hoje já é o N2 |
| o projeto fora deste repositório, e o modelo "um sistema novo" | não: depois do M38 |

## 5. Ordem do trabalho

Cada parte fecha com o `make check` verde, o `make ui-e2e` quando há tela, e um commit local. **As partes 1 a 4 não chamam modelo:** o dev-script fala por todos no demo.

**Parte 1: a reunião no mundo**
1. A ADR-0108 e os contratos: a reunião, a pergunta, a especificação, o `project.opened.v2`, o projeto no custo de uma chamada e os dois campos do plano.
2. A reunião no cartucho, com a vez, os tetos e o teste de que sempre acaba.
3. Os devs que vão à mesa, e o script que fala.

**Parte 2: a abertura**
4. As perguntas mínimas, as respostas na tela e no telefone, e a especificação.
5. Os limites com a sugestão, o plano com as histórias e o publicador.

**Parte 3: as telas de abrir**
6. Abrir em dois passos e a janela da reunião.
7. Os limites e o plano para aprovar.

**Parte 4: acompanhar**
8. A chave, as três abas, o chip e as fichas com as marcas.
9. A tarefa com as travas, a visão geral, a placa e o placar no mapa.

**Parte 5: as mentes**
10. O dev na vez dele, e quem planeja escrevendo a especificação.
11. O repasse e a rota, com a mesa da decisão.
12. As fitas e a prova da abertura (**com o seu ok**).
13. A lista de passos do dev, se couber.

**Parte 6: no escritório vivo**
14. O push (**com o seu ok**).
15. A abertura de verdade do primeiro projeto, a tela da ficha, até o plano pronto para aprovar (**com o seu ok**).

**O fechamento:** o "Como ficou", o diário, o `CLAUDE.md`, o README, o `make sessoes MARCO=M37` e o print do marco.

## 6. A prova da abertura

Quatro pedidos escritos antes, cada um com o que já responde e o que esconde de propósito. A nota sai por código:
- perguntou sobre o que falta;
- não perguntou sobre o que o pedido já diz;
- no máximo cinco perguntas, com opções e uma recomendada;
- a especificação passa no schema, e toda história tem critério;
- um pedido completo termina com zero ou uma pergunta.

**Para passar:** os dois primeiros itens em três dos quatro pedidos, e os outros em todos. As respostas ficam numa fita, que o CI reproduz sem custo.

## 7. Testes

- **Propriedade:** para qualquer sequência de falas, silêncios, saídas e falhas, a reunião acaba dentro dos tetos, e ninguém fala fora da vez.
- **O laço de 24/nov de propósito:** três devs que sempre querem falar de novo. A reunião acaba, e depois dela ninguém fala.
- **Ponta a ponta, sem modelo:** do texto livre ao plano aprovado, com o dono respondendo na tela, pelo telefone e horas depois.
- **O que já havia:** o projeto do M35 chega ao PR final como antes, e o demo sem projeto grava o mesmo arquivo.
- **A tela:** em 1288, 1456 e 1920 px de largura e no celular, sem nome cortado nas abas.

## 8. Custo

Estimativas, pela tabela de preços do `config/env/local.yaml`:

| O quê | US$ |
|---|---|
| uma abertura com três devs, com a especificação | 0,30 a 0,50 |
| um repasse | 0,15 a 0,25 |
| uma reunião de rota, com a decisão | 0,20 a 0,30 |
| as fitas e a prova, com uma repetição | 3 a 5 |
| a abertura de verdade e o plano da tela da ficha | 2 a 4 |

**O teto do marco: US$ 10,** com cada etapa paga à espera do seu ok.

## 9. Riscos

- **O laço entre os devs.** É a primeira conversa entre eles desde 24/nov. A vez, os tetos e o fim são do kernel, e nenhum depende do modelo.
- **Reunião que não acrescenta nada.** O `make medida` conta o que cada uma mudou: as perguntas respondidas fora da opção recomendada e as rotas em que o gerente escolheu outra saída. Se não mudarem nada, o repasse e a rota saem.
- **Perguntas óbvias cansam o dono.** São no máximo cinco, a prova cobra isso, e "Decidam vocês" resolve cada uma num toque.
- **O marco é grande.** Os cortes, nesta ordem: a lista de passos do dev, o repasse e a visão geral. A abertura, o plano e o mural ficam.
- **O primeiro projeto ainda não rodou.** Um defeito do M35 pode aparecer no passo 15. É melhor ali, com um plano barato, do que no meio do exame.

## 10. O que fica para depois

- abrir um projeto pelo telefone;
- as reuniões de entrega e de fecho, a linha do tempo e a previsão pela média do escritório;
- os gatilhos de rota pelo prazo e pelo dobro do previsto;
- o projeto em outro repositório, e os modelos dos outros cartuchos;
- a conversa social entre os devs.

## 11. Decisões

1. **Três reuniões: a abertura, o repasse e a de rota.** *Recomendo:* são as que mudam o trabalho. *A alternativa,* as cinco do desenho, gasta mais e repete o que a homologação já mostra.
2. **O kernel conduz, e o modelo só fala na vez dele.** *Recomendo:* é o que garante o fim. *A alternativa,* o gerente de mente passando a palavra, é mais natural e volta a depender do modelo para acabar.
3. **As perguntas chegam juntas ao dono, e os devs não ficam esperando.** *Recomendo:* você responde quando puder, inclusive da rua. *A alternativa,* uma de cada vez com todos na sala, é o desenho, e só funciona com você na frente da tela.
4. **A especificação é escrita por quem planeja, sem aprovação separada.** *Recomendo:* você a lê nos limites e aprova uma vez só, no plano.
5. **O teto vem depois da reunião, com a sugestão; antes dele, US$ 2 para a abertura.** *Recomendo.*
6. **Uma reunião não para a sessão de ninguém.** *Recomendo:* começa com quem está livre.
7. **A rota opina, e o Fable 5.2 decide,** com a alçada de hoje. *Recomendo.* Votar entre os devs não entra.
8. **Três modelos de projeto.** *Recomendo:* "um sistema novo" espera o projeto em outro repositório.
9. **Sem prazo.** *Recomendo:* o que segura um projeto é o teto, e a previsão só fica boa com histórico.
10. **A lista de passos do dev é o primeiro corte.** *Recomendo:* os modelos novos trabalham sem ela, e a aba Pessoas já mostra a tarefa, o tempo e a última ação.
11. **Sem mundo novo.** *Recomendo:* o 05 continua, e a tela desenha a placa e o placar.
12. **O M37 termina com a abertura de verdade da tela da ficha,** parada no plano para aprovar. *Recomendo:* o M38 começa aprovando esse plano, e o seu rascunho de requisito é o texto do pedido. *A alternativa,* um pedido de teste, custa o mesmo e não serve para nada depois.
13. **O teto do marco em US$ 10, e o de cada reunião em US$ 0,50.** *Recomendo.*
14. **O registro numa ADR-0108.**

## Como ficou (rascunho do fechamento, 26/dez)

Duas aberturas de verdade no escritório vivo, em 24 e 26/dez. O "pronto quando" do começo:

- **o texto livre e a reunião:** nos dois projetos, com os quatro devs;
- **as perguntas:** nenhuma no primeiro e duas no segundo, cada uma com opções e uma recomendada, sobre um caso que a página não dizia;
- **a especificação:** saiu nas duas, com as respostas dentro. As duas respostas foram dadas na tela; pelo telefone, só nos testes;
- **o plano que cobre as histórias, e o mural:** nos dois;
- **toda reunião acaba:** o teste de propriedade; no escritório vivo, as duas acabaram em poucos minutos;
- **a reunião de rota e o repasse da manhã:** só nos testes. A regra da rota ficou mais estreita desde o M38: contam só as voltas sozinhas (o CI vermelho e o achado grave do revisor), duas no perfil de executar e mais uma no de planejar. As devoluções do gerente não contam. O "uma tarefa que voltou duas vezes" do começo deste plano é a regra antiga.

**Falta:** o fechamento, com o código da tag.

## Fontes

Consultadas em 20/dez/2026:
- Claude Agent SDK, a lista de tarefas: por padrão só nos modelos antigos, e ligada por opção nos novos — https://code.claude.com/docs/en/agent-sdk/todo-tracking
- Codex, o modo não interativo, com os itens de plano no fluxo — https://developers.openai.com/codex/noninteractive
- Spec Kit, o comando `clarify`: até cinco perguntas, com opções e uma recomendada — https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/clarify.md

Do desenho, consultadas em 19/dez: as specs do Kiro e o EARS, no [briefing](../design/briefing-projeto.md).
