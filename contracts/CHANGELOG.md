# Changelog dos contratos

Toda mudança em `contracts/` entra aqui (contratos §9). Dentro de uma versão maior, só entram campos opcionais novos; mudança incompatível vira um tipo novo (`.v2`). A checagem `make compat` confere isso a cada commit.

## Depois da v0.4.0

### A tela 6

- O `realtime/welcome.v1` ganha `login_required`, opcional: se o gateway pede o login. Sem ele, a tela recebia o proprietário local e não sabia que não há sessão para encerrar; agora ela só mostra quem entrou, e o "Sair", quando há login.

### O pedido fica com quem faz (ADR-0113)

- A descrição do `assignee` do `office.ticket.returned.v2` muda: sem o campo, o pedido volta a quem fez. O formato não muda.

### Os consertos antes do exame (ADR-0112)

- O `why` do `cmd.office.delivery.send_back.v1` e do `office.ticket.escalated.v1`, e o `via` do `office.ticket.returned.v2`, ganham `ci` na descrição: o CI do PR falhou. O formato não muda. O `office.ticket.pr_updated.v1` com um topo novo passa a trazer `ci: pending`.
- O `llm.call.failed.v1` ganha `credit`, opcional: a conta do laboratório ficou sem crédito, ou bateu num teto de gasto dela. O `error` continua um dos de sempre.
- O `about` do `office.hand.raised.v1` e do `hand.phoned.v1` ganha `credito` na descrição, e o `limit` do `office.limit.reached.v1`, `sem_credito`. O formato não muda.
- O `repair_ticket` do `office.project.homologation_failed.v1` pode ser um conserto que já estava no quadro, quando a mesma ponta foi julgada de novo. O formato não muda.

### A equipagem (ADR-0110)

- O `data.ficha.v1` ganha, nas mãos, `effort` e `plan`, opcionais: o esforço do perfil de executar e o perfil de planejar (o modelo e o esforço).
- O `office.session.opened.v1` e o `closed.v1` ganham `effort` e `profile`, opcionais: o esforço e o perfil da sessão.
- O `office.ticket.created.v1` e o `returned.v2` ganham `profile`, opcional: o perfil do pedido, da prancheta ou da volta que passa da conta.
- Novos: o comando `cmd.office.project.design.v1`, do publicador, com o desenho de um dev lido da entrega, e o fato `office.project.designed.v1`, com o texto, que o FOS propõe na Revisão. O `office.limit.reached.v1` ganha o `desenho_tempo` na descrição.

### O exame (ADR-0109)

- O `realtime/welcome.v1` ganha `screen`, opcional: a moldura e o painel que o cartucho do mundo pede.
- O `office.ticket.created.v1` ganha `product` e `parameters`, opcionais: um pedido de catálogo, com os parâmetros do produto.
- O `data.plano.v1` ganha `homologation`, opcional: o mundo que a homologação sobe e o grupo de testes da tela do projeto.

### A reunião e a meta (ADR-0108)

- **O pedido de um projeto em texto livre,** `campsverso.office.project.requested.v1`: o nome, o texto, o modelo, quem vai à abertura e o teto até os limites. O `office.project.opened.v1` continua saindo só quando há teto e plano, e ganha `model` e `specification`, opcionais.
- **A reunião,** cinco eventos do kernel: `campsverso.office.meeting.called.v1`, `started.v1`, `said.v1`, `passed.v1` e `closed.v1`. A fala de uma reunião não é o `avatar.spoke.v1`: fora da vez, nenhuma mente responde.
- **As perguntas da abertura:** `campsverso.office.question.raised.v1` e `answered.v1`, e o comando `campsverso.cmd.office.question.answer.v1`, do telefone.
- **A especificação,** `campsverso.data.especificacao.v1` (`data/especificacao.v1`): o objetivo, as histórias com os critérios, o que fica de fora e o que ficou em aberto. Sai no `campsverso.office.project.specified.v1`, com a previsão do kernel.
- O `data.plano.v1` ganha `phase` e `stories` em cada pedido, e o `office.ticket.created.v1`, os mesmos dois, todos opcionais.
- O `llm.call.completed.v1` ganha `project_id`, opcional: a chamada feita em nome de um projeto, sem um pedido.
- O `cognition.instructions.published.v1` não muda de formato: a mente publica mais uma parte, `reuniao`, com o que diz ao modelo nas reuniões e na especificação.

### O FOS 9000 (ADR-0107)

- **Um domínio e um produtor novos,** `knowledge`: o acervo da organização, que não é do mundo nem do kernel.
- **O pedido e a resposta do acervo,** `campsverso.live.knowledge.ask.v1` e `campsverso.live.knowledge.reply.v1` (em `live/`, sem stream): as fichas (documento, registro, regra da casa ou memória de um dev), a busca, a revisão, o registro, as perguntas e as regras que valem hoje (`rules`, que as mentes leem de manhã). O gateway pede em `live.knowledge.ask`, com os direitos do papel da pessoa; a mente de um dev, em `live.knowledge.dev.<avatar>`, com os direitos fixos do dev.
- **O sinal de vida do FOS,** `campsverso.live.knowledge.v1`: o estado da máquina e quantas coisas esperam a revisão.
- O `realtime/welcome.v1` ganha `fos` no estado, opcional (o estado da máquina e, para quem revisa, quantas coisas esperam), e `fos` em `person`, opcional: o que a pessoa pode no acervo.
- **`campsverso.knowledge.asked.v1`** (novo, `observer`): quem perguntou, quantas fontes e o custo, sem o texto da pergunta.

### O projeto (ADR-0106)

- **O plano de um projeto,** `campsverso.data.plano.v1` (`data/plano.v1`): os pedidos em ordem, cada um com o nome no plano, o título, a descrição, o aceite, o tamanho, a função de quem pega, as dependências (só os itens anteriores) e os caminhos da segunda classe da constituição que ele pode tocar (`clearance`). Quem planeja entrega o arquivo em `docs/projetos/<projeto>/plano.yaml`.
- **Os eventos novos do projeto,** do kernel: `campsverso.office.project.opened.v1` (o requisito, o teto em dólares, se anda fora do expediente e o número do pedido do plano), `campsverso.office.project.plan_proposed.v1` (o plano chegou e espera a aprovação), `campsverso.office.project.planned.v1` (aprovado pela tela ou pelo telefone, com os números dos pedidos que nasceram) e `campsverso.office.project.archived.v1`.
- **O comando novo `campsverso.cmd.office.project.plan.v1`,** do publicador: o plano lido da entrega do pedido do plano. O plano que não confere (a dependência para a frente, a função que ninguém da equipe tem) volta a quem planeja, com o motivo (`via: plano`). A recusa do comando (o pedido que não é o plano ou não foi entregue) sai no `world.command.rejected.v1`, com o motivo novo `not_plan`.
- O `office.ticket.created.v1` ganha quatro campos opcionais: `project`, `function`, `depends` (os números) e `clearance`. O pedido solto continua igual.
- **A integração no ramo do projeto:** quatro comandos novos e oito eventos.
  - `campsverso.cmd.office.pull_request.review.v1`, do publicador: o veredito do revisor, preso ao commit que ele leu, com o número de achados graves. O kernel publica `campsverso.office.ticket.pr_reviewed.v1`; um achado grave devolve a entrega ao dev sozinho.
  - `campsverso.cmd.office.delivery.send_back.v1`, do publicador: a entrega que não integra (`why`: `conflito`, `constituicao` ou `plano`).
  - `campsverso.office.ticket.approved.v1`: o aceite de um pedido de projeto com o PR aberto, preso ao topo do ramo. `campsverso.office.ticket.escalated.v1`: a entrega já voltou sozinha o máximo de vezes, e espera o gerente.
  - `campsverso.office.project.integrated.v1`: a entrega entrou no ramo do projeto, com a ponta nova.
  - `campsverso.cmd.office.project.homologate.v1`, do operador, e `campsverso.office.project.homologated.v1`: a ponta do ramo passou na homologação; `complete` diz se todos os pedidos estão aceitos.
  - `campsverso.cmd.office.homologation.fail.v1`, do operador, e `campsverso.office.project.homologation_failed.v1`: a ponta do ramo falhou na homologação, com o passo e o que ele disse. `repair_ticket` é o pedido de conserto que nasceu; sem ele, o projeto espera o proprietário.
  - `campsverso.cmd.office.project.report.v1`, do publicador, com `campsverso.office.project.pr_opened.v1`, `pr_closed.v1` e `promoted.v1`: o PR final, do ramo do projeto para o `main`, que só o proprietário mescla.
