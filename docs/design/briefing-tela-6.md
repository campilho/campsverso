# A tela 6: a barra, o quadro, a conversa e o celular (25/12)

Resposta ao [pedido-tela-6.md](pedido-tela-6.md). O desenho está na página 21 do canvas, com 34 quadros; 29 são clicáveis. Os prints estão em [tela-6/](tela-6/).

- **O que o usuário decidiu em 25/12:** a proposta A para a barra, "Fazendo" e "Entregue" antes de "A fazer", e as teclas F (falar) e C (conversa).
- **O que não muda:** as fontes, as cores, os mapas, os personagens e as janelas que os botões abrem (a ficha, a tela do dev, a prancheta, o projeto, o FOS 9000, os comandos).
- **O que este documento não fez:** nenhum código, nenhum commit, e nenhuma mudança em `escritorio-arte/folhas`.

## 1. O arranjo em cada janela

| Janela | A sala | As pessoas | O quadro | Print |
|---|---|---|---|---|
| 1456 × 816 (de 1400 a 1799) | 778 × 622 | uma fila de 86 px, rosto de 60 | 610 × 662 | [10](tela-6/10-manha-cheia.png) |
| 1288 × 720 (de 1280 a 1399) | 658 × 526 | uma fila de 86 px, rosto de 44 | 562 × 566 | [30](tela-6/30-1288x720.png) |
| 1920 × 1080 (de 1800 em diante) | 1249 × 869 | a mesma fila, 20% maior: 103 px | 603 × 909 | [32](tela-6/32-1920x1080.png) |
| 1180 × 820 (de 1180 a 1279), o iPad deitado | 640 × 512, em 1× | duas filas, 200 px | 472 × 552 | [33](tela-6/33-ipad-deitado.png) |
| 820 × 1180 (de 760 a 1179), o iPad em pé | 760 × 512, em 1× | duas filas, 190 px | 804 × 362 | [34](tela-6/34-ipad-em-pe.png) |
| 402 × 874 (menos de 760) | 360 × 288, em 1× | uma fila de rostos embaixo da sala | corre com a página | [40](tela-6/40-celular.png) |

**A conta da sala** é a de `roomLayout` (`apps/ui/src/retro/layout.ts`), com quatro números diferentes:

- **O gabinete perde o painel de baixo:** `MONITOR_HEIGHT` passa de 102 para 40.
- **A faixa entra na conta da altura:** 86 px, ou 103 a partir de 1800, ou 188 no mínimo de 1180 a 1279, mais um vão de 8.
- **`RIGHT_MIN` passa de 400 para 472.** Com isso o iPad deitado fica em 1×, sem borrar o pixel.
- **`RIGHT_ROOMY` passa de 540 para 600.** A sala só mostra mais casas se sobrar lugar para duas fichas lado a lado.

De 1180 a 1279, o que sobra embaixo da sala vai para a faixa. No iPad em pé, o quadro tem no mínimo 360 px: numa janela mais baixa, a página rola, e a faixa fica presa no pé.

### A janela do usuário, medida em 25/12

A tela tem 1512 × 982 pontos. A barra do macOS e a do Chrome tomam 80 em cima, as abas verticais do Chrome tomam 56 à esquerda, e o Dock toma 84 embaixo. **Sobram 1456 × 818 para a página,** e o desenho foi conferido nesse tamanho.

Três variações dele também passam na mesma auditoria: 1512 × 818 (sem as abas à esquerda), 1456 × 902 (com o Dock escondido) e 1512 × 950.

## 2. A barra ("o balcão")

Uma faixa na largura da janela, embaixo do monitor e do quadro. Da esquerda para a direita: a hora e a data, os quatro devs, o gerente, o vigia, a oficina, o FOS 9000 com o "?" e o quadrado da conversa.

### O cartão do dev

