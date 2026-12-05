/** O recado do telefone (o M29, o passo 5): na fila até o "Lido", que só a tela lembra. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { NOTED, ReadNotes, notesOf, phoneName } from "./notes.ts";

const room = {
  entities: { gerente: { kind: "avatar", display_name: "Camps", attributes: { papel: "gerente" } } },
} as unknown as ObserverState;

function at(type: string, data: Record<string, unknown>, tick: number, id: string): EnvelopeV1 {
  return { id, type, data, tick, visibility: "observer" } as unknown as EnvelopeV1;
}

class Memory {
  readonly items = new Map<string, string>();
  getItem(key: string): string | null {
    return this.items.get(key) ?? null;
  }
  setItem(key: string, value: string): void {
    this.items.set(key, value);
  }
}

describe("o recado do telefone", () => {
  it("vem da linha do tempo com o nome de quem leva o telefone, menos os lidos", () => {
    const timeline = [
      at(NOTED, { by: "gerente", text: "Amanhã eu olho o PR." }, 100, "n1"),
      at("campsverso.avatar.spoke.v1", { avatar_id: "gerente", text: "oi" }, 110, "s1"),
      at(NOTED, { by: "gerente", text: "Pode ir para casa." }, 120, "n2"),
    ];
    expect(phoneName(room, "gerente")).toBe("Camps (telefone)");
    expect(notesOf(timeline, room, new Set(["n1"]))).toEqual([
      { id: "n2", by: "gerente", name: "Camps (telefone)", text: "Pode ir para casa.", tick: 120 },
    ]);
  });

  it("o lido fica no armazenamento, por mundo, e o armazenamento torto vale como vazio", () => {
    const storage = new Memory();
    const read = new ReadNotes("office-campsverso-04", storage);
    read.add("n1");
    read.add("n1");
    expect([...new ReadNotes("office-campsverso-04", storage).set]).toEqual(["n1"]);
    expect([...new ReadNotes("office-campsverso-03", storage).set]).toEqual([]);
    storage.setItem("campsverso.recados-lidos.torto", "{não é json");
    expect([...new ReadNotes("torto", storage).set]).toEqual([]);
    expect([...new ReadNotes("sem", undefined).set]).toEqual([]);
  });
});
