/** O quadro de cortiça e a prancheta da tela retrô (docs/design/briefing-tela.md, §3.4 e §3.6; o
 * quadro de hoje é o do briefing-tela-6.md, §3), em funções puras: as ripas, o cabeçalho, as fichas fantasmas, o número de prévia, a linha de cada
 * ficha, o selo do PR e o rascunho. Nada aqui decide coisa do mundo: quem numera e quem aceita é o
 * kernel. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import { castName, theName } from "../locale.ts";
import { acceptable, ciLine, ciMinutes, ciShort, COLUMNS, pullRequestLine, type PullRequestView, type TicketView } from "../panels/office.ts";
import type { Step } from "../queue.ts";
import { clockText, dayText } from "../simclock.ts";
import { agoText } from "./cards.ts";
import type { MarkIcon } from "./pixels.ts";
import { waitsFor } from "./tasks.ts";

/** O tamanho do contrato; a tela manda sempre "M" (ADR-0093, decisão 11). */
export type Size = "P" | "M" | "G";

/** O pedido arquivado (a emenda da ADR-0093 de 28/nov) fica fora do quadro da tela (6/dez): a parede
 * tem quatro colunas, e com a quinta aba os nomes não cabiam. Ele continua no estado do mundo, no
 * arquivo dos fatos e no GitHub; para mostrá-lo de novo, basta tirar este filtro de `liveOf`. */
const ARCHIVED = "arquivado";

function liveOf(tickets: readonly TicketView[]): TicketView[] {
  return tickets.filter((t) => t.state !== ARCHIVED);
}

/** O cabeçalho do quadro: "15 pedidos", sem contar os arquivados. Os PRs estão no canhoto de cada
 * ficha. */
export function boardSummary(all: readonly TicketView[]): string {
  const count = liveOf(all).length;
  return `${String(count)} ${count === 1 ? "pedido" : "pedidos"}`;
}

const COUNTED: readonly (readonly [string, string, string])[] = [["fazendo", "fazendo", "fazendo"], ["entregue", "entregue", "entregues"], ["a_fazer", "a fazer", "a fazer"], ["aceito", "aceito", "aceitos"]];

/** O que o cabeçalho do celular conta: "4 fazendo · 1 entregue · 2 a fazer · 5 aceitos". */
export function stripSummary(strips: readonly Strip[]): string {
  return COUNTED.map(([id, one, many]) => {
    const count = strips.find((strip) => strip.id === id)?.tickets.length ?? 0;
    return `${String(count)} ${count === 1 ? one : many}`;
  }).join(" · ");
}

/** Uma ripa do quadro (docs/design/briefing-tela-6.md, §3): o nome da coluna, quantos pedidos ela tem
 * e, à direita, o que falta dizer. */
export interface Strip {
  readonly id: string;
  readonly label: string;
  readonly tickets: readonly TicketView[];
  /** Quantos destes estão travados (só em "Fazendo"). */
  readonly stuck: number;
  /** À direita: os travados ou, sem nenhum pedido, o que isso quer dizer. */
  readonly note: string;
  /** O que o leitor de tela diz: "Fazendo, 3 pedidos, 1 travado". */
  readonly name: string;
}

/** O pedido travado (o M32, ADR-0103) fica em "Fazendo", com a marca "travado" na ficha. */
const PARKED = "travado";
const DOING = "fazendo";
const TODO = "a_fazer";
const DELIVERED = "entregue";
const ACCEPTED = "aceito";

/** A coluna de um pedido: o travado vai com os em andamento. */
export function columnOf(state: string): string {
  return state === PARKED ? DOING : state;
}

/** As ripas, primeiro o que anda: uma fila comprida não empurra quem está trabalhando. O quadro da
 * parede da sala segue na ordem de sempre. */
const STRIPS: readonly (readonly [string, string])[] = [
  [DOING, "ninguém com pedido na mão"],
  [DELIVERED, "nada à espera"],
  [TODO, "nada na fila"],
  [ACCEPTED, "nada aceito ainda"],
];

/** As quatro ripas com os seus pedidos, do mais antigo ao mais novo; o travado por último, e o aceito
 * do mais novo ao mais antigo. O arquivado não tem ripa (6/dez). */
