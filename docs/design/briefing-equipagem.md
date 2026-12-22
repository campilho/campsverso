# A equipagem no desenho: o Rafael, a Mei e o mapa de 32 × 16 (rascunho, 21/12)

Resposta ao pedido de arte do M38, [briefing-elenco-novo.md](briefing-elenco-novo.md), e ao pedido do usuário de 21/12. É um rascunho de desenho, feito enquanto o M38 anda na outra sessão.

- **De onde parte:** da ADR-0110 (a equipagem, quatro devs, um por laboratório) e do mapa `fos` do M36 (ADR-0107).
- **O que não faz:** não muda contrato, schema, ADR nem cartucho. Não escreve em `escritorio-arte/folhas`, que é a fonte do `make arte-escritorio`.
- **Onde está:** na página 20 do canvas, com 12 quadros. Os prints estão em [equipagem/](equipagem/); a arte, em [equipagem/arte/](equipagem/arte/).

## O pedido do usuário

- **O mapa:** refazer no canvas o mapa maior que a outra sessão montou, que não existia nos nossos desenhos.
- **O elenco:** acrescentar o que o pedido de arte lista, para o desenho ficar em linha com o projeto.
- **A liberdade:** melhorar o desenho do mapa, que foi feito sem foco de design. A ideia de lá era só expandir um pouco o escritório.

## O que foi pedido e o que se entrega

| O pedido de arte | O que se entrega | Onde |
|---|---|---|
| `rafael.png`, no formato da `livia.png` | 512 × 1856, 8 colunas × 29 linhas de 64 × 64, a âncora em (32, 64) | [rafael.png](equipagem/arte/folhas-novas/rafael.png) |
| `mei.png`, no formato da `livia.png` | o mesmo formato | [mei.png](equipagem/arte/folhas-novas/mei.png) |
| duas colunas novas na `retratos.png` | 440 × 80, onze colunas; `rafael` é a 9 e `mei` é a 10 | [retratos.png](equipagem/arte/folhas-novas/retratos.png) |
| a entrada nos metadados | as entradas `rafael`, `mei` e `retratos`, no formato da Lívia | [metadados-acrescimo.json](equipagem/arte/folhas-novas/metadados-acrescimo.json) |
| a paleta do escritório, sem cores novas | nenhuma cor fora das 48 do `metadados.json` | |
| o Kenji continua | a folha e a coluna dele não mudam | |

A mais do que foi pedido: uma bandeirola de mesa ([placa_mesa.png](equipagem/arte/folhas-novas/placa_mesa.png)) e uma proposta de arrumação do mapa.

## O que foi conferido

- **As animações:** as mesmas da Lívia, nas mesmas linhas. Andar (0), parado (4), usar (8), sentado (12), digitando (16), beber (17), comer (21), carregar (23), sofá com a TV (27) e sofá jogando (28).
- **Os metadados:** as chaves de `rafael` e de `mei` são as da `livia`, e o bloco `animacoes` é igual ao dela.
- **Os retratos:** as nove colunas de antes estão iguais às da `retratos.png` do repositório, pixel por pixel.
- **A paleta:** o Rafael usa 18 cores e a Mei, 22. Todas estão entre as 48.
- **O que já existia:** o motor exporta as 117 folhas de antes sem mudar nenhum byte. A `livia.png`, a `tiago.png`, a `kenji.png` e a `retratos.png` do motor batem, pixel por pixel, com as da pasta de folhas.

## O Rafael

- **No trabalho:** programa com a OpenAI e planeja os projetos. Entra no lugar do Kenji.
- **A aparência:** cabelo preto curto, barba curta, óculos de armação fina, camisa azul-clara de mangas dobradas, relógio, calça marrom e tênis escuro.
- **As cores:** a camisa em `ceuCl`, `ceu` e `azulCl`; a calça em `begeSomb`, `begeEsc` e `madMEsc`; o cabelo e a barba em `grafite`, `grafiteEsc` e `escuro`.

## A Mei

- **No trabalho:** programa com a DeepSeek e pega os pedidos pequenos e os consertos.
- **A aparência:** cabelo preto liso na altura do ombro, com franja, jaqueta coral aberta sobre a camiseta branca, fones creme no pescoço, jeans escuro e tênis branco.
- **As cores:** a jaqueta em `vermCl`, `verm` e `vermEsc`; a camiseta e os fones em `branco`, `cremeCl` e `creme`; o jeans em `marCl`, `mar` e `marEsc`.
- **Sem caricatura,** como o pedido manda: nenhuma roupa típica, nenhum adereço.

## Do pedido para o desenho

O pedido avisa que as cores são uma proposta e que o desenho pode trocar. Duas coisas mudaram, pelo mesmo motivo: as roupas pedidas já eram de alguém da sala.

- **A Mei: o moletom verde-oliva virou uma jaqueta coral.**
  - A paleta não tem oliva. O verde que existe é o do moletom do Tiago.
  - O Tiago também usa fones no pescoço, jeans e tênis branco. Seriam dois iguais.
  - Os fones ficaram, em creme; os do Tiago são vermelhos.
