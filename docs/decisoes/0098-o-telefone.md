# ADR-0098 — O telefone: o Telegram atrás de uma porta, só o gerente liga, a mão levantada e as travas registradas (decisões do plano do M29)

**Status:** aceita · **Data:** 2026-12-02 · **Marco:** M29
**Complementa:** `docs/planos/m29-o-telefone.md`; ADR-0077 (o plano macro, §1 e decisão 17); ADR-0086 (a convocação); ADR-0093 (a emenda de 28/nov: o dev só responde ao gerente, com o fusível); ADR-0094 (a organização)

## Contexto

O plano macro da v0.4 promete que o dev pergunta ao usuário pelo telefone e segue com a resposta. O M28 deixou o lado de dentro: o robô `telefone`, a criação do marco, confere uma mensagem e a põe numa caixa de saída. O M29 é a linha, o que leva a caixa até o celular.

Duas lembranças pesam:
- **o laço de 24/nov:** o Tiago e o Kenji se responderam por seis horas (16.774 chamadas), porque toda fala de um acordava o outro, e só o teto total de US$ 40 os parou. Um telefone é mais uma porta para um laço;
- **o laço só apareceu na conta.** Nenhuma trava deixou rastro que desse um relatório.

O plano foi escrito em 29/nov, à noite, com o usuário viajando. Ele pediu a pesquisa dos canais com os prós e os contras, as travas contra o laço e a resposta a uma pergunta: todos os devs telefonam, ou só o gerente? A tabela dos canais e as fontes estão no plano.

O usuário aprovou o plano em 2/dez, com quatro ajustes:
1. o Signal, o Slack e o Matrix saem do roteiro;
2. só o gerente liga, e o `futuro.md` registra que, depois, qualquer avatar ou robô pode usar a linha;
3. ele perguntou se dava para chamar o gerente pelo Telegram para abrir o escritório e, com ele, os devs. Dá, pela convocação da ADR-0086, e entrou no marco;
4. toda trava atingida fica registrada, para um relatório.

## Decisão

1. **O canal é o Telegram,** pela Bot API, atrás de uma porta (`PhonePort`). O adaptador é nosso, sobre o cliente HTTP do projeto, sem biblioteca nova, testado contra um Telegram falso. O CI nunca chama o Telegram.
   - Ele recebe pelo `getUpdates`, uma conexão que sai do Mac, sem endereço público.
   - Um bot não vê as mensagens de outro.
   - A conversa fica na nuvem do Telegram, sem ponta a ponta. Por isso não passam código, segredo nem dado pessoal, e o robô `telefone` confere cada mensagem.
2. **O roteiro dos canais:**
   - o e-mail em seguida, para o resumo do dia e os textos longos;
   - o WhatsApp pela Cloud API, com o escritório na nuvem e depois de ler a política da Meta na fonte;
   - nunca as bibliotecas não oficiais do WhatsApp;
   - o Signal, o Slack e o Matrix ficam fora do roteiro.
3. **Só o gerente telefona.** O dev levanta a mão no mundo e pergunta ao gerente. Quando o usuário está, ele responde na tela; quando não está, o gerente leva a pergunta ao telefone e traz a resposta.
   - A linha não sabe quem é o gerente: quem telefona é uma lista nos dados do mundo (`phone.callers`).
   - Qualquer avatar ou robô usar a linha fica no `futuro.md`.
4. **O gerente fica no escritório sem o humano,** enquanto houver um dev, como o `script/gerente-telefonista`, que só leva e traz: não escreve, não aceita, não devolve, não arquiva e não convoca por conta própria. A convocação acaba quando quem a abriu sai: o humano, ou o telefone pelo `/fechar`.
5. **O gerente de mente** entra como a segunda parte do marco, só depois do teste do laço com o script, e sem as ações de decidir. Se o script atrasar, ele vai para a v0.5.
6. **A mão levantada,** uma ação do gênero (`raise_hand`) e a ferramenta `levantar_mao`:
   - uma por dev, até quatro opções;
   - vence em 4 horas de expediente, e o dev segue pelo "se ninguém responder" que escreveu ao levantá-la;
   - nunca se levanta de novo sozinha;
   - a mente acorda com a resposta, e só com ela.
7. **As travas,** todas código determinista, fora do modelo:
   - só a pergunta acorda alguém, e cada pergunta tem uma resposta;
   - as cotas: 3 mãos por hora e 8 por dia de cada dev, e 20 mensagens por dia do escritório;
   - o fusível da linha: 6 mensagens em 10 minutos, ou 30 recebidas, com um alarme só, e volta só pelo `/religar`;
   - mandar no máximo uma vez;
   - só o `chat_id` pareado é ouvido;
   - **toda trava atingida vira o fato `office.limit.reached.v1`:**
     - o fato diz qual trava disparou, o limite, o valor, quem e o que aconteceu depois;
     - o fusível de respostas do dev, que hoje só escreve no log, passa a publicá-lo;
     - o `make travas` monta, a partir do arquivo, a tabela por dia;
     - o `/estado` e o resumo das 18:00 trazem as do dia.
8. **O que o usuário faz pelo telefone:**
   - responder a uma mão;
   - `/estado`, `/parar`, `/religar`, `/quieto`, `/abrir` e `/fechar`;
   - recados, que nenhuma mente lê.

   Escrever pedidos pelo telefone fica para depois.
