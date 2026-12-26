/** Soltar o gerente, passo a passo (docs/design/briefing-tela-6.md, §6): dispensar quem ficou, se foi
 * pedido, soltar, e sair do escritório, se foi pedido. Puro: a cada quadro a tela pergunta o que
 * fazer agora e manda.
 *
 * A dispensa leva 3 segundos, e soltar antes a cancelaria: por isso uma de cada vez, e o soltar no
 * fim. */

/** Quanto esperar por uma dispensa que não aconteceu (recusada, ou perdida numa queda). */
const DISMISS_WAIT_MS = 15_000;
/** Quanto esperar o kernel devolver o gerente antes de desistir, ou de sair assim mesmo: sem nenhuma
 * tela, o gateway o solta em dois minutos (ADR-0103). */
const RELEASE_WAIT_MS = 5_000;

export interface LeavingInput {
  readonly now: number;
  /** O gerente ainda está com esta tela. */
  readonly mine: boolean;
  /** O gerente pode começar outra ação. */
  readonly free: boolean;
  /** Os devs convocados agora, na sala ou a caminho. */
  readonly summoned: readonly string[];
}

export type LeavingOrder =
  | { readonly kind: "dismiss"; readonly dev: string }
  | { readonly kind: "release" }
  /** Acabou: a tela sai do escritório, ou só esquece que estava soltando. */
  | { readonly kind: "exit" }
  | { readonly kind: "done" };

export class Leaving {
  private readonly dismissAll: boolean;
  readonly exits: boolean;
  private readonly asked = new Set<string>();
  private last: { readonly dev: string; readonly at: number } | undefined;
  private releasedAt: number | undefined;

  constructor(options: { readonly dismissAll: boolean; readonly exits: boolean }) {
    this.dismissAll = options.dismissAll;
    this.exits = options.exits;
  }

  /** O pedido de soltar já foi ao kernel: não dá mais para ficar. */
  get released(): boolean {
    return this.releasedAt !== undefined;
  }

  step({ now, mine, free, summoned }: LeavingInput): LeavingOrder | undefined {
    if (!mine || (this.releasedAt !== undefined && now - this.releasedAt > RELEASE_WAIT_MS)) {
      return { kind: this.exits ? "exit" : "done" };
    }
    if (this.releasedAt !== undefined || !free) {
      return undefined;
    }
    if (this.dismissAll) {
      const { last } = this;
      if (last !== undefined && summoned.includes(last.dev) && now - last.at < DISMISS_WAIT_MS) {
        return undefined;
      }
      const dev = summoned.find((id) => !this.asked.has(id));
      if (dev !== undefined) {
        this.asked.add(dev);
        this.last = { dev, at: now };
        return { kind: "dismiss", dev };
      }
    }
    this.releasedAt = now;
    return { kind: "release" };
  }
}
