# Plano do M29 — o telefone

*Proposto em 29/nov/2026, à noite, com o M28 ainda aberto: faltam o mundo 04, o dia do escritório vivo e a criação, o robô `telefone`. O usuário pediu, viajando, a pesquisa dos canais com os prós e os contras, as travas contra um laço como o de 24/nov, e a resposta a uma pergunta: quem usa o telefone, todos os devs ou só o gerente.*

***Aprovado em 2/dez/2026** (ADR-0098), com quatro ajustes do usuário, já no texto. **Feito em 6/dez** (§15):*
1. ***o Signal, o Slack e o Matrix** saem do roteiro (decisão 2);*
2. ***só o gerente telefona,** e o `futuro.md` registra que, depois, qualquer avatar ou robô do mundo pode usar a linha (decisão 3);*
3. ***o usuário chama o gerente pelo telefone para abrir o escritório,** e com ele vêm os devs, pela convocação da ADR-0086 (decisão 12, nova);*
4. ***toda trava atingida fica registrada,** com um relatório para o usuário (decisão 7).*

**Em uma frase:** o escritório ganha uma linha de Telegram até o celular do usuário. A linha fica na mesa do gerente: o dev levanta a mão no mundo, o gerente leva a pergunta ao telefone quando o usuário não está, e a resposta volta ao dev, que segue com ela. Tudo com cotas, um fusível e um botão de parar no próprio telefone.

**Pronto quando** (o plano macro, §1: "o dev pergunta ao usuário pelo telefone e segue com a resposta"). Na prática:
- **no escritório vivo,** com o usuário fora do mundo, um dev levanta a mão num pedido. A pergunta chega ao Telegram do usuário, que responde por um botão ou em texto. O dev segue com a resposta, e a tela mostra tudo;
- **o teste do laço passa:** um "usuário" falso responde na hora a tudo, com três devs e o gerente, por horas do mundo no modo máximo. O número de mensagens fica abaixo das cotas, e o fusível abre uma vez, com um aviso só;
- **o `/parar` do telefone** desliga as mentes do escritório, e o `/religar` as volta;
- **o `/abrir` do telefone,** fora do expediente, traz o gerente e os devs, e o `/fechar` os manda embora;
- **o `make travas`** mostra, por dia, cada trava que disparou no teste do laço e no dia do escritório vivo;
- **o alarme chega ao telefone:** o teto de gasto, o fusível aberto e a troca recusada pelo supervisor.

## O que o levantamento mostrou

Lido em 29/nov, à noite. As fontes estão no fim.

**No projeto:**
1. **O M28 deixou o lado de dentro.** A criação do M28 é o robô `telefone`, que confere uma mensagem do dev ao usuário (o tamanho, os segredos, as palavras proibidas), marca a mão levantada e a põe numa caixa de saída. A linha, o que leva a caixa até o celular, é do M29 (o plano do M28, §7). A criação ainda não foi feita: ela sai do dia do escritório vivo, quando o usuário voltar.
2. **O que chega pelo telefone é dado, e o dev só fala com o usuário** (o plano macro, decisão 17).
3. **O laço de 24/nov:** o Tiago e o Kenji se responderam das 11:58 às 17:59, 16.774 chamadas, porque toda fala de um acordava a mente do outro. A guarda só o parou no teto total, de US$ 40.
   - **O conserto de 28/nov:** o dev só responde ao gerente, com um fusível de 20 respostas por hora do mundo.
   - **Ficaram no `futuro.md`:** a conversa entre agentes que sempre acaba, e as travas de gasto em todo lugar, com o desligamento geral.
4. **Hoje o gerente só está no escritório com o humano.** Sem ninguém, ele é o `script/gerente-fora`: fica fora da sala, e o elenco não aceita uma mente nele (`accepts: [human, script, replay]`). O dev convocado vai embora quando o gerente sai (ADR-0086).
5. **A mão levantada** está no `futuro.md`, para o M29: um sinal no mundo quando um agente precisa do humano, e a fila de quem espera no painel.

**Os canais.** Para cada um, o que pesa aqui:
- **oficial ou não:** um canal não oficial pode ser derrubado sem aviso;
- **a conta e o número** que pede;
- **o custo;**
- **se recebe sem um endereço público,** porque o escritório roda no Mac, atrás do roteador;
- **se tem botões e resposta ligada à pergunta;**
- **a privacidade.**

| Canal | Oficial | Pede | Custo | Recebe sem endereço público | Botões e resposta ligada | Ponta a ponta |
|---|---|---|---|---|---|---|
| **Telegram** (Bot API) | sim | a conta do usuário e um bot do BotFather | grátis | sim, pelo `getUpdates` | sim | não |
| **WhatsApp** (Cloud API, da Meta) | sim | uma conta empresarial da Meta, um número só dela e a verificação da empresa | por mensagem fora da janela de 24 h | não: o webhook pede HTTPS público | sim | sim, até a Meta |
| **WhatsApp** (Baileys e afins) | não | um número de WhatsApp | grátis | sim | em parte | sim |
| **E-mail** (SMTP e IMAP) | sim | uma caixa, com senha de app ou OAuth | grátis | sim, pelo IMAP | não; a conversa vai pelo assunto | não |
| **Signal** (signal-cli) | não | um número só do bot, com SMS e captcha | grátis | sim | não | sim |
| **Discord** (bot) | sim | a conta e um servidor | grátis | sim, pelo gateway | sim | não |
| **Slack** (Socket Mode) | sim | um espaço de trabalho | grátis, com histórico curto | sim | sim | não |
| **Matrix** (matrix-nio) | sim, protocolo aberto | uma conta num servidor, ou um servidor próprio | grátis | sim | em parte | opcional |
| **ntfy** (push) | sim, código aberto | nada, ou um servidor próprio | grátis | só manda; os botões pedem um endereço que o celular alcance | botões, sem texto | não |
| **SMS** (Twilio) | sim | uma conta e o registro do remetente | uns US$ 0,06 por mensagem no Brasil | não: o webhook pede HTTPS público | não | não |

**O Telegram, a escolha do usuário:**
- *A favor:*
  - a Bot API é oficial, grátis e documentada, e mudou pouco em anos (a versão 10.x em 2026);
  - o bot se cria em um minuto no BotFather, sem verificação e sem número novo;
  - **recebe pelo `getUpdates`, uma conexão que sai do Mac:** não pede endereço público, túnel nem nuvem;
  - os botões (o teclado embutido) e a resposta citando a pergunta ligam a resposta à pergunta sem adivinhar;
  - **contra laços, de fábrica:** um bot não vê mensagens de outro bot, e o Telegram diz que é para isso (o FAQ dos bots);
  - um bot só fala com quem mandou uma mensagem a ele antes, o `/start`. O bot de um estranho não acha o usuário, e o nosso não acha um estranho;
  - o celular, o computador e a web, com a mesma conversa.