9. **O horário:** as mãos chegam das 08:00 às 22:00 de São Paulo, e os alarmes passam sempre.
10. **Os alarmes pela linha:** o teto de gasto, os fusíveis, a troca recusada pelo supervisor e a queda de um processo.
11. **A criação do M29 é o robô `resumo`:** o resumo determinista do dia, mandado às 18:00 e usado no M30. O pedido sai como um "Para todos".
12. **O usuário abre o escritório pelo telefone:**
    - fora do expediente, o `/abrir` põe o gerente-telefonista na sala, e os devs vêm pela convocação da ADR-0086;
    - o `/fechar` acaba com a convocação;
    - as travas: uma abertura de cada vez, duas por dia, só na janela das 08:00 às 23:00, e os tetos de gasto de sempre;
    - o escritório desligado não ouve o telefone, e subi-lo de longe fica no `futuro.md`.

## Consequências

- **Uma voz e uma cota só no celular,** e um lugar só para as travas. O dev não ganha ferramenta de fora do mundo: a mão é uma ação validada pelo kernel, e serve também com o usuário na sala.
- **O usuário ganha um freio no bolso** (`/parar`) e uma porta (`/abrir`), e nenhuma chave: mesclar, aceitar e as chaves nunca passam pelo telefone.
- **O laço tem um teste e2e próprio,** com três devs, o gerente e um usuário falso que responde a tudo. Cada disparo fica no arquivo, e o relatório o mostra sem depender da conta.
- **A conversa pelo Telegram fica na nuvem de uma empresa de fora.** A porta deixa trocar de canal trocando o adaptador.
- **Fica mais difícil:** o gerente passa a ter um controlador sem o humano. Muda a regra do fim da convocação, e a tela precisa mostrar quem está na cadeira dele: o humano ou a linha.

## Adendo (5/dez): a mão levantada na implementação

O passo 1 do plano (a mão sem o telefone) acertou quatro pontos que o plano deixava em aberto ou dizia de outro jeito.

**A mão fica no pedido** (o usuário, em 5/dez). O plano dizia que o dev, enquanto espera, pode pegar outro pedido do quadro. Ficou o contrário: o pedido continua "fazendo" com a mão, o dev não trabalha nele e não pega outro, e segue um pedido por vez. A resposta abre a próxima sessão no mesmo espaço da oficina, com a pergunta e a resposta no texto do pedido. Assim a oficina nunca tem dois espaços abertos de um dev, e o fio do trabalho não se perde.

**Os fatos da mão são `world`, e não `observer`.** A resposta precisa chegar ao dev pela percepção, como chegam os fatos do pedido. Com `observer`, ela não chegaria. Nada na mão é oculto: a pergunta e a resposta são a conversa de trabalho entre o dev e o gerente.

**As ações vão pelo comando genérico.** O plano listava os comandos `cmd.office.raise_hand.v1` e `cmd.office.answer_hand.v1`. A mão é uma ação do gênero, como as do pedido, e vai pelo `campsverso.cmd.action.propose.v1`, com `raise_hand` (o dev) e `answer_hand` (o gerente, de qualquer lugar da sala, sem andar até o dev). O kernel valida e publica os fatos.

**As 4 horas de expediente são o tempo do dev na sala.** A mão é uma entidade do mundo (`mao-NNN`, sem lugar no mapa, sempre à vista), com um contador de minutos que só desce com o dev na sala, fora da hora do almoço: o almoço (na rua ou na copa) e a noite não contam. A conta fica num atributo oculto, para não publicar um fato a cada minuto. A mão vencida sem o "se ninguém responder" faz a mente largar o pedido, como uma sessão que não chega ao fim, e o dev avisa na sala.

A recusa pela cota chega à próxima sessão do pedido como um aviso: "a sua mão não subiu: … Siga sem a resposta". O fato `office.limit.reached.v1` dessa recusa entra com o registro das travas, no passo 6.

## Adendo (5/dez): a linha, antes de ligar

O passo 2 do plano (a porta, o adaptador do Telegram e o falso, com o pareamento, as cotas, o fusível, o horário e o `update_id`) acertou seis pontos.

**A porta tem duas metades.** A `PhonePort` é a linha: manda, lê, confirma o toque num botão e tira os botões de uma pergunta. Ela não decide nada e devolve o que chegou de qualquer conversa. O `PhoneLedger` é o livro da central: o `chat_id` pareado, o próximo `update_id`, a hora em que o fusível abriu e cada mensagem, com uma chave única (a mão `mao-004`, o alarme `teto:2026-12-05`) e o estado dela (na fila, mandada, falhou). A mesma chave nunca entra duas vezes. O livro tem um adaptador em memória, para os testes, e um em SQLite, num arquivo só da central, que grava cada mudança na hora.

**O que não é texto nem botão vira `other`.** Uma figurinha, uma foto ou uma mensagem editada só fazem a leitura andar. A central não age sobre eles.

**O Telegram falso fica do outro lado do transporte do `httpx2`.** Ele responde como a Bot API: o `getUpdates` a partir do `offset` esquece o que veio antes, o token errado é um 401, o texto e o dado do botão têm os limites do Telegram, e a recusa por excesso (429) traz o `retry_after`. O teste do adaptador, o teste do laço e o ensaio usam esse falso, e o CI nunca chama o Telegram. O token só vai no caminho da chamada. A exceção do cliente HTTP, que poderia trazer o endereço, é cortada antes de virar o erro da linha.

**A central é `services/phone` (`campsverso_phone`),** um serviço como o publicador: só o `main.py` conhece os adaptadores. As regras da linha são funções puras da hora que a central passa:
- a cota de 20 mensagens por dia de São Paulo conta as mãos e as respostas aos comandos, e não os alarmes. Acima dela, a mensagem não sai: a mão segue aberta na tela e vence com o plano dela;
- o horário vale só para as mãos. A resposta a um comando do usuário, como um `/estado` às 23:00, sai na hora, como os alarmes;
- o fusível de saída conta tudo o que sai e abre na sétima mensagem em 10 minutos, que fica na fila. Com o fusível aberto, nada sai além do alarme dele, que sai uma vez. O de entrada conta o que chega da conversa pareada. O `/religar` zera as duas janelas, e a cota do dia continua contada;
- o fusível aberto fica no livro, e uma subida não o fecha;
- uma falha espera o que a linha pediu (o 429), ou 5 e 10 segundos, e na terceira a mensagem falhou.

