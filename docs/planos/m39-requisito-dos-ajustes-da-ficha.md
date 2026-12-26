# O exame da v0.5: o requisito dos ajustes da ficha

**Estado:** o texto que vale, de 25/dez/2026, com o conteúdo que o proprietário aprovou no mesmo dia ([ADR-0115](../decisoes/0115-a-ficha-que-se-le-e-a-tela-6-num-ramo.md)). Em 26/dez, ele mandou fazer o gabarito com este texto. Nada foi aberto no quadro. O texto entre as linhas é o que vai na janela "Projeto" (o limite é 6.000 letras).

- **Nome:** `ajustes-da-ficha` · **Título:** A ficha que se lê bem · **Teto:** US$ 10
- **Quando:** a partir de sábado, 26/dez/2026, também fora do expediente (era segunda, 4/jan; o proprietário antecipou em 26/dez).

---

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

---

## Para nós, fora do texto

- **O tamanho esperado:** de 3 a 5 pedidos. O MD, o medidor e a divisão das partes são módulos separados; a janela junta tudo no fim.
- **As frases entre aspas são as que o gabarito procura.** Mudar uma delas pede mudar o gabarito junto. Ele fica em `data/gabaritos/ajustes-da-ficha/`, fora do git, e passa antes por uma tela de referência descartável (ADR-0114).
- **O gabarito não confere** o que o texto não fixa: a cor, a altura da barra, o elemento usado na seção que abre e fecha.
- **"Abre e fecha", para o gabarito,** quer dizer um controle com o nome da seção que o leitor de tela anuncia como aberto ou fechado.
