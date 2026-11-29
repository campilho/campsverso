# Pedido de design: o setup do escritório

Pedido do usuário em 29/11: uma tela de setup para quem baixa o Campsverso do GitHub e quer subir o próprio escritório. Ela faz parte do gênero `office` e vem antes da tela do escritório que já existe. Fica num endereço próprio: abre sozinha na primeira execução e, depois, só por esse endereço, para editar.

**É uma proposta de telas, não de código.** O que já existe no repositório aparece com a chave de configuração ao lado. O que não existe está em "Pontos em aberto" (§9), para a sessão que implementar decidir e registrar em ADR.

## As escolhas do usuário (29/11)

| Pergunta | A escolha |
|---|---|
| Como funciona a primeira vez e as outras | **Um assistente na primeira vez, um painel depois:** na primeira execução, um assistente de passos; depois, o mesmo conteúdo num painel com abas, em `/configurar` |
| O login | **Três papéis:** o dono configura tudo; o gerente assume o gerente e escreve pedidos; o visitante só assiste, sem login. O dono é criado no setup. |
| O conceito visual | **Um instalador dos anos 90** dentro do visual da tela: o bisel creme, a barra listrada do Mac clássico, a Pixelify nos títulos e a imagem pixel do lado, como os instaladores da época |
| A biblioteca de avatares | **Primeiro as telas:** nesta rodada, as telas e algumas peças novas de amostra; a biblioteca completa fica para a rodada 2 (§8) |

## Onde ver

- **O canvas:** página 11, "o setup do escritório" (14 quadros).
- **As imagens:** [setup/](setup/), com um `.webp` por quadro, de `00-mapa` a `13-configurar`.
- **As peças novas de avatar:** estão em [escritorio-arte/escritorio-arte.html](escritorio-arte/escritorio-arte.html).
  - Os arquivos do motor são `04-personagens.js` e `04b-retratos.js`, mais as amostras do editor em `08-setup.js`.
  - Chame `window.amostrasSetup()` para ver todas.
  - As folhas que já existiam não mudaram nenhum pixel.

## 1. Os endereços e o fluxo

| Endereço | Quem | O que faz |
|---|---|---|
| `/instalar` | quem subiu pela primeira vez | o assistente; enquanto não há conta de dono, qualquer endereço leva para cá |
| `/` | todos | o escritório; o visitante assiste, e para assumir o gerente é preciso entrar |
| `/entrar` | dono e gerente | usuário e senha, com o botão "Só assistir" |
| `/configurar` | só o dono | o painel, com as mesmas seções do assistente em abas, mais "Os usuários" e "O mundo" |

**O fluxo da primeira vez:**
1. `make escritorio` sobe sem conta de dono.
2. O gateway serve `/instalar` e passa pelos 9 passos.
3. A tela "Instalando" grava, baixa, desenha os personagens e sobe o mundo.
4. A tela "Pronto" mostra os três endereços e abre o escritório.

## 2. Os papéis

| Papel | `/configurar` | Pedidos e conversa | Assistir |
|---|---|---|---|
| Dono | ✓ (também convida e tira gerentes) | ✓ | ✓ |
| Gerente | — | ✓ (os pedidos gastam tokens) | ✓ |
| Visitante | — | — | ✓, se o dono deixar "Assistir sem senha" |

**Quem é o quê:**
- **O dev nunca é uma pessoa:** é um modelo ou um script (ADR-0077).
- **O dono pode ser o gerente:** a caixa "Eu também sou o gerente", no passo 2, liga a conta dele à cadeira do jogador (`player: gerente`).
- **Os outros gerentes:** entram por convite, um link de uso único.

## 3. O instalador

### A moldura (todos os passos)

