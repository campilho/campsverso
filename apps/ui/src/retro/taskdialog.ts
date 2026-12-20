/** A janela de uma tarefa do projeto (o M37, ADR-0108): de quem é, o que ela atende e espera, o
 * caminho da entrega pelas quatro travas, o ramo e a homologação, e o que aconteceu com ela. O que o
 * gerente faz com a tarefa (aceitar, devolver, pausar, soltar) continua na ficha, que um botão abre. */
import type { EnvelopeV1, EventLabel, ObserverState } from "@campsverso/contracts";

import { el } from "../dom.ts";
import { parkedLine, pullRequestLine, PR_URL, ticketsOf, type TicketView } from "../panels/office.ts";
import { clockText } from "../simclock.ts";
import { describe } from "../timeline.ts";
import { retroWindow } from "./about.ts";
import { faceOf, functionTag, markNode, personName, plainButton, swap } from "./bits.ts";
import type { FaceCache } from "./faces.ts";
import { choiceLine, storyName } from "./opening.ts";
import { projectOf, type ProjectView } from "./project.ts";
import { stopSign } from "./projectdialog.ts";
import { markOf, stopsOf, waitedBy, waitsFor } from "./tasks.ts";

export interface TaskActions {
  /** A ficha do pedido, com os botões do gerente. */
  ticket(ticketId: string): void;
}

const numbers = (list: readonly number[]): string => list.map((n) => `#${String(n)}`).join(", ");

/** A linha de baixo do título: "fase A tela · atende H1, H2 · espera a #44 · a #49 espera por ela". */
export function taskLine(ticket: TicketView, all: readonly TicketView[]): string {
  const [waits, after] = [waitsFor(ticket, all), waitedBy(ticket, all)];
  return [
    ticket.phase === undefined ? "" : `fase ${ticket.phase}`,
    (ticket.stories ?? []).length === 0 ? "" : `atende ${(ticket.stories ?? []).map(storyName).join(", ")}`,
    waits.length === 0 ? (ticket.depends.length === 0 ? "" : `veio depois da ${numbers(ticket.depends)}`) : `espera a ${numbers(waits)}`,
    after.length === 0 ? "" : `${numbers(after)} ${after.length === 1 ? "espera" : "esperam"} por ela`,
  ]
    .filter((part) => part !== "")
    .join(" · ");
}

export interface Happening {
  readonly id: string;
  readonly time: string;
  readonly text: string;
}

/** O que aconteceu com a tarefa, dos fatos que a tela ainda tem, do mais antigo ao mais novo. */
export function happeningsOf(state: ObserverState, timeline: readonly EnvelopeV1[], labels: readonly EventLabel[], ticketId: string): Happening[] {
  const found: Happening[] = [];
  for (const event of timeline) {
    const data = event.data as Record<string, unknown>;
    if (data.ticket_id !== ticketId || !event.type.startsWith("campsverso.office.")) {
      continue;
    }
    const said = describe(event, labels);
    if (said === undefined) {
      continue;
    }
    const who = [data.avatar_id, data.dev, data.by, data.author].find((id): id is string => typeof id === "string" && state.entities[id]?.kind === "avatar");
    found.push({
      id: event.id,
      time: event.tick === undefined ? "" : clockText(state, event.tick).slice(0, 5),
      text: who === undefined || /^[oa] |^PR /.test(said) ? said.charAt(0).toUpperCase() + said.slice(1) : `${personName(state, who)} ${said}`,
    });
  }
  return found;
}

export class TaskDialog {
  readonly element: HTMLDialogElement;
  private returnTo: HTMLElement | null = null;
  private ticketId = "";
  private shown = "";
  private readonly actions: TaskActions;
  private readonly faces: FaceCache;

  constructor(parent: HTMLElement, actions: TaskActions, faces: FaceCache) {
    this.actions = actions;
    this.faces = faces;
    this.element = el("dialog", { className: "retro-dialog retro-task-dialog" });
    this.element.setAttribute("aria-modal", "true");
    this.element.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.element.addEventListener("close", () => {
      this.shown = "";
      this.returnTo?.focus();
    });
    parent.append(this.element);
  }

  get isOpen(): boolean {
    return this.element.open;
  }

  open(ticketId: string, state: ObserverState, timeline: readonly EnvelopeV1[]): void {
    this.returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    this.ticketId = ticketId;
    this.shown = "";
    this.update(state, timeline);
    if (!this.element.open) {
      this.element.showModal();
    }
    this.element.querySelector<HTMLElement>(".retro-close")?.focus();
  }

