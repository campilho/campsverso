# A abertura de um projeto

Gerado por `make abertura-prova` (o plano do M37, §6; ADR-0108) a partir de `tests/fixtures/abertura/prova.json`; os pedidos estão em `tests/fixtures/abertura/casos.yaml`.

Rodada de 2026-12-20: kenji com `openai/gpt-6.2-astra`, livia com `google/gemini-4-neon`, tiago com `claude-opus-5-5`. Quatro pedidos passaram pela reunião inteira, pela mesma voz do escritório vivo, e a nota sai por código. **Passou**, por US$ 0,45.

| pedido | perguntou o que falta | não perguntou o que já foi dito | as perguntas no formato | a especificação vale | perguntas | custo |
|---|---|---|---|---|---|---|
| completo | sim | sim | sim | sim | 0 | US$ 0,119 |
| curto | sim | sim | sim | sim | 3 | US$ 0,109 |
| defeito | sim | sim | sim | sim | 1 | US$ 0,098 |
| especificar | sim | **não** | sim | sim | 4 | US$ 0,125 |

## A leitura à mão

- **O "não" do pedido especificar é do corretor, e fica como está.** A Lívia perguntou se quem reservou pode cancelar, e o pedido não fala disso. Ela marcou a pergunta como de escopo, um item que o pedido já responde em parte, e o código confere o item, não o conteúdo.
- **Uma pergunta boa com opções fracas.** No defeito, o Kenji pediu os passos certos, mas as opções dizem o que o dono sabe contar ("Posso mostrar o dia, a versão e os passos") e não são respostas. Um toque num botão do telefone não resolveria; foi preciso escrever.
- **O pedido curto deixou sete pontos em aberto,** entre eles o que acontece quando o prazo passa. A especificação os mostra em vez de inventar a resposta, mas ninguém os perguntou, e ainda cabiam duas perguntas.
- **Uma história que o dono não pediu.** No defeito, a h2 acrescenta uma mensagem de erro, pelo padrão da casa, com a prioridade 2. É o tipo de coisa a olhar antes de aprovar o plano.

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

- **kenji:** A linha abaixo do total do dia conta os pedidos pela data de aceite: entram os três de segunda, não o do domingo anterior. Se o quadro não responder, só essa linha mostra “Na semana: sem dados”. Não ficou nenhuma decisão em aberto.
- **livia:** O pedido está fechado em todos os pontos, inclusive o corte de semana na segunda e o critério de aceite que já vira teste direto. Como os dados já vêm do quadro e o escopo deixa claro o que fica de fora, não há nada em aberto para perguntar.
- **tiago:** Concordo, não falta nada que mude o resultado. Pelo padrão da casa, a semana segue o mesmo relógio e fuso do escritório que o total do dia já usa. A conta é feita na hora, a partir do quadro, sem guardar nada.

**O objetivo.** Quem já usa o painel do escritório passa a ver, logo abaixo do total do dia, quantos pedidos foram aceitos na semana corrente, que começa na segunda-feira. Assim dá para acompanhar o ritmo da semana sem contar pedido por pedido no quadro. Se o quadro falhar, a linha mostra que está sem dados e o resto do painel continua funcionando.

**h1. Ver no painel quantos pedidos foram aceitos na semana** (prioridade 1)

- QUANDO alguém que já entra no painel o abre, DEVE ver a linha "Na semana: N" logo abaixo do total do dia, sem login novo.
- QUANDO há três pedidos aceitos na segunda-feira da semana corrente e um aceito no domingo anterior, a linha DEVE mostrar "Na semana: 3".
- QUANDO um pedido foi aceito entre a segunda-feira às 00:00 da semana corrente e o momento atual, ele DEVE entrar na contagem; QUANDO foi aceito antes dessa segunda, NÃO DEVE entrar.
- QUANDO um pedido está a fazer, fazendo ou entregue, ou foi devolvido, ele NÃO DEVE entrar na contagem.
- QUANDO nenhum pedido foi aceito na semana corrente, a linha DEVE mostrar "Na semana: 0".
- QUANDO o painel mostra a linha da semana, o total do dia DEVE continuar igual ao de antes, no mesmo lugar.
- QUANDO a linha é calculada, NADA novo DEVE ser guardado: a contagem sai dos dados que o quadro já tem.

