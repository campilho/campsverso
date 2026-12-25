# Referências visuais

Telas propostas por ferramentas de desenho (Claude Design e geradores de imagem) antes de construir a interface. Servem de referência de layout, paleta e clima; não são especificação: a UI desenha o que os eventos dizem e nunca decide nada (escopo §9).

## A fazenda (v0.1)

| Tela | Arquivo | Origem |
|---|---|---|
| Operador, manhã: menu de ações no canteiro, recusa `not_adjacent`, linha do tempo | [v0-operador-dia.webp](v0-operador-dia.webp) | Claude Design, 11/out/2026 |
| Operador, noite: avatar dormindo, controles do relógio, métricas do dia | [v0-operador-noite.webp](v0-operador-noite.webp) | Claude Design, 11/out/2026 |
| Operador, manhã, uma segunda proposta: "caderno do Camps", colhidos hoje, terra úmida | [fazenda-operador-image2.webp](fazenda-operador-image2.webp) | Image2 (ChatGPT), 17/out/2026 |

A visão do jogador é a mesma tela, sem o painel da direita. A tela construída nos marcos M4 a M6 ficou próxima da primeira proposta.

### Notas da proposta original (11/out)

Já de acordo com os contratos: o mapa segue a bíblia §4 (casa, canteiros oeste e leste, poço, quiosque, rio); o relógio tem pausar, avançar 1 tick, 1×, 72× e máximo, com a pausa como estado (ADR-0026); a linha do tempo é marcada pela visibilidade (`world`, `agent`, `internal`); as métricas são as da bíblia §13; o regador tem cargas (atributo `charges`) e o menu de ações mostra o motivo da recusa.

A ajustar: (1) `farm.buyer.collected` não existe; a coleta das 22:00 é `world.item.consumed` (motivo `buyer_collect`) e o pagamento das 06:00 é `farm.buyer.paid`; (2) a energia no sono sobe 12,5 por hora na cama (bíblia §7), não 6; (3) a tela da noite mostra ao mesmo tempo o avatar dormindo e "desmaiado às 02:00"; o operador veria um ou outro; (4) "avançar 1 tick" só vale com o relógio pausado (ADR-0026).

### O que a segunda proposta acrescenta (17/out)

- **O "caderno do Camps":** um painel com o que o avatar anotou ("terra escura indica canteiro regado hoje"). Hoje o script não anota nada; na v0.2, com memória (M11), é o lugar natural das crenças do agente, com confiança e origem.
- **"Terra úmida 5/16" e "colhidos hoje"** como contadores do mundo: cabem no catálogo de métricas da ADR-0054.
- O que não bate: os seletores de período, clima e regra oculta na barra de cima. Na tela real, período e clima são estado do mundo, e a regra oculta só aparece na linha do tempo do operador, como evento `internal`.

## O escritório (v0.3, a ideia)

A ideia está em [ideia-escritorio-que-se-constroi.md](../planos/ideia-escritorio-que-se-constroi.md) e a direção, na ADR-0055. Os prompts usados estão em [prompts-escritorio-v0.3.md](prompts-escritorio-v0.3.md): dois estilos (um cubículo dos anos 80 em pixel art 16 bits; um co-work preto e vidro) para quatro ferramentas.

| Tela | Arquivo | Origem | Veredito |
|---|---|---|---|
| **Operador, dia 3, 10:30:** um cubículo, dois lugares demarcados para os próximos, cliente na porta, CI pendente | [escritorio-dia.png](escritorio-dia.png) | Claude Design, 17/out/2026 | **a referência da v0.3** |
| **Operador, dia 3, 23:00:** hora extra, foco 20, custo perto do teto, CI falhando | [escritorio-noite.png](escritorio-noite.png) | Claude Design, 17/out/2026 | **a referência da v0.3** |
| Cubículo, dia, HUD completo em português correto, dois cubículos vazios | [escritorio-retro-image2.webp](escritorio-retro-image2.webp) | Image2 (ChatGPT) | referência de layout |
| Co-work preto e vidro, bancada com um lugar ocupado e cinco vazios, minimapa com legenda | [escritorio-moderno-image2.webp](escritorio-moderno-image2.webp) | Image2 (ChatGPT) | o escritório que cresceu |
| Cubículo isométrico, o visual mais fiel ao Mega Drive, texto do histórico inventado | [escritorio-retro-nano-banana.webp](escritorio-retro-nano-banana.webp) | Nano Banana (Google) | referência de paleta e tipografia do HUD |
| Co-work isométrico, barra de progresso duplicada, kanban sem a coluna "fazendo" | [escritorio-moderno-nano-banana.webp](escritorio-moderno-nano-banana.webp) | Nano Banana (Google) | só clima |
| Ilustração de perto, sem HUD: o melhor Camps (barba, óculos, camisa vermelha, jeans) | [escritorio-retro-midjourney.webp](escritorio-retro-midjourney.webp) | MidJourney | referência de retrato e capa |

### O protótipo navegável (Claude Design, 08/11)

Em [escritorio/](escritorio/): o escritório em página, na mesma linha do estúdio do CampsCast — dois andares em corte em pixel art, o Camps e os robôs (Revisor, Integrador, Pesquisador, Mensageiro e o Vigia do estúdio), os estados pelo relógio de São Paulo, o replay do dia, o painel do operador, as fichas e o "abra um ticket". Tudo é demonstração: a equipe, os modelos e o dia 06/11 foram inventados para desenhar. Os dados vêm de dois JSON no contrato `campsverso.escritorio/1` ([CONTRATO.md](escritorio/CONTRATO.md)); como abrir e o que falta, no [LEIAME.md](escritorio/LEIAME.md).

