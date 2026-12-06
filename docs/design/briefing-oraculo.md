# Pedido de tela: o FOS 9000 (antes, o Oráculo)

Pedido do usuário em 06/12: a sala e a tela do Oráculo, a memória da empresa dona do escritório. Entra na v0.5 ou depois; nada daqui vale para a v0.4.

O desenho está na página 15 do canvas, com 31 quadros e os prints em [oraculo/](oraculo/). A arte nova está no motor, em [oraculo/escritorio-arte-oraculo.html](oraculo/escritorio-arte-oraculo.html), separado do motor de hoje.

## A revisão de 06/12: FOS 9000 (vale sobre o resto)

O usuário escolheu o B, o mainframe, e revisou a tela. **Onde esta seção e o resto do briefing discordarem, vale esta seção.** O desenho está na página 16 do canvas, com 31 quadros e os prints em [fos9000/](fos9000/). A página 15 fica como o registro das três opções.

### O nome

- **FOS 9000:** a lenda diz que o HAL 9000 é o IBM com cada letra um passo atrás. O FOS é o GPT do mesmo jeito: G vira F, P vira O, T vira S. E "fós" lembra o fósforo do olho dele.
- **As candidatas que ficaram de fora:**

  | Conta | Nome | Por que não |
  |---|---|---|
  | GPT + 1 | HQU 9000 | difícil de falar |
  | LLM − 1 | KKL 9000 | parece sigla de outra coisa |
  | LLM + 1 | MMN 9000 | idem |
  | AWS + 1 | BXT 9000 | sem som |
  | Opus − 1 | NOTR 9000 | parece "noturno", mas não diz nada |
  | Claude − 1 | BKZTCD 9000 | comprido demais: o truque só funciona com 3 letras |

- **"Oráculo" sai das telas.** O nome continua numa variável (`NOME` nos geradores).

### A presença

Só o B: a sala de 4 × 4 e a de 6 × 5, os oito estados, o retrato, o selo no mapa e o dev consultando. A arte é a mesma da página 15; nada mudou no motor.

### A tela, mais simples

- **Duas partes, não três:**
  - à esquerda, o retrato, o estado e o menu;
  - à direita, a seção, na largura toda;
  - a coluna da ficha saiu de todas as telas.
- **A ficha abre num modal,** com os dados: o resumo, a origem, a validade, as versões e onde foi citada.
- **Um arquivo não se mostra na tela:**
  - PDF, imagem, docx e pptx têm só o botão "Abrir", que baixa e abre no navegador ou no aplicativo do computador;
  - uma regra da casa, que é texto, mostra o texto.
- **A resposta é um cartão limpo,** com as fontes:
  - o papel de impressora matricial saiu;
  - a escrita à mão também saiu;
  - o fósforo fica só no retrato.
- **O menu, nesta ordem:** Revisão, Perguntar, Acervo, Ensinar, Rotinas, Registro e Estado.
  - **Revisão** (antes, a Bandeja) é o primeiro item, com o contador e o destaque lilás.
  - **Carregar** (antes, Entregar) foi para dentro do Acervo, em duas alternativas:
    - A: um painel no alto do acervo, com a fila;
    - B: soltar em qualquer lugar do acervo, com o progresso num cartão no canto;
    - nas duas, os casos difíceis vão para a Revisão.
  - **Acervo** mantém as gavetas e a lista, com o botão para trocar, e ganha o botão Carregar.
  - **Rotinas** fica no menu, com "em breve": só o relógio de ponto. Pede requisitos próprios, em outro dia.
- **O que continua:**
  - os lotes (arquivar e descartar);
  - o vazio, carregando e sem o modelo;
  - o acesso, o atalho na tela principal e a entrada na casa;
  - o tablet, e o celular (a Revisão e perguntar).
- **O que saiu:** o outro caminho, a tela toda em fósforo roxo (difícil de ler).

### Os quadros da página 16

