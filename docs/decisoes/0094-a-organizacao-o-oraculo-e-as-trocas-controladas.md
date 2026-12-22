# ADR-0094 — A organização, o Oráculo e as trocas controladas de componentes (decisões de 27 e 28/nov)

**Status:** aceita, com as emendas de 28/nov (as decisões 15 a 19), de 5/dez (as decisões 20 a 31) e de 21/dez (as decisões 32 e 33) · **Data:** 2026-11-28 · **Marco:** v0.4, fora dos marcos (nenhum código muda com esta ADR)
**Altera:** ADR-0077, a regra 3 das regras do escritório (todo LLM é um avatar humano); ADR-0060, decisão 2 (a memória por avatar e por mundo), na direção
**Complementa:** ADR-0031 e ADR-0053 (as camadas do cartucho e da arte); ADR-0070 (o oráculo da fazenda); ADR-0083 (o supervisor); ADR-0089 e ADR-0093 (as mãos e as versões fixadas)

## Contexto

Em 25/nov o usuário pediu uma reavaliação da arquitetura. Dois assuntos dela não cabem em nenhum marco em curso e precisam estar escritos antes de qualquer plano.

**Quem sabe tudo de um escritório.** O usuário quer uma entidade que conheça os documentos, as decisões e os projetos da empresa. A referência dele é o Arquiteto do filme Matrix: um modelo grande, que pesquisa e correlaciona, com um modelo menor de apoio para arquivar, ler e procurar. Duas coisas estavam no caminho:
- a regra 3 do escritório (ADR-0077) dizia que todo LLM é um avatar humano;
- "aquele escritório" não tinha definição. O cartucho é código público, usado também pelos mundos de teste e de demonstração. O mundo é trocado a cada troca de elenco: o escritório vivo está no terceiro (ADR-0092 e ADR-0093), e o repositório do `codehost` é o mesmo nos três.

**Como as versões de fora mudam.** O usuário perguntou se o SDK do Claude era o último estável, e pediu uma política. O levantamento de 28/nov, nos registros públicos (npm, PyPI e GitHub):

| Componente | Versões em 12 meses | A versão maior |
|---|---|---|
| o Claude Code (o CLI que vem dentro do SDK) | 310, perto de 6 por semana | a 1.0 em mai/2025 e a 2.0 em set/2025; depois, o segundo número só mudou uma vez (a 2.1, em jan/2026) |
| `claude-agent-sdk` | 151, perto de 3 por semana | ainda 0.x |
| `anthropic` | 97, perto de 2 por semana | a 1.0 em ago/2026 e a 2.0 em out/2026 |
| o Codex | 130, perto de 2,5 por semana | ainda 0.x |

- **O número da versão diz pouco.** No Claude Code, só o terceiro número anda, e qualquer versão pode mudar o comportamento.
- **O que já protege o repositório:** o `uv sync --locked` e o `pnpm install --frozen-lockfile` no `make` e no CI; os binários com a versão e o sha256 no Makefile; as ações do GitHub pelo hash do commit; os scripts de instalação do pnpm bloqueados.
- **O que falta:** nenhuma regra diz quando e como trocar, fora uma frase sobre o `agy` no plano do M27. Os pedidos do Python são pisos abertos (`>=`), e só o `uv.lock` segura a versão.

## Decisão

### O Oráculo e a organização

1. **A forma: uma entidade.** O Oráculo não é uma pessoa nem um robô. Ele fica fora do mundo e tem uma presença na sala.
2. **A regra 3 passa a ser:** dentro do mundo, quem age com um modelo é uma pessoa; um robô nunca tem modelo; fora do mundo há serviços com modelo, que leem e respondem, e não agem. O revisor (ADR-0083) e o juiz (ADR-0070) já eram serviços assim.
3. **Três andares:**
   - os robôs, sem modelo;
   - o modelo pequeno, em lote: arquiva, lê, resume e ficha;
   - o modelo grande, sob demanda: pesquisa e correlaciona.
