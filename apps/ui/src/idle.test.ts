/** A soltura por inatividade (o plano do M32, §7): o aviso um minuto antes, o soltar uma vez, e a
 * conta que recomeça com um toque ou sem o avatar. */
import { describe, expect, it } from "vitest";

import { IDLE_WARNING_MS, IdleWatch } from "./idle.ts";

const LIMIT = 600_000; // os 10 minutos do escritório vivo

describe("a soltura por inatividade", () => {
  it("avisa um minuto antes e solta uma vez só", () => {
    const watch = new IdleWatch(0);
    expect(watch.step(LIMIT - IDLE_WARNING_MS - 1, true, LIMIT)).toBe("quieto");
    expect(watch.step(LIMIT - IDLE_WARNING_MS, true, LIMIT)).toBe("aviso");
    expect(watch.left(LIMIT - 30_000, LIMIT)).toBe(30);
    expect(watch.step(LIMIT, true, LIMIT)).toBe("soltar");
    expect(watch.step(LIMIT + 5_000, true, LIMIT)).toBe("quieto"); // à espera do fato
  });

  it("um toque recomeça a conta", () => {
    const watch = new IdleWatch(0);
    expect(watch.step(LIMIT - 10_000, true, LIMIT)).toBe("aviso");
    watch.touch(LIMIT - 5_000);
    expect(watch.step(LIMIT + 1_000, true, LIMIT)).toBe("quieto");
    expect(watch.step(2 * LIMIT - 5_000, true, LIMIT)).toBe("soltar");
  });

  it("sem o avatar, ou sem o tempo do gateway, não conta", () => {
    const watch = new IdleWatch(0);
    expect(watch.step(2 * LIMIT, false, LIMIT)).toBe("quieto");
    expect(watch.step(2 * LIMIT + 1_000, true, LIMIT)).toBe("quieto"); // assumiu agora
    expect(watch.step(5 * LIMIT, true, undefined)).toBe("quieto"); // fora do escritório
    expect(watch.step(5 * LIMIT + LIMIT, true, LIMIT)).toBe("soltar");
  });
});
