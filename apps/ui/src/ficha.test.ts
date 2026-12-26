import type { DataFichaV1, LiveMemoriesV1 } from "@campsverso/contracts";
import { afterEach, describe, expect, it } from "vitest";

import { tabsFor, type ViewerRole } from "./ficha/access.ts";
import { FichaClient, FichaError } from "./ficha/api.ts";
import { fichaRows, memorySections } from "./ficha/model.ts";
import { setLocale } from "./locale.ts";

const MINIMAL: DataFichaV1 = { type: "campsverso.data.ficha.v1", id: "vigia", name: "Vigia", role: "vigia" };

const FULL: DataFichaV1 = {
  ...MINIMAL,
  id: "rafael",
  name: "Rafael",
  role: "dev",
  functions: ["planejar", "programar"],
  card: "# Você é o Rafael\n\n<b>Dev</b> do escritório.",
  mind: { model: "openai/gpt-6.3-astra", effort: "medium", memory: true },
  hands: { system: "codex", model: "gpt-6.2-astra", effort: "xhigh", plan: { model: "gpt-6.3-astra", effort: "high" } },
  on_call: { enabled: true, on_manager_enter: false, window: ["08:00", "22:00"], arrive_minutes: 0, max_hours: 3 },
  permissions: { human: ["papel"], llm: ["todos", "answer_hand", "acao_nova"], script: [] },
  authority: { alone: ["responder, se o quadro já diz", "pausar um dev"], phone: ["subir um teto"], never: [] },
  limits: { session: { turns: 1000, usd: 4.5, minutes: 60 }, hands: { per_hour: 0, per_day: 6 }, tickets: { sessions: 5, reflections: 0 } },
};

const INNER = ["card", "authority.alone", "authority.phone", "authority.never"];

/** O fetch de mentira: guarda cada pedido e devolve sempre a mesma resposta. */
function recorder(answer: () => Response = () => Response.json({ id: "tiago" })) {
  const calls: string[] = [];
  const get = (url: string, init?: RequestInit): Promise<Response> => {
    calls.push(`${init?.method ?? "GET"} ${url}`);
    return Promise.resolve(answer());
  };
  return { calls, get };
}

async function failure(work: Promise<unknown>): Promise<number | undefined> {
  const error: unknown = await work.then(() => undefined, (reason: unknown) => reason);
  expect(error).toBeInstanceOf(FichaError);
  return (error as FichaError).status;
}