| Print | O quê |
|---|---|
| `00-nome` | o nome: o HAL e o FOS, o olho e as candidatas |
| `01` a `04` | a sala, os estados e o retrato, o mapa com o selo e o dev consultando |
| `10-a-tela` | a estrutura, o menu e quem pode o quê |
| `11` e `12` | a Revisão e corrigir antes de aprovar |
| `13` e `14` | perguntar e os casos |
| `15` a `18` | o acervo em lista e em gavetas; a ficha de um arquivo e a de uma regra, num modal |
| `19` e `20` | Carregar, alternativas A e B |
| `21` a `24` | ensinar, as rotinas (em breve), o registro e o estado |
| `25` e `26` | o lote: a conferência e descartar |
| `27` a `29` | o vazio, carregando e sem o modelo |
| `30` a `32` | o acesso, o atalho e a entrada na casa |
| `33` e `34` | o tablet e o celular |
| `35-em-aberto` | o que ficou para decidir |

### Em aberto, agora

- **Carregar:** a alternativa A ou a B?
- **As rotinas:** ficam para um marco próprio, com os requisitos (quem aprova, o teto, o expediente e os feriados).
- **Abrir um arquivo:** se um dia a ficha mostrar o conteúdo, para quais tipos?
- **Os arquivos:** em `data/fos9000/`, com o backup do escritório.
- **As perguntas de baixo:** o nome responde a 1; a 9 vale para Carregar.

O que segue é o briefing da página 15, com o nome antigo.

## O pedido do usuário

- **O que é:** a memória da empresa. Guarda os documentos, as decisões e o histórico dos projetos, e responde com base neles.
- **O que ele faz:** lê, responde e propõe.
- **O que ele não faz:** não decide, não apaga sozinho e não pesquisa na internet. Só sabe o que alguém entregou a ele.
- **O nome:** "Oráculo" é provisório. Nas telas, ele vem de uma variável (`NOME` nos geradores).
- **A parte 1:** a presença no mapa, em três opções (o androide, o mainframe e o arquivo vivo), com os estados, o retrato, o mapa geral e um dev consultando.
- **A parte 2:** a tela, no padrão da tela retrô, com oito seções, os lotes, o acesso, os erros, o tablet e o celular.

## Parte 1 · a presença na sala

As três partem da sala do editor de mapas (4 × 4, piso de taco) e têm também uma versão de 6 × 5.

| Opção | O que é | A favor | Contra |
|---|---|---|---|
| **A · O androide** | humanoide de plástico creme dos anos 80, atrás de um balcão de biblioteca, com o terminal e a bandeja | todo mundo entende: é o bibliotecário; gestos claros | tem corpo de gente, e no Campsverso gente é dev (um LLM) e robô é ferramenta (um script); pede animação de corpo inteiro |
| **B · O mainframe** | a evolução da folha `oraculo` de 05/12: as fitas, o olho de fósforo lilás, as luzes, o farol em cima e a impressora de formulário contínuo | continua o que existe; o olho faz o papel do rosto e se lê a 1×; a impressora é a metáfora da tela | menos caloroso que um rosto; o farol pede espaço acima da sala |
| **C · O arquivo vivo** | a parede de gavetas de fichas, o tubo pneumático e o balcão com a luminária lilás e a campainha; sem corpo | o mais original, e o mais bonito em 2× | não tem para onde olhar; a 1×, no mapa geral, os estados quase não se leem |

**A recomendação é o B.** Ele já está no mapa, o olho carrega os oito estados e a impressora repete a metáfora da tela. E não tem corpo: o Oráculo não é dev nem robô.
- Do C, vale trazer a gaveta que abre sozinha no fichário quando ele consulta (o B já faz isso).
- Não apareceu uma quarta ideia melhor que essa mistura.

### Os estados

