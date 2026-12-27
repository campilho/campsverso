# Bíblia do escritório do Campsverso

*A v0.4 (ADR-0077), o M23 (ADR-0078); as mãos do dev, no M26 (ADR-0089); o Tiago e o gerente Camps (ADR-0092). As regras e os números do escritório: o gênero `office` e o cenário `office_campsverso`. Os dados ficam em `cartridges/office/sim/.../data/office.yaml` (o gênero) e `cartridges/office_campsverso/sim/.../data/escritorio.yaml` (o cenário); se este texto e os dados discordarem, valem os dados, e o texto se corrige.*

## 1. O que é

Um escritório de programação em tempo real. Um dev de IA, o Tiago, mora nele; um humano entra como o gerente, o Camps, escreve os pedidos no quadro, conversa com o dev e aceita ou devolve o que ele entrega. Não há regra oculta: a medida é o pedido (ADR-0077).

## 2. O tempo

| | |
|---|---|
| Tick | 250 ms (ADR-0081; os 2 s da medida do M23 faziam o clique esperar até 2 s a 1×) |
| Relógio | o de São Paulo, a 1×; ao subir, o mundo salta até agora (`clock.anchor: wall`) |
| Dia | começa às 00:00 (o dia do calendário) |
| Fases | madrugada 00:00, manhã 06:00, tarde 12:00, noite 18:00 |
| Expediente | de segunda a sexta, das 09:00 às 18:00 |
| Almoço | das 12:00 às 13:00, na copa (ADR-0080; até o M23, fora do escritório) |
| Feriados | os nacionais, na lista do cenário |

O escritório vivo é o mundo `office-campsverso-01` (`make escritorio`). O `office-campsverso-teste` (modo máximo, com o gerente-script) serve aos testes e ao soak, e o `office-campsverso-demo` começa numa segunda às 08:59, para ver o dev em qualquer dia.

## 3. A sala

Uma sala de 20 × 14 tiles com as paredes, e o corredor embaixo, em duas linhas (o mapa tem 20 × 16), na planta da arte nova (ADR-0082; a prévia em `docs/design/escritorio-arte/escritorio-arte.html`).

| Coisa | Tile | Tipo |
|---|---|---|
| Quadro dos pedidos | (3, 1), na parede do fundo; o desenho vai das colunas 2 a 5 | `board` |
| Os quatro cubículos | divisórias nas linhas 3 e 7 (colunas 2 a 10) e nas colunas 2, 6 e 10 | o tile `partition`, que não deixa passar; abertos para o sul |
| Mesa do Tiago | (4, 4), no cubículo de cima à esquerda; o desenho vai de 3 a 5 | `desk`, bloqueia; `dono: tiago` |
| Cadeira do Tiago | (4, 5) | `chair` |
| As outras mesas e cadeiras | (8, 4) e (8, 5); (4, 8) e (4, 9); (8, 8) e (8, 9) | `desk` e `chair`, vazias |
| Arquivos | (12, 2) e (13, 2) | `file_cabinet`, bloqueiam |
| Sala de descompressão | o tapete de (14, 3) a (18, 6), a TV em (16, 2), o sofá em (16, 5) e os pufes em (14, 3), (18, 3) e (18, 5) | `rug`, `tv`, `sofa` e `puff` |
| A copa | a lixeira (12, 9), a máquina de café (13, 9), a pia (15, 9), o micro-ondas (16, 9), a geladeira (17, 9) e o bebedouro (18, 9) | `trash`, `coffee_machine`, `copa_counter`, `microwave`, `fridge` e `water_cooler`, bloqueiam |
| As mesinhas da copa | (13, 11) e (17, 11), com as cadeiras de lado em (12, 11), (14, 11), (16, 11) e (18, 11) | `copa_table`; `copa_chair`, com a `virada` |
| O banheiro | o bloco de (1, 11) a (4, 13), com as portas em (2, 13), masculino, e (3, 13), feminino | `restroom` e `restroom_door`; as portas dão para o corredor, e quem entra some |
| Plantas | (1, 2), (1, 7) e (18, 7) | `plant`, bloqueiam |
| Porta | (9, 13) | `door` |
| Interruptor | (10, 13), na parede à direita da porta; quem está ao lado dele, de dentro da sala ou do corredor, acende e apaga | `light_switch`; `acesa` (ADR-0088) |
| Posto do vigia | (11, 14), no corredor, ao lado da porta | |
| Entrada | (9, 15) | o tile do corredor por onde todos entram e saem |

