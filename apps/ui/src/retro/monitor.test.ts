/** O monitor maior (docs/design/briefing-tela-2.md, §1 e §6; ADR-0092): a hora em células do relógio
 * de 7 segmentos e a escala da sala por tamanho de janela, pela tabela do briefing. */
import { describe, expect, it } from "vitest";

import { roomLayout } from "./layout.ts";
import { clockCells, clockLabel, digitCells, SEVENSEG_CELLS } from "./sevenseg.ts";

describe("o relógio de 7 segmentos", () => {
  it("a hora vira células, com os dois pontos no meio", () => {
    expect(clockCells("10:59")).toEqual(["1", "0", ":", "5", "9"]);
    expect(clockCells("07:05:42")).toEqual(["0", "7", ":", "0", "5"]); // os segundos ficam de fora
    expect(clockLabel("10:59")).toBe("10:59");
  });

  it("sem hora conhecida, --:--", () => {
    expect(clockCells("")).toEqual(["-", "-", ":", "-", "-"]);
    expect(clockCells("?")).toEqual(["-", "-", ":", "-", "-"]);
    expect(clockLabel("")).toBe("hora desconhecida");
  });

  it("cada dígito aponta a sua célula da folha", () => {
    expect(SEVENSEG_CELLS).toHaveLength(14);
    expect(digitCells("10:59")).toEqual([1, 0, 5, 9]);
    expect(digitCells("")).toEqual([10, 10, 10, 10]); // o "-", só o segmento do meio
  });
});

describe("a escala da sala no monitor maior", () => {
  // A tabela do briefing-tela-6.md, §1: a janela, a escala, o monitor e a coluna da direita.
  it.each([
    [1180, 820, 1, 684, 472],
    [1288, 720, 1.03, 702, 562],
    [1456, 816, 1.21, 822, 610],
  ])("em %i x %i, a sala em %fx", (width, height, scale, monitor, right) => {
    const layout = roomLayout(width, height);
    expect(layout.scale).toBeCloseTo(scale, 2);
    expect(Math.abs(layout.monitor - monitor)).toBeLessThan(1.5);
    expect(Math.abs(layout.right - right)).toBeLessThan(1.5);
  });

  it("numa janela larga e baixa, manda a altura; numa estreita, a coluna da direita fica com 472 px", () => {
    expect(roomLayout(1790, 816).scale).toBeCloseTo(roomLayout(1456, 816).scale, 5);
    const narrow = roomLayout(1180, 1200);
    expect(narrow.right).toBeCloseTo(472, 5);
  });

  // No iPad em pé, a sala fica em 1x, e mostra o que a largura da janela deixa.
  it.each([
    [768, 1024, 708],
    [820, 1180, 760],
    [1100, 800, 1024],
  ])("em %i x %i, a sala em 1x com %i px à vista", (width, height, view) => {
    expect(roomLayout(width, height, 1024)).toMatchObject({ scale: 1, view, monitor: width - 16 });
    expect(roomLayout(width, height).view).toBe(640); // a sala de 20 colunas cabe inteira
  });

  // A sala do FOS 9000 tem 32 colunas (ADR-0107): o zoom fica o mesmo, e a tela mostra as que cabem.
  it.each([
    [1288, 720, 20],
    [1456, 816, 20],
    [1920, 1080, 23],
    [2400, 816, 32],
  ])("em %i x %i, a sala de 32 colunas mostra %i delas no zoom de sempre", (width, height, columns) => {
    const layout = roomLayout(width, height, 1024);
    expect(layout.scale).toBe(roomLayout(width, height).scale);
    expect(layout.view / 32).toBe(columns);
    // As colunas a mais saem da sobra do quadro, e nunca do quadro: sem 600 px, não cabem duas fichas.
    expect(layout.right).toBeGreaterThanOrEqual(Math.min(600, roomLayout(width, height).right));
  });

  it("a sala de 20 colunas fica como era", () => {
    expect(roomLayout(1456, 816).view).toBe(640);
    expect(roomLayout(1180, 1200, 1024).view).toBe(640);
  });

  it("numa janela muito baixa, a sala não encolhe além de 0,75x", () => {
    expect(roomLayout(1440, 400).scale).toBe(0.75);
  });
});
