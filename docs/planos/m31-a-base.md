# Plano do M31 — a base

*Proposto em 7/dez/2026, à noite, depois do plano macro da v0.5 (ADR-0101). **Aprovado pelo usuário na mesma noite,** com as 13 decisões como recomendadas; as decisões estão na ADR-0102.*

*O M31 está feito (13/dez), com a prova da instalação pendente: o "Como ficou" na §13. Em 19/dez, o usuário levou a prova para o fechamento da v0.5, no M38, com a versão inteira. Em 26/dez, ela foi para a v0.6 (ADR-0116).*

**Em uma frase:** o projeto passa a saber o que vem de fora e em que versão, o GitHub passa a vigiar o código e as dependências sem modelo, a constituição do PR do dev passa a cobrir o que a v0.4 deixou de fora, e outra pessoa consegue instalar o Campsverso só com o agente dela.

**Pronto quando** (o plano macro, §1). Na prática:
- **o `make dependencias`** mostra cada componente de fora com a classe, a versão fixada, a publicada, o tamanho do salto, se a nova já tem 7 dias e os avisos de segurança, e não troca nada. O robô que monta a tabela é a criação do escritório;
- **os avisos do GitHub estão ligados e triados:** os do Dependabot (sem os PRs automáticos), o CodeQL e o relato privado, com o `SECURITY.md`. Cada aviso aberto foi consertado ou aceito com o motivo escrito no registro;
- **as regras de segurança do `ruff` estão no `make check`,** com cada ponto do código lido;
- **a constituição cobre** o supervisor, a central do telefone, o gateway, o cercado, a porta das mãos, a alfândega, o computador do dev e os manifestos e as travas das dependências;
- **outra pessoa instala numa máquina limpa** os níveis 1 a 3 do README, só com o agente dela.

## O que o levantamento mostrou

Refeito em 7/dez, à noite, no código do `32d59ca` e nos registros públicos (o PyPI, o npm, o GitHub e a base de avisos OSV). Nada foi baixado nem instalado, e nenhuma configuração do GitHub mudou: só leitura. As fontes estão no fim.

### Onde cada versão está fixada

| Onde | O que fixa |
|---|---|
| `uv.lock` (revisão 5, com `exclude-newer` de 7 dias) | **79 pacotes de fora** do Python, além dos 34 do próprio workspace |
| os `pyproject.toml` | os pedidos: 13 do que roda (só três com teto: `anthropic>=1.15,<2`, `claude-agent-sdk==0.2.187` e o `nodejs-wheel-binaries<25`) e 11 do desenvolvimento; o uv em `required-version = "==0.13.0"` |
| `pnpm-lock.yaml` (dois documentos YAML, o formato do pnpm 12) | **381 versões de pacotes** do npm, 19 delas pedidas direto; o pnpm 12.11.2 no primeiro documento |
| os `package.json` e o `pnpm-workspace.yaml` | o `packageManager` (pnpm 12.11.2), o `devEngines` (Node 24.21.0), os pedidos (cinco fixos na tela, o resto com `^` ou `~`) e o `minimumReleaseAge` de 7 dias |
| `.python-version` | a série 3.14; o uv escolhe o patch (hoje o 3.14.8) |
| `Makefile` | o nats-server 2.14.8, o Codex 0.171.0 e o `agy` 1.5.14, com o hash do Mac e do Linux x86 |
| `tools/computador/receita.yaml` e `downloads.yaml` | as mesmas versões para a imagem do computador do dev, mais o uv, o Node, o pnpm e o Claude Code 2.1.330 (o CLI que vem no SDK), com o hash do Linux ARM e do x86; a base Debian 13 pelo digest |
| `.github/workflows/` | quatro actions pelo hash do commit: `checkout` v7.0.1, `setup-uv` v10.3.0, `pnpm/action-setup` v6.1.0 e `upload-artifact` v7.0.1 |
| fora do repositório | o Colima 0.10.3 e o Docker 29 (o comando 29.10.1 e o motor 29.5.2), pelo Homebrew, sem versão fixada; os modelos e as APIs (a classe D) |

### O que está atrás do publicado

**No Python, 41 dos 79 pacotes têm versão mais nova:** 10 correções, 24 menores, 4 menores de uma série 0.x (que podem quebrar) e 3 maiores. Os que pesam:

| Componente | Classe | Fixado | Publicado | O salto |
|---|---|---|---|---|
| `anthropic` (as mentes) | B | 1.15.0 | 2.18.0 (7/dez) | maior, 21 versões; o teto `<2` segura |
| `fastapi` (o gateway) | B | 0.143.0 | 0.165.2 (5/dez) | 22 menores numa série 0.x, 50 versões |
| `datamodel-code-generator` (os contratos) | C | 0.83.0 | 0.109.0 (7/dez) | 26 menores numa série 0.x |
| `httpx2` (o cliente HTTP) | B | 2.13.1 | 2.18.1 (7/dez) | 5 menores |
| `cryptography` (a chave do App, por baixo) | B | 50.0.2 | 51.0.1 (4/dez) | maior |
| `isort` (por baixo do gerador) | C | 8.0.1 | 9.0.2 | maior |
| `uvicorn`, `starlette`, `websockets`, `nats-py`, `pydantic` | B | 0.54, 1.7, 17.2, 2.16, 2.14.1 | 0.56, 1.10, 17.4, 2.17, 2.14.4 | menores e correções |
| `ruff`, `pytest`, `hypothesis`, `import-linter` | C | 0.17.0, 9.1.1, 6.169, 2.15 | 0.17.6, 9.2.0, 6.170, 2.17 | menores e correções |

**No TypeScript:**

