/** A janela do projeto (o M35, ADR-0106; o M37, ADR-0108). Sem projeto, o proprietário pede um em
 * dois passos: o que espera e quem vai à reunião de abertura. Com ele, a janela mostra onde o projeto
 * está: a reunião com as perguntas, os limites, o plano para aprovar e, com o plano andando, a visão
 * geral, as reuniões e a especificação.
 *
 * Nada aqui decide coisa do mundo: cada botão vira uma proposta do gerente, e o kernel decide. O
 * gateway recusa o projeto ao jogador e ao convidado; a tela só desliga os botões deles. A janela se
 * refaz a cada mudança, sem engolir o que se escreve: os campos ficam guardados aqui. */
import type { ObserverState } from "@campsverso/contracts";

import { usd } from "../costs.ts";
import { el } from "../dom.ts";
import { PR_URL, type TicketView } from "../panels/office.ts";
import { clockText, dayText } from "../simclock.ts";
import { retroWindow } from "./about.ts";
import { castOf, faceOf, functionTag, markNode, personName, plainButton, segmentsBar, spendBar, swap } from "./bits.ts";
import type { FaceCache } from "./faces.ts";
import {
  answerOf,
  choiceLine,
  endingLine,
  expectedUsd,
  isOpening,
  itemsOf,
  letterOf,
  liveMeeting,
  meetingName,
  minutesText,
  modelName,
  MODELS,
  openingLine,
  STEPS,
  storyName,
  type Answer,
  type MeetingView,
  type QuestionView,
  type SpecView,
} from "./opening.ts";
import {
  ADJUST_MAX,
  BUDGET_MAX,
  budgetText,
  limitsProblem,
  projectOf,
  projectProblem,
  REQUIREMENT_MAX,
  SLUG_MAX,
  slugOf,
  uncovered,
  type Limits,
  type NewProject,
  type PlanItemView,
  type ProjectView,
} from "./project.ts";
import { functionsOf, progressLine, progressOf, stopsOf, workerOf, type StopState } from "./tasks.ts";

/** A tela do ramo do projeto, de pé no supervisor (`homologation_docker.py`). */
const HOMOLOGATION_URL = "http://127.0.0.1:8767";
/** Quanto um botão fica "enviado" à espera de o mundo mudar; depois, vale tentar de novo. */
const PENDING_MS = 60_000;
const ANSWER_MAX = 1000;

export interface ProjectActions {
  request(project: NewProject): void;
  answer(answer: Answer): void;
  closeMeeting(): void;
  retrySpec(projectId: string): void;
  setLimits(projectId: string, limits: Limits): void;
  approve(projectId: string): void;
  /** Devolver o plano a quem planeja, com o que mudar: é a devolução do pedido do plano. */
  returnPlan(ticketId: string, comment: string): void;
  adjust(projectId: string, request: string): void;
  archive(projectId: string, comment: string): void;
  /** A janela da tarefa: o caminho da entrega e o que aconteceu. */
  task(ticketId: string): void;
}

export interface ProjectContext {
  readonly state: ObserverState;
  /** O gerente está com quem joga, e a conexão está aberta. */
  readonly manager: boolean;
  /** A pessoa pode mexer no projeto: o proprietário e o operador. */
  readonly owner: boolean;
  /** O gerente está sem ninguém, e a pessoa pode assumi-lo: o "Assumir o gerente e aprovar". */
  readonly canAssume?: boolean;
  /** O convidado só assiste, e não vê o custo do projeto (a tela 6, §6). */
  readonly guest?: boolean;
}

type Tab = "geral" | "plano" | "reunioes" | "especificacao";

const STOP_SIGNS: Readonly<Record<StopState, string>> = { passou: "✓", barrou: "×", espera: "–", adiante: "" };

/** Um sinal das travas, com o nome e o estado para o leitor de tela. */
export function stopSign(name: string, state: StopState, line: string): HTMLElement {
  const sign = el("span", { className: `task-stop-sign ${state}`, title: line === "" ? name : `${name}: ${line}` }, STOP_SIGNS[state]);
  sign.setAttribute("role", "img");
  sign.setAttribute("aria-label", `${name}: ${line === "" ? "ainda não chegou" : line}`);
  return sign;
}

export class ProjectDialog {
  readonly element: HTMLDialogElement;
  private returnTo: HTMLElement | null = null;
  private readonly actions: ProjectActions;
  private readonly faces: FaceCache;
  private shown = "";
  private context: ProjectContext | undefined;
  private tab: Tab = "geral";
  /** O pedido em rascunho, e em que passo dele a pessoa está. */
  private step: 1 | 2 = 1;
  private model = "funcionalidade";
  private people: Set<string> | undefined;
  private slugEdited = false;
  private readonly title: HTMLInputElement;
  private readonly slug: HTMLInputElement;
  private readonly request: HTMLTextAreaElement;
  private readonly budget: HTMLInputElement;
  private readonly offHours: HTMLInputElement;
  private readonly adjustText: HTMLTextAreaElement;
  private readonly planText: HTMLTextAreaElement;
  /** O projeto para o qual o teto sugerido já entrou no campo. */
  private suggestedFor = "";
  /** A resposta em rascunho de cada pergunta: a opção (0 é "outra resposta") e o texto. */
  private readonly options = new Map<string, number>();
  private readonly answers = new Map<string, HTMLTextAreaElement>();
  private readonly sent = new Map<string, number>();