- **O topo:** a barra do Campsverso com "Instalação · primeira execução" e o seletor da língua.
- **A janela:** 1160 × 740, com a barra listrada "Instalação do Campsverso". Ela tem três partes:
  - **à esquerda (300 px, no marinho `#2c3961`):**
    - a imagem pixel do passo (288 × 216), um recorte do escritório em 2x;
    - a lista dos 9 passos: feito ✓ em verde, o atual ▶ em amarelo, os próximos numerados;
    - embaixo, às vezes, uma caixa de dica.
  - **à direita:** "Passo N de 9", o título em Pixelify 26, uma frase e o conteúdo em seções creme.
  - **o rodapé:**
    - a régua de 9 células;
    - "Tudo isto muda depois, em /configurar";
    - Cancelar, ‹ Voltar e Avançar › (o amarelo).

**As peças de formulário:**
- os campos com borda de 2 px e o fundo `#f6f2e8`;
- o interruptor de pixel: verde ligado, cinza desligado;
- a caixa de marcar amarela;
- as opções em cartão: a escolhida fica em `#fbe7a0` com borda escura;
- os selos, em `ok`, `atenção`, `novo`, `agora`, `reinicia` e `mundo novo`.

As peças estão em `ui/gerador/setup.py` da sessão de arte, como funções pequenas.

### Os passos

