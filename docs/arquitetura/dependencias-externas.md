# As dependências externas

*O registro do que o Campsverso usa sem ter escrito: as bibliotecas, os programas, os modelos e os serviços. Nasceu no M31 (ADR-0102), a partir da política das trocas controladas (ADR-0094, decisões 11 a 19).*

## Onde está cada coisa

- **Os dados:** `tools/dependencias/registro.yaml`. Cada componente com a classe, o papel, onde a versão está fixada, de onde a consulta lê o publicado e, quando há, por que a versão nova espera. Um teste confere que toda dependência pedida por um `pyproject.toml`, por um `package.json`, pela receita do computador e pelos workflows está ali.
- **O que está fixado:** as travas (`uv.lock` e `pnpm-lock.yaml`), os manifestos, o `Makefile`, a receita do computador do dev (`tools/computador/receita.yaml` e `downloads.yaml`) e os workflows (as actions pelo hash do commit).
- **O que foi publicado e os avisos:** `make dependencias`. A consulta (`tools/dependencias/consulta.py`) pergunta ao PyPI, ao npm, às releases do GitHub, ao `endoflife.date` e à base de avisos OSV, e grava `data/dependencias/AAAA-MM-DD.json`; o robô `dependencias` lê esse arquivo e as travas e escreve a tabela. Nenhum dos dois troca nada.
- **Este texto:** as classes, as provas, as regras de troca e a triagem dos avisos.

O registro, a consulta e os manifestos são da constituição (ADR-0102, decisão 6): o dev do escritório não os muda.

### Como ler a tabela

Uma linha por componente e por versão travada (um pacote travado em duas versões, como o `ajv` 6 e 8, tem duas linhas), em ordem de classe e de nome:
- **classe:** a do registro, ou a herdada de quem puxa a dependência indireta;
- **fixado, publicado e canal estável:** a versão travada, a última publicada e, quando o fornecedor tem um canal estável, a dele (o Claude Code);
- **salto:** de quanto é a troca até a versão do canal estável, ou a última publicada: `igual`, `correção`, `menor` ou `maior`;
- **7 dias:** se a versão nova (a do canal estável, ou a última) já tem 7 dias na data da consulta, que vem gravada no arquivo, no lugar do relógio;
- **puxado por:** quem pede a dependência na trava;
- **avisos:** os da OSV para essa versão, com a severidade.

Um `—` em publicado quer dizer que a consulta não sabe ler o publicado dele (o `agy`, a imagem do Debian, os modelos e os serviços). `make dependencias ESTRITO=1` sai com 1 se houver um aviso alto ou crítico fora da triagem.

## As classes

| Classe | O que é | Exemplos | A prova da troca |
|---|---|---|---|
| **A** | roda com um modelo, dentro do cercado | o SDK do Claude com o CLI, o Codex, o Antigravity CLI | o `make check`, o `make ensaio-maos COMPUTADOR=1` (grátis), a imagem do computador de novo, a prova de conformidade paga (com o ok) e a troca do escritório vivo pelo supervisor, que volta se falhar |
| **B** | roda no mundo | o `anthropic`, o nats-server, o FastAPI, o Pydantic, o Phaser, o Node, o Python | o `make check` completo, o `make ui-e2e` e as fitas; a imagem de novo, se a receita mudar |
| **C** | só no desenvolvimento | o ruff, o pyright, o pytest, o eslint, o vitest, o gerador dos contratos, o uv, o pnpm, as actions | o `make check` |
| **D** | sem número de versão | os modelos, as APIs dos laboratórios, a OpenRouter, o GitHub, o Telegram | a data de aposentadoria no registro; a fita e a prova de conformidade |

**As dependências indiretas** herdam a classe de quem as puxa. O `cross-spawn` vem do `eslint`, então é C.

## As regras da troca

- **Nunca de passagem.** Uma troca é um trabalho próprio, num commit próprio, com a prova da classe dela. Nunca dentro de outra tarefa, e nunca com um `uv lock --upgrade` sem dizer o pacote.
- **A idade mínima de 7 dias.** O uv e o pnpm já a aplicam sozinhos (`exclude-newer = "7 days"` e `minimumReleaseAge: 10080`). Nos programas da receita, a regra é conferida à mão, e a tabela do `make dependencias` diz se a versão nova já tem 7 dias. **As mãos não esperam** (a emenda de 21/dez, ADR-0094, decisão 32): o Claude Code, o Codex e o Antigravity trocam pela aprovação do usuário, com a versão estável mais nova e a prova da classe A inteira; no uv, a exceção vai só para o pacote aprovado (`exclude-newer-package`).
- **A janela mensal,** para a versão que durar mais de um mês, nunca no meio do trabalho de outro marco. Uma correção de segurança que nos atinge entra fora da janela.
- **O canal estável do fornecedor, quando existir.** No Claude Code, o SDK escolhido é o maior cujo CLI não passa do canal `stable` do npm, que fica cerca de uma semana atrás do último e pula as versões com regressão grave. O usuário pode pedir uma versão acima dele, como o CLI 2.1.354 de 21/dez, o primeiro com o Opus 5.6 e o Sonnet 5.6.
- **Cada execução grava as versões que usou** (o SDK, o CLI, o Codex e o modelo), para o diagnóstico.
- **Uma dependência nova** entra no registro no mesmo commit que a traz, com a classe e o papel.

## O que espera, e por quê

O campo `espera` do registro guarda o motivo. Em 7/dez/2026, revisto na janela de 12/dez:

