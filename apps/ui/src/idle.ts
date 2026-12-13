/** A soltura por inatividade (o plano do M32, §7; ADR-0103). Com a aba aberta e a tela do Mac
 * bloqueada, a conexão continua viva e o gerente fica com o humano: a mente dele não telefona, e a
 * pergunta de um dev espera horas. Sem mouse, teclado ou toque pelo tempo do welcome
 * (`idle_release_seconds`), a tela solta o gerente, depois de um minuto de aviso. A aba fechada é
 * com o gateway (`gateway.release.after_seconds`). */

/** O aviso antes de soltar. */
export const IDLE_WARNING_MS = 60_000;

export type IdleStep = "quieto" | "aviso" | "soltar";

export class IdleWatch {
  private last: number;
  private released = false;

  constructor(now: number) {
    this.last = now;
  }

  /** Alguém mexeu na tela. */
  touch(now: number): void {
    this.last = now;
    this.released = false;
  }

  /** O que fazer agora: nada, avisar ou soltar (uma vez). Sem o avatar, ou sem o tempo do
   * gateway, a conta recomeça: ela vale a partir de assumir. */
  step(now: number, mine: boolean, limitMs: number | undefined): IdleStep {
    if (!mine || limitMs === undefined) {
      this.touch(now);
      return "quieto";
    }
    if (this.released) {
      return "quieto"; // o soltar já foi; até o fato chegar, nada de mandar de novo
    }
    const idle = now - this.last;
    if (idle >= limitMs) {
      this.released = true;
      return "soltar";
    }
    return idle >= limitMs - IDLE_WARNING_MS ? "aviso" : "quieto";
  }

  /** Os segundos que faltam para soltar, para o aviso. */
  left(now: number, limitMs: number): number {
    return Math.max(0, Math.ceil((limitMs - (now - this.last)) / 1000));
  }
}
