/** O mural do projeto (o M37, ADR-0108), no painel da direita: com um projeto na tela, o cabeçalho do
 * quadro vira a chave "Projeto / Pedidos soltos", e o lado do projeto tem três abas. **Plano**, o
 * resumo e as tarefas por fase; **Pessoas**, um cartão por dev; e **Quadro**, as quatro colunas de
 * sempre, só com as fichas do projeto, que o `board.ts` desenha. Sem projeto, o quadro fica como era. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import { usd } from "../costs.ts";
import { el } from "../dom.ts";
import { ciMinutes, ciShort, type TicketView } from "../panels/office.ts";
import { tickSeconds } from "../simclock.ts";
import { castOf, faceOf, functionTag, markNode, personName, plainButton, segmentsBar, spendBar } from "./bits.ts";
import type { FaceCache } from "./faces.ts";
import { chipsOf } from "./model.ts";
import { isOpening, liveMeeting, meetingName, openingLine } from "./opening.ts";
import { budgetText, type ProjectView } from "./project.ts";
import { waitsOwner } from "./wall.ts";
import { MARKS, markOf, phasesOf, progressLine, progressOf, waitsFor, workerOf } from "./tasks.ts";

export type MuralTab = "plano" | "pessoas" | "quadro";

export interface MuralActions {
  /** A janela do projeto. */
  window(): void;
  /** A janela de uma tarefa. */
  task(ticketId: string): void;
}

/** Há quantos minutos o dev está na tarefa: pelo último fato em que ele a pegou ou abriu a sessão
 * dela, se a tela ainda o tem; sem ele, nada. */
export function minutesOn(state: ObserverState, timeline: readonly EnvelopeV1[], dev: string, ticketId: string, tick: number): number | undefined {
  for (let i = timeline.length - 1; i >= 0; i--) {
    const event = timeline[i];
    const data = event?.data as { avatar_id?: unknown; dev?: unknown; ticket_id?: unknown } | undefined;
    const began = event?.type === "campsverso.office.session.opened.v1" || event?.type === "campsverso.office.ticket.taken.v1";
    if (began && event.tick !== undefined && data?.ticket_id === ticketId && (data.avatar_id ?? data.dev) === dev) {
      return Math.max(0, Math.floor(((tick - event.tick) * tickSeconds(state.session)) / 60));
    }
  }
  return undefined;
}

/** "0:26": os minutos como no relógio. */
export function spanText(minutes: number): string {
  return `${String(Math.floor(minutes / 60))}:${String(minutes % 60).padStart(2, "0")}`;
}

/** O resumo, no alto da aba Plano: o estado, a barra, a conta e o gasto. */
function summary(project: ProjectView, state: ObserverState, actions: MuralActions, guest: boolean): HTMLElement {
  const progress = progressOf(project);
  const name = (id: string): string => personName(state, id);
  const meeting = liveMeeting(project.meetings);
  const opening = isOpening(project.state);
  const line = opening
    ? openingLine(project.state, project.meetings.filter((m) => m.kind === "abertura").at(-1), project.questions, project.specStopped, name)
    : project.state === "planejando" && project.items.length > 0
      ? "O plano espera a sua aprovação."
      : progressLine(progress);
  const waits = waitsOwner(project);
  return el(
    "section",
    { className: "mural-summary" },
    el("header", {}, el("b", {}, project.title), el("span", { className: `retro-project-state ${project.state}` }, project.stateLabel)),
    !opening && progress.total > 0 && segmentsBar(progress.segments, `${String(progress.done)} de ${String(progress.total)} tarefas feitas`),
    el("p", {}, line),
    !opening && project.spent !== undefined && spendBar(project.spent, project.budget),
    !opening && !guest && el("p", { className: "mural-money" }, budgetText(project)),
    meeting !== undefined && !opening && el("p", {}, `${meetingName(meeting.kind)} ${meeting.state === "andamento" ? "está andando" : "foi chamada"}.`),
    waits && plainButton(project.state === "planejando" ? "Ver o plano" : project.state === "limites" ? "Pôr os limites" : "Responder", "primary", () => { actions.window(); }, true, "mural-responder"),
  );
}

/** A entrega nas travas diz em que pé está o CI (ADR-0112); com ele verde, faltam as outras. */
function ciNote(ticket: TicketView, state: ObserverState, tick: number): string {
  const { pr } = ticket;
  return pr?.state !== "aberto" || pr.ci === "success" ? "nas travas" : ciShort(pr, ciMinutes(pr, state, tick)) || "nas travas";
}

function taskRow(ticket: TicketView, project: ProjectView, state: ObserverState, tick: number, faces: FaceCache, actions: MuralActions): HTMLElement {
  const mark = markOf(ticket, project.tickets, project);
  const waits = waitsFor(ticket, project.tickets);
  const returns = ticket.returns ?? 0;
  const note = mark === "espera"
    ? `espera a ${waits.map((n) => `#${String(n)}`).join(", ")}`
    : mark === "travada"
      ? returns > 0 ? `voltou ${String(returns)}×` : "travada"
      : mark === "conferindo" ? ciNote(ticket, state, tick) : mark === "dono" ? "espera você" : "";
  const who = ticket.owner ?? ticket.assignee;
  const node = el(
    "button",
    { className: `mural-task ${mark}` },
    markNode(mark),
    el("span", { className: "mural-no" }, `#${String(ticket.number)}`),
    el("span", { className: "mural-title" }, ticket.title),
    note !== "" && el("small", {}, note),
    who !== undefined && faceOf(faces, who, personName(state, who)),
  );
  node.type = "button";
  node.dataset.keep = `mural-${ticket.id}`;
  node.setAttribute("aria-haspopup", "dialog");
  node.setAttribute("aria-label", `Tarefa ${String(ticket.number)}: ${ticket.title}, ${MARKS[mark].name}${note === "" ? "" : `, ${note}`}`);
  node.addEventListener("click", () => { actions.task(ticket.id); });
  return el("li", {}, node);
}

