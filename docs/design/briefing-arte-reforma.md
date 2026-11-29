# Pedido de arte: a reforma do escritório

A continuação do [briefing-tela-4.md](briefing-tela-4.md), pedida pelo usuário em 28/11, a partir do print da tela rodando. São cinco ajustes:

| Item | O quê | Estado |
|---|---|---|
| 1 | A placa da versão no canto de cima à direita, acima da TV | pronto (§1); na planta nova, vira a larga, na parede de baixo (§7) |
| 2 | A porta de entrada de verdade, na altura do banheiro, fechada e animada | pronto para entrar (§2) |
| 3 | A janela com São Paulo: a Berrini e a Ponte Estaiada | pronto para entrar (§3) |
| 4 | Uma sala de reuniões no lugar do sofá e dos pufes | a **planta nova**, aprovada em 30/11 (§7) |
| 5 | Divisórias e porta na copa | **a 1, escolhida** em 29/11, maior na planta nova (§7) |

**Onde ver:**
- **O canvas,** página 8, "a reforma do escritório". Os quadros são estáticos: as imagens da sala montada pela prévia.
- **As folhas novas** estão em `escritorio-arte/folhas/` (§6). Nenhuma folha antiga mudou: as novas entram ao lado.
- **As prévias** em `escritorio-arte/previa/` são `entrada.gif` (a porta abrindo), `sala_noite` e `sala_versao` (já com a parede alta e a janela nova) e, em `reforma/`, as seis variações na sala inteira.

**O que não muda:** o kernel, os contratos e as ações. As portas abrem só na tela, como o banheiro: é animação, não regra.

---

## 1. A placa da versão

No `art.json` do cenário, `plaque.x` passa de 416 para **514**. O `y` continua 0.

A placa fica encostada na parede do lado, a 5 px dela, acima e à direita da TV.

## 2. A entrada

**A parede de baixo sobe para a altura do banheiro.** Ela usa os mesmos frisos, o lambri e o rodapé. A face dá para o corredor e ocupa as linhas 12 e 13. Por isso a linha 12 deixa de ser chão, menos o vão da porta.

### O mapa lógico (`map.tmj` do cenário)

- Na linha 12, as colunas 5 a 18 viram parede (terreno 1), **menos a coluna 9**, que é o vão.
- As colunas 1 a 4 já são do banheiro.
- Quem entra continua fazendo (9, 14) → (9, 13), a porta → (9, 12) → (9, 11).
- Hoje nenhum caminho dos scripts passa pela linha 12 fora da coluna 9. Vale conferir as rotas do vigia e da copa.

### O mapa visual: a folha `parede_alta` (32 × 32)

| Quadro | Onde |
|---|---|
| 0 · cima | linha 12, colunas 1 a 18 |
| 1 · baixo | linha 13, colunas 1 a 18 |
| 2 e 3 · canto esquerdo, cima e baixo | coluna 0 |
| 4 e 5 · canto direito, cima e baixo | coluna 19 |
| 6 e 7 · o vão da porta, cima e baixo | coluna 9: o carpete da sala, com a soleira |

Os tiles `baixo`, `porta-fechada` e `porta-aberta` da `parede_baixo` saem do mapa visual. A folha antiga continua na pasta.

### A porta: `porta_entrada` (32 × 64, com a âncora embaixo, na (9, 13))

- **No `kinds.door`:** troque `vazio` por `porta_entrada`, desenhada como objeto, com a base na linha 13.
- **Os quadros:** 0 fechada, 1 abrindo e 2 aberta.
- **A folha é a coluna inteira da parede, com o furo do vão.** Aberta, o vão é transparente: aparece o carpete do vão e quem passa, e a parede em volta cobre quem está do lado de dentro.
- **A regra da tela:**
  - **aberta:** quando um avatar está na (9, 12) ou na (9, 13);
  - **abrindo:** quando um avatar está a um tile disso (colunas 8 a 10, linhas 11 a 15);
  - **fechada:** nos outros casos.
- **A ordem de desenho:** quem está na (9, 13) vai por cima da porta, que é desenhada com ordem 0.

### As peças em volta da porta

