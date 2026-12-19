# Pedido de tela: o projeto (rascunho, 19/12)

Pedido do usuário em 19/12. É um rascunho de desenho, feito enquanto o M35 anda na outra sessão.

- **De onde parte:** da ADR-0106 (o projeto, o M35) e do plano macro da v0.5 (a reunião, o M37).
- **O que não faz:** não muda contrato, schema nem ADR. O que pede coisa nova do mundo está em "O que isto pede".
- **Onde está:** na página 19 do canvas, com 22 quadros. Os prints estão em [projeto/](projeto/); a arte nova, em [projeto/arte/](projeto/arte/).

## O pedido do usuário

- **O assunto:** os agentes trabalhando de forma mais autônoma em tarefas múltiplas ou complexas. O escritório passa a ter um projeto, e não só os pedidos na prancheta.
- **A base:** o setup (página 11), as fichas dos personagens, o Oráculo e o FOS 9000 (páginas 15 e 16).
- **O que mostrar:** a visualização, o setup, os ajustes e o acompanhamento do projeto.
- **A referência:** a lista de tarefas do Claude Code, que marca o que está feito, o que está em andamento e conta o tempo.
  - Vale para cada dev e para o projeto inteiro.
  - Tarefas claras: quantas feitas, quantas abertas, o que falta, quem faz, o tempo e o custo.
- **Genérico:** o Research Studio e o CampsCast têm de poder usar o mesmo desenho.
- **A sala de reuniões:** os agentes se reúnem para mostrar o status, repassar o plano do dia e decidir mudanças de rota.
  - Uma janela nova abre quando eles vão para a sala.
  - Ela serve para falar com todos, ver o plano geral e ajustar o que for preciso.
  - O humano pode estar no controle do gerente nessa hora.
- **O estilo:** retrô, sempre.

## A ideia: três listas

O mesmo desenho de lista em três tamanhos.

| A lista | De quem é | O que tem |
|---|---|---|
| O plano do projeto | de quem planeja; o dono aprova | as tarefas, em fases |
| A lista de cada dev | do próprio dev, na tarefa de agora | os passos, com o tempo correndo |
| O plano do dia | da reunião do dia | quem faz o quê hoje, e em que ordem |

As marcas são as mesmas nas três.

| A marca | O que diz |
|---|---|
| círculo cheio com o visto | feita |
| anel âmbar com três pontos | fazendo, com o tempo correndo |
| anel tracejado escuro | a fazer, livre para pegar |
| anel tracejado claro | a fazer, espera outra tarefa |
| círculo vermelho com "!" | travada: voltou ou parou |
| círculo âmbar com "?" | espera o dono |
| círculo com duas barras | pausada |

O tempo e o custo aparecem em três níveis: o passo, a tarefa e o projeto, contra o teto.

## O exemplo dos quadros

Os quadros usam o primeiro projeto do plano do M35, "A tela da ficha", com teto de US$ 25. Os números são de exemplo.

- **O plano:** 12 tarefas em 5 fases (o plano, os dados, a tela, a conferência, a entrega).
- **O momento:** sexta, 19/12, 10:40. São 5 feitas, 3 andando (uma travada) e 4 a fazer.
- **O gasto:** 7:00 h de trabalho e US$ 11,80. A previsão é fechar em US$ 17,90, às 16:30.
- **A trava:** a #47, a aba "Memórias", voltou do revisor duas vezes. É ela que leva à reunião de rota.

## Abrir o projeto

Um assistente em quatro passos, sobre a tela do escritório ainda sem projeto.

- **1 · O requisito:** uma página. Diz o que se quer, o que fica de fora e como se confere.
  - O FOS 9000 mostra as fichas que já tem sobre o assunto; quem planeja as recebe junto.
  - Pode começar de um modelo: uma tela nova, um robô novo, um cartucho novo.
- **2 · A equipe:** quem entra, com as funções que a ficha de cada um já dá (planejar, programar, tela, testar).
  - O gerente, o revisor, o testador e o publicador são os mesmos em todo projeto.
- **3 · Os limites:** o teto, o prazo, a autonomia e as reuniões.
  - A autonomia tem três cartões: N1 (passo a passo), N2 (o plano é do dono, o resto anda) e N3 (o gerente decide).
  - As reuniões são ligadas uma a uma, cada uma com o seu limite.
