# Plano: os três consertos de robustez, depois da v0.4.0

*Proposto em 6/dez/2026, à noite, logo depois da tag `v0.4.0`. É o primeiro trabalho que a ADR-0099 (decisão 2) pôs antes da v0.5: os três itens das notas que deixam o escritório vivo frágil. Não é um marco: não tem criação de dev e não chama a API. As decisões vão numa ADR curta (a 0100) depois do ok.*

**Aprovado em 6/dez/2026, com as oito decisões como recomendado (ADR-0100).** Duas coisas mudaram na implementação, registradas na ADR: o alerta das telas virou a mensagem nova `realtime.alerts.v1`, e não um `notice.v2` (§2, "A tela ganha um tipo de aviso"); e o serviço da borda sobe de novo na volta seguinte do ciclo, até 60 segundos, sem a espera de 10, 30 e 90 segundos (§1).

**Feito em 6/dez/2026:** no `origin/main` desde o `87d51ba`, com o supervisor novo no escritório vivo às 20:13 e a prova no vivo (o Colima e a central) logo depois, no diário de 6/dez.

## O que deu errado, e onde mora

1. **O supervisor e a versão no ar falam línguas diferentes.** O supervisor monta a linha de comando de cada serviço pelo código dele (`ProcessStack.start`, em `services/supervisor/.../stack.py`), e o serviço roda o código da versão no ar. Em 6/dez, a central do telefone do `2dc792e` recebeu a opção nova `--archive-dir` e saiu no erro. Pela regra de hoje, qualquer processo morto reinicia o escritório inteiro (`Supervisor._restart`, em `cycle.py`). Foram três reinícios até o laço de quedas, e o alarme chegou 6 minutos depois, já sem motivo.
2. **As dependências ninguém confere.** No dia vivo do M29, o Colima estava desligado. O supervisor subiu o mundo 04, que pede o computador do dev, e as três sessões falharam na hora (`docker network create`). A mente marcou os três pedidos como falhos para sempre: o conjunto `failed` da `OfficeMind`, em `services/controller-runner/.../office_mind.py`. Só um reinício manual os devolveu.
3. **O revisor não lê as mãos.** O revisor do PR #13 chamou de grave o que o usuário tinha decidido pelo telefone. O publicador (`services/codehost`) escreve o corpo do PR e monta o pedido ao revisor só com o título, a descrição, o aceite e o diff (`_body` em `service.py`, `review_request` em `reviewer.py`). As mãos ficam nos fatos `office.hand.*`, no stream `world`, que o publicador já lê.

## 1. O supervisor fala a língua da versão

- **A receita dos serviços sai da própria versão.** O que hoje está em `ProcessStack.start` vira uma função pura numa receita (`campsverso_supervisor.receita`): ela recebe os parâmetros da pilha e devolve a lista dos serviços, cada um com o módulo, as opções e se leva o mundo.
  - O supervisor roda a receita com o Python do slot (`<slot>/.venv/bin/python -m campsverso_supervisor.receita`), com os parâmetros em JSON na entrada e os comandos em JSON na saída.
  - Os parâmetros são sempre todos os que o supervisor conhece. A receita ignora os que não conhece e usa o padrão para os que faltam, e assim um supervisor mais novo ou mais velho que a versão continua falando com ela.
  - Uma versão sem a receita, como as de antes deste conserto, usa a receita embutida no supervisor, como hoje, com uma linha no diário. É o caso da volta para uma versão velha.
- **Um serviço da borda que cai não derruba o escritório.**
  - **O núcleo:** o NATS, o kernel, a percepção, o controlador, os ajudantes, o gateway, o arquivador e a guarda de orçamento. Sem a guarda, as mentes gastariam sem teto. Se um deles cai, o escritório reinicia inteiro, como hoje, com o laço de quedas.
  - **A borda:** a central do telefone, o publicador e cada mente. Se um deles cai, sobe de novo só ele, com espera crescente (10 s, 30 s, 90 s). Depois de 3 quedas em 10 minutos, ele fica fora até a próxima troca ou reinício, e isso vira aviso na tela e alarme no telefone. A queda da própria central só vai para a tela.
  - O diário ganha os passos `servico_caiu` e `servico_fora`, e a central, o alarme de `servico_fora` (texto fixo, sem modelo).
