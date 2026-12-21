# A abertura de um projeto

Gerado por `make abertura-prova` (o plano do M37, §6; ADR-0108) a partir de `tests/fixtures/abertura/prova.json`; os pedidos estão em `tests/fixtures/abertura/casos.yaml`.

Rodada de 2026-12-21: kenji com `openai/gpt-6.2-astra`, livia com `google/gemini-4-neon`, tiago com `claude-opus-5-5`. Quatro pedidos passaram pela reunião inteira, pela mesma voz do escritório vivo, e a nota sai por código. **Passou**, por US$ 0,46.

| pedido | perguntou o que falta | não perguntou o que já foi dito | as perguntas no formato | a especificação vale | perguntas | custo |
|---|---|---|---|---|---|---|
| completo | sim | sim | sim | sim | 0 | US$ 0,108 |
| curto | sim | sim | sim | sim | 3 | US$ 0,120 |
| defeito | sim | sim | sim | sim | 1 | US$ 0,096 |
| especificar | sim | **não** | sim | sim | 4 | US$ 0,133 |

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

- **kenji:** O exemplo de aceite deixa clara a virada da semana: contam os três pedidos aceitos na segunda, mas não o do domingo anterior. Não falta nenhuma decisão do dono.
- **livia:** O pedido já define tudo o que precisamos: o texto exato da linha, o comportamento quando o quadro não responder, o recorte do que fica de fora e que não há dados novos a guardar. Tudo está claro para começar pelos testes e desenhar a mudança, sem nenhuma pergunta pendente.
- **tiago:** Concordo que não há nada a perguntar. Vou acrescentar só um detalhe de construção: a semana vai de segunda às 00:00 até agora, no mesmo relógio do escritório que o total do dia já usa. Assim as duas linhas nunca vão discordar na virada da semana.

**O objetivo.** Quem abre o painel do escritório passa a ver, logo abaixo do total do dia, quantos pedidos foram aceitos na semana corrente, contada a partir de segunda-feira. Assim se acompanha o ritmo da semana sem contar à mão no quadro, e não se guarda nenhum dado novo.

**h1. Ver no painel o total de pedidos aceitos na semana** (prioridade 1)

- QUANDO alguém abre o painel com o acesso que já tem, DEVE ver uma linha logo abaixo do total do dia no formato "Na semana: N", sem precisar de login novo.
- QUANDO há três pedidos aceitos na segunda-feira da semana corrente e um aceito no domingo anterior, a linha DEVE mostrar "Na semana: 3".
- QUANDO um pedido foi aceito em qualquer dia de segunda até hoje na semana corrente, ele DEVE entrar na contagem; QUANDO foi aceito antes da segunda-feira da semana corrente, NÃO DEVE entrar.
- QUANDO nenhum pedido foi aceito na semana corrente, a linha DEVE mostrar "Na semana: 0".
- QUANDO um pedido está a fazer, fazendo ou entregue (inclusive um devolvido), ele NÃO DEVE entrar na contagem.
- QUANDO a contagem é feita, ela DEVE vir dos dados que o quadro já tem, sem guardar nada novo.

**h2. Continuar usando o painel quando o quadro não responde** (prioridade 1)

- QUANDO o quadro não responde, a linha DEVE mostrar "Na semana: sem dados".
- QUANDO o quadro não responde, o resto do painel DEVE continuar aparecendo e funcionando como antes, sem mensagem de erro que bloqueie a tela.

**Fica de fora:**

- Escolher outra semana ou navegar entre semanas.
- Gráfico ou histórico da contagem.
- Exportar a contagem.
- Uma tela nova ou um botão novo: é só uma linha no painel de hoje.
- Login ou permissão nova.
- Guardar qualquer dado novo (totais, cache ou histórico).

**Em aberto:**

- O fuso e o horário que marcam o começo da semana: assumo segunda-feira às 00:00 no relógio do escritório. Falta confirmar.
- Com que frequência a linha se atualiza depois que um pedido é aceito: se acompanha o total do dia ou só muda quando a página é recarregada.

</details>

<details>
<summary>curto: O aviso de prazo</summary>

> Quero receber um aviso quando um pedido estiver perto do prazo.