- **4 · Conferir:** o resumo, antes de abrir. Não foi desenhado.

Depois da reunião de abertura, o plano chega para aprovar.
- **A lista:** as tarefas por fase, com a função, o tamanho (P, M ou G) e do que cada uma depende.
- **Ao lado:** o total de tarefas, o tempo e o custo previstos, quem pega o quê e as dúvidas de quem planejou.
- **As ações:** aprovar, pedir ajuste ou editar à mão.

## Acompanhar

**Na tela do escritório**
- **O chip do projeto:** no alto, ao lado do nome. Mostra as feitas sobre o total, o gasto e uma barra em segmentos.
- **O painel "Projeto":** toma o lugar do quadro dos pedidos, com três abas.
  - **Plano:** o resumo (estado, autonomia, barra, tempo, custo contra o teto) e as tarefas por fase. As fases fechadas encolhem numa linha.
  - **Pessoas:** um cartão por dev, com a tarefa de agora, os passos, o que vem depois e o total do dia.
  - **Quadro:** os pedidos soltos, que continuam existindo.
- **No mapa:** o placar na parede e um balão de lista sobre cada dev (fazendo, esperando, travado, pronto, planejando).

**A janela do dev**
- **À esquerda:** a lista dele num visor de fósforo verde, como ela aparece no terminal: os passos feitos, o de agora e os que faltam, com o tempo de cada um.
- **À direita:** as tarefas dele no projeto, o tempo, o gasto, as devoluções e o que fez fora do projeto.

**A janela do projeto** tem seis abas. Três foram desenhadas.
- **Visão geral:** quatro números (tarefas, trabalho, gasto, devoluções), o gráfico do andamento contra o plano, o que acontece agora, o que precisa do dono e as últimas entregas com as quatro travas.
- **Linha do tempo:** uma pista por pessoa, só com o expediente. As reuniões são marcos; a hora de agora é uma linha vermelha.
- **Tempo e custo:** o dinheiro contra o teto, por tipo de gasto (as mãos, o revisor, as decisões do gerente, as reuniões), por pessoa e por tarefa, com o previsto ao lado.
- **Não desenhadas:** Plano (é o do painel, maior), Reuniões (as atas) e Registro (os fatos).

## Ajustar

- **A tarefa aberta:** o caminho da entrega pelas quatro travas, o que aconteceu e o que dá para fazer.
  - Dentro da alçada do gerente: dar a outro dev, dividir em duas, devolver com uma nota, levar à reunião de rota.
  - Pede o dono: tirar algo do requisito.
- **Ajustar o plano:** a lista com as mudanças marcadas, e ao lado o efeito na entrega, no custo e no teto.
  - Dividir e trocar de mãos cabem na alçada.
  - Mudar o escopo é um plano novo, com aprovação.
  - Depois de pronto, a rodada de ajustes da ADR-0106 usa a mesma janela.
- **Os avisos:** o que chega ao dono, na tela e no telefone.
  - O plano para aprovar, a tarefa que voltou duas vezes, a pergunta do gerente, o teto em 80%, a homologação que falhou e o projeto homologado.
  - Quanto maior a autonomia, menos avisos.

## A sala de reuniões

A sala que já existe no mapa ganha um uso. O mecanismo é o do M37: rodadas com ordem de fala, teto de falas e de rodadas, o gerente fecha, e a ata vira fatos do mundo.

| A reunião | Quando | O que sai dela | O limite |
|---|---|---|---|
| A abertura | logo depois de abrir o projeto | o rascunho do plano | 3 rodadas, 20 min |
| A do dia | no começo do expediente | o plano do dia | 2 rodadas, 10 min |
| A de rota | quando algo trava | o plano ajustado, ou uma pergunta ao dono | 3 rodadas, 15 min |
| A de entrega | com a homologação verde | o pedido de promoção, ou uma rodada de ajustes | 2 rodadas, 10 min |
| A de fecho | depois da promoção | as lições, numa ficha do FOS 9000 | 1 rodada, 5 min |

