/** A conversa da tela retrô (docs/design/briefing-tela.md, §3.5), em funções puras: as falas e as
 * linhas do sistema a partir da linha do tempo, quem está na conversa, as menções com `@` e as
 * sugestões. A menção só escolhe o `to` do `say`; quem decide se a fala vale é o kernel. */
import type { EnvelopeV1, EventLabel, ObserverState } from "@campsverso/contracts";

import { articleOf, castName, choiceName, ofName, theName } from "../locale.ts";
import { globalStorage, NOTED, phoneName } from "../notes.ts";
import { ticketsOf } from "../panels/office.ts";
import { OPEN } from "../hand.ts";
import { clockText } from "../simclock.ts";
import { describe } from "../timeline.ts";
import { handsName } from "../workshop.ts";

const SPOKE = "campsverso.avatar.spoke.v1";
const ROBOT_CALLED = "campsverso.workshop.robot_called.v1";
// Os marcos da sessão do dev na oficina (ADR-0089): o começo, os testes e o fim, e não cada passo.
const STEP = "campsverso.workshop.step.v2";
const FINISHED = "campsverso.workshop.session_finished.v1";
const TESTS = /pytest|\btests?\b/i;
// Os fatos que viram uma linha do sistema na conversa: o quadro, o PR, a convocação e os robôs.
// Os fatos do quadro, da convocação, da luz e da mão levantada (o M29), em qualquer versão: o
// `ticket.returned.v2` (ADR-0092) entra como o v1 dos dias antigos.
// A reflexão e a pausa pedida (o M32) também; a sessão aberta e fechada, não: seriam muitas linhas.
const SYSTEM = /^campsverso\.office\.((ticket|staff|light|hand|visit|reflection)\.[a-z_]+|session\.pause_requested|meeting\.(called|closed)|question\.(raised|answered)|project\.(requested|specified|opened|plan_proposed|planned|adjusted|archived))\.v\d+$/;
const LIGHT = "campsverso.office.light.switched.v1";
// A mão levantada: quem levantou é o dev do fato, e não um `by`.
const HAND = /^campsverso\.office\.hand\.[a-z_]+\.v\d+$/;
const HAND_RAISED = "campsverso.office.hand.raised.v1";
// A pergunta e a resposta da mão viram falas (o M29, o passo 7b); a mão vencida segue do sistema.
const HAND_ANSWERED = "campsverso.office.hand.answered.v1";
const HAND_EXPIRED = "campsverso.office.hand.expired.v1";
// A fala na reunião (o M37, ADR-0108) é uma fala como as outras; a pergunta ao proprietário, os
// limites e o plano são linhas do sistema.
const MEETING_SAID = "campsverso.office.meeting.said.v1";
const QUESTION_RAISED = "campsverso.office.question.raised.v1";
// Os fatos da reunião e do plano que não têm quem: a frase começa por eles.
const NOBODY = /^campsverso\.office\.(meeting\.[a-z_]+|project\.plan_proposed)\.v\d+$/;
// A visita pelo telefone (o M29, o passo 5): a que acaba sem o `/fechar` não tem quem a fechou.
const VISIT_CLOSED = "campsverso.office.visit.closed.v1";

/** Quem está na conversa: os avatares na sala, menos quem joga. */
export interface Person {
  readonly id: string;
  readonly name: string;
  readonly role: string;
  /** LLM, script ou você. */
  readonly controller: string;
}

const ROLE_ORDER = ["dev", "vigia", "gerente"];


// A convocação e a mão: "o dev" vira o nome dele ("a mão do pedido 2 venceu: o Kenji segue...").
const STAFF = /^campsverso\.office\.(staff|hand)\.[a-z_]+\.v\d+$/;

/** A convocação com o nome do dev (ADR-0093: com dois devs, "o dev" não diz qual): "dispensou o
 * Kenji"; e a dispensa pelo próprio dev, que foi para casa depois de combinar na conversa. */
