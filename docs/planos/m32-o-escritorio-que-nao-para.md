# Plano do M32 — o escritório que não para

*Proposto e aprovado em 13/dez/2026, depois do fechamento do M31 (ADR-0102), a partir do plano macro da v0.5 (§3, ADR-0101). As decisões estão na §12 e na ADR-0103, com o cancelar (a decisão 14) trazido para a parte 1 na aprovação.*

**Em uma frase:** um pedido grande passa a atravessar várias sessões das mãos, com uma nota de passagem entre elas, um detector de trava sem modelo e os freios no kernel. O Mac pode dormir sem derrubar o trabalho, o supervisor sobe sozinho com o login, e o teto de gasto pausa e avisa pelo telefone em vez de só desligar as mentes.

**Pronto quando** (o plano macro, §1). Na prática:
- **um pedido grande atravessa três sessões e é entregue** no escritório vivo, cada sessão aberta com a nota da anterior;
- **a prova do sono:** a tampa fechada no meio de uma sessão, aberta depois, e o pedido segue, com o `dormiu` e o `acordou` no diário do supervisor; *saiu da v0.5 em 26/dez (ADR-0116)*;
- **uma semana útil do escritório vivo sem ninguém no terminal:** o supervisor pelo `launchd`, de segunda a sexta, sem reinício à mão;
- **cada freio atingido vira um fato** e aparece no `make travas`, e a medida de cada pedido (as sessões, as pausas, as interrupções, as travas, as mãos, as devoluções, o custo e o tempo) sai do arquivo por um alvo novo.

## O que o levantamento mostrou

Lido em 13/dez, no código do `bffaf3b`, com dois agentes de leitura e a conferência dos pontos que pesam.

### A sessão do dev, hoje

- **A sessão termina com `done` e um motivo em texto livre** (`HandsResult`, `libs/ports/.../hands.py`). O teto de voltas, o de gasto, o de tempo, a queda do provedor e a falta de rede viram o mesmo destino: o pedido entra no conjunto `failed` da mente e volta depois de 10, 30 e 60 minutos do mundo, até três vezes (o conserto de 12/dez).
- **Nada passa de uma sessão para a outra de propósito.** A próxima abre com o pedido, as perguntas e respostas da mão e o bloco da memória do dia, que não é filtrado pelo pedido. O resumo de uma sessão que não entregou é descartado. O que sobra é o próprio espaço, com o código como ficou.
- **O estado do trabalho vive na memória do processo:** o `failed`, as tentativas, o computador fora, a mão recusada e a contagem das sessões. Um reinício ou uma troca de versão apaga tudo.
- **Os tetos são desiguais:** o nosso harness tem 60 voltas e nenhum teto de gasto nem de tempo; o Claude Code, o Codex e o Antigravity têm 80 voltas, US$ 4 e 45 minutos. O teto do pedido (US$ 5 no mundo 04) é da guarda e não vira `office.limit.reached.v1`.
- **Não existe um pedido "travado".** Os estados são `a_fazer`, `fazendo`, `entregue`, `aceito` e `arquivado`, e um pedido em "fazendo" não se arquiva nem se para (o item do `futuro.md` de 12/dez).
- **Dois defeitos achados na leitura:**
  - **o freio do teto do pedido não se solta** (`office_mind.py`, `on_budget`): quando um pedido bate no teto, o `_stop` fica ligado, e toda sessão seguinte, de qualquer pedido, para no primeiro passo, até as mentes desligarem e religarem. Conferido no código;
  - **o pedido que falhou pode sair "entregue" sem patch:** quando o tempo simulado do pedido acaba, o dev-script propõe a entrega sem patch, a mente a deixa passar e o kernel aceita. Plausível na leitura; o teste confirma antes do conserto.
- **As mãos sabem retomar uma conversa:** o SDK do Claude Code tem o `resume` (0.2.189), e o Codex tem o `exec resume` (0.174). O Antigravity não diz. Hoje nenhuma das três retoma: cada sessão é um processo novo.

### O supervisor e o Mac

