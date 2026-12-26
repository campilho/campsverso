# M35 — O projeto

**Aprovado em 17/dez/2026,** com as doze decisões da §13 como recomendadas (a ADR-0106).

**Em uma frase:** o escritório passa a receber um requisito de uma página e a tocá-lo como um projeto: quem planeja escreve os pedidos em ordem, cada dev pega os da função dele, cada entrega entra sozinha no ramo do projeto depois de quatro travas, o ramo sobe na homologação a cada integração, e no fim o proprietário promove com um clique.

**O M35 está feito quando** (o plano macro, §1 e §7):
- **o primeiro projeto, a tela da ficha, vai do requisito ao ramo homologado,** e o usuário promove com um clique;
- nenhuma entrega do projeto pede a mesclagem do usuário: a integração no ramo do projeto passa pelas quatro travas (o CI verde, a constituição, o revisor de outra família sem achado grave e o aceite do pedido), e o achado grave devolve a entrega ao dev sozinho, até duas vezes;
- o escritório não consegue mesclar no `main`: o publicador recusa no código, e a regra do GitHub, se o plano do repositório a tiver, recusa de novo;
- a constituição tem duas classes, e um pedido "só com alçada" passa só com o ok do proprietário, dado de antemão no plano ou pelo telefone;
- o gerente de dois andares decide dentro da alçada, e convoca um dev fora do expediente;
- o projeto tem o teto dele, que pausa as sessões do projeto e avisa aos 80%;
- o nível de autonomia do primeiro projeto fica medido e escrito: **o mínimo é o N2** (o plano aprovado pelo usuário, a integração sozinha e a promoção com um clique).

## O que o levantamento mostrou

Um agente de leitura percorreu o código em 16/dez. O que importa para o M35:

### O pedido não sabe de projeto

- O pedido é uma entidade `ticket` no quadro (`pedido-NNN`), com o título, a descrição, o aceite, o tamanho, o estado, o dono, as mãos e o modelo; o "Para todos" liga irmãos por um `grupo`.
- **A única ordem é o número:** o dev pega o pedido mais antigo em "a fazer" que é dele ou de ninguém. Não há projeto, dependência, plano nem fila por função. O `funcoes.yaml` do M34 já diz que "a fila por função chega com o plano do projeto, no M35".
- Os três devs têm só a função `programar`. A função `planejar` existe no catálogo, com as instruções: dividir o requisito em pedidos em ordem, com o aceite e as dependências, entregues como um arquivo, sem mudar código.

### A entrega vai sempre ao `main`

- O publicador (`services/codehost`) abre o PR de um ramo `dev/<dev>/pedido-N` com a base fixa no `main`. A porta (`CodeHostPort.open_pull_request`) não tem o parâmetro da base.
- O commit nasce sobre o `HEAD` do repositório de onde o escritório vivo roda, que é o `origin/main` do supervisor.
- **O código nunca mescla.** O vigia traz de volta o PR mesclado (o pedido vira "aceito") ou fechado (o pedido volta a "a fazer").
- **O publicador entra no GitHub por um App,** com um token de instalação de uma hora, e não pela conta do usuário. Isso importa para a regra do `main` (§3).

### A constituição tem uma classe só

- É uma lista de prefixos (`CONSTITUTION`, em `workshop_review.py`): o `CLAUDE.md`, `contracts/`, `.github/`, o `Makefile`, `config/`, a guarda de orçamento, o publicador, o supervisor, a central do telefone, o gateway, a porta das mãos, a alfândega, o cercado, o computador, as fichas e mais. A mesma função barra os manifestos (`pyproject.toml`, `uv.lock`, os do pnpm), as ADRs aceitas, os testes apagados ou a menos, os desligamentos, os segredos e as palavras proibidas.
- É conferida em quatro lugares: na oficina, no publicador antes do push, no texto do revisor e no CI (o trabalho `constituicao`, só nos ramos `dev/*`, com as regras tiradas da base do PR).

### O revisor só comenta

O revisor de outra família dá o veredito (`mesclar`, `conferir` ou `devolver`) e os achados com a gravidade, e escreve um comentário no PR. **Nada disso chega ao mundo:** o pedido não muda de estado, e a devolução sozinha no achado grave é trabalho do M35.

