# ADR-0108 — A reunião e a meta: a abertura com perguntas, a especificação e as três reuniões (decisões do plano do M37)

**Status:** aceita · **Data:** 2026-12-20 · **Marco:** M37
**Complementa:** `docs/planos/m37-a-reuniao-e-a-meta.md`; ADR-0101 (o plano macro da v0.5, com a emenda de 19/dez); ADR-0106 (o projeto); ADR-0093 (o dev só responde ao gerente); ADR-0098 (a mão e o telefone)

## Contexto

Um projeto do M35 começa com um requisito de uma página, que o proprietário escreve sozinho. O que ele esquece de dizer só aparece no meio do trabalho, quando custa mais. O desenho de 19/dez (`docs/design/briefing-projeto.md`) põe uma conversa antes do plano: os devs perguntam o que falta, e sai uma especificação.

Essa é a primeira conversa entre devs desde 24/nov, quando dois deles se responderam sem parar e gastaram o teto do dia. Desde então, um dev só responde ao gerente.

O usuário aprovou o plano em 20/dez, com as quatorze recomendações.

## Decisão

1. **Três reuniões:** a abertura, o repasse do dia e a de rota. As de entrega e de fecho ficam fora: a homologação já manda a foto e abre o PR final.
2. **O kernel conduz, e o modelo só fala na vez dele.** A reunião é uma entidade do mundo. Uma fala por pessoa, por rodada, com tetos de tempo, de rodadas e de reuniões por dia. Fora da reunião, a regra de 24/nov continua.
3. **As perguntas chegam juntas ao proprietário,** na tela e no telefone, e não vencem. Os devs não ficam parados esperando.
4. **Quem planeja escreve a especificação,** e ela não pede uma aprovação separada: a aprovação é a do plano.
5. **O teto do projeto vem depois da reunião,** já com uma sugestão. Antes dele, vale um teto de US$ 2 para a abertura.
6. **Uma reunião não para a sessão de ninguém.** Ela começa com quem está livre.
7. **Na de rota, os devs opinam e o andar da decisão do gerente decide,** com a alçada que ele já tem.
8. **Três modelos de projeto:** funcionalidade, defeito e só especificar.
9. **Sem prazo.** O que segura um projeto é o teto.
10. **A lista de passos do dev é o primeiro corte.**
11. **Sem mundo novo.** A tela desenha a placa das rodadas e o placar a partir do estado.
12. **O M37 termina com a abertura de verdade da tela da ficha,** parada no plano para aprovar.
13. **O teto do marco é de US$ 10, e o de cada reunião, de US$ 0,50.**
14. **O registro nesta ADR.**

## Adendo: o que a implementação decidiu (20/dez)

1. **Um fato novo antes, em vez do `project.opened.v2`.** O pedido do projeto vira `office.project.requested.v1`, e o `office.project.opened.v1` só sai quando há teto e plano, como sempre. *Por quê:* o publicador, a guarda e o telefone já leem o `opened.v1`, e nenhum deles precisou mudar de regra.
2. **Os devs se levantam assim que a rodada acaba.** O plano previa até 15 minutos de espera pelo proprietário. *Por quê:* ficar sentado não muda a pergunta nem a resposta.
3. **O teto de custo de uma reunião sai da conta do pior caso,** e não de uma soma na hora: uma chamada por vez, com um máximo de saída, e textos de tamanho limitado. Um teste refaz a conta com a tabela de preços. *Por quê:* assim o teto vale mesmo com a guarda fora do ar.
4. **As reuniões que se chamam sozinhas** (o repasse e a de rota) são ligadas pelo mapa do mundo (`meetings.automatic`). Nos mundos antigos, nada muda.
5. **O caminho do M35 continua:** o `open_project` ainda abre um projeto direto com o requisito e o teto, sem reunião. É o que os testes e os scripts usam.
6. **Uma fala é uma chamada de modelo, e uma falha passa a vez.** Sem resposta do modelo, ou com o teto atingido, a pessoa passa; no repasse, diz a linha do script. *Por quê:* a reunião nunca fica esperando um provedor.
7. **Com um modelo no dev, a especificação pronta do script nunca é usada.** São duas tentativas, com uma pausa de 10 minutos quando a falha é do provedor, que não conta como tentativa. Depois, vale o prazo do kernel (60 minutos), e o projeto espera o proprietário. *Por quê:* uma especificação de mentira passaria por verdadeira.
8. **O custo:** o da abertura e o do repasse vão para o projeto; o da reunião de rota, para o pedido travado, que já é do projeto. O `llm.call.completed.v1` ganhou o `project_id`.
9. **A mesa da decisão espera a reunião de rota do pedido** e só então decide, com o que a equipe disse. Sem reunião, o texto que vai ao modelo é o de antes, letra por letra, e a fita da prova de 19/dez continua valendo.
10. **As perguntas mínimas ficam em `reuniao.yaml`,** com o resto do texto da mente, e não num arquivo só delas.
11. **O teto aos 80% só avisa.** O plano previa uma reunião de rota também aí. *Por quê:* o aviso já chega ao proprietário, que é quem muda o teto.
12. **Um projeto de "Só especificar" encerrado antes dos limites** guarda a especificação no quadro e no arquivo do mundo, e não no repositório, porque o ramo do projeto só nasce com o teto.
13. **A ata é montada dos fatos, sem modelo,** pelo próprio FOS 9000, que lê o arquivo do mundo como já faz com as memórias. A da abertura espera a última resposta do proprietário. Uma ata recusada ou descartada não volta. *Por quê:* pedir a um modelo que resuma a reunião custaria mais uma chamada e poderia trocar o que foi dito.
14. **O resumo no telefone:** uma linha por fala no repasse e na de rota. Na abertura, só quantas perguntas vêm, porque cada uma já chega sozinha, com os botões.

## Consequências

- **Um projeto começa mais devagar e mais barato de corrigir:** uma pergunta respondida antes do plano evita um pedido devolvido.
- **A conversa entre devs passa a existir, e tem fim.** O teste de propriedade joga falas, silêncios e saídas ao acaso, e a reunião sempre acaba dentro dos tetos.
- **O kernel continua sem saber o que é uma reunião:** ela é do gênero `office`, composta das mesmas primitivas.
- **Mais um lugar em que a tela mostra estado do mundo:** as perguntas, as falas e a especificação são entidades e atributos, e voltam inteiras quando a tela recarrega.
