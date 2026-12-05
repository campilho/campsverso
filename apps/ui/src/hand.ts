/** A mão levantada (o M29; ADR-0098 e o adendo de 5/dez), em funções puras: as mãos abertas que a
 * tela mostra, a mãozinha sobre a cabeça de quem levantou e os parâmetros da resposta.
 *
 * A mão é uma entidade do mundo (`hand`, `mao-NNN`), sem lugar no mapa e à vista de todos. A tela
 * não decide nada: o botão vira um `answer_hand`, e o kernel confere a opção e o texto. */
import type { ObserverState } from "@campsverso/contracts";

import { choicesOf, theName } from "./locale.ts";

export const HAND = "hand";
export const OPEN = "aberta";
/** O tamanho da resposta, o da devolução (`ticket.comment_max` do office.yaml). */
export const ANSWER_MAX = 1000;
/** As opções vêm numa linha cada no atributo `opcoes` (o `SEP` do cartucho). */
const SEP = "\n";

export interface HandView {
  readonly id: string;
  readonly number: number;
  /** Quem levantou: o id e o nome. */
  readonly dev: string;
  readonly devName: string;
  readonly ticket: string;
  readonly ticketNumber: number;
  readonly question: string;
  readonly options: readonly string[];
  /** O que o dev fará se ninguém responder; vazio quando ele largará o pedido. */
  readonly fallback: string;
  /** O tick em que a mão subiu. */
  readonly tick: number;
  /** Se o gerente já levou a mão ao celular (o M29, o passo 4): a resposta vale dos dois lados. */
  readonly phoned: boolean;
}

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function count(value: unknown): number {
  return typeof value === "number" ? value : 0;
}

/** O nome de um dev, mesmo fora da sala (a tela do jogador não o traz): do locale do cenário. */
export function devName(state: ObserverState, id: string): string {
  const shown = state.entities[id]?.display_name;
  if (shown !== undefined) {
    return shown;
  }
  const listed = choicesOf("assignee").find(([key]) => key === id)?.[1];
  return listed ?? (id === "" ? "o dev" : id.charAt(0).toUpperCase() + id.slice(1));
}

/** As mãos abertas, da mais antiga para a mais nova. */
export function openHands(state: ObserverState): HandView[] {
  const hands: HandView[] = [];
  for (const [id, entity] of Object.entries(state.entities)) {
    const a = entity?.attributes;
    if (entity?.kind !== HAND || a === undefined || a.estado !== OPEN) {
      continue;
    }
    const dev = text(a.dev);
    hands.push({
      id,
      number: count(a.numero),
      dev,
      devName: devName(state, dev),
      ticket: text(a.pedido),
      ticketNumber: count(a.pedido_numero),
      question: text(a.pergunta),
      options: text(a.opcoes).split(SEP).filter((option) => option !== ""),
      fallback: text(a.se_ninguem_responder),
      tick: count(a.tick),
      phoned: text(a.ligada) !== "",
    });
  }
  return hands.sort((x, y) => x.number - y.number || (x.id < y.id ? -1 : 1));
}

/** A mão aberta de um avatar, para a mãozinha sobre a cabeça dele. */
export function handOf(state: ObserverState, avatarId: string): HandView | undefined {
  return openHands(state).find((hand) => hand.dev === avatarId);
}

/** O título da mão na fila: "O Tiago pergunta no pedido 3". */
export function handTitle(hand: HandView): string {
  const who = theName(hand.dev, hand.devName);
  return `${who.charAt(0).toUpperCase()}${who.slice(1)} pergunta no pedido ${String(hand.ticketNumber)}`;
}

/** Os parâmetros do `answer_hand`: a opção (de 1 em diante), o texto, ou os dois (o texto vira um
 * comentário no botão); sem nenhum, nada a mandar. */
export function answerParams(hand: HandView, option: number | undefined, said: string): Record<string, unknown> | undefined {
  const typed = said.trim();
  const chosen = option !== undefined && option >= 1 && option <= hand.options.length ? option : undefined;
  if (chosen === undefined && typed === "") {
    return undefined;
  }
  return { target: hand.id, ...(chosen === undefined ? {} : { option: chosen }), ...(typed === "" ? {} : { text: typed }) };
}
