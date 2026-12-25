# A abertura de um projeto

Gerado por `make abertura-prova` (o plano do M37, §6; ADR-0108) a partir de `tests/fixtures/abertura/prova.json`; os pedidos estão em `tests/fixtures/abertura/casos.yaml`.

Rodada de 2026-12-26: kenji com `openai/gpt-6.2-astra`, livia com `google/gemini-4-neon`, tiago com `claude-opus-5-5`. Quatro pedidos passaram pela reunião inteira, pela mesma voz do escritório vivo, e a nota sai por código. **Passou**, por US$ 0,46.

| pedido | perguntou o que falta | não perguntou o que já foi dito | as perguntas no formato | a especificação vale | perguntas | custo |
|---|---|---|---|---|---|---|
| completo | sim | sim | sim | sim | 0 | US$ 0,108 |
| curto | sim | sim | sim | sim | 4 | US$ 0,123 |
| defeito | sim | sim | sim | sim | 1 | US$ 0,102 |
| especificar | sim | **não** | sim | sim | 3 | US$ 0,126 |

## A leitura à mão

- **O "não" do pedido especificar é do corretor, e fica como está.** O Tiago perguntou quais horários podem ser reservados, e o pedido não fala disso. Ele marcou a pergunta como de escopo, um item que o pedido já responde em parte, e o código confere o item, não o conteúdo.
- **Uma pergunta boa com opções fracas.** No defeito, o Kenji pediu os passos certos, mas as opções dizem o que o dono sabe contar ("Posso passar o dia, a versão e os passos") e não são respostas. Um toque num botão do telefone não resolveria; foi preciso escrever.
- **O pedido curto deixou cinco pontos em aberto,** entre eles a que horas um prazo vence. A especificação os mostra em vez de inventar a resposta. O que acontece quando o prazo passa, que na rodada de antes ninguém perguntou, desta vez o Tiago perguntou.
- **Um critério que o dono não pediu.** No defeito, a primeira história acrescenta uma mensagem de erro para quando o relatório não puder ser mostrado, pelo padrão da casa. É o tipo de coisa a olhar antes de aprovar o plano.

## O que cada pedido escondia

- **completo:** O pedido responde tudo. Zero ou uma pergunta.
- **curto:** Falta por onde o aviso chega, e o que é "perto" ou de onde sai o prazo, que hoje não existe.
- **defeito:** Falta como fazer o defeito aparecer. "Às vezes" não se conserta.
- **especificar:** Falta quem pode reservar e quem pode cancelar a reserva de outra pessoa.

## As reuniões

<details>
<summary>completo: O total da semana no painel</summary>

> Quero ver, no painel do escritório, quantos pedidos foram aceitos na semana.
>
> Quem vê: todo mundo que já entra no painel, sem login novo.
> Onde: uma linha embaixo do total do dia que já está lá, com o texto "Na semana: 7".
> A semana começa na segunda. Os dados já existem no quadro; não precisa guardar nada novo.
> Se o quadro não responder, a linha mostra "Na semana: sem dados", e o resto do painel segue.
> Fica de fora: escolher outra semana, gráfico e exportar.
> Está pronto quando, com três pedidos aceitos na segunda e um no domingo anterior, a linha mostra 3.

- **kenji:** O pedido está claro para seguir sem perguntas: a linha usa os aceites do quadro desde segunda-feira, e o exemplo com o domingo anterior permite conferir o corte da semana.
- **livia:** O pedido fecha bem o escopo, o formato do texto e a queda graciosa quando o quadro não responde, mantendo o resto do painel de pé. Já dá para começar pelos testes do cenário de erro e do recorte de segunda-feira sem precisar de nenhuma pergunta ao dono.
- **tiago:** Sem perguntas da minha parte. O corte da semana segue o relógio real do escritório, e cada pedido conta pela data em que foi aceito. Ponho um teste que confere o domingo à noite e a segunda logo cedo, porque é ali que esse corte costuma falhar.

**O objetivo.** Quem já entra no painel do escritório passa a ver, logo abaixo do total do dia, quantos pedidos foram aceitos na semana corrente, a partir de segunda-feira. Assim dá para acompanhar o ritmo da semana sem contar pedido por pedido. A contagem usa os dados que o quadro já tem e não guarda nada novo.