| # | Passo | Os campos | Onde vai (hoje) |
|---|---|---|---|
| 1 | **Boas-vindas** | a verificação dos requisitos (Python 3.14, uv, Node 24 e pnpm, git, nats-server, a porta 8765, o disco, o Mac acordado); a língua; o aceite das licenças | a conferência pode ser um `make setup` em modo de conferência |
| 2 | **O dono** | o nome, o usuário, o e-mail (opcional), a senha duas vezes, a força; "Eu também sou o gerente" | a conta, nova (§9) |
| 3 | **O escritório** | o nome do escritório; o id do mundo (sai do nome); a semente; a cidade e o país; o fuso; a vista da janela (São Paulo agora, outras cidades depois); o relógio (1× ou 72×) | `worldid`, `seed`, `clock.scale`, `clock.anchor`; o fuso e o nome são novos |
| 4 | **Os modelos** | um cartão por provedor: a chave, "Testar", os modelos marcados e as mãos, com "Instalar" na versão fixada. São quatro: Anthropic (Claude Code), OpenAI (Codex CLI), Google (Antigravity CLI) e OpenRouter (as mentes de outra família e o revisor). Há ainda um "Outro provedor" tracejado, para os que vierem. | as chaves vão para o `.env` (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`); os modelos, para os `systems`; as mãos, para a instalação fixada do `Makefile` (ADR-0093, decisão 6) |
| 5 | **O elenco** | "Começar com": o elenco do Campsverso ou o meu; as quatro mesas sobre a planta; um cartão por pessoa (a mente, as mãos, a mesa) com Editar; "+ Novo personagem" abre o editor (§4); a dica com as regras do elenco | o `cast` do cenário e `minds.<dev>` do mundo (`model`, `hands`, `hands_model`, `effort`, `memory`) |
| 6 | **O expediente** | os dias; o horário; o almoço e onde; a luz; a convocação (a janela, a chegada e o teto); o calendário com os feriados (importar os nacionais, os de SP, os do escritório); os horários de cada dev, por cima do expediente | `office.schedule.*`, `lights.acende`/`apaga`, `on_call.*`, `holidays`; o horário por dev é novo (`cast[].schedule`?) |
| 7 | **O orçamento e o código** | os tetos por dia, por pedido e no total; no teto, desligar a mente ou pausar o mundo; os robôs da bancada ligados ou não; onde os devs entregam (o depósito ou o PR no GitHub, com o repositório, o prefixo dos ramos, o App, a chave e o revisor); "Testar o acesso" | `budget.*`, `robos`, `workshop`, `codehost.*` |
| 8 | **O acesso e os dados** | o endereço (só este computador ou a rede de casa) e a porta; assistir sem senha; manter o Mac acordado; atualizar ao mesclar um PR; o backup diário; o telefone do dev (M29, em breve) | novo. O quadro mostra este passo como a aba do painel (§6). |
| 9 | **A revisão** | o resumo de tudo, com "Alterar" em cada linha, e o que vai ser criado: o `.env`, o `config/worlds/<id>.yaml`, as folhas dos personagens novos e a conta | sem quadro; segue o padrão das seções |
| — | **Instalando** | a barra listrada que anda; o terminal verde (VT323) com o log, um ✓ por etapa; "Pode fechar a janela: a instalação continua" | — |
| — | **Pronto** | a planta em 1x; os três endereços com Copiar (o escritório, `/configurar` e o da rede de casa); Abrir o escritório | — |

## 4. O editor de personagens

Ele abre do passo 5 e do painel, numa janela de 1300 px com duas abas.

**"Quem é e o trabalho":**
- **Quem é:**
  - o nome, o id e a idade;
  - como se refere a ela (o pronome);
  - de onde vem;
  - o papel (dev);
  - **a história**, num papel pautado com letra de mão (Patrick Hand). Ela vira o cartão de identidade da mente (`<id>.md`, como o `kenji.md`). O aviso embaixo lembra que ali não entra regra do mundo nem dica de regra oculta (princípio 5).
- **O trabalho:**
  - a mente e o esforço;
  - as mãos, só as de provedores com chave;
  - a mesa;
  - o teto por pedido;
  - a memória;
  - o horário próprio;
  - se vem quando o gerente entra;
  - a cor da faixa das fichas dela (ADR-0093, decisão 11).

**"A aparência":**
- **À esquerda, o palco:**
  - a pessoa andando em 4x sobre o carpete;
  - as quatro direções;
  - o retrato 40 × 40 dos chips;
  - os botões Girar e Sortear;
  - a dica "A folha".
- **No meio:** o índice das categorias, que rola até cada seção.
- **À direita, as seções:**
  - **o corpo e a pele:** quatro tons;
  - **o cabelo:** dez penteados e sete cores;
  - **a roupa de cima:** sete peças, a cor e as listras;
  - **a roupa de baixo:** três peças, mais a cor;
  - **os sapatos:** quatro;
  - **o rosto:** sem barba, barba, bigode, cavanhaque e cílios;
  - **os acessórios:** quantos quiser.
- **O selo "novo":** marca as peças desta rodada.

**A receita:** é o que o editor monta, com os mesmos campos de `PERSONAGENS` no motor de arte. "Exportar a receita" a baixa em JSON. Ao guardar, a folha de 29 linhas e o retrato saem dela.

| Categoria | Campos da receita |
|---|---|
| Corpo e pele | `pele` (a rampa de 3 cores) |
| Cabelo | `penteado`, `cabelo` |
| Rosto | `barba`, `barbaGris`, `bigode`, `cavanhaque`, `cilios`, `boca` |
| Roupa de cima | `tronco`, `listras`, `camisaSocial`, `mangaDobrada`, `moletom`, `golaAlta`, `paleto` + `camisa` + `gravata`; o vestido é `saia` com a mesma rampa do `tronco` |
| Roupa de baixo | `calca`, `saia`, `bermuda`, `cinto`, `fivela` |
| Sapatos | `sapato` (2 cores) |
| Acessórios | `oculos` (`true` ou `'escuro'`), `cracha`, `fone`, `brincos` (`'argola'` ou `'ponto'`), `bone` (a rampa; com `penteado: 'bone'`), `mochila` |

**As peças novas desta rodada:**
- os penteados `coque`, `longo` (liso comprido) e `careca`;
- a camiseta com `listras`;
- o vestido;
- a `bermuda`;
- a `mochila`;
- os óculos escuros (`oculos: 'escuro'`);
- o boné em qualquer cor (`bone`).

Elas estão desenhadas nas vistas de pé (frente, costas, os dois perfis e o andar) e no retrato. Sentado, no sofá e digitando, ficam para conferir na rodada 2. A personagem de exemplo é a Bia (`RECEITA_BIA` em `08-setup.js`).

**As regras do editor:**
- o id único;
- até três devs, porque há quatro mesas e uma é a bancada;
- a história com um limite de tamanho;
- mudar o elenco depois cria um mundo novo, e o painel avisa.

## 5. O login (`/entrar`)

- **O fundo:** o escritório escurecido (brilho 42%).
- **A janela:** "Entrar no Campsverso", de 460 px, com o vigia, o nome do escritório e a hora da cidade.
- **Os campos:** o usuário e a senha, com "mostrar"; e "Lembrar neste computador por 30 dias".
- **Os botões:** "Só assistir" e "Entrar ›".
- **A senha esquecida:** não há e-mail. No computador do escritório, `make senha USUARIO=<usuário>` a troca.
- **As tentativas:** cinco erradas travam o login por 5 minutos.

## 6. O painel (`/configurar`)

- **O topo:** a barra mostra o dono (o retrato, o selo "dono"), com "Voltar ao escritório" e "Sair".
- **A janela:** "Configurar · <nome do escritório>", com as abas à esquerda:
  - O escritório, Os modelos, O orçamento, O elenco, O expediente e O código;
  - O acesso e os usuários;
  - O mundo: o mundo atual, criar um novo e o arquivo.
- **Os selos:** cada campo tem um selo de quando vale (§7).
- **O rodapé:** conta as mudanças e avisa quando uma delas reinicia o escritório, com Desfazer e Salvar.
- **O quadro de exemplo:** mostra a aba "O acesso e os usuários":
  - os usuários, com Tirar e Trocar a senha, e "+ Convidar um gerente";
  - os visitantes, com "Assistir sem senha" e "Mostrar o quadro aos visitantes";
  - o endereço e a porta;
  - os dados: o Mac acordado, atualizar ao mesclar, o backup e o telefone.

## 7. Quando cada mudança vale

| Selo | O quê |
|---|---|
| `agora` | os nomes, as cores, os tetos, os horários, os feriados e os visitantes |
| `reinicia` | os modelos e as chaves, as mãos, a porta e o repositório; uns 10 s, e o dev retoma de onde parou |
| `mundo novo` | o elenco, o fuso e a semente; o mundo atual vai para o arquivo (como o 02 → 03, ADR-0093) |

## 8. A rodada 2: a biblioteca de avatares

- **Os corpos:** dois, reto e com cintura, e duas alturas.
- **Os cabelos:** cacheado, tranças, rabo baixo, chanel, moicano, coque baixo, mais cores.
- **As roupas de cima:** a camiseta lisa de gola redonda, a camisa xadrez, a regata, a jaqueta jeans, o cardigã e o avental, que pode servir à copa.
- **As roupas de baixo:** shorts, a saia longa e a jardineira.
- **Os sapatos:** bota, chinelo e tênis colorido.
- **Os acessórios:** chapéu, gorro, relógio de pulso, cachecol, bolsa a tiracolo, brincos grandes e a caneca na mão.
- **As poses:** todas as peças novas em todas as animações, de pé e sentado (a mesa, o sofá, a copa), conferidas uma a uma.

## 9. Pontos em aberto, para a sessão que implementar

1. **Onde o setup grava.** Uma proposta: uma camada local fora do git (`config/local/` ou um cenário `office_local` que estende `office_campsverso`) para o elenco, o expediente e as receitas. O `config/worlds/<id>.yaml` fica para o mundo, e o `.env` para as chaves. O repositório continua limpo para quem clonar.
2. **As contas e as sessões:**
   - uma porta nova, com o adaptador em `libs/adapters` (o hash da senha e o SQLite), pelo princípio 3;
   - o cookie de sessão;
   - os papéis no gateway, que hoje só recusa outro avatar além do gerente.
3. **As chaves:** só o backend lê e grava o `.env`. A tela nunca recebe uma chave de volta: só o final (`…7Q2x`) e o resultado do teste.
4. **O gateway sem mundo:** na primeira execução, ele serve `/instalar` antes de existir kernel ou mundo.
5. **A folha a partir da receita:** o motor de arte é JS e roda no navegador. A proposta é o editor desenhar a folha e o retrato na hora e o backend só guardá-los. A outra saída é rodar o motor no Node, no "Instalando".
6. **O horário por dev e o fuso:** são campos novos (`cast[].schedule` e o fuso do mundo). O kernel continua sem ler o relógio de parede (princípio 4).
7. **Os textos:** os rótulos vão no `locale/` do gênero, e a tela em inglês chega com o `en.json`.