**As regras**
- O gerente chama. Quem está no projeto termina o passo e vai à mesa; o cronômetro da tarefa para.
- A pauta é do tipo da reunião. O mundo dá a pauta; o modelo não inventa assunto.
- Há uma ordem de fala, e uma fala por pessoa por rodada. A última rodada é do gerente.
- Toda conversa acaba: no teto de rodadas, de tempo ou de custo, o kernel encerra com o que tem.
- Nada do que se disse muda o plano sem passar pela ata.

**A janela da reunião** abre sozinha quando os devs sentam e o dono está no gerente.
- **No alto:** a pauta em passos, o relógio, as luzes das rodadas e o custo contra o teto da reunião.
- **À esquerda:** a sala, recortada do mapa em 2×, e a ordem de fala da rodada.
- **No meio:** o que cada um trouxe (na do dia), o problema e as saídas (na de rota), a conversa e o campo "Você fala".
  - A fala do dono não gasta rodada. Ela pode ir a todos ou a um só.
- **À direita:** o placar do projeto e o que a reunião está montando.
  - Na abertura: o rascunho do plano e as dúvidas para o dono, com botões.
  - Na do dia: o plano do dia, de arrastar, e os combinados.
  - Na de rota: a mudança no plano e o efeito na entrega, no custo e no teto.
- **Na de rota:** três saídas lado a lado, com o tempo, o custo e quem apoia cada uma. O efeito sai do plano, não do modelo.

**A ata** é curta: quem, quanto durou, o que se decidiu, o que ficou de fora e o efeito. Ela vai para quatro lugares.
- **O mundo:** cada decisão é um fato; o replay mostra a reunião sem chamar modelo.
- **O plano:** as decisões que mudam tarefas viram pedidos.
- **O FOS 9000:** uma ficha de decisão, com o motivo.
- **O telefone:** o resumo em três linhas.

**Quando o gerente não é o dono**
- **O dono olha:** uma faixa no alto da tela avisa da reunião, com "Assistir" e "Assumir o gerente".
- **O dono está longe:** a reunião acontece. O que cabe na alçada, o gerente decide; o resto vira uma pergunta no telefone.

## Para todo cartucho

Nada no painel fala de código. O gênero do cartucho dá as funções, as travas e os nomes da entrega.

| De todo cartucho | No escritório de programação | No Research Studio | No CampsCast |
|---|---|---|---|
| O projeto | uma tela, um robô, um cartucho | um relatório do catálogo | um episódio, ou uma série |
| A tarefa e a função | planejar, programar, tela, testar | recortar, coletar, analisar, redigir | pautar, pesquisar, roteirizar, gravar |
| Os passos | a lista do harness | as fontes lidas, uma a uma | os blocos do roteiro |
| As travas | o CI, a constituição, o revisor, o aceite | as fontes, os números, o revisor, o aceite | os fatos, a duração, o revisor, o aceite |
| A homologação | a tela na porta 8767 | a prévia do relatório | a prévia do áudio |
| A promoção | o merge no main | o envio ao cliente | a publicação |
| O teto | dólares | dólares e consultas pagas | dólares e minutos de voz |
| A reunião | a sala de reuniões | a mesa redonda | a sala de pauta |

- **A entrada é a de cada um:** o catálogo na pesquisa e o briefing no podcast abrem um projeto já com o plano de costume.
- **O plano de costume:** um projeto repetido, como o episódio do dia, nasce de um modelo.

## A arte nova

Seis folhas, todas no grupo "o projeto". As 111 folhas de antes não mudaram nenhum pixel.

| A folha | O tamanho | O que é |
|---|---|---|
| `placar_projeto` | 32 × 64, de parede | o placar: um quadro por estado (planejando, andando, esperando, travado, pausado, pronto) |
| `placar_digitos` | 8 × 12 | os cartões de 0 a 9 do placar |
| `placa_rodadas` | 32 × 64, de parede | as três luzes das rodadas e a barra do tempo de quem fala |
| `balao_lista` | 24 × 24 | o balão sobre o dev: fazendo, esperando, travado, pronto, planejando |
| `vez` | 16 × 16 | o marcador de quem está com a palavra |
| `icone_projeto` | 16 × 16 | o ícone do chip e do painel |