- **O laço do supervisor trava durante a troca:** a fumaça, a espera de até 30 minutos pelo dev e a conferência da saúde rodam dentro do laço. Nesse tempo, ele não vê um processo morto, não confere as dependências e não atende o pedido de parar.
- **A troca espera até 30 minutos e troca assim mesmo** (`espera_estourou`), mesmo com o dev no meio da sessão.
- **Ele não sabe que o Mac dormiu.** Os prazos dele correm no relógio monotônico, que para no sono, e nada compara esse relógio com o de parede. O kernel já salta o relógio do mundo quando fica mais de um minuto para trás (5/dez).
- **Não há `launchd`:** o supervisor mora numa aba do terminal. Sem a configuração do CI ou com o mundo errado, ele sai com 2, e um `KeepAlive` simples o subiria em laço.
- **A linha do telefone perde o alarme** se a rede cair por mais de uns 15 s: três tentativas e o descarte.

### O gasto

- **No mundo 04, o teto desliga as mentes** (`on_exceeded: mind_off`): o mundo segue, as mentes param, e o alarme diz isso. Não há aviso aos 80% no telefone, e o teto só sobe pela tela do operador.
- **O teto por projeto não tem onde morar:** o projeto só nasce no M35.

### O que o `futuro.md` mandou para o M32

Parar o dev no meio da sessão; o pedido aberto que atravessa a troca na base velha; o computador cuja imagem não leva o hash dos locks; o gerente que fica assumido depois que a tela fecha; o espaço sem o ambiente Python (o briefing com saída 127); o pedido irmão de um "Para todos" que volta ao dev; as travas de gasto em todo lugar e o desligamento geral; o escritório que sobe sozinho.

## 1. O pedido que continua

### A sessão termina de cinco jeitos (mais a falha)

| Como termina | Quem decide | O que acontece |
|---|---|---|
| **pronto** | as mãos (`pronto`) | a entrega, como hoje |
| **mão** | as mãos (`levantar_mao`) | a pergunta; a resposta abre a próxima sessão, como hoje |
| **pausa** | as mãos (`pausar`, nova), ou o teto da sessão, ou o pedido de pausa (do gerente ou da troca de versão) | a nota de passagem fica no pedido, e a próxima sessão abre com ela |
| **interrupção** | o adaptador, pelo tipo do erro | o provedor caiu, a cota estourou, a rede sumiu, o Mac dormiu: espera crescente, sem modelo, e retoma |
| **trava** | o detector, no kernel | a reflexão escolhe uma saída (§2) |
| **falha** | o resto | o que não se encaixa: conta como sinal de trava |

### A nota de passagem

- **A ferramenta `pausar`,** nas três mãos e no nosso harness, com quatro campos curtos: o que fiz, o que falta, o próximo passo e o que tentei e não deu. O texto do sistema das mãos passa a dizer quando usá-la: perto do teto da sessão, ou num ponto bom de parar.
- **Quando a sessão acaba sem a nota** (o teto bateu antes, ou o processo caiu), a mente escreve uma nota mecânica: o motivo, os arquivos que o diff toca, a última linha dos testes e o resumo das mãos, que hoje é jogado fora.
- **A nota é do pedido, no kernel,** e não da memória do processo: um atributo do pedido, que o dev percebe e que o briefing põe na abertura. Sobrevive ao reinício, ao sono e à troca de versão.

### A sessão como fato do mundo

- **Duas ações novas do dev:** `abrir_sessao` e `fechar_sessao`. A mente propõe a primeira antes de abrir a oficina, e o kernel confere os freios; a segunda leva o jeito de terminar, a nota, o hash do diff, a contagem dos testes que passam e o custo.
- **Os freios ficam no kernel,** em números do cartucho (`office.yaml`):
  - sessões por pedido: 8;
  - reflexões por pedido: 3, e "tentar de outro jeito" no máximo 2;
  - uma sessão nova só abre se a anterior mudou o diff ou os testes, salvo depois de uma mão respondida ou de uma interrupção;
  - cada recusa vira `office.limit.reached.v1` (`sessoes_por_pedido`, `reflexoes_por_pedido`, `sessao_sem_mudanca`).
- **Os eventos:** `office.session.opened.v1` e `office.session.closed.v1` (o número da sessão, o jeito, as mãos e o modelo, a nota, o diff, os testes, o custo, as voltas e o tempo). O `workshop.session_finished.v1` continua como a medida das mãos.
- **A mente reconstrói o estado pela visão:** o número da sessão, a nota e as recusas vêm do pedido no kernel; o `failed` e as tentativas na memória do processo saem.

### A interrupção

