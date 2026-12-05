# Pedido de design: o setup do escritório

Pedido do usuário em 29/11: uma tela de setup para quem baixa o Campsverso do GitHub e quer subir o próprio escritório. Ela faz parte do gênero `office` e vem antes da tela do escritório que já existe. Fica num endereço próprio: abre sozinha na primeira execução e, depois, só por esse endereço, para editar.

**Quando entra:** depois do fechamento da v0.4, provavelmente na v0.5. Até lá, é desenho.

**É uma proposta de telas, não de código.** O que já existe no repositório aparece com a chave de configuração ao lado. O que não existe está em "Pontos em aberto" (§9), para a sessão que implementar decidir e registrar em ADR.

## As escolhas do usuário (29/11)

| Pergunta | A escolha |
|---|---|
| Como funciona a primeira vez e as outras | **Um assistente na primeira vez, um painel depois:** na primeira execução, um assistente de passos; depois, o mesmo conteúdo num painel com abas, em `/configurar` |
| O login | **Três papéis:** o proprietário configura tudo; o gerente assume o gerente e escreve pedidos; o visitante só assiste, sem login. O proprietário é criado no setup. |
| O conceito visual | **Um instalador dos anos 90** dentro do visual da tela: o bisel creme, a barra listrada do Mac clássico, a Pixelify nos títulos e a imagem pixel do lado, como os instaladores da época |
| A biblioteca de avatares | **Primeiro as telas:** nesta rodada, as telas e algumas peças novas de amostra; a biblioteca completa fica para a rodada 2 (§8) |

## A revisão de 05/12 (vale sobre o resto)

O usuário pediu o instalador mais simples, antes de começar a v0.5:
- **Oito passos:** Boas-vindas, Conta, Escritório, Modelos, Elenco, Orçamento e código, Acesso e dados, Revisão. Os nomes ficam sem artigo, no menu do instalador e nas abas do painel.
- **Os textos:** os rótulos ficam curtos ("Nome", "Usuário", "Senha"), e as ajudas, uma linha.
- **O passo 2:** vira **Conta**. O papel que se chamava "dono" agora é **proprietário**; o gerente e o visitante ficam.
- **O passo 3, Escritório:**
  - junta o nome, o local, a vista, o expediente e os feriados;
  - saem o id do mundo e a semente, que são gerados sozinhos;
  - sai o relógio: é sempre 1×, e o 72× fica no painel e na demonstração;
  - a vista da janela fica pequena: São Paulo (a Berrini), a cidade genérica e "outras vistas em breve";
  - todos os devs seguem o expediente do escritório: saem o horário de cada dev e a convocação fora do expediente.
- **O passo 6 antigo, o Expediente, sai:** foi para o Escritório. O painel também perde a aba Expediente.
- **O passo 4, Modelos:**
  - cada provedor tem um interruptor; desligado, mostra só o nome;
  - o Google entra como os outros (Gemini, com o Antigravity CLI);
  - menos texto.
- **O passo 5, Elenco, sem o editor:** esta primeira versão do instalador não tem o editor de personagens.
  - Os devs se escolhem numa galeria dos 11 personagens prontos (o elenco e a biblioteca), até três, cada um com a mesa marcada.
  - Embaixo, os escolhidos: a mesa, a mente e as mãos de cada um; a roupa do gerente (blazer, camisa ou terno); o vigia.
  - "Criar o seu" fica como "em breve".
  - No painel, a aba Elenco troca Editar e Duplicar por Trocar e Tirar, e "+ Escolher personagem".
- **O passo 6, Orçamento e código:** sai o revisor dos PRs, que depende dos provedores do passo 4.
- **O passo 8, Revisão:** só o resumo, uma linha por passo; saem os cartões do que vai ser criado e do fim.
- **O editor de personagens sai da página 11:** fica só na página 12. Uma primeira versão do instalador pode vir sem ele.
- **Os erros:** a requisição, a chave recusada (com o interruptor e o Google) e a instalação parada seguem as mudanças.

Onde as tabelas abaixo disserem outra coisa, vale esta lista. O editor de personagens, na página 12, foi revisto no mesmo dia, para o instalador 2.0 (§4).

## Onde ver

