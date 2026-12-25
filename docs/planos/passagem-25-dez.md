# A passagem de 25/dez: do ensaio ao fechamento da v0.5

Uma sessão nova começa daqui. Este texto diz onde o projeto está e o que falta; as decisões
estão nas ADRs, e o jeito de trabalhar, no `CLAUDE.md` e na memória do Claude Code.

## Onde estamos (25/dez, meio-dia)

- **A v0.5 está no M39** (plano em `docs/planos/m39-o-exame-e-o-fechamento.md`, ADR-0109).
  A parte 1 (as lacunas) foi feita em 20/dez. A parte 2 (o ensaio da tela da ficha) terminou
  em 25/dez: o PR final #25 foi mesclado, e o escritório vivo roda a ficha desde 10:56.
- **O relatório do ensaio:** `docs/arena/m39-o-ensaio.md`. São 12 pedidos e US$ 20,62 de 25,
  no nível N1, com 11 defeitos da plataforma; quatro foram consertados no `main` em 24 e 25/dez.
- **O CI em fatias (ADR-0111):** um PR leva uns 8 min e meio, contra 20 antes. Um push no `main`
  com a árvore que já passou num PR fica verde em uns 20 s.
- **O CodeQL:** os 4 alertas de 15/dez (o `next` da entrada e a regra da senha) não são
  brechas, mas o CodeQL só os fecha quando o código segue o padrão dele. A primeira tentativa
  (no push de 25/dez) não bastou: ele não viu a checagem e achou secreta a constante com
  "PASSWORD" no nome. A segunda (o commit `fix: o CodeQL...`, local, sem push) segue o exemplo
  da documentação dele: o `replace` da barra invertida e o `urlparse(...).netloc` e `.scheme`
  na mesma condição, e a regra da senha num texto sem "password" no nome. Confira na aba
  Security depois do próximo push; se não fecharem, dispense-os como falso positivo, com o ok
  do usuário.
- **O escritório vivo:** o mundo `office-campsverso-06`, sob o supervisor do `launchd`, com o
  Tiago, o Rafael, a Lívia e a Mei.

## O que falta, na ordem

1. **O usuário confere a ficha no escritório vivo, por papel** (camps, jogador e ana, em
   `http://127.0.0.1:8765`). É o último critério do ensaio; o resultado vai no relatório (§7).
2. **Os consertos do ensaio antes do exame: feitos em 25/dez, à tarde** (ADR-0112; o 10 só vale no vivo
   depois de o supervisor reiniciar). Eram (relatório, §5 e §8):
   - o 3: o CI vermelho num PR de dev não devolve o pedido;
   - o 5: a colisão do nome do patch;
   - o 8: o 402 e o 429 de crédito de um laboratório viram uma mão ao proprietário, e não um
     erro de autenticação;
   - o 10: o supervisor não homologa de novo uma ponta que falhou, nem depois de o gabarito
     mudar.
   Depois, os falsos positivos do `make medida` (o aceite do desenho com o humano no assento e
   os "commits sem entrega" da leitura velha).
3. **A tela, parte A de `docs/design/briefing-tela-5.md`** (código, sem desenho): os oito
   ajustes, feitos em 25/dez, à tarde (ADR-0112). A parte B espera a rodada do Claude Design.
4. **A janela das versões** (ADR-0094; plano do M39, passo 9): os modelos e as três mãos, com a
   prova da classe de cada troca. Nada muda durante o exame.
5. **O exame** (M39, parte 3): *mudou à noite (ADR-0114): os ajustes da ficha, com US$ 10, em
   4/jan, e o Research Studio na v0.6; a janela das versões vai para depois dele.* Era o Camps
   Research Studio a partir de uma página, com teto de
   US$ 80 e a meta no N3. Está marcado para abrir em 11/jan; pode ir para 4/jan se os consertos
   saírem antes da viagem.
6. **Os fechamentos:**
   - M35 e M37: o ensaio foi o primeiro projeto e a abertura de verdade;
   - M36: falta o uso de verdade do FOS, porque nenhum dev perguntou no ensaio;
   - M32: o sono, o pedido grande e a semana útil;
   - M33: a prova nos aparelhos, com o usuário;
   - M31: a instalação na máquina de outra pessoa.
   As provas que ficaram estão no plano do M39, §6.
7. **O fechamento da v0.5.0** (M39, parte 4): os soaks, o replay, os testes da tela, o
   `docs/aceite-v0.5.md`, as notas, o README, os prints, o `make sessoes` e a tag.

## O calendário

- **A chave da API da Anthropic** precisa estar renovada até 27/dez. Avise o usuário em 26 e
  em 27/dez.
- **O usuário viaja de 28 a 31/dez.**
- **O escritório só trabalha em dia útil,** das 9h às 18h; o 1º de janeiro é feriado. Fora
  disso, só o `/abrir <dev>` pelo telefone (6 h por visita, duas por dia, das 8h às 23h).

## Para depois (no `docs/planos/futuro.md`)

- o grupo `escritorio` da tela em dois servidores (ADR-0111, consequências);
- o calendário do escritório sem commit, por dev;
- a conversa que age e a turma sem trabalho;
- o disco cheio e o dev de infra;
- menos CI para o mesmo código (as ideias 4 a 6).