**O pareamento é um código de 8 letras e números sem os que se confundem** (sem 0, O, 1 e I), com cerca de 10¹² combinações. Ele vale 10 minutos e uma vez só, e 5 chutes errados o queimam. O `/start` sem código, o botão "Começar" do Telegram, não conta como chute. A comparação é em tempo constante.

**O relógio de São Paulo é o `-03:00` fixo,** como no resto do escritório: o Brasil não tem horário de verão desde 2019. Se ele voltar, a troca fica num lugar só.

## Adendo (5/dez): a central

O passo 3 do plano (a central sob o supervisor, com o robô `telefone` antes de mandar) acertou sete pontos.

**A resposta do telefone é um comando de fora, `campsverso.cmd.office.hand.answer.v1`.** A central não é o controlador de nenhum avatar, então não propõe a ação `answer_hand`. Ela manda um comando do cartucho, como o vigia do GitHub manda o relato do PR: a mão, e a opção do botão ou o texto que o usuário escreveu citando a pergunta. O kernel confere como confere a resposta da tela (a mão aberta, a opção entre as dela, o texto no limite) e responde em nome do gerente do elenco, com o canal `phone`. A recusa sai no `world.command.rejected`, e o replay refaz o comando sem perguntar ao telefone. O produtor novo dos contratos é `phone`.

**A central lê só os fatos das mãos,** em `world`, com um consumidor durável (`phone-<mundo>-hands`). Ao subir, ela alcança o stream antes de mandar a primeira mensagem: uma mão levantada e respondida enquanto ela estava fora entra e sai da fila sem tocar o celular. A mão respondida na tela, ou vencida, cancela a mensagem que ainda não saiu, ou tira os botões da que saiu; um toque atrasado o kernel recusa.

**O robô `telefone` desta versão confere cada mão antes da fila.** Ele roda como um processo, com o Python da pasta e um ambiente mínimo (o caminho, uma casa vazia e a língua): nenhum segredo do `.env` chega a ele, e as ferramentas continuam fora do sistema. A mão recusada fica só na tela, e o registro guarda o motivo, sem o texto.

**A mensagem** é "<nome> pergunta no pedido <n>:", a pergunta e "Se ninguém responder:" com o plano do dev, em até 1.000 caracteres, a régua do robô: o plano encurta primeiro, e a pergunta guarda 600. Os botões levam `mao-NNN:<opção>`. O nome vem do `codehost.names` do mundo, e a seção `phone` pode trocar algum. O link do PR fica para quando o fato da mão o trouxer: a central não lê o estado do mundo.

**Até a tela mostrar o código (o passo 7),** ele fica num arquivo só do dono, `<dados>/phone/<mundo>/pareamento.txt`, trocado quando vence e apagado no pareamento. O código nunca vai ao registro.

**Só uma central lê o bot.** Ela roda só na pilha viva do supervisor, e não na fumaça, no Procfile nem no sandbox: duas centrais com o mesmo token roubariam as respostas uma da outra. O mundo liga a linha pela seção `phone` (só o mundo 04, por enquanto), e sem o `TELEGRAM_BOT_TOKEN` a central só espera. O usuário `phone` do NATS publica só o comando da resposta e lê `world`; não lê `agent` nem `internal`, e não publica fatos.

**Ficam para os passos seguintes:** a lista de quem telefona (`phone.callers`), que entra com o gerente-telefonista (passo 4), e os fatos da linha (`phone.sent`, `phone.received`, `phone.fuse`), que entram com os alarmes e o registro das travas (passos 5 e 6). Por enquanto, a central conta o que faz no registro dela.

## Adendo (5/dez): o gerente liga

O passo 4 do plano (o gerente-telefonista) acertou seis pontos, com duas escolhas do usuário: o telefonista senta à mesa de reunião, e é o gerente quem liga.

**O gerente sem ninguém nele é o telefonista.** O controlador padrão do gerente no elenco passa de `script/gerente-fora`, que o deixava do lado de fora, para `script/gerente-telefonista`. O elenco o marca como `telephonist`: o cenário o põe em `office.telephonists`, e a definição do avatar ganha `leaves_on_release` falso. O kernel continua a pôr o gerente para dentro pela porta quando alguém o assume, mas não o tira ao ser devolvido: o expediente decide. O mundo retomado segue o controlador padrão da definição (o snapshot guardava o antigo), e a vista do mundo ganha `possessed(avatar)`, o assumido por outro controlador que não o padrão.

**O telefonista fica na sala enquanto há um dev lá dentro.** O sistema do expediente o põe para dentro com os devs e o tira com eles, com o motivo `telefone`; com alguém nele (o humano, ou o script dos testes), ele fica até ser devolvido. Sem ninguém nele e sem mão, ele senta na primeira cadeira livre de costas da mesa de reunião, que já é um assento na arte da reforma; o mapa não mudou. No mapa de sempre, sem a sala de reuniões, ele espera ao lado do quadro.

**Quem liga é o gerente, uma vez por mão.** A ação nova `phone_hand`, do gerente, de qualquer lugar da sala, leva uma mão aberta ao telefone: marca a mão (`ligada`, com quem ligou) e publica o fato novo `campsverso.office.hand.phoned.v1`, com a pergunta inteira, as opções e o plano do dev. A mão respondida ou já ligada recusa. A ligação não responde nada: a mão segue aberta, e a resposta vale da tela ou do celular. O telefonista liga a mão aberta mais antiga que ninguém ligou, e espera 20 segundos entre uma olhada e outra.

