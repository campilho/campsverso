# As dependências externas

*O registro do que o Campsverso usa sem ter escrito: as bibliotecas, os programas, os modelos e os serviços. Nasceu no M31 (ADR-0102), a partir da política das trocas controladas (ADR-0094, decisões 11 a 19).*

## Onde está cada coisa

- **Os dados:** `tools/dependencias/registro.yaml`. Cada componente com a classe, o papel, onde a versão está fixada, de onde a consulta lê o publicado e, quando há, por que a versão nova espera. Um teste confere que toda dependência pedida por um `pyproject.toml`, por um `package.json`, pela receita do computador e pelos workflows está ali.
- **O que está fixado:** as travas (`uv.lock` e `pnpm-lock.yaml`), os manifestos, o `Makefile`, a receita do computador do dev (`tools/computador/receita.yaml` e `downloads.yaml`) e os workflows (as actions pelo hash do commit).
- **O que foi publicado e os avisos:** `make dependencias`. A consulta (`tools/dependencias/consulta.py`) pergunta ao PyPI, ao npm, às releases do GitHub, ao `endoflife.date` e à base de avisos OSV, e grava `data/dependencias/AAAA-MM-DD.json`; o robô `dependencias` lê esse arquivo e as travas e escreve a tabela. Nenhum dos dois troca nada.
- **Este texto:** as classes, as provas, as regras de troca e a triagem dos avisos.

O registro, a consulta e os manifestos são da constituição (ADR-0102, decisão 6): o dev do escritório não os muda.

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
- **A idade mínima de 7 dias.** O uv e o pnpm já a aplicam sozinhos (`exclude-newer = "7 days"` e `minimumReleaseAge: 10080`). Nos programas da receita, a regra é conferida à mão, e a tabela do `make dependencias` diz se a versão nova já tem 7 dias.
- **A janela mensal,** para a versão que durar mais de um mês, nunca no meio do trabalho de outro marco. Uma correção de segurança que nos atinge entra fora da janela.
- **O canal estável do fornecedor, quando existir.** No Claude Code, o SDK escolhido é o maior cujo CLI não passa do canal `stable` do npm, que fica cerca de uma semana atrás do último e pula as versões com regressão grave.
- **Cada execução grava as versões que usou** (o SDK, o CLI, o Codex e o modelo), para o diagnóstico.
- **Uma dependência nova** entra no registro no mesmo commit que a traz, com a classe e o papel.

## O que espera, e por quê

O campo `espera` do registro guarda o motivo. Em 7/dez/2026:

| Componente | Fixado | Publicado | Por que espera |
|---|---|---|---|
| `anthropic` | 1.15.0 | 2.18.0 | o 2.x muda a versão da API que o SDK fala, e as fitas de teste teriam de ser gravadas de novo, pagas; espera um modelo que o peça |
| o Node | 24 | 26 (LTS desde out/2026) | o 24 tem suporte até abr/2028 |
| o Python | 3.14 | 3.15 (out/2026) | a 3.14 tem suporte até out/2030 |
| o FastAPI, o gerador dos contratos e o TypeScript 7 | 0.143, 0.83 e 6.0 | 0.165, 0.109 e 7.0 | entram na última parte do M31, cada um com a prova dele |

## Os avisos de segurança

Três fontes, sem modelo:
- **a consulta à OSV,** no `make dependencias`, para cada versão travada das duas travas;
- **os avisos do Dependabot,** no GitHub, sem os PRs automáticos. O GitHub não lê sozinho o `uv.lock` nem o `pnpm-lock.yaml` do pnpm 12, que tem dois documentos; por isso um workflow nosso manda a lista das duas travas pela API de submissão de dependências;
- **o CodeQL,** o analisador de código do GitHub, no modo padrão (Python, TypeScript e as Actions).

**A triagem:** cada aviso aberto é consertado, numa troca com a prova da classe, ou aceito, com o motivo e a data de rever, na tabela abaixo.

| Aviso | Componente | Classe | Decisão | Rever em |
|---|---|---|---|---|
| GHSA-ghv9-86vm-4v8m, GHSA-m6qr-m48x-3xhh e GHSA-w3gc-668g-rf8f (um crítico e dois altos, de 1 a 4/dez/2026) | `cross-spawn` 7.0.6, sob o `eslint` | C | não nos atinge: são falhas do Windows, e o projeto roda no Mac e no Linux. A correção (7.1.1, de 4/dez) entra na janela do M31, depois dos 7 dias | 11/dez/2026 |
| GHSA-333x-w4r6-6crp, GHSA-w74x-v6f9-j3xg, GHSA-wjr9-j795-jxcr e GHSA-xhq7-xmqj-769h (dois moderados e dois baixos) | `fast-uri` 3.1.8, sob o `ajv` | C | o `ajv` valida os nossos próprios schemas, sem URL de fora. A correção (3.1.9) entra na janela do M31 | a janela do M31 |
| GHSA-g3hv-75wg-m249 e GHSA-c859-jr93-m5j4 (dois moderados) | `minimatch` 10.2.6, sob o `eslint` e o `typescript-eslint` | C | só lê os padrões dos nossos arquivos de configuração. O conserto só existe na série 11: entra quando o `eslint` a pedir, ou por um `override` na janela | a janela do M31 |

O Python não tinha nenhum aviso em 7/dez/2026.

## Os modelos e os serviços (classe D)

As datas de aposentadoria ficam no campo `aposenta` do registro, lidas na página de cada laboratório. Em 7/dez/2026: o Opus 5.5, o Sonnet 5.5, o Haiku 5.5 e o Fable 5.2 não se aposentam antes de set a nov/2027; o GPT-6.2 Astra e o Gemini 4 Neon não têm data anunciada. Os preços ficam em `config/env/local.yaml` e se conferem na lista pública da OpenRouter antes de cada etapa paga.

## A revisão antes de cada versão

Antes da v0.6 e das seguintes, o `make dependencias` roda, a tabela é lida com este texto, e decide-se o que entra numa janela no começo da versão (ADR-0094, decisão 11). A da v0.5 é o M31.