- **kenji:** O gerente quer saber que o prazo está chegando enquanto ainda dá tempo de agir.
- **livia:** Os colegas já pegaram o que muda o desenho: a antecedência e onde o aviso aparece. Para o resto, o padrão da casa resolve bem, sem precisar de mais perguntas agora.
- **tiago:** Hoje um pedido no quadro tem título, o que fazer e às vezes um teste de aceite, mas não tem prazo. Antes do aviso, precisamos decidir de onde o prazo vem e guardá-lo. O resto o padrão da casa resolve.

**1. Quanto tempo antes do prazo você quer receber o aviso?** (`escopo`, kenji)
Uma hora antes do prazo / Um dia útil antes do prazo / Dois dias úteis antes do prazo. Recomendada: 2. O dono: Um dia útil antes do prazo

**2. Onde você quer ver o aviso?** (`caminho`, kenji)
No próprio pedido, quando eu abrir o quadro / Na tela do escritório, mesmo com o quadro fechado. Recomendada: 2. O dono: Na tela do escritório, no alto, com o nome do pedido. Não quero mensagem no celular.

**3. Os pedidos de hoje não têm prazo. Como cada pedido vai ganhar o dele?** (`dados`, tiago)
Eu escrevo dia e hora ao criar o pedido / Prazo fixo, contado de quando o pedido é criado / Os dois: um prazo fixo que eu posso mudar. Recomendada: 1. O dono: O prazo é uma data nova, que eu escrevo no pedido. Um pedido sem prazo não avisa.

**O objetivo.** O gerente passa a poder escrever um prazo (uma data) num pedido do quadro e, um dia útil antes desse prazo, vê um aviso no alto da tela do escritório com o nome do pedido. Assim ele não perde um prazo sem ter que conferir o quadro pedido por pedido. Um pedido sem prazo continua como hoje e não gera aviso.

**h1. O gerente escreve um prazo num pedido do quadro** (prioridade 1)

- QUANDO o gerente escreve ou edita um pedido, DEVE poder informar um prazo como uma data, e informar o prazo DEVE ser opcional
- QUANDO o gerente salva um pedido com prazo, DEVE ver o prazo junto do pedido no quadro, e o prazo DEVE continuar lá depois que o escritório sobe de novo
- QUANDO o gerente salva um pedido sem prazo, o pedido DEVE se comportar exatamente como hoje
- QUANDO o gerente informa uma data que não existe ou que não dá para ler, DEVE aparecer uma mensagem dizendo o que houve e como escrever a data, e o resto do que ele escreveu no pedido NÃO DEVE se perder
- QUANDO o escritório sobe com os pedidos que já existiam, eles DEVEM aparecer sem prazo e sem nenhum aviso

**h2. O gerente vê, no alto da tela, o aviso de um pedido a um dia útil do prazo** (prioridade 1)

- QUANDO falta um dia útil para o prazo de um pedido, DEVE aparecer um aviso no alto da tela do escritório com o nome desse pedido
- QUANDO o dia anterior ao prazo cai num fim de semana ou num feriado, o aviso DEVE aparecer no último dia útil antes do prazo (por exemplo: prazo numa segunda, aviso na sexta)
- QUANDO um pedido não tem prazo, NÃO DEVE aparecer aviso para ele
- QUANDO mais de um pedido está a um dia útil do prazo, DEVE aparecer um aviso com o nome de cada um
- QUANDO o aviso aparece, NÃO DEVE ser enviada nenhuma mensagem para o celular
- QUANDO faltam mais de um dia útil para o prazo, NÃO DEVE aparecer aviso para o pedido

**Fica de fora:**

- Mensagem no celular, ligação ou qualquer aviso fora da tela do escritório
- Dar prazo automaticamente aos pedidos que já existem: o prazo só existe quando o gerente o escreve
- Escolher a antecedência do aviso: ela é fixa em um dia útil
- Prazo com hora: o prazo é só uma data
- Avisos para outras pessoas além do gerente, e outras telas ou relatórios de prazos
- Mudar o ritmo de trabalho do Tiago por causa do prazo (priorizar ou reordenar pedidos)

**Em aberto:**

- O aviso aparece só no dia útil anterior ao prazo, ou continua no próprio dia do prazo e depois que o prazo passa (pedido atrasado)?
- O aviso some quando o pedido é entregue ou aceito, ou só quando o prazo passa? O gerente pode dispensar o aviso na tela?
- Aceitar um prazo numa data que já passou, ou recusar com mensagem?
- Num pedido devolvido (que volta para "a fazer"), o prazo continua o mesmo?

</details>

<details>
<summary>defeito: O relatório some</summary>