- **Origem:** o Claude Design entregou os arquivos em 08/11/2026, às 22:31, na pasta do CampsCast (`~/CampsCast/prototipos/escritorio/`), por engano. Movidos para cá em 14/11/2026, sem alteração além do caminho no LEIAME. O projeto no Claude Design não aponta para a pasta local: ela é uma cópia.
- **Fora do lint:** a pasta está nos `ignores` do `eslint.config.js`. É JavaScript de navegador, sem os tipos e as regras do projeto, e o `make check` não deve julgar referência visual.
- **Relação com a v0.4:** é a referência mais completa do escritório até aqui, mas não é especificação. Pela ADR-0077, o cartucho do escritório usa a vista de cima com arte LPC, como a fazenda, e os robôs do protótipo não entram como estão (no Campsverso, robôs são ferramentas e nunca LLM). O corte em dois andares fica como referência do site, o replay de um dia, para depois da v0.4.

### Por que o par do Claude Design é a referência

Vista de cima em 3/4 ortogonal, como a fazenda e a arte LPC (as isométricas não servem de referência de mapa); HUD em grade fixa; o painel do operador completo; todo o texto em português correto; os dois cubículos futuros demarcados em linha tracejada, que contam a história do "vamos colocando mais mesas"; e a noite com o orçamento perto do teto, três CIs vermelhos e "foco 20: avalia encerrar o dia", que é um dia ruim inteiro contado pela linha do tempo. O estilo é pixel art de 16 bits de verdade, com paleta curta.

### O que as referências ensinaram

- **A linha do tempo em linguagem natural** ("abriu o PR #41 (ticket 12)", "vai atender após os testes", "custo perto do limite diário") é muito mais legível que `action.accepted · water plot-e-03`. O rótulo de cada evento pode ser declarado pelo cartucho, como as métricas (tarefa no `futuro.md`).
- **Os pensamentos do agente** ("plano: ticket 12 em 3 passos", "replanejou o ticket 12") aparecem como `interno` nas imagens. No nosso modelo são `agent`: a intenção do controlador é um evento do agente; `internal` é regra oculta. O aviso de orçamento é `ops.*`, do operador.
- **Os lugares demarcados** para os próximos cubículos e as cadeiras vazias na bancada moderna são a forma de mostrar crescimento sem construir nada antes da hora.
- **O minimapa com legenda** (proposta moderna do Image2) será necessário quando o escritório ficar maior que a tela, e serve ao vilarejo.
- **O retrato:** o Camps de óculos do MidJourney é o candidato a retrato do dev no HUD, no lugar do recorte do sprite.
- **A noite** mostra o que o orçamento e as necessidades significam no escritório: a barra de custo em vermelho, energia 25, foco 20, café 5/5.

### Já de acordo com o que existe

- HUD em grade com posições fixas (M6) e a barra de progresso sobre o avatar (M5), com o nome da ação e o percentual.
- A linha do tempo por visibilidade, com três cores.
- Necessidades genéricas do kernel: energia, foco e café são dados do cartucho, como fome e energia na fazenda (ADR-0025).
- As métricas do dia declaradas pelo cartucho (ADR-0054): tickets entregues, PRs mesclados, CI verde, rodadas de revisão, custo de hoje.
- A arte em camadas com manifesto (ADR-0053): o gênero `office` traz os móveis; o cenário traz o Camps programador.
- O kernel já itera vários avatares e aceita um controlador por avatar na configuração do mundo.

### A ajustar ou decidir no plano da v0.3

1. **O relógio a 1× e 6×,** em vez dos 72× da fazenda, e a ação que dura "até" a oficina terminar (decisão 4 da ideia; pede ADR porque toca o princípio 7).
2. **Tickets como itens do mundo** com o atributo `status` (a fazer, fazendo, revisão, publicado); o quadro desenha os itens.
3. **O cliente:** o balão "novo ticket" nasce de um comando (`cmd.office.ticket.create`, por exemplo) e do evento correspondente. O humano pode entrar como avatar ou por um painel de conversa (ver o estúdio, abaixo).
4. **`publicar`** é uma ação validada pelo kernel: recusada com o CI vermelho.
5. **"Hora extra"** é uma regra visível do mundo (depois das 18:00 o foco cai mais rápido), não um aviso da tela.
6. **"CI do PR #41 pendente"** marcado como `interno` nas imagens seria `world`: o CI é um fato externo, não uma regra oculta.
7. **Vários avatares** na percepção, no gateway (posse por avatar) e na tela, antes do segundo agente.

## O escritório depois do M23 (15/11)

O M23 entregou o escritório em arte LPC. Na partida dele, o usuário achou que o LPC "ficou com uma cara estranha": serve para uma primeira versão, mas o alvo é outro. O alvo de agora é a `escritorio-retro-image2.webp`, acima. O alvo maior é a mesma sala crescendo, de um dev ao squad. Estas referências se juntaram às de cima:

| Tela | Arquivo | Origem | O que ensina |
|---|---|---|---|
| O escritório que cresce em três quadros: um dev; o dev e o revisor; o squad, com a mesa de reunião | [escritorio-crescimento.webp](escritorio-crescimento.webp) | não registrada; o mesmo estilo da `escritorio-retro-image2.webp` | o crescimento por peças: cubículos novos no mesmo chão, o quadro com uma coluna a mais |
| O prédio em quatro salas (pesquisa, roteiro, estúdio, arte) e a recepção com o vigia, em vista de cima | [escritorio-quatro-salas-image2.webp](escritorio-quatro-salas-image2.webp) | Image2 (ChatGPT) | a planta com várias salas e um corredor, o vigia na recepção, a luz quente das luminárias; serve ao estúdio do CampsCast |
| O Campsverso Companion: o escritório num aparelho de mesa, com o toque num agente, os detalhes da tarefa, os comandos simples e o PR até a entrega | [companion-replay.webp](companion-replay.webp) | não registrada | uma vertente possível: o replay e o acompanhamento do mundo num aparelho à parte, só com o que o contrato `realtime` já entrega |

**O teste de arte.** O pedido está em [briefing-arte-escritorio.md](briefing-arte-escritorio.md), agora na v2: duas fases, a imagem-alvo só para cores e materiais (a perspectiva dela não cabe na grade), as regras de encaixe (âncora, pegada, camadas), o mapa das folhas e a API de exportação.