function staffLine(state: ObserverState, event: EnvelopeV1, text: string | undefined): string | undefined {
  if (text === undefined || !STAFF.test(event.type)) {
    return text;
  }
  const data = event.data as { avatar_id?: unknown; by?: unknown };
  const dev = typeof data.avatar_id === "string" ? nameOf(state, data.avatar_id) : undefined;
  if (dev === undefined) {
    return text;
  }
  if (event.type.endsWith(".dismissed.v1") && data.by === data.avatar_id) {
    return "foi para casa";
  }
  const id = data.avatar_id as string;
  return text
    .replace(/\bo dev convocado\b/g, `${theName(id, dev)} convocad${articleOf(id)}`)
    .replace(/\bdo dev\b/g, ofName(id, dev))
    .replace(/\bo dev\b/g, theName(id, dev));
}
export function peopleOf(state: ObserverState, me: string): Person[] {
  return Object.entries(state.entities)
    .filter(([id, e]) => id !== me && e?.kind === "avatar" && e.position !== undefined)
    .map(([id, e]) => {
      const papel = e?.attributes.papel;
      const type = state.controllers[id]?.type;
      return {
        id,
        name: e?.display_name ?? castName(id),
        role: typeof papel === "string" ? papel : "",
        controller: type === "llm" ? "LLM" : type === "human" ? "humano" : "script",
      };
    })
    .sort((a, b) => rank(a.role) - rank(b.role) || (a.id < b.id ? -1 : 1));
}

function rank(role: string): number {
  const i = ROLE_ORDER.indexOf(role);
  return i === -1 ? ROLE_ORDER.length : i;
}

/** O nome na frase: o dev pelo nome ("o Camps"), os outros pelo papel ("o vigia"). */
function inLine(person: Person): string {
  return person.role === "dev" || person.role === "" ? theName(person.id, person.name) : `o ${person.name.toLowerCase()}`;
}

/** "o Camps e o vigia", "o Camps", ou ninguém. */
export function peopleLine(people: readonly Person[]): string {
  const names = people.map(inLine);
  if (names.length === 0) {
    return "ninguém na sala";
  }
  const last = names.pop() ?? "";
  return names.length === 0 ? last : `${names.join(", ")} e ${last}`;
}

/** O papel e o controle na sugestão: "o dev · LLM". */
export function personTag(person: Person): string {
  return `${person.role === "" ? "na sala" : `o ${person.role}`} · ${person.controller}`;
}

const MENTION = /@([\p{L}\p{N}_-]+)/gu;

function same(a: string, b: string): boolean {
  return a.localeCompare(b, "pt-BR", { sensitivity: "base" }) === 0;
}

/** A primeira menção de quem está na conversa vira o `to` da fala; quem joga não está na lista. */
export function mentionTarget(text: string, people: readonly Person[]): string | undefined {
  for (const match of text.matchAll(MENTION)) {
    const word = match[1] ?? "";
    const found = people.find((p) => same(p.name, word) || same(p.id, word));
    if (found !== undefined) {
      return found.id;
    }
  }
  return undefined;
}

/** O pedaço depois do `@` que se está escrevendo agora, no fim do texto; sem `@` no fim, nada. */
export function mentionQuery(text: string): string | undefined {
  const match = /(?:^|\s)@([\p{L}\p{N}_-]*)$/u.exec(text);
  return match?.[1];
}

function fold(text: string): string {
  return text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
}

/** As sugestões: quem está na conversa, pelo começo do nome. */
export function suggestionsOf(query: string, people: readonly Person[]): Person[] {
  const want = fold(query);
  return people.filter((p) => fold(p.name).startsWith(want) || fold(p.id).startsWith(want));
}

/** Troca o `@pedaço` do fim pela menção inteira, com um espaço depois. */
export function completeMention(text: string, person: Person): string {
  return text.replace(/@([\p{L}\p{N}_-]*)$/u, `@${person.name} `);
}

/** O texto em pedaços, com as menções separadas, para a fala as mostrar como pílulas. */
export function splitMentions(text: string): { readonly text: string; readonly mention: boolean }[] {
  const parts: { text: string; mention: boolean }[] = [];
  let at = 0;
  for (const match of text.matchAll(MENTION)) {
    const start = match.index;
    if (start > at) {
      parts.push({ text: text.slice(at, start), mention: false });
    }
    parts.push({ text: match[0], mention: true });
    at = start + match[0].length;
  }
  if (at < text.length) {
    parts.push({ text: text.slice(at), mention: false });
  }
  return parts;
}