describe("quem vê o quê na ficha (o M34, ADR-0105)", () => {
  const LABELS = ["A ficha", "As instruções", "As memórias"];
  const ROUTES = ["GET /fichas/tiago", "GET /fichas/tiago/instrucoes", "GET /fichas/tiago/memorias"];
  const cases: readonly (readonly [ViewerRole | undefined, number])[] = [["guest", 1], ["player", 2], ["operator", 3], ["owner", 3], [undefined, 3]];

  it.each(cases)("as abas e as consultas de %s", async (role, count) => {
    expect(tabsFor(role).map((tab) => tab.label)).toEqual(LABELS.slice(0, count));
    const { calls, get } = recorder();
    const client = new FichaClient(role, get);
    const asked = await Promise.allSettled([client.ficha("tiago"), client.instructions("tiago"), client.memories("tiago")]);
    expect(asked.map((one) => one.status)).toEqual([0, 1, 2].map((i) => (i < count ? "fulfilled" : "rejected")));
    for (const denied of asked.slice(count)) {
      expect(denied.status).toBe("rejected");
      const reason: unknown = denied.status === "rejected" ? denied.reason : undefined;
      expect(reason).toBeInstanceOf(FichaError);
      expect((reason as FichaError).status).toBe(403);
    }
    expect(calls).toEqual(ROUTES.slice(0, count)); // a proibida nem sai
  });

  it("o operador consulta todas as partes e propaga vazios e erros da mente", async () => {
    const emptyInstructions = { avatar_id: "tiago", parts: [], sha256: "0".repeat(64) };
    const emptyMemories: LiveMemoriesV1 = {
      type: "campsverso.live.memories.v1",
      worldid: "office-teste",
      avatar_id: "tiago",
      day: 4,
      beliefs: [],
      notes: [],
      episodes: [],
    };
    const calls: string[] = [];
    const client = new FichaClient("operator", (url, init) => {
      calls.push(`${init?.method ?? "GET"} ${url}`);
      if (url.endsWith("/instrucoes")) {
        return Promise.resolve(Response.json(emptyInstructions));
      }
      if (url.endsWith("/memorias")) {
        return Promise.resolve(Response.json(emptyMemories));
      }
      return Promise.resolve(Response.json(FULL));
    });
    expect(await client.ficha("tiago")).toEqual(FULL);
    expect(await client.instructions("tiago")).toEqual(emptyInstructions);
    expect(await client.memories("tiago")).toEqual(emptyMemories);
    expect(calls).toEqual(["GET /fichas/tiago", "GET /fichas/tiago/instrucoes", "GET /fichas/tiago/memorias"]);

    const missing = new FichaClient("operator", recorder(() => Response.json({ detail: "não" }, { status: 404 })).get);
    expect(await failure(missing.instructions("tiago"))).toBe(404);
    const denied = new FichaClient("operator", recorder(() => Response.json({ detail: "não" }, { status: 403 })).get);
    expect(await failure(denied.memories("tiago"))).toBe(403);
    const unavailable = new FichaClient("operator", recorder(() => new Response(null, { status: 503 })).get);
    expect(await failure(unavailable.memories("tiago"))).toBe(503);
  });
});

describe("as consultas da ficha", () => {
  it("o id vai codificado, e o corpo volta como veio", async () => {
    const { calls, get } = recorder(() => Response.json(FULL));
    expect(await new FichaClient("guest", get).ficha("a/b?c")).toEqual(FULL);
    expect(calls).toEqual(["GET /fichas/a%2Fb%3Fc"]);
  });

  it.each(["", ".", ".."])("o id %j não dá em /fichas/{id}, e nenhuma consulta sai", async (id) => {
    const { calls, get } = recorder();
    const client = new FichaClient("owner", get);
    expect(await failure(client.ficha(id))).toBe(400);
    expect(await failure(client.instructions(id))).toBe(400);
    expect(await failure(client.memories(id))).toBe(400);
    expect(calls).toEqual([]);
  });

  it("a falha diz o status, e a rede e o corpo ilegível não têm nenhum", async () => {
    const refused = (status: number) => new FichaClient("owner", recorder(() => Response.json({ detail: "não" }, { status })).get);
    expect(await failure(refused(404).instructions("vigia"))).toBe(404);
    expect(await failure(refused(503).memories("vigia"))).toBe(503);
    expect(await failure(new FichaClient("guest", recorder().get).memories("tiago"))).toBe(403);
    expect(await failure(new FichaClient("owner", () => Promise.reject(new TypeError("sem rede"))).ficha("tiago"))).toBeUndefined();
    expect(await failure(new FichaClient("owner", recorder(() => new Response("<html>")).get).ficha("tiago"))).toBeUndefined();
  });
});