/** A aba Plano: o resumo e as tarefas por fase. O convidado não vê o custo (a tela 6, §6). */
export function planPanel(project: ProjectView, state: ObserverState, tick: number, faces: FaceCache, actions: MuralActions, guest = false): HTMLElement[] {
  const phases = phasesOf(project.tickets);
  return [
    summary(project, state, actions, guest),
    ...phases.map((phase) =>
      el(
        "section",
        { className: "mural-phase" },
        el("h3", {}, el("span", {}, phase.name), el("small", {}, `${String(phase.done)}/${String(phase.tickets.length)}`)),
        el("ul", {}, ...phase.tickets.map((ticket) => taskRow(ticket, project, state, tick, faces, actions))),
      ),
    ),
    ...(phases.length === 0 && !isOpening(project.state) ? [el("p", { className: "mural-empty" }, "As tarefas aparecem aqui quando você aprovar o plano.")] : []),
  ];
}

/** A aba Pessoas: um cartão por dev, com a tarefa de agora, o tempo, a última ação e o que vem. */
export function peoplePanel(
  project: ProjectView,
  state: ObserverState,
  tickets: readonly TicketView[],
  timeline: readonly EnvelopeV1[],
  tick: number,
  faces: FaceCache,
  actions: MuralActions,
): HTMLElement[] {
  const chips = new Map(chipsOf(state, "", tick, timeline).map((chip) => [chip.id, chip]));
  return castOf(state).map((dev) => {
    const worker = workerOf(state, dev, tickets, project);
    const name = personName(state, dev);
    const minutes = worker.now === undefined ? undefined : minutesOn(state, timeline, dev, worker.now.id, tick);
    const loose = worker.now !== undefined && worker.now.project !== project.id;
    const now = worker.now;
    const head = el(
      "header",
      {},
      faceOf(faces, dev, name, "big"),
      el(
        "div",
        {},
        el("b", {}, name),
        el("span", { className: "project-tags" }, ...worker.functions.map((f) => functionTag(f))),
      ),
      worker.mark === "travada" ? el("span", { className: "mural-stuck" }, "travada") : minutes !== undefined && el("span", { className: "mural-time" }, spanText(minutes)),
    );
    let task: HTMLElement;
    if (now === undefined) {
      task = el("p", {}, "sem tarefa");
    } else {
      const open = el("button", { className: "project-line" }, `#${String(now.number)} ${now.title}${loose ? " (pedido solto)" : ""}`);
      open.type = "button";
      open.dataset.keep = `pessoa-${now.id}`;
      open.addEventListener("click", () => { actions.task(now.id); });
      task = open;
    }
    const done = `${String(worker.done)} ${worker.done === 1 ? "feita" : "feitas"}`;
    return el(
      "section",
      { className: `mural-person${worker.mark === "travada" ? " stuck" : ""}` },
      head,
      task,
      el("p", { className: "mural-last" }, chips.get(dev)?.line ?? "fora"),
      el("footer", {}, el("span", {}, worker.next === undefined ? "depois: nada na fila" : `depois: #${String(worker.next.number)} ${worker.next.title}`), el("span", {}, done)),
    );
  });
}

/** O que muda o mural: a chave do redesenho, sem o relógio, que só anda de minuto em minuto. */
export function muralKey(project: ProjectView, state: ObserverState, tab: MuralTab, tickets: readonly TicketView[], timeline: readonly EnvelopeV1[], tick: number): string {
  const people = tab !== "pessoas"
    ? []
    : castOf(state).map((dev) => {
        const now = workerOf(state, dev, tickets, project).now;
        return [dev, now === undefined ? undefined : minutesOn(state, timeline, dev, now.id, tick)];
      });
  const lines = tab === "pessoas" ? chipsOf(state, "", tick, timeline).map((chip) => chip.line) : [];
  const running = tab === "plano" ? project.tickets.map((t) => ciNote(t, state, tick)) : [];
  return JSON.stringify([project, tab, people, lines, running, tab === "pessoas" ? tickets : []]);
}

/** O chip do alto: o título, as feitas, o total, o gasto e a barra. */
export interface ProjectChip {
  readonly title: string;
  readonly count: string;
  readonly money: string;
  readonly segments: ReturnType<typeof progressOf>["segments"];
  readonly label: string;
  /** Algo espera o proprietário: uma pergunta, os limites ou o plano. */
  readonly waiting: boolean;
}

export function projectChip(project: ProjectView): ProjectChip {
  const progress = progressOf(project);
  const opening = isOpening(project.state);
  const waiting = waitsOwner(project);
  const count = opening || progress.total === 0 ? project.stateLabel.toLowerCase() : `${String(progress.done)}/${String(progress.total)}`;
  const money = project.spent === undefined ? "" : usd(project.spent);
  return {
    title: project.title,
    count,
    money,
    segments: opening ? [] : progress.segments,
    waiting,
    label: [`O projeto ${project.title}`, count, money, waiting ? "espera você" : ""].filter((part) => part !== "").join(", "),
  };
}
