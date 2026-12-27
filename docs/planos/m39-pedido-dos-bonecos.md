# O pedido dos bonecos que saem andando

**Estado:** escrito em 27/dez/2026 (ADR-0119). Nada foi posto no quadro: quem põe é o proprietário, como o gerente.

É um pedido solto, fora de projeto, para a semana de 28/dez a 4/jan. Ele muda só a tela e prova o que falta do M36: um dev que pergunta ao FOS 9000 no meio de um pedido.

## Antes de pôr no quadro

No FOS 9000 (a tecla O), nesta ordem:

1. **Carregar o arquivo** `data/fos/como-as-pessoas-saem-da-sala.md`, no Acervo, em "Carregar". Ele fica fora do git de propósito: se o dev o achar no repositório, não pergunta. Os números dele são uma proposta nossa: mude o que quiser antes de carregar.
2. **Ensinar a regra da casa,** com o tipo "regra da casa":

   > O que é só para os olhos, como uma animação, fica na tela: não muda o kernel, os contratos nem o que a pessoa pode fazer.

3. **Aprovar os dois** na Revisão. A regra chega às instruções dos devs na manhã seguinte.
4. **Perguntar** "Qual é o intervalo entre as pessoas que saem da sala?" e ver se a resposta cita o arquivo.

## O pedido

- **Para quem:** o Tiago. A função `tela` é dele e da Mei.
- **O título** (até 80 letras):

```text
Quem vai embora sai andando pela porta
```

- **O que fazer** (até 1.000 letras):

```text
Hoje, no /fechar, no almoço e no fim do expediente, a pessoa some da sala de onde estiver, até sentada. Quero ver cada uma levantar e sair pela porta, uma depois da outra.

A ordem, o intervalo e os outros tempos estão no documento "Como as pessoas saem da sala", no FOS 9000. Pergunte a ele antes de começar. Se não achar, escolha e diga no PR o que escolheu.

É só desenho, em apps/ui. O kernel tira a pessoa na hora, e continua assim: a barra diz "fora" logo, e quem está saindo não aceita clique nem fala.

- O caminho desvia das paredes e dos móveis. Sem caminho até a porta, a pessoa some como hoje.
- Quem volta no meio da saída aparece onde o kernel diz, sem boneco repetido.
- Ao abrir ou reconectar a tela, ninguém refaz a saída.
- Com "reduzir movimento" ligado no aparelho, a pessoa some como hoje.
- Vale só onde há porta: as fazendas não mudam.
```

- **Como sei que ficou pronto** (até 500 letras):

```text
- Vejo quatro devs saírem um a um no mundo de demonstração a 1×, na ordem e no intervalo do documento.
- O PR diz o que o FOS 9000 respondeu.
- A ordem, o caminho e a volta no meio da saída têm teste sem navegador, e um teste no navegador vê a saída inteira.
- Os testes que já existem passam, os das fazendas também.
- Nada muda fora de apps/ui.
```

## Depois

- **O custo:** uma estimativa de US$ 1 a 3, pelos pedidos do exame. O mundo para o pedido em US$ 5.
- **O PR fica aberto** até a volta do proprietário, e só ele mescla.
- **O que conferir:** a pergunta ao FOS 9000 no arquivo do mundo, a resposta com a fonte e a regra da casa nas instruções publicadas de segunda.
