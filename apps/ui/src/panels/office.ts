/** O quadro dos pedidos e a conversa do gerente (ADR-0078).
 *
 * O humano entra no escritório como o gerente: escreve pedidos no quadro, fala com o dev, aceita ou
 * devolve o que foi entregue e sai pela porta. O quadro é desenhado dos pedidos que o mundo tem (as
 * entidades `ticket`); a tela não decide nada: cada botão vira uma proposta, e o kernel decide.
 *
 * O formulário e a caixa de fala são montados uma vez só: redesenhar o painel a cada mudança do
 * estado apagaria o que o gerente está escrevendo. Só o quadro se redesenha.
 */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import { button, el } from "../dom.ts";
import { articleOf, castName, choicesOf, theName } from "../locale.ts";
import { clockText, tickSeconds } from "../simclock.ts";
import { DeliveryDialog } from "./delivery.ts";

/** Um dev e a convocação dele fora do expediente (a parte 5 do M25), dos atributos do avatar. */
export interface SummonView {
  readonly id: string;
  readonly name: string;
  readonly present: boolean;
  readonly summoned: boolean;
  readonly arrives: number | undefined;
  readonly until: number | undefined;
}

const SUMMONED = "campsverso.office.staff.summoned.v1";
const DISMISSED = "campsverso.office.staff.dismissed.v1";

function title(id: string): string {
  return id === "" ? "o dev" : castName(id);
}

/** Os devs, com a convocação de cada um. A tela do jogador não traz quem está fora da sala: a
 * convocação de um dev ausente vem dos fatos dela na linha do tempo, e, sem nenhum dev conhecido,
 * fica um "dev" sem id, que o kernel resolve para o único dev do elenco. */
export function summonsOf(state: ObserverState, timeline: readonly EnvelopeV1[] = []): SummonView[] {
  const found = new Map<string, SummonView>();
  for (const event of timeline) {
    if (event.type !== SUMMONED && event.type !== DISMISSED) {
      continue;
    }
    const data = event.data as { avatar_id?: unknown; arrives_tick?: unknown; until_tick?: unknown };
    if (typeof data.avatar_id !== "string") {
      continue;
    }
    const summoned = event.type === SUMMONED;
    found.set(data.avatar_id, {
      id: data.avatar_id,
      name: state.entities[data.avatar_id]?.display_name ?? title(data.avatar_id),
      present: false,
      summoned,
      arrives: summoned && typeof data.arrives_tick === "number" ? data.arrives_tick : undefined,
      until: summoned && typeof data.until_tick === "number" ? data.until_tick : undefined,
    });
  }
  for (const [id, entity] of Object.entries(state.entities)) {
    if (entity?.kind !== "avatar" || entity.attributes.papel !== "dev") {
      continue;
    }
    const a = entity.attributes;
    const tick = (key: string): number | undefined => {
      const value = a[key];
      return typeof value === "number" ? value : undefined;
    };
    found.set(id, {
      id,
      name: entity.display_name ?? title(id),
      present: entity.position !== undefined, // fora do escritório, o avatar não tem posição
      summoned: typeof a.convocado_por === "string",
      arrives: tick("convocado_chega"),
      until: tick("convocado_ate"),
    });
  }
  // Os devs do elenco que a visão não traz (fora da sala): do locale do cenário (ADR-0093).
  for (const [id, name] of choicesOf("assignee")) {
    if (!found.has(id)) {
      found.set(id, { id, name, present: false, summoned: false, arrives: undefined, until: undefined });
    }
  }
  if (found.size === 0) {
    found.set("", { id: "", name: title(""), present: false, summoned: false, arrives: undefined, until: undefined });
  }
  return [...found.values()].sort((x, y) => (x.id < y.id ? -1 : x.id > y.id ? 1 : 0));
}

