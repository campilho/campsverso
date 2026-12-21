/** As tarefas de um projeto (o M37, ADR-0108), em funções puras: a marca de cada uma, as fases do
 * plano, os segmentos da barra, o caminho das quatro travas e o que cada dev pega depois. Uma tarefa
 * é um pedido do quadro; a marca só lê o que o mundo diz dele. */
import type { ObserverState } from "@campsverso/contracts";

import type { TicketView } from "../panels/office.ts";
import type { ProjectView } from "./project.ts";

/** As marcas do mural: o símbolo, a cor (a classe do CSS) e o nome que o leitor de tela diz. */
export type Mark = "feita" | "fazendo" | "conferindo" | "livre" | "espera" | "travada" | "dono" | "pausada" | "arquivada";

export const MARKS: Readonly<Record<Mark, { readonly sign: string; readonly name: string }>> = {
  feita: { sign: "✓", name: "feita" },
  fazendo: { sign: "•••", name: "fazendo" },
  conferindo: { sign: "→", name: "entregue, nas travas" },
  livre: { sign: "", name: "livre" },
  espera: { sign: "", name: "espera outra tarefa" },
  travada: { sign: "!", name: "travada" },
  dono: { sign: "?", name: "espera você" },
  pausada: { sign: "❚❚", name: "pausada" },
  arquivada: { sign: "×", name: "arquivada" },
};

const DONE = "aceito";
const PLAN = "planejar";

/** A marca de uma tarefa, com as outras do projeto (as dependências) e o estado dele. */
export function markOf(ticket: TicketView, all: readonly TicketView[], project: Pick<ProjectView, "state">): Mark {
  if (ticket.state === DONE) {
    return "feita";
  }
  if (ticket.state === "arquivado") {
    return "arquivada";
  }
  if (project.state === "pausado") {
    return "pausada";
  }
  if (ticket.state === "travado" || ticket.gates?.escalated === true) {
    return "travada";
  }
  if (ticket.state === "entregue") {
    return ticket.function === PLAN ? "dono" : "conferindo";
  }
  if (ticket.state === "fazendo") {
    return "fazendo";
  }
  return waitsFor(ticket, all).length > 0 ? "espera" : "livre";
}

/** Os números que a tarefa ainda espera: os que ela depende e não estão feitos. */
export function waitsFor(ticket: TicketView, all: readonly TicketView[]): number[] {
  return ticket.depends.filter((n) => all.find((t) => t.number === n)?.state !== DONE);
}

/** Os números das tarefas que esperam por esta. */
export function waitedBy(ticket: TicketView, all: readonly TicketView[]): number[] {
  return all.filter((t) => t.depends.includes(ticket.number)).map((t) => t.number);
}

export interface Phase {
  readonly name: string;
  readonly tickets: readonly TicketView[];
  readonly done: number;
}

const PLAN_PHASE = "O plano";
const DESIGN = "desenhar";
const DESIGN_PHASE = "O desenho";
const OTHER_PHASE = "As tarefas";

/** As fases, na ordem em que aparecem no plano; o desenho de cada dev, antes do plano (o M38), fica
 * em "O desenho", e a tarefa sem fase (um conserto, um plano antigo) vai para "As tarefas". O
 * arquivado sai da lista e da conta. */
export function phasesOf(tickets: readonly TicketView[]): Phase[] {
  const names: string[] = [];
  const groups = new Map<string, TicketView[]>();
  for (const ticket of liveTasks(tickets)) {
    const name = ticket.phase ?? (ticket.function === PLAN ? PLAN_PHASE : ticket.function === DESIGN ? DESIGN_PHASE : OTHER_PHASE);
    const group = groups.get(name);
    if (group === undefined) {
      names.push(name);
      groups.set(name, [ticket]);
    } else {
      group.push(ticket);
    }
  }
  return names.map((name) => {
    const group = groups.get(name) ?? [];
    return { name, tickets: group, done: group.filter((t) => t.state === DONE).length };
  });
}

/** As tarefas do projeto que contam: todas, menos as arquivadas. */
export function liveTasks(tickets: readonly TicketView[]): TicketView[] {
  return tickets.filter((t) => t.state !== "arquivado");
}

export interface Progress {
  readonly total: number;
  readonly done: number;
  readonly doing: number;
  readonly stuck: number;
  readonly todo: number;
  /** Uma marca por tarefa, para a barra de segmentos: as feitas, as que andam, as travadas e o resto. */
  readonly segments: readonly Mark[];
}

export function progressOf(project: Pick<ProjectView, "state" | "tickets">): Progress {
  const marks = liveTasks(project.tickets).map((t) => markOf(t, project.tickets, project));
  const count = (...which: Mark[]): number => marks.filter((m) => which.includes(m)).length;
  const order: Mark[] = ["feita", "conferindo", "fazendo", "dono", "travada", "pausada", "livre", "espera"];
  return {
    total: marks.length,
    done: count("feita"),
    doing: count("fazendo", "conferindo"),
    stuck: count("travada"),
    todo: count("livre", "espera", "pausada", "dono"),
    segments: [...marks].sort((x, y) => order.indexOf(x) - order.indexOf(y)),
  };
}

