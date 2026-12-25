# Desenho — A ficha de cada pessoa, na tela (Lívia)

## 1. O que eu faria na parte que conheço

Seguiria em `apps/ui` o padrão do FOS 9000 (`fos/` + `retro/fos.ts`): API, modelo puro e modal, começando pelos testes.

- **API (`src/ficha/api.ts`):** `FichaClient` com `fetch` injetável para `GET /fichas/{id}`, `/instrucoes` e `/memorias`. Em `/instrucoes`, `404` vira vazio ("A mente ainda não publicou as instruções."); rede/`5xx` (e `503` em `/memorias`) vira "A mente não respondeu." com "Tentar de novo". Erro em `/fichas/{id}` explica a falha com "Tentar de novo".
- **Modelo (`src/ficha/model.ts`):** `tabsFor(role)` via `welcome.person?.role` (`guest`: ficha; `player`: +instruções; `owner`/`operator`/`undefined`: as três). Formatadores puros de `DataFichaV1` (omite ausentes; `hands.plan`, `mind.decision`, `on_call`, `permissions`, `limits`, `card`/`authority`), `CognitionInstructionsPublishedV1` (`parts[]`) e `LiveMemoriesV1` ("Crenças" com `%` e "retirada", "Anotações", "Episódios", "Última reflexão"; "Nada por aqui." se vazia). Rótulos via `ofName()`.
- **Retrato (`src/retro/frame.ts`):** em `face(chip)`, `<button class="retro-face" data-ficha-id="...">` ("Ver a ficha …") só para `!chip.robot` (robô fica `<div>`), via `FrameActions.ficha(id)`; expor `focusPortrait(id)`.
- **Modal (`src/retro/ficha.ts` + `ficha.css`):** `<dialog class="retro-dialog">` com `retroWindow()` ("Fechar", Esc, `keydown` com `stopPropagation()` travando setas do gerente). Abas ARIA (`tablist`/`tab`/`tabpanel`, setas/`Home`/`End`). Pedir `/instrucoes` e `/memorias` só ao abrir a aba permitida, com `turn` contra corrida. Só `el()`/`textContent`; 390 px sem rolagem horizontal.
- **Testes:** Vitest (`ficha.test.ts`, `retro.test.ts`) e Playwright (papéis, ARIA, foco, setas, 390 px).

## 2. Arquivos que tocaria

- **Novos (`apps/ui/`):** `src/ficha/{api,model}.ts`, `src/retro/ficha.{ts,css}`, `src/ficha.test.ts`.
- **Editados (`apps/ui/`):** `src/retro/{frame.ts,retro.css}`, `src/main.ts`, `src/retro.test.ts`, `e2e/pessoas.spec.ts` (ou spec em `e2e/`), `vite.config.ts` (proxy `/fichas`).

## 3. Riscos que vejo

- **Foco:** `renderChips()` usa `people.replaceChildren(...)`; ao fechar, restaurar foco via `frame.focusPortrait(id)`.
- **HTTP:** distinguir `404` em `/instrucoes` (não publicado) de `503`/rede (sem resposta).
- **Chip e 390 px:** zerar borda/padding de `button.retro-face` para não afetar `fitChips()`; `min-width: 0` e `overflow-wrap: anywhere`/`pre-wrap`.
- **Papel e corrida:** `welcome.person` traz `role` (não `fichas`); alinhar `tabsFor` a `config/papeis.yaml` para não pedir aba proibida e usar `turn`.

## 4. O que deixaria de fora

- Mudar servidor, contratos, `config/papeis.yaml` ou permissões (`realtime_fastapi.py` já filtra `card`/`authority`).
- Editar ficha, instruções ou memórias, ou salvar dados.
- Outro dia (`?dia=`), memória das mãos ou renderizar Markdown/HTML.
