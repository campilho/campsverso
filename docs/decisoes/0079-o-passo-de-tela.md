# ADR-0079 — O passo de tela e o passo começado

**Status:** aceita · **Data:** 2026-11-15 · **Marco:** M23
**Complementa:** ADR-0078 (o escritório, o andar sem pulo); ADR-0057 (o tick adiantado e o andar); ADR-0072 (a ficha do avatar, o `speed`)

## Contexto

Na primeira partida do usuário no escritório, a 72×, o personagem "flutuava até o destino" e "dava uma enroscada". O dev parecia sumir da sala.

O kernel andava no relógio do mundo: 1,2 tile por segundo simulado, o passo de uma pessoa. A 1× é isso mesmo. A 72× vira 86 tiles por segundo na tela, e o dev cruza a sala num décimo de segundo. Nenhum desenho deixa isso bonito: a ação de andar acaba antes de a animação dar um passo.

A tela do jogador não tinha botões de velocidade no escritório. O escritório vivo anda no relógio de São Paulo, mas o sandbox roda a 72× para ver o dia inteiro.

## Decisão

1. **O passo de tela.**
   - Um cartucho pode declarar o andar em tiles por segundo na tela (`set_screen_tiles_per_second`), em vez de tiles por minuto do mundo.
   - O kernel converte pela escala do momento. O passo por tick é o passo de tela vezes os segundos do tick, dividido pela escala.
   - O escritório anda 4 tiles por segundo na tela. A 1× são 8 tiles num tick de 2 s. A 72× é um tile a cada 9 ticks, e andar até o quadro custa uns 2 minutos do mundo, como nos jogos de fazenda.
   - A fazenda não muda: segue andando no relógio do mundo.
2. **Continua determinístico.**
   - A escala é estado do kernel. Ela muda por comando gravado no diário, vai no snapshot e volta no replay.
   - No modo máximo, vale a última escala, que o relógio guarda.
   - O que muda é que o tempo de andar, no mundo, depende da escala. No escritório isso pesa pouco: os blocos de trabalho são de minutos, e andar é raro.
3. **O passo começado termina.**
   - Antes, um andar trocado no meio de um tile voltava o avatar para o tile de trás. No relógio do mundo isso quase não acontecia. Com o passo de tela, a 72× um tile leva 9 ticks, e a seta segurada troca o destino a cada 7: o avatar não saía do lugar.
   - Agora, quando um andar substitui outro no meio de um passo, o andar novo parte do tile em que o avatar está entrando, no tick em que chega nele.
   - A interrupção marca o avatar nesse tile (`move_interrupted`), para a tela não puxá-lo para trás.
   - Se o destino novo é esse mesmo tile, o kernel aceita e o avatar para ali. Antes, recusava com `already_there`, e o andar antigo seguia.
   - O `depart_tick` do `world.entity.moved.v1` pode vir depois do tick em que a ação foi aceita. O formato do contrato não muda.
4. **A tela.**
   - A animação de andar segue o desenho, e não a ação. Quem se mexe na tela anda, com uma folga de 120 ms entre dois passos do teclado.
   - O sandbox do escritório mostra ao jogador os botões 1×, 6×, 24× e 72×. O escritório vivo (`make escritorio`) não mostra nenhum, porque o gateway dele não aceita o relógio do jogador.
5. **O aviso do almoço.** O dev-script diz "Vou almoçar. Volto à uma." nos dois minutos antes de sair, para o gerente se ele estiver na sala, ou para a sala.

## Consequências

- **O que fica bom:** o andar fica igual a 1×, 6×, 24× e 72×. O sandbox do escritório passa a servir para ver o dia e para mostrar o escritório.
- **O que fica a conferir:** um replay a uma escala diferente da gravada não muda o passo, que vem do trajeto gravado. O replay de um dia num aparelho à parte (o Companion de `docs/design`) vai precisar do mesmo cuidado quando chegar.
- **O que não muda:** os controladores que andam no meio do caminho e trocam de ideia passam a terminar o passo antes de virar. Na fazenda o passo por tick é inteiro, então nada muda lá.

## Adendo (5/dez): o andar na troca de escala e o teto de 72×

No sandbox do demo com o telefone (o passo 7 do M29), o usuário passou a noite a 720× e pôs 1× quando os devs chegaram. Achou dois defeitos, e os dois vinham do passo de tela.

**O andar em curso guardava a escala em que começou.**
- O kernel converte o caminho em ticks no momento em que o andar começa. Às 9h, os quatro chegaram e começaram a andar a 72×; três segundos depois, a escala foi a 1×.
- Os andares seguiram com os ticks de 72×. A caminhada de 18 tiles do gerente (1.296 ticks, 4,5 s na tela a 72×) levou 5,4 minutos a 1×; a do Kenji, uns 4. O usuário assumiu o gerente no meio dela e o viu andar "super super lento", até ela acabar.
- **Agora, na troca de escala, o kernel refaz o andar em curso no passo novo.** O pedaço do passo começado termina no passo novo, como no andar trocado no meio do passo (a decisão 3), e o resto do caminho segue nele. Um andar que ainda não partiu termina também no passo novo o passo do andar de antes.
- O `world.entity.moved.v1` sai de novo, com a mesma ação: o tile de onde ele segue, a saída e a chegada novas e o passo novo. Vale o último trajeto de cada ação. O formato do contrato não muda, só a descrição. A tela passa a pôr a saída e o passo na chave do trajeto; com a chave só da ação, ela seguia desenhando no ritmo velho.
- Continua determinístico: a troca de escala é um comando do diário, e o replay a refaz no mesmo tick.

**A 720×, andar custava dez vezes mais mundo que a 72×.**
- A 720×, um tile no passo de tela custa 3 minutos do mundo. A ronda do vigia ocupava os 10 primeiros minutos de cada hora, e ele levava 12 só para chegar ao primeiro ponto, a 4 tiles do posto. Chegava com a ronda acabada e voltava ao posto: na tela, ele "entrava na sala e logo saía".
- **Agora o cartucho declara até que escala vale o passo de tela** (`set_screen_tiles_per_second(speed, max_scale=…)`). O escritório o põe em 72×, a velocidade do demo. Acima dela, andar custa no mundo o que custa a 72× (18 s por tile), e a tela anda mais rápido: a 720×, 40 tiles por segundo. Isso só aparece quando se passa a noite ou o fim de semana.
- **A ronda do vigia passa por todos os pontos, em ordem.** O ponto deixa de ser o da vez no relógio, um a cada 2 minutos. Em cada ponto, o vigia olha a sala uma vez e fica até a vez do próximo; a 1×, a ronda é a de antes. Chegando atrasado, ele olha uma vez e segue. A ronda que ainda não acabou na meia hora fica para a hora seguinte.

Os dois defeitos só aparecem no sandbox: o escritório vivo roda sempre a 1× e não aceita o relógio do jogador.
