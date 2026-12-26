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
        await expect(page.locator(".retro-counter").getByRole("button", { name: /^(Convocar|Dispensar)/, disabled: false })).toHaveCount(0);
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

async function expectFitsMobile(page: Page, dialog: ReturnType<Page["getByRole"]>): Promise<void> {
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(await page.evaluate(() => (window as unknown as { __xss?: unknown }).__xss)).toBeUndefined();
  await expect(dialog.locator("b, em, strong, img, script, a")).toHaveCount(0);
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
  const longBelief = `<b>Crença</b>_${"crenca".repeat(50)}`;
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
  const instructionText = instructionsPanel.locator(".ficha-instruction-text");
  expect(await instructionText.textContent()).toBe(longInstruction);
  await expect(instructionText).toHaveCSS("white-space", "pre-wrap");
  expect(await heading.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  expect(await instructionText.evaluate((node) => node.scrollWidth - node.clientWidth)).toBeLessThanOrEqual(0);
  await expectFitsMobile(page, dialog);

  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("Enter");
  const memoriesPanel = dialog.getByRole("tabpanel", { name: "As memórias" });
  await expect(memoriesPanel.getByText("21/11", { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longBelief, { exact: false })).toBeVisible();
  await expect(memoriesPanel.getByText("85%", { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longNote, { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longEpisode, { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longSummary, { exact: true })).toBeVisible();
  await expect(memoriesPanel.getByText(longPlan, { exact: true })).toBeVisible();
  for (const item of await memoriesPanel.locator(".ficha-memory-text").all()) {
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
  const sections = shown.locator("section.ficha-instruction");
  await expect(sections).toHaveCount(2);
  await expect(sections.nth(0).getByRole("heading", { name: "sessao" })).toBeVisible();
  await expect(sections.nth(1).getByRole("heading", { name: "maos" })).toBeVisible();
  expect(await sections.nth(0).locator(".ficha-instruction-text").textContent()).toBe(TIAGO_TALK);
  expect(await sections.nth(1).locator(".ficha-instruction-text").textContent()).toBe(TIAGO_HANDS);
  await expect(shown.locator("b")).toHaveCount(0);
  expect(await sections.nth(0).locator(".ficha-instruction-text").evaluate((node) => getComputedStyle(node).whiteSpace)).toBe("pre-wrap");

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
    parts: [{ name: "sessao", text: "Agora vai." }],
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
  await expect(panel.getByRole("heading")).toHaveText(["Crenças", "Anotações", "Episódios", "Última reflexão"]);
  for (const section of await panel.locator("section").all()) {
    await expect(section.getByText("Nada por aqui.", { exact: true })).toBeVisible();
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
  const text = panel.getByText(note, { exact: true });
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

test("uma resposta atrasada de outra pessoa não pinta a ficha aberta", async ({ page }) => {
  let releaseInstructions: (() => void) | undefined;
  const waitingInstructions = new Promise<void>((resolve) => { releaseInstructions = resolve; });
  let askedInstructions = false;
  let releaseMemories: (() => void) | undefined;
  const waitingMemories = new Promise<void>((resolve) => { releaseMemories = resolve; });
  let askedMemories = false;
  const liviaTalk: CognitionInstructionsPublishedV1 = {
    avatar_id: "livia",
    parts: [{ name: "decisao", text: "A fala da Lívia." }],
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
    parts: [{ name: "sessao", text: "Instruções da mesa do gerente." }],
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
    await expect(campsMemories.getByText("Lembrar de revisar o pedido 10.", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Conversei com a Lívia na mesa.", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Dia produtivo.", { exact: true })).toBeVisible();
    await expect(campsMemories.getByText("Conferir os testes amanhã.", { exact: true })).toBeVisible();
    expect(campsCalls).toEqual(["GET /fichas/gerente", "GET /fichas/gerente/instrucoes", "GET /fichas/gerente/memorias"]);
  } finally {
    await camps.context().close();
  }
});
