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
