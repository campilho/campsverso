/** O toque longo (o M33, a parte 3; ADR-0104): meio segundo com o dedo parado no mapa abre o menu
 * de ações, como o botão direito do mouse. O iPhone e o iPad não mandam o `contextmenu` num toque
 * longo; o Android manda, e aí quem abre o menu é ele, e o toque longo não abre de novo.
 *
 * A máquina de estados não conhece o DOM, para os testes; o `listenLongPress` a liga ao elemento. */

export const LONG_PRESS_MS = 500;
/** Quanto o dedo pode escorregar sem virar arrasto (em px da tela). */
export const SLOP_PX = 10;

export interface Press {
  clientX: number;
  clientY: number;
  pageX: number;
  pageY: number;
}

export interface Timers {
  set(callback: () => void, ms: number): number;
  clear(id: number): void;
}

interface Pending {
  timer: number;
  pointer: number;
  x: number;
  y: number;
}

export class LongPress {
  private pending: Pending | undefined;
  private fired = false;
  private readonly onPress: (press: Press) => void;
  private readonly timers: Timers;

  constructor(onPress: (press: Press) => void, timers: Timers) {
    this.onPress = onPress;
    this.timers = timers;
  }

  /** O dedo encostou. O mouse não conta: ele tem o botão direito. */
  down(pointer: number, kind: string, press: Press): void {
    this.cancel();
    this.fired = false;
    if (kind === "mouse") {
      return;
    }
    const timer = this.timers.set(() => {
      this.pending = undefined;
      this.fired = true;
      this.onPress(press);
    }, LONG_PRESS_MS);
    this.pending = { timer, pointer, x: press.clientX, y: press.clientY };
  }

  /** O dedo andou: passou da folga, é um arrasto, e não um toque longo. */
  move(pointer: number, x: number, y: number): void {
    const pending = this.pending;
    if (pending?.pointer === pointer && Math.hypot(x - pending.x, y - pending.y) > SLOP_PX) {
      this.cancel();
    }
  }

  /** O dedo saiu antes do tempo, ou o navegador tomou o gesto. */
  up(pointer: number): void {
    if (this.pending?.pointer === pointer) {
      this.cancel();
    }
  }

  /** O `contextmenu` do próprio navegador (o Android): ele abre o menu, e o toque longo desiste. */
  nativeMenu(): void {
    this.cancel();
  }

  /** O clique e o `contextmenu` que vêm depois de um toque longo não valem: o menu já abriu. */
  get swallowing(): boolean {
    return this.fired;
  }

  private cancel(): void {
    if (this.pending !== undefined) {
      this.timers.clear(this.pending.timer);
      this.pending = undefined;
    }
  }
}

const WINDOW_TIMERS: Timers = {
  set: (callback, ms) => window.setTimeout(callback, ms),
  clear: (id) => {
    window.clearTimeout(id);
  },
};

/** Liga o toque longo ao elemento: `onPress` recebe onde o dedo estava. */
export function listenLongPress(element: HTMLElement, onPress: (press: Press) => void): LongPress {
  const press = new LongPress(onPress, WINDOW_TIMERS);
  element.addEventListener("pointerdown", (event) => {
    const { clientX, clientY, pageX, pageY } = event;
    press.down(event.pointerId, event.pointerType, { clientX, clientY, pageX, pageY });
  });
  element.addEventListener("pointermove", (event) => {
    press.move(event.pointerId, event.clientX, event.clientY);
  });
  for (const kind of ["pointerup", "pointercancel"] as const) {
    element.addEventListener(kind, (event) => {
      press.up(event.pointerId);
    });
  }
  const swallow = (event: Event): void => {
    if (press.swallowing) {
      event.preventDefault();
      event.stopImmediatePropagation();
    } else if (event.type === "contextmenu") {
      press.nativeMenu();
    }
  };
  element.addEventListener("click", swallow, { capture: true });
  element.addEventListener("contextmenu", swallow, { capture: true });
  return press;
}
