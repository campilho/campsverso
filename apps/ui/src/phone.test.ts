import type { ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { phoneView } from "./phone.ts";

function state(phone?: ObserverState["phone"]): ObserverState {
  return {
    tick: 0,
    day: 1,
    phase: "manha",
    clock: { mode: "continuous", scale: 1, paused: false },
    weather: {},
    entities: {},
    containers: {},
    motion: {},
    actions: {},
    needs: {},
    asleep: {},
    controllers: {},
    decisions: {},
    ...(phone === undefined ? {} : { phone }),
  };
}

const NOW = Date.parse("2026-12-07T13:00:01.250Z"); // 10h em São Paulo
const CODE = { alive: true, paired: false, code: "AJ9YKM4Q", expires_at: "2026-12-07T13:10:00.000Z" };

describe("o telefone na gaveta do operador (ADR-0098, o passo 7)", () => {
  it("some num mundo sem a central", () => {
    expect(phoneView(state(), NOW)).toBeUndefined();
  });

  it("sem telefone e sem código, o botão", () => {
    expect(phoneView(state({ alive: true, paired: false }), NOW)).toEqual({ kind: "off" });
  });

  it("o código, o /start e a hora em que vence, na hora do escritório", () => {
    expect(phoneView(state(CODE), NOW)).toEqual({ kind: "code", code: "AJ9YKM4Q", until: "10:10", start: "/start AJ9YKM4Q" });
  });

  it("o código vencido some antes do próximo sinal", () => {
    expect(phoneView(state(CODE), Date.parse("2026-12-07T13:10:00.000Z"))).toEqual({ kind: "off" });
  });

  it("pareado, e a central sem sinal", () => {
    expect(phoneView(state({ alive: true, paired: true }), NOW)).toEqual({ kind: "paired" });
    expect(phoneView(state({ alive: false, paired: false }), NOW)).toEqual({ kind: "silent" });
  });
});
