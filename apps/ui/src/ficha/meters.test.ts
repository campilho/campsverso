import type { CognitionInstructionsPublishedV1, LiveMemoriesV1 } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { beliefsMeter, programMeter } from "./meters.ts";

type Parts = CognitionInstructionsPublishedV1["parts"];
type Belief = LiveMemoriesV1["beliefs"][number];

const letters = (count: number): string => "a".repeat(count);

const belief = (statement: string, extra: Partial<Belief> = {}): Belief => ({
  belief_id: "bel-0001",
  statement,
  confidence: 0.9,
  first_day: 1,
  last_day: 2,
  ...extra,
});

describe("o medidor de Programar", () => {
  it("soma maos, com o começo comum, fos e regras, e deixa de fora as outras conversas", () => {
    const common = letters(2_000);
    const parts: Parts = [
      { name: "sessao", text: `${common}${letters(700)}` },
      { name: "maos", text: `${common}${letters(3_000)}` },
      { name: "conversa", text: `${common}${letters(900)}` },
      { name: "reuniao", text: letters(800) },
      { name: "fos", text: letters(1_055) },
      { name: "regras", text: letters(1_500) },
      { name: "parte_nova", text: letters(600) },
    ];
    expect(programMeter({ parts })).toEqual({ total: 7_555, limit: 12_000, label: "Programar: 7.555 de 12.000 letras" });
  });

  it("conta as marcas do Markdown, os espaços e as quebras, e um emoji como uma letra", () => {
    expect(programMeter({ parts: [{ name: "maos", text: "# Olá\n\n**é** 🙂" }] })?.total).toBe(14);
  });

  it("não existe para o gerente, que também publica as regras da casa", () => {
    const parts: Parts = [
      { name: "mesa", text: letters(5_000) },
      { name: "decisao", text: letters(5_000) },
      { name: "reuniao", text: letters(5_000) },
      { name: "regras", text: letters(5_000) },
    ];
    expect(programMeter({ parts })).toBeUndefined();
  });

  it.each([
    [9_599, "9.599", undefined],
    [9_600, "9.600", "Perto do limite"],
    [9_601, "9.601", "Perto do limite"],
    [11_999, "11.999", "Perto do limite"],
    [12_000, "12.000", "Perto do limite"],
    [12_001, "12.001", "Passou do limite"],
  ])("com %i letras", (total, shown, warning) => {
    const result = programMeter({ parts: [{ name: "maos", text: letters(total - 100) }, { name: "regras", text: letters(100) }] });
    expect(result?.total).toBe(total);
    expect(result?.label).toBe(`Programar: ${shown} de 12.000 letras`);
    expect(result?.warning).toBe(warning);
  });
});

describe("o medidor de Crenças", () => {
  it("soma só o texto das crenças, com a retirada, sem os detalhes", () => {
    const beliefs = [belief(letters(1_000)), belief(letters(660), { belief_id: "bel-0002", retracted: true, source_kind: "reflection" })];
    expect(beliefsMeter({ beliefs })).toEqual({ total: 1_660, limit: 4_000, label: "Crenças: 1.660 de 4.000 letras" });
  });

  it("sem crenças, fica em zero e sem aviso", () => {
    expect(beliefsMeter({ beliefs: [] })).toEqual({ total: 0, limit: 4_000, label: "Crenças: 0 de 4.000 letras" });
  });

  it.each([
    [3_199, "3.199", undefined],
    [3_200, "3.200", "Perto do limite"],
    [3_201, "3.201", "Perto do limite"],
    [3_999, "3.999", "Perto do limite"],
    [4_000, "4.000", "Perto do limite"],
    [4_001, "4.001", "Passou do limite"],
  ])("com %i letras", (total, shown, warning) => {
    const result = beliefsMeter({ beliefs: [belief(letters(total - 100)), belief(letters(100))] });
    expect(result.total).toBe(total);
    expect(result.label).toBe(`Crenças: ${shown} de 4.000 letras`);
    expect(result.warning).toBe(warning);
  });
});
