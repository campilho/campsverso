/** A fila das mãos levantadas (o M29; ADR-0098): no alto da conversa, a pergunta de cada dev, os
 * botões das opções e o campo da resposta. A fila não decide nada: o botão vira um `answer_hand`, de
 * qualquer lugar da sala, e o kernel confere a opção e o texto. Embaixo das mãos, os recados do
 * telefone (o passo 5), cada um até o "Lido", que só a tela lembra. Sem mão nem recado, ela some.
 *
 * A fila é uma sanfona (docs/design/briefing-tela-6.md, §4): uma mão aberta por vez, a mais antiga
 * primeiro, e as outras numa linha. Depois da resposta, a próxima abre sozinha.
 *
 * Cada mão tem o seu cartão, refeito só quando ela muda: redesenhar a cada estado apagaria o que o
 * gerente está escrevendo. O texto de cada mão fica guardado até a resposta. */
import type { ObserverState } from "@campsverso/contracts";

import { el } from "../dom.ts";
import { ANSWER_MAX, answerParams, handTitle, type HandView } from "../hand.ts";
import type { NoteView } from "../notes.ts";
import { clockText } from "../simclock.ts";
import { faceOf } from "./bits.ts";
import { agoText } from "./cards.ts";
import type { FaceCache } from "./faces.ts";
import { PHONE } from "./layout.ts";
import { phoneIcon } from "./pixels.ts";

export interface RaisedInput {
  readonly state: ObserverState;
  readonly hands: readonly HandView[];
  /** O gerente está com quem joga: só ele responde. */
  readonly manager: boolean;
  /** Os recados do telefone ainda não lidos (o M29, o passo 5). */
  readonly notes?: readonly NoteView[];
  /** O tick mostrado, para o "há 6 min". */
  readonly tick: number;
}

/** Quanto tempo a resposta mandada trava a mão, à espera do fato (ou da recusa). */
const PENDING_MS = 4000;
/** Uma pergunta que passa de umas três linhas: numa janela baixa, ela encolhe e rola por dentro. */
const LONG = 180;

interface Card {
  readonly key: string;
  readonly element: HTMLElement;
  readonly field: HTMLInputElement;
  readonly head: HTMLButtonElement;
  readonly time: HTMLElement;
}

export class RaisedHands {
  readonly element: HTMLElement;
  private readonly list = el("div", { className: "retro-raised-list" });
  private readonly faces: FaceCache;
  private readonly answer: (params: Record<string, unknown>) => void;
  private readonly read: (id: string) => void;
  private readonly escape: () => void;
  private readonly title = el("h3", {}, "Mãos levantadas");
  private readonly count = el("span", { className: "retro-count" });
  private readonly cards = new Map<string, Card>();
  private readonly noteCards = new Map<string, { readonly key: string; readonly element: HTMLElement }>();
  private readonly drafts = new Map<string, string>();
  private readonly sent = new Map<string, number>();
  private shown = "";
  /** A última mão respondida desta tela. */
  private replied = "";
  private last: RaisedInput | undefined;
  /** A mão aberta; `null`, quando a pessoa fechou todas para ver as falas. */
  private openId: string | null | undefined;

  constructor(
    faces: FaceCache,
    answer: (params: Record<string, unknown>) => void,
    read: (id: string) => void = () => undefined,
    escape: () => void = () => undefined,
  ) {
    this.faces = faces;
    this.answer = answer;
    this.read = read;
    this.escape = escape;
    this.element = el("section", { className: "retro-raised" }, el("div", { className: "retro-raised-title" }, this.title, this.count), this.list);
    this.element.setAttribute("aria-label", "Mãos levantadas");
    this.element.hidden = true;
  }

  /** A mão aberta na sanfona, com a pergunta à vista. */
  get openHand(): HandView | undefined {
    return this.last?.hands.find((hand) => hand.id === this.openId);
  }

  /** O painel abriu de novo: a mais antiga volta a ficar aberta. */
  unfold(): void {
    this.openId ??= undefined;
    this.again();
  }

  /** Fecha todas as mãos: as falas voltam. */
  fold(): void {
    this.openId = null;
    this.again();
  }

  private again(): void {
    if (this.last !== undefined) {
      this.render(this.last);
    }
  }