### A arte da fase 1 (15/11)

Em [escritorio-arte/](escritorio-arte/): a fatia que basta para decidir entre a arte nova e a LPC, desenhada em código na vista de cima em 3/4, com uma paleta de 45 cores.

- **O que tem:** o chão, as paredes e a porta; a janela de dia e de noite; o relógio; o quadro dos pedidos em módulos e as fichas soltas; o cubículo (a mesa com a tela animada, a cadeira em duas camadas, a divisória em 16 peças, o rack com o botão de publicar); o arquivo, a planta e a lixeira; o Camps, o gerente e o vigia andando e parados, e o Camps sentado e digitando.
- **A planta nova (15/11, à noite):** quatro cubículos em duas fileiras, à esquerda; o quadro dos pedidos à esquerda na parede; a sala de descompressão em cima à direita (o sofá virado para a TV com o videogame, puffs e tapete); a copa embaixo à direita (máquina de café, balcão com pia e micro-ondas, geladeira, bebedouro e duas mesinhas); e o banheiro com teto colado à parede de baixo, com as duas portas no corredor, fora da sala. O rack do servidor e o sofá de lado ficaram para depois. As coordenadas estão no pedido, em "A planta proposta"; elas diferem da bíblia §3 e do `map.tmj` de hoje (ADR-0080), e quem cuida do mapa decide.
- **As animações e a luz (15/11, à noite):** usar, beber, comer sentado, carregar a marmita e sentar no sofá para ver TV ou jogar, para o Camps e o gerente; o relógio com as 12 horas; o arquivo com duas gavetas abertas; a TV com jogo e telejornal; a marmita; o quadro dos pedidos com três colunas, que começa vazio e anda com as fichas; e a luz da noite (as luminárias das 18h às 21h, o escuro depois das 21h com a lanterna do vigia, o corredor sempre aceso), com as tabelas em `metadados.json`. A prévia ficou em cinco cenas, com um GIF cada em [previa/](escritorio-arte/previa/). As folhas só cresceram no fim: as linhas e os quadros que o manifesto usa não mudaram, menos o quadro 0 do relógio, que agora marca 12h.
- **A oficina dos robôs (16/11):** a bancada no cubículo ao lado do dev, no lugar da mesa vaga, com o painel de ferramentas, o multímetro, o osciloscópio e os `apoios` dos robôs no tampo; o robô de mesa de um corpo-base (o testador, o revisor e o publicador), com parado, trabalhando, passou e falhou; e três quadros novos no monitor do dev (lendo, testes verdes, testes vermelhos). Entram duas cores emissivas, `ledVerm` e `ledCiano`: a paleta vai a 47.
- **Os ajustes finos (18/11, o pedido):** em [briefing-arte-baloes.md](briefing-arte-baloes.md), com os recortes de [rotulos-antes.png](rotulos-antes.png): o balão de ação com um ícone por ação, no lugar do texto sobre a cabeça; a etiqueta e o balão de fala em nove fatias; uma fonte pixel com os acentos do português; o corredor mais discreto; e duas plantas novas. Chegou na mesma noite e entrou na tela em 19/11 (o adendo da ADR-0082).
- **Os ajustes finos, a arte (18/11):**
  - **o balão de ação** (24 × 24, âncora (12, 24)), claro, com a ponta no meio, o `miolo` do ícone e o fio do `progresso` na base; sentado à mesa, de costas, ele vai para o lado da cabeça (`naMesa`), para não cobrir o monitor;
  - **25 ícones** de 16 × 16 em `icones.png`: 14 do escritório e 11 da fazenda, sem texto além do "Zz";
  - **a etiqueta escura e o balão de fala** em nove fatias de 8 × 8, com a ponta da fala à parte (`baloes.png`, com as `pecas` e a cor do texto de cada moldura);
  - **uma fonte pixel** de 8 × 12 (`fonte.png`), com 109 glifos e os acentos do português, desenhada no branco da paleta;
  - **o corredor** num granilite escuro, na penumbra à noite com as faces que dão para ele (a porta aberta mostra o piso novo);
  - **duas plantas** na `planta.png`: a espada-de-são-jorge no vaso de cerâmica e a costela-de-adão no cesto de palha.
- **O M25, o ciclo fecha (20/11, o pedido):** em [briefing-arte-m25.md](briefing-arte-m25.md): o robô do briefing (âmbar, cabeça redonda, uma pasta de documentos), o publicador carimbando e enviando o envelope, a placa da versão na parede (rodando, atualizando e voltou, com o texto escrito pela tela) e os selos de PR nas fichas do quadro, com os mesmos quatro em ícones de 16 × 16 e o ícone de atualizando.

  A paleta continua com 47 cores. As outras folhas não mudaram um pixel; a coluna 0 da planta e os quadros 0 e 1 da parede de baixo também não. Os balões, a fonte e os ícones ficam acima da luz. A prévia (20 × 16) mostra os balões em todas as cenas, a fala longa no pedido e a etiqueta "Jogando videogame" sobre os dois no sofá; passar o mouse sobre alguém mostra o nome da ação.
- **O M25, o ciclo fecha (20/11):** o pedido em `briefing-arte-m25.md`.
  - **o robô do briefing** (`robo_briefing.png`), amarelo, de cabeça redonda e com a pasta: folheia a pasta e uma folha entra nela; passou com a pasta fechada; falhou com as folhas espalhadas;
  - **o publicador com o trabalho dele** (`robo_publicador.png`, linhas 1 a 3; a linha 0 não mudou): carimba o envelope, que sobe e some; passou com o envelope de selo verde acima da cabeça; falhou com o envelope de X caído na bancada;
  - **a placa da versão** (`placa_versao.png`, 64 × 64, na parede ao lado do relógio, colunas 13 e 14): metal escovado, com a luz verde, âmbar, apagada e vermelha, e o retângulo do texto (`texto`) e o tile (`posicao`) no `metadados.json`;
  - **os selos do PR** (`selos.png`, 6 × 6): um adesivo escuro no canto da ficha, com o ramo, a ponta verde ou vermelha, e o mesclado em azul; e os mesmos quatro, mais `atualizando`, no fim de `icones.png`.

  Entra uma cor, `ledAmbar`, emissiva: a paleta vai a 48. Na prévia, uma cena nova, "16:00 · o PR e a versão nova": a placa troca de `b28dab7` para `7c6b8ac`, o dev entrega, o publicador carimba e a ficha ganha o selo; os três robôs ficam na bancada em todas as cenas, e as fichas com selo também à noite.
