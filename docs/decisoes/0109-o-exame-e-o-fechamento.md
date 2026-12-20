# ADR-0109 — O exame e o fechamento da v0.5: as lacunas antes, o ensaio e o Research Studio (decisões do plano do M38)

**Status:** aceita · **Data:** 2026-12-20 · **Marco:** M38
**Complementa:** `docs/planos/m38-o-exame-e-o-fechamento.md`; ADR-0101 (o plano macro da v0.5, com a emenda de 19/dez); ADR-0106 (o projeto); ADR-0108 (a reunião e a meta)

## Contexto

O exame da v0.5 é o escritório fazer um cartucho novo, o Camps Research Studio no marco zero, a partir de uma página. O levantamento de 20/dez mostrou que um cartucho novo não passaria pela oficina: o mapa e a arte moram no `config/env/local.yaml`, que nenhuma alçada libera, e a homologação só sobe o mundo do escritório.

O usuário aprovou o plano em 20/dez, com as nove recomendações.

## Decisão

1. **A tela da ficha abre o M38,** como ensaio, com o teto de US$ 25.
2. **Os textos da tela por língua saem da v0.5** e voltam ao `futuro.md`.
3. **As seis lacunas são nossas, antes do exame:** o mapa e a arte pelo cartucho, o produto e os parâmetros no pedido, a homologação no mundo do projeto, o painel declarado pelo cartucho, o nível no `make medida` e o ensaio do encaixe, sem modelo.
4. **O exame leva sete respostas prontas:** o cartucho `office_research` estende o `office`; o pedido é o de hoje, com `product` e `parameters`; quatro produtos, um por família; o que não está no catálogo é recusado com o que existe; a entrega é só um arquivo de exemplo; o cliente é um avatar na cadeira do jogador; e a versão vem do manifesto do cartucho.
5. **O teto do exame é de US$ 80,** revisto depois do ensaio.
6. **A meta é o N3:** o gerente leva o plano ao telefone do proprietário. O N2 é o mínimo para fechar.
7. **O exame começa a partir de 4/jan.**
8. **Nenhuma versão muda durante o exame.**
9. **A instalação por outra pessoa vem por último,** e a tag espera por ela até uma semana.

## Adendo: o que a implementação decidiu

1. **Cada cartucho tem um `cartucho.yaml`,** com quem ele estende e a tela que ele pede. *Por quê:* o gateway não pode importar o código de um cartucho, e o manifesto do cartucho é código. Um teste confere que os dois dizem o mesmo.
2. **O gateway acha o mapa e a arte pela pasta do cartucho,** e não segue um atalho (um link simbólico) para fora dela. *Por quê:* o ramo de um projeto passa a dizer o que o gateway serve, e um atalho serviria qualquer arquivo da máquina.
3. **A tela vai no `welcome`,** em `screen`, com a moldura e o painel. Sem ela, vale a regra de antes: o quadro dos pedidos na sala.