- **O Rafael: a calça cáqui virou marrom.**
  - Camisa azul de manga dobrada com calça cáqui é a roupa do gerente sem o blazer.
- **O caderno do Rafael virou um relógio.** Um objeto na mão teria de aparecer em todas as animações.
- **As alternativas estão desenhadas** no quadro do provador: a Mei e o Rafael como no pedido, e a Mei de moletom coral. Trocar é mudar a receita e exportar a folha de novo.

## As quatro cores

| O dev | O laboratório | A cor do tronco | No chip e na bandeirola |
|---|---|---|---|
| Tiago | Anthropic | verde | `verdeCl` `#78c25a` |
| Rafael | OpenAI | azul-claro | `ceu` `#8fcbee` |
| Lívia | Google | amarelo | `amarelo` `#f2c94c` |
| Mei | DeepSeek | coral | `vermCl` `#e8635a` |

## Como a arte entra no projeto

1. Copiar `rafael.png` e `mei.png` para `docs/design/escritorio-arte/folhas/`.
2. Trocar a `retratos.png` de lá pela nova: tem as mesmas nove colunas e mais duas.
3. Juntar as entradas do `metadados-acrescimo.json` na chave `folhas` do `metadados.json`. A entrada `retratos` troca a de hoje inteira.
4. Pôr `rafael` e `mei` na lista `CHARACTERS` do `office_art.py` e rodar `make arte-escritorio`, como foi com a Lívia.
5. No mundo 06, tirar as folhas que seguram o lugar: a do senhor de terno (o Rafael) e a da Dandara (a Mei).

A `placa_mesa` só entra se a bandeirola for adotada.

## O mapa do projeto

O quadro 20 refaz a variante `fos` com as mesmas peças, nas mesmas casas do `fos.tmj`: 32 × 16, a porta na coluna 13, seis mesas, a sala de TV, a sala de reuniões, a sala do FOS 9000, a oficina e a copa.

O que dá para melhorar:

- **O corredor quebra.** À direita ele corre na linha 7; à esquerda, na linha 6.
- **O caminho da porta esbarra nos arquivos,** que ficam na coluna 13, a mesma da entrada.
- **O canto de baixo à esquerda sobra,** atrás das cadeiras.
- **A TV e o sofá estão desalinhados** por meia casa.
- **A câmera mostra 20 das 32 colunas.** Com quatro devs em seis mesas, quem senta onde decide o que se vê.

## A proposta

As paredes de fora, a porta, a sala de reuniões, a sala do FOS 9000, a oficina e a copa ficam onde estão. Mudam seis coisas, e cada uma pode ser adotada sozinha.

1. **O corredor central.** A segunda fileira de cubículos desce uma casa. A linha 7 fica livre de ponta a ponta.
2. **Os quatro devs juntos,** no bloco da direita: o Tiago e a Mei em cima, o Rafael e a Lívia embaixo.
3. **A bandeirola de cada mesa,** na divisória, com a cor de quem senta ali.
4. **O canto do arquivo.** Os dois arquivos e uma estante no lugar da sexta mesa.
5. **A sala de TV.** A TV alinhada com o sofá e dois pufes no tapete.
6. **As pontas do corredor.** Um vaso na ponta da esquerda, do lado oposto ao bebedouro.

### Peça por peça

As casas são (coluna, linha), como no `fos.tmj`.

| O quê | No projeto | Na proposta |
|---|---|---|
| a divisória da segunda fileira | linha 7, colunas 1 a 12 | linha 8 |
| as divisórias entre os cubículos de baixo | colunas 4, 8 e 12, linhas 8 e 9 | linhas 9 e 10; a da coluna 4, só a 9 |
| `mesa-3` e `cadeira-3` | (6, 8) e (6, 9), do Kenji | (6, 9) e (6, 10), do Rafael |
| `mesa-4` e `cadeira-4` | (10, 8) e (10, 9), da Lívia | (10, 9) e (10, 10) |
| `mesa-7` | (10, 4), livre | a mesma casa, da Mei |
| `mesa-6` e `cadeira-6` | (2, 8) e (2, 9), livre | saem |
| `arquivo-1` e `arquivo-2` | (13, 4) e (13, 8) | (1, 9) e (2, 9) |
| uma estante nova | | (3, 9) |
| a TV | (16, 2), desenhada 16 px à esquerda | (16, 2), sem o deslocamento |
| dois pufes novos | | (15, 5) e (17, 5) |
| um vaso novo | | (1, 7) |
| as bandeirolas | | uma por mesa, à esquerda, sobre a divisória |

### Os caminhos

Em passos, da porta, sem atravessar móvel nem divisória. É a mesma conta da planta do M36; os números estão em [confere.json](equipagem/arte/mapas/confere.json). Nenhuma casa fica presa.

