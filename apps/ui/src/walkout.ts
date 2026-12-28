/** Quem vai embora sai andando pela porta: só desenho (o pedido 19). O kernel tira a pessoa na hora,
 * e o estado já a diz fora; aqui fica o caminho que a tela ainda desenha, puro e sem Phaser.
 *
 * Os números são do documento "Como as pessoas saem da sala", do FOS 9000: sai primeiro quem está
 * mais perto da porta (no empate, a ordem alfabética do nome), uma pessoa a cada 2 segundos, no
 * passo de quem anda na sala; na porta, ela some em meio segundo, e a porta fecha depois da última;
 * a saída inteira dura no máximo 20 segundos. Os tempos são os do mundo a 1×: acelerado, a saída
 * acelera junto, e pausado, ela para. */
import type { ObserverState, Position } from "@campsverso/contracts";

import { pointAt, type Point } from "./motion.ts";
import { passable } from "./play.ts";
import { tickSeconds } from "./simclock.ts";

export const INTERVAL_S = 2;
export const FADE_S = 0.5;
export const LIMIT_S = 20;
/** O passo de tela do escritório (ADR-0079), quando a sessão não o traz. */
const TILES_PER_SECOND = 4;
const DOOR = "door";
/** O terreno do lado de fora da porta: quem já está nele não volta a entrar para sair. */
const OUTSIDE = "corridor";
const SIDES = [[0, 1], [1, 0], [0, -1], [-1, 0]] as const;

type Entity = ObserverState["entities"][string];

/** Alguém que ainda aparece na tela a caminho da porta. */
export interface ExitPose {
  readonly id: string;
  readonly at: Point;
  /** De 1 a 0 no meio segundo em que some na porta. */
  readonly alpha: number;
  /** Já saiu do lugar; antes disso, espera a vez onde estava, até sentado. */
  readonly walking: boolean;
  /** Como a pessoa era antes de sair (o nome, os atributos): o estado já pode não a ter. */
  readonly entity: Entity | undefined;
}

interface Leaver {
  readonly id: string;
  readonly entity: Entity | undefined;
  readonly from: Point;
  readonly path: readonly Position[];
  /** Quanto do primeiro trecho já estava andado, quando a saída o pega no meio de um tile. */
  readonly ahead: number;
  /** Quando a tela o viu na fila e quando ele se levantou, em segundos do mundo. */
  ready?: number;
  start?: number;
}

/** O tile da porta de entrada, ou nada num mundo sem ela. */
export function doorOf(state: ObserverState): Position | undefined {
  return Object.values(state.entities).find((entity) => entity?.kind === DOOR && entity.position !== undefined)?.position;
}

const keyOf = (x: number, y: number): string => `${String(x)},${String(y)}`;

/** O caminho mais curto até a porta, tile a tile, sem passar por parede nem móvel (o chão embaixo
 * dos móveis não deixa passar); no empate, segue reto. Nada quando não há caminho, nem de dentro de
 * uma parede ou de um móvel, nem até uma porta bloqueada. */
export function pathToDoor(state: ObserverState, from: Position, door: Position): Position[] | undefined {
  if (state.session?.map?.rows === undefined || state.session.map.legend === undefined) {
    return undefined; // sem o mapa, não se sabe do que desviar
  }
  if (!passable(state, from.x, from.y) || !passable(state, door.x, door.y)) {
    return undefined;
  }
  const steps = new Map([[keyOf(door.x, door.y), 0]]);
  const open: Position[] = [door];
  for (const at of open) { // a lista cresce enquanto se anda por ela
    if (at.x === from.x && at.y === from.y) {
      break;
    }
    for (const [dx, dy] of SIDES) {
      const next = { x: at.x + dx, y: at.y + dy };
      if (!steps.has(keyOf(next.x, next.y)) && passable(state, next.x, next.y)) {
        steps.set(keyOf(next.x, next.y), (steps.get(keyOf(at.x, at.y)) ?? 0) + 1);
        open.push(next);
      }
    }
  }
  let left = steps.get(keyOf(from.x, from.y));
  if (left === undefined) {
    return undefined;
  }
  const path = [{ x: from.x, y: from.y }];
  let at = path[0];
  let heading: readonly [number, number] | undefined;
  while (at !== undefined && left > 0) {
    const { x, y } = at;
    const closer: number = left - 1;
    heading = [...(heading === undefined ? [] : [heading]), ...SIDES].find(([dx, dy]) => steps.get(keyOf(x + dx, y + dy)) === closer);
    if (heading === undefined) {
      return undefined;
    }
    at = { x: x + heading[0], y: y + heading[1] };
    path.push(at);
    left = closer;
  }
  return path;
}

