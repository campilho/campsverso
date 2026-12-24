# Desenho da Mei — ficha-na-tela

## O que eu faria
- **Retrato vira botão**: em `retro/frame.ts`, o `div.retro-face` dos avatares (nunca `chip.robot`) vira `<button>` com `aria-label` `Ver a ficha ${ofName(id, name)}` e `aria-haspopup="dialog"`; nova ação `ficha(id)` em `FrameActions` (o monitorzinho do dev fica irmão).
- **Janela `FichaDialog`** (`<dialog>` + `retroWindow`, como `FosDialog`): título "Ficha do Tiago"/"Ficha da Lívia", "Fechar", Esc nativo, `keydown` com `stopPropagation`; no `close`, foca de novo o retrato pelo id.
- **Abas por papel** (`welcome.person.role`; o welcome não traz `fichas`): convidado → "A ficha"; jogador → + "As instruções"; proprietário/operador → + "As memórias"; sem login, as três. Aba proibida não nasce nem é pedida. ARIA no padrão do `board.ts`: tablist/tab/tabpanel, `aria-selected`, `aria-controls`, `tabIndex` 0/-1, setas e Home/End.
- **Sob demanda** (`FichaClient`, `fetch` injetável): `/fichas/{id}` ao abrir; `/instrucoes` e `/memorias` só ao abrir a aba, sem `dia` (o gateway usa o dia do mundo). Nada nas atualizações; contador de turno descarta resposta atrasada; "Tentar de novo" refaz só a aba.
- **Texto, nunca HTML**: "A ficha" mostra só campos presentes (nome, papel, funções, mente, mãos com sistema/modelo/esforço/planejar, plantão, permissões, limites; cartão e alçada só se vierem). "As instruções": uma seção por `parts` (`name`, `text` em `pre-wrap`); 404 → "A mente ainda não publicou as instruções."; rede/5xx → "A mente não respondeu." + "Tentar de novo". "As memórias": Crenças (`Math.round(confidence*100)%` e "retirada" se `retracted`), Anotações, Episódios e Última reflexão; vazia → "Nada por aqui."; 503/rede → o mesmo erro. Falha da ficha: explica e dá "Tentar de novo".
- **Celular**: moldura das demais janelas, abas com `flex-wrap`, textos com `overflow-wrap: anywhere`, só rolagem vertical a 390 px.

## Arquivos que tocaria
Em `apps/ui/`:
- `src/retro/frame.ts` — retrato botão e `FrameActions.ficha`.
- `src/retro/ficha.ts` (novo) — papel → abas, cliente e funções puras.
- `src/retro/fichadialog.ts` (novo) — janela, abas e estados.
- `src/main.ts` — abrir com estado e papel.
- `src/retro/retro.css` — janela, abas e celular.
- `src/retro/ficha.test.ts` e `e2e/ficha.spec.ts` (novos).

## Riscos
- O welcome não expõe `fichas`: o mapa pode divergir de `config/papeis.yaml`; a guarda é do gateway — 403 é "sem permissão", não "não respondeu".
- `renderChips` recria os retratos: o foco volta pelo id, não pelo nó.
- 404 (não publicou) ≠ 503 (não respondeu) ≠ rede; o vigia não tem mente.
- Conteúdo grande (500 itens; 60 mil caracteres) pede altura máxima com rolagem interna.
- Vitest sem DOM: a lógica fica em `ficha.ts`; a janela depende do e2e.

## O que deixaria de fora
- Editar ficha, instruções ou memórias; outro dia; memória das mãos.
- Servidor, contratos e papéis (inclusive `fichas` no welcome).
- Markdown do cartão e realce das instruções.
- Ficha de robô; atualização ao vivo das abas abertas.