- **O adaptador classifica o erro:** a rede, o provedor fora (5xx), a cota (429) e o tempo estourado num processo que não respondeu viram interrupção; o resto é falha.
- **A espera cresce sem chamar modelo:** 1, 2, 5, 10 e 30 minutos de parede, e depois a cada 30. A tela e o telefone dizem "sem rede, esperando" ou "o provedor X está fora".
- **A troca de sistema:** se o provedor segue fora depois de 2 horas, o pedido passa para o próximo sistema do catálogo do dev (o `office.yaml`), com a nota, e o gerente é avisado.

### Os tetos iguais

O nosso harness ganha os mesmos três tetos das outras mãos (80 voltas, US$ 4 e 45 minutos). Com a pausa, bater num teto deixa de ser o fim do pedido: é o fim da sessão.

## 2. A trava e a reflexão

### O detector, sem modelo

Uma função pura do cartucho, rodada pelo kernel a cada `fechar_sessao`. Os sinais:
- duas sessões seguidas sem o diff mudar e sem um teste a mais passando;
- o mesmo erro pela terceira vez (a assinatura do motivo e da última linha dos testes);
- o gasto do pedido em 80% do teto, sem entrega (a guarda manda o limiar; o kernel o recebe por um comando de operação);
- a sessão que acabou em falha, sem o pronto, a mão ou a pausa.

Disparado, o pedido ganha o atributo `trava` com o sinal, e o fato `office.ticket.stuck.v1`.

### A reflexão

- **Uma chamada curta da mente do dev,** com o pedido, as notas das sessões e o sinal, e uma ferramenta só, com a lista fechada das saídas.
- **As saídas no M32:**
  - **tentar de outro jeito,** com o caminho novo escrito na nota (no máximo 2 vezes);
  - **perguntar,** pela mão;
  - **estacionar:** o pedido vai para o estado novo `travado`, com o motivo, e o dev pega o próximo;
  - **devolver,** dizendo por que não dá.
- **Dividir o pedido e pedir outro dev** viram, no M32, uma mão ao gerente com a proposta escrita. O gerente decide. Criar pedidos e trocar o dono sozinho pede a alçada (M34 e M35).
- **Se a reflexão falhar,** o pedido é estacionado, sem nova chamada.
- **Cada reflexão é um fato,** `office.reflection.chosen.v1`, com o sinal e a saída.

### O estado `travado` e os freios do gerente

- **`travado` no quadro,** com o motivo na ficha. O gerente o solta para "a fazer" ou o arquiva.
- **O botão "Pausar a sessão"** na ficha de um pedido em "fazendo" (e um comando do telefone, `/pausar <nome>`): a sessão termina no próximo passo com a nota. É o freio que faltava em 12/dez.
- **Arquivar em "fazendo" já vale desde a parte 1** (o cancelar, §7): a pausa guarda o pedido com a nota, e o arquivar o tira do quadro.

## 3. O Mac que dorme e acorda

- **O supervisor nota o sono:** a cada volta, compara o salto do relógio de parede com o do monotônico; uma diferença de mais de 2 minutos escreve `dormiu` (com a hora estimada) e `acordou` no diário, confere as dependências na hora e avisa as telas.
- **A sessão em voo vira interrupção,** e não falha: o adaptador vê a conexão cair, e a mente espera e retoma pela nota.
- **A rede que muda de lugar:** o telefone guarda o alarme que não saiu e o manda quando a rede volta, em vez de descartá-lo depois de 15 s. Os modelos seguem a espera da interrupção.
- **A prova do sono,** como a prova no vivo da ADR-0100: fechar a tampa com uma sessão em voo, abrir 20 minutos depois e ver o pedido seguir, o relógio do mundo saltar e o diário com o `dormiu` e o `acordou`.

## 4. O supervisor que sobe sozinho

