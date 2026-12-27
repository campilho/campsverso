# ADR-0119 — O fechamento enxuto da v0.5

**Status:** aceita · **Data:** 2026-12-27 · **Marco:** M39
**Emenda:** ADR-0103 (a semana útil), ADR-0104 (a prova nos aparelhos), ADR-0109 (a janela das versões e as provas), ADR-0114 (a decisão 6) e ADR-0116 (a decisão 4)

## Contexto

O exame passou no N3 em 26/dez, e sobrou uma lista de provas, uma janela de versões e cinco marcos por fechar, com a tag a partir de 15/jan. O usuário perguntou três coisas: o que a semana de 28/dez a 4/jan prova sem um projeto; por que atualizar os componentes de novo, se isso é a etapa 1 de cada versão; e o que, na lista, agrega pouco.

O que os dados disseram:

- **Uma semana sem pedido quase não trabalha.** Em 22/dez foram 2 chamadas de modelo, por US$ 0,09. Ela prova que o serviço fica de pé, e não que o escritório trabalha por dias sozinho.
- **O serviço já ficou de pé com trabalho.** De 21/dez, às 21:21, a 26/dez, às 9:06, não houve reinício à mão: três dias de expediente e o Natal, com 9 trocas de versão e o ensaio inteiro.
- **A revisão antes da versão já foi feita.** É a regra da ADR-0094 (decisão 11), cumprida no M31, em 12/dez, e nas mãos, em 21/dez. Na consulta de 26/dez, nenhum componente que roda no escritório tem aviso de segurança. O único aviso é moderado, no `semver`, só do desenvolvimento.

## Decisão

1. **A semana de 28/dez a 4/jan fica, e não se repete.** O escritório roda sem ninguém no terminal, e o `make medida` lê o que houver. Se algo a interromper, o critério fecha com o trecho de 21 a 26/dez e com o que a semana mostrou, e as notas dizem o que parou.
2. **Um pedido pequeno anda nessa semana:** os bonecos que saem andando, em vez de sumir ([o texto](../planos/m39-pedido-dos-bonecos.md)). Os tempos dele estão num documento do FOS 9000, e não no repositório, então ele também prova o dev que pergunta no meio de um pedido (o M36). O teto é o do mundo, US$ 5 por pedido. O PR espera a volta do usuário, para não trocar de versão durante a viagem.
3. **A janela das versões sai da v0.5** e é a primeira etapa da v0.6. O aviso do `semver` fica aceito até lá, no registro. Uma correção de segurança no que roda continua entrando a qualquer hora.
4. **A prova do M33 fica com o iPhone,** porque o Safari nunca foi testado. O iPad sai, por usar o mesmo Safari. As duas pessoas e o convidado podem ser o usuário sozinho, no Mac e no celular, com logins diferentes.
5. **O que só rodou nos testes vai para as notas, sem prova forçada:** o gerente que chama um dev sozinho fora do expediente (M35), a reunião de rota e o repasse da manhã (M37).
6. **Do M36, o usuário faz dois usos:** carrega um arquivo e aprova uma regra da casa. O terceiro é o pedido dos bonecos.
7. **O M32, o M33, o M35, o M36 e o M37 fecham juntos,** com um "Como ficou" curto em cada plano, um diário e um print só.
8. **A tag não espera mais por 15/jan.** Ela sai quando o que sobrou estiver pronto, a partir da semana de 5/jan, com o ok do usuário.

**O que não se corta:** o conserto da foto da percepção que sai um fato atrasada, os testes longos do escritório e das quatro fazendas, o replay, o `make check` e os testes da tela, tudo no código final. Eles não chamam modelo, e são a garantia de que o que foi marcado é o que roda.

## Consequências

- A v0.5 gasta até US$ 5 a menos com a janela, e o código que os testes longos conferem muda menos.
- O critério 2 passa a dizer menos: o escritório ficou de pé uma semana, com pouco trabalho. As notas dizem isso, e a prova de dias seguidos de trabalho sem ninguém fica para a v0.6.
- Ninguém terá testado a tela num iPad de verdade.
- A v0.6 abre com mais componentes atrasados: 39 itens tinham versão mais nova em 26/dez.
