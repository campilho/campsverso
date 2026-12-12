# A prova de conformidade da janela do M31 (12/dez/2026)

**O que é:** a mesma prova de 29/nov (`conformidade-2026-11-29-computador.md`), com os dois pedidos curtos num repositório de exemplo e as mãos de fora dentro do computador do dev. Agora roda nas versões da janela do M31 (ADR-0102): o `claude-agent-sdk` 0.2.189 com o CLI 2.1.332, o Codex 0.174.0, o `agy` 1.5.14 de sempre e a imagem nova (o Node 24.23, o Python 3.14.10, o uv 0.13.13, o pnpm 12.27 e o nats-server 2.14.10). O usuário deu o ok em 12/dez, com o teto de US$ 10.

**As ferramentas:** `make conformidade MAOS=<mãos> COMPUTADOR=1`, depois do `make computador-imagem` e do `make ensaio-maos`, no Mac e com `COMPUTADOR=1`, os dois grátis e verdes.

## O resultado

| Mãos | Modelo | Onde | Passou | Respostas | Sem ação | Recusas | Formato | Escrever | Consertar | Custo | Tempo |
|---|---|---|---|---:|---:|---:|---:|---|---|---:|---:|
| Claude Code (CLI 2.1.332) | Opus 5.5 | computador | sim | 6 | 0 | 0 | 0 | sim | sim | US$ 0,038 | 15 s |
| Codex 0.174.0 | GPT-6.2 Astra | computador | sim | 18 | 0 | 0 | 0 | sim | sim | US$ 0,409 | 40 s |
| Antigravity 1.5.14 | Gemini 4 Neon, pela chave do Google | computador | sim | 10 | 0 | 0 | 0 | sim | sim | US$ 0,188 | 72 s |

O total foi de US$ 0,635. A primeira rodada parou antes de chamar o modelo, sem custo: o computador monta o projeto a partir do último commit, e a trava do SDK novo ainda não estava nele. A prova de uma troca das mãos roda depois do commit dela.

**O que se vê:**
- **Os números batem com os de 29/nov:** o Claude Code fez 7 respostas e custou US$ 0,040; o Codex, 16 e US$ 0,379; o Antigravity, 11 e US$ 0,190.
- **O Codex 0.174 oferece ao modelo as ferramentas de subagentes** (`spawn_agent`, `wait_agent`, `send_message` e outras; o ensaio as lista). Nos dois pedidos, o modelo não as usou. Se usar, os subagentes rodam no mesmo processo, e as chamadas passam pela porta das mãos e pela alfândega, como as outras.
- **O Antigravity não mudou:** o manifesto do Google só serve a versão mais nova, a 1.5.30, publicada hoje e ainda sem os 7 dias.
