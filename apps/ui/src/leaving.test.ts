import { describe, expect, it } from "vitest";

import { Leaving, type LeavingInput } from "./leaving.ts";

const at = (now: number, more: Partial<LeavingInput> = {}): LeavingInput => ({ now, mine: true, free: true, summoned: [], ...more });

describe("soltar o gerente (a tela 6, §6)", () => {
  it("sem dispensar, solta na hora, e só acaba quando o gerente não está mais com a tela", () => {
    const leaving = new Leaving({ dismissAll: false, exits: false });
    expect(leaving.step(at(0, { free: false, summoned: ["livia"] }))).toBeUndefined(); // no meio de uma ação
    expect(leaving.step(at(10, { summoned: ["livia"] }))).toEqual({ kind: "release" });
    expect(leaving.released).toBe(true);
    expect(leaving.step(at(20))).toBeUndefined(); // não manda duas vezes
    expect(leaving.step(at(30, { mine: false }))).toEqual({ kind: "done" });
  });

  it("dispensa um de cada vez, espera cada um e só então solta", () => {
    const leaving = new Leaving({ dismissAll: true, exits: false });
    const all = ["livia", "tiago"];
    expect(leaving.step(at(0, { summoned: all }))).toEqual({ kind: "dismiss", dev: "livia" });
    expect(leaving.step(at(16, { summoned: all }))).toBeUndefined(); // o kernel ainda não respondeu
    expect(leaving.step(at(900, { summoned: all, free: false }))).toBeUndefined(); // os 3 segundos
    expect(leaving.step(at(3100, { summoned: ["tiago"] }))).toEqual({ kind: "dismiss", dev: "tiago" });
    expect(leaving.step(at(3200, { summoned: ["tiago"] }))).toBeUndefined();
    expect(leaving.step(at(6200))).toEqual({ kind: "release" });
  });

  it("uma dispensa que não acontece não prende o gerente", () => {
    const leaving = new Leaving({ dismissAll: true, exits: false });
    expect(leaving.step(at(0, { summoned: ["livia"] }))).toEqual({ kind: "dismiss", dev: "livia" });
    expect(leaving.step(at(14_000, { summoned: ["livia"] }))).toBeUndefined();
    expect(leaving.step(at(15_000, { summoned: ["livia"] }))).toEqual({ kind: "release" });
  });

  it("com o sair, a sessão só acaba depois de o gerente ficar livre, ou de esperar demais", () => {
    const leaving = new Leaving({ dismissAll: false, exits: true });
    expect(leaving.step(at(0))).toEqual({ kind: "release" });
    expect(leaving.step(at(4000))).toBeUndefined();
    expect(leaving.step(at(4100, { mine: false }))).toEqual({ kind: "exit" });
    const lost = new Leaving({ dismissAll: false, exits: true });
    lost.step(at(0));
    expect(lost.step(at(5001))).toEqual({ kind: "exit" });
  });
});