### A planta da reforma (ADR-0097)

A variante `reforma` do mapa (`map: reforma`), a planta aprovada em 29/nov (`docs/design/briefing-arte-reforma.md`, §7). Nela nascem os mundos novos: o demo, e o 04 do M28. O mundo 03 fica na planta de cima.

| Coisa | Tile | Tipo |
|---|---|---|
| Quadro dos pedidos | (2, 1); o desenho vai das colunas 1 a 4 | `board` |
| Janela, relógio e tela de projeção | a janela com São Paulo nas colunas 6 a 10, o relógio na 11 e a tela em (16, 1), nas colunas 16 e 17 | o mapa visual e `projection_screen` |
| Os quatro cubículos | divisórias nas linhas 3 e 7 (colunas 1 a 8) e nas colunas 4 e 8; a parede da esquerda faz o lado de fora | `partition`, abertos para o sul |
| As mesas e as cadeiras | o Tiago em (2, 4) e (2, 5); a bancada em (6, 4); o Kenji em (2, 8) e (2, 9); a mesa vazia em (6, 8) e (6, 9) | `desk`, `bench` e `chair` |
| O corredor central | as colunas 9 e 10, das linhas 2 a 11, com os arquivos em (9, 4) e (9, 8) e as plantas em (10, 2) e (10, 11) | `file_cabinet` e `plant` |
| A sala de TV, aberta | o tapete de (11, 3) a (13, 5); a TV em (12, 2), que bloqueia de 11 a 13; o sofá de dois lugares em (12, 4) e (13, 4); a mesinha com o abajur em (11, 4) | `rug`, `tv`, `sofa` e `lamp_table` |
| A sala de reuniões | das colunas 15 a 18, linhas 2 a 5, com a divisória alta na coluna 14 e na linha 6 e a porta em (16, 6); a mesa em (16, 3) e (17, 3); o flip-chart em (18, 2); as cadeiras de lado em (15, 3) e (18, 3), de enfeite, e as de costas em (16, 4) e (17, 4), assentos | `partition_high`, `inner_door`, `meeting_table`, `flipchart` e `meeting_chair` |
| A copa, fechada | a divisória baixa na linha 8 (colunas 11 a 18) e na coluna 11 (linhas 8 a 11), com a meia porta em (12, 8); o café (13, 9), a pia (15, 9), o micro-ondas (16, 9), a geladeira (17, 9) e a lixeira (18, 9); as mesinhas e as cadeiras como na planta de cima; a planta em (15, 11) | `partition`, `inner_door` e a copa de sempre |
| O bebedouro | (18, 7), no corredor da linha 7, do lado de fora da copa | `water_cooler` |
| A parede de baixo | as linhas 12 e 13, na altura do banheiro, com o vão da porta em (9, 12); a porta em (9, 13), o interruptor em (10, 13) e o capacho em (9, 14) | `wall`, `door` e `light_switch` |

As portas abrem na tela quando alguém chega; o kernel as vê como chão. O vigia faz a ronda pelos mesmos pontos nas duas plantas.

Andar: 4 tiles por segundo na tela, até 72×; o kernel converte pela escala do momento (ADR-0079). A 1× é um tile por tick de 250 ms; a 72×, andar até o quadro custa uns 2 minutos do mundo. Acima de 72×, andar custa no mundo o que custa a 72×, e a tela anda mais rápido. Na troca de escala, quem está andando segue no passo novo (o adendo de 5/dez da ADR-0079). A percepção vê a sala inteira.

## 4. O elenco

