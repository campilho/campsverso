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
  await camps.getByRole("button", { name: "Tomar o gerente" }).click({ timeout: 30_000 });
  await expect(camps.locator(".hud")).toContainText("human/camps", { timeout: 30_000 });
  await expect(ana.getByText("Camps tomou o gerente.")).toBeVisible({ timeout: 30_000 });
  await expect(ana.getByRole("button", { name: "O gerente está com Camps" })).toBeDisabled();
  await expect(bia.getByRole("button", { name: "O gerente está com Camps" })).toBeDisabled();
});