- *Contra:*
  - **as conversas com bots ficam na nuvem do Telegram,** sem criptografia de ponta a ponta. Por isso não passam código, segredo nem dado pessoal, e o robô `telefone` confere;
  - **qualquer um que ache o nome do bot pode escrever a ele:** a linha só ouve o `chat_id` do usuário, pareado uma vez por um código mostrado na tela do escritório;
  - **uma atualização não recebida some em 24 horas.** Com o escritório desligado mais que isso, as respostas se perdem;
  - uma empresa só, de fora: a linha fica atrás de uma porta, para trocar de canal trocando o adaptador;
  - o limite de cerca de uma mensagem por segundo numa conversa, que as nossas cotas deixam longe.
- **As bibliotecas:**
  - a `python-telegram-bot` (LGPL-3.0) e a `aiogram` (MIT) existem;
  - a Bot API é HTTP simples, com meia dúzia de métodos para o nosso uso (`getUpdates`, `sendMessage`, `editMessageText`, `answerCallbackQuery`, `setMyCommands`);
  - **a recomendação é um adaptador nosso sobre o cliente HTTP que o projeto já usa,** sem dependência nova, testado contra um Telegram falso, como a porta de modelo.

**O WhatsApp, para o roteiro:**
- *A favor:* é o aplicativo que o usuário mais usa, e a Cloud API é oficial, com botões e as respostas ligadas.
- *Contra:*
  - **pede uma conta empresarial da Meta, um número só para ela e a verificação da empresa,** e a revisão do nome que aparece;
  - **fora da janela de 24 horas, só modelos aprovados antes, pagos por mensagem.** No Brasil, uns US$ 0,007 a 0,008 por mensagem de utilidade, e a Meta passou a cobrar em reais em julho de 2026. Uma pergunta do dev à noite, depois de um dia sem conversa, é um modelo pago;
  - **receber pede um webhook em HTTPS público:** um túnel no Mac ou um pedaço na nuvem;
  - **desde 15/jan/2026, a Meta proíbe na plataforma os assistentes de IA de uso geral.** O nosso caso, o escritório falando com o próprio dono, parece um uso de empresa, mas a regra é interpretada pela Meta, e as fontes que li são de segunda mão. Algumas dizem que o Brasil tem uma exceção pela lei local;
  - **as bibliotecas não oficiais** (o Baileys, o whatsapp-web.js) violam os termos do WhatsApp, e o número pode ser banido sem aviso. Fora.
- **Quando:** na versão em nuvem do escritório, que terá um endereço público, e depois de ler a política da Meta na fonte.

**O e-mail, o segundo canal:**
- *A favor:* é aberto, de qualquer provedor e assíncrono. A conversa se liga pelo `In-Reply-To`, e o e-mail é bom para texto longo, como o resumo do dia.
- *Contra:*
  - **é lento para uma decisão,** não tem botões, e a resposta vem com o texto citado, que é preciso cortar;
  - **as respostas automáticas** (férias, o "não entregue") são um laço clássico. É preciso ignorar o `Auto-Submitted`, o `Precedence` e o remetente do sistema;
  - **no Gmail,** a senha de app ainda funciona nas contas pessoais com a verificação em duas etapas, mas some se a senha da conta mudar, e o Google empurra para o OAuth. Pelo OAuth, ler a caixa é um escopo restrito, com verificação. Uma caixa só do escritório, num provedor com IMAP, evita os dois problemas.
- **Quando:** depois do Telegram, para o resumo do dia e os textos longos.

**Os outros:**
- **O Signal** é o melhor em privacidade, mas não tem API de bot. O signal-cli é um cliente de terceiros, aberto (GPL-3.0), com Java. Pede um número só do bot, com SMS e captcha, e quebra quando o Signal muda o servidor. Fica no roteiro, se a privacidade pesar mais que a praticidade.
- **O Slack e o Matrix** servem a uma equipe, com canais e várias pessoas. São para a organização (ADR-0094), quando o escritório tiver mais de um humano. O Matrix é aberto, com servidor próprio e criptografia opcional (mais trabalho).
- **O Discord** funciona como o Telegram, mas é uma comunidade de jogos, e um servidor só para um bot é estranho. Não acrescenta nada.
- **O ntfy** é aberto e simples, mas só manda. Os botões dele chamam um endereço, que o celular precisa alcançar. Pode ser um alarme de reserva, sem conversa.
- **O SMS** custa por mensagem, pede o registro do remetente nas operadoras e um webhook para receber. Fora.

**Recomendação:** o Telegram agora, atrás de uma porta (`PhonePort`). O e-mail vem em seguida, para o resumo do dia. O WhatsApp entra com o escritório na nuvem. O Signal, o Slack e o Matrix não entram no roteiro: o usuário os tirou na aprovação (2/dez), e ficam só neste levantamento.

## 1. Quem usa o telefone

**A pergunta do usuário:** todos os devs, ou só o gerente? Lembrando que o gerente pode passar a ficar no escritório quando o usuário sai, enquanto houver pelo menos um dev.

**As três opções:**
- **(a) Cada dev telefona direto ao usuário.**
  - *A favor:* é o mais simples, e é a frase do plano macro.
  - *Contra:*
    - três vozes no celular, cada uma com a cota dela;
    - o usuário vira o gerente de todos pelo telefone;
    - cada dev ganha uma ferramenta de fora do mundo, e cada uma é uma porta para um laço.
- **(b) Só o gerente telefona.** O dev levanta a mão no mundo e pergunta ao gerente, como numa empresa. Quando o usuário está, ele mesmo responde na tela. Quando não está, o gerente leva a pergunta ao telefone e traz a resposta.
  - *A favor:*
    - **uma voz e uma cota só,** e um lugar só para as travas;
    - o dev não ganha ferramenta nova: levantar a mão é uma ação do mundo, validada pelo kernel;
    - **o usuário presente e o ausente usam o mesmo caminho,** e só muda quem responde;
    - é o desenho de uma empresa: o dev pergunta ao gerente, e o gerente liga para o dono.
  - *Contra:* um passo a mais, e o gerente precisa ficar no escritório sem o humano. Isso muda a convocação, porque hoje o dev convocado vai embora quando o gerente sai.
- **(c) O gerente com uma mente.** Como em (b), mas o gerente pensa: responde ele mesmo o que o pedido e o quadro já dizem, junta as perguntas e só liga para o usuário quando é uma decisão.
  - *A favor:* menos mensagens ao usuário.
  - *Contra:*
    - **volta a conversa entre dois agentes,** do jeito do laço de 24/nov (o dev e o gerente agora pensam os dois);
    - uma mente a mais para pagar;
    - **um modelo no meio pode distorcer a pergunta do dev.**