- **O canvas:**
  - a página 11, "o setup do escritório", com 20 quadros: o instalador inteiro, os erros, o convite e o painel (o acesso, o elenco, o mundo novo e o mundo);
  - a página 12, "o editor de personagens (instalador 2.0)", com 8 quadros: o editor em detalhe;
  - a página 13, "a biblioteca de avatares, rodada 2", com 3 quadros: seis pessoas de amostra, o catálogo inteiro e a conferência.
- **As imagens:** [setup/](setup/), com um `.webp` por quadro:
  - de `00-mapa` a `19-erro-instalando`, o setup (sem os números 07 a 09, que saíram em 05/12; o `03-dono` é a Conta);
  - de `30-painel-elenco` a `32-painel-mundo`, o painel;
  - de `20-editor-mapa` a `27-editor-previa`, o editor;
  - de `40-biblioteca-elenco` a `42-biblioteca-conferencia`, a biblioteca.
- **O simulador:** [setup/simulador-instalador.html](setup/simulador-instalador.html), o caminho feliz clicável: a capa, os 8 passos, o Instalando com a barra de 0 a 100% e o log verde, o Pronto, o escritório, o login, o painel (acesso, elenco, mundo novo, mundo) e o convite. Nada é instalado; as setas e o roteiro no canto navegam.
- **A demonstração do editor:** [setup/demo-editor-personagens.html](setup/demo-editor-personagens.html), o editor de personagens funcionando: cada escolha redesenha a pessoa. Nada é salvo (§4).
- **As peças novas de avatar:** estão em [escritorio-arte/escritorio-arte.html](escritorio-arte/escritorio-arte.html).
  - Os arquivos do motor são `04-personagens.js` e `04b-retratos.js`, mais as amostras do editor em `08-setup.js`.
  - Chame `window.amostrasSetup()` para ver todas.
  - As folhas que já existiam não mudaram nenhum pixel.

## 1. Os endereços e o fluxo

| Endereço | Quem | O que faz |
|---|---|---|
| `/instalar` | quem subiu pela primeira vez | o assistente; enquanto não há conta de proprietário, qualquer endereço leva para cá |
| `/` | todos | o escritório; o visitante assiste, e para assumir o gerente é preciso entrar |
| `/entrar` | proprietário e gerente | usuário e senha, com o botão "Só assistir" |
| `/configurar` | só o proprietário | o painel, com as mesmas seções do assistente em abas, mais "Os usuários" e "O mundo" |
| `/convite/<token>` | o gerente convidado | cria a conta e entra; com o convite vencido ou usado, avisa e oferece "Só assistir" e "Entrar" |

**O fluxo da primeira vez:**
1. `make escritorio` sobe sem conta de proprietário.
2. O gateway serve `/instalar` e passa pelos 8 passos.
3. A tela "Instalando" grava, baixa, desenha os personagens e sobe o mundo.
4. A tela "Pronto" mostra os três endereços e abre o escritório.

## 2. Os papéis

| Papel | `/configurar` | Pedidos e conversa | Assistir |
|---|---|---|---|
| Proprietário | ✓ (também convida e tira gerentes) | ✓ | ✓ |
| Gerente | — | ✓ (os pedidos gastam tokens) | ✓ |
| Visitante | — | — | ✓, se o proprietário deixar "Assistir sem senha" |

**Quem é o quê:**
- **O dev nunca é uma pessoa:** é um modelo ou um script (ADR-0077).
- **O proprietário pode ser o gerente:** a caixa "Eu também sou o gerente", no passo 2, liga a conta dele à cadeira do jogador (`player: gerente`).
- **Os outros gerentes:** entram por convite, um link de uso único.

## 3. O instalador

### A moldura (todos os passos)