- **Os testes:**
  - a receita, como função pura;
  - o ciclo com um serviço da borda que cai e outro do núcleo;
  - a pilha de processos com um slot que tem a receita e outro sem ela;
  - o ensaio do supervisor com um repositório local (`--sem-ci`): uma versão nova com uma opção nova num serviço, e a volta para uma versão sem receita.

## 2. As dependências antes de subir

- **O supervisor confere o que o mundo pede** ao subir, na fumaça e antes de cada troca, e de novo a cada volta do ciclo enquanto faltar algo:
  - o motor do Docker e a imagem do computador (`campsverso-computador:atual`), quando o mundo tem `computador: true`;
  - as chaves das mentes e das mãos que o mundo e o `--mind` usam (`ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`). Só confere se a chave está no ambiente, sem ler nem registrar o valor;
  - a chave do App do publicador, que é o arquivo do `--key`;
  - o token do bot. Sem ele, a central só espera: o supervisor dá um aviso leve, sem alarme.
- **O que faltar vira aviso, e o escritório sobe mesmo assim.** A sala, o quadro e o telefone funcionam sem o computador do dev. O diário ganha `faltou` e `voltou_a_ter`, com o nome da dependência. A tela recebe o aviso e o telefone, o alarme. Quando a dependência volta, os dois avisam também.
- **O Colima liga sozinho.** Quando o motor não responde, no Mac, e o perfil `campsverso` existe, o supervisor tenta uma vez `colima start --profile campsverso` e espera até 3 minutos. Se o motor não voltar, fica o aviso, e o supervisor não tenta de novo até o próximo reinício dele.
- **A mente não desiste de um pedido por falta de infraestrutura.**
  - Um erro do computador (o `ComputerError`) ou do motor não marca o pedido como falho. O dev diz uma vez na conversa que a oficina está fora e tenta de novo depois de 2, 5, 10 e 15 minutos, e daí a cada 15 minutos, durante o expediente.
  - O alarme no telefone vem só do supervisor, para não haver duas fontes de alarme.
  - Os outros erros da sessão seguem como hoje.
- **A tela ganha um tipo de aviso.** O `realtime.notice.v1` só conhece `troca`, `espera` e `volta`, e um valor novo no enum é mudança incompatível (`make compat`). Vira `realtime.notice.v2`, com o tipo `alerta` (o que falta e o serviço fora), mais os exemplos e o CHANGELOG. O gateway e a tela trocam juntos, porque sobem da mesma versão.
- **Os testes:**
  - a conferência, com um motor falso, um ambiente sem chave e um arquivo de chave que falta;
  - o ciclo com uma dependência que falta e volta;
  - a mente com um computador que falha duas vezes e depois funciona;
  - o aviso `alerta` na tela, no teste do navegador.

## 3. O revisor lê as mãos

- **O publicador guarda as mãos do pedido.** Ele lê `office.hand.raised`, `office.hand.answered` e `office.hand.expired` no stream `world`, que já lê, e guarda as mãos no estado de cada pedido. O NATS não muda: as mãos são fatos `world`.
- **O corpo do PR ganha "As dúvidas no caminho".** Cada mão leva o dev, a pergunta, as opções e a resposta, com quem respondeu e por onde: "o gerente, pelo quadro" ou "o gerente, pelo telefone". Uma mão que venceu leva "ninguém respondeu; seguiu por …". O PR é público, então vai só o que já é do pedido, sem nada do celular além de "pelo telefone".
- **O revisor recebe as mãos junto com o pedido,** numa seção "As decisões do gerente no caminho", com uma frase dizendo que elas valem como parte do pedido e não são defeitos.
  - As instruções do sistema não mudam, e um pedido sem mãos dá o mesmo prompt de hoje. As fitas do revisor e a calibração continuam valendo, sem regravar.
  - O `make revisar PR=N` lê as mãos do mesmo estado.
