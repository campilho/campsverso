/** A janela de soltar o gerente fora do expediente (docs/design/briefing-tela-6.md, §6): o que
 * acontece com cada dev convocado, antes do clique. A regra é a da ADR-0113, do cartucho: sem o
 * gerente, cada um termina o pedido que tem na mão e vai embora. A tela só a conta. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";
import { theName } from "../locale.ts";
import { summonsOf, ticketsOf } from "../panels/office.ts";
import { clockText } from "../simclock.ts";
import { plainButton, swap } from "./bits.ts";
import type { FaceCache } from "./faces.ts";

export interface FarewellLine {
  readonly id: string;
  /** "A Lívia" */
  readonly name: string;
  readonly text: string;
  /** Fica na sala depois que o gerente sai. */
  readonly stays: boolean;
}

/** As convocações que não acabam com a saída do humano: a do telefone e a do projeto. */
const OWN_ORIGINS: Readonly<Record<string, string>> = { telefone: "fica até", projeto: "fica com o projeto, no máximo até" };

/** Uma linha por dev convocado, na sala ou a caminho. A visão do jogador não traz quem está fora:
 * de quem ainda vem pelo telefone ou pelo projeto, ela não sabe a origem. */
export function farewellLines(state: ObserverState, timeline: readonly EnvelopeV1[]): FarewellLine[] {
  const tickets = ticketsOf(state);
  return summonsOf(state, timeline)
    .filter((dev) => dev.summoned)
    .map((dev) => {
      const name = theName(dev.id, dev.name);
      const base = { id: dev.id, name: name.charAt(0).toUpperCase() + name.slice(1) };
      const until = dev.until === undefined ? "--:--" : clockText(state, dev.until).slice(0, 5);
      const own = OWN_ORIGINS[String(state.entities[dev.id]?.attributes.convocado_origem)];
      if (own !== undefined) {
        return { ...base, text: `${own} as ${until}.`, stays: true };
      }
      const ticket = tickets.find((t) => t.state === "fazendo" && t.owner === dev.id);
      if (ticket !== undefined) {
        // Vale também para quem está a caminho: ele chega, termina e vai.
        const verb = dev.present ? "termina" : "ainda vem, termina";
        return { ...base, text: `${verb} o pedido ${String(ticket.number)} e vai embora, no máximo às ${until}.`, stays: true };
      }
      return { ...base, text: dev.present ? "não tem pedido na mão e vai agora." : "estava a caminho e não vem mais.", stays: false };
    });
}

export interface FarewellActions {
  /** Soltar, dispensando todos antes ou deixando valer a regra. */
  release(dismissAll: boolean): void;
}

export class FarewellDialog {
  private readonly element: HTMLDialogElement;
  private readonly faces: FaceCache;
  private readonly actions: FarewellActions;
  private returnTo: HTMLElement | null = null;
  private shown = "";

  constructor(parent: HTMLElement, faces: FaceCache, actions: FarewellActions) {
    this.faces = faces;
    this.actions = actions;
    this.element = el("dialog", { className: "retro-dialog farewell" });
    this.element.setAttribute("aria-modal", "true");
    this.element.setAttribute("aria-labelledby", "retro-farewell-title");
    // O teclado anda com o avatar: dentro da janela, ele para aqui. O Esc é o "Ficar".
    this.element.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.element.addEventListener("close", () => {
      if (this.returnTo?.isConnected === true) {
        this.returnTo.focus();
      }
    });
    parent.append(this.element);
  }

  get isOpen(): boolean {
    return this.element.open;
  }

  /** `anchor` é o cartão do gerente: no monitor maior, a janela sai de cima dele. */
  open(lines: readonly FarewellLine[], art: ArtManifest | undefined, exits: boolean, anchor: HTMLElement | undefined): void {
    this.returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    this.shown = "";
    this.update(lines, art, exits);
    this.element.showModal();
    this.element.querySelector<HTMLButtonElement>(".primary")?.focus();
    this.place(anchor);
  }

  close(): void {
    if (this.element.open) {
      this.element.close();
    }
  }

  /** O que muda com a janela aberta: um dev que entrega, chega ou vai embora. */
  update(lines: readonly FarewellLine[], art: ArtManifest | undefined, exits: boolean): void {
    const key = JSON.stringify([lines, this.faces.version, exits]);
    if (key === this.shown) {
      return; // refazer o botão sem mudança engoliria cliques
    }
    this.shown = key;
    const title = el("h2", {}, exits ? "Soltar o gerente e sair" : "Soltar o gerente");
    title.id = "retro-farewell-title";
    const release = (dismissAll: boolean) => () => {
      this.element.close();
      this.actions.release(dismissAll);
    };
    swap(
      this.element,
      el(
        "div",
        { className: "farewell-window" },
        title,
        el("p", {}, lines.length === 0 ? "Nenhum dev convocado ficou na sala." : "Fora do expediente. Sem o gerente:"),
        el("ul", {}, ...lines.map((line) => el("li", {}, this.face(line.id, art), el("span", {}, el("b", {}, line.name), ` ${line.text}`)))),
        el(
          "div",
          { className: "farewell-buttons" },
          plainButton("Soltar", "primary", release(false), true, "soltar"),
          lines.some((line) => line.stays) && plainButton("Dispensar todos agora", "", release(true), true, "dispensar"),
          plainButton("Ficar", "stay", () => { this.element.close(); }, true, "ficar"),
        ),
      ),
    );
  }

  private face(id: string, art: ArtManifest | undefined): HTMLElement {
    const url = this.faces.bust(id);
    const color = art?.avatars?.[id]?.color;
    const picture = url === undefined ? el("span", { className: "farewell-face" }) : el("img", { className: "farewell-face" });
    if (picture instanceof HTMLImageElement && url !== undefined) {
      picture.src = url;
      picture.alt = "";
    }
    if (color !== undefined) {
      picture.style.background = color;
    }
    return picture;
  }

  private place(anchor: HTMLElement | undefined): void {
    const { style } = this.element;
    if (anchor === undefined) {
      style.removeProperty("left");
      style.removeProperty("top");
      style.removeProperty("margin");
      return;
    }
    const at = anchor.getBoundingClientRect();
    const box = this.element.getBoundingClientRect();
    const left = at.left + at.width / 2 - box.width / 2;
    style.margin = "0";
    style.left = `${String(Math.round(Math.max(8, Math.min(left, window.innerWidth - box.width - 8))))}px`;
    style.top = `${String(Math.round(Math.max(8, at.top - box.height - 18)))}px`;
  }
}