- **A placa do Campsverso, `placa_entrada`** (32 × 64): o monitor verde e o nome, na coluna 8, linhas 12 e 13. É uma peça de parede, como as do `decor.json`, mas embaixo: `{ "tile": "placa-entrada", "x": 8, "y": 12 }`.
- **O interruptor, `interruptor_alto`** (32 × 64): os mesmos quadros (apagado e aceso), com o espelho na altura da mão (y 20 a 30 da folha).
  - No `kinds.light_switch`, troque a folha `interruptor` por `interruptor_alto`, com a âncora embaixo da (10, 13).
- **O capacho, `capacho`** (32 × 32): no corredor, na (9, 14), no chão.

### A luz (`lights` no `art.json` do cenário)

- **`dim`:** a face da parede começa em y = 390. Troque o primeiro retângulo por `{ "x": 0, "y": 390, "w": 640, "h": 122 }`. O do banheiro continua igual.
- **As luminárias não alcançam a face:** na fase das luminárias (18h às 21h), o que está no `dim` fica sempre na penumbra. É a luz fraca do prédio; a lanterna do vigia continua acendendo por cima, no escuro.
- **A luminária da porta sobe uma linha:** `[9.5, 11.6]` vira `[9.5, 10.6]`.

## 3. A janela: `janela_sp_dia` e `janela_sp_noite` (32 × 64, cinco quadros)

**A cena:** a vista de um escritório na Berrini.
- As torres de vidro: uma de coroa, a branca, a verde e a escura de antena.
- A Ponte Estaiada, com o mastro em X e os estais em leque.
- A Marginal com os carros e o Pinheiros embaixo.
- À noite, as janelas acendem, a ponte fica iluminada e as antenas têm o led vermelho (emissivo).

**Os quadros:** `comeco`, `meio1`, `meio2`, `meio3` e `fim`. São um panorama só, sem repetir pedaço, nas colunas 7 a 11.

**O que muda no `office_art.py` e no cenário:**
- No `WALL_PIECES`, troque as peças da janela pelos cinco quadros de cada folha.
- No `decor.json`, use `janela-comeco`, `janela-meio1`, `janela-meio2`, `janela-meio3` e `janela-fim` nas colunas 7 a 11.
- No `time_tiles.night`, use os mesmos nomes com `-noite`.

A janela continua no retângulo sempre aceso.

---

## 4. A sala de reuniões: três variações (A, B e C)

O lugar é a sala de descompressão: o sofá e os pufes saem. Em todas as variações:
- **o que entra:** a TV (jornal, videogame ou apresentar o projeto), o flip-chart, uma mesa menor e duas poltronas grandes;
- **onde fica a sala:** nas colunas 13 a 18 e linhas 2 a 5, com a divisória na coluna 12 (linhas 2 a 6) e na linha 6 (colunas 12 a 18);
- **o relógio:** entra na sala, na coluna 14.

| | A · reunião de frente para a TV | B · sala de estar com o cantinho | C · o canto da conversa |
|---|---|---|---|
| **Divisória** | alta (a dos cubículos com vidro) | baixa (a dos cubículos) | alta |
| **Porta** | `porta_divisoria` em (13, 6) | sem porta: um vão em (13, 6) | `porta_divisoria` em (16, 6) |
| **TV** | 15 a 17 | 16 a 18, embaixo da placa | 16 a 18 |
| **Mesa** | `mesa_reuniao` (15 e 16, 3), com cadeiras de lado em 14 e 17 e duas de escritório em (15, 4) e (16, 4), viradas para a TV | `mesa_copa` (14, 4), com cadeiras de lado em 13 e 15 | `mesa_reuniao` (16 e 17, 3), com cadeiras de lado em 15 e 18 e duas de escritório em (16, 4) e (17, 4) |
| **Poltronas** | (13, 4) e (18, 4), de costas, viradas para a TV | (16, 4) e (18, 4), de costas, no tapete | (13, 4) e (15, 4), de lado, com a mesinha (14, 4) entre elas, no tapete |
| **Flip-chart** | (13, 2) | (13, 2) | (13, 2) |
| **Arquivos** | no corredor, (11, 2) e (11, 3) | dentro, (14, 2) e (15, 2) | dentro, (14, 2) e (15, 2) |

**As poltronas de costas** vão na frente de quem senta, como o sofá: as animações `sofa_tv` e `sofa_jogar` servem.

**Sentar de lado na poltrona (C) pede uma pose nova.** Sem ela, as poltronas de lado são só de enfeite.

## 5. A copa fechada: duas variações (1 e 2)

As duas aparecem com a sala A em cima.

### Copa 1 · como é, fechada

