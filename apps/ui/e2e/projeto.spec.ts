/** O projeto na tela (o M37, ADR-0108), num demo só dele: o proprietário pede um projeto, os devs
 * perguntam na reunião, ele responde, põe o teto, e o pedido do plano vai para o mural. O demo não
 * tem o GitHub, e o plano só chega por ele: a segunda parte, do plano para a frente, é um mundo
 * montado, que o teste põe na mensagem de boas-vindas do gateway. */
import { expect, test, type Page } from "@playwright/test";

import { SHOTS, startClock } from "./tela.ts";

/** Nada passa da largura da janela, e nenhum nome de aba ou de botão sai cortado. */
async function fits(page: Page, where: string): Promise<void> {
  const cut = await page.locator(where).evaluate((root) =>
    [...root.querySelectorAll<HTMLElement>("[role=tab], button, .project-steps li, .mural-summary b")]
      .filter((node) => node.offsetParent !== null && node.scrollWidth > node.clientWidth + 1)
      .map((node) => `${node.className}: ${node.textContent}`),
  );
  expect(cut).toEqual([]);
  expect(await page.locator(where).evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(1);
}

/** A janela dos comandos abre por cima da sala na primeira vez de cada página. */
async function dismissHelp(page: Page): Promise<void> {
  await expect(page.locator(".retro-card.dev, .phone-face").first()).toBeAttached({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
}

test("um projeto nasce do pedido, passa pela reunião e pelos limites, e o plano vai ao mural", async ({ page }) => {
  test.setTimeout(420_000);
  await page.goto("/?assumir=1");
  await startClock(page);
  await page.getByRole("button", { name: "72×", exact: true }).click();
  const board = page.locator(".retro-board");
  await expect(board).toContainText("Quadro dos pedidos");
  await expect(page.locator(".retro-top-project")).toBeHidden(); // sem projeto, nem chip nem chave
  await expect(board.locator(".mural-key")).toBeHidden();

  // O pedido, em dois passos: o que se espera, e quem vai à reunião.
  await page.getByRole("button", { name: "Projeto", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: /^Projeto/ });
  const next = dialog.getByRole("button", { name: "Próximo: quem vai à reunião" });
  await expect(next).toBeDisabled();
  await dialog.getByRole("textbox", { name: "O título" }).fill("O diário da sala");
  await expect(dialog.getByRole("textbox", { name: /O nome do ramo/ })).toHaveValue("o-diario-da-sala");
  await dialog.getByRole("textbox", { name: "O que você espera" }).fill("Quero ler, no fim do dia, o que cada um fez na sala.");
  await expect(next).toBeEnabled();
  await page.screenshot({ path: `${SHOTS}/projeto-1-pedido.png` });
  await fits(page, ".retro-project-dialog");
  await next.click();
  await expect(dialog.getByRole("checkbox")).toHaveCount(3);
  await page.screenshot({ path: `${SHOTS}/projeto-2-quem.png` });
  await dialog.getByRole("button", { name: "Abrir e chamar a reunião" }).click();
  await expect(dialog).toContainText("O gerente está indo ao quadro");

  // A reunião: os três falam, e a primeira pergunta abre na janela.
  const question = dialog.locator(".project-question").first();
  await expect(question).toBeVisible({ timeout: 180_000 });
  await expect(dialog.locator(".project-speech").first()).toContainText("Tenho uma pergunta antes do plano.");
  await expect(page.locator(".retro-top-project")).toHaveClass(/waiting/);
  await page.screenshot({ path: `${SHOTS}/projeto-3-pergunta.png` });
  await fits(page, ".retro-project-dialog");
  // O que se escreve fica, mesmo com a janela se refazendo a cada fala da reunião.
  const said = question.getByRole("textbox");
  await said.fill("E quem eu convidar.");
  await page.waitForTimeout(1500);
  await expect(said).toHaveValue("E quem eu convidar.");
  const first = await question.getAttribute("data-question");
  await question.getByRole("button", { name: /^Responder/ }).click();
  await expect(dialog.locator(`[data-question="${first ?? ""}"]`)).toBeHidden({ timeout: 30_000 });
  // As outras, uma delegada e uma pulada.
  for (const how of ["Decidam vocês", "Pular"]) {
    const open = dialog.locator(".project-question").first();
    await expect(open).toBeVisible({ timeout: 120_000 });
    const id = await open.getAttribute("data-question");
    await open.getByRole("button", { name: how }).click();
    await expect(dialog.locator(`[data-question="${id ?? ""}"]`)).toBeHidden({ timeout: 30_000 });
  }

  // Os limites: a especificação ao lado, o teto já com a sugestão.
  const budget = dialog.getByRole("spinbutton", { name: "O teto, em dólares" });
  await expect(budget).toBeVisible({ timeout: 180_000 });
  await expect(dialog).toContainText("A especificação");
  expect(Number(await budget.inputValue())).toBeGreaterThan(0);
  await page.screenshot({ path: `${SHOTS}/projeto-4-limites.png` });
  await budget.fill("15");
  await dialog.getByRole("button", { name: "Planejar" }).click();
  // O passo que não pede nada: os desenhos que chegaram e um "Fechar" (a ADR-0112).
  await expect(dialog.locator(".project-waiting")).toContainText(/Desenhos: \d de 3/, { timeout: 120_000 });
  await dialog.locator(".retro-about-buttons").getByRole("button", { name: "Fechar" }).click();

  // O mural: a chave, as três abas, o desenho de cada um dos três e o plano, que espera por eles (o M38).
  await expect(board.getByRole("tab", { name: "Projeto", exact: true })).toHaveAttribute("aria-selected", "true");
  await expect(board.getByRole("tab", { name: "Plano, 4" })).toBeVisible();
  await expect(board.locator(".mural-task")).toHaveCount(4);
  await expect(board.getByRole("heading", { name: /^O desenho/ })).toBeVisible();
  await expect(board.getByRole("button", { name: /^Tarefa 4: O plano: .*espera a #1, #2, #3/ })).toBeVisible();
  await board.getByRole("tab", { name: "Pessoas, 3" }).click();
  await expect(board.locator(".mural-person")).toHaveCount(3);
  await board.getByRole("tab", { name: /^Pedidos soltos/ }).click();
  await expect(page.getByRole("button", { name: "Escrever pedido" })).toBeVisible();
  await fits(page, ".retro-board"); // as quatro ripas, com o nome inteiro
});

const PROJECT = "projeto-diario";
const SPEC = {
  objective: "Ler, no fim do dia, o que cada um fez na sala.",
  stories: [
    { id: "h1", title: "Abrir o diário do dia", priority: 1, criteria: ["O botão abre a lista do dia.", "Sem nada no dia, a tela diz isso."] },
    { id: "h2", title: "Escolher outro dia", priority: 2, criteria: ["A seta volta um dia."] },
    { id: "h3", title: "Guardar em PDF", priority: 3, criteria: ["O arquivo sai com a data."] },
  ],
  out_of_scope: ["Editar o diário"],
  open: ["Quantos dias ficam guardados?"],
};

/** Um mundo com o projeto adiante: as entidades entram nas boas-vindas, e o resto é o demo. */
async function staged(page: Page, state: "planejando" | "em_andamento", meeting: Record<string, unknown> = {}, ciMinutes?: number): Promise<void> {
  const going = state === "em_andamento";
  const head = "a".repeat(40);
  const items = [
    ["A base", "Guardar os fatos do dia", "P", "programar", "h1", ""],
    ["A base", "A rota do diário", "M", "programar", "h1", "tarefa-1"],
    ["A tela", "A janela com a lista", "M", "tela", "h1", "tarefa-2"],
    ["A tela", "As setas de trocar de dia, com o teclado e o leitor de tela", "P", "tela", "h2", "tarefa-3"],
    ["O acabamento", "O roteiro de teste no navegador", "P", "testar", "h1 h2", "tarefa-3 tarefa-4"],
  ] as const;
  const states = ["aceito", "entregue", "fazendo", "a_fazer", "a_fazer"];
  const owners = ["tiago", "kenji", "livia", undefined, undefined];
  const entities: Record<string, unknown> = {
    [PROJECT]: {
      kind: "project",
      display_name: "O diário da sala",
      attributes: {
        titulo: "O diário da sala", requisito: "Quero ler, no fim do dia, o que cada um fez.", modelo: "funcionalidade", itens: "quem_usa caminho aceite",
        estado: state, teto: 25, fora_do_expediente: false, ramo: "projeto/diario", pedido_plano: 1, plano: 1, plano_resumo: "Primeiro os fatos, depois a tela.",
        especificacao: JSON.stringify(SPEC), espec_por: "tiago", previsao: JSON.stringify({ tickets: 5, usd: 7.5, minutes: 75, suggested_usd: 18, plan: true }),
        ...(going ? { topo: head, homologado_topo: head } : {}),
      },
    },
    "reuniao-001": {
      kind: "meeting",
      display_name: "A reunião de abertura",
      attributes: { numero: 1, tipo: "abertura", projeto: PROJECT, pauta: "O diário da sala", convidados: "kenji livia tiago", presentes: "kenji livia tiago", falaram: "kenji livia tiago", estado: "encerrada", rodada: 1, rodadas: 2, motivo: "completa", tick: 400, dia: 1, ...meeting },
    },
    "fala-001-01": { kind: "meeting_speech", display_name: "Fala", attributes: { reuniao: "reuniao-001", ordem: 1, quem: "livia", rodada: 1, texto: "Falta saber quem vai ler.", tick: 420 } },
    "pergunta-001": {
      kind: "question",
      display_name: "Quem vai ler?",
      attributes: { numero: 1, projeto: PROJECT, reuniao: "reuniao-001", item: "quem_usa", pergunta: "Quem vai ler?", porque: "Muda o acesso.", opcoes: "Só eu\nTodos", recomendada: 1, quem: "livia", estado: "resolvida", como: "opcao", opcao: 1, resposta: "Só eu" },
    },
    "pedido-001": { kind: "ticket", display_name: "O plano", attributes: { numero: 1, titulo: "Planejar: O diário da sala", descricao: "Escrever o plano.", aceite: "O plano válido.", tamanho: "M", estado: going ? "aceito" : "entregue", projeto: PROJECT, funcao: "planejar", dono: "tiago" } },
  };
  items.forEach(([phase, title, size, fn, stories, depends], i) => {
    const n = i + 1;
    entities[`plano-001-0${String(n)}`] = {
      kind: "plan_item",
      display_name: title,
      attributes: { projeto: PROJECT, ordem: n, chave: `tarefa-${String(n)}`, titulo: title, descricao: "O que fazer, em duas linhas.", aceite: "Os testes passam.", tamanho: size, funcao: fn, depende: depends, fase: phase, historias: stories, ...(n === 1 ? { alcada: "contracts/" } : {}) },
    };
    if (going) {
      const owner = owners[i];
      entities[`pedido-00${String(n + 1)}`] = {
        kind: "ticket",
        display_name: title,
        attributes: {
          numero: n + 1, titulo: title, descricao: "O que fazer, em duas linhas.", aceite: "Os testes passam.", tamanho: size, estado: states[i], projeto: PROJECT, funcao: fn, fase: phase, historias: stories,
          ...(n > 1 ? { depende: String(n) } : {}),
          ...(owner === undefined ? {} : { dono: owner }),
          ...(n === 2 ? { pr: 41, pr_url: "https://github.com/exemplo/exemplo/pull/41", pr_estado: "aberto", pr_ci: "success", pr_topo: head, revisao_topo: head, revisao_graves: 0, voltas: 1, comentario: "Falta o dia vazio." } : {}),
        },
      };
    }
  });
  await page.routeWebSocket(/\/ws/, (ws) => {
    const server = ws.connectToServer();
    ws.onMessage((message) => { server.send(message); });
    server.onMessage((message) => {
      const said = JSON.parse(String(message)) as { type: string; build?: unknown; state?: { tick: number; entities: Record<string, unknown>; costs?: unknown }; patch?: { entities?: Record<string, unknown> } };
      if (said.type === "campsverso.realtime.welcome.v1" && said.state !== undefined) {
        Object.assign(said.state.entities, entities);
        said.build = { commit: "3c8a8bd", date: "2026-12-25" }; // a placa da parede, como no escritório vivo
        const delivered = entities["pedido-003"] as { attributes: Record<string, unknown> } | undefined;
        if (ciMinutes !== undefined && delivered !== undefined) {
          Object.assign(delivered.attributes, { pr_ci: "pending", pr_ci_desde: said.state.tick - ciMinutes * 240 }); // ticks de 250 ms
        }
        if (typeof meeting.vez === "string") {
          // Quem fala, na sala de reunião; a página pode abrir antes de o dev nascer no mundo.
          const speaker = meeting.vez;
          const born = said.state.entities[speaker] ?? { entity_id: speaker, kind: "avatar", display_name: "Lívia", attributes: { papel: "dev", funcoes: "programar" } };
          said.state.entities[speaker] = { ...born, position: { x: 20, y: 5 } };
        }
        said.state.costs = { guard: { alive: true, limits: { usd_per_sim_day: 10, usd_total: 30 }, spent_total_usd: 9, exceeded: [], projects: { [PROJECT]: { spent_usd: 9.4, limit_usd: 25 } } } };
        ws.send(JSON.stringify(said));
        return;
      }
      // O demo segue vivo, com o projeto do primeiro teste, e os ids são os mesmos: quando o dev pega
      // ou entrega o pedido-001 de lá, a mudança não pode cair por cima do montado.
      const changed = said.patch?.entities;
      if (changed !== undefined && Object.keys(changed).some((id) => id in entities)) {
        const others = Object.entries(changed).filter(([id]) => !(id in entities));
        ws.send(JSON.stringify({ ...said, patch: { ...said.patch, entities: Object.fromEntries(others) } }));
        return;
      }
      ws.send(message);
    });
  });
}

test("o plano chega por fases, com o que falta cobrir e a alçada, antes do botão de aprovar", async ({ page }) => {
  await staged(page, "planejando");
  await page.goto("/?assumir=1");
  await startClock(page);
  await page.locator(".retro-top-project").click();
  const dialog = page.getByRole("dialog", { name: "Projeto · O diário da sala" });
  await expect(dialog.locator(".project-task")).toHaveCount(5);
  await expect(dialog.locator(".project-phase")).toHaveText(["A base", "A tela", "O acabamento"]);
  await expect(dialog).toContainText("Sem tarefa: H3");
  await expect(dialog).toContainText("Aprovar dá alçada para mexer em: contracts/");
  await expect(dialog.getByRole("button", { name: "Aprovar e pôr no mural" })).toBeEnabled();
  await expect(dialog.locator(".project-numbers")).toContainText("~US$ 16,90"); // 9,40 gastos e 5 tarefas
  await page.screenshot({ path: `${SHOTS}/projeto-5-plano.png` });
  await fits(page, ".retro-project-dialog");
});

test("com o plano andando: o mural, as pessoas, a tarefa, a visão geral e as atas", async ({ page }) => {
  await staged(page, "em_andamento");
  for (const width of [1288, 1456, 1920]) {
    await page.setViewportSize({ width, height: width === 1288 ? 805 : 1000 });
    await page.goto("/?view=player");
    const board = page.locator(".retro-board");
    await dismissHelp(page);
    await expect(board.locator(".mural-task")).toHaveCount(6, { timeout: 45_000 });
    await fits(page, ".retro-board");
    await expect(page.locator(".retro-top-project")).toContainText("2/6");
    await page.screenshot({ path: `${SHOTS}/projeto-6-mural-${String(width)}.png` });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);
  }
  const board = page.locator(".retro-board");
  await board.getByRole("tab", { name: "Pessoas, 3" }).click();
  await expect(board.locator(".mural-person", { hasText: "Lívia" })).toContainText("#4 A janela com a lista");
  await page.screenshot({ path: `${SHOTS}/projeto-7-pessoas.png` });
  await board.getByRole("tab", { name: "Quadro, 6" }).click();
  await expect(board.getByRole("heading", { name: "A fazer, 2 pedidos" })).toBeVisible();
  await page.screenshot({ path: `${SHOTS}/projeto-7-quadro.png` });
  await board.getByRole("tab", { name: "Plano, 6" }).click();

  // A tarefa: o caminho pelas travas, e a ficha a um clique.
  await board.getByRole("button", { name: /^Tarefa 3: A rota do diário/ }).click();
  const task = page.getByRole("dialog", { name: "A tarefa · #3" });
  await expect(task.locator(".task-stops li")).toHaveCount(6);
  await expect(task).toContainText("espera o gerente");
  await page.screenshot({ path: `${SHOTS}/projeto-8-tarefa.png` });
  await task.getByRole("button", { name: "Fechar" }).click();

  // A janela: a visão geral, as atas e a especificação.
  await page.locator(".retro-top-project").click();
  const dialog = page.getByRole("dialog", { name: "Projeto · O diário da sala" });
  await expect(dialog).toContainText("2 de 6");
  await expect(dialog.locator(".project-table tbody tr")).toHaveCount(3);
  await page.screenshot({ path: `${SHOTS}/projeto-9-visao.png` });
  await dialog.getByRole("tab", { name: "Reuniões" }).click();
  await expect(dialog).toContainText("Falta saber quem vai ler.");
  await dialog.getByRole("tab", { name: "Especificação" }).click();
  await expect(dialog).toContainText("Guardar em PDF");
  await page.screenshot({ path: `${SHOTS}/projeto-10-especificacao.png` });
});

test("o proprietário fora do gerente aprova o plano, e a tela assume por ele", async ({ page }) => {
  await staged(page, "planejando");
  await page.goto("/?view=player");
  await dismissHelp(page);
  const release = page.getByRole("button", { name: "Soltar o gerente" });
  if (await release.isVisible()) {
    await release.click(); // o teste de antes deixou o gerente assumido
    await expect(release).toBeHidden({ timeout: 45_000 });
  }
  await page.locator(".retro-top-project").click();
  const dialog = page.getByRole("dialog", { name: "Projeto · O diário da sala" });
  const approve = dialog.getByRole("button", { name: "Assumir o gerente e aprovar" });
  await expect(approve).toBeEnabled();
  await expect(dialog.getByRole("button", { name: "Arquivar o projeto" })).toBeHidden(); // isso pede o gerente
  await page.screenshot({ path: `${SHOTS}/projeto-15-aprovar.png` });
  await approve.click();
  await expect(dialog.getByRole("button", { name: "O gerente está indo ao quadro…" })).toBeVisible();
  await expect(release).toBeAttached({ timeout: 45_000 });
});

test("a conversa cobre o mural, e só ele, e o CI diz há quanto tempo roda", async ({ page }) => {
  await staged(page, "em_andamento", {}, 8);
  await page.goto("/?view=player");
  await dismissHelp(page);
  const board = page.locator(".retro-board");
  await expect(board.locator(".mural-task")).toHaveCount(6, { timeout: 45_000 });
  await expect(board.getByRole("button", { name: /^Tarefa 3: / })).toContainText(/CI há \d+ min/);
  const talk = page.locator(".retro-talk");
  await page.locator(".retro-counter .talk-square").click();
  await page.waitForTimeout(500); // a transição
  for (const height of [900, 805]) {
    await page.setViewportSize({ width: 1300, height });
    const [column, box, mural] = await Promise.all([page.locator(".retro-right").boundingBox(), talk.boundingBox(), board.boundingBox()]);
    expect(box).toEqual(column); // o painel é a coluna inteira: a sala e a barra ficam à vista
    expect(mural?.height ?? 0).toBeGreaterThanOrEqual((column?.height ?? 0) - 1); // e o quadro também a ocupa inteira
  }
  await page.screenshot({ path: `${SHOTS}/projeto-16-conversa.png` });
  await page.keyboard.press("Escape");
  await expect(talk).toBeHidden();
  await board.getByRole("tab", { name: "Quadro, 6" }).click();
  await expect(board.getByRole("list", { name: "Entregue, 1 pedido" }).locator(".board-stub-text")).toHaveText(/^CI há \d+ min$/);
  await page.screenshot({ path: `${SHOTS}/projeto-17-ci.png` });
});

test("o quadro: quem anda fica no alto, as ripas não saem da vista, e o aceito fica no pé", async ({ page }) => {
  // Os dois casos do desenho (briefing-tela-6.md, §10): 11 aceitos e um em "Fazendo"; e a fila comprida.
  const people = ["tiago", "kenji", "livia"];
  const ticket = (n: number, state: string, title: string): Record<string, unknown> => ({
    kind: "ticket",
    display_name: title,
    attributes: { numero: n, titulo: title, descricao: "O que fazer.", aceite: "Os testes passam.", tamanho: "P", estado: state, ...(state === "a_fazer" ? {} : { dono: people[n % 3] }) },
  });
  let queue = 0;
  await page.routeWebSocket(/\/ws/, (ws) => {
    const server = ws.connectToServer();
    ws.onMessage((message) => { server.send(message); });
    server.onMessage((message) => {
      const said = JSON.parse(String(message)) as { type: string; state?: { entities: Record<string, unknown> } };
      if (said.type === "campsverso.realtime.welcome.v1" && said.state !== undefined) {
        for (let i = 1; i <= 12 + queue; i++) {
          const n = 100 + i; // o mundo destes testes já tem os seus pedidos
          said.state.entities[`pedido-${String(n)}`] = ticket(n, i <= 11 ? "aceito" : i === 12 ? "fazendo" : "a_fazer", `O pedido de número ${String(n)}, com um título de duas linhas`);
        }
      }
      ws.send(JSON.stringify(said));
    });
  });
  const board = page.locator(".retro-board");
  const strips = board.locator(".board-strip");
  const accepted = board.locator(".board-accepted");
  // O mundo já tem o projeto dos outros testes: o quadro dos soltos é o outro lado da chave.
  const open = async (): Promise<void> => {
    await page.goto("/?view=player");
    await dismissHelp(page);
    await expect(board.locator(".mural-key, .retro-board-summary").locator("visible=true").first()).toBeVisible({ timeout: 45_000 });
    const loose = board.getByRole("tab", { name: /^Pedidos soltos/ });
    if (await loose.isVisible()) {
      await loose.click();
    }
  };
  const hidden = (): Promise<number> => accepted.evaluate((list) => list.scrollHeight - list.clientHeight);
  await page.setViewportSize({ width: 1456, height: 816 });
  await open();
  await expect(strips).toHaveCount(4, { timeout: 45_000 });
  await expect(strips.first()).toHaveAccessibleName("Fazendo, 1 pedido");
  await expect(accepted.getByRole("button")).toHaveCount(11);
  await expect(accepted.getByRole("button").first()).toHaveAccessibleName(/^Pedido 111: /); // o mais novo em cima
  expect(await hidden()).toBe(0);
  await page.screenshot({ path: `${SHOTS}/quadro-1-onze-aceitos.png` });

  queue = 14;
  for (const [width, height] of [[1456, 816], [1180, 820]] as const) {
    await page.setViewportSize({ width, height });
    await open();
    await expect(board.getByRole("list", { name: "A fazer, 14 pedidos" })).toBeVisible({ timeout: 45_000 });
    for (const at of ["o começo", "o fim"]) {
      const scroller = board.locator(".board-queue");
      await scroller.evaluate((node, end) => { node.scrollTop = end ? node.scrollHeight : 0; }, at === "o fim");
      await page.waitForTimeout(100);
      // Cada ripa inteira à vista: o que está no meio dela, na tela, é ela mesma. A busca e a conta vão
      // numa chamada só: o quadro se redesenha a cada minuto do mundo, e uma ripa antiga não está mais lá.
      const seen = await board.evaluate((root) => [...root.querySelectorAll(".board-strip")].map((node) => {
        const box = node.getBoundingClientRect();
        return node.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2));
      }));
      expect(seen, `${String(width)}, ${at}`).toEqual([true, true, true, true]);
    }
    expect(await hidden()).toBeGreaterThan(0); // o aceito cede o lugar às fichas, e rola por dentro
    await fits(page, ".retro-board");
    await page.screenshot({ path: `${SHOTS}/quadro-2-fila-${String(width)}.png` });
  }
  // No iPad em pé, as quatro ripas ficam lado a lado, e cada lista rola sozinha.
  await page.setViewportSize({ width: 820, height: 1180 });
  const tops = await board.evaluate((root) => [...root.querySelectorAll(".board-strip")].map((node) => { const box = node.getBoundingClientRect(); return [Math.round(box.top), Math.round(box.width)]; }));
  expect(tops).toHaveLength(4);
  expect(new Set(tops.map(String)).size).toBe(1);
  const queued = board.locator(".board-cards.a_fazer");
  expect(await queued.evaluate((node) => node.scrollHeight - node.clientHeight)).toBeGreaterThan(0);
  await fits(page, ".retro-board");
  await page.screenshot({ path: `${SHOTS}/quadro-3-colunas.png` });
  // No celular, quem rola é a página: os rostos ficam no alto, embaixo da barra de cima, e o pé, no fim.
  await page.setViewportSize({ width: 402, height: 874 });
  await page.evaluate(() => { window.scrollTo(0, 900); });
  const [bar, faces, foot] = await Promise.all([".retro-top", ".phone-faces", ".phone-foot"].map((where) => page.locator(where).boundingBox()));
  expect([bar?.y, faces?.y]).toEqual([0, bar?.height]);
  expect([foot?.height, (foot?.y ?? 0) + (foot?.height ?? 0)]).toEqual([74, 874]);
  await fits(page, ".retro-board");
  await page.screenshot({ path: `${SHOTS}/quadro-4-celular.png` });
  await page.setViewportSize({ width: 820, height: 1180 });
  // Pelo teclado, a ficha em foco não fica embaixo das ripas; o Enter abre, e o foco volta para ela.
  const last = board.getByRole("button", { name: /^Pedido 113: / });
  await last.focus();
  await page.waitForTimeout(100);
  expect(await last.evaluate((node) => {
    const box = node.getBoundingClientRect();
    return node.contains(document.elementFromPoint(box.left + 20, box.top + 4));
  })).toBe(true);
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog", { name: "Pedido #113" })).toBeVisible();
});

test("a reunião na sala: o placar, a placa das rodadas, a vez e a fala no mapa", async ({ page }) => {
  await staged(page, "em_andamento", { estado: "andamento", rodada: 2, rodadas: 2, vez: "livia" });
  await page.setViewportSize({ width: 1456, height: 1000 });
  await page.goto("/?view=player");
  await dismissHelp(page);
  await expect(page.locator(".retro-top-project")).toBeVisible({ timeout: 45_000 });
  await expect.poll(async () => await page.evaluate(() => (window as unknown as { campsverso: { wall(): unknown } }).campsverso.wall())).toEqual({ score: 1, rounds: 3, turn: "livia" });
  await page.getByRole("button", { name: "Mapa inteiro" }).click();
  await page.screenshot({ path: `${SHOTS}/projeto-14-mapa.png` });
});

test("no celular, o mural e a janela do projeto cabem na largura", async ({ page }) => {
  await page.setViewportSize({ width: 402, height: 874 });
  await staged(page, "em_andamento");
  await page.goto("/?view=player");
  await dismissHelp(page);
  await expect(page.locator(".mural-task")).toHaveCount(6);
  await page.screenshot({ path: `${SHOTS}/projeto-11-celular-mural.png` });
  await fits(page, ".retro-board");
  await page.locator(".mural-task").nth(2).click();
  const task = page.getByRole("dialog", { name: /^A tarefa/ });
  await page.screenshot({ path: `${SHOTS}/projeto-12-celular-tarefa.png` });
  expect(await task.evaluate((d) => d.scrollWidth - d.clientWidth)).toBe(0);
  await task.getByRole("button", { name: "Fechar" }).click();
  // O aceito é a última ripa, fechada: o toque nela mostra a lista.
  await page.getByRole("tab", { name: /^Quadro, / }).click();
  const fold = page.getByRole("button", { name: /^Aceito, / });
  await expect(page.locator(".board-accepted")).toBeHidden();
  await fold.click();
  await expect(fold).toHaveAttribute("aria-expanded", "true");
  await expect(page.locator(".board-accepted")).toBeVisible();
  await expect(page.locator(".retro-board-summary")).toHaveText(/^\d+ fazendo · \d+ entregues? · \d+ a fazer · \d+ aceitos?$/);
  await page.getByRole("button", { name: "Abrir", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: /^Projeto/ });
  await page.screenshot({ path: `${SHOTS}/projeto-13-celular-janela.png` });
  expect(await dialog.evaluate((d) => d.scrollWidth - d.clientWidth)).toBe(0);
});
