# Plano do M27, complemento — arquivar o pedido

*Proposto em 28/nov/2026, depois da criação do M27. **Aprovado no mesmo dia, como recomendado,** e implementado à noite; o registro é a emenda da ADR-0093 de 28/nov. Fecha a lacuna que o primeiro "Para todos" de verdade mostrou (ADR-0093, decisão 8).*

**Em uma frase:** no "Para todos", o gerente mescla uma entrega, e as outras ficam penduradas no quadro, porque fechar o PR sem mesclar devolve o pedido ao dev. Este plano dá ao gerente a ação de arquivar: o pedido sai do quadro sem voltar a ninguém, e o PR dele fecha com um comentário.

## 1. O que a criação mostrou

- **Os dois pedidos do "Para todos":** o pedido 1, do Kenji, virou o PR #6, e o pedido 2, do Tiago, o PR #7. O usuário mesclou o #6 em 28/nov às 15:47.
- **O pedido 2 ficou "entregue",** com o PR #7 aberto e em conflito com o `main`.
- **Fechar o #7 no GitHub não serve.** O vigia relata o fechamento, e o kernel devolve o pedido 2 a "a fazer", sem dono, com o comentário "O PR #7 foi fechado sem mesclar." (`commands.py`, `_closed`). O Tiago pegaria o pedido de novo, a uns US$ 0,50, e abriria outro PR em conflito.
- **O quadro não tem outra saída:**
  - o aceite de um pedido com PR aberto é a mesclagem (ADR-0083);
  - a devolução manda refazer;
  - o grupo do "Para todos" é só um rótulo, e mesclar um não mexe nos outros.

## 2. A ação: `archive_ticket`

- **Quem:** o gerente, no quadro, como o aceite e a devolução. O dev nunca arquiva.
- **O que se arquiva:**
  - um pedido "a fazer", que ninguém pegou;
  - um pedido "entregue", com ou sem PR aberto.
  - **Não se arquiva** um pedido "fazendo": as mãos do dev estão numa sessão, e parar a sessão no meio é outro trabalho (o `futuro.md`).
- **O motivo:** opcional, até 1.000 caracteres, como o comentário da devolução. Vai ao fato e ao comentário do PR. Sem motivo, o comentário diz só que o gerente arquivou.
- **O efeito no kernel:**
  - o estado vai a `arquivado`, e o dono fica como estava (quem entregou continua registrado);
  - com o PR aberto, o `pr_estado` vai a `fechado` na mesma hora. O relato do fechamento que o vigia mandar depois é recusado como hoje (`pr_not_open`), e o pedido não volta;
  - o fato novo `campsverso.office.ticket.archived.v1`, com o `ticket_id`, o `number`, o `by`, o `comment` (opcional) e o `pull_request` (opcional).
- **A duração:** 6 segundos do mundo, como o aceite (`office.yaml`, `actions`).

## 3. O codehost fecha o PR

- **Ao ler o `ticket.archived.v1` com um PR aberto:**
  - comenta no PR: "O pedido N foi arquivado pelo gerente", com o motivo;
  - fecha o PR sem mesclar;
  - tira o PR da lista dos abertos, e o vigia para de olhar.
- **A porta do repositório de fora ganha `close_pull_request(number)`:** no GitHub (um `PATCH` com `state: closed`, a mesma permissão do App que abre o PR), na memória e nos testes.
- **Se o GitHub falhar,** o fechamento entra na fila de novas tentativas, como a entrega que a rede derrubou (21/nov). O pedido já está arquivado no mundo, e o PR aberto não o traz de volta.
- **O ramo do dev fica,** como o de todo PR fechado: é o dado da comparação.

## 4. A tela

- **Na ficha "entregue" e na "a fazer",** para o gerente: o botão "Arquivar", ao lado de "Aceitar" e "Devolver", com o campo do motivo, como na devolução.
- **O quadro ganha a quinta coluna, "Arquivado",** depois de "Aceito" (`COLUMNS`, em `panels/office.ts`, e as abas do quadro retrô). A ficha arquivada mostra o motivo e, se houver, o PR fechado. *Na implementação:* a aba do "Arquivado" só aparece quando há um pedido arquivado, porque cinco abas no painel cortavam as três que começam com "A" no mesmo "A…"; e cada aba ganhou o nome inteiro na dica do mouse.
- **Os testes no navegador:** arquivar uma ficha entregue, que sai de "Entregue" e aparece em "Arquivado".

## 5. O dev

- **A rotina e a mente ignoram o pedido arquivado:** ele não é "a fazer" nem dele. O dev-script já filtra pelo estado. Um teste confere a mente com um pedido arquivado na percepção.
- **O dev vê o fato,** como vê o aceite: a percepção leva os fatos de `world`. Ele não precisa responder, e a conversa continua só com o gerente.

## 6. Contratos

- **Um tipo novo:** `campsverso.office.ticket.archived.v1`, com a visibilidade `world`, os exemplos válidos e inválidos, o `CHANGELOG.md` e o `make contracts`.
- **Sem mudança nos outros:** o estado `arquivado` é um valor de atributo do cartucho, não de contrato. O `office.ticket.pr_closed.v1` não muda: o codehost fecha, e o relato do vigia é recusado pelo kernel.

## 7. Decisões (com a recomendação)

1. **Arquivar só "a fazer" e "entregue".** *Recomendo.* O "fazendo" fica no `futuro.md`, com parar a sessão das mãos.
2. **O motivo opcional, até 1.000 caracteres, no fato e no PR.** *Recomendo.* É o mesmo campo da devolução.
3. **O pedido arquivado vai a uma coluna própria, "Arquivado", e não some.** *Recomendo.* É como o aceito: o quadro guarda o que aconteceu, e a entrega que perdeu continua à vista.
4. **O codehost fecha o PR, com um comentário, e o ramo fica.** *Recomendo.* O PR fechado é o registro da entrega que perdeu.
5. **Um tipo de evento novo, e não um `ticket.returned.v3` com um modo.** *Recomendo.* Arquivar não é devolver: ninguém refaz.
6. **O registro:** uma emenda da ADR-0093, a do "Para todos".

## 8. Ordem do trabalho

1. O contrato e os exemplos.
2. A ação no kernel, com os testes: os estados permitidos, o PR aberto, a recusa do relato depois.
3. O codehost e a porta (`close_pull_request`), com os testes na memória.
4. A tela e os testes no navegador.
5. O `make check` completo e o `make ui-e2e`.
6. **No escritório vivo,** depois da troca: o usuário arquiva o pedido 2, e o #7 fecha.

## 9. Custo e riscos

- **Sem custo de API.** A fita da manhã do escritório não muda, porque a ação é do gerente e não entra no pedido da mente do dev. Se mudar, regravar custa uns US$ 0,05, com o ok.
- **Risco:** o codehost fecha o PR, e o vigia relata o fechamento antes de ler o arquivamento. *A resposta:* o kernel já marcou o `pr_estado` como `fechado` ao arquivar, e o relato que chega depois é recusado. A ordem contrária não acontece, porque é o arquivamento que manda fechar.
- **Risco:** o dev-script ou a mente pegarem um pedido arquivado. *A resposta:* um teste de cada.
