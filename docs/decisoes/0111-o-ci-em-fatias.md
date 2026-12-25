# ADR-0111 — O CI em fatias e a árvore já testada

**Status:** aceita · **Data:** 2026-12-25 · **Marco:** M39 (o ensaio)
**Complementa:** ADR-0035 (o CI a cada push e pull request) e ADR-0091 (os testes em paralelo)

## Contexto

No ensaio da tela da ficha (24 e 25/dez), a maior parte do tempo do projeto foi esperar o CI. Cada PR de dev levou de 12 a 20 minutos, e o push no `main` testou de novo a árvore que o PR final tinha acabado de testar. O usuário pediu em 25/dez para otimizar enquanto estava disponível ("na maioria do tempo eu fiquei aqui esperando o CI mesmo").

A medição no CI do PR #25 (máquina de 4 núcleos):

| Parte | Tempo |
|---|---|
| `ruff`, `eslint`, `pyright`, `tsc`, arquitetura, contratos, `vitest` | 1 min |
| **o pytest (`-n auto`)** | **18 min 41 s**, para 2.233 testes |
| o navegador do Playwright | 15 s (o cache não ajudaria) |
| o `make ui-e2e`, os seis grupos numa máquina | 9 min |

## Decisão

1. **O pytest roda em quatro fatias, em quatro máquinas ao mesmo tempo.** Cada teste vai para uma fatia só, pelo CRC32 do id dele (o plugin `campsverso_testkit.fatia`, ligado só no CI por `PYTEST_FATIA=N/4`). Sem dependência nova; na máquina local, nada muda.
2. **O `make check` sem o pytest** (o lint, os tipos, a arquitetura, os contratos e o `vitest`) vira um job à parte. O Makefile ganha o `test-py` e o `test-ts`, e o `test` chama os dois.
3. **A tela roda um grupo por máquina** (`fazenda`, `morada`, `arena`, `escritorio`, `projeto` e `pessoas`), com o `CAMPSVERSO_E2E_SO` que a homologação já usava.
4. **Os nomes que a regra do `main` exige continuam:** "make check" e "make ui-e2e" são os jobs que juntam as fatias, verdes só com todas verdes. A proteção do `main` no GitHub não muda.
5. **O push no `main` não testa de novo uma árvore que passou inteira num PR deste repositório.** O PR que passa deixa o artefato `arvore-<hash da árvore>` do commit testado (o `refs/pull/N/merge`); o push que acha essa marca pula as fatias, e os dois jobs que juntam ficam verdes. Os check-runs pulados contam como verdes para o supervisor e para o publicador (`codehost_github._ci`).
   - A mesma árvore traz o mesmo workflow, então pular não testa menos do que o PR testou.
   - Marca de PR de fork não vale.
   - Sem resposta do GitHub, testa tudo: a dúvida nunca pula.

## Consequências

- O PR de um dev deve sair em uns 7 minutos, em vez de 14 a 20.
- A mesclagem de um PR que não ficou atrás do `main` troca o escritório vivo em uns 2 minutos, em vez de 20.
- Cada rodada usa umas doze máquinas em vez de três. Num repositório público, os minutos do GitHub não custam, mas duas rodadas ao mesmo tempo podem esperar na fila.
- Um push nosso direto no `main` só pula se a mesma árvore passou antes num PR; senão, testa tudo, como hoje.
- A fatia por CRC32 não equilibra pelo tempo: se uma fatia ficar muito mais lenta, uma tabela de durações entra depois.
