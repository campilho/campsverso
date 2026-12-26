# A ficha que se lê bem

# A ficha que se lê bem

A janela da ficha funciona, mas "As instruções" e "As memórias" são compridas demais. O texto é MD e aparece cru, com os asteriscos. O mesmo trecho se repete em várias partes. Quero abrir a ficha e achar logo o que importa.

## O que eu quero

1. **O MD bonito.** Nas instruções e no cartão, os títulos, o negrito, o código entre crases, as listas e os parágrafos aparecem formatados. O que não for isso aparece como texto.
2. **As instruções por conversa.** Cada conversa é uma seção que abre e fecha, com o nome em português, nesta ordem:
   - "O que vai em todas": o começo que as partes `sessao`, `maos` e `conversa` têm igual, mostrado uma vez só;
   - "Programar" (a parte `maos`), a única que começa aberta;
   - "Conversar" (`conversa`), "Reunião" (`reuniao`), "FOS 9000" (`fos`), "Regras da casa" (`regras`);
   - "Programar pelas ferramentas de sempre" (`sessao`), por último.
   No gerente, as partes são "Atender a mão" (`mesa`), "Decidir num projeto" (`decisao`) e "Reunião", e a primeira começa aberta. Uma parte que a tela não conhece aparece com o nome que veio.
3. **As memórias, com o que o dev usa no alto.** A ordem passa a ser "Última reflexão", "Crenças", "Anotações" e "Episódios". As duas primeiras começam abertas, e as outras, fechadas. O título de cada seção diz quantas coisas há nela.
4. **O medidor de tamanho.** No alto das instruções, "Programar: 7.555 de 12.000 letras", com uma barra. A conta soma as partes `maos`, `fos` e `regras`, inteiras. No alto das memórias, a mesma coisa para as crenças: "Crenças: 1.660 de 4.000 letras".
   - A partir de 80%, o medidor avisa "Perto do limite". Acima de 100%, "Passou do limite".
   - É só um aviso: nada é cortado nem bloqueado.
   - Os dois limites e os 80% ficam num arquivo só, fácil de mudar.

## Como deve ser

- Nada do que vem da ficha, das instruções ou das memórias vira HTML: a tela monta cada elemento a partir do texto. Um link aparece como texto, e uma imagem também.
- As seções abrem e fecham pelo mouse, pelo teclado e com leitor de tela, que diz se estão abertas.
- O aviso do medidor tem texto, e não só cor.
- Cabe num celular de 390 px de largura, sem rolar de lado, mesmo com um caminho de arquivo comprido.
- As três abas, quem vê cada uma e as frases de quando não há dado continuam como estão.

## O que já existe

A janela está em `apps/ui/src/retro/fichadialog.ts`, e o preparo dos textos, em `apps/ui/src/ficha/`. Os testes da tela estão em `apps/ui/e2e/pessoas.spec.ts`. O servidor já entrega tudo.

## O que fica de fora

- Editar a ficha, as instruções ou as memórias, e mudar o limite pela tela.
- Seções novas na ficha, como hobby e gostos.
- Mudar o servidor, os contratos, os textos dos devs ou o que cada papel vê. Se parecer preciso, pergunte antes.
- Uma biblioteca nova.

## Como eu vou conferir

- Abro a ficha da Lívia e a do gerente e leio as instruções, sem asteriscos e sem trecho repetido.
- Abro as memórias do Tiago e vejo as crenças sem rolar.
- Vejo o medidor abaixo de 80%, perto do limite e acima dele, num teste.
- Abro no celular.
- Os testes que já existem continuam passando. Os que conferem o texto cru, os nomes ou a ordem de antes mudam junto com a tela. O que é novo tem os seus.