### O CI já serve qualquer base

O `check.yml` roda em todo `pull_request`, sem filtro de ramo, com o `make compat` contra a base do PR. Os PRs para um ramo de projeto passam pelo mesmo `make check`, sem mudança.

### A homologação não existe

A fumaça do supervisor sobe a versão nova numa cópia dos dados, em portas livres, por 50 segundos, sem mentes, sem publicador e sem telefone, e apaga a cópia. Não há uma segunda pilha de vida longa, nem um parâmetro de ramo: o supervisor segue o `origin/main`. A imagem do computador dos devs não tem o navegador (`futuro.md`).

### O teto é por dia, por pedido e no total

A guarda (`services/budget`) tem os escopos `day`, `ticket` e `total`, com os avisos aos 50, 80 e 100% e o `pause_sessions`. A ADR-0103 deixou o escopo do projeto de fora de propósito: ele nasce no M35.

### O gerente tem um modelo só, e não sai da sala

- A mente do gerente usa o Sonnet 5.5 com esforço baixo, com quatro ferramentas (`responder_mao`, `ligar`, `pausar`, `deixar_seguir`). Não há um segundo modelo no código.
- **O convocar:** fora do expediente, o gerente está fora da sala, e o kernel recusa a ação de um avatar ausente (`absent`) antes de conferir as permissões. Os comandos do cartucho (`visit.open`, `session.pause`) não pedem presença, mas só o usuário `phone` do NATS pode publicá-los; a mente não pode.

### A tela da ficha não existe

O gateway já serve `/fichas`, `/fichas/{id}`, as instruções e as memórias, com a guarda dos papéis (o M34). Nada na tela as busca: a palavra "ficha" na tela, hoje, é o cartão do pedido no quadro.

## 1. O projeto como dado

**Um projeto é uma entidade do mundo, no quadro,** como o pedido. O proprietário o abre pela tela, com:
- o título e o requisito (o texto de uma página: o que se quer, o que fica de fora e como se confere);
- o teto de gasto (§6);
- se pode trabalhar fora do expediente (o convocar, §5).

**Os estados:** `planejando` → `em_andamento` → `homologado` → `promovido`, mais `pausado` e `arquivado`.

**O pedido ganha quatro campos opcionais:**
- `projeto`: o id do projeto;
- `depende`: os números dos pedidos que precisam estar aceitos antes;
- `funcao`: quem pega (`planejar`, `programar`, `testar`, `tela`);
- `classe`: `alcada`, com os caminhos que o pedido toca na segunda classe da constituição (§4).

**A fila muda pouco.** O `TakeTicket` continua pegando o mais antigo, mas pula o pedido de projeto cujas dependências não estão aceitas, e o de outra função. O pedido fora de projeto continua como hoje.

**Os eventos novos,** do domínio `office`: o projeto aberto, planejado, integrado (a cada entrega), homologado, promovido e arquivado. Os campos novos do pedido entram como opcionais no `ticket.created.v1`, porque a mudança é aditiva (o princípio 6).

## 2. O plano

1. **Abrir o projeto cria o primeiro pedido,** o do plano: função `planejar`, o requisito na descrição.
2. **Quem planeja entrega um arquivo de dados,** e não código: `docs/projetos/<projeto>/plano.yaml`, com o schema em `contracts/data/plano.v1.schema.json`. O plano diz cada pedido: o título, a descrição, o aceite, o tamanho, a função, as dependências e a classe. O CI valida o arquivo contra o schema.
3. **O plano é aprovado antes de entrar no ramo:**
   - no N2, pelo proprietário, na tela;
   - no N3, o gerente leva o plano ao proprietário pelo telefone, com o resumo, e a resposta dele vale como a aprovação. A alçada põe a aprovação do plano na coluna do telefone; leio o "aprovado pelo gerente dentro da alçada" do N3 assim (a decisão 4).
4. **Aprovado, o plano entra no ramo do projeto,** e o publicador manda ao kernel o comando com a lista. Os pedidos nascem no quadro na ordem do plano, com o `projeto`, o `depende` e a `funcao`.
5. **Uma mudança de escopo é um plano novo,** com outra aprovação. Dividir um pedido dentro do plano não é: é da alçada do gerente.

