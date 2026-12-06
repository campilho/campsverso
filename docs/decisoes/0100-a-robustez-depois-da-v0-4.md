# ADR-0100 — Decisões do plano da robustez (depois da v0.4.0)

**Status:** aceita · **Data:** 2026-12-06 · **Marco:** nenhum (o trabalho antes da v0.5)
**Complementa:** `docs/planos/a-robustez-depois-da-v0.4.md`; ADR-0099 (o fechamento da v0.4, decisão 2); ADR-0083 e ADR-0086 (o supervisor); ADR-0096 (o computador do dev); ADR-0098 (o telefone)

## Contexto

A v0.4.0 saiu em 6/dez com três fragilidades escritas nas notas, e a ADR-0099 as pôs antes da v0.5:

- em 6/dez, um supervisor mais novo deu à central do telefone da versão no ar uma opção que ela não conhecia, e o escritório inteiro caiu três vezes até o laço de quedas;
- no dia vivo do M29, o Colima estava desligado, as três sessões dos devs falharam e a mente marcou os pedidos como falhos para sempre;
- o revisor do PR #13 chamou de grave o que o usuário tinha decidido pelo telefone, porque não lê as mãos do pedido.

## Decisão

As oito decisões do plano, aprovadas pelo usuário em 6/dez como recomendado:

1. **A receita dos serviços vem da própria versão.** É o módulo `campsverso_supervisor.receita`, que o supervisor roda com o Python da worktree da versão: os parâmetros vão em JSON pela entrada, só com o `PATH` e o `HOME` no ambiente (nenhuma chave), e os serviços voltam em JSON pela saída, na ordem de subir, cada um com o nome, os argumentos e se é da borda. A receita ignora os parâmetros que não conhece e usa o padrão dos que faltam. Uma versão sem a receita usa a embutida no supervisor. Uma receita que falha impede a subida, e na fumaça a versão é recusada.
2. **Um serviço da borda que cai sobe sozinho, e a guarda de orçamento fica no núcleo.** A borda é a central do telefone, o publicador e cada mente; o núcleo, o resto. Depois de 3 quedas em 10 minutos, o serviço fica fora até a próxima subida da pilha, com o passo `servico_fora` no diário, o alerta nas telas e o alarme no telefone, menos o da própria central.
3. **Quando falta uma dependência, o escritório sobe e avisa.** O que falta vira alerta nas telas e alarme no telefone, e os dois avisam também quando volta (os passos `faltou` e `voltou_a_ter`). O token do bot que falta é só um alerta leve, sem alarme.
4. **O supervisor tenta ligar o Colima uma vez,** só no Mac e só com o perfil `campsverso`, e espera até 3 minutos.
5. **A mente tenta de novo o pedido depois de um erro de infraestrutura,** com espera, e o alarme vem só do supervisor.
6. **As mãos vão no corpo do PR público,** só a pergunta, as opções, a resposta e por onde ela veio, e no pedido ao revisor só quando existem: um pedido sem mãos dá o mesmo prompt de antes, e as fitas e a calibração continuam valendo.
7. **A frase velha das instruções do revisor** ("um modelo Claude") fica para depois, no `futuro.md`, para este trabalho não chamar a API.
8. **A prova no vivo,** desligando o Colima e derrubando a central, fora do expediente e com o ok do usuário na hora.

### O que mudou na implementação

- **O alerta é uma mensagem nova, e não um `notice.v2`.** O plano pedia o `realtime.notice.v2` com o tipo `alerta`. Um valor novo no enum é mudança incompatível, o `welcome.v1` aponta para o `notice.v1`, e o alerta não é um aviso de um instante: é um estado, que fica na faixa até sair. Ficou a mensagem `campsverso.realtime.alerts.v1`, com a lista inteira dos alertas de agora (até 32; cada um, uma chave e o texto), e o `alerts` opcional no `welcome.v1`. O supervisor manda pelo `POST /alerta` do gateway, com as guardas do `/aviso`; o texto nulo apaga a chave. Na faixa, a troca, a queda, a versão nova e a volta passam na frente do alerta, porque dizem mais naquela hora; a espera por uma versão nova, que só informa e dura até 35 minutos, fica atrás dele.
- **O serviço da borda sobe de novo na volta seguinte do ciclo** (até 60 segundos), e não com a espera de 10, 30 e 90 segundos do plano. O ciclo já olha os processos a cada volta, e a janela de 3 quedas em 10 minutos faz o papel da espera crescente.
- **A receita diz também do que a versão precisa** (a lista `needs`), lida da configuração dela: o motor do Docker e a imagem quando o mundo tem `computador: true`, a chave de cada mente pelo modelo dela, as das mãos e do revisor como leves (sem uma delas, o dev usa outro sistema e o PR abre sem revisão), o arquivo da chave do App e o token do bot, também leve. O supervisor confere só se a chave está no ambiente, sem ler o valor. Uma receita que não sabe dizer vira a linha `sem_conferencia`, e o escritório segue.
- **A conferência roda a cada volta do ciclo** (60 segundos), e não "ao subir, na fumaça e antes de cada troca". A volta cobre a subida, a troca e o reinício, porque a pilha nova recebe de novo os alertas do que falta, sem outra linha no diário. A fumaça não confere: ela roda sem as mentes e sem o publicador.
- **A tentativa de ligar o motor é a linha `ligou_o_motor`,** com `ok`. O alerta da falta sai antes dela, e o da volta logo depois, então o celular conta a história inteira.
- **O texto do alarme vai na linha do diário.** O supervisor escreve o texto nas linhas `servico_fora`, `faltou` e `voltou_a_ter`, e a central do telefone manda esse texto. A tela e o celular dizem a mesma coisa, sem a central conhecer os nomes dos serviços.
- **A versão sem a receita deixa a linha `receita_embutida`** a cada subida da pilha, como o plano pedia: a `64da067` e as de antes. O ensaio com um supervisor de verdade, num clone, trocou da `64da067` para uma versão com a receita, depois para uma cuja receita dava ao gateway uma opção que o código do supervisor não conhece, e voltou para a `64da067`, sempre com o passo `trocou`.

- **A mente espera em minutos do mundo:** depois de 2, 5, 10 e 15, e daí a cada 15. Só o `ComputerError` (o computador não ligou ou não respondeu) conta como infraestrutura; o dev diz na conversa só na primeira falha de cada pedido e não grava a sessão que não abriu na memória.
- **O publicador lê as mãos num consumidor próprio** (`codehost-<mundo>-hands`, só `office.hand.>`), e não no dos pedidos com o filtro maior: um consumidor novo começa do início do stream, e o dos pedidos publicaria de novo as entregas antigas. O corpo do PR leva as mãos que chegaram até a entrega; a revisão lê as do pedido na hora de revisar. Uma resposta da mente do gerente diz "a mente do gerente", e não "o gerente". Sem mãos, o hash do pedido ao revisor é o mesmo do `64da067`, e um teste o fixa.

## Consequências

- Um supervisor mais novo ou mais velho que a versão no ar continua falando com ela. A regra de operação de 6/dez (não reiniciar o supervisor com uma opção nova antes da versão que a conhece) deixa de valer com o supervisor novo no ar.
- A queda da central, do publicador ou de uma mente não derruba mais o escritório; a de um serviço do núcleo continua derrubando, com o laço de quedas.
- O escritório pode estar no ar faltando uma parte, e as telas e o celular dizem qual.
- O supervisor ganha a primeira dependência do sistema operacional que ele mesmo liga (o Colima).