/** Uma linha do registro: uma fala, ou um fato do quadro, do PR ou da bancada. A pergunta da mão
 * é uma fala do dev com o número do pedido (`hand`), para a tela a marcar. */
export type TalkLine =
  | {
      readonly kind: "speech";
      readonly id: string;
      readonly who: string;
      readonly name: string;
      readonly text: string;
      readonly mine: boolean;
      readonly time: string;
      /** A pergunta ou a resposta de uma mão (o M29): o número do pedido. */
      readonly hand?: number;
      /** Na resposta da mão, o dev que perguntou: a quem ela vai (6/dez). */
      readonly to?: string;
    }
  | { readonly kind: "system"; readonly id: string; readonly text: string; readonly time: string };

function nameOf(state: ObserverState, id: unknown): string | undefined {
  if (typeof id !== "string") {
    return undefined;
  }
  return state.entities[id]?.display_name ?? castName(id);
}

/** O robô pelo nome em minúsculas: "o testador". */
function robotName(state: ObserverState, id: unknown): string {
  const name = nameOf(state, id) ?? "robô";
  return `o ${name.toLowerCase()}`;
}

/** O número do pedido pela ficha, ou pelo id ("pedido-002" é o 2). */
function ticketNumber(state: ObserverState, ticketId: unknown): string {
  const ticket = ticketsOf(state).find((t) => t.id === ticketId);
  if (ticket !== undefined) {
    return String(ticket.number);
  }
  const digits = /(\d+)$/.exec(String(ticketId))?.[1];
  return digits === undefined ? String(ticketId) : String(Number(digits));
}

/** Quantos fatos da conversa a tela guarda, à parte da linha do tempo. */
export const TALK_LIMIT = 400;

function testStep(data: Record<string, unknown>): boolean {
  return data.tool === "rodar_testes" || (data.tool === "Bash" && typeof data.summary === "string" && TESTS.test(data.summary));
}

/** O dev perguntou ao FOS 9000, da mesa dele (o M36): o nome da ferramenta muda com as mãos. */
function askedFos(data: Record<string, unknown>): boolean {
  return typeof data.tool === "string" && data.tool.endsWith("perguntar_ao_fos");
}

/** A conversa à parte da linha do tempo (o M29, o passo 7b): só os fatos que viram linha, até
 * `limit`. A linha do tempo leva os passos, os andares e o resto, e a pergunta do dev sumia dela
 * com os fatos novos. Os passos da oficina entram só como marcos: o primeiro de uma sessão (o
 * primeiro de um pedido, para cada dev, na ordem dos fatos), os testes e as perguntas ao FOS. */
export class TalkLog {
  private kept: EnvelopeV1[] = [];
  private readonly ids = new Set<string>();
  private readonly open = new Map<string, unknown>();
  private readonly firsts = new Set<string>();
  private readonly limit: number;

  constructor(limit = TALK_LIMIT) {
    this.limit = limit;
  }

  /** Uma conversa montada de uma lista de fatos de uma vez, sem limite: a dos testes. */
  static of(events: readonly EnvelopeV1[]): TalkLog {
    return new TalkLog(Number.POSITIVE_INFINITY).add(events);
  }

  get events(): readonly EnvelopeV1[] {
    return this.kept;
  }

  /** Os passos que abrem uma sessão. */
  get starts(): ReadonlySet<string> {
    return this.firsts;
  }

  /** A chegada (o welcome): a conversa recomeça dos fatos que o gateway mandou. */
  reset(events: readonly EnvelopeV1[]): this {
    this.kept = [];
    this.ids.clear();
    this.open.clear();
    this.firsts.clear();
    return this.add(events);
  }

  add(events: readonly EnvelopeV1[]): this {
    for (const event of events) {
      if (!this.ids.has(event.id) && this.keeps(event)) {
        this.kept.push(event);
        this.ids.add(event.id);
      }
    }
    if (this.kept.length > this.limit) {
      for (const event of this.kept.splice(0, this.kept.length - this.limit)) {
        this.ids.delete(event.id);
        this.firsts.delete(event.id);
      }
    }
    return this;
  }

