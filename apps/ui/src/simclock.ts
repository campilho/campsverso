/** O relógio que a tela mostra entre um evento e outro (ADR-0050).
 *
 * Tick quieto não gera evento: o estado traz o tick do último evento. No modo contínuo, sem pausa,
 * a tela estima o tick pela escala e pelo tempo real desde a última âncora (o último evento). Mas
 * o evento chega uns 100 ms depois de acontecer, e o kernel não anda exatamente na escala; corrigir
 * de uma vez faria o relógio voltar ou travar. Por isso:
 *
 * - **Nunca volta, e corrige devagar.** A tela anda no ritmo da escala e desfaz a diferença para a
 *   estimativa em cerca de um segundo: um pouco mais devagar quando está adiantada, um pouco mais
 *   depressa quando está atrasada. Muito atrasada (um passo com a pausa, por exemplo), ela pula.
 * - **Mudou o ritmo, a âncora vem para onde a tela está**, e a escala nova vale daí em diante. A
 *   exceção: se o fato da mudança mostra a tela à frente do kernel mais que o limite do salto, ela
 *   volta para o tick dele, uma vez (o que é pouco a 72× pode ser segundos a 1×; 20/nov).
 * - **Sem conexão, com o kernel sem sinal, na pausa ou no modo máximo, não anda sozinha.** E nunca
 *   passa de `MAX_AHEAD` ticks além da última âncora.
 * - **O pulso do kernel (ADR-0051) também ancora,** no tick anterior ao dele, o último que o kernel
 *   rodou (ADR-0078): a cada segundo chega o tick de verdade, mesmo
 *   sem evento.
 */
import type { ObserverState } from "@campsverso/contracts";

export const MAX_AHEAD = 120;
/** Ticks de atraso a partir dos quais a tela pula em vez de acelerar. */
export const CATCH_UP = 5;
/** Os mesmos limites em tempo real (ADR-0081): com o tick de 250 ms, 120 ticks a 72× são meio
 * segundo, menos que o intervalo do pulso do kernel. A tela corria até o limite, parava esperando o
 * pulso e saltava, um ciclo por segundo (o relógio que "corre e dá uma paradinha", achado do
 * usuário). Vale o maior dos dois: em ticks para a fazenda, em tempo real para o escritório. */
export const MAX_AHEAD_MS = 2500;
export const CATCH_UP_MS = 1000;
/** Em quanto tempo real a tela desfaz a maior parte de uma diferença (constante de tempo). */
const SMOOTH_MS = 1000;

/** Ticks por milissegundo real; zero quando o relógio do mundo não anda sozinho. */
function rate(state: ObserverState): number {
  const { clock, session } = state;
  if (session === undefined || clock.paused !== false || clock.mode !== "continuous" || clock.scale === undefined) {
    return 0;
  }
  return clock.scale / tickSeconds(session) / 1000;
}

/** O tick mais recente que se sabe de verdade: o do último evento ou o do pulso do kernel. É o que
 * o gateway usa para medir a vista do jogador (e a névoa, para fazer a mesma conta). */
export function knownTick(state: ObserverState): number {
  return Math.max(state.tick, state.pulse?.tick ?? 0);
}

/** O tick mais recente que o kernel já rodou: o do último evento, ou o anterior ao do pulso.
 *
 * O pulso traz o tick que o kernel vai rodar (ele roda o tick N, publica os fatos com N e passa a
 * N+1). Ancorar o relógio da tela no pulso punha o desenho um tick inteiro à frente: a 1×, com o
 * tick de um minuto, a caminhada aparecia inteira de uma vez, e o avatar ficava parado o resto do
 * minuto (ADR-0078, o andar sem pulo). */
export function ranTick(state: ObserverState): number {
  return Math.max(state.tick, (state.pulse?.tick ?? 0) - 1);
}

/** O relógio anda sozinho na tela? Só com conexão e com o kernel dando sinal (ADR-0051). */
export function isLive(state: ObserverState, connected: boolean): boolean {
  return connected && state.pulse?.alive !== false;
}

function settings(state: ObserverState): string {
  return JSON.stringify([state.clock.mode, state.clock.scale, state.clock.paused]);
}

export class DisplayClock {
  private shown = 0;
  private frameAt = 0;
  private anchorTick = 0;
  private anchorAt = 0;
  private stateTick = 0;
  private settings = "";

  /** Um welcome: começa de novo, inclusive para trás (pode ser outra sessão do mundo). */
  reset(state: ObserverState, nowMs: number): void {
    this.shown = this.anchorTick = this.stateTick = ranTick(state);
    this.anchorAt = this.frameAt = nowMs;
    this.settings = settings(state);
  }