/** A linha de um dev na convocação: a caminho, até quando, no expediente ou fora. */
export function summonLine(state: ObserverState, dev: SummonView): string {
  const at = (tick: number | undefined): string => (tick === undefined ? "--:--" : clockText(state, tick).slice(0, 5));
  if (dev.summoned && !dev.present) {
    return `${dev.name} está a caminho: chega às ${at(dev.arrives)}`;
  }
  if (dev.summoned) {
    return `${dev.name} convocad${articleOf(dev.id)} até as ${at(dev.until)}`;
  }
  return dev.present ? `${dev.name} está no escritório` : `${dev.name} está fora`;
}

export interface TicketView {
  readonly id: string;
  readonly number: number;
  readonly title: string;
  readonly description: string;
  readonly acceptance: string;
  readonly size: string;
  readonly state: string;
  readonly owner: string | undefined;
  /** O tick em que o dono pegou o pedido (a tela 6); num pedido de antes, nada. */
  readonly since?: number | undefined;
  /** Quem escreveu o pedido (o gerente). */
  readonly author: string | undefined;
  readonly comment: string | undefined;
  /** A chave do patch que o dev entregou da oficina (ADR-0080); sem ela, o trabalho foi simulado. */
  readonly patch: string | undefined;
  /** O PR do pedido no GitHub (ADR-0083), quando a entrega virou um. */
  readonly pr: PullRequestView | undefined;
  /** Quem programa e o modelo, quando o gerente escolheu na prancheta (ADR-0089). */
  readonly harness: string | undefined;
  readonly model: string | undefined;
  /** O perfil das mãos (o M38, ADR-0110): o da prancheta, ou o da volta além da conta. */
  readonly profile: string | undefined;
  /** Para quem (ADR-0093, decisão 8): o dev a quem o pedido foi dado. */
  readonly assignee: string | undefined;
  /** O grupo de um "para todos": as fichas do mesmo pedido, uma por dev. */
  readonly group: string | undefined;
  /** O pedido travado (o M32, ADR-0103): por que estacionou e o motivo, que o gerente lê. */
  readonly parked: ParkedView | undefined;
  /** O gerente pediu a pausa, e a sessão aberta ainda não fechou. */
  readonly pausing: boolean;
  /** A nota de passagem da última sessão: o próximo passo, que a próxima sessão lê. */
  readonly next: string | undefined;
  /** O projeto do pedido, a função de quem pega e os pedidos que ele espera (o M35, ADR-0106). */
  readonly project: string | undefined;
  readonly function: string | undefined;
  readonly depends: readonly number[];
  /** Do plano (o M37, ADR-0108): a fase e as histórias da especificação que o pedido atende. */
  readonly phase?: string | undefined;
  readonly stories?: readonly string[];
  /** Quantas vezes a entrega já voltou sozinha, e a reunião de rota dela. */
  readonly returns?: number;
  readonly route?: string | undefined;
  /** As travas da integração de um pedido de projeto com o PR aberto (o M35). */
  readonly gates?: GatesView | undefined;
  /** O desenho que o dev escreveu antes do plano, quando o pedido é um desenho (o M38). */
  readonly design?: string | undefined;
}

/** O veredito do revisor e o aceite, presos ao commit de agora; e quem espera o gerente. */
export interface GatesView {
  readonly reviewed: boolean;
  readonly grave: number;
  readonly accepted: boolean;
  /** A entrega já voltou sozinha o máximo de vezes: o gerente decide. */
  readonly escalated: boolean;
  /** O pedido do plano: aprova-se na janela do projeto. */
  readonly plan: boolean;
}

function gatesOf(a: Readonly<Record<string, unknown>>): GatesView | undefined {
  if (typeof a.projeto !== "string" || a.pr_estado !== "aberto" || a.estado !== "entregue") {
    return undefined;
  }
  const head = text(a.pr_topo);
  const reviewed = head !== "" && a.revisao_topo === head;
  return {
    reviewed,
    grave: reviewed ? Number(a.revisao_graves ?? 0) : 0,
    accepted: head !== "" && a.aceite_topo === head,
    escalated: typeof a.escalado === "string",
    plan: a.funcao === "planejar",
  };
}

