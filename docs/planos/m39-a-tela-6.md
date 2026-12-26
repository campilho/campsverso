# A tela 6: a barra, o quadro, a conversa e o celular

**Estado:** em construção desde 25/dez/2026, no ramo `tela-6`. Entra no `main` depois do exame (ADR-0115, decisão 6). O desenho é o [briefing-tela-6.md](../design/briefing-tela-6.md), já decidido com o usuário: a proposta A, "Fazendo" e "Entregue" antes de "A fazer", e as teclas F e C.

**Em uma frase:** a mesma tela, com as pessoas que se leem de longe, um quadro sem duas fileiras de abas e uma conversa com espaço.

## As partes

Cada parte deixa a tela inteira funcionando e com os testes verdes.

| # | A parte | O que muda | Estado |
|---:|---|---|---|
| 1 | **A barra,** a partir de 1180 px | o ícone da mão na folha; a faixa embaixo do monitor e do quadro; o cartão do dev, o do gerente, o vigia, a oficina e o FOS 9000; a conta da sala | feita em 25/dez |
| 2 | **A conversa** | o quadrado no canto, o painel sobre o quadro e a caixa acima do gerente; as teclas F e C | feita em 25/dez |
| 3 | **O quadro** | as quatro ripas no lugar da segunda fileira de abas; a ficha com o canhoto; o aceito no pé | feita em 25/dez |
| 4 | **As peças pequenas** | quem entrou e o "Sair"; a janela de soltar o gerente fora do expediente | feita em 25/dez |
| 5 | **O iPad em pé e o celular** | a faixa no pé; o pé de 74 px, o "Mais" e a folha da pessoa | |

## Os dois dados novos

O briefing (§7) pede dois, e os dois são campos opcionais, sem tipo de evento novo:

- **a hora em que o pedido começou,** um atributo no pedido, no molde do `pr_ci_desde`. Vai na parte 3;
- **se há login,** um campo no `welcome` (o `login_required`). Vai na parte 4.

## O que a parte 2 acertou além do desenho

- **A caixa do Falar vai junto enquanto se escreve.** O desenho a fecha quando o gerente anda. Fechada no meio de uma palavra, as letras que faltavam viravam comandos: no teste, o "p" de "para" pausou o mundo. Agora ela fecha quando você clica fora e o gerente anda.
- **O texto da caixa fica guardado** quando ela fecha sem mandar.
- **A pergunta que venceu sem resposta** também entra no registro, logo antes do aviso de que venceu.
- **O painel cobre também a gaveta do operador,** porque lá não há quadro à vista.
- **No iPad em pé e no celular,** a conversa ganhou a sanfona das mãos e continua no lugar de sempre, com o "Aumentar". O arranjo novo deles é a parte 5.

## O que a parte 3 acertou além do desenho

- **O que falta, no canhoto,** sai das travas de cada pedido: "falta mesclar" no solto, "falta o seu aceite" no do projeto (sem o "seu" para quem não está no gerente), "falta o revisor", "espera a sua decisão".
- **A cortiça cobre as frestas entre as ripas.** Sem isso, pedaços das fichas apareciam entre uma ripa parada e a outra.
- **O quadro não se redesenha no meio de um clique.** A ficha agora muda a cada minuto do mundo, e a 72× isso é quase uma vez por segundo.
- **O cabeçalho diz só quantos pedidos há.** Os PRs abertos saíram dali, porque o canhoto de cada ficha já diz o seu.
- **No iPad em pé,** o quadro continua ao lado da conversa e agora rola por dentro. As quatro colunas do desenho pedem a largura toda, que chega na parte 5. No celular, o "Aceito" começar fechado também é da parte 5.

## O que a parte 4 acertou além do desenho

- **Sem login, some o botão inteiro,** e não só o "Sair": quem está na tela é o proprietário local, e ninguém entrou.
- **"Fora do expediente", no lugar de "O expediente acabou":** a janela aparece também de manhã cedo e no fim de semana.
- **Quem está a caminho com um pedido em "Fazendo"** ainda vem, termina o pedido e vai embora. É o que o kernel faz, e a linha diz isso.
- **Quem veio pelo projeto** "fica com o projeto, no máximo até as 22:00": ele vai embora antes, se o trabalho acabar. Quem veio pelo telefone "fica até as 22:00".
- **O "Dispensar todos agora" aparece também quando alguém fica pelo telefone ou pelo projeto,** mesmo sem pedido na mão. O Esc para no meio, e você continua com o gerente.
- **A hora do "fica até" estava errada depois das 17:00.** A tela somava 6 horas e não olhava a janela: quem era chamado às 20:16 "ficava até 02:16", e saía às 23:00. O cartucho agora guarda o que vier antes.
- **O convidado também não vê o teto do projeto.** O gasto o servidor já não mandava.
- **No celular,** quem entrou é só o ícone, na barra de cima, até a parte 5 fazer o "Mais".
- **O limite:** a tela do jogador não recebe quem está fora da sala. De um dev chamado pelo telefone que ainda está a caminho (2 minutos), ela diz que ele não vem mais, e ele vem. A tela do operador acerta.

## O que não muda

- As propostas que os botões mandam: o kernel continua decidindo tudo.
- Os mapas, os personagens e as janelas que os botões abrem.
- A fazenda, a arena e o modo de assistir.

## Como conferir

A lista do briefing (§10), os testes do navegador nos seis tamanhos e, antes de juntar ao `main`, a tela com o usuário no mundo de demonstração.
