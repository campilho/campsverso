/** O projeto na tela retrô (o M35, ADR-0106): a janela "Projeto", aberta pelo botão ao lado do
 * "Escrever pedido". Sem projeto andando, o proprietário o abre ali (o nome, o título, o requisito,
 * o teto e se anda fora do expediente). Com o projeto, a janela mostra o estado, o requisito, o plano
 * que espera a aprovação, com o "Aprovar o plano", e os pedidos do projeto; o "Pedir ajustes", que
 * abre mais uma rodada depois de o proprietário testar; e o "Arquivar".
 *
 * Nada aqui decide coisa do mundo: cada botão vira uma proposta do gerente, e o kernel decide. O
 * gateway recusa o projeto ao jogador e ao convidado; a tela só esconde os botões deles. */
import type { ObserverState } from "@campsverso/contracts";

import { usd } from "../costs.ts";
import { el } from "../dom.ts";
import { PR_URL, ticketsOf, type TicketView } from "../panels/office.ts";
import { retroWindow } from "./about.ts";
import { stateLabel } from "./tickets.ts";

export const REQUIREMENT_MAX = 6000;
export const SLUG_MAX = 40;
export const ADJUST_MAX = 900;
export const BUDGET_MAX = 1000;
/** A tela do ramo do projeto, de pé no supervisor (`homologation_docker.py`). */
const HOMOLOGATION_URL = "http://127.0.0.1:8767";
const SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/;
/** Os estados em que o projeto anda: um por vez no M35 (`project.active_max`). */
/** O pausado pelo teto continua na janela: o gerente precisa dele para o retomar. */
const WORKING = new Set(["planejando", "em_andamento", "homologado", "pausado"]);

const STATE_LABELS: Readonly<Record<string, string>> = {
  planejando: "Planejando",
  em_andamento: "Em andamento",
  homologado: "Homologado",
  promovido: "Promovido",
  pausado: "Pausado",
  arquivado: "Arquivado",
};

const FUNCTION_LABELS: Readonly<Record<string, string>> = {
  planejar: "planejar",
  programar: "programar",
  testar: "testar",
  tela: "tela",
};

export interface PlanItemView {
  readonly order: number;
  readonly key: string;
  readonly title: string;
  readonly description: string;
  readonly acceptance: string;
  readonly size: string;
  readonly function: string;
  readonly depends: readonly string[];
  /** Os caminhos "só com alçada" da constituição: aprovar o plano dá a permissão. */
  readonly clearance: readonly string[];
}

export interface HomologationView {
  readonly result: "passou" | "falhou" | "espera";
  /** O começo do commit julgado, ou do que espera. */
  readonly head: string;
  readonly report: string | undefined;
}

export interface ProjectView {
  readonly id: string;
  readonly title: string;
  readonly state: string;
  readonly stateLabel: string;
  readonly requirement: string;
  /** O teto: o de agora, pela guarda, ou o da abertura. */
  readonly budget: number;
  /** O gasto até agora, pela guarda; sem o sinal dela, nada. */
  readonly spent: number | undefined;
  readonly offHours: boolean;
  readonly branch: string;
  readonly planTicket: number | undefined;
  /** A rodada: 1 na abertura, e mais uma a cada pedido de ajustes. */
  readonly round: number;
  /** O que o proprietário pediu na última rodada de ajustes. */
  readonly adjust: string | undefined;
  readonly summary: string | undefined;
  /** O PR final, do ramo do projeto para o `main`, que só o proprietário mescla. */
  readonly pr: { readonly number: number; readonly url: string } | undefined;
  /** A homologação da ponta do ramo (a parte 6): passou, falhou (com o motivo) ou ainda não rodou. */
  readonly homologation: HomologationView | undefined;
  readonly items: readonly PlanItemView[];
  readonly tickets: readonly TicketView[];
}

