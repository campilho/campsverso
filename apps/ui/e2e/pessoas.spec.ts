/** As pessoas e os assentos no navegador (o M33, ADR-0104): um sandbox do escritório com o login
 * ligado e as pessoas de teste do testkit (campsverso_testkit/pessoas.py). A Ana, jogadora, assume
 * o gerente; a Bia, convidada, só vê com quem ele está; o Camps, proprietário, o toma, e a Ana fica
 * sabendo. Cada pessoa num contexto próprio do navegador: um cookie de sessão cada. */
import { expect, test, type Browser, type Page } from "@playwright/test";
import type { DataFichaV1, RealtimeCommandV1 } from "@campsverso/contracts";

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
