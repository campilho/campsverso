/** O quadro de cortiça e a prancheta da tela retrô (docs/design/briefing-tela.md, §3.4 e §3.6), em
 * funções puras: as abas, o cabeçalho, as fichas fantasmas, o número de prévia, a linha de cada
 * ficha, o selo do PR e o rascunho. Nada aqui decide coisa do mundo: quem numera e quem aceita é o
 * kernel. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import { castName } from "../locale.ts";
import { ciLine, ciMinutes, ciShort, COLUMNS, pullRequestLine, type PullRequestView, type TicketView } from "../panels/office.ts";
import type { Step } from "../queue.ts";
import { clockText, dayText } from "../simclock.ts";

/** O tamanho do contrato; a tela manda sempre "M" (ADR-0093, decisão 11). */
export type Size = "P" | "M" | "G";

/** O pedido arquivado (a emenda da ADR-0093 de 28/nov) fica fora do quadro da tela (6/dez): a parede
 * tem quatro colunas, e com a quinta aba os nomes não cabiam. Ele continua no estado do mundo, no
 * arquivo dos fatos e no GitHub; para mostrá-lo de novo, basta tirar este filtro de `liveOf`. */
const ARCHIVED = "arquivado";

function liveOf(tickets: readonly TicketView[]): TicketView[] {
  return tickets.filter((t) => t.state !== ARCHIVED);
}

/** O cabeçalho do quadro: "15 pedidos · 1 PR aberto" (sem PR aberto, só os pedidos), sem contar
 * os arquivados. */
export function boardSummary(all: readonly TicketView[]): string {
  const tickets = liveOf(all);
  const open = tickets.filter((t) => t.pr?.state === "aberto").length;
  const parts = [`${String(tickets.length)} ${tickets.length === 1 ? "pedido" : "pedidos"}`];
  if (open > 0) {
    parts.push(`${String(open)} PR ${open === 1 ? "aberto" : "abertos"}`);
  }
  return parts.join(" · ");
}

export interface Tab {
  readonly id: string;
  readonly label: string;
  readonly count: number;
  /** Quantos destes estão travados (só na aba "Fazendo"). */
  readonly stuck: number;
}

/** O pedido travado (o M32, ADR-0103) fica na aba "Fazendo", com a marca "travado" na ficha: com uma
 * quinta aba, os nomes não cabiam (13/dez), como no arquivado de 6/dez. */
const PARKED = "travado";
const DOING = "fazendo";

/** A aba de um pedido: o travado vai com os em andamento. */
export function tabOf(state: string): string {
  return state === PARKED ? DOING : state;
}

/** As abas, uma por coluna do quadro vivo, com quantos pedidos cada uma tem: as quatro da parede, sem
 * a do arquivado (6/dez) e sem a do travado, que conta em "Fazendo" (13/dez). */
export function tabsOf(tickets: readonly TicketView[]): Tab[] {
  return COLUMNS.filter(([id]) => id !== ARCHIVED && id !== PARKED).map(([id, label]) => ({
    id,
    label,
    count: tickets.filter((t) => tabOf(t.state) === id).length,
    stuck: id === DOING ? tickets.filter((t) => t.state === PARKED).length : 0,
  }));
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

/** A ficha quadrada da cortiça (briefing-tela-2.md, §7): o número, o título e, embaixo, só ícones;
 * a faixa na cor do dev (ADR-0093, decisão 11). O resto (a descrição, o aceite, o PR por extenso,
 * os botões) fica na ficha aberta. */
export interface SquareCard {
  readonly number: string;
  /** O dev da faixa: o do "para quem" ou, sem ele, quem pegou; sem os dois, a faixa neutra. */
  readonly dev: string | undefined;
  readonly title: string;
  /** O que o leitor de tela diz da ficha, que é um botão só. */
  readonly label: string;
  /** O dono, cujo rosto vai embaixo. */
  readonly owner: string | undefined;
  /** O selo do PR (a folha `selos`) e o texto dele, no `title`. */
  readonly seal: string | undefined;
  readonly sealTitle: string | undefined;
  /** O CI do PR aberto, curto, ao lado do número (ADR-0112): "CI há 8 min", "CI verde". */
  readonly ci: { readonly text: string; readonly tone: string } | undefined;
  /** O pedido voltou do gerente e ainda não foi aceito: "devolvido", em letra de mão vermelha. */
  readonly returned: boolean;
  /** O pedido está travado (o M32): "travado", em letra de mão vermelha. */
  readonly parked: boolean;
}

export function squareOf(ticket: TicketView, nameOfDev: (id: string) => string = (id) => id, state?: ObserverState, tick?: number): SquareCard {
  const minutes = ticket.pr === undefined ? undefined : ciMinutes(ticket.pr, state, tick);
  const ci = ticket.pr === undefined ? undefined : ciLine(ticket.pr, minutes);
  const number = `#${String(ticket.number)}`;
  const parked = ticket.state === PARKED;
  const returned = !parked && ticket.comment !== undefined && ticket.state !== "aceito" && ticket.state !== "arquivado";
  const dev = ticket.assignee ?? ticket.owner;
  const to = ticket.group !== undefined ? "para todos" : ticket.assignee === undefined ? undefined : `para ${nameOfDev(ticket.assignee)}`;
  const parts = [`Pedido ${String(ticket.number)}: ${ticket.title}`, to, ci, returned ? "devolvido" : undefined, parked ? "travado" : undefined];
  return {
    number,
    dev,
    title: ticket.title,
    label: parts.filter((part) => part !== undefined).join(", "),
    owner: ticket.owner,
    seal: badgeOfPullRequest(ticket.pr),
    sealTitle: ticket.pr === undefined ? undefined : pullRequestLine(ticket.pr, minutes),
    ci: ticket.pr === undefined || ci === undefined ? undefined : { text: ciShort(ticket.pr, minutes), tone: ticket.pr.ci },
    returned,
    parked,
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