**A central manda a mão ligada, não a levantada.** Ela passa a ler o `hand.phoned`, e só manda a mão ligada por um avatar da lista `phone.callers` do mundo (no 04, `[gerente]`); a mão só levantada fica na tela. Com o humano no gerente, o script não tem a vez e ninguém liga: ele responde na tela.

**A visita e a convocação são de quem assume o gerente.** O telefonista sozinho não é visita: a convocação ao entrar começa quando o humano assume o gerente, esteja ele na sala ou não, e a convocação pela tela acaba (`saida`) quando ninguém mais está no gerente. Assim, um dev convocado pelo humano vai embora quando o humano sai, mesmo com o telefonista na sala, e a convocação pelo telefone (o passo 5) terá a regra dela.

**Os mundos e as fábricas.** O entry point `escritorio` dá o vigia e o telefonista, e os mundos do escritório (o 02, o 03, o 04 e o demo) têm o gerente nos ajudantes; o mundo dos testes e do soak usa o `escritorio_testes`, com o gerente-script de sempre. A tela mostra o gerente sem ninguém como "na linha" e marca "no celular" a mão ligada. As notas da mente do dev não mudaram (mudá-las pediria gravar de novo a fita do escritório): que o gerente na mesa de reunião é o telefonista, e que a pergunta vai pela mão, fica para o passo 8.

## Adendo (5/dez): o que o usuário faz pelo telefone

O passo 5 do plano (os comandos, os recados e os alarmes) acertou nove pontos.

**Os alarmes vêm do sinal da guarda e do diário do supervisor.**
- A central ouve o `live.budget.v1` e avisa o teto do dia, o total e o de um pedido. O sinal diz o que está estourado agora, e não quando estourou: o primeiro sinal que a central ouve ao subir só marca o que já estava estourado, para uma subida não repetir alarmes velhos.
- A troca recusada, a volta e o laço de quedas vêm do diário do supervisor (`versoes/supervisor.jsonl`), que a pilha viva passa à central. Uma queda só, que o supervisor reergue, não toca o celular. O motivo de uma recusa fica no diário: ele pode trazer a saída de um comando, que não vai ao telefone.
- Cada alarme tem uma chave (`teto:dia:12:20.0`) e sai uma vez, a qualquer hora e fora da cota.
- O alarme do fusível de respostas do dev entra com o `office.limit.reached.v1`, no passo 6.

**O `/parar` é um freio na guarda, e não no kernel.** O comando novo `campsverso.cmd.ops.minds.switch.v1`, do telefone, chega à guarda de orçamento. Ela guarda o freio no livro-caixa, publica o `ops.minds.switched.v1` quando ele muda e põe `stopped` no sinal de vida. A mente do escritório desliga como no teto do dia, diz por que uma vez, e a rotina conduz o dev até o `/religar`. O mundo não para: quem já desligava as mentes era a guarda, e o freio fica junto das outras travas de gasto. O `/religar` também fecha o fusível da linha.

**A visita pelo telefone são dois comandos e dois fatos do gênero:** o `cmd.office.visit.open.v1` e o `close`, o `office.visit.opened.v1` e o `closed.v1`, em `world`.
- Sem nomes, o `/abrir` convoca os devs que vêm sozinhos quando o gerente entra (o acordo de cada um; hoje, só o Tiago), para a noite não ligar mentes a mais. Com nomes (`/abrir Lívia, Kenji`), vêm só esses, cada um pelo acordo dele.
- As travas são as da decisão 12 e mais duas: nunca no expediente (a recusa vem com o `/estado`) e nunca com o gerente assumido na tela. A cota do dia fica nos dados (`phone_visits.per_day: 2`).
- A convocação do telefone não acaba quando um humano assume o gerente e o devolve: acaba no `/fechar`. A visita fecha sozinha quando a última convocação dela acaba (o teto, a janela, o expediente ou a dispensa pela tela), e o celular é avisado.
- O fato `staff.summoned.v1` só conhece as origens `entrada` e `gerente`, e o enum não cresce dentro da versão. A convocação do telefone sai nele como `gerente`, e o atributo do dev (`convocado_origem`) diz `telefone`.

**O `/estado` não leva nada que um modelo escreveu.** A central projeta os fatos `world` com a projeção comum (ADR-0050), guardada em `mundo.json` na pasta dela, e monta a mensagem só com nomes, números e estados: quem está na sala, quantos pedidos em cada estado, de quem são as mãos levantadas, o gasto do dia contra o teto e as contas da linha. O título de um pedido e a pergunta de uma mão não saem por ali; a pergunta só sai pela mão ligada, que passou pelo robô `telefone`.

**A resposta a um comando espera o kernel.** O `/abrir` e o `/fechar` respondem pelo fato que o comando causou ou pela recusa:
- o fato vem pelo `causationid` e pelo tipo esperado, porque o kernel publica antes a mudança de atributos com a mesma causa;
- a recusa vem do `world.command.rejected.v1`, pelo `command_id`. Para lê-la, o usuário `phone` do NATS pode criar só um consumidor em `observer`, filtrado nesse tipo;
- sem resposta em 30 segundos, a central diz que o escritório pode estar fora do ar.

A resposta a uma mão e o recado só voltam ao celular quando o kernel os recusa.

**Os comandos são lidos sem modelo** (`commands.py`). O nome do `/abrir` vale pelo id ou pelo nome da tela, sem acento nem maiúscula. Com o fusível aberto, a central só ouve o `/religar`. Um comando desconhecido, ou mal escrito, responde com a lista e com o que não deu para entender.

