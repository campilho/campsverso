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
  const ana = await enter(browser, "ana", "/?assumir=1");
  await expect(ana.locator(".hud")).toContainText("human/ana", { timeout: 45_000 });
  await dismissHelp(ana);
  await expect(ana.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled();

  const bia = await enter(browser, "bia", "/");
  await expect(bia.getByRole("button", { name: "O gerente está com Ana" })).toBeDisabled({ timeout: 30_000 });
  await expect(bia.getByRole("button", { name: "Escrever pedido" })).toBeDisabled();

  const camps = await enter(browser, "camps", "/");
  // O aviso da Ana fica seis segundos na tela: a espera por ele começa junto com o clique. Numa
  // máquina lenta, olhar depois de conferir a tela do Camps já era tarde.
  await Promise.all([
    expect(ana.getByText("Camps tomou o gerente.")).toBeVisible({ timeout: 60_000 }),
    camps.getByRole("button", { name: "Tomar o gerente" }).click({ timeout: 30_000 }),
  ]);
  await expect(camps.locator(".hud")).toContainText("human/camps", { timeout: 30_000 });
  await expect(ana.getByRole("button", { name: "O gerente está com Camps" })).toBeDisabled();
  await expect(bia.getByRole("button", { name: "O gerente está com Camps" })).toBeDisabled();
});

test("o FOS 9000 por papel: a Ana propõe e não aprova, a Bia não o vê, e o Camps aprova (o M36)", async ({ browser }) => {
  test.setTimeout(120_000);
  const open = async (page: Page): Promise<ReturnType<Page["getByRole"]>> => {
    await expect(page.getByRole("button", { name: /^FOS 9000/ }).first()).toBeVisible({ timeout: 45_000 });
    await dismissHelp(page);
    await page.keyboard.press("o");
    return page.getByRole("dialog", { name: "FOS 9000" });
  };
  const ana = await enter(browser, "ana", "/");
  const hers = await open(ana);
  await expect(hers.getByRole("button", { name: /^Revisão/ })).toHaveCount(0);
  const post = (page: Page, body: Record<string, unknown>): Promise<number> =>
    page.evaluate(async (b) => (await fetch("/acervo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) })).status, body);
  expect(await post(ana, { op: "propose", title: "Feira da praça", text: "A feira é aos sábados." })).toBe(200);
  expect(await post(ana, { op: "log" })).toBe(403); // a guarda é do servidor, e não da tela

  const bia = await enter(browser, "bia", "/");
  await expect(bia.locator(".retro-board")).toContainText("Quadro dos pedidos", { timeout: 45_000 });
  await expect(bia.getByRole("button", { name: /^FOS 9000/ })).toHaveCount(0);
  expect(await post(bia, { op: "items" })).toBe(403);

  const camps = await enter(browser, "camps", "/");
  const his = await open(camps); // a tecla O abre em Perguntar (o adendo da ADR-0107)
  await his.getByRole("button", { name: /^Revisão/ }).click();
  const card = his.locator(".fos-review", { hasText: "Feira da praça" });
  await expect(card).toContainText("Ana");
  await card.getByRole("button", { name: "Aprovar" }).click();
  await expect(card).toHaveCount(0);
});

test("os retratos abrem a ficha e recebem o foco de volta mesmo quando a lista é refeita", async ({ page }) => {
  // A visão do operador traz também quem está fora da sala, como o vigia durante o expediente.
  await signIn(page, "camps", "/?view=operator");
  const people = page.getByRole("list", { name: "Quem está no escritório" });
  await expect(people.getByRole("button", { name: "Ver a ficha da Lívia" })).toBeVisible({ timeout: 45_000 });
  await dismissHelp(page);
  await expect(people.getByRole("button", { name: "Ver a ficha do Camps" })).toBeVisible();
  await expect(people.getByRole("button", { name: "Ver a ficha do Vigia" })).toBeVisible();
  const robots = people.locator(".retro-chip.robot");
  await expect(robots).not.toHaveCount(0);
  await expect(robots.getByRole("button")).toHaveCount(0);

  const tiago = people.getByRole("button", { name: "Ver a ficha do Tiago" });
  const oldTiago = await tiago.elementHandle();
  await tiago.focus();
  await page.keyboard.press("Space");
  const his = page.getByRole("dialog", { name: "Ficha do Tiago" });
  await expect(his.getByRole("tab", { name: "A ficha", selected: true })).toBeVisible();
  const hisSheet = his.getByRole("tabpanel", { name: "A ficha" });
  await expect(hisSheet.getByText("Tiago", { exact: true })).toBeVisible();
  await expect(hisSheet.getByText("planejar, programar", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 1150, height: 900 }); // os retratos passam para a barra de baixo
  await expect.poll(() => oldTiago.evaluate((node) => node.isConnected)).toBe(false);
  await his.getByRole("button", { name: "Fechar" }).click();
  await expect(his).toBeHidden();
  await expect(tiago).toBeFocused();

  const livia = people.getByRole("button", { name: "Ver a ficha da Lívia" });
  const oldLivia = await livia.elementHandle();
  await livia.click();
  const hers = page.getByRole("dialog", { name: "Ficha da Lívia" });
  await expect(hers.getByRole("tab", { name: "A ficha", selected: true })).toBeVisible();
  const herSheet = hers.getByRole("tabpanel", { name: "A ficha" });
  await expect(herSheet.getByText("Lívia", { exact: true })).toBeVisible();
  await expect(herSheet.getByText("programar", { exact: true })).toBeVisible();
  await page.setViewportSize({ width: 1300, height: 900 });
  await expect.poll(() => oldLivia.evaluate((node) => node.isConnected)).toBe(false);
  await page.keyboard.press("Escape");
  await expect(hers).toBeHidden();
  await expect(livia).toBeFocused();

  await people.getByRole("button", { name: "Ver a tela do Tiago" }).click();
  await expect(page.getByRole("dialog", { name: "Tela do Tiago" })).toBeVisible();
});

test("no celular, a ficha repete a leitura após uma falha e contém as setas", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const requests: string[] = [];
  const moves: RealtimeCommandV1[] = [];
  const card = `<b>Cartão do gerente</b>\n${"palavra".repeat(100)}`;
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
    requests.push(`${request.method()} ${new URL(request.url()).pathname}`);
    if (requests.length === 1) {
      await route.fulfill({ status: 503 });
    } else {
      await route.fulfill({ json: { type: "campsverso.data.ficha.v1", id: "gerente", name: "Camps", role: "gerente", card } satisfies DataFichaV1 });
    }
  });

  await signIn(page, "camps", "/?assumir=1");
  await expect(page.locator(".hud")).toContainText("human/camps", { timeout: 45_000 });
  await dismissHelp(page);
  await page.getByRole("tab", { name: /^Pessoas/ }).click();
  await page.getByRole("button", { name: "Ver a ficha do Camps" }).click();
  const dialog = page.getByRole("dialog", { name: "Ficha do Camps" });
  await expect(dialog.getByRole("alert")).toHaveText("A ficha não carregou.");
  await page.keyboard.press("ArrowUp", { delay: 300 });
  await page.keyboard.press("ArrowRight", { delay: 300 });
  await dialog.getByRole("button", { name: "Tentar de novo" }).click();
  const value = dialog.getByText("<b>Cartão do gerente</b>", { exact: false });
  await expect(value).toBeVisible();
  expect(await value.textContent()).toBe(card);
  await expect(dialog.locator("b")).toHaveCount(0);
  expect(await value.evaluate((node) => node.scrollWidth - node.clientWidth)).toBe(0);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await expect(dialog.getByRole("button", { name: "Fechar" })).toBeInViewport();
  expect(requests).toEqual(["GET /fichas/gerente", "GET /fichas/gerente"]);
  expect(moves).toEqual([]);
});