4. **O cérebro é uma sessão só de leitura pela porta das mãos** (ADR-0089). O Oráculo nunca tem rede nem pesquisa na web.
5. **O poder:** ele lê, responde e propõe. Nunca age nem decide.
6. **O nome e o visual ficam abertos.** "O Oráculo" vale por enquanto. O usuário vai pesquisar nomes e desenhar a aparência no Claude Design, e esta ADR não a define. Quando os dois aparecerem juntos, o oráculo da fazenda (ADR-0070) é "o script-oráculo". Nenhum documento antigo é reescrito.
7. **A organização é um nível novo,** acima do mundo e fora do cartucho:

   | Nível | O que é | Onde mora |
   |---|---|---|
   | o cartucho | o tipo de lugar: as regras, a sala, a arte de base | o repositório público |
   | a organização | quem é a empresa: o acervo, os projetos, o repositório, a identidade | dados dela, fora do repositório público |
   | o mundo | uma temporada: o relógio, o quadro, o elenco presente | `config/worlds/` e `data/<mundo>/` |

   - Nas palavras do usuário, é "como se fosse um CNPJ separado": dois escritórios na mesma versão, de clientes diferentes, têm roupas, cores e memória diferentes.
   - Os projetos são da organização, e não do cartucho.
   - **Um Oráculo por organização.** Ele sabe tudo daquela organização e nada das outras. Um Oráculo de vários mundos, sem dono, foi recusado.
8. **O escritório dos devs e o estúdio do podcast são organizações separadas,** e continuam assim. Outras virão.
9. **A memória de uma pessoa é dela na organização, e não do mundo.**
   - Ela passa de um mundo para o seguinte. Até aqui, cada mundo novo começava com a memória limpa (ADR-0092).
   - Ela pode passar para um avatar que seja um clone do primeiro. O clone recebe uma cópia no momento em que nasce, e daí em diante cada um escreve a sua.
10. **A identidade é da organização, e a arte cresce em camadas.** A arte já mora em camadas (ADR-0031 e ADR-0053), e a direção é dar mais uma volta nelas:
    - o gênero `office` guarda um bloco de arte, com personagens e roupas, que cresce com o tempo. Ele é o pai dos escritórios, como o `farm` é o das fazendas, e um não precisa do que é do outro;
    - o escritório de desenvolvimento especializa o escritório geral;
    - a instância (o escritório do Camps) especializa mais uma vez: os nomes, as roupas, as cores, os feriados.

    Hoje o `office_campsverso` mistura o lugar com a identidade de uma empresa só. Se a última camada é mais um cartucho ou um dado da organização, fica aberto. **Nada muda agora:** fica registrado para quando existir a segunda organização.

### As trocas controladas

11. **A troca de versão é um processo paralelo ao ciclo de desenvolvimento.** Nem trocar a toda hora, nem ficar parado e ficar para trás.
    - **O registro.** Um documento lista tudo o que vem de fora: o software pronto (o nats-server, o Codex, o Antigravity CLI, o Claude Code dentro do SDK), as bibliotecas do Python e do TypeScript e o que mais o projeto usa sem ter escrito.
    - **A revisão antes de cada versão.** Antes de começar a v0.5, a v0.6 e as seguintes, o registro é conferido com o que foi publicado, e decide-se se a versão que nasce precisa de um marco de upgrade. Esse marco pode ser o primeiro de todos.
    - **Nunca de passagem.** Uma troca é um trabalho próprio, e não entra dentro de outra tarefa.
12. **A janela mensal,** para a versão que durar mais de um mês:
    - a versão nova tem ao menos 7 dias de publicada;
    - nunca no meio de um marco;
    - uma correção de segurança entra fora da janela.