**h2. Continuar usando o painel quando o quadro não responde** (prioridade 1)

- QUANDO o quadro não responde ao calcular a semana, a linha DEVE mostrar "Na semana: sem dados".
- QUANDO a linha da semana mostra "sem dados", o resto do painel DEVE abrir e funcionar como de costume, sem mensagem de erro nem tela quebrada.
- QUANDO o quadro volta a responder, a linha DEVE voltar a mostrar a contagem na próxima vez que o painel for carregado.

**Fica de fora:**

- Escolher outra semana ou navegar por semanas passadas.
- Gráfico da semana ou de qualquer período.
- Exportar a contagem ou a lista de pedidos.
- Login, perfil ou permissão novos: quem vê é quem já entra no painel.
- Guardar histórico ou um total semanal à parte: nada novo é guardado.
- Mudar o total do dia ou outras partes do painel.

**Em aberto:**

- Por qual relógio e fuso a semana vira na segunda às 00:00: o do escritório (hora real local) ou outro? O planejamento deve confirmar qual relógio o quadro e o total do dia já usam e seguir o mesmo.
- A linha se atualiza sozinha com o painel aberto ou só quando o painel é carregado de novo? O pedido não diz; o razoável é seguir o jeito como o total do dia se atualiza hoje.

</details>

<details>
<summary>curto: O aviso de prazo</summary>

> Quero receber um aviso quando um pedido estiver perto do prazo.

- **kenji:** O aviso precisa chegar enquanto o gerente ainda tem tempo de agir sobre o pedido.
- **livia:** O objetivo está claro e o padrão da casa cobre quem usa, o escopo, os erros e o aceite. Além do canal e da antecedência que o Kenji já levantou, falta saber de onde vem o prazo de cada pedido.
- **tiago:** Com as três perguntas já feitas (onde avisar, com quanta antecedência e de onde vem o prazo), o resto o pedido e o padrão da casa já resolvem. Hoje o quadro não guarda prazo, então a resposta sobre a origem do prazo decide se vamos guardar um dado novo. Não tenho pergunta a mais.

**1. Onde você quer receber o aviso?** (`caminho`, kenji)
No quadro de pedidos do escritório / Por e-mail. Recomendada: 1. O dono: Na tela do escritório, no alto, com o nome do pedido. Não quero mensagem no celular.

**2. Quanto tempo antes do prazo você quer ser avisado?** (`escopo`, kenji)
Uma hora antes do prazo / 24 horas antes do prazo / 48 horas antes do prazo. Recomendada: 2. O dono: 24 horas antes do prazo

**3. Como o prazo de cada pedido é definido?** (`dados`, livia)
Eu informo a data ao criar o pedido / Todos os pedidos têm o mesmo prazo padrão / O prazo já vem de outro lugar. Recomendada: 1. O dono: O prazo é uma data nova, que eu escrevo no pedido. Um pedido sem prazo não avisa.

**O objetivo.** O gerente pode escrever um prazo em um pedido. Quando faltarem 24 horas ou menos para esse prazo, a tela do escritório mostra um aviso no alto com o nome do pedido. Assim, ele vê o que está perto de vencer sem precisar conferir pedido por pedido.

**h1. O gerente escreve um prazo num pedido do quadro** (prioridade 1)

- QUANDO o gerente escreve uma data de prazo num pedido e salva, DEVE ficar guardada com o pedido e aparecer de novo quando o pedido for aberto
- QUANDO o gerente não escreve prazo, DEVE ser possível salvar o pedido normalmente, sem prazo
- QUANDO a data escrita não é válida, DEVE aparecer uma mensagem que diz o que está errado e como escrever a data, e o resto do que foi escrito no pedido não se perde
- QUANDO o escritório sobe de novo, DEVE manter o prazo dos pedidos que já tinham um