- **A divisória baixa** na linha 8 (colunas 12 a 18) e na coluna 12 (linhas 8 a 11).
- **A meia porta vaivém,** `porta_vaivem`, em (13, 8): duas folhas de ripas, da altura da divisória.
- **O balcão anda uma casa:**
  - o café em (14, 9);
  - a pia com o micro-ondas de 15 a 17;
  - a geladeira em (18, 9);
  - a lixeira em (18, 10).
- **O bebedouro sai para o corredor,** em (18, 7). A costela-de-adão vai para (11, 11).
- **As duas mesinhas** ficam em (14, 11) e (17, 11), com as cadeiras de lado.

### Copa 2 · o bloco único, em linha com a sala

- **Um bloco só de divisória alta:** a sala A e a copa, separadas por uma divisória na linha 6 (colunas 12 a 18), com a coluna 12 de alto a baixo (linhas 2 a 11).
- **As portas são de lado,** `porta_lado`, para o corredor da coluna 11: a da sala em (12, 4) e a da copa em (12, 9).
- **A copa ganha uma linha** (7 a 11), quase do tamanho da sala.
- **O balcão encosta na divisória,** na linha 7:
  - a geladeira em 13;
  - o café em 14;
  - a pia com o micro-ondas de 15 a 17;
  - o bebedouro em 18.
- **A mesa comprida,** `mesa_copa_grande` (15 e 16, 10), tem a toalha xadrez:
  - cadeiras de lado em 14 e 17;
  - duas cadeiras de costas, `cadeira_copa_costas`, em (15, 11) e (16, 11);
  - a lixeira em (18, 11) e a planta em (13, 11).
- **Comer virado para o norte pede uma pose nova.** Sem ela, as duas cadeiras de costas são de enfeite.

**Escolhidas a sala e a copa,** o próximo briefing traz o mapa lógico e o visual da escolha. Ele também diz o que vira terreno e o que vira entidade (as divisórias são terreno, como as dos cubículos; a alta precisa de um id de terreno novo).

---

## 6. As folhas novas

| Folha | Quadro | Quadros | O quê |
|---|---|---|---|
| `parede_alta` | 32 × 32 | 8 | a parede de baixo na altura do banheiro (§2) |
| `porta_entrada` | 32 × 64 | 3 | fechada, abrindo, aberta (§2) |
| `placa_entrada` | 32 × 64 | 1 | a placa do Campsverso ao lado da porta |
| `interruptor_alto` | 32 × 64 | 2 | apagado e aceso, na parede alta |
| `capacho` | 32 × 32 | 1 | no corredor |
| `janela_sp_dia` e `janela_sp_noite` | 32 × 64 | 5 | a Berrini e a Ponte Estaiada (§3) |
| `poltrona` | 32 × 64 | 4 | de costas, de frente e virada para a direita e para a esquerda; couro vinho |
| `flipchart` | 32 × 64 | 2 | em branco e com as anotações à mão, de canetão azul (30/11) |
| `mesa_reuniao` | 64 × 64, pegada 2 × 1 | 4 | arrumada; em reunião (os papéis, o notebook e os cafezinhos), com o viva-voz no meio; com o retroprojetor, desligado e ligado (o vidro acende, o led âmbar é emissivo) |
| `tela_projecao` | 64 × 64, dois tiles da parede do fundo | 13 | recolhida, aberta, a luz do retroprojetor em branco e dez slides (30/11): o kanban, barras, o burndown, a pizza, os tópicos, a arquitetura, o git, o rascunho de tela, o checklist da sprint e os tópicos com o gráfico. O slide aparece no trapézio de luz, mais largo em cima; só rabiscos, nada de texto de verdade |
| `sofa_dois` | 64 × 64, pegada 2 × 1 | 1 | o sofá de dois lugares, de costas, no mesmo verde; vai na frente de quem senta |
| `mesinha_abajur` | 32 × 64 | 2 | a mesinha de canto com o abajur, apagado e aceso |
| `movel_tv_pequeno` | 64 × 64, pegada 2 × 1 | 7 | o móvel da TV para a sala de TV de dois tiles: a mesma TV de tubo, o videogame e os cartuchos, sem as caixas de som; os quadros do móvel grande |
| `placa_versao_larga` | 128 × 64 | 1 | a placa da versão com 120 px; o texto em x 12, y 14, com 104 px |
| `divisoria_alta` | 32 × 96 | 16 | o autotile da divisória dos cubículos (a mesma máscara: N=1, L=2, S=4, O=8), com a faixa de vidro em cima, transparente e limpa. Os montantes e os brilhos são do trecho inteiro (§7). A ponta leste-oeste que não encontra nada ganha o poste inteiro |
| `porta_divisoria` | 32 × 96 | 3 | a porta da divisória alta num trecho leste-oeste |
| `porta_lado` | 32 × 96 | 2 | a porta num trecho norte-sul: fechada (a folha vista de cima, entre os batentes); aberta (a folha de frente, dentro da sala) |
| `porta_vaivem` | 32 × 64 | 3 | a meia porta vaivém na divisória baixa |
| `cadeira_copa_costas` | 32 × 64 | 1 | a cadeira da copa de costas |
| `mesa_copa_grande` | 64 × 64, pegada 2 × 1 | 1 | a mesa comprida com a toalha xadrez e a fruteira |

