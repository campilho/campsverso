# Critérios de aceite da v0.4

Conferidos em 6/dez/2026, no fechamento do M30. Cada critério é o "pronto quando" de um marco do [plano macro](planos/v0.4-macro.md), mais um para as criações em cadeia, um para os princípios e um para o custo (ADR-0099). Todos têm a evidência e o resultado.

- **Os testes automáticos** rodam no `make check`, na máquina local e no CI, a cada push. No fechamento, o `make check` rodou com `TZ=UTC`, como no CI, e deu verde:
  - 1.390 testes em Python, 250 da tela e 3 dos contratos;
  - 16 contratos de arquitetura mantidos;
  - 121 tipos de contrato (102 eventos e 19 comandos) e 8 mensagens da tela e do sinal de vida, com 150 exemplos válidos e 40 inválidos recusados nos dois validadores.
- **O `make ui-e2e`** passou 14 de 14 no navegador, nos três servidores: a fazenda 1 e o escritório, a Morada do Sol e uma rodada sintética da arena.
- **Os soaks** rodaram no código final, num MacBook Pro M3, no modo máximo, com processos e NATS próprios (`make soak`): o escritório com a linha falsa e as fazendas.
- **Os dias com modelo** rodaram no escritório vivo, em tempo real, no relógio de São Paulo, com o usuário no portão. O CI nunca chama a API: os testes da mente, das mãos e do gerente reproduzem as fitas de `tests/fixtures/`.