70 px de altura. O rosto abre a ficha; **o resto do cartão inteiro abre a tela do dev**. Os estados estão em [02-estados.png](tela-6/02-estados.png).

| Estado | O que muda | De onde vem |
|---|---|---|
| Programando | borda verde, computador aceso, "programando", as mãos e o modelo | a sessão do dev (`sessionOf`) |
| Fazendo outra coisa | o ícone e a ação; o computador apagado | a ação do avatar |
| Sem ação | "parado" ou "parada", sem ícone | idem |
| Mão levantada | o cartão fica amarelo, a mão sai por cima da borda, "espera você", o pedido e há quanto tempo | `HandView` (`tick`, `ticketNumber`) |
| Fora | borda tracejada, rosto apagado, "Convocar", e o computador apagado, que abre a última sessão | `present`; `sessionOf` guarda a última sessão |
| A caminho | "chega às 20:24", "Dispensar" | `convocado_chega` |
| Convocado, na sala | "fica até 22:00", "Dispensar" e o computador, que segue como botão | `convocado_ate` |

- **Com a mão levantada, o clique no cartão abre a conversa** já naquela pergunta. A tela do dev continua na ficha.
- **Sem o gerente assumido,** o texto é "mão levantada", e não "espera você". O "Convocar" e o "Dispensar" ficam desligados, e a dica diz "assuma o gerente antes".
- **O computador aceso é só de sessão em curso** (`activeSession`). Hoje ele fica verde também com a sessão que já acabou, e à noite os quatro parecem trabalhar.
- **Com o dev convocado, falta lugar para as mãos e o modelo:** eles ficam no nome acessível do botão e na ficha.
- **Um quinto dev não está desenhado.** Pela conta, o cartão ficaria com 138 px em 1456, e pediria o rosto de 44, como em 1288.

### O gerente

| Quem está nele | O que aparece |
|---|---|
| Ninguém | "livre" e "Assumir" |
| Você | "você", "Falar" (F) e "Soltar" |
| Outra pessoa | "com Ana" e "Tomar", ligado só para quem pode (`person.take`) |
| O convidado olha | "Você só assiste", sem botão |

### Os robôs, o vigia e o FOS 9000

- **A oficina** mostra pelo nome quem falhou, e depois quem trabalha, no máximo dois. Os outros ficam numa fila de rostos. Um clique lista todos. De seis a nove robôs, a largura não muda.
- **O FOS 9000** guarda a bolinha com o número de fichas que esperam revisão. O convidado não vê o botão, como hoje.
- **A câmera:** sem gerente assumido, nenhum dos dois botões fica aceso, como hoje ([22](tela-6/22-noite-sem-ninguem.png)).
- **O relógio** ganha 2 px entre os algarismos: hoje o 1 cola no vizinho, e "10" se lê mal. A folha não muda.

## 3. O quadro

O print com 12 pedidos e 11 aceitos é o [11](tela-6/11-doze-pedidos.png); a anatomia está em [03-ficha-e-quadro.png](tela-6/03-ficha-e-quadro.png).

- **Uma fileira de abas:** Plano, Pessoas e Quadro. As quatro colunas viram quatro ripas na mesma cortiça: **Fazendo, Entregue, A fazer e Aceito**.
- **As ripas não saem da vista.** Quando as fichas rolam, as três primeiras param no alto ou no pé (`position: sticky`, com `top` de 0, 28 e 56 e `bottom` de 56, 28 e 0).
- **O Aceito fica no pé,** numa lista de linhas de 25 px, e usa só o que sobra: 84 px no mínimo. Em 1456 × 816, os 11 cabem sem rolar.
- **Os pedidos soltos** usam o mesmo quadro, sem as abas ([13](tela-6/13-so-os-soltos.png)).
- **No iPad em pé** as quatro ripas ficam lado a lado, cada uma com a sua rolagem.
- **O quadro da parede da sala** continua na ordem de hoje.

**A ficha** tem duas partes:

