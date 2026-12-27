/** Os cartões da barra do escritório (docs/design/briefing-tela-6.md, §2), em funções puras: o dev, o
 * gerente, o vigia e a oficina. A barra (`counter.ts`) só desenha o que estas funções dizem; nada
 * aqui decide coisa do mundo. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import { handOf } from "../hand.ts";
import { articleOf, castName, choiceName, choicesOf, ofName, theName } from "../locale.ts";
import { summonsOf, ticketsOf } from "../panels/office.ts";
import type { Seat } from "../play.ts";
import { clockText, tickSeconds } from "../simclock.ts";
import { activeSession, handsNow } from "../workshop.ts";
import { robotLine, shortAction } from "./model.ts";

/** Como o dev está: é o que muda a cor e a borda do cartão. */
export type DevMood = "mao" | "programando" | "ocupado" | "parado" | "fora" | "caminho";

export interface DevCard {
  readonly id: string;
  readonly name: string;
  readonly mood: DevMood;
  /** A linha forte: "programando", "almoçando", "espera você", "fora". */
  readonly line: string;
  /** As linhas pequenas: as mãos e o modelo, o pedido e o tempo, ou a hora da convocação. */
  readonly notes: readonly string[];
  /** A ação do ícone de 16 px, quando há uma. */
  readonly icon: string | undefined;
  /** O computador aceso: só com uma sessão em curso. */
  readonly lit: boolean;
  /** A mão que o clique abre; sem ela, o clique abre a tela do dev. */
  readonly hand: string | undefined;
  /** O botão da convocação, quando cabe um. */
  readonly summon: "summon" | "dismiss" | undefined;
  /** O que o clique no cartão faz, com tudo o que ele mostra. */
  readonly label: string;
}

/** Há quanto tempo, pelo relógio do mundo: "agora", "há 6 min", "há 1 h 20". */
export function agoText(state: ObserverState, since: number, tick: number): string {
  const minutes = Math.floor((Math.max(0, tick - since) * tickSeconds(state.session)) / 60);
  if (minutes < 1) {
    return "agora";
  }
  if (minutes < 60) {
    return `há ${String(minutes)} min`;
  }
  const rest = minutes % 60;
  return `há ${String(Math.floor(minutes / 60))} h${rest === 0 ? "" : ` ${String(rest).padStart(2, "0")}`}`;
}

/** Os devs do elenco, na ordem do mundo (a do locale), com os que só a sala conhece no fim. */
export function devCards(state: ObserverState, timeline: readonly EnvelopeV1[], tick: number, manager: boolean): DevCard[] {
  const order = choicesOf("assignee").map(([id]) => id);
  const place = (id: string): number => (order.includes(id) ? order.indexOf(id) : order.length);
  const hour = (at: number | undefined): string => (at === undefined ? "--:--" : clockText(state, at).slice(0, 5));
  return summonsOf(state, timeline)
    .filter((dev) => dev.id !== "")
    .sort((x, y) => place(x.id) - place(y.id) || (x.id < y.id ? -1 : 1))
    .map((dev): DevCard => {
      const { id, name } = dev;
      const session = activeSession(state, id, tick);
      const summon = dev.summoned ? "dismiss" : dev.present ? undefined : "summon";
      const base = { id, name, lit: session !== undefined, hand: undefined, icon: undefined, summon } as const;
      const screen = (line: string, notes: readonly string[]): string => `Ver a tela ${ofName(id, name)}: ${[line, ...notes].join(", ")}`;
      const hand = handOf(state, id);
      if (hand !== undefined) {
        // Quem não responde por ela lê que a mão está levantada, e não que ela o espera.
        const line = manager ? "espera você" : "mão levantada";
        const notes = [`pedido ${String(hand.ticketNumber)}`, agoText(state, hand.tick, tick)];
        return { ...base, mood: "mao", line, notes, hand: hand.id, summon: undefined, label: `Abrir a pergunta ${ofName(id, name)}: ${[line, ...notes].join(", ")}` };
      }
      if (!dev.present) {
        const line = dev.summoned ? "a caminho" : "fora";
        const notes = dev.summoned ? [`chega às ${hour(dev.arrives)}`] : [];
        return { ...base, mood: dev.summoned ? "caminho" : "fora", line, notes, label: screen(line, notes) };
      }
      const doing = state.actions[id];
      const until = dev.summoned ? [`fica até ${hour(dev.until)}`] : [];
      if (state.asleep[id] === true) {
        return { ...base, mood: "ocupado", line: "dormindo", icon: "dormir", notes: until, label: screen("dormindo", until) };
      }
      if (doing === undefined) {
        const line = `parad${articleOf(id)}`;
        return { ...base, mood: "parado", line, notes: until, label: screen(line, until) };
      }
      const hands = doing.action === "work" ? handsNow(state, id, tick) : undefined;
      if (hands === undefined && (session === undefined || doing.action !== "work")) {
        const line = shortAction(state, doing.action);
        return { ...base, mood: "ocupado", line, icon: doing.action, notes: until, label: screen(line, until) };
      }
      const how = hands === undefined ? [] : [choiceName("hands", hands.harness), ...(hands.model === undefined ? [] : [choiceName("models", hands.model)])];
      // Convocado, falta lugar: as mãos e o modelo ficam só no nome do botão.
      return { ...base, mood: "programando", line: "programando", icon: "work", notes: dev.summoned ? until : how, label: screen("programando", [...how, ...until]) };
    });
}