- **Os testes:**
  - o corpo do PR com uma mão respondida pelo quadro, uma pelo telefone e uma vencida;
  - o pedido ao revisor com e sem mãos (sem mãos, o mesmo hash de hoje);
  - o publicador com os fatos das mãos chegando antes e depois da entrega.

## 4. Ordem, conferência e custo

1. **O supervisor fala a língua da versão** (§1). É o mais perigoso, e o §2 usa os mesmos passos do diário.
2. **As dependências** (§2).
3. **O revisor lê as mãos** (§3).
4. **A conferência:**
   - o `make check` completo, o `make ui-e2e`, o `pyright` do Linux e a varredura das palavras proibidas;
   - o push, com o seu ok, e a troca do escritório vivo.
5. **O supervisor novo no ar.** O supervisor roda do código da worktree, e não do slot. A ordem segura:
   - primeiro o push e a troca, com o supervisor de hoje. A versão nova aceita as opções de hoje, porque as novas têm padrão;
   - depois, com o seu ok, o reinício do supervisor para carregar o código novo. Antes dele, confiro se o comando de algum serviço mudou, como a regra de 6/dez pede.
6. **A prova no vivo,** com o seu ok, à noite, fora do expediente:
   - desligar o Colima e ver o aviso na tela, o alarme no celular e o Colima voltando sozinho;
   - derrubar a central do telefone e ver só ela subir de novo.

Uma entrada no diário e um commit por assunto. **Custo:** nenhuma chamada de API. **Tempo:** umas 5 a 7 horas de Claude Code.

## 5. Decisões

1. **A receita dos serviços vem da própria versão:** um módulo dela, rodado pelo Python do slot, com a receita embutida para as versões velhas. As outras opções:
   - uma lista declarativa (YAML) das opções de cada serviço. É mais simples, mas a lógica de hoje (as mentes, a chave, o telefone só na pilha viva) não cabe bem num arquivo de dados;
   - o supervisor se reiniciar pela versão nova a cada troca. Isso resolve tudo, mas o supervisor passa a trocar a si mesmo, e uma versão ruim levaria junto quem faz a volta.

   *Recomendação: a receita da versão.*
2. **Um serviço da borda que cai sobe sozinho, e a guarda de orçamento fica no núcleo.** *Recomendação: sim.*
3. **Quando falta uma dependência, o escritório sobe e avisa,** em vez de não subir. *Recomendação: subir e avisar. A sala sem o computador ainda serve, e o aviso some quando a dependência volta.*
4. **O supervisor tenta ligar o Colima uma vez** quando o motor não responde. *Recomendação: sim, só no Mac e só com o perfil `campsverso`.*
5. **A mente tenta de novo o pedido depois de um erro de infraestrutura,** com espera, e o alarme vem só do supervisor. *Recomendação: sim.*
6. **As mãos vão no corpo do PR público,** só a pergunta, as opções, a resposta e por onde ela veio. *Recomendação: sim. É o registro da decisão junto do código que ela mudou.*
7. **A frase velha das instruções do revisor.** Ele ainda diz que "quem escreveu a entrega foi … um modelo Claude", e desde o Kenji isso não vale sempre. Corrigir muda o prompt de todas as revisões e pede regravar a calibração, até US$ 1. *Recomendação: deixar para depois, no `futuro.md`, para este bloco não chamar a API.*
8. **A prova no vivo,** desligando o Colima e derrubando a central por uns minutos. *Recomendação: sim, fora do expediente (à noite ou no fim de semana), com o seu ok na hora.*