| Quem | Papel | Controlador padrão | Aceita | Quando está |
|---|---|---|---|---|
| Tiago | `dev` | `script/dev` | `llm`, `script`, `replay`: nunca um humano | no expediente, e convocado fora dele (ADR-0086) |
| Kenji (desde o mundo 03, ADR-0093) | `dev` | `script/dev` | `llm`, `script`, `replay` | no expediente; fora dele, só pelo botão "Convocar" |
| Lívia (desde o mundo 04, ADR-0096) | `dev` | `script/dev` | `llm`, `script`, `replay` | como o Kenji |
| Camps, o gerente | `gerente` | `script/gerente-telefonista` (o telefonista, desde o M29; antes, `script/gerente-fora`, fora do escritório); com o gerente de mente, `llm/gerente`, pelo arquivo do mundo | `human`, `llm`, `script`, `replay` | enquanto alguém o assume, e, sem ninguém nele, enquanto há um dev na sala; assumido, entra pela porta, e devolvido não sai: o expediente decide (ADR-0098) |
| Vigia | `vigia` | `script/vigia` | `script`, `replay` | sempre que o dev não está: à noite, no fim de semana e nos feriados (não no almoço, nem com o dev convocado) |

A cadeira do jogador é o gerente (`player: gerente`): a tela do jogador o assume, e o gateway recusa qualquer outro avatar.

**Os nomes** (ADR-0092): desde 22/nov, o dev é o Tiago (id `tiago`), e o gerente se chama Camps, de blazer; o id dele continua `gerente`, a cadeira do jogador. Até então, o dev era o Camps (id `camps`), no mundo `office-campsverso-01`, que ficou no arquivo; o escritório vivo é o `office-campsverso-02`.

**Os três devs** (ADR-0093, ADR-0096): o Kenji, na mesa de baixo, e a Lívia, na mesa ao lado da dele. Um mundo retomado não ganha avatares, então cada um nasce com um mundo novo. O artigo do nome vem do elenco (`article: a`, para a Lívia) e do arquivo da língua: "o pedido 3 é da Lívia", "a Lívia convocada".

**A convocação** (ADR-0086): fora do expediente, entre 08:00 e 23:00, o gerente convoca o dev, só de entrar no escritório (uma vez por visita) ou pelo botão "Convocar" do painel.
- O dev chega pela porta 2 minutos depois e fica até ser dispensado, até ninguém mais estar no gerente (o telefonista não conta, ADR-0098; quem está fazendo um pedido o termina antes de ir, ADR-0113), até 6 horas, até as 23:00 ou até o expediente começar, que o assume.
- O vigia sai enquanto ele está.
- O `convocado_ate`, a hora que a tela mostra, é o que vier antes: as 6 horas ou o fim da janela (as 23:00).
- Os números ficam em `office.schedule.on_call`, e cada dev do elenco pode ter o próprio acordo.

**O chamado do projeto** (ADR-0106): um projeto aberto com o trabalho fora do expediente convoca os devs sem ninguém na sala.
- A regra não usa modelo e roda a cada minuto: o projeto anda (não está pausado pelo teto), o dev tem um pedido pronto da função dele, com as dependências aceitas, e o acordo dele está na janela.
- Quem convoca é o gerente, de fora da sala, com o `summon`, a única ação à distância do escritório; a ficha vale como em toda ação. Com o humano no gerente, a regra se cala.
- A convocação acaba quando o dev não tem mais trabalho do projeto, ou pelas regras de sempre. Quem bateu nas 6 horas ou foi dispensado por uma pessoa só é chamado de novo no dia seguinte.

**A visita pelo telefone** (ADR-0098): o usuário longe abre o escritório pelo `/abrir`, na mesma janela da convocação.
- O telefonista entra pela porta (o motivo `telefone`) e convoca os devs com a origem `telefone`: sem nomes, os que vêm sozinhos quando o gerente entra (hoje, o Tiago); com nomes, só esses.
- Uma visita de cada vez e duas por dia (`office.phone_visits.per_day`), nunca no expediente e nunca com o gerente assumido na tela.
- A convocação do telefone não acaba com a saída de um humano: acaba no `/fechar`, que dispensa os devs dela, ou pelas regras de sempre (6 horas, as 23:00, o expediente, a dispensa). A visita fecha quando a última convocação dela acaba, e o telefonista sai com o último dev.