**O `/quieto` vale só para as mãos.** Até a hora pedida (2 horas sem número, até 24), as mãos esperam na fila; os alarmes e as respostas passam. A marca fica no livro da linha e sobrevive a uma subida. O `/quieto 0` acaba antes.

**O recado é `observer`.** O texto sem barra que não cita uma pergunta vira o `cmd.office.phone.note.v1`, e o kernel publica o `office.phone.noted.v1`, em `observer`, para nenhuma mente o ler. O gateway o deixa chegar à visão do jogador, como os fatos da oficina. A tela o mostra na conversa e num cartão no painel das mãos, com um "Lido" que fica no navegador, fora do estado do mundo.

**O computador do dev muda só no hash.** A central passou a depender da projeção comum, e o `uv.lock` ganhou uma aresta. O Dockerfile gerado da receita leva o hash do `uv.lock`, então a imagem é a mesma receita com outra tag.

## Adendo (5/dez): o registro das travas

O passo 6 do plano (o registro das travas, o `make travas`, o teste do laço e o soak com a linha) acertou oito pontos.

**Um fato com três produtores.** A trava atingida (`office.limit.reached.v1`, `observer`) nasce em três lugares: no kernel (as cotas da mão e as do `/abrir`), na central (as da linha) e na mente do dev (o fusível de respostas). O `x-producer` de um contrato passa a aceitar uma lista de papéis, sem repetição; o registro gerado escreve `kernel|phone|controller`, e o AsyncAPI copia a lista. A alternativa, mandar tudo ao kernel por um comando, faria do kernel o escrivão do que não é do mundo, e o fusível da mente esperaria por ele.

**A recusa leva o registro.** A `Rejection` da cartridge-api ganha `records`, os fatos que a recusa deixa. O kernel os publica logo depois do `action.rejected.v1` ou do `world.command.rejected.v1`, com a mesma causa e a mesma correlação. O `World.record` só aceita um tipo `observer` da cadeia de domínios do cartucho. A ação continua conferindo antes de mudar: a recusa não muda o estado do mundo, e o registro não é visto por nenhuma mente.

**Os nomes das travas e o que aconteceu** (`limit` e `outcome`):
- no kernel, `recusou`:
  - `mao_por_hora` e `mao_por_dia`, de quem é o dev e sobre o pedido;
  - `abrir_uma_por_vez`, `abrir_janela` e `abrir_por_dia`, de quem é o `telefone`;
- na central, de quem é a `linha`:
  - `linha_cota` e `linha_tentativas`, `largou`;
  - `linha_robo`, `barrou`, com o motivo do robô e nunca o texto barrado;
  - `linha_estranho`, `ignorou`, no máximo um a cada 10 minutos e sem o `chat_id` de fora;
  - `fusivel_saida` e `fusivel_entrada`, `abriu`, e `fechou` no `/religar`. O fato `phone.fuse` que o plano previa ficou dentro deste;
- na mente, `respostas_dev`, `rotina`, na primeira vez que o fusível de respostas dispara na hora.

O fato leva, quando há, o limite (`threshold`), o valor que o atingiu (`value`), sobre o quê (`about`: o pedido, a mão ou a chave da mensagem) e um detalhe de até 200 caracteres.

**O que sai e o que chega vira fato, sem o texto.** São o `office.phone.sent.v1` (a mão, a resposta ou o alarme, com a chave, as tentativas e a conta do dia) e o `office.phone.received.v1` (o comando, o botão, a resposta citando, o recado ou outra coisa, com o nome do comando, a mão e as horas do `/quieto`), os dois em `observer` e da central. O `make travas` tira deles a conta da linha e os freios.

**A central conta as travas do dia.** Ela lê o `office.limit.reached` de todos, com um consumidor durável em `observer` filtrado nesse tipo, e conta por trava e por quem, no dia do mundo. O `fechou` não conta como disparo. A conta vai ao `/estado` ("Travas atingidas hoje:") e fica em `travas.json`, para uma subida. O fusível de respostas de um dev vira alarme no celular, mas só depois de a central alcançar o stream, para uma subida não repetir alarme velho. O `nats.conf` dá à central e à mente só os assuntos que cada uma publica.

**O `make travas` lê o arquivo do mundo.** Por dia, cada trava sai com quantas vezes disparou, a primeira e a última hora, quem e o que aconteceu. Junto vêm os tetos da guarda (`ops.budget.exceeded`, como `teto_do_dia`, `teto_do_pedido` e `teto_total`), os freios (o `ops.minds.switched` e o `/quieto`) e a conta da linha. A hora é a do mundo; um fato sem ela fica na hora de São Paulo. `DE=` e `ATE=` limitam o período, e nenhum modelo é chamado. No arquivo do mundo 03, o relatório acha o 24/nov: o teto total, três vezes, às 17:59.

**O teste do laço roda em memória.** O Pipeline e a central de verdade usam o Telegram falso, e o relógio da central anda com o do mundo, de minuto em minuto. Num NATS com processos, o teste não controlaria a vez do usuário; as permissões da central ficam com o `test_telefone` e com o soak. O dev-script ganha `asks_again`, que pergunta de novo a cada resposta, e o gerente-script ganha `phones`, que liga como o telefonista; as duas chaves vêm desligadas. Numa manhã com os três devs:
- cada dev levanta três mãos, e a quarta é recusada pela cota da hora;
- o fusível de saída abre uma vez, na sétima mensagem em 10 minutos, com um alarme só;
- depois do `/religar`, as três mãos que esperavam saem;
- saem 11 mensagens (9 mãos, 1 alarme e 1 resposta) e chegam 19;
- nenhum dos 9 recados aparece no stream `agent` de um dev;
- o relatório das travas monta a tabela do laço.

