/** As pessoas e os assentos no navegador (o M33, ADR-0104): um sandbox do escritório com o login
 * ligado e as pessoas de teste do testkit (campsverso_testkit/pessoas.py). A Ana, jogadora, assume
 * o gerente; a Bia, convidada, só vê com quem ele está; o Camps, proprietário, o toma, e a Ana fica
 * sabendo. Cada pessoa num contexto próprio do navegador: um cookie de sessão cada. */
import { expect, test, type Browser, type Page } from "@playwright/test";

// As senhas de teste do sandbox descartável (as mesmas de TEST_PEOPLE, no testkit).
const PEOPLE = {
  camps: "senha-de-teste-camps",
  ana: "senha-de-teste-ana",
  bia: "senha-de-teste-bia",
} as const;

async function enter(browser: Browser, login: keyof typeof PEOPLE, path: string): Promise<Page> {
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto(path);
  await expect(page).toHaveURL(/\/entrar/); // sem sessão, a tela manda à entrada
  await page.getByLabel("Login").fill(login);
  await page.getByLabel("Senha").fill(PEOPLE[login]);
  await page.getByRole("button", { name: "Entrar" }).click();
  await expect(page).not.toHaveURL(/\/entrar/);
  return page;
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