## 5. O pedido

Uma entidade `ticket` guardada no quadro, com os atributos:

| Atributo | O que é |
|---|---|
| `numero` | a ordem em que foi escrito |
| `titulo` | até 80 caracteres |
| `descricao` | até 1.000 |
| `aceite` | o teste de aceite, o "pronto quando": até 500 |
| `tamanho` | P, M ou G: 15, 60 ou 180 minutos de trabalho simulado (no M23, só o dev-script) |
| `estado` | `a_fazer`, `fazendo`, `entregue`, `aceito` ou `arquivado` (a emenda da ADR-0093 de 28/nov) |
| `autor`, `dono` | quem escreveu e quem está fazendo |
| `fazendo_desde` | o tick em que o dono pegou o pedido: a ficha do quadro diz há quanto tempo (a tela 6) |
| `trabalho` | os segundos de trabalho já feitos |
| `comentario` | o que o gerente disse ao devolver, até 1.000 caracteres (ADR-0092; eram 280), ou o motivo do arquivamento |
| `maos`, `modelo` | quem programa e com que modelo, escolhidos na prancheta (ADR-0089); sem escolha, valem os do mundo |

### O projeto (o M35, ADR-0106)

Um requisito de uma página que vira vários pedidos. É uma entidade `project` no quadro (`projeto-<nome>`), uma por vez, que só o proprietário abre, aprova, ajusta e arquiva.

| Estado | O que acontece |
|---|---|
| `abertura` | o proprietário escreveu o que quer; os devs convidados se reúnem e perguntam o que falta (o M37, ADR-0108) |
| `perguntas` | as perguntas esperam o proprietário, na tela e no telefone, sem prazo |
| `especificando` | quem planeja escreve a especificação: o objetivo, as histórias com os critérios, o que fica de fora |
| `limites` | o proprietário escolhe o teto, com uma sugestão, ou arquiva |
| `planejando` | nasceu o pedido do plano, da função `planejar` (o Tiago), que entrega o `docs/projetos/<nome>/plano.yaml` |
| `em_andamento` | o proprietário aprovou o plano, e os pedidos nasceram na ordem dele |
| `pausado` | o teto de gasto estourou: nenhum pedido dele sai do quadro |
| `homologado` | a ponta do ramo passou na homologação, com todos os pedidos aceitos; o PR final abre |
| `promovido` | o proprietário mesclou o PR final no `main` |
| `arquivado` | encerrado sem promover |

- **O pedido de um projeto** tem a mais o `projeto`, a `funcao` de quem o pega, o `depende` (os números que precisam estar aceitos antes) e a `alcada` (os caminhos da segunda classe da constituição que o plano deu).
- **A entrega entra no ramo `projeto/<nome>` sozinha, com quatro travas:** o CI verde, a constituição, o revisor sem achado grave e o aceite no quadro. O achado grave e o conflito devolvem a entrega ao mesmo dev, até duas vezes; depois, ela espera o gerente.
- **A devolução do gerente** volta a quem fez; só vai a outro dev se o gerente o escolher, ou se quem fez não pode pegar, por falta de crédito ou da função (ADR-0113).
- **Quem decide o aceite:** a mente do gerente, com um modelo mais forte só para isso (o Fable 5.2), lê o aceite, o diff e o revisor, e aceita, devolve, dá a outro dev ou divide o pedido travado. Ela leva ao telefone o plano pronto e o que é escolha do proprietário, e uma falha dela vira pergunta, nunca um aceite. O proprietário pode decidir antes, no quadro.
- **A homologação:** a cada ponta nova do ramo, o supervisor a sobe num contêiner só dela, sem internet e sem chaves, roda os testes da tela (e, com todos os pedidos dentro, o gabarito do projeto, que os devs não veem) e deixa o mundo de demonstração de pé em `http://127.0.0.1:8767`, só no Mac do escritório. O resultado aparece na janela "Projeto" e no telefone: com a foto da tela, em silêncio, quando passa; com o passo, quando falha.
- **O conserto:** a ponta que falha abre sozinha um pedido de conserto no projeto, até duas vezes seguidas (`auto_returns_max`); depois, espera o proprietário. Uma ponta que passa zera a conta.
- **A rodada de ajustes:** com o projeto em andamento ou homologado, o proprietário testa e escreve o que quer mudar ("Pedir ajustes", na janela). O projeto volta a `planejando`, com um pedido de plano novo, e o caminho se repete no mesmo ramo, no mesmo teto e no mesmo PR final.
- **O teto** (`teto`, em dólares) é escolhido na abertura. A guarda soma os pedidos do projeto, com o revisor; avisa aos 80% e, aos 100%, o dev estaciona o pedido e o projeto pausa. Para seguir, o proprietário sobe o teto (o `/teto 40` no telefone, até US$ 100, ou a tela do operador), e o gerente solta o pedido estacionado. O resto do escritório não para.
- **O `main` é só do humano:** o escritório abre o PR final, e o proprietário o mescla.