**Quem planeja:** o Tiago ganha a função `planejar`, ao lado de `programar` (era a proposta do M34, decisão 6). Ele tem o Opus 5.5 e o Claude Code.

## 3. O ramo do projeto e a integração

**O ramo:** `projeto/<projeto>`, criado pelo publicador a partir do `main` quando o projeto abre.

**A entrega:** o ramo continua `dev/<dev>/pedido-N`. O PR passa a ter como base o ramo do projeto, e o commit nasce sobre a ponta dele, e não sobre o `HEAD` do escritório vivo. Para isso:
- a porta ganha a base no `open_pull_request`;
- a oficina traz a ponta do ramo do projeto antes de abrir o espaço do pedido.

**As quatro travas, sem o humano:**

| Trava | Quem confere | O que já existe |
|---|---|---|
| o CI verde | o GitHub (`check.yml`) | tudo; o vigia já lê o estado do CI |
| a constituição | a oficina, o publicador e o CI | a primeira classe; a segunda é nova (§4) |
| o revisor sem achado grave | o revisor de outra família | o veredito; falta levá-lo ao mundo |
| o aceite do pedido | o gerente, no andar da decisão (§5) | nada |

- **O veredito do revisor chega ao mundo** por um comando do publicador, com o veredito e o número de achados graves.
- **O achado grave devolve a entrega ao dev sozinho,** com o comentário do revisor, até duas vezes. Na terceira, o pedido vai ao gerente, que decide dentro da alçada (dar a outro dev, dividir, ou ligar).
- **Passou nas quatro, o publicador mescla no ramo do projeto,** e só nele. O pedido vira "aceito", com o autor do aceite registrado no fato.

**O `main` continua só do humano, em duas camadas:**
1. **No nosso código:** o publicador recusa mesclar em qualquer base que não comece com `projeto/`, com um teste. A mesclagem do PR final, do ramo do projeto para o `main`, não existe no publicador.
2. **No GitHub** *(emenda de 19/dez: a regra já existe, "main protegido", desde 20/nov, e o App não passa por ela; nada a fazer)*: uma regra no `main` (um conjunto de regras ou a proteção de ramo) que exige o PR e o CI verde e não deixa o App passar por cima. **Falta confirmar se o plano gratuito de um repositório pessoal tem essa regra:** a página dos conjuntos de regras de hoje fala só dos planos Team e Enterprise, e a da proteção de ramos fala das organizações. Mexer nas configurações do GitHub é do usuário, com o ok dele (a decisão 5). Hoje, o App pode escrever em qualquer ramo, e só o nosso código o segura.

**O PR final:** quando o último pedido do plano é aceito e a homologação passa, o publicador abre um PR só, do ramo do projeto para o `main`, com o relatório (os pedidos, as devoluções, as mãos, o custo e o tempo, lidos dos fatos), as fotos da homologação e a conta. O proprietário mescla com um clique, e o supervisor troca o escritório vivo como hoje.

## 4. A constituição em duas classes

- **A primeira classe, "nunca pela oficina":** a lista de hoje, que já tem o supervisor, o telefone, o gateway, o cercado, a porta das mãos, a alfândega e as fichas.
- **A segunda classe, "só com alçada":**
  - um contrato novo, só aditivo (o `make compat` confere);
  - um mundo novo em `config/worlds/`;
  - uma dependência nova (os manifestos);
  - a receita do computador;
  - o registro de um cartucho novo.
  
  O resto de `contracts/` e de `config/` continua na primeira.

**Como a segunda classe passa:** o pedido declara no plano a classe `alcada` e os caminhos. A aprovação do plano pelo proprietário vale como o ok de antemão; o pedido que precisar da segunda classe sem tê-la declarado liga para o telefone.

**Quem confere a segunda classe é o publicador,** que conhece o pedido e o plano aprovado. O CI confere só a primeira, e passa a tirar as regras sempre do `origin/main`, e não da base do PR: o ramo do projeto não pode trazer regras próprias.

## 5. O gerente de dois andares e o convocar

