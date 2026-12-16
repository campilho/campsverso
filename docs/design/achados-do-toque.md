# Os achados do toque (o M33)

O plano do M33 (§6) pede o mínimo do toque para testar: o toque longo que abre o menu e os painéis que cabem na tela pequena. O resto vira esta lista, que é o objetivo do exercício. Cada achado diz onde, o que acontece e o que fazer; os consertos ficam para depois do M33, a não ser os marcados como feitos.

## Feito na parte 3 (15/dez)

- **O toque longo** (meio segundo com o dedo parado, até 10 px de folga) abre o menu de ações, como o botão direito. O iPhone e o iPad não mandam o `contextmenu` num toque longo; o Android manda, e aí quem abre é ele (`apps/ui/src/longpress.ts`). No mapa, a lupa, o menu do iPhone e a seleção de texto ficam desligados.
- **O título comprido do menu** ("Cadeira · Camps (você)") passava sob o botão de fechar, no celular e no computador: agora para antes dele, com reticências.

## Feito antes da prova (15/dez, à tarde)

Vistos no emulador (o Playwright, 402 × 874) e consertados, porque são o "os painéis cabem na tela pequena" do plano (§6):

1. **As abas do quadro cortavam os nomes** ("A fa…", "Faze…"): no celular, o nome vai em cima e o número embaixo, e os quatro nomes cabem inteiros.
2. **Os botões da prancheta ficavam fora da tela:** a barra quebrava em duas linhas, e a prancheta passava da altura da tela. Agora o aviso ("Falta o título") fica numa linha só dele, em cima, os botões ficam lado a lado embaixo, e a folha usa a altura da tela visível (`dvh`), que desconta a barra do navegador. Se a barra crescer (a ficha aberta tem mais botões), a janela rola. O teste confere a 402 × 874 e a 375 × 667.
3. **O menu do próprio gerente dizia só "Nada a fazer aqui."**: agora ensina onde estão as ações (o chão para andar, o dedo parado numa coisa, como a copa ou o sofá), com "toque" no celular e "clique" no computador.

## A prova nos aparelhos (15/dez, à noite)

- **O Samsung Galaxy S24 (Android) aceitou a autoridade com as restrições de nome:** o endereço `.local` abre com o cadeado, e o login entra. O caminho do menu foi para o README.
- **O iPhone não achou o caminho da confiança:** o item "Certificados Confiáveis" só aparece em Ajustes > Geral > Sobre depois que o perfil é instalado. O README passou a dizer isso, e a autoridade passou a opcional: sem ela, o navegador avisa uma vez e segue (decisão do usuário em 16/dez). O resto da prova (o iPad, o iPhone, duas pessoas e o convidado) ficou para o fim de semana.
- **A mesma pessoa no Mac e no celular** divide o assento, como o plano pede (§5): o `camps` nos dois aparelhos é um controlador só.

## A conferir com os aparelhos (a parte 4)

- a autoridade com as restrições de nome no iPhone e no iPad (o risco do plano, §12) e no Android;
- o toque longo no Safari de verdade (a lupa, a vibração, o arrasto da câmera);
- o teclado virtual sobre a prancheta;
- a troca de versão no meio de uma partida no tablet (a tela reconecta sozinha?);
- o `SameSite=Strict` num link aberto do Telegram.
