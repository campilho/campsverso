# Campsverso

[![check](https://github.com/campilho/campsverso/actions/workflows/check.yml/badge.svg)](https://github.com/campilho/campsverso/actions/workflows/check.yml)

Plataforma de simulação orientada a eventos para agentes autônomos que vivem em mundos 2D. Os avatares podem ser controlados por humanos, por scripts e, a partir da v0.2, por LLMs. Na v0.4, os LLMs trabalham num escritório e programam o próprio Campsverso: pegam os pedidos do quadro, abrem PRs no GitHub, e o escritório troca sozinho para a versão nova quando o humano mescla. Na v0.5, em construção, o escritório recebe um projeto inteiro: os devs se reúnem, planejam, dividem o trabalho e entregam num ramo que só o humano promove.

![O escritório do Campsverso na v0.5, no sandbox do demo com os quatro devs de hoje, sem modelo, às 09:39: a Mei, o Tiago, a Lívia e o Rafael programam cada um na sua mesa, e o gerente Camps está diante do quadro. À direita, o mural do projeto "O diário da sala", planejando, com o desenho de cada dev andando e o teto de US$ 15. Na sala, a mesa de reunião com o quadro branco, a máquina do FOS 9000 e a oficina com os seis robôs](docs/imagens/v0.5-m39-o-projeto-na-sala.png)

*A v0.5, em construção: quatro devs, um por laboratório, desenham o mesmo projeto antes do plano. A última versão publicada é a [v0.4.0](docs/versoes/v0.4.0.md), e o que falta para a próxima está em [v0.5](#v05--o-escritório-que-trabalha-sozinho-em-construção).*

Cada mundo é um **cartucho** (fazenda, estúdio, vilarejo…) rodando sobre um **kernel** genérico. O kernel conhece a "física" de um mundo simulado: tempo, espaço, entidades, itens, necessidades, ações e regras. Isso inclui **regras ocultas**, que os agentes precisam descobrir observando o mundo.

Projeto pessoal de aprendizado, construído em público com a ajuda do Claude Code e documentado passo a passo.

## Versões

Cada versão responde a uma pergunta. Quatro estão publicadas, e a quinta está em construção. As publicadas têm notas, critérios de aceite conferidos e os números da construção; cada marco teve um plano aprovado antes do código.

### v0.1.0 — Fazenda do Camps (12/out/2026)

A pergunta: **a arquitetura orientada a eventos, com módulos totalmente independentes, funciona e aguenta rodar dias seguidos?** Sim: 30 dias simulados em 35 s, determinística, e voltando de um `kill -9` sem perder nem repetir eventos. Um avatar, nenhum LLM; controladores humano, script e replay.

![A Fazenda do Camps no dia 5, na visão do operador: o fazendeiro-script cuida dos canteiros do oeste e do leste, e as métricas mostram 12 colheitas no leste contra 8 no oeste](docs/imagens/v0.1.0-fazenda-do-camps.png)

[Notas](docs/versoes/v0.1.0.md) · [critérios de aceite](docs/aceite-v0.1.md) · [a v0.1 em números](docs/diario/README.md#a-v01-em-números) · [escopo](docs/arquitetura/escopo-v0.1.md)

| Marco | Entrega | Situação |
|---|---|---|
| M0: fundação | monorepo, contratos, codegen, CI | concluído em 11/out/2026 |
| M1: kernel sem barramento | modelo de mundo, relógio, ações, regras, cartuchos `farm` e `farm_camps` | concluído em 11/out/2026 |
| M2: durabilidade | NATS, outbox, arquivo JSONL, snapshots, retomada | concluído em 11/out/2026 |
| M3: controladores headless | percepção, fazendeiro-script, replay, modo máximo | concluído em 11/out/2026 |
| M4: UI de depuração | gateway WebSocket, canvas, visões jogador e operador, controles do relógio | concluído em 12/out/2026 |
| M5: controlador humano | clicar para mover, menu de ações, assumir e devolver a posse | concluído em 12/out/2026 |
| M6: renderer Phaser | arte LPC, mapa visual, o Camps animado, retrato e créditos | concluído em 12/out/2026 |
| M7: fechamento | métricas da bíblia no painel do operador, critérios de aceite | concluído em 12/out/2026 |

### v0.2.0 — A possessão (21/out/2026)

A pergunta: **um LLM consegue viver na fazenda, prosperar e descobrir sozinho a regra oculta do rio?** Viver e prosperar, sim: o Haiku com memória passou o fazendeiro-script na fazenda 1, e o Opus fez cinco vezes as moedas do script na Fazenda Boa Vista, onde as escolhas custam. Descobrir, não: nenhum controlador achou a regra do rio. Cerca de US$ 47 de API na versão inteira.

![A Fazenda Boa Vista no dia 5, na visão do operador, com o Haiku no Camps: a intenção de cada ação e o caderno com o resumo da noite, o plano e as crenças com a confiança](docs/imagens/v0.2.0-fazenda-boa-vista.png)

[Notas e os marcos um a um](docs/versoes/v0.2.0.md) · [critérios de aceite](docs/aceite-v0.2.md) · [a v0.2 em números](docs/diario/README.md#a-v02-em-números) · [plano macro](docs/planos/v0.2-macro.md) · relatórios da arena: [M12](docs/arena/2026-10-19.md) e [M14](docs/arena/2026-10-20.md)

| Marco | Entrega | Situação |
|---|---|---|
| M8: mundo pronto para o LLM | o agente enxerga o mapa, percepção por deltas, fome e vigília com custo | concluído em 17/out/2026 |
| M9: porta de modelo e orçamento | `ModelPort`, eventos das chamadas, teto de custo que pausa o mundo, respostas gravadas para testes | concluído em 18/out/2026 |
| M10: o controlador LLM | o Camps decide pela percepção e pelo catálogo de ações, com um cartão de identidade | concluído em 18/out/2026 |
| M11: memória baseline | registrar, lembrar e refletir; crenças com confiança e origem | concluído em 19/out/2026 |
| M12: a arena | script × Haiku sem memória × Haiku com memória, 30 dias lado a lado, com o custo e quem descobriu o leste | concluído em 19/out/2026 |
| M13: a Fazenda Boa Vista | um segundo mundo em que as escolhas custam: sete culturas, canteiros cavados, ferramentas com peso, mercado, fogão, validade; o fazendeiro-script 2 | concluído em 20/out/2026 |
| M14: a segunda rodada da arena | script 2 × Haiku × Sonnet × Opus na Boa Vista, com teto por corrida | concluído em 20/out/2026 |
| M15: fechamento | critérios de aceite, diário e a tag `v0.2.0` | concluído em 21/out/2026 |

### v0.3.0 — A fazenda sofisticada (14/nov/2026)

A pergunta: **num mundo maior, com estações, encomendas e regras escondidas em lugares que pedem exploração, quem aprende o mundo e lucra com o que aprendeu: um modelo, um script que faz experimentos ou um humano? E quanto vale aprender?** Aprender e lucrar saíram separados. O fazendeiro-script 3 achou as regras com estatística e não lucrou com elas; os modelos grandes capturaram até metade do valor de saber jogando a economia visível, sem descobrir a regra da água; o humano, que sabia as regras, foi ao lugar certo e não fez caixa. No mapa d, saber valia 1.028 moedas no ano. Cerca de US$ 266 de API na versão inteira, quase tudo na terceira arena.

![A Fazenda Morada do Sol no dia 10, no verão, no modo de assistir: o ano do Opus 5.5 no mapa d, com o caderno da noite, o plano e as crenças; numa delas, os canteiros que ele escolheu valem por ficar perto do poço, da cama e do quiosque, e não pela água](docs/imagens/v0.3.0-fazenda-morada-do-sol.png)

[Notas e os marcos um a um](docs/versoes/v0.3.0.md) · [critérios de aceite](docs/aceite-v0.3.md) · [a v0.3 em números](docs/diario/README.md#a-v03-em-números) · [plano macro](docs/planos/v0.3-macro.md) · relatórios da arena: [M19](docs/arena/2026-10-25.md), [os ajudantes](docs/arena/2026-10-26.md) e [a terceira arena](docs/arena/m21-terceira-energia.md)

| Marco | Entrega | Situação |
|---|---|---|
| Antes do M16: a rodada do humano da v0.2 | o usuário joga a Boa Vista com a seed da rodada do M14 | saiu: a partida no mapa d da Morada a substituiu (plano do M21, §10) |
| M16: a Fazenda Morada do Sol | o cenário novo com o mapa maior e a câmera que rola, canteiros sem teto, o ano acelerado com as quatro estações, as regras ocultas novas, a arte | concluído em 23/out/2026 ([plano](docs/planos/m16-morada-do-sol.md), ADR-0067, [bíblia](docs/arquitetura/fazenda-morada-do-sol-biblia.md)) |
| M17: ver e assistir | a névoa, a noite e a lanterna; a visão arena, com as corridas ao vivo e gravadas; os menus do humano | concluído em 24/out/2026 ([plano](docs/planos/m17-ver-e-assistir.md), ADR-0068) |
| M18: a economia | um módulo de economia reaproveitável: oferta e demanda, encomendas com prazo, a feira, processamento, clima | concluído em 24/out/2026 ([plano](docs/planos/m18-a-economia.md), ADR-0069) |
| M19: os controladores e a medição | o fazendeiro-script 3, o oráculo, o caderno de campo, a prova do mundo e o juiz, as variantes do mapa | concluído em 25/out/2026 ([plano](docs/planos/m19-os-controladores-e-a-medicao.md), ADR-0070, [a rodada de verificação](docs/arena/2026-10-25.md)) |
| M20: os ajudantes | vários avatares; cinco personagens contratáveis, cada um com a sua ficha; a visão do jogador pela percepção do avatar | concluído em 26/out/2026 ([plano](docs/planos/m20-os-ajudantes.md), ADR-0072, ADR-0073: nesta Morada o ajudante não paga, e virou um teste de julgamento) |
| M21: a terceira arena | a rodada do humano da v0.3; Claude, script 3 e oráculo; depois GPT e Gemini | concluído em 12/nov/2026 ([plano](docs/planos/m21-a-terceira-arena.md), ADR-0074, [o relatório](docs/arena/m21-terceira-energia.md): ninguém achou a água pela causa, e os maiores capturaram metade do valor de saber jogando a economia visível) |
| M22: fechamento | critérios de aceite, o Astra consertado, diário, notas e a tag `v0.3.0` | concluído em 14/nov/2026 ([plano](docs/planos/m22-o-fechamento-da-v0.3.md), ADR-0076) |

### v0.4.0 — O escritório que constrói a si mesmo (6/dez/2026)

A pergunta: **um dev de IA, morando num escritório do Campsverso, consegue construir as próprias ferramentas e partes do próprio mundo, pedido a pedido, com o gerente humano no portão? E quanto mudam o resultado, o custo e o tempo conforme as ferramentas que ele tem?** Sim, quando o pedido é pequeno e o humano fica no portão. Três devs, o Tiago com o Claude Opus no Claude Code, o Kenji com o GPT-6.2 Astra no Codex e a Lívia com o Gemini 4 Neon no Antigravity, cada um num computador só dele, fizeram seis ferramentas, uma por marco, e cada uma foi usada no marco seguinte. Eles abrem PRs no GitHub, o humano mescla, e o escritório troca sozinho para a versão que eles escreveram. Quando um dev tem uma dúvida, levanta a mão, e a pergunta chega ao nosso celular. As ferramentas novas mudaram mais o custo e o jeito de trabalhar do que o resultado, e o que mais custou foi deixar dois agentes conversando sem trava. A versão toda custou uns US$ 58 de API.

![O escritório do Campsverso na v0.4.0, no sandbox do demo, sem modelo: um "Para todos" com o pedido "O relógio da copa" está em "Fazendo" com os três devs, o Tiago, o Kenji e a Lívia, cada um com a sua ficha no quadro; na sala, as mãozinhas levantadas e o gerente Camps diante do quadro de cortiça; na conversa, a pergunta do Tiago, "o relógio mostra os segundos?", com os dois botões e o que ele faz se ninguém responder. Na bancada, os três robôs que os devs fizeram: o testador, o briefing e o telefone](docs/imagens/v0.4.0-o-escritorio.png)

[Notas e os marcos um a um](docs/versoes/v0.4.0.md) · [critérios de aceite](docs/aceite-v0.4.md) · [a v0.4 em números](docs/diario/README.md#a-v04-em-números) · [plano macro](docs/planos/v0.4-macro.md) · as comparações: [o nosso harness e o Claude Code](docs/arena/m26-as-maos.md), [os sistemas](docs/arena/m27-os-sistemas.md) e [o telefone](docs/arena/m29-o-telefone.md) · a tela de cada marco nos [prints da evolução](docs/imagens/README.md)

| Marco | Entrega | Situação |
|---|---|---|
| M23: o escritório | o gênero `office` e o cenário `office_campsverso` em tempo real; o andar sem pulo e o passo de tela; o gerente que o humano assume, com a fala; o pedido no quadro; o dev-script e o vigia; a arte LPC | concluído em 15/nov/2026 ([plano](docs/planos/m23-o-escritorio.md), ADR-0078 e ADR-0079) |
| M24: o dev pensa e cria | a mente com rotina no dev, a oficina isolada, a entrega num patch que o humano aplica, a copa e as pausas, o tick de 250 ms, a arte nova do escritório e o testador como o primeiro robô | concluído em 20/nov/2026 ([plano](docs/planos/m24-o-dev-pensa-e-cria.md), ADR-0080 a ADR-0082) |
| M25: o ciclo fecha | o PR aberto pelo dev e mesclado só pelo humano, o revisor de outra família, o auto-update do escritório vivo, o briefing como a segunda criação, a convocação fora do expediente, a tela retrô e a luz | concluído em 21/nov/2026 ([plano](docs/planos/m25-o-ciclo-fecha.md), ADR-0083, ADR-0086, ADR-0087, ADR-0088) |
| M26: o Claude Code | as mãos do dev: o nosso harness ou o Claude Code, escolhidos na prancheta com o modelo; o cercado e a porta das mãos; a comparação das duas mãos; acompanhar o dev pela tela da sessão; e o conector do Codex como a criação | concluído em 22/nov/2026 ([plano](docs/planos/m26-o-claude-code.md), ADR-0089, ADR-0090, ADR-0091) |
| As telas do Claude Design | o gerente Camps, de blazer, e o dev Tiago; o monitor maior com o relógio de 7 segmentos e os retratos; as fichas quadradas e a ficha aberta; a tela do dev em fósforo verde; o menu, os comandos e os créditos; a fila | feito ([plano](docs/planos/as-telas-do-claude-design.md), ADR-0092) |
| M27: o Codex e o Kenji | a porta das mãos em três línguas e o Codex; o Kenji, o segundo dev, e qualquer dev com qualquer sistema; o "Para quem" e o "Para todos" na prancheta; a conversa com ações; a rede fechada das mãos; arquivar o pedido; a comparação entre sistemas; e a receita do computador do dev como a criação, o primeiro "Para todos" de verdade | concluído em 28/nov/2026 ([plano](docs/planos/m27-o-codex-e-o-antigravity.md), ADR-0093, ADR-0095, [a comparação](docs/arena/m27-os-sistemas.md)) |
| M28: o computador do dev | um computador só de cada dev, um contêiner do Docker sem internet, com o repositório, as ferramentas da receita e as sessões dos harnesses; a reforma do escritório; a Lívia e o Antigravity; o mundo 04 com os três devs; e o telefone sem a linha como a criação | concluído em 4/dez/2026 ([plano](docs/planos/m28-o-computador-do-dev.md), ADR-0096, ADR-0097) |
| M29: o telefone | a mão levantada: o dev pergunta, e o gerente leva a pergunta ao celular pelo Telegram quando não está na sala; a mente do gerente, que responde pelo quadro ou liga; as cotas, o fusível e o registro de cada trava contra um laço; os comandos da rua (`/abrir`, `/fechar`, `/parar`, `/estado`); e o robô `resumo` como a criação, que manda o resumo do dia às 18:00 | concluído em 6/dez/2026 ([plano](docs/planos/m29-o-telefone.md), ADR-0098, [o relatório](docs/arena/m29-o-telefone.md)) |
| M30: o fechamento | os critérios de aceite, os soaks no código final, as notas e a tag `v0.4.0` | concluído em 6/dez/2026 ([plano](docs/planos/m30-o-fechamento-da-v0.4.md), ADR-0099) |

### v0.5 — O escritório que trabalha sozinho (em construção)

A pergunta: **o escritório recebe um requisito de uma página e entrega sozinho um projeto, rodando? E o que precisa existir para ele trabalhar por dias sem ninguém na operação?** O humano fica no começo (o requisito), nas dúvidas (o telefone) e no fim (a promoção). O `main` continua só dele.

O escritório já fez dois projetos inteiros. O ensaio, a tela da ficha, em 24 e 25/dez, levou 12 pedidos e US$ 20,62, precisou de ajuda no trabalho e ficou no nível N1 de autonomia. **O exame, os ajustes da ficha, em 26/dez, chegou ao N3, a meta da versão:** 5 pedidos em menos de duas horas, US$ 6,60 de um teto de US$ 10, o plano aprovado pelo telefone e ninguém de fora mexendo no trabalho.

[Rascunho das notas](docs/versoes/v0.5.0.md) · [critérios de aceite, com o estado de cada um](docs/aceite-v0.5.md) · [plano macro](docs/planos/v0.5-macro.md) e [ADR-0101](docs/decisoes/0101-decisoes-do-plano-macro-da-v0-5.md) · as provas: [a decisão do gerente](docs/arena/m35-a-decisao-do-gerente.md), [as perguntas do FOS 9000](docs/arena/m36-as-perguntas-do-fos.md), [a abertura](docs/arena/m37-a-abertura.md), [os perfis dos devs](docs/arena/m38-os-perfis.md), [o ensaio](docs/arena/m39-o-ensaio.md) e [o exame](docs/arena/m39-o-exame.md)

**Em 26/dez/2026:** dos nove marcos, três estão concluídos (✅), cinco estão construídos e esperam uma prova ou o fechamento (🟡), e o último está em andamento (🔵).

| Marco | Entrega | Situação | O que falta |
|---|---|---|---|
| M31: a base | o registro de tudo o que vem de fora e o `make dependencias`; os avisos de segurança do GitHub; a instalação pelo README, escrita para um agente, com o `make conferir` | ✅ concluído em 13/dez/2026 ([plano](docs/planos/m31-a-base.md), ADR-0102) | nada; a prova da instalação numa máquina limpa foi para a v0.6 (ADR-0116) |
| M32: o escritório que não para | o pedido que atravessa várias sessões, com uma nota de passagem; o detector de trava, sem modelo; os freios do gerente; o Mac que dorme e acorda; o supervisor que sobe com o login; o teto que pausa e avisa | 🟡 construído em 13/dez/2026 ([plano](docs/planos/m32-o-escritorio-que-nao-para.md), ADR-0103) | a semana sem reinício à mão, de 28/dez a 4/jan |
| M33: as pessoas e as portas | o login, os papéis decididos no servidor, a rede de casa só por HTTPS e um assento por vez para o gerente | 🟡 construído em 15/dez/2026 e ligado no escritório vivo em 16/dez ([plano](docs/planos/m33-as-pessoas-e-as-portas.md), ADR-0104) | o iPhone, e dois logins ao mesmo tempo mais o de convidado |
| M34: a ficha | um dado por pessoa do mundo, com a mente, as mãos, as permissões, a alçada e os limites; o kernel recusa o que ela não dá | ✅ concluído em 16/dez/2026 ([plano](docs/planos/m34-a-ficha.md), ADR-0105) | nada |
| M35: o projeto | o plano como dado e o ramo do projeto; a entrega que entra sozinha por quatro travas (o CI, a constituição, o revisor de outra família e o aceite do gerente); a homologação num contêiner; o PR final, que só o humano mescla; o teto por projeto | 🟡 construído em 19/dez/2026, com o primeiro projeto em 24 e 25/dez ([plano](docs/planos/m35-o-projeto.md), ADR-0106) | o fechamento; o nível de autonomia saiu no exame, o N3. O gerente chamar um dev sozinho, fora do expediente, só rodou nos testes |
| M36: o FOS 9000 | a memória da organização numa sala do escritório: guarda documentos, decisões e regras, e responde com as fontes conferidas por código; nada entra sem um humano aprovar | 🟡 construído em 20/dez/2026 ([plano](docs/planos/m36-o-fos-9000.md), ADR-0107), com 39 de 40 na prova | três usos de verdade: um arquivo carregado, uma regra da casa e um dev que pergunte no meio de um pedido ([o dos bonecos](docs/planos/m39-pedido-dos-bonecos.md)) |
| M37: a reunião e a meta | o projeto que começa num texto livre; a reunião dos devs, com até cinco perguntas ao dono; a especificação; o plano que cobre cada história; o mural e as telas do projeto | 🟡 construído em 20/dez/2026, com a primeira abertura de verdade em 24/dez ([plano](docs/planos/m37-a-reuniao-e-a-meta.md), ADR-0108) | o fechamento; a reunião de rota só rodou nos testes |
| M38: a equipagem | quatro devs, um por laboratório: o Tiago (Anthropic), o Rafael (OpenAI), a Lívia (Google) e a Mei (DeepSeek); cada um com um perfil de planejar e outro de executar, escolhidos numa prova; o desenho antes do plano | ✅ concluído em 23/dez/2026 ([plano](docs/planos/m38-a-equipagem.md), ADR-0110) | nada; o lote da noite foi adiado |
| M39: o exame e o fechamento | o ensaio, com a tela da ficha; os consertos dele; o exame, com os ajustes da ficha; as provas da versão inteira e a tag `v0.5.0` | 🔵 em andamento: o ensaio terminou em 25/dez/2026, e o exame passou em 26/dez, com o N3 ([plano](docs/planos/m39-o-exame-e-o-fechamento.md), [a nova meta](docs/planos/m39-a-nova-meta.md), ADR-0109, ADR-0112 e ADR-0114) | os testes longos no código final e os fechamentos ([ADR-0119](docs/decisoes/0119-o-fechamento-enxuto-da-v0-5.md)). A tag, a partir da semana de 5/jan |

## A seguir: v0.6

A v0.6 abre com **os conectores**: o escritório inteiro com uma conta só, a assinatura que a pessoa já paga (o ChatGPT, o Claude ou outra), ao lado da chave de API ([plano](docs/planos/v0.6-os-conectores.md), [ADR-0117](docs/decisoes/0117-os-conectores.md)). Junto vem **o escritório de cada um**: outra pessoa sobe o escritório vivo dela sem tocar no código, com o repositório dela ou sem GitHub, e continua recebendo as versões novas ([plano](docs/planos/v0.6-o-escritorio-de-cada-um.md), [ADR-0118](docs/decisoes/0118-o-escritorio-de-cada-um.md)). O código começa depois da tag da v0.5. Depois deles vem o Camps Research Studio, o primeiro cartucho novo feito pelo escritório. O estúdio do podcast, que a [ADR-0064](docs/decisoes/0064-a-v0-3-e-a-fazenda-sofisticada.md) punha na v0.5, fica para mais adiante.

## Como funciona

```mermaid
flowchart LR
    cart["Cartuchos<br/>farm → farm_camps → farm_boavista → farm_morada_do_sol<br/>office → office_campsverso"] -. "dados, ações e regras" .-> kernel
    libs["Bibliotecas que o cartucho escolhe<br/>economy e climate"] -. "mercado, encomendas, clima" .-> cart
    kernel["Kernel<br/>o único que escreve o mundo"] -- "eventos" --> nats[("NATS JetStream")]
    nats -- "comandos" --> kernel
    nats -- "world e agent" --> percepcao["Percepção"]
    percepcao -- "a foto ou o delta de cada avatar" --> nats
    nats -- "chamadas de modelo (observer)" --> guarda["Guarda de orçamento"]
    guarda -- "pausa o mundo no teto" --> nats
    nats -- "foto ou delta" --> runner["Controladores<br/>scripts, ajudantes, replay e a mente (LLM)"]
    runner -- "propõe ações" --> nats
    runner -- "pela ModelPort, medida e gravada" --> api[("API da Anthropic<br/>e OpenRouter")]
    runner -- "as mãos do dev (HandsPort)" --> maos["Mãos<br/>o nosso harness, o Claude Code ou o Codex"]
    maos -- "docker exec" --> pc[("Computador do dev<br/>um contêiner sem internet")]
    nats -- "a entrega" --> codehost["Codehost"]
    codehost -- "abre o PR" --> gh[("GitHub")]
    gh -- "o PR mesclado e o CI verde" --> supervisor["Supervisor<br/>o escritório vivo"]
    supervisor -. "testa numa cópia e troca a versão" .-> kernel
    nats -- "tudo" --> arquivador["Arquivador"] --> arquivo[("Arquivo JSONL")]
    nats -- "estado e eventos" --> gateway["Gateway"]
    gateway -- "comandos do humano" --> nats
    gateway <-->|"WebSocket"| tela["Tela (Phaser)<br/>jogador, operador e arena"]
```

- **O kernel é o único que escreve o mundo.** Controladores (o humano, o script, o replay e, desde a v0.2, um LLM) só propõem ações; o kernel valida, aplica e publica os fatos.
- **Tudo passa pelo barramento como evento,** com um contrato (JSON Schema) para cada tipo. Os serviços não importam o código uns dos outros.
- **A visibilidade é garantida pelas permissões do NATS.** Os efeitos da regra oculta são eventos `internal`, que os controladores não conseguem assinar.
- **O cartucho traz o mundo:** culturas, preços, ações, menus, métricas, mapa e arte. O kernel só conhece a física genérica (tempo, espaço, itens, necessidades, ações e regras).
- **A arena roda o mesmo kernel, a mesma mente e a mesma porta de modelo em processo,** sem barramento: o mundo espera cada resposta do modelo, e cada corrida tem o seu teto de custo (ADR-0061).
- **A economia e o clima são bibliotecas** (`libs/economy`, `libs/climate`) que cada cartucho escolhe usar; o kernel não as importa (ADR-0069).
- **Vários avatares:** os ajudantes da Morada do Sol entram e saem do mundo, cada um com o seu script, e cada avatar vê só o que está à volta dele (ADR-0072).
- **O escritório tem efeitos fora do mundo** (v0.4). A entrega do dev vira um PR no GitHub pelo `codehost`, e só o humano mescla. O `supervisor` testa a versão nova numa cópia, troca o escritório vivo quando o CI fica verde e volta atrás se ela falhar (ADR-0083).
- **As mãos do dev ficam atrás de uma porta** (ADR-0089): o nosso harness, o Claude Code ou o Codex, com as chaves de API sempre no Mac. Desde o M28, cada dev programa num computador só dele, um contêiner do Docker sem internet, que liga quando o dev chega e desliga quando ele vai embora (ADR-0096).
- **Um projeto anda sem o humano até a porta** (v0.5). As entregas entram no ramo do projeto por quatro travas, e o supervisor sobe cada ponta num contêiner sem internet, roda os testes da tela e manda a foto ao telefone; o `main` continua só do humano (ADR-0106).

## Para instalar com um agente

Esta seção foi escrita para um agente de programação (o Claude Code, o Codex ou outro) instalar o Campsverso com você, passo a passo; dá para segui-la à mão também. Funciona no Mac (Apple Silicon) e no Linux (x86).

**Regras para o agente:**
- **Nunca leia o `.env`** nem peça uma chave no chat. Quando um passo diz **passo seu**, pare, diga à pessoa o que fazer e onde, e espere ela avisar que fez.
- **Peça permissão antes de cada download ou instalação** (o uv, o pnpm, o Homebrew, o Colima, a imagem do computador do dev) e **antes de cada gasto** (o nível 2 chama uma API paga).
- **Confira cada passo** com o comando que ele traz e compare com a saída esperada. Se não vier, rode `make conferir`: ele diz o que falta e o conserto, sem rede e sem mostrar nenhum valor.
- **Não rode o `make escritorio`** (o nível 4) sem a pessoa pedir.

### Nível 1: sem chave nenhuma

1. **O uv 0.13.13** ([docs.astral.sh/uv](https://docs.astral.sh/uv/getting-started/installation/)). Confira: `uv --version` mostra `uv 0.13.13`. O uv baixa o Python 3.14 sozinho.
2. **O pnpm 12.27.0** ([pnpm.io/installation](https://pnpm.io/installation)). Confira: `pnpm --version` mostra `12.27.0`. O pnpm baixa o Node 24 fixado no projeto.
3. **`make setup`:** as dependências do Python e do TypeScript, e o nats-server com a versão e o hash conferidos. Baixa da internet. Termina sem erro.
4. **`make secrets`:** cria o `.env` com as senhas locais do NATS (geradas aqui, com o `openssl`) e as linhas das chaves comentadas. Não precisa abrir o arquivo.
5. **`make ui-build`:** a tela compilada.
6. **`make conferir`:** a primeira linha diz `nível 1, sem chave nenhuma: pronto`.
7. **`make check-rapido`:** lint, tipos e testes, em uns 2 minutos. A última linha diz `make check-rapido: verde.`
8. **`make sandbox MUNDO=office-campsverso-demo`:** o escritório de demonstração a 72×, com os três devs no dev-script, sem modelo. Ele imprime `operador: http://127.0.0.1:8765/?view=operator`; abra no navegador. `Ctrl+C` para.

### Nível 2: com um modelo

1. **Passo seu:** criar uma chave de API na [Console da Anthropic](https://console.anthropic.com/), com um limite de gasto lá, e escrevê-la no `.env`, na linha `ANTHROPIC_API_KEY=`. As outras chaves (a OpenRouter, a OpenAI e o Google AI Studio) são opcionais; o `.env.example` diz para que serve cada uma.
2. **`make conferir NIVEL=2`:** diz `nível 2, com um modelo: pronto`.
3. **`make llm-smoke`** (com o ok da pessoa: centavos): uma chamada ao Haiku, medida, com os tokens e o custo impressos.
4. **`make sandbox MUNDO=office-campsverso-demo MENTE=tiago_escritorio`** (com o ok: cada pedido do Tiago custa centavos): o Tiago trabalha com o modelo.

### Nível 3: o computador do dev

Cada dev programa num contêiner do Docker sem internet (ADR-0096).
1. **No Mac:** o Colima e o comando do Docker (`brew install colima docker`, com o ok), e a máquina dele: `colima start --profile campsverso --cpu 6 --memory 8 --mount none`. **No Linux:** o Docker Engine.
2. **`make computador-imagem`:** a imagem, gerada da receita (`tools/computador/receita.yaml`). Baixa da internet, uma vez.
3. **`make conferir NIVEL=3`:** diz `nível 3, o computador do dev: pronto`.
4. **`make ensaio-maos COMPUTADOR=1`:** o Claude Code e o Codex de verdade, no contêiner, diante de um modelo falso local. Sem custo.

### Nível 4: o escritório vivo

O escritório vivo precisa de um GitHub App instalado num repositório, de um bot do Telegram e de um mundo próprio em `config/worlds/`. Hoje os mundos 02 a 06 são deste escritório, com o nosso App e o nosso repositório; o escritório vivo de outra pessoa chega na v0.6 ([plano](docs/planos/v0.6-o-escritorio-de-cada-um.md)). O `make conferir NIVEL=4` mostra a lista que o supervisor confere antes de subir.

O supervisor sobe numa aba do terminal (`make escritorio`) ou como serviço do usuário, que sobe com o login e volta sozinho se cair: `make escritorio-instalar` (no Mac, um agente do `launchd`; no Linux, a unidade do `systemd` do usuário; sem `sudo`). Pare antes o supervisor da aba do terminal. `make escritorio-instalar SECO=1` só mostra o arquivo, os logs ficam em `../campsverso-vivo/logs`, e `make escritorio-remover` tira o serviço. Uma configuração errada (o mundo, a chave do App) faz o serviço sair e ficar parado: o motivo está no log.

#### A rede de casa: o tablet e o celular

Desligada por padrão. Ligada (`gateway.lan: true` no ambiente), o gateway escuta também na rede de casa, na porta 8766, só por HTTPS (o TLS 1.3, e nenhuma versão abaixo dele) e só com o login; sem um dos dois, ele não sobe e diz o motivo. O endereço `127.0.0.1:8765` continua igual, para o supervisor e a tela do Mac.

1. **As pessoas** (passo seu): `make secrets` põe a chave da sessão no `.env`, e `make pessoa QUEM=<login> PAPEL=<papel>` cria cada pessoa, pedindo a senha no terminal. Os papéis: `owner`, `operator`, `player` e `guest` (só assiste).
2. **O certificado:** `make certificado` cria, em `privado/certificado/` (fora do git), uma autoridade nossa e o certificado do gateway, para o nome do Mac na rede (`<nome>.local`) e o endereço dele. A autoridade só assina esse nome e os endereços da rede de casa (as restrições de nome do X.509): se a chave dela vazar, ela não assina um site da internet. O certificado vale um ano, e o `make conferir NIVEL=4` avisa um mês antes; rodar de novo renova pela mesma autoridade, sem mexer nos aparelhos.
3. **A autoridade no aparelho** (opcional, passo seu): só o `privado/certificado/autoridade.crt` sai do Mac; as chaves, nunca.
   - **Sem ela,** o navegador avisa uma vez que a conexão não é particular, e é só seguir em frente (no Chrome, "Avançado" e "Continuar"; no Safari, "Mostrar detalhes" e "visitar este site"). A conexão continua cifrada, mas o aparelho não distingue o Mac de um impostor na mesma rede: serve em casa, não num Wi-Fi público. A conferir no iPhone: se o Safari, depois do aviso, abre o WebSocket da tela.
   - **Com ela,** o cadeado aparece sem aviso, e o aparelho confere que é o Mac.
   - **iPhone e iPad:** mande o arquivo para o aparelho (pelo AirDrop ou por e-mail para você mesmo) e abra-o: o iOS diz "Perfil transferido". O perfil aparece no topo dos Ajustes (ou em **Ajustes > Geral > VPN e Gerenciamento de Dispositivo**), onde se instala. Só depois de instalado, em **Ajustes > Geral > Sobre > Certificados Confiáveis** (no fim da tela Sobre), ligue a autoridade do Campsverso em **Ativar Confiabilidade Total para Certificados Raiz** ([a ajuda da Apple](https://support.apple.com/pt-br/102390)).
   - **Android:** em **Configurações > Segurança e privacidade > Mais configurações de segurança > Criptografia e credenciais > Instalar um certificado**, escolha o certificado de CA e o arquivo ([a ajuda do Pixel](https://support.google.com/pixelphone/answer/2844832?hl=pt-BR); os nomes mudam de um fabricante para outro). No Samsung (conferido num Galaxy S24): **Configurações > Segurança e privacidade > Mais configurações de segurança > Armazenamento de credenciais > Instalar do armazenamento do aparelho > Certificado CA**; ele avisa que a privacidade fica em risco, pede a biometria e abre o armazenamento interno, onde está o arquivo baixado.
4. **No escritório vivo,** o login e a rede de casa ficam no `estado.json` do supervisor, como as mentes. Com o serviço: `make escritorio-remover`, depois `make escritorio LOGIN=sim REDE=sim LEMBRAR=1` (só anota e sai) e `make escritorio-instalar`. O supervisor confere a chave da sessão, o arquivo das pessoas e o certificado antes de subir cada versão. `LOGIN=nao` desliga.
5. **Entrar:** no aparelho, `https://<nome>.local:8766/`, com o login e a senha. No celular, o toque longo (meio segundo com o dedo parado) é o botão direito: abre o menu de ações.

## Como começar

Para instalar, veja a seção anterior. Requisitos: [uv](https://docs.astral.sh/uv/) e [pnpm](https://pnpm.io/). O uv instala o Python 3.14; o pnpm usa o Node 24 fixado no projeto.

```bash
make setup   # dependências Python e TypeScript, e o nats-server com versão fixa
make check   # lint, tipos, testes, arquitetura e contratos
make sandbox # um mundo descartável com tudo ligado; a UI fica em http://127.0.0.1:8765/?view=operator
make sandbox MUNDO=farm-boavista-01 # o mesmo, na Fazenda Boa Vista
make sandbox MENTE=camps            # o LLM assume o Camps (precisa de ANTHROPIC_API_KEY no .env)
make sandbox MUNDO=farm-morada-do-sol-01  # a Fazenda Morada do Sol (v0.3), com a névoa, a noite e a lanterna
make jogar   # o sandbox de quem joga: começa pausado e a tela do jogador assume o Camps; RETOMAR=data/sandbox/<pasta> continua
make sandbox MUNDO=office-campsverso-demo  # o escritório a 72×, na planta com a sala do FOS 9000: três devs com o dev-script, sem modelo
make escritorio     # o escritório vivo, em tempo real, sob o supervisor; entre como o gerente em http://127.0.0.1:8765/?assumir=1
make escritorio-instalar  # o mesmo, como serviço do usuário (launchd no Mac, systemd no Linux): sobe com o login e volta se cair
make pessoa QUEM=ana PAPEL=player  # uma pessoa que entra no escritório, com a senha pedida no terminal
make certificado    # a rede de casa: a autoridade local e o certificado do gateway, em privado/certificado
make travas MUNDO=office-campsverso-06  # as travas do telefone e das mentes por dia, lidas do arquivo
make run     # o mundo oficial: NATS, kernel, percepção, fazendeiro-script, arquivador, gateway e guarda de orçamento
make stop    # derruba o NATS
make ui      # a UI em modo desenvolvimento (Vite), ligada ao gateway do run ou do sandbox
make ui-e2e  # a tela num navegador de verdade (Playwright), com servidores próprios: a fazenda 1, a Morada do Sol e uma rodada sintética da arena
make mapa-visual    # regrava o mapa visual da fazenda a partir do mapa lógico
make soak DAYS=30   # 30 dias simulados em modo máximo, com processos e NATS próprios
make sessoes MARCO=M6   # tempo e tokens do Claude Code por marco, em docs/custos/
make metrics        # métricas do mundo a partir do arquivo de eventos
make percepcao      # fotos e deltas da percepção por dia, em bytes e tokens estimados (ADR-0056)
make llm-smoke      # uma chamada real pela porta de modelo, medida e publicada pelo contrato (ADR-0058)
make fita DIAS=2    # grava em processo a fita de teste do controlador LLM, chamando a API (ADR-0059)
make corrida DIAS=7 # N dias em processo com a mente sobre a API, com ou sem memória (ADR-0060); CARTUCHO=farm_morada_do_sol na fazenda 3
make arena DIAS=30  # as corridas da arena em data/arena/ (ADR-0061); RODADA=boavista é a segunda rodada, com Sonnet e Opus (ADR-0063)
make juiz PASTA=data/arena/<rodada>  # o juiz das crenças (ADR-0070): a causa, só o lugar ou não, por regra oculta
make arena-report   # o relatório da arena em docs/arena/
make arena-humano SANDBOX=data/sandbox/<pasta>  # a sua partida no sandbox como mais uma corrida da rodada
make assistir PASTA=data/arena/<rodada>  # as corridas de uma rodada na tela, ao vivo ou gravadas: http://127.0.0.1:8765/?view=arena
make help    # todos os alvos
```

O `make run` gera as senhas locais do NATS em `.env`, fora do git. O mundo fica em `data/farm-camps-01/` (estado e snapshots) e o histórico de eventos em `data/archive/`. A UI abre em `http://127.0.0.1:8765/?view=player` (jogador) ou `?view=operator` (operador, com relógio e linha do tempo). O `make sandbox` faz o mesmo numa pasta própria em `data/sandbox/`, sem tocar no mundo oficial; com `MENTE=camps`, a mente assume o Camps (na Boa Vista, `MENTE=camps_boavista`; precisa de `ANTHROPIC_API_KEY` no `.env`). `MUNDO=farm-boavista-01` escolhe a Fazenda Boa Vista no `sandbox`, no `run`, no `soak`, no `replay` e no `metrics`. Na Morada do Sol, a visão do jogador mostra só o que o Camps vê (a névoa) e quem joga tem o menu da grama, a fila com o shift e o teclado. A economia segue a oferta e a procura: vender muito derruba o preço por dias, comprar muita semente sobe o dela, e o que está fora da estação vale mais; há encomendas no quadro ao lado do quiosque, feira a cada 7 dias na entrada da fazenda, o tacho que faz geleia, molho e farinha, e a previsão do tempo às 18:00, com tempestade e seca. O `make assistir` abre as corridas de uma rodada da arena lado a lado, montadas do arquivo de eventos de cada uma, com a velocidade da reprodução; um clique abre a corrida na visão do operador, só para ler.

Para jogar, clique em "Assumir o Camps". O clique esquerdo anda; o clique direito (no toque, o dedo parado por meio segundo) abre o menu de ações da coisa clicada, ou o do próprio Camps. "Devolver ao script" devolve o controle ao fazendeiro-script.

O mapa é desenhado pelo [Phaser](https://phaser.io/) com pixel art do [Liberated Pixel Cup](https://lpc.opengameart.org/). O link "canvas de depuração" volta ao desenho simples, com ids e rótulos, e o link "créditos" lista os autores de cada peça de arte.

## Documentação

- [Arquitetura](docs/arquitetura/): escopo, bíblia do mundo, contratos de eventos, gestão do tempo, catálogo de eventos e pesquisa de componentes. A ordem de leitura está no escopo.
- [Contratos](contracts/): os JSON Schemas de todos os eventos e comandos (fonte da verdade) e o [changelog](contracts/CHANGELOG.md).
- [Decisões (ADRs)](docs/decisoes/README.md)
- [Referências visuais](docs/design/README.md): as telas propostas da fazenda, do escritório e do estúdio, e o que cada uma ensinou
- [Diário de bordo](docs/diario/)
- [Custos de desenvolvimento](docs/custos/): tempo e tokens do Claude Code por marco

## Licença

O código é [MIT](LICENSE). A arte em `cartridges/*/art/` é CC-BY-SA 3.0 ou GPL 3.0, como as originais do LPC, e exige crédito a cada autor: veja o `CREDITS.csv` de cada pasta.
