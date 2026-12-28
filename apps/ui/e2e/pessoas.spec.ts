/** As pessoas e os assentos no navegador (o M33, ADR-0104): um sandbox do escritório com o login
 * ligado e as pessoas de teste do testkit (campsverso_testkit/pessoas.py). A Ana, jogadora, assume
 * o gerente; a Bia, convidada, só vê com quem ele está; o Camps, proprietário, o toma, e a Ana fica
 * sabendo. Cada pessoa num contexto próprio do navegador: um cookie de sessão cada. */
import { expect, test, type Browser, type Page } from "@playwright/test";
import type { CognitionInstructionsPublishedV1, DataFichaV1, LiveMemoriesV1, RealtimeCommandV1 } from "@campsverso/contracts";

// As senhas de teste do sandbox descartável (as mesmas de TEST_PEOPLE, no testkit).
const PEOPLE = {
  camps: "senha-de-teste-camps",
  ana: "senha-de-teste-ana",
  bia: "senha-de-teste-bia",
} as const;

async function enter(browser: Browser, login: keyof typeof PEOPLE, path: string): Promise<Page> {
  const context = await browser.newContext();
  const page = await context.newPage();
  await signIn(page, login, path);
  return page;
}

async function signIn(page: Page, login: keyof typeof PEOPLE, path: string): Promise<void> {
  await page.goto(path);
  await expect(page).toHaveURL(/\/entrar/); // sem sessão, a tela manda à entrada
  await page.getByLabel("Login").fill(login);
  await page.getByLabel("Senha").fill(PEOPLE[login]);
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page).not.toHaveURL(/\/entrar/);
}

async function dismissHelp(page: Page): Promise<void> {
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
}

