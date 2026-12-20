/** O que os testes no navegador têm em comum: onde ficam as telas salvas e o centro de um tile. */
import { expect, type Page } from "@playwright/test";

export const SHOTS = "test-results/telas";

/** O centro de um tile do mapa na tela. A tela diz onde, pela câmera (o mapa maior rola, ADR-0067);
 * sem o ajudante, a conta pelo tamanho do canvas do Phaser (32 px por tile, câmera parada). */
export async function tile(page: Page, x: number, y: number, dragged = false): Promise<{ x: number; y: number }> {
  const point = await page.evaluate(
    ([tx, ty]) => (window as unknown as { campsverso?: { tileCenter(x: number, y: number): { x: number; y: number } | undefined } }).campsverso?.tileCenter(tx, ty),
    [x, y] as const,
  );
  const canvas = page.locator(".phaser canvas");
  if (point !== undefined) {
    // Uma sala maior que a tela (ADR-0107): o tile que ficou de fora vem com o arrasto, como a
    // pessoa faz; a câmera então para de seguir, e o lugar devolvido vale até ela mexer de novo.
    const view = await canvas.boundingBox();
    const inside = (from: number, size: number, at: number): boolean => at > from + 4 && at < from + size - 4;
    if (dragged || view === null || (inside(view.x, view.width, point.x) && inside(view.y, view.height, point.y))) {
      return point;
    }
    const middle = { x: view.x + view.width / 2, y: view.y + view.height / 2 };
    const reach = (by: number, size: number): number => Math.max(-size * 0.45, Math.min(size * 0.45, by));
    const start = { x: middle.x - reach(middle.x - point.x, view.width), y: middle.y - reach(middle.y - point.y, view.height) };
    await page.mouse.move(start.x, start.y);
    await page.mouse.down();
    await page.mouse.move(middle.x, middle.y, { steps: 6 });
    await page.mouse.up();
    await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
    return tile(page, x, y, true);
  }
  const box = await canvas.boundingBox();
  const size = await canvas.evaluate((c: HTMLCanvasElement) => ({ width: c.width, height: c.height }));
  if (box === null) {
    throw new Error("o canvas do Phaser não está na tela");
  }
  return {
    x: box.x + ((x + 0.5) * 32 * box.width) / size.width,
    y: box.y + ((y + 0.5) * 32 * box.height) / size.height,
  };
}

/** Solta o relógio do mundo que nasceu parado, para o dia começar junto com o teste e não com o
 * servidor. Numa repetição do teste, o relógio já anda, e não há o que soltar. */
export async function startClock(page: Page): Promise<void> {
  const resume = page.getByRole("button", { name: "Retomar (P)" });
  const pause = page.getByRole("button", { name: "Pausar (P)" });
  await expect(resume.or(pause)).toBeEnabled({ timeout: 45_000 });
  // Na primeira vez que o humano assume o gerente, a janela dos comandos abre por cima dos botões.
  await expect(page.getByRole("button", { name: "Soltar o gerente" })).toBeEnabled({ timeout: 45_000 });
  const understood = page.getByRole("button", { name: "Entendi" });
  if (await understood.isVisible()) {
    await understood.click();
  }
  if (await resume.isVisible()) {
    await resume.click();
  }
  await expect(pause).toBeVisible();
}