/** O texto embaixo do rosto, no celular: "jogando", "no café", "há 6 min". A ação inteira fica na folha
 * da pessoa; o nome curto de cada uma vem do arquivo da língua (`short`). */
const FACE_LINE = 12;

export function faceLine(card: DevCard): string {
  if (card.mood === "mao") {
    return card.notes.at(-1) ?? card.line;
  }
  const short = card.mood === "ocupado" && card.icon !== undefined ? choiceName("short", card.icon) : undefined;
  if (short !== undefined && short !== card.icon) {
    return short;
  }
  return card.line.length <= FACE_LINE ? card.line : (card.line.split(" ")[0] ?? card.line);
}

/** O pedido do dev, "#8 A rota do diário no gateway": o da mão levantada, ou o que ele está fazendo. */
export function taskOf(state: ObserverState, id: string): string | undefined {
  const hand = handOf(state, id);
  const ticket = ticketsOf(state).find((one) => (hand === undefined ? one.owner === id && one.state === "fazendo" : one.number === hand.ticketNumber));
  return ticket === undefined ? undefined : `#${String(ticket.number)} ${ticket.title}`;
}

export interface ManagerCard {
  readonly id: string;
  readonly name: string;
  readonly mine: boolean;
  /** A etiqueta ao lado do nome: "você", "livre", ou nenhuma, com outra pessoa. */
  readonly tag: string | undefined;
  /** Quem está nele, quando não é esta tela. */
  readonly with: string | undefined;
  /** O botão: soltar, assumir, tomar, ou nenhum para quem só assiste. */
  readonly button: { readonly verb: "Soltar" | "Assumir" | "Tomar"; readonly label: string; readonly enabled: boolean } | undefined;
}

export function managerCard(
  state: ObserverState,
  id: string,
  seat: Seat,
  rights: { readonly assume: boolean; readonly take: boolean; readonly connected: boolean },
): ManagerCard {
  const name = state.entities[id]?.display_name ?? castName(id);
  const base = { id, name, mine: seat.kind === "mine", with: seat.kind === "taken" ? seat.name : undefined };
  if (seat.kind === "mine") {
    return { ...base, tag: "você", button: { verb: "Soltar", label: "Soltar o gerente", enabled: rights.connected } };
  }
  const tag = seat.kind === "free" ? "livre" : undefined;
  if (!rights.assume) {
    return { ...base, tag, button: undefined };
  }
  if (seat.kind === "free") {
    return { ...base, tag, button: { verb: "Assumir", label: "Assumir o gerente", enabled: rights.connected } };
  }
  return {
    ...base,
    tag,
    button: { verb: "Tomar", label: rights.take ? "Tomar o gerente" : `O gerente está com ${seat.name}`, enabled: rights.take && rights.connected },
  };
}

export interface GuardCard {
  readonly id: string;
  readonly name: string;
  readonly line: string;
  readonly away: boolean;
}

const GUARD = "vigia";

/** O vigia, que a visão do jogador só traz quando ele está na sala. */
export function guardCard(state: ObserverState): GuardCard {
  const found = Object.entries(state.entities).find(([, entity]) => entity?.kind === "avatar" && entity.attributes.papel === GUARD);
  const [id, entity] = found ?? [GUARD, undefined];
  const away = entity?.position === undefined;
  return { id, name: entity?.display_name ?? "Vigia", away, line: away ? "fora" : state.asleep[id] === true ? "dormindo" : "vigiando" };
}

export interface RobotView {
  readonly id: string;
  readonly name: string;
  readonly line: string;
}

export interface WorkshopCard {
  /** Quem aparece pelo nome: primeiro quem falhou, depois quem trabalha, no máximo dois. */
  readonly named: readonly RobotView[];
  /** Os outros, na fila de rostos. */
  readonly others: readonly RobotView[];
  /** Todos, na lista que o clique abre. */
  readonly all: readonly RobotView[];
  readonly summary: string;
}

const NAMED = 2;
const LOUD = ["falhou", "trabalhando"];

export function workshopCard(state: ObserverState, tick: number): WorkshopCard | undefined {
  const all = Object.entries(state.entities)
    .filter(([, entity]) => entity?.kind === "robot")
    .sort(([a], [b]) => (a < b ? -1 : 1))
    .map(([id, entity]) => ({ id, name: entity?.display_name ?? id, line: robotLine(state, id, tick) }));
  if (all.length === 0) {
    return undefined;
  }
  const named = LOUD.flatMap((line) => all.filter((robot) => robot.line === line)).slice(0, NAMED);
  const still = all.filter((robot) => robot.line === "parado").length;
  const parts = [...named.map((robot) => `${robot.name} ${robot.line}`), ...(still === 0 ? [] : [`${String(still)} parado${still === 1 ? "" : "s"}`])];
  return { named, others: all.filter((robot) => !named.includes(robot)), all, summary: `A oficina: ${parts.join(", ")}` };
}

/** "o Tiago", para a dica dos botões. */
export function whoOf(card: { readonly id: string; readonly name: string }): string {
  return theName(card.id, card.name);
}