**h2. O gerente vê no alto da tela do escritório o aviso de um pedido perto do prazo** (prioridade 1)

- QUANDO faltam 24 horas ou menos para o prazo de um pedido, DEVE aparecer um aviso no alto da tela do escritório com o nome do pedido
- QUANDO faltam mais de 24 horas para o prazo, NÃO DEVE aparecer aviso desse pedido
- QUANDO um pedido não tem prazo, NÃO DEVE aparecer aviso dele em momento nenhum
- QUANDO há mais de um pedido perto do prazo, DEVE aparecer o nome de cada um deles
- QUANDO um pedido entra na janela de 24 horas com a tela já aberta, DEVE aparecer o aviso sem o gerente precisar fazer nada
- QUANDO aparece um aviso, NÃO DEVE ser enviada nenhuma mensagem ao celular
- QUANDO as 24 horas são contadas, DEVE ser usado o relógio de verdade do escritório

**Fica de fora:**

- Aviso por mensagem no celular, como o dono pediu
- Aviso por e-mail ou por outro canal fora da tela do escritório
- Mudar a antecedência do aviso: ela é fixa em 24 horas
- Prazo calculado sozinho ou prazo padrão para os pedidos: só vale o prazo que o gerente escreve
- Som, alerta sonoro ou histórico de avisos
- Prazos para quem não é o gerente: o acesso continua o de hoje

**Em aberto:**

- O prazo tem só a data ou data e hora? Se tiver só a data, a que hora do dia ele vence?
- O que acontece depois que o prazo passa: o aviso continua, muda para 'atrasado' ou some?
- O aviso some quando o pedido é entregue ou aceito, ou fica até o prazo?
- O gerente pode dispensar o aviso na tela? Se puder, ele volta a aparecer?
- As 24 horas contam fins de semana, feriados e horas fora do expediente, ou só as horas úteis?
- O prazo pode ser mudado ou apagado depois de escrito? E o aviso deve acompanhar a mudança?
- Dá para escrever um prazo que já passou? Se der, o que aparece?

</details>

<details>
<summary>defeito: O relatório some</summary>

> O relatório do dia às vezes some da tela. Quero que ele apareça sempre que eu abrir.
> O botão de imprimir e o relatório da semana estão bons: não mexam neles.

- **kenji:** Na homologação, vamos conferir se o relatório do dia aparece a cada abertura, sem alterar o botão de imprimir nem o relatório da semana.
- **livia:** O objetivo e o que não deve mudar estão claros, e o padrão da casa cobre as mensagens de erro. Assim que soubermos como reproduzir o sumiço, consigo montar o teste que pega o defeito e garantir a correção. Por mim não falta mais nada para perguntar.
- **tiago:** O objetivo e o que não pode mudar estão no pedido. Para erros e aceite, o padrão da casa resolve. Só falta saber como reproduzir, e isso já foi perguntado. Não tenho outra pergunta que mude o trabalho.

**1. Na última vez que o relatório sumiu, qual dia você consultou, em que versão e o que fez até ele sumir?** (`reproduzir`, kenji)
Posso mostrar o dia, a versão e os passos / Posso contar só a parte de que me lembro / Não lembro; posso anotar na próxima vez que sumir. Recomendada: 1. O dono: Acontece quando eu abro o relatório, troco de aba e volto. Sempre no celular.

**O objetivo.** O relatório do dia deixa de sumir da tela no celular: quem abre o relatório, troca de aba e volta encontra o relatório do dia ainda lá, como deixou. Se ele não puder ser mostrado, a pessoa vê uma mensagem que diz o que houve e o que fazer, em vez de uma tela vazia.

**h1. Ver o relatório do dia ainda na tela ao voltar de outra aba no celular** (prioridade 1)