13. **Nenhuma troca hoje.** O M27 termina primeiro. O mais urgente fica escrito no retrato abaixo.
14. **Cada execução grava as versões que usou,** para o diagnóstico: o SDK, o CLI, o Codex e o modelo. Começa pelo log. É uma peça do processo da decisão 11, e não uma regra solta. Hoje cada chamada grava o modelo e o harness (`llm.call.completed.v1`), e não a versão do SDK, do CLI nem do Codex.

### O retrato de 28/nov, do mais urgente para o menos

| # | Componente | Fixado | Publicado | O que pede |
|---|---|---|---|---|
| 1 | `anthropic` (as mentes) | 1.15.0, pelo `uv.lock`; o pedido é `>=1.15` | 2.14.0 (24/nov) | O pedido não tem teto: um `uv lock --upgrade` pularia para a 2.x, que muda a versão da API que o SDK fala. Até a primeira revisão, ninguém roda o `uv lock --upgrade` sem dizer o pacote. Depois, o teto `<2`, e a 2.x como um trabalho próprio |
| 2 | `opentelemetry-api` (vem com o `anthropic`) | 1.45.1 | 1.45.2 | O único aviso de segurança no que roda: GHSA-mf5v-w3w3-f6cg, moderado, de 13/nov (negação de serviço ao ler um `traceparent` malicioso). O nosso código não importa essa biblioteca. Uma linha do `uv.lock` |
| 3 | `claude-agent-sdk` (as mãos do Tiago) | 0.2.187, com o CLI 2.1.330; fixado em 22/nov, com dois dias de publicado | 0.2.189 (25/nov); o canal estável do CLI está na 2.1.326 (16/nov) | Espera a rede fechada: o ensaio dela é a prova que a troca pede |
| 4 | o Codex (as mãos do Kenji) | 0.171.0; fixado em 22/nov, com dois dias de publicado | 0.172.0 (24/nov) | O mesmo |
| 5 | o nats-server | 2.14.8 (09/out) | a 2.14.10 (11/nov) na nossa linha; a 2.15.3 na linha nova | A 2.14.9 sobe o Go por um aviso de certificados TLS (CVE-2026-111943); o nosso NATS só escuta em `127.0.0.1`, sem TLS. A 2.14.10 não traz nota de segurança |
| 6 | os saltos grandes | TypeScript 6.0.3; FastAPI 0.143; `datamodel-code-generator` 0.83 | 7.0.2; 0.165; 0.104 | A revisão da v0.5. O gerador dos contratos pede o `make contracts` sem diferença |
| 7 | as ferramentas de desenvolvimento do TypeScript | — | — | 5 avisos (3 moderados e 2 baixos) em `fast-uri`, sob o `ajv`, e em `minimatch`, sob o `eslint`. O `pnpm audit --prod` sai limpo: nada chega à tela |

Não conferidos: as datas de aposentadoria dos modelos, o Antigravity CLI (1.5.14), o uv (0.13.0), o Node e o Python.

### A emenda de 28/nov: o processo em detalhe

Propostas no mesmo dia, depois do levantamento, e aceitas pelo usuário como recomendado.

15. **Quatro classes de dependência, cada uma com a prova que a troca pede:**

    | Classe | Exemplos | A prova da troca |
    |---|---|---|
    | A: roda com um modelo, dentro do cercado | o SDK do Claude com o CLI, o Codex, o Antigravity CLI | o `make check`, o ensaio grátis do que a versão manda para fora, a prova de conformidade paga (com o ok) e a troca do escritório vivo pelo supervisor, que volta se falhar |
    | B: roda no mundo | `anthropic`, o nats-server, o FastAPI, o Pydantic, o Phaser | o `make check` completo, o `make ui-e2e` e as fitas |
    | C: só no desenvolvimento | o ruff, o pyright, o pytest, o eslint, o vitest, o gerador dos contratos | o `make check` |
    | D: sem número de versão | os modelos, as APIs dos laboratórios, a OpenRouter, o GitHub | a data de aposentadoria no registro; a fita e a prova de conformidade |
