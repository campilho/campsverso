# Pedido de tela: o editor de mapas

A continuação do [briefing-setup.md](briefing-setup.md), pedida pelo usuário em 05/12: um editor para montar o escritório com blocos prontos, de qualquer tamanho. É complementar ao instalador e ao editor de personagens e entra junto com eles, depois do fechamento da v0.4, provavelmente na v0.5. Nada daqui vale para a v0.4.

O desenho está na página 14 do canvas, com 12 quadros e os prints em [mapas/](mapas/). A arte nova está no motor, em `escritorio-arte-mapas.html`.

## O pedido do usuário

- **O tamanho:** a pessoa escolhe; pode ser maior que a tela, com rolagem nos dois sentidos, como na fazenda 3.
- **Os blocos prontos:**
  - as mesas dos devs, quase prontas: quantas e onde;
  - a copa, com mais de um layout, ou nenhuma;
  - a sala de TV e videogame, com mais de um layout, ou nenhuma;
  - a reunião, do tamanho do elenco (precisa caber todo mundo);
  - salas que ainda não existem: auditório, estúdio de podcast, sala técnica, sala de arquivos, biblioteca e a sala do oráculo (a memória do escritório).
- **Pouca customização:** blocos prontos, poucas variações, botões de liga e desliga.
- **As cores:** o piso e a parede.
- **A parede do fundo:** onde tem janela, de que tamanho e o que aparece nela.
- **A entrada e os banheiros:** como é e onde fica.

## Onde ele abre

- **No instalador:** o passo 3, O escritório, ganha "A planta", só com os modelos prontos. Editar fica para depois.
- **No painel:** uma aba nova, A planta, abre o editor numa janela grande.
- **Importar e exportar:** a planta é um `.json`, como a receita de um personagem.

## A janela do editor

- **A barra de cima:**
  - os modelos e o tamanho;
  - o zoom (½×, 1×, 2×);
  - o que mostrar: a grade, a luz, as rotas, os nomes;
  - dia ou noite;
  - desfazer e refazer;
  - testar um dia a 72×;
  - guardar.
- **A coluna da esquerda:** as cinco seções (O terreno, Os blocos, As cores e a parede, A entrada e os banheiros, A conferência) e o minimapa, que leva a qualquer ponto com um clique.
- **O meio:** o mapa a 1×, com as barras de rolagem; o bloco escolhido fica com a borda tracejada e as alças.
- **A direita:** o inspetor do bloco escolhido.
  - **No exemplo, a reunião:** os lugares, se cabe o elenco, a porta, o que vai na parede e o piso.
  - **Embaixo:** Duplicar e Tirar do mapa.

## O terreno

- **Os modelos:**

  | Modelo | Tamanho | O que tem |
  |---|---|---|
  | O de hoje | 20 × 16 | três mesas, a reunião de 4, a copa e a TV |
  | Startup | 32 × 20 | quatro mesas, a reunião de 6, a copa compacta, a TV e o oráculo |
  | Sede | 44 × 28 | tudo ligado |
  | Em branco | 32 × 20 | só as paredes, a porta e um banheiro |

- **O tamanho:** de 16 × 12 a 64 × 40, o máximo da Morada do Sol. A parede de baixo, a porta e o corredor ficam sempre nas quatro últimas linhas.
- **A rolagem:**
  - arrastar com o botão do meio ou com o espaço apertado;
  - as setas e o WASD;
  - o minimapa; a tecla C volta ao centro;
  - no celular, um dedo arrasta.

  Na tela do escritório, a câmera segue quem a pessoa escolher, como na Morada do Sol.
- **Diminuir:** o editor marca os blocos que ficariam de fora e não guarda enquanto algum sobrar.

## Os blocos

Um bloco é uma sala inteira, em coordenadas locais. A tabela abaixo lista as variações desenhadas; o tamanho é o do chão, em tiles, sem as divisórias.