- **A placa numa linha só (21/11):** a `placa_versao_linha.png` (96 × 64, pegada 3 × 1, nas colunas 13 a 15) substitui a `placa_versao`: comprida, da altura do relógio e alinhada com ele, sem a luz, porque o estado passa para a barra de cima da tela. A tela escreve o commit e o dia numa linha (`89f4167 21/11`), no retângulo `texto`. A `placa_versao` de quatro quadros fica na folha até a tela trocar. E o "." da fonte passou para a coluna 0 da célula, como a tela já o recortava.
- **Como abrir:** [escritorio-arte.html](escritorio-arte/escritorio-arte.html), no navegador, mostra a sala animada, a paleta e a prancha, com um "baixar PNG" por folha. As folhas já exportadas estão em [folhas/](escritorio-arte/folhas/), com o [metadados.json](escritorio-arte/folhas/metadados.json) para o manifesto, e a prévia em [previa/](escritorio-arte/previa/).
- **Exportar de novo:** da raiz, `NODE_PATH=apps/ui/node_modules node docs/design/escritorio-arte/ferramentas/exportar-folhas.js docs/design/escritorio-arte/escritorio-arte.html <pasta>`, com o Playwright do `apps/ui`.
- **Origem:** o Claude desenhou numa sessão do Cowork, em 15/11/2026, e não no Claude Design; o pedido serviu igual. O desenho é original: nada vem da LPC nem de outros pacotes.
- **Fora do lint:** a pasta está nos `ignores` do `eslint.config.js`, como o protótipo.
- **O que falta:** as decisões em aberto do pedido (os agentes humanos ou robôs; a altura da parede do fundo) e o passo 2 em diante: o manifesto de teste e as capturas lado a lado com a LPC.

Uma quarta referência fica fora do repositório: a capa de um vídeo do YouTube sobre jogos de Mega Drive, que não é nossa. Ela mostra o clima de 16 bits que se quer: vista de cima em 3/4, folhagem densa, sombras marcadas e um personagem pequeno num cenário rico.

## A tela do escritório, a versão retrô (21/11)

A tela inteira redesenhada com o usuário: o mapa dentro de um monitor de tubo, o quadro em madeira e cortiça com abas, a conversa com menções, a barra de baixo com o relógio, as pessoas e os comandos, o Sobre, a gaveta do operador, as mensagens do sistema e a prancheta do novo pedido; e o tablet e o celular.

- **O pedido:** [briefing-tela.md](briefing-tela.md), para a implementação na `apps/ui`: as medidas, os tokens, o comportamento, de onde vem cada dado e como conferir. Nenhum contrato novo.
- **Os prints:** [escritorio-tela/](escritorio-tela/), 13 telas nos tamanhos do MacBook Pro, do iPad e dos celulares, com dados de exemplo.
- **A arte da moldura:** [escritorio-arte/tela/](escritorio-arte/tela/), em 1x, com o `tela.json`: o ícone (o monitor com um mundo dentro, a opção 1), a cortiça, a caneta e o prendedor da prancheta, e dois ícones de chip.
- **Origem:** o Claude desenhou numa sessão do Cowork, como canvas do Claude Design, em 21/11/2026; o canvas interativo fica na conta do usuário. O usuário escolheu a versão B (a retrô) entre duas propostas, o ícone 1 entre quatro, e pediu os ajustes que o pedido lista.

## O elenco novo, os retratos e o relógio (22/11)

O segundo pedido da tela, depois da tela retrô no ar: [briefing-tela-2.md](briefing-tela-2.md).

- **O relógio de 7 segmentos:** a hora da barra de baixo num visor escuro, com os dígitos acesos em verde e os apagados quase pretos, como um relógio digital dos anos 90. A folha é [tela/relogio_7seg.png](escritorio-arte/tela/relogio_7seg.png), em células de 12 × 20, descrita no `tela.json`.
- **O gerente novo:** parecido com o usuário, com cabelo escuro de topete, barba com o queixo grisalho, camisa social azul e calça bege. Vem em duas folhas: `gerente_camisa.png` (as mangas dobradas) e `gerente_blazer.png` (o blazer azul-marinho por cima, sem gravata). As referências foram duas imagens do Nano Banana que o usuário mandou. O gerente antigo, o senhor de terno, fica em `gerente.png` para outros usos.
- **O elenco novo:** quatro folhas para os próximos lugares, com todas as animações:
  - `tiago.png`: crespo, moletom e fone;
  - `dandara.png`: black power, argolas e blazer vermelho;
  - `livia.png`: rabo de cavalo ruivo e saia;
  - `kenji.png`: franja, gola alta e crachá.
  A prévia, os seis andando, está em [previa/elenco.gif](escritorio-arte/previa/elenco.gif).
- **Os retratos:** um busto de frente em 40 × 40 para cada personagem, parado e piscando, em [folhas/retratos.png](escritorio-arte/folhas/retratos.png), para os chips e a conversa. Ele substitui o recorte do sprite.
- **O que não mudou:** as folhas de antes ficaram iguais, pixel a pixel, e a paleta continua com 48 cores. Os personagens novos saem do mesmo gerador parametrizado do Camps, com penteados, roupas e acessórios novos.
- **O monitor maior, aprovado:** a barra de baixo vira o painel do monitor, com o relógio, as pessoas e o assumir, e o "Escrever pedido" vai para o cabeçalho do quadro. A sala escala para a altura toda, a 1,09x num 1288 × 720 e a 1,28x num 1456 × 816. O gabinete abraça a tela, sem as caixas de som, e a coluna da direita fica com o resto da largura.
- **As fichas quadradas e a ficha aberta:** a cortiça mostra quadrados só com o número, o tamanho, o título e os selos. Um clique abre a ficha inteira na prancheta, em leitura, com o carimbo do estado, o PR, o patch e o devolver.
- **O gerente fica de blazer**, a escolha do usuário. Os prints novos estão em [escritorio-tela/](escritorio-tela/): `grande`, `grande-1288`, `fichas` e `ficha-aberta`.