| Componente | Classe | Fixado | Publicado | O salto |
|---|---|---|---|---|
| `typescript` | C | 6.0.3 | 7.0.2 (8/jul) | maior: o compilador novo, escrito em Go |
| `phaser` (a tela) | B | 4.2.1 | 4.2.1 | em dia |
| `vite`, `vitest`, `@playwright/test` | C | 8.3.4, 5.0.3, 1.63.0 | 8.4.1, 5.1.2, 1.65.2 | menores |
| `eslint`, `typescript-eslint`, `dependency-cruiser` | C | 10.12, 8.71, 18.5 | 10.16, 8.75, 18.9 | menores |
| as fontes `@fontsource/*` | B | 5.3.0 | 5.3.1 (6/dez) | correção |
| o pnpm | C | 12.11.2 | 12.26.0 (2/dez) | 15 menores |

**Os programas:**

| Componente | Classe | Fixado | Publicado | O salto |
|---|---|---|---|---|
| `claude-agent-sdk` (as mãos do Tiago) | A | 0.2.187 (20/nov), com o CLI 2.1.330 | 0.2.190 (4/dez); o CLI no canal estável 2.1.332, e o último 2.1.337 | três versões; qual SDK traz qual CLI se lê na roda, na hora da troca |
| o Codex (as mãos do Kenji) | A | 0.171.0 (20/nov) | 0.174.0 (4/dez) | três menores numa série 0.x |
| o Antigravity CLI (as mãos da Lívia) | A | 1.5.14 | não conferido: o Google não publica a lista de versões, e o manifesto se lê na hora da troca | — |
| o nats-server | B | 2.14.8 | 2.14.10 (11/nov) na mesma linha; 2.15.3 na nova | correção; a 2.14.9 trouxe o Go com o conserto de TLS de 28/nov, e o nosso NATS não usa TLS |
| o Node | B | 24.21.0 | 24.23.0 (30/nov); o Node 26 é LTS desde out/2026 | correção; o 24 tem suporte até abr/2028 |
| o Python | B | 3.14.8 | 3.14.10 (25/out); a 3.15 saiu em out/2026 | correção; a 3.14 tem suporte até out/2030 |
| o uv | C | 0.13.0 (9/out) | 0.13.13 (4/dez) | 13 correções; o `uv audit` chegou na 0.13.7, como prévia |
| as actions | C | `setup-uv` v10.3.0, `pnpm/action-setup` v6.1.0, `upload-artifact` v7.0.1 | v10.4.2, v6.1.1, v7.0.2 | menores e correções |
| o Colima | — | 0.10.3 | 0.10.3 | em dia |

**Os modelos (a classe D):** os preços do dia na lista pública da OpenRouter batem com a tabela de `config/env/local.yaml`. As datas de aposentadoria não foram conferidas: entram no registro, lidas na página de cada laboratório (o passo 1).

### Os avisos de segurança, hoje

Consultados na base OSV (a base aberta do Google, que junta os avisos do GitHub e de cada ecossistema) para cada versão travada:
- **Python: nenhum aviso** nos 79 pacotes.
- **npm: 9 avisos em 3 pacotes,** todos de ferramentas do desenvolvimento (classe C). Nenhum chega à tela:
  - `cross-spawn` 7.0.6, sob o `eslint`: um crítico e dois altos, de 1º a 4/dez, só no Windows (o projeto roda no Mac e no Linux). Corrigido na 7.1.1, de 4/dez: com 7 dias, a partir de 11/dez;
  - `fast-uri` 3.1.8, sob o `ajv` (o validador dos contratos): dois moderados e dois baixos, de 23/out. Corrigido na 3.1.9;
  - `minimatch` 10.2.6, sob o `eslint` e o `typescript-eslint`: dois moderados. O conserto só existe na série 11.
- **Os programas** (o nats-server, o Codex e as actions): nenhum aviso na OSV.

Em 28/nov eram 5 avisos (3 moderados e 2 baixos). Os do `cross-spawn` são novos.

### O GitHub, hoje

Conferido pela API, só leitura:

| O quê | Hoje |
|---|---|
| a varredura de segredos e o bloqueio no push | ligados |
| a varredura dos padrões genéricos e a conferência de validade dos segredos | desligadas |
| o grafo de dependências e os avisos do Dependabot | desligados (o SBOM do repositório dá 404, e os avisos dizem "disabled") |
| as atualizações de segurança do Dependabot (os PRs automáticos) | desligadas |
| o CodeQL | `not-configured`; as linguagens que ele acha: Python, JavaScript e TypeScript, e as Actions |
| o relato privado de vulnerabilidade | desligado; o `SECURITY.md` não existe |
| a regra do `main` ("main protegido") | ativa: sem apagar, sem forçar, PR com uma aprovação e os três checks obrigatórios (`make check`, `make ui-e2e` e a constituição); o administrador passa por cima |

**O achado que muda o plano: os avisos do Dependabot, ligados, não leriam nenhuma das nossas duas travas.**
- **O pnpm 12:** a documentação de hoje diz que o grafo de dependências não lê o `pnpm-lock.yaml` escrito em dois documentos, que é o formato padrão do pnpm 12 quando a versão do pnpm está fixada, como a nossa. Sem o grafo, não há aviso.
- **O uv:** o uv aparece na tabela das atualizações de versão (até a 0.11), mas não na do grafo de dependências. Não há como confirmar se o `uv.lock` é lido sem ligar.
- **O que resolve:** a API de submissão de dependências do GitHub recebe uma lista feita por nós, e os avisos passam a valer para ela. Não há uma action pronta para o uv nem para o pnpm, mas a lista sai das duas travas com um script pequeno (o passo 14).
- **E o robô não depende do GitHub:** ele lê os avisos da consulta à OSV.

### A segurança no código