**O soak com a linha.** O `make soak LINHA=1`, no escritório, troca os ajudantes pela fábrica `escritorio_linha`: o gerente-script põe uma pergunta em cada pedido e leva cada mão ao telefone. O soak hospeda a central, com o usuário `phone` do NATS, o Telegram falso e o usuário falso (`campsverso_testkit.linha`). No fim, confere no arquivo que cada mão saiu uma vez e voltou respondida e que nenhuma trava da linha disparou. Um dia leva cerca de um minuto e roda nos e2e. O testkit passou a depender da central, e o Dockerfile do computador do dev mudou de novo só no hash do `uv.lock`.

## Adendo (5/dez): o código na tela

A parte de código do passo 7 (o pareamento pela tela, no lugar do `pareamento.txt` do adendo da central) acertou cinco pontos. A conversa de verdade pelo Telegram espera o usuário.

**O pedido é um comando sem segredo.** O "Ligar o telefone" manda o `cmd.ops.phone.pair.v1`, do operador, só com o motivo. Quem o lê é a central, com um consumidor durável no COMMANDS, como a guarda lê os tetos; o kernel deixa de lado os comandos `ops`. Com um telefone já pareado, a central não dá código. Com um código ainda valendo, mostra o mesmo. Um pedido de mais de um minuto não faz nada: é o que esperou a central subir, ou a reentrega de um velho, e ninguém está olhando a tela por ele.

**O código só anda no sinal de vida da central.** O `live.phone.v1` sai a cada 5 segundos, e logo depois do pedido, do pareamento e do código queimado ou vencido, em `campsverso.<mundo>.live.phone`, que nenhum stream guarda. Ele leva se há telefone pareado e, enquanto vale, o código e até quando. No NATS, só a central publica ali e só o gateway ouve; a mente não pode ouvir, e a central não fala pela guarda. O código não vai a fato, ao registro da central nem ao arquivo do gateway. O `pareamento.txt` some: a central o apaga na subida, se sobrou dos passos 2 a 6.

**Só a visão do operador o vê.** O gateway põe `phone` no estado do operador (`alive`, `paired` e, com a central viva, o código e `expires_at`); a visão do jogador não tem a chave. Depois de 3 sinais perdidos, `alive` vira falso, e o código sai da tela, porque sem a central ninguém o confere. O pareamento é do operador, como os tetos.

**A gaveta do operador ganha a seção "Telefone":**
- sem telefone, o botão "Ligar o telefone";
- com o código, o `/start CÓDIGO` em letra grande, que um toque seleciona inteiro, e a hora em que vence, na hora do escritório. O código vencido some da tela sem esperar o próximo sinal;
- pareado, "Ligado";
- sem sinal da central, um aviso.

Num mundo sem a central (o demo, a fazenda), a seção não aparece.

**Fica de fora:** desligar o telefone ou trocar de celular pela tela. Hoje, o pareamento só se refaz apagando o livro da central (`telefone.sqlite`), com ela parada.

## Adendo (5/dez): o sandbox com telefone, por um segundo bot

O passo 7 pede a conversa de verdade pelo Telegram com um dev do demo, que roda no sandbox, e o adendo da central dizia que a central não roda no sandbox. O usuário escolheu um segundo bot, só para os testes.

**Cada bot tem uma central só.** A regra "só uma central lê o bot" passa a ser por token:
- o escritório vivo lê o `TELEGRAM_BOT_TOKEN`, o bot que o usuário criou primeiro, sob o supervisor;
- o sandbox lê o `TELEGRAM_BOT_TOKEN_TESTE`, o bot de testes, e nunca o do vivo.

Os dois ficam no `.env` do checkout principal, fora do git. A fumaça e o Procfile continuam sem central.

**O `make sandbox TELEFONE=1`**, no escritório, põe no mundo do sandbox a seção `phone` do mundo 04, com os nomes dos devs, e sobe a central com `--token-env TELEGRAM_BOT_TOKEN_TESTE`. O sandbox nem sobe, e não cria a pasta, quando falta o token de testes ou quando ele é o mesmo do vivo. A comparação não mostra os tokens. Uma pasta que nasceu sem o telefone não o ganha ao retomar.

**O pareamento é de cada pasta**, como o resto do sandbox. O "Ligar o telefone" fica na gaveta do operador do sandbox. Um sandbox com telefone de cada vez: dois roubariam as respostas um do outro, como duas centrais no mesmo bot.

**No demo**, quem pergunta é o dev-script, pela linha "Pergunta:" do pedido, com as opções entre parênteses, separadas por barra, e quem liga é o telefonista, o gerente sem ninguém nele. A conversa não chama modelo nenhum. A 72×, a mão vence em uns 3 minutos de verdade (as 4 horas de expediente); a 1×, espera as 4 horas.

## Adendo (6/dez): a conversa que fica e o gerente de mente

A conversa de verdade do passo 7 passou em 5/dez. O usuário achou três coisas que faltavam, e elas viraram o passo 7b. O plano do passo 8 foi aprovado no mesmo dia, com as sete recomendações (o plano do M29, §13).

**A pergunta no celular diz como acabou.** Quando a mão é respondida ou vence, a central reescreve a mensagem dela, sem os botões, com uma linha no fim:
- "Respondida: Amanhã." quando a resposta veio do telefone;
- "Respondida na tela: …" quando veio do gerente na sala;
- "Venceu sem resposta: Kenji segue o plano." ou "… larga o pedido.".

É uma edição (`editMessageText`), e não uma mensagem nova: não conta nas cotas, e vale também para a pergunta sem botões. Na porta, o `clear_buttons` virou o `close(chat_id, message_id, text)`. A edição recusada (a mensagem apagada no celular) fica no registro como `phone.close_failed`.