| # | Critério | Evidência | Resultado |
|---|---|---|---|
| C1 | **M23:** o usuário entra como gerente, escreve um pedido e conversa com o dev; o dev-script pega o pedido, trabalha e entrega, na tela; o soak do dev-script passa em vários dias; a fazenda intacta, e sem o pulo | o `make ui-e2e` do escritório (o gerente assumido, a prancheta, a conversa, o arquivar); o soak do escritório `data/soak/20261206-182247`, com a linha falsa; os soaks das fazendas (abaixo) | ok: no soak, os três devs-script entregaram os 12 pedidos dos 4 dias de expediente, com as 9 pausas e o almoço de cada dia. As 16 mãos foram ao telefone falso e voltaram respondidas, sem nenhuma trava. No `make ui-e2e`, o gerente assumido escreve, conversa e arquiva, sem o pulo |
| C2 | **M24:** a primeira criação, o testador, passa no teste de aceite, o humano aplica, e ele aparece na bancada como o primeiro robô | o diário de 20/nov; `tools/robos/testador.py` e a lista `robos:` do escritório | ok: o dev do sandbox fez o testador por US$ 0,05 e o consertou no pedido seguinte; o usuário aplicou os dois patches. Desde então ele está na bancada, e o dev-script também o chama |
| C3 | **M25:** o dev entrega uma criação por PR, o humano mescla, o escritório reinicia sozinho na versão nova, e o dev lembra o que fez | o PR #2 (o robô `briefing`, em quatro revisões); o diário do supervisor (`versoes/supervisor.jsonl` do escritório vivo), com as trocas até a de 6/dez, 17:56; a memória dos devs, levada do mundo 03 ao 04 pelo `make mundo-novo` | ok: os devs abriram 13 PRs, e o usuário mesclou 7 (o #2, o #3, o #4, o #5, o #6, o #8 e o #13); os outros foram fechados, a maioria pelo arquivar do quadro. O escritório trocou sozinho a cada commit do `main` com o CI verde, com 7 a 15 s fora do ar, e recusou as versões que falharam na fumaça |
| C4 | **M26:** pedidos do mesmo tipo pelo nosso harness e pelo Claude Code, com o custo, o tempo e as intervenções lado a lado | [`docs/arena/m26-as-maos.md`](arena/m26-as-maos.md) | ok: as 7 corridas entregaram e passaram no aceite escondido; o Claude Code fez o mesmo por menos (US$ 0,15 a 0,23 contra 0,27 a 0,39 por pedido) e virou o padrão do escritório vivo |
| C5 | **M27:** um pedido entregue por cada harness; o relatório separa o efeito do modelo e o do harness | [`docs/arena/m27-os-sistemas.md`](arena/m27-os-sistemas.md); o Antigravity nos PRs #10 (M28) e #13 (M29) | em parte no M27, completo no M28: o Codex e o Claude Code entregaram os três pedidos da comparação e a criação de 28/nov. O Antigravity foi para o M28, porque abre portas locais que o cercado do Mac não isola; no computador do dev, a Lívia entregou o #10 e o #13, mesclado |
| C6 | **M28:** o dev trabalha um dia inteiro no computador dele, sem tocar no Mac do usuário fora dessa máquina | o dia vivo de 3/dez e o §15 do [plano do M28](planos/m28-o-computador-do-dev.md) | ok: os três devs trabalharam o expediente cada um no seu contêiner, sem internet e sem as chaves; no Mac, as mãos rodaram só pelo `docker exec` |
| C7 | **M29:** o dev pergunta ao usuário pelo telefone e segue com a resposta | o dia vivo de 6/dez, [`docs/arena/m29-o-telefone.md`](arena/m29-o-telefone.md) | ok: os três devs levantaram a mão, o gerente de mente levou cada pergunta ao celular em menos de 30 s, o usuário respondeu da rua por um botão, e os três entregaram com a resposta |
| C8 | **As criações em cadeia:** cada uma usada no marco seguinte | o testador, o briefing, o conector do Codex, a receita do computador, o robô `telefone` e o robô `resumo`, em `tools/robos/`, `tools/computador/` e nas mãos | ok: o testador antes de cada PR do M25; o briefing nas sessões do Claude Code do M26; o conector do Codex no M27; a receita na imagem do computador do M28; o robô `telefone` na central do M29, conferindo cada mão; o `resumo` no `/resumo` do escritório vivo, em 6/dez |
| C9 | **Os princípios continuam valendo:** arquitetura, contratos, determinismo e replay; a regra 3 reescrita na ADR-0094; as fazendas intactas | `make check` (`import-linter`, `dependency-cruiser`, os dois validadores, `make compat`); `test_a4_mesma_seed_mesmo_hash_pelo_ciclo_inteiro` e `test_replay_reproduz_a_sessao_gravada` nas fazendas; `test_o_mesmo_dia_duas_vezes_da_os_mesmos_fatos` no escritório; a fumaça do supervisor, que reexecuta o diário do escritório vivo antes de cada troca; os soaks das fazendas | ok: 16 contratos de arquitetura mantidos; nenhuma mudança incompatível em 131 schemas (as quebras viraram tipos `.v2`, como o `office.ticket.returned.v2`); o mesmo hash pela seed; a fumaça passou na troca de 6/dez, às 17:54; nos soaks, as quatro fazendas repetem os números da v0.3 (1.175, 220, 85 e 85 moedas) |
| C10 | **O custo:** a v0.4 dentro do teto de US$ 300 (plano macro, §7) | o custo de API de cada marco, no "Como ficou" do plano dele e no diário; `docs/custos/creditos.csv` | ok: cerca de US$ 58 de API na versão, contra a estimativa de US$ 130 a 270. Uns US$ 40 foram o laço de 24/nov |

## Os soaks

**O escritório,** com a linha falsa (`make soak MUNDO=office-campsverso-teste DAYS=5 LINHA=1`): o gerente-script escreve os pedidos de um roteiro a cada dia útil, os três devs-script os pegam, e cada pergunta vai ao Telegram falso, que responde.

| | Escritório de teste (`office-campsverso-teste`) |
|---|---|
| Pasta | `data/soak/20261206-182247` |
| Controladores | os três devs-script (o Tiago, o Kenji e a Lívia), o gerente-script e o vigia |
| Dias | 5, de segunda, 16/nov, a sexta, 20/nov, que é feriado: 4 dias de expediente |
| Tempo real | 458 s, em 1.728.070 ticks |
| Pedidos | 12 escritos e 12 entregues |
| A rotina | 9 pausas e 1 almoço por dia de expediente |
| O telefone | 16 mãos ligadas ao Telegram falso, as 16 respondidas; nenhuma trava atingida |
| Memória máxima | 138 MB (o controlador) |
| Problemas | nenhum |