## A tela do dev (22/11)

O terceiro pedido da tela: [briefing-tela-3.md](briefing-tela-3.md). Ele dá forma à tela do dev que entrou com a ADR-0089, no ramo `m23-bases`.

- **O computador do dev:** o modal é um monitor bege, como os da sala, com um terminal de fósforo verde em fundo preto, na letra VT323. Ele tem linhas de varredura, vinheta, um brilho leve e uma tremida de vez em quando.
- **Cada passo da sessão vira um comando de bash,** com o prompt `camps@oficina:~/pedido-2$`, a ferramenta, o arquivo e a hora. O resultado vem no estilo da inicialização do Linux: `[  OK  ]`, `[FALHOU]` e `[ ROBÔ ]`. Embaixo, uma barra de status como a do `tmux`, com o pedido, as mãos, o modelo, o tempo, os passos, o custo e "● AO VIVO".
- **Animado e só para acompanhar:**
  - o passo novo entra deslizando e o comando se digita;
  - depois do último passo, o prompt espera com o cursor piscando;
  - a tela segue o fim, a menos que a pessoa suba para reler;
  - não há onde digitar.
- **De qual dev é:** são quatro sinais:
  - a plaqueta do gabinete, com o retrato e "Tela do Camps · o dev · LLM · mesa 1";
  - o `login: camps`;
  - o prompt;
  - o `[camps]` da barra.
  Com mais de um dev, a plaqueta vira um seletor.
- **Como abrir:** pelo computador dele na sala, que ganha um contorno amarelo ao passar o mouse, ou pelo botão de monitor no chip.
- **Nada muda nos dados:** a tela usa a sessão da projeção como ela é. As respostas do modelo entre os passos ficam como opção, porque pedem contrato.
- **Os prints** estão em [escritorio-tela/](escritorio-tela/): `tela-dev`, `tela-dev-fim`, `tela-dev-vazia` e `tela-dev-celular`.

## O menu, os comandos e os créditos (22/11)

O quarto pedido da tela: [briefing-tela-4.md](briefing-tela-4.md).

- **As três janelas que ainda estavam no visual antigo** ganham a moldura do Sobre: o bisel creme, a barra listrada com a caixinha de fechar e a Pixelify no título.
  - **O menu do clique direito** abre colado ao clique, com um rabicho, e põe um contorno amarelo na coisa clicada. Cada ação tem o ícone, a duração e, quando não vale, o porquê. Os campos de escolha, o interior dos contêineres e a ficha da opção cabem no mesmo desenho.
  - **Os comandos** vêm em duas colunas, Mouse e Teclado, com teclas e um mouse desenhados. Só aparece o que vale no mundo e na tela.
  - **Os créditos** juntam as peças por grupo de autores, com as licenças em selos e as fontes da tela. A frase do LPC sai do escritório, que é todo desenho próprio.
- **O quadro da parede passa a ter quatro colunas,** uma por coluna da tela. A mudança é só no `decor.json` e no `art.json` do cenário; a arte já servia.
- **O interruptor não se perdeu:** o mundo ao vivo volta de um snapshot, e os sistemas `OnSessionStart` não rodam na recuperação. O briefing propõe a correção. A arte do interruptor foi refeita, e a folha de ícones ganhou a lâmpada acesa e a apagada.
- **Os prints** estão em [escritorio-tela/](escritorio-tela/): `menu`, `comandos`, `creditos` e `janelas`.

## A reforma do escritório (28/11)

O pedido de arte de 28/11, a partir do print da tela rodando: [briefing-arte-reforma.md](briefing-arte-reforma.md).

- **Já pode entrar:**
  - **A placa da versão** vai para o canto de cima à direita, acima da TV.
  - **A parede de baixo** sobe para a altura do banheiro, com uma porta de verdade, fechada, que abre quando alguém passa. Ao lado ficam a placa do Campsverso, o interruptor na altura da mão e o capacho.
  - **A janela** mostra São Paulo: as torres da Berrini, a Ponte Estaiada e a Marginal, de dia e de noite.
- **Para escolher:**
  - **A sala de reuniões,** no lugar do sofá e dos pufes, em três variações:
    - A, reunião de frente para a TV;
    - B, sala de estar com o cantinho;
    - C, o canto da conversa.
  - **A copa fechada,** em duas:
    - 1, como é, com a divisória baixa e a meia porta vaivém;
    - 2, o bloco único com a sala, de divisória alta.
- **As peças novas:**
  - as poltronas de couro vinho, o flip-chart, a mesa de reunião com o viva-voz e a mesa comprida da copa;
  - a divisória alta (a dos cubículos com vidro em cima);
  - quatro portas: a de entrada, a da divisória, a de lado e a vaivém.

  São 16 folhas novas, e nenhuma antiga mudou.
- **A escolha (29/11):**
  - **A copa 1** está escolhida.
  - **A sala D** é nova e espera o OK. A reunião fica à esquerda, com a mesa de madeira, o retroprojetor, a tela na parede, o flip-chart no canto e só cadeiras de madeira. A TV fica à direita, com o tapete, um sofá de dois lugares e a mesinha com o abajur.
  - **Os arquivos** vão para perto do banheiro.
  - O briefing, no §7, traz a planta da sala e da copa para implementar.
