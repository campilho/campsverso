# ADR-0102 — A base: as dependências, a segurança que não usa modelo e a instalação pelo README (decisões do plano do M31)

**Status:** aceita · **Data:** 2026-12-07 · **Marco:** M31
**Complementa:** `docs/planos/m31-a-base.md`; ADR-0094 (as trocas controladas, decisões 11 a 19); ADR-0096 (o computador do dev); ADR-0100 (a conferência das dependências ao subir); ADR-0101 (o plano macro da v0.5)

## Contexto

O M31 é o primeiro marco da v0.5 (ADR-0101): as dependências e o registro delas, o robô `make dependencias`, a segurança que não usa modelo, a instalação pelo README e a janela de modelos e harnesses.

O levantamento de 7/dez, à noite, no código do `32d59ca` e nos registros públicos, achou quatro coisas que pesam nas decisões:
- **41 dos 79 pacotes de fora do Python têm versão mais nova,** com três saltos grandes (o `anthropic` 2.x, o FastAPI 0.165 e o gerador dos contratos 0.109); no TypeScript, a versão 7. As três mãos estão de uma a três versões atrás.
- **Os avisos do Dependabot não leriam as nossas travas:** o GitHub não lê o `pnpm-lock.yaml` em dois documentos, o formato do pnpm 12 com a versão fixada, e o uv não aparece entre os ecossistemas do grafo de dependências.
- **O robô roda no computador do dev, que não tem internet** (ADR-0096, decisão 8). Um robô que consultasse o PyPI não rodaria na oficina.
- **Com o `S603` do `ruff` ligado,** cada `subprocess` novo pediria um `noqa`, e a constituição recusa um `noqa` novo nos PRs do dev.

O usuário aprovou o plano na mesma noite, com as 13 decisões como recomendadas, e autorizou seguir sem supervisão até a manhã seguinte, com até US$ 10 de gasto.

## Decisão

1. **A consulta à rede é nossa, e o robô não tem rede.** A consulta (`tools/dependencias/consulta.py`) pergunta ao PyPI, ao npm, às releases do GitHub, ao `endoflife.date` e à OSV, e grava um arquivo com a data. O robô (`tools/robos/dependencias.py`, a criação do escritório) lê as travas e esse arquivo e escreve a tabela. O `make dependencias` roda os dois e não troca nada.
2. **O registro em dados e em texto:** `tools/dependencias/registro.yaml`, guardado pela constituição, e `docs/arquitetura/dependencias-externas.md`. As dependências indiretas herdam a classe de quem as puxa.
3. **Os avisos do GitHub com a submissão das dependências:** os avisos do Dependabot ligados, sem os PRs automáticos e sem `dependabot.yml`; o CodeQL no modo padrão; o relato privado, com o `SECURITY.md`; e um workflow nosso que manda a lista das duas travas à API de submissão do GitHub.
4. **O CodeQL não é check obrigatório no M31.** Entra como trava da integração no M35.
5. **As regras `S` do `ruff`,** com o `S101`, o `S311`, o `S603` e o `S607` desligados no projeto todo, e nos testes também as senhas, os endereços e os arquivos temporários falsos. Os pontos do código ficam com um conserto ou com um `noqa` e o motivo.
6. **A constituição maior, na primeira classe:** o supervisor, a central do telefone, o gateway, a porta das mãos (`hands_gate`, `hands_customs`, `hands_fence`, `hands_outside`), o computador do dev (`computer_*` e `tools/computador/`), a linha do telefone (`phone_*`), `tools/dependencias/` e, por nome em qualquer pasta, os manifestos e as travas (`pyproject.toml`, `uv.lock`, `package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `.python-version`). A segunda classe espera o M35.
7. **A janela do M31 vem antes da criação:** as mãos (A), os avisos do npm, as correções e menores do que roda (B) e as ferramentas (C), cada grupo com a prova da classe dele e com 7 dias de publicado.
8. **Os saltos grandes:** o FastAPI 0.165, o gerador dos contratos 0.109 e o TypeScript 7 entram na última parte, que pode virar o M31b. O `anthropic` 2.x, o Node 26 e o Python 3.15 esperam, com o motivo no registro.
9. **O modelo das decisões do gerente fica para o M35;** o M31 só registra o preço do dia.
10. **A prova da instalação nos níveis 1 a 3,** numa máquina limpa de outra pessoa, com a chave dela no nível 2. O nível 4 fica escrito no README e provado só por nós.
11. **O pedido "Para todos" com o texto do §6 do plano,** tamanho G, escrito pelo usuário como o Camps.
12. **O teto do M31 é de US$ 10,** cada etapa paga com o ok do usuário.
13. **O registro nesta ADR.**

## Consequências

- **Nenhum contrato muda.** O formato da consulta é um arquivo de ferramenta, descrito em `tests/fixtures/dependencias/LEIA.md`, e não um evento.
- **O dev não muda nenhum manifesto até o M35.** Na prática já era assim: o computador dele não baixa pacote.
- **O `make check` passa a pegar** o `shell=True`, o SQL montado, o `pickle`, o `yaml.load` e os outros perigos da família `S`.
- **O `make dependencias` não entra no CI** neste marco, porque depende da rede. O CI ganha só a submissão das dependências.
- **O que o usuário faz:** os três botões do GitHub, o pedido no quadro, a mesclagem, o ok de cada etapa paga e de cada push, a chave que expira em 31/12, o `/setjoingroups` dos bots e a pessoa da prova.
