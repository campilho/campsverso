# ADR-0114 — A nova meta da v0.5: os ajustes da ficha como exame, e o Research Studio na v0.6

**Status:** aceita · **Data:** 2026-12-25 · **Marco:** M39
**Emendada por:** ADR-0119 (a janela das versões vai para a v0.6)
**Emenda:** ADR-0101 (a decisão 11, o exame), ADR-0109 (as decisões 5 e 7 e os adendos de 23 e 25/dez) e ADR-0110 (o desenho antes do plano, e as funções do mundo 06)
**Complementa:** `docs/planos/m39-a-nova-meta.md`; ADR-0106 (o projeto)

## Contexto

O exame da v0.5 seria o escritório fazer um cartucho inteiro, o Camps Research Studio, com US$ 80 e a partir de 11/jan. O [ensaio](../arena/m39-o-ensaio.md) mostrou o ritmo de verdade: a tela da ficha, um requisito pequeno, custou US$ 20,62 e 11h18 de expediente. Só 17% desse tempo teve alguma IA trabalhando; 29% foi espera do CI, e 36%, parada por defeito, telefone ou crédito. Nesse ritmo, o Research Studio daria de US$ 62 a 82 e de 34 a 45 horas, e provavelmente pararia no teto medindo de novo os defeitos que já conhecemos.

O usuário propôs mexer na meta, pediu os números do projeto e aprovou a proposta em 25/dez, com as sete decisões como recomendadas.

## Decisão

1. **O exame da v0.5 são os ajustes da ficha:** um projeto novo, de até 5 pedidos, só em `apps/ui`, da abertura ao PR final. O que pedir servidor, contrato ou desenho novo vai para a v0.6. O Camps Research Studio abre a v0.6; a página dele, já aprovada, e o gabarito ficam guardados como estão, e o plano da v0.6 refaz o teto.
2. **A meta é o N3, com o N2 no mínimo, até US$ 10 e no mesmo expediente,** sem ajuda nossa no trabalho. Os US$ 10 são também o teto do projeto. O exame para no teto, em dois consertos seguidos da homologação que falham ou em dois dias de expediente, e a versão fecha com o nível alcançado e os números escritos. Abre na segunda, 4/jan/2027.
3. **O trabalho ao mesmo tempo vem só do plano.** O aceite do pedido do plano diz que um pedido só depende de outro se usa o que ele cria ou mexe no mesmo arquivo; vale também na rodada de ajustes. *Por que no aceite:* quem planeja o lê, e o gerente julga o plano por ele. No texto da função `planejar`, a regra mudaria as instruções de todas as sessões do Tiago e pediria gravar de novo a fita da manhã.
4. **O projeto pequeno vai sem os desenhos.** Com o teto abaixo de `design_budget_min_usd` (US$ 15, no `office.yaml`), o plano sai direto da especificação. A previsão acompanha: se a conta sem os desenhos já sugere um teto abaixo desse, ela não os soma.
5. **A função `tela` fica com o Tiago e a Mei,** no arquivo do mundo 06; a Lívia continua com `programar`. O mesmo aceite diz que o que muda a tela é da função `tela`, se alguém da equipe a tem, e as instruções das mãos ensinam a rodar só o grupo de testes do navegador que a mudança toca.
6. **A tela 6 e a janela das versões ficam para depois do exame** e antes da tag. Com os mesmos modelos e as mesmas ferramentas da ficha, a comparação é limpa. Uma correção de segurança continua entrando.
7. **O pedido 10 da ficha vale como o pedido grande do M32:** ele atravessou quatro sessões, cada uma com a nota da anterior, e foi entregue.

E três coisas que acompanham:

- **O gabarito passa antes por uma tela de referência,** descartável. O nosso erro nele custou US$ 6,45 na ficha, mais que qualquer outro desperdício.
- **O `make medida` ganha a tabela do tempo** de cada projeto, tirada só dos fatos: a IA, o CI, a homologação e o resto.
- **A semana útil do M32** passa a ser a de 4 a 8/jan. Se nenhum dev perguntar ao FOS 9000 no exame, um pedido solto prova isso.

## Alternativas

- **Manter o Research Studio como exame.** Prova mais, e custa até US$ 80 para, provavelmente, parar no teto.
- **Começar o pedido seguinte durante o CI do anterior.** Mexe no kernel (o pedido espera o outro ser aceito), na base do espaço do dev e no publicador, por uns 35 minutos num projeto de 5 pedidos. Fica para a v0.6.
- **Desligar os desenhos para todos.** Tiraria a leitura dos quatro devs de um projeto grande, onde ela ajuda.
- **A `tela` só com o Tiago.** É mais segura e volta a pôr tudo em fila.
- **Uma rodada de ajustes no projeto da ficha.** O kernel só a aceita num projeto em andamento ou homologado, e o da ficha já foi promovido.

## Consequências

- **A v0.5 deixa de provar que o escritório faz um cartucho novo sozinho.** Ela prova um projeto de tela, pequeno, de ponta a ponta, e as notas da versão dizem isso. O encaixe de um cartucho (ADR-0109) fica pronto e sem uso até a v0.6.
- O que faltava gastar cai de uns US$ 85 para uns US$ 15.
- Um projeto aberto pela janela com um teto de menos de US$ 15 deixa de ter os desenhos, em qualquer mundo do escritório.
- A Mei nunca fez uma tela no escritório vivo. O revisor, o CI e as voltas no perfil de planejar seguram o erro, e o Tiago tem a mesma função.
