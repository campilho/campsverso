# Os achados do toque (o M33)

O plano do M33 (§6) pede o mínimo do toque para testar: o toque longo que abre o menu e os painéis que cabem na tela pequena. O resto vira esta lista, que é o objetivo do exercício. Cada achado diz onde, o que acontece e o que fazer; os consertos ficam para depois do M33, a não ser os marcados como feitos.

## Feito na parte 3 (15/dez)

- **O toque longo** (meio segundo com o dedo parado, até 10 px de folga) abre o menu de ações, como o botão direito. O iPhone e o iPad não mandam o `contextmenu` num toque longo; o Android manda, e aí quem abre é ele (`apps/ui/src/longpress.ts`). No mapa, a lupa, o menu do iPhone e a seleção de texto ficam desligados.
- **O título comprido do menu** ("Cadeira · Camps (você)") passava sob o botão de fechar, no celular e no computador: agora para antes dele, com reticências.

## Vistos no emulador (o Playwright, 402 × 874), a conferir nos aparelhos

1. **As abas do quadro cortam os nomes:** "A fa…", "Faze…", "Ent…", "Acei…". No celular, as quatro abas não cabem com o número ao lado. Talvez só o número com um ícone, ou a aba rolando.
2. **Os botões da prancheta ficam fora da folha:** o "Fechar" e o "Pôr no quadro" ficam embaixo da prancheta, e o "Pôr no quadro" encosta na borda da tela de 874 px. Num celular mais baixo, ele pode ficar sob a barra do navegador.
3. **O menu do próprio gerente diz "Nada a fazer aqui."** na cadeira da reunião: no toque, o menu do avatar é o caminho para as ações dele, e vazio ele não ensina nada.

## A conferir com os aparelhos (a parte 4)

- a autoridade com as restrições de nome no iPhone e no iPad (o risco do plano, §12) e no Android;
- o toque longo no Safari de verdade (a lupa, a vibração, o arrasto da câmera);
- o teclado virtual sobre a prancheta;
- a troca de versão no meio de uma partida no tablet (a tela reconecta sozinha?);
- o `SameSite=Strict` num link aberto do Telegram.