  constructor(parent: HTMLElement, actions: ProjectActions, faces: FaceCache) {
    this.actions = actions;
    this.faces = faces;
    this.element = el("dialog", { className: "retro-dialog retro-project-dialog" });
    this.element.setAttribute("aria-modal", "true");
    this.element.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.element.addEventListener("close", () => {
      this.shown = "";
      this.returnTo?.focus();
    });
    parent.append(this.element);
    this.title = this.input("title", 80, "A tela da ficha");
    this.slug = this.input("slug", SLUG_MAX, "a-tela-da-ficha");
    this.request = this.area("request", REQUIREMENT_MAX, "O que você quer, para quem, e como vai saber que ficou bom. Escreva como falaria: o que faltar, os devs perguntam.");
    this.request.rows = 6;
    this.budget = this.input("budget", 8, "25");
    this.budget.type = "number";
    this.budget.min = "1";
    this.budget.max = String(BUDGET_MAX);
    this.offHours = el("input");
    this.offHours.type = "checkbox";
    this.offHours.dataset.keep = "offhours";
    this.adjustText = this.area("adjust", ADJUST_MAX, "O que você testou, o que está errado e o que espera.");
    this.adjustText.setAttribute("aria-label", "O que ajustar");
    this.planText = this.area("plan", ANSWER_MAX, "O que mudar no plano: juntar, separar, tirar ou trocar a ordem.");
    this.planText.setAttribute("aria-label", "O que mudar no plano");
    this.title.addEventListener("input", () => {
      if (!this.slugEdited) {
        this.slug.value = slugOf(this.title.value);
      }
      this.check();
    });
    this.slug.addEventListener("input", () => {
      this.slugEdited = this.slug.value !== "";
      this.check();
    });
    this.request.addEventListener("input", () => { this.check(); });
    this.budget.addEventListener("input", () => { this.check(); });
    for (const area of [this.adjustText, this.planText]) {
      area.addEventListener("input", () => { this.check(); });
    }
  }

  private input(keep: string, max: number, placeholder: string): HTMLInputElement {
    const node = el("input", { className: "retro-input" });
    node.maxLength = max;
    node.placeholder = placeholder;
    node.dataset.keep = keep;
    return node;
  }

  private area(keep: string, max: number, placeholder: string): HTMLTextAreaElement {
    const node = el("textarea", { className: "retro-input" });
    node.maxLength = max;
    node.placeholder = placeholder;
    node.dataset.keep = keep;
    return node;
  }

  get isOpen(): boolean {
    return this.element.open;
  }

  open(context: ProjectContext): void {
    this.returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    this.shown = "";
    this.tab = "geral";
    this.update(context);
    this.element.showModal();
    this.element.querySelector<HTMLElement>(".retro-close")?.focus();
  }

  close(): void {
    this.element.close();
  }

  /** Refaz a janela quando algo do projeto muda. */
  update(context: ProjectContext): void {
    this.context = context;
    const project = projectOf(context.state);
    if (project !== undefined && this.sent.delete("pedir")) {
      // O projeto nasceu: o rascunho já foi, e o próximo começa vazio.
      this.title.value = this.slug.value = this.request.value = "";
      this.slugEdited = false;
      this.people = undefined;
      this.step = 1;
    }
    const now = Date.now();
    for (const [key, at] of this.sent) {
      if (now - at >= PENDING_MS) {
        this.sent.delete(key);
      }
    }
    const key = JSON.stringify([project, context.manager, context.owner, context.canAssume, this.tab, this.step, this.model, [...(this.people ?? [])], [...this.sent.keys()], [...this.options], this.faces.version]);
    if (key === this.shown) {
      return;
    }
    this.shown = key;
    const wide = project !== undefined || this.step === 2 || (context.owner && context.manager);
    const window = retroWindow(this.heading(project), () => { this.element.close(); }, ...this.body(project, context));
    window.classList.add("retro-project");
    window.classList.toggle("wide", wide);
    const body = window.querySelector<HTMLElement>(".retro-window-body");
    if (body !== null) {
      body.dataset.scroll = "janela";
    }
    swap(this.element, window);
    this.element.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
    this.check();
  }

  private refresh(): void {
    if (this.context !== undefined) {
      this.update(this.context);
    }
  }

  private heading(project: ProjectView | undefined): string {
    return project === undefined ? "Projeto" : `Projeto · ${project.title}`;
  }

  private may(): boolean {
    return this.context?.owner === true && this.context.manager;
  }

  /** Manda uma vez só: o botão fica "enviado" até o mundo mudar, ou por um minuto. */
  private once(key: string, send: () => void): void {
    if (!this.sent.has(key)) {
      this.sent.set(key, Date.now());
      send();
      this.refresh();
    }
  }

  private body(project: ProjectView | undefined, context: ProjectContext): HTMLElement[] {
    if (project === undefined) {
      return this.asking(context);
    }
    const why = this.may() ? [] : [el("p", { className: "retro-project-note" }, context.owner ? (project.state === "planejando" ? "Para mudar o plano, assuma o gerente." : "Assuma o gerente para responder.") : "Só o proprietário mexe no projeto: você acompanha.")];
    if (project.state === "limites") {
      return [this.stepper(3), ...why, ...this.limits(project)];
    }
    if (isOpening(project.state)) {
      return [this.stepper(2), ...why, ...this.meeting(project, context.state)];
    }
    if (project.state === "planejando" && project.round === 1) {
      return [this.stepper(4), ...why, ...this.planning(project)];
    }
    return [...why, ...this.running(project, context.state)];
  }

  /** Os quatro passos, com os feitos marcados. */
  private stepper(current: number): HTMLElement {
    const list = el(
      "ol",
      { className: "project-steps" },
      ...STEPS.map((name, i) => {
        const at = i + 1;
        const state = at < current ? "done" : at === current ? "now" : "";
        const item = el("li", { className: state }, el("b", {}, at < current ? "✓" : String(at)), el("span", {}, name));
        if (at === current) {
          item.setAttribute("aria-current", "step");
        }
        return item;
      }),
    );
    list.setAttribute("aria-label", "Os passos da abertura");
    return list;
  }

  // ---------------------------------------------------------------- o pedido, em dois passos

  private draft(): NewProject {
    const cast = this.context === undefined ? [] : castOf(this.context.state);
    const people = this.people;
    return {
      slug: this.slug.value.trim(),
      title: this.title.value.trim(),
      request: this.request.value,
      model: this.model,
      people: people === undefined ? cast : cast.filter((dev) => people.has(dev)),
    };
  }