  private keeps(event: EnvelopeV1): boolean {
    const data = event.data as Record<string, unknown>;
    if (event.type === STEP) {
      if (typeof data.avatar_id !== "string") {
        return false;
      }
      if (this.open.get(data.avatar_id) !== data.ticket_id) {
        this.open.set(data.avatar_id, data.ticket_id);
        this.firsts.add(event.id);
        return true;
      }
      return testStep(data) || askedFos(data);
    }
    if (event.type === FINISHED) {
      if (typeof data.avatar_id === "string") {
        this.open.delete(data.avatar_id);
      }
      return true;
    }
    return event.type === SPOKE || event.type === MEETING_SAID || event.type === NOTED || event.type === ROBOT_CALLED || SYSTEM.test(event.type);
  }
}

function money(value: unknown): string | undefined {
  return typeof value === "number" ? `US$ ${value.toFixed(2).replace(".", ",")}` : undefined;
}

/** A linha de um passo que vira marco: o primeiro da sessão, os testes e as perguntas ao FOS; os
 * outros, nenhuma. */
function stepLine(state: ObserverState, data: Record<string, unknown>, first: boolean): string | undefined {
  const who = nameOf(state, data.avatar_id) ?? "O dev";
  if (first) {
    const hands = handsName(typeof data.harness === "string" ? data.harness : undefined, (id) => choiceName("hands", id));
    const model = typeof data.model === "string" ? ` (${choiceName("models", data.model)})` : "";
    return `${who} começou a programar o pedido ${ticketNumber(state, data.ticket_id)}: ${hands}${model}`;
  }
  const summary = typeof data.summary === "string" ? data.summary : "";
  if (askedFos(data)) {
    return `${who} perguntou ao FOS 9000${data.ok === true ? "" : ", e ele não respondeu"}`;
  }
  if (data.tool === "rodar_testes") {
    return `${who} rodou os testes: ${summary.split(": ").slice(1).join(": ") || (data.ok === true ? "passaram" : "falharam")}`;
  }
  if (testStep(data)) {
    // O Bash que roda os testes diz só se passaram ou falharam.
    return `${who} rodou os testes: ${data.ok === true ? "passaram" : "falharam"}`;
  }
  return undefined;
}

/** O fim da sessão: o motivo, as voltas, o custo e o tempo. */
function finishedLine(state: ObserverState, data: Record<string, unknown>): string {
  const who = nameOf(state, data.avatar_id) ?? "O dev";
  const parts = [String(data.reason), `${String(data.turns)} voltas`];
  const cost = money(data.cost_usd);
  if (cost !== undefined) {
    parts.push(cost);
  }
  if (typeof data.duration_ms === "number") {
    parts.push(`${(data.duration_ms / 60000).toFixed(1).replace(".", ",")} min`);
  }
  return `${who} terminou a sessão do pedido ${ticketNumber(state, data.ticket_id)}: ${parts.join(", ")}`;
}

/** A pergunta do dev, como ele a escreveu, com a marca da mão e o pedido. */
function questionLine(state: ObserverState, event: EnvelopeV1, me: string): TalkLine {
  const data = event.data as { avatar_id?: unknown; question?: unknown; ticket_number?: unknown };
  const who = typeof data.avatar_id === "string" ? data.avatar_id : "";
  return {
    kind: "speech",
    id: event.id,
    who,
    name: nameOf(state, who) ?? who,
    text: typeof data.question === "string" ? data.question : "",
    mine: who === me,
    time: typeof event.tick === "number" ? clockText(state, event.tick).slice(0, 5) : "",
    hand: typeof data.ticket_number === "number" ? data.ticket_number : 0,
  };
}