**Recomendação: (b) no M29, com o gerente-telefonista como um script, e (c) como a segunda parte do marco, só depois que o teste do laço passar com (b).** O script não pensa: leva a pergunta como o dev a escreveu e traz a resposta como o usuário a deu. Sem um modelo no gerente, não há conversa entre agentes. É o mesmo desenho do (c), sem o risco, e o (c) entra trocando o controlador do gerente, sem mudar a linha.

**Na aprovação (2/dez), o usuário confirmou: só o gerente telefona.** No futuro, qualquer avatar ou robô do mundo pode usar a linha (um robô que avisa que o CI quebrou, um vigia que viu algo estranho), e isso fica no `futuro.md`. Para não fechar essa porta:
- **a linha não sabe quem é o gerente.** Quem pode telefonar é uma lista nos dados do mundo (`phone.callers: [gerente]`), e a central confere o avatar de cada mensagem contra ela;
- abrir a linha a outro avatar é mudar a lista e dar a ele as cotas dele, sem mudar a central nem a porta.

**O que muda no gerente:**
- **Ele fica no escritório quando o usuário sai,** enquanto houver pelo menos um dev, sentado à mesa dele. O controlador passa do `script/gerente-fora` a um `script/gerente-telefonista`. Ele não escreve pedido, não aceita, não devolve, não arquiva e não convoca: só leva e traz.
- **Quando o usuário entra,** pela tela ou pelo `?assumir=1`, assume o gerente como hoje. As mãos levantadas aparecem na fila do painel, e quem responde é ele.
- **A convocação** passa a acabar quando quem a abriu sai, e não quando o avatar do gerente sai da sala: o humano, se ele abriu pela tela; o telefone, pelo `/fechar`. As outras saídas continuam as da ADR-0086: a dispensa, o teto de 6 horas, o fim da janela das 23:00 e o expediente que começa.
- **No (c),** o elenco do gerente passa a aceitar `llm` só fora da cadeira do jogador, e a mente dele não tem as ações de decidir: aceitar, devolver, arquivar e mesclar continuam do humano.

**E o usuário, o que pode fazer pelo telefone:**
- **responder a uma mão levantada,** por um botão ou citando a pergunta;
- **pedir o estado,** com o `/estado`: quem está, os pedidos, as mãos e o gasto do dia, montado pela linha, sem modelo;
- **parar e religar,** com o `/parar` (as mentes de todos os devs desligam, e a rotina conduz, como no teto de gasto) e o `/religar`;
- **silenciar,** com o `/quieto <horas>`: só os alarmes passam;
- **abrir e fechar o escritório,** com o `/abrir` e o `/fechar` (o quadro abaixo);
- **mandar um recado** sem pergunta ligada: no (b), ele fica na fila do painel e na conversa, como "Camps (telefone)", e nenhuma mente acorda com ele. No (c), o gerente o lê como dado.
- **Escrever um pedido pelo telefone** fica para depois do (c): é trabalho e gasto criados de longe, e pede a regra própria.

**Abrir o escritório pelo telefone** (a pergunta do usuário na aprovação, 2/dez). Fora do expediente, o usuário chama o gerente pelo Telegram, e com ele vêm os devs. Quase tudo já existe:
- **o `/abrir`** (ou `/abrir tiago,livia`) põe o gerente-telefonista na sala, sentado à mesa dele. A central propõe a entrada como um comando do gerente, e o kernel a valida como valida a do humano;
- **os devs vêm pela convocação da ADR-0086:** o cenário já faz o dev vir sozinho quando o gerente entra, depois do deslocamento de 2 minutos. Com nomes, só esses são chamados;
- **eles trabalham no que está no quadro.** O `/abrir` não cria pedido nem trabalho novo; um quadro vazio é uma visita curta;
- **o `/fechar`** tira o gerente, e a convocação acaba. As saídas da ADR-0086 continuam valendo: o teto de 6 horas, o fim da janela das 23:00 e o expediente, que assume quem está;
- **as travas:**
  - uma abertura de cada vez: com o escritório aberto, um segundo `/abrir` responde "já está aberto";
  - no máximo duas aberturas por dia;
  - só na janela da convocação, das 08:00 às 23:00;
  - os tetos de gasto valem como sempre, e a resposta ao `/abrir` diz quanto do teto do dia sobra;
- **no expediente,** o `/abrir` só responde quem está: os devs já estão lá, e o gerente-telefonista também.
- **O escritório desligado não ouve o telefone.** A central roda dentro dele, e com o Mac, o supervisor ou a pilha fora do ar, o `/abrir` fica sem resposta. Subir o escritório de longe pede alguém de fora que o vigie, e isso fica no `futuro.md` (o escritório caiu sozinho em 2/dez, junto com a aba do terminal do supervisor).

## 2. A mão levantada

- **Uma ação nova do gênero, `raise_hand`,** de qualquer dev:
  - com a pergunta (até 1.000 caracteres, como a devolução), o pedido e até quatro opções curtas, que viram os botões;
  - o kernel valida e publica o fato `office.hand.raised.v1`;
  - **uma mão aberta por dev:** com uma levantada, a segunda é recusada.
- **A mente ganha a ferramenta `levantar_mao`.** O dev usa quando precisa de uma decisão que não é dele: um caminho com custo, uma dúvida do pedido, uma permissão.
- **Enquanto espera,** o dev fica no pedido, sem trabalhar nele, e pode pegar outro do quadro. A mente não acorda para olhar a mão.
- **A resposta vem pelo fato `office.hand.answered.v1`,** com o texto ou a opção e quem respondeu (o gerente na tela, ou o usuário pelo telefone). A mente do dev acorda com ela, e só com ela.
- **Sem resposta:**
  - em 4 horas de expediente, a mão vence (`office.hand.expired.v1`), e o dev segue pelo que escreveu antes, ao levantar a mão, como "se ninguém responder";
  - quem não tem um "se ninguém responder" larga o pedido, como no teto de um pedido;
  - **a mão vencida nunca vira uma pergunta nova sozinha.**
- **A tela:**
  - uma mãozinha sobre a cabeça do dev;
  - a fila no painel, com a pergunta e os botões, para o gerente da tela responder;
  - uma linha na conversa.
- **A mão é do mundo, e o telefone é só um jeito de responder.** Ela serve com o usuário na sala, sem telefone nenhum, e serve depois aos agentes da arena e ao modo de assistir (o `futuro.md`).

## 3. A linha

- **A porta `PhonePort`** (em `libs/ports`): mandar uma mensagem, com os botões, e receber o que chega. O adaptador do Telegram fica em `libs/adapters`, com um Telegram falso para os testes. O CI nunca chama o Telegram.
- **Um serviço novo, a central** (`services/phone`):
  - ouve os fatos das mãos e dos alarmes e manda pela porta;
  - recebe pelo `getUpdates` e propõe ao kernel a resposta (`campsverso.cmd.office.answer_hand.v1`);
  - roda sob o supervisor, como o publicador, com o usuário do NATS só com o que precisa;
  - não lê o estado do mundo, só fatos (princípio 1).
