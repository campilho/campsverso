/** Os cartões da barra do escritório (docs/design/briefing-tela-6.md, §2), estado por estado. */
import type { ObserverState } from "@campsverso/contracts";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

import { setLocale } from "./locale.ts";
import { agoText, devCards, faceLine, guardCard, managerCard, taskOf, workshopCard, type DevCard } from "./retro/cards.ts";

const HOUR = 1800; // ticks de 2 segundos

function state(overrides: Partial<ObserverState> = {}): ObserverState {
  return {
    tick: 16200,
    sim_time: "2026-11-16T09:00:00-03:00",
    day: 1,
    phase: "manha",
    session: { cartridge_version: "0.1.0", tick_seconds: 2, map: { id: "office_campsverso", width: 20, height: 17 } },
    clock: { mode: "continuous", scale: 1, paused: false },
    weather: {},
    entities: {},
    containers: {},
    motion: {},
    actions: {},
    needs: {},
    asleep: {},
    controllers: {},
    ...overrides,
  } as unknown as ObserverState;
}

const dev = (display_name: string, attributes: object = {}): object => ({
  kind: "avatar",
  display_name,
  position: { x: 3, y: 4 },
  attributes: { papel: "dev", ...attributes },
});
const entities = (found: Record<string, object>): ObserverState["entities"] => found as unknown as ObserverState["entities"];
const actions = (found: Record<string, object>): ObserverState["actions"] => found as unknown as ObserverState["actions"];
const session = (tick: number, extra: object = {}): NonNullable<ObserverState["workshop"]> =>
  ({
    steps: { tiago: { ticket_id: "pedido-008", tool: "Edit", ok: true, tick, harness: "claude_code", model: "claude-opus-5-6" } },
    sessions: { tiago: { ticket_id: "pedido-008", started_tick: tick, steps: [{ tool: "Edit", ok: true, tick }], ...extra } },
  }) as unknown as NonNullable<ObserverState["workshop"]>;

const cardOf = (office: ObserverState, id: string, manager = true): DevCard => {
  const found = devCards(office, [], office.tick, manager).find((card) => card.id === id);
  if (found === undefined) {
    throw new Error(`sem o cartão de ${id}`);
  }
  return found;
};

beforeAll(() => {
  setLocale([
    {
      choices: {
        assignee: { tiago: "Tiago", rafael: "Rafael", livia: "Lívia" },
        hands: { claude_code: "Claude Code" },
        models: { "claude-opus-5-6": "Opus 5.6" },
        short: { coffee: "no café" },
      },
      articles: { livia: "a" },
    },
  ]);
});
afterAll(() => { setLocale([]); });

describe("o cartão do dev", () => {
  it("vem um por dev do elenco, na ordem do mundo, com o nome acentuado de quem está fora", () => {
    const cards = devCards(state(), [], 16200, true);
    expect(cards.map((card) => [card.id, card.name, card.mood])).toEqual([
      ["tiago", "Tiago", "fora"],
      ["rafael", "Rafael", "fora"],
      ["livia", "Lívia", "fora"],
    ]);
    expect(cards[2]).toMatchObject({ line: "fora", summon: "summon", lit: false, label: "Ver a tela da Lívia: fora" });
  });

  it("programando, mostra as mãos e o modelo, com o computador aceso", () => {
    const office = state({ entities: entities({ tiago: dev("Tiago") }), actions: actions({ tiago: { action: "work" } }), workshop: session(16100) });
    expect(cardOf(office, "tiago")).toMatchObject({
      mood: "programando",
      line: "programando",
      icon: "work",
      notes: ["Claude Code", "Opus 5.6"],
      lit: true,
      summon: undefined,
      label: "Ver a tela do Tiago: programando, Claude Code, Opus 5.6",
    });
  });

  it("o computador apaga quando a sessão acaba, mesmo guardada para ver depois", () => {
    const office = state({ entities: entities({ tiago: dev("Tiago") }), workshop: session(16100, { finished: { tick: 16150 } }) });
    expect(cardOf(office, "tiago")).toMatchObject({ mood: "parado", line: "parado", lit: false });
  });

  it("no almoço, mostra a ação; sem ação, parado ou parada", () => {
    const office = state({ entities: entities({ tiago: dev("Tiago"), livia: dev("Lívia") }), actions: actions({ tiago: { action: "eat" } }), workshop: session(16100) });
    expect(cardOf(office, "tiago")).toMatchObject({ mood: "ocupado", icon: "eat", notes: [], lit: true });
    expect(cardOf(office, "livia")).toMatchObject({ mood: "parado", line: "parada", icon: undefined });
  });

  it("com a mão levantada, diz quem espera, o pedido e há quanto tempo, e o clique abre a pergunta", () => {
    const hand = { kind: "hand", attributes: { estado: "aberta", numero: 1, dev: "tiago", pedido: "pedido-008", pedido_numero: 8, pergunta: "um ou dois?", tick: 16200 - 6 * 30 } };
    const office = state({ entities: entities({ tiago: dev("Tiago"), "mao-001": hand }), actions: actions({ tiago: { action: "work" } }) });
    expect(cardOf(office, "tiago")).toMatchObject({
      mood: "mao",
      line: "espera você",
      notes: ["pedido 8", "há 6 min"],
      hand: "mao-001",
      label: "Abrir a pergunta do Tiago: espera você, pedido 8, há 6 min",
    });
    expect(cardOf(office, "tiago", false).line).toBe("mão levantada"); // sem o gerente, ela não espera por esta tela
  });

  it("convocado, mostra a hora em que chega ou até quando fica, com o Dispensar", () => {
    const summon = { convocado_por: "gerente", convocado_chega: 16260, convocado_ate: 16200 + 2 * HOUR };
    const coming = { ...dev("Rafael", summon), position: undefined };
    const office = state({
      entities: entities({ rafael: coming, tiago: dev("Tiago", summon) }),
      actions: actions({ tiago: { action: "work" } }),
      workshop: session(16100),
    });
    expect(cardOf(office, "rafael")).toMatchObject({ mood: "caminho", line: "a caminho", notes: ["chega às 09:02"], summon: "dismiss" });
    expect(cardOf(office, "tiago")).toMatchObject({
      mood: "programando",
      notes: ["fica até 11:00"],
      summon: "dismiss",
      label: "Ver a tela do Tiago: programando, Claude Code, Opus 5.6, fica até 11:00",
    });
  });

  it("no rosto do celular, a linha é curta; na folha, o pedido com o título", () => {
    const ticket = { kind: "ticket", display_name: "A rota", attributes: { numero: 8, titulo: "A rota do diário", estado: "fazendo", dono: "tiago" } };
    const at = (action: string): ObserverState => state({ entities: entities({ tiago: dev("Tiago"), "pedido-008": ticket }), actions: actions({ tiago: { action } }) });
    const card = cardOf(at("work"), "tiago");
    expect(faceLine({ ...card, mood: "programando", line: "programando" })).toBe("programando");
    expect(faceLine({ ...card, mood: "mao", line: "espera você", notes: ["pedido 8", "há 6 min"] })).toBe("há 6 min");
    expect(faceLine({ ...card, mood: "ocupado", icon: "coffee", line: "fazendo café na copa" })).toBe("no café"); // a lista curta do locale
    expect(faceLine({ ...card, mood: "ocupado", icon: "study", line: "estudando a documentação" })).toBe("estudando");
    expect(taskOf(at("work"), "tiago")).toBe("#8 A rota do diário");
    expect(taskOf(at("work"), "livia")).toBeUndefined();
  });

  it("o tempo: agora, em minutos e em horas", () => {
    expect(agoText(state(), 16200, 16210)).toBe("agora");
    expect(agoText(state(), 0, 41 * 30)).toBe("há 41 min");
    expect(agoText(state(), 0, 2 * HOUR)).toBe("há 2 h");
    expect(agoText(state(), 0, HOUR + 5 * 30)).toBe("há 1 h 05");
  });
});