> O relatório do dia às vezes some da tela. Quero que ele apareça sempre que eu abrir.
> O botão de imprimir e o relatório da semana estão bons: não mexam neles.

- **kenji:** Falta um exemplo de quando o relatório do dia sumiu para sabermos em que condições conferir a correção.
- **livia:** O objetivo e o que não muda estão claros no pedido, e o padrão da casa cobre erros e aceite. Com a resposta sobre como reproduzir, já dá para escrever o teste que pega o sumiço e corrigir.
- **tiago:** Concordo com a Lívia: objetivo e o que não muda estão no pedido, e o padrão da casa cobre erros e aceite. A pergunta do Kenji já cobre como reproduzir, então não tenho outra que mude o projeto.

**1. Na última vez que sumiu, qual dia você abriu, em qual versão e o que fez até o relatório desaparecer?** (`reproduzir`, kenji)
Consigo indicar o dia, a versão e os passos / Lembro de parte do caso e posso contar / Não lembro; posso anotar na próxima vez que sumir. Recomendada: 1. O dono: Acontece quando eu abro o relatório, troco de aba e volto. Sempre no celular.

**O objetivo.** O relatório do dia continua na tela quando o dono o abre no celular, troca de aba e volta. Assim ele não perde o que estava vendo nem precisa abrir o relatório de novo.

**h1. Ver o relatório do dia de novo ao voltar de outra aba no celular** (prioridade 1)

- QUANDO o dono abre o relatório do dia no celular, troca de aba e volta, DEVE ver o mesmo relatório na tela, sem precisar abrir de novo.
- QUANDO o dono troca de aba e volta várias vezes seguidas, DEVE ver o relatório do dia todas as vezes.
- QUANDO o dono volta à aba do relatório, DEVE ver os mesmos dados do dia que via antes de sair, sem perder nenhum.
- QUANDO o relatório não pode ser mostrado ao voltar, DEVE aparecer uma mensagem que diga o que houve e o que fazer, em vez de uma tela vazia.
- QUANDO o defeito estiver corrigido, DEVE haver um teste que reproduz a troca de aba e a volta e que passa; os testes do projeto também DEVEM passar.
- QUANDO a correção estiver na homologação, o dono DEVE conseguir abrir o relatório no celular, trocar de aba, voltar e ver o relatório.

**Fica de fora:**

- Mudar o botão de imprimir: o dono disse que está bom.
- Mudar o relatório da semana: o dono disse que está bom.
- Mudar o conteúdo, o layout ou os cálculos do relatório do dia.
- Outros sumiços do relatório que não sejam os da troca de aba e volta no celular.

**Em aberto:**

- O dono não disse em que versão o defeito aconteceu nem qual celular e navegador usa. Quem planejar deve reproduzir o defeito na versão atual e, se não conseguir, perguntar ao dono.
- Não se sabe se o defeito também acontece no computador. O dono só falou do celular.

</details>

<details>
<summary>especificar: A agenda da sala de reunião</summary>

> Preciso de uma agenda para a sala de reunião. As pessoas reservam um horário, e a sala não pode
> ter duas reservas ao mesmo tempo: a segunda recebe um aviso e escolhe outro horário.
> Nesta versão, só uma sala e só reservas de uma hora cheia. Repetir toda semana fica para depois.

- perguntou o que o pedido diz: escopo
- **kenji:** Na homologação, dá para fazer duas tentativas para a mesma hora e conferir que a primeira reserva continua valendo e que a segunda pessoa recebe um aviso para escolher outro horário.
- **livia:** O pedido já deixa claro o escopo de uma sala com horários de uma hora cheia e o bloqueio de conflitos. Falta definir quem pode cancelar uma reserva já feita e quais informações precisam ser preenchidas ao reservar.
- **tiago:** O pedido deixa claros o objetivo, o que entra nesta versão e o aviso quando há conflito, e o Kenji já falou do teste de aceite. Ainda não sei quem marca as reservas: só o gerente pela tela, ou também as pessoas do escritório, sozinhas, durante o dia. Também não sei quais horários a agenda oferece.

**1. Quem pode cancelar uma reserva já feita na agenda?** (`quem_usa`, livia)
Só quem reservou (e o gerente) / Qualquer pessoa da equipe / Nesta versão não tem cancelamento. Recomendada: 1. O dono: Qualquer pessoa com login reserva. Só quem reservou e o gerente cancelam.