- **O que a central manda passa pelo robô `telefone` de novo,** a versão do `main`, como a revisão da oficina confere o patch de novo. O veredito que vem do computador do dev não vale, porque o espaço do dev não é de confiança.
- **A mensagem:**
  - o dev e o pedido, a pergunta e os botões;
  - o link do PR, quando houver;
  - nunca código nem a saída de um comando.
- **O pareamento:**
  - o token do bot fica no `.env` (`TELEGRAM_BOT_TOKEN`);
  - a tela do escritório mostra um código de uma vez ("Ligar o telefone"), e o usuário o manda ao bot (`/start <código>`);
  - a central guarda o `chat_id` em `data/`, fora do git. **Dali em diante, só ele é ouvido,** e o resto é registrado e ignorado;
  - no BotFather, o bot não entra em grupos.
- **O que a central guarda,** em SQLite: o último `update_id` lido (para não ler duas vezes), cada mensagem mandada com o id do Telegram e a mão de cada uma. Ao subir, ela retoma do `update_id` guardado.
- **Horário:**
  - as mãos chegam ao telefone das 08:00 às 22:00 de São Paulo;
  - fora disso, ficam na fila e saem às 08:00;
  - os alarmes passam sempre.

## 4. Sem laço

O laço de 24/nov teve três ingredientes:
- **toda fala acordava alguém,** e ninguém tinha a vez de encerrar;
- **nada contava as voltas** fora do dinheiro;
- **a trava que funcionou estava longe,** no teto total.

As travas do telefone atacam os três, em camadas. Todas são código determinista, fora do modelo:

1. **Só uma pergunta acorda alguém, e cada pergunta tem uma resposta só.**
   - Uma resposta, um aviso ou um recado não acordam nenhuma mente.
   - A conversa pelo telefone é sempre "pergunta e resposta", e acaba. É a regra que o `futuro.md` pede para a conversa entre agentes, e o (c) a usa entre o dev e o gerente.
2. **Uma mão aberta por dev,** e a mão vencida não se levanta de novo sozinha.
3. **As cotas, na central e no kernel:**
   - cada dev, 3 mãos por hora e 8 por dia;
   - o escritório inteiro, 20 mensagens ao telefone por dia, sem contar os alarmes;
   - acima delas, o kernel recusa a mão (`quota`), e a mente lê o motivo: "anote no pedido e siga".
4. **O fusível da linha:**
   - mais de 6 mensagens em 10 minutos, de qualquer origem, abre o fusível;
   - a central para de mandar, manda **um** alarme ("fusível aberto: N mensagens em 10 min") e só volta com o `/religar`;
   - o mesmo vale para o que chega: mais de 30 mensagens do usuário em 10 minutos, que seria um robô respondendo por ele.
5. **Quem fala com a linha:** só o `chat_id` pareado. Um bot não vê outro (a regra do Telegram), e no e-mail, depois, as respostas automáticas são ignoradas pelos cabeçalhos.
6. **Mandar no máximo uma vez:**
   - cada mensagem tem um id e um estado (na fila, mandada, falhou);
   - uma falha de rede não reenvia às cegas: a central espera e tenta, no máximo três vezes, e depois marca como falha;
   - o `update_id` é guardado antes de agir, para nada se repetir numa subida.
7. **O gasto:** cada resposta acorda uma mente, uma chamada paga. A resposta conta no fusível de respostas do dev (20 por hora do mundo), e a guarda de gasto vale como sempre.
8. **O botão de parar no bolso:** o `/parar` desliga as mentes de todos, de onde o usuário estiver. Em 24/nov, o usuário não estava na frente do Mac.

**Toda trava atingida fica registrada** (o pedido do usuário na aprovação, 2/dez). Em 24/nov, o laço só apareceu na conta. Agora cada trava que dispara deixa um rastro que dá um relatório:
- **um fato por disparo,** `campsverso.office.limit.reached.v1`, de visibilidade `observer`: qual trava, o limite, o valor que a atingiu, quem (o dev, a linha ou o escritório), a hora e o que aconteceu depois (recusou, abriu o fusível, desligou a mente);
- **as travas que ele cobre:**
  - a mão recusada pela cota do dev, por hora ou por dia;
  - a cota de mensagens do escritório;
  - o fusível da linha, o de saída e o de entrada, quando abre e quando o `/religar` o fecha;
  - a mensagem que falhou depois das três tentativas;
  - a mensagem barrada pelo robô `telefone` (o tamanho, um segredo, uma palavra proibida), sem o texto barrado;
  - o `chat_id` de fora ignorado, sem o texto dele;
  - as travas do `/abrir`;
  - o `/parar` e o `/quieto`, que não são travas, mas o relatório precisa mostrar quando o usuário puxou o freio;
- **e as duas que já existem:**
  - o fusível de respostas do dev (20 por hora do mundo, de 28/nov) hoje só escreve no log (`mind.reply_fuse`), e passa a publicar o mesmo fato;
  - os tetos de gasto já têm o fato da guarda, e o relatório os lê também;
- **o relatório, `make travas`:** lê o arquivo do mundo e escreve uma tabela por dia, com cada trava, quantas vezes disparou, a primeira e a última hora, quem e o que aconteceu. Ele pode cobrir um período (`DE=` e `ATE=`) e não chama modelo nenhum;
- **no dia a dia:** o `/estado` diz as travas do dia, e o resumo das 18:00 (o robô `resumo`, a criação do marco) traz a linha "travas atingidas hoje";
- **no fechamento do marco,** a tabela do teste do laço e a do dia do escritório vivo vão para o relatório do M29, em `docs/arena/`.

**O teste do laço,** o teste e2e do marco:
- três devs e o gerente no modo máximo;
- um usuário falso que responde na hora a tudo e ainda manda um recado a cada resposta;
- confere que as mensagens ficam abaixo das cotas, que nenhuma mente acorda com um recado, que o fusível abre uma vez e manda um alarme só, e que o `/religar` volta tudo.

**No (c),** o mesmo teste com o gerente de mente, contra um dev falso que pergunta de novo a cada resposta.

## 5. Os alarmes

A linha também leva o que o sistema precisa contar, sem modelo nenhum:
- **o teto de gasto,** do dia, de um pedido ou o total;
- **o fusível aberto,** o da linha ou o das respostas de um dev;
- **a troca recusada pelo supervisor,** e a volta à versão anterior;
- **a queda** de um processo que o supervisor não levantou.

