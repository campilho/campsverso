# Pedido ao Claude Design: a barra, o quadro e a conversa

Escrito em 25/dez/2026. É a parte B do [briefing-tela-5.md](briefing-tela-5.md), mais os itens de tela que esperavam no `docs/planos/futuro.md`. O texto entre as linhas é o pedido, pronto para colar na sessão do canvas do escritório.

---

Olá! Vamos para a **página 21 do canvas do Campsverso** (https://claude.ai/artifact/9feHAQqgzqu4o4jdxGU57u). É um refinamento da tela do escritório, no mesmo estilo retrô: nada de recomeçar.

**Leia antes,** no repositório `~/CampsVerso`:
- `docs/design/briefing-tela-5.md`, a parte B: o que me incomodou usando a tela de verdade;
- `docs/design/briefing-tela.md` e `docs/design/briefing-projeto.md`: as medidas, as cores e o mural;
- `apps/ui/src/retro/retro.css`, do começo: os tokens que a tela usa hoje.

**Os prints de hoje** estão em `docs/design/escritorio-tela/`: `ensaio-barra.png`, `ensaio-quadro-conversa.png`, `hoje-quadro-abas.png`, `hoje-conversa-aumentada.png`, `hoje-mao.png` e `hoje-celular.png`. Os quatro `hoje-*` são do mundo de demonstração, com o Kenji. No escritório de verdade, os devs são o **Tiago, o Rafael, a Lívia e a Mei**: desenhe com eles.

## 1. A barra de baixo

Está pequena demais: o rosto, o nome e o botão da tela do dev. Repense a faixa inteira, embaixo do monitor.

**Quem precisa caber:** quatro devs, o Camps (o gerente, que sou eu quando assumo), o vigia e os robôs da oficina, que hoje são seis e chegam a nove.

**O que cada dev mostra:**
- o rosto, que abre a ficha dele, e o nome;
- o que ele faz agora, num ícone e em poucas palavras: "programando · Claude Code · Opus 5.6", "almoçando", "parado";
- o botão que abre a tela dele, aceso quando há uma sessão em andamento;
- se está fora da sala, com o "Convocar"; ou convocado, com o "Dispensar".

**O que falta e eu quero ver de longe:** quem está com a mão levantada, esperando a minha resposta.

**Os robôs** são coadjuvantes: basta saber qual trabalha agora e qual falhou. Hoje são um rosto e um "+5".

**O resto da faixa:** o relógio de sete segmentos com a data ("25/12 · manhã"), o FOS 9000, o "?" e o "Assumir o gerente" ou "Soltar".

Quero **duas propostas** para a faixa, com a sua recomendação. Ela pode ficar mais alta ou mudar de forma, se a sala não perder muito tamanho.

## 2. O quadro do projeto, sem duas fileiras de abas

O mural ficou muito bom. O problema é a aba "Quadro": embaixo de Plano, Pessoas e Quadro aparece uma segunda fileira, com A fazer, Fazendo, Entregue e Aceito.

- **Uma fileira de abas, no máximo.** Os quatro estados continuam à vista, com a contagem de cada um.
- O quadro dos **pedidos soltos** usa as mesmas quatro colunas e deve seguir a mesma solução.
- A ficha ganhou uma linha nova, ao lado do número: "CI há 8 min", "CI verde" ou "CI vermelho". Ela precisa de um lugar bom, junto do tamanho, do rosto de quem fez, dos selos e do "devolvido".
- Desenhe com 12 pedidos e 11 deles aceitos, que foi o caso real: o aceito não pode empurrar o que ainda anda.

## 3. A conversa

Fica apertada embaixo do quadro, mesmo com o "Aumentar". A minha ideia tem duas partes:

**a) Um quadrado no canto de baixo, à direita,** como o do operador. Fechado, ele diz se há conversa nova. Um clique abre um painel grande que desliza, bom de ler e de responder. O painel guarda tudo o que a conversa tem hoje:
- as falas, os fatos do quadro ("Lívia pegou o pedido 12") e o campo com o "@" e o "Enviar";
- as **mãos levantadas,** cada uma com a pergunta, os botões das opções, o "se ninguém responder" e um campo de texto. Podem ser três ao mesmo tempo, e a pergunta pode ter até 1.000 letras;
- os recados do telefone, com o "Lido".

