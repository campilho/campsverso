/** A saída pela porta, sem navegador: a ordem, o intervalo, o caminho e a volta no meio (o pedido 19).
 * O chão é o dos mapas de verdade do escritório. */
import type { ObserverState, Position } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import fos from "../../../cartridges/office_campsverso/sim/src/campsverso_office_campsverso_sim/data/maps/fos.tmj?raw";
import reforma from "../../../cartridges/office_campsverso/sim/src/campsverso_office_campsverso_sim/data/maps/reforma.tmj?raw";
import first from "../../../cartridges/office_campsverso/sim/src/campsverso_office_campsverso_sim/data/map.tmj?raw";
import { MotionClock, type Point } from "./motion.ts";
import { passable } from "./play.ts";
import { parseTiledMap } from "./tiled.ts";
import { doorOf, Exits, pathToDoor, type ExitPose } from "./walkout.ts";

const SOLID = new Set(["wall", "furniture", "restroom", "partition", "partition_high"]);
const TICKS = 4; // por segundo do mundo: o tick de 250 ms

interface RawThing {
  readonly name: string;
  readonly type: string;
  readonly x: number;
  readonly y: number;
  readonly properties?: readonly { readonly name: string; readonly value: unknown }[];
}

function thingsOf(raw: string): RawThing[] {
  const map = JSON.parse(raw) as { layers: { objects?: RawThing[] }[] };
  return map.layers.flatMap((layer) => layer.objects ?? []);
}

/** O estado do escritório sobre um mapa. Quem já saiu não está nele, como o servidor manda. */
function office(raw: string): ObserverState {
  const grid = parseTiledMap(JSON.parse(raw));
  const kinds = [...new Set(grid.types)];
  const letter = (kind: string): string => String.fromCharCode(97 + kinds.indexOf(kind));
  const rows = Array.from({ length: grid.height }, (_, y) => grid.types.slice(y * grid.width, (y + 1) * grid.width).map(letter).join(""));
  const legend = Object.fromEntries(kinds.map((kind) => [letter(kind), { kind, properties: { passable: !SOLID.has(kind) } }]));
  const things = thingsOf(raw).map(({ name, type, x, y }) => [name, { kind: type, position: { x: x / 32, y: y / 32 }, attributes: {} }] as const);
  return {
    tick: 0,
    day: 1,
    phase: "dia",
    clock: { mode: "continuous", scale: 1, paused: false },
    weather: {},
    entities: Object.fromEntries(things),
    containers: {},
    motion: {},
    actions: {},
    needs: {},
    asleep: {},
    controllers: {},
    decisions: {},
    session: { cartridge_version: "0.1.0", tick_ms: 250, screen_tiles_per_second: 4, map: { id: "sala", width: grid.width, height: grid.height, rows, legend } },
  } as unknown as ObserverState;
}

/** A pessoa como era antes de sair: a fila guarda o nome e a aparência dela. */
const person = (name: string, attributes: Record<string, string> = {}): ObserverState["entities"][string] => ({ kind: "avatar", display_name: name, attributes });

/** O estado com alguém de volta à sala. */
function back(state: ObserverState, id: string, position: Position): ObserverState {
  return { ...state, entities: { ...state.entities, [id]: { kind: "avatar", attributes: {}, position } } };
}

/** A saída quadro a quadro, de `from` a `until` segundos do mundo. */
function film(exits: Exits, state: ObserverState, until: number, from = 0): { at: number; poses: ExitPose[]; door: boolean }[] {
  const frames = [];
  for (let n = Math.round(from * 60); n <= until * 60; n++) {
    frames.push({ at: n / 60, poses: exits.step(state, (n / 60) * TICKS), door: exits.doorOpen });
  }
  return frames;
}

/** Quando cada um se levantou, na ordem. */
function rises(frames: ReturnType<typeof film>): [string, number][] {
  const found = new Map<string, number>();
  for (const { at, poses } of frames) {
    for (const { id, walking } of poses) {
      if (walking && !found.has(id)) {
        found.set(id, at);
      }
    }
  }
  return [...found];
}