Todas usam a paleta de 48 cores, com o mesmo contorno e a mesma luz das outras. O `metadados.json` traz a âncora, a pegada, a camada e a nota de cada uma.

**No `office_art.py`, as folhas de §1 a §3 entram nas listas:**
- `parede_alta` em `tiles()`;
- a janela em `WALL_PIECES`;
- `porta_entrada`, `placa_entrada`, `interruptor_alto` e `capacho` em `LOOSE` ou `FURNITURE`.

As de §4 e §5 entram só depois da escolha.

---

## 7. A planta nova (29/11)

**O estado:** aprovada pelo usuário em 30/11, pronta para entrar. Antes, ele pediu três rodadas de ajustes, já aplicadas aqui e na imagem (veja o fim desta seção). A sala D da primeira versão ficou apertada. Para caber uma divisória entre a TV e a reunião, a planta inteira se reorganiza:
- os cubículos encostam na parede da esquerda;
- o corredor central fica com dois tiles;
- a sala e a copa ganham uma coluna;
- as divisórias chegam até as paredes.

**A copa 1** continua a escolhida, agora maior.

**Onde ver:** a imagem está em `escritorio-arte/previa/reforma/planta.png`, e o canvas tem a página 10.

**O que muda nos itens já prontos:** com a planta nova, a placa da §1 vira a larga, e a janela da §3 vai para as colunas 6 a 10. A arte das duas não muda.

### A parede do fundo

| Peça | Hoje | Na planta nova |
|---|---|---|
| o quadro dos pedidos (`quadro-*` no `decor.json`) | colunas 2 a 5 | **1 a 4**: `cards.x` de 64 para **32**; a entidade `quadro` de (3, 1) para **(2, 1)** |
| o relógio | coluna 12 | **coluna 11** (x 352 a 383), entre a janela e a TV, logo à esquerda do móvel |
| a janela | colunas 7 a 11 | **6 a 10** |
| a placa da versão | `placa_versao_linha`, em x 416 | **sai da parede do fundo** (veja a parede de baixo, abaixo) |
| a tela de projeção | não existe | `tela_projecao`, colunas **16 e 17**, linhas 0 e 1: uma entidade na parede, como o quadro |

**A placa da versão na parede de baixo:** é a `placa_versao_larga` (128 × 64). Fica na face da parede de baixo, do lado do corredor, onde ficam o vigia e a porta, alinhada à direita, embaixo das mesas da copa.
- O quadro fica em x **477**, y **383**: a placa ocupa x 481 a 600 e y 395 a 411, acima do friso do lambri.
- O texto vai em x 12, y 14 do quadro, com 104 px; o commit e o dia cabem inteiros.
- À noite, ela fica na penumbra do corredor, como a parede.

### Os cubículos

**As divisórias:** a baixa fica nas linhas 3 e 7 (colunas 1 a 8), e as verticais nas colunas 4 e 8 (linhas 4 e 5, 8 e 9). A parede da esquerda faz o lado de fora, e as divisórias da coluna 1 vão até ela.

| Entidade | Hoje | Na planta nova |
|---|---|---|
| `mesa` (Tiago) | (4, 4) | **(2, 4)** |
| `bancada` | (8, 4) | **(6, 4)** |
| `mesa-3` (Kenji) | (4, 8) | **(2, 8)** |
| `mesa-4` (a vazia, da Lívia) | (8, 8) | **(6, 8)** |
| `cadeira`, `cadeira-3`, `cadeira-4` | (4, 5), (4, 9), (8, 9) | **(2, 5), (2, 9), (6, 9)** |
| `lixeira-cubiculo` | (5, 5) | **(3, 5)** |