  render(input: RaisedInput): void {
    const before = this.last?.hands ?? [];
    this.last = input;
    const now = Date.now();
    const open = new Set(input.hands.map((hand) => hand.id));
    for (const [id, at] of this.sent) {
      if (now - at >= PENDING_MS || !open.has(id)) {
        this.sent.delete(id);
      }
    }
    // A mão aberta foi respondida ou venceu: abre a que vinha depois dela, ou a mais antiga.
    let follow = false;
    if (input.hands.length === 0) {
      this.openId = undefined;
    } else if (this.openId === undefined || (this.openId !== null && !open.has(this.openId))) {
      const gone = before.findIndex((hand) => hand.id === this.openId);
      // A resposta mandada desliga o cartão, e o foco cai na página: quem respondeu daqui segue na fila.
      const active = document.activeElement;
      follow = gone !== -1 && (this.element.contains(active) || (this.openId === this.replied && active === document.body));
      const next = gone === -1 ? undefined : before.slice(gone + 1).find((hand) => open.has(hand.id));
      this.openId = next?.id ?? input.hands[0]?.id;
    }
    for (const id of [...this.drafts.keys(), ...this.cards.keys()]) {
      if (!open.has(id)) {
        this.drafts.delete(id);
        this.cards.delete(id);
      }
    }
    const elements = input.hands.map((hand) => {
      const pending = this.sent.has(hand.id);
      const unfolded = hand.id === this.openId;
      const key = JSON.stringify([hand, input.manager, pending, unfolded, this.faces.version]);
      const ago = agoText(input.state, hand.tick, input.tick);
      const old = this.cards.get(hand.id);
      if (old?.key === key) {
        if (old.time.textContent !== ago) {
          old.time.textContent = ago; // sem refazer o cartão, que tem o campo
        }
        return old.element;
      }
      const focus = document.activeElement;
      const card = this.card(hand, input.manager, pending, unfolded, key);
      card.time.textContent = ago;
      this.cards.set(hand.id, card);
      if (focus !== null && focus === old?.field && !card.field.disabled) {
        requestAnimationFrame(() => { card.field.focus(); });
      } else if (focus !== null && focus === old?.head) {
        requestAnimationFrame(() => { card.head.focus(); });
      }
      return card.element;
    });
    const notes = input.notes ?? [];
    const kept = new Set(notes.map((note) => note.id));
    for (const id of this.noteCards.keys()) {
      if (!kept.has(id)) {
        this.noteCards.delete(id);
      }
    }
    const noteElements = notes.map((note) => {
      const key = JSON.stringify([note, this.faces.version]);
      const old = this.noteCards.get(note.id);
      if (old?.key === key) {
        return old.element;
      }
      const card = { key, element: this.noteCard(input.state, note) };
      this.noteCards.set(note.id, card);
      return card.element;
    });
    // Só troca a lista quando muda quem está nela: mexer no DOM tira o foco do campo.
    const order = [
      ...input.hands.map((hand) => `${hand.id}:${this.cards.get(hand.id)?.key ?? ""}`),
      ...notes.map((note) => `${note.id}:${this.noteCards.get(note.id)?.key ?? ""}`),
    ].join("\n");
    if (order !== this.shown) {
      this.shown = order;
      this.list.replaceChildren(...elements, ...noteElements);
    }
    this.title.textContent = input.hands.length > 0 ? "Mãos levantadas" : "Recados do telefone";
    this.element.setAttribute("aria-label", this.title.textContent);
    this.count.textContent = String(input.hands.length > 0 ? input.hands.length : notes.length);
    this.element.hidden = input.hands.length === 0 && notes.length === 0;
    if (follow && typeof this.openId === "string") {
      const next = this.openId;
      requestAnimationFrame(() => {
        const card = this.cards.get(next);
        card?.element.scrollIntoView({ block: "nearest" });
        card?.head.focus({ preventScroll: true }); // na linha, e não no campo: o C ainda fecha a conversa
      });
    }
  }

  /** Traz uma mão para a vista, com o foco no campo dela (ou no cartão, para quem não responde). */
  show(id: string): void {
    this.openId = id;
    this.again();
    this.focus(id);
  }

  private focus(id: string): void {
    const card = this.cards.get(id);
    if (card === undefined) {
      return;
    }
    card.element.scrollIntoView({ block: "nearest" });
    if (card.field.disabled) {
      card.element.tabIndex = -1;
      card.element.focus();
    } else {
      card.field.focus();
    }
  }