- **No mapa:** o placar fica na parede, na coluna 5; a placa das rodadas, na parede da sala de reuniões, na coluna 15.
- **A projeção:** a reunião usa os quadros que a tela de projeção já tem (a lista, o gráfico, os tópicos, o rascunho de tela).
- **Os arquivos:** as folhas em [projeto/arte/folhas-novas/](projeto/arte/folhas-novas/), as oito cenas em [projeto/arte/cenas/](projeto/arte/cenas/) e o motor em [projeto/arte/escritorio-arte-projeto.html](projeto/arte/escritorio-arte-projeto.html).

## O que isto pede

O que a ADR-0106 já dá: o projeto e os estados, os campos do pedido (o projeto, a dependência, a função, a classe), o plano aprovado, o ramo, as quatro travas, o teto, a homologação, a rodada de ajustes e a pergunta ao dono.

O que este desenho acrescenta, e que ainda não existe:
- **A lista de passos de um dev,** como fato do mundo. O harness manda, quando tem.
- **A fase e o tamanho** de cada tarefa, no plano.
- **O prazo** do projeto, opcional.
- **A previsão** de tempo e de custo, pelo tamanho.
- **O plano do dia,** que sai da reunião do dia.
- **A reunião** com tipo, pauta, rodada, fala, decisão e fecho (o M37).
- **As funções, as travas e as palavras da entrega** como dados do cartucho.

## Em aberto

Seis perguntas, com a recomendação do rascunho.

1. **O painel do projeto toma o lugar do quadro?** Sim. Sem projeto aberto, o painel volta a ser o quadro de hoje.
2. **De onde vem a lista de passos?** Do harness, quando tem. Sem lista, a tela mostra só a tarefa e o cronômetro.
3. **Quanto custa uma reunião?** Teto de US$ 0,50, uma fala curta por pessoa por rodada e, na do dia, duas rodadas.
4. **De onde sai a previsão?** Da média do próprio escritório, por tamanho e por função. No primeiro projeto, de uma tabela fixa.
5. **O que chama a reunião de rota sozinha?** Quatro gatilhos: duas voltas do revisor, 80% do teto, o prazo estourado na previsão e uma tarefa no dobro do previsto.
6. **Quem assiste pode falar?** Não. Para falar, assume o gerente, e a troca fica na ata.

Uma ordem para construir:
- **Com o M35:** o chip, o painel com o plano e as marcas.
- **Depois:** a aba das pessoas, a janela do dev e o tempo e o custo por tarefa.
- **Com o M37:** a janela da reunião, a placa das rodadas e a ata.
- **Por último:** a linha do tempo e a previsão, que pedem histórico.

## Os quadros

| O print | O quadro |
|---|---|
| [00](projeto/00-a-ideia.webp) | a ideia: três listas, o ciclo e as marcas |
| [10](projeto/10-abrir-requisito.webp), [11](projeto/11-abrir-equipe.webp), [12](projeto/12-abrir-limites.webp) | abrir: o requisito, a equipe, os limites |
| [13](projeto/13-plano-para-aprovar.webp) | o plano para aprovar |
| [20](projeto/20-tela-com-o-painel.webp), [21](projeto/21-pessoas.webp) | a tela com o painel: o plano e as pessoas |
| [22](projeto/22-lista-do-dev.webp) | a lista do dev |
| [23](projeto/23-janela-visao-geral.webp), [24](projeto/24-linha-do-tempo.webp), [25](projeto/25-tempo-e-custo.webp) | a janela do projeto: visão geral, linha do tempo, tempo e custo |
| [30](projeto/30-tarefa-e-travas.webp), [31](projeto/31-ajustar-o-plano.webp), [32](projeto/32-avisos.webp) | a tarefa e as travas, ajustar o plano, os avisos |
| [40](projeto/40-reunioes.webp) | as reuniões: os tipos, as regras e o mapa |
| [41](projeto/41-reuniao-de-abertura.webp), [42](projeto/42-reuniao-do-dia.webp), [43](projeto/43-reuniao-de-rota.webp) | a janela da reunião: a abertura, a do dia, a de rota |
| [44](projeto/44-ata.webp) | a ata e quem só assiste |
| [50](projeto/50-outros-cartuchos.webp), [51](projeto/51-arte.webp), [52](projeto/52-em-aberto.webp) | os outros cartuchos, a arte, em aberto |