- **As regras `S` do `ruff`:** os 152 pontos em 12 regras de 7/dez continuam os mesmos. 120 são chamadas de `subprocess` (83 `S603` e 37 `S607`), e 122 dos 152 estão nos testes. **No código que roda são 30,** dos quais 12 são `subprocess` e 2 são `random` sem fim de criptografia (os scripts da fazenda e do escritório, que usam o RNG com nome do princípio 4).
- **Ficou de fora da conta de 7/dez:** 81 `assert` no código que roda (o kernel, o supervisor, a porta das mãos, as ações). Li os da porta das mãos, das ações e do supervisor: todos dizem ao `pyright` que um valor não é `None`, e nenhum guarda segurança. O projeto nunca roda com `python -O`, que os apagaria.
- **Os 16 pontos do código que pedem leitura um a um,** todos lidos hoje, nenhum é uma falha:
  - 4 `S608`: as consultas SQL da memória (`shift_time`) e do livro do telefone montam o nome da tabela e da coluna de constantes do próprio módulo; os valores vão por parâmetro;
  - 2 `S324`: o `sha1` faz o id falso de um commit no GitHub de memória dos testes e a chave de um diff no revisor; o conserto é o `usedforsecurity=False`;
  - 1 `S104`: a porteira escuta em `0.0.0.0` dentro do contêiner, que é o papel dela (ADR-0096);
  - 6 `S105`: a palavra `token` nomeia um pedaço de um assunto do NATS e o token falso do Telegram dos testes;
  - 1 `S108` (o `/tmp` em memória do contêiner), 1 `S110` (uma consulta ao NATS sem permissão) e 1 `S310` (o aviso do supervisor ao gateway em `127.0.0.1`).
- **A pasta `privado/`** continua fora do git só neste clone (`.git/info/exclude`). O `.gitignore` já tem o `.env.*` com a exceção `!.env.example`, mas o `.env.example` não existe.
- **A constituição** (`workshop_review.py`) guarda dez prefixos. Não guarda o supervisor, a central do telefone, o gateway, a porta das mãos (`hands_gate.py`), a alfândega (`hands_customs.py`), o cercado (`hands_fence.py`), o computador do dev (`computer_*.py` e `tools/computador/`) nem os manifestos e as travas. Ela compara só prefixos, então um `package.json` ou um `pyproject.toml` numa subpasta pede uma regra por nome de arquivo.
- **A constituição recusa um `noqa` novo** nos PRs do dev. Com o `S603` ligado, um dev que escrevesse um robô com `subprocess` (o testador tem) ficaria sem saída. Pesa na decisão 5.

### O robô e o computador sem internet

**O robô roda no computador de quem o chamou, e o computador não tem internet** (ADR-0096, decisão 8). Um robô que consultasse o PyPI não rodaria na oficina, e o dev não conseguiria testá-lo de verdade. Por isso o plano separa:
- **a consulta,** nossa, que roda no Mac (e um dia no CI), lê o publicado e os avisos e grava um arquivo;
- **o robô,** do escritório, que lê as travas do repositório e esse arquivo e escreve a tabela, sem rede e sem modelo.

A ADR-0094 (decisão 16) continua valendo: o robô compara com o publicado e com os avisos, e não troca nada. Só a busca na rede fica fora dele.

### O pedido no quadro

- **O pedido tem 1.000 caracteres** de descrição e **500 de aceite** (`office.yaml`). O formato da consulta não cabe ali: vai num arquivo nosso, que o pedido cita (o §6).
- **O teto de um pedido no mundo 04 é de US$ 5,** e o de uma sessão, 80 voltas, US$ 4 e 45 minutos. O robô é maior que o `resumo` do M29 (355 linhas): por isso o pedido fica enxuto, e a consulta é nossa.

### A instalação

- **O README de hoje** tem a lista dos alvos e os requisitos (o uv e o pnpm), sem níveis, sem saída esperada e sem o que é só da pessoa.
- **A receita do supervisor já sabe do que o escritório precisa** (a lista `needs`, ADR-0100): o motor do Docker e a imagem, a chave de cada mente pelo modelo, as das mãos e do revisor, o arquivo da chave do App e o token do bot. O `make conferir` a reaproveita.
- **O código lê estas variáveis do ambiente:** `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_BOT_TOKEN_TESTE` e as senhas do NATS de cada papel, que o `make secrets` gera. A chave do GitHub App é um arquivo em `privado/`.
- **O nível 4 é deste escritório:** os arquivos dos mundos 02 a 04 trazem o id do nosso App, o caminho da chave e o nosso repositório. Outra pessoa precisaria de um mundo próprio, com o App e o repositório dela.

### Nas ADRs da v0.5

Nenhuma das doze decisões da ADR-0101 deixa de fechar no M31. Dois pontos do plano macro mudam de forma, sem mudar a decisão:
- **"Ligar os avisos do Dependabot"** (§2) não basta: sem a submissão das dependências, eles não veriam as travas (acima).
- **"Hoje achariam 152 pontos"** (§2) deixou de fora os 81 `assert` do código que roda.

## 1. As dependências

### O registro

- **Os dados em `tools/dependencias/registro.yaml`:** cada componente de fora com a classe (A a D, ADR-0094, decisão 15), onde a versão está fixada, de onde se lê o publicado, a prova que a troca pede e, nos modelos, a data de aposentadoria.
- **O texto em `docs/arquitetura/dependencias-externas.md`:** as classes e as provas, a janela mensal, a idade mínima, o canal estável, como ler o `make dependencias` e a triagem de cada aviso aceito, com o motivo e a data de rever.
- **As dependências indiretas** herdam a classe de quem as puxa: o `cross-spawn` é C porque vem do `eslint`.
- **`tools/dependencias/` entra na constituição:** o dev não muda a classe de um componente nem a consulta.

### A consulta (nossa)

