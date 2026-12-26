/** A caixa do "Falar", sobre a cabeça do gerente (docs/design/briefing-tela-6.md, §4): o texto, para
 * quem ele vai, o Enter que manda e o Esc que fecha. Ela só existe com o gerente assumido, e andar a
 * fecha; o texto fica guardado para a próxima vez. */
import { el } from "../dom.ts";
import { theName } from "../locale.ts";
import { SPEECH_MAX } from "../panels/office.ts";
import { plainButton } from "./bits.ts";
import { Composer } from "./composer.ts";
import type { FaceCache } from "./faces.ts";
import type { Person } from "./talk.ts";

/** O vão entre a caixa e a cabeça (ou os pés), e o que ela guarda das bordas da sala. */
const GAP = 13;
const EDGE = 8;
/** A seta não chega ao canto arredondado da caixa. */
const ARROW_EDGE = 18;
/** Quanto o gerente anda, em casas, até a caixa fechar. */
const WALKED = 0.25;

interface Size {
  readonly width: number;
  readonly height: number;
}

/** O gerente na tela do monitor, em pixels dela: o meio, o alto da cabeça e a sola dos pés. */
export interface Standing {
  readonly x: number;
  readonly head: number;
  readonly feet: number;
}

export interface Place {
  readonly left: number;
  readonly top: number;
  readonly below: boolean;
  /** Onde a seta aponta, a partir da borda esquerda da caixa. */
  readonly arrow: number;
}

function within(value: number, low: number, high: number): number {
  return Math.max(low, Math.min(value, Math.max(low, high)));
}

/** Em cima da cabeça; sem lugar em cima, embaixo dos pés; sempre dentro da sala. */
export function placeSpeak(at: Standing, box: Size, screen: Size): Place {
  const above = at.head - GAP - box.height;
  const below = above < EDGE;
  const left = within(at.x - box.width / 2, EDGE, screen.width - box.width - EDGE);
  return {
    left,
    top: within(below ? at.feet + GAP : above, EDGE, screen.height - box.height - EDGE),
    below,
    arrow: within(at.x - left, ARROW_EDGE, box.width - ARROW_EDGE),
  };
}

export interface SpeakInput {
  readonly people: readonly Person[];
  /** Para quem vai a fala sem o `@`: o primeiro dev presente. */
  readonly to: Person | undefined;
}

export class SpeakBox {
  readonly element: HTMLElement;
  private readonly composer: Composer;
  private readonly to = el("span", { className: "speak-to" });
  private readonly count = el("span", { className: "speak-count" });
  private input: SpeakInput = { people: [], to: undefined };
  private returnTo: HTMLElement | undefined;
  private stood: { readonly x: number; readonly y: number } | undefined;

  constructor(faces: FaceCache, send: (text: string, to: string | undefined) => void) {
    this.composer = new Composer(faces, {
      id: "falar",
      send: (text, to) => {
        send(text, to);
        this.close(); // a fala aparece no balão, no lugar da caixa
      },
      escape: () => { this.close(); },
      changed: () => { this.paint(); },
    });
    this.composer.field.rows = 2;
    const keys = el("span", { className: "speak-keys" }, el("kbd", { className: "retro-key" }, "Enter"), "manda", el("kbd", { className: "retro-key" }, "Esc"), "fecha");
    // No toque não há Enter nem Esc à mão: a caixa ganha os dois botões (o CSS troca um pelo outro).
    const close = plainButton("✕", "speak-close", () => { this.close(); });
    close.setAttribute("aria-label", "Fechar a caixa");
    const submit = plainButton("Mandar", "speak-send", () => { this.composer.submit(); });
    this.element = el(
      "section",
      { className: "retro-speak" },
      this.composer.field,
      this.composer.list,
      el("div", { className: "speak-foot" }, this.composer.at, this.to, this.count, keys, close, submit),
      el("i", { className: "speak-arrow" }),
    );
    this.element.setAttribute("role", "dialog");
    this.element.setAttribute("aria-label", "Falar com quem está na sala");
    this.element.hidden = true;
    // O canvas do mapa engole o clique, e o foco ficaria no texto: clicar fora da caixa o tira dali.
    document.addEventListener(
      "pointerdown",
      (event) => {
        if (this.isOpen && !(event.target instanceof Node && this.element.contains(event.target))) {
          this.composer.field.blur();
        }
      },
      { capture: true },
    );
  }

  get isOpen(): boolean {
    return !this.element.hidden;
  }

  open(input: SpeakInput): void {
    if (!this.isOpen) {
      const active = document.activeElement;
      this.returnTo = active instanceof HTMLElement && active !== document.body ? active : undefined;
      this.stood = undefined;
      this.element.hidden = false;
    }
    this.update(input);
    this.composer.field.focus();
  }

  close(): void {
    if (!this.isOpen) {
      return;
    }
    const inside = this.element.contains(document.activeElement);
    this.element.hidden = true;
    if (inside) {
      this.composer.field.blur(); // sem isto, a próxima tecla ainda cairia no campo escondido
      this.returnTo?.focus();
    }
  }

  update(input: SpeakInput): void {
    this.input = input;
    this.composer.update(true, input.people);
    this.paint();
  }

  /** A cada quadro: a caixa acompanha a câmera, e fecha quando a pessoa manda o gerente andar. O
   * clique no mapa tira o foco do texto; com o foco ainda nele, a caixa vai junto (o gerente chega ao
   * lugar dele, ou termina a fila): fechada no meio de uma palavra, as letras virariam comandos. */
  follow(tile: { readonly x: number; readonly y: number }, at: Standing, screen: Size): void {
    const stood = this.stood;
    if (stood === undefined || this.element.contains(document.activeElement)) {
      this.stood = { x: tile.x, y: tile.y };
    } else if (Math.hypot(tile.x - stood.x, tile.y - stood.y) > WALKED) {
      this.close();
      return;
    }
    const place = placeSpeak(at, { width: this.element.offsetWidth, height: this.element.offsetHeight }, screen);
    this.element.classList.toggle("below", place.below);
    this.element.style.left = `${String(Math.round(place.left))}px`;
    this.element.style.top = `${String(Math.round(place.top))}px`;
    this.element.style.setProperty("--seta", `${String(Math.round(place.arrow))}px`);
  }

  private paint(): void {
    const target = this.composer.target;
    const person = this.input.people.find((one) => one.id === target) ?? this.input.to;
    const to = person === undefined ? "ninguém na sala" : `para ${theName(person.id, person.name)}`;
    if (this.to.textContent !== to) {
      this.to.textContent = to;
    }
    const count = `${String(this.composer.field.value.length)}/${String(SPEECH_MAX)}`;
    if (this.count.textContent !== count) {
      this.count.textContent = count;
    }
  }
}