const DESKS = { tiago: { x: 6, y: 5 }, rafael: { x: 6, y: 9 }, livia: { x: 10, y: 9 }, mei: { x: 2, y: 5 } };
const NAMES = { tiago: "Tiago", rafael: "Rafael", livia: "Lívia", mei: "Mei" };

function everyone(state: ObserverState): Exits {
  const exits = new Exits();
  for (const [id, at] of Object.entries(DESKS)) {
    exits.add(state, id, at, 0, person(NAMES[id as keyof typeof NAMES]));
  }
  return exits;
}

describe("a ordem e os tempos", () => {
  it("sai primeiro quem está mais perto da porta, um a cada 2 segundos, e os outros esperam no lugar", () => {
    const state = office(fos);
    const frames = film(everyone(state), state, 20);
    const order = rises(frames);
    expect(order.map(([id]) => id)).toEqual(["livia", "rafael", "tiago", "mei"]);
    order.forEach(([, at], i) => { expect(at).toBeCloseTo(i * 2, 1); });
    const waiting = frames.filter(({ at }) => at < 6).map(({ poses }) => poses.find(({ id }) => id === "mei"));
    expect(waiting.every((pose) => pose?.at.x === 2 && pose.at.y === 5 && pose.alpha === 1)).toBe(true);
    expect(frames.at(-1)?.poses).toEqual([]);
  });

  it("no empate, vale a ordem alfabética do nome, com os acentos no lugar", () => {
    const state = office(fos);
    const exits = new Exits();
    for (const [id, name] of Object.entries({ a: "Zeca", b: "Érica", c: "Fábio" })) {
      exits.add(state, id, { x: 13, y: 7 }, 0, person(name));
    }
    expect(rises(film(exits, state, 10)).map(([id]) => id)).toEqual(["b", "c", "a"]);
  });

  it("quem é tirado depois entra na fila pela distância e guarda os 2 segundos", () => {
    const state = office(fos);
    const exits = new Exits();
    exits.add(state, "tiago", DESKS.tiago, 0, person("Tiago"));
    exits.add(state, "mei", DESKS.mei, 0, person("Mei"));
    const start = film(exits, state, 1);
    exits.add(state, "livia", DESKS.livia, 1 * TICKS, person("Lívia"));
    const order = rises([...start, ...film(exits, state, 12, 1)]);
    expect(order.map(([id]) => id)).toEqual(["tiago", "livia", "mei"]);
    order.forEach(([, at], i) => { expect(at).toBeCloseTo(i * 2, 1); });
  });

  it("anda a 4 tiles por segundo, some em meio segundo na porta, e ela só fecha depois do último", () => {
    const state = office(fos);
    const door = doorOf(state);
    const frames = film(everyone(state), state, 20);
    const livia = frames.flatMap(({ at, poses }) => poses.filter(({ id }) => id === "livia").map((pose) => ({ ...pose, when: at })));
    for (let i = 1; i < livia.length; i++) {
      const [a, b] = [livia[i - 1], livia[i]];
      expect(Math.hypot((b?.at.x ?? 0) - (a?.at.x ?? 0), (b?.at.y ?? 0) - (a?.at.y ?? 0))).toBeLessThanOrEqual(4 / 60 + 1e-9);
    }
    const atDoor = livia.filter(({ at }) => at.x === door?.x && at.y === door.y);
    expect((atDoor.at(-1)?.when ?? 0) - (atDoor[0]?.when ?? 0)).toBeCloseTo(0.5, 1);
    expect(atDoor.at(-1)?.alpha).toBeLessThan(0.1);
    expect(atDoor[0]?.when).toBeCloseTo((pathToDoor(state, DESKS.livia, { x: 13, y: 13 })?.length ?? 0) / 4 - 0.25, 1);
    const open = frames.filter(({ door: held }) => held);
    expect(open[0]?.at).toBeCloseTo(atDoor[0]?.when ?? -1, 1);
    const lastSeen = frames.filter(({ poses }) => poses.length > 0).at(-1)?.at;
    expect(open.at(-1)?.at).toBe(lastSeen);
    expect(open).toHaveLength(Math.round(((open.at(-1)?.at ?? 0) - (open[0]?.at ?? 0)) * 60) + 1); // sem fechar no meio
  });

  it("a saída inteira acaba em 20 segundos: quem ainda está na sala some", () => {
    const state = office(fos);
    const exits = new Exits();
    for (let i = 0; i < 12; i++) {
      exits.add(state, `p${String(i)}`, DESKS.mei, 0, person(`Pessoa ${String(i)}`));
    }
    const frames = film(exits, state, 21);
    expect(frames.find(({ at }) => at > 19.9)?.poses.length).toBeGreaterThan(0);
    expect(frames.filter(({ at }) => at >= 20).every(({ poses, door }) => poses.length === 0 && !door)).toBe(true);
  });

  it("uma saída nova que chega bem aos 20 segundos começa do zero, com o tempo dela", () => {
    const state = office(fos);
    const exits = everyone(state); // a aba escondida não desenhou esta
    exits.add(state, "rafael", DESKS.rafael, 20 * TICKS, person("Rafael"));
    expect(exits.step(state, 20 * TICKS)).toMatchObject([{ id: "rafael", walking: true }]);
  });

  it("um quadro atrasado que pula o meio segundo de alguém abre a porta mesmo assim, até o último", () => {
    const state = office(fos);
    const exits = everyone(state);
    exits.step(state, 0);
    expect(exits.doorOpen).toBe(false);
    const poses = exits.step(state, 4 * TICKS); // a Lívia chegou e sumiu entre os dois quadros
    expect(poses.map(({ id }) => id)).not.toContain("livia");
    expect(exits.doorOpen).toBe(true);
    exits.step(state, 19 * TICKS);
    expect(exits.doorOpen).toBe(false);
  });

  it("quem some do estado inteiro e quem só perde a posição saem os dois, com a aparência de antes", () => {
    const camps = person("Camps");
    const world = office(fos);
    const state = { ...world, entities: { ...world.entities, camps } }; // o gerente continua no estado, sem posição
    const exits = new Exits();
    const tiago = person("Tiago", { carregando: "marmita" });
    exits.add(state, "tiago", DESKS.tiago, 0, tiago);
    exits.add(state, "camps", DESKS.livia, 0, camps);
    const frames = film(exits, state, 12);
    expect(rises(frames).map(([id]) => id)).toEqual(["camps", "tiago"]);
    expect(frames.flatMap(({ poses }) => poses).every(({ id, entity }) => entity === (id === "tiago" ? tiago : camps))).toBe(true);
  });

  it("os tempos são os do mundo: pausado, para; com a aba escondida até depois do limite, ninguém aparece", () => {
    const state = office(fos);
    const exits = everyone(state);
    exits.step(state, 0);
    const paused = exits.step(state, 4);
    expect(exits.step(state, 4)).toEqual(paused);
    expect(everyone(state).step(state, 21 * TICKS)).toEqual([]);
  });
});

