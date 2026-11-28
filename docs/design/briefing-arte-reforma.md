# Pedido de arte: a reforma do escritório

A continuação do [briefing-tela-4.md](briefing-tela-4.md), pedida pelo usuário em 28/11, a partir do print da tela rodando. São cinco ajustes:

| Item | O quê | Estado |
|---|---|---|
| 1 | A placa da versão no canto de cima à direita, acima da TV | pronto para entrar (§1) |
| 2 | A porta de entrada de verdade, na altura do banheiro, fechada e animada | pronto para entrar (§2) |
| 3 | A janela com São Paulo: a Berrini e a Ponte Estaiada | pronto para entrar (§3) |
| 4 | Uma sala de reuniões no lugar do sofá e dos pufes | a **D**, pedida em 29/11 depois das três primeiras; espera o OK do usuário (§7) |
| 5 | Divisórias e porta na copa | **a 1, escolhida** em 29/11 (§7) |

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
| `flipchart` | 32 × 64 | 3 | em branco, com o quadro dos pedidos, com um gráfico |
| `mesa_reuniao` | 64 × 64, pegada 2 × 1 | 4 | arrumada; em reunião (os papéis, o notebook e os cafezinhos), com o viva-voz no meio; com o retroprojetor, desligado e ligado (o vidro acende, o led âmbar é emissivo) |
| `tela_projecao` | 64 × 64, dois tiles da parede do fundo | 3 | recolhida, aberta e com o slide (o trapézio mais largo em cima) |
| `sofa_dois` | 64 × 64, pegada 2 × 1 | 1 | o sofá de dois lugares, de costas, no mesmo verde; vai na frente de quem senta |
| `mesinha_abajur` | 32 × 64 | 2 | a mesinha de canto com o abajur, apagado e aceso |
| `divisoria_alta` | 32 × 96 | 16 | o autotile da divisória dos cubículos (a mesma máscara: N=1, L=2, S=4, O=8), com a faixa de vidro em cima. O vidro é transparente, só com o caixilho e um brilho |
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

## 7. A escolha (29/11): a sala D e a copa 1

O usuário escolheu a **copa 1** e pediu uma sala nova, a **D**. A sala D espera o OK dele; a copa 1 e os itens 1 a 3 podem entrar já. A imagem está em `escritorio-arte/previa/reforma/salaD.png`, e o canvas tem a página 9.

### A sala D

**O espaço** é o de sempre: colunas 13 a 18, linhas 2 a 5. A divisória é a alta, na coluna 12 (linhas 2 a 6) e na linha 6 (colunas 12 a 18). A porta da divisória fica em (16, 6), entre as duas partes.

**À esquerda, a reunião,** no esquema da C:

| O quê | Onde | Folha e quadro |
|---|---|---|
| o flip-chart, no canto | (13, 2) | `flipchart` 1 |
| a tela de projeção, presa na parede onde ficavam os arquivos | colunas 14 e 15, linhas 0 e 1 (como o quadro dos pedidos, uma entidade na parede) | `tela_projecao`: 1 aberta, 2 com o slide quando o retroprojetor está ligado |
| a mesa de madeira com o retroprojetor | (14, 3) e (15, 3) | `mesa_reuniao` 2 desligado, 3 ligado |
| uma cadeira de madeira de lado, virada para a mesa | (13, 3) | `cadeira_lado` 0 |
| duas cadeiras de madeira de costas, viradas para a tela | (14, 4) e (15, 4) | `cadeira_copa_costas`, na frente de quem senta (`sentado`, virado para cima) |

Só há cadeiras de madeira, nenhuma de escritório.

**À direita, a TV,** como a sala de hoje:

| O quê | Onde | Folha e quadro |
|---|---|---|
| o móvel com a TV e o videogame | colunas 16 a 18, linha 2 (a entidade `tv` vai para (17, 2)) | `movel_tv` |
| o tapete | colunas 16 a 18, linhas 3 a 5 | `tapete` |
| o sofá de dois lugares, de costas | (16, 4) e (17, 4); quem senta usa `sofa_tv` e `sofa_jogar` | `sofa_dois` |
| a mesinha com o abajur | (18, 4) | `mesinha_abajur` |

**Saem da sala** o sofá grande, os três pufes e os arquivos.

**Os arquivos** vão para perto do banheiro, embaixo dos cubículos: `arquivo-1` em (5, 11) e `arquivo-2` em (6, 11).

**O relógio** do `decor.json` vai da coluna 12 para a **13**, dentro da sala.

**Sentar na cadeira de lado** pede a pose "sentado de lado"; sem ela, essa cadeira fica de enfeite.

### A copa 1

- **A divisória baixa** (terreno 7, a dos cubículos) ocupa a linha 8, colunas 12 a 18, e a coluna 12, linhas 8 a 11.
- **A meia porta vaivém** (`porta_vaivem`) fica em (13, 8).
- **O que muda de lugar:**

| Entidade | Hoje | Depois |
|---|---|---|
| `maquina-cafe` | (13, 9) | (14, 9) |
| `balcao-copa` (a pia) e `micro-ondas` | (15, 9) e (16, 9), com a folha nas colunas 14 a 16 | (16, 9) e (17, 9), com a folha nas colunas 15 a 17 |
| `geladeira` | (17, 9) | (18, 9) |
| `lixeira` | (12, 9) | (18, 10) |
| `bebedouro` | (18, 9) | **(18, 7)**, no corredor, do lado de fora |
| `mesa-copa-1` | (13, 11) | (14, 11) |
| `cadeira-copa-1` e `cadeira-copa-2` | (12, 11) e (14, 11) | (13, 11) e (15, 11) |
| `planta-3` (a costela-de-adão) | (18, 7) | (11, 11) |

A `mesa-copa-2` e as cadeiras 3 e 4 ficam onde estão.

### O mapa e o resto

- **O terreno:**
  - a divisória alta precisa de um id novo, que não se anda por cima, desenhado pela `divisoria_alta` com a mesma máscara da baixa;
  - as portas (16, 6) e (13, 8) são chão, cada uma com a sua entidade;
  - o tapete (8) sai das colunas 14 e 15 e fica só nas colunas 16 a 18, linhas 3 a 5;
  - o terreno 5 vai embaixo dos móveis novos e sai dos lugares antigos.
- **As duas portas** abrem só na tela, como a de entrada: abertas quando alguém está no tile da porta ou a um tile dele, fechadas no resto.
- **As luminárias:** a `[12.5, 3]`, dos arquivos que saíram, passa para `[14.5, 3.5]`, em cima da mesa de reunião. As outras ficam.
- **As rotas dos scripts:**
  - a ida ao café, à geladeira e ao bebedouro e a volta da copa mudam de tile;
  - o corredor entre a sala e a copa é a linha 7, ligada à coluna 11;
  - a porta da copa fica em (13, 8), e a da sala em (16, 6).