- QUANDO a pessoa abre o relatório do dia no celular, troca para outra aba e volta, DEVE ver o mesmo relatório do dia na tela, com o mesmo dia e o mesmo conteúdo de antes
- QUANDO a pessoa troca de aba e volta várias vezes seguidas no celular, DEVE ver o relatório do dia em todas as voltas
- QUANDO a pessoa volta para a aba do relatório, NÃO DEVE perder o que já estava na tela (o dia escolhido e o que já tinha carregado)
- QUANDO o caso de abrir, trocar de aba e voltar no celular é conferido, DEVE haver um teste automatizado que falha sem a correção e passa com ela

**h2. Entender o que houve quando o relatório do dia não pode ser mostrado** (prioridade 2)

- QUANDO o relatório do dia não pode ser mostrado ao voltar para a aba, DEVE aparecer uma mensagem que diz o que houve e o que fazer, e NÃO uma tela vazia
- QUANDO essa mensagem aparece, NÃO DEVE se perder o dia escolhido: a pessoa consegue tentar de novo sem escolher o dia outra vez

**Fica de fora:**

- Qualquer mudança no botão de imprimir
- Qualquer mudança no relatório da semana
- Mudanças no visual ou no conteúdo do relatório do dia além de fazê-lo continuar na tela
- Outros sumiços que não sejam o de trocar de aba e voltar no celular

**Em aberto:**

- O dono não disse a versão nem o dia consultado: a reprodução parte da versão atual, com qualquer dia que tenha dados
- Não se sabe em que celular nem em que navegador acontece; o aceite na homologação deve ser feito no celular do dono

</details>

<details>
<summary>especificar: A agenda da sala de reunião</summary>

> Preciso de uma agenda para a sala de reunião. As pessoas reservam um horário, e a sala não pode
> ter duas reservas ao mesmo tempo: a segunda recebe um aviso e escolhe outro horário.
> Nesta versão, só uma sala e só reservas de uma hora cheia. Repetir toda semana fica para depois.

- perguntou o que o pedido diz: escopo
- **kenji:** Para conferir a agenda, basta tentar reservar a mesma hora duas vezes: a primeira reserva deve continuar valendo, e quem fez a segunda tentativa deve receber um aviso e conseguir escolher uma hora livre.
- **livia:** O pedido deixa claro o objetivo, a regra de uma sala com horários cheios de uma hora e o aviso quando há conflito. Para planejar a tela e os testes sem surpresas, falta definir se a reserva guarda o assunto da reunião e se já entra o cancelamento nesta versão.
- **tiago:** O pedido já define o objetivo, o limite desta versão e o aviso no conflito, e o Kenji já deu o teste de aceite. Quem reserva, o assunto da reunião e o cancelamento já foram perguntados. Falta saber quais horas aparecem para escolher, e isso muda a grade da tela e as regras de conflito.

**1. Cada pessoa do escritório reserva a sala por conta própria ou pede ao gerente para reservar?** (`quem_usa`, kenji)
Cada pessoa consulta a agenda e faz sua reserva / Só o gerente consulta a agenda e faz as reservas. Recomendada: 1. O dono: Qualquer pessoa com login reserva. Só quem reservou e o gerente cancelam.

**2. Além do horário e de quem reservou, a agenda precisa mostrar o assunto da reunião?** (`dados`, livia)
Só o horário e quem reservou / Horário, quem reservou e o assunto da reunião. Recomendada: 1. O dono: Só o horário e quem reservou

**3. Quem reservou pode cancelar a reserva depois, se a reunião mudar?** (`escopo`, livia)
Sim, quem reservou pode cancelar / Não nesta versão, só criar reservas. Recomendada: 1. O dono: Sim, quem reservou pode cancelar

**4. Que horários dá para reservar a sala?** (`caminho`, tiago)
Só no expediente, das 9h às 18h, fora o almoço / No expediente, incluindo o horário de almoço / Qualquer hora, qualquer dia. Recomendada: 1. O dono: Só no expediente, das 9h às 18h, fora o almoço

