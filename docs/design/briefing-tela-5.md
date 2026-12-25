# Pedido de tela, 5: o que o ensaio mostrou

O que o usuário viu na tela durante o ensaio da tela da ficha (24 e 25/dez), no escritório vivo. São duas listas:
- **A**, os consertos que não pedem desenho: ficam no código, depois do ensaio;
- **B**, o que vai para uma rodada de refinamento no Claude Design.

Os prints estão em `escritorio-tela/`:

| Arquivo | O quê |
|---|---|
| `ensaio-placa.png` | a plaquinha da versão no meio da parede de fora |
| `ensaio-barra.png` | a barra de baixo: "Dia 5" e os chips pequenos |
| `ensaio-quadro-conversa.png` | o quadro com a segunda fileira de abas e a conversa apertada |

**O que não muda:** o contrato, a projeção e o kernel. Quem decide uma ação continua sendo o kernel; a tela só mostra.

---

## A. Os consertos sem desenho

1. **A plaquinha da versão** ficou no meio da parede de fora do escritório. Ela vai para a direita da mesma parede, bem no canto.
2. **A data na barra de baixo.** O relógio mostra "Dia 5", o número do dia do mundo. O escritório vivo anda no relógio de São Paulo, então a barra mostra a data de verdade, como "25/12".
3. **O "Aumentar" da conversa empurra a conversa para fora da tela.** Com a aba "Plano" do projeto aberta, o "Aumentar" cresceu o painel do projeto, não a conversa, e a conversa só aparecia depois de uma rolagem longa. É um defeito: o "Aumentar" deve crescer só a conversa.
4. **A janela do plano sem "Aprovar".** Hoje o plano só se aprova pela mão levantada, com o gerente assumido. A janela do plano ganha o botão, para quem pode aprovar.
5. **O passo "o plano espera quem planeja"** só tem "Arquivar o projeto", e o usuário achou que estava preso. A janela mostra os desenhos (2 de 4) e um "Fechar".
6. **O "previsto"** do projeto mostra a conta da abertura, não a do plano.
7. **O CI do PR** só aparece no fim da ficha do pedido. Ele vai para o cartão do pedido ("CI rodando há 8 min", verde, vermelho) e para o painel do projeto.
8. **A mão levantada fica cortada** na conversa, mesmo com o "Aumentar". O item 3 de B resolve isso de vez.

## B. Para o Claude Design

1. **Os chips das pessoas e dos robôs, na barra de baixo,** estão pequenos demais: o rosto, o nome e o botão da tela do dev. Repensar a faixa inteira, com o relógio e o "Assumir o gerente", para caber os quatro devs, o Camps e os robôs (hoje o "+5").
2. **O quadro do projeto** ficou muito bom. Mas, quando se abre a aba "Quadro", aparece uma segunda fileira de abas (A fazer, Fazendo, Entregue, Aceito) embaixo da primeira (Plano, Pessoas, Quadro). Redesenhar o quadro dentro do projeto sem duas fileiras de abas.
3. **A conversa** fica apertada, mesmo com o "Aumentar". A ideia do usuário tem duas partes:
   - **um quadrado no canto de baixo, à direita,** como o menu do operador, que diz se há conversa nova. Ao clicar, abre um painel grande que desliza, mais fácil de ler e de responder;
   - **um botão que abre uma caixa de texto logo acima da cabeça do gerente,** para escrever ali e mandar com o Enter, sem abrir o painel.