**Na conversa da tela, a pergunta e a resposta são falas:**
- a pergunta é uma fala do dev, com a marca da mão e o pedido, na cor do cartão da fila;
- a resposta é uma fala do gerente: "Camps (telefone): Amanhã", como o recado, ou "Camps: Amanhã", da tela;
- a mão vencida segue como uma linha do sistema.

**A conversa sobrevive à página recarregada e ao gateway que reinicia.**
- O gateway guarda à parte os 200 últimos fatos da conversa: as falas, os recados e os fatos do quadro, da convocação, da luz, da mão e da visita. Eles ficam num arquivo dele (`gateway-talk.json`), gravado só quando chega um deles. Na chegada, os que a linha do tempo já perdeu vão antes dela, na mesma lista. O contrato não muda.
- A tela guarda os 400 últimos à parte da linha do tempo, com os marcos da oficina (o começo da sessão, os testes, o fim e os robôs), e recomeça deles a cada chegada.

**O gerente de mente (o passo 8), como aprovado:**
1. o modelo é o Sonnet 5.5, com esforço baixo;
2. ele responde sozinho só com o que o pedido ou o quadro diz, citando onde; quando liga, a pergunta vai como o dev a escreveu, tirada do fato;
3. os recados do usuário ficam fora da mente no M29, e "o gerente lê o recado" vai para o `futuro.md`;
4. quando ele responde sozinho, o telefone não toca; a resposta fica na conversa, marcada como da mente, e o `/estado` conta quantas foram no dia;
5. o `office.hand.answered.v1` ganha o campo opcional `controller`, para a tela e o relatório separarem a mente do humano;
6. ele só liga com `MENTE=…,gerente_escritorio`, no sandbox e no escritório vivo, e no vivo só depois da prova paga;
7. as chamadas pagas são uma de cada vez, cada uma com o ok do usuário: a fita, depois a prova das três mãos.

## Adendo (6/dez, à tarde): como o gerente de mente funciona

O passo 8, como ficou no código. As sete decisões do adendo de cima valem; aqui, o mecanismo.

**O padrão do mundo, e não a posse.** A mente do dev assume o avatar ao subir. Para o gerente, isso quebraria três coisas: assumido, ele conta como o humano (a visita, a porta, a sala por 24 horas); entraria pela porta de madrugada; e, quando o humano o soltasse, ele voltaria ao script do cartucho, com a mente parada. Por isso:
- o arquivo do mundo escolhe o controlador padrão de um avatar (`controllers.gerente: {type: llm, id: llm/gerente, default: true}`);
- o kernel o aplica na definição, no mundo novo e no retomado, e confere que o avatar o aceita: o elenco do gerente passa a aceitar `llm`;
- com a mente como padrão, o gerente não conta como assumido, e as regras do telefonista valem;
- o humano o assume como antes, e ao soltá-lo ele volta para a mente;
- o processo da mente não assume o avatar, e sobe com erro se o mundo não a põe como padrão.

**Quem respondeu.** O contexto de cada ação leva o controlador que a propôs (`ActionContext.controller`), guardado na ação em curso, e a resposta pela tela o põe no fato (`controller`) e na mão (`controlador`, o tipo). A tela mostra "Camps (mente)", e o `/estado` conta as mãos do dia respondidas pela mente.

**A mente** (`ManagerMind`, no controller-runner, e a mente `gerente_escritorio`, só com a mesa):
- a rotina é o telefonista dos ajudantes;
- o modelo olha cada mão aberta uma vez, com a pergunta, o pedido dela e os outros pedidos do quadro (os 12 mais novos, sem os arquivados);
- ele usa uma de duas ferramentas: `responder_mao` (a resposta, o número do pedido, o trecho copiado e, se a mão tem opções, a opção) ou `ligar`;
- a mente confere o trecho, sem contar espaços, maiúsculas e as aspas, no título, no que fazer, no aceite e na devolução do pedido citado, com pelo menos 8 caracteres;
- a resposta sai com a citação: "Um por dia (o pedido 3 diz: “…”)", ou, com a opção, "um por dia: o pedido 3 diz: “…”";
- o trecho que não confere, a opção fora da mão, o pedido que não existe, a falha do modelo e a recusa do kernel viram a ligação;
- a chamada mede o gasto como `switchboard`, na guarda do mundo, sem o pedido: o teto de um pedido continua só do dev.

**O que o teste do laço achou.** Um dev que fala com o gerente cancela a ação dele (ADR-0080), e a resposta da mente era cancelada antes de valer: a mão ficava aberta, sem resposta e sem ligação. Agora a mente guarda a resposta decidida e a propõe de novo, sem outra chamada ao modelo, até três vezes, e liga depois. A mão olhada e não respondida vai ao telefone pela própria mente, de novo se a ligação não subiu.

**Onde liga.** No sandbox, a mente de um ajudante vira o padrão dele no arquivo do mundo, e o processo dos ajudantes o deixa: `make sandbox MUNDO=office-campsverso-demo TELEFONE=1 MENTE=gerente_escritorio`. Os mundos demo e 04 têm a seção `minds.gerente` (o Sonnet 5.5, esforço baixo, sem memória). O NATS dá ao usuário `mind` a percepção do gerente. No escritório vivo, depois da prova paga: o supervisor dá a cada pilha com a mente de um ajudante uma cópia do arquivo do mundo, ao lado dos logs (`logs/vivo-<slot>-mundo.yaml`), com a mente como o padrão, pela mesma função do sandbox (`world_with_minds`, nos adaptadores); a fumaça sobe sem mente, com o arquivo de sempre e o telefonista. `make escritorio MENTE=tiago_escritorio,kenji_escritorio,livia_escritorio,gerente_escritorio`.

