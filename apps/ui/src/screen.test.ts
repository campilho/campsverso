import { describe, expect, it } from "vitest";
import type { ObserverState } from "@campsverso/contracts";
import { panelOf, worldScreen } from "./screen.ts";

const world = (kind: string): ObserverState => ({ entities: { x: { kind, attributes: {} } } }) as unknown as ObserverState;

describe("a tela que o mundo pede", () => {
  it("é a que o cartucho declara", () => {
    const declared = { frame: "office", panel: "catalogo" };
    expect(worldScreen(declared, world("plot"))).toEqual(declared);
  });

  it("sem declaração, sai do que há no mundo: o quadro faz dele um escritório", () => {
    expect(worldScreen(undefined, world("board"))).toEqual({ frame: "office", panel: "board" });
    expect(worldScreen(undefined, world("plot"))).toEqual({ frame: "farm", panel: "farm" });
  });

  it("um painel que a tela não conhece cai no padrão", () => {
    const known = { board: "o quadro" };
    expect(panelOf(known, "board", "padrão")).toBe("o quadro");
    expect(panelOf(known, "catalogo", "padrão")).toBe("padrão");
    expect(panelOf(known, "constructor", "padrão")).toBe("padrão");
  });
});