/** "3 andando (1 travada) · 4 a fazer": a linha de baixo da barra. */
export function progressLine(progress: Progress): string {
  const parts: string[] = [];
  if (progress.doing > 0) {
    parts.push(`${String(progress.doing)} andando`);
  }
  if (progress.stuck > 0) {
    parts.push(`${String(progress.stuck)} ${progress.stuck === 1 ? "travada" : "travadas"}`);
  }
  if (progress.todo > 0) {
    parts.push(`${String(progress.todo)} a fazer`);
  }
  return parts.length === 0 ? (progress.total === 0 ? "sem tarefas ainda" : "tudo feito") : parts.join(" · ");
}

// ---------------------------------------------------------------- o caminho da entrega

export type StopState = "passou" | "barrou" | "espera" | "adiante";

export interface Stop {
  readonly name: string;
  readonly state: StopState;
  readonly line: string;
}

/** As quatro travas, o ramo e a homologação, na ordem por que a entrega passa (ADR-0106). A
 * constituição não tem um fato próprio: quem a recusa é o publicador, e a entrega volta. */
export function stopsOf(ticket: TicketView, project: ProjectView): Stop[] {
  const merged = ticket.state === DONE;
  const gates = ticket.gates;
  const ci = merged ? "success" : ticket.pr?.state === "aberto" ? ticket.pr.ci : undefined;
  const open = merged || ticket.pr?.state === "aberto";
  const stop = (name: string, state: StopState, line: string): Stop => ({ name, state, line });
  const reviewed = merged || gates?.reviewed === true;
  const grave = gates?.grave ?? 0;
  const tested = project.homologation;
  const homologation: Stop = !merged || tested === undefined
    ? stop("a homologação", "adiante", "")
    : tested.result === "passou"
      ? stop("a homologação", "passou", "a ponta do ramo passou")
      : tested.result === "falhou"
        ? stop("a homologação", "barrou", "a ponta do ramo falhou")
        : stop("a homologação", "espera", "a ponta espera os testes");
  return [
    ci === undefined
      ? stop("o CI verde", "adiante", "")
      : ci === "success"
        ? stop("o CI verde", "passou", "os testes passaram")
        : ci === "failure"
          ? stop("o CI verde", "barrou", "os testes falharam")
          : stop("o CI verde", "espera", "os testes estão rodando"),
    open ? stop("a constituição", "passou", "não toca no que é proibido") : stop("a constituição", "adiante", ""),
    !open || !reviewed
      ? stop("o revisor", open ? "espera" : "adiante", open ? "outro modelo está lendo" : "")
      : grave > 0
        ? stop("o revisor", "barrou", grave === 1 ? "um achado grave" : `${String(grave)} achados graves`)
        : stop("o revisor", "passou", "nenhum achado grave"),
    merged || gates?.accepted === true
      ? stop("o aceite", "passou", "o pedido foi atendido")
      : stop("o aceite", open ? "espera" : "adiante", open ? "espera o gerente" : ""),
    merged ? stop("no ramo", "passou", "entrou no ramo do projeto") : stop("no ramo", "adiante", ""),
    homologation,
  ];
}

// ---------------------------------------------------------------- as pessoas

export interface WorkerView {
  readonly id: string;
  readonly functions: readonly string[];
  /** A tarefa de agora: a que o dev está fazendo ou a travada que ele tinha. */
  readonly now: TicketView | undefined;
  readonly mark: Mark | undefined;
  /** A próxima que o dev pode pegar: a dele primeiro, depois a primeira livre da função dele. */
  readonly next: TicketView | undefined;
  readonly done: number;
}

/** As funções do dev na equipe, que o mundo diz no avatar; sem elas, o dev pega qualquer tarefa. */
export function functionsOf(state: ObserverState, dev: string): string[] {
  const said = state.entities[dev]?.attributes.funcoes;
  return typeof said === "string" && said !== "" ? said.split(/\s+/) : [];
}

export function workerOf(state: ObserverState, dev: string, tickets: readonly TicketView[], project: ProjectView): WorkerView {
  const functions = functionsOf(state, dev);
  const now = tickets.find((t) => t.owner === dev && t.state === "fazendo") ?? tickets.find((t) => t.owner === dev && t.state === "travado");
  const fits = (t: TicketView): boolean => t.function === undefined || functions.length === 0 || functions.includes(t.function);
  const free = liveTasks(project.tickets).filter((t) => t.state === "a_fazer" && t.id !== now?.id && fits(t));
  const ready = free.filter((t) => waitsFor(t, project.tickets).length === 0);
  const next = ready.find((t) => t.assignee === dev) ?? ready.find((t) => t.assignee === undefined) ?? free.find((t) => t.assignee === dev);
  return {
    id: dev,
    functions,
    now,
    mark: now === undefined ? undefined : markOf(now, tickets, project),
    next,
    done: project.tickets.filter((t) => t.owner === dev && t.state === DONE).length,
  };
}