  /** Os avisos e os botões que dependem do que está escrito, sem refazer a janela. */
  private check(): void {
    const draft = this.draft();
    const said = this.title.value !== "" || this.request.value !== "";
    const problem = projectProblem(this.step === 1 ? { ...draft, people: ["qualquer"] } : draft);
    this.set(".project-problem", said || this.step === 2 ? problem : undefined);
    this.enable("pedir", problem === undefined);
    const limits = limitsProblem(this.limitsNow());
    this.set(".project-limits-problem", limits);
    this.enable("planejar", limits === undefined);
    this.enable("ajustar", this.adjustText.value.trim() !== "");
    this.enable("devolver-plano", this.planText.value.trim() !== "");
  }

  private set(where: string, text: string | undefined): void {
    const node = this.element.querySelector(where);
    if (node !== null) {
      node.textContent = text ?? "";
    }
  }

  private enable(keep: string, on: boolean): void {
    const node = [...this.element.querySelectorAll<HTMLButtonElement>("button[data-keep]")].find((b) => b.dataset.keep === keep);
    if (node !== undefined) {
      node.disabled = !on || node.dataset.off === "1";
    }
  }

  private problem(className: string): HTMLElement {
    const node = el("p", { className: `retro-project-problem ${className}` });
    node.setAttribute("role", "status");
    return node;
  }

  private asking(context: ProjectContext): HTMLElement[] {
    if (!this.may()) {
      const why = context.owner ? "Assuma o gerente para abrir um projeto." : "Só o proprietário abre um projeto.";
      return [el("p", {}, "Nenhum projeto em andamento."), el("p", { className: "retro-project-note" }, why)];
    }
    if (this.sent.has("pedir")) {
      return [
        this.stepper(1),
        el("p", {}, "O gerente está indo ao quadro pedir o projeto. Assim que ele escrever, a reunião de abertura aparece aqui."),
        this.buttons(plainButton("Voltar ao pedido", "", () => { this.sent.delete("pedir"); this.refresh(); }, true, "voltar")),
      ];
    }
    return this.step === 1 ? this.what() : this.who(context.state);
  }

  private what(): HTMLElement[] {
    const models = el(
      "div",
      { className: "project-models" },
      ...MODELS.map((model) => {
        const on = model.id === this.model;
        const node = el(
          "button",
          { className: `project-model${on ? " on" : ""}` },
          el("b", {}, model.name),
          el("span", {}, model.about),
          el("small", {}, `Sai: ${model.out}.`),
        );
        node.type = "button";
        node.dataset.keep = `modelo-${model.id}`;
        node.setAttribute("role", "radio");
        node.setAttribute("aria-checked", on ? "true" : "false");
        node.addEventListener("click", () => {
          this.model = model.id;
          this.refresh();
        });
        return node;
      }),
    );
    models.setAttribute("role", "radiogroup");
    models.setAttribute("aria-label", "Que tipo de projeto");
    const next = plainButton("Próximo: quem vai à reunião", "primary", () => {
      this.step = 2;
      this.refresh();
    }, true, "pedir");
    return [
      this.stepper(1),
      models,
      el("div", { className: "project-pair" }, this.field("O título", this.title), this.field("O nome do ramo (projeto/…)", this.slug)),
      this.field("O que você espera", this.request),
      this.problem("project-problem"),
      this.buttons(next),
    ];
  }

  private who(state: ObserverState): HTMLElement[] {
    const cast = castOf(state);
    const people = this.people ?? new Set(cast);
    const rows = cast.map((dev) => {
      const box = el("input");
      box.type = "checkbox";
      box.checked = people.has(dev);
      box.dataset.keep = `dev-${dev}`;
      box.addEventListener("change", () => {
        const now = new Set(people);
        if (box.checked) {
          now.add(dev);
        } else {
          now.delete(dev);
        }
        this.people = now;
        this.refresh();
      });
      const name = personName(state, dev);
      const functions = functionsOf(state, dev);
      const line = functions.includes("planejar") ? "pergunta, e depois escreve a especificação e o plano" : "lê o pedido e pergunta o que falta";
      return el(
        "label",
        { className: `project-person${people.has(dev) ? " on" : ""}` },
        box,
        faceOf(this.faces, dev, name, "big"),
        el("span", { className: "project-person-who" }, el("b", {}, name), el("span", { className: "project-tags" }, ...functions.map((f) => functionTag(f)))),
        el("span", { className: "project-person-line" }, people.has(dev) ? line : "não vai: recebe o plano no repasse"),
      );
    });
    const send = plainButton("Abrir e chamar a reunião", "primary", () => {
      const draft = this.draft();
      if (projectProblem(draft) === undefined) {
        this.once("pedir", () => { this.actions.request(draft); });
      }
    }, true, "pedir");
    const back = plainButton("Voltar", "", () => {
      this.step = 1;
      this.refresh();
    }, true, "voltar");
    return [
      this.stepper(1),
      el(
        "div",
        { className: "project-columns" },
        el(
          "div",
          { className: "project-main" },
          el("h3", {}, "Quem vai à reunião de abertura"),
          ...rows,
          el("p", { className: "retro-project-note" }, "Isto escolhe a reunião, não o trabalho: depois do plano, quem tem a função pega a tarefa."),
        ),
        el(
          "div",
          { className: "project-side" },
          el(
            "section",
            { className: "project-card" },
            el("h3", {}, "O que acontece ao abrir"),
            el(
              "ol",
              { className: "project-next" },
              el("li", {}, "Os devs leem o seu texto e perguntam só o que falta: no máximo cinco perguntas."),
              el("li", {}, "Com as respostas, sai a especificação."),
              el("li", {}, "Você confere o teto, já com uma sugestão."),
              el("li", {}, "Sai o plano, e você aprova. As tarefas vão para o mural."),
            ),
            el("p", { className: "retro-project-note" }, "Fora do expediente, a reunião espera os devs. Nada é programado antes de você aprovar."),
          ),
        ),
      ),
      this.problem("project-problem"),
      this.buttons(back, send),
    ];
  }