/** O que falta para a entrega entrar no ramo do projeto: "Falta o revisor e o aceite." */
export function gatesLine(gates: GatesView, pr: PullRequestView): string {
  if (gates.plan) {
    return gates.accepted ? "O plano foi aprovado: entra no ramo do projeto com o CI verde." : "O plano se aprova na janela do projeto.";
  }
  if (gates.escalated || gates.grave > 0) {
    return "O revisor ou o ramo barrou a entrega, e ela já voltou demais: devolva com o que falta, ou arquive.";
  }
  const missing = [
    ...(pr.ci === "success" ? [] : ["o CI verde"]),
    ...(gates.reviewed ? [] : ["o revisor"]),
    ...(gates.accepted ? [] : ["o aceite"]),
  ];
  if (missing.length === 0) {
    return "As quatro travas passaram: entra no ramo do projeto em instantes.";
  }
  const last = missing.pop() ?? "";
  return `Para entrar no ramo do projeto, falta ${missing.length === 0 ? last : `${missing.join(", ")} e ${last}`}.`;
}

/** Se o gerente pode aceitar no quadro: com o PR aberto, só a entrega de um projeto (o M35). */
export function acceptable(ticket: TicketView): boolean {
  if (ticket.pr?.state !== "aberto") {
    return true;
  }
  const gates = ticket.gates;
  return gates !== undefined && !gates.plan && !gates.accepted && !gates.escalated && gates.grave === 0;
}

/** Por que o pedido estacionou: a saída do dev, o máximo do pedido ou a pausa do gerente. */
export interface ParkedView {
  readonly why: string;
  readonly reason: string;
}

const PARKED_WHY: Readonly<Record<string, string>> = {
  estacionar: "o dev estacionou",
  devolver: "o dev devolveu: não dá como está escrito",
  reflexoes: "travou de novo depois de três reflexões",
  sessoes: "chegou ao máximo de sessões",
  falhas: "falhou demais",
  pausa: "o gerente pausou",
};

/** "Travado: o dev estacionou. Depende de rede." Na pausa, o motivo só repete o porquê. */
export function parkedLine(parked: ParkedView): string {
  const why = PARKED_WHY[parked.why] ?? parked.why;
  return parked.reason === "" || parked.why === "pausa" ? `Travado: ${why}.` : `Travado: ${why}. ${parked.reason}`;
}

function parkedOf(a: Readonly<Record<string, unknown>>): ParkedView | undefined {
  if (a.estado !== "travado") {
    return undefined;
  }
  return { why: text(a.travado_por), reason: text(a.motivo_trava) };
}

export interface PullRequestView {
  readonly number: number;
  readonly url: string;
  /** aberto, mesclado ou fechado */
  readonly state: string;
  /** pending, success ou failure */
  readonly ci: string;
  /** O tick em que o CI entrou nesse estado (ADR-0112). */
  readonly since?: number | undefined;
}

const CI_TEXT: Readonly<Record<string, string>> = { pending: "CI rodando", success: "CI verde", failure: "CI vermelho" };
// Só o endereço de um PR no GitHub vira link (o contrato já o confere; aqui, de novo).
export const PR_URL = /^https:\/\/github\.com\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/pull\/[0-9]+$/;

function pullRequestOf(a: Readonly<Record<string, unknown>>): PullRequestView | undefined {
  if (typeof a.pr !== "number") {
    return undefined;
  }
  const since = typeof a.pr_ci_desde === "number" ? a.pr_ci_desde : undefined;
  return { number: a.pr, url: text(a.pr_url), state: text(a.pr_estado), ci: text(a.pr_ci), since };
}

/** A linha do PR no cartão: o número (um link para o GitHub), o estado e o CI. */
export function pullRequestLine(pr: PullRequestView, minutes?: number): string {
  const ci = ciLine(pr, minutes);
  return [`PR #${String(pr.number)}`, pr.state, ...(ci === undefined ? [] : [ci])].join(" · ");
}

/** Há quantos minutos o CI do PR aberto está rodando (ADR-0112); parado, ou sem a hora, nada. */
export function ciMinutes(pr: PullRequestView, state: ObserverState | undefined, tick: number | undefined): number | undefined {
  if (pr.state !== "aberto" || pr.ci !== "pending" || pr.since === undefined || state === undefined || tick === undefined) {
    return undefined;
  }
  return Math.max(0, Math.floor(((tick - pr.since) * tickSeconds(state.session)) / 60));
}