### A reunião (o M37, ADR-0108)

Uma entidade `meeting`, sempre de um projeto. O kernel a conduz, e o modelo só fala na vez dele. São três tipos:

| Tipo | Quando | Quem | O que sai |
|---|---|---|---|
| `abertura` | o proprietário escreve o pedido do projeto | os devs convidados | no máximo cinco perguntas, com duas a quatro opções e uma recomendada |
| `repasse` | uma vez por dia, no começo do expediente, no projeto que atravessou a noite | os devs que estão na sala e o gerente | o que cada um fez, o que fará e o que o impede |
| `rota` | um pedido do projeto travou | os devs que estão na sala | a opinião de cada um; o gerente decide depois |

- **A vez:** cada pessoa fala uma vez por rodada, na ordem da sala. Quem não fala em 3 minutos perde a vez.
- **O fim é garantido:** uma rodada, 10 a 15 minutos por reunião, quatro reuniões por projeto por dia. Ela começa com quem já chegou e não para a sessão de ninguém.
- **As perguntas** são entidades `question`. O proprietário escolhe uma opção, escreve a resposta ou diz "decidam vocês", que vale a recomendada.
- **As reuniões que se chamam sozinhas,** o repasse e a de rota, são ligadas pelo mapa do mundo (`meetings.automatic`).
- **Fora da reunião,** um dev só responde ao gerente.

## 6. As ações