/** As últimas `limit` linhas da conversa, da mais antiga para a mais nova. */
export function linesOf(
  talk: TalkLog | readonly EnvelopeV1[],
  state: ObserverState,
  me: string,
  labels: readonly EventLabel[],
  limit = 80,
): TalkLine[] {
  const lines: TalkLine[] = [];
  const log = talk instanceof TalkLog ? talk : TalkLog.of(talk);
  const timeline = log.events;
  const starts = log.starts;
  // A pergunta ainda aberta está na fila das mãos, e não aqui; depois, ela entra logo antes do que a
  // fechou, a resposta ou o vencimento (briefing-tela-6.md, §4).
  const asked = new Map<unknown, TalkLine>();
  const closing = new Map<unknown, string>();
  for (const event of timeline) {
    const id = (event.data as Record<string, unknown>).hand_id;
    if (event.type === HAND_RAISED) {
      asked.set(id, questionLine(state, event, me));
    } else if ((event.type === HAND_ANSWERED || event.type === HAND_EXPIRED) && !closing.has(id)) {
      closing.set(id, event.id);
    }
  }
  for (let i = timeline.length - 1; i >= 0 && lines.length < limit; i--) {
    const event = timeline[i];
    if (event === undefined) {
      continue;
    }
    const data = event.data as Record<string, unknown>;
    const time = typeof event.tick === "number" ? clockText(state, event.tick).slice(0, 5) : "";
    if (event.type === NOTED && typeof data.by === "string" && typeof data.text === "string") {
      // O recado do telefone (o M29, o passo 5): a fala de quem leva o telefone, marcada.
      lines.push({ kind: "speech", id: event.id, who: data.by, name: phoneName(state, data.by), text: data.text, mine: data.by === me, time });
    } else if ((event.type === SPOKE || event.type === MEETING_SAID) && typeof data.avatar_id === "string" && typeof data.text === "string") {
      lines.push({
        kind: "speech",
        id: event.id,
        who: data.avatar_id,
        name: nameOf(state, data.avatar_id) ?? data.avatar_id,
        text: data.text,
        mine: data.avatar_id === me,
        time,
      });
    } else if (event.type === HAND_RAISED) {
      const id = data.hand_id;
      if (!closing.has(id) && !(typeof id === "string" && state.entities[id]?.attributes.estado === OPEN)) {
        lines.push(questionLine(state, event, me));
      }
    } else if (event.type === HAND_ANSWERED && typeof data.by === "string" && typeof data.answer === "string") {
      // A resposta é a fala de quem leva o gerente: pelo telefone, marcada como o recado; pela
      // mente do gerente (o M29, o passo 8), marcada como dela, e nunca como do humano.
      const controller = data.controller as { type?: unknown } | undefined;
      const byMind = data.channel !== "phone" && controller?.type === "llm";
      const plain = nameOf(state, data.by) ?? data.by;
      const name = data.channel === "phone" ? phoneName(state, data.by) : byMind ? `${plain} (mente)` : plain;
      // E diz a quem vai, com o pedido, como a pergunta (o print de 6/dez: com três mãos abertas, a
      // resposta solta não dizia de quem era a pergunta).
      const hand = typeof data.ticket_number === "number" ? { hand: data.ticket_number } : {};
      const to = typeof data.avatar_id === "string" ? { to: nameOf(state, data.avatar_id) ?? data.avatar_id } : {};
      lines.push({ kind: "speech", id: event.id, who: data.by, name, text: data.answer, mine: data.by === me && !byMind, time, ...hand, ...to });
    } else if (event.type === STEP) {
      const text = stepLine(state, data, starts.has(event.id));
      if (text !== undefined) {
        lines.push({ kind: "system", id: event.id, text, time });
      }
    } else if (event.type === FINISHED) {
      lines.push({ kind: "system", id: event.id, text: finishedLine(state, data), time });
    } else if (event.type === ROBOT_CALLED) {
      // "chamando o robô ...: saída 0" não diz nada a quem lê; o resumo do testador, sim.
      const said = typeof data.summary === "string" && !data.summary.startsWith("chamando o robô") ? data.summary : "";
      const summary = said !== "" ? `: ${said}` : "";
      lines.push({ kind: "system", id: event.id, text: `${robotName(state, data.robot_id)} ${data.ok === true ? "passou" : "falhou"}${summary}`, time });
    } else if (SYSTEM.test(event.type)) {
      const text = staffLine(state, event, describe(event, labels));
      if (text !== undefined) {
        // A luz que o temporizador do prédio acende ou apaga não tem quem (ADR-0088); a mão vencida
        // também não, e a frase começa por ela: "A mão do pedido 2 venceu".
        const ended = event.type === VISIT_CLOSED && data.reason !== "fechado";
        const who = ended ? undefined : (data.by ?? data.author ?? data.dev ?? (event.type === QUESTION_RAISED ? data.avatar_id : undefined));
        const actor = nameOf(state, who) ?? (event.type === LIGHT ? "O temporizador" : undefined);
        const alone = HAND.test(event.type) || NOBODY.test(event.type) || ended ? text.charAt(0).toUpperCase() + text.slice(1) : text;
        lines.push({ kind: "system", id: event.id, text: actor === undefined ? alone : `${actor} ${text}`, time });
      }
    }
    const question = closing.get(data.hand_id) === event.id ? asked.get(data.hand_id) : undefined;
    if (question !== undefined) {
      lines.push(question); // a lista se monta de trás para a frente: a pergunta fica em cima
    }
  }
  return lines.reverse();
}