describe("as linhas da ficha", () => {
  afterEach(() => { setLocale([]); });

  it("a completa, com o zero, o não, e executar separado de planejar", () => {
    setLocale([{ choices: { hands: { codex: "Codex" }, models: { "gpt-6.2-astra": "GPT-6.2 Astra" } } }]);
    expect(fichaRows(FULL, "player").map((row) => [row.id, row.label, row.value])).toEqual([
      ["name", "Nome", "Rafael"],
      ["role", "Papel", "dev"],
      ["functions", "Funções", "planejar, programar"],
      ["mind.model", "Modelo da mente", "openai/gpt-6.3-astra"],
      ["hands.system", "Sistema das mãos", "codex"],
      ["hands.model", "Modelo para executar", "gpt-6.2-astra"],
      ["hands.effort", "Esforço para executar", "muito alto"],
      ["hands.plan.model", "Modelo para planejar", "gpt-6.3-astra"],
      ["hands.plan.effort", "Esforço para planejar", "alto"],
      ["on_call.enabled", "Plantão: atende à convocação", "sim"],
      ["on_call.on_manager_enter", "Plantão: vem quando o gerente entra", "não"],
      ["on_call.window", "Plantão: horário", "08:00 às 22:00"],
      ["on_call.arrive_minutes", "Plantão: minutos até chegar", "0"],
      ["on_call.max_hours", "Plantão: máximo de horas", "3"],
      ["permissions.human", "Permissões de quem entra pela tela", "as ações do papel"],
      ["permissions.llm", "Permissões da mente", "as ações de qualquer papel, responder a mão levantada, acao nova"],
      ["permissions.script", "Permissões do script", "nenhuma"],
      ["limits.session.turns", "Limite de voltas por sessão", "1.000"],
      ["limits.session.usd", "Limite de custo por sessão", "US$ 4,50"],
      ["limits.session.minutes", "Limite de minutos por sessão", "60"],
      ["limits.hands.per_hour", "Limite de mãos levantadas por hora", "0"],
      ["limits.hands.per_day", "Limite de mãos levantadas por dia", "6"],
      ["limits.tickets.sessions", "Limite de sessões por pedido", "5"],
      ["limits.tickets.reflections", "Limite de reflexões por pedido", "0"],
      ["card", "Cartão", "# Você é o Rafael\n\n<b>Dev</b> do escritório."],
      ["authority.alone", "Alçada: decide sozinho", "responder, se o quadro já diz\npausar um dev"],
      ["authority.phone", "Alçada: pergunta ao proprietário", "subir um teto"],
      ["authority.never", "Alçada: nunca faz", "nada"],
    ]);
  });

  it("preserva o identificador exato dos modelos e do sistema das mãos e traduz papel, esforço e permissões", () => {
    setLocale([{
      names: { dev: "desenvolvedor" },
      choices: {
        hands: { claude_code: "Claude Code" },
        models: { "claude-opus-5-5": "Opus 5.5", "gpt-6.2-astra": "GPT-6.2 Astra" },
      },
    }]);
    const tiago: DataFichaV1 = {
      ...MINIMAL,
      id: "tiago",
      name: "Tiago",
      role: "dev",
      mind: { model: "claude-opus-5-5", effort: "medium", memory: true },
      hands: {
        system: "claude_code",
        model: "claude-opus-5-6",
        effort: "medium",
        plan: { model: "gpt-6.2-astra", effort: "high" },
      },
      permissions: { human: ["papel"], llm: ["todos", "answer_hand"] },
    };
    const values = Object.fromEntries(fichaRows(tiago, "guest").map((row) => [row.id, row.value]));
    expect(values.role).toBe("desenvolvedor");
    expect(values["mind.model"]).toBe("claude-opus-5-5");
    expect(values["hands.system"]).toBe("claude_code");
    expect(values["hands.model"]).toBe("claude-opus-5-6");
    expect(values["hands.effort"]).toBe("médio");
    expect(values["hands.plan.model"]).toBe("gpt-6.2-astra");
    expect(values["hands.plan.effort"]).toBe("alto");
    expect(values["permissions.human"]).toBe("as ações do papel");
    expect(values["permissions.llm"]).toBe("as ações de qualquer papel, responder a mão levantada");
  });

  it("a mínima só tem o nome e o papel, e o que falta dentro de um grupo não aparece", () => {
    const ids = (ficha: DataFichaV1): string[] => fichaRows(ficha, "owner").map((row) => row.id);
    expect(ids(MINIMAL)).toEqual(["name", "role"]);
    expect(ids({ ...MINIMAL, hands: { system: "codex", plan: { effort: "high" } }, on_call: {}, limits: { hands: {} } })).toEqual([
      "name", "role", "hands.system", "hands.plan.effort",
    ]);
  });

  it("o cartão e a alçada aparecem para todos menos o convidado", () => {
    const inner = (role: ViewerRole | undefined): string[] => fichaRows(FULL, role).map((row) => row.id).filter((id) => INNER.includes(id));
    for (const role of ["owner", "operator", "player", undefined] as const) {
      expect(inner(role)).toEqual(INNER);
    }
    expect(inner("guest")).toEqual([]);
    expect(fichaRows(FULL, "guest")).toHaveLength(fichaRows(FULL, "owner").length - INNER.length);
    expect(fichaRows(FULL, "operator")).toEqual(fichaRows(FULL, "owner"));
  });
});