- **Um agente do `launchd` do usuário,** sem `sudo`: `make escritorio-instalar` escreve o `~/Library/LaunchAgents/<rótulo>.plist` e o carrega (`launchctl bootstrap gui/<uid>`); `make escritorio-remover` o tira. O plist tem os caminhos absolutos, o `PATH` do uv, do pnpm, do git e do Colima, os logs em `../campsverso-vivo/logs`, o `ExitTimeOut` para a parada em ordem e o `KeepAlive` com `SuccessfulExit` falso: volta se cair, e não volta se sair por uma configuração errada.
- **No Linux,** a unidade do `systemd` do usuário (`Restart=on-failure`), escrita pelo mesmo alvo. Testada só na geração do arquivo; a prova é no Mac.
- **O laço não trava mais:** a troca roda numa tarefa ao lado, e o laço continua vendo os processos, as dependências e o pedido de parar.
- **A troca pede a pausa, em vez de esperar 30 minutos e trocar no meio:** com um dev em sessão, o supervisor pede a pausa, a sessão termina no próximo passo com a nota, e a troca segue. O pedido continua na versão nova.
- **O pedido na base velha:** ao abrir uma sessão depois de uma troca, a oficina tenta trazer o espaço para a base nova; num conflito, fica na velha e a nota diz isso ao dev.
- **O `/abrir` que sobe a pilha desligada** continua no `futuro.md`: a central mora dentro da pilha.

## 5. O teto que pausa

- **O teto do pedido e o do dia pausam o trabalho e avisam,** em vez de só desligar as mentes: o pedido no teto é estacionado (`travado`, motivo "teto"), e o teto do dia para as sessões de todos, com a conversa ainda viva.
- **O telefone avisa aos 80% e aos 100%,** com o gasto e as opções. O teto sobe pela tela do operador, como hoje; pelo telefone, não (§12, decisão 9).
- **O teto por projeto** usa o mesmo mecanismo com um escopo novo, e nasce com o projeto no M35. No M32, o escopo existe na guarda e nos contratos, sem uso.
- **O desligamento geral num lugar só:** o `/parar` do telefone e o botão da tela já param as mentes; passam a pausar também as sessões em voo, com a nota.
- **O texto do alarme** deixa de supor o `mind_off`.

## 6. Os fatos da medida

- **`make medida MUNDO=...`,** lido do arquivo e do diário do supervisor, sem modelo: por pedido e por dia, as sessões e o jeito de cada uma, as pausas, as interrupções, as travas e a saída de cada uma, as mãos e quem respondeu, as devoluções, as intervenções do humano (posse, arquivar, pausar, soltar), o custo e o tempo; o sono e o tempo fora do ar.
- **O `make travas`** passa a ler os freios novos.

## 7. Os consertos que vêm antes

Os itens pequenos do `futuro.md`, num bloco só, antes do resto:
- **o freio do teto do pedido que não se solta,** e a entrega sem patch de um pedido que falhou (com o teste antes);
- **o espaço sem o ambiente Python:** a abertura confere o `.venv/bin/python`, e não só o `.git`, e monta o ambiente quando falta;
- **a etiqueta da imagem do computador com o hash dos locks,** e o supervisor conferindo, antes da troca, que a imagem da receita nova existe;
- **o gerente solto quando a última tela fecha,** depois de 2 minutos sem conexão;
- **o pedido irmão de um "Para todos":** quando um irmão é mesclado, os outros são arquivados, com o aviso ao dev; fechar o PR de um irmão arquiva, e não devolve;
- **o cancelar** (a decisão 14, pedida na aprovação): o gerente arquiva um pedido em "fazendo", a sessão em voo daquele pedido para no próximo passo, e a entrega que chegar depois é recusada. É o que faltou em 12/dez, com o pedido 9 do Tiago.

## 8. Quem faz o quê

| Quem | O quê |
|---|---|
| **Nós** | tudo do M32 (o plano macro: "Quem constrói: nós") |
| **O escritório** | o pedido grande da prova (§9) |
| **O usuário** | o ok de cada etapa paga e de cada push, o pedido da prova escrito como o Camps, a prova do sono (fechar a tampa) e a semana útil sem terminal |

## 9. Ordem do trabalho

Cada passo é um commit, com o `check-rapido` verde. Os pushes ficam no fim de cada parte, com o ok e o `make check` completo, fora do expediente e acompanhando a troca.

**Parte 1: os consertos**
0. A ADR-0103, com as decisões aprovadas.
1. O freio do teto do pedido e a entrega sem patch, com os testes.
2. O espaço sem o `.venv`.
3. A etiqueta da imagem com o hash dos locks, e a conferência do supervisor.
4. O gerente solto quando a tela fecha.
5. O pedido irmão de um "Para todos".
5b. O cancelar: arquivar em "fazendo", com a sessão parando no próximo passo. Depois do push, o pedido 9 do Tiago sai do quadro.
   *Push 1.*