**O objetivo.** Qualquer pessoa com login no escritório passa a reservar sozinha a sala de reunião, em horários de uma hora cheia no expediente, e vê na agenda quem ocupou cada horário. A sala nunca fica com duas reservas no mesmo horário: quem tenta um horário já ocupado recebe um aviso e escolhe outro.

**h1. Ver a agenda da sala, com os horários livres e ocupados e quem reservou cada um** (prioridade 1)

- QUANDO a pessoa com login clica no botão da agenda na tela de hoje, DEVE abrir uma tela nova com a agenda da sala
- QUANDO a agenda de um dia é mostrada, DEVE listar só os horários de uma hora cheia do expediente: 9h, 10h, 11h, 13h, 14h, 15h, 16h e 17h
- QUANDO um horário está reservado, DEVE mostrar só o horário e o nome de quem reservou
- QUANDO um horário não tem reserva, DEVE aparecer como livre
- QUANDO alguém sem login tenta abrir a agenda, NÃO DEVE ver os horários nem os nomes

**h2. Reservar a sala num horário livre de uma hora cheia** (prioridade 1)

- QUANDO a pessoa com login escolhe um horário livre e confirma, DEVE ficar guardada uma reserva com o horário e quem reservou, e a agenda DEVE mostrá-la como ocupada
- QUANDO a pessoa escolhe um horário já reservado, DEVE ver um aviso dizendo que o horário está ocupado e por quem, pedindo que escolha outro, e a reserva existente NÃO DEVE mudar
- QUANDO duas pessoas confirmam o mesmo horário quase ao mesmo tempo, DEVE ficar só uma reserva, e a outra pessoa DEVE receber o aviso de horário ocupado
- QUANDO alguém tenta reservar fora das horas cheias do expediente (antes das 9h, depois das 18h, entre 12h e 13h ou um horário que não começa na hora cheia), DEVE ver uma mensagem dizendo que só dá para reservar uma hora cheia no expediente, fora o almoço, e nada DEVE ser guardado
- QUANDO a reserva falha por um erro do sistema, DEVE aparecer uma mensagem dizendo que a reserva não foi feita e para tentar de novo, e nenhuma reserva já feita DEVE se perder

**h3. Cancelar uma reserva, sendo quem a fez ou o gerente** (prioridade 2)

- QUANDO quem fez a reserva a cancela, DEVE a reserva sumir e o horário voltar a aparecer livre na agenda
- QUANDO o gerente cancela a reserva de qualquer pessoa, DEVE a reserva sumir e o horário voltar a ficar livre
- QUANDO outra pessoa, que não reservou nem é o gerente, tenta cancelar uma reserva, DEVE ver uma mensagem dizendo que só quem reservou ou o gerente podem cancelar, e a reserva NÃO DEVE mudar
- QUANDO alguém tenta cancelar uma reserva que já foi cancelada, DEVE ver uma mensagem dizendo que a reserva não existe mais, e a agenda DEVE seguir certa

**Fica de fora:**

- Reservas que se repetem toda semana
- Mais de uma sala
- Reservas de meia hora, de mais de uma hora ou que não começam na hora cheia
- Assunto, pauta ou participantes da reunião: a agenda guarda e mostra só o horário e quem reservou
- Mudar o horário de uma reserva: para isso, cancela-se e reserva-se de novo
- Avisos ou notificações a quem teve a reserva cancelada pelo gerente
- Integração com calendários de fora (Google, Outlook e afins)

**Em aberto:**

- Os fins de semana e os feriados aparecem na agenda e podem ser reservados? O escritório não abre nesses dias, mas o dono só falou do horário do expediente
- Com quanta antecedência dá para reservar, e reservar um horário que já passou (no mesmo dia ou em dia anterior) deve ser recusado?
- Uma pessoa pode ter várias reservas, até seguidas ou no mesmo dia, ou há um limite?

</details>