**O quadrado fechado separa três coisas:** uma fala nova, um recado e uma mão que espera por mim. A mão é a mais importante, porque segura o trabalho de alguém.

**b) Uma caixa de texto logo acima da cabeça do gerente,** aberta por um botão ou por uma tecla. Eu escrevo ali, o Enter manda e o Esc fecha, sem abrir o painel.
- A fala tem até 280 letras e aceita o "@".
- Só existe com o gerente assumido.
- Mostre o caso do gerente encostado na parede de cima, onde a caixa não cabe acima dele.

**Com a conversa fora da coluna da direita, o quadro fica com a altura toda.** Mostre os itens 2 e 3 juntos: um deve ajudar o outro. Diga também o que acontece quando o painel abre: ele cobre o quadro ou o empurra?

## 4. O celular

No `hoje-celular.png`, os botões fixos de baixo (Soltar o gerente, Escrever pedido, Projeto e FOS 9000) tomam um quinto da tela. Repense esse pé, junto com a conversa e as pessoas do item 1.

## 5. Quatro peças pequenas

1. **Com quem eu entrei, e o sair.** Desde que há login, a tela não diz "Entrou como camps, proprietário" nem tem um "Sair". Os papéis são proprietário, operador, jogador e convidado, que só assiste.
2. **Soltar o gerente fora do expediente.** Hoje, a turma que eu convoquei vai embora no meio do pedido, sem aviso. Uma janela pequena pergunta: dispensar todos, ou deixar a turma trabalhando mais um tempo?
3. **O ícone da mão levantada** na folha `escritorio-arte/folhas/icones.png`, no tamanho e no traço dos outros, com o id `mao`. Hoje a mão é desenhada no código.
4. **O nome da atendente do Camps Research Studio.** Ela se chama Mei, como a dev nova. Sugira três nomes; eu escolho um, e você troca nos quadros da página 17.

## As regras

- **A tela só mostra e propõe.** Quem decide é o mundo. Se uma ideia pedir um dado que a tela não tem, desenhe, mas marque "pede dado novo".
- **O mundo não para** quando uma janela ou um painel abre.
- **Nada só por cor:** todo estado tem também um texto, um ícone ou uma forma. Tudo se alcança pelo teclado, e nenhum nome aparece cortado.
- **Textos em português,** curtos e simples. Nunca mostre um id, como `robo-testador`.
- **As fontes e as cores são as de hoje.** Não mude os mapas nem os personagens.
- **Os tamanhos:** 1456 × 816, que é o meu; 1288 × 720; 1920 × 1080; o iPad deitado e em pé; e 402 × 874.

## O que entregar

1. **Os quadros na página 21,** clicáveis onde o movimento importa: o painel que desliza, a caixa acima da cabeça e a barra.
2. **Estes estados, no mínimo:**
   - a manhã cheia, com os quatro devs programando e um robô trabalhando;
   - três mãos levantadas;
   - fora do expediente, com três devs fora e um convocado;
   - sem projeto, só com os pedidos soltos;
   - o convidado assistindo.
3. **`docs/design/briefing-tela-6.md`,** como os anteriores: as medidas, os estados, o comportamento, de onde vem cada dado, o que pede dado novo e como conferir.
4. **Os prints em `docs/design/tela-6/`** e a folha de ícones com o `metadados.json`.

**Não mexa no código** (`apps/`, `services/`, `cartridges/`) e não faça commit: outra sessão trabalha no mesmo repositório.

**Comece pelos itens 1, 2 e 3 em 1456 × 816,** e me mostre antes de abrir os outros tamanhos.

---

## O que ficou de fora, e por quê

| O quê | Onde está |
|---|---|
| O mapa arrumado da equipagem (21/dez) | já desenhado; entra num mundo novo, depois do exame |
| As telas do Research Studio | já desenhadas (página 17); no exame, quem as constrói são os devs |
| O painel do elenco, com o modelo de cada um ligado ou desligado | a ficha já mostra o modelo; o ligar e desligar é decisão de produto, depois da v0.5 |
| O capricho da arte (a porta que abre, a lanterna do vigia, a luz gradual) | `futuro.md`, sem pressa |
| Os editores de mapa e de personagem, o Companion e o CampsCast | depois da v0.5 |
