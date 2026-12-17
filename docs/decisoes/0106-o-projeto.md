# ADR-0106 — O projeto: o plano como dado, o ramo do projeto, as quatro travas e o gerente de dois andares (decisões do plano do M35)

**Status:** aceita · **Data:** 2026-12-17 · **Marco:** M35
**Complementa:** `docs/planos/m35-o-projeto.md`; ADR-0083 (só o humano mescla no `main`); ADR-0096 (o computador do dev); ADR-0101 (o plano macro da v0.5, decisões 7 a 10 e 12); ADR-0103 (o teto e o detector de trava); ADR-0105 (a ficha, a alçada e o convocar que veio para o M35)

## Contexto

O M35 é o quinto marco da v0.5 (ADR-0101). O escritório passa a tocar um requisito de uma página como um projeto, do plano ao ramo homologado, e o proprietário promove com um clique.

O levantamento de 16/dez achou o que pesa nas decisões:
- **o pedido não sabe de projeto:** a única ordem é o número, e não há dependência, plano nem fila por função;
- **a entrega vai sempre ao `main`:** a porta do publicador não tem a base do PR, e o commit nasce sobre o `HEAD` do escritório vivo;
- **o publicador entra no GitHub por um App,** e hoje só o nosso código o segura longe do `main`;
- **a constituição tem uma classe só,** conferida em quatro lugares, e o CI tira as regras da base do PR;
- **o revisor só comenta:** o veredito não chega ao mundo;
- **o gerente tem um modelo só e não age de fora da sala:** o kernel recusa a ação de um avatar ausente antes das permissões;
- **o teto não tem o escopo do projeto,** e a homologação não existe.

O usuário aprovou o plano em 17/dez, com as doze decisões como recomendadas, inclusive a leitura do N2 e do N3 da decisão 4.

## Decisão

1. **O projeto é uma entidade do mundo, no quadro,** com os estados `planejando`, `em_andamento`, `homologado`, `promovido`, `pausado` e `arquivado`. O pedido ganha quatro campos opcionais: `projeto`, `depende`, `funcao` e `classe`.
2. **O plano é um arquivo de dados** (`docs/projetos/<projeto>/plano.yaml`, com o schema em `contracts/data/plano.v1.schema.json`), entregue por quem planeja no ramo do projeto. Os pedidos nascem dele quando o plano é aprovado.
3. **Quem planeja é o Tiago,** com a função `planejar` ao lado de `programar`.
4. **A aprovação do plano:** no N2, pelo proprietário na tela; no N3, pelo gerente, que leva o plano ao proprietário pelo telefone, e a resposta dele vale como a aprovação. O gerente não aprova o plano sozinho.
5. **O `main` fica guardado em duas camadas:**
   - o publicador recusa mesclar em qualquer base fora de `projeto/*`, com um teste de propriedade;
   - uma regra do GitHub no `main`, sem passagem para o App, se o plano do repositório a tiver. O ajuste é do usuário, nas configurações do GitHub.
6. **O aceite do pedido, a quarta trava, é do andar da decisão do gerente,** com o Fable 5.2, depois da prova de conformidade (até US$ 5). Se o Fable 5.2 não passar, a decisão fica com o Opus 5.5.
7. **A segunda classe da constituição é conferida pelo publicador,** com o plano aprovado. O CI confere só a primeira, sempre com as regras do `origin/main`.
8. **O convocar é uma ação à distância no kernel** (`remote: true` na ação do cartucho), sempre com a conferência da ficha, e a regra de quando convocar não usa modelo.
9. **O teto do projeto é escolhido na abertura,** com o aviso aos 80% e a pausa das sessões do projeto aos 100%.
10. **A homologação é um computador próprio, pelo supervisor, um projeto por vez, na porta 8767.**
11. **O primeiro projeto é a tela da ficha,** com o requisito do usuário a partir do nosso rascunho, o gabarito nosso e o teto de US$ 25.
12. **O registro nesta ADR.**

## Consequências

- **O pedido muda só por campos opcionais,** e os mundos antigos sobem como antes. Um teste confere que o demo produz os mesmos fatos antes e depois da parte 1.
- **A porta do publicador ganha a base do PR,** e a oficina traz a ponta do ramo do projeto antes de abrir o espaço do pedido.
- **O kernel ganha a ação à distância,** que vale para qualquer cartucho. As permissões continuam no kernel, e o assunto do NATS não muda.
- **O gerente passa a ter dois modelos:** a rotina, com o Sonnet 5.5, e a decisão, com o Fable 5.2.
- **O que o usuário faz:** o requisito final do primeiro projeto, a aprovação do plano no N2, a regra do `main` no GitHub, o ok da imagem nova com o navegador, o ok do teto e das provas pagas, e a promoção.