  // ---------------------------------------------------------------- a reunião e as perguntas

  private meeting(project: ProjectView, state: ObserverState): HTMLElement[] {
    const opening = project.meetings.filter((m) => m.kind === "abertura").at(-1);
    const live = liveMeeting(project.meetings);
    const name = (id: string): string => personName(state, id);
    const open = project.questions.filter((q) => q.open);
    const items = itemsOf(project.asks, project.questions, project.meetings);
    const facts = [`${String(project.questions.length)} ${project.questions.length === 1 ? "pergunta" : "perguntas"}`];
    if (opening?.state === "andamento" && opening.endsBy !== undefined) {
      facts.push(`acaba até as ${clockText(state, opening.endsBy).slice(0, 5)}`);
    }
    if (project.spent !== undefined) {
      facts.push(`${usd(project.spent)} até agora`);
    }
    const middle = el(
      "div",
      { className: "project-main" },
      ...(open.length === 0
        ? [el("section", { className: "project-card" }, el("p", {}, openingLine(project.state, opening, project.questions, project.specStopped, name)))]
        : open.map((question, i) => this.question(question, name, i === 0))),
      el(
        "section",
        { className: "project-card" },
        el("h3", {}, "As perguntas mínimas"),
        el(
          "ul",
          { className: "project-items" },
          ...items.map((item) =>
            el(
              "li",
              { className: item.state.replace(" ", "-") },
              el("i", {}, item.state === "respondida" || item.state === "no pedido" ? "✓" : item.state === "espera" ? "?" : item.state === "pulada" ? "–" : ""),
              el("b", {}, item.name),
              el("span", {}, item.line),
            ),
          ),
        ),
      ),
    );
    const buttons: HTMLElement[] = [];
    const may = this.may();
    if (may) {
      buttons.push(this.archiveButton(project));
      if (live !== undefined) {
        buttons.push(plainButton("Encerrar a reunião", "", () => { this.once(`encerrar-${live.id}`, () => { this.actions.closeMeeting(); }); }, !this.sent.has(`encerrar-${live.id}`), "encerrar"));
      }
      if (project.specStopped) {
        buttons.push(plainButton("Tentar a especificação de novo", "primary", () => { this.once("tentar", () => { this.actions.retrySpec(project.id); }); }, !this.sent.has("tentar"), "tentar"));
      }
    }
    return [
      el("div", { className: "project-facts" }, el("b", {}, openingLine(project.state, opening, project.questions, project.specStopped, name)), el("span", {}, facts.join(" · "))),
      el(
        "div",
        { className: "project-columns three" },
        el("div", { className: "project-room" }, opening === undefined ? el("p", {}, "A reunião ainda não foi chamada.") : this.room(opening, state)),
        middle,
        el(
          "div",
          { className: "project-side" },
          el(
            "section",
            { className: "project-card" },
            el("h3", {}, "O seu pedido"),
            el("p", { className: "retro-project-note" }, project.model === undefined ? "" : modelName(project.model)),
            el("p", { className: "project-request" }, project.requirement),
          ),
        ),
      ),
      ...(buttons.length === 0 ? [] : [this.buttons(...buttons)]),
    ];
  }

  /** Quem está na sala, de quem é a vez e o que cada um disse. */
  private room(meeting: MeetingView, state: ObserverState): HTMLElement {
    const people = meeting.invited.map((id) => {
      const name = personName(state, id);
      const here = meeting.present.includes(id);
      const speaking = meeting.state === "andamento" && meeting.turn === id;
      const spoke = meeting.speeches.some((s) => s.who === id);
      const line = speaking ? "com a palavra" : spoke ? "já falou" : here ? "na mesa" : meeting.state === "encerrada" ? "não foi" : "vem quando puder";
      return el("li", { className: speaking ? "speaking" : "" }, faceOf(this.faces, id, name), el("b", {}, name), el("span", {}, line));
    });
    return el(
      "section",
      { className: "project-card" },
      el("h3", {}, "Quem está na sala"),
      el("ul", { className: "project-present" }, ...people),
      ...this.speeches(meeting, state),
      meeting.state === "encerrada" && el("p", { className: "retro-project-note" }, endingLine(meeting)),
    );
  }

  private speeches(meeting: MeetingView, state: ObserverState): HTMLElement[] {
    return meeting.speeches.map((speech) =>
      el(
        "blockquote",
        { className: "project-speech" },
        el("b", {}, personName(state, speech.who)),
        ` ${speech.text}`,
        speech.choice !== undefined && el("small", {}, choiceLine(speech.choice)),
      ),
    );
  }

