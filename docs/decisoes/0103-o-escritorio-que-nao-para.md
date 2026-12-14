# ADR-0103 — O escritório que não para: o pedido em várias sessões, a trava, o sono, o supervisor pelo `launchd` e o teto que pausa (decisões do plano do M32)

**Status:** aceita · **Data:** 2026-12-13 · **Marco:** M32
**Complementa:** `docs/planos/m32-o-escritorio-que-nao-para.md`; ADR-0083 e ADR-0086 (o supervisor e a troca); ADR-0089 e ADR-0093 (as mãos); ADR-0098 (o telefone e as travas); ADR-0100 (a conferência ao subir); ADR-0101 (o plano macro da v0.5, §3)

## Contexto

O M32 é o segundo marco da v0.5 (ADR-0101): o pedido que atravessa sessões, o Mac que dorme, o supervisor que sobe sozinho e o teto de gasto.

O levantamento de 13/dez, no código do `bffaf3b`, achou o que pesa nas decisões:
- **a sessão termina com `done` e um motivo em texto livre,** e tudo o que não é entrega vira o mesmo destino: o pedido volta depois de 10, 30 e 60 minutos, até três vezes. Nada passa de uma sessão para a outra de propósito, e o estado do trabalho vive na memória do processo;
- **não existe um pedido "travado", e um pedido em "fazendo" não se arquiva nem se para.** Em 12/dez, um pedido escrito errado ficou com o Tiago em "fazendo" sem jeito de cancelar;
- **dois defeitos:** o freio do teto do pedido não se solta (`_stop`), e o pedido que falhou pode sair "entregue" sem patch;
- **o supervisor trava o laço durante a troca,** troca no meio da sessão depois de 30 minutos, não sabe que o Mac dormiu e mora numa aba do terminal;
- **o Claude Code e o Codex sabem retomar uma conversa** (`resume`); o Antigravity não diz, e o nosso harness não sabe.

O usuário aprovou o plano em 13/dez, com as 13 decisões como recomendadas. Na mesma mensagem perguntou se o marco traria um jeito de cancelar um pedido dado errado. O cancelar entrou na parte 1 (decisão 14).

## Decisão