export function stripsOf(tickets: readonly TicketView[]): Strip[] {
  return STRIPS.map(([id, empty]) => {
    const mine = tickets.filter((t) => columnOf(t.state) === id).sort((a, b) => a.number - b.number);
    const parked = mine.filter((t) => t.state === PARKED);
    const ordered = id === ACCEPTED ? mine.reverse() : [...mine.filter((t) => t.state !== PARKED), ...parked];
    const label = COLUMNS.find(([column]) => column === id)?.[1] ?? id;
    const stuck = parked.length === 0 ? "" : `${String(parked.length)} ${parked.length === 1 ? "travado" : "travados"}`;
    const count = `${String(mine.length)} ${mine.length === 1 ? "pedido" : "pedidos"}`;
    return { id, label, tickets: ordered, stuck: parked.length, note: mine.length === 0 ? empty : stuck, name: [label, count, stuck].filter((part) => part !== "").join(", ") };
  });
}

/** A aba para onde as setas levam: a próxima ou a anterior, dando a volta; Home e End, as pontas. */
export function nextTab(index: number, key: string, count: number): number | undefined {
  switch (key) {
    case "ArrowRight":
      return (index + 1) % count;
    case "ArrowLeft":
      return (index - 1 + count) % count;
    case "Home":
      return 0;
    case "End":
      return count - 1;
    default:
      return undefined;
  }
}

/** Uma ficha fantasma: o pedido que o gerente está indo escrever, antes de o kernel o publicar. */
export interface Ghost {
  readonly title: string;
  /** O dev da faixa: o do "para quem"; sem ele, a faixa neutra. */
  readonly dev: string | undefined;
}

/** As fichas fantasmas, dos passos `write_ticket`: o que está sendo escrito agora e o que está na
 * fila, nesta ordem. */
export function ghostsOf(steps: readonly Step[], state: ObserverState, me: string): Ghost[] {
  const doing = state.actions[me];
  const params = [
    ...(doing?.action === "write_ticket" ? [doing.params as Record<string, unknown>] : []),
    ...steps.filter((step) => step.proposal.action === "write_ticket").map((step) => step.proposal.params),
  ];
  return params.map((p) => ({
    title: typeof p.title === "string" ? p.title : "",
    dev: typeof p.assignee === "string" && p.assignee !== "" ? p.assignee : undefined,
  }));
}

/** O número da próxima ficha, só como prévia na prancheta: quem numera é o kernel. */
export function nextNumber(tickets: readonly TicketView[]): number {
  return tickets.reduce((top, t) => Math.max(top, t.number), 0) + 1;
}

function nameOf(state: ObserverState, id: string): string {
  return state.entities[id]?.display_name ?? castName(id);
}

/** A linha de quem, na ficha: "com Camps" quando um dev a pegou; senão, de quem a escreveu. */
export function whoLine(ticket: TicketView, state: ObserverState): string {
  if (ticket.owner !== undefined) {
    return `com ${nameOf(state, ticket.owner)}`;
  }
  if (ticket.author === undefined) {
    return "";
  }
  return state.entities[ticket.author]?.attributes.papel === "gerente" ? "do gerente" : `de ${nameOf(state, ticket.author)}`;
}

/** O selo do PR na pílula: aberto (pelo CI) ou mesclado; fechado sem mesclar, nenhum. A mesma
 * regra do selo pendurado nas fichas da parede (`badgeOf`). */
export function badgeOfPullRequest(pr: PullRequestView | undefined): string | undefined {
  if (pr?.state === "mesclado") {
    return "mesclado";
  }
  if (pr?.state !== "aberto") {
    return undefined;
  }
  return pr.ci === "success" ? "ci_verde" : pr.ci === "failure" ? "ci_vermelho" : "pr";
}

/** O pino da ficha, alternando pelo número. */
export function pinOf(n: number): "vermelho" | "azul" {
  return n % 2 === 1 ? "vermelho" : "azul";
}

/** O contador do campo, só depois de 80% do limite: "812/1000". */
export function counterOf(length: number, max: number): string | undefined {
  return length > max * 0.8 ? `${String(length)}/${String(max)}` : undefined;
}