  /** Uma pergunta: as opções, a recomendada, o campo, e os três jeitos de resolver. */
  private question(question: QuestionView, name: (id: string) => string, first: boolean): HTMLElement {
    const may = this.may();
    const pending = this.sent.has(question.id);
    const off = !may || pending;
    const chosen = this.options.get(question.id) ?? question.recommended;
    let said = this.answers.get(question.id);
    if (said === undefined) {
      said = this.area(`texto-${question.id}`, ANSWER_MAX, "Comente a opção, ou escreva outra resposta");
      said.rows = 2;
      said.setAttribute("aria-label", `A resposta da pergunta: ${question.question}`);
      this.answers.set(question.id, said);
    }
    said.disabled = off;
    const field = said;
    const radio = (value: number, letter: string, label: string, best: boolean): HTMLElement => {
      const node = el("input");
      node.type = "radio";
      node.name = `opcao-${question.id}`;
      node.checked = chosen === value;
      node.disabled = off;
      node.dataset.keep = `opcao-${question.id}-${String(value)}`;
      node.addEventListener("change", () => {
        this.options.set(question.id, value);
        this.refresh();
        if (value === 0) {
          field.focus();
        }
      });
      return el(
        "label",
        { className: `project-option${chosen === value ? " on" : ""}` },
        node,
        letter !== "" && el("b", {}, letter),
        el("span", {}, label),
        best && el("em", {}, "recomendada"),
      );
    };
    const send = (answer: Answer | undefined): void => {
      if (answer === undefined) {
        field.focus();
        return;
      }
      this.once(question.id, () => { this.actions.answer(answer); });
    };
    const card = el(
      "section",
      { className: `project-card project-question${first ? " first" : ""}` },
      el("h3", {}, question.question),
      el("p", { className: "retro-project-note" }, `${name(question.who)} pergunta${question.why === "" ? "" : `: ${question.why}`}`),
      ...question.options.map((option, i) => radio(i + 1, letterOf(i + 1), option, i + 1 === question.recommended)),
      radio(0, "", "Outra resposta, com as minhas palavras", false),
      field,
      el(
        "div",
        { className: "project-answers" },
        plainButton(pending ? "Enviado…" : chosen === 0 ? "Responder" : `Responder: ${letterOf(chosen)}`, "primary", () => {
          send(answerOf(question, chosen === 0 ? undefined : chosen, field.value));
        }, !off, `responder-${question.id}`),
        plainButton("Decidam vocês", "", () => { send({ target: question.id, how: "delegada" }); }, !off, `decidam-${question.id}`),
        plainButton("Pular", "", () => { send({ target: question.id, how: "pulada" }); }, !off, `pular-${question.id}`),
      ),
    );
    card.dataset.question = question.id;
    return card;
  }

  // ---------------------------------------------------------------- os limites

  private limitsNow(): Limits {
    return { budget_usd: Number(this.budget.value), off_hours: this.offHours.checked };
  }

  private limits(project: ProjectView): HTMLElement[] {
    const may = this.may();
    const { spec, forecast } = project;
    if (this.suggestedFor !== project.id) {
      this.suggestedFor = project.id;
      this.budget.value = String(forecast?.suggested ?? 25);
      this.offHours.checked = false;
    }
    this.budget.disabled = this.offHours.disabled = !may;
    const criteria = spec?.stories.reduce((sum, story) => sum + story.criteria.length, 0) ?? 0;
    const why = forecast === undefined
      ? "Aos 80% do teto você recebe um aviso; aos 100%, o projeto pausa."
      : `${String(criteria)} ${criteria === 1 ? "critério dá" : "critérios dão"} umas ${String(forecast.tickets)} tarefas, perto de ${usd(forecast.usd)} e ${minutesText(forecast.minutes)} de trabalho. Com folga, US$ ${String(forecast.suggested)}. Aos 80% avisa; aos 100%, o projeto pausa.`;
    const onlySpec = project.model === "especificar";
    const plan = plainButton(this.sent.has("planejar") ? "O gerente está indo ao quadro…" : "Planejar", "primary", () => {
      const limits = this.limitsNow();
      if (limitsProblem(limits) === undefined) {
        this.once("planejar", () => { this.actions.setLimits(project.id, limits); });
      }
    }, may, "planejar");
    plan.dataset.off = may && !this.sent.has("planejar") ? "0" : "1";
    return [
      el(
        "div",
        { className: "project-columns" },
        el(
          "div",
          { className: "project-side" },
          el("section", { className: "project-card" }, el("p", {}, this.closing(project))),
          spec === undefined ? el("p", {}, "Sem a especificação.") : this.specCard(spec, project.specBy),
        ),
        el(
          "div",
          { className: "project-main" },
          el("h3", {}, "Os limites"),
          onlySpec && el("p", { className: "retro-project-note" }, "Você pediu só a especificação: ela está pronta. Arquive o projeto para ficar com ela, ou ponha o teto e siga para o plano."),
          this.field("O teto, em dólares", this.budget),
          el("p", { className: "project-why" }, el("b", {}, "sugestão"), ` ${why}`),
          el("label", { className: "retro-project-check" }, this.offHours, el("span", {}, "Pode andar fora do expediente")),
          this.problem("project-limits-problem"),
        ),
      ),
      ...(may ? [this.buttons(this.archiveButton(project), plan)] : []),
    ];
  }

  /** "A reunião de abertura acabou. 3 perguntas, US$ 0,48 até agora." */
  private closing(project: ProjectView): string {
    const meeting = project.meetings.filter((m) => m.kind === "abertura").at(-1);
    const count = project.questions.length;
    const spent = project.spent === undefined ? "" : `, ${usd(project.spent)} até agora`;
    return `${meeting === undefined ? "A reunião de abertura acabou." : endingLine(meeting)} ${String(count)} ${count === 1 ? "pergunta" : "perguntas"}${spent}.`;
  }

  private specCard(spec: SpecView, by: string | undefined): HTMLElement {
    const list = (title: string, lines: readonly string[]): HTMLElement[] => (lines.length === 0 ? [] : [el("h4", {}, title), el("ul", {}, ...lines.map((line) => el("li", {}, line)))]);
    const state = this.context?.state;
    return el(
      "section",
      { className: "project-card project-spec" },
      el("h3", {}, "A especificação"),
      by !== undefined && state !== undefined && el("p", { className: "retro-project-note" }, `escrita por ${personName(state, by)}, com as suas respostas`),
      el("p", {}, spec.objective),
      ...spec.stories.map((story) =>
        el("details", {}, el("summary", {}, el("b", {}, storyName(story.id)), ` ${story.title}`), el("ul", {}, ...story.criteria.map((line) => el("li", {}, line)))),
      ),
      ...list("Fica de fora", spec.outside),
      ...list("Em aberto", spec.open),
    );
  }

  // ---------------------------------------------------------------- o plano para aprovar