- **Em cima, o que ela é:** o rosto e a cor de quem faz, o número, o tamanho, o nome e o título.
- **O canhoto, embaixo, diz como ela está:** o CI (com ícone: relógio, ✓ ou ✕), o tempo, "devolvido" ou "travado". Sem nada a dizer, ele não existe.
- **O selo do PR e a linha do CI viram uma coisa só.** Os dois diziam o mesmo.

## 4. A conversa

### O quadrado

Tem três lugares fixos: **a mão** (grande), **a fala** e **o recado**, cada um com o seu número. Sem nada, o ícone fica apagado. Com uma mão que espera por você, o quadrado fica amarelo e a mão sai por cima. Para o convidado, a mão é contada, sem o amarelo.

O nome acessível diz tudo: "Conversa: 3 mãos esperam você, 1 recado, 1 fala nova".

### O painel

- **Cobre o quadro, e só ele.** A sala e a barra continuam à vista, e o mundo não para. Desliza em 350 ms; com `prefers-reduced-motion`, aparece direto.
- **Fecha** pelo mesmo quadrado, pelo "Fechar", pelo Esc ou pelo C.
- **As mãos** vêm no alto, a mais antiga primeiro, numa sanfona: uma aberta por vez. Depois da resposta, a próxima abre sozinha.
- **Cada mão** tem a pergunta, o "se ninguém responder", os botões das opções e o campo. O texto escrito antes de clicar numa opção vai junto com ela.
- **A pergunta longa** (mais de 360 letras; menos, com mais mãos) esconde as falas atrás de "Ver as falas e falar". Em 1456 × 816, uma pergunta de quase mil letras aparece inteira, com três mãos e um recado ([16](tela-6/16-tres-maos-no-painel.png)). Numa janela mais baixa, só a pergunta rola; no iPad deitado e no celular, rola a lista toda.
- **"Novas"** marca onde você parou de ler.
- **A pergunta respondida** entra no registro, seguida da resposta. Hoje ela some.

### A caixa sobre o gerente

- **Abre** no "Falar" ou no F. O Enter manda, o Esc fecha, e o @ sugere quem está na sala. Vai até 280 letras.
- **Diz para quem vai:** sem o @, a fala vai para o primeiro dev presente, como hoje, e a caixa mostra "para o Tiago".
- **Fica 13 px acima da cabeça,** presa às bordas da sala. Se não cabe em cima, vai para baixo dos pés ([19](tela-6/19-falar-na-parede.png)).
- **Só existe com o gerente assumido.** Andar fecha a caixa.

## 5. O celular

O pé passa de 172 px para **74**, numa fila só: de 20% para 8% da tela. A comparação está em [01-tamanhos.png](tela-6/01-tamanhos.png).

- **O pé:** Conversa (o mesmo quadrado), **Falar** (ou "Assumir", ou "Você só assiste"), Pedido (só com o gerente) e Mais.
- **O "Mais"** ([46](tela-6/46-celular-mais.png)) guarda quem entrou e o Sair, soltar o gerente, o projeto, o FOS 9000, os comandos e a troca de Jogador para Operador.
- **As pessoas** deixam de ser uma aba. Os quatro rostos e a oficina ficam embaixo da sala e grudam no alto quando a página rola ([41](tela-6/41-celular-rolado.png)).
- **Um toque no rosto** abre a folha da pessoa ([45](tela-6/45-celular-pessoa.png)).
- **O texto embaixo do rosto é curto:** "jogando", "no café". A ação inteira fica na folha.
- **A conversa** cobre tudo, menos a barra de cima ([43](tela-6/43-celular-conversa.png)).
- **O Falar** funciona com o teclado aberto: a câmera sobe, e o gerente e a caixa ficam à vista ([44](tela-6/44-celular-falar.png)).
- **O minimapa vira o botão** que mostra a sala inteira. A faixa da hora sai: a hora vai para a barra de cima.
- **O quadro não rola por dentro:** quem rola é a página. O Aceito começa fechado.
- **O pé soma `env(safe-area-inset-bottom)`,** como o de hoje.

