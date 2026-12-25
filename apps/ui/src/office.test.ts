/** O escritório na tela (ADR-0078): os balões de fala, o quadro dos pedidos e o relógio em tempo
 * real. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { deliveryUrl, diffLines, summaryOf, summaryRef } from "./panels/delivery.ts";
import { acceptable, gatesLine, isOffice, parkedLine, pullRequestLine, summonLine, summonsOf, ticketsOf, type TicketView } from "./panels/office.ts";
import { BALLOON_CHARS, Balloons, balloonMs, balloonText } from "./speech.ts";
import { clockText, dayOf, dayText, realTime } from "./simclock.ts";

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
    decisions: {},
    ...overrides,
  };
}

describe("o balão de fala", () => {
  it("mostra o texto curto inteiro e corta o longo numa palavra, com reticências", () => {
    expect(balloonText("  Bom   dia!  ")).toBe("Bom dia!");
    const long = "palavra ".repeat(30);
    const shown = balloonText(long);
    expect(shown.length).toBeLessThanOrEqual(BALLOON_CHARS);
    expect(shown.endsWith("palavra…")).toBe(true);
  });

  it("fica o tempo de ler e some", () => {
    const balloons = new Balloons();
    balloons.hear("gerente", "Bom dia, Camps!", 1000);
    expect(balloons.current("gerente", 1000)).toBe("Bom dia, Camps!");
    expect(balloons.current("gerente", 1000 + balloonMs("Bom dia, Camps!") - 1)).toBe("Bom dia, Camps!");
    expect(balloons.current("gerente", 1000 + balloonMs("Bom dia, Camps!"))).toBeUndefined();
    expect(balloons.current("camps", 1000)).toBeUndefined();
  });
});

describe("o quadro dos pedidos", () => {
  const office = state({
    entities: {
      quadro: { kind: "board", position: { x: 9, y: 2 }, attributes: {} },
      "pedido-002": {
        kind: "ticket",
        container_id: "quadro",
        attributes: { numero: 2, titulo: "Resumo", estado: "a_fazer", tamanho: "M", dono: null },
      },
      "pedido-001": {
        kind: "ticket",
        container_id: "quadro",
        attributes: { numero: 1, titulo: "Busca", estado: "entregue", tamanho: "P", dono: "camps", comentario: "Falta o teste.", patch: "office-x/pedido-001/abc-1.patch" },
      },
    },
  });

  it("é de um mundo com quadro, e lista os pedidos na ordem em que foram escritos", () => {
    expect(isOffice(office)).toBe(true);
    expect(isOffice(state())).toBe(false);
    const tickets = ticketsOf(office);
    expect(tickets.map((t) => t.number)).toEqual([1, 2]);
    expect(tickets[0]).toMatchObject({ title: "Busca", state: "entregue", owner: "camps", comment: "Falta o teste.", patch: "office-x/pedido-001/abc-1.patch" });
    expect(tickets[1]?.owner).toBeUndefined();
    expect(tickets[1]?.patch).toBeUndefined();
    expect(tickets[0]?.pr).toBeUndefined();
  });

  it("mostra o PR do pedido no GitHub, com o CI enquanto ele está aberto (ADR-0083)", () => {
    const url = "https://github.com/campilho/campsverso/pull/7";
    const withPr = state({
      entities: {
        "pedido-001": {
          kind: "ticket",
          attributes: { numero: 1, titulo: "Busca", estado: "entregue", pr: 7, pr_url: url, pr_estado: "aberto", pr_ci: "success" },
        },
      },
    });
    const pr = ticketsOf(withPr)[0]?.pr;
    expect(pr).toEqual({ number: 7, url, state: "aberto", ci: "success" });
    expect(pullRequestLine({ number: 7, url, state: "aberto", ci: "success" })).toBe("PR #7 · aberto · CI verde");
    expect(pullRequestLine({ number: 7, url, state: "aberto", ci: "pending" })).toBe("PR #7 · aberto · CI rodando");
    expect(pullRequestLine({ number: 7, url, state: "mesclado", ci: "success" })).toBe("PR #7 · mesclado");
  });

  it("deixa aceitar a entrega de um projeto com o PR aberto, e diz o que falta para entrar no ramo (o M35)", () => {
    const head = "a".repeat(40);
    const pr = { pr: 7, pr_url: "https://github.com/campilho/campsverso/pull/7", pr_estado: "aberto", pr_ci: "success", pr_topo: head };
    const read = (more: Record<string, unknown>): TicketView => {
      const entities = { "pedido-002": { kind: "ticket", attributes: { numero: 2, estado: "entregue", funcao: "programar", ...pr, ...more } } };
      const found = ticketsOf(state({ entities }))[0];
      if (found === undefined) {
        throw new Error("sem o pedido");
      }
      return found;
    };
    const line = (ticket: TicketView): string => (ticket.gates === undefined || ticket.pr === undefined ? "" : gatesLine(ticket.gates, ticket.pr));
    expect(acceptable(read({}))).toBe(false); // o pedido solto se aceita mesclando no GitHub
    const fresh = read({ projeto: "projeto-x", revisao_topo: "b".repeat(40), revisao_graves: 1 });
    expect(acceptable(fresh)).toBe(true); // o veredito de outro commit não conta
    expect(line(fresh)).toBe("Para entrar no ramo do projeto, falta o revisor e o aceite.");
    const done = read({ projeto: "projeto-x", revisao_topo: head, revisao_graves: 0, aceite_topo: head });
    expect(acceptable(done)).toBe(false);
    expect(line(done)).toBe("As quatro travas passaram: entra no ramo do projeto em instantes.");
    const barred = read({ projeto: "projeto-x", revisao_topo: head, revisao_graves: 1, escalado: "revisor" });
    expect(acceptable(barred)).toBe(false);
    expect(line(barred)).toContain("devolva com o que falta");
    expect(line(read({ projeto: "projeto-x", funcao: "planejar" }))).toBe("O plano se aprova na janela do projeto.");
  });

  it("lê o desenho que o dev escreveu antes do plano (o M38)", () => {
    const entities = {
      "pedido-003": { kind: "ticket", attributes: { numero: 3, estado: "aceito", funcao: "desenhar", para: "livia", projeto: "projeto-x", desenho: "## O que eu faria\nA janela." } },
      "pedido-004": { kind: "ticket", attributes: { numero: 4, estado: "a_fazer", funcao: "planejar", projeto: "projeto-x", depende: "3" } },
    };
    const [design, plan] = ticketsOf(state({ entities }));
    expect([design?.function, design?.assignee, design?.design]).toEqual(["desenhar", "livia", "## O que eu faria\nA janela."]);
    expect([plan?.design, plan?.depends]).toEqual([undefined, [3]]);
  });

  it("lê o pedido travado, a pausa pedida e o próximo passo da nota (o M32)", () => {
    const stuck = state({
      entities: {
        "pedido-001": {
          kind: "ticket",
          attributes: { numero: 1, titulo: "Busca", estado: "travado", dono: "tiago", travado_por: "reflexoes", motivo_trava: "Sem rede.", nota_proximo: "Gravar a resposta." },
        },
        "pedido-002": { kind: "ticket", attributes: { numero: 2, titulo: "Lista", estado: "fazendo", pausa_pedida: true, travado_por: "pausa" } },
      },
    });
    const [parked, pausing] = ticketsOf(stuck);
    expect(parked).toMatchObject({ parked: { why: "reflexoes", reason: "Sem rede." }, pausing: false, next: "Gravar a resposta." });
    expect(parkedLine({ why: "reflexoes", reason: "Sem rede." })).toBe("Travado: travou de novo depois de três reflexões. Sem rede.");
    expect(pausing).toMatchObject({ parked: undefined, pausing: true, next: undefined });
  });
});

describe("o ver o patch (ADR-0080)", () => {
  it("lê cada linha do diff com o tipo dela", () => {
    const patch = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -1,2 +1,2 @@\n def f():\n-    return 1\n+    return 2\n";
    expect(diffLines(patch).map((l) => l.kind)).toEqual(["file", "file", "file", "hunk", "context", "del", "add"]);
  });

  it("acha o resumo ao lado do patch e aceita só a forma esperada", () => {
    expect(summaryRef("office-x/pedido-001/abc-1.patch")).toBe("office-x/pedido-001/abc-1.json");
    expect(deliveryUrl("office-x/pedido-001/abc 1.patch")).toBe("/content/entregas/office-x/pedido-001/abc%201.patch");
    expect(summaryOf({ files: ["a.py", 3], added: 4, removed: 1, base: "abc" })).toEqual({ files: ["a.py"], added: 4, removed: 1, base: "abc" });
    expect(summaryOf(null)).toBeUndefined();
  });
});

describe("o relógio em tempo real", () => {
  it("mostra os segundos num tick menor que o minuto, e não na fazenda", () => {
    expect(realTime(state())).toBe(true);
    expect(clockText(state(), 16215)).toBe("09:00:30");
    const farm = state({ session: { cartridge_version: "0.1.0", tick_seconds: 60, map: { id: "farm_camps", width: 3, height: 2 } } });
    expect(realTime(farm)).toBe(false);
    // O dia: a data no escritório, também para trás da meia-noite; na fazenda, o número (ADR-0112).
    const today = state();
    expect(dayText(today)).toBe("16/11");
    expect(dayText(today, today.tick - 10 * 3600)).toMatch(/^1[56]\/11$/);
    expect(dayOf(today, today.day - 1)).toBe("15/11");
    expect([dayText(farm), dayOf(farm, 4), dayOf(undefined, 2)]).toEqual([`Dia ${String(farm.day)}`, "Dia 4", "Dia 2"]);
    expect(clockText(farm, 16201)).toBe("09:01");
  });
});

describe("a convocação", () => {
  // O tick de 2 s deste estado: 30 ticks por minuto, a partir das 09:00 no tick 16200.
  const camps = { kind: "avatar", display_name: "Camps", attributes: { papel: "dev" } } as const;
  const gerente = { kind: "avatar", display_name: "Gerente", position: { x: 9, y: 14 }, attributes: { papel: "gerente" } };
  const summon = { convocado_por: "gerente", convocado_chega: 16260, convocado_ate: 16200 + 6 * 60 * 30 };
  const line = (s: ObserverState): string => summonsOf(s).map((dev) => summonLine(s, dev)).join(" | ");

  it("mostra o dev fora, a caminho e convocado até uma hora", () => {
    const away = state({ entities: { camps, gerente } });
    expect(summonsOf(away)).toHaveLength(1); // só os devs, não o gerente
    expect(line(away)).toBe("Camps está fora");
    const coming = state({ entities: { camps: { ...camps, attributes: { ...camps.attributes, ...summon } }, gerente } });
    expect(line(coming)).toBe("Camps está a caminho: chega às 09:02");
    const there = state({
      entities: { camps: { ...camps, position: { x: 9, y: 14 }, attributes: { ...camps.attributes, ...summon } }, gerente },
    });
    expect(summonsOf(there).map((dev) => dev.present)).toEqual([true]);
    expect(line(there)).toBe("Camps convocado até as 15:00");
  });

  it("sem o dev na tela do jogador, a convocação vem dos fatos, e sem fatos, um dev sem id", () => {
    const empty = state({ entities: { gerente } });
    expect(summonsOf(empty).map((dev) => [dev.id, dev.name, dev.summoned])).toEqual([["", "o dev", false]]);
    const event = {
      type: "campsverso.office.staff.summoned.v1",
      data: { avatar_id: "camps", by: "gerente", origin: "entrada", arrives_tick: 16260, until_tick: 16800 },
    } as unknown as EnvelopeV1;
    expect(summonsOf(empty, [event]).map((dev) => summonLine(empty, dev))).toEqual([
      "Camps está a caminho: chega às 09:02",
    ]);
    const gone = { ...event, type: "campsverso.office.staff.dismissed.v1", data: { avatar_id: "camps", reason: "saida" } };
    expect(summonsOf(empty, [event, gone]).map((dev) => summonLine(empty, dev))).toEqual(["Camps está fora"]);
  });
});