  private planning(project: ProjectView): HTMLElement[] {
    const costs = this.context?.guest !== true;
    const may = this.may();
    if (project.items.length === 0) {
      const parts: HTMLElement[] = [this.waitingPlan(project)];
      if (project.spec !== undefined) {
        parts.push(this.specCard(project.spec, project.specBy));
      }
      const close = plainButton("Fechar", "primary", () => { this.element.close(); }, true, "fechar");
      return [...parts, this.buttons(...(may ? [this.archiveButton(project)] : []), close)];
    }
    return [
      el(
        "div",
        { className: "project-columns plan" },
        this.planList(project.items),
        el(
          "div",
          { className: "project-side" },
          el(
            "section",
            { className: "project-card project-numbers" },
            el("div", {}, el("small", {}, "tarefas"), el("b", {}, String(project.items.length))),
            costs && project.forecast !== undefined && el("div", {}, el("small", {}, "previsto"), el("b", {}, `~${usd(expectedUsd(project.forecast, project.spent))}`)),
            costs && el("div", {}, el("small", {}, "teto"), el("b", {}, usd(project.budget))),
          ),
          project.summary !== undefined && el("section", { className: "project-card" }, el("p", {}, project.summary)),
          ...this.planNotes(project),
        ),
      ),
      ...(this.context?.owner === true ? [this.planButtons(project)] : []),
    ];
  }

  /** O passo que não pede nada a ninguém da tela: os desenhos que chegaram, quem falta, e que o plano
   * vem depois. Só com o "Arquivar" à vista, parecia que o projeto estava preso (o ensaio do M39). */
  private waitingPlan(project: ProjectView): HTMLElement {
    const designs = project.tickets.filter((t) => t.function === "desenhar");
    const ready = designs.filter((t) => t.design !== undefined).length;
    const state = this.context?.state;
    const missing = designs
      .filter((t) => t.design === undefined && t.state !== "arquivado")
      .map((t) => (t.assignee === undefined || state === undefined ? "um dev" : personName(state, t.assignee)));
    const number = project.planTicket === undefined ? "" : ` (o pedido ${String(project.planTicket)})`;
    return el(
      "section",
      { className: "project-card project-waiting" },
      designs.length > 0 && el("b", {}, `Desenhos: ${String(ready)} de ${String(designs.length)}`),
      missing.length > 0 && el("p", {}, `Falta${missing.length === 1 ? "" : "m"}: ${missing.join(", ")}.`),
      el("p", {}, missing.length > 0 ? `Cada dev desenha o que faria; depois, quem planeja escreve o plano${number}.` : `Quem planeja está com o plano${number}.`),
      el("p", { className: "retro-project-note" }, "Não falta nada seu agora: pode fechar esta janela. Quando o plano chegar, ele espera a sua aprovação aqui."),
    );
  }

  /** O que conferir antes de aprovar: as histórias sem tarefa e a alçada que o plano pede. */
  private planNotes(project: ProjectView): HTMLElement[] {
    const missing = uncovered(project);
    const notes: HTMLElement[] = [];
    if (project.spec !== undefined) {
      notes.push(
        missing.length === 0
          ? el("section", { className: "project-card good" }, el("b", {}, "Cada história tem uma tarefa"), el("p", {}, "Nada da especificação ficou de fora do plano."))
          : el("section", { className: "project-card warn" }, el("b", {}, `Sem tarefa: ${missing.map(storyName).join(", ")}`), el("p", {}, "O plano não atende tudo que a especificação diz. Devolva, ou aprove sabendo disso.")),
      );
    }
    const cleared = project.items.filter((item) => item.clearance.length > 0);
    if (cleared.length > 0) {
      notes.push(
        el(
          "section",
          { className: "project-card warn" },
          el("b", {}, cleared.length === 1 ? "Uma tarefa pede a sua alçada" : `${String(cleared.length)} tarefas pedem a sua alçada`),
          ...cleared.map((item) => el("p", {}, `Aprovar dá alçada para mexer em: ${item.clearance.join(", ")} (${item.title}).`)),
        ),
      );
    }
    return notes;
  }

  private planList(items: readonly PlanItemView[]): HTMLElement {
    const rows: HTMLElement[] = [];
    let phase = "";
    const numbers = new Map(items.map((item, i) => [item.key, i + 1]));
    for (const item of items) {
      if (item.phase !== "" && item.phase !== phase) {
        phase = item.phase;
        rows.push(el("li", { className: "project-phase" }, phase));
      }
      const waits = item.depends.map((key) => String(numbers.get(key) ?? key));
      rows.push(
        el(
          "li",
          { className: "project-task" },
          el("span", { className: "project-task-no" }, String(numbers.get(item.key) ?? "")),
          el(
            "details",
            {},
            el("summary", {}, item.title),
            item.description !== "" && el("p", {}, item.description),
            el("p", { className: "retro-project-note" }, `Pronta quando: ${item.acceptance}`),
          ),
          functionTag(item.function),
          el("span", { className: `task-size ${item.size}` }, item.size),
          el("span", { className: "project-task-refs" }, [item.stories.map(storyName).join(" "), waits.length === 0 ? "" : `depois da ${waits.join(", ")}`].filter((part) => part !== "").join(" · ")),
        ),
      );
    }
    const list = el("ol", { className: "project-plan" }, ...rows);
    list.setAttribute("aria-label", "As tarefas do plano");
    list.dataset.scroll = "plano";
    return list;
  }

  private planButtons(project: ProjectView): HTMLElement {
    const ticket = project.tickets.find((t) => t.number === project.planTicket && t.state === "entregue");
    const approving = this.sent.has("aprovar");
    const may = this.may();
    const can = may || this.context?.canAssume === true;
    const label = may || !can ? "Aprovar e pôr no mural" : "Assumir o gerente e aprovar";
    const approve = plainButton(approving ? "O gerente está indo ao quadro…" : label, "primary", () => {
      this.once("aprovar", () => { this.actions.approve(project.id); });
    }, can && !approving, "aprovar");
    if (!may) {
      return el(
        "div",
        { className: "project-decide" },
        !can && !approving && el("p", { className: "retro-project-note" }, "O gerente está com outra pessoa, ou a tela está sem conexão: por isso o botão está desligado."),
        this.buttons(approve),
      );
    }
    return el(
      "div",
      { className: "project-decide" },
      ticket !== undefined &&
        el(
          "details",
          { className: "retro-project-req" },
          el("summary", {}, "Pedir um ajuste no plano"),
          this.planText,
          this.buttons(
            plainButton("Devolver o plano", "", () => {
              const comment = this.planText.value.trim();
              if (comment !== "") {
                this.planText.value = "";
                this.once(`devolver-${ticket.id}`, () => { this.actions.returnPlan(ticket.id, comment); });
              }
            }, true, "devolver-plano"),
          ),
        ),
      this.buttons(this.archiveButton(project), approve),
    );
  }