describe("o caminho", () => {
  it.each([["a primeira planta", first], ["a reforma", reforma], ["a sala do FOS", fos]])("%s: todo móvel fica num chão que não deixa passar", (_, raw) => {
    const state = office(raw);
    const solid = thingsOf(raw).filter(({ properties }) => properties?.some(({ name, value }) => name === "blocking" && value === true));
    expect(solid.length).toBeGreaterThan(10);
    expect(solid.filter(({ x, y }) => passable(state, x / 32, y / 32)).map(({ name }) => name)).toEqual([]);
  });

  it.each([["a primeira planta", first], ["a reforma", reforma], ["a sala do FOS", fos]])("%s: de cada cadeira até a porta, tile a tile, sem parede nem móvel", (_, raw) => {
    const state = office(raw);
    const door = doorOf(state);
    const chairs = thingsOf(raw).filter(({ type }) => type.endsWith("chair"));
    expect(chairs.length).toBeGreaterThan(3);
    for (const { name, x, y } of chairs) {
      const path = door === undefined ? undefined : pathToDoor(state, { x: x / 32, y: y / 32 }, door);
      expect(path?.at(-1), name).toEqual(door);
      path?.forEach((at, i) => {
        const before = path[i - 1];
        expect(passable(state, at.x, at.y), `${name} em ${String(at.x)},${String(at.y)}`).toBe(true);
        expect(before === undefined ? 1 : Math.abs(at.x - before.x) + Math.abs(at.y - before.y)).toBe(1);
      });
    }
  });

  it("sem porta, sem caminho ou já do lado de fora, a pessoa some como antes", () => {
    const state = office(fos);
    const { porta, ...rest } = state.entities;
    expect(porta?.kind).toBe("door");
    const cases: [ObserverState, Point][] = [
      [{ ...state, entities: rest }, DESKS.tiago],
      [state, { x: 0, y: 0 }], // no canto da parede
      [state, { x: 12, y: 13 }], // dentro da parede, ao lado da porta
      [state, { x: 15, y: 14 }], // o posto do vigia, no corredor
    ];
    for (const [world, from] of cases) {
      const exits = new Exits();
      exits.add(world, "tiago", from, 0, person("Tiago"));
      expect(exits.step(world, 0)).toEqual([]);
    }
  });

  it("com o tile da porta bloqueado, a pessoa some, em vez de acabar em cima do obstáculo", () => {
    const state = office(fos);
    const door = doorOf(state) ?? { x: -1, y: -1 };
    const map = state.session?.map;
    const wall = map?.rows?.[0]?.[0] ?? ""; // o canto da sala é parede
    const rows = map?.rows?.map((row, y) => (y === door.y ? row.slice(0, door.x) + wall + row.slice(door.x + 1) : row));
    const blocked = { ...state, session: { ...state.session, map: { ...map, rows } } } as ObserverState;
    expect(passable(state, door.x, door.y)).toBe(true);
    expect(passable(blocked, door.x, door.y)).toBe(false);
    expect(pathToDoor(blocked, DESKS.tiago, door)).toBeUndefined();
    expect(everyone(blocked).step(blocked, 0)).toEqual([]);
  });

  it("quem é tirado no meio de um passo segue de onde aparece, sem pulo", () => {
    const state = office(fos);
    for (const x of [7.3, 7.7]) {
      const exits = new Exits();
      exits.add(state, "tiago", { x, y: 10 }, 0, person("Tiago"));
      const xs = film(exits, state, 0.5).map(({ poses }) => poses[0]?.at.x ?? 0);
      expect(xs[0]).toBeCloseTo(x);
      xs.forEach((at, i) => { expect(at - (xs[i - 1] ?? at)).toBeGreaterThanOrEqual(0); }); // nunca volta
    }
  });
});