**A rotina:** o modelo de hoje (o Sonnet 5.5, esforço baixo), que atende as mãos e olha os laços, como no M34.

**A decisão:** o Fable 5.2, chamado só quando há o que decidir (a decisão 10 da ADR-0101):
- **o aceite de um pedido do projeto** (a quarta trava): ele lê o aceite do pedido, o resumo da entrega, o veredito do revisor e os testes, e escolhe entre aceitar no ramo e devolver com o comentário;
- **o pedido travado depois das duas devoluções:** dar a outro dev, dividir dentro do plano, ou ligar;
- **levar o plano ao telefone** (no N3), com o resumo.

**O preço de hoje** (a página de preços da Anthropic, lida em 16/dez):

| Modelo | Entrada | Saída | Cache lido | Cache escrito (5 min) |
|---|---|---|---|---|
| Fable 5.2 | US$ 8 | US$ 40 | US$ 0,20 | US$ 10 |
| Opus 5.5 | US$ 4 | US$ 20 | US$ 0,20 | US$ 5 |
| Sonnet 5.5 | US$ 2 | US$ 10 | US$ 0,10 | US$ 2,50 |

*(por milhão de tokens)*

Uma decisão com 20 mil tokens de entrada e 2 mil de saída sai por uns 24 centavos no Fable 5.2. Com as instruções no cache, a entrada repetida cai para 0,20 por milhão. Num projeto de dez pedidos, com umas 15 decisões, são uns US$ 4.

**A prova de conformidade antes:** como a calibração do revisor (`make revisor-calibrar`), oito casos num repositório de exemplo, gravados numa fita:
- quatro entregas para aceitar ou devolver, uma com um defeito plantado que o revisor deixou passar e uma com o aceite pela metade;
- dois pedidos travados;
- dois planos para levar ao telefone.

O teto é de US$ 5. Se o Fable 5.2 não passar, a decisão fica com o Opus 5.5, e o plano macro registra o porquê.

**Quem aprova não substitui o revisor:** o gerente é da família Claude, e o revisor continua de outra família.

**O convocar.** O gerente convoca um dev fora do expediente, dentro da janela do plantão, quando:
- o projeto permite o trabalho fora do expediente;
- há um pedido pronto da função do dev, com as dependências aceitas;
- o teto do projeto tem folga.

A regra é sem modelo, como o detector de laço. O que falta é o gerente agir de fora da sala: **uma ação pode declarar que não pede presença** (no cartucho, `remote: true`), e o kernel deixa um avatar ausente propô-la, sempre com a conferência da ficha. O `summon` é a única, no começo. As permissões continuam no kernel, e o assunto do NATS não muda.

## 6. O teto por projeto

- A guarda ganha o escopo `project`. Cada custo de modelo com um pedido de projeto (as mentes, as mãos, o revisor e as decisões do gerente) soma no projeto.
- **O teto nasce com o projeto,** escolhido pelo proprietário na abertura; subir é pelo telefone (a alçada).
- **Aos 80%, o aviso** na tela e no telefone. **Aos 100%, as sessões do projeto pausam** e os pedidos ficam estacionados, como o teto do pedido no M32. O resto do escritório segue.
- O teto do dia e o total continuam valendo por cima.

## 7. A homologação

**Um computador próprio:** um contêiner da mesma imagem dos devs, sem internet e sem chaves, com a pilha do ramo do projeto de pé, o mundo de demonstração e o dev-script, sem modelo. A tela sai por uma porta só, em `127.0.0.1:8767`.

**A cada integração:**
1. o supervisor sobe a ponta nova do ramo do projeto na homologação;
2. roda a fumaça e os testes da tela (o Playwright) contra ela;
3. tira a foto da tela e a manda ao telefone.

Falhou, o pedido que entrou por último volta ao gerente, e o ramo fica marcado como não homologado até a próxima integração passar.

**O navegador na imagem:** o Chromium do Playwright entra na receita do computador (`tools/computador/receita.yaml`). Gerar a imagem nova baixa arquivos, então pede o seu ok, como no M28 (`make computador-imagem`, e o `make ensaio-maos COMPUTADOR=1` depois).