**No toque** (o celular e o iPad): todo alvo tem 44 px de altura, com a área do toque maior que a borda nos menores; as letras das teclas somem; e os campos têm letra de 16 px, para o iPhone não dar zoom.

## 6. As peças pequenas

Todas em [04-pecas-pequenas.png](tela-6/04-pecas-pequenas.png).

### Quem entrou, e o Sair

- **O botão** fica no fim da barra de cima, com o ícone do papel e o nome. No celular, fica no "Mais".
- **A janela** diz "Entrou como camps, proprietário", o que o papel pode, e tem o "Sair" (o `/sair` do gateway, que já existe).
- **Com o gerente assumido,** o botão é "Soltar e sair": primeiro solta, depois sai.
- **O jogador e o convidado** não veem a troca para Operador. O convidado também não vê o custo do projeto.

| Papel | O texto | O ícone |
|---|---|---|
| proprietário | Pode tudo, e toma o gerente de outra pessoa. | a chave |
| operador | Vê a tela do operador e assume o gerente, se estiver livre. | os controles |
| jogador | Assume o gerente, se estiver livre. Não abre nem muda projetos. | o controle do videogame |
| convidado | Só assiste: não fala, não responde e não assume. | o olho |

### Soltar o gerente fora do expediente

**O pedido perguntava "dispensar todos, ou deixar a turma mais um tempo?". No mesmo dia, a ADR-0113 respondeu:** sem o gerente, cada um termina o pedido que tem na mão e vai embora. O desenho segue a ADR.

- **Quando aparece:** ao soltar, se houver algum dev convocado, na sala ou a caminho.
- **Uma linha por dev,** com o que acontece com ele:
  - com um pedido em "fazendo": "termina o pedido 12 e vai embora, no máximo às 22:00";
  - sem pedido: "não tem pedido na mão e vai agora";
  - a caminho: "estava a caminho e não vem mais";
  - chamado pelo telefone ou pelo projeto (`convocado_origem`): "fica até as 22:00". Este texto não está desenhado.
- **Os botões:** "Soltar" (amarelo, com o foco), "Dispensar todos agora" (só se alguém tem um pedido) e "Ficar" (também o Esc).
- **"Dispensar todos agora"** manda um `dismiss` por dev e só então solta. Cada um leva 3 segundos, e soltar antes cancela o que está em curso.
- **O gerente que se solta sozinho,** por falta de tela, não tem a quem perguntar: vale a regra, sem a janela.
- **Ficou de fora:** "deixar mais um tempo". A ADR-0113 recusou, porque a turma pegaria pedidos novos, com custo.

### O ícone da mão

- **Os arquivos:** [icones.png](tela-6/folhas/icones.png) e [metadados.json](tela-6/folhas/metadados.json), completos, para trocar pelos de `escritorio-arte/folhas/`.
- **O lugar:** a casa (2, 4), numa quinta linha. As quatro linhas de antes não mudam nenhum pixel.
- **Por que não a primeira casa livre:** o `office_art.py` cola `fora` em (0, 4) e `vigiar` em (1, 4), e recusa a folha se achar outra coisa lá.
- **Por que não foi direto para a pasta:** o `test_visual_map.py` compara a pasta com as cópias dos cartuchos. Trocar a folha sem rodar o `make arte-escritorio` deixaria o `make check` vermelho no meio do trabalho da outra sessão.
- **Para entrar:** copiar os dois arquivos, rodar `make arte-escritorio` e tirar a mão desenhada de `render/handicon.ts`. Nos cartuchos, mudam só a `icones.png` e o `baloes.json`.

### A Íris

