/** A fila das mãos levantadas (o M29; ADR-0098): no alto da conversa, a pergunta de cada dev, os
 * botões das opções e o campo da resposta. A fila não decide nada: o botão vira um `answer_hand`, de
 * qualquer lugar da sala, e o kernel confere a opção e o texto. Embaixo das mãos, os recados do
 * telefone (o passo 5), cada um até o "Lido", que só a tela lembra. Sem mão nem recado, ela some.
 *
 * Cada mão tem o seu cartão, refeito só quando ela muda: redesenhar a cada estado apagaria o que o
 * gerente está escrevendo. O texto de cada mão fica guardado até a resposta. */
import type { ObserverState } from "@campsverso/contracts";

import { el } from "../dom.ts";
import { ANSWER_MAX, answerParams, handTitle, type HandView } from "../hand.ts";
import type { NoteView } from "../notes.ts";
import { clockText } from "../simclock.ts";
import type { FaceCache } from "./faces.ts";

export interface RaisedInput {
  readonly state: ObserverState;
  readonly hands: readonly HandView[];
  /** O gerente está com quem joga: só ele responde. */
  readonly manager: boolean;
  /** Os recados do telefone ainda não lidos (o M29, o passo 5). */
  readonly notes?: readonly NoteView[];
}

/** Quanto tempo a resposta mandada trava a mão, à espera do fato (ou da recusa). */
const PENDING_MS = 4000;

interface Card {
  readonly key: string;
  readonly element: HTMLElement;
  readonly field: HTMLInputElement;
}

export class RaisedHands {
  readonly element: HTMLElement;
  private readonly list = el("div", { className: "retro-raised-list" });
  private readonly faces: FaceCache;
  private readonly answer: (params: Record<string, unknown>) => void;
  private readonly read: (id: string) => void;
  private readonly title = el("h3", {}, "Mãos levantadas");
  private readonly cards = new Map<string, Card>();
  private readonly noteCards = new Map<string, { readonly key: string; readonly element: HTMLElement }>();
  private readonly drafts = new Map<string, string>();
  private readonly sent = new Map<string, number>();
  private shown = "";

  constructor(faces: FaceCache, answer: (params: Record<string, unknown>) => void, read: (id: string) => void = () => undefined) {
    this.faces = faces;
    this.answer = answer;
    this.read = read;
    this.element = el("section", { className: "retro-raised" }, this.title, this.list);
    this.element.setAttribute("aria-label", "Mãos levantadas");
    this.element.hidden = true;
  }

  render(input: RaisedInput): void {
    const now = Date.now();
    const open = new Set(input.hands.map((hand) => hand.id));
    for (const [id, at] of this.sent) {
      if (now - at >= PENDING_MS || !open.has(id)) {
        this.sent.delete(id);
      }
    }
    for (const id of [...this.drafts.keys(), ...this.cards.keys()]) {
      if (!open.has(id)) {
        this.drafts.delete(id);
        this.cards.delete(id);
      }
    }
    const elements = input.hands.map((hand) => {
      const pending = this.sent.has(hand.id);
      const key = JSON.stringify([hand, input.manager, pending, this.faces.version]);
      const old = this.cards.get(hand.id);
      if (old?.key === key) {
        return old.element;
      }
      const focused = old !== undefined && document.activeElement === old.field;
      const card = this.card(input.state, hand, input.manager, pending, key);
      this.cards.set(hand.id, card);
      if (focused && !card.field.disabled) {
        requestAnimationFrame(() => { card.field.focus(); });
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
    this.element.hidden = input.hands.length === 0 && notes.length === 0;
  }

  /** Traz uma mão para a vista, com o foco no campo dela (ou no cartão, para quem não responde). */
  show(id: string): void {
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

  /** O cartão do recado: quem mandou, a hora, o texto e o "Lido", que o tira da fila. */
  private noteCard(state: ObserverState, note: NoteView): HTMLElement {
    const done = el("button", { className: "retro-button retro-raised-read" }, "Lido");
    done.type = "button";
    done.addEventListener("click", () => { this.read(note.id); });
    const element = el(
      "article",
      { className: "retro-raised-card retro-raised-note" },
      el(
        "header",
        { className: "retro-raised-head" },
        this.face(note.by, note.name),
        el("b", {}, `Recado de ${note.name}`),
        el("span", { className: "retro-raised-time" }, clockText(state, note.tick).slice(0, 5)),
      ),
      el("p", { className: "retro-raised-question" }, note.text),
      el("div", { className: "retro-raised-write" }, done),
    );
    element.dataset.note = note.id;
    element.setAttribute("aria-label", `Recado de ${note.name}`);
    return element;
  }

  private face(id: string, name: string): HTMLElement {
    const url = this.faces.url(id);
    if (url === undefined) {
      return el("span", { className: "retro-face-small empty" });
    }
    const image = el("img", { className: "retro-face-small" });
    image.src = url;
    image.alt = name;
    return image;
  }

  private card(state: ObserverState, hand: HandView, manager: boolean, pending: boolean, key: string): Card {
    const title = handTitle(hand);
    const field = el("input", { className: "retro-raised-field" });
    field.maxLength = ANSWER_MAX;
    field.value = this.drafts.get(hand.id) ?? "";
    field.disabled = !manager || pending;
    field.placeholder = !manager
      ? "Assuma o gerente para responder"
      : hand.options.length > 0
        ? "Responda em texto, ou comente o botão"
        : "Escreva a resposta";
    field.setAttribute("aria-label", `A resposta: ${title}`);
    const send = (option: number | undefined): void => {
      const params = answerParams(hand, option, field.value);
      if (params === undefined || !manager || this.sent.has(hand.id)) {
        field.focus();
        return;
      }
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
    const element = el(
      "article",
      { className: "retro-raised-card" },
      el(
        "header",
        { className: "retro-raised-head" },
        this.face(hand.dev, hand.devName),
        el("b", {}, title),
        hand.phoned && el("span", { className: "retro-raised-phoned", title: "A pergunta foi ao celular; a resposta vale da tela ou de lá." }, "no celular"),
        el("span", { className: "retro-raised-time" }, clockText(state, hand.tick).slice(0, 5)),
      ),
      el("p", { className: "retro-raised-question" }, hand.question),
      el(
        "p",
        { className: "retro-raised-fallback" },
        hand.fallback === "" ? "Se ninguém responder, larga o pedido." : `Se ninguém responder: ${hand.fallback}`,
      ),
      options.length > 0 && el("div", { className: "retro-raised-options" }, ...options),
      el("div", { className: "retro-raised-write" }, field, reply),
      pending && el("p", { className: "retro-raised-sent" }, "Resposta enviada…"),
    );
    element.dataset.hand = hand.id;
    element.setAttribute("aria-label", title);
    return { key, element, field };
  }
}