| Ação | Quem | Onde | Duração | O que faz |
|---|---|---|---|---|
| `say` (do kernel) | todos | qualquer lugar | 2 a 12 s, pelo tamanho | fala até 280 caracteres, para alguém (`to`) ou para quem estiver perto |
| `write_ticket` | gerente | ao lado do quadro | 20 s | escreve um pedido |
| `take_ticket` | dev | ao lado do quadro | 4 s | pega o pedido mais antigo a fazer, ou o escolhido; um de cada vez |
| `work` | dev | ao lado da mesa | o que falta, ou um bloco (`seconds`) | trabalha; `partial`: parar guarda o feito |
| `deliver` | dev | ao lado da mesa | 6 s | entrega o pedido terminado |
| `accept_ticket` | gerente | ao lado do quadro | 6 s | aceita o entregue |
| `return_ticket` | gerente | ao lado do quadro | 10 s | devolve com o comentário, até 1.000 caracteres; o pedido volta a "a fazer" e o trabalho recomeça (o `office.ticket.returned.v2`, ADR-0092) |
| `archive_ticket` | gerente | ao lado do quadro | 6 s | arquiva um pedido "a fazer" ou "entregue", com o motivo opcional: ele vai à coluna "Arquivado" sem voltar a nenhum dev, e o PR aberto fecha com um comentário (o `office.ticket.archived.v1`, a emenda da ADR-0093 de 28/nov) |
| `raise_hand` | dev | qualquer lugar | 3 s | levanta a mão no pedido que está fazendo: a pergunta, até quatro opções curtas e o que fará se ninguém responder; até a resposta, não trabalha nem entrega (ADR-0098) |
| `answer_hand` | gerente | qualquer lugar | 3 s | responde uma mão pela fila do painel: uma opção, um texto ou os dois; o fato e a mão (`controlador`) dizem quem respondeu, o humano ou a mente do gerente |
| `phone_hand` | gerente | qualquer lugar | 5 s | leva uma mão aberta ao telefone, uma vez (o `office.hand.phoned.v1`), e a central a manda ao celular; quem liga é o telefonista |
| `ask_owner` | gerente | qualquer lugar | 3 s | leva um assunto de projeto ao telefone do proprietário (o plano, a entrega ou o pedido travado), com os botões do kernel; uma vez por assunto (ADR-0106) |
| `split_ticket` | gerente | ao lado do quadro | 20 s | divide em dois ou três, em fila, um pedido de projeto que já voltou sozinho o máximo de vezes |
| `adjust_project` | gerente (só o proprietário) | ao lado do quadro | 20 s | abre mais uma rodada do projeto, com o que o proprietário quer mudar |
| `request_project` | gerente (só o proprietário) | ao lado do quadro | 20 s | pede um projeto em texto livre e chama a reunião de abertura (ADR-0108) |
| `join_meeting` | dev | ao lado da mesa de reunião | 2 s | o convidado senta à mesa |
| `say_meeting` | quem está com a vez | na reunião | 6 s | a fala, com as perguntas na abertura |
| `pass_meeting` | quem está com a vez | na reunião | 1 s | passa a vez |
| `close_meeting` | gerente (só o proprietário) | qualquer lugar | 2 s | encerra a reunião com o que ela já tem |
| `answer_question` | gerente (só o proprietário) | qualquer lugar | 2 s | responde uma pergunta da abertura: uma opção, um texto, "decidam vocês" ou "pular" |
| `write_spec` | dev que planeja | qualquer lugar | 20 s | escreve a especificação do projeto |
| `retry_spec` | gerente (só o proprietário) | qualquer lugar | 2 s | manda tentar de novo a especificação que parou |
| `set_limits` | gerente (só o proprietário) | ao lado do quadro | 5 s | põe o teto do projeto e manda planejar |
| `drink` | todos | ao lado do bebedouro | 30 s | uma pausa da rotina, ilustrativa (ADR-0080) |
| `coffee` | todos | ao lado da máquina de café | 2 min | um café, ilustrativo |
| `restroom` | todos | ao lado da porta do banheiro, no corredor | 4 min | some atrás da porta, ilustrativo |
| `fridge` | todos | ao lado da geladeira | 15 s | pega o almoço (ADR-0082) |
| `microwave` | todos | ao lado do micro-ondas | 90 s | esquenta o almoço |
| `lunch` | todos | ao lado da mesinha da copa | até as 12:55 | come, só na hora do almoço; os 5 minutos do fim são para jogar fora e voltar |
| `trash` | todos | ao lado de uma lixeira | 5 s | joga fora o resto; entre a geladeira e o lixo, o avatar carrega a marmita (`carregando`) |
| `tv` | todos | no tapete, logo acima ou abaixo do sofá | 10 min | vê TV sentado no sofá (ADR-0082) |
| `videogame` | todos | no tapete, logo acima ou abaixo do sofá | 15 min | joga videogame sentado no sofá; a rotina joga uma partida por dia, à tarde |
| `light_on`, `light_off` | todos | ao lado do interruptor | 2 s | acende ou apaga a luz da sala; recusada se ela já está assim (ADR-0088) |

**Os comandos do telefone** (ADR-0098) não são ações de um avatar: a central da linha os manda ao kernel, que confere como confere a tela e age em nome do gerente do elenco. São a resposta a uma mão (`cmd.office.hand.answer.v1`), a visita (`cmd.office.visit.open.v1` e `close`) e o recado (`cmd.office.phone.note.v1`, até 1.000 caracteres). A recusa sai no `world.command.rejected.v1`.

**O pareamento é da tela do operador** (ADR-0098, o adendo do código na tela): o "Ligar o telefone", na gaveta, pede à central um código de uma vez (`cmd.ops.phone.pair.v1`), que ela mostra só no sinal de vida dela (`live.phone.v1`). O usuário o manda ao bot com `/start <código>`; daí em diante, só essa conversa é ouvida. O código vale 10 minutos e uma vez só, e 5 chutes errados o queimam.

