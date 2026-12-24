# O primeiro projeto do escritório: o requisito da tela da ficha

**Estado:** rascunho de 19/dez/2026, corrigido em 23/dez com as três mudanças que o proprietário aprovou (o plano do ensaio, §8, decisão 2). Nada foi aberto no quadro. O texto entre as linhas é o que vai na janela "Projeto" (o limite é 6.000 letras).

- **Nome:** `ficha-na-tela` · **Título:** A ficha de cada pessoa, na tela · **Teto:** US$ 25, com o ok do proprietário.

---

# A ficha de cada pessoa, na tela

Cada pessoa do escritório tem uma ficha: quem é, o modelo, as mãos, o que pode fazer. Hoje ela só existe num arquivo. Quero abri-la na tela e ler também o que o modelo recebe de fato e o que a pessoa lembra.

## O que eu quero

1. **Abrir pelo retrato.** Na lista "Quem está no escritório", o retrato de cada pessoa é um botão, "Ver a ficha do Tiago", que abre a janela "Ficha do Tiago" (para a Lívia, "da Lívia"). Robô não tem ficha, e o retrato dele não é botão.
2. **Três abas,** nesta ordem, com a primeira aberta:
   - **"A ficha":** o nome, o papel, as funções, o modelo da mente, as mãos (o sistema, o modelo e o esforço, e o perfil de planejar, se houver), o plantão, as permissões, os limites e, para quem pode ver, o cartão e a alçada. O que a ficha não tem não aparece.
   - **"As instruções":** o texto que a mente mandou ao modelo, uma seção por conversa, com o nome dela.
   - **"As memórias":** o dia de agora, em quatro seções: "Crenças" (com a confiança em porcentagem, e a palavra "retirada" na que foi retirada), "Anotações", "Episódios" e "Última reflexão".
3. **Cada papel vê o que pode.** O convidado vê só "A ficha"; o jogador, também "As instruções"; o proprietário e o operador, as três. A aba que a pessoa não pode ver não aparece, e a tela não pede o dado dela ao servidor.
4. **Quando não há o que mostrar, a tela diz.**
   - Sem as instruções publicadas: "A mente ainda não publicou as instruções."
   - Sem resposta da mente: "A mente não respondeu.", com o botão "Tentar de novo".
   - Uma seção das memórias sem nada: "Nada por aqui."

## Como deve ser

- Só leitura: nenhum botão muda a ficha, a mente ou a memória.
- Igual às outras janelas da tela: a mesma moldura, o "Fechar", o Esc, e o foco de volta no retrato ao fechar. Com ela aberta, as setas não andam com o gerente.
- As abas funcionam pelo teclado e com leitor de tela (o padrão de abas da ARIA).
- Texto é texto: nada do que vem da ficha, das instruções ou das memórias vira HTML.
- Cabe num celular de 390 px de largura, sem rolar de lado.
- As memórias são pedidas só quando a aba abre, e não a cada atualização do mundo.

## O que já existe

O servidor já entrega tudo, com a guarda dos papéis: `GET /fichas/{id}`, `/fichas/{id}/instrucoes` e `/fichas/{id}/memorias`. Os formatos estão em `contracts/data/ficha.v1.schema.json`, `contracts/events/cognition/instructions.published.v1.schema.json` e `contracts/live/memories.v1.schema.json`. O trabalho é em `apps/ui`.

## O que fica de fora

- Editar a ficha, as instruções ou as memórias.
- Escolher outro dia das memórias.
- A memória própria de cada sistema de mãos.
- Mudar o servidor, os contratos ou o que cada papel vê. Se parecer preciso, pergunte antes.

## Como eu vou conferir

- Entro como convidado, jogador e proprietário, e vejo as abas de cada um.
- Abro a ficha do Tiago, da Lívia e do gerente, e leio as três abas.
- Abro no celular.
- Os testes da tela que já existem continuam passando, e a janela nova tem os dela.

---

## O que foi decidido (23/dez)

1. **O texto, com a aba "A ficha" mostrando as mãos inteiras.** Os nomes entre aspas são os que o gabarito procura: mudar um deles pede mudar o gabarito junto.
2. **O teto é US$ 25,** com a abertura dentro, e o projeto anda só no expediente, das 9h às 18h dos dias úteis.