- **A planta nova (29/11):** aprovada pelo usuário em 29/11.
  - **Os cubículos** encostam na parede da esquerda.
  - **O corredor central** fica com dois tiles e recebe os vasos e os arquivos.
  - **Na parede do fundo,** o quadro, o relógio e a janela vão uma casa para a esquerda.
  - **A sala D** fica maior. Ganha uma meia divisória entre a reunião e a TV. A tela de projeção e o flip-chart trocam de lugar.
  - **A placa da versão** cresce.
  - **A copa 1** ganha uma coluna.
  - **As divisórias** chegam até as paredes.
  - **Os ajustes de 29/11:**
    - os arquivos encostam nos cubículos;
    - o vidro da sala se divide por igual, em quatro painéis;
    - a porta é só da reunião, e a TV fica aberta;
    - as divisórias começam na mesma altura;
    - a da copa passa por trás da parede.
  - **O flip-chart** volta a duas folhas (em branco e com as anotações de canetão azul). Os dez desenhos de desenvolvimento de software foram para a tela de projeção, como slides.
  - **A segunda rodada de 29/11:**
    - a reunião vai para a direita, encostada nas paredes do escritório;
    - a TV vai para a esquerda, aberta pela lateral e por baixo;
    - a porta da reunião fica no meio, longe do bebedouro;
    - a placa da versão vai para a face da parede de baixo, do lado do corredor, à direita.
  - **O fechamento de 29/11:** o relógio vai para a coluna 11, entre a janela e a TV; o móvel da TV anda 16 px para a esquerda e fica centrado no tapete.
  - **A imagem** é a `planta.png`.
- **As imagens:** [escritorio-arte/previa/reforma/](escritorio-arte/previa/reforma/) (as variações na sala inteira, com a `salaD`) e [escritorio-arte/previa/entrada.gif](escritorio-arte/previa/entrada.gif) (a porta).

## O setup do escritório (29/11)

O pedido de 29/11: a tela de setup, para quem baixa o Campsverso do GitHub e quer subir o próprio escritório. O briefing é [briefing-setup.md](briefing-setup.md).
- **As escolhas do usuário:**
  - um instalador dos anos 90 na primeira vez, em `/instalar`;
  - depois, o mesmo conteúdo num painel, em `/configurar`;
  - o login com três papéis: o dono, o gerente e o visitante;
  - primeiro as telas; a biblioteca de avatares fica para a rodada 2.
- **As telas:** os quadros da página 11 do canvas (20 desde 05/12), com as imagens em [setup/](setup/):
  - o mapa;
  - o login;
  - os passos do instalador;
  - o editor de personagens, nas duas abas;
  - o instalando e o pronto;
  - o painel.
- **As peças novas de avatar, de amostra:**
  - o coque, o liso comprido e a careca;
  - a camiseta listrada, o vestido e a bermuda;
  - a mochila, os óculos escuros e o boné em qualquer cor.

  Estão em `escritorio-arte.html`, no motor (`04-personagens.js`, `04b-retratos.js`), com as amostras do editor em `08-setup.js`. As folhas que já existiam não mudaram nenhum pixel.
- **Os ajustes de 29/11, à tarde:**
  - o login fica sem o vigia e sem nada do escritório atrás;
  - o expediente vira uma grade 2 × 2 de cartões do mesmo tamanho;
  - os robôs saem do passo 7, por enquanto;
  - "rede de casa" vira "rede local";
  - nenhum texto cita Mac, Windows ou Linux.
- **O editor de personagens em detalhe (página 12):**
  - o mapa;
  - as quatro abas: Quem é, A aparência (o corpo e o rosto, o cabelo, a roupa, os sapatos e os acessórios), O trabalho e A prévia, com a Bia na sala e a folha inteira.

  A bermuda sentada e a mochila, que some na mesa e no sofá, entraram no motor.
- **O instalador fechado (29/11):**
  - o passo 8, o acesso e os dados;
  - o passo 9, a revisão;
  - os três erros: o requisito que falta, a chave recusada e a instalação que parou;
  - o convite do gerente, com o convite vencido.

- **O painel (29/11):**
  - a aba O elenco, com a troca marcada (sai o Kenji, entra a Lívia);
  - a confirmação do mundo novo: o que acontece, o que vai junto, quando, e digitar o nome do mundo;
  - a aba O mundo: o atual, o agendado, a demonstração e o arquivo.

- **A biblioteca de avatares, rodada 2 (29/11, página 13):**
  - o corpo com cintura e três alturas;
  - seis penteados novos e duas cores;
  - seis roupas de cima, três de baixo, a bota e o chinelo;
  - seis acessórios.

  Seis pessoas de amostra vestem tudo, em 13 poses e na sala. O editor da página 12 já mostra as peças novas. As folhas de hoje não mudaram nenhum pixel.

  O setup entra depois do fechamento da v0.4, provavelmente na v0.5.

- **A revisão de 05/12:** o instalador mais enxuto, em 8 passos. Os passos sem artigo, a Conta no lugar do dono (o papel vira proprietário), o Escritório com o expediente e os feriados (sem o id, a semente e o relógio), os Modelos com o interruptor e o Google, o Orçamento sem o revisor e a Revisão só com o resumo. O Elenco escolhe entre os personagens prontos: o editor fica só na página 12, para uma versão depois. O simulador do caminho feliz, para mostrar, é [setup/simulador-instalador.html](setup/simulador-instalador.html): um arquivo só, sem rede, com a instalação animada.
- **O editor revisto (05/12, página 12, para o instalador 2.0):**
  - as abas e os grupos sem artigo, e "Salvar" no rodapé;
  - um card "em breve" no fim de cada lista;
  - o cabelo sem o coque dos três lados;
  - o Trabalho com a Mente e as Mãos lado a lado, sem a mesa, o horário e o "vem quando o gerente entra";
  - a Prévia leve: a sala, os chips e as dez animações.

  A demonstração que funciona é [setup/demo-editor-personagens.html](setup/demo-editor-personagens.html): o motor de arte redesenha a pessoa a cada escolha. Nada é salvo.

## O editor de mapas (05/12)