- **`tools/dependencias/consulta.py`:** lê o registro e as duas travas, pergunta ao PyPI, ao npm, às releases do GitHub e ao `endoflife.date` (o Node e o Python), e manda à OSV, num lote só, cada pacote com a versão travada. Grava `data/dependencias/AAAA-MM-DD.json`.
- **A data da consulta vai no arquivo,** e o robô a usa no lugar do relógio: a regra dos 7 dias e a idade de cada versão saem dela, e o mesmo arquivo dá a mesma tabela.
- **Só a biblioteca padrão** (`urllib`), sem chave e sem dependência nova. A OSV não pede chave.
- **O formato** fica em `tests/fixtures/dependencias/LEIA.md`, com um exemplo pequeno ao lado (`publicado.json`). É o que o pedido cita.
- **Os testes** usam respostas gravadas: o CI nunca chama a rede.

### O robô (do escritório)

- `python -m tools.robos.dependencias [--publicado <arquivo>] [--json]`, só pela linha de comando: a bancada tem três apoios, todos ocupados, e o robô não entra na lista `robos:` (o pedido corrigido em 12/dez; o quarto apoio está no `futuro.md`);
- lê o que o repositório fixa: o `uv.lock`, o `pnpm-lock.yaml`, os `package.json`, a receita do computador e as actions dos workflows;
- com `--publicado`, cruza com a consulta e com o registro;
- escreve a tabela em português, ordenada pela classe e pelo nome, com quem puxa cada dependência indireta que tem aviso.

### O alvo (nosso)

- **`make dependencias`** roda a consulta e o robô, e mostra a tabela. Não troca nada e sai com 0; com `ESTRITO=1`, sai com 1 se houver um aviso alto ou crítico sem triagem.
- **Não entra no `make check` nem no CI** neste marco: ele depende da rede. O CI ganha só a submissão das dependências ao GitHub (§2).

### A revisão dos saltos

Cada troca é um trabalho próprio, com a prova da classe dela (ADR-0094), e a versão nova tem ao menos 7 dias. A proposta, por grupo:

| Grupo | O que troca | A prova | Quando |
|---|---|---|---|
| **As mãos** (A) | o SDK do Claude, no maior cujo CLI não passa do canal estável; o Codex; o `agy` | o `make check`, o `make ensaio-maos COMPUTADOR=1`, a imagem nova, a prova de conformidade paga das três mãos e a troca do escritório vivo | a janela (parte 3), antes da criação |
| **Os avisos do npm** (C) | o `cross-spawn`, o `fast-uri` e o `minimatch`, subindo quem os puxa ou por `overrides` do pnpm | o `make check` | a janela |
| **As correções e menores do que roda** (B) | o nats-server 2.14.10, o `nats-py`, o `pydantic`, o `uvicorn`, o `starlette`, o `websockets`, o `httpx2`, o `opentelemetry-api`, a `cryptography`, o Node 24.23 e o Python 3.14.10 | o `make check`, o `make ui-e2e`, as fitas e a imagem nova | a janela |
| **As ferramentas** (C) | o `ruff`, o `pytest`, o `hypothesis`, o `import-linter`, o `eslint`, o `vite`, o `vitest`, o Playwright, o pnpm, o uv e as actions | o `make check` | a janela |
| **O FastAPI 0.165** (B) | o gateway, antes de ele ganhar o login no M33 | o `make check`, o `make ui-e2e` e o soak curto do escritório | a parte 6 |
| **O gerador dos contratos 0.109** (C) | o `datamodel-code-generator` (e o `isort` 9, que vem com ele) | o `make contracts` sem diferença | a parte 6 |
| **O TypeScript 7** (C) | o compilador novo | o `make check` e o `make ui-e2e`; se o `typescript-eslint` ainda não o aceitar, espera | a parte 6 |
| **Esperam, com o motivo no registro** | o `anthropic` 2.x (muda a versão da API que o SDK fala, e as fitas teriam de ser gravadas de novo, pagas, sem um modelo que peça a 2.x); o Node 26 e o Python 3.15 (o 24 e a 3.14 têm suporte por anos) | — | uma janela futura |

## 2. A segurança que não usa modelo

### O que já se faz no repositório

- **`/privado/` no `.gitignore`.**
- **O `.env.example`:** cada variável, o nível de instalação que a pede, de onde ela vem (a Console de cada laboratório, o BotFather, o `make secrets`) e um valor vazio. Um teste confere que toda variável lida pelo código está nele.
- **O `SECURITY.md`:** o que é do projeto, como relatar pelo formulário privado do GitHub (sem endereço de e-mail), o que esperar da resposta, e o que não é falha (o escritório roda numa máquina só, em `127.0.0.1`).
- **A constituição maior,** na primeira classe ("nunca pela oficina"):
  - `services/supervisor/`, `services/phone/` e `services/gateway/`;
  - na porta das mãos: `hands_gate.py`, `hands_customs.py`, `hands_fence.py` e `hands_outside.py`;
  - o computador do dev: `computer_*.py` e `tools/computador/`;
  - a linha do telefone: `phone_*.py`;
  - `tools/dependencias/`;
  - **por nome, em qualquer pasta:** `pyproject.toml`, `uv.lock`, `package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml` e `.python-version`.

  A segunda classe ("só com alçada") fica para o M35, como a ADR-0101 decidiu. Até lá, o dev não muda nenhum manifesto, o que já é assim na prática: o computador dele não baixa pacote.
- **As regras `S` do `ruff` no `make check`** (a decisão 5).

### O que só o usuário liga, no GitHub

