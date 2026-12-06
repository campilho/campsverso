# Plano do M30 — o fechamento da v0.4

*Proposto em 6/dez/2026, à noite, logo depois do fechamento do M29, a pedido do usuário: "quem sabe fechamos esta versão já". Como no M7, no M15 e no M22, este marco confere, documenta e publica. Não há criação de dev nem chamada de API: a criação do M29, o robô `resumo`, já foi usada no escritório vivo, pelo `/resumo` das 18:00 de 6/dez. **Aprovado em 6/dez/2026, com as cinco decisões como recomendado (ADR-0099).***

## O que a v0.4 prometeu

O [plano macro](v0.4-macro.md) (ADR-0077) fez duas perguntas:
1. **Um dev de IA, morando num escritório do Campsverso, consegue construir as próprias ferramentas e partes do próprio mundo,** pedido a pedido, com o gerente humano no portão?
2. **Quanto mudam o resultado, o custo e o tempo** conforme as ferramentas que ele tem? A escada: a API com o nosso harness, o Claude Code, o Codex e o Antigravity, um computador só dele e um telefone para falar com o usuário.

Cada marco tinha um "pronto quando", e cada criação devia ser usada no marco seguinte. O M30 os confere um a um, com a evidência no código final, e responde às duas perguntas com os números.

## 1. Critérios de aceite

`docs/aceite-v0.4.md`, no formato do `aceite-v0.3.md`: um critério por linha, com a evidência e o resultado.

| # | Critério (o "pronto quando" do plano macro) | Evidência |
|---|---|---|
| C1 | **M23:** o usuário entra como gerente, escreve um pedido e conversa com o dev; o dev-script pega o pedido, trabalha e entrega, na tela; o soak do dev-script passa em vários dias; a fazenda intacta, e sem o pulo | o `make ui-e2e` do escritório; o soak do escritório no código final (§2); os soaks das fazendas (§2) |
| C2 | **M24:** a primeira criação, o testador, passa no teste de aceite, o humano aplica, e ele aparece na bancada como o primeiro robô | o diário de 20/nov; `tools/robos/testador.py` e a lista `robos:` do escritório |
| C3 | **M25:** o dev entrega uma criação por PR, o humano mescla, o escritório reinicia sozinho na versão nova, e o dev lembra o que fez | o PR #2 (o briefing); o diário do supervisor, com as trocas até a de 6/dez às 17:56, que anunciou o PR #13; a memória dos devs, levada do mundo 03 ao 04 |
| C4 | **M26:** pedidos do mesmo tipo pelo nosso harness e pelo Claude Code, com o custo, o tempo e as intervenções lado a lado | [`docs/arena/m26-as-maos.md`](../arena/m26-as-maos.md) |
| C5 | **M27:** um pedido entregue por cada harness; o relatório separa o efeito do modelo e o do harness | [`docs/arena/m27-os-sistemas.md`](../arena/m27-os-sistemas.md); o Antigravity, que foi para o M28, nos PRs #10 e #13 |
| C6 | **M28:** o dev trabalha um dia inteiro no computador dele, sem tocar no Mac do usuário fora dessa máquina | o dia vivo de 3/dez e o §15 do plano do M28 |
| C7 | **M29:** o dev pergunta ao usuário pelo telefone e segue com a resposta | o dia vivo de 6/dez, [`docs/arena/m29-o-telefone.md`](../arena/m29-o-telefone.md) |
| C8 | **As criações em cadeia:** cada uma usada no marco seguinte | o testador (M24) antes de cada PR do M25; o briefing (M25) no M26; o conector do Codex (M26) no M27; a receita (M27) na imagem do M28; o robô `telefone` (M28) na central do M29; o `resumo` (M29) no `/resumo` de 6/dez |
| C9 | **Os princípios continuam valendo:** arquitetura, contratos, determinismo e replay; a regra 3 reescrita na ADR-0094 (dentro do mundo, quem age com modelo é uma pessoa; fora dele, um serviço com modelo só lê e responde); as fazendas intactas | `make check` (`import-linter`, `dependency-cruiser`, os dois validadores, `make compat`); os testes de determinismo e de replay; os soaks (§2) |
| C10 | **O custo:** a v0.4 dentro do teto de US$ 300 (plano macro, §7) | o custo de API de cada marco, no "Como ficou" do plano dele; `docs/custos/creditos.csv` |