/** "CI rodando há 8 min", "CI verde" ou "CI vermelho"; sem PR aberto, nada. */
export function ciLine(pr: PullRequestView, minutes?: number): string | undefined {
  const text = pr.state === "aberto" ? CI_TEXT[pr.ci] : undefined;
  return text === undefined || minutes === undefined ? text : `${text} há ${String(minutes)} min`;
}

/** O mesmo, no espaço de uma ficha quadrada ou de uma linha do mural: "CI há 8 min". */
export function ciShort(pr: PullRequestView, minutes?: number): string {
  return minutes === undefined ? (ciLine(pr) ?? "") : `CI há ${String(minutes)} min`;
}

export const COLUMNS: readonly (readonly [string, string])[] = [
  ["a_fazer", "A fazer"],
  ["fazendo", "Fazendo"],
  // O pedido travado (o M32, ADR-0103): fora do dev, à espera do gerente soltar ou arquivar.
  ["travado", "Travado"],
  ["entregue", "Entregue"],
  ["aceito", "Aceito"],
  // O pedido arquivado pelo gerente (a emenda da ADR-0093 de 28/nov): fora do quadro vivo.
  ["arquivado", "Arquivado"],
];
export const TITLE_MAX = 80;
export const DESCRIPTION_MAX = 1000;
export const ACCEPTANCE_MAX = 500;
export const SPEECH_MAX = 280;
/** A devolução (ADR-0092): o mesmo limite da descrição, o `comment_max` do cartucho. */
export const COMMENT_MAX = 1000;