É uma parte das travas de gasto do `futuro.md`, a parte que avisa. As travas por hora, semana e mês e o desligamento geral continuam num plano próprio.

## 6. Contratos

- **Os fatos novos do gênero:**
  - `campsverso.office.hand.raised.v1`, `campsverso.office.hand.answered.v1` e `campsverso.office.hand.expired.v1`, de visibilidade `observer`;
  - `campsverso.office.phone.sent.v1` e `campsverso.office.phone.received.v1`: a mensagem mandada ou recebida, sem o texto do usuário quando ele não responde a uma mão;
  - `campsverso.office.phone.fuse.v1`: o fusível abriu ou fechou;
  - `campsverso.office.limit.reached.v1`: uma trava disparou (§4), para o relatório.
- **Os comandos:**
  - `campsverso.cmd.office.raise_hand.v1`, do dev;
  - `campsverso.cmd.office.answer_hand.v1`, do gerente ou da central;
  - `campsverso.cmd.office.phone.v1`, os comandos do telefone: `parar`, `religar`, `quieto`, `abrir` e `fechar`.
- **Os alarmes** vêm dos fatos que já existem: o da guarda, o do fusível e o do supervisor.
- **Os nomes ficam para a implementação,** com o `CHANGELOG`.

## 7. A criação do M29

Cada marco termina com uma criação que o seguinte usa. Para o M30, o fechamento:
- **o robô `resumo`:** lê os fatos de um dia do escritório (os pedidos, os PRs, as mãos, o gasto, os alarmes) e escreve um resumo curto, que a central manda às 18:00;
- **é determinista,** sem modelo, e o M30 o usa nos números do diário e das notas da versão;
- **o pedido sai como um "Para todos",** como no M27 e no M28.

## 8. Ordem do trabalho

0. **Fechar o M28:** o mundo 04 (subiu em 2/dez, à noite), o dia do escritório vivo e a criação do robô `telefone`.
1. **A mão levantada,** sem telefone: a ação, os fatos, a ferramenta da mente, a fila do painel e a mãozinha na tela. Já serve com o usuário na sala.
2. **A porta, o adaptador do Telegram e o falso,** com o pareamento, as cotas, o fusível, o horário e o `update_id`.
3. **A central** sob o supervisor, com o robô `telefone` antes de mandar.
4. **O gerente-telefonista** e a convocação que acaba com quem a abriu.
5. **Os comandos do telefone** (`/estado`, `/parar`, `/religar`, `/quieto`, `/abrir`, `/fechar`) e os alarmes.
6. **O registro das travas** (o fato, o fusível do dev publicando-o e o `make travas`), **o teste do laço** e o soak do escritório com a linha falsa.
7. **O usuário cria o bot** e pareia, e uma conversa de verdade pelo Telegram, com um dev do demo.
8. **O (c), o gerente de mente,** se a decisão for sim, e o teste do laço com ele. *O código e o laço, de graça, em 6/dez (o adendo da tarde da ADR-0098); a fita em 6/dez (1 chamada, uns US$ 0,006: a mente respondeu pelo pedido) e a prova das três mãos (3 chamadas, US$ 0,0072: respondeu, ligou, ligou). Feito, e no escritório vivo desde 6/dez às 10:59, no `2dc792e`, com as quatro mentes e a central do telefone.*
9. **O escritório vivo com o telefone por um dia,** a criação e o fechamento.

## 9. Testes do marco

- **Unidade:**
  - a mão no kernel: uma por dev, a cota, a validação das opções e o vencimento;
  - o adaptador do Telegram contra o falso: o `getUpdates`, os botões, a resposta citando, o `chat_id` de fora ignorado e o `update_id` que não volta;
  - o fusível e o horário da central;
  - a mensagem que sai sem código e sem segredo.
- **E2E:**
  - a pergunta que vai e a resposta que volta, com o `InMemoryBus` e com o NATS;
  - **o teste do laço;**
  - o `/parar` e o `/religar`;
  - o `/abrir` fora do expediente, com os devs que chegam pela convocação, o segundo `/abrir` recusado e o `/fechar`;
  - a central que cai e volta sem mandar duas vezes nem ler duas vezes;
  - **cada trava do §4 publica o fato dela,** e o `make travas` monta a tabela do teste do laço.
- **A tela no navegador:** a mãozinha, a fila no painel e a resposta pela tela.
- **O CI nunca chama o Telegram,** como nunca chama a API.

## 10. Custo

- **O Telegram é grátis.**
- **Cada resposta acorda uma mente:** centavos por pergunta. O fusível e as cotas limitam a conta.
- **As provas pagas** (a mente usando a mão, e o (c), se for sim): uns US$ 5.
- **O dia do escritório vivo:** os tetos do mundo 04.
- **O M29 todo:** uns US$ 10 a 20, dentro dos US$ 10 a 30 que o plano macro deu ao M28 e ao M29.

## 11. Riscos

- **A privacidade.** O Telegram guarda a conversa na nuvem dele. *A resposta:* a mensagem leva só a pergunta e o link, conferida pelo robô.
- **A resposta que se perde com o escritório desligado mais de 24 horas.** *A resposta:* a mão vence, e o dev segue pelo "se ninguém responder"; a tela avisa que a linha esteve fora.
- **Um recado do usuário lido como ordem.** *A resposta:* no (b), nenhuma mente o lê. No (c), o gerente o lê como dado, sem as ações de decidir.
- **O token do bot vazar.** *A resposta:* quem tem o token manda como o bot, mas a linha só ouve o `chat_id` pareado. O token troca no BotFather, e o pareamento se refaz.
- **O dev que pergunta demais, ou de menos.** *A resposta:* as cotas cortam o demais, e o relatório do dia conta as mãos. O cartão do dev diz quando levantar a mão.
- **A conta do Telegram do usuário invadida** vira um controle remoto do escritório. *A resposta:* pelo telefone só se responde, se pede o estado e se para. Mesclar, aceitar e as chaves nunca passam por ele.
- **O robô `telefone`, a criação do M28, pode não sair.** *A resposta:* a régua das criações: nós o fazemos, e a tentativa do dev fica registrada.

## 12. Decisões (aprovadas em 2/dez, com os ajustes do usuário)

1. **O canal: o Telegram,** atrás da `PhonePort`, com um adaptador nosso sobre o cliente HTTP do projeto, sem biblioteca nova. *Aprovada.*
2. **O roteiro dos canais:**
   - o e-mail em seguida, para o resumo do dia e os textos longos;
   - o WhatsApp pela Cloud API, com o escritório na nuvem e depois de ler a política da Meta na fonte;
   - nunca as bibliotecas não oficiais do WhatsApp.

   *Aprovada, sem o Signal, o Slack e o Matrix, que o usuário tirou do roteiro.*