**A luz da sala** (ADR-0088): o temporizador do prédio acende às 18:00 e apaga às 21:00 (`lights` no `office.yaml`); no meio e depois, quem está na sala manda no interruptor. De dia, a tela não muda; à noite, desenha as luminárias com a luz acesa e o escuro com ela apagada, com a lanterna do vigia por cima.

Fora do papel, a ação é recusada (`not_allowed`); longe do lugar, `not_adjacent`. As pausas são de qualquer um: o gerente do humano as encontra no menu de cada coisa (ADR-0082).

## 7. Os eventos

`campsverso.office.ticket.created.v1`, `taken`, `delivered`, `accepted` e `returned`, a luz (`campsverso.office.light.switched.v1`, com quem mexeu ou, sem `by`, o temporizador; ADR-0088), mais a fala (`campsverso.avatar.spoke.v1`) e a entrada e a saída de cada um (`avatar.entered` e `avatar.left`, com os motivos `expediente`, `plantao`, `possessed`, `released`, `convocacao` e `telefone`, o do telefonista; `almoco` só quando o almoço é na rua). O telefone (ADR-0098): a mão (`office.hand.raised`, `answered`, `expired` e `phoned`), a visita (`office.visit.opened.v1`, com a abertura do dia, e `office.visit.closed.v1`, com o motivo `fechado`, `dispensado`, `teto`, `janela` ou `expediente`) e o recado (`office.phone.noted.v1`, `observer`: nenhuma mente o lê, e a tela do gerente o mostra, com um "Lido" que fica no navegador). As travas (ADR-0098, o adendo do registro): cada trava atingida vira o `office.limit.reached.v1`, em `observer`, do kernel (as cotas da mão e do `/abrir`, junto da recusa), da central da linha ou da mente do dev (o fusível de respostas), e a central registra o que sai e o que chega pela linha, sem o texto (`office.phone.sent.v1` e `office.phone.received.v1`); o `make travas` os lê do arquivo. Falar com alguém (`say` com `to`) interrompe a ação dele, que decide de novo (`action_interrupted`; ADR-0080).

## 8. Os scripts

- **O dev-script**, a linha de base:
  - responde a quem falou com ele ("Bom dia!" na primeira vez do dia, "Anotado." depois);
  - cumprimenta o gerente quando ele chega;
  - pega o pedido mais antigo e avisa;
  - trabalha em blocos de um minuto, entrega e avisa;
  - avisa o almoço e almoça na copa, das 12 às 13, mesmo com um pedido em andamento, em quatro etapas: a geladeira, o micro-ondas, a mesinha (sentado na cadeira de lado) e o lixo (ADR-0082);
  - sem pedido, segue a rotina (ADR-0080): as pausas do dia, num sorteio pelo dia (dois cafés perto das 10:00 e das 15:30, água a cada uns 100 minutos, o banheiro duas vezes), e a cadeira da mesa no resto. As pausas são ilustrativas e não pesam no trabalho.