/** Um mundo com quadro de pedidos: o escritório. */
export function isOffice(state: ObserverState): boolean {
  return Object.values(state.entities).some((entity) => entity?.kind === "board");
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

/** Um link que abre noutra aba, sem dar à página de lá acesso a esta. */
function link(label: string, url: string): HTMLAnchorElement {
  const anchor = el("a", {}, label);
  anchor.href = url;
  anchor.target = "_blank";
  anchor.rel = "noopener noreferrer";
  return anchor;
}

/** Os pedidos do quadro, na ordem em que foram escritos. */
export function ticketsOf(state: ObserverState): TicketView[] {
  const found: TicketView[] = [];
  for (const [id, entity] of Object.entries(state.entities)) {
    if (entity?.kind !== "ticket") {
      continue;
    }
    const a = entity.attributes;
    found.push({
      id,
      number: Number(a.numero ?? 0),
      title: text(a.titulo),
      description: text(a.descricao),
      acceptance: text(a.aceite),
      size: text(a.tamanho),
      state: text(a.estado),
      owner: typeof a.dono === "string" ? a.dono : undefined,
      since: typeof a.fazendo_desde === "number" ? a.fazendo_desde : undefined,
      author: typeof a.autor === "string" ? a.autor : undefined,
      comment: typeof a.comentario === "string" ? a.comentario : undefined,
      patch: typeof a.patch === "string" && a.patch !== "" ? a.patch : undefined,
      pr: pullRequestOf(a),
      harness: typeof a.maos === "string" && a.maos !== "" ? a.maos : undefined,
      model: typeof a.modelo === "string" && a.modelo !== "" ? a.modelo : undefined,
      profile: typeof a.perfil === "string" && a.perfil !== "" ? a.perfil : undefined,
      assignee: typeof a.para === "string" && a.para !== "" ? a.para : undefined,
      group: typeof a.grupo === "string" && a.grupo !== "" ? a.grupo : undefined,
      parked: parkedOf(a),
      pausing: a.pausa_pedida === true,
      next: typeof a.nota_proximo === "string" && a.nota_proximo !== "" ? a.nota_proximo : undefined,
      project: typeof a.projeto === "string" && a.projeto !== "" ? a.projeto : undefined,
      function: typeof a.funcao === "string" && a.funcao !== "" ? a.funcao : undefined,
      depends: typeof a.depende === "string" ? a.depende.split(/\s+/).filter((n) => n !== "").map(Number) : [],
      phase: text(a.fase) || undefined,
      stories: typeof a.historias === "string" ? a.historias.split(/\s+/).filter((h) => h !== "") : [],
      returns: typeof a.voltas === "number" ? a.voltas : 0,
      route: text(a.rota) || undefined,
      gates: gatesOf(a),
      design: text(a.desenho) || undefined,
    });
  }
  return found.sort((a, b) => a.number - b.number);
}

export interface NewTicket {
  readonly title: string;
  readonly description: string;
  readonly acceptance: string;
  readonly size: string;
  /** Quem programa e o modelo (ADR-0089); sem eles, o padrão do mundo. */
  readonly harness?: string;
  readonly model?: string;
  /** O perfil das mãos (o M38, ADR-0110); sem ele, o da função. */
  readonly profile?: string;
  /** Para quem e para todos (ADR-0093, decisão 8); sem eles, quem estiver livre. */
  readonly assignee?: string;
  readonly everyone?: boolean;
}

/** O sistema da volta, escolhido ao devolver (ADR-0093, decisão 12). */
export interface System {
  readonly harness?: string;
  readonly model?: string;
  /** O perfil da volta (o M38, ADR-0110); sem ele, o da função. */
  readonly profile?: string;
}

export interface OfficeActions {
  write(ticket: NewTicket): void;
  accept(ticketId: string): void;
  giveBack(ticketId: string, comment: string, system?: System): void;
  /** Arquivar (a emenda da ADR-0093 de 28/nov): o motivo é opcional, e vazio não vai. */
  archive(ticketId: string, comment: string): void;
  /** Soltar o pedido travado (o M32): ele volta a "A fazer", com o comentário, se houver. */
  release(ticketId: string, comment: string): void;
  /** Pausar a sessão do pedido em andamento: o dev para no próximo passo, e o pedido estaciona. */
  pause(ticketId: string): void;
  speak(text: string): void;
  leave(): void;
  summon(devId: string): void;
  dismiss(devId: string): void;
}

export class OfficePanel {
  private readonly board = el("div", { className: "board" });
  private readonly summons = el("div", { className: "summons" });
  private readonly managerOnly: HTMLElement[] = [];
  private readonly hint = el("p", { className: "hint" });
  private shown = "";
  private readonly root: HTMLElement;
  private readonly actions: OfficeActions;
  private readonly delivery: DeliveryDialog;

  constructor(root: HTMLElement, actions: OfficeActions) {
    this.root = root;
    this.actions = actions;
    this.delivery = new DeliveryDialog(document.body);
    const say = el("input", { className: "speech" });
    say.maxLength = SPEECH_MAX;
    say.placeholder = "Fale com o dev e aperte Enter";
    say.setAttribute("aria-label", "Falar");
    const speak = (): void => {
      const value = say.value.trim();
      if (value !== "") {
        this.actions.speak(value);
        say.value = "";
      }
    };
    say.addEventListener("keydown", (event) => {
      event.stopPropagation(); // o teclado anda com o avatar: aqui ele escreve
      if (event.key === "Enter") {
        speak();
      }
    });
    const talk = el("div", { className: "card" }, el("h2", {}, "Falar"), el("div", { className: "row" }, say, button("Falar", speak)));

    const title = el("input");
    title.maxLength = TITLE_MAX;
    title.placeholder = "Título";
    const description = el("textarea");
    description.maxLength = DESCRIPTION_MAX;
    description.placeholder = "O que fazer";
    const acceptance = el("textarea");
    acceptance.maxLength = ACCEPTANCE_MAX;
    acceptance.placeholder = "Teste de aceite: quando está pronto";
    const size = el("select");
    for (const [value, label] of [["P", "P (pequeno)"], ["M", "M (médio)"], ["G", "G (grande)"]] as const) {
      const option = el("option", {}, label);
      option.value = value;
      size.append(option);
    }
    for (const field of [title, description, acceptance]) {
      field.addEventListener("keydown", (event) => { event.stopPropagation(); });
    }
    const write = (): void => {
      if (title.value.trim() === "") {
        title.focus();
        return;
      }
      this.actions.write({
        title: title.value.trim(),
        description: description.value.trim(),
        acceptance: acceptance.value.trim(),
        size: size.value,
      });
      title.value = description.value = acceptance.value = "";
    };
    const form = el(
      "div",
      { className: "card new-ticket" },
      el("h2", {}, "Novo pedido"),
      title,
      description,
      acceptance,
      el("div", { className: "row" }, size, button("Escrever no quadro", write)),
    );
    const leave = button("Sair do escritório", () => { this.actions.leave(); });
    const summon = el("div", { className: "card summon" }, el("h2", {}, "Convocação"), this.summons);
    this.managerOnly.push(talk, summon, form, leave);
    // Na tela retrô, o quadro e o novo pedido vão para a cortiça e a prancheta (`retro/`).
    const tickets = el("div", { className: "card tickets" }, el("h2", {}, "Quadro dos pedidos"), this.board);
    this.root.replaceChildren(tickets, talk, summon, form, leave, this.hint);
  }

  /** O "Ver o patch" de um pedido, no diálogo de sempre (a prancheta da tela retrô o usa também). */
  openPatch(heading: string, ref: string): void {
    void this.delivery.open(heading, ref);
  }

  /** `underway`: os pedidos a que o gerente já está indo (aceitar ou devolver, na fila ou fazendo). */
  render(
    state: ObserverState,
    manager: boolean,
    underway: ReadonlySet<string> = new Set(),
    timeline: readonly EnvelopeV1[] = [],
  ): void {
    for (const part of this.managerOnly) {
      part.hidden = !manager;
    }
    this.hint.hidden = manager;
    this.hint.textContent = "Entre no escritório como o gerente para escrever pedidos e falar com o dev.";
    const tickets = ticketsOf(state);
    const devs = summonsOf(state, timeline);
    const lines = devs.map((dev) => summonLine(state, dev));
    const key = JSON.stringify([manager, tickets, [...underway].sort(), devs, lines]);
    if (key === this.shown) {
      return;
    }
    this.shown = key;
    this.summons.replaceChildren(
      ...devs.map((dev, i) =>
        el(
          "div",
          { className: "row" },
          el("span", { className: "hint" }, lines[i] ?? ""),
          ...(dev.summoned
            ? [button(`Dispensar ${theName(dev.id, dev.name)}`, () => { this.actions.dismiss(dev.id); })]
            : dev.present
              ? []
              : [button(`Convocar ${dev.id === "" ? dev.name : theName(dev.id, dev.name)}`, () => { this.actions.summon(dev.id); })]),
        ),
      ),
    );
    this.board.replaceChildren(
      ...COLUMNS.map(([id, label]) => {
        const mine = tickets.filter((t) => t.state === id);
        return el(
          "div",
          { className: `column ${id}` },
          el("h3", {}, `${label} · ${String(mine.length)}`),
          ...mine.map((ticket) => this.card(ticket, manager, state, underway.has(ticket.id))),
        );
      }),
    );
  }

  private card(ticket: TicketView, manager: boolean, state: ObserverState, underway: boolean): HTMLElement {
    const owner = ticket.owner === undefined ? "" : (state.entities[ticket.owner]?.display_name ?? ticket.owner);
    const details = el(
      "details",
      { className: "ticket" },
      el("summary", {}, `#${String(ticket.number)} ${ticket.title} (${ticket.size})`),
      ...(ticket.description === "" ? [] : [el("p", {}, ticket.description)]),
      ...(ticket.acceptance === "" ? [] : [el("p", { className: "acceptance" }, `Pronto quando: ${ticket.acceptance}`)]),
      ...(owner === "" ? [] : [el("p", { className: "hint" }, `com ${owner}`)]),
      ...(ticket.comment === undefined ? [] : [el("p", { className: "comment" }, `${ticket.state === "arquivado" ? "Arquivado" : "Devolvido"}: ${ticket.comment}`)]),
      ...(ticket.parked === undefined ? [] : [el("p", { className: "comment parked" }, parkedLine(ticket.parked))]),
      ...(ticket.next === undefined || ticket.state !== "travado" ? [] : [el("p", { className: "hint" }, `Próximo passo, na nota: ${ticket.next}`)]),
    );
    const pr = ticket.pr;
    if (pr !== undefined) {
      const line = pullRequestLine(pr);
      const label = PR_URL.test(pr.url) ? link(line, pr.url) : el("span", {}, line);
      details.append(el("p", { className: `pull-request ${pr.state}` }, label));
    }
    const ref = ticket.patch;
    if (ref !== undefined && (ticket.state === "entregue" || ticket.state === "aceito")) {
      const heading = `Pedido #${String(ticket.number)}: ${ticket.title}`;
      details.append(el("div", { className: "row" }, button("Ver o patch", () => { void this.delivery.open(heading, ref); })));
    }
    if (manager && ticket.state === "entregue" && underway) {
      details.open = true;
      details.append(el("p", { className: "hint underway" }, "O gerente está indo ao quadro."));
    } else if (manager && ticket.state === "entregue") {
      const comment = el("input");
      comment.placeholder = "O que falta (para devolver)";
      comment.maxLength = COMMENT_MAX;
      comment.addEventListener("keydown", (event) => { event.stopPropagation(); });
      details.open = true;
      details.append(
        el(
          "div",
          { className: "row" },
          // Com o PR aberto, aceitar é mesclar no GitHub (ADR-0083): o quadro não aceita. O pedido
          // de um projeto se aceita aqui, e o publicador o mescla no ramo do projeto (o M35).
          pr?.state === "aberto" && !acceptable(ticket)
            ? el("span", { className: "hint" }, ticket.gates === undefined ? `Aceite mesclando o PR #${String(pr.number)}` : gatesLine(ticket.gates, pr))
            : button("Aceitar", () => { this.actions.accept(ticket.id); }),
          comment,
          button("Devolver", () => {
            if (comment.value.trim() === "") {
              comment.focus();
              return;
            }
            this.actions.giveBack(ticket.id, comment.value.trim());
          }),
          button("Arquivar", () => { this.actions.archive(ticket.id, comment.value.trim()); }),
        ),
      );
    } else if (manager && (ticket.state === "a_fazer" || ticket.state === "fazendo") && !underway) {
      // Arquivar o pedido que ninguém deve fazer: ele sai do quadro vivo sem ir a um dev. Em
      // andamento, é o cancelar (ADR-0103, decisão 14): o dev para no próximo passo e não entrega.
      const why = el("input");
      why.placeholder = ticket.state === "fazendo" ? "Por que cancelar (opcional): o dev para" : "Por que arquivar (opcional)";
      why.maxLength = COMMENT_MAX;
      why.addEventListener("keydown", (event) => { event.stopPropagation(); });
      const pause =
        ticket.state !== "fazendo"
          ? []
          : ticket.pausing
            ? [el("span", { className: "hint" }, "Pausa pedida: o pedido vai para Travado quando a sessão fechar.")]
            : [button("Pausar a sessão", () => { this.actions.pause(ticket.id); })];
      details.append(el("div", { className: "row" }, why, button("Arquivar", () => { this.actions.archive(ticket.id, why.value.trim()); }), ...pause));
    } else if (manager && ticket.state === "travado" && !underway) {
      // Soltar (o M32): o pedido volta a "A fazer", e a conta das sessões recomeça; o comentário
      // vai ao dev. Arquivar o tira do quadro.
      const say = el("input");
      say.placeholder = "O que mudar (opcional): vai ao dev, ou o motivo de arquivar";
      say.maxLength = COMMENT_MAX;
      say.addEventListener("keydown", (event) => { event.stopPropagation(); });
      details.open = true;
      details.append(
        el(
          "div",
          { className: "row" },
          say,
          button("Soltar", () => { this.actions.release(ticket.id, say.value.trim()); }),
          button("Arquivar", () => { this.actions.archive(ticket.id, say.value.trim()); }),
        ),
      );
    }
    return details;
  }
}