test("um assento, uma pessoa por vez: a Ana assume, a Bia assiste e o Camps toma", async ({ browser }) => {
  test.setTimeout(180_000);
  const opened: Page[] = [];
  try {
    const ana = await enter(browser, "ana", "/?assumir=1");
    opened.push(ana);
    await expect(ana.locator(".hud")).toContainText("human/ana", { timeout: 45_000 });
    await dismissHelp(ana);
    await expect(ana.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled();

    const bia = await enter(browser, "bia", "/");
    opened.push(bia);
    // A convidada só assiste: o cartão do gerente diz com quem ele está e não tem botão (a tela 6).
    const seat = bia.locator(".retro-card.manager");
    await expect(seat).toContainText("com Ana", { timeout: 30_000 });
    await expect(seat).toContainText("Você só assiste");
    await expect(seat.locator(".retro-take")).toHaveCount(0);
    await expect(bia.getByRole("button", { name: "Escrever pedido" })).toBeDisabled();

    // No celular, o pé dela diz o mesmo, sem o "Pedido"; e o "Mais" não tem o FOS nem quanto se gastou.
    await bia.setViewportSize({ width: 402, height: 874 });
    const foot = bia.getByRole("navigation", { name: "A barra do escritório" });
    await expect(foot).toContainText("Você só assiste");
    await expect(foot.getByRole("button")).toHaveCount(2); // a conversa e o "Mais"
    await foot.getByRole("button", { name: "Mais" }).click();
    const more = bia.getByRole("dialog", { name: "Mais" });
    await expect(more).toContainText("convidado");
    await expect(more.getByRole("button", { name: "Sair" })).toBeEnabled();
    await expect(more.getByRole("button", { name: /FOS 9000|Soltar|Operador/ })).toHaveCount(0);
    await expect(more).not.toContainText("US$");
    await more.getByRole("button", { name: "Fechar" }).click();
    await bia.setViewportSize({ width: 1280, height: 720 });

    const camps = await enter(browser, "camps", "/");
    opened.push(camps);
    // O aviso da Ana fica seis segundos na tela: a espera por ele começa junto com o clique. Numa
    // máquina lenta, olhar depois de conferir a tela do Camps já era tarde.
    await Promise.all([
      expect(ana.getByText("Camps tomou o gerente.")).toBeVisible({ timeout: 60_000 }),
      camps.getByRole("button", { name: "Tomar o gerente" }).click({ timeout: 30_000 }),
    ]);
    await expect(camps.locator(".hud")).toContainText("human/camps", { timeout: 30_000 });
    await expect(ana.getByRole("button", { name: "O gerente está com Camps" })).toBeDisabled();
    await expect(seat).toContainText("com Camps");
  } finally {
    await Promise.all(opened.map((page) => page.context().close()));
  }
});

test("quem entrou e o Sair: cada papel com o que pode, e o Camps solta o gerente antes de sair (a tela 6)", async ({ browser }) => {
  test.setTimeout(150_000);
  const roles = [
    ["ana", "jogador", "Assume o gerente, se estiver livre. Não abre nem muda projetos."],
    ["bia", "convidado", "Só assiste: não fala, não responde e não assume."],
    ["camps", "proprietário", "Pode tudo, e toma o gerente de outra pessoa."],
  ] as const;
  for (const [login, role, may] of roles) {
    const page = await enter(browser, login, "/");
    try {
      const who = page.getByRole("button", { name: `Entrou como ${login}, ${role}` });
      await expect(who).toBeVisible({ timeout: 45_000 });
      await expect(page.getByRole("button", { name: "Operador" })).toHaveCount(login === "camps" ? 1 : 0);
      if (login === "bia") {
        await expect(page.getByRole("button", { name: /^(Assumir|Soltar|Tomar) o gerente$/ })).toHaveCount(0);
        await expect(page.locator(".retro-bar").getByRole("button", { name: /^(Convocar|Dispensar)/, disabled: false })).toHaveCount(0);
        await expect(page.getByRole("button", { name: "Escrever pedido" })).toBeDisabled();
      }
      await who.click();
      const panel = page.getByRole("dialog", { name: "Quem entrou" });
      await expect(panel).toContainText(may);
      await page.keyboard.press("Escape"); // fecha só a janelinha, e o foco volta ao botão
      await expect(panel).toBeHidden();
      await expect(who).toBeFocused();
      if (login === "camps") {
        const seat = page.getByRole("button", { name: /^(Assumir|Tomar|Soltar) o gerente$/ });
        await expect(seat).toBeEnabled();
        if ((await seat.getAttribute("aria-label")) !== "Soltar o gerente") {
          await seat.click(); // o teste de antes pode tê-lo deixado com o Camps
        }
        await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled({ timeout: 30_000 });
        await dismissHelp(page);
      }
      await who.click();
      await page.screenshot({ path: `test-results/telas/pessoas-quem-${login}.png` });
      await panel.getByRole("button", { name: login === "camps" ? "Soltar e sair" : "Sair", exact: true }).click();
      await expect(page).toHaveURL(/\/entrar/, { timeout: 20_000 });
      await page.goto("/");
      await expect(page).toHaveURL(/\/entrar/); // a sessão acabou mesmo
    } finally {
      await page.context().close();
    }
  }
  const ana = await enter(browser, "ana", "/");
  try {
    await expect(ana.getByRole("button", { name: "Assumir o gerente" })).toBeEnabled({ timeout: 45_000 }); // ficou livre
  } finally {
    await ana.context().close();
  }
});

test("soltar com um dev convocado conta antes o que acontece com cada um (a tela 6, ADR-0113)", async ({ browser }) => {
  test.setTimeout(120_000);
  const context = await browser.newContext();
  const page = await context.newPage();
  // Os devs convocados entram só na tela: o mundo do teste está no expediente, e o gerente é de verdade.
  await page.routeWebSocket(/\/ws/, (ws) => {
    const server = ws.connectToServer();
    ws.onMessage((message) => { server.send(message); });
    server.onMessage((message) => {
      const said = JSON.parse(String(message)) as { type: string; state?: { tick: number; entities: Record<string, unknown> } };
      if (said.type === "campsverso.realtime.welcome.v1" && said.state !== undefined) {
        const { tick, entities } = said.state;
        const dev = (name: string, inside: boolean): unknown => ({
          kind: "avatar",
          display_name: name,
          ...(inside ? { position: { x: 6, y: 5 } } : {}),
          attributes: { papel: "dev", convocado_por: "gerente", convocado_origem: "gerente", convocado_chega: tick, convocado_ate: tick + 24_000 },
        });
        Object.assign(entities, {
          livia: dev("Lívia", true),
          mei: dev("Mei", false),
          "pedido-112": { kind: "ticket", display_name: "O segundo conserto", attributes: { numero: 112, titulo: "O segundo conserto", estado: "fazendo", tamanho: "M", dono: "livia" } },
        });
        ws.send(JSON.stringify(said));
        return;
      }
      ws.send(message);
    });
  });
  try {
    await signIn(page, "camps", "/");
    const release = page.getByRole("button", { name: "Soltar o gerente" });
    const assume = page.getByRole("button", { name: "Assumir o gerente" });
    await expect(assume).toBeEnabled({ timeout: 45_000 });
    await assume.click();
    await expect(release).toBeEnabled({ timeout: 30_000 });
    await dismissHelp(page);
    await release.click();
    const farewell = page.getByRole("dialog", { name: "Soltar o gerente" });
    await expect(farewell).toContainText(/A Lívia termina o pedido 112 e vai embora, no máximo às \d\d:\d\d\./);
    await expect(farewell).toContainText("Mei estava a caminho e não vem mais.");
    await expect(farewell.getByRole("button", { name: "Dispensar todos agora" })).toBeEnabled();
    await expect(farewell.getByRole("button", { name: "Soltar", exact: true })).toBeFocused();
    await page.screenshot({ path: "test-results/telas/pessoas-soltar.png" });
    await page.keyboard.press("Escape"); // o Ficar
    await expect(farewell).toBeHidden();
    await expect(release).toBeEnabled();
    await release.click();
    await farewell.getByRole("button", { name: "Soltar", exact: true }).click();
    await expect(assume).toBeEnabled({ timeout: 30_000 });
  } finally {
    await context.close();
  }
});

test("o FOS 9000 por papel: a Ana propõe e não aprova, a Bia não o vê, e o Camps aprova (o M36)", async ({ browser }) => {
  test.setTimeout(120_000);
  const open = async (page: Page): Promise<ReturnType<Page["getByRole"]>> => {
    await expect(page.getByRole("button", { name: /^FOS 9000/ }).first()).toBeVisible({ timeout: 45_000 });
    await dismissHelp(page);
    await page.keyboard.press("o");
    return page.getByRole("dialog", { name: "FOS 9000" });
  };
  const post = (page: Page, body: Record<string, unknown>): Promise<number> =>
    page.evaluate(async (b) => (await fetch("/acervo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) })).status, body);

  const ana = await enter(browser, "ana", "/");
  try {
    const hers = await open(ana);
    await expect(hers.getByRole("button", { name: /^Revisão/ })).toHaveCount(0);
    expect(await post(ana, { op: "propose", title: "Feira da praça", text: "A feira é aos sábados." })).toBe(200);
    expect(await post(ana, { op: "log" })).toBe(403); // a guarda é do servidor, e não da tela
  } finally {
    await ana.context().close();
  }

  const bia = await enter(browser, "bia", "/");
  try {
    await expect(bia.locator(".retro-board")).toContainText("Quadro dos pedidos", { timeout: 45_000 });
    await expect(bia.getByRole("button", { name: /^FOS 9000/ })).toHaveCount(0);
    expect(await post(bia, { op: "items" })).toBe(403);
  } finally {
    await bia.context().close();
  }

  const camps = await enter(browser, "camps", "/");
  try {
    const his = await open(camps); // a tecla O abre em Perguntar (o adendo da ADR-0107)
    await his.getByRole("button", { name: /^Revisão/ }).click();
    const card = his.locator(".fos-review", { hasText: "Feira da praça" });
    await expect(card).toContainText("Ana");
    await card.getByRole("button", { name: "Aprovar" }).click();
    await expect(card).toHaveCount(0);
  } finally {
    await camps.context().close();
  }
});

test("os retratos abrem a ficha e recebem o foco de volta mesmo quando a barra muda de lugar", async ({ page }) => {
  // A visão do operador traz também quem está fora da sala, como o vigia durante o expediente.
  await signIn(page, "camps", "/?view=operator");
  const people = page.getByRole("list", { name: "Quem está no escritório" });
  await expect(people.getByRole("button", { name: "Ver a ficha da Lívia" })).toBeVisible({ timeout: 45_000 });
  await dismissHelp(page);
  await expect(people.getByRole("button", { name: "Ver a ficha do Camps" })).toBeVisible();
  await expect(people.getByRole("button", { name: "Ver a ficha do Vigia" })).toBeVisible();
  // Os robôs não têm ficha: a oficina é um botão só, que lista todos.
  await expect(page.getByRole("button", { name: /^A oficina: / })).toBeVisible();
  await expect(people.getByRole("button", { name: /Ver a ficha d. (Testador|Revisor)/ })).toHaveCount(0);

  const tiago = people.getByRole("button", { name: "Ver a ficha do Tiago" });
  await tiago.focus();
  await page.keyboard.press("Space");
  const his = page.getByRole("dialog", { name: "Ficha do Tiago" });
  await expect(his.getByRole("tab", { name: "A ficha", selected: true })).toBeVisible();
  const hisSheet = his.getByRole("tabpanel", { name: "A ficha" });
  await expect(hisSheet.getByText("Tiago", { exact: true })).toBeVisible();
  await expect(hisSheet.getByText("planejar, programar", { exact: true })).toBeVisible();
  await expect(hisSheet.getByText("claude-opus-5-5", { exact: true })).toBeVisible();
  await expect(hisSheet.getByText("claude_code", { exact: true })).toBeVisible();
  await expect(hisSheet.getByText("claude-opus-5-6", { exact: true })).toBeVisible();
  await expect(hisSheet.getByText("médio", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 1150, height: 900 }); // a janela muda de arranjo com a ficha aberta
  await his.getByRole("button", { name: "Fechar" }).click();
  await expect(his).toBeHidden();
  await expect(tiago).toBeFocused();

  const livia = people.getByRole("button", { name: "Ver a ficha da Lívia" });
  await livia.click();
  const hers = page.getByRole("dialog", { name: "Ficha da Lívia" });
  await expect(hers.getByRole("tab", { name: "A ficha", selected: true })).toBeVisible();
  const herSheet = hers.getByRole("tabpanel", { name: "A ficha" });
  await expect(herSheet.getByText("Lívia", { exact: true })).toBeVisible();
  await expect(herSheet.getByText("programar", { exact: true })).toBeVisible();
  await expect(herSheet.getByText("antigravity", { exact: true })).toBeVisible();
  await expect(herSheet.getByText("gemini-4-neon", { exact: true })).toBeVisible();
  await expect(herSheet.getByText("alto", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 1300, height: 900 });
  await page.keyboard.press("Escape");
  await expect(hers).toBeHidden();
  await expect(livia).toBeFocused();

  await people.getByRole("button", { name: "Ver a tela do Tiago" }).click();
  await expect(page.getByRole("dialog", { name: "Tela do Tiago" })).toBeVisible();
});

/** `strong` é quantos negritos o Markdown pôs na janela; o HTML dos dados não põe nenhum. */
async function expectFitsMobile(page: Page, dialog: ReturnType<Page["getByRole"]>, strong = 0): Promise<void> {
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(await page.evaluate(() => (window as unknown as { __xss?: unknown }).__xss)).toBeUndefined();
  await expect(dialog.locator("b, em, img, script, a")).toHaveCount(0);
  await expect(dialog.locator("strong")).toHaveCount(strong);
  const close = dialog.getByRole("button", { name: "Fechar" });
  await expect(close).toBeInViewport();
  const controls = [...(await dialog.getByRole("button").all()), ...(await dialog.getByRole("tab").all())];
  for (const control of controls) {
    await expect(control).toBeVisible();
    const box = await control.boundingBox();
    expect(box).not.toBeNull();
    if (box !== null) {
      expect(box.x).toBeGreaterThanOrEqual(0);
      expect(box.x + box.width).toBeLessThanOrEqual(390);
    }
    expect(await control.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  }
  const boxes = [dialog, dialog.locator(".retro-window"), dialog.locator(".retro-window-body"), dialog.locator(".ficha-panel")];
  for (const box of boxes) {
    expect(await box.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  }
}

test("no celular, a ficha repete a leitura após uma falha, contém as setas e cabe a 390 px nas três abas", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const requests: string[] = [];
  const moves: RealtimeCommandV1[] = [];
  const card = `<b>Cartão do gerente</b> <img src="x" alt="nao">\n${"palavra".repeat(100)}`;
  const alone = `<em>decidir</em>_${"alcada".repeat(40)}`;
  const longName = `<strong>conversa</strong>_${"titulo".repeat(15)}`;
  const longInstruction = `<em>Instrução literal</em> <script>window.__xss=1</script>\n${"instrucao".repeat(80)}`;
  const longBelief = `<b>Crença</b>_${"crenca".repeat(50)}_${LONG_PATH}`;
  const longNote = `<em>Anotação</em>\n${"anotacao".repeat(50)}`;
  const longEpisode = `<strong>Episódio</strong> <img src="x">\n${"episodio".repeat(50)}`;
  const longSummary = `<a href="#">Resumo</a>_${"resumo".repeat(50)}`;
  const longPlan = `<b>Plano</b>\n${"plano".repeat(50)}`;
  const mobileInstructions: CognitionInstructionsPublishedV1 = {
    avatar_id: "gerente",
    parts: [{ name: longName, text: longInstruction }],
    sha256: "c".repeat(64),
  };
  const mobileMemories: LiveMemoriesV1 = {
    type: "campsverso.live.memories.v1",
    worldid: "office-campsverso-demo",
    avatar_id: "gerente",
    day: 6,
    beliefs: [{ belief_id: "b1", statement: longBelief, confidence: 0.85, first_day: 1, last_day: 6 }],
    notes: [{ tick: 10, text: longNote }],
    episodes: [{ tick: 11, text: longEpisode, importance: 2, kind: "action" }],
    reflection: { day: 5, summary: longSummary, plan: longPlan },
  };
  page.on("websocket", (socket) => {
    if (new URL(socket.url()).pathname === "/ws") {
      socket.on("framesent", ({ payload }) => {
        const command = JSON.parse(String(payload)) as RealtimeCommandV1;
        if (command.data.action === "move") {
          moves.push(command);
        }
      });
    }
  });
  await page.route("**/fichas/**", async (route) => {
    const request = route.request();
    const path = new URL(request.url()).pathname;
    requests.push(`${request.method()} ${path}`);
    if (path.endsWith("/instrucoes")) {
      await route.fulfill({ json: mobileInstructions });
    } else if (path.endsWith("/memorias")) {
      await route.fulfill({ json: mobileMemories });
    } else if (requests.length === 1) {
      await route.fulfill({ status: 503 });
    } else {
      await route.fulfill({
        json: {
          type: "campsverso.data.ficha.v1",
          id: "gerente",
          name: "Camps",
          role: "gerente",
          card,
          authority: { alone: [alone], phone: [], never: [] },
        } satisfies DataFichaV1,
      });
    }
  });

  await signIn(page, "camps", "/?assumir=1");
  await expect(page.locator(".hud")).toContainText("human/camps", { timeout: 45_000 });
  await dismissHelp(page);
  const more = page.getByRole("button", { name: "Mais", exact: true });
  await more.click(); // no celular, o gerente não tem um rosto na fila: a ficha dele está no "Mais"
  await page.getByRole("button", { name: "Ver a ficha do Camps" }).click();
  const dialog = page.getByRole("dialog", { name: "Ficha do Camps" });
  await expect(dialog.getByRole("alert")).toHaveText("A ficha não carregou.");
  const retry = dialog.getByRole("button", { name: "Tentar de novo" });
  await expect(retry).toBeInViewport();
  await expectFitsMobile(page, dialog);
  await page.keyboard.press("ArrowUp", { delay: 300 });
  await page.keyboard.press("ArrowRight", { delay: 300 });
  await retry.click();

  const sheetPanel = dialog.getByRole("tabpanel", { name: "A ficha" });
  const cardValue = sheetPanel.getByText("<b>Cartão do gerente</b>", { exact: false });
  await expect(cardValue).toBeVisible();
  expect(await cardValue.textContent()).toBe(card);
  const aloneValue = sheetPanel.getByText("<em>decidir</em>", { exact: false });
  expect(await aloneValue.textContent()).toBe(alone);
  expect(await cardValue.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  expect(await aloneValue.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  await expectFitsMobile(page, dialog);

  const sheetTab = dialog.getByRole("tab", { name: "A ficha" });
  await sheetTab.focus();
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("Enter");
  const instructionsPanel = dialog.getByRole("tabpanel", { name: "As instruções" });
  const heading = instructionsPanel.getByRole("heading", { name: longName, exact: true });
  await expect(heading).toBeVisible();
  const instructionText = instructionsPanel.locator(".ficha-markdown");
  await expect(instructionText).toBeHidden(); // uma parte que a tela não conhece começa fechada
  await heading.click();
  await expect(instructionText).toBeVisible();
  expect(await instructionText.textContent()).toBe(longInstruction);
  await expect(instructionText).toHaveCSS("white-space", "pre-wrap");
  expect(await heading.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  expect(await instructionText.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  await expectFitsMobile(page, dialog);

  await dialog.getByRole("tab", { name: "As instruções" }).focus(); // o clique levou o foco ao título
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("Enter");
  const memoriesPanel = dialog.getByRole("tabpanel", { name: "As memórias" });
  await expect(memoriesPanel.getByText("21/11", { exact: true })).toBeVisible();
  await expect(memoriesPanel.locator("summary")).toHaveText(["Última reflexão (2)", "Crenças (1)", "Anotações (1)", "Episódios (1)"]);
  await expect(memoriesPanel.getByText(longBelief, { exact: false })).toBeVisible();
  await expect(memoriesPanel.getByText("85%", { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longNote, { exact: true })).toBeHidden();
  await memoriesPanel.getByRole("heading", { name: "Anotações (1)" }).click();
  await memoriesPanel.getByRole("heading", { name: "Episódios (1)" }).click();
  await expect(memoriesPanel.getByText(longNote, { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longEpisode, { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longSummary, { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longPlan, { exact: true })).toBeVisible();
  for (const item of await memoriesPanel.locator("summary, .ficha-memory-text").all()) {
    expect(await item.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  }
  await expectFitsMobile(page, dialog);

  await dialog.getByRole("button", { name: "Fechar" }).click();
  await expect(dialog).toBeHidden();
  await expect(more).toBeFocused();
  expect(requests).toEqual([
    "GET /fichas/gerente",
    "GET /fichas/gerente",
    "GET /fichas/gerente/instrucoes",
    "GET /fichas/gerente/memorias",
  ]);
  expect(moves).toEqual([]);
});

const TIAGO: DataFichaV1 = {
  type: "campsverso.data.ficha.v1",
  id: "tiago",
  name: "Tiago",
  role: "dev",
  hands: {
    system: "claude_code",
    model: "claude-opus-5-6",
    effort: "medium",
    plan: { model: "claude-opus-5-5", effort: "high" },
  },
};
const CAMPS: DataFichaV1 = { type: "campsverso.data.ficha.v1", id: "gerente", name: "Camps", role: "gerente" };
const TIAGO_MEMORIES: LiveMemoriesV1 = {
  type: "campsverso.live.memories.v1",
  worldid: "office-campsverso-demo",
  avatar_id: "tiago",
  day: 4,
  beliefs: [],
  notes: [],
  episodes: [],
};

const TIAGO_TALK = "Primeira linha\nSegunda linha <b>literal</b>";
const TIAGO_HANDS = "Outra conversa\ncom duas linhas";

function tiagoInstructions(): CognitionInstructionsPublishedV1 {
  return {
    avatar_id: "tiago",
    parts: [
      { name: "sessao", text: TIAGO_TALK },
      { name: "maos", text: TIAGO_HANDS },
    ],
    sha256: "0".repeat(64),
  };
}

async function openSheet(page: Page, who: string): Promise<ReturnType<Page["getByRole"]>> {
  const people = page.getByRole("list", { name: "Quem está no escritório" });
  const button = people.getByRole("button", { name: `Ver a ficha ${who}` });
  await expect(button).toBeVisible({ timeout: 45_000 });
  await dismissHelp(page);
  await button.click();
  return page.getByRole("dialog", { name: `Ficha ${who}` });
}

test("as abas seguem a ARIA, o foco não consulta e as instruções vêm por conversa", async ({ page }) => {
  const calls: string[] = [];
  await page.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    calls.push(`${route.request().method()} ${path}`);
    await route.fulfill({ json: path.endsWith("/instrucoes") ? tiagoInstructions() : TIAGO });
  });
  await signIn(page, "camps", "/?view=operator");
  const dialog = await openSheet(page, "do Tiago");
  const sheet = dialog.getByRole("tab", { name: "A ficha" });
  const instructions = dialog.getByRole("tab", { name: "As instruções" });
  const memories = dialog.getByRole("tab", { name: "As memórias" });
  await expect(sheet).toHaveAttribute("aria-selected", "true");
  await expect(instructions).toHaveAttribute("aria-selected", "false");
  await expect(sheet).toHaveAttribute("tabindex", "0");
  await expect(instructions).toHaveAttribute("tabindex", "-1");
  await expect(sheet).toBeFocused();
  const panel = dialog.getByRole("tabpanel", { name: "A ficha" });
  await expect(panel).toBeVisible();
  await expect(panel.getByText("claude_code", { exact: true })).toBeVisible();
  await expect(panel.getByText("claude-opus-5-6", { exact: true })).toBeVisible();
  await expect(panel.getByText("médio", { exact: true })).toBeVisible();
  await expect(panel.getByText("claude-opus-5-5", { exact: true })).toBeVisible();
  await expect(panel.getByText("alto", { exact: true })).toBeVisible();
  expect(await sheet.getAttribute("aria-controls")).toBe(await panel.getAttribute("id"));
  expect(await panel.getAttribute("aria-labelledby")).toBe(await sheet.getAttribute("id"));
  await expect.poll(() => calls).toEqual(["GET /fichas/tiago"]);

  // As setas, Home e End movem só o foco: nada é consultado até ativar.
  await page.keyboard.press("ArrowRight");
  await expect(instructions).toBeFocused();
  await expect(instructions).toHaveAttribute("aria-selected", "false");
  await page.keyboard.press("Home");
  await expect(sheet).toBeFocused();
  await page.keyboard.press("End");
  await expect(memories).toBeFocused();
  await page.keyboard.press("ArrowLeft");
  await expect(instructions).toBeFocused();
  await page.keyboard.press("ArrowLeft");
  await expect(sheet).toBeFocused();
  await page.waitForTimeout(200);
  expect(calls).toEqual(["GET /fichas/tiago"]);
  expect(calls.some((call) => call.endsWith("/instrucoes"))).toBe(false);

  // Enter ativa a aba e só então consulta.
  await page.keyboard.press("ArrowRight");
  await expect(instructions).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(instructions).toHaveAttribute("aria-selected", "true");
  await expect(sheet).toHaveAttribute("aria-selected", "false");
  await expect(instructions).toHaveAttribute("tabindex", "0");
  await expect(sheet).toHaveAttribute("tabindex", "-1");
  const shown = dialog.getByRole("tabpanel", { name: "As instruções" });
  await expect(shown).toBeVisible();
  expect(await instructions.getAttribute("aria-controls")).toBe(await shown.getAttribute("id"));
  expect(await shown.getAttribute("aria-labelledby")).toBe(await instructions.getAttribute("id"));
  await expect.poll(() => calls).toEqual(["GET /fichas/tiago", "GET /fichas/tiago/instrucoes"]);
  await expect(shown.getByRole("heading")).toHaveText(["Programar", "Programar pelas ferramentas de sempre"]);
  const texts = shown.locator("details > .ficha-markdown");
  await expect(texts.nth(0)).toBeVisible();
  await expect(texts.nth(1)).toBeHidden();
  expect(await texts.allTextContents()).toEqual([TIAGO_HANDS, TIAGO_TALK]);
  await expect(shown.locator("b")).toHaveCount(0);
  await expect(texts.nth(0)).toHaveCSS("white-space", "pre-wrap");

  // Espaço e o clique também ativam.
  await sheet.focus();
  await page.keyboard.press("Space");
  await expect(sheet).toHaveAttribute("aria-selected", "true");
  await expect(dialog.getByRole("tabpanel", { name: "A ficha" })).toBeVisible();
  await instructions.click();
  await expect(instructions).toHaveAttribute("aria-selected", "true");
  await expect(dialog.getByRole("tabpanel", { name: "As instruções" })).toBeVisible();
  await expect.poll(() => calls.filter((call) => call === "GET /fichas/tiago/instrucoes").length).toBe(2);
});

test("as instruções mostram o 404, o vazio, a falha com nova tentativa e o 403", async ({ page }) => {
  type Mode = "404" | "empty" | "403" | "503" | "abort" | "ok";
  let mode: Mode = "404";
  const calls: string[] = [];
  const one: CognitionInstructionsPublishedV1 = {
    avatar_id: "tiago",
    parts: [{ name: "maos", text: "Agora vai." }],
    sha256: "a".repeat(64),
  };
  await page.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    calls.push(`${route.request().method()} ${path}`);
    if (!path.endsWith("/instrucoes")) {
      await route.fulfill({ json: TIAGO });
      return;
    }
    if (mode === "abort") {
      await route.abort("failed");
    } else if (mode === "404") {
      await route.fulfill({ status: 404, json: { detail: "não" } });
    } else if (mode === "empty") {
      await route.fulfill({ json: { avatar_id: "tiago", parts: [], sha256: "0".repeat(64) } });
    } else if (mode === "403") {
      await route.fulfill({ status: 403, json: { detail: "não" } });
    } else if (mode === "503") {
      await route.fulfill({ status: 503 });
    } else {
      await route.fulfill({ json: one });
    }
  });
  await signIn(page, "camps", "/?view=operator");
  const dialog = await openSheet(page, "do Tiago");
  const sheet = dialog.getByRole("tab", { name: "A ficha" });
  const instructions = dialog.getByRole("tab", { name: "As instruções" });

  await instructions.click();
  const panel = dialog.getByRole("tabpanel", { name: "As instruções" });
  await expect(panel.getByText("A mente ainda não publicou as instruções.", { exact: true })).toBeVisible();
  await expect(panel.getByRole("button", { name: "Tentar de novo" })).toHaveCount(0);

  await sheet.click();
  await expect(sheet).toHaveAttribute("aria-selected", "true");
  mode = "empty";
  await instructions.click();
  await expect(panel.getByText("A mente ainda não publicou as instruções.", { exact: true })).toBeVisible();
  await expect(panel.getByRole("button", { name: "Tentar de novo" })).toHaveCount(0);

  await sheet.click();
  await expect(sheet).toHaveAttribute("aria-selected", "true");
  mode = "503";
  await instructions.click();
  await expect(panel.getByText("A mente não respondeu.", { exact: true })).toBeVisible();
  calls.length = 0;
  mode = "abort";
  await panel.getByRole("button", { name: "Tentar de novo" }).click();
  await expect(panel.getByText("A mente não respondeu.", { exact: true })).toBeVisible();
  await expect(panel.getByRole("status")).toHaveCount(0);
  expect(calls).toEqual(["GET /fichas/tiago/instrucoes"]);
  calls.length = 0;
  mode = "ok";
  await panel.getByRole("button", { name: "Tentar de novo" }).click();
  await expect(panel.getByText("Agora vai.", { exact: true })).toBeVisible();
  expect(calls).toEqual(["GET /fichas/tiago/instrucoes"]);

  await sheet.click();
  await expect(sheet).toHaveAttribute("aria-selected", "true");
  mode = "403";
  await instructions.click();
  await expect(panel.getByText("Sem permissão para ver as instruções.", { exact: true })).toBeVisible();
  await expect(panel.getByRole("button", { name: "Tentar de novo" })).toHaveCount(0);
});

test("as memórias só são consultadas ao ativar a terceira aba, enquanto o mundo atualiza", async ({ page }) => {
  const calls: string[] = [];
  let updates = 0;
  page.on("websocket", (socket) => {
    if (new URL(socket.url()).pathname === "/ws") {
      socket.on("framereceived", ({ payload }) => {
        const message = JSON.parse(String(payload)) as { type: string };
        if (message.type === "campsverso.realtime.update.v1") {
          updates += 1;
        }
      });
    }
  });
  await page.route(/\/fichas\//, async (route) => {
    const { pathname, search } = new URL(route.request().url());
    calls.push(`${route.request().method()} ${pathname}${search}`);
    await route.fulfill({ json: pathname.endsWith("/memorias") ? TIAGO_MEMORIES : TIAGO });
  });

  await signIn(page, "camps", "/?view=operator");
  const dialog = await openSheet(page, "do Tiago");
  const sheet = dialog.getByRole("tab", { name: "A ficha" });
  const memories = dialog.getByRole("tab", { name: "As memórias" });
  await expect(dialog.getByRole("tab")).toHaveText(["A ficha", "As instruções", "As memórias"]);
  await expect(dialog.getByRole("tabpanel", { name: "A ficha" }).getByText("Tiago", { exact: true })).toBeVisible();
  await page.keyboard.press("End");
  await expect(memories).toBeFocused();
  await expect(memories).toHaveAttribute("aria-selected", "false");
  const beforeActivation = updates;
  await expect.poll(() => updates).toBeGreaterThanOrEqual(beforeActivation + 2);
  expect(calls).toEqual(["GET /fichas/tiago"]);

  await page.keyboard.press("Enter");
  const panel = dialog.getByRole("tabpanel", { name: "As memórias" });
  await expect(panel.getByText("19/11", { exact: true })).toBeVisible();
  await expect(panel.locator(".ficha-meter")).toHaveText("Crenças: 0 de 4.000 letras");
  await expect(panel.getByRole("heading")).toHaveText(["Última reflexão (0)", "Crenças (0)", "Anotações (0)", "Episódios (0)"]);
  const empty = panel.locator("details").getByText("Nada por aqui.", { exact: true });
  await expect(empty).toHaveCount(4);
  await expect(empty.nth(1)).toBeVisible();
  await expect(empty.nth(2)).toBeHidden();
  await panel.getByRole("heading", { name: "Anotações (0)" }).click();
  await panel.getByRole("heading", { name: "Episódios (0)" }).click();
  for (const text of await empty.all()) {
    await expect(text).toBeVisible();
  }
  const afterActivation = updates;
  await expect.poll(() => updates).toBeGreaterThanOrEqual(afterActivation + 2);
  expect(calls).toEqual(["GET /fichas/tiago", "GET /fichas/tiago/memorias"]);

  await sheet.click();
  await memories.click();
  await expect(panel.getByText("19/11", { exact: true })).toBeVisible();
  expect(calls).toEqual([
    "GET /fichas/tiago", "GET /fichas/tiago/memorias",
    "GET /fichas/tiago", "GET /fichas/tiago/memorias",
  ]);
});

test("após 503 ou falha de rede, tentar de novo pede as memórias da mesma pessoa, e o 403 avisa sem repetir", async ({ page }) => {
  let mode: "503" | "abort" | "ok" | "403" = "503";
  const calls: string[] = [];
  const note = "<b>Nova anotação</b>\n  para amanhã.";
  await page.route(/\/fichas\//, async (route) => {
    const { pathname, search } = new URL(route.request().url());
    calls.push(`${route.request().method()} ${pathname}${search}`);
    if (!pathname.endsWith("/memorias")) {
      await route.fulfill({ json: TIAGO });
    } else if (mode === "503") {
      await route.fulfill({ status: 503 });
    } else if (mode === "abort") {
      await route.abort("failed");
    } else if (mode === "403") {
      await route.fulfill({ status: 403, json: { detail: "não" } });
    } else {
      await route.fulfill({ json: { ...TIAGO_MEMORIES, day: 5, notes: [{ tick: 12, text: note }] } satisfies LiveMemoriesV1 });
    }
  });
  await signIn(page, "camps", "/?view=operator");
  const dialog = await openSheet(page, "do Tiago");
  const sheet = dialog.getByRole("tab", { name: "A ficha" });
  const memories = dialog.getByRole("tab", { name: "As memórias" });
  await expect(dialog.getByRole("tabpanel", { name: "A ficha" }).getByText("Tiago", { exact: true })).toBeVisible();
  await memories.click();
  const panel = dialog.getByRole("tabpanel", { name: "As memórias" });
  const retry = panel.getByRole("button", { name: "Tentar de novo" });
  await expect(panel.getByRole("alert")).toHaveText("A mente não respondeu.");
  expect(calls).toEqual(["GET /fichas/tiago", "GET /fichas/tiago/memorias"]);

  mode = "abort";
  await retry.click();
  await expect(panel.getByRole("alert")).toHaveText("A mente não respondeu.");
  expect(calls).toEqual(["GET /fichas/tiago", "GET /fichas/tiago/memorias", "GET /fichas/tiago/memorias"]);

  mode = "ok";
  await retry.click();
  await expect(panel.getByText("20/11", { exact: true })).toBeVisible();
  await panel.getByRole("heading", { name: "Anotações (1)" }).click();
  const text = panel.getByText(note, { exact: true });
  await expect(text).toBeVisible();
  await expect(text).toHaveCSS("white-space", "pre-wrap");
  expect(await text.textContent()).toBe(note);
  await expect(panel.locator("b")).toHaveCount(0);
  await expect(retry).toHaveCount(0);
  expect(calls).toEqual([
    "GET /fichas/tiago", "GET /fichas/tiago/memorias", "GET /fichas/tiago/memorias", "GET /fichas/tiago/memorias",
  ]);

  await sheet.click();
  await expect(sheet).toHaveAttribute("aria-selected", "true");
  mode = "403";
  await memories.click();
  await expect(panel.getByRole("alert")).toHaveText("Sem permissão para ver as memórias.");
  await expect(retry).toHaveCount(0);
});

/** O cartão de teste da Lívia: os cinco formatos, o que fica como texto e um caminho comprido. */
const LONG_PATH = `cartridges/office_campsverso/${"pasta_comprida/".repeat(12)}livia.yaml`;
const LITERAL = [
  "[um link](https://example.com/link) e ![uma imagem](https://example.com/imagem.png)",
  '<strong>tag</strong> <a href="https://example.com/a">a</a> <img src="https://example.com/x.png" onerror="window.__xss=1">',
  "<script>window.__xss=1</script>",
  '<script>const s = "**valor**"; window.__xss=1</script>',
  "> citação, *itálico* e ~~riscado~~",
];
const LIVIA: DataFichaV1 = {
  type: "campsverso.data.ficha.v1",
  id: "livia",
  name: "Lívia",
  role: "dev",
  card: [
    "# Você é a Lívia", "Você é **dev** e lê o `CLAUDE.md`.",
    "- começa pelo teste\n- entrega **pequeno**", "1. ler\n2. escrever",
    `O caminho é \`${LONG_PATH}\`.`, ...LITERAL,
  ].join("\n\n"),
  authority: { alone: ["**decidir** o `nome`", "- não é lista"], phone: [], never: [] },
};

test("o cartão da Lívia mostra o Markdown sem as marcas, o resto como texto, e cabe a 390 px", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const outside: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("example.com")) {
      outside.push(request.url());
    }
  });
  await page.route("**/fichas/livia", (route) => route.fulfill({ json: LIVIA }));
  await signIn(page, "camps", "/");
  // No celular, o rosto da Lívia abre a folha dela, e a ficha está lá dentro (a tela 6).
  const face = page.getByRole("button", { name: /^Lívia: / });
  await expect(face).toBeVisible({ timeout: 45_000 });
  await dismissHelp(page);
  await face.click();
  await page.getByRole("button", { name: "Ver a ficha da Lívia" }).click();
  const dialog = page.getByRole("dialog", { name: "Ficha da Lívia" });
  const card = dialog.locator(".ficha-markdown");
  await expect(card).toHaveCount(1);

  await expect(card.getByRole("heading")).toHaveText(["Você é a Lívia"]);
  await expect(card.locator("strong")).toHaveText(["dev", "pequeno"]);
  await expect(card.locator("code")).toHaveText(["CLAUDE.md", LONG_PATH]);
  await expect(card.locator("ul > li")).toHaveText(["começa pelo teste", "entrega pequeno"]);
  await expect(card.locator("ol > li")).toHaveText(["ler", "escrever"]);
  expect(await card.locator(":scope > p").allTextContents()).toEqual([
    "Você é dev e lê o CLAUDE.md.", `O caminho é ${LONG_PATH}.`, ...LITERAL,
  ]);

  const authority = dialog.getByText("**decidir** o `nome`", { exact: false });
  expect(await authority.textContent()).toBe("**decidir** o `nome`\n- não é lista");
  for (const node of await card.locator("p, code, li").all()) {
    expect(await node.evaluate((one) => one.scrollWidth - one.clientWidth)).toBeLessThanOrEqual(0);
  }
  await expectFitsMobile(page, dialog, 2);
  expect(outside).toEqual([]);
});

/** Os títulos que abrem e fecham, na ordem, como o navegador os conta ao leitor de tela. */
async function announced(page: Page): Promise<[name: string, expanded: boolean][]> {
  const client = await page.context().newCDPSession(page);
  try {
    const { result } = await client.send("Runtime.evaluate", { expression: 'document.querySelector(".ficha-panel")' });
    const { nodes } = await client.send("Accessibility.queryAXTree", { objectId: result.objectId ?? "", role: "DisclosureTriangle" });
    return nodes.filter(({ ignored }) => !ignored).map(({ name, properties }) => [
      String(name?.value),
      properties?.find((property) => property.name === "expanded")?.value.value === true,
    ]);
  } finally {
    await client.detach();
  }
}

/** Cada título abre e fecha por clique, Enter e Espaço, sem perder o foco, e anuncia o estado. */
async function expectFolds(page: Page, panel: ReturnType<Page["getByRole"]>, labels: readonly string[]): Promise<void> {
  const sections = panel.locator("details");
  await expect(sections).toHaveCount(labels.length);
  for (const [index, label] of labels.entries()) {
    const title = sections.nth(index).locator("summary");
    const body = sections.nth(index).locator(":scope > :not(summary)").first();
    let open = await body.isVisible();
    const toggles = [
      () => title.click(),
      () => page.keyboard.press("Enter"), () => page.keyboard.press("Enter"),
      () => page.keyboard.press("Space"), () => page.keyboard.press("Space"),
      () => title.click(),
    ];
    for (const toggle of toggles) {
      await toggle();
      open = !open;
      await expect(body).toBeVisible({ visible: open });
      await expect(title).toBeFocused();
      expect((await announced(page))[index]).toEqual([label, open]);
    }
  }
}

const SHARED_START = "# O escritório\n\nTodos seguem o **CLAUDE.md**.\n\n";

test("as instruções da Lívia vêm por conversa, com o começo comum uma vez e a barra de Programar no alto", async ({ page }) => {
  test.setTimeout(120_000);
  const rules = "- diga **o porquê**\n- [regra](https://example.com/regra)";
  const hands = (extra: string): CognitionInstructionsPublishedV1 => ({
    avatar_id: "livia",
    parts: [
      { name: "parte_nova", text: "Uma parte **nova**." },
      { name: "sessao", text: `${SHARED_START}## Como você trabalha\n\nPelas ferramentas.` },
      { name: "regras", text: rules },
      { name: "maos", text: `${SHARED_START}## Como você programa\n\nAbra \`${LONG_PATH}\`.\n\n${LITERAL.join("\n\n")}${extra}` },
      { name: "conversa", text: `${SHARED_START}## Como você conversa\n\nSeja breve.` },
      { name: "fos", text: "Pergunte ao FOS." },
      { name: "reuniao", text: "Espere a vez." },
    ],
    sha256: "e".repeat(64),
  });
  let published = hands("");
  const outside: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("example.com")) {
      outside.push(request.url());
    }
  });
  await page.route(/\/fichas\//, (route) =>
    route.fulfill({ json: new URL(route.request().url()).pathname.endsWith("/instrucoes") ? published : LIVIA }));
  await signIn(page, "camps", "/");
  const dialog = await openSheet(page, "da Lívia");
  const tab = dialog.getByRole("tab", { name: "As instruções" });
  await tab.click();
  const panel = dialog.getByRole("tabpanel", { name: "As instruções" });
  const labels = [
    "O que vai em todas", "Programar", "Conversar", "Reunião", "FOS 9000", "Regras da casa",
    "Programar pelas ferramentas de sempre", "parte_nova",
  ];
  await expect(panel.locator("summary")).toHaveText(labels);
  expect(await announced(page)).toEqual(labels.map((label) => [label, label === "Programar"]));

  // O começo comum aparece uma vez só, na primeira seção, e o resto fica na conversa dele.
  const bodies = panel.locator("details > .ficha-markdown");
  await expect(panel.getByText("Todos seguem o", { exact: false })).toHaveCount(1);
  await expect(bodies.nth(0).locator("h4")).toHaveText("O escritório");
  await expect(bodies.nth(0).locator("strong")).toHaveText("CLAUDE.md");
  await expect(bodies.nth(1).locator("h5")).toHaveText("Como você programa");
  await expect(bodies.nth(1).locator("code")).toHaveText(LONG_PATH);
  expect(await bodies.nth(1).locator(":scope > p").allTextContents()).toEqual([`Abra ${LONG_PATH}.`, ...LITERAL]);
  await expect(bodies.nth(5).locator("li")).toHaveText(["diga o porquê", "[regra](https://example.com/regra)"]);

  // O medidor soma maos, fos e regras como vieram, e fica acima da primeira seção.
  const meter = panel.locator(".ficha-meter");
  const size = published.parts.filter(({ name }) => ["maos", "fos", "regras"].includes(name))
    .reduce((sum, { text }) => sum + Array.from(text).length, 0);
  await expect(meter).toHaveText(`Programar: ${size.toLocaleString("pt-BR")} de 12.000 letras`);
  await expect(meter).toBeInViewport({ ratio: 1 });
  expect(await panel.evaluate((node) => node.firstElementChild?.className)).toBe("ficha-meter");

  await tab.focus();
  await page.keyboard.press("Tab"); // o painel
  await page.keyboard.press("Tab");
  await expect(panel.locator("summary").first()).toBeFocused();
  await expect(panel.locator("summary").first()).toHaveCSS("outline-style", "solid");
  await expectFolds(page, panel, labels);

  // Perto e acima do limite, o aviso vem em texto, e o texto continua inteiro.
  const show = async (instructions: CognitionInstructionsPublishedV1): Promise<void> => {
    published = instructions;
    await dialog.getByRole("tab", { name: "A ficha" }).click();
    await tab.click();
  };
  await show(hands(`\n\n${"a".repeat(12_000 - size - 2)}`));
  await expect(meter.locator("p > *")).toHaveText(["Programar: 12.000 de 12.000 letras", "Perto do limite"]);
  await show(hands(`\n\n${"a".repeat(12_000)}\n\nA última linha.`));
  await expect(meter.locator("p > *")).toHaveText([/^Programar: 12\.\d{3} de 12\.000 letras$/, "Passou do limite"]);
  await expect(panel.getByText("a".repeat(12_000), { exact: true })).toBeVisible();
  await expect(panel.getByText("A última linha.", { exact: true })).toBeVisible();

  // No celular, com tudo aberto, o caminho longo quebra dentro da janela.
  await page.setViewportSize({ width: 390, height: 844 });
  for (const title of await panel.locator("details:not([open]) > summary").all().then((all) => all.reverse())) {
    await title.click();
  }
  await expect(panel.locator("details[open]")).toHaveCount(labels.length);
  for (const node of await panel.locator("summary, p, code, li").all()) {
    expect(await node.evaluate((one) => one.scrollWidth - one.clientWidth)).toBeLessThanOrEqual(0);
  }
  await expectFitsMobile(page, dialog, 4); // o do aviso, o do começo comum, o das regras e o da parte nova
  expect(outside).toEqual([]);
});

test("as instruções do gerente abrem em Atender a mão, com o começo comum uma vez e sem a barra", async ({ page }) => {
  const published: CognitionInstructionsPublishedV1 = {
    avatar_id: "gerente",
    parts: [
      { name: "regras", text: "As regras do gerente." },
      { name: "reuniao", text: `${SHARED_START}Conduza a reunião.` },
      { name: "decisao", text: `${SHARED_START}Decida o projeto.` },
      { name: "mesa", text: `${SHARED_START}Atenda **a mão**.` },
    ],
    sha256: "f".repeat(64),
  };
  await page.route(/\/fichas\//, (route) =>
    route.fulfill({ json: new URL(route.request().url()).pathname.endsWith("/instrucoes") ? published : CAMPS }));
  await signIn(page, "camps", "/");
  const dialog = await openSheet(page, "do Camps");
  await dialog.getByRole("tab", { name: "As instruções" }).click();
  const panel = dialog.getByRole("tabpanel", { name: "As instruções" });
  const labels = ["O que vai em todas", "Atender a mão", "Decidir num projeto", "Reunião", "regras"];
  await expect(panel.locator("summary")).toHaveText(labels);
  expect(await announced(page)).toEqual(labels.map((label) => [label, label === "Atender a mão"]));
  expect(await panel.locator("details > .ficha-markdown").allTextContents()).toEqual([
    "O escritórioTodos seguem o CLAUDE.md.", "Atenda a mão.", "Decida o projeto.", "Conduza a reunião.", "As regras do gerente.",
  ]);
  await expect(panel.locator(".ficha-meter")).toHaveCount(0);
  await expectFolds(page, panel, labels);
});

test("as memórias do Tiago mostram a barra e a primeira crença sem rolar, e as seções abrem e fecham pelo título", async ({ page }) => {
  test.setTimeout(120_000);
  // A reflexão do tamanho que a revisão da manhã pede: o resumo em 5 linhas e o plano em 3.
  const line = "Peguei o pedido da ficha, li o código ao lado, escrevi o teste e entreguei antes do almoço. ";
  const first = "<b>Ler</b> o `CLAUDE.md` **antes** de [mudar](https://example.com/a) <script>window.__xss=1</script>";
  const day = (statements: readonly string[]): LiveMemoriesV1 => ({
    ...TIAGO_MEMORIES,
    beliefs: statements.map((statement, index) => ({
      belief_id: `b${String(index)}`, statement, confidence: 0.9, first_day: 1, last_day: 4, ...(index === 1 ? { retracted: true } : {}),
    })),
    notes: [{ tick: 3, text: "Uma anotação." }, { tick: 4, text: "Outra anotação." }],
    reflection: { day: 3, summary: line.repeat(5).trim(), plan: line.repeat(3).trim() },
  });
  const others = Array.from({ length: 11 }, (_, index) => `Lição ${String(index + 2)}: ${line.trim()}`);
  let published = day([first, ...others]);
  await page.route(/\/fichas\//, (route) =>
    route.fulfill({ json: new URL(route.request().url()).pathname.endsWith("/memorias") ? published : TIAGO }));
  await signIn(page, "camps", "/");
  const dialog = await openSheet(page, "do Tiago");
  const tab = dialog.getByRole("tab", { name: "As memórias" });
  await tab.click();
  const panel = dialog.getByRole("tabpanel", { name: "As memórias" });
  const labels = ["Última reflexão (2)", "Crenças (12)", "Anotações (2)", "Episódios (0)"];
  await expect(panel.locator("summary")).toHaveText(labels);
  expect(await announced(page)).toEqual(labels.map((label, index) => [label, index < 2]));

  // A barra soma só o texto das crenças, e ela e a primeira crença inteira já estão à vista.
  const size = (texts: readonly string[]): number => texts.reduce((sum, text) => sum + Array.from(text).length, 0);
  const meter = panel.locator(".ficha-meter");
  await expect(meter).toHaveText(`Crenças: ${size([first, ...others]).toLocaleString("pt-BR")} de 4.000 letras`);
  const beliefs = panel.locator("details").nth(1).locator(".ficha-memory-text");
  await expect(meter).toBeInViewport({ ratio: 1 });
  await expect(beliefs.first()).toBeInViewport({ ratio: 1 });
  expect(await dialog.locator(".retro-window-body").evaluate((node) => node.scrollTop)).toBe(0);
  expect(await beliefs.first().textContent()).toBe(`${first}90%`);
  await expect(beliefs.nth(1).locator("small")).toHaveText("90% · retirada");
  await expect(panel.locator("b, strong, code, script, a")).toHaveCount(0);
  await expectFolds(page, panel, labels);

  // Perto e acima do limite, o aviso vem em texto, e as crenças continuam inteiras.
  const show = async (statements: readonly string[]): Promise<void> => {
    published = day(statements);
    await dialog.getByRole("tab", { name: "A ficha" }).click();
    await tab.click();
  };
  await show(["a".repeat(3_200)]);
  await expect(meter.locator("p > *")).toHaveText(["Crenças: 3.200 de 4.000 letras", "Perto do limite"]);
  await show(["a".repeat(4_000), "A última crença."]);
  await expect(meter.locator("p > *")).toHaveText(["Crenças: 4.016 de 4.000 letras", "Passou do limite"]);
  await expect(panel.getByText("a".repeat(4_000), { exact: false })).toBeVisible();
  await panel.getByText("A última crença.", { exact: false }).scrollIntoViewIfNeeded();
  await expect(panel.getByText("A última crença.", { exact: false })).toBeInViewport();
});

test("a convidada não vê o cartão, nem quando ele chega na resposta", async ({ page }) => {
  await page.route("**/fichas/livia", (route) => route.fulfill({ json: LIVIA }));
  await signIn(page, "bia", "/");
  const dialog = await openSheet(page, "da Lívia");
  const panel = dialog.getByRole("tabpanel", { name: "A ficha" });
  await expect(panel.getByText("Lívia", { exact: true })).toBeVisible();
  await expect(panel.getByText("Cartão", { exact: true })).toHaveCount(0);
  await expect(panel.locator(".ficha-markdown")).toHaveCount(0);
  await expect(panel.getByText("começa pelo teste")).toHaveCount(0);
});

test("uma resposta atrasada de outra pessoa não pinta a ficha aberta", async ({ page }) => {
  let releaseInstructions: (() => void) | undefined;
  const waitingInstructions = new Promise<void>((resolve) => { releaseInstructions = resolve; });
  let askedInstructions = false;
  let releaseMemories: (() => void) | undefined;
  const waitingMemories = new Promise<void>((resolve) => { releaseMemories = resolve; });
  let askedMemories = false;
  const liviaTalk: CognitionInstructionsPublishedV1 = {
    avatar_id: "livia",
    parts: [{ name: "maos", text: "A fala da Lívia." }],
    sha256: "b".repeat(64),
  };
  const tiagoDelayedMemories: LiveMemoriesV1 = {
    ...TIAGO_MEMORIES,
    day: 9,
    notes: [{ tick: 15, text: "Anotação atrasada do Tiago." }],
  };
  const liviaMemories: LiveMemoriesV1 = {
    ...TIAGO_MEMORIES,
    avatar_id: "livia",
    day: 7,
    notes: [{ tick: 18, text: "Anotação da Lívia." }],
  };
  await page.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/fichas/tiago/instrucoes") {
      askedInstructions = true;
      await waitingInstructions;
      await route.fulfill({ json: tiagoInstructions() });
      return;
    }
    if (path === "/fichas/livia/instrucoes") {
      await route.fulfill({ json: liviaTalk });
      return;
    }
    if (path === "/fichas/tiago/memorias") {
      askedMemories = true;
      await waitingMemories;
      await route.fulfill({ json: tiagoDelayedMemories });
      return;
    }
    if (path === "/fichas/livia/memorias") {
      await route.fulfill({ json: liviaMemories });
      return;
    }
    if (path === "/fichas/tiago" || path === "/fichas/livia") {
      const id = path.split("/")[2] ?? "";
      await route.fulfill({ json: { type: "campsverso.data.ficha.v1", id, name: id === "tiago" ? "Tiago" : "Lívia", role: "dev" } satisfies DataFichaV1 });
      return;
    }
    await route.fulfill({ status: 404, json: { detail: "não" } });
  });
  await signIn(page, "camps", "/?view=operator");
  // A prova de que a resposta atrasada foi recebida e lida pelo painel: o `json()` do Tiago marca a
  // página, e a espera de baixo só segue depois que o código do painel leu o corpo inteiro.
  await page.evaluate(() => {
    const w = window as unknown as {
      __tiagoInstructionsConsumed?: boolean;
      __tiagoMemoriesConsumed?: boolean;
      fetch: typeof fetch;
    };
    w.__tiagoInstructionsConsumed = false;
    w.__tiagoMemoriesConsumed = false;
    const original = w.fetch.bind(window);
    w.fetch = async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      const response = await original(input, init);
      if (url.endsWith("/fichas/tiago/instrucoes") || url.endsWith("/fichas/tiago/memorias")) {
        const read = response.json.bind(response);
        response.json = async () => {
          const body: unknown = await read();
          if (url.endsWith("/fichas/tiago/instrucoes")) {
            w.__tiagoInstructionsConsumed = true;
          } else {
            w.__tiagoMemoriesConsumed = true;
          }
          return body;
        };
      }
      return response;
    };
  });
  const tiago = await openSheet(page, "do Tiago");
  await tiago.getByRole("tab", { name: "As instruções" }).click();
  await expect.poll(() => askedInstructions).toBe(true);
  await tiago.getByRole("button", { name: "Fechar" }).click();
  await expect(tiago).toBeHidden();

  const people = page.getByRole("list", { name: "Quem está no escritório" });
  await people.getByRole("button", { name: "Ver a ficha da Lívia" }).click();
  const livia = page.getByRole("dialog", { name: "Ficha da Lívia" });
  await livia.getByRole("tab", { name: "As instruções" }).click();
  const panel = livia.getByRole("tabpanel", { name: "As instruções" });
  await expect(panel.getByText("A fala da Lívia.", { exact: true })).toBeVisible();
  releaseInstructions?.();
  await page.waitForFunction(() => (window as unknown as { __tiagoInstructionsConsumed?: boolean }).__tiagoInstructionsConsumed === true);
  await page.evaluate(() => new Promise<void>((resolve) => { setTimeout(resolve, 0); }));
  await expect(panel.getByText("A fala da Lívia.", { exact: true })).toBeVisible();
  await expect(panel.getByText("Primeira linha", { exact: false })).toHaveCount(0);
  await livia.getByRole("button", { name: "Fechar" }).click();
  await expect(livia).toBeHidden();

  await people.getByRole("button", { name: "Ver a ficha do Tiago" }).click();
  await tiago.getByRole("tab", { name: "As memórias" }).click();
  await expect.poll(() => askedMemories).toBe(true);
  await tiago.getByRole("button", { name: "Fechar" }).click();
  await expect(tiago).toBeHidden();

  await people.getByRole("button", { name: "Ver a ficha da Lívia" }).click();
  await livia.getByRole("tab", { name: "As memórias" }).click();
  const memoriesPanel = livia.getByRole("tabpanel", { name: "As memórias" });
  await expect(memoriesPanel.getByText("22/11", { exact: true })).toBeVisible();
  await memoriesPanel.getByRole("heading", { name: "Anotações (1)" }).click();
  await expect(memoriesPanel.getByText("Anotação da Lívia.", { exact: true })).toBeVisible();
  releaseMemories?.();
  await page.waitForFunction(() => (window as unknown as { __tiagoMemoriesConsumed?: boolean }).__tiagoMemoriesConsumed === true);
  await page.evaluate(() => new Promise<void>((resolve) => { setTimeout(resolve, 0); }));
  await expect(memoriesPanel.getByText("22/11", { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText("Anotação da Lívia.", { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText("Anotação atrasada do Tiago.", { exact: false })).toHaveCount(0);
});

test("fechar e reabrir no mesmo turno não deixa o evento close antigo apagar a ficha nova", async ({ page }) => {
  const livia: DataFichaV1 = { type: "campsverso.data.ficha.v1", id: "livia", name: "Lívia", role: "dev" };
  await page.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    await route.fulfill({ json: path === "/fichas/tiago" ? TIAGO : path === "/fichas/gerente" ? CAMPS : livia });
  });
  await signIn(page, "camps", "/?view=operator");
  // O nome dela com o artigo certo: antes de os nomes chegarem do servidor, o rosto diz "do Lívia".
  await expect(page.getByRole("button", { name: "Ver a ficha da Lívia" })).toBeVisible({ timeout: 45_000 });
  await openSheet(page, "do Tiago");
  await page.evaluate(() => {
    const dialog = document.querySelector<HTMLDialogElement>("dialog.ficha-dialog");
    const next = document.querySelector<HTMLButtonElement>('button[aria-label="Ver a ficha da Lívia"]');
    dialog?.close();
    next?.click();
  });
  const dialog = page.getByRole("dialog", { name: "Ficha da Lívia" });
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole("tab", { name: "A ficha" })).toHaveAttribute("aria-selected", "true");
  await expect(dialog.getByRole("tabpanel", { name: "A ficha" }).getByText("Lívia", { exact: true })).toBeVisible();
});