1. **A continuação é uma sessão nova com a nota de passagem,** e não a retomada da conversa do harness: vale para as quatro mãos, a nota é um fato do mundo, e a troca de sistema no meio do pedido continua possível.
2. **Os freios e o detector de trava ficam no kernel,** pelas ações `abrir_sessao` e `fechar_sessao`, com fato a cada recusa (`office.limit.reached.v1`).
3. **Os números:** 8 sessões e 3 reflexões por pedido, "tentar de outro jeito" no máximo 2 vezes, e a sessão sem mudança recusada (salvo depois de uma mão respondida ou de uma interrupção). Os números ficam no `office.yaml`.
4. **As saídas da reflexão no M32:** tentar de outro jeito, perguntar, estacionar (o estado novo `travado`) e devolver. Dividir o pedido e pedir outro dev viram uma mão ao gerente.
5. **A reflexão pelo modelo da mente do dev,** numa chamada com uma ferramenta só; se falhar, o pedido é estacionado.
6. **A troca de sistema depois de 2 horas** com o provedor fora, pelo catálogo do dev, avisando o gerente.
7. **A troca de versão pede a pausa** em vez de esperar 30 minutos e trocar no meio; o teto da espera continua, e só depois dele a troca corta, com a nota mecânica.
8. **O supervisor pelo `launchd` do usuário,** com o `KeepAlive` só na saída com erro (`SuccessfulExit` falso), instalado por `make escritorio-instalar`; no Linux, a unidade do `systemd` do usuário.
9. **O teto sobe só pela tela;** o telefone avisa aos 80% e aos 100%.
10. **O teto por projeto nasce no M35,** com o mecanismo pronto no M32. No M32, o teto do pedido e o do dia pausam e avisam, em vez de desligar as mentes. É um desvio do plano macro.
11. **O pedido grande da prova:** o polimento do robô `dependencias`, tamanho G, para um dev, com o teto de voltas da sessão baixado para 25 só no dia da prova.
12. **O teto do M32 é de US$ 15,** cada etapa paga com o ok do usuário.
13. **O registro nesta ADR.**
14. **O cancelar vem na parte 1:** o gerente arquiva um pedido em "fazendo". O kernel aceita, a sessão em voo daquele pedido para no próximo passo, e a entrega que chegar depois é recusada. O "Pausar a sessão" da parte 3 é outro freio: ele guarda o pedido, com a nota, e o arquivar o tira do quadro.
15. **Como a parte 2 ficou (13/dez).**
    - As ações da decisão 2 se chamam `open_session` e `close_session`: os ids ficam em inglês, como os das outras ações.
    - O fechamento é uma ação própria (1 s, sem interrupção). A entrega, a mão ou a fala só saem depois de a foto mostrar a sessão fechada.
    - Os jeitos de terminar são cinco: `pronto`, `mao`, `pausa`, `interrupcao` e `falha`.
      - A `pausa` é o `pausar` do dev, com a nota dele, ou um teto da sessão, com a nota mecânica que a mente escreve: o motivo, os arquivos do diff, os últimos testes e o resumo das mãos.
      - A `interrupcao` é o que vem de fora: o computador do dev fora do ar, o provedor do modelo fora do ar (o 429, o 5xx, a conexão e o tempo, vistos pela porta das mãos ou pela sessão do nosso harness), o teto de gasto do pedido, a mente desligada e a sessão que ficou aberta quando a mente reiniciou.
    - A interrupção não conta como falha nem zera as falhas seguidas.
    - As esperas ficam assim:
      - depois de uma falha, 10, 30 e 60 minutos do mundo, e na quarta falha seguida o dev para e diz;
      - depois de uma interrupção, 1, 2, 5, 10 e 30 minutos, e daí a cada 30, com uma fala só, na primeira.
    - As contagens (as sessões, as falhas e as interrupções seguidas, o bloqueio) ficam no pedido, no kernel. A mente guarda só a hora de cada espera, que recomeça depois de um reinício.
    - Um fechamento recusado pelo kernel volta só com o essencial (o pedido, a sessão e o jeito), para não se repetir para sempre.
16. **Como a parte 3 ficou (13/dez).**
    - O detector roda no kernel a cada fechamento, sem modelo. Três sinais, nesta ordem:
      - `mesmo_erro`: a falha com a mesma assinatura (o jeito, o motivo e os testes) pela terceira vez seguida;
      - `sem_mudanca`: a falha ou a pausa que não mudou o diff nem passou um teste a mais (basta uma sessão, e não duas seguidas, como no plano: o freio da parte 2 já recusa a sessão seguinte);
      - `falha`: o resto das falhas.
      - O `pronto`, a mão e a interrupção nunca disparam. A interrupção não conta nem zera a assinatura. O sinal dos 80% do gasto fica para a parte 5.
    - Disparado, o pedido ganha a `trava`, e a sessão seguinte é recusada até a reflexão. A reflexão é a ação `reflect` do dev, que conta no pedido e limpa a `trava`.
      - O `outro_jeito` põe o caminho na nota e solta o freio da mudança; a terceira vez é recusada, com o fato da trava `outro_jeito_por_pedido`.
      - O `perguntar` solta o freio, e a mente levanta a mão logo depois, com a pergunta que veio na reflexão.
      - O `estacionar` e o `devolver` levam o pedido a `travado`. O devolver também estaciona: o gerente lê o porquê e decide.
      - Se a chamada falha ou a resposta não serve, a mente estaciona com o motivo mecânico. Uma recusa do kernel também vira estacionar, sem chamar o modelo de novo. A chamada é registrada com o propósito `stuck`.
    - Uma trava depois das 3 reflexões estaciona direto (`reflexoes_por_pedido`). O máximo de 8 sessões também estaciona, em vez de recusar e deixar o pedido em "fazendo"; a mão não conta para isso.
    - O `travado` guarda o dono e a nota, e cancela a mão aberta, como o arquivar. O soltar (`release_ticket`, no quadro) o põe em "a fazer" sem dono, recomeça as contas (as sessões contam a partir de `sessoes_base`; as reflexões, os outros jeitos e as falhas voltam a zero) e leva o comentário do gerente ao dev. O arquivar também vale para o `travado`.
    - O "Pausar a sessão" (`pause_ticket`, no quadro) e o `/pausar <nome>` do telefone (o comando `session.pause.v1`) fazem a mesma coisa: sem sessão aberta, o pedido estaciona na hora; com ela, o pedido ganha a `pausa_pedida`, a mente para as mãos no próximo passo e fecha com a `pausa` e a nota mecânica, e o kernel estaciona no fechamento. O `pronto` que chega depois da pausa pedida entrega mesmo assim.