| Bloco | Variações | Tamanho | Lugares |
|---|---|---|---|
| As mesas dos devs | 2 a 8 mesas, 2 a 4 por fila; uma pode ser a bancada dos robôs | 4 colunas por mesa, 4 linhas por fila | uma por dev |
| A copa | o balcão e as mesinhas (a de hoje), a mesa comprida, a compacta | 7 × 4, 8 × 5, 5 × 3 | 4, 10, 2 |
| A TV | o sofá (a de hoje), as poltronas, os pufes | 3 × 4, 5 × 4, 3 × 3 | 2, 4, 3 |
| A reunião | 4 (a de hoje), 6, 8, 10 ou 12 lugares | de 5 × 4 a 10 × 5 | igual ao nome |
| O auditório | as filas e a largura | 11 × 8 com 4 filas | filas × (largura − 1) |
| O estúdio | o "no ar" aceso ou apagado | 5 × 4 | 3 |
| A sala técnica | quantos racks | 4 × 4 com 6 racks | — |
| A sala de arquivos | — | 4 × 4 | — |
| A biblioteca | — | 6 × 5 | 4 |
| O oráculo | — | 4 × 4 | — |

- **A reunião cresce de dois em dois:** a mesa comprida (`mesa_longa`) tem uma ponta, os módulos do meio e a outra ponta. Lugares = 2 × módulos do meio + 2.
- **As divisórias:** cada sala fecha com a divisória alta (com o vidro) ou a baixa (a copa). O lado que encosta numa parede não leva divisória. As divisórias de todos os blocos se juntam antes da máscara, para os cantos se ligarem.
- **O que vai pendurado:** o telão, a espuma, o ar, a tela de projeção. Só aparece se o bloco encosta na parede do fundo.
- **O piso próprio:** a copa (cerâmica ou xadrez), o estúdio (carpete grafite), a biblioteca e o oráculo (taco), a sala técnica (piso elevado).
- **A luz:** cada bloco traz as luminárias dele. O mapa junta todas e acrescenta as do corredor.
- **Em breve:**
  - cabines de foco;
  - sala de descanso;
  - recepção;
  - varanda;
  - a oficina dos robôs como sala própria;
  - a sala de planejamento.

## As salas novas: o que podem ser no mundo

São ideias, não decisões; cada uma pede uma ADR antes de virar regra.

- **O auditório:** a reunião geral, quando o elenco passa da maior sala; a apresentação de cada versão nova no telão ("v0.5 no ar").
- **O estúdio:** gravar o diário do escritório em áudio, ou um podcast da semana. O "no ar" acende enquanto alguém grava.
- **A sala técnica:** onde o CI e o barramento moram. Os LEDs piscam mais quando os testes rodam.
- **A sala de arquivos:** o arquivo do mundo, o registro que nunca se apaga. Os dois arquivos de aço perdidos no meio da sala vão para lá.
- **A biblioteca:** a documentação: a bíblia, as decisões e os briefings.
- **O oráculo:** a memória do escritório: os episódios, o caderno e a reflexão. O olho de fósforo acende quando alguém consulta e brilha à noite.

## As cores, a janela, a entrada e os banheiros

- **O piso:** o carpete azul (o de hoje), marinho, grafite, verde ou vinho; o taco, a cerâmica, o xadrez e o piso elevado.
- **A parede:** creme (a de hoje), cinza ou céu.

  As cores são troca de rampa (`CORES_PISO`, `CORES_PAREDE` e `trocaCores`). Uma cor nova de paleta precisa das entradas de penumbra e de escuro, senão some à noite.
- **As janelas:**
  - de 3 a 6 módulos, quantas couberem na parede do fundo;
  - a vista é a mesma em todas: São Paulo ou a cidade genérica;
  - em breve: o mar, a serra e a fazenda Morada do Sol.
- **A entrada:**
  - a coluna da porta;
  - a porta de madeira (a de vidro em breve);
  - a placa, o capacho e o interruptor;
  - o vigia, que liga e desliga.
- **Os banheiros:**
  - de 1 a 3, em qualquer coluna da parede de baixo;
  - masculino e feminino, como hoje (o individual acessível em breve).

## A conferência

- **As regras:**
  - toda pessoa do elenco tem mesa; menos mesas que devs não guarda;
  - a reunião cabe o elenco e o gerente; se não couber, o editor avisa e sugere o auditório para a reunião geral;
  - tudo se alcança a partir da entrada, e nenhuma porta fica bloqueada;
  - o banheiro está a até 25 tiles de cada mesa (só aviso);
  - o oráculo ligado sem nenhuma mente com memória fica de enfeite (só aviso).

  Uma armadilha que o desenho encontrou: na primeira versão da sede, a reunião fechava o único acesso à fila de cima das mesas. A regra das rotas pega isso.