function lengthOf(leaver: Leaver): number {
  return leaver.path.length - 1 - leaver.ahead;
}

function nameOf(leaver: Leaver): string {
  return leaver.entity?.display_name ?? leaver.id;
}

function compare(a: Leaver, b: Leaver): number {
  return lengthOf(a) - lengthOf(b) || nameOf(a).localeCompare(nameOf(b), "pt-BR") || (a.id < b.id ? -1 : 1);
}

/** A fila da porta, de uma tela. */
export class Exits {
  private readonly leavers = new Map<string, Leaver>();
  private began = 0;
  private next = Number.NEGATIVE_INFINITY;
  private now = Number.NEGATIVE_INFINITY;
  private reached = false;

  /** A porta fica aberta desde que o primeiro chega a ela até o último sumir. */
  get doorOpen(): boolean {
    return this.reached;
  }

  /** O kernel tirou `id` da sala no `tick`; `from` é onde a tela o mostrava, e
   * `entity`, a pessoa de antes da saída: um dev some do estado inteiro, e o gerente só perde a
   * posição. Sem porta ou sem caminho, ele some como antes. */
  add(state: ObserverState, id: string, from: Point, tick: number, entity: Entity | undefined): void {
    const near = { x: Math.round(from.x), y: Math.round(from.y) };
    const map = state.session?.map;
    const door = doorOf(state);
    if (door === undefined || map?.legend?.[map.rows?.[near.y]?.[near.x] ?? ""]?.kind === OUTSIDE) {
      return;
    }
    let path = pathToDoor(state, near, door);
    if (path === undefined) {
      return;
    }
    // No meio de um passo, ele segue de onde aparece pela ponta do trecho que leva mais depressa.
    const off = Math.hypot(from.x - near.x, from.y - near.y);
    let ahead = 0;
    if (off > 0) {
      const other = { x: near.x + Math.sign(from.x - near.x), y: near.y + Math.sign(from.y - near.y) };
      const onward = passable(state, other.x, other.y) ? pathToDoor(state, other, door) : undefined;
      const forward = onward !== undefined && onward.length + 1 - off < path.length + off;
      path = forward ? [near, ...onward] : [other, ...path];
      ahead = forward ? off : 1 - off;
    }
    const since = tick * tickSeconds(state.session);
    if (this.leavers.size === 0 || since - this.began >= LIMIT_S) {
      this.leavers.clear(); // uma saída que a aba escondida não chegou a desenhar
      this.reached = false;
      this.began = since;
    }
    this.leavers.set(id, { id, entity, from, path, ahead });
  }

  /** Quem ainda desenhar no tick mostrado. Quem voltou à sala, com posição, deixa a fila: ali
   * vale o kernel. Quem não está mais no estado continua nela. */
  step(state: ObserverState, tick: number): ExitPose[] {
    const now = (this.now = Math.max(this.now, tick * tickSeconds(state.session)));
    for (const id of this.leavers.keys()) {
      if (state.entities[id]?.position !== undefined || now - this.began >= LIMIT_S) {
        this.leavers.delete(id);
      }
    }
    const waiting = [...this.leavers.values()].filter((leaver) => leaver.start === undefined).sort(compare);
    for (const leaver of waiting) {
      leaver.ready ??= now;
    }
    for (const leaver of waiting) {
      if (this.next > now) {
        break;
      }
      leaver.start = Math.max(this.next, leaver.ready ?? now);
      this.next = leaver.start + INTERVAL_S;
    }
    const pace = state.session?.screen_tiles_per_second ?? TILES_PER_SECOND;
    const poses: ExitPose[] = [];
    for (const leaver of this.leavers.values()) {
      const { id, entity, from, path, ahead, start } = leaver;
      if (start === undefined) {
        poses.push({ id, at: from, alpha: 1, walking: false, entity });
        continue;
      }
      const fading = now - start - lengthOf(leaver) / pace;
      this.reached ||= fading >= 0; // antes de tirar da fila: um quadro atrasado pode pular o meio segundo
      if (fading >= FADE_S) {
        this.leavers.delete(id);
        continue;
      }
      poses.push({ id, at: pointAt(path, ahead + (now - start) * pace), alpha: 1 - Math.max(0, fading) / FADE_S, walking: true, entity });
    }
    this.reached &&= this.leavers.size > 0;
    return poses;
  }

  /** Todos somem, e a porta fecha: num welcome (a tela abriu ou reconectou, e ninguém refaz a saída) ou
   * quando a pessoa liga o "reduzir movimento". */
  clear(): void {
    this.leavers.clear();
    this.reached = false;
    this.now = this.next = Number.NEGATIVE_INFINITY;
  }
}