O pedido de 05/12: montar o escritório com blocos prontos, de qualquer tamanho, maior que a tela, com rolagem nos dois sentidos. É complementar ao instalador e ao editor de personagens e entra com eles, na v0.5. O briefing é [briefing-editor-mapas.md](briefing-editor-mapas.md).
- **As telas:** 12 quadros na página 14 do canvas, com os prints em [mapas/](mapas/):
  - o mapa;
  - o editor com a sede rolando;
  - o terreno e os modelos;
  - os blocos;
  - as salas novas;
  - as mesas e a reunião, que dependem do elenco;
  - a copa e a TV;
  - as cores, a janela, a entrada e os banheiros;
  - a conferência e o guardar;
  - a sede de 44 × 28, de dia e à noite.
- **A arte nova:** 14 folhas, em [mapas/folhas-novas/](mapas/folhas-novas/):
  - a estante, o fichário e o oráculo;
  - a mesa do podcast, a espuma e o "no ar";
  - a poltrona do auditório, o tablado, o púlpito e o telão;
  - o ar-condicionado;
  - a mesa comprida da reunião e a cadeira de frente;
  - os pisos.

  O motor com as salas novas é `mapas/escritorio-arte-mapas.html`, separado do motor de hoje para não mudar o que a v0.4 exporta. As 73 folhas de hoje não mudaram nenhum pixel.

## O estúdio (depois do escritório)

Duas propostas do Claude Design para o estúdio do podcast, guardadas para quando ele chegar (ADR-0055 o põe depois do escritório, sobre a porta de efeitos externos que o escritório constrói).

| Tela | Arquivo | O que ensina |
|---|---|---|
| Estúdio em 3D isométrico no navegador (câmera que gira), cinco papéis com crachá, cabine "on air", pauta do dia na lousa, "episódio de amanhã 45%", custo e tokens do dia | [estudio-3d-claude-design.webp](estudio-3d-claude-design.webp) | o renderer 3D do `futuro.md` sobre o mesmo contrato `realtime`; o balão de pensamento do jornalista ("confirmar na fonte oficial") é um evento `agent` com a intenção; custo e tokens no HUD são a guarda de orçamento do M9 |
| Painel de produção: lista de agentes com produzir, aguardar e desligar; pipeline noturno; etapas (pesquisa, roteiro, gravação, edição, arte, publicação); onde foi publicado; e um chat com um "diretor de produção" que comanda tudo por mensagem | [estudio-painel-claude-design.webp](estudio-painel-claude-design.webp) | o cliente por chat: o humano fala com o mundo por um painel de conversa que vira comandos, em vez de só andar com um avatar; o estado por agente e as etapas do método visíveis; "publicado em" é a lista de efeitos externos, que no escritório são os PRs e o CI |

Os nomes dos agentes e do diretor nas imagens foram inventados pela ferramenta. O painel não é uma tela de jogo; vale pelo padrão de interação, que serve ao escritório antes do estúdio.

## O FOS 9000, antes o Oráculo (06/12)

O pedido de 06/12: a sala e a tela do Oráculo, a memória da empresa dona do escritório. Ele lê, responde e propõe; não decide, não apaga sozinho e não pesquisa na internet. Entra na v0.5 ou depois. O briefing é [briefing-oraculo.md](briefing-oraculo.md).
- **A escolha:** o B, o mainframe com o olho e a impressora.
- **O nome:** FOS 9000. Como o HAL 9000 é o IBM com cada letra um passo atrás, o FOS é o GPT; e "fós" lembra o fósforo do olho.
- **A cor:** o fósforo lilás, só dele (o verde é do dev; o âmbar, do aviso).
- **A página 16 (vale sobre a 15):** 31 quadros, com os prints em [fos9000/](fos9000/):
  - o nome, a sala, os estados, o mapa com o selo e o dev consultando;
  - a tela mais simples: o menu e a seção, sem a coluna da ficha; a ficha num modal, e um arquivo só com "Abrir";
  - a Revisão em primeiro, perguntar, o acervo em lista e em gavetas, Carregar dentro do acervo (alternativas A e B), ensinar, as rotinas (em breve), o registro e o estado;
  - os lotes, o vazio, carregando, sem o modelo, o acesso, o atalho, a entrada na casa, o tablet, o celular e o que ficou em aberto.
- **A página 15:** as três presenças (A, o androide; B, o mainframe; C, o arquivo vivo) e a primeira versão da tela, no escritório de papel dos anos 80. São 31 quadros, com os prints em [oraculo/](oraculo/). O outro caminho, a tela toda em fósforo roxo, saiu.
- **A arte nova:** 9 folhas, em [oraculo/folhas-novas/](oraculo/folhas-novas/), no motor em [oraculo/escritorio-arte-oraculo.html](oraculo/escritorio-arte-oraculo.html). As 87 folhas de antes não mudaram nenhum pixel.

## Os cartuchos novos: Camps Research Studio e CampsCast (06/12)

Dois rascunhos de cartuchos futuros, cada um em três variações. Cada variação muda o conceito inteiro: o mapa, a recepção e o jeito de pedir.
- **Os briefings:** [briefing-research-studio.md](briefing-research-studio.md) e [briefing-campscast.md](briefing-campscast.md).
- **O Camps Research Studio (página 17, 17 quadros):** o escritório de pesquisa sob encomenda.
  - As variações: A, o catálogo na vitrine (a recomendada); B, o balcão de atendimento; C, a mesa de operações.
  - Os prints estão em [research-studio/](research-studio/).
- **O CampsCast (página 18, 17 quadros):** o estúdio do podcast diário de IA, do briefing ao Spotify.
  - As variações: A, a rádio com a grade da semana (a recomendada); B, a redação com a mesa de pauta; C, a produtora em linha com o diretor de produção.
  - Os prints estão em [campscast/](campscast/).
