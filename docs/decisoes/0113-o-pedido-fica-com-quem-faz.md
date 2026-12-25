# ADR-0113 — O pedido fica com quem faz

**Status:** aceita · **Data:** 2026-12-25 · **Marco:** M39
**Complementa:** ADR-0106 (o projeto), ADR-0086 (a convocação), ADR-0112 (a conta sem crédito) e ADR-0103 (a soltura sem tela)

## Contexto

O [ensaio](../arena/m39-o-ensaio.md) deixou dois defeitos sem regra. A devolução do gerente soltava o pedido para qualquer dev da função, e a Mei refez do zero o trabalho do Rafael. E soltar o gerente fora do expediente mandava a turma para casa no meio do pedido. Um terceiro, o gerente que fica assumido depois que a tela fecha, estava no `futuro.md` desde 12/dez. O usuário aprovou as três regras em 25/dez.

## Decisão

1. **A devolução do gerente volta a quem fez,** num projeto ou num pedido solto. O gerente ainda pode escolher outro dev num projeto.
2. **Se quem fez não pode pegar, o pedido fica para quem puder:** a conta sem crédito ou a função que a pessoa não tem. Vale também se a conta secar depois da devolução. O pedido que o gerente deu a alguém de propósito continua dessa pessoa.
3. **Sem o gerente, cada dev convocado termina o pedido que está fazendo e vai embora.** Não pega outro. O teto de 6 horas, as 23:00 e a dispensa valem como antes. Quem não tem pedido em andamento vai na hora. Se o gerente volta, a conta recomeça.
4. **O gerente assumido sem tela já se solta sozinho,** desde o M32: 2 minutos sem nenhuma tela, ou 10 sem uso com a tela aberta (`gateway.release`). Nada mudou no código.

## Alternativas

- **Perguntar ao soltar o gerente** se a turma fica mais X horas (a ideia do `futuro.md`). Pede uma janela nova e não cobre a soltura sozinha, que não tem a quem perguntar.
- **Deixar a turma até o teto de horas.** Os devs pegariam pedidos novos, com custo, sem ninguém ter pedido.

## Consequências

- Soltar o gerente não perde mais o trabalho em andamento, e as perguntas dos devs vão ao telefone enquanto eles terminam.
- Um pedido devolvido espera quem o fez, mesmo com outro dev livre: fica mais lento às vezes, e o trabalho não recomeça do zero.
- A descrição da ferramenta `devolver`, na mente do gerente, ainda diz que sem o dev o pedido é de qualquer um da função. Corrigi-la muda a fita da prova da decisão, e gravar de novo chama a API (uns US$ 0,40).