describe("as seções das memórias", () => {
  const empty: LiveMemoriesV1 = {
    type: "campsverso.live.memories.v1",
    worldid: "office-teste",
    avatar_id: "tiago",
    day: 4,
    beliefs: [],
    notes: [],
    episodes: [],
  };

  it("mantém as quatro seções, na ordem e com o zero no título, quando o dia não tem memórias", () => {
    expect(memorySections(empty)).toEqual([
      { label: "Última reflexão (0)", open: true, entries: [] },
      { label: "Crenças (0)", open: true, entries: [] },
      { label: "Anotações (0)", open: false, entries: [] },
      { label: "Episódios (0)", open: false, entries: [] },
    ]);
  });

  it("preserva os textos, conta os itens e formata a confiança e a marca de retirada", () => {
    const belief = { first_day: 1, last_day: 4 };
    const notes = "<b>Lembrar</b>\n  de perguntar.";
    const memories: LiveMemoriesV1 = {
      ...empty,
      beliefs: [
        { ...belief, belief_id: "1", statement: "Trabalhar com calma.\nConferir de novo.", confidence: 0.75 },
        { ...belief, belief_id: "2", statement: "Manter a rotina.", confidence: 1, retracted: false },
        { ...belief, belief_id: "3", statement: "Deixar para depois.", confidence: 0, retracted: true },
      ],
      notes: [{ tick: 7, text: notes }, { tick: 8, text: "Mais uma anotação." }],
      episodes: [{ tick: 6, text: "Cheguei à sala.\nAbri a oficina.", importance: 2, kind: "action" }],
      reflection: { day: 3, summary: "O dia foi calmo.", plan: "Amanhã\n  ler o quadro." },
    };
    expect(memorySections(memories)).toEqual([
      { label: "Última reflexão (2)", open: true, entries: [{ text: "O dia foi calmo." }, { text: "Amanhã\n  ler o quadro." }] },
      {
        label: "Crenças (3)",
        open: true,
        entries: [
          { text: "Trabalhar com calma.\nConferir de novo.", detail: "75%" },
          { text: "Manter a rotina.", detail: "100%" },
          { text: "Deixar para depois.", detail: "0% · retirada" },
        ],
      },
      { label: "Anotações (2)", open: false, entries: [{ text: notes }, { text: "Mais uma anotação." }] },
      { label: "Episódios (1)", open: false, entries: [{ text: "Cheguei à sala.\nAbri a oficina." }] },
    ]);
  });

  it("omite resumo ou plano vazios na última reflexão", () => {
    expect(memorySections({ ...empty, reflection: { day: 3, summary: "", plan: "" } })[0]).toEqual({
      label: "Última reflexão (0)",
      open: true,
      entries: [],
    });
    expect(memorySections({ ...empty, reflection: { day: 3, summary: "Dia curto." } })[0]).toEqual({
      label: "Última reflexão (1)",
      open: true,
      entries: [{ text: "Dia curto." }],
    });
  });
});