| Componente | Fixado | Publicado | Por que espera |
|---|---|---|---|
| `anthropic` | 1.15.0 | 2.18.0 | o 2.x muda a versão da API que o SDK fala, e as fitas de teste teriam de ser gravadas de novo, pagas; espera um modelo que o peça |
| o Node | 24 | 26 (LTS desde out/2026) | o 24 tem suporte até abr/2028 |
| o Python | 3.14 | 3.15 (out/2026) | a 3.14 tem suporte até out/2030 |
| o TypeScript 7 | 6.0.3 | 7.0.2 | o `typescript-eslint` 8.74 pede o `typescript` abaixo do 6.1 e só aceita o 7 como a prévia nativa 7.1; entra quando ele aceitar o 7 estável. O FastAPI 0.165 e o gerador dos contratos 0.108 entraram em 12/dez |
| `types-pyyaml` | 6.0.12.20260906 | 6.0.12.20261122 | o stub novo deixa o `safe_dump` com um tipo desconhecido, e o `pyright` estrito recusa dez chamadas |

**Na janela de 12/dez também esperaram, só pela idade:** o Phaser 4.3 (10/dez), as fontes `@fontsource` 5.3.1 (6/dez) e o Antigravity CLI 1.5.30 (12/dez; o manifesto do Google só serve a última). O `cryptography` 51, por baixo do App do publicador, é um salto maior: fica para a próxima janela.

## Os avisos de segurança

Três fontes, sem modelo:
- **a consulta à OSV,** no `make dependencias`, para cada versão travada das duas travas;
- **os avisos do Dependabot,** no GitHub, sem os PRs automáticos. O GitHub não lê sozinho o `uv.lock` nem o `pnpm-lock.yaml` do pnpm 12, que tem dois documentos; por isso um workflow nosso manda a lista das duas travas pela API de submissão de dependências;
- **o CodeQL,** o analisador de código do GitHub, no modo padrão (Python, TypeScript e as Actions).

**A triagem:** cada aviso aberto é consertado, numa troca com a prova da classe, ou aceito, com o motivo e a data de rever, na tabela abaixo.

Nenhum aviso aceito em 12/dez/2026. Os nove de 7/dez, todos do desenvolvimento (C), foram consertados na janela de 12/dez:

| Aviso | Componente | Como saiu |
|---|---|---|
| GHSA-ghv9-86vm-4v8m, GHSA-m6qr-m48x-3xhh e GHSA-w3gc-668g-rf8f (um crítico e dois altos, falhas do Windows) | `cross-spawn` 7.0.6, sob o `eslint` | a 7.1.2 |
| GHSA-333x-w4r6-6crp, GHSA-w74x-v6f9-j3xg, GHSA-wjr9-j795-jxcr e GHSA-xhq7-xmqj-769h (dois moderados e dois baixos) | `fast-uri` 3.1.8, sob o `ajv` | a 3.1.9 |
| GHSA-g3hv-75wg-m249 e GHSA-c859-jr93-m5j4 (dois moderados) | `minimatch` 10.2.6, sob o `eslint` | o `eslint` 10.16 pede a série 11 (a 11.0.10); a 3.1.5 que fica, por outro caminho, é de antes das falhas |

Os dois primeiros achados do CodeQL (12/dez), no gateway e no protótipo do escritório, foram consertados no código.

**A primeira triagem completa, em 13/dez/2026,** já com o robô (o PR #14): nenhum aviso aberto nas três fontes. A OSV não achou nenhum nos 56 componentes consultados nem nos pacotes das duas travas; os nove avisos do Dependabot estão todos consertados; o CodeQL não tem alerta aberto. O grafo de dependências do GitHub, alimentado pela submissão, tem 400 pacotes do npm, 139 do PyPI e as actions.

**O aviso aceito em 27/dez/2026** (ADR-0119), a rever até 31/jan/2027:

| Aviso | Componente | Por que espera |
|---|---|---|
| GHSA-rfgr-cjwv-66j6 (moderado: uma faixa de versões maliciosa pode travar a leitura) | `semver` 7.8.5, só do desenvolvimento | não roda no escritório; a 7.8.6 conserta, e entra na janela que abre a v0.6 |

O Python não tinha nenhum aviso em 7/dez/2026.

## Os modelos e os serviços (classe D)

As datas de aposentadoria ficam no campo `aposenta` do registro, lidas na página de cada laboratório. Em 7/dez/2026: o Opus 5.5, o Sonnet 5.5, o Haiku 5.5 e o Fable 5.2 não se aposentam antes de set a nov/2027; o GPT-6.2 Astra e o Gemini 4 Neon não têm data anunciada. Em 21/dez/2026, a equipagem (o M38, ADR-0110) pôs no catálogo o GPT-6.3 Astra, o GPT-6.2 Sol, o Gemini Helium e o DeepSeek V4.1 Flash (`deepseek-flash`, pela API da DeepSeek, com o preço pela metade fora do pico); nenhum tem data de aposentadoria anunciada. No mesmo dia entraram o Opus 5.6 e o Sonnet 5.6, lançados nele, com os preços do 5.5 e a aposentadoria não antes de 21/dez/2027. Os preços ficam em `config/env/local.yaml` e se conferem na lista pública da OpenRouter antes de cada etapa paga.

## A revisão antes de cada versão

Antes da v0.6 e das seguintes, o `make dependencias` roda, a tabela é lida com este texto, e decide-se o que entra numa janela no começo da versão (ADR-0094, decisão 11). A da v0.5 é o M31.