### O corredor central

**O corredor** ocupa as colunas 9 e 10, linhas 2 a 11, e a porta de entrada (9, 13) dá nele. Os devs andam sempre por ele:
- os cubículos de cima entram pela linha 6;
- os de baixo, pela linha 10;
- a frente do quadro é a linha 2.

**O que fica no corredor:**

| Entidade | Hoje | Na planta nova |
|---|---|---|
| `arquivo-1` | (12, 2) | **(9, 4)**, encostado na parede de fora do cubículo da bancada |
| `arquivo-2` | (13, 2) | **(9, 8)**, encostado na parede de fora do cubículo da Lívia |
| `planta-2` (a espada-de-são-jorge) | (1, 7) | **(10, 2)** |
| `planta-1` (a de sempre) | (1, 2) | **(10, 11)**, perto da porta |

**Os arquivos encostam na divisória:** o `file_cabinet` ganha `dx: -18` no `art.json`, e a folha fica 18 px à esquerda do tile. O caminho continua livre pela coluna que sobra do lado de cada arquivo e de cada vaso.

### A sala: a reunião e a TV

Desde 30/11, a reunião fica à direita e a TV à esquerda.

**A reunião** (colunas 15 a 18, linhas 2 a 5) encosta nas paredes do fundo e do lado. Ela só precisa da divisória alta na coluna 14 (linhas 2 a 6) e na linha 6 (colunas 14 a 18, até a parede da direita).

**A porta** (`porta_divisoria`) fica em **(16, 6)**, no meio, longe do bebedouro (18, 7).

| O quê | Onde |
|---|---|
| a tela de projeção, na parede | colunas 16 e 17; com o retroprojetor ligado, mostra um dos dez slides e pode trocar de vez em quando |
| o flip-chart, no canto da direita | (18, 2), com as anotações de canetão azul |
| a mesa de madeira com o retroprojetor (`mesa_reuniao` 2 ou 3) | (16, 3) e (17, 3) |
| as cadeiras de madeira de lado (`cadeira_lado`) | (15, 3), virada para a direita, e (18, 3), virada para a esquerda |
| as cadeiras de madeira de costas (`cadeira_copa_costas`) | (16, 4) e (17, 4) |

**A TV** (colunas 11 a 13, linhas 2 a 5) não tem divisória nenhuma. Entra-se pela lateral, vindo do corredor central, e por baixo, vindo do corredor da linha 7.

| O quê | Onde |
|---|---|
| o móvel pequeno (`movel_tv_pequeno`) | a entidade `tv` em (12, 2), com `dx: -16` no `art.json`: a folha vai de x 368 a 431, centrada no tapete (x 352 a 447) |
| o tapete | colunas 11 a 13, linhas 3 a 5 |
| o sofá de dois lugares (`sofa_dois`) | (12, 4) e (13, 4) |
| a mesinha com o abajur (`mesinha_abajur`) | (11, 4); o abajur acende à noite |

**Para sentar no sofá,** o avatar chega por trás, pelas linhas 5 e 6, ou pelo lado, como no sofá de hoje (`sofa_tv` e `sofa_jogar`).

**Saem da sala:** o sofá grande, os três pufes, o móvel grande da TV e a meia divisória (a TV ficou aberta).

**Pendência:** sentar nas cadeiras de lado pede a pose "sentado de lado".

### A copa 1, maior

**As divisórias:** a baixa fica na linha 8 (colunas 11 a 18, até a parede da direita) e na coluna 11 (linhas 8 a 11, até a parede de baixo). A meia porta vaivém fica em **(12, 8)**. Dentro, a copa ocupa as colunas 12 a 18, linhas 9 a 11.

**Quase nada muda de lugar:**

| Entidade | Hoje | Na planta nova |
|---|---|---|
| `lixeira` | (12, 9) | **(18, 9)** |
| `bebedouro` | (18, 9) | **(18, 7)**, no corredor da linha 7, do lado de fora |
| `planta-3` (a costela-de-adão) | (18, 7) | **(15, 11)**, entre as duas mesinhas |

O café, a pia com o micro-ondas, a geladeira, as mesinhas e as cadeiras ficam onde estão.

**O corredor da linha 7** (colunas 11 a 18) leva da coluna 11 à porta da sala, à da copa e ao bebedouro.