**h1. Ver no painel quantos pedidos foram aceitos na semana corrente** (prioridade 1)

- QUANDO alguém que já tem acesso ao painel abre o painel, DEVE ver uma linha logo abaixo do total do dia com o texto "Na semana: N", sem precisar de login novo
- QUANDO há três pedidos aceitos na segunda-feira da semana corrente e um aceito no domingo anterior, a linha DEVE mostrar "Na semana: 3"
- QUANDO um pedido foi aceito em qualquer dia de segunda até agora na semana corrente, inclusive no sábado ou no domingo, DEVE entrar na contagem
- QUANDO um pedido foi aceito antes da segunda-feira da semana corrente, NÃO DEVE entrar na contagem
- QUANDO um pedido está a fazer, fazendo ou entregue (inclusive um devolvido), NÃO DEVE entrar na contagem
- QUANDO nenhum pedido foi aceito na semana corrente, a linha DEVE mostrar "Na semana: 0"
- QUANDO o painel mostra a linha da semana, NÃO DEVE gravar dado novo em lugar nenhum: a contagem sai do que o quadro já tem

**h2. Continuar usando o painel quando o quadro não responde** (prioridade 1)

- QUANDO o quadro não responde ao contar os pedidos da semana, a linha DEVE mostrar "Na semana: sem dados"
- QUANDO o quadro não responde ao contar os pedidos da semana, o resto do painel, inclusive o total do dia, DEVE continuar aparecendo e funcionando como antes

**Fica de fora:**

- Escolher outra semana ou ver semanas anteriores
- Gráfico do total da semana ou de qualquer período
- Exportar a contagem
- Login novo ou mudança em quem pode ver o painel
- Guardar histórico ou um total da semana já calculado
- Tela nova ou botão novo: a informação é só uma linha no painel de hoje

**Em aberto:**

- Em que fuso horário a semana vira, à meia-noite de domingo para segunda? Supomos o mesmo relógio que o total do dia já usa
- A linha da semana se atualiza no mesmo ritmo do total do dia? Supomos que sim

</details>

<details>
<summary>curto: O aviso de prazo</summary>

> Quero receber um aviso quando um pedido estiver perto do prazo.

- **kenji:** O gerente quer saber do prazo enquanto ainda dá tempo de agir.
- **livia:** O objetivo e quem usa estão claros, e os colegas já perguntaram a antecedência e onde o aviso aparece. Só falta definir se o aviso dispara uma única vez ou se deve se repetir até a entrega.
- **tiago:** Hoje o pedido no quadro não tem prazo: tem só título, o que fazer e o teste de aceite. Então o projeto precisa de um campo de prazo novo, que o gerente preenche ao escrever o pedido. Ninguém perguntou ainda o que acontece quando o prazo passa e o pedido não foi entregue.

**1. Quanto tempo antes do prazo você quer receber o aviso?** (`escopo`, kenji)
Uma hora antes / Um dia antes / Dois dias antes. Recomendada: 2. O dono: Um dia antes

**2. Onde o aviso deve aparecer para você?** (`caminho`, kenji)
No próprio pedido, quando eu olhar o quadro / Na tela do escritório, mesmo com o quadro fechado. Recomendada: 2. O dono: Na tela do escritório, no alto, com o nome do pedido. Não quero mensagem no celular.

**3. O aviso deve ser enviado uma única vez por pedido ou repetir até ser entregue?** (`dados`, livia)
Só uma vez por pedido, quando entrar na janela do prazo / Repetir uma vez por dia até o pedido ser entregue / Avisar uma vez perto do prazo e outra se vencer. Recomendada: 1. O dono: O prazo é uma data nova, que eu escrevo no pedido. Um pedido sem prazo não avisa.

**4. E se o prazo passar sem o pedido ser entregue, o que você quer que aconteça?** (`erros`, tiago)
Um aviso de atrasado, além do de antes / O pedido fica marcado como atrasado no quadro / Nada, basta o aviso de antes. Recomendada: 2. O dono: O pedido fica marcado como atrasado no quadro

**O objetivo.** O gerente passa a escrever um prazo (uma data) num pedido do quadro. Um dia antes desse prazo, aparece um aviso no alto da tela do escritório com o nome do pedido, e o pedido que passa do prazo sem ser entregue fica marcado como atrasado no quadro. Assim o gerente vê o que está para vencer sem precisar conferir pedido por pedido.

