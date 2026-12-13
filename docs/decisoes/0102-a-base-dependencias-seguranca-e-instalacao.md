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

## Como ficou (13/dez, o fechamento)

- **O "pronto quando" do plano:**
  - **o `make dependencias`** mostra cada componente de fora com a classe, o fixado, o publicado, o salto, os 7 dias e os avisos, e não troca nada. O robô é o PR #14, do Kenji, mesclado pelo usuário em 12/dez;
  - **os avisos do GitHub estão ligados e triados:** o Dependabot sem os PRs automáticos, o CodeQL padrão, o relato privado e o `SECURITY.md`. A primeira triagem completa, em 13/dez, ficou vazia: os nove avisos de 7/dez foram consertados na janela, e o CodeQL e a OSV não têm nada aberto. O grafo do GitHub tem as duas travas (400 pacotes do npm e 139 do PyPI);
  - **as regras `S` do `ruff`** estão no `make check`, com cada ponto lido;
  - **a constituição** cobre a lista da decisão 6;
  - **a prova da instalação (a decisão 10) fica pendente,** por decisão do usuário em 13/dez: ela pede a máquina limpa de outra pessoa, e o marco fecha sem ela. O README em níveis e o `make conferir` estão prontos; a prova entra quando houver a máquina, sem segurar o M32.
- **O leitor das travas é um só,** o de `tools/dependencias/submissao.py`: o robô o importa, e o workflow da submissão o usa. O plano dizia o contrário (a submissão usaria o leitor do robô); o resultado é o mesmo, e o leitor ficou do nosso lado da constituição.
- **A janela (a decisão 7)** entrou inteira em 12/dez, com a prova paga das três mãos por US$ 0,64. **Os saltos grandes (a decisão 8):** o FastAPI 0.165.2 e o gerador dos contratos 0.108 entraram; o TypeScript 7 espera o `typescript-eslint`, com o motivo no registro.
- **A criação, num "Para todos" em duas rodadas:** a primeira (os pedidos 7, 8 e 9) subiu na versão de 6/dez, sem os arquivos do M31, e os computadores dos devs não renasciam com a imagem nova; os dois consertos foram no mesmo dia. Na segunda (os pedidos 10, 11 e 12), o Kenji entregou o #14, com o revisor dizendo "pode mesclar"; a Lívia entregou o #15, que o revisor devolveu com falsos positivos nos avisos; o Tiago ficou preso no pedido 9. O usuário mesclou o #14, e o #15 foi fechado. Fechar devolveu o pedido à Lívia, que o refez no #16, também devolvido.
- **O custo:** uns US$ 6,99 de API, abaixo do teto de US$ 10: a prova da janela (US$ 0,64), as mãos e as mentes do "Para todos" (US$ 5,75) e o revisor nos três PRs (US$ 0,61).
- **Fica para depois, no `futuro.md`:** parar o dev no meio da sessão, o pedido que atravessa a troca de versão na base velha, a etiqueta da imagem com o hash dos locks, o gerente que fica assumido depois que a tela fecha, o espaço sem o ambiente Python e o pedido irmão de um "Para todos" que volta ao dev quando o PR dele é fechado. Todos ficam para o M32.