  update(state: ObserverState, timeline: readonly EnvelopeV1[]): void {
    const project = projectOf(state);
    const ticket = ticketsOf(state).find((t) => t.id === this.ticketId);
    const happened = happeningsOf(state, timeline, state.session?.labels ?? [], this.ticketId);
    const key = JSON.stringify([ticket, project, happened, this.faces.version]);
    if (key === this.shown) {
      return;
    }
    this.shown = key;
    const body = ticket === undefined ? [el("p", {}, "Esta tarefa saiu do quadro.")] : this.body(ticket, project?.id === ticket.project ? project : undefined, state, happened);
    const window = retroWindow(ticket === undefined ? "A tarefa" : `A tarefa · #${String(ticket.number)}`, () => { this.element.close(); }, ...body);
    window.classList.add("retro-project", "wide");
    const inside = window.querySelector<HTMLElement>(".retro-window-body");
    if (inside !== null) {
      inside.dataset.scroll = "janela";
    }
    swap(this.element, window);
    this.element.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
  }

  private body(ticket: TicketView, project: ProjectView | undefined, state: ObserverState, happened: readonly Happening[]): HTMLElement[] {
    const all = project?.tickets ?? [ticket];
    const mark = markOf(ticket, all, project ?? { state: "em_andamento" });
    const who = ticket.owner ?? ticket.assignee;
    const head = el(
      "div",
      { className: "task-head" },
      markNode(mark),
      el(
        "div",
        {},
        el("b", {}, `#${String(ticket.number)} · ${ticket.title}`),
        functionTag(ticket.function),
        el("span", { className: `task-size ${ticket.size}` }, ticket.size),
        el("p", { className: "retro-project-note" }, taskLine(ticket, all)),
      ),
      who !== undefined && el("span", { className: "task-who" }, faceOf(this.faces, who, personName(state, who), "big"), personName(state, who)),
    );
    const route = project?.meetings.find((m) => m.id === ticket.route);
    const stops = project === undefined || ticket.function === "planejar" ? [] : stopsOf(ticket, project);
    const pr = ticket.pr === undefined ? undefined : PR_URL.test(ticket.pr.url) ? el("a", {}, pullRequestLine(ticket.pr)) : el("span", {}, pullRequestLine(ticket.pr));
    if (pr instanceof HTMLAnchorElement && ticket.pr !== undefined) {
      pr.href = ticket.pr.url;
      pr.target = "_blank";
      pr.rel = "noopener noreferrer";
    }
    const returns = ticket.returns ?? 0;
    return [
      head,
      el(
        "div",
        { className: "project-columns" },
        el(
          "div",
          { className: "project-main" },
          stops.length > 0 &&
            el(
              "section",
              { className: "project-card" },
              el("h3", {}, "O caminho da entrega"),
              el("ol", { className: "task-stops" }, ...stops.map((stop) => el("li", { className: stop.state }, stopSign(stop.name, stop.state, stop.line), el("b", {}, stop.name), el("span", {}, stop.line)))),
            ),
          el(
            "section",
            { className: "project-card" },
            el("h3", {}, "O que aconteceu"),
            happened.length === 0
              ? el("p", { className: "retro-project-note" }, "Nada ainda, ou já faz tempo: a tela guarda só os fatos mais novos.")
              : el("ol", { className: "task-happened" }, ...happened.map((h) => el("li", {}, el("time", {}, h.time), el("span", {}, h.text)))),
          ),
        ),
        el(
          "div",
          { className: "project-side" },
          el("section", { className: "project-card" }, el("h3", {}, "O que fazer"), el("p", { className: "project-request" }, ticket.description), el("p", { className: "retro-project-note" }, `Pronta quando: ${ticket.acceptance}`)),
          (ticket.parked !== undefined || ticket.comment !== undefined || returns > 0) &&
            el(
              "section",
              { className: "project-card needs" },
              el("h3", {}, returns > 0 ? `Voltou ${String(returns)} ${returns === 1 ? "vez" : "vezes"}` : "O que falta"),
              ticket.parked !== undefined && el("p", {}, parkedLine(ticket.parked)),
              ticket.comment !== undefined && el("p", { className: "project-request" }, ticket.comment),
            ),
          route !== undefined &&
            el(
              "section",
              { className: "project-card" },
              el("h3", {}, "A reunião de rota"),
              ...route.speeches.map((speech) =>
                el("blockquote", { className: "project-speech" }, el("b", {}, personName(state, speech.who)), ` ${speech.text}`, speech.choice !== undefined && el("small", {}, choiceLine(speech.choice))),
              ),
              el("p", { className: "retro-project-note" }, route.state === "encerrada" ? "Os devs opinaram: quem decide é o gerente." : "Ainda não acabou."),
            ),
          pr !== undefined && el("section", { className: "project-card" }, pr),
        ),
      ),
      el("div", { className: "retro-about-buttons" }, plainButton("Abrir a ficha", "primary", () => { this.element.close(); this.actions.ticket(ticket.id); }, true, "ficha")),
    ];
  }
}