export interface NewProject {
  readonly slug: string;
  readonly title: string;
  readonly requirement: string;
  readonly budget_usd: number;
  readonly off_hours: boolean;
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

/** As palavras de um atributo que guarda uma lista curta (as dependências, os caminhos). */
export function wordsOf(value: unknown): string[] {
  return typeof value === "string" && value.trim() !== "" ? value.trim().split(/\s+/) : [];
}

/** A homologação da ponta de agora; sem nada no ramo, nenhuma. */
function homologationOf(a: Readonly<Record<string, unknown>>): HomologationView | undefined {
  const head = text(a.topo);
  if (head === "") {
    return undefined;
  }
  const short = head.slice(0, 7);
  if (a.homologado_topo === head) {
    return { result: "passou", head: short, report: undefined };
  }
  if (a.falhou_topo === head) {
    return { result: "falhou", head: short, report: text(a.falhou_texto) || undefined };
  }
  return { result: "espera", head: short, report: undefined };
}

/** O projeto que a janela mostra: o que anda; sem ele, nenhum (o arquivado e o promovido saem). */
export function projectOf(state: ObserverState): ProjectView | undefined {
  const projects = Object.entries(state.entities)
    .filter(([, e]) => e?.kind === "project" && WORKING.has(text(e.attributes.estado)))
    .sort(([a], [b]) => a.localeCompare(b));
  const found = projects[0];
  if (found === undefined) {
    return undefined;
  }
  const [id, entity] = found;
  const a = entity?.attributes ?? {};
  const items: PlanItemView[] = [];
  for (const [, item] of Object.entries(state.entities)) {
    if (item?.kind !== "plan_item" || item.attributes.projeto !== id) {
      continue;
    }
    const i = item.attributes;
    items.push({
      order: Number(i.ordem ?? 0),
      key: text(i.chave),
      title: text(i.titulo),
      description: text(i.descricao),
      acceptance: text(i.aceite),
      size: text(i.tamanho),
      function: text(i.funcao),
      depends: wordsOf(i.depende),
      clearance: wordsOf(i.alcada),
    });
  }
  const state_ = text(a.estado);
  const money = state.costs?.guard?.projects?.[id];
  return {
    id,
    title: text(a.titulo),
    state: state_,
    stateLabel: STATE_LABELS[state_] ?? state_,
    requirement: text(a.requisito),
    budget: money?.limit_usd ?? Number(a.teto ?? 0),
    spent: money?.spent_usd,
    offHours: a.fora_do_expediente === true,
    branch: text(a.ramo),
    planTicket: typeof a.pedido_plano === "number" ? a.pedido_plano : undefined,
    round: typeof a.rodada === "number" ? a.rodada : 1,
    adjust: text(a.ajuste) === "" ? undefined : text(a.ajuste),
    summary: typeof a.plano_resumo === "string" && a.plano_resumo !== "" ? a.plano_resumo : undefined,
    pr: typeof a.pr === "number" && a.pr_estado === "aberto" ? { number: a.pr, url: text(a.pr_url) } : undefined,
    homologation: homologationOf(a),
    items: items.sort((x, y) => x.order - y.order),
    tickets: ticketsOf(state).filter((t) => t.project === id),
  };
}

/** "Teto US$ 25" ou, com o sinal da guarda, "Gasto US$ 3,20 de US$ 25,00". */
export function budgetText(project: Pick<ProjectView, "budget" | "spent">): string {
  return project.spent === undefined ? `Teto US$ ${project.budget.toLocaleString("pt-BR")}` : `Gasto ${usd(project.spent)} de ${usd(project.budget)}`;
}

/** "programar · espera rota" ou "espera o 2 e o 3": a linha de baixo de um item ou de um pedido. */
export function queueLine(fn: string, depends: readonly string[]): string {
  const parts = [FUNCTION_LABELS[fn] ?? fn];
  if (depends.length > 0) {
    parts.push(`espera ${depends.join(", ")}`);
  }
  return parts.join(" · ");
}

/** O que falta no formulário de abrir, como o kernel recusaria; vazio, pode mandar. */
export function projectProblem(draft: NewProject): string | undefined {
  if (!SLUG.test(draft.slug) || draft.slug.length > SLUG_MAX) {
    return "O nome vai no ramo: minúsculas, números e hífen, até 40 letras.";
  }
  if (draft.title.trim() === "") {
    return "Falta o título.";
  }
  if (draft.requirement.trim() === "") {
    return "Falta o requisito.";
  }
  if (draft.requirement.length > REQUIREMENT_MAX) {
    return `O requisito passa de ${String(REQUIREMENT_MAX)} letras.`;
  }
  if (!(draft.budget_usd > 0 && draft.budget_usd <= BUDGET_MAX)) {
    return `O teto é em dólares, de 1 a ${String(BUDGET_MAX)}.`;
  }
  return undefined;
}

export interface ProjectActions {
  open(project: NewProject): void;
  approve(projectId: string): void;
  adjust(projectId: string, request: string): void;
  archive(projectId: string, comment: string): void;
}

export interface ProjectContext {
  readonly state: ObserverState;
  /** O gerente está com quem joga, e a conexão está aberta. */
  readonly manager: boolean;
  /** A pessoa pode mexer no projeto: o proprietário e o operador. */
  readonly owner: boolean;
}

export class ProjectDialog {
  readonly element: HTMLDialogElement;
  private returnTo: HTMLElement | null = null;
  private readonly actions: ProjectActions;
  private shown = "";
  private draft: NewProject = { slug: "", title: "", requirement: "", budget_usd: 25, off_hours: false };
  /** O pedido de ajustes em rascunho: a janela se refaz a cada mudança do projeto. */
  private adjustDraft = "";