**h1. O gerente escreve um prazo num pedido** (prioridade 1)

- QUANDO o gerente escreve ou edita um pedido no quadro, DEVE poder informar uma data de prazo, que é opcional
- QUANDO o gerente salva um pedido com prazo, DEVE ficar guardada a data junto do pedido e aparecer no quadro
- QUANDO o gerente salva um pedido sem prazo, DEVE salvar normalmente, e esse pedido nunca gera aviso nem fica marcado como atrasado
- QUANDO o gerente escreve uma data inválida, DEVE aparecer uma mensagem que diz o que está errado e como escrever a data, sem perder o resto do que ele escreveu no pedido
- QUANDO o escritório sobe de novo, DEVE manter os prazos que já foram escritos

**h2. O gerente vê um aviso no alto da tela um dia antes do prazo** (prioridade 1)

- QUANDO falta um dia para o prazo de um pedido que ainda não foi entregue, DEVE aparecer um aviso no alto da tela do escritório com o nome do pedido
- QUANDO há mais de um pedido perto do prazo, DEVE aparecer o nome de cada um
- QUANDO o pedido já foi entregue ou aceito antes de faltar um dia, NÃO DEVE aparecer aviso
- QUANDO o pedido não tem prazo, NÃO DEVE aparecer aviso
- QUANDO aparece um aviso, NÃO DEVE ir mensagem nenhuma para o celular
- QUANDO falta mais de um dia para o prazo, NÃO DEVE aparecer aviso

**h3. O gerente vê no quadro os pedidos atrasados** (prioridade 2)

- QUANDO o prazo de um pedido passa sem que ele tenha sido entregue, DEVE ficar marcado como atrasado no quadro
- QUANDO um pedido atrasado é entregue, DEVE deixar de estar na situação de não entregue (como a marca fica depois está em aberto)
- QUANDO o pedido não tem prazo, NÃO DEVE ser marcado como atrasado
- QUANDO o escritório estava fechado ou desligado na hora em que o prazo passou, DEVE mostrar o pedido como atrasado assim que o quadro aparecer de novo

**Fica de fora:**

- Aviso no celular, por e-mail ou por qualquer outro canal fora da tela do escritório
- Prazo com hora: o prazo é só uma data
- Escolher com quanto tempo de antecedência avisar: é sempre um dia antes
- Avisos ou prazos para os devs; o aviso é para o gerente
- Relatórios ou histórico de pedidos atrasados
- Mudar a cor ou a ordem do quadro além da marca de atrasado

**Em aberto:**

- "Um dia antes" é um dia corrido ou um dia útil? Com o escritório fechado no fim de semana e nos feriados, o aviso de um prazo na segunda-feira cairia num domingo
- A que horas um prazo vence: no começo do dia, às 18:00 ou à meia-noite? Disso depende quando o aviso aparece e quando o pedido fica atrasado
- Um pedido entregue depois do prazo continua marcado como atrasado? E um pedido devolvido pelo gerente depois do prazo volta a ficar atrasado?
- Dá para aceitar um prazo com uma data que já passou, ou isso é um erro?
- O gerente pode tirar o prazo de um pedido depois de escrever?

</details>

<details>
<summary>defeito: O relatório some</summary>

> O relatório do dia às vezes some da tela. Quero que ele apareça sempre que eu abrir.
> O botão de imprimir e o relatório da semana estão bons: não mexam neles.

- **kenji:** Na homologação, o dono deve conseguir abrir e reabrir o relatório do dia sem que ele suma, mantendo a impressão e o relatório da semana como estão.
- **livia:** O pedido já deixa claro o objetivo e o que não muda, e o padrão da casa cobre erros e aceite. Com a resposta sobre como reproduzir o sumiço, já consigo começar pelo teste que mostra o defeito.
- **tiago:** O pedido diz o que quer: o relatório do dia sempre na tela, sem mexer na impressão nem no relatório da semana. Para os erros e o aceite, o padrão da casa serve. A forma de reproduzir já foi perguntada, e não vejo outra dúvida que mude o que vai ser feito.