**O supervisor ganha o papel da homologação** ao lado do escritório vivo: o vivo segue o `origin/main`, e a homologação segue o ramo do projeto aberto. É um projeto por vez no M35.

## 8. O primeiro projeto: a tela da ficha

**O requisito** é do proprietário. Eu levo um rascunho de uma página, para você corrigir. Os pontos principais:
- **o que se quer:** a tela só de leitura de cada pessoa, com três abas: a ficha, as instruções que o modelo recebe de fato e as memórias; aberta pelo retrato ou pelo menu;
- **o que fica de fora:** editar a ficha, a memória própria de cada harness;
- **como se confere:**
  - o convidado vê só a ficha;
  - o jogador vê a ficha e as instruções;
  - o proprietário e o operador veem tudo;
  - os testes da tela passam na homologação.

**O gabarito:** um teste da tela escrito por nós antes do projeto, fora do alcance dos devs, que roda na homologação como na prova da Morada do Sol.

**O nível medido:** o relatório do projeto conta cada intervenção nossa (reescrever um pedido, mexer no ramo, reiniciar um serviço à mão). Uma intervenção no código derruba para o N1.

## 9. Quem faz o quê

| Quem | O quê |
|---|---|
| **Nós** | a mecânica do M35 (§1 a §7), o rascunho do requisito e o gabarito |
| **O usuário** | o requisito final, a aprovação do plano (no N2), a regra do `main` no GitHub, o ok da imagem nova e do teto do projeto, a promoção |
| **O escritório** | o primeiro projeto: o plano (o Tiago) e a tela da ficha |

## 10. Ordem do trabalho

Cada passo é um commit com o `check-rapido` verde; os e2e do escritório no fim de cada parte; os pushes no fim de cada parte, com o seu ok e o `make check` completo.

**Parte 1: o projeto como dado**
0. A ADR-0106, com as decisões aprovadas.
1. O schema do plano e os contratos do projeto: a entidade, os eventos, os comandos e os campos novos do pedido.
2. A ação de abrir o projeto, o pedido do plano, e a fila com as dependências e as funções.
3. O comando do plano aprovado, que cria os pedidos na ordem; o Tiago com `planejar`.

**Parte 2: o ramo do projeto**

4. A base na porta, o ramo `projeto/<projeto>` e o commit sobre a ponta dele.
5. As regras do CI tiradas sempre do `origin/main`.

**Parte 3: as travas e a integração**

6. O veredito do revisor no mundo e a devolução sozinha, até duas vezes.
7. A constituição em duas classes, conferida pelo publicador com o plano.
8. A mesclagem no ramo do projeto, só em `projeto/*`, e o PR final para o `main`; a regra do `main` no GitHub, com você.

**Parte 4: o gerente de dois andares e o convocar**

9. O andar da decisão, com as ferramentas e a prova de conformidade (paga, com o seu ok).
10. A ação à distância no kernel e o convocar pela regra.

**Parte 5: o teto do projeto**

11. O escopo `project` na guarda, o aviso aos 80% e a pausa das sessões do projeto.

**Parte 6: a homologação**

12. O Chromium na receita e a imagem nova (com o seu ok).
13. A pilha do ramo no computador próprio, a fumaça, os testes da tela e a foto no telefone.

**Parte 7: o primeiro projeto** *(emenda de 19/dez: as telas novas do projeto vão para o M37, e a proposta é que este primeiro projeto abra o M38, como o ensaio antes do exame)*

14. O requisito e o gabarito.
15. O projeto no escritório vivo, do plano à promoção (pago, com o seu ok e o teto).

**O fechamento:** o "Como ficou" na ADR e neste plano, o diário, o `CLAUDE.md`, o README, o `make sessoes MARCO=M35` e o print do marco (a tela da ficha, feita pelo escritório).

## 11. Testes do marco

- **Unidade:** a fila com as dependências e as funções; o plano no schema, nos dois validadores; a segunda classe da constituição; o teto do projeto; a ação à distância.
- **Propriedade (`hypothesis`):**
  - para qualquer ordem de entregas, nenhum pedido é pego antes das dependências estarem aceitas;
  - o publicador nunca mescla numa base fora de `projeto/*`.
