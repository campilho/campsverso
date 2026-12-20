/** O projeto na tela retrô: o que a janela e o mural mostram dele, montado do estado do mundo (o M35,
 * ADR-0106; o M37, ADR-0108). A janela está em `projectdialog.ts`; aqui, só funções puras. */
import type { ObserverState } from "@campsverso/contracts";

import { usd } from "../costs.ts";
import { ticketsOf, type TicketView } from "../panels/office.ts";
import { forecastOf, meetingsOf, questionsOf, specOf, type ForecastView, type MeetingView, type QuestionView, type SpecView } from "./opening.ts";

export const REQUIREMENT_MAX = 6000;
export const SLUG_MAX = 40;
export const ADJUST_MAX = 900;
export const BUDGET_MAX = 1000;
const SLUG = /^[a-z0-9]+(-[a-z0-9]+)*$/;
/** Os estados em que o projeto está na tela, da abertura ao homologado: um por vez
 * (`project.active_max`). O pausado pelo teto continua: o gerente precisa dele para o retomar. */
const WORKING = new Set(["abertura", "perguntas", "especificando", "limites", "planejando", "em_andamento", "homologado", "pausado"]);

const STATE_LABELS: Readonly<Record<string, string>> = {
  abertura: "Em reunião",
  perguntas: "Espera você",
  especificando: "Especificando",
  limites: "Espera o teto",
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
  /** A fase e as histórias da especificação que a tarefa atende (o M37). */
  readonly phase: string;
  readonly stories: readonly string[];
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
  /** A abertura (o M37, ADR-0108): o modelo, o que ele pergunta, as reuniões e as perguntas. */
  readonly model: string | undefined;
  readonly asks: readonly string[];
  readonly meetings: readonly MeetingView[];
  readonly questions: readonly QuestionView[];
  readonly spec: SpecView | undefined;
  readonly specBy: string | undefined;
  /** A especificação não saiu a tempo: o proprietário tenta de novo ou arquiva. */
  readonly specStopped: boolean;
  readonly forecast: ForecastView | undefined;
}

/** O pedido de um projeto, como a tela o manda (`request_project`): o teto só vem nos limites. */
export interface NewProject {
  readonly slug: string;
  readonly title: string;
  readonly request: string;
  readonly model: string;
  readonly people: readonly string[];
}

export interface Limits {
  readonly budget_usd: number;
  readonly off_hours: boolean;
}

/** O nome do ramo tirado do título: "A tela da ficha" vira "a-tela-da-ficha". */
export function slugOf(title: string): string {
  return title
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .slice(0, SLUG_MAX)
    .replace(/^-+|-+$/g, "");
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
      phase: text(i.fase),
      stories: wordsOf(i.historias),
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
    model: text(a.modelo) || undefined,
    asks: wordsOf(a.itens),
    meetings: meetingsOf(state, id),
    questions: questionsOf(state, id),
    spec: specOf(a.especificacao),
    specBy: text(a.espec_por) || undefined,
    specStopped: text(a.espec_parada) !== "",
    forecast: forecastOf(a.previsao),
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

/** O que falta no pedido, como o kernel recusaria; vazio, pode mandar. */
export function projectProblem(draft: NewProject): string | undefined {
  if (draft.title.trim() === "") {
    return "Falta o título.";
  }
  if (!SLUG.test(draft.slug) || draft.slug.length > SLUG_MAX) {
    return "O nome vai no ramo: minúsculas, números e hífen, até 40 letras.";
  }
  if (draft.request.trim() === "") {
    return "Falta dizer o que você espera.";
  }
  if (draft.request.length > REQUIREMENT_MAX) {
    return `O pedido passa de ${String(REQUIREMENT_MAX)} letras.`;
  }
  if (draft.people.length === 0) {
    return "Escolha ao menos um dev para a reunião.";
  }
  return undefined;
}

/** O que falta nos limites. */
export function limitsProblem(limits: Limits): string | undefined {
  return limits.budget_usd > 0 && limits.budget_usd <= BUDGET_MAX ? undefined : `O teto é em dólares, de 1 a ${String(BUDGET_MAX)}.`;
}

/** As histórias da especificação que nenhuma tarefa do plano atende. */
export function uncovered(project: Pick<ProjectView, "spec" | "items">): string[] {
  const served = new Set(project.items.flatMap((item) => item.stories));
  return (project.spec?.stories ?? []).filter((story) => !served.has(story.id)).map((story) => story.id);
}