**As fazendas,** como no M22 (`make soak MUNDO=... DAYS=...`):

| | Fazenda do Camps (`farm-camps-01`) | Fazenda Boa Vista (`farm-boavista-01`) | Morada do Sol, mapa a (`farm-morada-do-sol-01`) | Morada do Sol, mapa d (`farm-morada-do-sol-04`) |
|---|---|---|---|---|
| Pasta | `data/soak/20261206-183034` | `data/soak/20261206-183125` | `data/soak/20261206-183212` | `data/soak/20261206-183250` |
| Controlador | fazendeiro-script 1 | fazendeiro-script 2 | fazendeiro-script 2 adaptado | fazendeiro-script 2 adaptado |
| Dias | 30 | 30 | 28 (um ano) | 28 (um ano) |
| Moedas no fim | 1.175 | 220 | 85 | 85 |
| Colheitas | 112 no leste, 72 no oeste | 141 | 38 | 38 |
| Desmaios e recusas | 0 e 0 | 0 e 0 | 0 e 0 | 0 e 0 |

As quatro fazendas repetem os números da v0.3, colheita por colheita: a v0.4 mexeu no kernel (o tempo real e os controladores aceitos por avatar), e o que os scripts fazem nas fazendas não mudou.

## A resposta às perguntas da v0.4

As perguntas eram: **um dev de IA, morando num escritório do Campsverso, consegue construir as próprias ferramentas e partes do próprio mundo, pedido a pedido, com o gerente humano no portão? E quanto mudam o resultado, o custo e o tempo conforme as ferramentas que ele tem?**

- **Sim, ele constrói, com o humano no portão.** Seis criações, cada uma usada no marco seguinte: o testador, o briefing, o conector do Codex, a receita do computador, o robô `telefone` e o robô `resumo`. Do M27 em diante, num "Para todos": os três devs fazem o mesmo pedido, cada um com um sistema, e o usuário mescla um PR e arquiva os outros. O portão trabalhou: o revisor de outra família, o CI e o usuário pegaram o que os devs não viam (a versão errada do Claude Code, o robô registrado sem o pedido pedir, a família do revisor igual à do dev).
- **A escada mudou mais o custo e o jeito de trabalhar do que o resultado.** Nos pedidos pequenos e bem descritos, todos entregaram:
  - **o Claude Code** fez o mesmo que o nosso harness por menos, juntando trabalho em menos voltas;
  - **o Codex com o Astra** foi o mais rápido e fez as mudanças menores, e custou o dobro do Claude Code;
  - **o Antigravity com o Gemini** só rodou no computador do dev. A entrega mais longa do M29 foi a dele (+743 linhas), e foi a única com o CI verde, porque consertou um teste frágil que os outros dois não viram;
  - **o computador do dev** tirou as mãos do Mac sem mudar o custo: o "Para todos" do M28 custou uns US$ 2,56 com os três devs e o revisor;
  - **o telefone** trouxe a decisão que o pedido não tinha. No M29, os três devs perguntaram a mesma coisa, e a resposta chegou da rua em 1 a 2 minutos. O "Para todos" custou uns US$ 3,51.
- **O que a v0.4 mostrou além da pergunta:**
  - **o maior gasto foi um laço,** e não o trabalho: em 24/nov, dois devs se responderam por seis horas, até o teto de US$ 40. As travas do M29 nasceram dele, e o teste do laço o repete de propósito, de graça;
  - **os defeitos que mais custaram foram de operação:** o Mac que dorme, o Colima desligado, o supervisor que subiu o mundo errado e a fumaça que recusou a troca. O código dos devs quase nunca foi o problema.

**Em uma frase:** o dev constrói as próprias ferramentas, uma por marco, quando o pedido é pequeno e o humano fica no portão. As ferramentas novas mudaram mais o custo e o jeito de trabalhar do que o resultado, e o que mais custou foi deixar dois agentes conversando sem trava.

A v0.5 herda as perguntas de como o escritório vira uma organização (a ADR-0094: o Oráculo, a memória da empresa e o manual de engenharia) e os cinco itens deixados para depois nas [notas da versão](versoes/v0.4.0.md).