Em Settings → "Security and quality" → Advanced Security:
- **os avisos do Dependabot:** ligar. As atualizações de segurança (os PRs automáticos) ficam desligadas, e nenhum `dependabot.yml` entra;
- **o CodeQL:** "default setup", com Python, JavaScript e TypeScript, e as Actions. Ele roda em cada push no `main`, em cada PR e uma vez por semana, de graça num repositório público;
- **o relato privado de vulnerabilidade:** ligar.

Depois, eu confiro pela API o que ficou ligado e o que o grafo de dependências enxerga. Se o grafo não trouxer os pacotes do `uv.lock` e do `pnpm-lock.yaml`, entra a submissão.

### A submissão das dependências

- **Um workflow nosso, a cada push no `main`:** lê as duas travas pelo leitor do robô e manda a lista à API de submissão do GitHub, com a permissão `contents: write` só nesse trabalho. A partir daí, os avisos do Dependabot valem para as travas.
- **Sem action nova de fora:** o script é nosso, e o envio é o `gh api`, que vem no Ubuntu do CI.

### A triagem

- **Cada aviso aberto** (Dependabot, CodeQL ou OSV) é consertado ou aceito, com o motivo e a data de rever no registro.
- **O CodeQL não vira check obrigatório agora:** entra como uma das travas da integração no M35, depois de vermos o que ele acha nos PRs do dev.

## 3. A instalação pelo README

### Os níveis

Cada nível com o comando que confere e a saída esperada:

1. **Sem chave nenhuma:** o uv e o pnpm, o `make setup`, o `make check-rapido` e o escritório de demonstração a 72× (`make sandbox MUNDO=office-campsverso-demo`), com o dev-script. O CI prova este nível no Linux a cada push.
2. **Com um modelo:** uma chave no `.env`, o `make llm-smoke` e a mente num dev do demo (`MENTE=tiago_escritorio`).
3. **O computador do dev:** o Colima no Mac (o Docker no Linux), o `make computador-imagem` e o `make ensaio-maos COMPUTADOR=1`, sem custo.
4. **O escritório vivo:** o GitHub App num repositório da pessoa, o bot do Telegram, o mundo próprio e o `make escritorio`. Hoje só vale para este escritório (o levantamento).

### O `make conferir`

- Diz, nível por nível, o que há e o que falta, com o comando do conserto.
- Confere as ferramentas e as versões, as senhas do NATS, a presença de cada chave (o nome, nunca o valor), o motor do Docker, o perfil do Colima, a imagem e o arquivo da chave do App.
- O nível 4 reaproveita a lista `needs` da receita do supervisor (ADR-0100).
- Não chama modelo nem rede, e não escreve nada.

### O README escrito para um agente

- **Uma seção "Para instalar com um agente":** os passos em ordem, cada um com o comando, a saída esperada e o que fazer se não vier.
- **As paradas:** criar uma conta, criar uma chave e escrever no `.env` são da pessoa. O agente para, diz o que ela precisa fazer e onde, e espera. O agente nunca lê o `.env` nem pede a chave no chat.
- **O que pede permissão:** cada download (o Homebrew, o Colima, a imagem) e cada gasto.
- **Em português,** como o resto do repositório.

### A prova

- **Outra pessoa, numa máquina limpa,** com o agente dela, faz os níveis 1 a 3 (a decisão 10). No nível 2, com a chave dela.
- **Eu leio a sessão depois:** cada tropeço vira um conserto no README ou no `make conferir`, e a prova corre de novo no ponto do tropeço.

## 4. A janela de modelos e harnesses

- **As três mãos** sobem na janela (§1), com o ensaio grátis e a prova de conformidade paga de cada uma.
- **O modelo das decisões do gerente** (o Fable 5.2, ADR-0101, decisão 10) não entra agora: a prova dele faz sentido com as ferramentas da alçada, que nascem no M35. O preço do dia fica no registro: US$ 8 por milhão de tokens de entrada e US$ 40 de saída (a OpenRouter, 7/dez), o mesmo de novembro.
- **A frase velha do revisor** (o `futuro.md`) continua esperando a próxima calibração paga.
- **A segunda janela** é antes do exame, no M38.

## 5. Quem faz o quê

| Quem | O quê | Em que passo |
|---|---|---|
| **Nós** | o registro e a consulta; o `make dependencias` e o `make conferir`; o `.gitignore`, o `.env.example` e o `SECURITY.md`; a constituição e o `Makefile`; as regras `S` e a triagem; a submissão das dependências; as trocas da janela e da parte 6; o README; a ADR, o diário e o fechamento | 0 a 6, 8 a 12, 14 a 20 |
| **O escritório** | o robô `dependencias`, num "Para todos" com os três devs; os testes dele, só pela linha de comando | 13 |
| **Só você** | aprovar o plano; ligar os avisos, o CodeQL e o relato privado no GitHub; escrever o pedido como o Camps, mesclar um PR e arquivar os outros; o ok de cada etapa paga e de cada push; renovar a chave `chave-campsverso` antes de 31/12; o `/setjoingroups` Disable nos dois bots, no BotFather; achar a outra pessoa da prova | 0, 7, 9, 13, 17 e quando quiser |

## 6. A criação: o robô `dependencias`

O pedido sai como um "Para todos", com os três devs, tamanho G. Você o escreve como o Camps, e o texto cabe nos limites do quadro (o título com 63 caracteres de 80, a descrição com 872 de 1.000 e o aceite com 357 de 500). Antes dele entram a consulta, o formato com o exemplo e o registro (os passos 1 e 2), e a constituição nova (o passo 4).