const TIAGO: DataFichaV1 = { type: "campsverso.data.ficha.v1", id: "tiago", name: "Tiago", role: "dev" };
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
  await dismissHelp(page);
  const people = page.getByRole("list", { name: "Quem está no escritório" });
  await people.getByRole("button", { name: `Ver a ficha ${who}` }).click({ timeout: 45_000 });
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

test("as instruções mostram o 404, a falha com nova tentativa e o 403", async ({ page }) => {
  type Mode = "404" | "403" | "503" | "abort" | "ok";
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
  await expect(panel.getByText("Dia 4", { exact: true })).toBeVisible();
  await expect(panel.getByRole("heading")).toHaveText(["Crenças", "Anotações", "Episódios", "Última reflexão"]);
  for (const section of await panel.locator("section").all()) {
    await expect(section.getByText("Nada por aqui.", { exact: true })).toBeVisible();
  }
  const afterActivation = updates;
  await expect.poll(() => updates).toBeGreaterThanOrEqual(afterActivation + 2);
  expect(calls).toEqual(["GET /fichas/tiago", "GET /fichas/tiago/memorias"]);

  await sheet.click();
  await memories.click();
  await expect(panel.getByText("Dia 4", { exact: true })).toBeVisible();
  expect(calls).toEqual([
    "GET /fichas/tiago", "GET /fichas/tiago/memorias",
    "GET /fichas/tiago", "GET /fichas/tiago/memorias",
  ]);
});

test("após 503 ou falha de rede, tentar de novo pede as memórias da mesma pessoa", async ({ page }) => {
  let mode: "503" | "abort" | "ok" = "503";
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
    } else {
      await route.fulfill({ json: { ...TIAGO_MEMORIES, day: 5, notes: [{ tick: 12, text: note }] } satisfies LiveMemoriesV1 });
    }
  });
  await signIn(page, "camps", "/?view=operator");
  const dialog = await openSheet(page, "do Tiago");
  await expect(dialog.getByRole("tabpanel", { name: "A ficha" }).getByText("Tiago", { exact: true })).toBeVisible();
  await dialog.getByRole("tab", { name: "As memórias" }).click();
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
  await expect(panel.getByText("Dia 5", { exact: true })).toBeVisible();
  const text = panel.getByText(note, { exact: true });
  await expect(text).toHaveCSS("white-space", "pre-wrap");
  expect(await text.textContent()).toBe(note);
  await expect(panel.locator("b")).toHaveCount(0);
  await expect(retry).toHaveCount(0);
  expect(calls).toEqual([
    "GET /fichas/tiago", "GET /fichas/tiago/memorias", "GET /fichas/tiago/memorias", "GET /fichas/tiago/memorias",
  ]);
});

