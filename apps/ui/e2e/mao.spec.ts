/** A mão levantada na tela (o M29, ADR-0098), num mundo só deste teste, que começa às 08:59. O demo
 * corre a 72×: na fila dos testes do escritório, uma máquina mais lenta chegava aqui perto das 18:00
 * do mundo, e o Kenji ia embora no meio da pergunta (o CI de 19/dez). */
import { expect, test } from "@playwright/test";

import { SHOTS, startClock } from "./tela.ts";

test("a mão levantada: a mãozinha sobre o dev, a fila na conversa e a resposta pelo botão (o M29)", async ({ page }) => {
  test.setTimeout(240_000);
  await page.goto("/?assumir=1");
  await startClock(page);
  await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  await page.getByRole("button", { name: "72×", exact: true }).click();
  const raised = page.getByRole("region", { name: "Mãos levantadas" });
  await expect(raised).toBeHidden(); // sem mão aberta, a fila não aparece
  // O dev-script pergunta quando o pedido traz a linha "Pergunta:" (o demo, sem modelo).
  await page.getByRole("button", { name: "Escrever pedido" }).click();
  const clipboard = page.getByRole("dialog", { name: "Novo pedido" });
  await clipboard.getByRole("textbox", { name: "Título" }).fill("Os recados do dia");
  await clipboard
    .getByRole("textbox", { name: "O que fazer" })
    .fill("Gravar os recados da sala.\nPergunta: um arquivo por dia ou um só? (um por dia / um só)");
  await clipboard.getByRole("combobox", { name: "Para quem" }).selectOption({ label: "Kenji" });
  await clipboard.getByRole("button", { name: "Pôr no quadro" }).click();
  const card = raised.getByRole("article", { name: "O Kenji pergunta no pedido 1" });
  await expect(card).toBeVisible({ timeout: 180_000 });
  // Na barra, o cartão do Kenji fica amarelo, e o clique leva à pergunta dele (a tela 6).
  const onBar = page.getByRole("button", { name: /^Abrir a pergunta do Kenji: espera você, pedido 1, / });
  await expect(onBar).toBeVisible();
  await onBar.click();
  await expect(card.getByRole("textbox")).toBeFocused();
  await page.screenshot({ path: `${SHOTS}/escritorio-mao-na-barra.png` });
  await expect(card.locator(".retro-raised-question")).toHaveText("um arquivo por dia ou um só?");
  await expect(card.locator(".retro-raised-fallback")).toHaveText("Se ninguém responder: Sigo por: um por dia.");
  // Pela classe: com a mão aberta, as falas ficam escondidas, e o papel não acha o que está escondido.
  const log = page.locator(".retro-talk-log");
  // A pergunta é uma fala do Kenji, com a marca da mão e o pedido (o passo 7b).
  const asked = log.locator(".retro-say.hand");
  await expect(asked.locator(".retro-bubble")).toHaveText("um arquivo por dia ou um só?");
  await expect(asked.locator(".retro-say-meta")).toContainText("Kenji · ✋ pedido 1");
  // Com a mão aberta, a conversa aumenta sozinha. Numa janela baixa (o print de 6/dez), o cartão
  // fica dentro do painel, no lugar das falas (a ADR-0112), e o campo de falar continua à vista.
  const talk = page.locator(".retro-talk");
  await expect(talk).toHaveClass(/\bbig\b/);
  await page.setViewportSize({ width: 1280, height: 640 }); // a sala e a coluna lado a lado (a partir de 1180 px)
  const inside = async (part: string, frame = ".retro-talk"): Promise<boolean> => {
    const outer = await page.locator(frame).boundingBox();
    const box = await page.locator(frame).locator(part).first().boundingBox();
    return outer !== null && box !== null && box.y >= outer.y - 1 && box.y + box.height <= outer.y + outer.height + 1;
  };
  await expect.poll(() => inside(".retro-talk-raised")).toBe(true);
  await expect.poll(() => inside(".retro-talk-write")).toBe(true);
  // O cartão inteiro à vista, sem rolar: a pergunta e os botões da resposta. Para isso o quadro
  // mostra só o cabeçalho, e as falas saem (o cartão ficava com 46 px no primeiro conserto).
  await expect(page.locator(".retro-cork")).toBeHidden();
  await expect.poll(() => inside(".retro-raised-options", ".retro-raised")).toBe(true);
  await expect(log).toBeHidden();
  await page.screenshot({ path: `${SHOTS}/escritorio-mao-janela-baixa.png` });
  await page.setViewportSize({ width: 1300, height: 900 });
  await expect(page.locator(".retro-cork")).toBeVisible(); // na janela alta, a fileira de fichas fica
  // A mãozinha no balão sobre a cabeça dele, no lugar do ícone da ação.
  const head = (who: string): Promise<string | undefined> =>
    page.evaluate((id) => (window as unknown as { campsverso: { head(id: string): string | undefined } }).campsverso.head(id), who);
  await expect.poll(() => head("kenji"), { timeout: 15_000 }).toBe("mao");
  // A fala "Peguei o pedido 1" (uns 5 s) cobre o balão perto da parede de cima: o retrato espera ela
  // sumir, e a mão continua levantada (ela só vence em 4 horas do dev na sala).
  await page.waitForTimeout(6_000);
  expect(await head("kenji")).toBe("mao");
  await page.screenshot({ path: `${SHOTS}/escritorio-mao.png` });
  // O botão responde de onde o gerente estiver: a mão sai da fila, e o dev repete a resposta.
  await card.getByRole("button", { name: "um só", exact: true }).click();
  await expect(raised).toBeHidden({ timeout: 30_000 });
  await expect(talk).not.toHaveClass(/\bbig\b/); // a fila esvaziou: a conversa volta ao tamanho de antes
  // A resposta é a fala do gerente, e a pergunta fica na conversa depois de sair da fila.
  await expect(log.locator(".retro-say.mine .retro-bubble").last()).toHaveText("um só", { timeout: 30_000 });
  await expect(log.locator(".retro-say.mine .retro-say-meta").last()).toContainText("→ Kenji · ✋ pedido 1"); // a quem vai (6/dez)
  await expect(asked).toBeVisible();
  await expect(log).toContainText("Certo: um só.", { timeout: 60_000 });
  await expect.poll(() => head("kenji"), { timeout: 15_000 }).not.toBe("mao");
  // A página recarregada volta com a pergunta e a resposta na conversa.
  await page.reload();
  await expect(page.locator(".retro-talk").getByRole("log").locator(".retro-say.hand .retro-bubble")).toHaveText("um arquivo por dia ou um só?", {
    timeout: 45_000,
  });
});
