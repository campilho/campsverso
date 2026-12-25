# O ensaio: a tela da ficha (24 e 25/dez/2026)

O primeiro projeto de verdade do escritório vivo, o mundo `office-campsverso-06`, da abertura até a homologação final. O plano é o [m39-o-ensaio-da-tela-da-ficha.md](../planos/m39-o-ensaio-da-tela-da-ficha.md), e o requisito é o [m35-requisito-da-ficha.md](../planos/m35-requisito-da-ficha.md). Os números saem do `make medida` (sem modelo) e do arquivo do mundo. As ajudas nossas estão em [intervencoes.yaml](intervencoes.yaml).

**Em uma frase:** os quatro devs fizeram a tela da ficha em 12 pedidos e passaram na homologação final em 23 horas de relógio, gastando US$ 20,62 do teto de US$ 25. O nível foi o N1, porque nós ajudamos uma vez no trabalho (o pedido 8 com o CI vermelho), e o ensaio achou onze defeitos da plataforma. Quatro foram consertados no `main` no meio do ensaio, e o gabarito foi corrigido.

O proprietário mesclou o PR final (o [#25](https://github.com/campilho/campsverso/pull/25)) às 10:35 de 25/dez, e o escritório vivo trocou para ele às 10:56. *Falta:* o proprietário conferir a tela no escritório vivo, por papel, como o requisito pede.

## 1. Os números

| O quê | Quanto |
|---|---|
| Do texto livre à homologação final | 24/dez 10:40 até 25/dez 10:10: 23 h de relógio, umas 11 h de trabalho |
| Pedidos | 12: 4 desenhos, o plano, os 5 do plano e 2 consertos da homologação |
| Sessões das mãos | 25, das quais 18 terminaram prontas |
| Devoluções | 6: 3 pelo gerente de mente, 2 pelo revisor (achados graves) e 1 nossa |
| Homologações | 8: 5 passaram nas pontas do meio, as 2 primeiras finais falharam no gabarito, e a terceira passou |
| CI de um PR de dev | de 12 a 20 min (a mediana, 14 min) |
| Custo do projeto | US$ 20,62 de US$ 25 (a abertura, US$ 0,16; até o plano, US$ 4,17) |
| O nível | **N1**: a devolução do pedido 8 foi nossa |
| Ajudas nossas | 7 escritas à mão; 2 delas mexeram no trabalho (a devolução do pedido 8 e o soltar do pedido 12) |

O calendário saiu do plano: a abertura foi em 24/dez, e o proprietário aprovou o plano no mesmo dia em vez de esperar 4/jan. Os pedidos andaram no expediente de 24/dez e, depois das 18:00, em duas visitas pelo telefone (`/abrir livia`), na noite de 24/dez e na manhã do Natal.

## 2. O caminho

| Hora | O quê |
|---|---|
| 24/dez 10:40 | o proprietário cola o requisito na janela "Projeto" |
| 10:41–10:42 | a reunião de abertura: os quatro devs, nenhuma pergunta; o Rafael acrescenta o operador nos testes e a consulta única das memórias |
| 10:43 | a especificação pelo Rafael (GPT-6.3 Astra, 19 s): 5 histórias, fiel ao requisito, com um critério a mais (a ficha que não carrega explica a falha) |
| 10:47 | o teto de US$ 25 (a sugestão era US$ 41) |
| 10:50–10:54 | os quatro desenhos, um por dev |
| 10:55–10:58 | o plano pelo Rafael (Codex, Astra alto, 151 s): 5 pedidos em fila, cobrindo as 5 histórias |
| 10:59 | o gerente de mente (Fable 5.2) levanta a mão sobre o plano e liga para o proprietário: o caminho do N3. A ligação se perdeu porque o telefone do mundo 06 não estava pareado (conserto 1, abaixo) |
| 11:35 | o proprietário aprova o plano na tela, como gerente |
| 11:35–17:24 | os pedidos 6 a 9 entram no ramo |
| 17:30–19:28 | o pedido 10 (Lívia): o limite de voltas, o 429 do Google, o fim do expediente, a Lívia que vai para casa e, depois de dois consertos nossos, a visita pelo telefone |
| 19:37 e 20:19 | as duas homologações finais falham no gabarito, por culpa nossa; os consertos 11 e 12 nascem sozinhos |
| 20:29 | o crédito pré-pago do Google acaba (402) e a Lívia estaciona o pedido 12 |
| 25/dez 09:02 | o proprietário põe crédito, solta o pedido 12 e chama a Lívia pelo telefone |
| 09:34 | o gerente devolve o pedido 12: separa o que fica do que volta ao português |
| 10:00 | o pedido 12 entra no ramo (ponta `4d83daa`) |
| 10:10 | a homologação final passa, e o PR final #25 abre sozinho |
| 10:35 | o proprietário aprova e mescla o #25; o projeto vira `promoted` |
| 10:56 | o CI do `main` fica verde (20 min), e o escritório vivo troca |

## 3. Por pedido

| Pedido | O quê | Dev | Sessões | Devoluções | Custo | Tempo |
|---:|---|---|---:|---:|---:|---|
| 1–4 | os desenhos | Lívia, Mei, Rafael, Tiago | 5 | 0 | US$ 2,86 | 2 a 6 min cada |
| 5 | o plano | Rafael | 1 | 0 | US$ 1,43 | feito em 25/dez (ADR-0112): o nome leva o dev e a sessão |
| 6 | as consultas e os papéis | Tiago | 3 | 2 | US$ 1,51 | 2 h 20 |
| 7 | abrir pelo retrato | Rafael | 1 | 0 | US$ 1,35 | 24 min |
| 8 | as instruções por conversa | Rafael, depois Mei | 4 | 3 | US$ 1,49 | feito em 25/dez (ADR-0112): o pedido fica estacionado, e nasce uma mão ao proprietário por laboratório |
| 9 | as memórias do dia | Rafael | 1 | 0 | US$ 0,85 | 23 min |
| 10 | conferir no navegador | Lívia | 4 | 0 | US$ 4,52 | feito em 25/dez (ADR-0112): julga de novo quando o gabarito muda ou com o `make homologar` |
| 11 | conserto da homologação | Lívia | 2 | 0 | US$ 2,14 | 33 min |
| 12 | conserto da homologação | Lívia | 4 | 1 | US$ 4,31 | 13 h 40, com a noite estacionado |

**As mãos, por laboratório** (o custo das mãos, sem o gerente e o revisor):

| Dev | Mãos | Sessões (prontas) | Custo |
|---|---|---:|---:|
| Lívia | Antigravity, Gemini 4 Neon alto | 12 (5) | US$ 11,25 |
| Rafael | Codex, GPT-6.2 Sol muito alto; planeja com o GPT-6.3 Astra alto | 5 (5) | US$ 3,92 |
| Tiago | Claude Code, Opus 5.6 médio | 4 (4) | US$ 0,69 |
| Mei | Claude Code, DeepSeek Flash | 4 (4) | US$ 0,09 |

A Lívia custou mais da metade do projeto. Ela fez a parte mais difícil (conferir no navegador e os consertos da homologação), mas metade das sessões dela parou sem terminar: o limite de 80 voltas, o 429 e o crédito do Google. Duas vezes ela estava "aguardando o Playwright em segundo plano", e o Antigravity parece chamar o modelo enquanto espera.

## 4. O que deu certo

- **A abertura** saiu fiel ao requisito, em 2 minutos e por US$ 0,16, sem perguntas desnecessárias.
- **O plano** cobriu as 5 histórias em 5 pedidos, com os acréscimos certos (o 403 com aviso, o "Tentar de novo", o vigia, que também tem ficha). Um defeito: todos os pedidos saíram como `programar`, nenhum como `tela`, embora o mundo dê a função `tela` ao Tiago e à Lívia.
- **O gerente de mente** decidiu bem. Ele achou sozinho a fuga de caminho com `.` e `..` no pedido 6, e, no pedido 12, separou o conserto que vale da tela que piorou e pediu de volta os nomes em português.
- **O revisor de outra família** achou os dois defeitos graves do pedido 8 (a guarda que não conferia a pessoa) e os três do pedido 12 (o papel e as permissões sem o português).
- **O GitHub App mesclou no ramo do projeto,** que era o maior risco do plano.
- **A homologação** subiu cada ponta em uns 8 a 9 minutos e mandou a foto ao telefone, com o escritório vivo rodando ao lado.
- **A visita pelo telefone** levou o projeto até o fim fora do expediente: o `/abrir livia`, a sessão, a revisão, o CI e o aceite do gerente, sem ninguém no assento.

## 5. O que tropeçou

| # | O quê | O efeito | O conserto |
|---:|---|---|---|
| 1 | **O telefone do mundo 06 não estava pareado,** e a central perdeu a ligação do gerente sobre o plano | o plano esperou 36 min e foi aprovado na tela (o N2, não o N3) | feito: a central manda a pergunta ao parear e ao subir (`5d9deb04`) |
| 2 | **Uma leitura atrasada do GitHub** trouxe o topo velho do PR #18, e o kernel recusou o veredito (`stale_head`) | o pedido 6 ficaria sem revisor e sem aceite | feito: o publicador refaz a revisão (`62ea6dd9`) |
| 3 | **O CI vermelho não devolve o pedido,** e o gerente só decide com o CI verde | o pedido 8 parou 2 h com um erro de lint de 2 linhas | feito em 25/dez (ADR-0112): volta sozinho a quem fez; o pytest e a tela rodam de novo uma vez antes |
| 4 | **A devolução pela mão solta o pedido para qualquer dev** | a Mei refez o pedido 8 do zero e perdeu uma linha do Rafael | depois: decidir se a devolução volta a quem fez |
| 5 | **O nome do patch colide entre devs** (`<base>-<n.º da entrega do dev>`) | a entrega da Mei gravou por cima da do Rafael | depois: o nome com o dev ou com o número global |
| 6 | **O pedido P de 15 minutos simulados acabou** antes de a entrega sair da oficina, e nenhuma sessão nova abria | o pedido 10 parou | feito (`cecfef27`) |
| 7 | **"Pode iniciar o trabalho" mandou a Lívia para casa:** a conversa oferecia `ir_para_casa` com pedido em andamento | o pedido 10 parou de novo | feito (`cecfef27`) |
| 8 | **O 429 do teto mensal e o 402 do crédito do Google** foram lidos como `rate_limit` e como erro de chave | ninguém avisou o proprietário; as sessões tentaram de novo à toa | depois: virar "o provedor sem crédito" e uma mão ao proprietário |
| 9 | **O gabarito pedia os ids** (`claude_code`, `medium`), e a tela mostra os nomes; o requisito não diz o formato | duas homologações falharam, e os consertos 11 e 12 trocaram a tela em português pelos ids para passar | feito no gabarito (fora do git); a lição vai para o exame: cada item do gabarito confere o que o texto diz, nunca o formato que ele não diz |
| 10 | **O supervisor não homologa de novo uma ponta que falhou,** nem depois de o gabarito mudar | foi preciso uma entrega nova (o pedido 12) para sair o PR final | depois |
| 11 | **A convocação pela tela acaba quando o gerente sai** | o Tiago e a Lívia foram embora ao soltar o gerente | depois (no `futuro.md`) |

**A tela.** O proprietário listou o que viu, e está no [briefing-tela-5.md](../design/briefing-tela-5.md):
- oito consertos sem desenho (feitos em 25/dez, ADR-0112), como o "Aprovar" na janela do plano, o CI no cartão do pedido, a data de verdade na barra e o defeito do "Aumentar";
- três itens para o Claude Design: os chips da barra, o quadro sem duas fileiras de abas e a conversa num painel que desliza.

**A medida.** O `make medida` contou seis intervenções a mais:
- quatro: os aceites dos desenhos, às 10:50, porque o proprietário estava no assento do gerente;
- duas: os "commits no ramo do pedido 6 sem entrega", às 12:57, que são a leitura atrasada do defeito 2.

Nenhuma das seis foi trabalho nosso. Desde 25/dez (ADR-0112), a medida não as conta: o ensaio caiu de 15 para 9 intervenções e continua no N1.

## 6. As ajudas nossas e o nível

| Quando | O quê | Mexeu no trabalho |
|---|---|---|
| 24/dez 11:40 | o pareamento do telefone e o conserto da central | não |
| 24/dez 13:05 | o conserto do publicador e a troca de versão | não |
| 24/dez 16:28 | **o proprietário devolveu o pedido 8 com o erro do lint, num texto nosso** | **sim** |
| 24/dez 18:02 | o teto do Google tirado, a luz e a convocação da Lívia | não |
| 24/dez 18:30 | o conserto da mente do dev e a troca de versão | não |
| 24/dez 20:25 | a correção do gabarito | não |
| 25/dez 09:02 | o proprietário soltou o pedido 12, estacionado pelo crédito do Google | sim, pela medida; foi um destravar, sem tocar no código |

Sem a devolução do pedido 8, o projeto teria chegado ao N2: o plano foi aprovado na tela, porque a ligação do N3 se perdeu. O caminho do N3 funcionou até a ligação (o gerente levantou a mão e ligou), e com o conserto 1 ele chega ao telefone.

## 7. O que o plano mandava olhar

| Onde | O que vimos |
|---|---|
| a abertura | nenhuma pergunta, e nenhuma faltou; 2 min até a especificação; US$ 0,16 |
| o plano | 5 pedidos para 5 histórias; os acréscimos são do requisito; todos `programar`, nenhum `tela` |
| a mesclagem | o App mesclou no ramo em todos os 7 pedidos que entraram depois do plano |
| a homologação | de 8 a 9 min por volta; a memória livre da máquina não foi medida |
| o FOS 9000 | nenhum dev perguntou: o uso de verdade do M36 continua faltando |
| o telefone | 1 mão (perdida, conserto 1); 7 fotos da homologação; 3 avisos de teto; o resumo das 18:00; a visita pelo `/abrir` |

## 8. Para o exame

- **O gabarito confere o que o texto diz, nunca o formato.** Um gabarito estrito demais empurra os devs a piorar a tela para passar.
- **O CI e a devolução são o gargalo.** A maior parte do tempo foi esperar o CI (14 min por volta) e as voltas da devolução. As ideias para depois: o cache do Playwright, o CI só do que o PR toca, o pedido seguinte começar enquanto o CI do anterior roda e o gerente juntar numa devolução só tudo o que se sabe, inclusive os achados do revisor (o pedido 6 voltou duas vezes pelo mesmo achado do revisor).
- **O crédito de cada laboratório precisa de vigia.** O Google sem crédito parou o projeto duas vezes, e ninguém avisou. O conserto 8 vem antes do exame.
- **Os consertos 3, 5, 8 e 10** vêm antes de 11/jan, com os da tela que não pedem desenho.