| Estado | A · o androide | B · o mainframe | C · o arquivo vivo |
|---|---|---|---|
| ocioso | as mãos no balcão; os olhos baixos | o olho meio fechado; poucas luzes | a luminária baixa; as gavetas fechadas |
| recebendo um arquivo | segura a pasta; a linha lilás lê | a folha entra na fenda; o olho olha para baixo | o papel do balcão sobe pelo tubo |
| consultando | de costas, tira uma ficha da estante | as fitas giram, o olho varre linhas, um fichário abre | uma gaveta abre sozinha; a ficha sobe |
| respondendo | estende o cartão; a boca acende | o olho aberto; a impressora solta a tira | a cápsula desce; o cartão cai na cesta |
| esperando uma aprovação | a lâmpada do balcão pisca | o farol pisca em cima; a folha com a bandeirinha | a bandeira lilás sobe no balcão |
| uma rotina na hora | ergue o cartão de ponto | o olho vira relógio; o cartão de ponto bate | o cartão no relógio do balcão |
| em lote | digita no terminal, com a pilha de pastas | todas as luzes; o papel empilha | várias gavetas abertas; cápsulas no tubo |
| em lote, à noite | só o visor e o terminal acesos | só o lilás e as luzes | os rótulos das gavetas acesos |
| parado (sem orçamento ou sem sinal) | a cabeça baixa, o visor apagado, a placa "fechado" | o olho fechado, as luzes apagadas, o aviso na frente | a luminária apagada, a placa "fechado" |

- **O retrato:** 40 × 40, no padrão dos retratos dos devs, um por estado e por opção. No B, é o olho de perto.
- **O sinal de longe:** quando algo espera o gerente, o farol pisca e um selo lilás aparece sobre a sala, no mapa geral, com o número. À noite, o selo e o olho continuam acesos.
- **O clique:** no selo, no Oráculo ou em qualquer ponto da sala, abre a tela.
- **Um dev consultando:** ele anda até a sala e fica diante do balcão ou da máquina. O Oráculo passa a consultando e depois a respondendo; a resposta aparece no balão do dev.

### A cor do Oráculo

O lilás é só dele: o fósforo, o farol e o selo do mapa. O verde continua do dev, e o âmbar, do aviso.

| Nome | Cor | Uso |
|---|---|---|
| `oraFundo` | `#1d1433` | o fundo do fósforo |
| `oraBase` | `#7652c4` | o brilho fraco |
| `oraTexto` | `#b48cff` | o texto e as luzes |
| `oraBrilho` | `#e6d8ff` | o ponto mais claro |

As quatro entram na PALETA. `oraBase`, `oraTexto` e `oraBrilho` são acesas (emissivas), como o fósforo verde; `oraFundo` escurece à noite como o fundo da tela.

### A arte nova

Em `09c-oraculo.js`, com as folhas em [oraculo/folhas-novas/](oraculo/folhas-novas/):

| Folha | Quadros |
|---|---|
| `ora_mainframe` (64 × 96) | os 8 estados × 4 quadros de animação |
| `ora_impressora` (32 × 64) | os 8 estados × 2 quadros |
| `ora_fitas` (32 × 64) | o armário das fitas |
| `ora_androide` (96 × 96) | o androide com o balcão: os 8 estados × 4 quadros |
| `ora_gavetas` (32 × 96) | um módulo da parede de gavetas: os 8 estados × 4 variações |
| `ora_balcao_c` (96 × 120) | o balcão do arquivo vivo, com o tubo: os 8 estados × 2 quadros |
| `ora_ponto` (32 × 64, na parede) | o relógio de ponto: parado e batendo |
| `ora_selo` (28 × 24) | o selo do mapa, de 1 a 9+ |
| `ora_retrato` (40 × 40) | os retratos: as três opções × os 8 estados |