- O `office.ticket.returned.v2` ganha `via`, opcional: por onde a entrega voltou sozinha (`revisor`, `conflito`, `constituicao` ou `plano`). O `cmd.office.pull_request.report.v1` ganha `merge_commit`, opcional: a ponta nova do ramo do projeto.
- **O teto por projeto, na guarda:**
  - `campsverso.ops.budget.exceeded.v3` e `campsverso.ops.budget.threshold_reached.v3`: o escopo novo `project`, com o `project_id`. Um valor novo no `scope` é mudança incompatível, e por isso a v3; a guarda só publica a v3, e quem lê o arquivo aceita as três.
  - O `live/budget.v1` e a guarda no `realtime/welcome.v1` ganham `projects`, opcional: o gasto e o teto de cada projeto aberto. O aviso de gasto no `welcome` ganha `project_id`.
  - O `cmd.ops.budget.set.v1` e o `ops.budget.limits_changed.v1` ganham `projects`, opcional: o teto novo de cada projeto.
- **O custo do revisor:** o `llm.call.completed.v1` e o `llm.call.failed.v1` passam a ter também o publicador (`codehost`) como produtor.
- **A rodada de ajustes:** `campsverso.office.project.adjusted.v1` (novo): o proprietário testou o projeto e pediu mudanças; o projeto volta a "planejando" com um pedido de plano novo, e `round` diz a rodada.
- **O teto pelo telefone:** o `cmd.ops.budget.set.v1` vem também da central da linha (o `/teto`), só com `projects`; nenhum campo muda.
- **O andar da decisão:** o `data.ficha.v1` ganha `mind.decision`, opcional: o modelo e o esforço com que o gerente decide os assuntos de um projeto.
- **A alçada do gerente:** `campsverso.office.ticket.split.v1` (novo): o pedido que já voltou sozinho o máximo de vezes foi dividido em dois ou três, em fila. O `office.ticket.returned.v2` ganha `assignee`, opcional: o dev para quem o pedido de um projeto volta. O `office.hand.raised.v1` e o `office.hand.phoned.v1` ganham `about`, opcional (`plano`, `entrega` ou `travado`): a pergunta do gerente ao proprietário. O `action.rejected.v1` ganha os motivos `already_asked` e `not_reviewed`.
- O `action.rejected.v1` ganha os motivos `pr_pending`, `plan_ticket`, `grave_finding` e `already_accepted`, do aceite de um pedido de projeto.
- O `action.rejected.v1` ganha o motivo `not_ready` (o pedido de outra função, o que espera outro ser aceito, o de um projeto parado) e o `no_plan` (aprovar antes de o plano chegar); o campo já era um token.
- **A ação à distância:** o `avatar.decision_requested.v1` pode vir para um avatar fora do mundo, com a porta dele em `position` e o motivo `woke_up`; nenhum campo muda. O `action.rejected.v1` ganha o motivo `not_needed` (a convocação, por quem não é humano, de um dev que nenhum projeto chama).

### A ficha (ADR-0105)

- **Uma pasta nova, `contracts/data/`:** dados sem envelope, lidos de arquivo e não de um canal, validados como as mensagens (o `type` com o nome do schema). Os dois validadores e o gerador a conhecem.
- **A ficha de cada pessoa,** `campsverso.data.ficha.v1` (`data/ficha.v1`): o id, o nome, o artigo, o papel no gênero, a ordem nas listas da tela, o cartão, a mente e as mãos padrão e o acordo de convocação. Um arquivo por pessoa, em `cartridges/<cenário>/fichas/<id>.yaml`. O modelo gerado (`DataFichaV1`) é o leitor; a conferência estrita, com o schema, é dos adaptadores ao ler o mundo.
- **A alçada** (`authority`, na ficha): o que a pessoa decide sozinha, o que leva ao proprietário pelo telefone e o que nunca faz, em frases, para as instruções da mente; o kernel faz valer a parte que é ação, pelas permissões do `llm`.
- **Os papéis na equipe** (`functions`, na ficha): nomes do catálogo das funções do gênero, cujo texto entra nas instruções da sessão.
- **Os limites** (`limits`, na ficha): os tetos da sessão das mãos (`session`), as cotas da mão (`hands`) e os freios do pedido (`tickets`); o que a ficha não diz é o padrão do gênero.
- **As permissões** (`permissions`, na ficha): o que cada tipo de controlador (`human`, `llm`, `script`) pode propor no corpo da pessoa, com `papel` para as ações do papel dela na tabela do gênero. O kernel recusa o resto com o motivo novo `not_permitted` no `action.rejected.v1` (o `reason` já era um token). A recusa por papel do escritório (`not_allowed`, "só o gerente faz…") saiu do cartucho: é a mesma regra, agora no kernel.
- **`campsverso.cognition.instructions.published.v1`** (novo, `observer`, do controlador): as instruções que a mente dá ao modelo, como ela as montou, em partes, com o sha256; a mente publica ao subir, e o gateway mostra a última na ficha.
- **`campsverso.live.memories.ask.v1` e `campsverso.live.memories.v1`** (novos, em `live/`): a pergunta do gateway à mente pelas memórias de um dia, e a resposta, pela pergunta e resposta do NATS em `live.mind.memories.<avatar>`; só o gateway pergunta.

### As pessoas e as portas (ADR-0104)

- O `realtime/welcome.v1` ganha `person`, opcional: quem está na tela pela sessão (o login, o nome, o papel e se ele toma um assento ocupado). Sem o login, o proprietário local. A visão continua `player` ou `operator`: a do convidado é a do jogador recortada no servidor, e a tela a reconhece pelo papel.
- O `realtime/welcome.v1` ganha `people`, opcional: o nome de cada pessoa pelo login, para a tela dizer com quem está o avatar.
- **Os assentos:** o `cmd.avatar.possess.v1` e o `cmd.avatar.release.v1` ganham `take`, opcional. Um avatar com um controlador humano não passa a outro humano, nem é solto por outro humano, sem ele: o kernel recusa com o motivo novo `seat_taken` (o `reason` do `world.command.rejected.v1` já era um token). O gateway só o põe para o proprietário.

### O escritório que não para (ADR-0103)

- **A sessão como fato do mundo** (o plano do M32, §1): os eventos novos `campsverso.office.session.opened.v1` e `campsverso.office.session.closed.v1`, do kernel. A abertura leva o número da sessão no pedido, as mãos e o modelo; o fechamento, o jeito de terminar (`pronto`, `mao`, `pausa`, `interrupcao` ou `falha`), a nota de passagem (o que fiz, o que falta, o próximo passo e o que tentei, ou a nota mecânica da mente), o hash do diff, os testes que passavam, se a sessão mudou algo e o freio que impede a próxima (`blocked`). O `workshop.session_finished.v1` continua como a medida das mãos.
- O `office.limit.reached.v1` ganha os nomes `sessoes_por_pedido` e `sessao_sem_mudanca`, e o desfecho `parou`; só mudou o texto, porque o campo já era um token.
- **A trava e a reflexão** (o plano do M32, §2): os eventos novos `campsverso.office.ticket.stuck.v1` (o detector do kernel disparou no fechamento de uma sessão, com o sinal: `sem_mudanca`, `mesmo_erro` ou `falha`), `campsverso.office.reflection.chosen.v1` (a saída que o dev escolheu: `outro_jeito`, `perguntar`, `estacionar` ou `devolver`), `campsverso.office.ticket.parked.v1` (o pedido no estado novo `travado`, com o motivo) e `campsverso.office.ticket.released.v1` (o gerente o soltou para "a fazer").
- **A pausa do gerente:** o evento `campsverso.office.session.pause_requested.v1` (o botão "Pausar a sessão" na ficha, ou o telefone) e o comando `campsverso.cmd.office.session.pause.v1`, que a central manda no `/pausar <nome>`.
- O `office.limit.reached.v1` ganha os nomes `reflexoes_por_pedido` e `outro_jeito_por_pedido`, e o desfecho `estacionou`; de novo, só o texto.
- **O teto que pausa** (o plano do M32, §5): o `live/budget.v1` ganha `near`, opcional, os tetos em 80% ou mais sem estourar, com os mesmos nomes do `exceeded`; o telefone avisa por ele antes do teto. O `office.limit.reached.v1` ganha o nome `teto_do_pedido` (o dev estacionou o pedido no teto de gasto); só o texto. O pedido estacionado no teto sai no `ticket.parked.v1` com o `why` `estacionar` e o motivo no texto, para não mudar o enum.
- O `realtime/welcome.v1` ganha `idle_release_seconds`, opcional (de 60 a 86.400): quanto tempo a tela espera sem mouse, teclado ou toque, com o avatar assumido, antes de soltá-lo. A tela bloqueada com a aba aberta segurava o gerente, e a mente dele não telefonava. Só vai no escritório.