| Da porta até | Hoje | Na proposta |
|---|---|---|
| a mesa do Tiago | 18 | 16 |
| a mesa da Mei | 14 | 12 |
| a mesa do Rafael | 12 | 11 |
| a mesa da Lívia | 8 | 7 |
| o quadro dos pedidos | 21 | 19 |
| a sala de reuniões | 17 | 17 |
| a oficina | 15 | 15 |
| a sala do FOS 9000 | 27 | 27 |
| a copa | 24 | 24 |
| o sofá | 12 | 12 |

"Hoje" conta a mesa do Kenji para o Rafael e a mesa livre de cima para a Mei.

## A arte e o motor

- **As folhas:** em [equipagem/arte/folhas-novas/](equipagem/arte/folhas-novas/).
- **Os mapas:** o do projeto, a proposta e quatro cenas dela (a reunião, a pausa, o fim da tarde e a noite), em [equipagem/arte/mapas/](equipagem/arte/mapas/).
- **O motor:** [equipagem/arte/escritorio-arte-equipagem.html](equipagem/arte/escritorio-arte-equipagem.html). É uma cópia nova; o `projeto/arte/escritorio-arte-projeto.html`, que a planta do M36 usa, não mudou.
- **O que o motor ganhou:**
  - o penteado `ombro`, liso, na altura do ombro, com franja, nas três vistas e no retrato;
  - a barba `curta`, que segue só a linha do queixo;
  - as receitas `rafael` e `mei`, e as alternativas do provador;
  - os mapas `MAPA_FOS` e `MAPA_EQUIPAGEM`, com a conta dos caminhos.
- **Uma troca de nome:** a atendente "Mei" do rascunho do Research Studio passou a `mei_r2` no motor. O id `mei` é da dev.
- **As ferramentas:** [09g-equipagem.js](equipagem/arte/ferramentas/09g-equipagem.js) é a fonte; [amostras-equipagem.cjs](equipagem/arte/ferramentas/amostras-equipagem.cjs) grava os mapas, as folhas, a conta e o acréscimo dos metadados.

## Em aberto

1. **A Mei de jaqueta coral, ou de moletom?** Recomendo a jaqueta. O moletom coral está pronto como alternativa.
2. **Onde sentam o Rafael e a Mei?** O plano diz "duas das três mesas livres". Recomendo os quatro no bloco da direita: o Rafael na mesa que era do Kenji e a Mei na livre de cima.
3. **Cinco mesas, ou seis?** A proposta fica com cinco, quatro com dono e uma livre. Para manter as seis, as divisórias da fileira de baixo encurtam para uma casa e os arquivos voltam para a coluna 13.
4. **A proposta entra no mundo 06?** Pede uma variante nova do mapa, porque um mundo criado não troca de mapa. Se não couber no M38, o mundo 06 sobe na `fos`, só com as mesas escolhidas.
5. **A sala de reuniões cabe os quatro?** Cabe, justo: quatro cadeiras e o gerente de pé. Se incomodar, ela ganha uma coluna da sala do FOS 9000.
6. **Duas Meis.** Trocar o nome da atendente quando o Research Studio sair do rascunho.

**As respostas do usuário (21 e 22/dez):**
1. A jaqueta coral, que entrou com a arte em 21/dez.
2. Como a recomendação: o Rafael na mesa que era do Kenji (`mesa-3`) e a Mei na livre de cima (`mesa-7`), no `parametros.mesas` do mundo 06.
3. **Seis mesas**, como o escritório vivo já roda. As cinco agradaram, e voltam se a proposta virar planta.
4. **Depois.** O mundo 06 fica na `fos`; a proposta, inteira ou em partes, entra numa variante nova num mundo futuro, depois do exame.
5. **Os quatro apertados**, com o gerente de pé.
6. **Trocar o nome no Research Studio.** O usuário não vê problema em reaproveitar pessoas: a ideia dos clones e das versões de uma pessoa foi para o `docs/planos/futuro.md`.

## Os quadros

| O print | O quadro |
|---|---|
| [00](equipagem/00-a-ideia.webp) | a ideia: quatro devs e o mapa de 32 × 16 |
| [10](equipagem/10-o-elenco.webp) | o elenco: quatro devs, quatro cores |
| [11](equipagem/11-rafael.webp), [12](equipagem/12-mei.webp) | o Rafael e a Mei: as vistas, as animações, o retrato e a paleta |
| [13](equipagem/13-provador.webp) | o provador: do pedido para o desenho |
| [14](equipagem/14-folhas.webp) | as folhas, os retratos e os metadados |
| [20](equipagem/20-mapa-do-projeto.webp) | o mapa do projeto: a variante `fos` |
| [21](equipagem/21-proposta.webp) | a proposta: o mesmo escritório, arrumado |
| [22](equipagem/22-o-que-muda.webp) | o que muda, peça por peça, e os caminhos |
| [23](equipagem/23-proposta-em-uso.webp) | a proposta em uso: a câmera, a reunião, a pausa, o fim da tarde e a noite |
| [24](equipagem/24-tela.webp) | a tela do jogo com o mapa novo |
| [30](equipagem/30-em-aberto.webp) | em aberto: seis decisões |