- **Título:** O robô dependencias: o que está fixado, o publicado e os avisos
- **O que fazer:**

  > Um robô novo da bancada, tools/robos/dependencias.py (python -m tools.robos.dependencias [--publicado <arquivo>] [--json]). Só a linha de comando: a bancada tem os três apoios ocupados, e o robô não entra na lista robos:. Ele lê o que o repositório fixa: o uv.lock, o pnpm-lock.yaml (dois documentos YAML), os package.json, tools/computador/receita.yaml e as actions dos workflows (uses: ...@hash # vX). Com --publicado, cruza com a consulta ao publicado, no formato de tests/fixtures/dependencias/LEIA.md, e com a classe de cada componente em tools/dependencias/registro.yaml. Escreve uma tabela em português: o nome, a classe, o fixado, o publicado, o salto (correção, menor ou maior), se a nova já tem 7 dias e os avisos, com quem puxa cada dependência indireta. Determinista: a data vem da consulta, e o mesmo arquivo dá a mesma tabela. Sem rede e sem modelo; um arquivo que falta vira uma linha de aviso, e o robô não troca nada.
- **Aceite:**

  > - testes em tools/robos/tests/test_dependencias.py, com arquivos pequenos escritos no teste: cada fonte, o salto, a regra dos 7 dias, um aviso numa dependência indireta, sem --publicado e um arquivo que falta;
  > - o robô rodado na oficina ao menos uma vez, com tests/fixtures/dependencias/publicado.json;
  > - o make check-rapido verde.

**Depois da mesclagem:** o `make dependencias` passa a chamar o robô, o workflow da submissão usa o leitor dele, e a primeira tabela de verdade vai ao registro, com a triagem.

## 7. Ordem do trabalho

Cada passo é um commit, com o `check-rapido` verde. Os pushes ficam no fim de cada parte, com o ok e o `make check` completo.

**Parte 0: a decisão**
0. A ADR-0102, com as decisões aprovadas.

**Parte 1: o registro e a consulta**
1. O registro (`registro.yaml` e o texto em `docs/arquitetura`), com as datas de aposentadoria dos modelos lidas na página de cada laboratório.
2. A consulta, o formato com o exemplo e o `make dependencias` só com ela, por enquanto.

**Parte 2: a segurança no repositório**
3. O `/privado/` no `.gitignore` e o `.env.example`, com o teste.
4. A constituição maior, com os testes de cada caminho novo e dos manifestos por nome.
5. As regras `S` no `ruff`: a configuração e a triagem dos pontos do código.
6. O `SECURITY.md`.
   *Push 1* (o escritório vivo troca de versão).
7. **Você liga** os avisos, o CodeQL e o relato privado. Eu confiro pela API e trio os primeiros achados.

**Parte 3: a janela**
8. O que o levantamento mudar até lá: uma consulta nova, no dia.
9. As mãos: o SDK, o Codex e o `agy`, com a receita, os hashes, a imagem nova e o ensaio. A prova paga, **com o seu ok.**
10. Os avisos do npm.
11. As correções e menores do que roda (B).
12. As ferramentas (C).
    *Push 2,* fora do expediente; a troca do escritório vivo acompanhada.

**Parte 4: a criação**

13. O pedido "Para todos" no escritório vivo, o dia dos três devs, a revisão e a sua mesclagem.
14. O `make dependencias` com o robô, a submissão das dependências e a primeira triagem completa no registro.
    *Push 3.*

**Parte 5: a instalação**

15. O `make conferir`.
16. O README em níveis, para um agente.
17. A prova com a outra pessoa, e os consertos que ela pedir.
    *Push 4.*

**Parte 6: os saltos grandes** (a válvula: pode virar o M31b sem mudar o "pronto quando")

18. O FastAPI 0.165, com o `starlette`.
19. O gerador dos contratos 0.109.
20. O TypeScript 7, se o `typescript-eslint` o aceitar.
    *Push 5.*

**O fechamento:** o "Como ficou" na ADR-0102 e neste plano, o diário, o `CLAUDE.md`, o `make sessoes MARCO=M31` e o print do marco.

As partes 4 e 5 não dependem uma da outra: a prova da instalação pode correr enquanto os devs fazem o robô.

## 8. Testes do marco

- **Unidade:**
  - a consulta, contra respostas gravadas do PyPI, do npm, do GitHub e da OSV;
  - o robô, nos testes do dev;
  - a constituição: cada caminho novo recusado, um manifesto numa subpasta recusado, e um arquivo comum aceito;
  - o `.env.example` com toda variável que o código lê;
  - o `make conferir` contra um ambiente falso, sem ler o `.env` de verdade.
- **O `make check`** com as regras `S`.
- **Cada troca** com a prova da classe dela (§1).
- **No GitHub:** o workflow da submissão num push, e o grafo de dependências com os pacotes das duas travas.
- **A prova da instalação** numa máquina limpa.
- **O mundo intacto:** o `make check`, o `make ui-e2e`, as fitas e um soak curto do escritório depois de cada push.

## 9. Custo

O preço do dia (a lista pública da OpenRouter, 7/dez, igual à tabela de `config/env/local.yaml`), por milhão de tokens de entrada e de saída: o Opus 5.5 a US$ 4 e 20; o Sonnet 5.5 a US$ 2 e 10; o Fable 5.2 a US$ 8 e 40; o GPT-6.2 Astra a US$ 8 e 40; o Gemini 4 Neon a US$ 3 e 15.

| Etapa paga | Estimativa | A base |
|---|---|---|
| a prova de conformidade das três mãos nas versões novas | uns US$ 0,60 | o M28: o Claude Code por US$ 0,04, o Codex por US$ 0,38 e o Antigravity por US$ 0,19 |
| o "Para todos" do robô, com o revisor | uns US$ 3 a 6 | o do M28 custou US$ 2,56 e o do M29, US$ 3,51; este robô é maior |
| a mente do gerente no dia da criação | centavos | US$ 0,03 no dia do M29 |
| a prova da instalação | da outra pessoa, no nível 2: centavos | uma chamada do `make llm-smoke` |

- **O teto proposto do M31 é de US$ 10,** cada etapa paga com o seu ok. O teto total do mundo 04 (US$ 30) é conferido antes do pedido.
- **O GitHub é grátis** num repositório público: o CodeQL, o Dependabot e a submissão.
- **A rede da consulta** não custa nada: o PyPI, o npm e a OSV não pedem chave.

## 10. Riscos

- **Os avisos do GitHub não veem as travas.** *A resposta:* a submissão das dependências e a consulta à OSV no robô; o critério é conferido no grafo do repositório, e não só no botão.
- **O robô não cabe numa sessão.** É o problema que o M32 resolve, e ele pode aparecer antes. *A resposta:* o pedido enxuto, a consulta e o formato prontos antes; se nenhum dev entregar, a régua das criações: nós o fazemos, e a tentativa fica registrada.
- **A troca das mãos quebra o escritório vivo.** *A resposta:* o ensaio e a prova antes do push, e o supervisor volta sozinho se a fumaça falhar.
- **O CodeQL acha muito nos PRs do dev.** *A resposta:* não é obrigatório neste marco; a triagem ensina antes do M35.
- **Um conserto de segurança com menos de 7 dias.** *A resposta:* a janela mensal deixa a correção de segurança entrar fora dela (ADR-0094, decisão 12), mas os do npm são do Windows e do desenvolvimento: esperam os 7 dias.
- **A prova da instalação depende da agenda de outra pessoa.** *A resposta:* as outras partes não esperam por ela; o marco só fecha com ela.
- **A construção da imagem e o `make check` pesam no Mac do escritório vivo.** *A resposta:* fora do expediente e nunca durante uma troca de versão.

## 11. O que fica para depois

- a segunda classe da constituição ("só com alçada") e o CodeQL como trava: o M35;
- o `anthropic` 2.x, o Node 26 e o Python 3.15: uma janela futura, com o motivo no registro;
- a prova do Fable 5.2 no gerente: o M35;
- o nível 4 para outra pessoa, com um mundo próprio: quando houver a segunda organização (ADR-0094, decisão 7);
- o `make dependencias` no CI, com a rede: se a consulta se mostrar estável;
- o `uv audit` no lugar da consulta à OSV para o Python: quando sair da prévia;
- a varredura dos padrões genéricos de segredo no GitHub: a conferir se é grátis num repositório público.

## 12. Decisões (aprovadas em 7/dez, como recomendadas)

1. **A consulta à rede é nossa, e o robô não tem rede.** A consulta grava um arquivo com a data; o robô lê as travas e esse arquivo, e escreve a tabela. *Recomendo.* *Na alternativa, o robô com rede:* ele não rodaria no computador do dev, que não tem internet, e o dev só o testaria contra um servidor falso.
2. **O registro em dados e em texto:** `tools/dependencias/registro.yaml`, na constituição, e o texto em `docs/arquitetura/dependencias-externas.md`. *Recomendo.* *Na alternativa, só o texto:* o robô leria uma tabela em Markdown, que quebra com qualquer coluna nova, e o dev poderia mudar a classe de um componente.
3. **Os avisos do GitHub com a submissão das dependências:** ligar os avisos do Dependabot (sem os PRs automáticos), o CodeQL padrão e o relato privado, e mandar a lista das duas travas por um workflow nosso. *Recomendo.* *Na alternativa, só a consulta à OSV:* os avisos do GitHub ficariam ligados e vazios, sem o e-mail e a página de avisos do GitHub, e o critério do marco ficaria só no papel.
4. **O CodeQL não é check obrigatório no M31;** entra como trava da integração no M35. *Recomendo.* *Na alternativa, obrigatório já:* um falso positivo travaria o PR de um dev antes de sabermos o que ele costuma achar.
5. **As regras `S` do `ruff`:** ligar a família inteira, com o `S101` (os `assert` do `pyright`), o `S311` (o RNG com nome do princípio 4), o `S603` e o `S607` (o `subprocess` sem shell) desligados no projeto todo; nos testes, também as senhas e os endereços falsos. Os 16 pontos do código ficam com um conserto ou com um `noqa` e o motivo na mesma linha. Continuam ligadas as que pegam o perigo de verdade: o `shell=True`, o SQL montado, o `pickle`, o `yaml.load`, o `/tmp`. *Recomendo.* *Na alternativa, o `S603` ligado:* cada `subprocess` novo pediria um `noqa`, e a constituição recusa um `noqa` novo nos PRs do dev, que ficaria sem saída.
6. **A constituição maior, na primeira classe:** a lista do §2, com os manifestos e as travas por nome em qualquer pasta. A segunda classe espera o M35. *Recomendo.* *Na alternativa, as duas classes já:* a alçada do gerente ainda não existe, e "só com alçada" viraria "só com o humano", que é o que a primeira classe já faz.
7. **A janela do M31, antes da criação:** as mãos (A), os avisos do npm, as correções e menores do que roda (B) e as ferramentas (C), cada grupo com a prova da classe dele, todos com 7 dias de publicados. *Recomendo.* *Na alternativa, a janela depois da criação:* a linha de base da versão sairia com as mãos de novembro, e a primeira troca já mudaria a medida.
8. **Os saltos grandes:** o FastAPI 0.165, o gerador dos contratos 0.109 e o TypeScript 7 entram na parte 6, que pode virar o M31b. O `anthropic` 2.x, o Node 26 e o Python 3.15 esperam, com o motivo no registro. *Recomendo.* *Na alternativa, o `anthropic` 2.x agora:* as fitas de teste teriam de ser gravadas de novo, pagas, sem um modelo que peça a 2.x; e o FastAPI esperando passaria o login do M33 numa versão com 50 lançamentos de atraso.
9. **O modelo das decisões do gerente fica para o M35;** o M31 só registra o preço do dia. *Recomendo.* *Na alternativa, a prova agora:* ela mediria o Fable sem as ferramentas da alçada, e teria de ser feita de novo.
10. **A prova da instalação nos níveis 1 a 3,** numa máquina limpa da outra pessoa, com a chave dela no nível 2; o nível 4 fica escrito no README e provado só por nós. *Recomendo.* *Na alternativa, os quatro níveis:* a outra pessoa criaria um GitHub App, um bot e um repositório, e o projeto precisaria de um jeito de criar o mundo dela, que é trabalho da organização (ADR-0094).
11. **O pedido "Para todos" com o texto do §6,** tamanho G, escrito por você como o Camps. *Recomendo.*
12. **O teto do M31 é de US$ 10,** cada etapa paga com o seu ok. *Recomendo.*
13. **O registro na ADR-0102.** *Recomendo.*

## 13. Como ficou (13/dez, o fechamento)

**O M31 está feito, com a prova da instalação pendente.** O "pronto quando" do começo:
- **o `make dependencias`** mostra a tabela com o robô do Kenji (o PR #14) e não troca nada; a consulta de 13/dez leu 56 componentes;
- **os avisos do GitHub estão ligados e triados:** a primeira triagem completa ficou vazia (nenhum aviso aberto na OSV, no Dependabot e no CodeQL), e o grafo do GitHub tem as duas travas;
- **as regras `S` do `ruff`** estão no `make check`, e **a constituição** cobre a lista da decisão 6;
- **a prova da instalação fica pendente,** por decisão do usuário: pede a máquina limpa de outra pessoa. O README em níveis e o `make conferir` estão prontos, e a prova entra quando houver a máquina, sem segurar o M32.

**A criação:** o "Para todos" de 12/dez, em duas rodadas. A primeira subiu na versão de 6/dez, sem os arquivos do M31, com os computadores dos devs presos na imagem velha; os consertos foram no mesmo dia. Na segunda, o Kenji entregou o #14 (o revisor: "pode mesclar"), a Lívia o #15 (devolvido, com falsos positivos nos avisos) e o Tiago ficou preso no pedido 9. O usuário mesclou o #14, e o #15 foi fechado; fechar devolveu o pedido à Lívia, que o refez no #16, também devolvido.

**O leitor das travas** ficou um só, o da submissão (`submissao.py`), que o robô importa. A §6 dizia o contrário, com o mesmo resultado.

**O custo:** uns US$ 6,99 de API, dentro do teto de US$ 10 (a §9): a prova da janela por US$ 0,64, as mãos e as mentes do "Para todos" por US$ 5,75 (o Kenji US$ 2,02, a Lívia US$ 2,88, o Tiago US$ 0,83 e o gerente US$ 0,01) e o revisor nos três PRs por US$ 0,61. O Claude Code: 1.015 minutos em 97 sessões (`make sessoes`).

**O que deu errado no "Para todos"**, todos no `futuro.md`, para o M32: o pedido que atravessa a troca na base velha, o computador que não renascia com a imagem nova (consertado), a etiqueta da imagem sem o hash dos locks, a sessão que falhou e não voltava (consertado), parar o dev no meio da sessão, o gerente que fica assumido depois que a tela fecha, o espaço sem o ambiente Python (o briefing com saída 127) e o pedido irmão que volta ao dev quando o PR dele é fechado.

## Fontes

- O plano macro da v0.5 (§1, §2 e §10) e as ADR-0094 (decisões 11 a 19), 0095, 0096, 0100 e 0101; o diário de 7/dez; os planos do M28 e do M29.
- Os registros, consultados em 7/dez: o PyPI (`/pypi/<nome>/json`), o npm (`registry.npmjs.org`, com os `dist-tags` do Claude Code), as releases do GitHub (o nats-server, o Codex, o uv, o Colima e as actions), o [endoflife.date](https://endoflife.date/) (o Node e o Python) e a [lista pública de modelos da OpenRouter](https://openrouter.ai/api/v1/models).
- [A consulta em lote da OSV](https://google.github.io/osv.dev/post-v1-querybatch/) e [a API, sem limites nem chave](https://google.github.io/osv.dev/api/).
- O GitHub: [os ecossistemas do Dependabot](https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories), com a nota do pnpm 12; [os ecossistemas do grafo de dependências](https://docs.github.com/en/code-security/supply-chain-security/understanding-your-software-supply-chain/dependency-graph-supported-package-ecosystems), sem o uv; [a API de submissão de dependências](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/use-dependency-submission-api); [os avisos do Dependabot](https://docs.github.com/en/code-security/dependabot/dependabot-alerts/configuring-dependabot-alerts); [o CodeQL padrão](https://docs.github.com/en/code-security/code-scanning/enabling-code-scanning/configuring-default-setup-for-code-scanning) e [as linguagens, com o Python 3.14](https://codeql.github.com/docs/codeql-overview/supported-languages-and-frameworks/); [o relato privado](https://docs.github.com/en/code-security/security-advisories/working-with-repository-security-advisories/configuring-private-vulnerability-reporting-for-a-repository).
- O uv: [o `exclude-newer`](https://docs.astral.sh/uv/reference/settings/#exclude-newer), [o `uv audit`](https://docs.astral.sh/uv/reference/cli/), em prévia desde a 0.13.7, e [o changelog](https://github.com/astral-sh/uv/blob/main/CHANGELOG.md).
- O pnpm: [o `minimumReleaseAge`](https://pnpm.io/settings/dependency-resolution#minimumreleaseage) e [o `pnpm audit`](https://pnpm.io/cli/audit).
- O Claude Code: [o canal estável](https://code.claude.com/docs/en/setup), uma versão de cerca de uma semana, que pula as regressões graves.