17. **Como a parte 4 ficou (13/dez).**
    - **A pausa da troca vai por sinal.** O supervisor manda o `SIGUSR1` às mentes que a receita marca com `pause`. O controlador passa o sinal à mente, que para as mãos no próximo passo e fecha a sessão. O fechamento é uma `interrupcao`, com o motivo "o escritório vai trocar de versão" e a nota mecânica, para não disparar a trava. Nenhuma sessão nova abre até a troca. O gerente de mente também recebe o sinal e o ignora.
    - **"Ocupado" na troca é ter uma sessão aberta,** e não o pedido em "fazendo". Um pedido travado ou esperando uma mão não segura a troca.
    - **O laço do supervisor não trava.** A volta roda numa tarefa própria. Enquanto ela espera a pausa ou testa a versão nova na cópia, o supervisor continua vigiando a pilha no ar: a queda de um serviço e o que falta voltam a ser atendidos. O `Ctrl+C` (ou o `SIGTERM` do `launchd`) antes da troca a cancela (`troca_cancelada` no diário). Durante a troca, ele espera ela terminar (`parada_espera_a_troca`).
    - **O sono no diário.** A cada volta, o supervisor compara o salto do relógio de parede com o do monotônico, que não anda enquanto o Mac dorme. Uma diferença de mais de 2 minutos escreve `dormiu` (com a hora estimada em `since`) e `acordou` (com os minutos). O que falta é conferido na mesma volta, e as telas recebem um aviso, que sai sozinho em 10 minutos.
    - **A base nova na abertura.** Ao abrir a sessão seguinte de um pedido, a oficina traz o espaço para o commit do repositório de agora, com o trabalho do dev por cima (`git stash`, o checkout e o `stash pop`). Se a trava do Python mudou, a `.venv` é montada de novo. Num conflito, tudo volta à base velha, como estava, e a sessão diz isso ao dev. Vale para a oficina da máquina e para o computador do dev.
    - **O telefone sem rede espera.** O erro de rede ou um 5xx da linha marca a mensagem como "sem linha". Ela espera com a espera dobrando até 5 minutos, sem gastar as tentativas, e só é largada depois de 24 horas. A recusa de verdade (um 400) segue a regra de antes.
    - **O serviço.** O `make escritorio-instalar` escreve o agente do `launchd` (`local.campsverso.escritorio`) ou a unidade do `systemd` do usuário, com o `PATH` achado na hora da instalação, e o carrega. Ele recusa a instalação se já houver um escritório na porta 8765. Com `--servico`, uma configuração errada sai com 0, para o serviço não voltar em laço. Outras escolhas:
      - o `ProcessType` é `Interactive`, porque sem ele o macOS freia a CPU e o disco do job, e o mundo anda a 250 ms;
      - o `ExitTimeOut` é de 180 s, para a parada em ordem;
      - o `ThrottleInterval` é de 30 s.
    - **O `make conferir`** mostra o serviço no nível 4, como item opcional.