  /** O recado numa linha: o telefone, o texto, a hora e o "Lido", que o tira da fila. */
  private noteCard(state: ObserverState, note: NoteView): HTMLElement {
    const done = el("button", { className: "retro-button retro-raised-read" }, "Lido");
    done.type = "button";
    done.addEventListener("click", () => { this.read(note.id); });
    const element = el(
      "article",
      { className: "retro-raised-card retro-raised-note" },
      phoneIcon(),
      el("p", {}, el("b", {}, "Recado"), ` · ${note.text}`),
      el("span", { className: "retro-raised-time" }, clockText(state, note.tick).slice(0, 5)),
      done,
    );
    element.dataset.note = note.id;
    element.setAttribute("aria-label", `Recado de ${note.name}`);
    return element;
  }

  private card(hand: HandView, manager: boolean, pending: boolean, unfolded: boolean, key: string): Card {
    const title = handTitle(hand);
    const field = el("input", { className: "retro-raised-field" });
    field.maxLength = ANSWER_MAX;
    field.value = this.drafts.get(hand.id) ?? "";
    field.disabled = !manager || pending;
    field.placeholder = !manager
      ? "Assuma o gerente para responder"
      : hand.options.length > 0 && !matchMedia(PHONE).matches
        ? "Responda em texto, ou comente o botão"
        : "Escreva a resposta";
    field.setAttribute("aria-label", `A resposta: ${title}`);
    const send = (option: number | undefined): void => {
      const params = answerParams(hand, option, field.value);
      if (params === undefined || !manager || this.sent.has(hand.id)) {
        field.focus();
        return;
      }
      this.replied = hand.id;
      this.sent.set(hand.id, Date.now());
      this.drafts.delete(hand.id);
      this.answer(params);
    };
    field.addEventListener("input", () => { this.drafts.set(hand.id, field.value); });
    field.addEventListener("keydown", (event) => {
      event.stopPropagation(); // o teclado anda com o avatar: aqui ele escreve
      if (event.key === "Enter") {
        event.preventDefault();
        send(undefined);
      } else if (event.key === "Escape") {
        event.preventDefault();
        this.escape();
      }
    });
    const options = hand.options.map((option, i) => {
      const node = el("button", { className: "retro-button retro-raised-option" }, option);
      node.type = "button";
      node.disabled = !manager || pending;
      node.addEventListener("click", () => { send(i + 1); });
      return node;
    });
    const reply = el("button", { className: "retro-button primary retro-raised-send" }, "Responder");
    reply.type = "button";
    reply.disabled = !manager || pending;
    reply.addEventListener("click", () => { send(undefined); });
    const time = el("span", { className: "retro-raised-time" });
    const head = el(
      "button",
      { className: "retro-raised-head" },
      faceOf(this.faces, hand.dev, hand.devName),
      el("b", {}, title),
      el("span", { className: "retro-raised-peek" }, unfolded ? "" : hand.question),
      hand.phoned && el("span", { className: "retro-raised-phoned", title: "A pergunta foi ao celular; a resposta vale da tela ou de lá." }, "no celular"),
      time,
    );
    head.type = "button";
    head.setAttribute("aria-expanded", unfolded ? "true" : "false");
    head.addEventListener("click", () => {
      this.openId = this.openId === hand.id ? null : hand.id;
      this.again();
      this.cards.get(hand.id)?.element.scrollIntoView({ block: "nearest" });
    });
    const question = el("p", { className: "retro-raised-question" }, hand.question);
    question.tabIndex = 0; // numa janela baixa, a pergunta longa rola por dentro
    const body = [
      question,
      el(
        "p",
        { className: "retro-raised-fallback" },
        hand.fallback === "" ? "Se ninguém responder, larga o pedido." : `Se ninguém responder: ${hand.fallback}`,
      ),
      options.length > 0 && el("div", { className: "retro-raised-options" }, ...options),
      el("div", { className: "retro-raised-write" }, field, reply),
      pending && el("p", { className: "retro-raised-sent" }, "Resposta enviada…"),
    ];
    const element = el("article", { className: `retro-raised-card${unfolded ? (hand.question.length > LONG ? " long" : "") : " folded"}` }, head, ...(unfolded ? body : []));
    element.dataset.hand = hand.id;
    element.setAttribute("aria-label", title);
    return { key, element, field, head, time };
  }
}