  constructor(parent: HTMLElement, actions: ProjectActions) {
    this.actions = actions;
    this.element = el("dialog", { className: "retro-dialog retro-project-dialog" });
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

  open(context: ProjectContext): void {
    this.returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    this.shown = "";
    this.update(context);
    this.element.showModal();
    this.element.querySelector<HTMLElement>(".retro-close")?.focus();
  }

  /** Refaz a janela quando o projeto muda, sem engolir o que se digita no formulário. */
  update(context: ProjectContext): void {
    const project = projectOf(context.state);
    const key = JSON.stringify([project, context.manager, context.owner]);
    if (key === this.shown) {
      return;
    }
    this.shown = key;
    const body = project === undefined ? this.opening(context) : this.showing(project, context);
    const window = retroWindow("Projeto", () => { this.element.close(); }, ...body);
    window.classList.add("retro-project");
    this.element.replaceChildren(window);
    this.element.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
  }

  private opening(context: ProjectContext): HTMLElement[] {
    if (!(context.owner && context.manager)) {
      const why = context.owner ? "Assuma o gerente para abrir um projeto." : "Só o proprietário abre um projeto.";
      return [el("p", {}, "Nenhum projeto em andamento."), el("p", { className: "retro-project-note" }, why)];
    }
    const field = (label: string, input: HTMLElement): HTMLElement => el("label", { className: "retro-project-field" }, el("span", {}, label), input);
    const slug = el("input", { className: "retro-input" });
    slug.value = this.draft.slug;
    slug.maxLength = SLUG_MAX;
    slug.placeholder = "ficha-na-tela";
    const title = el("input", { className: "retro-input" });
    title.value = this.draft.title;
    title.maxLength = 80;
    const requirement = el("textarea", { className: "retro-input retro-project-requirement" });
    requirement.value = this.draft.requirement;
    requirement.maxLength = REQUIREMENT_MAX;
    requirement.placeholder = "O que se quer, o que fica de fora e como se confere.";
    const budget = el("input", { className: "retro-input" });
    budget.type = "number";
    budget.min = "1";
    budget.max = String(BUDGET_MAX);
    budget.value = String(this.draft.budget_usd);
    const offHours = el("input", {});
    offHours.type = "checkbox";
    offHours.checked = this.draft.off_hours;
    const problem = el("p", { className: "retro-project-problem" });
    problem.setAttribute("role", "status");
    const send = el("button", { className: "retro-button primary" }, "Abrir o projeto");
    send.type = "button";
    const read = (): NewProject => ({
      slug: slug.value.trim(),
      title: title.value.trim(),
      requirement: requirement.value,
      budget_usd: Number(budget.value),
      off_hours: offHours.checked,
    });
    const check = (): void => {
      this.draft = read();
      problem.textContent = projectProblem(this.draft) ?? "";
    };
    for (const input of [slug, title, requirement, budget, offHours]) {
      input.addEventListener("input", check);
    }
    send.addEventListener("click", () => {
      check();
      if (projectProblem(this.draft) === undefined) {
        this.actions.open(this.draft);
        this.element.close();
      }
    });
    return [
      el("p", {}, "O escritório toca o requisito do plano ao ramo homologado; você aprova o plano e promove no fim."),
      field("Nome (vai no ramo projeto/…)", slug),
      field("Título", title),
      field("Requisito", requirement),
      field("Teto (US$)", budget),
      el("label", { className: "retro-project-check" }, offHours, el("span", {}, "Pode andar fora do expediente")),
      problem,
      el("div", { className: "retro-about-buttons" }, send),
    ];
  }

  private showing(project: ProjectView, context: ProjectContext): HTMLElement[] {
    const may = context.owner && context.manager;
    const head = el(
      "div",
      { className: "retro-project-head" },
      el("div", { className: "retro-project-title" }, project.title),
      el("span", { className: `retro-project-state ${project.state}` }, project.stateLabel),
    );
    const facts = el(
      "p",
      { className: "retro-project-note" },
      `${budgetText(project)} · ${project.offHours ? "anda fora do expediente" : "só no expediente"} · ramo ${project.branch}`,
    );
    const requirement = el("details", { className: "retro-project-req" }, el("summary", {}, "O requisito"), el("p", {}, project.requirement));
    const parts: HTMLElement[] = [head, facts, requirement];
    if (project.state === "pausado") {
      parts.push(el("p", { className: "retro-project-note" }, "O projeto parou no teto de gasto. Para seguir, suba o teto dele na tela do operador e solte o pedido estacionado."));
    }
    const tested = project.homologation;
    if (tested?.result === "passou") {
      parts.push(el("p", { className: "retro-project-note" }, `Homologação: a ponta ${tested.head} passou. A tela dela abre em ${HOMOLOGATION_URL}, só no Mac do escritório.`));
    } else if (tested?.result === "falhou") {
      parts.push(el("details", { className: "retro-project-req" }, el("summary", {}, `Homologação: a ponta ${tested.head} falhou`), el("p", {}, tested.report ?? "Sem o motivo.")));
    } else if (tested !== undefined && project.state !== "pausado") {
      parts.push(el("p", { className: "retro-project-note" }, `Homologação: a ponta ${tested.head} espera os testes.`));
    }
    if (project.adjust !== undefined) {
      parts.push(el("details", { className: "retro-project-req" }, el("summary", {}, `Os ajustes da rodada ${String(project.round)}`), el("p", {}, project.adjust)));
    }
    if (project.pr !== undefined && project.state === "homologado") {
      const line = `PR #${String(project.pr.number)}`;
      const where = PR_URL.test(project.pr.url) ? el("a", {}, line) : el("span", {}, line);
      if (where instanceof HTMLAnchorElement) {
        where.href = project.pr.url;
        where.target = "_blank";
        where.rel = "noopener noreferrer";
      }
      parts.push(el("p", { className: "retro-project-note" }, "O projeto está pronto: para promover, mescle o ", where, " no GitHub."));
    }
    if (project.state === "planejando") {
      parts.push(...this.plan(project, may));
    }
    if (project.state !== "planejando" || project.round > 1) {
      parts.push(this.ticketList(project.tickets));
    }
    if (may && (project.state === "em_andamento" || project.state === "homologado")) {
      parts.push(this.adjusting(project));
    }
    if (may) {
      const archive = el("button", { className: "retro-button" }, "Arquivar o projeto");
      archive.type = "button";
      archive.addEventListener("click", () => {
        if (confirm(`Arquivar o projeto ${project.title}? Os pedidos dele que não foram aceitos saem do quadro.`)) {
          this.actions.archive(project.id, "");
          this.element.close();
        }
      });
      parts.push(el("div", { className: "retro-about-buttons" }, archive));
    }
    return parts;
  }

  /** O proprietário testou e quer mudar algo: o texto vira o pedido do plano de mais uma rodada. */
  private adjusting(project: ProjectView): HTMLElement {
    const request = el("textarea", { className: "retro-input retro-project-adjust" });
    request.value = this.adjustDraft;
    request.maxLength = ADJUST_MAX;
    request.placeholder = "O que você testou, o que está errado e o que espera.";
    request.setAttribute("aria-label", "O que ajustar");
    const send = el("button", { className: "retro-button" }, "Pedir ajustes");
    send.type = "button";
    const check = (): void => {
      this.adjustDraft = request.value;
      send.disabled = request.value.trim() === "";
    };
    request.addEventListener("input", check);
    check();
    send.addEventListener("click", () => {
      this.actions.adjust(project.id, request.value.trim());
      this.adjustDraft = "";
      this.element.close();
    });
    return el(
      "details",
      { className: "retro-project-req" },
      el("summary", {}, "Pedir ajustes"),
      el("p", { className: "retro-project-note" }, "Abre mais uma rodada: um plano novo, que você aprova, no mesmo ramo e no mesmo teto."),
      request,
      el("div", { className: "retro-about-buttons" }, send),
    );
  }

  private plan(project: ProjectView, may: boolean): HTMLElement[] {
    if (project.items.length === 0) {
      const number = project.planTicket === undefined ? "" : ` (o pedido ${String(project.planTicket)})`;
      return [el("p", {}, `O plano${number} espera quem planeja.`)];
    }
    const list = el(
      "ol",
      { className: "retro-project-items" },
      ...project.items.map((item) =>
        el(
          "li",
          {},
          el("div", { className: "retro-project-item-title" }, `${item.title} `, el("span", { className: "retro-project-size" }, item.size)),
          el("div", { className: "retro-project-item-line" }, queueLine(item.function, item.depends)),
          el("div", { className: "retro-project-item-accept" }, item.acceptance),
          item.clearance.length > 0 && el("div", { className: "retro-project-item-line" }, `Aprovar dá alçada para mexer em: ${item.clearance.join(", ")}`),
        ),
      ),
    );
    const parts: HTMLElement[] = [el("h3", {}, `O plano: ${String(project.items.length)} pedidos`)];
    if (project.summary !== undefined) {
      parts.push(el("p", {}, project.summary));
    }
    parts.push(list);
    if (may) {
      const approve = el("button", { className: "retro-button primary" }, "Aprovar o plano");
      approve.type = "button";
      approve.addEventListener("click", () => {
        this.actions.approve(project.id);
        this.element.close();
      });
      parts.push(el("div", { className: "retro-about-buttons" }, approve));
    }
    return parts;
  }

  private ticketList(tickets: readonly TicketView[]): HTMLElement {
    return el(
      "ol",
      { className: "retro-project-items" },
      ...tickets.map((t) =>
        el(
          "li",
          {},
          el("div", { className: "retro-project-item-title" }, `${String(t.number)} · ${t.title} `, el("span", { className: "retro-project-size" }, stateLabel(t.state))),
          el("div", { className: "retro-project-item-line" }, queueLine(t.function ?? "", t.depends.map(String))),
        ),
      ),
    );
  }
}