  // ---------------------------------------------------------------- o projeto andando

  private running(project: ProjectView, state: ObserverState): HTMLElement[] {
    const tabs: readonly (readonly [Tab, string])[] = [
      ["geral", "Visão geral"],
      ...(project.state === "planejando" ? [["plano", "O plano novo"] as const] : []),
      ["reunioes", "Reuniões"],
      ...(project.spec === undefined ? [] : [["especificacao", "Especificação"] as const]),
    ];
    const active = tabs.some(([id]) => id === this.tab) ? this.tab : "geral";
    const bar = el(
      "div",
      { className: "project-tabs" },
      ...tabs.map(([id, label]) => {
        const node = el("button", { className: "project-tab" }, label);
        node.type = "button";
        node.dataset.keep = `aba-${id}`;
        node.setAttribute("role", "tab");
        node.setAttribute("aria-selected", id === active ? "true" : "false");
        node.addEventListener("click", () => {
          this.tab = id;
          this.refresh();
        });
        return node;
      }),
      el("span", { className: `retro-project-state ${project.state}` }, project.stateLabel),
    );
    bar.setAttribute("role", "tablist");
    bar.setAttribute("aria-label", "O projeto");
    const content =
      active === "reunioes"
        ? this.minutes(project, state)
        : active === "especificacao" && project.spec !== undefined
          ? [this.specCard(project.spec, project.specBy)]
          : active === "plano"
            ? this.planning(project)
            : this.overview(project, state);
    return [bar, ...content];
  }

  private overview(project: ProjectView, state: ObserverState): HTMLElement[] {
    const costs = this.context?.guest !== true;
    const progress = progressOf(project);
    const tested = project.homologation;
    const card = (name: string, big: string, ...rest: (HTMLElement | string | undefined)[]): HTMLElement =>
      el("section", { className: "project-card project-stat" }, el("small", {}, name), el("b", {}, big), ...rest);
    const cards = el(
      "div",
      { className: "project-stats" },
      card("Tarefas feitas", `${String(progress.done)} de ${String(progress.total)}`, segmentsBar(progress.segments, progressLine(progress)), el("p", {}, progressLine(progress))),
      costs && card("Gasto", project.spent === undefined ? "sem sinal" : usd(project.spent), spendBar(project.spent ?? 0, project.budget), el("p", {}, `${budgetText(project)} · ${project.offHours ? "anda fora do expediente" : "só no expediente"}`)),
      card("Homologação", tested === undefined ? "ainda não" : tested.result === "passou" ? "passou" : tested.result === "falhou" ? "falhou" : "espera", el("p", {}, tested === undefined ? "nada no ramo ainda" : `a ponta ${tested.head} do ramo ${project.branch}`), tested?.result === "passou" ? el("p", {}, `Para ver: ${HOMOLOGATION_URL}, no Mac do escritório.`) : undefined),
    );
    const now = castOf(state).map((dev) => workerOf(state, dev, project.tickets, project)).filter((w) => w.now !== undefined);
    const working = el(
      "section",
      { className: "project-card" },
      el("h3", {}, "Agora"),
      ...(now.length === 0
        ? [el("p", { className: "retro-project-note" }, "Ninguém está numa tarefa do projeto neste momento.")]
        : now.flatMap((worker) => (worker.now === undefined ? [] : [this.taskLine(worker.now, worker.id, worker.mark === undefined ? undefined : markNode(worker.mark), state)]))),
    );
    return [
      cards,
      el("div", { className: "project-columns" }, el("div", { className: "project-main" }, this.deliveries(project, state)), el("div", { className: "project-side" }, this.needs(project), working)),
      ...this.foot(project),
    ];
  }

  private taskLine(ticket: TicketView, dev: string | undefined, mark: HTMLElement | undefined, state: ObserverState): HTMLElement {
    const node = el(
      "button",
      { className: "project-line" },
      dev !== undefined && faceOf(this.faces, dev, personName(state, dev)),
      el("span", {}, `#${String(ticket.number)} ${ticket.title}`),
      mark,
    );
    node.type = "button";
    node.dataset.keep = `tarefa-${ticket.id}`;
    node.addEventListener("click", () => { this.actions.task(ticket.id); });
    return node;
  }

  /** O que espera o proprietário: o plano, as entregas travadas, o PR final e a homologação. */
  private needs(project: ProjectView): HTMLElement {
    const lines: HTMLElement[] = [];
    if (project.state === "planejando") {
      lines.push(el("p", {}, project.items.length === 0 ? `A rodada ${String(project.round)} de ajustes espera o plano novo.` : "O plano novo espera a sua aprovação, na aba dele."));
    }
    if (project.state === "pausado") {
      lines.push(el("p", {}, "O projeto parou no teto de gasto. Para seguir, suba o teto dele na tela do operador, ou pelo /teto no telefone."));
    }
    for (const ticket of project.tickets.filter((t) => t.gates?.escalated === true || t.state === "travado")) {
      lines.push(el("p", {}, `A #${String(ticket.number)} travou: ${ticket.route !== undefined && ticket.route.startsWith("reuniao") ? "a reunião de rota já falou, e o gerente decide" : "espera o gerente"}.`));
    }
    const tested = project.homologation;
    if (tested?.result === "falhou") {
      lines.push(el("details", { className: "retro-project-req" }, el("summary", {}, `A homologação da ponta ${tested.head} falhou`), el("p", {}, tested.report ?? "Sem o motivo.")));
    }
    if (project.pr !== undefined && project.state === "homologado") {
      const line = `PR #${String(project.pr.number)}`;
      const where: HTMLElement = PR_URL.test(project.pr.url) ? el("a", {}, line) : el("span", {}, line);
      if (where instanceof HTMLAnchorElement) {
        where.href = project.pr.url;
        where.target = "_blank";
        where.rel = "noopener noreferrer";
      }
      lines.push(el("p", {}, "O projeto está pronto: para promover, mescle o ", where, " no GitHub."));
    }
    return el(
      "section",
      { className: `project-card${lines.length === 0 ? "" : " needs"}` },
      el("h3", {}, "Precisa de você"),
      ...(lines.length === 0 ? [el("p", { className: "retro-project-note" }, "Nada agora.")] : lines),
    );
  }