3. **Quem telefona: só o gerente** (b). O dev levanta a mão no mundo, e o gerente leva ao telefone quando o usuário não está. A linha não sabe quem é o gerente: quem telefona é uma lista nos dados do mundo. *Aprovada; qualquer avatar ou robô do mundo usar a linha fica no `futuro.md`.*
4. **O gerente fica no escritório sem o humano,** enquanto houver um dev, como telefonista por script, e a convocação acaba quando quem a abriu sai (o humano, ou o telefone pelo `/fechar`). *Aprovada.*
5. **O gerente de mente (c) no M29,** depois do teste do laço com o (b), e só com as ações de levar, trazer e responder o que o pedido já diz. *Aprovada, como a segunda parte do marco; se o (b) atrasar, o (c) vai para a v0.5.*
6. **A mão levantada:** uma por dev; até quatro opções; vence em 4 horas de expediente, com o "se ninguém responder" escrito pelo dev ao levantá-la; e nunca se levanta de novo sozinha. *Aprovada.*
7. **As travas:**
   - só a pergunta acorda;
   - as cotas: 3 mãos por hora e 8 por dia de cada dev, e 20 mensagens por dia do escritório;
   - o fusível da linha: 6 em 10 minutos, com um alarme só;
   - mandar no máximo uma vez;
   - só o `chat_id` pareado;
   - **toda trava atingida vira um fato** (`office.limit.reached.v1`), o fusível de respostas do dev inclusive, e o `make travas` monta o relatório por dia, a partir do arquivo.

   *Aprovada, com os números revistos depois do primeiro dia e o registro pedido pelo usuário.*
8. **O que o usuário faz pelo telefone:** responder, `/estado`, `/parar`, `/religar`, `/quieto`, `/abrir`, `/fechar` e recados que nenhuma mente lê. Escrever pedidos pelo telefone fica para depois. *Aprovada.*
9. **O horário:** das 08:00 às 22:00, e os alarmes sempre. *Aprovada.*
10. **Os alarmes pela linha:** o teto de gasto, os fusíveis, a troca recusada e a queda. *Aprovada.*
11. **A criação do M29: o robô `resumo`,** com o resumo do dia às 18:00, usado no M30. *Aprovada.*
12. **Abrir o escritório pelo telefone** (nova, da aprovação): o `/abrir` põe o gerente-telefonista na sala fora do expediente, e os devs vêm pela convocação da ADR-0086; o `/fechar` acaba com ela. Uma abertura de cada vez, duas por dia, só na janela das 08:00 às 23:00 e com os tetos de gasto de sempre. Subir de longe o escritório desligado fica no `futuro.md`. *Aprovada.*

## 13. Depois do passo 7 (5/dez, aprovado no mesmo dia)

A conversa de verdade do passo 7 passou em 5/dez: o Kenji do demo levantou a mão, o telefonista ligou 25 segundos depois, e a resposta pelo botão voltou à sala. O usuário achou três coisas que faltam na conversa, e elas entram antes do passo 8, como o passo 7b.

### O passo 7b: a conversa que fica

- **No Telegram, a pergunta respondida mostra a resposta.** Hoje a central só tira os botões, e a mensagem fica sem dizer o que foi escolhido. Agora a central reescreve a mensagem, sem os botões, com o fim dela:
  - "Respondida: Amanhã." quando a resposta veio do telefone;
  - "Respondida na tela: …" quando veio do gerente na sala;
  - "Venceu sem resposta: Kenji segue o plano." ou "Venceu sem resposta: Kenji larga o pedido." (o plano, com o "Se ninguém responder", já está na mensagem).

  É uma edição da mensagem (`editMessageText`), e não uma mensagem nova: não conta nas cotas. Na porta, o `clear_buttons` vira um `close`, com o texto novo.
- **Na conversa da tela, a pergunta e a resposta viram falas.** Hoje as duas são linhas do sistema, pequenas, e a pergunta aparece com destaque só na fila das mãos, de onde sai quando é respondida. Agora:
  - a pergunta fica como uma fala do dev, com a marca da mão;
  - a resposta fica como uma fala do gerente: "Camps (telefone): Amanhã", quando veio do telefone, como o recado; "Camps: Amanhã", quando veio da tela;
  - a mão vencida segue como uma linha do sistema.
- **A conversa sobrevive à página recarregada.** Hoje ela é montada da linha do tempo, que guarda os últimos 500 fatos no gateway e 1.000 na tela, de todos os tipos. A pergunta some quando chegam fatos novos ou quando a página recarrega. Agora:
  - o gateway guarda à parte os 200 últimos fatos da conversa (as falas, os recados, as mãos, o quadro, a convocação, a luz e a visita) e os manda junto, na chegada;
  - a tela os guarda à parte da linha do tempo.

  O contrato não muda: a chegada já leva até 5.000 fatos, e estes entram na mesma lista, em ordem.

Sem custo de API. Testes: a central com o Telegram falso, a conversa em funções puras e a tela no navegador.

### O passo 8 em detalhe: o gerente de mente

A decisão 5 aprovou o gerente de mente depois do teste do laço com o script, que passou no passo 6. O desenho:

- **Ele acorda só com uma mão levantada.** É a mente com rotina da ADR-0080: a rotina é o telefonista de hoje (sentar à mesa de reunião e esperar), e o modelo só é chamado quando há uma mão aberta que ninguém levou.
- **Ele tem duas ferramentas:**
  - `responder_mao`: responde sozinho, só quando o pedido ou o quadro já dizem a resposta. A resposta cita onde está ("o pedido 3 pede um por dia");
  - `ligar`: leva a mão ao telefone. A central manda a pergunta do dev tirada do fato, e nunca um texto do gerente: o modelo no meio não distorce a pergunta.
- **Ele não tem as ações de decidir:** aceitar, devolver, arquivar, mesclar, escrever pedido e convocar continuam do humano. Também não fala livre na sala, e por isso não há conversa entre agentes.
- **O elenco** do gerente passa a aceitar `llm`, só fora da cadeira do jogador: quando o humano entra, assume como hoje, e a mente para.
- **O gasto:** as chamadas dele contam na guarda do mundo. No teto, a mente desliga, e o telefonista por script volta: toda mão vai ao telefone.
- **Os testes:**
  - o teste do laço com o gerente de mente, por um modelo falso que responde toda mão sozinho, contra o dev que pergunta de novo a cada resposta: as cotas das mãos o param. Grátis, no CI;
  - a fita de uma cena curta do gerente, para o CI. Paga, centavos;
  - a prova paga, com três mãos: uma que o pedido responde, uma que só o usuário responde e uma ambígua. Espera-se: responder, ligar e ligar.