describe("a volta e a reconexão", () => {
  it("quem volta no meio da saída deixa a fila, e a tela o mostra onde o kernel diz", () => {
    const state = office(fos);
    const motion = new MotionClock();
    motion.at("livia", undefined, DESKS.livia, 0, 0);
    const exits = everyone(state);
    motion.forget("livia");
    film(exits, state, 1);
    const door = { x: 13, y: 15 };
    const poses = exits.step(back(state, "livia", door), 1 * TICKS);
    expect(poses.map(({ id }) => id).sort()).toEqual(["mei", "rafael", "tiago"]);
    expect(motion.at("livia", undefined, door, 1 * TICKS, 1000)).toEqual(door);
    // Os outros seguem no ritmo deles.
    expect(rises(film(exits, back(state, "livia", door), 10, 1)).map(([id]) => id)).toEqual(["rafael", "tiago", "mei"]);
  });

  it("depois de um welcome, ninguém refaz a saída, e uma saída nova começa do zero, até num tick menor", () => {
    const state = office(fos);
    const exits = everyone(state);
    exits.step(state, 1000);
    exits.clear();
    expect(exits.step(state, 8)).toEqual([]);
    exits.clear();
    exits.add(state, "tiago", DESKS.tiago, 10, person("Tiago"));
    expect(exits.step(state, 10)).toMatchObject([{ id: "tiago", walking: true }]);
  });
});