### A base (ADR-0102)

- O `campsverso.llm.call.failed.v1` ganha `ticket_id`, opcional, como o `llm.call.completed.v1` já tinha: a porta medida manda o pedido nos dois, e uma chamada da oficina que falhava derrubava a sessão com o evento recusado, em vez de virar uma falha limpa. Apareceu na janela do M31, com a fita do escritório fora de passo.

### A robustez (ADR-0100)

- **Os alertas do escritório vivo** (ADR-0100, decisões 2 e 3): a mensagem nova `campsverso.realtime.alerts.v1`, do gateway para as telas, com a lista inteira dos alertas de agora (até 32). Cada alerta (`realtime_alert`, em `common/defs.v1`) tem uma chave (`falta:docker`, `servico:phone`) e o texto (até 300 caracteres). Ao contrário do aviso (`realtime/notice.v1`), que vale um instante, o alerta é um estado: fica na faixa até sair, e a lista vazia apaga a faixa. Quem manda é o supervisor, pelo `POST /alerta` do gateway, com as mesmas guardas do `/aviso`.
- O `realtime/welcome.v1` ganha `alerts`, opcional, com a mesma lista: a tela que abre ou reconecta vê o que falta. Só vai quando há algum.
- O plano pedia um `realtime/notice.v2` com o tipo `alerta`. Ficou a mensagem nova: um valor novo no enum do `kind` é mudança incompatível, o `welcome.v1` aponta para o `notice.v1`, e o alerta não é um aviso de um instante.

## v0.4.0: 2026-12-06

O escritório que constrói a si mesmo: o gênero `office` em tempo real, a mente do dev e a oficina, o PR e o supervisor, as mãos do dev, o computador do dev e o telefone. São 38 eventos novos (102 no total) e 10 comandos novos (19), e as mensagens da tela e do sinal de vida passaram de 5 para 8. As mudanças incompatíveis viraram cinco tipos `.v2` (`world.session.started`, `workshop.step`, `office.ticket.returned`, `ops.budget.exceeded` e `ops.budget.threshold_reached`), e o resto são campos opcionais (`make compat`). As seções abaixo são as de cada marco.

### M29 (ADR-0098)

- **A mão levantada** (ADR-0098, decisão 6; o plano do M29, §2): três tipos novos do domínio `office`, produtor `kernel`, visibilidade `world`, todos com a mão (`hand_id`, `mao-NNN`), o número dela, o dev, o pedido e o número do pedido:
  - `campsverso.office.hand.raised.v1`: o dev levantou a mão no pedido que está fazendo, com a pergunta (até 1.000 caracteres) e, opcionais, de duas a quatro opções curtas (até 60 caracteres, que viram os botões) e o que ele fará se ninguém responder (`fallback`, até 1.000);
  - `campsverso.office.hand.answered.v1`: a mão foi respondida, por quem (o gerente), por onde (`channel`: `screen` ou `phone`, o telefone do passo 2), a resposta e, quando foi um botão, a opção, contada de 1;
  - `campsverso.office.hand.expired.v1`: a mão venceu sem resposta, depois do tempo do dev na sala; o `outcome` diz se ele segue pelo que escreveu (`fallback`) ou larga o pedido (`dropped`).
  
  O plano pedia `observer`; ficou `world`, como os fatos do pedido, porque a resposta precisa chegar ao dev pela percepção (o adendo de 5/dez da ADR-0098).
- **A resposta pelo telefone** (o plano do M29, §3): o comando novo `campsverso.cmd.office.hand.answer.v1`, do domínio `office`, visibilidade `observer`, produtor novo `phone` (a central da linha, `services/phone`). Leva a mão (`hand_id`) e a opção do botão tocado (de 1 a 4), o texto que o usuário escreveu citando a pergunta (até 1.000 caracteres), ou os dois. O kernel confere como a resposta da tela (a mão aberta, a opção dentro das dela, o texto no limite) e publica o `office.hand.answered.v1` com o `channel` `phone` e o gerente como quem respondeu; a recusa sai no `world.command.rejected`. O comando fica no diário, e o replay o refaz sem perguntar ao telefone.
- **O gerente liga** (o passo 4 do M29): o tipo novo `campsverso.office.hand.phoned.v1`, do domínio `office`, produtor `kernel`, visibilidade `world`. O gerente levou uma mão aberta ao telefone, uma vez por mão: leva a mão, o número, o dev, o pedido e o número dele, quem ligou (`by`), a pergunta e, opcionais, as opções e o `fallback`, para a central da linha mandar ao celular sem ler mais nada do mundo. Quem liga é o telefonista, o gerente que ninguém assumiu; a central só manda a mão ligada por um avatar de `phone.callers` e deixa de mandar a mão só por ter sido levantada.
- **O freio das mentes** (o passo 5 do M29): o comando novo `campsverso.cmd.ops.minds.switch.v1`, do domínio `ops`, produtor `phone`, e o fato novo `campsverso.ops.minds.switched.v1`, produtor `budget`, os dois de visibilidade `observer`. O `/parar` do telefone manda `on: false`, e o `/religar`, `on: true`, com o motivo. Quem consome é a guarda de orçamento, e não o kernel (que deixa de lado os comandos `ops`): ela guarda o freio no livro-caixa e publica o fato quando ele muda. O sinal de vida dela (`live/budget.v1`) e a guarda na tela (`realtime/welcome.v1`, `state.costs.guard`) ganham `stopped`, opcional: com ele, a mente do escritório desliga como no teto do dia, e a rotina conduz o dev.
- **A visita pelo telefone** (o passo 5 do M29): dois comandos novos do domínio `office`, produtor `phone`, visibilidade `observer`, e dois fatos novos, produtor `kernel`, visibilidade `world`.
  - `campsverso.cmd.office.visit.open.v1`, o `/abrir`: fora do expediente, o gerente vai para a sala e chama os devs pela convocação (a parte 5 do M25), todos os que podem vir agora ou só os da lista (`devs`, opcional). O kernel confere o expediente, a janela da convocação, uma abertura de cada vez e o máximo do dia; a recusa sai no `world.command.rejected`.
  - `campsverso.office.visit.opened.v1`: a visita abriu, com o gerente (`by`), os devs chamados e qual abertura do dia é (`opening`). Cada dev ganha o `office.staff.summoned.v1` dele, de origem `gerente`, porque o v1 só conhece `entrada` e `gerente`.
  - `campsverso.cmd.office.visit.close.v1`, o `/fechar`, sem campos: os devs que a visita chamou vão embora, dispensados pelo gerente.
  - `campsverso.office.visit.closed.v1`: a visita acabou, com o gerente e o motivo (`reason`): `fechado` (o `/fechar`), `dispensado` (na tela), `teto`, `janela` ou `expediente`, os mesmos do `office.staff.dismissed.v1`.
- **O recado pelo telefone** (o passo 5 do M29): o comando novo `campsverso.cmd.office.phone.note.v1`, produtor `phone`, com o texto (até 1.000 caracteres), e o fato novo `campsverso.office.phone.noted.v1`, produtor `kernel`, com o gerente (`by`) e o texto. Os dois de visibilidade `observer`: o recado fica na conversa e na fila da tela, e nenhuma mente o lê.