- **As salas:** `BLOCOS.ora_a`, `ora_b` e `ora_c`, com `v: { L: 4 ou 6, e (o estado), f (o quadro) }`. O mapa pede o quadro pela coluna: a coluna `8 × quadro + estado`.
- **As amostras:** `window.amostrasOraculo()` devolve as salas, os estados, os retratos e o mapa geral; [oraculo/ferramentas/amostras-oraculo.cjs](oraculo/ferramentas/amostras-oraculo.cjs) grava em PNG.
- **A conferência da arte:** as 87 folhas de antes continuam iguais, pixel a pixel. A folha `oraculo` e o bloco `oraculo` do editor de mapas não mudaram.

## Parte 2 · a tela

**O visual é o escritório de papel dos anos 80**, na janela da tela retrô (1456 × 816):

| Coisa | Objeto |
|---|---|
| o acervo | fichas de cartolina, em gavetas por projeto |
| a resposta | uma tira de papel impressa, com as fontes no rodapé |
| a fala | o fósforo lilás |
| a bandeja | o que espera um humano; a decisão é um carimbo (aprovar em azul, recusar em vermelho, pedir ajuste em âmbar) |
| as rotinas | cartões num relógio de ponto |
| o registro | o livro de protocolo, com o desfazer em cada linha |

- **A estrutura:** à esquerda, o retrato animado com o estado, as seções e os contadores; no meio, a seção aberta; à direita, a ficha do item escolhido.
- **As fontes:** Pixelify nos títulos e nos botões, Inter no texto, VT323 no fósforo, Patrick Hand só no que o gerente escreve à mão.

### As seções

1. **Perguntar:**
   - toda resposta traz as fontes, com o projeto e a data, e um clique abre a ficha;
   - "não encontrei isso no acervo" é uma resposta normal, com o que falta e a oferta de ensinar ou entregar;
   - duas fontes que se contradizem: a resposta mostra as duas e diz qual vale (a mais nova e aprovada);
   - a resposta segue o acesso de quem pergunta e avisa quando existe um item reservado;
   - a resposta vira um registro ("guardar isso", que vai para a bandeja) ou um pedido no quadro.
2. **Acervo:**
   - a busca e os filtros (projeto, tipo, situação, quem entregou, quando);
   - as gavetas por projeto e a lista;
   - a ficha: a prévia, o resumo, a origem (quem entregou, quando, de onde, quem aprovou, o que substitui), a validade, as versões e onde foi citada.
3. **Entregar:**
   - arrastar e soltar, vários de uma vez, com o projeto;
   - cada arquivo passa por recebido, lendo, ficha proposta, esperando aprovação e no acervo;
   - os casos difíceis: ilegível, repetido, versão nova, grande demais (200 MB) e dado pessoal (retido até alguém olhar);
   - a ficha proposta diz: entra como dado, nunca como regra.
4. **Ensinar:**
   - texto livre; o Oráculo devolve a ficha proposta e pergunta o que faltou;
   - uma regra da casa só vale com a aprovação de quem tem esse poder;
   - "essa resposta está errada" abre a correção, que também vira proposta.
5. **A bandeja:**
   - as propostas do Oráculo e dos devs: item novo, troca, arquivamento e "vale para todos";
   - cada uma com o antes e o depois e as três saídas;
   - o contador aparece no retrato, na barra de baixo e sobre a sala.
6. **As rotinas:**
   - o cartão: o quê, quando, para quem, o teto, a próxima vez, as últimas (entregue, atrasou, falhou) e pausar;
   - o caminho: aprovada uma vez; na hora, vira pedido no quadro; um dev faz; o resultado volta ao acervo. O Oráculo não executa nem escolhe quem faz;
   - criar a partir de uma frase, com a ficha para conferir;
   - fora do expediente espera; no feriado pula; se a de ontem não terminou, não empilha; se bater o teto, para e avisa.
7. **O registro:** o que ele fez sozinho e quem perguntou o quê, com o desfazer em cada linha. Um descarte deixa só a linha.
8. **O estado:** o tamanho do acervo, o custo do mês e o teto, o modelo (trocável), a nota na prova de perguntas e o último lote.