- **Ponta a ponta, sem modelo:** um projeto de três pedidos no testkit, com o dev-script e um publicador falso: o plano, a fila, a devolução pelo achado grave, a mesclagem no ramo, o teto que pausa e o PR final.
- **A fita:** o andar da decisão reproduzido no CI, como as do gerente.
- **Determinismo:** o demo do escritório produz o mesmo arquivo antes e depois da parte 1, menos os `snapshot.created`, como no M34.
- **A tela:** o gabarito do primeiro projeto, na homologação e no `make ui-e2e`.

## 12. Custo

| O quê | Quanto | Quando |
|---|---|---|
| as fitas novas do gerente (a rotina com o plano e o convocar) | menos de US$ 1 | a parte 4, com o seu ok |
| a prova de conformidade do Fable 5.2 | até US$ 5 | a parte 4, com o seu ok |
| o primeiro projeto | **teto proposto de US$ 25** | a parte 7, com o seu ok |

A conta do primeiro projeto, por cima:
- o plano e uns seis pedidos pelo Claude Code com o Opus 5.5, de US$ 1 a 3 cada;
- o revisor, uns 5 centavos por entrega;
- umas dez decisões do gerente, uns US$ 2,50.

O resto (as partes 1 a 3, 5 e 6) não chama modelo: o testkit, o dev-script e as fitas.

## 13. Decisões

1. **O projeto como entidade do mundo, no quadro.** *Recomendo:* o mundo é a verdade (o princípio 2), a tela e o telefone já leem o quadro, e o arquivo guarda a história do projeto como a dos pedidos. *Na alternativa, o projeto só no repositório* (uma pasta com o requisito e o plano): mais simples, mas o kernel não saberia a ordem nem o teto.
2. **O plano é um arquivo de dados entregue pelo planejador, no ramo do projeto, e os pedidos nascem dele quando aprovado.** *Recomendo:* o planejador trabalha com as mãos, no repositório, como hoje; o schema em `contracts/data` é o contrato, e o CI o confere. *Na alternativa, uma ferramenta da mente* (`escrever_plano`) direto no mundo: menos passos, mas o plano sairia de uma conversa, sem o repositório à vista e sem o revisor.
3. **Quem planeja é o Tiago,** com `planejar` ao lado de `programar`. *Recomendo:* é o Opus 5.5 pelo Claude Code, o par que mais entregou na v0.4. *Na alternativa, o Kenji ou a Lívia:* daria a medida de outra família no plano, mas o primeiro projeto já tem novidade de sobra.
4. **A aprovação do plano:** no N2, pelo proprietário na tela; no N3, pelo gerente, que leva o plano ao telefone. *Recomendo:* é a minha leitura do plano macro, que põe a aprovação do plano na coluna do telefone da alçada e o N3 com "o gerente dentro da alçada". Confirme se é isso. *Na alternativa, o gerente aprova sozinho no N3:* mais autonomia, mas contradiz a tabela da alçada.
5. **O `main` guardado em duas camadas:** o nosso código recusa a mesclagem fora de `projeto/*`, e uma regra do GitHub no `main` sem passagem para o App. *Recomendo:* o código é a garantia que temos certeza de ter; a regra é a segunda camada, se o plano gratuito do repositório a tiver (a documentação de hoje não confirma para um repositório pessoal). O ajuste é seu, nas configurações do GitHub. *Na alternativa, só o código:* uma camada, num lugar que o escritório não muda (a primeira classe da constituição).
6. **O aceite do pedido, a quarta trava, pelo andar da decisão do gerente, com o Fable 5.2,** depois da prova de conformidade. *Recomendo:* é a decisão 10 da ADR-0101, e o aceite pede julgamento (o pedido pela metade passa no CI). *Na alternativa, o aceite só pelas três travas automáticas:* mais barato, mas o pedido mal feito e bem testado entraria.
7. **A segunda classe da constituição conferida pelo publicador, com o plano aprovado; o CI confere só a primeira, e sempre com as regras do `main`.** *Recomendo:* o publicador conhece o pedido e o plano, e o CI não precisa saber de projeto. *Na alternativa, o CI lendo uma marca no PR:* duas fontes da mesma regra.
8. **O convocar pela ação à distância no kernel, e a regra de quando convocar sem modelo.** *Recomendo:* vale para qualquer cartucho, passa pela ficha como toda ação, e não abre o assunto do NATS a mais ninguém. *Na alternativa, a mente publicando o comando do cartucho, como o telefone:* menos mudança no kernel, mas a mente ganharia um assunto que hoje é só do telefone, e o comando pularia as permissões da ficha.
9. **O teto do projeto escolhido na abertura, com a pausa das sessões do projeto aos 100% e o aviso aos 80%.** *Recomendo:* é a regra 10 do plano macro, com os freios fora do modelo. *Na alternativa, um teto fixo por projeto no `office.yaml`:* mais simples, mas o primeiro projeto e o exame têm tamanhos muito diferentes.
10. **A homologação num computador próprio, pelo supervisor, um projeto por vez, na porta 8767.** *Recomendo:* é a decisão 9 da ADR-0101, e o supervisor já sabe subir, conferir e derrubar uma pilha. *Na alternativa, um serviço novo para a homologação:* separado do vivo, mas repetiria o que o supervisor já faz.
11. **O primeiro projeto é a tela da ficha, com o requisito escrito por você a partir do meu rascunho, o gabarito nosso e o teto de US$ 25.** *Recomendo:* o requisito é do proprietário no plano macro, e o rascunho poupa o seu tempo. *Na alternativa, o requisito todo seu:* fica mais perto do exame, onde o requisito é só seu.
12. **O registro numa ADR-0106.**