- **O registro das travas** (o passo 6 do M29; ADR-0098, decisão 7): três tipos novos do domínio `office`, visibilidade `observer`, sem o texto de ninguém.
  - `campsverso.office.limit.reached.v1`: uma trava disparou, com qual (`limit`), quem (`who`), o que aconteceu depois (`outcome`) e, opcionais, o limite (`threshold`), o valor que o atingiu (`value`), do que se tratava (`about`, um id) e o motivo (`detail`). É o primeiro tipo com mais de um produtor: o `x-producer` passa a aceitar uma lista de papéis, sem repetir (`["kernel", "phone", "controller"]`), e os registros gerados o escrevem como `kernel|phone|controller`. O kernel o publica junto da recusa de uma trava dele, a central do telefone pelas da linha, e a mente do dev pelo fusível de respostas.
  - `campsverso.office.phone.sent.v1`, produtor `phone`: a central mandou uma mensagem ao celular, com o tipo (`hand`, `reply` ou `alarm`), a chave no livro da linha, a mão, em que tentativa e a conta do dia.
  - `campsverso.office.phone.received.v1`, produtor `phone`: a central recebeu uma mensagem da conversa pareada, com o tipo (`command`, `button`, `answer`, `note` ou `other`), o comando, a mão respondida e as horas do `/quieto`.
- **Ligar o telefone pela tela** (o passo 7 do M29): o código de pareamento sai do arquivo `pareamento.txt` e vai para a tela do operador.
  - `campsverso.cmd.ops.phone.pair.v1`, comando novo do domínio `ops`, produtor `operator`, visibilidade `observer`: o "Ligar o telefone" pede um código à central, só com o motivo. Quem consome é a central, e não o kernel; um pedido de mais de um minuto, ou com o telefone já pareado, não faz nada.
  - `campsverso.live.phone.v1`, mensagem nova sem envelope, produtor `phone`: o sinal de vida da central em `campsverso.<mundo>.live.phone`, que nenhum stream guarda, com `paired` e, enquanto vale, o código (8 letras e números, sem 0, O, 1 e I) e `expires_at`.
  - A tela (`realtime/welcome.v1`) ganha `state.phone`, opcional e só na visão do operador: `alive`, `paired` e, com a central viva, o código e até quando ele vale.