/** O canhoto da ficha (briefing-tela-6.md, §3): como o pedido está. */
export interface Stub {
  readonly icon: MarkIcon | undefined;
  /** "CI há 8 min", "começou há 26 min", "estacionado"; vazio quando só há o carimbo. */
  readonly text: string;
  readonly stamp: "devolvido" | "travado" | undefined;
  /** O PR por extenso, na dica. */
  readonly title: string;
}

/** A ficha da cortiça: em cima, o que o pedido é (quem faz, o número, o tamanho e o título); no
 * canhoto, como ele está. Sem nada a dizer, o canhoto não existe. O resto fica na ficha aberta. */
export interface BoardCard {
  readonly id: string;
  readonly number: string;
  readonly size: string;
  /** O dev do rosto e da cor: quem pegou ou, sem ninguém, para quem é; livre, nenhum. */
  readonly dev: string | undefined;
  /** "Tiago", "para a Mei", "quem estiver livre". */
  readonly who: string;
  /** "espera o #30": os pedidos que este ainda espera. */
  readonly waits: string;
  readonly title: string;
  readonly stub: Stub | undefined;
  /** O que o leitor de tela diz da ficha, que é um botão só. */
  readonly label: string;
}

export interface CardContext {
  readonly state: ObserverState;
  readonly tick: number;
  /** Os outros pedidos, para saber o que cada um ainda espera. */
  readonly all: readonly TicketView[];
  /** Se quem olha está no gerente: o aceite que falta é o "seu". */
  readonly manager: boolean;
}

/** O que falta para o pedido entregue ser aceito, quando falta alguém; se quem trabalha é o CI, nada. */
function missingOf(ticket: TicketView, manager: boolean): string | undefined {
  const accept = manager ? "falta o seu aceite" : "falta o aceite";
  const { gates, pr } = ticket;
  if (gates === undefined) {
    return pr?.state === "aberto" ? "falta mesclar" : accept;
  }
  if (gates.plan) {
    return gates.accepted ? undefined : "falta aprovar o plano";
  }
  if (gates.escalated || gates.grave > 0) {
    return manager ? "espera a sua decisão" : "espera o gerente";
  }
  return acceptable(ticket) ? accept : gates.reviewed ? undefined : "falta o revisor";
}

function stubOf(ticket: TicketView, context: CardContext): Stub | undefined {
  const { pr, state } = ticket;
  if (state === ACCEPTED || state === "arquivado") {
    return undefined;
  }
  const minutes = pr === undefined ? undefined : ciMinutes(pr, context.state, context.tick);
  const ci = pr === undefined ? undefined : ciLine(pr, minutes);
  const title = pr === undefined ? "" : pullRequestLine(pr, minutes);
  const stamp = state === PARKED ? "travado" : ticket.comment !== undefined ? "devolvido" : undefined;
  const stub = (icon: MarkIcon | undefined, text: string): Stub => ({ icon, text, stamp, title });
  if (state === PARKED) {
    return stub(undefined, "estacionado");
  }
  if (pr !== undefined && ci !== undefined && pr.ci === "failure") {
    return stub("cross", ci);
  }
  if (state === DELIVERED) {
    if (pr !== undefined && ci !== undefined && pr.ci === "pending") {
      return stub("clock", ciShort(pr, minutes));
    }
    const missing = missingOf(ticket, context.manager);
    return ci === undefined ? stub(undefined, missing ?? "") : stub("check", [ci, missing].filter((part) => part !== undefined).join(" · "));
  }
  if (state === DOING && ticket.since !== undefined) {
    return stub(undefined, `começou ${agoText(context.state, ticket.since, context.tick)}`);
  }
  return stamp === undefined ? undefined : stub(undefined, "");
}