### Os lotes

- **A conferência vem antes:** quantos itens, quais e o que depende deles (respostas, rotinas, regras da casa).
- **Arquivar é o padrão:** o item some da busca e volta com um clique.
- **Descartar é definitivo e só de um humano:** em vermelho, com o nome do projeto digitado, 7 dias de espera para voltar e a linha no registro sem o conteúdo.

### O que não pode faltar

- **O acesso:** a tabela de quem pode o quê (proprietária, gerente, gerente convidado, dev); o item reservado, com o selo; a tela de quem só pergunta.
- **O que sai da máquina:** os arquivos ficam no computador da empresa (`data/oraculo/`); ao perguntar, só trechos vão para o provedor do modelo. O selo "nunca sai" marca o que não vai.
- **O primeiro uso:** o acervo vazio, com o convite para entregar o primeiro arquivo.
- **O atalho:** a tecla O ou o chip do Oráculo, na tela principal.
- **A entrada na casa:** o resumo para um dev novo, montado só com fichas valendo; passa pela bandeja antes de chegar ao dev. Nada de regra do mundo nem dica de regra oculta.
- **Os erros:** o teto atingido, sem sinal e o modelo fora do ar. Sem o modelo, o acervo, a busca, a bandeja e o registro continuam.
- **Sem conectores:** nada de Drive nem de web. O que entra, entra por alguém.
- **O tablet:** as seções viram um trilho; a ficha desliza da direita.
- **O celular:** perguntar e a bandeja. O resto fica no computador.

## Os quadros

| Print | O quê |
|---|---|
| `00-presencas` | as três opções e a recomendação |
| `01-no-mapa` | o mapa geral com o selo |
| `02-dev-consultando` | o dev na sala, nas três opções |
| `03` a `05` | as salas A, B e C: 4 × 4 e 6 × 5, de dia, com as luzes e no escuro, a 2× e a 1× |
| `06` a `08` | os estados e os retratos de A, B e C |
| `10-a-tela` | a estrutura e as metáforas |
| `11` e `12` | perguntar e os casos (o `13`, o outro caminho, saiu em 06/12) |
| `14` a `21` | o acervo (gavetas e lista), entregar, ensinar, a bandeja, as rotinas, o registro e o estado |
| `22` e `23` | o lote: a conferência e descartar |
| `24` a `26` | o vazio, carregando e sem o modelo |
| `27` a `29` | o acesso, o atalho e a entrada na casa |
| `30` e `31` | o tablet e o celular |
| `32-em-aberto` | o que ficou para decidir |

## Perguntas em aberto (para as ADRs)

1. O nome definitivo.
2. A sala de 6 × 5 vira um bloco do editor de mapas, ou fica só a de 4 × 4?
3. O lilás fica só para o Oráculo?
4. Quem aprova uma regra da casa: só a proprietária, ou também o gerente quando ela der o poder?
5. Quantos trechos vão por resposta, e o item "nunca sai" responde pelo título ou some?
6. O que um dev propõe como "vale para todos" entra na memória dos outros devs, ou só no acervo?
7. A entrada na casa vai para a memória do dev novo como um episódio, ou ele consulta o Oráculo no primeiro dia? Nunca para o cartão.
8. O prazo do descarte é igual para tudo, ou por tipo?
9. Os limites de Entregar: o tamanho, o que conta como dado pessoal e quem olha o retido.
10. O teto de cada rotina sai do teto do Oráculo ou do teto por pedido?
11. Qual modelo, e se a prova de perguntas roda a cada troca e todo mês.
12. O dev anda até a sala para perguntar, ou pergunta da mesa e só às vezes vai à sala?
13. A tela abre só pela sala e pelo atalho, ou também por uma aba do `/configurar`?
14. O acervo vai junto quando se cria um mundo novo?