**A resposta às perguntas**, no fim do `aceite-v0.4.md` (rascunho, a conferir com os números finais):
- **Sim, o dev constrói as próprias ferramentas, com o humano no portão.** Seis criações, cada uma usada no marco seguinte: o testador, o briefing, o conector do Codex, a receita do computador, o robô `telefone` e o robô `resumo`. Do M27 em diante, num "Para todos": os três devs no mesmo pedido, o usuário mescla um PR e arquiva os outros. Ele recusou trabalho, também: o revisor de outra família e o CI pegaram defeitos que os devs não viam.
- **A escada mudou mais o custo e o jeito de trabalhar do que o resultado.** Nos pedidos pequenos e bem descritos, todos entregaram:
  - o Claude Code fez o mesmo que o nosso harness por menos (US$ 0,15 a 0,23 contra 0,27 a 0,39 por pedido), juntando trabalho em menos voltas;
  - o Codex com o Astra foi o mais rápido e o mais enxuto, e custou o dobro do Claude Code;
  - o computador do dev tirou as mãos do Mac sem mudar o custo: o "Para todos" do M28 custou uns US$ 2,56 com os três devs e o revisor;
  - o telefone trouxe as decisões que o pedido não tinha: no M29, os três devs perguntaram a mesma coisa, e a resposta chegou da rua em 1 a 2 minutos.
- **O que a v0.4 mostrou além da pergunta:**
  - o maior gasto da versão foi um laço, o de 24/nov, em que dois devs se responderam por seis horas, até o teto de US$ 40. As travas do M29 nasceram dele;
  - os defeitos que mais custaram foram de operação, não de código: o Mac que dorme, o Colima desligado, o supervisor com o mundo errado e a fumaça que recusou a troca.
- **Em uma frase:** (a escrever com os números).

## 2. As conferências finais

Todas sem custo, no código final:
- **O `make check` completo e o `make ui-e2e`,** com `TZ=UTC`, na máquina local e no CI.
- **O soak do escritório com a linha falsa:** `make soak MUNDO=office-campsverso-teste LINHA=1`, em 5 dias, no modo máximo: o dev-script entrega, cada mão vai ao telefone falso e volta respondida, e nenhuma trava dispara.
- **Os soaks das fazendas,** como no M22: a fazenda 1 e a Boa Vista em 30 dias, e a Morada do Sol em um ano, nos mapas a e d. Elas devem repetir os números da v0.3 (1.175, 220 e 85 moedas): a v0.4 não mexeu nelas.
- **O escritório vivo** segue no mundo 04, no código final.

## 3. O que fica de fora da tag

O M29 deixou cinco itens no `futuro.md`. A minha recomendação é não consertá-los antes da tag. Nenhum muda a resposta às perguntas da v0.4, e eles vão para a seção "Conhecido e deixado para depois" das notas:
- **a conferência das dependências ao subir o escritório** (o Colima desligado no dia vivo);
- **o supervisor que monta o comando de cada serviço pela versão que vai rodar** (o laço de quedas de 6/dez). Até lá, a regra de operação: não reiniciar o supervisor com uma opção nova de serviço antes de a versão que a conhece estar no ar;
- **o revisor que lê as mãos do pedido;**
- **a foto da percepção na chegada** (os devs parados à porta);
- **os nomes da tela no resumo do dia.**

Os três primeiros são a primeira coisa a fazer depois da tag, antes de qualquer marco novo. Os dois últimos são pedidos pequenos para os devs.

## 4. A revisão do `futuro.md`

- **Saem os itens feitos na v0.4.**
- **Os que ficam ganham destino:** os cinco do §3, o escritório depois da v0.4 ou a fazenda 4. A v0.5 tem plano próprio, depois da tag.

## 5. Documentação

- **README:** a v0.4 concluída, com a tabela dos marcos; como subir o escritório vivo e o sandbox do demo; o caminho para a v0.5.
- **`docs/diario/README.md`:**
  - o índice da v0.4 separado do da v0.3;
  - "a v0.4 em números": o tempo e os tokens do Claude Code por marco (`make sessoes`), o custo de API por marco, os testes, os commits e as frases para o LinkedIn de cada marco.
- **`contracts/CHANGELOG.md`:** as seções do M23 ao M29 viram uma seção `v0.4.0`.
- **`CLAUDE.md`, plano macro e escopo:** a v0.4.0 publicada, e a v0.5 como a próxima.
- **A ADR-0099,** com as decisões deste plano.
- **O diário de 6/dez** ganha o M30; se passar da meia-noite, o de 7/dez.

## 6. A versão