- **O topo:** a barra do Campsverso com "Instalação · primeira execução" e o seletor da língua.
- **A janela:** 1160 × 740, com a barra listrada "Instalação do Campsverso". Ela tem três partes:
  - **à esquerda (300 px, no marinho `#2c3961`):**
    - a imagem pixel do passo (288 × 216), um recorte do escritório em 2x;
    - a lista dos 8 passos: feito ✓ em verde, o atual ▶ em amarelo, os próximos numerados;
    - embaixo, às vezes, uma caixa de dica.
  - **à direita:** "Passo N de 8", o título em Pixelify 26, uma frase e o conteúdo em seções creme.
  - **o rodapé:**
    - a régua de 8 células;
    - "Muda depois em /configurar";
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
| 1 | **Boas-vindas** | a verificação dos requisitos (Python 3.14, uv, Node 24 e pnpm, git, nats-server, a porta 8765, o disco, o computador acordado); a língua; o aceite das licenças | a conferência pode ser um `make setup` em modo de conferência |
| 2 | **Conta** | o nome, o usuário, o e-mail (opcional), a senha e repetir a senha, a força; "Também sou o gerente"; a tabela dos papéis (proprietário, gerente, visitante) | a conta, nova (§9) |
| 3 | **Escritório** | o nome; a cidade, o país e o fuso; a vista da janela, pequena (São Paulo, a cidade, outras em breve); o expediente (os dias, o horário, o almoço e onde, as luzes), que vale para todos os devs; os feriados (o calendário do mês, a legenda, o próximo, importar o ano, os de SP). O id do mundo e a semente são gerados sozinhos; o relógio é sempre 1×. | o nome e o fuso são novos; `office.schedule.*`, `lights.*`, `holidays`; `worldid` e `seed` automáticos; `clock.scale: 1` |
| 4 | **Modelos** | um cartão por provedor, com o interruptor: desligado, só o nome; ligado, a chave com "Testar", os modelos marcados e as mãos com "Instalar". Anthropic (Claude Code), OpenAI (Codex CLI), Google (Gemini, com o Antigravity CLI) e OpenRouter (outras famílias); "Outro provedor", em breve. Basta um ligado. | as chaves vão para o `.env` (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY`); os modelos, para os `systems`; as mãos, para a instalação fixada do `Makefile` (ADR-0093, decisão 6) |
| 5 | **Elenco** | a galeria dos personagens prontos (Tiago, Kenji, Lívia, Dandara, Bia, Júlia, Davi, Mei, Rafa, Seu Antônio, Nina), até três devs, com a mesa marcada; os escolhidos, com a mesa, a mente e as mãos; a roupa do gerente; o vigia. "Criar o seu" fica para quando o editor existir. | o `cast` do cenário e `minds.<dev>` do mundo (`model`, `hands`, `hands_model`, `effort`, `memory`); as folhas dos prontos vêm do motor de arte |
| 6 | **Orçamento e código** | os tetos por dia, por pedido e no total, e o que fazer no teto (desligar a mente ou pausar o mundo); as entregas: só este computador ou PR no GitHub, com o repositório, o prefixo dos ramos, o App, a chave e "Testar acesso" | `budget.*`, `codehost.*` |
| 7 | **Acesso e dados** | uma grade 2 × 2: o endereço (só este computador ou a rede local) e a porta; os visitantes (assistir sem senha, mostrar o quadro); o computador (manter ligado, atualizar ao mesclar um PR); os dados (o backup diário, a pasta, quantos guardar) | novo |
| 8 | **Revisão** | o resumo: uma linha por passo, com "Alterar". O botão do rodapé vira "Instalar ›". | — |
| — | **Instalando** | a barra listrada que anda; o terminal verde (VT323) com o log, um ✓ por etapa; "Pode fechar a janela: a instalação continua" | — |
| — | **Pronto** | a planta em 1x; os três endereços com Copiar (o escritório, `/configurar` e o da rede local); Abrir o escritório | — |

### Os erros

| Onde | O que mostra | Trava? |
|---|---|---|
| **Passo 1, um requisito que falta** | uma caixa vermelha no alto ("Dois requisitos não passaram"); o selo `✗ falta` ou `✗ em uso` na linha, com o que achou ("achado o Node 22.4"); um cartão "O que bloqueia" | sim, quando falta o que roda (Python, uv, Node, git, o disco); a porta em uso não trava, porque se troca no passo 8 |
| **Passo 4, uma chave recusada** | o cartão do provedor com a borda vermelha, o selo `✗ recusada`, "Testar de novo" e o motivo embaixo da chave (o código 401, copiar inteira, o crédito); as mãos dele esperam a chave; o saldo baixo de outro provedor em amarelo | não: o dev que usaria aquelas mãos programa com o nosso harness; só trava quando nenhum provedor funciona |
| **Instalando, uma falha** | a barra para em vermelho, em "Parou em: baixar o Codex CLI · 4 de 9"; o log mostra a linha do `✗` em vermelho e diz que nada foi apagado; "Ver o log completo" (`data/instalar/<data>.log`) | o rodapé troca para Cancelar, "Pular o Codex" e "Tentar de novo", que continua de onde parou |

**Os textos valem para qualquer sistema.** Nada de Mac, Windows ou Linux: "o computador acordado", "a rede local", "este computador". O escritório pode ser de uma pessoa ou de um time pequeno.

## 4. O editor de personagens

**Entra no instalador 2.0.** A primeira versão do instalador escolhe entre os personagens prontos (o passo 5); o editor vem depois. O detalhe está na página 12 do canvas, revista em 05/12. A demonstração que funciona é [setup/demo-editor-personagens.html](setup/demo-editor-personagens.html).

O editor abre:
- no instalador 2.0, em Elenco: "+ Novo personagem", ou "Editar" no cartão de alguém do catálogo;
- no painel, em Elenco;
- ao duplicar alguém do elenco ou importar uma receita `.json`.

É uma janela de 1300 px com quatro abas: **Quem é, Aparência, Trabalho e Prévia**, sem artigo, como no instalador. A personagem de exemplo é a Bia (`RECEITA_BIA` em `08-setup.js`). O rodapé tem "Exportar a receita", "Cancelar" e **"Salvar"**.

**O editor cria a pessoa; onde ela fica é do escritório.** A mesa se escolhe no instalador e no painel. O horário é o expediente do escritório (o passo 3), e vir quando o gerente entra é a regra padrão.

### Quem é

São três colunas:
1. **A identidade:**
   - Nome e Idade;
   - Id, com o selo "fixo depois de salvar": é a pasta, o ramo dos PRs e o nome da folha;
   - Pronome;
   - De onde vem;
   - Papel;
   - Jeito, em três palavras (etiquetas).
2. **A história:**
   - um papel pautado com letra de mão (Patrick Hand) e o contador "N / 2.000";
   - quatro guias que inserem um começo de parágrafo: como trabalha, do que gosta, como fala, uma mania;
   - o aviso: nada de regra do mundo nem dica de regra oculta (princípio 5).
3. **O cartão da mente:** a prévia do `bia.md` em mono. O começo e o fim vêm do escritório (a sala, o gerente, a mente e as mãos); o meio é o jeito e a história.

Do gerente e do vigia, o editor muda só o nome e a aparência.

### Aparência

- **O palco, à esquerda:**
  - a pessoa andando em 3x sobre o carpete, com as quatro direções;
  - o retrato 40 × 40;
  - Girar e Sortear: Sortear muda só a aparência;
  - Desfazer e Refazer.
- **O menu dos grupos:** Corpo e rosto, Cabelo, Roupa, Sapatos e acessórios.
- **O selo "novo":** marca as peças desenhadas nas rodadas da biblioteca. Vale nas próximas rodadas: peça nova, selo novo.
- **"Em breve, mais opções":** toda lista de peças termina num card tracejado, e toda paleta, num quadradinho tracejado.

| Grupo | O que tem |
|---|---|
| **Corpo e rosto** | a pele em quatro tons (clara, média, morena, escura), no retrato; a forma (reta, com cintura) e a altura (baixa, média, alta); o rosto: sem barba, barba, bigode, cavanhaque e cílios; a boca (natural, vermelha, vinho); a barba grisalha, que só vale com barba, e os cílios. A barba e as sobrancelhas seguem a cor do cabelo. |
| **Cabelo** | os dezesseis penteados, em três linhas de seis; a cor em nove tons (preto, castanho, ruivo, loiro, grisalho, vermelho, azul, acaju, platinado). O penteado de frente, de lado e de costas saiu: o palco já mostra as quatro direções. O chapéu, o gorro e o boné ficam nos acessórios e cobrem o penteado. |
| **Roupa** | a roupa de cima (13 peças), com a cor (oito tons) e as listras (três; no xadrez, viram a cor do xadrez); a roupa de baixo (calça, saia, bermuda, short, saia longa, jardineira), com a cor e o cinto (marrom, preto, sem). O vestido usa a mesma cor em cima e embaixo e esconde a roupa de baixo e o cinto. |
| **Sapatos e acessórios** | os seis sapatos; os 14 acessórios, quantos quiser; embaixo, as cores do tênis, da armação dos óculos e da mochila. A armação tartaruga ainda não está no motor. |

### Trabalho

**Duas colunas alinhadas, com as caixas do mesmo tamanho:**
1. **Mente** (a conversa e o plano):
   - Claude Opus 5.5, Claude Sonnet 5.5 e Claude Fable 5.2 (Anthropic), GPT-6.2 Astra (OpenAI) e Gemini 4 Neon (Google);
   - "em breve": outros modelos, pela porta de modelo;
   - embaixo, o esforço e a memória.
2. **Mãos** (quem programa):
   - Claude Code, Codex, Antigravity e o nosso harness, cada uma com o modelo dela numa caixa;
   - "em breve": outras mãos, pela porta das mãos;
   - embaixo, o teto por pedido, com o do escritório como referência.

**As mãos não mudam a mente.** A lista das mentes vem dos provedores ligados no passo Modelos. Cada mão lista só os modelos do próprio laboratório; o nosso harness, os da porta de modelo (ADR-0093, decisão 18). Por isso a mente fica à esquerda: ela é o dev, e as mãos são a ferramenta, que a prancheta pode trocar em cada pedido.

**À direita:**
- **Testar a conversa:** uma pergunta do gerente e a resposta da mente, com "Perguntar de novo". Cada teste é uma chamada à mente.
- **A cor das fichas:** a faixa no quadro, com uma ficha de exemplo.

**Saíram:** a mesa, o horário próprio e "Vem quando o gerente entra".

### Prévia

Ficou leve:
- **Na sala:** a pessoa digitando na mesa dela (2x), com os outros para comparar.
- **Nos chips:** a barra de baixo da tela, com o retrato e o selo LLM.
- **Animações:** as dez do elenco, um quadro de cada (na demonstração, andando).
- **Uma nota:** Salvar grava a receita, a folha, o retrato e o cartão da mente; a aparência vale na hora, e um dev novo só entra num mundo novo.

A receita em JSON foi para "Exportar a receita", e a folha inteira saiu da tela.

### A receita

A receita usa os mesmos campos de `PERSONAGENS` no motor de arte.

| Grupo | Campos da receita |
|---|---|
| Corpo e rosto | `pele` (a rampa de 3 cores); `corpo` (`'cintura'`), `altura` (`'baixa'` ou `'alta'`); `barba`, `barbaGris`, `bigode`, `cavanhaque`, `cilios`, `boca` |
| Cabelo | `penteado`, `cabelo` |
| Roupa | `tronco`, `listras`, `xadrez`, `camisaSocial`, `camiseta`, `regata`, `moletom`, `golaAlta`, `paleto` + `camisa` (com `jaqueta` ou `cardiga`), `avental`; `calca`, `saia`, `saiaLonga`, `bermuda` (`true` ou `'curta'`), `jardineira`, `cinto`; o vestido é `saia` com a mesma rampa do `tronco` |
| Sapatos e acessórios | `sapato` (2 cores), `calcado` (`'bota'` ou `'chinelo'`); `oculos` (`true` ou `'escuro'`), `cracha`, `fone`, `brincos` (`'argola'`, `'ponto'` ou `'pendente'`), `bone` (com `penteado: 'bone'`), `chapeu`, `gorro`, `cachecol`, `bolsa`, `relogio`, `mochila` |

### As regras do editor e quando vale

**As regras:**
- o id é único e fica fixo depois de salvar;
- o editor cria a pessoa; quantos devs e onde sentam, quem decide é o instalador ou o painel;
- a história tem até 2.000 caracteres;
- só aparecem as mentes e as mãos de provedores com chave, e trocar as mãos não muda a mente.

| Selo | O quê |
|---|---|
| `agora` | a aparência (a tela recarrega a folha), o nome, a história, a cor das fichas, o teto por pedido |
| `reinicia` | a mente, as mãos, o esforço, a memória |
| `mundo novo` | um dev novo, ou tirar um dev |

### A demonstração

[setup/demo-editor-personagens.html](setup/demo-editor-personagens.html) é um HTML só, sem rede (uns 800 KB), com o motor de arte dentro:
- **Cada escolha redesenha a pessoa:** a pele, o rosto, o cabelo, a roupa, as cores e os acessórios mudam o palco (andando, nas quatro direções), o retrato, as miniaturas de cada grupo, a sala e as dez animações da prévia.
- **O nome vale em toda parte:** a janela, o id, o cartão, os chips e a história.
- **A mente e as mãos escolhidas** vão para o cartão; "Perguntar de novo" troca a resposta, gravada.
- **Girar, Sortear, Desfazer e Refazer** funcionam; "Exportar a receita" mostra o JSON; Salvar não grava nada.
- **A navegação:** as abas, os grupos e as setas ← →.

O gerador fica no repositório de arte (`ui/gerador/demo_editor.py`): as telas são as mesmas funções dos quadros da página 12.

## 5. O login (`/entrar`)

- **O fundo:** liso. Nada do escritório aparece antes do login.
- **A janela:** "Entrar no Campsverso", de 440 px, com o nome do escritório, a cidade e a hora.
- **Os campos:** o usuário e a senha, com "mostrar"; e "Lembrar neste computador por 30 dias".
- **Os botões:** "Só assistir" e "Entrar ›".
- **A senha esquecida:** não há e-mail. No computador do escritório, `make senha USUARIO=<usuário>` a troca.
- **As tentativas:** cinco erradas travam o login por 5 minutos.

### O convite (`/convite/<token>`)

- **A janela:** "Convite para o Campsverso", com o nome do escritório e quem convidou ("O Camps convidou você para entrar como gerente").
- **O que o gerente pode:** assumir o gerente quando ele estiver livre; conversar e escrever, aceitar e devolver pedidos. Ele não abre o `/configurar`.
- **Os campos:** o nome, o usuário, a senha duas vezes e "Lembrar neste computador", com "Criar a conta e entrar ›".
- **O rodapé:** o convite vale até uma data e uma vez só; se o proprietário tirar o gerente, a conta para de entrar.
- **O convite vencido ou usado:** no mesmo endereço, uma caixa amarela, com "Só assistir" e "Entrar".

## 6. O painel (`/configurar`)

**A moldura:**
- **O topo:** o proprietário (o retrato, o selo "proprietário"), com "Voltar ao escritório" e "Sair".
- **A janela:** "Configurar · <nome do escritório>", de 1380 px.
- **As abas, à esquerda:** Escritório, Modelos, Orçamento, Elenco, Expediente, Código, Acesso e usuários, Mundo. Embaixo delas, a legenda dos selos.
- **O rodapé:** conta as mudanças e diz o que acontece ao salvar, com Desfazer e Salvar.
- **Os selos:** cada campo tem um selo de quando vale (§7).

### O acesso e os usuários

- os usuários, com Tirar e Trocar a senha, e "+ Convidar um gerente";
- os visitantes, com "Assistir sem senha" e "Mostrar o quadro aos visitantes";
- o endereço (só este computador ou a rede local) e a porta;
- os dados: o computador acordado, atualizar ao mesclar, o backup e o telefone.

### O elenco

**Em cima:**
- as mesas na planta, com a troca marcada ("mesa 3 · Kenji → Lívia");
- o mundo atual;
- a legenda de quando vale.

**Embaixo, um cartão por pessoa:**
- o que ela faz agora (no pedido #12, no café), a mente e as mãos;
- as ações Editar, Duplicar e Tirar.

**Uma troca pendente fica marcada até salvar:**
- quem sai: borda vermelha tracejada, apagado, com "sai no mundo novo" e Desfazer;
- quem entra: amarelo, com "entra no mundo novo", Editar e Desfazer.

São três devs no máximo: para alguém entrar, alguém sai. Duplicar começa um personagem a partir de outro, e o editor abre em Quem é.

**O rodapé** diz quantas mudanças pedem um mundo novo, e o botão vira "Salvar e criar o mundo novo…".

### A confirmação do mundo novo

Uma janela por cima do painel escurecido, em duas colunas:
- **Quem sai e quem entra**, com o retrato e o destino ("vai para o arquivo com o mundo 01"; "mesa 3 · Gemini 4 Neon").
- **O que acontece:**
  - o mundo atual vai para o arquivo: fica para assistir de novo e nunca é apagado;
  - o novo começa com a mesma configuração, o quadro no pedido 1 e os ramos em `dev/m02/`;
  - os PRs abertos continuam no GitHub.
- **O que está em andamento:**
  - "Levar os pedidos de A fazer": o que um dev está fazendo volta para A fazer e vai junto;
  - "Levar a memória" dos devs que ficam: a de quem sai fica no arquivo.
- **Quando:** "Agora" (o escritório reinicia em uns 30 s) ou "Hoje às 18:00", quando o expediente fechar, para ninguém ser interrompido. O padrão é o fim do expediente.
- **A confirmação:** digitar o nome do mundo novo; o selo "confere" libera o botão vermelho "Criar o mundo novo às 18:00".

Levar a memória e os pedidos é uma proposta: o kernel e a mente decidem se dá (§9).

### O mundo

- **O mundo atual:**
  - o id e o selo "no ar";
  - desde quando, o relógio e a semente;
  - quatro números: os pedidos aceitos, os abertos, os PRs mesclados e os devs;
  - a barra do gasto contra o teto total;
  - Pausar o escritório (`agora`), Reiniciar (`reinicia`) e Exportar o mundo (.zip).
- **Agendado:** o mundo novo das 18:00, com o que muda e o que vai junto, mais "Cancelar o agendamento" e "Fazer agora".
- **A demonstração:** um mundo descartável a 72×, que começa numa segunda às 08:59. Ele não vai para o arquivo; é o `office-campsverso-demo` de hoje.
- **O arquivo:**
  - **as colunas:** o mundo, de, até, o elenco, os pedidos e o gasto;
  - **as ações:** "Assistir de novo", que abre a gravação no modo de assistir (ADR-0068), e "Abrir a pasta";
  - **o que o painel não faz:** apagar ou reescrever nada no arquivo.

  O quadro mostra o arquivo ainda vazio, com o mundo 01 numa linha apagada: "entra aqui às 18:00".

## 7. Quando cada mudança vale

| Selo | O quê |
|---|---|
| `agora` | os nomes, a vista, os tetos, o expediente, os feriados e os visitantes |
| `reinicia` | os modelos e as chaves, as mãos, a porta e o repositório; uns 10 s, e o dev retoma de onde parou |
| `mundo novo` | o elenco e o fuso; o mundo atual vai para o arquivo (como o 02 → 03, ADR-0093) |

## 8. A rodada 2: a biblioteca de avatares (29/11)

Feita e conferida. As peças estão no motor de arte (`04-personagens.js`, `04b-retratos.js`) e no editor da página 12. Seis pessoas de amostra vestem todas elas (`AMOSTRAS_R2`, em `08-setup.js`); elas não entram no elenco.

| Grupo | O que entrou | Campos da receita |
|---|---|---|
| O corpo | com cintura; as alturas baixa e alta | `corpo: 'cintura'`; `altura: 'baixa' \| 'alta'` |
| O cabelo | cacheado, tranças com miçangas, rabo baixo, chanel, moicano, coque baixo; as cores acaju e platinado | `penteado: 'cacheado' \| 'trancas' \| 'raboBaixo' \| 'chanel' \| 'moicano' \| 'coqueBaixo'` |
| A roupa de cima | camiseta de gola redonda, camisa xadrez, regata, jaqueta jeans, cardigã, avental | `camiseta`; `xadrez` (a cor da linha, com `camisaSocial`); `regata`; `jaqueta` e `cardiga` (com `paleto` e `camisa`); `avental` (a rampa) |
| A roupa de baixo | short, saia longa, jardineira | `bermuda: 'curta'`; `saiaLonga` (com `saia`); `jardineira` (usa a `calca`) |
| Os sapatos | bota e chinelo; o tênis em qualquer cor | `calcado: 'bota' \| 'chinelo'` (com `sapato`) |
| Os acessórios | chapéu, gorro, relógio de pulso, cachecol, bolsa a tiracolo, brincos pendentes | `chapeu`, `gorro`, `cachecol`, `bolsa` (as rampas); `relogio`; `brincos: 'pendente'` |

**Como cada peça se comporta:**
- **A altura:** estica ou encolhe a folha 2 px num corte fixo por animação: na canela de pé, no meio do tronco sentado, nas costas na mesa e no sofá. Os pés e o assento ficam no lugar, então a mesa, a cadeira e o sofá não mudam.
- **O corpo com cintura:** recorta 4 linhas do tronco dos dois lados, de frente, de costas e nas costas sentadas; de lado, só nas costas.
- **A regata:** troca a manga pela pele em todos os braços: de pé, sentado, na mesa e no sofá.
- **O xadrez e as listras:** agora aparecem também nas costas, na mesa e no sofá (antes, as listras sumiam ali).
- **A mochila e a bolsa:** ficam de lado na mesa e no sofá.
- **O chapéu e o gorro:** vão por cima de qualquer penteado; o rabo e o coque baixos aparecem por baixo deles. O boné continua sendo um penteado (o do vigia) e pode virar acessório depois.
- **A saia longa:** cobre a canela de pé e sentada; o pé aparece embaixo.
- **A bota:** sobe pela canela. **O chinelo:** deixa o pé de fora, também sentado.
- **No retrato:** todas as peças aparecem, menos a altura, o relógio e os sapatos, que ficam fora do busto.

**A conferência:** as seis pessoas em 13 poses (de pé de três lados, andando, carregando, usando, bebendo, sentadas de frente e de lado, digitando, comendo e no sofá) e todas juntas na sala, cada uma num lugar. **As folhas de hoje não mudaram nenhum pixel:** as peças novas só aparecem com os campos novos.

**Ficou de fora:** a caneca na mão como acessório, porque a animação de beber já a mostra.

## 9. Pontos em aberto, para a sessão que implementar

1. **Onde o setup grava.** Uma proposta: uma camada local fora do git (`config/local/` ou um cenário `office_local` que estende `office_campsverso`) para o elenco, o expediente e as receitas. O `config/worlds/<id>.yaml` fica para o mundo, e o `.env` para as chaves. O repositório continua limpo para quem clonar.
2. **As contas e as sessões:**
   - uma porta nova, com o adaptador em `libs/adapters` (o hash da senha e o SQLite), pelo princípio 3;
   - o cookie de sessão;
   - os papéis no gateway, que hoje só recusa outro avatar além do gerente.
3. **As chaves:** só o backend lê e grava o `.env`. A tela nunca recebe uma chave de volta: só o final (`…7Q2x`) e o resultado do teste.
4. **O gateway sem mundo:** na primeira execução, ele serve `/instalar` antes de existir kernel ou mundo.
5. **A folha a partir da receita:** o motor de arte é JS e roda no navegador. A proposta é o editor desenhar a folha e o retrato na hora e o backend só guardá-los. A outra saída é rodar o motor no Node, no "Instalando".
6. **O mundo novo pelo painel:** levar os pedidos de A fazer e a memória de quem fica, agendar a troca para o fim do expediente e o que acontece com o PR aberto de quem sai.
7. **O horário por dev e o fuso:** são campos novos (`cast[].schedule` e o fuso do mundo). O kernel continua sem ler o relógio de parede (princípio 4).
8. **Os textos:** os rótulos vão no `locale/` do gênero, e a tela em inglês chega com o `en.json`.

## 10. Os próximos passos do desenho

1. **O instalador está fechado** (29/11; 8 passos desde 05/12): a revisão, o "Instalando" e o "Pronto", os três erros e o convite.
2. **O painel está fechado nas abas que pedem desenho próprio** (29/11): O acesso e os usuários, O elenco (com a confirmação do mundo novo) e O mundo.
3. **A biblioteca de avatares, rodada 2, está feita** (29/11).

Com isso, o desenho do setup está completo para a v0.5. O que vier depois nasce do uso.