16. **O registro em `docs/arquitetura/dependencias-externas.md`, com um alvo que o confere.** O `make dependencias` lê o que está fixado, compara com o publicado e com os avisos de segurança, e não troca nada. É um robô: não tem modelo. Nasce na primeira revisão.
17. **A idade mínima dentro da ferramenta:** `exclude-newer = "7 days"` no uv e `minimumReleaseAge` no pnpm. A regra dos 7 dias deixa de depender de alguém lembrar.
18. **O canal estável do fornecedor, quando existir.** O Claude Code tem um, perto de uma semana atrás do último, que pula as versões com regressão grave: escolhe-se o SDK cujo CLI não passa dele.
19. **Uma primeira janela pequena, entre o M27 e o M28:** o teto no `anthropic`, a linha do `opentelemetry-api` e a idade mínima na ferramenta. Os saltos grandes esperam a revisão da v0.5.

### A emenda de 5/dez: o que a organização guarda, em escopos e em tipos

O usuário trouxe um desenho de memória em três níveis, de um framework de mercado para desenvolvimento com agentes:
- as práticas de quem fornece o framework, iguais em todo cliente;
- os padrões da empresa cliente, trocados de cliente para cliente;
- a memória do projeto, com os documentos, as decisões e o histórico.

Os três níveis batem com o cartucho, a organização e o projeto da decisão 7. Os dois primeiros são normas escritas por gente, e não memória. O desenho de fora não mostrou a memória da pessoa (decisão 9) nem quem cuida do acervo (decisões 3 e 5). Da comparação saíram cinco decisões, aceitas como recomendado.

20. **Quatro escopos:** o gênero, a organização, o projeto e a pessoa.
    - O gênero é o que vem com o cartucho e é igual em toda organização. Ele já existe: `cartridges/office/mind/` diz como é o escritório, a sessão e a conversa.
    - A reavaliação de 25/nov propunha três (a empresa, o projeto e a pessoa). Faltava o primeiro.
21. **Três tipos de conteúdo, cada um com quem escreve:**

    | Tipo | O que é | Quem escreve |
    |---|---|---|
    | a norma | como se trabalha | só o humano |
    | o acervo | o que a organização sabe e decidiu: os documentos, as decisões, o histórico | o avatar ou o Oráculo propõe, e o humano aprova |
    | a memória | o que a pessoa viveu e aprendeu (ADR-0060) | a própria pessoa |

    O Oráculo propõe e não aprova, como na decisão 5. Fica aberto, para o plano: se a ficha e o resumo do modelo pequeno (decisão 3) entram sem aprovação, por serem derivados do acervo.
22. **A precedência entre os escopos:**
    - na norma, o escopo de cima vence: a regra da organização vale sobre a do projeto;
    - na preferência, o mais específico vence. A preferência é o que o escopo de cima deixa o de baixo escolher;
    - o conflito aparece na resposta, e não é resolvido em silêncio.
23. **O manual de engenharia sobe para a camada do escritório de desenvolvimento** quando existir a segunda organização. Hoje as práticas de engenharia (os commits pequenos, o teste junto com o código, o plano antes do código) estão no `CLAUDE.md` deste repositório, junto com o que é só deste projeto. Nada muda agora, como na decisão 10: é a mesma volta nas camadas, agora para a norma.
24. **O aceite do plano da organização:** o mesmo cartucho, na mesma versão, com duas organizações, uma delas de exemplo. Trocar de uma para a outra não toca no cartucho.

### A segunda emenda de 5/dez: as lacunas do desenho da memória

No mesmo dia, o usuário resumiu o desenho: a memória dos agentes, a do projeto e a da empresa, com o Oráculo como quem cuida do conhecimento (audita o que entra, cataloga, valida, resume e expira). A conferência do resumo com esta ADR e com a ADR-0060 mostrou três coisas:
- **"Validar" e "expirar" são decisões,** e a decisão 5 diz que o Oráculo nunca decide.
- **No escritório, o resumo do dev é a revisão da manhã** (ADR-0080), ao chegar, e não à noite. Na fazenda era ao dormir.
- **O histórico inteiro já fica guardado:** a memória de cada dev não apaga lembrança, anotação nem revisão, e só um bloco curto entra no prompt.