**Parte 2: a sessão como fato**
6. Os contratos: a sessão aberta e fechada, o pedido travado e estacionado, a reflexão; o `CHANGELOG.md`.
7. As ações `abrir_sessao` e `fechar_sessao`, os freios e o estado `travado` no cartucho, com os testes.
8. A ferramenta `pausar` nas quatro mãos, e os tetos iguais.
9. A mente pela visão: o `failed` sai, a nota mecânica, a abertura com a nota.
10. A interrupção: a classificação nos adaptadores e a espera crescente.
    *Push 2.*

**Parte 3: a trava, a reflexão e os freios do gerente**
11. O detector no cartucho, com os testes de propriedade.
12. A reflexão e as saídas.
13. O quadro com o `travado`, a nota na ficha, o "Pausar a sessão" e o `/pausar`; o `make ui-e2e`.
14. A fita do escritório gravada de novo, **com o seu ok** (a abertura e o texto das mãos mudam).
    *Push 3.*

**Parte 4: o supervisor e o sono**
15. O laço que não trava e a troca que pede a pausa.
16. O sono no diário, a conferência ao acordar e a base nova na abertura.
17. O alarme guardado na linha do telefone.
18. O `launchd` e a unidade do `systemd`; o README e o `make conferir` com o nível 4.
    *Push 4.*

**Parte 5: o teto e a medida**
19. O teto que pausa e os avisos aos 80%.
20. O `make medida` e o `make travas` com os freios novos.
    *Push 5.*

**Parte 6: as provas** *(em 19/dez, o usuário levou os passos 22 a 24 para o fechamento da v0.5, no M38; o 21 está feito desde 14/dez)*
21. O supervisor instalado pelo `launchd` no escritório vivo, numa noite.
22. **A prova do sono,** com o usuário fechando a tampa.
23. **O pedido grande** no escritório vivo (§12, decisão 11): três sessões ou mais, entregue, e a medida dele.
24. **A semana útil** sem ninguém no terminal, lida pelo `make medida` e pelo diário do supervisor.

**O fechamento:** o "Como ficou" na ADR-0103 e neste plano, o diário, o `CLAUDE.md`, o `make sessoes MARCO=M32` e o print do marco.

As partes 4 e 5 não dependem da 3, e a semana útil pode começar assim que o `launchd` estiver no ar.

## 10. Testes do marco

- **Unidade:**
  - os freios no kernel: a nona sessão recusada, a sessão sem mudança recusada, a exceção depois da mão e da interrupção, cada recusa com o fato;
  - o detector: cada sinal, com propriedades do `hypothesis` (a mesma sequência de sessões dá a mesma trava);
  - a mente: a nota mecânica, a reconstrução pela visão depois de um reinício, a reflexão com cada saída e com a falha;
  - os adaptadores: cada erro classificado como interrupção ou falha;
  - o supervisor: o sono simulado (os dois relógios falsos), o laço vivo durante a troca, a troca que pede a pausa, a saída com 0 numa configuração errada;
  - o plist e a unidade gerados, conferidos contra um exemplo;
  - a linha que guarda o alarme;
  - os consertos da parte 1, cada um com o teste que falhava antes.
- **E2e:** um pedido em três sessões com as mãos falsas (pausa, interrupção, pronto), com o `InMemoryBus` e com o NATS; um reinício da mente no meio, e o pedido segue.
- **A tela:** o `travado`, a nota e o "Pausar a sessão" no `make ui-e2e`.
- **O soak curto do escritório** com a linha falsa, como no M29.
- **As provas no vivo** da parte 6.

## 11. Custo

| Etapa paga | Estimativa | A base |
|---|---|---|
| a fita do escritório de novo | uns US$ 0,10 | as três fitas do M29 custaram US$ 0,06 |
| o pedido grande, com as reflexões e o revisor | uns US$ 4 a 8 | o "Para todos" do M31 custou US$ 6,35 com três devs; aqui é um dev em três sessões ou mais |
| a semana útil | centavos por dia sem pedido; o que o usuário pedir no quadro conta à parte | a conversa e a reflexão da manhã |
| a prova do sono | o custo de uma sessão interrompida | — |

**O teto proposto do M32 é de US$ 15,** cada etapa paga com o seu ok. A prova do sono e a semana útil rodam no teto do mundo 04.

## 12. Decisões