/** As falas que chegaram depois da última linha lida, e a primeira delas, onde entra o "novas". A
 * minha fala não conta, nem a pergunta de uma mão, que tem o número dela. Se a última lida não está
 * mais na conversa, tudo o que está nela veio depois. */
export function unreadOf(lines: readonly TalkLine[], seen: string): { readonly count: number; readonly first: string | undefined } {
  const fresh = lines.slice(lines.findIndex((line) => line.id === seen) + 1);
  const said = fresh.filter((line) => line.kind === "speech" && !line.mine && (line.hand === undefined || line.to !== undefined));
  return { count: said.length, first: said[0]?.id };
}

/** A última linha que esta pessoa leu, por mundo, no navegador, como os recados lidos. */
export class SeenTalk {
  private readonly key: string;
  private readonly storage: Pick<Storage, "getItem" | "setItem"> | undefined;
  private last: string | undefined;

  constructor(worldid: string, storage: Pick<Storage, "getItem" | "setItem"> | undefined = globalStorage()) {
    this.key = `campsverso.conversa-lida.${worldid}`;
    this.storage = storage;
    try {
      this.last = storage?.getItem(this.key) ?? undefined;
    } catch {
      this.last = undefined;
    }
  }

  /** O id da última linha lida; nada na primeira visita a este mundo. */
  get id(): string | undefined {
    return this.last;
  }

  /** Leu até o fim destas linhas. */
  see(lines: readonly TalkLine[]): void {
    const last = lines.at(-1)?.id ?? this.last ?? "";
    if (last === this.last) {
      return;
    }
    this.last = last;
    try {
      this.storage?.setItem(this.key, last);
    } catch {
      // sem armazenamento, vale até recarregar
    }
  }
}

/** O que o quadrado da conversa conta: as mãos, os recados do telefone e as falas novas. */
export interface TalkCounts {
  readonly hands: number;
  /** As mãos esperam por quem olha: só com o gerente assumido. */
  readonly waiting: boolean;
  readonly notes: number;
  readonly speeches: number;
}

/** "Conversa: 3 mãos esperam você, 1 recado, 1 fala nova". */
export function countsLabel(counts: TalkCounts): string {
  const some = (n: number, one: string, many: string): string[] => (n === 0 ? [] : [`${String(n)} ${n === 1 ? one : many}`]);
  const parts = [
    ...(counts.waiting ? some(counts.hands, "mão espera você", "mãos esperam você") : some(counts.hands, "mão levantada", "mãos levantadas")),
    ...some(counts.notes, "recado", "recados"),
    ...some(counts.speeches, "fala nova", "falas novas"),
  ];
  return `Conversa: ${parts.length === 0 ? "nada novo" : parts.join(", ")}`;
}

/** Uma pergunta longa esconde as falas: passou de 360 letras, ou de menos, com mais cartões na fila. */
export function hidesTalk(question: string | undefined, cards: number): boolean {
  return question !== undefined && question.length > Math.max(120, 360 - 80 * (cards - 1));
}