- **A recepção:** nova no mapa. Tem o painel com o logo, o nome e a placa da versão do cartucho e do Campsverso.
- **A tela do jogador:** o quadro dos pedidos dá lugar a um painel especializado em cada variação.
- **A arte nova:** 15 folhas e 9 blocos do editor de mapas, em [cartuchos-novos/](cartuchos-novos/), com os seis mapas e o motor ([escritorio-arte-cartuchos.html](cartuchos-novos/escritorio-arte-cartuchos.html)). As 96 folhas de antes não mudaram nenhum pixel.

## O projeto: o pedido, a especificação, o plano e o mural (19/12)

O pedido de 19/12, revisto pelo usuário no mesmo dia: como se abre, se planeja, se acompanha e se ajusta um projeto, a tarefa grande que o M35 trouxe ao escritório, e como a sala de reuniões entra nisso. É um rascunho de desenho, feito enquanto o M35 anda; o briefing é [briefing-projeto.md](briefing-projeto.md).
- **A página 19 (25 quadros):** os prints estão em [projeto/](projeto/).
- **O ciclo:** o pedido, a reunião de abertura, os limites, o plano, o trabalho e a entrega.
- **Abrir, em dois passos:** um modelo (funcionalidade nova, corrigir um defeito, só especificar, um sistema novo), o nome e um texto livre; depois, quem vai à reunião.
- **A reunião de abertura:** os devs perguntam o que falta, e sai a especificação. É o caminho do Spec-Driven Development (o Spec Kit, do GitHub, e as specs do Kiro).
  - Oito perguntas mínimas, por modelo; no máximo cinco por reunião, cada uma com opções e uma recomendada.
  - O critério de aceite tem forma fixa: "QUANDO isto, O SISTEMA DEVE aquilo".
- **Os limites e o plano:** os limites vêm depois da reunião, já com a sugestão; o plano volta para aprovar.
- **O mural:** aprovado o plano, cada tarefa é uma ficha no quadro de sempre.
  - A aba "Quadro" é o kanban clássico; uma chave no alto do painel troca entre o projeto e os pedidos soltos.
  - Na dúvida, o dev levanta a mão.
- **Acompanhar:** o chip no alto, as abas Plano e Pessoas, o placar na parede, a janela do dev e a janela do projeto (visão geral, linha do tempo, tempo e custo).
- **Ajustar:** a tarefa que travou e as quatro travas, a mudança no plano com o efeito, e os avisos na tela e no telefone.
- **A sala de reuniões:** a abertura, o repasse do dia, a de rota, a de entrega e a de fecho, com pauta, rodadas e fim.
  - O repasse acontece uma vez por dia, com todos; um projeto que cabe num dia não tem.
  - A ata é o que muda o mundo: os fatos, as fichas, uma ficha do FOS 9000 e o resumo no telefone.
- **O exemplo:** um projeto curto, de umas três horas, do fim de uma tarde ao meio da manhã seguinte.
- **Para todo cartucho:** o mesmo desenho no Research Studio e no CampsCast; os modelos, as perguntas, as funções e as travas são dados do cartucho.
- **A arte nova:** 6 folhas e 8 cenas, em [projeto/arte/](projeto/arte/), no motor em [projeto/arte/escritorio-arte-projeto.html](projeto/arte/escritorio-arte-projeto.html). As 111 folhas de antes não mudaram nenhum pixel.
- **O que pede do mundo:** o modelo e a especificação do projeto, as perguntas mínimas, a lista de passos de um dev, a previsão, o plano do dia e a reunião (o M37). Está no briefing, com oito perguntas em aberto.

## A equipagem: o Rafael, a Mei e o mapa de 32 × 16 (21/12)

A resposta ao pedido de arte do M38 ([briefing-elenco-novo.md](briefing-elenco-novo.md)) e ao pedido do usuário de 21/12: pôr o desenho em linha com o projeto, que passou a ter quatro devs e o mapa `fos`, e melhorar o mapa. É um rascunho de desenho; o documento é [briefing-equipagem.md](briefing-equipagem.md).
- **A página 20 (12 quadros):** os prints estão em [equipagem/](equipagem/).
- **O elenco novo:** o Rafael (OpenAI) e a Mei (DeepSeek), cada um com a folha no formato da Lívia e o retrato.
  - As folhas, a `retratos.png` com onze colunas e o acréscimo dos metadados estão em [equipagem/arte/folhas-novas/](equipagem/arte/folhas-novas/), prontos para ir para a pasta de folhas.
  - A pasta `escritorio-arte/folhas` não foi tocada.
- **Do pedido para o desenho:** a Mei usa uma jaqueta coral, e não o moletom verde-oliva, que repetia o do Tiago; o Rafael usa calça marrom, e não cáqui, que é a do gerente.
- **As quatro cores:** verde (Tiago), azul-claro (Rafael), amarelo (Lívia) e coral (Mei), no tronco, no chip e na bandeirola da mesa.
- **O mapa do projeto:** a variante `fos`, de 32 × 16, refeita com as mesmas peças nas mesmas casas.
- **A proposta:** as mesmas salas, paredes e porta, com seis mudanças que se adotam uma a uma.
  - O corredor central, os quatro devs juntos, a bandeirola de cada mesa, o canto do arquivo, a sala de TV com dois pufes e um vaso na ponta do corredor.
  - A tabela peça por peça e a conta dos caminhos estão no documento.
- **A arte:** os mapas em [equipagem/arte/mapas/](equipagem/arte/mapas/) e o motor em [equipagem/arte/escritorio-arte-equipagem.html](equipagem/arte/escritorio-arte-equipagem.html). As 117 folhas de antes não mudaram.
- **Em aberto:** seis decisões, com a recomendação de cada uma, no fim do documento.

## O que o ensaio mostrou (25/12)

O quinto pedido da tela: [briefing-tela-5.md](briefing-tela-5.md). Oito consertos sem desenho, que ficam no código, e três itens para o Claude Design: os chips da barra de baixo, o quadro sem duas fileiras de abas e a conversa num painel que desliza, com uma caixa de texto acima da cabeça do gerente. O pedido para a sessão de desenho, com o celular e quatro peças pequenas, está em [pedido-tela-6.md](pedido-tela-6.md).