**As decisões, aprovadas em 5/dez como recomendadas (o adendo de 6/dez da ADR-0098):**
1. **O modelo do gerente.** Com uns 6 mil tokens de entrada e 300 de saída por mão, pela tabela de hoje (a mesma da OpenRouter em 5/dez):
   - o Haiku 5.5 (US$ 0,10 e 0,50 por milhão): uns US$ 0,001 por mão;
   - o Sonnet 5.5 (US$ 2 e 10): uns US$ 0,015;
   - o Opus 5.5 (US$ 4 e 20), o do Tiago: uns US$ 0,03.

   *Recomendação: o Sonnet 5.5, com esforço baixo.* O trabalho é saber quando não responder, e uma resposta errada dada em nome do usuário custa mais que a diferença de preço. Um dia com dez mãos fica abaixo de US$ 0,20. Os tokens são uma estimativa: a prova paga mede.
2. **Ele responde sozinho só com o que o pedido ou o quadro diz, citando onde, e ao ligar a pergunta vai como o dev a escreveu.** *Recomendação: sim.*
3. **Os recados do usuário ficam fora da mente no M29.** O plano dizia que, no (c), o gerente os lê como dado. Para isso, um fato de visibilidade `observer` teria de chegar a uma mente, contra o princípio 5. *Recomendação: o recado segue só para a tela, e "o gerente lê o recado" vai para o `futuro.md`.*
4. **Quando ele responde sozinho, o telefone não toca.** A resposta fica na conversa, marcada como da mente, e o `/estado` conta quantas ele respondeu no dia. *Recomendação: sim; o (c) existe para mandar menos mensagens.*
5. **A marca no fato:** um campo opcional novo no `office.hand.answered.v1`, o `controller` (o id, como `llm/gerente`), para a tela e o relatório separarem o gerente de mente do humano. *Recomendação: sim.*
6. **Onde ele liga:** só com `MENTE=…,gerente_escritorio`, no sandbox e no escritório vivo. Sem isso, o telefonista por script segue como hoje. *Recomendação: sim; no escritório vivo, só depois da prova paga.*
7. **As chamadas pagas,** cada uma com o ok do usuário: a fita (uns US$ 0,05) e a prova das três mãos (uns US$ 0,10 a 0,30 com o Sonnet). *Recomendação: nessa ordem, uma de cada vez.*

## 14. O passo 9 em detalhe (6/dez, aprovado no mesmo dia; o dia vivo antecipado para domingo)

O gerente de mente e a central estão no escritório vivo desde 6/dez às 10:59, e o usuário pareou o telefone com o @campsdevstudio_bot. Falta o dia, a criação e o fechamento.

### O dia

- **Segunda, 7/dez, no expediente** (o escritório só trabalha de segunda a sexta, das 09:00 às 18:00). O pedido da criação entra no quadro antes, e os três devs o pegam às 09:00.
- **O telefone fica ligado o dia inteiro**, das 08:00 às 22:00:
  - a mão que a mente do gerente não responde vai ao celular, e o usuário responde pelo Telegram, sem estar na sala;
  - o `/estado` mostra o dia, e os alarmes chegam sozinhos.
- **Eu acompanho:** o gasto, as travas (`make travas`), os erros dos processos e as mãos (quantas a mente respondeu e quantas ligou). Se algo quebrar, conserto, e uma troca de versão só sobe com o ok do usuário.
- **À noite,** o usuário escolhe um PR do robô, o mescla e arquiva os outros dois.

### O pedido da criação

O usuário o escreve como o Camps, "Para todos", tamanho M. O texto:

- **Título:** O robô resumo: o resumo do dia do escritório, para o telefone das 18:00
- **O que fazer:**

  > Um robô novo da bancada, tools/robos/resumo.py (python -m tools.robos.resumo <arquivo>), na lista robos: do escritorio.yaml. Ele lê o arquivo de um dia do escritório (um fato por linha, o envelope inteiro, em JSON; aceite também o .jsonl.gz) e escreve na saída um resumo em português, de até 1.000 caracteres, com:
  > - os pedidos: criados, pegos, entregues, com PR aberto, mesclados, devolvidos e arquivados, com o número e o dev;
  > - as mãos: levantadas, respondidas na sala (pela mente do gerente ou pelo Camps), respondidas pelo telefone e vencidas;
  > - o gasto do dia em US$: a soma do cost_usd das chamadas cobradas (llm.call.completed com charged), no total e por dev;
  > - as travas (office.limit.reached) e os tetos de gasto (ops.budget.exceeded), ou "nenhuma trava".
  >
  > Os tipos e os campos estão nos schemas de contracts/events, e os exemplos em contracts/examples/valid. Determinista: o mesmo arquivo dá o mesmo texto. Sem rede e sem modelo; uma linha que não é JSON ou um tipo desconhecido não derrubam o robô.
- **Aceite:**

  > - testes em tools/robos/tests/test_resumo.py, com um dia pequeno de fatos escrito no teste: cada parte do resumo, o dia sem fatos, uma linha quebrada, o .gz e o limite de 1.000 caracteres;
  > - o robô na lista robos:, chamado ao menos uma vez na oficina;
  > - o make check-rapido verde.

### Depois da mesclagem: o resumo no telefone

- **A central roda o robô às 18:00** dos dias de expediente, com o arquivo do dia, e manda o texto. Roda como o robô `telefone`: um processo com o Python da pasta da versão, sem os segredos do `.env`. O supervisor passa à central a pasta do arquivo.
- **O `/resumo`** pede o resumo de hoje até agora, a qualquer hora da janela, para testar sem esperar as 18:00.
- **As cotas:** o resumo conta como uma mensagem da linha.

### O fechamento

- o relatório do M29 em `docs/arena/m29-o-telefone.md`: as travas do teste do laço e as do dia vivo (`make travas`), as mãos do dia e o gasto;
- o diário de 5, 6 e 7/dez, com o índice;
- o "Como ficou" da ADR-0098 e este plano fechado;
- o `CLAUDE.md` com o M29 feito e o M30 próximo, e o `make sessoes MARCO=M29`;
- o print do marco em `docs/imagens/`;
- o push, com os checks completos e o ok do usuário.

### Custo

O "Para todos" do M28 custou uns US$ 2,02 com os três devs (US$ 0,80, 0,46 e 0,76). O do resumo deve ficar perto disso, e a mente do gerente, abaixo de US$ 0,20 no dia. O mundo 04 gastou US$ 2,36 do teto total de US$ 30.

### Decisões

1. **O dia vivo é segunda, 7/dez,** e o pedido entra hoje. A outra opção é convocar os devs hoje, domingo. *Recomendação: segunda; o expediente de verdade é o que o M29 quer provar.* **Mudou na aprovação:** o usuário preferiu fechar o M29 no domingo, com tempo livre. O pedido entrou às 16:19 (os pedidos 4, 5 e 6), e o `/abrir tiago, kenji, livia`, mandado da rua às 16:28, convocou os três pelo telefone: a visita fora do expediente que o passo 5 fez, com o usuário longe da sala.
2. **O pedido com o texto acima,** escrito pelo usuário como o Camps. *Recomendação: sim.*
3. **O resumo às 18:00 só nos dias de expediente, e o `/resumo` a qualquer hora.** *Recomendação: sim; no fim de semana, o `/resumo` basta.*
4. **A integração na noite da mesclagem,** e o primeiro resumo de verdade às 18:00 do dia seguinte (o `/resumo` antes). *Recomendação: sim.*