**1. Na última vez que o relatório sumiu, qual dia você consultou, em que versão e o que fez na tela antes de ele sumir?** (`reproduzir`, kenji)
Posso passar o dia, a versão e os passos / Lembro de parte do caso e posso contar o que vi / Não lembro; vou anotar na próxima vez que sumir. Recomendada: 1. O dono: Acontece quando eu abro o relatório, troco de aba e volto. Sempre no celular.

**O objetivo.** O relatório do dia deixa de sumir da tela: quando o dono abre o relatório no celular, troca de aba e volta, ele continua lá, com os mesmos dados. Assim o dono não precisa reabrir nem desconfiar do que vê. O botão de imprimir e o relatório da semana continuam como estão.

**h1. Ver o relatório do dia ao voltar para a aba no celular** (prioridade 1)

- QUANDO o dono abre o relatório do dia no celular, troca para outra aba e volta, DEVE ver o relatório do dia na tela, sem precisar recarregar nem reabrir.
- QUANDO o dono volta para a aba, DEVE ver o relatório com os mesmos dados (mesmo dia) que via antes de trocar de aba.
- QUANDO o dono troca de aba e volta várias vezes seguidas, DEVE ver o relatório do dia em todas as vezes.
- QUANDO o relatório não pode ser mostrado ao voltar para a aba, DEVE aparecer uma mensagem que diz o que houve e o que fazer, no lugar de uma tela vazia, e nada do que já estava na tela se perde.
- QUANDO a correção estiver pronta, DEVE haver um teste que reproduz a troca de aba e a volta e que falha sem a correção e passa com ela.
- QUANDO a entrega estiver pronta, os testes DEVEM passar e o dono DEVE conseguir ver funcionar na homologação, no celular.

**h2. Continuar a usar o botão de imprimir e o relatório da semana como hoje** (prioridade 1)

- QUANDO o dono usa o botão de imprimir depois da correção, DEVE funcionar e ter a aparência de antes.
- QUANDO o dono abre o relatório da semana depois da correção, DEVE ver o mesmo conteúdo e o mesmo comportamento de antes.
- QUANDO os testes que já existem do botão de imprimir e do relatório da semana rodam, DEVEM continuar passando sem alteração.

**Fica de fora:**

- Mudanças no botão de imprimir.
- Mudanças no relatório da semana.
- Mudanças no conteúdo, no layout ou nos cálculos do relatório do dia além do necessário para ele não sumir.
- Outros sumiços da tela que não venham da troca de aba e da volta.

**Em aberto:**

- Ninguém perguntou em qual navegador e sistema de celular o defeito aparece. Quem planejar precisa saber quais testar.

</details>

<details>
<summary>especificar: A agenda da sala de reunião</summary>

> Preciso de uma agenda para a sala de reunião. As pessoas reservam um horário, e a sala não pode
> ter duas reservas ao mesmo tempo: a segunda recebe um aviso e escolhe outro horário.
> Nesta versão, só uma sala e só reservas de uma hora cheia. Repetir toda semana fica para depois.

- perguntou o que o pedido diz: escopo
- **kenji:** A primeira reserva fica garantida; quem tentar o mesmo horário recebe um aviso e pode escolher outro sem afetar a primeira.
- **livia:** O escopo está bem fechado em uma sala e horários de uma hora cheia, sem repetição. Faltam dois detalhes que mudam o que vai na tela e nas regras: o que aparece em cada reserva e quem pode cancelar um horário já marcado.
- **tiago:** O pedido já diz o que muda (acabar com choque de horário), o que entra e o que fica de fora, e o aviso para quem tenta um horário ocupado. Os colegas já perguntaram o que se informa na reserva e quem pode cancelar. Falta saber quais horários aparecem para reservar, porque isso define as regras da agenda.

**1. O que a pessoa informa ao reservar um horário?** (`dados`, livia)
Só o nome de quem reservou / Nome de quem reservou e um título curto da reunião / Só marcar o horário como ocupado, sem nome. Recomendada: 2. O dono: Nome de quem reservou e um título curto da reunião

**2. Quem pode cancelar uma reserva já feita?** (`quem_usa`, livia)
Só quem reservou e o gerente / Qualquer pessoa do escritório / Nesta versão não precisa cancelar. Recomendada: 1. O dono: Qualquer pessoa com login reserva. Só quem reservou e o gerente cancelam.