export function cardOf(ticket: TicketView, context: CardContext): BoardCard {
  const name = (id: string): string => nameOf(context.state, id);
  const started = ticket.state !== TODO;
  const waiting = started ? [] : waitsFor(ticket, context.all).map((n) => `#${String(n)}`);
  const waits = waiting.length === 0 ? "" : `espera o ${waiting.length === 1 ? waiting.join("") : `${waiting.slice(0, -1).join(", ")} e o ${waiting.at(-1) ?? ""}`}`;
  // Quem fez é o rosto da ficha entregue; a que voltou à fila é de quem o gerente escolheu.
  const dev = started ? (ticket.owner ?? ticket.assignee) : (ticket.assignee ?? ticket.owner);
  const free = waits === "" ? "quem estiver livre" : "livre";
  const who = dev === undefined ? free : started ? name(dev) : `para ${theName(dev, name(dev))}`;
  const stub = stubOf(ticket, context);
  const to = ticket.group !== undefined ? "para todos" : ticket.assignee !== undefined ? `para ${name(ticket.assignee)}` : ticket.owner === undefined ? undefined : `com ${name(ticket.owner)}`;
  // "estacionado" e "travado" dizem o mesmo: ao leitor de tela, uma vez só.
  const parts = [`Pedido ${String(ticket.number)}: ${ticket.title}`, to, stub?.stamp, ticket.state === PARKED ? "" : stub?.text, waits];
  return {
    id: ticket.id,
    number: `#${String(ticket.number)}`,
    size: ticket.size,
    dev,
    who,
    waits,
    title: ticket.title,
    stub,
    label: parts.filter((part) => part !== undefined && part !== "").join(", "),
  };
}

const THOUSANDS = new Intl.NumberFormat("pt-BR");

/** O contador da devolução (ADR-0092), sempre à vista: "faltam 412 de 1.000". */
export function remainingOf(length: number, max: number): string {
  const left = Math.max(0, max - length);
  return `${left === 1 ? "falta" : "faltam"} ${THOUSANDS.format(left)} de ${THOUSANDS.format(max)}`;
}

/** "escrito em 24/12 · 09:12", pelo fato de quando o pedido nasceu, se ele ainda está na linha do
 * tempo da tela; sem ele, nada (o pedido não guarda a hora em que foi escrito). */
export function writtenOf(state: ObserverState, timeline: readonly EnvelopeV1[], ticketId: string): string | undefined {
  const created = timeline.find(
    (event) => event.type === "campsverso.office.ticket.created.v1" && (event.data as { ticket_id?: unknown }).ticket_id === ticketId,
  );
  const tick = created?.tick;
  const hour = tick === undefined ? "--:--" : clockText(state, tick).slice(0, 5);
  if (tick === undefined || hour === "--:--") {
    return undefined;
  }
  return `escrito em ${dayText(state, tick)} · ${hour}`;
}

/** O estado do pedido na etiqueta da ficha aberta, em caixa alta: "ENTREGUE". */
export function stateLabel(state: string): string {
  return (COLUMNS.find(([id]) => id === state)?.[1] ?? state).toUpperCase();
}

/** O rascunho da prancheta: fica quando ela fecha, e some quando a ficha de verdade nasce. */
export interface Draft {
  readonly title: string;
  readonly description: string;
  readonly acceptance: string;
  /** O tamanho saiu da tela (ADR-0093, decisão 11): a prancheta manda sempre "M". */
  readonly size: Size;
  /** Quem programa e o modelo (ADR-0089); vazio é o padrão do dev. */
  readonly harness: string;
  readonly model: string;
  /** O perfil das mãos (o M38, ADR-0110); vazio é o da função. */
  readonly profile: string;
  /** Para quem (ADR-0093, decisão 8): um dev; vazio é quem estiver livre. */
  readonly assignee: string;
  /** Para todos: uma ficha para cada dev. */
  readonly everyone: boolean;
}

export const EMPTY_DRAFT: Draft = { title: "", description: "", acceptance: "", size: "M", harness: "", model: "", profile: "", assignee: "", everyone: false };

/** O rascunho guardado, conferido campo a campo: o que vier torto vira o rascunho vazio. */
export function parseDraft(raw: string | null): Draft {
  if (raw === null) {
    return EMPTY_DRAFT;
  }
  try {
    const value = JSON.parse(raw) as Record<string, unknown>;
    const str = (key: string): string => (typeof value[key] === "string" ? value[key] : "");
    return {
      title: str("title"),
      description: str("description"),
      acceptance: str("acceptance"),
      size: "M",
      harness: str("harness"),
      model: str("model"),
      profile: str("profile"),
      assignee: str("assignee"),
      everyone: value.everyone === true,
    };
  } catch {
    return EMPTY_DRAFT;
  }
}