  /** As últimas entregas, cada uma com as quatro travas, o ramo e a homologação. */
  private deliveries(project: ProjectView, state: ObserverState): HTMLElement {
    const delivered = project.tickets.filter((t) => t.state === "entregue" || t.state === "aceito").slice(-8).reverse();
    const heads = ["o CI", "a constituição", "o revisor", "o aceite", "no ramo", "a homologação"];
    const table = el(
      "table",
      { className: "project-table" },
      el("thead", {}, el("tr", {}, el("th", {}, "a entrega"), ...heads.map((head) => el("th", {}, head)))),
      el(
        "tbody",
        {},
        ...delivered.map((ticket) =>
          el(
            "tr",
            {},
            el("td", {}, this.taskLine(ticket, ticket.owner, undefined, state)),
            ...stopsOf(ticket, project).map((stop) => el("td", {}, stopSign(stop.name, stop.state, stop.line))),
          ),
        ),
      ),
    );
    return el(
      "section",
      { className: "project-card" },
      el("h3", {}, "As últimas entregas e as quatro travas"),
      delivered.length === 0 ? el("p", { className: "retro-project-note" }, "Nenhuma entrega ainda. Passou nas quatro, ela entra no ramo do projeto sem pedir o seu clique.") : table,
    );
  }

  /** Os desenhos antes do plano (o M38): o que cada dev faria, ou por que não veio. */
  private designs(project: ProjectView, state: ObserverState): HTMLElement[] {
    const designs = project.tickets.filter((t) => t.function === "desenhar");
    if (designs.length === 0) {
      return [];
    }
    return [
      el(
        "details",
        { className: "project-card project-minutes" },
        el("summary", {}, el("b", {}, "Os desenhos"), ` · ${String(designs.length)} antes do plano`),
        ...designs.map((t) => {
          const who = t.assignee === undefined ? "Um dev" : personName(state, t.assignee);
          const line = t.design ?? (t.state === "arquivado" ? "Não chegou a tempo: o plano seguiu sem ele." : "Ainda desenhando.");
          return el("blockquote", { className: "project-speech project-design" }, el("b", {}, who), el("p", { className: "project-design-text" }, line));
        }),
      ),
    ];
  }

  /** As atas: cada reunião com a pauta, quem falou, o que disse e como acabou. */
  private minutes(project: ProjectView, state: ObserverState): HTMLElement[] {
    const meetings = [...project.meetings].reverse();
    if (meetings.length === 0) {
      return [...this.designs(project, state), el("p", {}, "Nenhuma reunião guardada.")];
    }
    return [...this.designs(project, state), ...meetings.map((meeting, i) => {
      const line = meeting.state === "encerrada" ? endingLine(meeting) : meeting.state === "andamento" ? "Está acontecendo agora." : "Foi chamada e espera quem está livre.";
      const node = el(
        "details",
        { className: "project-card project-minutes" },
        el("summary", {}, el("b", {}, meetingName(meeting.kind)), ` · ${dayText(state, meeting.tick)}, ${clockText(state, meeting.tick).slice(0, 5)}`),
        el("p", { className: "retro-project-note" }, meeting.agenda),
        ...this.speeches(meeting, state),
        el("p", {}, line),
      );
      node.open = i === 0;
      return node;
    })];
  }

  private foot(project: ProjectView): HTMLElement[] {
    const parts: HTMLElement[] = [el("details", { className: "retro-project-req" }, el("summary", {}, "O que você pediu"), el("p", {}, project.requirement))];
    if (project.adjust !== undefined) {
      parts.push(el("details", { className: "retro-project-req" }, el("summary", {}, `Os ajustes da rodada ${String(project.round)}`), el("p", {}, project.adjust)));
    }
    if (!this.may()) {
      return parts;
    }
    if (project.state === "em_andamento" || project.state === "homologado") {
      parts.push(
        el(
          "details",
          { className: "retro-project-req" },
          el("summary", {}, "Pedir ajustes"),
          el("p", { className: "retro-project-note" }, "Abre mais uma rodada: um plano novo, que você aprova, no mesmo ramo e no mesmo teto."),
          this.adjustText,
          this.buttons(
            plainButton("Pedir ajustes", "", () => {
              const request = this.adjustText.value.trim();
              if (request !== "") {
                this.adjustText.value = "";
                this.actions.adjust(project.id, request);
                this.element.close();
              }
            }, true, "ajustar"),
          ),
        ),
      );
    }
    return [...parts, this.buttons(this.archiveButton(project))];
  }

  // ---------------------------------------------------------------- as peças

  private archiveButton(project: ProjectView): HTMLElement {
    return plainButton("Arquivar o projeto", "", () => {
      if (confirm(`Arquivar o projeto ${project.title}? Os pedidos dele que não foram aceitos saem do quadro.`)) {
        this.actions.archive(project.id, "");
        this.element.close();
      }
    }, true, "arquivar");
  }

  private buttons(...nodes: HTMLElement[]): HTMLElement {
    return el("div", { className: "retro-about-buttons" }, ...nodes);
  }

  private field(label: string, input: HTMLElement): HTMLElement {
    return el("label", { className: "retro-project-field" }, el("span", {}, label), input);
  }
}