**Os testes, de graça:**
- a mente com um modelo de mentira: a resposta pelo botão e pelo texto, a citação que não confere, a ligação, a falha, a resposta cancelada e a recusada, o teto e o freio;
- o laço em memória com a mente, no relógio contínuo: três devs que perguntam de novo a cada resposta e um modelo falso que responde tudo. As cotas da hora param cada dev em 3 mãos; as 9 são respondidas pela mente, com uma chamada cada, e o telefone não toca.

**A fita** (paga, com o ok do usuário): `make fita CARTUCHO=office_campsverso CENA=gerente` grava uma mão que o pedido responde, com o Sonnet 5.5 no esforço baixo; em 6/dez, 1 chamada, uns US$ 0,006 (293 tokens de entrada, 1.339 escritos no cache e 207 de saída), e o modelo respondeu pelo botão 1 citando o pedido. O CI a reproduz em `tests/e2e/test_fita_do_gerente.py`. 
**A prova das três mãos** (paga, com o ok do usuário): `make fita CARTUCHO=office_campsverso CENA=gerente-prova`, em 6/dez, 3 chamadas, US$ 0,0072, com o cache lido nas duas últimas. Na mão que o pedido responde, o modelo respondeu pelo botão citando o pedido; na que só o humano sabe, ligou sem dizer nada; na do pedido que se contradiz (um arquivo só no que fazer, um por semana no aceite), apontou a contradição e ligou. Deu o esperado: respondeu, ligou, ligou. O CI a reproduz no mesmo arquivo de teste. Com a prova, o gerente de mente pode ir ao escritório vivo, num passo próprio: o supervisor precisa subir o mundo com o padrão.

**No escritório vivo** (6/dez, com o ok do usuário): o push levou os passos 3 a 8 ao `main` (`e765301..2dc792e`), o CI ficou verde, e o supervisor trocou sozinho às 10:56 (8 s fora do ar). Subiu de novo às 10:59 com `--mind tiago_escritorio,kenji_escritorio,livia_escritorio,gerente_escritorio`: o mundo derivado deixa o vigia nos ajudantes e põe o gerente com a mente. A primeira subida mostrou um defeito antigo do supervisor: ele lia as chaves das pilhas (o script, a guarda, o publicador e o telefone) no arquivo do mundo do repositório de trabalho, e o checkout principal, atrás do `origin/main`, não tinha a seção `phone`; a central ficou de fora. Agora o arquivo é o da worktree viva. Enquanto o checkout principal não chega ao `main`, o supervisor sobe da worktree de trabalho, com `--repo` no checkout principal (a casa, a chave e o `.env` de sempre). A central espera o pareamento, que o usuário faz na gaveta do operador.

## Como ficou (6/dez, o fechamento)

- **O "pronto quando" do plano,** no dia vivo de domingo (o relatório em `docs/arena/m29-o-telefone.md`):
  - **as três mãos foram e voltaram pelo telefone:** o Kenji, a Lívia e o Tiago perguntaram no "Para todos" do robô `resumo`, o gerente de mente levou cada pergunta ao celular em menos de 30 s, e o usuário respondeu da rua, pelo botão. Os três seguiram e entregaram;
  - **o `/abrir` e o `/fechar`** vieram da rua, às 16:28 e às 17:09;
  - **o teste do laço** passa, com e sem o gerente de mente; o `/parar` e o `/religar`, nos testes;
  - **o `make travas`:** o dia vivo não disparou nenhuma trava, e a linha mandou 7 mensagens e recebeu 5;
  - **o alarme da troca recusada chegou ao celular,** sem querer (abaixo).
- **A criação:** o usuário mesclou o PR #13, da Lívia, às 16:59, e arquivou os pedidos 4 e 6; o publicador fechou o #11 e o #12. O CI dos dois ficou vermelho num teste frágil do `briefing`, que a Lívia consertou no #13.
- **O custo do "Para todos":** uns US$ 3,51 (as mãos, as reflexões, o revisor e a mente do gerente, que gastou US$ 0,03). O M29 todo, com as três fitas, custou uns US$ 3,57, bem abaixo dos US$ 10 a 20 do plano.
- **A fumaça com o gerente de mente.** O adendo de cima dizia que a fumaça sobe sem mente, com o telefonista. Foi o erro do dia: o vivo grava o diário com o gerente sob a mente, e a fumaça, com o telefonista, reexecutava outro mundo. O supervisor recusou a mesclagem do #13 por "determinismo quebrado", e recusaria toda troca. Agora a fumaça deriva o mesmo mundo da pilha viva e não sobe os processos das mentes: continua sem chamar o modelo.
- **O resumo no telefone,** depois da mesclagem, como o plano pediu: a central roda o robô `resumo` da versão do `main` (`RobotDaySummary`, atrás da porta `DaySummary`), com o arquivo dos fatos do dia que o supervisor lhe passa (`--archive-dir`). Às 18:00, nos dias em que um dev entrou pelo expediente (a central não conhece os feriados do cartucho, só os fatos), até as 22:00; e a qualquer hora pelo `/resumo`. O resumo conta na cota como uma resposta.
- **A tela,** dos prints do usuário no dia vivo: o cartão da mão cabe numa janela baixa, a resposta diz a quem vai, o CI fica no cabeçalho da ficha, e o quadro perde a aba do arquivado (os pedidos arquivados continuam no estado do mundo e no arquivo).
- **Fica para depois:**
  - no `futuro.md`: a conferência das dependências ao subir o escritório (o Colima desligado travou as primeiras sessões) e a foto na chegada (os devs parados à porta);
  - para o M30: o revisor recebe as perguntas e as respostas das mãos do pedido. Sem elas, ele chamou de grave o que o usuário tinha decidido pela mão.