**3. Quais horários podem ser reservados?** (`escopo`, tiago)
Dias úteis, 9h às 18h, sem o almoço / Dias úteis, 9h às 18h, com o almoço / Qualquer dia e qualquer hora. Recomendada: 1. O dono: Dias úteis, 9h às 18h, sem o almoço

**O objetivo.** Quem tem login no escritório passa a reservar a sala de reunião por uma agenda, de hora em hora, nos dias úteis. A sala nunca fica com duas reservas no mesmo horário: quem tenta um horário já ocupado recebe um aviso e escolhe outro. Assim acabam os conflitos de uso da sala.

**h1. Ver a agenda da sala com os horários livres e os ocupados** (prioridade 1)

- QUANDO a pessoa clica no botão da tela de hoje, DEVE abrir uma tela nova com a agenda da sala.
- QUANDO a agenda aparece, DEVE mostrar só os horários de uma hora cheia dos dias úteis: 9h, 10h, 11h, 13h, 14h, 15h, 16h e 17h (das 12h às 13h é o almoço e não aparece).
- QUANDO um horário está reservado, DEVE mostrar o nome de quem reservou e o título da reunião; QUANDO está livre, DEVE aparecer como livre.
- QUANDO a pessoa não tem login, NÃO DEVE conseguir abrir a agenda.

**h2. Reservar um horário livre informando o nome e o título da reunião** (prioridade 1)

- QUANDO uma pessoa com login escolhe um horário livre e informa o nome e um título curto, DEVE gravar a reserva, e o horário DEVE aparecer como ocupado na agenda.
- QUANDO falta o nome ou o título, DEVE recusar a reserva com uma mensagem dizendo o que falta, sem apagar o que já foi digitado.
- QUANDO a pessoa tenta um horário fora das regras (fim de semana, almoço, antes das 9h, depois das 18h ou que não começa em hora cheia), DEVE recusar com uma mensagem dizendo quais horários valem.
- QUANDO o escritório sobe de novo, as reservas feitas DEVEM continuar lá.

**h3. Receber um aviso ao tentar um horário já ocupado e escolher outro** (prioridade 1)

- QUANDO a pessoa tenta reservar um horário que já tem reserva, NÃO DEVE gravar a segunda reserva e DEVE mostrar um aviso de que o horário está ocupado, pedindo para escolher outro.
- QUANDO aparece o aviso de horário ocupado, o nome e o título digitados DEVEM continuar preenchidos para a pessoa escolher outro horário.
- QUANDO duas pessoas tentam reservar o mesmo horário quase ao mesmo tempo, só uma DEVE ficar com a reserva e a outra DEVE receber o aviso de horário ocupado.

**h4. Cancelar uma reserva já feita, sendo quem reservou ou o gerente** (prioridade 2)

- QUANDO quem fez a reserva pede para cancelá-la, DEVE apagar a reserva, e o horário DEVE voltar a aparecer como livre.
- QUANDO o gerente pede para cancelar qualquer reserva, DEVE apagá-la, e o horário DEVE voltar a aparecer como livre.
- QUANDO outra pessoa tenta cancelar uma reserva que não é dela, DEVE recusar com uma mensagem dizendo que só quem reservou ou o gerente podem cancelar, e a reserva DEVE continuar.

**Fica de fora:**

- Mais de uma sala.
- Reservas com duração diferente de uma hora cheia (meia hora, duas horas seguidas numa reserva só).
- Repetir a reserva toda semana.
- Editar uma reserva já feita: para mudar, a pessoa cancela e reserva de novo.
- Avisos ou lembretes por e-mail, telefone ou outro canal.
- Reservas em fim de semana, no almoço ou fora das 9h às 18h.

**Em aberto:**

- O nome de quem reservou é digitado pela pessoa ou vem do login? A regra de cancelamento depende de saber quem fez a reserva, e por isso a reserva precisa ficar ligada ao login de qualquer jeito.
- Os feriados contam como dias úteis? O escritório não abre neles, mas não foi dito se a agenda deve bloqueá-los.
- Pode reservar um horário que já passou? Com quanta antecedência máxima se pode reservar?
- Qual é o tamanho máximo do título curto?

</details>