- **As notas** em `docs/versoes/v0.4.0.md`, no formato da v0.3.0: o que tem, como experimentar, os critérios, os resultados das comparações e dos dias vivos, os custos, o conhecido e deixado para depois, os marcos um a um e as licenças da arte.
- **O print** em `docs/imagens/v0.4.0-o-escritorio.png`: o sandbox do demo, sem modelo, com os três devs trabalhando, uma mão levantada e o gerente na linha. É a v0.4 inteira numa tela. Ele vai na capa do README.
- **A tag `v0.4.0` — O escritório que constrói a si mesmo,** anotada, no commit final, com o CI verde. O push dos commits, o da tag e a Release no GitHub esperam o ok do usuário, como nas outras versões.

## 7. Ordem do trabalho

1. As conferências do §2 (uns 20 minutos, sem custo).
2. O aceite, com os números (§1).
3. O `futuro.md`, a documentação e a ADR-0099 (§4 e §5).
4. O print e as notas (§6).
5. O `make check` completo, o `make ui-e2e`, o `pyright` do Linux e a varredura das palavras proibidas.
6. O push, com o ok do usuário; o CI; a troca do escritório vivo.
7. A tag e a Release, com o ok do usuário.

**O tempo:** umas 3 horas, se nada quebrar nas conferências.

## 8. Custo

Nenhuma chamada de API: os soaks e o demo usam os scripts, e o aceite é lido dos relatórios e dos fatos já gravados.

## 9. Decisões

1. **Fechar a versão só conferindo e documentando,** com os cinco itens do §3 nas notas, como conhecidos. A outra opção é consertar antes os três que deixam o escritório frágil, o que leva o fechamento para amanhã ou depois. *Recomendação: fechar hoje; os três consertos são a primeira coisa depois da tag.*
2. **As conferências do §2:** o soak do escritório com a linha em 5 dias e os quatro soaks das fazendas, sem custo. *Recomendação: sim.*
3. **O print da versão no sandbox do demo,** com os três devs, uma mão e o gerente na linha. *Recomendação: sim; o print do M29 fica no índice dos prints.*
4. **A tag `v0.4.0` — O escritório que constrói a si mesmo,** anotada, com as notas e a Release no GitHub, como nas outras versões. *Recomendação: sim, com o push e a Release depois do seu ok.*
5. **O plano da v0.5 fica para depois da tag.** O M30 só aponta o caminho: o estúdio da ADR-0064, a organização e o Oráculo da ADR-0094, e as telas do instalador da outra sessão. *Recomendação: sim.*

## 10. Como ficou

Feito em 6/dez, à noite, com as cinco decisões como recomendado (ADR-0099), sem código novo e sem chamada de API.

- **As conferências,** no código final:
  - o soak do escritório com a linha falsa (`data/soak/20261206-182247`): 5 dias em 458 s, com 4 de expediente (20/nov é feriado). Os três devs-script entregaram os 12 pedidos do gerente-script, com as 9 pausas e o almoço de cada dia; as 16 mãos foram ao Telegram falso e voltaram respondidas, sem nenhuma trava;
  - os soaks das fazendas repetem a v0.3, colheita por colheita: a fazenda 1 (1.175 moedas), a Boa Vista (220) e a Morada do Sol nos mapas a e d (85);
  - o `make check` com `TZ=UTC` deu verde, com 1.390 testes em Python, 250 da tela e 3 dos contratos, e 16 contratos de arquitetura; o `make ui-e2e` passou 14 de 14; o `pyright` do Linux, sem erros.
- **O aceite:** 10 critérios, nove ok e um em parte (C5: o Antigravity entregou só no M28, no computador do dev).
- **A documentação:** o aceite, as notas da v0.4.0, o README com a v0.4 publicada e a v0.5 a seguir, o CHANGELOG dos contratos com a seção `v0.4.0`, o `CLAUDE.md`, o escopo, o plano macro, o `futuro.md` revisto (dez itens feitos saíram, e dezesseis ganharam destino), o índice da v0.4 e "a v0.4 em números" no diário, e o diário de 6/dez.
- **O print:** o sandbox do demo, sem modelo, com um "Para todos" que tem uma pergunta: as três fichas em "Fazendo", as três mãos na sala e o cartão do Tiago na conversa. O print do M29 fica no índice dos prints.
- **O que mudou em relação ao plano:**
  - o print não mostra o gerente na linha: o sandbox sobe sem a central, para não mandar mensagem ao bot do usuário, e a linha não tem nada na tela;
  - o README voltou a ter a tabela dos marcos da v0.4, como as versões anteriores.
- **O que se achou no caminho:** o laço dos soaks no zsh, o mesmo tropeço do M22; e o Node do sistema sem o navegador do Playwright, que os testes locais tomam do Chrome instalado (`channel: "chrome"`).
- **O custo:** nenhuma chamada de API. A v0.4 fecha em uns US$ 58, dentro do teto de US$ 300.
- **A tag `v0.4.0`** espera o ok do usuário para o push.