test("uma resposta atrasada de outra pessoa não pinta a ficha aberta", async ({ page }) => {
  let release: (() => void) | undefined;
  const waiting = new Promise<void>((resolve) => { release = resolve; });
  let asked = false;
  const liviaTalk: CognitionInstructionsPublishedV1 = {
    avatar_id: "livia",
    parts: [{ name: "decisao", text: "A fala da Lívia." }],
    sha256: "b".repeat(64),
  };
  await page.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path === "/fichas/tiago/instrucoes") {
      asked = true;
      await waiting;
      await route.fulfill({ json: tiagoInstructions() });
      return;
    }
    if (path === "/fichas/livia/instrucoes") {
      await route.fulfill({ json: liviaTalk });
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
    const w = window as unknown as { __tiagoConsumed?: boolean; fetch: typeof fetch };
    w.__tiagoConsumed = false;
    const original = w.fetch.bind(window);
    w.fetch = async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
      const response = await original(input, init);
      if (url.endsWith("/fichas/tiago/instrucoes")) {
        const read = response.json.bind(response);
        response.json = async () => {
          const body: unknown = await read();
          w.__tiagoConsumed = true;
          return body;
        };
      }
      return response;
    };
  });
  const tiago = await openSheet(page, "do Tiago");
  await tiago.getByRole("tab", { name: "As instruções" }).click();
  await expect.poll(() => asked).toBe(true);
  await tiago.getByRole("button", { name: "Fechar" }).click();
  await expect(tiago).toBeHidden();

  const people = page.getByRole("list", { name: "Quem está no escritório" });
  await people.getByRole("button", { name: "Ver a ficha da Lívia" }).click();
  const livia = page.getByRole("dialog", { name: "Ficha da Lívia" });
  await livia.getByRole("tab", { name: "As instruções" }).click();
  const panel = livia.getByRole("tabpanel", { name: "As instruções" });
  await expect(panel.getByText("A fala da Lívia.", { exact: true })).toBeVisible();
  release?.();
  await page.waitForFunction(() => (window as unknown as { __tiagoConsumed?: boolean }).__tiagoConsumed === true);
  await page.evaluate(() => new Promise<void>((resolve) => { setTimeout(resolve, 0); }));
  await expect(panel.getByText("A fala da Lívia.", { exact: true })).toBeVisible();
  await expect(panel.getByText("Primeira linha", { exact: false })).toHaveCount(0);
});

test("fechar e reabrir no mesmo turno não deixa o evento close antigo apagar a ficha nova", async ({ page }) => {
  const livia: DataFichaV1 = { type: "campsverso.data.ficha.v1", id: "livia", name: "Lívia", role: "dev" };
  await page.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    await route.fulfill({ json: path === "/fichas/tiago" ? TIAGO : path === "/fichas/gerente" ? CAMPS : livia });
  });
  await signIn(page, "camps", "/?view=operator");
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

test("o convidado não vê as instruções e o jogador vê, sem consultá-las antes de ativar", async ({ browser }) => {
  test.setTimeout(120_000);
  const tiago: DataFichaV1 = TIAGO;
  const biaCalls: string[] = [];
  const bia = await enter(browser, "bia", "/");
  await bia.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    biaCalls.push(path);
    await route.fulfill({ json: path === "/fichas/gerente" ? CAMPS : tiago });
  });
  const biaDialog = await openSheet(bia, "do Camps");
  await expect(biaDialog.getByRole("tab")).toHaveCount(1);
  await expect(biaDialog.getByRole("tab", { name: "A ficha" })).toHaveAttribute("aria-selected", "true");
  await expect(biaDialog.getByRole("tab", { name: "As instruções" })).toHaveCount(0);
  const biaPanel = biaDialog.getByRole("tabpanel", { name: "A ficha" });
  await expect(biaPanel.getByText("Camps", { exact: true })).toBeVisible();
  expect(biaCalls).toEqual(["/fichas/gerente"]);

  const anaCalls: string[] = [];
  const ana = await enter(browser, "ana", "/?assumir=1");
  await ana.route(/\/fichas\//, async (route) => {
    const path = new URL(route.request().url()).pathname;
    anaCalls.push(path);
    await route.fulfill({ json: path.endsWith("/instrucoes") ? tiagoInstructions() : tiago });
  });
  const anaDialog = await openSheet(ana, "do Tiago");
  await expect(anaDialog.getByRole("tab", { name: "A ficha" })).toBeVisible();
  await expect(anaDialog.getByRole("tab", { name: "As instruções" })).toBeVisible();
  await expect(anaDialog.getByRole("tab", { name: "As memórias" })).toHaveCount(0);
  await expect.poll(() => anaCalls).toEqual(["/fichas/tiago"]);
});
