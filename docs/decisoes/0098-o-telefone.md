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