1. **A continuação é uma sessão nova com a nota de passagem,** e não a retomada da conversa do harness. *Recomendo:* vale para as quatro mãos do mesmo jeito, a nota é um fato do mundo que o gerente e o exame leem, e a troca de sistema no meio do pedido continua possível. *Na alternativa, o `resume` do Claude Code e do Codex:* a sessão seguinte teria o contexto inteiro, mas o Antigravity e o nosso harness ficariam de fora, a conversa guardada pelo harness seria memória fora da `MemoryPort` (o `CLAUDE.md` proíbe), e uma troca de sistema perderia tudo.
2. **Os freios e o detector no kernel,** pelas ações `abrir_sessao` e `fechar_sessao`. *Recomendo:* é o "todo freio fora do modelo" do plano macro, determinístico e com fato a cada recusa. *Na alternativa, na mente:* mais simples, mas o freio morreria com o processo, como o `failed` de hoje.
3. **Os números dos freios:** 8 sessões e 3 reflexões por pedido, "outro jeito" 2 vezes, a sessão sem mudança recusada. *Recomendo:* um pedido G cabe em três a cinco sessões, e 8 deixa folga sem deixar um laço longo. Os números ficam no `office.yaml`.
4. **As saídas da reflexão no M32:** tentar de outro jeito, perguntar, estacionar e devolver; dividir e pedir outro dev viram uma mão ao gerente. *Recomendo:* criar pedidos e trocar o dono pede a alçada, que é do M34 e do M35. *Na alternativa, as seis saídas já:* o dev criaria pedidos no quadro sem ninguém aprovar.
5. **A reflexão pelo modelo da mente do dev,** numa chamada com uma ferramenta só. *Recomendo:* é o modelo que conhece o dev e já está pago na conversa. *Na alternativa, um modelo fixo mais forte:* faz sentido no gerente de dois andares (M35), não aqui.
6. **A troca de sistema depois de 2 horas** com o provedor fora, pelo catálogo do dev, avisando o gerente. *Recomendo:* duas horas cobrem as quedas comuns sem trocar à toa. *Na alternativa, nunca trocar sozinho:* um provedor fora por um dia pararia o pedido até alguém ver.
7. **A troca de versão pede a pausa** em vez de esperar 30 minutos e trocar no meio. *Recomendo:* com a nota, a pausa custa uma sessão a mais, e a troca nunca corta um dev no meio de um comando. *Na alternativa, só trocar fora do expediente:* as correções do dia esperariam a noite, e o "Para todos" de 12/dez mostrou o custo de um pedido na base velha.
8. **O supervisor pelo `launchd` do usuário,** com o `KeepAlive` só na saída com erro, instalado por um alvo do `make`. *Recomendo:* é o mecanismo do próprio macOS, sem `sudo` e sem programa novo, e o `systemd` do usuário é o mesmo desenho no Linux. *Na alternativa, um programa de fora (o `supervisord`, o `pm2`):* mais uma dependência para registrar, e nenhum deles sobe com o login sem o próprio `launchd`.
9. **O teto sobe só pela tela,** e o telefone só avisa, aos 80% e aos 100%. *Recomendo:* o telefone é uma porta de fora, e subir o gasto por uma mensagem é o que um telefone roubado faria primeiro. *Na alternativa, um `/teto +N` no telefone:* mais cômodo na rua, com um limite por dia; pode entrar depois do login do M33.
10. **O teto por projeto nasce no M35,** com o mecanismo pronto no M32. *Recomendo:* sem o projeto, não há a quem somar. No M32, o teto do pedido e o do dia passam a pausar e avisar. É um desvio do plano macro, que punha o teto por projeto aqui.
11. **O pedido grande da prova:** o polimento do robô `dependencias` (a tabela em Markdown de verdade, a versão do Python, o `agy`, e os achados do revisor no #15 que valem para o #14), tamanho G, para um dev, com o teto de voltas da sessão baixado para 25 só no dia da prova, para que ele atravesse três sessões de verdade. *Recomendo:* é um trabalho que precisamos, com testes, e o teto baixo garante a medida sem esperar um pedido gigante. *Na alternativa, um pedido naturalmente grande (o quarto apoio da bancada):* mexe no mapa, na arte e na fita, e a fita é paga e nossa.
    *O rascunho da ficha (14/dez), para o usuário escrever como o Camps, num "Para quem" ao Kenji, tamanho G:*
    - **Título:** O polimento do robô dependencias
    - **Descrição:** O robô `dependencias` (tools/robos/dependencias.py) funciona, mas tem arestas. Conserte cada uma com um teste: 1. A saída vira uma tabela Markdown de verdade, que o GitHub mostra em docs/arquitetura/dependencias-externas.md. 2. O Python fixado como "3.14" não é um salto de correção para o "3.14.11": compare só até onde o fixado diz. 3. O agy, sem versões publicadas, aparece como "sem consulta", e não vazio. 4. Confira no código de hoje os achados do revisor no PR da Lívia: o aviso cruzado pela versão, e não só pelo nome; quem puxa cada versão afetada; a indireta sem aviso que não pode sumir; a classe própria antes da herdada; o salto de cada versão direta; o uses: com subpasta; e testes com um componente exclusivo por fonte. Conserte os que valerem.
    - **Aceite:** O make check verde. A tabela regerada pelo make dependencias, com a consulta gravada. Um teste por item. Na devolução, quais achados do revisor valiam e quais não, e por quê.
    - **O teto de voltas:** `hands_turns: 25` na mente do Kenji, no `config/worlds/office-campsverso-04.yaml`, num push antes de escrever a ficha, e tirado depois da entrega. O Kenji, porque escreveu o robô e o Codex com o Astra custa menos que o Claude Code com o Opus.
12. **O teto do M32 é de US$ 15,** cada etapa paga com o seu ok.
13. **O registro nesta ADR-0103.**
14. **O cancelar na parte 1** (pedido na aprovação): o gerente arquiva um pedido em "fazendo", e a sessão em voo para no próximo passo. O "Pausar a sessão" continua na parte 3: a pausa guarda o pedido, e o arquivar o tira.

## 13. Riscos

- **A pausa não chega a tempo:** um harness ignora o `pausar` e bate no teto. *A resposta:* a nota mecânica cobre o caso, e o detector conta a sessão sem nota.
- **O detector dispara à toa,** num pedido que só pede tempo. *A resposta:* a reflexão pode escolher "outro jeito", e os números ficam no `office.yaml`, para ajustar depois da semana útil.
- **O `launchd` sobe sem o ambiente do terminal** (o `PATH`, as chaves do `.env`, o Colima). *A resposta:* o plist leva o `PATH`, o supervisor lê o `.env` como hoje, e o `make conferir` confere o nível 4 antes de instalar.
- **A troca que pede a pausa demora:** a pausa só chega no próximo passo. *A resposta:* o teto da espera continua (30 minutos), e só depois dele a troca segue cortando, com a nota mecânica.
- **O sono no meio de um comando do dev** deixa o espaço num estado estranho. *A resposta:* o espaço é um clone git; a nota diz o que se sabe, e o detector pega a sessão seguinte que não avança.
- **Muita coisa num marco só.** *A resposta:* as partes 4 e 5 andam sem a 3; se o marco crescer, a parte 5 pode virar o M32b sem mudar o "pronto quando", como a parte 6 do M31.

## 14. O que fica para depois

- o teto por projeto em uso: o M35;
- dividir o pedido e trocar o dono sem o gerente: a alçada, no M34 e no M35;
- o `/abrir` que sobe a pilha desligada: no `futuro.md`;
- o `/teto` pelo telefone: depois do login do M33, se fizer falta;
- os tetos por hora, semana e mês em cada lugar que gasta (o revisor, o juiz, a arena): no `futuro.md`, com o que a semana útil mostrar.

## Fontes

- O plano macro da v0.5 (§3) e as ADR-0094, 0098, 0100 e 0101; o `futuro.md` de 12/dez; o diário de 12/dez; o plano do M31.
- O código do `bffaf3b`, lido em 13/dez.
- O `launchd` nesta máquina (macOS 27.0.1): `man launchd.plist` (`KeepAlive` com `SuccessfulExit`, `ExitTimeOut`, `ThrottleInterval`, `EnvironmentVariables`; o `NetworkState` não é mais implementado) e `man launchctl` (`bootstrap`, `bootout`, `kickstart`, `print`), lidos em 13/dez.
- A retomada nas mãos, nas versões travadas: o `resume` e o `fork_session` do `claude-agent-sdk` 0.2.189 (`types.py`) e o `codex exec resume` do Codex 0.174, lidos em 13/dez.