  /** O estado mudou: um tick novo (de evento ou de pulso) ancora nele; um relógio novo ancora
   * onde a tela está, ou no tick do kernel, se a tela passou dele mais que o limite do salto. */
  observe(state: ObserverState, nowMs: number): void {
    const current = settings(state);
    const known = ranTick(state);
    if (current !== this.settings) {
      // A vantagem da tela sobre o kernel, em ticks, vale outro tempo na escala nova: 17 ticks a
      // 72× são 60 ms; a 1×, no escritório, 4 s. A tela ficava parada no futuro, desenhava os
      // trajetos já no fim, e o gerente voltava quando o kernel o interrompia (20/nov). Com o tick
      // do fato da mudança, a tela sabe onde o kernel está: além do limite do salto (o mesmo que
      // a faz pular para a frente), ela volta para ele, uma vez. Os avatares não voltam: o
      // desenho de cada um nunca anda para trás (MotionClock) e só espera o kernel alcançá-lo.
      const fresh = known !== this.stateTick;
      if (fresh && this.shown - known > Math.max(CATCH_UP, CATCH_UP_MS * rate(state))) {
        this.shown = known;
      }
      this.anchorTick = Math.max(this.shown, known);
      this.anchorAt = nowMs;
      this.settings = current;
    } else if (known !== this.stateTick) {
      this.anchorTick = known;
      this.anchorAt = nowMs;
    }
    this.stateTick = known;
  }

  /** O tick a mostrar agora (fracionário, para interpolar trajetos); chamado a cada quadro. */
  at(state: ObserverState, nowMs: number, live: boolean): number {
    const elapsed = Math.max(0, nowMs - this.frameAt);
    this.frameAt = nowMs;
    const r = live ? rate(state) : 0;
    if (r > 0) {
      const ahead = Math.max(MAX_AHEAD, MAX_AHEAD_MS * r);
      const target = this.anchorTick + Math.min(ahead, Math.max(0, nowMs - this.anchorAt) * r);
      const step = elapsed * r; // o que a tela andaria neste quadro no ritmo da escala
      const behind = target - (this.shown + step); // em ticks; negativo: a tela está adiantada
      if (behind > Math.max(CATCH_UP, CATCH_UP_MS * r)) {
        this.shown = target;
      } else {
        // Corrige uma fração da diferença que depende só do tempo, não da taxa de quadros: estável
        // a 60 quadros por segundo e também numa aba em segundo plano, com um quadro por segundo.
        // Adiantada, a tela no máximo para; nunca volta.
        const share = 1 - Math.exp(-elapsed / SMOOTH_MS);
        const shown = this.shown + step + Math.max(-step, behind * share);
        this.shown = Math.min(shown, this.anchorTick + ahead);
      }
    }
    this.shown = Math.max(this.shown, ranTick(state));
    return this.shown;
  }
}

/** Fuso da hora simulada, em minutos (`-03:00` vira -180; `Z`, 0). */
function offsetMinutes(simTime: string): number {
  const match = /([+-])(\d{2}):(\d{2})$/.exec(simTime);
  if (match === null) {
    return 0;
  }
  const minutes = Number(match[2]) * 60 + Number(match[3]);
  return match[1] === "-" ? -minutes : minutes;
}

/** Hora simulada (HH:MM) no tick dado, a partir da hora do último evento (`sim_time`). Num mundo
 * de tick menor que o minuto (o escritório, em tempo real; ADR-0078), com os segundos. */
export function clockText(state: ObserverState, tick: number): string {
  const base = state.sim_time === undefined ? Number.NaN : Date.parse(state.sim_time);
  if (state.sim_time === undefined || state.session === undefined || Number.isNaN(base)) {
    return "--:--";
  }
  const step = tickSeconds(state.session);
  const elapsed = (Math.floor(tick) - state.tick) * step * 1000;
  const local = base + elapsed + offsetMinutes(state.sim_time) * 60_000;
  return new Date(local).toISOString().slice(11, step < 60 ? 19 : 16);
}

/** O dia de um tick, como a tela o diz: no escritório, que anda no calendário de verdade, "25/12"; na
 * fazenda, "Dia N", o do mundo (ADR-0112). Sem o tick, o dia de agora. */
export function dayText(state: ObserverState, tick: number = state.tick): string {
  const base = state.sim_time === undefined ? Number.NaN : Date.parse(state.sim_time);
  if (!realTime(state) || state.sim_time === undefined || Number.isNaN(base)) {
    return `Dia ${String(state.day)}`;
  }
  const elapsed = (Math.floor(tick) - state.tick) * tickSeconds(state.session) * 1000;
  return dateOf(base + elapsed + offsetMinutes(state.sim_time) * 60_000);
}

/** O mesmo, para um dia do mundo pelo número: "Dia 4" ou, no escritório, a data dele. */
export function dayOf(state: ObserverState | undefined, day: number): string {
  const base = state?.sim_time === undefined ? Number.NaN : Date.parse(state.sim_time);
  if (state?.sim_time === undefined || !realTime(state) || Number.isNaN(base)) {
    return `Dia ${String(day)}`;
  }
  return dateOf(base + offsetMinutes(state.sim_time) * 60_000 - (state.day - day) * 86_400_000);
}

function dateOf(local: number): string {
  const iso = new Date(local).toISOString();
  return `${iso.slice(8, 10)}/${iso.slice(5, 7)}`;
}

/** O mundo anda em tempo real: um tick menor que o minuto (o escritório, ADR-0078). A tela não
 * oferece mudar a velocidade dele. */
export function realTime(state: ObserverState): boolean {
  return tickSeconds(state.session) < 60;
}

/** O passo do mundo em segundos: o `tick_ms` quando vem, num tick menor que o segundo (o
 * escritório, ADR-0081), ou os segundos inteiros; sem sessão, o minuto da fazenda. */
export function tickSeconds(session: ObserverState["session"]): number {
  if (session?.tick_ms !== undefined) {
    return session.tick_ms / 1000;
  }
  return session?.tick_seconds ?? 60;
}