test("Bia, Ana e Camps veem uma, duas e três abas, com cartão e alçada do gerente e sem rotas proibidas", async ({ browser }) => {
  test.setTimeout(150_000);
  const managerInstructions: CognitionInstructionsPublishedV1 = {
    avatar_id: "gerente",
    parts: [{ name: "mesa", text: "Instruções da mesa do gerente." }],
    sha256: "d".repeat(64),
  };
  const managerMemories: LiveMemoriesV1 = {
    type: "campsverso.live.memories.v1",
    worldid: "office-campsverso-demo",
    avatar_id: "gerente",
    day: 4,
    beliefs: [
      { belief_id: "b1", statement: "Confirmar o quadro antes de responder.", confidence: 0.75, first_day: 1, last_day: 4 },
      { belief_id: "b2", statement: "Responder sem olhar o plano.", confidence: 0.1, first_day: 1, last_day: 2, retracted: true },
    ],
    notes: [{ tick: 8, text: "Lembrar de revisar o pedido 10." }],
    episodes: [{ tick: 9, text: "Conversei com a Lívia na mesa.", importance: 2, kind: "action" }],
    reflection: { day: 3, summary: "Dia produtivo.", plan: "Conferir os testes amanhã." },
  };

  // Bia (convidada): 1 aba, sem cartão nem alçada, e sem pedidos a /instrucoes ou /memorias.
  const biaCalls: string[] = [];
  const bia = await enter(browser, "bia", "/");
  try {
    await bia.route(/\/fichas\//, async (route) => {
      const { pathname } = new URL(route.request().url());
      biaCalls.push(`${route.request().method()} ${pathname}`);
      await route.continue();
    });
    const biaDialog = await openSheet(bia, "do Camps");
    await expect(biaDialog.getByRole("tab")).toHaveText(["A ficha"]);
    await expect(biaDialog.getByRole("tab", { name: "A ficha" })).toHaveAttribute("aria-selected", "true");
    await expect(biaDialog.getByRole("tab", { name: "As instruções" })).toHaveCount(0);
    await expect(biaDialog.getByRole("tab", { name: "As memórias" })).toHaveCount(0);
    const biaPanel = biaDialog.getByRole("tabpanel", { name: "A ficha" });
    await expect(biaPanel.getByText("Camps", { exact: true })).toBeVisible();
    await expect(biaPanel.getByText("gerente", { exact: true })).toBeVisible();
    await expect(biaPanel.getByText("claude-sonnet-5-5", { exact: true })).toBeVisible();
    await expect(biaPanel.getByText("Cartão", { exact: true })).toHaveCount(0);
    await expect(biaPanel.getByText("Alçada: decide sozinho", { exact: true })).toHaveCount(0);
    await expect(biaPanel.getByText("Alçada: pergunta ao proprietário", { exact: true })).toHaveCount(0);
    await expect(biaPanel.getByText("Alçada: nunca faz", { exact: true })).toHaveCount(0);
    await expect(biaPanel.getByText("Você é o Camps", { exact: false })).toHaveCount(0);
    expect(biaCalls).toEqual(["GET /fichas/gerente"]);
  } finally {
    await bia.context().close();
  }

  // Ana (jogadora): 2 abas, vê cartão e alçada reais do gerente, só consulta /instrucoes ao ativar e nunca /memorias.
  const anaCalls: string[] = [];
  const ana = await enter(browser, "ana", "/");
  try {
    await ana.route(/\/fichas\//, async (route) => {
      const { pathname } = new URL(route.request().url());
      anaCalls.push(`${route.request().method()} ${pathname}`);
      if (pathname === "/fichas/gerente/instrucoes") {
        await route.fulfill({ json: managerInstructions });
        return;
      }
      await route.continue();
    });
    const anaDialog = await openSheet(ana, "do Camps");
    await expect(anaDialog.getByRole("tab")).toHaveText(["A ficha", "As instruções"]);
    await expect(anaDialog.getByRole("tab", { name: "As memórias" })).toHaveCount(0);
    const anaSheet = anaDialog.getByRole("tabpanel", { name: "A ficha" });
    await expect(anaSheet.getByText("Cartão", { exact: true })).toBeVisible();
    await expect(anaSheet.getByText("Você é o Camps, o gerente do escritório", { exact: false })).toBeVisible();
    await expect(anaSheet.getByText("Alçada: decide sozinho", { exact: true })).toBeVisible();
    await expect(anaSheet.getByText("pausar um dev em laço", { exact: false })).toBeVisible();
    await expect(anaSheet.getByText("Alçada: pergunta ao proprietário", { exact: true })).toBeVisible();
    await expect(anaSheet.getByText("subir um teto de gasto", { exact: false })).toBeVisible();
    await expect(anaSheet.getByText("Alçada: nunca faz", { exact: true })).toBeVisible();
    await expect(anaSheet.getByText("mesclar no main", { exact: false })).toBeVisible();
    expect(anaCalls).toEqual(["GET /fichas/gerente"]);

    await anaDialog.getByRole("tab", { name: "As instruções" }).click();
    await expect(anaDialog.getByRole("tabpanel", { name: "As instruções" }).getByText("Instruções da mesa do gerente.", { exact: true })).toBeVisible();
    expect(anaCalls).toEqual(["GET /fichas/gerente", "GET /fichas/gerente/instrucoes"]);
  } finally {
    await ana.context().close();
  }

  // Camps (proprietário): 3 abas, vê cartão, alçada, instruções e memórias completas.
  const campsCalls: string[] = [];
  const camps = await enter(browser, "camps", "/");
  try {
    await camps.route(/\/fichas\//, async (route) => {
      const { pathname } = new URL(route.request().url());
      campsCalls.push(`${route.request().method()} ${pathname}`);
      if (pathname === "/fichas/gerente/instrucoes") {
        await route.fulfill({ json: managerInstructions });
        return;
      }
      if (pathname === "/fichas/gerente/memorias") {
        await route.fulfill({ json: managerMemories });
        return;
      }
      await route.continue();
    });
    const campsDialog = await openSheet(camps, "do Camps");
    await expect(campsDialog.getByRole("tab")).toHaveText(["A ficha", "As instruções", "As memórias"]);
    const campsSheet = campsDialog.getByRole("tabpanel", { name: "A ficha" });
    await expect(campsSheet.getByText("Cartão", { exact: true })).toBeVisible();
    await expect(campsSheet.getByText("Você é o Camps, o gerente do escritório", { exact: false })).toBeVisible();
    await expect(campsSheet.getByText("Alçada: decide sozinho", { exact: true })).toBeVisible();
    await expect(campsSheet.getByText("Alçada: pergunta ao proprietário", { exact: true })).toBeVisible();
    await expect(campsSheet.getByText("Alçada: nunca faz", { exact: true })).toBeVisible();
    expect(campsCalls).toEqual(["GET /fichas/gerente"]);

    await campsDialog.getByRole("tab", { name: "As instruções" }).click();
    await expect(campsDialog.getByRole("tabpanel", { name: "As instruções" }).getByText("Instruções da mesa do gerente.", { exact: true })).toBeVisible();
    expect(campsCalls).toEqual(["GET /fichas/gerente", "GET /fichas/gerente/instrucoes"]);

    await campsDialog.getByRole("tab", { name: "As memórias" }).click();
    const campsMemories = campsDialog.getByRole("tabpanel", { name: "As memórias" });
    await expect(campsMemories.getByText("19/11", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Confirmar o quadro antes de responder.", { exact: false })).toBeVisible();
    await expect(campsMemories.getByText("75%", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Responder sem olhar o plano.", { exact: false })).toBeVisible();
    await expect(campsMemories.getByText("10% · retirada", { exact: true })).toBeVisible();
    await campsMemories.getByRole("heading", { name: "Anotações (1)" }).click();
    await campsMemories.getByRole("heading", { name: "Episódios (1)" }).click();
    await expect(campsMemories.getByText("Lembrar de revisar o pedido 10.", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Conversei com a Lívia na mesa.", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Dia produtivo.", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Conferir os testes amanhã.", { exact: true })).toBeVisible();
    expect(campsCalls).toEqual(["GET /fichas/gerente", "GET /fichas/gerente/instrucoes", "GET /fichas/gerente/memorias"]);
  } finally {
    await camps.context().close();
  }
});

/** O que a tela diz de quem ainda sai pela porta, só no desenho (walkout.ts). */
interface Exits {
  readonly people: readonly { readonly id: string; readonly at: { readonly x: number; readonly y: number }; readonly alpha: number; readonly walking: boolean }[];
  readonly doorOpen: boolean;
}

const exitsOf = (page: Page): Promise<Exits> => page.evaluate(() => (window as unknown as { campsverso: { exits(): Exits } }).campsverso.exits());

const SEATED = {
  mei: { name: "Mei", x: 2, y: 5 },
  tiago: { name: "Tiago", x: 6, y: 5 },
  kenji: { name: "Kenji", x: 6, y: 9 },
  livia: { name: "Lívia", x: 10, y: 9 },
} as const;

const dev = (id: string, position: { readonly x: number; readonly y: number }): Record<string, unknown> => ({
  kind: "avatar",
  display_name: SEATED[id as keyof typeof SEATED].name,
  attributes: { papel: "dev" },
  position,
});

/** O demo com quatro devs sentados, a 1×: o demo de verdade tem três e corre a 72×. Só o welcome vem do
 * gateway; o resto o teste manda, com o tick no ritmo do relógio. O dev que sai some do estado inteiro (`null`),
 * como na visão do jogador (`player_state`, no gateway), e volta inteiro. */
async function fourSeated(page: Page): Promise<{ leave(ids: readonly string[]): void; enter(id: string): void; flash(id: string): void; drop(): void }> {
  let tick = 0;
  let since = 0;
  let seq = 0;
  let gone: readonly string[] = [];
  let send: (message: unknown) => void = () => undefined;
  let close: () => void = () => undefined;
  await page.routeWebSocket(/\/ws/, (ws) => {
    const server = ws.connectToServer();
    send = (message) => { ws.send(JSON.stringify(message)); };
    close = () => { void ws.close(); };
    server.onMessage((message) => {
      const said = JSON.parse(String(message)) as { type: string; state?: Record<string, unknown> & { tick: number; entities: Record<string, Record<string, unknown> | undefined> } };
      if (said.type !== "campsverso.realtime.welcome.v1" || said.state === undefined) {
        return;
      }
      const { state } = said;
      const kept = Object.fromEntries(Object.entries(state.entities).filter(([, entity]) => entity?.kind !== "avatar"));
      const devs = Object.entries(SEATED).flatMap(([id, { x, y }]) => (gone.includes(id) ? [] : [[id, dev(id, { x, y })] as const]));
      Object.assign(state, { entities: { ...kept, ...Object.fromEntries(devs) }, motion: {}, actions: {}, clock: { mode: "continuous", scale: 1, paused: false }, pulse: { tick: state.tick, alive: true } });
      tick = state.tick;
      since = Date.now();
      send(said);
    });
  });
  const update = (kind: string, ids: readonly string[], entity: (id: string) => unknown): void => {
    const now = tick + Math.floor((Date.now() - since) / 250);
    send({
      type: "campsverso.realtime.update.v1",
      patch: { tick: now, entities: Object.fromEntries(ids.map((id) => [id, entity(id)])) },
      events: ids.map((id) => ({ id: `saida-${String(++seq)}`, type: `campsverso.avatar.${kind}.v1`, tick: now, seq, data: { avatar_id: id, reason: "expediente" } })),
    });
  };
  return {
    leave: (ids) => { gone = ids; update("left", ids, () => null); },
    enter: (id) => { update("entered", [id], (who) => dev(who, { x: 13, y: 15 })); },
    // Entra e sai no mesmo quadro: duas mensagens seguidas, e a tela não chega a desenhá-lo.
    flash: (id) => {
      update("entered", [id], (who) => dev(who, SEATED[who as keyof typeof SEATED]));
      update("left", [id], () => null);
    },
    drop: () => { close(); },
  };
}

/** A barra diz todos fora. São três cartões: ela só mostra quem está fora se for do elenco do mundo, e
 * a Mei não é do elenco do demo. */
async function expectAllOut(page: Page, timeout: number): Promise<void> {
  await expect(page.locator(".retro-card.dev", { hasText: "fora" })).toHaveCount(3, { timeout });
  await expect(page.locator(".retro-card.dev")).toHaveCount(3);
}

test("quem vai embora sai andando pela porta, um a cada 2 segundos, e a barra o diz fora na hora", async ({ page }) => {
  test.setTimeout(120_000);
  const world = await fourSeated(page);
  await signIn(page, "bia", "/");
  await expect(page.locator(".retro-card.dev")).toHaveCount(4, { timeout: 45_000 });
  await dismissHelp(page);
  await page.getByRole("button", { name: "Mapa inteiro" }).click();
  expect(await exitsOf(page)).toEqual({ people: [], doorOpen: false }); // abrir a tela não refaz saída nenhuma

  // Quadro a quadro, dentro da página: quando cada um se levanta, por onde passa e quando some.
  const filmed = page.evaluate(async () => {
    const read = (): Exits => (window as unknown as { campsverso: { exits(): Exits } }).campsverso.exits();
    const rose: { id: string; ms: number }[] = [];
    const last: Record<string, { x: number; y: number }> = {};
    const order: string[] = [];
    let before: string[] = [];
    let biggest = 0;
    let closed = 0;
    let opened = false;
    const began = performance.now();
    while (performance.now() - began < 40_000) {
      await new Promise((done) => requestAnimationFrame(done));
      const { people, doorOpen } = read();
      for (const { id, at, walking } of people) {
        const was = last[id];
        biggest = Math.max(biggest, was === undefined ? 0 : Math.hypot(at.x - was.x, at.y - was.y));
        last[id] = at;
        if (walking && !rose.some((one) => one.id === id)) {
          rose.push({ id, ms: performance.now() });
        }
      }
      order.push(...before.filter((id) => !people.some((one) => one.id === id)));
      closed += opened && !doorOpen && people.length > 0 ? 1 : 0;
      opened ||= doorOpen;
      before = people.map(({ id }) => id);
      if (rose.length > 0 && people.length === 0) {
        return { rose, last, order, biggest, closed, opened, doorOpen };
      }
    }
    throw new Error("a saída não acabou");
  });
  world.leave(["livia", "mei", "kenji", "tiago"]);
  await expectAllOut(page, 1_500);
  expect((await exitsOf(page)).people).toHaveLength(4); // a barra já diz fora, e os quatro ainda estão na sala
  await page.waitForTimeout(1_500);
  await page.screenshot({ path: "test-results/telas/pessoas-saida.png" });
  const film = await filmed;

  expect(film.rose.map(({ id }) => id)).toEqual(["livia", "kenji", "tiago", "mei"]); // do mais perto ao mais longe
  expect(film.order).toEqual(["livia", "kenji", "tiago", "mei"]);
  film.rose.slice(1).forEach(({ ms }, i) => {
    expect(Math.abs(ms - (film.rose[i]?.ms ?? 0) - 2_000)).toBeLessThan(400);
  });
  expect(Object.values(film.last)).toEqual(Array.from({ length: 4 }, () => ({ x: 13, y: 13 }))); // todos pela porta
  expect(film.biggest).toBeLessThan(2); // ninguém salta, nem numa máquina que perde quadros
  expect(film).toMatchObject({ opened: true, closed: 0, doorOpen: false }); // aberta até o último, e fechada depois
});

test("a volta no meio da saída, a reconexão e o reduzir movimento: ninguém sai duas vezes", async ({ page }) => {
  test.setTimeout(120_000);
  const world = await fourSeated(page);
  await signIn(page, "bia", "/");
  await expect(page.locator(".retro-card.dev")).toHaveCount(4, { timeout: 45_000 });
  const drawn = (id: string): Promise<unknown> => page.evaluate((who) => (window as unknown as { campsverso: { drawn(id: string): unknown } }).campsverso.drawn(who), id);
  world.leave(["livia", "mei", "kenji", "tiago"]);
  await expect.poll(async () => (await exitsOf(page)).people.length).toBe(4);
  world.enter("livia");
  await expect.poll(async () => (await exitsOf(page)).people.map(({ id }) => id).sort()).toEqual(["kenji", "mei", "tiago"]);
  expect(await drawn("livia")).toEqual({ x: 13, y: 15 }); // onde o kernel diz, e só ali

  world.drop(); // a queda e o welcome novo, com os quatro já fora
  await expect.poll(async () => (await exitsOf(page)).people.length, { timeout: 15_000 }).toBe(0);
  await expectAllOut(page, 15_000);
  expect((await exitsOf(page)).people).toEqual([]);

  await page.emulateMedia({ reducedMotion: "reduce" });
  world.enter("tiago");
  await expect.poll(() => drawn("tiago")).toEqual({ x: 13, y: 15 });
  world.leave(["tiago"]);
  await expect.poll(() => drawn("tiago")).toBeUndefined();
  expect((await exitsOf(page)).people).toEqual([]);
});

test("quem sai antes de a tela o desenhar também anda até a porta, de onde estava", async ({ page }) => {
  test.setTimeout(120_000);
  const world = await fourSeated(page);
  await page.addInitScript(() => {
    // Segura os quadros quando o teste pede, como uma aba escondida: as mensagens chegam sem desenho.
    const held: FrameRequestCallback[] = [];
    const real = window.requestAnimationFrame.bind(window);
    const hold = { on: false, release: () => { hold.on = false; held.splice(0).forEach((frame) => real(frame)); } };
    Object.assign(window, { hold });
    window.requestAnimationFrame = (frame) => (hold.on ? held.push(frame) : real(frame));
  });
  await signIn(page, "bia", "/");
  await expect(page.locator(".retro-card.dev")).toHaveCount(4, { timeout: 45_000 });
  world.leave(["mei"]);
  await expect.poll(async () => (await exitsOf(page)).people.length).toBe(1);
  await expect.poll(async () => (await exitsOf(page)).people.length, { timeout: 15_000 }).toBe(0); // já saiu, sem desenho

  await page.evaluate(() => { (window as unknown as { hold: { on: boolean } }).hold.on = true; });
  world.flash("mei");
  await page.waitForTimeout(500); // as duas mensagens chegam com os quadros parados
  await page.evaluate(() => { (window as unknown as { hold: { release(): void } }).hold.release(); });
  await expect.poll(async () => (await exitsOf(page)).people.map(({ id }) => id), { intervals: [50] }).toEqual(["mei"]);
  const { x, y } = (await exitsOf(page)).people[0]?.at ?? { x: -1, y: -1 };
  expect(Math.hypot(x - SEATED.mei.x, y - SEATED.mei.y)).toBeLessThan(6); // parte da mesa, e não da porta
});

test("ligar o reduzir movimento no meio da saída: todos somem na hora, e a porta fecha", async ({ page }) => {
  test.setTimeout(120_000);
  const world = await fourSeated(page);
  await signIn(page, "bia", "/");
  await expect(page.locator(".retro-card.dev")).toHaveCount(4, { timeout: 45_000 });
  world.leave(["livia", "mei", "kenji", "tiago"]);
  await expect.poll(async () => (await exitsOf(page)).doorOpen, { timeout: 15_000, intervals: [50] }).toBe(true);
  expect((await exitsOf(page)).people.length).toBeGreaterThan(1); // uns andando e outros na fila
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect.poll(() => exitsOf(page), { timeout: 1_000, intervals: [50] }).toEqual({ people: [], doorOpen: false });
  await page.emulateMedia({ reducedMotion: "no-preference" }); // desligar não traz ninguém de volta
  await page.waitForTimeout(300);
  expect(await exitsOf(page)).toEqual({ people: [], doorOpen: false });
});