A atendente do Camps Research Studio mudou nos 13 quadros da página 17 que diziam o nome antigo, pela decisão registrada no adendo da ADR-0109. O [briefing-research-studio.md](briefing-research-studio.md) e os prints dele ainda dizem "Mei". Os analistas da página 17 também seguem com os nomes antigos: a mesma decisão os chama de Caio, Helena, Otto e Dandara.

## 7. O que pede dado novo

| O quê | Por quê | A sugestão |
|---|---|---|
| "começou há 26 min" na ficha | a hora só existe no fato `ticket.taken`, enquanto ele está na linha do tempo da tela | um atributo no pedido, no molde do `pr_ci_desde` |
| esconder o "Sair" sem o login | sem o login, a tela recebe o proprietário local, com o login `camps-browser`, e não sabe que o login está desligado | um campo opcional no `welcome`, que diga se há login |

O resto já chega à tela: a mão tem o `tick`, o CI tem o `pr_ci_desde`, e a convocação tem a origem, a chegada e o teto.

## 8. O teclado e a leitura

- **As teclas novas:** F e C, livres hoje. Não valem com o foco num campo. Entram na janela dos comandos.
- **O Esc** fecha uma coisa por vez: a janela aberta, a caixa e a conversa. No canvas, ele fecha tudo de uma vez.
- **A ordem do Tab:** a barra de cima, a sala, o quadro (ou a conversa, quando aberta) e a barra. Com o painel aberto, o quadro por baixo sai da ordem (`inert`).
- **Nada só por cor:** a mão tem o desenho e o texto; o CI, o ícone e o texto; o robô que falhou, o ✕; quem está fora, a borda tracejada e a palavra.

## 9. O que foi conferido

- **Os cliques e as teclas,** no motor do canvas: responder três mãos em sequência, por opção e por texto; o @; o Enter e o Esc; a caixa que vira na parede; soltar com e sem pedido na mão; convocar; e o caminho do celular inteiro.
- **16 cenários em 10 tamanhos,** com uma auditoria automática: nenhum texto fora da borda ou por cima de outro, nenhum botão sem nome, contraste de 4,5 ou mais (menos o "?" da ficha sem dono, que é enfeite), e 44 px em todo alvo no iPad e no celular.
- **A folha dos ícones,** com o `office_art.py` deste repositório: a mão entra em (2, 4), e as casas dos chips continuam livres.
- **O que falta conferir de verdade:** o teclado do iPhone e o do iPad, que no desenho são um retângulo; e a tela com 9 robôs e as três mãos no escritório vivo.

## 10. Como conferir no código

1. Em 1456 × 816, com três mãos: o rosto tem 60 px, a faixa não passa da janela e nenhum nome aparece cortado.
2. Com 12 pedidos, 11 aceitos e um em "Fazendo": a ficha que anda fica no alto, e os aceitos cabem sem rolar.
3. Com a fila rolada até o fim: as quatro ripas à vista, com a contagem.
4. O C abre a conversa; responder a primeira mão abre a segunda; o Esc fecha.
5. O F com o gerente em (7, 2) abre a caixa embaixo dele; em (14, 7), em cima.
6. Às 20:14, com um dev convocado e um pedido na mão, "Soltar" abre a janela. Às 10:00, solta na hora.
7. Em 402 × 874, o pé tem 74 px, nada rola de lado, e os rostos ficam no alto depois de rolar.
8. Como convidado: nenhum botão de ação ligado, sem o custo e sem o FOS 9000.

## 11. Um achado no escritório vivo

Com a Lívia fora da sala, a tela escreve "Livia", sem o acento: na barra, na conversa e em "a convocação da Livia chegou ao teto de horas". A ficha dela (`fichas/livia.yaml`) tem o nome certo. Parece que, sem a pessoa na visão, a tela usa o id com a inicial maiúscula (`retro/model.ts` faz isso na barra). Vale conferir.

Os prints usam nomes inventados de projetos e de pessoas (Ana, Leo e Bia).