Dela saíram cinco lacunas. As propostas foram aceitas, com três ajustes do usuário, que estão nas decisões 26, 28 e 30.

25. **O que o Oráculo faz sozinho e o que ele só propõe:**
    - sozinho, com registro, ele cuida do catálogo dele: catalogar, fichar, resumir e marcar um item como vencido são anotações do catálogo, que se desfazem;
    - toda mudança na norma e no acervo pede a aprovação do humano;
    - expirar esconde o item da busca e nunca o apaga. O histórico fica inteiro, para a pesquisa;
    - o que ele audita e valida vira um apontamento, e quem decide é o humano (decisão 5).

    Isto fecha o ponto aberto da decisão 21: a ficha e o resumo do modelo pequeno entram sem aprovação, porque são do catálogo, e não do acervo.
26. **As memórias ficam diferentes, e o Oráculo lê todas:**
    - a memória de cada pessoa é dela, e com o tempo fica diferente das outras. Nada as iguala;
    - o Oráculo lê a memória de todas as pessoas da organização, e não escreve nelas. São dois motivos: a segurança do processo e a chegada de um dev novo;
    - o dev novo recebe do Oráculo a entrada na casa: o que a organização sabe e o que quem veio antes aprendeu. O clone é outro caso, e recebe a cópia da memória (decisão 9);
    - o que vale para todos sobe ao acervo como proposta, do dev na revisão dele ou do Oráculo (decisão 21);
    - a mudança da norma e do acervo chega ao dev na manhã dele;
    - quando a memória de uma pessoa contradiz a norma, a norma vence e o conflito aparece.
27. **Todo item do acervo nasce com a origem:** quem escreveu, quando, de onde veio, quem aprovou e o que ele substitui. O texto de um anexo ou da web entra como dado, e nunca como norma.
28. **Quem lê o quê:**
    - a leitura por escopo é garantida pela porta, como no princípio 5, e não pelo texto do Oráculo;
    - o primeiro plano traz um controle de acesso inicial, simples;
    - o plano já prevê o degrau seguinte, sem construí-lo: os departamentos, mais de um gerente e o dado reservado, que não passa de uma área para outra;
    - o Oráculo lê tudo (decisão 26) e responde com o acesso de quem pergunta, e não com o dele;
    - entre organizações não há o que controlar: cada uma tem o Oráculo dela, e eles não se falam (decisão 7).
29. **A medida entra no plano:** uma prova de perguntas com a resposta no acervo, e o custo da memória por chamada.
30. **O modelo do Oráculo é trocável, e o diferencial é o acervo:**
    - por trás dele há um modelo de fronteira. Quando sair um melhor, troca-se, e o Oráculo melhora;
    - o que nenhum modelo tem é o conhecimento interno da organização e dos projetos. É o que ele recebe e guarda. O usuário liga isso à tese do "company brain", das *Requests for Startups* do Y Combinator;
    - o acervo não depende do modelo: trocar um não mexe no outro;
    - a troca segue as trocas controladas (decisões 11 a 19), e a prova da decisão 29 compara o modelo novo com o antigo.

Por fim, o usuário perguntou se os modelos de fronteira já não trazem as boas práticas que o primeiro nível do framework de fora guarda. As gerais, eles trazem. O que um texto acrescenta é a escolha da casa.