**2. Quais informações devem ser preenchidas e mostradas em cada reserva?** (`dados`, livia)
Só o horário e quem reservou / Horário, quem reservou e o assunto da reunião / Só o horário, sem mostrar quem reservou. Recomendada: 2. O dono: Horário, quem reservou e o assunto da reunião

**3. Quem marca as reservas na agenda?** (`caminho`, tiago)
Só o gerente, por uma tela / As pessoas do escritório, sozinhas / Os dois. Recomendada: 1. O dono: Só o gerente, por uma tela

**4. Quais horários a agenda deve oferecer?** (`escopo`, tiago)
Dias úteis, 9h às 18h, sem o almoço / Dias úteis, 9h às 18h, com o almoço / Qualquer hora, qualquer dia. Recomendada: 1. O dono: Dias úteis, 9h às 18h, sem o almoço

**O objetivo.** A sala de reunião passa a ter uma agenda numa tela do escritório: dá para ver os horários livres e ocupados, reservar uma hora cheia com o assunto da reunião e cancelar. A sala nunca fica com duas reservas no mesmo horário: quem chega depois recebe um aviso e escolhe outro horário.

**h1. Reservar uma hora cheia na sala de reunião, informando o assunto** (prioridade 1)

- QUANDO alguém autorizado escolhe um horário livre e informa o assunto, DEVE a reserva ficar guardada com o horário, quem reservou e o assunto, e aparecer na agenda
- QUANDO o horário escolhido já tem reserva, DEVE a reserva ser recusada com um aviso que diz que o horário está ocupado e pede para escolher outro, sem perder o assunto já digitado
- QUANDO duas reservas para o mesmo horário chegam ao mesmo tempo, DEVE só uma ficar guardada, e a outra recebe o aviso de horário ocupado
- QUANDO o assunto fica em branco, DEVE a reserva ser recusada com uma mensagem que pede o assunto
- A agenda DEVE oferecer só horas cheias de dias úteis, das 9h às 18h, sem o almoço: 9h, 10h, 11h, 13h, 14h, 15h, 16h e 17h
- QUANDO o horário pedido cai fora desses horários (fim de semana, almoço, antes das 9h, depois das 18h ou fora da hora cheia), DEVE a reserva ser recusada com uma mensagem que diz quais horários valem
- QUANDO alguém sem login tenta reservar, DEVE a reserva ser recusada e nada é guardado

**h2. Ver a agenda da sala, com os horários livres e as reservas** (prioridade 1)

- QUANDO a pessoa abre a tela da agenda por um botão da tela de hoje, DEVE ver os horários da sala marcados como livres ou ocupados
- QUANDO um horário está ocupado, DEVE mostrar o horário, quem reservou e o assunto
- QUANDO uma reserva é feita ou cancelada, DEVE a agenda mostrar a mudança na próxima vez que for aberta ou atualizada

**h3. Cancelar uma reserva já feita** (prioridade 2)

- QUANDO quem fez a reserva a cancela, DEVE a reserva sair da agenda e o horário voltar a ficar livre
- QUANDO o gerente cancela qualquer reserva, DEVE a reserva sair da agenda e o horário voltar a ficar livre
- QUANDO outra pessoa tenta cancelar uma reserva que não é dela, DEVE o cancelamento ser recusado com uma mensagem dizendo que só quem reservou ou o gerente podem cancelar, e a reserva continua na agenda
- QUANDO alguém tenta cancelar uma reserva que já não existe, DEVE aparecer uma mensagem dizendo isso, sem erro e sem mudar nada

**Fica de fora:**

- Mais de uma sala
- Reservas com duração diferente de uma hora cheia, ou de várias horas seguidas numa reserva só
- Reservas que se repetem toda semana
- Editar uma reserva: para mudar, cancela e reserva de novo
- Avisos ou lembretes para os participantes (e-mail, telefone, notificação)
- Convidar participantes ou registrar quem vai à reunião
- Integração com calendários de fora (Google, Outlook)

**Em aberto:**

- As respostas se contradizem sobre quem reserva: uma diz 'qualquer pessoa com login reserva', outra diz 'só o gerente marca as reservas, por uma tela'. Quem pode reservar? Se for só o gerente, 'quem reservou' é o gerente ou a pessoa para quem ele marcou?
- Os feriados contam como dias sem horário? Se sim, de onde vem a lista de feriados (a mesma que fecha o escritório?)
- Pode reservar ou cancelar um horário que já passou? E até quantos dias à frente a agenda mostra?

</details>
