# ADR-0112 — Os consertos antes do exame

**Status:** aceita · **Data:** 2026-12-25 · **Marco:** M39
**Complementa:** ADR-0106 (o projeto e as travas), ADR-0098 (o telefone), ADR-0103 (a medida) e ADR-0092 (as telas)

## Contexto

O [ensaio da tela da ficha](../arena/m39-o-ensaio.md) achou onze defeitos da plataforma. Quatro ficaram para antes do exame, porque param um projeto sem ninguém saber: o CI vermelho, o patch gravado por cima, a conta sem crédito e a ponta que o supervisor não julgava de novo. A medida contava como intervenção o que ninguém fez, e a tela tinha oito consertos que não pedem desenho (a parte A do [briefing da tela 5](../design/briefing-tela-5.md)). O usuário aprovou o [plano](../planos/m39-os-consertos-antes-do-exame.md), com as nove decisões, em 25/dez.

## Decisão

1. **O CI vermelho de um pedido de projeto volta sozinho a quem fez,** com o fim do erro, na mesma conta das outras voltas: duas, mais uma no perfil de planejar, e depois o gerente. Um topo novo zera o CI que o quadro mostra.
2. **Só roda de novo, uma vez, o que pode cair sem defeito:** o pytest, a tela e a execução cancelada. O lint, os tipos, os contratos e a constituição devolvem na hora. Rodar de novo pede a permissão "Actions: read and write" no App do GitHub; sem ela, o publicador devolve direto.
3. **O patch se chama `<base>-<dev>-<sessão>`.** Os antigos ficam como estão.
4. **A conta sem crédito é um motivo próprio** (`credit`, um campo opcional em `llm.call.failed.v1`), reconhecido pelo código e pelo texto da resposta de cada laboratório.
   - O dev estaciona o pedido, e o kernel levanta uma mão ao proprietário, na tela e no telefone: "Já pus crédito", "Dar a outro dev" ou "Vejo na tela".
   - É uma mão por laboratório, e a resposta vale para todos os pedidos parados por ele. A mente do gerente não a responde.
   - O dev com a conta seca não pega outro pedido até alguém dizer que pôs crédito, ou até o dia virar: cada sessão falharia, e ele estacionaria o quadro inteiro.
5. **O gerente, o revisor e o FOS 9000 sem crédito** não têm pedido para estacionar: a central do telefone manda um alarme, uma vez por dia e por laboratório.
6. **A ponta que falhou na homologação é julgada de novo** quando o gabarito muda ou com o `make homologar`. Se passar, o pedido de conserto daquela ponta é arquivado sozinho. Se falhar outra vez, o motivo é trocado, e a conta das falhas não anda.
7. **A medida não conta** o aceite de um desenho, que o kernel faz em nome do gerente, nem um topo que o pedido já teve.
8. **O kernel guarda dois dados que a tela não tinha como saber:** a previsão refeita com as tarefas do plano (`previsao`, com `plan: true`) e o tick em que o CI entrou no estado de agora (`pr_ci_desde`). São atributos, sem mudança no contrato.
9. **A tela:**
   - o "Aprovar" aparece sempre ao proprietário; fora do assento, é "Assumir o gerente e aprovar", e o passo sai quando o assento chega, com 15 s de prazo. Com o gerente nas mãos de outra pessoa, o botão fica desligado e diz por quê: a tela não toma o assento sozinha;
   - o passo do plano diz quantos desenhos chegaram e quem falta, e tem um "Fechar";
   - o previsto é o gasto até ali mais as tarefas do plano;
   - o escritório mostra a data ("25/12") na barra, nas fichas e nas atas; as fazendas seguem no "Dia N", que é o dia do mundo delas;
   - a ficha do quadro, o mural e a prancheta dizem há quantos minutos o CI roda;
   - com o "Aumentar", o mural fica com um terço da coluna e rola por dentro;
   - com uma mão aberta e a conversa aumentada, o cartão dela ocupa o lugar das falas, e o "Diminuir" as mostra de novo;
   - a placa da versão fica na ponta direita da parede do corredor, nas plantas `reforma` e `fos`.

## Consequências

- O ensaio, medido de novo, cai de 15 para 9 intervenções e continua no N1.
- Um CI vermelho custa uma sessão do dev, e não a espera por alguém que leia o log.
- Um texto de "sem crédito" que o código não conhece continua a ser lido como antes. O do Google foi visto no ensaio; os dos outros laboratórios vêm da documentação deles.
- A homologação de novo só vale no escritório vivo depois de o supervisor reiniciar: o que está no ar carregou o código em 21/dez.
- Um PR aberto antes desta versão não tem o `pr_ci_desde`: a tela diz "CI rodando", sem os minutos.
- Ficam para depois o defeito 4 (a devolução pela mão solta o pedido para qualquer dev), o 11 (a convocação acaba quando o gerente sai) e a parte B da tela.