- **Quem respondeu pelo gerente** (o passo 8 do M29): o `campsverso.office.hand.answered.v1` ganha `controller`, opcional, o `controller_ref` de quem respondeu na tela: o humano que assumiu o gerente ou a mente dele (`llm`), que responde sozinha o que o pedido ou o quadro dizem. A tela e a central contam as respostas da mente por ele.
- **O resumo do dia** (a criação do M29, depois da mesclagem do PR #13): o `campsverso.office.phone.received.v1` não muda de formato, só de descrição. O `command` pode ser também `resumo`, o comando que pede o resumo de hoje até agora; o das 18:00 sai como um `office.phone.sent.v1` de tipo `reply`, com a chave `resumo:<dia>`.
- **O andar na troca de escala** (o adendo de 5/dez da ADR-0079): o `campsverso.world.entity.moved.v1` não muda de formato, só de descrição. Num mundo com passo de tela, a troca de escala manda de novo o andar em curso, com a mesma ação: o resto do caminho, a partir do tile em que o avatar estava entrando, no passo novo, com a saída e a chegada novas. Vale o último trajeto de cada ação.

### M28 (ADR-0096)

- **O computador do dev** (ADR-0096, decisão 13): o tipo novo `campsverso.workshop.computer.changed.v1`, do domínio `workshop`, visibilidade `observer`, produtor `controller`. O computador do dev mudou de estado: `desligado`, `ligado` (sem ninguém) ou `trabalhando`, com o que roda nele, opcional (as mãos da sessão, como `claude_code`, ou o robô, `robo-<nome>`), e o pedido, opcional. Leva também o nome estável do computador (o do contêiner). A tela mostra o computador da mesa com o estado.
- **O computador na tela** (decisão 13): a sessão da tela (`realtime/welcome.v1`, `state.workshop`) ganha `computers`, opcional: por dev, o nome do computador, o estado, o tick da mudança e, opcionais, o que roda nele e o pedido.

### M27 (ADR-0093)

- **Arquivar o pedido** (a emenda da ADR-0093 de 28/nov, o plano `m27-arquivar-o-pedido.md`): o tipo novo `campsverso.office.ticket.archived.v1`, do domínio `office`, visibilidade `world`, produtor `kernel`. O gerente arquiva um pedido "a fazer" ou "entregue": ele sai do quadro vivo sem voltar a nenhum dev. Leva o pedido, o número, quem arquivou e, opcionais, o motivo (até 1.000 caracteres, como a devolução) e o PR aberto, que o publicador fecha com um comentário. É a saída da entrega que perdeu num "Para todos".
- **A rede fechada das mãos** (ADR-0095, decisão 3): o `llm.call.completed.v1` ganha o campo opcional `provider_tools`, um objeto do nome à contagem: as ferramentas do provedor que a resposta declarou ter usado (as pesquisas na web, as páginas lidas, o código rodado no laboratório), só as acima de zero. Sem preço por enquanto. Numa chamada das mãos, com nenhuma permitida, o campo quer dizer que a alfândega da porta falhou, e a sessão para.
- **O "Para quem" e o "Para todos"** (decisão 8): o `office.ticket.created.v1` ganha dois campos opcionais. O `assignee` é o dev a quem o pedido é dado; um dev só pega o que é dele ou o que não é de ninguém. O `group` liga as fichas de um "Para todos": o gerente escreve uma vez, e o kernel cria uma ficha por dev, com o mesmo texto, o `assignee` de cada um e o mesmo grupo. O `harness` passa a ser um harness do catálogo dos sistemas do cartucho (decisão 18), como `codex`, e vem com o `model` como um par que o kernel confere.
- **A devolução troca quem programa** (decisão 12): o `office.ticket.returned.v2` ganha `harness` e `model`, opcionais: o sistema da volta, escolhido pelo gerente ao devolver. Sem eles, o mesmo de antes.
- **O texto do modelo entre os passos** (decisão 12): o `workshop.step.v2` ganha `note`, opcional, até 200 caracteres: o que o modelo escreveu antes do passo, que a tela do dev mostra como um comentário do shell. A sessão da tela (`realtime/welcome.v1`, `state.workshop.sessions.*.steps`) ganha o mesmo `note`, opcional.

### As telas do Claude Design (ADR-0092)

- **A devolução maior** (ADR-0092, decisão 6): o tipo novo `campsverso.office.ticket.returned.v2`, igual ao v1 com o comentário até 1.000 caracteres (era 280), o mesmo da descrição do pedido. A ficha aberta ganha um campo do tamanho do pedido, com o contador, e nunca corta escondido. O kernel passa a publicar só o v2, nas duas portas da devolução (o gerente no quadro e o PR fechado sem mesclar); o v1 fica para os dias antigos, e a linha do tempo e a memória do dev leem os dois.

### M26

- **A porta das mãos** (ADR-0089): o `llm.call.completed.v1` ganha o campo opcional `harness`, um token: quem chamou o modelo quando não foi a nossa porta de modelo, como o Claude Code (`claude_code`), que chama pela porta das mãos. Sem o campo, a chamada foi nossa.
- **O pedido escolhe as mãos** (ADR-0089, a parte 3): o `office.ticket.created.v1` ganha os campos opcionais `harness` (um token: `api`, o nosso harness, ou `claude_code`) e `model`, escolhidos na prancheta; sem eles, vale o padrão do mundo.
- **Os passos das mãos** (ADR-0089): o tipo novo `campsverso.workshop.step.v2`, do domínio `workshop` (visibilidade `observer`, produtor `controller`): o passo com a ferramenta pelo nome que o harness usa (`Read`, `Bash`), as mãos (`harness`, obrigatório) e o modelo (opcional). O v1, que só conhecia as oito ferramentas do nosso harness, fica para os dias antigos, e a tela lê os dois. A sessão da tela (`realtime/welcome.v1`, `state.workshop.steps`) ganha `harness` e `model`, opcionais.
- **O fim da sessão** (ADR-0089): o tipo novo `campsverso.workshop.session_finished.v1`, do mesmo domínio: o pedido, as mãos, o modelo, se chegou ao fim normal, o motivo, as voltas, os passos, o custo (opcional) e o tempo de relógio. É a fonte da comparação das mãos.
- **Acompanhar o dev** (ADR-0089): a sessão da tela (`realtime/welcome.v1`, `state.workshop`) ganha `sessions`, opcional: por dev, a sessão na oficina em curso ou a última, com o pedido, as mãos, o modelo, o início, quantos passos, os últimos 50, o custo até agora e o fim. A tela do gerente passa a receber também os fatos `workshop.*`, que a conversa conta.

### M25

- **O PR do dev** (ADR-0083, ADR-0084): o comando novo `campsverso.cmd.office.pull_request.report.v1` (o pedido, o número do PR, o estado `opened`, `updated`, `merged` ou `closed`, e o endereço, o ramo sob `dev/`, o commit do topo e o CI, opcionais), num produtor novo, `codehost`: o vigia do GitHub o manda ao kernel a cada mudança num PR, e o cartucho do escritório confere e publica os fatos. O comando é do domínio do cartucho (`office`), o primeiro comando declarado por um cartucho (ADR-0084). E quatro tipos novos do domínio `office`, de visibilidade `world`, produtor `kernel`:
  - `campsverso.office.ticket.pr_opened.v1`: a entrega virou um PR, com o número, o endereço, o ramo e o topo;
  - `campsverso.office.ticket.pr_updated.v1`: um commit novo no ramo ou o resultado do CI;
  - `campsverso.office.ticket.pr_merged.v1`: o humano mesclou, o aceite; o kernel publica também o `office.ticket.accepted.v1`;
  - `campsverso.office.ticket.pr_closed.v1`: fechado sem mesclar; o pedido volta a "a fazer", e o kernel publica também o `office.ticket.returned.v1`.
- **A troca de versão** (ADR-0083, a parte 2): o comando novo `campsverso.cmd.world.version.record.v1` (o commit inteiro, a data dele e, opcionais, os PRs mesclados desde a versão de antes; produtor `kernel`, visibilidade `observer`), que a raiz de composição do kernel manda ao subir quando o supervisor diz qual commit sobe; o diário o guarda, e o replay o refaz. E o tipo novo `campsverso.world.version.changed.v1` (o commit, a data, o commit de antes e os PRs, os dois últimos opcionais; produtor `kernel`, visibilidade `world`): o mundo passou a rodar noutra versão. A sessão da tela (`realtime/welcome.v1`) ganha `build`, opcional: o commit e a data que o gateway roda, para a placa.

- **A convocação** (a parte 5 do M25): dois tipos novos do domínio `office`, de visibilidade `world`, produtor `kernel`:
  - `campsverso.office.staff.summoned.v1`: o gerente convocou um dev fora do expediente, ao entrar (`origin: entrada`) ou pelo botão (`gerente`), com o tick em que ele chega, depois do deslocamento, e o teto;
  - `campsverso.office.staff.dismissed.v1`: a convocação acabou, com o motivo (`dispensado`, `saida`, `teto`, `janela` ou `expediente`) e, quando foi o gerente, quem dispensou.
  - O dev entra e sai com o motivo `convocacao`, um token como os outros: o `avatar.entered.v1` e o `avatar.left.v1` não mudam.
- **A troca avisada** (a parte 5 do M25): a mensagem nova da tela `campsverso.realtime.notice.v1`, do gateway para a UI: o tipo do aviso (`troca`, `espera` ou `volta`), a frase pronta e, opcionais, o commit da versão nova e os PRs que ela traz. O supervisor a pede ao gateway vivo antes de parar a pilha, enquanto espera o dev terminar uma sessão e depois de uma volta. A sessão da tela (`realtime/welcome.v1`) ganha `notice`, opcional: o último aviso, de até dois minutos atrás, para a tela que reconecta no meio de uma troca.
- **A luz do escritório** (ADR-0088): o tipo novo `campsverso.office.light.switched.v1`, do domínio `office`, de visibilidade `world`, produtor `kernel`: a luz da sala mudou no interruptor, com o interruptor, o estado novo e, opcional, quem mexeu; sem `by`, foi o temporizador do prédio.

### M24

- **A oficina** (ADR-0080): o tipo novo `campsverso.workshop.step.v1`, num domínio novo da plataforma, `workshop` (visibilidade `observer`, produtor `controller`): um passo do dev na oficina, com a ferramenta, o caminho, uma linha do que aconteceu, se deu certo e a duração. O `office.ticket.delivered.v1` ganha o campo opcional `patch`: a referência do patch no depósito de entregas, o commit de base, os arquivos e as linhas a mais e a menos.
- **O tick em milissegundos** (ADR-0081): o tipo novo `campsverso.world.session.started.v2`, igual ao v1 com `tick_ms` (o passo em milissegundos, que divide um minuto) no lugar de `tick_seconds`. O kernel o publica só quando o tick não cabe em segundos inteiros (o escritório, de 250 ms); as fazendas seguem no v1, byte a byte. As duas versões ganham o campo opcional `screen_tiles_per_second`, o passo de tela (ADR-0079), para a tela andar com o teclado no ritmo do kernel. A sessão da tela (`realtime/welcome.v1`, `state.session`) ganha `tick_ms` e `screen_tiles_per_second`, opcionais, e o `tick_seconds` deixa de ser obrigatório nela: a mensagem vai só do gateway à tela, que saem do mesmo commit.
- **O teto por pedido** (ADR-0080): `llm.call.completed.v1` ganha o campo opcional `ticket_id`, o pedido do escritório em que a mente trabalhava. A guarda soma o gasto por pedido, além de por dia e no total.
- **Os avisos do orçamento na v2** (ADR-0080): `campsverso.ops.budget.threshold_reached.v2` e `campsverso.ops.budget.exceeded.v2`, iguais aos v1 com o escopo `ticket` a mais e o campo opcional `ticket_id`. Acrescentar um valor ao enum do escopo é incompatível (os modelos gerados usam `Literal`), por isso o tipo novo. A guarda passa a publicar só os v2; a projeção e a tela leem as duas versões, para os arquivos antigos. No `exceeded.v2`, `paused` falso no dia ou no total quer dizer que o mundo segue e a mente desliga (`budget.on_exceeded: mind_off`, o escritório).
- **Os tetos com o mundo vivo** (ADR-0080): o comando novo `campsverso.cmd.ops.budget.set.v1` (`usd_per_sim_day`, `usd_per_ticket`, `usd_total`, ao menos um, e `reason`; produtor `operator`), que a guarda consome, e o tipo novo `campsverso.ops.budget.limits_changed.v1` (os tetos inteiros depois da mudança e o motivo; visibilidade `observer`, produtor `budget`). O kernel deixa de lado os comandos do domínio `ops`, sem recusa e sem diário.
- **O sinal de vida da guarda** (ADR-0080): a mensagem nova `campsverso.live.budget.v1`, em `campsverso.<mundo>.live.budget`, que nenhum stream guarda, como o pulso do kernel (ADR-0051): os tetos, o gasto do dia e o total, o que está estourado e o intervalo. O plano previa um evento `ops.heartbeat.v1`; um evento a cada 5 s encheria o arquivo de um mundo que roda o dia inteiro.
- **O robô da bancada** (o plano do M24, §4; ADR-0080): o tipo novo `campsverso.workshop.robot_called.v1`, no domínio `workshop` (visibilidade `observer`, produtor `controller`): o dev chamou um robô na oficina, com o robô, os argumentos, uma linha do que ele disse, se deu certo e a duração. Um tipo próprio, e não um valor novo no enum de ferramentas do `workshop.step.v1`, o que seria incompatível.
- **O robô que trabalha** (ADR-0080): o tipo novo `campsverso.workshop.robot_started.v1`, no domínio `workshop` (visibilidade `observer`, produtor `controller`): o dev começou a chamar um robô, com o robô e os argumentos, antes de ele rodar. O `robot_called.v1` só sai quando ele termina, e a tela não tinha como mostrar o robô trabalhando enquanto ele roda (até 60 s). O estado da tela (`realtime/welcome.v1`) ganha `state.workshop`, opcional: o último passo de cada dev na oficina (a ferramenta, se deu certo e o tick), que acende o monitor da mesa, e a última chamada de cada robô (rodando, passou ou falhou), que o anima na bancada. Vai para as duas visões: o gerente vê a sala.
- **A foto com o que aconteceu** (ADR-0080): `perception.delivered.v1` ganha o campo opcional `events`, o que aconteceu desde a entrega anterior, como no delta. A percepção o põe só quando o mundo pede (`perception.snapshot_events` no arquivo do mundo, o escritório): a foto que chega a cada 20 deltas apagava o que houve no meio-tempo, e a memória do dev perdeu a devolução de um pedido na sessão paga de 16/nov. A fazenda segue sem ele, e as fitas não mudam.
- **A revisão da manhã** (ADR-0080, o plano do M24, §2.3): `memory.reflected.v1` ganha o campo opcional `days`, os dias revistos de uma vez, do mais antigo ao mais novo. O dev do escritório revê ao chegar os dias de trabalho ainda não revistos, até três: a segunda revê a sexta. `day` continua sendo o mais novo deles. A fazenda não o usa.
- **A guarda na tela do operador** (ADR-0080): o estado da tela (`realtime/welcome.v1`, `state.costs`) ganha `guard`, o último sinal da guarda com `alive`, e o aviso `costs.budget` ganha `ticket_id`. Os dois são opcionais.

### M23

- **O que o avatar ouviu** (ADR-0078): a foto da percepção (`perception.delivered.v1`, `view`) ganha o campo opcional `heard`, as falas que o avatar ouviu desde a última entrega (quem falou, o texto, com quem e o tick). É como o dev-script do escritório responde ao gerente. Interromper o trabalho quando alguém fala fica para o M24: pedir um motivo novo de decisão muda o enum do `avatar.decision_requested.v1`, o que é incompatível.
- **O pedido do escritório** (ADR-0078): o domínio de cartucho `office` e cinco tipos novos, de visibilidade `world`, produtor `kernel`, publicados pelo gênero `office`:
  - `campsverso.office.ticket.created.v1`: o gerente escreveu um pedido no quadro (o título, a descrição, o teste de aceite, o tamanho e o autor);
  - `campsverso.office.ticket.taken.v1`: o dev pegou o pedido;
  - `campsverso.office.ticket.delivered.v1`: o dev entregou, com o tempo de trabalho;
  - `campsverso.office.ticket.accepted.v1`: o gerente aceitou;
  - `campsverso.office.ticket.returned.v1`: o gerente devolveu, com o comentário.
- **O relógio ancorado no real** (ADR-0078): o comando novo `campsverso.cmd.clock.catch_up.v1` (`to_tick`, `reason`; produtor `kernel`) e o tipo novo `campsverso.world.clock.caught_up.v1` (`from_tick`, `to_tick`, `reason`; visibilidade `world`). Num mundo em tempo real (o escritório), a raiz de composição do kernel manda o comando ao subir, e o mundo salta até o tick de agora, pulando o que não acontece e rodando o que vence no caminho. O diário guarda o comando, e o replay o refaz igual.
- **A fala** (ADR-0078): o tipo novo `campsverso.avatar.spoke.v1`, de visibilidade `world`, produtor `kernel`. A ação `say` passa a ser do kernel, ao lado de `move` e `wait`: até 280 caracteres, para alguém que está no mundo (o parâmetro `to`, o campo `listener_id` do evento) ou para quem estiver perto. O evento leva o texto inteiro, sem reescrever, a ação e onde o avatar estava. É como o gerente, que o humano assume, conversa com o dev do escritório.
- **O passo começado** (ADR-0079): o `depart_tick` do `world.entity.moved.v1` ganha uma descrição. Ele pode vir depois do tick em que a ação foi aceita: no meio de um passo, o andar novo parte do tile em que o avatar está entrando, no tick em que chega nele. O formato não muda.
- **O trajeto com a ação** (ADR-0078, o andar sem pulo): o trajeto do estado da tela (`realtime/welcome.v1`, `state.motion.<id>`) ganha o campo opcional `action_id`, o mesmo do `world.entity.moved.v1`. A tela identifica cada trajeto pela ação, e não mais pelo tick de saída: dois trajetos que saem no mesmo tick (a tecla segurada, cliques rápidos) deixam de se confundir.

## v0.3.0: 2026-11-14

A fazenda sofisticada: a Fazenda Morada do Sol com o ano e as estações, ver e assistir, a economia e o clima, os controladores e a medição, os ajudantes e a terceira arena. São 13 eventos novos (64 no total, com 9 comandos), e o resto são campos opcionais; nenhuma mudança incompatível (`make compat`). As seções abaixo são as de cada marco.

### M21

- **A reserva do flex** (ADR-0074, decisão 31): `llm.call.completed.v1` ganha o campo opcional `fallback` (sempre `true` quando vem): o provedor flex se esgotou num erro passageiro e o provedor normal do mesmo modelo respondeu, pelo preço dele. O `attempts` conta as tentativas nos dois. O exemplo da OpenRouter passou pela reserva.
- **As tentativas** (ADR-0074, decisão 28): `llm.call.completed.v1` ganha o campo opcional `attempts`, quantas tentativas o adaptador fez até a resposta quando repetiu a chamada (no mínimo 2; sem o campo, foi a primeira). É a confiabilidade do provedor flex da OpenRouter no relatório da arena. O exemplo da OpenRouter ganhou o campo.
- **O conselheiro** (ADR-0074): `llm.call.completed.v1` ganha o campo opcional `advisor` (o modelo que o provedor consultou dentro da chamada, quantas vezes, os tokens e o custo dele, na tarifa dele). O `cost_usd` continua sendo o total da chamada. Só uma chamada com a ferramenta do conselheiro o publica.
- **A OpenRouter** (ADR-0074): `llm.call.completed.v1` ganha dois campos opcionais, para a ficha de cada corrida: `response_model` (o id do modelo que a resposta disse ser) e `served_by` (quem atendeu de fato, quando o provedor é um roteador: o provedor que a OpenRouter usou). O `cost_usd` passa a ser, quando o provedor diz o que cobrou (a OpenRouter), o que ele disse; sem isso, continua vindo da tabela de preços. Exemplo novo: `campsverso.llm.call.completed.v1--openrouter.json`.
- **O menu que sabe o que vale agora** (M21, mais achados do usuário): a afordância ganha `requires` (o que precisa valer para a ação fazer sentido: um atributo do alvo com um dos `values`, ou um `item` no inventário, com o `hint` do porquê; o menu desabilita a ação e diz o motivo), e o parâmetro, `held_prefix` (a escolha só vale com o item `prefixo + escolha` no inventário: a semente da cultura) e `option_notes` (uma nota de cada escolha: a ficha do ajudante). O `world.session.started.v1` e o estado da tela (`realtime/welcome.v1`, `state.session`) ganham `items`, o peso de cada item, para a tela desenhar o que ocupa o baú. O `price_attribute` troca `-` por `_` na escolha, como nos nomes de atributo.
- **O menu de quem joga** (M21, achado pelo usuário ao jogar o mapa d): a afordância (`common/defs.v1`, `affordance`) ganha os campos opcionais `cost` (a energia e os minutos da tabela do cartucho) e `note` (uma nota, como o horário de quem atende); o parâmetro (`affordance_param`) ganha `prices` (o preço de tabela de cada escolha), `price_attribute` (o começo do nome do atributo do alvo com o preço de agora: `preco_semente_milho`) e `stock_attribute` (o atributo do alvo com o que há hoje). Vão no `world.session.started.v1`; o exemplo ganhou um quiosque.
- **O custo na tela** (ADR-0074): o estado da tela (`realtime/welcome.v1`, `state`) ganha o campo opcional `costs`: por controlador, o gasto do último dia com chamadas, o total, as chamadas cobradas e a parte do conselheiro; e o último aviso da guarda de orçamento. Projetado dos `llm.call.completed` cobrados e dos `ops.budget.*`; só a visão do operador o recebe.

### M20

- **A presença do avatar** (ADR-0072), dois tipos novos de visibilidade `world`, produtor `kernel`:
  - `campsverso.avatar.entered.v1`: o avatar entrou no mundo (`avatar_id`, `position`, `reason`), como o ajudante que chega para trabalhar; passa a receber pedidos de decisão;
  - `campsverso.avatar.left.v1`: o avatar saiu do mundo (`avatar_id`, `position?`, `reason`); some do mapa, a ação em andamento é cancelada, as necessidades param, e ele não recebe pedidos até entrar de novo.
  - Só um mundo com avatares declarados fora dele (os ajudantes da Morada do Sol) os publica.
- **O contrato de trabalho** (ADR-0072), três tipos novos no domínio de biblioteca `economy`, de visibilidade `world`, produtor `kernel`, publicados pelo cartucho que liga os ajudantes:
  - `campsverso.economy.labor.hired.v1`: alguém contratou um ajudante no quadro (`helper`, `employer`, `days`, `wage`, `total`, `first_day`, `day`), pago adiantado;
  - `campsverso.economy.labor.dismissed.v1`: dispensado antes do fim (`helper`, `employer`, `days_left`, `day`); os dias pagos não voltam;
  - `campsverso.economy.labor.ended.v1`: o contrato terminou (`helper`, `employer`, `day`).

### M19

- **O experimento da noite** (ADR-0070): `memory.reflected.v1` ganha os campos opcionais `experiment` (a hipótese, o teste e a previsão que a reflexão propôs para o dia seguinte) e `experiment_result` (`cumpriu`, `falhou` ou `inconclusivo`: o veredito sobre o experimento da noite anterior). Só a mente que usa experimentos (a da Morada do Sol) os publica.
- **A madura que murcha sem colher** (ADR-0062; achado no M19): `farm.crop.withered.v1` aceita `dry_days: 0`, a planta madura que murchou porque ninguém a colheu em 3 dias na Boa Vista e na Morada do Sol. O código publicava 0 desde o M13, e o leitor das métricas contava as murchas da madura por ele, mas o mínimo do schema era 1: a primeira madura esquecida derrubava o barramento que valida. Relaxar o mínimo é compatível (`make compat`).

### M18 (publicado em 25/out, antes da versão)

- **A métrica que soma** (ADR-0069): `metric` ganha o campo opcional `field`: num `count`, o campo numérico do evento que se soma no lugar de contar (as moedas recebidas por canal).
- **O clima com previsão** (ADR-0069): `world.weather.changed.v1` ganha `forecast` (o tempo de um dia que ainda não chegou), e as condições novas `storm` e `drought` cabem no `condition`, que já é texto aberto; a foto (`perception.delivered.v1`, `view.weather`) e o delta (`seen_weather`) ganham `tomorrow`, o tempo de amanhã quando a previsão já saiu; e um tipo novo, `campsverso.farm.crop.knocked_down.v1` (`world`, produtor `kernel`, publicado pelo cartucho farm): a planta madura que a tempestade derrubou (`plot_id`, `crop`, `day`).
- **As encomendas** (ADR-0069): o domínio de biblioteca `economy` (`domains.json`, chave `libraries`), com quatro tipos novos de visibilidade `world`, produtor `kernel`, publicados pelo cartucho que usa a `libs/economy`: `campsverso.economy.order.posted.v1` (um pedido apareceu no quadro: `order_id`, `board_id`, `client`, `item`, `qty`, `reward`, `posted_day`, `due_day`), `campsverso.economy.order.accepted.v1` (`order_id`, `taker`, `day`), `campsverso.economy.order.delivered.v1` (entregue e pago na hora: `order_id`, `client`, `item`, `qty`, `reward`, `taker`, `day`) e `campsverso.economy.order.expired.v1` (o prazo passou: `order_id`, `client`, `item`, `qty`, `due_day`, `taker?`, `day`).

### M16 e M17 (publicados em 24/out, antes da versão)

- **A primitiva de remover entidade** (ADR-0067), um tipo novo:
  - `campsverso.world.entity.despawned.v1` (`world`, produtor `kernel`): uma entidade removida em tempo de execução, como o canteiro vazio que volta a ser grama (`entity_id`, `kind`, `position?`, `reason`, `action_id?`). Avatares, contêineres com itens ou com entidades dentro, e o alvo de uma ação em andamento não se removem.
- **O ano acelerado com estações** (ADR-0067), um tipo novo e campos opcionais:
  - `campsverso.world.clock.season_changed.v1` (`world`, produtor `kernel`): a estação mudou na virada do dia (`day`, `date`, `season`, `previous_season?`);
  - `world.clock.phase_changed.v1` ganha `date` (a data do calendário do ano acelerado, à parte do `simtime`) e `season`;
  - o relógio da foto (`perception.delivered.v1`, `view.clock`), o `seen_clock` do delta e o `ObserverState` ganham `date` e `season`.
  - Só um mundo cujo cartucho declara um ano (`WorldBuilder.configure_year`) os publica; as fazendas 1 e 2 continuam sem.
- **O que saiu da vista** (ADR-0067): `perception.updated.v1` ganha `out_of_view`, as entidades que saíram do raio e continuam no mundo; `gone` passa a ser só o que deixou de existir à vista do avatar.
- **A noite e a luz** (ADR-0068): `perception_config` ganha `by_phase` (o raio por fase do dia) e `lights` (itens que, no inventário, garantem um raio mínimo).
- **Os rótulos da linha do tempo** (ADR-0068): `common/defs.v1` ganha `event_label` (`event`, `where?`, `text` com campos entre chaves), e `world.session.started.v1` e o `session` do `realtime.welcome.v1` ganham `labels`, os rótulos que o cartucho declara.
- **Os menus do humano** (ADR-0068): `affordance_param` ganha `entities` (as escolhas incluem as entidades guardadas na fonte, pelo id: as ferramentas no inventário ou no baú), e o `on` de uma `affordance` passa a aceitar um tipo de terreno (`grass`), que põe a ação no menu de um tile vazio com o tile em `target` como `{x, y}`. O `move` aceita `near: {x, y}`, o tile livre mais perto ao lado de um tile (os parâmetros das ações são livres no contrato).
- **Os marcos** (ADR-0067): `common/defs.v1` `perception_config` ganha `landmarks`, os tipos de entidade que todo avatar enxerga além do raio (as construções fixas: a casa, o poço, o quiosque).
- **A planta comida** (ADR-0067): `campsverso.farm.crop.eaten.v1` (`world`, produtor `kernel`, publicado pelo cartucho farm): a planta madura amanheceu comida (`plot_id`, `crop`, `day`, `by`). O efeito é visível; a regra que escolhe o canteiro (a R-002 da Morada do Sol), não.

## v0.2.0: 2026-10-21

A possessão: o mundo pronto para o LLM, a porta de modelo, o controlador LLM, a memória e a Fazenda Boa Vista. São 11 eventos novos, e o resto são campos opcionais; nenhuma mudança incompatível (`make compat`).

### M13

- **As primitivas da Fazenda Boa Vista** (ADR-0062), um tipo novo e campos opcionais:
  - `campsverso.world.entity.stored.v1` (`world`, produtor `kernel`): uma entidade guardada noutro contêiner, como a ferramenta que vai do avatar para o baú (`entity_id`, `from_container?`, `to_container`, `action_id?`); ela deixa de ter posição no mapa;
  - `campsverso.world.entity.spawned.v1` ganha `action_id`, opcional: a ação que criou a entidade em tempo de execução (o canteiro cavado);
  - `campsverso.world.item.created.v1`, `campsverso.world.item.transferred.v1` e `campsverso.world.item.consumed.v1` ganham `expires_day`, o dia em que o lote vence pela validade nominal do item; com validade, o kernel publica um evento por lote, e o estrago na virada do dia é um `consumed` com motivo `spoiled`;
  - `common/defs.v1`: `item_stack` ganha `expires_in_days`, os dias até o lote mais antigo vencer (negativo quando passou da data e ainda não estragou: o contêiner conserva); vale na foto da percepção e nos contêineres vistos do delta;
  - peso e capacidade, e a hora até quando um modificador de necessidade vale, chegam como atributos visíveis das entidades (`weight`, `capacity`, o rótulo do modificador), sem contrato novo; a entidade criada em tempo de execução chega por `world.entity.spawned`, como no início da sessão.

### M11

- **Memória baseline** (ADR-0060): cinco tipos novos no domínio `memory`, todos `observer`, produtor `controller` (a mente), e nenhum tipo mudado:
  - `common/defs.v1` ganha `belief_id`, `confidence` (0 a 1), `belief_source` (`observation`, ou `told` com `by`) e `belief_evidence`;
  - `campsverso.memory.noted.v1` (uma anotação do agente), `campsverso.memory.reflected.v1` (o resumo e o plano de uma reflexão, com as contagens de crenças e o hash do pedido), `campsverso.memory.belief.formed.v1`, `campsverso.memory.belief.updated.v1` (`confidence: {before, after}`) e `campsverso.memory.belief.retracted.v1`, no formato do §8.4 do documento de contratos;
  - o `ObserverState` do `realtime` ganha `memory`, opcional: o caderno de cada avatar (crenças, anotações, último resumo e plano).

### M10

- **O controlador LLM** (ADR-0059), só com campos opcionais e nenhum tipo novo:
  - `campsverso.action.accepted.v1` ganha `intent`, a intenção declarada na proposta (`cmd.action.propose`), copiada pelo kernel; é o que a tela e a linha do tempo mostram ("llm/camps: colher o canteiro leste");
  - o `ObserverState` do `realtime` ganha `intent` na ação corrente de cada avatar (`actions.<avatar>.intent`).

### M9

- **Porta de modelo e orçamento** (ADR-0058): quatro tipos novos, todos com visibilidade `observer`, e nenhum tipo mudado:
  - `common/defs.v1` ganha `llm_usage` (tokens de entrada, saída, lidos do cache e gravados no cache);
  - `campsverso.llm.call.completed.v1` e `campsverso.llm.call.failed.v1` (produtor `controller`, publicados pelo decorador da porta): quem chamou, `purpose`, `provider`, `model`, `prompt_sha256` (nunca o prompt), `latency_ms`; a concluída leva `usage`, `cost_usd`, `charged` (falso quando veio da fita), `stop_reason` e `effort`; a falha leva `error`, `message` e `retryable`;
  - `campsverso.ops.budget.threshold_reached.v1` e `campsverso.ops.budget.exceeded.v1` (produtor novo `budget`, a guarda de orçamento): `scope` (`day` ou `total`), `day`, `spent_usd`, `limit_usd`, e `threshold_pct` (50, 80, 100) ou `paused`. Eram `internal` no documento de contratos; o orçamento é assunto do operador.

### M8

- **O mundo pronto para o LLM** (ADR-0056), só com campos opcionais e um tipo novo:
  - `common/defs.v1` ganha o terreno (`terrain_rows`, `terrain_legend`, `terrain_tile`, `terrain_window`), a configuração da percepção (`perception_config`, com `radius`) e as peças de uma entrega de percepção reaproveitáveis (`seen_clock`, `seen_weather`, `seen_self`, `seen_action`, `seen_container`, `seen_entity`, `seen_event`, `decision_request`);
  - `world.session.started.v1`: o `map` ganha `rows` e `legend` (o terreno inteiro, uma vez) e o evento ganha `perception` (o raio declarado pelo cartucho; `null` é o mapa inteiro);
  - `perception.delivered.v1`: a `view` ganha `map`, o terreno ao alcance do avatar, recortado ao raio;
  - **evento novo `campsverso.perception.updated.v1`**, o delta: `since_tick`, `as_of_tick`, `decision`, `clock`, `self` inteiro, `weather` se mudou, `containers` e `entities` que mudaram (inteiros), `gone` e `events` (o que aconteceu desde a entrega anterior). É um tipo próprio porque acrescentar `delta` ao enum `kind` da foto seria incompatível (`make compat`);
  - o `ObserverState` ganha `session.map.rows`, `session.map.legend` e `session.perception`; como o estado não carrega `null`, o raio nulo (o mapa inteiro) aparece como ausência de `perception`.
- As peças `seen_*` duplicam a forma da `view` da foto, que continua inline por compatibilidade; uma `delivered.v2`, quando vier, passa a referenciá-las.

## v0.1.0: 2026-10-12

A Fazenda do Camps. As mudanças de cada marco sobre a primeira versão dos contratos (M0).

### M7

- **Catálogo de métricas** (ADR-0054), só com campos opcionais:
  - `common/defs.v1` ganha `metric`: `count` de um tipo de evento (com `where` e `by`), `max_need` e `item`;
  - `world.session.started.v1` ganha `metrics`, o catálogo declarado pelo cartucho;
  - o `ObserverState` ganha `session.metrics` e `metrics`, os valores dos últimos 8 dias simulados.

### M6

- **Política de interrupção das ações** (ADR-0052), só com campos opcionais:
  - `common/defs.v1` ganha `interrupt`: `never`, `cancel` ou `partial`;
  - `action.accepted.v1` ganha `interrupt`, a política da ação aceita;
  - `action.failed.v1` ganha `elapsed_ticks`, quanto a ação durou antes de parar;
  - a ação em andamento ganha `applied_tick` e `interrupt` na foto da percepção (`perception.delivered.v1`) e no `ObserverState`;
  - o `ObserverState` ganha `sleep`: o início do sono, o tick previsto para acordar e a cama, se houver, por avatar.
- Exemplo inválido novo: uma política fora das três.

### M5

- **Mensagem nova `campsverso.live.kernel.v1`** em `contracts/live/` (ADR-0051): o pulso do kernel, com o tick de verdade e o relógio. Vai para `campsverso.<mundo>.live.kernel`, fora de todos os streams.
- **`ObserverState` ganha `pulse`,** um campo opcional e compatível: o tick do último pulso e se o kernel está vivo.
- **As ferramentas tratam `realtime` e `live` como mensagens sem envelope.** O AsyncAPI ganha o canal do pulso.

### M4

- **Mensagens do WebSocket** entre gateway e UI, em `contracts/realtime/` (ADR-0050): `welcome`, `update`, `command` e `reply`, com o tipo `campsverso.realtime.<nome>.v1` no campo `type`.
  - O estado (`ObserverState`) é genérico, sem nada de desenho, e não carrega `null`.
  - As ferramentas validam as mensagens nos dois validadores, com os códigos `message_schema` e `unknown_message`, e geram os tipos Python e TypeScript.
- O `asyncapi.yaml` ganha o servidor `gateway` (`ws`), o canal `Realtime` e a indicação do servidor em cada canal NATS.

### M3

- `campsverso.perception.delivered.v1` ganha o campo opcional `decision` (`reason` e `controller`): o pedido que a foto responde. Com ele, o controlador age só com este evento (ADR-0048).

### M2

- **Eventos novos** `campsverso.avatar.sleep.started.v2` e `campsverso.avatar.sleep.ended.v2` (ADR-0041, ADR-0042):
  - `cause` passa a ser `voluntary | faint` (o motivo, não o lugar);
  - `bed_id` opcional diz qual cama ou análogo foi usado; sem ele, o avatar dormiu onde estava.
- `sleep.started.v1` e `sleep.ended.v1` ficam marcados com `deprecated`, sem produtor. Nenhum campo mudou.

### M0: 2026-10-11

Primeira versão, gerada a partir do [catálogo da v0.1](../docs/arquitetura/catalogo-eventos-v0.1.md) (ADR-0029).

- **Envelope** `envelope.v1`: CloudEvents 1.0 com as extensões do Campsverso.
  - `cartridge` aceita qualquer nome no padrão `^[a-z][a-z0-9_]*$` (ADR-0012, ADR-0031).
  - `id`, `causationid` e `correlationid` são UUIDv7.
- **Tipos comuns** `common/defs.v1`: `uuid7`, `entity_id`, `item_id`, `action_id`, `token`, `position`, `item_stack`, `controller_ref`, `attributes`, `needs`, `params` e outros.
- **38 eventos**: 35 genéricos do modelo de mundo (ADR-0025) e 3 do cartucho `farm`.
- **9 comandos**, todos com visibilidade `observer` (ADR-0013).
- **Exemplos:** um válido por tipo e 10 inválidos, cada um com o código de erro esperado.
- **Domínios:** `contracts/domains.json` lista os domínios reservados do kernel e os de cartucho. Acrescentamos `clock` aos reservados, porque os comandos de relógio são `campsverso.cmd.clock.*` (documento de tempo §13).
- **`asyncapi.yaml`**: AsyncAPI 3.1, gerado a partir dos schemas (ADR-0033).

#### Pacotes gerados (sem mudança nos schemas)

- `subject()` em `campsverso_contracts` e `@campsverso/contracts`: a regra do assunto NATS (catálogo §1.1) num lugar só.
