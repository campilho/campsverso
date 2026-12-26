# A tela 6: a barra, o quadro, a conversa e o celular

**Estado:** em construção desde 25/dez/2026, no ramo `tela-6`. Entra no `main` depois do exame (ADR-0115, decisão 6). O desenho é o [briefing-tela-6.md](../design/briefing-tela-6.md), já decidido com o usuário: a proposta A, "Fazendo" e "Entregue" antes de "A fazer", e as teclas F e C.

**Em uma frase:** a mesma tela, com as pessoas que se leem de longe, um quadro sem duas fileiras de abas e uma conversa com espaço.

## As partes

Cada parte deixa a tela inteira funcionando e com os testes verdes.

| # | A parte | O que muda | Estado |
|---:|---|---|---|
| 1 | **A barra,** a partir de 1180 px | o ícone da mão na folha; a faixa embaixo do monitor e do quadro; o cartão do dev, o do gerente, o vigia, a oficina e o FOS 9000; a conta da sala | feita em 25/dez |
| 2 | **A conversa** | o quadrado no canto, o painel sobre o quadro e a caixa acima do gerente; as teclas F e C | feita em 25/dez |
| 3 | **O quadro** | as quatro ripas no lugar da segunda fileira de abas; a ficha com o canhoto; o aceito no pé | |
| 4 | **As peças pequenas** | quem entrou e o "Sair"; a janela de soltar o gerente fora do expediente | |
| 5 | **O iPad em pé e o celular** | a faixa no pé; o pé de 74 px, o "Mais" e a folha da pessoa | |

## Os dois dados novos

O briefing (§7) pede dois, e os dois são campos opcionais, sem tipo de evento novo:

- **a hora em que o pedido começou,** um atributo no pedido, no molde do `pr_ci_desde`. Vai na parte 3;
- **se há login,** um campo no `welcome`. Vai na parte 4.

## O que a parte 2 acertou além do desenho

- **A caixa do Falar vai junto enquanto se escreve.** O desenho a fecha quando o gerente anda. Fechada no meio de uma palavra, as letras que faltavam viravam comandos: no teste, o "p" de "para" pausou o mundo. Agora ela fecha quando você clica fora e o gerente anda.
- **O texto da caixa fica guardado** quando ela fecha sem mandar.
- **A pergunta que venceu sem resposta** também entra no registro, logo antes do aviso de que venceu.
- **O painel cobre também a gaveta do operador,** porque lá não há quadro à vista.
- **No iPad em pé e no celular,** a conversa ganhou a sanfona das mãos e continua no lugar de sempre, com o "Aumentar". O arranjo novo deles é a parte 5.

## O que não muda

- As propostas que os botões mandam: o kernel continua decidindo tudo.
- Os mapas, os personagens e as janelas que os botões abrem.
- A fazenda, a arena e o modo de assistir.

## Como conferir

A lista do briefing (§10), os testes do navegador nos seis tamanhos e, antes de juntar ao `main`, a tela com o usuário no mundo de demonstração.
