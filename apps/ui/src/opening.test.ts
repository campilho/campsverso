// A abertura, as tarefas e o mural (o M37, ADR-0108): as funções puras das telas do projeto.
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { minutesOn, projectChip, spanText } from "./retro/mural.ts";
import { answerOf, endingLine, itemsOf, liveMeeting, minutesText, openingLine, specOf } from "./retro/opening.ts";
import { projectOf, type ProjectView } from "./retro/project.ts";
import { happeningsOf, taskLine } from "./retro/taskdialog.ts";
import { markOf, phasesOf, progressLine, progressOf, stopsOf, workerOf } from "./retro/tasks.ts";

type Entities = ObserverState["entities"];
const ID = "projeto-ficha";

function state(entities: Entities): ObserverState {
  return {
    tick: 16200,
    sim_time: "2026-11-16T09:00:00-03:00",
    day: 1,
    phase: "manha",
    session: { cartridge_version: "0.1.0", tick_seconds: 0.25, map: { id: "office_campsverso", width: 20, height: 17 } },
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

const opened = (attributes: Record<string, unknown>): Entities[string] => ({
  kind: "project",
  display_name: "A ficha",
  attributes: { titulo: "A ficha", requisito: "Ver a ficha.", modelo: "funcionalidade", itens: "objetivo quem_usa erros", ramo: "projeto/ficha", ...attributes },
});

const question = (n: number, attributes: Record<string, unknown>): Entities[string] => ({
  kind: "question",
  display_name: "Uma pergunta",
  attributes: { numero: n, projeto: ID, item: "quem_usa", pergunta: "Quem usa?", porque: "Muda o acesso.", opcoes: "Só você\nTodos", recomendada: 1, quem: "livia", estado: "aberta", ...attributes },
});

const OPENING: Entities = {
  [ID]: opened({ estado: "perguntas" }),
  "reuniao-1": { kind: "meeting", display_name: "", attributes: { numero: 1, tipo: "abertura", projeto: ID, pauta: "A ficha", convidados: "livia tiago", presentes: "livia tiago", estado: "encerrada", rodada: 1, rodadas: 2, motivo: "tempo", tick: 100, dia: 1 } },
  "fala-2": { kind: "meeting_speech", display_name: "", attributes: { reuniao: "reuniao-1", ordem: 2, quem: "tiago", rodada: 1, texto: "Sem perguntas.", cobertos: "objetivo", tick: 130 } },
  "fala-1": { kind: "meeting_speech", display_name: "", attributes: { reuniao: "reuniao-1", ordem: 1, quem: "livia", rodada: 1, texto: "Uma pergunta.", tick: 120 } },
  "pergunta-1": question(1, {}),
  "pergunta-2": question(2, { item: "erros", estado: "resolvida", como: "pulada" }),
  "pergunta-3": question(3, { estado: "cancelada" }),
};

const ticket = (n: number, attributes: Record<string, unknown>): Entities[string] => ({
  kind: "ticket",
  display_name: `Tarefa ${String(n)}`,
  attributes: { numero: n, titulo: `Tarefa ${String(n)}`, tipo: "melhoria", tamanho: "P", estado: "a_fazer", projeto: ID, funcao: "programar", ...attributes },
});

const RUNNING: Entities = {
  [ID]: opened({ estado: "em_andamento", teto: 30, topo: "a".repeat(40), homologado_topo: "a".repeat(40) }),
  tiago: { kind: "avatar", display_name: "Tiago", attributes: { papel: "dev", funcoes: "planejar programar" } },
  livia: { kind: "avatar", display_name: "Lívia", attributes: { papel: "dev", funcoes: "tela" } },
  "pedido-001": ticket(1, { estado: "aceito", funcao: "planejar", dono: "tiago" }),
  "pedido-002": ticket(2, { estado: "aceito", fase: "A base", dono: "tiago", historias: "h1" }),
  "pedido-003": ticket(3, { estado: "fazendo", fase: "A base", dono: "tiago", depende: "2" }),
  "pedido-004": ticket(4, { fase: "A tela", funcao: "tela", depende: "3" }),
  "pedido-005": ticket(5, { fase: "A tela", funcao: "tela" }),
  "pedido-006": ticket(6, { estado: "arquivado", fase: "A tela" }),
};

const project = (entities: Entities): ProjectView => {
  const found = projectOf(state(entities));
  if (found === undefined) {
    throw new Error("sem projeto");
  }
  return found;
};

describe("a abertura de um projeto", () => {
  it("põe as falas na ordem e esquece a pergunta cancelada", () => {
    const view = project(OPENING);
    expect(view.meetings[0]?.speeches.map((s) => s.who)).toEqual(["livia", "tiago"]);
    expect(view.questions.map((q) => q.number)).toEqual([1, 2]);
    expect(view.questions[0]?.options).toEqual(["Só você", "Todos"]);
    expect(liveMeeting(view.meetings)).toBeUndefined();
    expect(view.meetings[0] === undefined ? "" : endingLine(view.meetings[0])).toBe("A reunião de abertura acabou no teto de minutos.");
  });

  it("marca cada pergunta mínima: no pedido, à espera e pulada", () => {
    const view = project(OPENING);
    expect(itemsOf(view.asks, view.questions, view.meetings).map((i) => [i.id, i.state])).toEqual([
      ["objetivo", "no pedido"],
      ["quem_usa", "espera"],
      ["erros", "pulada"],
    ]);
  });

  it("diz numa frase o que a abertura espera", () => {
    const view = project(OPENING);
    const line = (questions = view.questions, stopped = false, now = view.state): string => openingLine(now, view.meetings[0], questions, stopped, (id) => id);
    expect(line()).toBe("Uma pergunta espera você.");
    expect(line([], false, "especificando")).toMatch(/escrevendo a especificação/);
    expect(line([], true, "especificando")).toMatch(/tente de novo/);
    expect(line([], false, "limites")).toMatch(/falta você pôr o teto/);
  });

  it("só manda a resposta que diz alguma coisa", () => {
    const first = project(OPENING).questions[0];
    if (first === undefined) {
      throw new Error("sem pergunta");
    }
    expect(answerOf(first, undefined, "  ")).toBeUndefined();
    expect(answerOf(first, 2, "")).toEqual({ target: "pergunta-1", option: 2 });
    expect(answerOf(first, undefined, " do meu jeito ")).toEqual({ target: "pergunta-1", text: "do meu jeito" });
  });

  it("trata a especificação torta como se não houvesse", () => {
    expect(specOf("{")).toBeUndefined();
    expect(specOf("[]")).toBeUndefined();
    expect(specOf(JSON.stringify({ objective: "x", stories: [null] }))?.stories[0]?.id).toBe("");
    expect([minutesText(45), minutesText(150), minutesText(120)]).toEqual(["45 min", "2 h 30", "2 h"]);
  });

  it("acende o chip quando algo espera o proprietário", () => {
    expect(projectChip(project(OPENING))).toMatchObject({ waiting: true, count: "espera você", segments: [] });
    expect(projectChip(project(RUNNING))).toMatchObject({ waiting: false, count: "2/5" });
  });
});

describe("as tarefas do projeto", () => {
  it("marca a feita, a que anda, a que espera e a livre, por fase e sem a arquivada", () => {
    const view = project(RUNNING);
    expect(view.tickets.map((t) => markOf(t, view.tickets, view))).toEqual(["feita", "feita", "fazendo", "espera", "livre", "arquivada"]);
    expect(phasesOf(view.tickets).map((p) => [p.name, p.done, p.tickets.length])).toEqual([["O plano", 1, 1], ["A base", 1, 2], ["A tela", 0, 2]]);
    expect(progressLine(progressOf(view))).toBe("1 andando · 2 a fazer");
    expect(markOf(view.tickets[4] ?? (view.tickets[0] as never), view.tickets, { state: "pausado" })).toBe("pausada");
  });

  it("os desenhos, antes do plano, ficam numa fase só deles (o M38)", () => {
    const view = project({
      [ID]: opened({ estado: "planejando", teto: 12 }),
      "pedido-001": ticket(1, { funcao: "desenhar", para: "tiago" }),
      "pedido-002": ticket(2, { estado: "entregue", funcao: "desenhar", para: "livia" }),
      "pedido-003": ticket(3, { funcao: "planejar", depende: "1 2" }),
    });
    expect(phasesOf(view.tickets).map((p) => [p.name, p.tickets.length])).toEqual([["O desenho", 2], ["O plano", 1]]);
  });

  it("a entregue passa pelas travas, e a aceita já entrou no ramo e na homologação", () => {
    const view = project({
      ...RUNNING,
      "pedido-003": ticket(3, { estado: "entregue", dono: "tiago", pr: 9, pr_url: "https://github.com/a/b/pull/9", pr_estado: "aberto", pr_ci: "success" }),
    });
    const at = (n: number): string[] => {
      const found = view.tickets.find((t) => t.number === n);
      return found === undefined ? [] : stopsOf(found, view).map((s) => s.state);
    };
    expect(at(2)).toEqual(["passou", "passou", "passou", "passou", "passou", "passou"]);
    expect(at(3)).toEqual(["passou", "passou", "espera", "espera", "adiante", "adiante"]);
    expect(at(5)).toEqual(Array(6).fill("adiante"));
  });

  it("diz a tarefa de agora e a próxima que cabe na função do dev", () => {
    const view = project(RUNNING);
    const now = state(RUNNING);
    expect(workerOf(now, "tiago", view.tickets, view)).toMatchObject({ now: { number: 3 }, done: 2, next: undefined });
    expect(workerOf(now, "livia", view.tickets, view)).toMatchObject({ now: undefined, next: { number: 5 } });
  });

  it("escreve a linha da tarefa com a espera e quem espera por ela", () => {
    const view = project(RUNNING);
    const third = view.tickets.find((t) => t.number === 3);
    expect(third === undefined ? "" : taskLine(third, view.tickets)).toBe("fase A base · veio depois da #2 · #4 espera por ela");
  });

  it("conta os minutos da tarefa e o que aconteceu com ela, dos fatos da tela", () => {
    const fact = (id: string, type: string, tick: number, data: Record<string, unknown>): EnvelopeV1 => ({ id, type, tick, data }) as unknown as EnvelopeV1;
    const timeline = [
      fact("1", "campsverso.office.ticket.taken.v1", 240, { avatar_id: "tiago", ticket_id: "pedido-003" }),
      fact("2", "campsverso.office.ticket.taken.v1", 300, { avatar_id: "livia", ticket_id: "pedido-005" }),
    ];
    const now = state(RUNNING);
    expect(minutesOn(now, timeline, "tiago", "pedido-003", 240 * 27)).toBe(26);
    expect(minutesOn(now, timeline, "tiago", "pedido-005", 240 * 27)).toBeUndefined();
    expect(spanText(86)).toBe("1:26");
    expect(happeningsOf(now, timeline, [], "pedido-003").length).toBeLessThanOrEqual(1);
  });
});