describe("o cartão do gerente", () => {
  const office = state({ entities: entities({ gerente: { kind: "avatar", display_name: "Camps", attributes: { papel: "gerente" } } }) });
  const owner = { assume: true, take: true, connected: true };

  it("livre, assume; seu, solta", () => {
    expect(managerCard(office, "gerente", { kind: "free" }, owner)).toMatchObject({ name: "Camps", tag: "livre", button: { verb: "Assumir", enabled: true } });
    expect(managerCard(office, "gerente", { kind: "mine" }, owner)).toMatchObject({ mine: true, tag: "você", button: { verb: "Soltar" } });
    expect(managerCard(office, "gerente", { kind: "mine" }, { ...owner, connected: false }).button?.enabled).toBe(false);
  });

  it("com outra pessoa, só o proprietário toma; o convidado só assiste", () => {
    const taken = { kind: "taken", name: "Ana" } as const;
    expect(managerCard(office, "gerente", taken, owner)).toMatchObject({ with: "Ana", tag: undefined, button: { verb: "Tomar", label: "Tomar o gerente", enabled: true } });
    expect(managerCard(office, "gerente", taken, { ...owner, take: false }).button).toEqual({ verb: "Tomar", label: "O gerente está com Ana", enabled: false });
    expect(managerCard(office, "gerente", taken, { assume: false, take: false, connected: true }).button).toBeUndefined();
  });
});

describe("o vigia e a oficina", () => {
  it("o vigia aparece mesmo fora da visão do jogador", () => {
    expect(guardCard(state())).toEqual({ id: "vigia", name: "Vigia", line: "fora", away: true });
    const night = state({ entities: entities({ vigia: { kind: "avatar", display_name: "Vigia", position: { x: 1, y: 1 }, attributes: { papel: "vigia" } } }) });
    expect(guardCard(night)).toMatchObject({ line: "vigiando", away: false });
  });

  it("a oficina diz primeiro quem falhou, depois quem trabalha, e no máximo dois", () => {
    const robots = Object.fromEntries(["briefing", "receita", "revisor", "testador"].map((id) => [`robo-${id}`, { kind: "robot", display_name: id, attributes: {} }]));
    const at = (lines: Record<string, string>): ObserverState =>
      state({
        entities: entities(robots),
        workshop: { robots: Object.fromEntries(Object.entries(lines).map(([id, line]) => [`robo-${id}`, { state: line, tick: 16190 }])) } as unknown as NonNullable<ObserverState["workshop"]>,
      });
    const busy = workshopCard(at({ briefing: "working", receita: "working", testador: "failed" }), 16200);
    expect(busy?.named.map((robot) => [robot.name, robot.line])).toEqual([["testador", "falhou"], ["briefing", "trabalhando"]]);
    expect(busy?.others.map((robot) => robot.name)).toEqual(["receita", "revisor"]);
    expect(busy?.summary).toBe("A oficina: testador falhou, briefing trabalhando, 1 parado");
    const calm = workshopCard(at({}), 16200);
    expect([calm?.named.length, calm?.summary]).toEqual([0, "A oficina: 4 parados"]);
    expect(workshopCard(state(), 16200)).toBeUndefined();
  });
});