## 14. Riscos

| Risco | A resposta |
|---|---|
| **O escritório mescla algo ruim no ramo do projeto** | as quatro travas, o limite de duas devoluções, a homologação a cada integração e o PR final só com o seu clique |
| **O App escreve no `main`** | o publicador recusa no código, o teste de propriedade e a regra do GitHub, se o plano a tiver |
| **O plano sai grande demais ou em laço** | o teto do projeto, o detector de trava do M32 e o gerente que pausa (o M34); uma mudança de escopo pede outra aprovação |
| **A homologação roda código que ninguém leu** | o computador sem internet e sem chaves, numa porta só, em `127.0.0.1` |
| **O ramo do projeto fica para trás do `main`** | um projeto por vez; o PR final mostra o conflito, e o conserto é um pedido do plano |
| **O Fable 5.2 não passa na prova** | a decisão fica com o Opus 5.5, e o porquê vai para o plano macro |
| **O M35 fica grande demais** | o primeiro corte é o convocar (o projeto anda no expediente); o segundo é o N3 (o M35 fecha no N2, que é o mínimo da versão) |

## 15. O que fica para depois

- vários projetos ao mesmo tempo e a homologação de cada um;
- a reunião que abre o projeto (M37);
- o FOS 9000 consultado pelo planejador (M36);
- a promoção pelo telefone e a mesclagem sem o humano no `main` (o N4, fora da v0.5);
- o subprojeto paralelo, os textos da tela por língua (M36 e M37).

## Como ficou: as partes 1 a 6

Em 19/dez. As escolhas que o plano não tinha estão nos três adendos da ADR-0106.

| Passo | O que ficou |
|---|---|
| 1 a 3 | o projeto e o plano no quadro, a fila por função e dependência, a janela "Projeto", o Tiago com `planejar` |
| 4 | o ramo `projeto/<projeto>`, com o `requisito.md`; o PR de cada entrega nele, sobre a ponta de agora |
| 5 | o CI com as regras sempre do `origin/main` |
| 6 | o veredito no mundo, preso ao commit, e a volta sozinha até duas vezes |
| 7 | a constituição em duas classes, com os caminhos que o plano aprovado deu |
| 8 | a mesclagem só em `projeto/*`, e o PR final para o `main`, com o relatório; a regra do GitHub já existia |
| 9 | o andar da decisão com o Fable 5.2 (a prova: oito de oito, US$ 0,80 em duas rodadas), a pergunta ao proprietário com os botões do kernel e o dividir |
| 10 | a ação à distância no kernel e o convocar pela regra, sem modelo |
| 11 | o teto por projeto: o aviso aos 80%, o projeto pausado aos 100%, o gasto na janela, e o teto novo na tela do operador ou pelo `/teto` |
| 12 | o Chromium na receita do computador, na versão que o Playwright da trava pede |
| 13 | a homologação no supervisor: cada ponta num contêiner novo, os testes da tela, o mundo de demonstração em `127.0.0.1:8767` e a foto no telefone; a que falha abre um pedido de conserto, e não devolve o último (o plano dizia devolver, mas ele já está aceito e mesclado) |
| 14 | o rascunho do requisito, em [m35-requisito-da-ficha.md](m35-requisito-da-ficha.md), à espera da correção do proprietário; o gabarito, fora do git, que a homologação roda quando todos os pedidos estão dentro |
| a mais | a rodada de ajustes: o proprietário testa, pede mudanças e aprova um plano novo, no mesmo projeto |

