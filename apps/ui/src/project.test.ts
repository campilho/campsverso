// A janela do projeto (o M35, ADR-0106): o que ela mostra, montado do estado do mundo.
import type { ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { budgetText, limitsProblem, projectOf, projectProblem, queueLine, slugOf, uncovered, wordsOf, type NewProject } from "./retro/project.ts";

type Entities = ObserverState["entities"];

function state(entities: Entities): ObserverState {
  return {
    tick: 16200,
    sim_time: "2026-11-16T09:00:00-03:00",
    day: 1,
    phase: "manha",
    session: { cartridge_version: "0.1.0", tick_seconds: 2, map: { id: "office_campsverso", width: 20, height: 17 } },
    clock: { mode: "continuous", scale: 1, paused: false },
    weather: {},
    entities,
    containers: {},
    motion: {},
    actions: {},
    needs: {},
    asleep: {},
    controllers: {},
    decisions: {},
  };
}

const PROJECT: Entities = {
  "projeto-ficha-na-tela": {
    kind: "project",
    display_name: "A tela da ficha",
    attributes: {
      titulo: "A tela da ficha",
      requisito: "A tela só de leitura.",
      estado: "planejando",
      teto: 25,
      fora_do_expediente: false,
      ramo: "projeto/ficha-na-tela",
      pedido_plano: 1,
      plano: 2,
      plano_resumo: "Dois pedidos.",
    },
  },
  "plano-001-02": {
    kind: "plan_item",
    display_name: "As abas",
    attributes: { projeto: "projeto-ficha-na-tela", ordem: 2, chave: "abas", titulo: "As abas", aceite: "As três.", tamanho: "M", funcao: "programar", depende: "rota", alcada: "contracts/events/office/ package.json" },
  },
  "plano-001-01": {
    kind: "plan_item",
    display_name: "A rota",
    attributes: { projeto: "projeto-ficha-na-tela", ordem: 1, chave: "rota", titulo: "A rota", aceite: "Abre.", tamanho: "P", funcao: "programar" },
  },
};

describe("a janela do projeto", () => {
  it("mostra o projeto que anda, com o plano na ordem e o que cada item espera", () => {
    const project = projectOf(state(PROJECT));
    expect(project?.title).toBe("A tela da ficha");
    expect(project?.stateLabel).toBe("Planejando");
    expect(project?.branch).toBe("projeto/ficha-na-tela");
    expect(project?.items.map((i) => [i.key, i.depends])).toEqual([["rota", []], ["abas", ["rota"]]]);
    expect(project?.items.map((i) => i.clearance)).toEqual([[], ["contracts/events/office/", "package.json"]]);
    expect(project?.summary).toBe("Dois pedidos.");
    expect(project?.pr).toBeUndefined();
  });

  it("mostra o PR final enquanto ele espera a promoção", () => {
    const ready = structuredClone(PROJECT) as Record<string, { attributes: Record<string, unknown> }>;
    const url = "https://github.com/campilho/campsverso/pull/30";
    Object.assign(ready["projeto-ficha-na-tela"]?.attributes ?? {}, { estado: "homologado", pr: 30, pr_url: url, pr_estado: "aberto" });
    expect(projectOf(state(ready as unknown as Entities))?.pr).toEqual({ number: 30, url });
  });

  it("diz a homologação da ponta de agora: espera, passou ou falhou com o motivo", () => {
    const at = (attributes: Record<string, unknown>) => {
      const found = structuredClone(PROJECT) as Record<string, { attributes: Record<string, unknown> }>;
      Object.assign(found["projeto-ficha-na-tela"]?.attributes ?? {}, attributes);
      return projectOf(state(found as unknown as Entities))?.homologation;
    };
    const [old, head] = ["b".repeat(40), "a".repeat(40)];
    expect(at({})).toBeUndefined();
    expect(at({ topo: head, homologado_topo: old })).toEqual({ result: "espera", head: "aaaaaaa", report: undefined });
    expect(at({ topo: head, homologado_topo: head })?.result).toBe("passou");
    expect(at({ topo: head, falhou_topo: head, falhou_texto: "Os testes da tela." })).toMatchObject({ result: "falhou", report: "Os testes da tela." });
  });

  it("diz a rodada de ajustes e o que o proprietário pediu", () => {
    expect(projectOf(state(PROJECT))).toMatchObject({ round: 1, adjust: undefined });
    const again = structuredClone(PROJECT) as Record<string, { attributes: Record<string, unknown> }>;
    Object.assign(again["projeto-ficha-na-tela"]?.attributes ?? {}, { rodada: 2, ajuste: "O nome está cortado." });
    expect(projectOf(state(again as unknown as Entities))).toMatchObject({ round: 2, adjust: "O nome está cortado." });
  });

  it("mostra o gasto e o teto de agora, pela guarda, e o projeto que o teto pausou", () => {
    const paused = structuredClone(PROJECT) as Record<string, { attributes: Record<string, unknown> }>;
    Object.assign(paused["projeto-ficha-na-tela"]?.attributes ?? {}, { estado: "pausado" });
    const before = projectOf(state(paused as unknown as Entities));
    expect(before?.stateLabel).toBe("Pausado");
    expect(before === undefined ? "" : budgetText(before)).toBe("Teto US$ 25");
    const limits = { usd_per_sim_day: 3, usd_total: 30 };
    const projects = { "projeto-ficha-na-tela": { spent_usd: 35.2, limit_usd: 40 } };
    const guard = { alive: true, limits, spent_total_usd: 36, exceeded: [], projects };
    const now = projectOf({ ...state(paused as unknown as Entities), costs: { guard } });
    expect(now === undefined ? "" : budgetText(now)).toBe("Gasto US$ 35,20 de US$ 40,00");
  });

  it("não mostra o projeto arquivado", () => {
    const archived = structuredClone(PROJECT) as Record<string, { attributes: Record<string, unknown> }>;
    const entity = archived["projeto-ficha-na-tela"];
    if (entity !== undefined) {
      entity.attributes.estado = "arquivado";
    }
    expect(projectOf(state(archived as unknown as Entities))).toBeUndefined();
  });

  it("diz a função e a espera de cada pedido", () => {
    expect(queueLine("tela", [])).toBe("tela");
    expect(queueLine("programar", ["2", "3"])).toBe("programar · espera 2, 3");
    expect(wordsOf("2 3")).toEqual(["2", "3"]);
    expect(wordsOf(undefined)).toEqual([]);
  });

  it("confere o formulário como o kernel", () => {
    const ok: NewProject = { slug: "ficha-na-tela", title: "A tela", request: "Assim.", model: "funcionalidade", people: ["tiago"] };
    expect(projectProblem(ok)).toBeUndefined();
    expect(projectProblem({ ...ok, slug: "Com Espaço" })).toMatch(/minúsculas/);
    expect(projectProblem({ ...ok, request: " " })).toBe("Falta dizer o que você espera.");
    expect(projectProblem({ ...ok, people: [] })).toMatch(/ao menos um dev/);
    expect(limitsProblem({ budget_usd: 25, off_hours: false })).toBeUndefined();
    expect(limitsProblem({ budget_usd: 0, off_hours: false })).toMatch(/teto/);
    expect(limitsProblem({ budget_usd: Number.NaN, off_hours: false })).toMatch(/teto/);
  });

  it("tira o nome do ramo do título", () => {
    expect(slugOf("A tela da ficha, já!")).toBe("a-tela-da-ficha-ja");
    expect(slugOf("  Órgãos & ações  ")).toBe("orgaos-acoes");
    expect(slugOf("x".repeat(60))).toHaveLength(40);
    expect(slugOf("!!!")).toBe("");
  });

  it("acha a história que nenhuma tarefa atende", () => {
    const told = structuredClone(PROJECT) as Record<string, { attributes: Record<string, unknown> }>;
    const stories = [{ id: "h1", title: "Ver", criteria: ["abre"] }, { id: "h2", title: "Voltar", criteria: ["volta"] }];
    Object.assign(told["projeto-ficha-na-tela"]?.attributes ?? {}, { especificacao: JSON.stringify({ objective: "Ver a ficha.", stories }) });
    Object.assign(told["plano-001-01"]?.attributes ?? {}, { historias: "h1", fase: "A base" });
    const project = projectOf(state(told as unknown as Entities));
    expect(project?.items[0]).toMatchObject({ phase: "A base", stories: ["h1"] });
    expect(project === undefined ? [] : uncovered(project)).toEqual(["h2"]);
  });
});
