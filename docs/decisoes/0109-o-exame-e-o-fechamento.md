# ADR-0109 — O exame e o fechamento da v0.5: as lacunas antes, o ensaio e o Research Studio (decisões do plano do M38)

**Status:** aceita · **Data:** 2026-12-20 · **Marco:** M38
**Emendada por:** ADR-0110 (a equipagem entra antes, como o M38; o exame e o fechamento passam a ser o M39); ADR-0114 (o exame passa a ser os ajustes da ficha, até US$ 10, em 4/jan; o Research Studio abre a v0.6)
**Complementa:** `docs/planos/m39-o-exame-e-o-fechamento.md`; ADR-0101 (o plano macro da v0.5, com a emenda de 19/dez); ADR-0106 (o projeto); ADR-0108 (a reunião e a meta)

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
4. **O produto e os parâmetros do pedido são do cartucho.** O gênero confere só a forma (até 12 parâmetros, cada um com até 200 caracteres) e os guarda no pedido. Qual produto existe e que parâmetro ele pede é regra de quem estende.
5. **A homologação sobe o mundo que o plano diz,** em `homologation`, com os testes da tela dele. Até o arquivo do mundo entrar no ramo, sobe o demo do escritório; na ponta final, a falta dele é uma falha. Os testes do escritório rodam sempre, antes.
6. **O gabarito pode ser também um roteiro de Python** (`gabarito.py`), ao lado do teste da tela. Os dois só entram no contêiner na ponta final e ficam fora do git.
7. **O nível sai dos fatos, e o resto, de uma lista.** O `make medida` acha sozinho o que o humano fez no assento do gerente, um commit que não veio de uma entrega, um PR mesclado à mão e um teto trocado. Um conserto no `main`, um serviço reiniciado ou um commit direto no ramo do projeto não aparecem nos fatos: vão em `docs/arena/intervencoes.yaml`, escritos na hora. Só o que mexe no trabalho leva ao N1.
8. **A imagem do computador depende só dos pacotes de fora.** A etiqueta dela, o `travas.sha256` e a conferência da homologação usam o hash dos pacotes que vêm da internet, e não o da trava inteira. *Por quê:* o ensaio do encaixe mostrou que um cartucho novo muda o `uv.lock`, e a homologação do projeto ficava à espera de uma imagem que só existiria depois da promoção.
9. **A imagem guarda também o índice dos pacotes.** Sem ele, o `uv lock` não fechava no computador do dev, que não tem internet, e nenhum dev conseguia registrar um cartucho. A construção força a resolução e falha se a trava sair diferente.
10. **Um pacote novo não muda o Dockerfile:** os manifestos do workspace vão numa pasta só do contexto da construção.
11. **A trava acompanha o pacote novo que o plano declarou,** como o changelog acompanha o contrato novo. E nenhuma alçada deixa trocar ou tirar um pacote fixado: isso tem a janela própria (ADR-0094).
12. **O pedido do plano diz o que um cartucho novo declara** em `clearance`: o `pyproject.toml` dele e o da raiz.
13. **As pessoas de um mundo novo entram nas permissões do NATS pelo arquivo do mundo.** O `nats.conf` diz, pelo nome, de quem cada processo pode ler, e o `config/` é da constituição: o controlador de uma pessoa nova caía ao subir. O servidor dos sandboxes, da homologação e do `make up` acrescenta, ao subir, as pessoas que os mundos têm a mais, com as linhas de um vizinho no mesmo papel (`nats_cast.py`, que entrou na constituição). *O que ficou de fora:* um curinga para todos, que deixaria um processo ler o que é de outro; e o escritório vivo, que continua com os nomes escritos no `nats.conf`, porque trocar o mundo dele é um passo nosso.

## Adendo de 23/dez: o ensaio da tela da ficha

O usuário aprovou o plano do ensaio (`docs/planos/m39-o-ensaio-da-tela-da-ficha.md`), com as cinco decisões como recomendadas:

1. **A abertura em 24/dez, até o plano.** O plano espera a aprovação durante a viagem (28 a 31/dez), sem gastar. Os pedidos andam a partir de 4/jan, e **o exame abre em 11/jan,** e não em 4/jan (muda a decisão 7).
2. **O requisito ganha três correções:** a aba "A ficha" mostra as mãos com o sistema, o modelo, o esforço e o perfil de planejar; o projeto anda só no expediente; o teto é US$ 25, com a abertura dentro. O gabarito acompanha.
3. **O gerente leva o plano ao telefone do proprietário,** o caminho do N3, e nós lemos o plano ao mesmo tempo.
4. **Os consertos da plataforma vão ao `main` durante o ensaio,** cada push com o ok do usuário, e cada um é escrito em `docs/arena/intervencoes.yaml`.
5. **Um relatório só,** em `docs/arena/m39-o-ensaio.md`, que fecha também o primeiro projeto do M35 e a abertura de verdade do M37.

## Adendo de 25/dez: o pedido do exame

O usuário aprovou a página do pedido (`docs/planos/m39-requisito-do-research-studio.md`), com as quatro decisões como recomendadas:

1. **As pessoas do estúdio têm nomes próprios:** a Íris na recepção (era a Mei, no desenho e no plano), e o Caio, a Helena, o Otto e a Dandara como analistas. *Por quê:* quatro das cinco do desenho tinham o nome de um dev nosso, e o pedido, o PR e o acervo do FOS 9000 misturariam as duas.
2. **Cada produto pede de dois a três parâmetros,** todos valores simples, como o contrato do pedido aceita.
3. **A entrega é um texto de exemplo numa janela da tela,** sem baixar arquivo.
4. **O teto continua em US$ 80** (a revisão da decisão 5), depois dos US$ 20,62 do ensaio.
