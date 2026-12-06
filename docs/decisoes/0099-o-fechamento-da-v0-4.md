# ADR-0099 — Decisões do plano do M30 (fechamento da v0.4)

**Status:** aceita · **Data:** 2026-12-06 · **Marco:** M30
**Complementa:** `docs/planos/m30-o-fechamento-da-v0.4.md`; plano macro da v0.4 (ADR-0077); ADR-0076 (o fechamento da v0.3); ADR-0098 (o M29)

## Contexto

O M29 fechou no domingo, 6/dez, com o dia vivo do telefone e o `/resumo` do escritório vivo às 18:00. Na mesma noite, o usuário pediu para fechar a versão: faltava conferir os "pronto quando" do M23 ao M29 no código que vira `v0.4.0`, responder às duas perguntas da versão e publicar, como o M7, o M15 e o M22 fizeram.

O M29 deixou cinco itens no `futuro.md`: a conferência das dependências ao subir o escritório, o supervisor que monta o comando de cada serviço pela versão que vai rodar, o revisor que lê as mãos do pedido, a foto da percepção na chegada e os nomes da tela no resumo do dia.

## Decisão

As decisões do plano, aprovadas pelo usuário em 6/dez como recomendado:

1. **A versão fecha só conferindo e documentando,** sem código novo e sem chamada de API. Os critérios C1 a C10 são o aceite da v0.4: C1 a C7 são os "pronto quando" dos marcos M23 a M29; C8, as criações em cadeia; C9, os princípios; C10, o custo dentro do teto de US$ 300. O documento é o `docs/aceite-v0.4.md`, com a resposta às perguntas no fim.
2. **Os cinco itens do M29 ficam fora da tag,** nas notas, como conhecidos. Os três que deixam o escritório frágil (as dependências, o supervisor por versão e o revisor que lê as mãos) são a primeira coisa depois da tag. Os outros dois são pedidos pequenos para os devs. Até o conserto do supervisor, a regra de operação: não reiniciar o supervisor com uma opção nova de serviço antes de a versão que a conhece estar no ar.
3. **A evidência vem do código final,** sem custo: o `make check` com `TZ=UTC`, o `make ui-e2e`, o soak do escritório com a linha falsa em 5 dias e os soaks das fazendas (a fazenda 1 e a Boa Vista em 30 dias, a Morada do Sol em um ano nos mapas a e d).
4. **O print da versão sai do sandbox do demo,** sem modelo: os três devs, uma mão levantada e o gerente na linha.
5. **A tag `v0.4.0` — O escritório que constrói a si mesmo,** anotada, no commit final com o CI verde, com as notas em `docs/versoes/v0.4.0.md` e a Release no GitHub. O push e a Release esperam o ok do usuário.
6. **O plano da v0.5 fica para depois da tag.** O M30 só aponta o caminho.

## Consequências

- A v0.4 sai com fragilidades conhecidas e escritas, e não escondidas: o escritório vivo depende de o usuário ligar o Colima e de o supervisor não ser reiniciado fora de ordem.
- O primeiro trabalho depois da tag é de robustez, e não um marco novo.
