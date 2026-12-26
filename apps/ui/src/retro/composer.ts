/** O campo de falar, com as menções e as sugestões do `@`: o mesmo no pé da conversa e na caixa sobre
 * o gerente (docs/design/briefing-tela-6.md, §4). Ele só escreve e escolhe a quem vai; quem manda a
 * fala é a tela, e quem decide se ela vale é o kernel. */
import { el } from "../dom.ts";
import { SPEECH_MAX } from "../panels/office.ts";
import { faceOf } from "./bits.ts";
import type { FaceCache } from "./faces.ts";
import { PHONE } from "./layout.ts";
import { completeMention, mentionQuery, mentionTarget, personTag, suggestionsOf, type Person } from "./talk.ts";

export interface ComposerOptions {
  /** O começo dos ids das sugestões: há dois campos na mesma página. */
  readonly id: string;
  readonly send: (text: string, to: string | undefined) => void;
  /** O Esc, com as sugestões já fechadas. */
  readonly escape: () => void;
  /** O texto mudou, por quem escreve ou por uma menção escolhida. */
  readonly changed?: () => void;
}

export class Composer {
  readonly field = el("textarea", { className: "retro-talk-field" });
  readonly at = el("button", { className: "retro-button retro-talk-at" }, "@");
  readonly list = el("ul", { className: "retro-suggest" });
  private readonly faces: FaceCache;
  private readonly options: ComposerOptions;
  private people: readonly Person[] = [];
  private enabled = false;
  private found: Person[] = [];
  private active = 0;

  constructor(faces: FaceCache, options: ComposerOptions) {
    this.faces = faces;
    this.options = options;
    this.list.id = `${options.id}-suggest`;
    this.list.setAttribute("role", "listbox");
    this.list.setAttribute("aria-label", "Chamar quem precisa responder");
    this.list.hidden = true;
    this.field.maxLength = SPEECH_MAX;
    this.field.rows = 1;
    this.field.setAttribute("aria-label", "Falar");
    this.field.setAttribute("aria-autocomplete", "list");
    this.field.setAttribute("aria-controls", this.list.id);
    this.field.setAttribute("aria-expanded", "false");
    this.at.type = "button";
    this.at.setAttribute("aria-label", "Chamar alguém com @");
    this.at.addEventListener("click", () => {
      const value = this.field.value;
      this.field.value = value === "" || value.endsWith(" ") ? `${value}@` : `${value} @`;
      this.field.focus();
      this.refresh();
    });
    this.field.addEventListener("input", () => { this.refresh(); });
    this.field.addEventListener("blur", () => { this.close(); });
    this.field.addEventListener("keydown", (event) => {
      event.stopPropagation(); // o teclado anda com o avatar: aqui ele escreve
      this.key(event);
    });
  }

  get text(): string {
    return this.field.value.trim();
  }

  /** Quem o texto chama: a primeira menção de quem está na sala. */
  get target(): string | undefined {
    return mentionTarget(this.field.value, this.people);
  }

  update(enabled: boolean, people: readonly Person[]): void {
    this.people = people;
    if (enabled !== this.enabled || this.field.placeholder === "") {
      this.enabled = enabled;
      this.field.disabled = !enabled;
      this.at.disabled = !enabled;
      this.field.placeholder = enabled ? (matchMedia(PHONE).matches ? "Escreva uma fala" : "Escreva @ para chamar quem precisa responder") : "Assuma o gerente para falar";
      this.refresh();
    }
  }

  submit(): void {
    const text = this.text.replace(/\s*\n\s*/g, " "); // uma fala é uma linha só
    if (text === "" || !this.enabled) {
      return;
    }
    this.field.value = "";
    this.options.send(text, mentionTarget(text, this.people));
    this.refresh();
  }

  private key(event: KeyboardEvent): void {
    if (event.isComposing) {
      return; // o Enter que fecha um acento não manda a fala
    }
    const open = !this.list.hidden && this.found.length > 0;
    if (open && (event.key === "ArrowDown" || event.key === "ArrowUp")) {
      event.preventDefault();
      const step = event.key === "ArrowDown" ? 1 : -1;
      this.active = (this.active + step + this.found.length) % this.found.length;
      this.paint();
    } else if (open && (event.key === "Enter" || event.key === "Tab")) {
      event.preventDefault();
      this.choose(this.found[this.active]);
    } else if (event.key === "Escape") {
      event.preventDefault();
      if (open) {
        this.close();
      } else {
        this.options.escape();
      }
    } else if (event.key === "Enter") {
      event.preventDefault();
      this.submit();
    }
  }

  private refresh(): void {
    const query = this.enabled ? mentionQuery(this.field.value) : undefined;
    this.found = query === undefined ? [] : suggestionsOf(query, this.people);
    this.active = Math.min(this.active, Math.max(0, this.found.length - 1));
    this.paint();
    this.options.changed?.();
  }

  private paint(): void {
    const open = this.found.length > 0;
    this.list.hidden = !open;
    this.field.setAttribute("aria-expanded", open ? "true" : "false");
    if (!open) {
      this.field.removeAttribute("aria-activedescendant");
      this.list.replaceChildren();
      return;
    }
    const itemId = (person: Person): string => `${this.list.id}-${person.id}`;
    const items = this.found.map((person, i) => {
      const item = el(
        "li",
        { className: "retro-suggest-item" },
        faceOf(this.faces, person.id, person.name),
        el("span", {}, el("b", {}, `@${person.name}`), el("span", { className: "retro-suggest-tag" }, personTag(person))),
      );
      item.id = itemId(person);
      item.setAttribute("role", "option");
      item.setAttribute("aria-selected", i === this.active ? "true" : "false");
      item.addEventListener("mousedown", (event) => { event.preventDefault(); }); // o foco fica no campo
      item.addEventListener("click", () => { this.choose(person); });
      return item;
    });
    const title = el("li", { className: "retro-suggest-title" }, "Chamar quem precisa responder");
    title.setAttribute("role", "presentation");
    this.list.replaceChildren(title, ...items);
    const current = this.found[this.active];
    if (current !== undefined) {
      this.field.setAttribute("aria-activedescendant", itemId(current));
    }
  }

  private choose(person: Person | undefined): void {
    if (person === undefined) {
      return;
    }
    this.field.value = completeMention(this.field.value, person);
    this.close();
    this.options.changed?.();
  }

  private close(): void {
    this.found = [];
    this.paint();
  }
}
