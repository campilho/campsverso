# O desenho do Tiago

## O que eu faria

Uma janela só de leitura, em três peças:

1. **Os dados** (`src/ficha/`): um cliente das três rotas, com o `fetch` injetado como no `FosClient`, e funções puras: as abas de cada papel, as linhas da ficha, a porcentagem, o nome de cada conversa. O 404 das instruções é "ainda não publicou"; o 503, a rede e o resto são "não respondeu".
2. **A janela** (`FichaDialog`): `<dialog>` com a `retroWindow`, montada a cada abertura, porque o título muda. As abas seguem a ARIA: `tablist`, `tab`, `tabpanel`, setas, Home e End. Cada aba pede o dado ao abrir. Cada pedido leva um número, como o `turn` do FOS: a resposta velha, de outra pessoa ou aba, não pinta nada.
3. **O retrato**: em `frame.ts`, o rosto de quem não é robô vira botão, com o `ofName`, e o `main.ts` liga o clique à janela.

Dividiria em três pedidos: (a) dados e testes; (b) janela e abas, depois de (a); (c) retrato, ligação no `main.ts` e e2e, depois de (b).

## Os arquivos que tocaria

Em `apps/ui`:

- novos: `src/ficha/api.ts`, `src/ficha/model.ts`, `src/ficha.test.ts`, `src/retro/fichadialog.ts`, `src/retro/ficha.css` e `e2e/ficha.spec.ts`;
- mudam: `src/retro/frame.ts`, `src/retro/retro.css` (o botão no chip), `src/main.ts`, `playwright.config.ts` (o projeto `pessoas` só casa com `pessoas.spec.ts`) e `vite.config.ts` (o proxy não tem `/fichas`).

## Os riscos que vejo

- **O foco de volta.** `renderChips` refaz os chips quando o estado muda, e o retrato guardado sai da página. Ao fechar, é preciso achar o botão pelo id da pessoa. Refazer os chips também tira o foco de quem navega pelo teclado.
- **O papel na tela.** O `welcome` traz `role`, mas não as partes da ficha. A tela repete a tabela de `config/papeis.yaml`, e as duas podem se separar; quem guarda é o servidor. Sem login, a pessoa é o proprietário local.
- **O gerente e o vigia.** A mente do gerente tem `memory: false`, e o vigia é um script: "As memórias" deve dar 503, e "A mente não respondeu." é o esperado. Convém avisar o proprietário, que vai conferir o gerente.
- **Os dados nos testes.** O demo sobe sem mente: o e2e do conteúdo precisa de respostas falsas (`page.route`). O login de teste tem proprietário, jogador e convidada; o operador fica no teste de unidade.
- **As setas.** O `keydown` anda com o gerente: a janela o segura, como as outras.
- **O celular.** Instruções de até 60.000 caracteres, com linhas longas: `pre-wrap` e `overflow-wrap: anywhere`. No chip compacto o rosto tem 22 px, pequeno para o toque.
- **HTML.** Só `textContent`, pelo `el`; o Markdown do cartão aparece como texto.

## O que deixaria de fora

- Desenhar o Markdown, buscar no texto e escolher o dia.
- Atualizar a janela sozinha ou guardar as respostas entre aberturas.
- Pôr as partes da ficha no `welcome`: resolveria a tabela repetida, mas muda o contrato.
- Trocar as abas das outras janelas pelas novas.