- **A prévia:** de dia e de noite, com as rotas a partir da porta.
- **Testar um dia:** um mundo à parte, com os devs em script; não gasta créditos.
- **Quando vale:**
  - **agora:** as cores, a vista da janela e as plantas;
  - **mundo novo:** o tamanho, os blocos, as mesas, as portas, a entrada e os banheiros, porque o mapa é a física do mundo.

  Guardar mostra o que muda e o que fica, e agenda o mundo novo: agora, no fim do expediente ou na segunda.

## O formato da planta (proposta)

O mesmo objeto que o motor desenha (`MAPA_EXEMPLO` em `09b-mapas.js`):

```json
{
  "L": 44, "A": 28, "porta": 20, "piso": "azul", "parede": "creme", "vista": "sp",
  "quadro": 1, "relogio": 5, "janelas": [[6, 5], [21, 3], [32, 3], [40, 3]], "banheiros": [1, 38],
  "blocos": [
    { "tipo": "mesas", "v": { "n": 6, "porFila": 3, "bancada": 5 }, "c": 1, "l": 3 },
    { "tipo": "reuniao", "v": { "lugares": 10 }, "c": 15, "l": 2 },
    { "tipo": "copa", "v": { "layout": "comprida" }, "c": 19, "l": 12 }
  ],
  "vasos": [[12, 2, 1]]
}
```

Hoje o mapa do escritório é um `.tmj` do Tiled mais o `decor.json`. Uma ideia: a planta gera os dois, o mapa lógico (as paredes, as entidades, as portas) e o visual. Quem cuida do mapa decide e registra numa ADR.

## A arte nova

- **As folhas:** 14 folhas e 41 quadros, em `09a-salas.js`. Os PNGs e os metadados estão em [mapas/folhas-novas/](mapas/folhas-novas/), no mesmo formato de `escritorio-arte/folhas/`.

  | Folha | Quadros |
  |---|---|
  | `estante` | livros · livros e enfeites · caixas de arquivo · pastas |
  | `fichario` | fechado · gaveta puxada |
  | `oraculo` (64 × 96) | ocioso · consultando 1 e 2 · lembrando |
  | `mesa_podcast` (96 × 64) | parada · gravando |
  | `espuma` | grafite · marinho |
  | `no_ar` | apagado · aceso |
  | `cadeira_auditorio` | vinho · marinho |
  | `palco` (32 × 32) | tampo · frente · as pontas |
  | `pulpito` | púlpito |
  | `telao` (128 × 64) | recolhido · aberto · a versão no ar |
  | `ar_condicionado` (64 × 64) | desligado · ligado |
  | `mesa_longa` | ponta esq · meio · ponta dir · meio com o viva-voz, os papéis ou o notebook |
  | `cadeira_frente` | de frente |
  | `piso` (32 × 32) | taco A e B · cerâmica · xadrez · piso elevado · com grelha |

- **O compositor:** `09b-mapas.js` monta um mapa de qualquer tamanho: os blocos (`BLOCOS`), as divisórias juntas, a profundidade, as pessoas e a luz (`iluminaMapa`).
- **As amostras:** `window.amostrasMapas()` devolve as amostras; `mapas/ferramentas/amostras-mapas.cjs` grava em PNG.
- **O motor:** o motor com as salas novas está em `mapas/escritorio-arte-mapas.html`, separado do motor de hoje (`escritorio-arte/escritorio-arte.html`) para não mudar o que a v0.4 exporta.
- **A conferência da arte:** as 73 folhas de hoje continuam iguais, pixel a pixel, e os metadados delas e da luz não mudaram.

## Perguntas em aberto (para as ADRs)

1. Mudar o mapa cria sempre um mundo novo, ou mover um vaso pode valer agora?
2. O que cada sala nova faz no mundo, e quais ações ganham (consultar o oráculo, gravar no estúdio).
3. A bancada dos robôs vira sala própria quando os robôs crescerem?
4. As vistas novas da janela e as cores novas de parede: quantas, e com a penumbra e o escuro de cada uma.
5. O formato da planta e quem gera o `.tmj`.
