/** O que a parede mostra de um projeto (o M37, ADR-0108), em funções puras: o placar, com as tarefas
 * feitas e a luz do estado, a placa das rodadas da reunião e de quem é a vez de falar. */
import type { ObserverState } from "@campsverso/contracts";

import { isOpening, liveMeeting } from "./opening.ts";
import { projectOf, type ProjectView } from "./project.ts";
import { progressOf } from "./tasks.ts";

/** Os quadros da folha do placar, na ordem dela. */
const SCORE_FRAMES = { planejando: 0, andando: 1, esperando: 2, travado: 3, pausado: 4, pronto: 5 } as const;
type ScoreState = keyof typeof SCORE_FRAMES;

const THREAD: Readonly<Record<ScoreState, string>> = {
  planejando: "#3fd17a",
  andando: "#3fd17a",
  esperando: "#ffab2e",
  travado: "#ff4646",
  pausado: "#ffab2e",
  pronto: "#3fd17a",
};

export interface Score {
  readonly frame: number;
  /** Os dois algarismos das feitas e os dois do total. */
  readonly done: readonly [number, number];
  readonly total: readonly [number, number];
  /** Quanto do fio está pintado, de 0 a 1, e a cor. */
  readonly share: number;
  readonly color: string;
}

/** Algo espera o proprietário: uma pergunta aberta, os limites ou o plano que chegou. */
export function waitsOwner(project: ProjectView): boolean {
  return project.questions.some((q) => q.open) || project.state === "limites" || (project.state === "planejando" && project.items.length > 0);
}

function scoreState(project: ProjectView, stuck: number): ScoreState {
  if (project.state === "pausado") {
    return "pausado";
  }
  if (project.state === "homologado") {
    return "pronto";
  }
  if (waitsOwner(project)) {
    return "esperando";
  }
  if (isOpening(project.state) || project.state === "planejando") {
    return "planejando";
  }
  return stuck > 0 ? "travado" : "andando";
}

function digitsOf(count: number): [number, number] {
  const shown = Math.min(99, count); // o placar tem dois algarismos
  return [Math.floor(shown / 10), shown % 10];
}

/** O placar do projeto que está na tela; sem projeto, a parede fica como era. */
export function scoreOf(state: ObserverState): Score | undefined {
  const project = projectOf(state);
  if (project === undefined) {
    return undefined;
  }
  const progress = progressOf(project);
  const now = scoreState(project, progress.stuck);
  return {
    frame: SCORE_FRAMES[now],
    done: digitsOf(progress.done),
    total: digitsOf(progress.total),
    share: progress.total === 0 ? 0 : progress.done / progress.total,
    color: THREAD[now],
  };
}

const LIGHTS = 3;
const CLOSED_FRAME = 4;

/** A placa das rodadas e quem fala. A última rodada acende a luz vermelha, seja a reunião de uma
 * rodada ou de três; a que acabou hoje deixa a placa verde, e sem reunião ela fica apagada. */
export function roundsOf(state: ObserverState): { readonly frame: number; readonly turn: string | undefined } {
  const meetings = projectOf(state)?.meetings ?? [];
  const live = liveMeeting(meetings);
  if (live?.state === "andamento") {
    const left = Math.max(0, live.rounds - live.round);
    return { frame: Math.max(1, LIGHTS - left), turn: live.turn };
  }
  return { frame: live === undefined && meetings.at(-1)?.day === state.day ? CLOSED_FRAME : 0, turn: undefined };
}