## 15. Como ficou (6/dez, o fechamento)

**O M29 está feito.** O "pronto quando" do começo, conferido no dia vivo de domingo (o relatório em `docs/arena/m29-o-telefone.md`):
- **as três mãos foram e voltaram pelo telefone:** no "Para todos" do robô `resumo`, o Kenji, a Lívia e o Tiago perguntaram, a mente do gerente levou cada pergunta ao celular em menos de 30 s, e o usuário respondeu da rua, por um botão. Os três seguiram e entregaram;
- **o teste do laço passa,** com e sem a mente do gerente: a cota da hora recusa a quarta mão de cada dev, e o fusível abre uma vez, com um alarme só;
- **o `/abrir` e o `/fechar` vieram da rua,** às 16:28 e às 17:09. O `/parar` e o `/religar`, nos testes;
- **o `make travas`:** o dia vivo não disparou nenhuma trava; a linha mandou 7 mensagens e recebeu 5;
- **o alarme chegou ao celular,** o da troca recusada, sem querer (abaixo).

**A criação:** o usuário mesclou o PR #13, da Lívia, às 16:59, e arquivou os pedidos 4 e 6; o publicador fechou o #11 e o #12. Na mesma noite, o robô entrou na central, como pedia a §14: o resumo às 18:00 dos dias de expediente e o `/resumo` a qualquer hora.

**O que deu errado no dia vivo,** com o conserto ou o lugar no `futuro.md`:
- o Colima desligado travou as primeiras sessões: no `futuro.md`, a conferência das dependências ao subir o escritório;
- os devs ficaram parados do lado de fora, à espera da primeira foto da percepção: no `futuro.md`, a foto na chegada;
- a fumaça do supervisor subia sem a mente do gerente e recusou a mesclagem por "determinismo quebrado": consertada no fechamento;
- o revisor não lê as respostas das mãos: fica para o M30;
- a tela, nos prints do usuário: o cartão da mão, a resposta sem destinatário, o CI no fim da ficha e a aba do arquivado. Consertada no fechamento.

**O custo:** o "Para todos" custou uns US$ 3,51, e a mente do gerente, US$ 0,03 no dia. O M29 todo gastou uns US$ 3,57 de API: o dia vivo e US$ 0,06 nas três fitas (a do escritório com a ferramenta da mão e as duas do gerente). Ficou bem abaixo dos US$ 10 a 20 da §10, porque as provas pagas se resumiram às fitas: o teste do laço e o soak rodam de graça.

## O que o usuário faz no Telegram

Os passos 1 a 4 já podem ser feitos (o usuário começou em 2/dez). O 5 espera a linha, o passo 2 da ordem do trabalho.


1. No Telegram, abrir o **@BotFather** e mandar `/newbot`.
2. Dar um nome ("Escritório Campsverso") e um usuário que termine em `bot`.
3. Copiar o token que ele devolve para o `.env` do checkout principal (`~/CampsVerso/.env`, de onde o supervisor sobe o escritório), como `TELEGRAM_BOT_TOKEN=...`. O token é uma senha: fica fora do git e fora das conversas, inclusive desta.
4. Ainda no BotFather, `/setjoingroups` → o bot → `Disable`, para ninguém o pôr num grupo.
5. Na tela do escritório, "Ligar o telefone" mostra um código. Mandar ao bot `/start <código>`.

## Fontes

Lidas em 29/nov/2026.
- **O Telegram:** a [Bot API](https://core.telegram.org/bots/api), o [FAQ dos bots](https://core.telegram.org/bots/faq) (um bot não vê outro, contra laços), os [recursos dos bots](https://core.telegram.org/bots/features) e o [registro de mudanças](https://core.telegram.org/bots/api-changelog). Sobre os limites, um guia de terceiros: [SleekFlow](https://sleekflow.io/blog/telegram-api).
- **O WhatsApp:**
  - da Meta: o [começo da Cloud API](https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started), os [números da empresa](https://developers.facebook.com/documentation/business-messaging/whatsapp/business-phone-numbers/phone-numbers/) e os [preços](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing);
  - os preços no Brasil, de terceiros: [ManyChat](https://help.manychat.com/hc/en-us/articles/14281380243740), [ChatMaxima](https://chatmaxima.com/whatsapp-api-pricing/brazil/) e [Zenvia](https://zenvia.movidesk.com/kb/en/article/600343/frequently-asked-questions-new-whatsapp-business-pricing-rules-2);
  - a regra da IA de 2026, de segunda mão: [respond.io](https://respond.io/blog/whatsapp-general-purpose-chatbots-ban), [Alibaba Cloud](https://www.alibabacloud.com/help/en/chatapp/use-cases/whatsapp-ai-policy-2026-guide) e [eesel](https://www.eesel.ai/blog/whatsapp-ai-chatbot);
  - as bibliotecas não oficiais: [um comparativo](https://whatsapp.checkleaked.cc/blog/best-open-source-whatsapp-libraries) e [o aviso do Baileys](https://dev.to/muhammad_yasin_2347c75f3c/phrolova-baileys-9fn).
- **O e-mail:** o Google sobre os [escopos restritos](https://support.google.com/cloud/answer/13464325) e a [verificação deles](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification); a senha de app em 2026, em guias de terceiros: [Nylas](https://cli.nylas.com/guides/gmail-app-password-setup) e [Mailbird](https://www.getmailbird.com/gmail-oauth-changes-app-password-phase-out/).
- **O Signal:** o [signal-cli](https://github.com/ahatius/signal-cli) e o [guia de canal do OpenClaw](https://docs.openclaw.ai/channels/signal).
- **O Discord:** [você talvez não precise de uma intenção privilegiada](https://docs.discord.com/developers/gateway/you-might-not-need-a-privileged-intent).
- **O Matrix:** o [matrix-nio](https://matrix-nio.readthedocs.io/) e a [criptografia de ponta a ponta](https://matrix.org/docs/matrix-concepts/end-to-end-encryption/).
- **O ntfy:** o [repositório](https://github.com/binwiederhier/ntfy) e a [configuração](https://docs.ntfy.sh/config/).
- **O SMS:** os [preços da Twilio no Brasil](https://www.twilio.com/en-us/sms/pricing/br) e as [regras do Brasil](https://www.twilio.com/en-us/guidelines/br/sms).
