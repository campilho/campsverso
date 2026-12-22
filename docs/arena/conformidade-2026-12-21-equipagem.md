# A prova de conformidade da equipagem (21/dez/2026)

**O que é:** a mesma prova de 12/dez (`conformidade-2026-12-12-janela.md`): dois pedidos curtos num repositório de exemplo. Desta vez, com os modelos novos do M38 (ADR-0110), antes de o mundo 06 subir no escritório vivo: a Mei, com o DeepSeek V4.1 Flash pela API da DeepSeek, na mente e no Claude Code, e o Rafael, com o GPT-6.3 Astra na mente e no Codex, e o GPT-6.2 Sol no Codex. As mãos de fora rodaram no computador do dev, na imagem `campsverso-computador:574528f88922`, com as versões de 12/dez: o CLI do Claude Code 2.1.332 e o Codex 0.174.0. O usuário criou a chave da DeepSeek e deu o ok em 21/dez, com o teto de US$ 3.

**As ferramentas:**
- `make conformidade MAOS=claude_code MODELOS=deepseek-flash COMPUTADOR=1`;
- `make conformidade MAOS=codex MODELOS=gpt-6.2-sol,gpt-6.3-astra COMPUTADOR=1`;
- `make conformidade MODELOS=deepseek-flash,openai/gpt-6.3-astra`, com o nosso harness, como a mente.

## O resultado

| Mãos | Modelo | Onde | Passou | Respostas | Sem ação | Recusas | Formato | Escrever | Consertar | Custo | Tempo |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|
| Claude Code (CLI 2.1.332) | DeepSeek V4.1 Flash, pela API dela | computador | sim | 11 | 0 | 0 | 0 | sim | sim | US$ 0,003 | 10 s |
| Codex 0.174.0 | GPT-6.2 Sol | computador | sim | 15 | 0 | 0 | 0 | sim | sim | US$ 0,099 | 29 s |
| Codex 0.174.0 | GPT-6.3 Astra | computador | sim | 9 | 0 | 0 | 0 | sim | sim | US$ 0,237 | 22 s |
| o nosso harness | DeepSeek V4.1 Flash, pela API dela | no Mac | sim | 12 | 0 | 0 | 0 | sim | sim | US$ 0,003 | 10 s |
| o nosso harness | GPT-6.3 Astra, pela OpenRouter | no Mac | sim | 17 | 0 | 0 | 0 | sim | sim | US$ 0,098 | 32 s |

O total foi de US$ 0,44. A prova rodou às 21h de São Paulo, fora do horário de pico da DeepSeek, e por isso o custo dela já veio pela metade.

**O que se vê:**
- **A DeepSeek pelo Claude Code funciona**, pela rota no formato da Anthropic. O OpenCode, a reserva do plano, não foi preciso.
- **A prova não sabia da rota direta:** com o Claude Code, as chamadas da DeepSeek iriam à Anthropic, e o nosso harness fazia o mesmo. A prova passou a usar a rota do escritório (`direct_upstreams` e o `direct` do ambiente), antes das corridas.
- **O Claude Code estima o custo como se fosse a Anthropic:** cerca de US$ 0,05 por pedido, contra US$ 0,001 medidos pela nossa tabela. O aviso `hands.cost_mismatch` aparece, e o custo que vale é o nosso.
- **O Codex 0.174 não conhece o GPT-6.3 Astra:** ele avisa que não tem os dados do modelo e usa os padrões. Os dois pedidos passaram assim mesmo. Um Codex mais novo, que conheça o modelo, entra numa troca de classe A, na janela das versões (ADR-0094). Não é desta noite.
- **A Lívia não muda no mundo 06:** a ficha dela continua com o Gemini 4 Neon, já provado em 12/dez. O Helium só entra se a prova dos perfis o escolher, e então vem a conformidade dele.

## A segunda rodada: as mãos novas e os modelos 5.6 (21/dez, mais tarde)

Depois da emenda de 21/dez da ADR-0094 (as mãos sem a espera de 7 dias), entraram o Codex 0.179.0 e o `claude-agent-sdk` 0.2.201, com o CLI 2.1.354, numa imagem nova do computador (`campsverso-computador:5ad5355b3576`). No mesmo dia saíram o Opus 5.6 e o Sonnet 5.6, que entraram no catálogo com os preços do 5.5. O usuário deu o ok com o teto de US$ 2, e a prova rodou com `IMAGEM=` sem mexer na `:atual` do escritório vivo.

| Mãos | Modelo | Onde | Passou | Respostas | Sem ação | Recusas | Formato | Escrever | Consertar | Custo | Tempo |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|
| Codex 0.179.0 | GPT-6.2 Sol | computador | sim | 18 | 0 | 0 | 0 | sim | sim | US$ 0,118 | 38 s |
| Codex 0.179.0 | GPT-6.3 Astra | computador | sim | 11 | 0 | 0 | 0 | sim | sim | US$ 0,261 | 23 s |
| Claude Code (CLI 2.1.354) | Opus 5.6 | computador | sim | 6 | 0 | 0 | 0 | sim | sim | US$ 0,037 | 11 s |
| Claude Code (CLI 2.1.354) | DeepSeek V4.1 Flash | computador | sim | 7 | 0 | 0 | 0 | sim | sim | US$ 0,003 | 12 s |
| o nosso harness | Opus 5.6 | no Mac | sim | 17 | 0 | 0 | 0 | sim | sim | US$ 0,079 | 27 s |
| o nosso harness | Sonnet 5.6 | no Mac | sim | 14 | 0 | 0 | 0 | sim | sim | US$ 0,035 | 16 s |

O total foi de US$ 0,53; a noite inteira, com a primeira rodada, US$ 0,97.

**O que se vê:**
- **O Codex 0.179 conhece o Astra 6.3:** o aviso dos dados do modelo sumiu.
- **O Opus 5.6 no Claude Code** fez os dois pedidos em 6 respostas, como o Opus 5.5 em 12/dez.
- **A nossa mente com os modelos 5.6 funciona:** a janela da conversa só acrescenta turnos e recomeça do zero, e a conferência nova do histórico (os blocos de raciocínio presos à conversa) não recusou nada.
- **Os modelos 5.6 entram só no catálogo.** As fichas seguem com o 5.5 até a prova dos perfis, que decide.