18. **Como a parte 5 ficou (13/dez, decidido sem o usuário, que pediu para eu decidir e registrar).**
    - **O pedido no teto de gasto é estacionado pelo próprio dev.** O kernel não vê o gasto (é a guarda que soma), então a ação nova `park_ticket` é do dev. Ela vale só sem sessão aberta e com um freio de fora da lista fechada (hoje, só `teto_do_pedido`). O pedido vai a `travado` com o motivo e o fato `office.limit.reached.v1` (`teto_do_pedido`, `estacionou`). A sessão em voo para no próximo passo e fecha como `interrupcao` ("o teto de gasto do pedido"); o dev estaciona na decisão seguinte, uma vez. Para seguir, o gerente sobe o teto do pedido na tela do operador e solta o pedido. Soltar sem subir o teto faz o dev estacioná-lo de novo, quando o pegar.
    - **O `why` do pedido estacionado no teto é `estacionar`,** com o teto escrito no motivo. Um valor novo no enum do `ticket.parked.v1` seria incompatível e pediria um `v2` e a leitura das duas versões na tela. A trava `teto_do_pedido` no `make travas` diz o resto.
    - **O sinal de 80% no detector de trava ficou de fora.** Ele também pedia um valor novo no enum (`ticket.stuck.v2`). Com o teto que estaciona a 100% e o aviso dos 80% no telefone, o humano sabe antes, e o kernel para no teto. Fica no `futuro.md`, se a semana útil mostrar falta.
    - **O teto do dia e o total param só as sessões** (`budget.on_exceeded: pause_sessions`, valor novo, nos mundos 02, 03, 04 e demo). A mente não desliga: a sessão em voo fecha como `interrupcao` ("o teto de gasto do dia" ou "total"), nenhuma sessão nem reflexão abre, a revisão da manhã espera, e o dev diz uma vez. A conversa com o gerente segue, com o fusível de respostas de sempre. O `mind_off` continua valendo para quem o escolher.
    - **O telefone avisa aos 80%** pelo campo novo `near` do sinal da guarda (os tetos em 80% ou mais, sem estourar). O aviso diz o gasto, o teto e o que dá para fazer: subir o teto pela tela e o `/parar`, ou, no pedido, pausar pela ficha. **Aos 100%,** o texto diz o que aconteceu (as sessões paradas, ou o pedido estacionado) e como seguir. O teto continua subindo só pela tela (decisão 9).
    - **O escopo de projeto não entrou na guarda nem nos contratos.** O plano o queria "existindo, sem uso"; sem o projeto, seria código morto. Nasce no M35, com o projeto.
    - **O `make medida`** lê o arquivo e o diário do supervisor: por pedido (as sessões e o jeito de cada uma, as travas e as reflexões, as mãos e quem respondeu, as devoluções, o que o gerente fez, o custo e o tempo da primeira sessão ao fim) e por dia (com as trocas, as quedas e o sono do Mac). **O `make travas`** ganha a pausa e o soltar do gerente nos freios. No teto que não pausa o mundo, o desfecho passa a ser `seguiu`, e não `rotina`; no teto do pedido da guarda, `estourou`, e não `largou`.
19. **O dia 14/dez.** O supervisor do escritório vivo virou serviço do `launchd` (o passo 21, com o ok do usuário), e o instalar só tira o agente de antes quando ele existe. Arquivar um pedido passou de 6 para 2 segundos: o gerente ainda vai ao quadro, mas arquivar vinte não prende quem opera. E o teto de voltas de uma sessão das mãos ganhou uma chave opcional na mente do mundo (`hands_turns`), para a prova do pedido grande (a decisão 11); sem ela, vale o da porta, 80.

## Consequências

- **Contratos novos:** a sessão aberta e fechada, o pedido travado e a reflexão, e o estado `travado` no pedido. O `archived.v1` não muda: o arquivar em "fazendo" usa o mesmo fato.
- **A mente perde o estado próprio:** o `failed`, as tentativas e a contagem das sessões saem da memória do processo e passam a vir da visão.
- **O nosso harness ganha os mesmos tetos das outras mãos** (80 voltas, US$ 4, 45 minutos).
- **A fita do escritório é gravada de novo** na parte 3, com o ok do usuário.
- **O travado fica na aba "Fazendo" do quadro,** com a marca "travado" na ficha e o contador em vermelho: com uma quinta aba, os nomes das abas não cabiam (13/dez), como no arquivado de 6/dez. A ficha aberta mostra o carimbo "Travado", o porquê, o próximo passo da nota e os botões "Soltar" e "Arquivar". A conversa mostra a pausa pedida, a trava, a reflexão e o pedido estacionado.
- **O que o usuário faz:** o ok de cada etapa paga e de cada push, o pedido da prova escrito como o Camps, a prova do sono (fechar a tampa) e a semana útil sem terminal.