### O mapa e o resto

- **O terreno:**
  - os cubículos de hoje (colunas 2 a 10) voltam a ser chão, e entram os novos;
  - a divisória alta precisa de um id novo, que não se anda por cima, com o autotile da `divisoria_alta`;
  - a divisória da copa é o terreno 7;
  - as portas (16, 6) e (12, 8) são chão, cada uma com a sua entidade;
  - o tapete (8) fica nas colunas 11 a 13, linhas 3 a 5, a sala de TV;
  - a linha 12 vira parede, como na §2.
- **As divisórias que chegam numa parede ligam nela:**
  - **na parede do lado:** a máscara conta a parede como vizinha, e o painel vai até ela;
  - **na parede do fundo:** o perfil de cima de todas começa em y = 36 da sala (a coluna 14 da sala). A baixa ganha o vizinho de cima; da alta, corta-se o que fica acima de 36, com um friso no topo;
  - **na parede de baixo:** a coluna 11 da copa ganha uma célula de desenho na linha 12, só com o vizinho de cima. O que passa de y = 384 (o topo da parede) não é desenhado: a parede fica por cima da divisória.
- **O vidro da divisória alta, por trecho:**
  - **Os trechos:** cada trecho de vidro vai de um poste (ou de um batente de porta) ao próximo.
  - **Os painéis:** o trecho se divide em painéis iguais, de 26 a 32 px.
  - **Os montantes:** um montante de 1 px em `cinzaCl`, do topo do vidro ao peitoril (y 23 a 49 da folha), em cada divisa e nas duas pontas.
  - **Os brilhos:** um em cada painel, em `cremeCl`: os pontos (4, 30), (5, 29), (6, 28), (4, 33) e (5, 32), contados do começo do painel.
  - **Na sala:** são dois trechos na linha 6, de dois painéis cada. O primeiro vai de x 467 a 513 (do poste do canto ao batente da porta); o segundo, de 543 a 607 (da porta à parede da direita).
- **As luminárias:**

  | Onde | Centros (em tiles) |
  |---|---|
  | os cubículos | `[2.5, 4.4]`, `[6.5, 4.4]`, `[2.5, 8.4]` e `[6.5, 8.4]` |
  | o quadro | `[2.5, 2.6]` |
  | a reunião | `[16.5, 3.5]` |
  | a TV | `[12.5, 4]` |
  | a copa | `[15.5, 10.6]` |
  | a porta | `[9.5, 10.6]` |
- **As rotas dos scripts:** a ida ao quadro, à bancada, aos arquivos, ao bebedouro e ao sofá muda de tile. Tudo passa pelo corredor central.

### Os ajustes de 30/11

1. **Os arquivos** encostam na lateral dos cubículos (`dx: -18`).
2. **O vidro da sala** se divide por igual: quatro painéis entre o poste do canto e a porta, em vez de terminar no meio de um painel.
3. **A porta** é só da reunião, em (15, 6). A TV fica aberta, sem porta e sem divisória na frente.
4. **O sofá:** o avatar chega a ele pela frente aberta da TV e pela linha 5, atrás dele, como hoje.
5. **As divisórias da sala,** a alta da esquerda e a meia da direita, começam na mesma altura da parede do fundo (y 36).
6. **A divisória da copa** passa por trás da parede de baixo: a parede fica por cima.
7. **O flip-chart** fica com duas folhas (em branco e com as anotações de canetão azul). Os desenhos foram para a tela de projeção, com a luz em branco.

### A segunda rodada de 30/11

1. **A reunião e a TV trocam de lugar.** A reunião encosta nas paredes do escritório e perde a divisória lateral; a TV fica aberta, com entrada pela lateral e por baixo.
2. **A porta da reunião** fica em (16, 6), no meio, e não cai na frente do bebedouro. Entendemos o pedido como sendo esta porta. A de entrada do escritório continua na coluna 9, alinhada com o corredor central.
3. **A placa da versão** vai para a face da parede de baixo, do lado do corredor, alinhada à direita, embaixo das mesas da copa.

### O fechamento de 30/11

Com a planta aprovada, o usuário pediu dois últimos ajustes:
1. **O relógio** sai do vão entre o quadro e a janela e vai para a coluna 11, entre a janela e a TV.
2. **A TV** fica centrada no tapete: o móvel pequeno anda 16 px para a esquerda (`dx: -16`).