- **O vigia:** faz a ronda no começo de cada hora e passa o resto de pé no posto, no corredor, ao lado da porta. Na ronda, passa pelos cinco pontos, em ordem, olha a sala em cada um e fica até a vez do próximo, um a cada 2 minutos; chegando atrasado, olha uma vez e segue (o adendo de 5/dez da ADR-0079). A luz (ADR-0088): quando falam com ele sobre a luz (com a menção, ou dizendo "vigia"), responde ("Já vou acender a luz.") e vai ao interruptor; na ronda, apaga a sala vazia.
- **O telefonista** (o M29, ADR-0098): o gerente sem ninguém nele. Leva ao telefone (`phone_hand`) a mão aberta mais antiga que ninguém ligou, e a central da linha a manda ao celular do usuário; no resto, senta na primeira cadeira livre de costas da mesa de reunião (no mapa de sempre, espera ao lado do quadro) e olha de novo a cada 20 segundos. Não fala, não escreve pedido e não convoca ninguém.
- **O gerente de mente** (o M29, o passo 8; ADR-0098, os adendos de 6/dez): o telefonista com um modelo antes de ligar, só com `MENTE=…,gerente_escritorio`. O arquivo do mundo o põe como o padrão do gerente (`controllers.gerente` com `default: true`), e o humano o assume como antes. A cada mão aberta, o modelo olha uma vez a pergunta, o pedido dela e os outros pedidos do quadro:
  - quando um pedido já diz a resposta, ele responde sozinho (`answer_hand`), com o número do pedido e o trecho copiado dele, que a mente confere no título, no que fazer, no aceite e na devolução; a resposta sai com a citação ("Um por dia (o pedido 3 diz: “…”)"), o telefone não toca, e o fato leva o `controller` da mente;
  - no resto, ou se o trecho não confere, ou se o modelo falha, liga (`phone_hand`), e a pergunta vai como o dev a escreveu.

  A resposta que um dev cancela ao falar com o gerente vai de novo, até três vezes. No teto do dia, sem o sinal da guarda ou com o `/parar`, a mente desliga, e o telefonista liga para toda mão. Não fala nem escreve pedidos. Fora de um projeto, não aceita nem devolve; dentro dele, decide pelo andar da decisão (a seção do projeto), e convoca só pela regra.
- **O gerente-script** (só nos testes e no soak):
  - escreve três pedidos por dia, às 09:30, 10:30 e 14:00;
  - cumprimenta o dev;
  - aceita os entregues e devolve um de cada três, na primeira entrega;
  - com `phones` (o teste do laço e o soak com a linha, `escritorio_linha`; ADR-0098), leva cada mão aberta ao telefone antes de tudo, como o telefonista; no soak, cada pedido do roteiro ganha uma pergunta.
- **O dev do teste do laço** (ADR-0098): o dev-script com `asks_again` pergunta de novo a cada resposta, até a cota da hora o recusar.

## 9. As mãos do dev

O dev programa na oficina por uma de duas mãos (ADR-0089), atrás da mesma porta (`HandsPort`):
- **o nosso harness:** a sessão da mente, com as oito ferramentas da oficina (`api`);
- **o Claude Code:** pelo Claude Agent SDK, no mesmo espaço, com as ferramentas dele (`claude_code`).

**A escolha:**
- **Na prancheta,** o pedido escolhe quem programa e o modelo, dentro das listas do `office.yaml` (`hands` e `models`): o Sonnet 5.5, o Opus 5.5 ou o Fable 5.2.
- **Sem escolha,** valem as do mundo (`minds.<dev>.hands` e `model`). No escritório vivo, desde 22/nov, é o Claude Code com o Opus 5.5, a recomendação da comparação das mãos (`docs/arena/m26-as-maos.md`). Sem a chave da Anthropic, vale o nosso harness.

**A sessão:**
- **O briefing abre a sessão** nas duas mãos (a criação do M25).
- **Ela termina** em 80 voltas, US$ 4 ou 45 minutos, o que vier primeiro.
- **Cada chamada ao modelo** passa pela porta das mãos, que põe a chave, mede o custo e recusa acima do teto. O teto é de US$ 5 por pedido e US$ 10 por dia (`budget`, no mundo).
- **O isolamento:** o Claude Code só escreve no espaço do pedido. Ele não lê o `.env`, o `privado/` nem o `data/`, e só fala com a rede pela porta.

**Na tela:**
- os passos das duas mãos (`workshop.step.v2`) e o fim da sessão (`workshop.session_finished.v1`), com o motivo, as voltas, o custo e o tempo;
- **o último passo,** sobre o dev, no lugar da barra;
- **os marcos na conversa:** o começo, cada robô chamado e o fim;
- **a tela da sessão,** que o gerente abre pelo chip do dev: o pedido, as mãos e o modelo, o tempo, os passos, o custo e os últimos passos, um por linha.

## 10. As métricas do dia

Os pedidos escritos, entregues, aceitos e devolvidos; os segundos de trabalho entregues; as falas.