*Em 19/dez faltavam o passo 15, o primeiro projeto no escritório vivo, e o fechamento.*

## Como ficou: os dois projetos (rascunho do fechamento, 26/dez)

O passo 15 virou dois projetos no escritório vivo, os dois com o PR final mesclado pelo proprietário: [a tela da ficha](../arena/m39-o-ensaio.md), em 24 e 25/dez, e [os ajustes dela](../arena/m39-o-exame.md), em 26/dez. O "pronto quando" do começo:

- **do requisito ao ramo homologado, e a promoção com um clique:** os PRs #25 e #33;
- **nenhuma entrega pediu a mesclagem do proprietário:** o App mesclou no ramo em todas; no ensaio, o achado grave voltou sozinho;
- **o escritório não mescla no `main`:** o publicador recusa, e a regra do GitHub também;
- **a segunda classe da constituição:** nenhum dos dois projetos precisou dela. Só os testes a provam;
- **o gerente de dois andares:** decidiu os planos e as entregas dos dois, e levou o plano ao telefone;
- **o gerente convoca um dev fora do expediente:** só os testes provam. Nos dois projetos, quem chamou foi o proprietário ou o `/abrir`;
- **o teto do projeto:** no ensaio, os avisos chegaram ao telefone; nenhum projeto chegou aos 100%;
- **o nível:** o N1 no ensaio e o **N3** no exame. O mínimo era o N2.

**O que mudou no caminho:** a devolução do gerente volta a quem fez, e o dev convocado termina o pedido antes de ir embora (ADR-0113); o CI vermelho volta sozinho (ADR-0112); o projeto pequeno vai sem os desenhos (ADR-0114); e, desde o exame, o gerente fica na sala, ou volta, enquanto um projeto espera a decisão dele.

**Falta:** o fechamento, com o código da tag.

## Fontes

- O plano macro da v0.5 (§1, §6, §7 e §10) e as ADRs 0083 (só o humano mescla), 0096 (o computador do dev), 0101 (decisões 7 a 10 e 12), 0103 (o teto e o detector) e 0105 (a ficha, e o convocar que veio para cá).
- O levantamento do código de 16/dez (o agente de leitura), resumido na seção "O que o levantamento mostrou".
- [Os preços da Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), lidos em 16/dez: o Fable 5.2 a US$ 8 e 40 por milhão de tokens, o Opus 5.5 a 4 e 20, o Sonnet 5.5 a 2 e 10; o cache lido a 0,20, 0,20 e 0,10.
- [Mesclar um PR pela API](https://docs.github.com/en/rest/pulls/pulls?apiVersion=2022-11-28) (GitHub, lida em 18/dez): o corpo leva o `sha` que o topo do PR tem de ter e o `merge_method`; 200 devolve o `sha` da mesclagem, 405 é o que não pode ser mesclado, e 409, o `sha` que não confere.
- [As regras disponíveis num conjunto de regras](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets) (GitHub, lidas em 16/dez): restringir as atualizações, exigir o PR e o CI, bloquear o push forçado; a lista de quem passa por cima pode ter papéis, times ou Apps.
- [Sobre os conjuntos de regras](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) e [sobre os ramos protegidos](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches) (GitHub, lidas em 16/dez): os ramos podem ser escolhidos por padrão (`fnmatch`); a página fala dos planos Team e Enterprise e das organizações, e não confirma o plano gratuito de um repositório pessoal.
