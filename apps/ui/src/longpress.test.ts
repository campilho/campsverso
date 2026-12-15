import { describe, expect, it } from "vitest";

import { LONG_PRESS_MS, LongPress, type Press, type Timers } from "./longpress.ts";

/** Um relógio de mentira: os temporizadores correm quando o teste manda. */
class Clock implements Timers {
  now = 0;
  private next = 1;
  private readonly due = new Map<number, { at: number; callback: () => void }>();

  set(callback: () => void, ms: number): number {
    const id = this.next++;
    this.due.set(id, { at: this.now + ms, callback });
    return id;
  }

  clear(id: number): void {
    this.due.delete(id);
  }

  advance(ms: number): void {
    this.now += ms;
    for (const [id, item] of [...this.due]) {
      if (item.at <= this.now) {
        this.due.delete(id);
        item.callback();
      }
    }
  }
}

const AT: Press = { clientX: 100, clientY: 200, pageX: 100, pageY: 260 };

function rig(): { clock: Clock; press: LongPress; opened: Press[] } {
  const clock = new Clock();
  const opened: Press[] = [];
  const press = new LongPress((p) => opened.push(p), clock);
  return { clock, press, opened };
}

describe("o toque longo", () => {
  it("abre o menu depois de meio segundo com o dedo parado, onde o dedo estava", () => {
    const { clock, press, opened } = rig();
    press.down(1, "touch", AT);
    clock.advance(LONG_PRESS_MS - 1);
    expect(opened).toEqual([]);
    clock.advance(1);
    expect(opened).toEqual([AT]);
    expect(press.swallowing).toBe(true); // o clique do fim do toque não anda
  });

  it("o toque curto é um clique: não abre o menu nem engole o clique", () => {
    const { clock, press, opened } = rig();
    press.down(1, "touch", AT);
    clock.advance(200);
    press.up(1);
    clock.advance(LONG_PRESS_MS);
    expect(opened).toEqual([]);
    expect(press.swallowing).toBe(false);
  });

  it("o dedo que escorrega pouco ainda vale; o arrasto não", () => {
    const { clock, press, opened } = rig();
    press.down(1, "touch", AT);
    press.move(1, 106, 206);
    clock.advance(LONG_PRESS_MS);
    expect(opened).toHaveLength(1);

    press.down(2, "touch", AT);
    press.move(2, 100, 230);
    clock.advance(LONG_PRESS_MS);
    expect(opened).toHaveLength(1);
    expect(press.swallowing).toBe(false);
  });

  it("o mouse não conta: ele tem o botão direito", () => {
    const { clock, press, opened } = rig();
    press.down(1, "mouse", AT);
    clock.advance(LONG_PRESS_MS * 2);
    expect(opened).toEqual([]);
  });

  it("o menu do próprio navegador (o Android) chega primeiro, e o toque longo desiste", () => {
    const { clock, press, opened } = rig();
    press.down(1, "touch", AT);
    clock.advance(LONG_PRESS_MS - 50);
    press.nativeMenu();
    clock.advance(100);
    expect(opened).toEqual([]);
  });

  it("o toque seguinte começa do zero", () => {
    const { clock, press } = rig();
    press.down(1, "touch", AT);
    clock.advance(LONG_PRESS_MS);
    press.up(1);
    press.down(2, "pen", AT);
    expect(press.swallowing).toBe(false);
    clock.advance(100);
    press.up(2);
    expect(press.swallowing).toBe(false);
  });

  it("o segundo dedo não cancela o primeiro", () => {
    const { clock, press, opened } = rig();
    press.down(1, "touch", AT);
    press.move(2, 400, 400);
    press.up(2);
    clock.advance(LONG_PRESS_MS);
    expect(opened).toHaveLength(1);
  });
});
