# Os consertos antes do exame (M39)

**Aprovado pelo usuário em 25/dez/2026 e feito no mesmo dia** ([ADR-0112](../decisoes/0112-os-consertos-antes-do-exame.md)). Parte do [relatório do ensaio](../arena/m39-o-ensaio.md) (§5 e §8) e da parte A do [briefing da tela 5](../design/briefing-tela-5.md).

**Está feito quando** os quatro defeitos têm um teste que os reproduz, o `make medida` do ensaio não conta mais o que não foi trabalho nosso, os oito itens da tela estão no `ui-e2e`, e o CI do `main` está verde. Nada aqui chama modelo.

## 1. O que o código mostrou

| Item | A causa |
|---|---|
| **3**, o CI vermelho | o vigia relata `failure`, e ninguém age: a integração só espera o verde, e a mesa do gerente também |
| **5**, o nome do patch | o carimbo é `<base>-<contador>`, e o contador é da memória de cada mente: colide entre devs e depois de um reinício |
| **8**, o crédito | a porta das mãos ignora o 402, e a sessão vira "falha". O 429 do teto mensal vira `rate_limit`, e a sessão tenta de novo. Na porta de modelo, o 402 vira `auth` |
| **10**, homologar de novo | o supervisor pula toda ponta igual à que falhou. O kernel já aceita que ela passe depois |
| **a medida** | são seis linhas a mais, e não três: os quatro desenhos, que o kernel aceita sozinho em nome do gerente, e dois commits do topo velho que voltou |
| **"Aumentar"** | a regra que encolhe o quadro foi feita para a fileira de fichas; com a aba "Plano", ele cresce até o fim da lista |

## 2. Os defeitos

1. **O CI vermelho devolve o pedido de projeto** a quem o fez, com o fim do erro, na mesma conta das outras voltas (duas, mais uma no perfil de planejar; depois, o gerente).
2. **Rodar de novo só o que pode oscilar.** O lint, os tipos, os contratos e a constituição devolvem na hora. O pytest, a tela e a execução cancelada rodam de novo uma vez. Pede a permissão "Actions: read and write" no App do GitHub; sem ela, o publicador devolve direto.
3. **O patch ganha o nome `<base>-<dev>-<sessão>`,** com o número da sessão que o kernel já dá a cada pedido. Os antigos ficam como estão.
4. **"Sem crédito" vira um motivo próprio,** pelo código e pelo texto da resposta de cada laboratório. O dev estaciona o pedido, e nasce uma mão que vai direto ao proprietário, na tela e no telefone: "Já pus crédito", "Dar a outro dev" ou "Vejo na tela". Uma mão por laboratório; a resposta solta todos os pedidos parados por ele. A mente do gerente não a responde.
5. **O gerente, o revisor e o FOS sem crédito** não têm pedido para estacionar: mandam um alarme ao telefone, uma vez por dia e por laboratório.
6. **A ponta que falhou roda de novo** quando o gabarito muda, ou com um `make homologar`. Se passar, o pedido de conserto dela é arquivado sozinho.
7. **A medida** deixa de contar o aceite de um desenho e um topo que o pedido já teve. O ensaio cai de 15 para 9 intervenções e continua N1.

No contrato, só um campo opcional novo em `llm.call.failed.v1`, porque um valor novo no enum seria incompatível.

## 3. A tela, parte A

| # | O que muda |
|---:|---|
| 1 | a placa vai para o canto direito da parede de fora, nas duas plantas novas |
| 2 | o escritório mostra "25/12" no lugar de "Dia 5", também nas fichas e nas atas; as fazendas ficam no "Dia N" |
| 3 | o "Aumentar" cresce só a conversa, e o quadro rola por dentro |
| 4 | a janela do plano mostra o "Aprovar" ao proprietário sempre; fora do assento, o botão é "Assumir o gerente e aprovar" |
| 5 | o passo do plano mostra "Desenhos: 2 de 4", quem falta e um "Fechar" |
| 6 | o "previsto" passa a ser o gasto até ali mais as tarefas do plano |
| 7 | o CI, com o tempo, no cartão e no painel do projeto |
| 8 | com a mão aberta, o cartão dela ocupa o lugar das falas; o resto espera o item 3 da parte B |

Os itens 6 e 7 pedem dois atributos no kernel (a previsão refeita com o plano e o tick em que o CI começou). É uma exceção ao "o kernel não muda" do briefing, sem tocar no contrato.

## 4. A ordem

1. A medida e o nome do patch.
2. O CI vermelho.
3. O crédito.
4. A homologação de novo.
5. A tela.
6. A ADR-0112, o relatório corrigido e o diário.

Um commit local por assunto, com o `make check-rapido`. No fim, o `make check`, o `make ui-e2e` (também no Linux com dois processadores) e um push só, com o seu ok, que leva junto o `d496d497`.

## 5. Os riscos

- **O item 10 só vale depois de o supervisor reiniciar.** O que está no ar carregou o código em 21/dez. O usuário reinicia, quando quiser, antes do exame.
- **O texto do erro pode faltar.** O CI vermelho do PR #20 só deixou "exit code 1" na anotação pública. Antes do código, achar o porquê; se não der, a devolução diz o nome do passo que falhou.
- **Os textos de "sem crédito"** do Google vêm do ensaio. Os dos outros laboratórios saem da documentação deles, e um texto desconhecido continua como hoje.

## 6. O que fica de fora

O defeito 4 (a devolução pela mão que solta o pedido para qualquer dev), o 11 (a convocação que acaba quando o gerente sai), a parte B da tela e a janela das versões.
