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

## Consequências

- **Contratos novos:** a sessão aberta e fechada, o pedido travado e a reflexão, e o estado `travado` no pedido. O `archived.v1` não muda: o arquivar em "fazendo" usa o mesmo fato.
- **A mente perde o estado próprio:** o `failed`, as tentativas e a contagem das sessões saem da memória do processo e passam a vir da visão.
- **O nosso harness ganha os mesmos tetos das outras mãos** (80 voltas, US$ 4, 45 minutos).
- **A fita do escritório é gravada de novo** na parte 3, com o ok do usuário.
- **O que o usuário faz:** o ok de cada etapa paga e de cada push, o pedido da prova escrito como o Camps, a prova do sono (fechar a tampa) e a semana útil sem terminal.
