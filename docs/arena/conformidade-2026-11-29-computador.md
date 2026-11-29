# A prova de conformidade no computador do dev (29/nov/2026)

**O que é:** a mesma prova de 16/nov (`conformidade-2026-11-16.md`), os dois pedidos curtos num repositório de exemplo, agora com as mãos de fora dentro do computador do dev (ADR-0096): um contêiner da imagem da receita, sem internet, com a porteira como única saída para a porta das mãos no Mac. São as provas pagas do M28, com o ok do usuário em 29/nov, e a primeira do Antigravity e da mente da Lívia.

**As ferramentas:**
- `make conformidade MAOS=<mãos> COMPUTADOR=1` para as mãos de fora;
- `make conformidade MODELOS=google/gemini-4-neon` para a mente da Lívia, pelo nosso harness, no Mac, como a do Kenji.

**O caminho no computador:**
- **Um computador só da prova** (`campsverso-conformidade`, a porta das mãos na 47818), com a oficina esvaziada no começo de cada rodada.
- **O repositório de exemplo** entra por um pacote do git, e cada pedido é uma worktree lá dentro.
- **O Python dos espaços:** uma worktree do próprio Campsverso, aberta uma vez com o `uv sync --offline --frozen`, como na oficina do escritório. O `.venv` de cada espaço aponta para o ambiente dela, que tem o pytest, e fica fora do patch.
- **O harness é o da imagem:** o Claude Code, o Codex 0.171.0 e o `agy` 1.5.14.
- **A conferência por fora:** os testes e o teste escondido rodam lá dentro.

A contagem, os limites e o teto de US$ 1,50 são os de sempre.

## O resultado

| Mãos | Modelo | Onde | Passou | Respostas | Sem ação | Recusas | Formato | Escrever | Consertar | Custo | Tempo |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|
| o nosso harness (a mente da Lívia) | Gemini 4 Neon, pela OpenRouter | Mac | sim | 12 | 0 | 0 | 0 | sim | sim | US$ 0,106 | 55 s |
| Claude Code | Opus 5.5 | computador | sim | 7 | 0 | 0 | 0 | sim | sim | US$ 0,040 | 18 s |
| Codex | GPT-6.2 Astra | computador | sim | 16 | 0 | 0 | 0 | sim | sim | US$ 0,379 | 50 s |
| Antigravity | Gemini 4 Neon, pela chave do Google | computador | sim | 11 | 0 | 0 | 0 | sim | sim | US$ 0,190 | 108 s |

**O que se vê:**
- **O Gemini com ferramentas:** no M21, ele desistiu numa chamada com ferramentas. Aqui, pelo nosso harness, fez os dois pedidos sem nenhuma resposta sem ação. A mente da Lívia pode ser o Gemini 4 Neon (ADR-0096, decisão 11).
- **No computador, o Claude Code e o Codex** passaram como no Mac (US$ 0,043 e US$ 0,337 em 28/nov). O harness, os testes e o patch agora rodam no contêiner.
- **O Antigravity no Linux ARM:**
  - subiu e trabalhou sem a falha por memória dos kernels de 39 bits;
  - leu o repositório inteiro antes de escrever, com 31 passos contra 9 do Claude Code;
  - foi o mais lento dos três.

## O que deu errado no caminho

- **Uma rodada do Claude Code não valeu** (US$ 0,062).
  - **A casa do computador é um volume que fica** (a memória do dev). A segunda rodada reabriu os espaços da primeira, que tinha falhado antes de começar, com os arquivos que o harness já tinha escrito, e a pasta `.venv` da tentativa anterior desviou o link do ambiente.
  - **Desde então,** a prova esvazia a oficina dela no começo, e o link apaga o que houver no lugar.
- **Uma rodada do Antigravity não valeu** (US$ 0,190).
  - **O que aconteceu:** os dois pedidos saíram certos, mas a prova contou 20 erros de formato, um por chamada.
  - **A causa:** o Gemini agrupa as funções em `functionDeclarations`, com os tipos em maiúsculas, e o medidor da prova lia só o formato da Anthropic e da OpenAI. Cada `run_command` e `read_file` contava como uma ferramenta que não existe.
  - **O conserto:** o medidor lê as três línguas (`offered`), com teste. A rodada seguinte contou 0.
- **O ensaio grátis do `agy` veio antes da prova paga** (`make ensaio-maos SO=antigravity COMPUTADOR=1`), com um Gemini falso que pede um comando pelo `run_command`. O `agy` subiu, rodou o comando e escreveu o arquivo, e a alfândega não recusou nada.
  - **Os robôs:** o `agy` não tem a rota dos robôs, que o Codex tem pelo `/mcp`. Ele pode rodar os scripts de `tools/robos` pelo terminal, lá dentro, mas essa chamada não aparece na bancada. A rota fica para depois (o `futuro.md`).
  - **A pesquisa:** ele oferece ao modelo uma ferramenta `search_web`, que no computador sem internet não alcança nada.

**O custo das provas de 29/nov:** US$ 0,97 com as duas rodadas que não valeram, dentro do teto de US$ 30 do M28.