31. **O manual de engenharia guarda só as decisões e as escolhas da casa** (completa a decisão 23):
    - fica de fora o que um modelo de fronteira já sabe: os padrões de projeto, o que é um bom teste, como se escreve numa linguagem. Repetir isso não ensina nada e gasta tokens em toda chamada;
    - entra o que a casa escolheu entre os caminhos possíveis, e o que não é público;
    - o exemplo do usuário: a linguagem principal dos projetos do estúdio de desenvolvimento (o "Dev Studio", nas palavras dele) é o Python, como um desenvolvedor humano tem uma ou duas linguagens que conhece e prefere;
    - a linguagem principal é uma preferência (decisão 22): uma organização ou um projeto pode escolher outra, com o motivo escrito. Neste repositório já é assim, com o Python no backend e o TypeScript na tela;
    - o `CLAUDE.md` deste repositório dá o tom: ele não explica o que é um teste, e diz "escreva o teste junto com o código".

### A emenda de 21/dez: as mãos sem a espera de 7 dias

O Codex 0.174 não conhecia o GPT-6.3 Astra, que entrou na lista dele na versão 0.178, de 15/dez. O Claude Code só passou a conhecer o Opus 5.6 e o Sonnet 5.6, lançados em 21/dez, no CLI 2.1.354, publicado no mesmo dia. Com a regra dos 7 dias, as mãos ficariam uma semana atrás de cada modelo novo. O usuário decidiu:

32. **As mãos não esperam os 7 dias** (muda as decisões 12, 17 e 18 só para elas): o Claude Code (o CLI, pelo `claude-agent-sdk`), o Codex e o Antigravity CLI.
    - A troca de uma delas depende só da aprovação do usuário, com a versão dita.
    - Entra a versão estável mais nova, nunca uma de teste (alfa, beta ou `next`).
    - No Claude Code, a versão pode passar do canal estável (decisão 18), quando o usuário a pede.
    - No uv, a exceção vai pacote a pacote (`exclude-newer-package`), com a data da versão aprovada. O resto do projeto segue com os 7 dias.
    - A prova da classe A continua inteira: o `make check`, o ensaio das mãos, a imagem nova do computador e a conformidade paga.
33. **A primeira troca por esta regra,** em 21/dez: o Codex 0.179.0 (17/dez) e o `claude-agent-sdk` 0.2.201 (21/dez), com o CLI 2.1.354. O Antigravity não muda.

## Consequências

- **Nenhum código muda com esta ADR.** O Oráculo e a organização ainda não têm marco nem plano, e o plano vem antes do código.
- **A regra 3 nova já vale** para o que for planejado daqui em diante. O `CLAUDE.md` ganha a regra reescrita e a linha "nunca trocar uma versão de passagem" no fechamento do M27.
- **A forma da organização fica para o plano.** A proposta: o arquivo do mundo aponta a organização por uma linha, como já aponta o cartucho e o repositório; o kernel e o envelope não mudam; os mundos de teste e de demonstração apontam para um acervo de exemplo, ou para nenhum.
- **A troca de mundo do M28** (ADR-0093, decisão 19) é a primeira depois desta ADR: a memória do Tiago e do Kenji deveria passar. O plano do M28 diz como.
- **Fica mais difícil:** uma novidade de um laboratório espera a janela. Um modelo recém-lançado pode pedir um CLI mais novo que o canal estável; nesse caso a troca sai da janela, como um trabalho próprio, com as mesmas provas.
- O plano da rede fechada (`docs/planos/m27-a-rede-fechada.md`) passa a pedir a ADR-0095.
- **Fora desta ADR, ainda sem resposta:** as onze decisões da reavaliação de 25/nov (a memória em camadas, a internet com segurança, a conversa barata entre os avatares com as fichas, e a entrada por requisitos) e as nove do plano da rede fechada.
- **A emenda de 5/dez responde a parte da "memória em camadas"** da reavaliação de 25/nov: os escopos e quem escreve. Seguem sem resposta, e são do plano da organização: o projeto como conceito de primeira classe, a forma do acervo (os arquivos e o índice) e a fonte única, projetada na língua de cada harness.
- **O plano da organização passa a ter de trazer** (decisões 25 a 29): o catálogo do Oráculo separado do acervo, a origem de cada item, o controle de acesso inicial com o degrau seguinte previsto, a prova e o custo da memória.
