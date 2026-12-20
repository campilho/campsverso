/** O monitor maior (docs/design/briefing-tela-2.md, §1 e §6; ADR-0092): a hora em células do relógio
 * de 7 segmentos e a escala da sala por tamanho de janela, pela tabela do briefing. */
import { describe, expect, it } from "vitest";

import { roomLayout, shrinkSteps, type Shrink } from "./layout.ts";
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
  // A tabela do §6: a janela, a escala, o monitor e a coluna da direita.
  it.each([
    [1288, 720, 1.09, 742, 522],
    [1456, 816, 1.28, 861, 570],
    [1728, 980, 1.6, 1066, 638],
  ])("em %i x %i, a sala em %fx", (width, height, scale, monitor, right) => {
    const layout = roomLayout(width, height);
    expect(layout.scale).toBeCloseTo(scale, 2);
    expect(Math.abs(layout.monitor - monitor)).toBeLessThan(1.5);
    expect(Math.abs(layout.right - right)).toBeLessThan(1.5);
  });

  it("numa janela larga e baixa, manda a altura; numa estreita, a coluna da direita fica com 400 px", () => {
    expect(roomLayout(2400, 816).scale).toBeCloseTo(roomLayout(1456, 816).scale, 5);
    const narrow = roomLayout(1180, 1200);
    expect(narrow.right).toBeCloseTo(400, 5);
  });

  // A sala do FOS 9000 tem 32 colunas (ADR-0107): o zoom fica o mesmo, e a tela mostra as que cabem.
  it.each([
    [1288, 720, 20],
    [1456, 816, 20],
    [1728, 980, 21],
    [2400, 816, 32],
  ])("em %i x %i, a sala de 32 colunas mostra %i delas no zoom de sempre", (width, height, columns) => {
    const layout = roomLayout(width, height, 1024);
    expect(layout.scale).toBe(roomLayout(width, height).scale);
    expect(layout.view / 32).toBe(columns);
    // As colunas a mais saem da sobra do quadro, e nunca do quadro: com 403 px, ele cortava as abas.
    expect(layout.right).toBeGreaterThanOrEqual(Math.min(540, roomLayout(width, height).right));
  });

  it("a sala de 20 colunas fica como era", () => {
    expect(roomLayout(1456, 816).view).toBe(640);
    expect(roomLayout(1180, 1200, 1024).view).toBe(640);
  });

  it("numa janela muito baixa, a sala não encolhe além de 0,75x", () => {
    expect(roomLayout(1440, 400).scale).toBe(0.75);
  });
});

describe("a linha das pessoas no painel do monitor maior", () => {
  // As larguras medidas no demo com os três devs, o gerente e os dois robôs (29/nov): a linha
  // inteira, cada degrau e o espaço a 1440 e a 1180 px.
  const needs: Readonly<Record<string, number>> = { "": 1093, compact: 524, "compact,tiny": 501, "compact,tiny,mini": 290 };
  const over = (room: number) => (steps: readonly Shrink[]): boolean => (needs[steps.join(",")] ?? 0) > room;

  it("encolhe só o que precisa para caber", () => {
    expect(shrinkSteps(over(1200))).toEqual([]);
    expect(shrinkSteps(over(530))).toEqual(["compact"]);
    expect(shrinkSteps(over(501))).toEqual(["compact", "tiny"]);
    expect(shrinkSteps(over(290))).toEqual(["compact", "tiny", "mini"]);
  });

  it("com o terceiro robô (3/dez), os robôs viram um rosto só, com o +N", () => {
    // Medido no demo com o telefone: a 1.456 px, a linha tem 387 px, e os rostos dos robôs cabem; a
    // 1.288 px, ela tem 267, os rostos pedem 291, e um rosto só cabe.
    const three: Readonly<Record<string, number>> = { "": 1255, compact: 692, "compact,tiny": 423, "compact,tiny,mini": 291, "compact,tiny,mini,bench": 267 };
    const over3 = (room: number) => (steps: readonly Shrink[]): boolean => (three[steps.join(",")] ?? 0) > room;
    expect(shrinkSteps(over3(387))).toEqual(["compact", "tiny", "mini"]);
    expect(shrinkSteps(over3(267))).toEqual(["compact", "tiny", "mini", "bench"]);
  });

  it("se nada couber, fica no menor, e a linha rola de lado", () => {
    expect(shrinkSteps(over(200))).toEqual(["compact", "tiny", "mini", "bench"]);
  });
});
