/** O quadro dos pedidos da tela retrô (docs/design/briefing-tela.md, §3.4): a moldura de madeira, o
 * cabeçalho, as quatro abas e as fichas na cortiça. Desde a ADR-0092 (briefing-tela-2.md, §7), as
 * fichas são quadradas: o número, o tamanho, o título e, embaixo, só ícones (o rosto do dono, o selo
 * do PR, "devolvido"). A ficha inteira é um botão que abre a ficha aberta, onde fica o resto, com o
 * link do PR. A ficha fantasma é o pedido que o gerente está indo escrever, até o kernel o publicar.
 *
 * Com um projeto na tela (o M37, ADR-0108), o cabeçalho ganha a chave "Projeto / Pedidos soltos", e o
 * lado do projeto, as três abas do mural (`mural.ts`). Sem projeto, nada muda. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";
import { choicesOf } from "../locale.ts";
import { ciMinutes, type TicketView } from "../panels/office.ts";
import { castOf, swap } from "./bits.ts";
import type { FaceCache } from "./faces.ts";
import { muralKey, peoplePanel, planPanel, type MuralActions, type MuralTab } from "./mural.ts";
import type { ProjectView } from "./project.ts";
import { liveTasks } from "./tasks.ts";
import { boardSummary, nextTab, pinOf, squareOf, tabOf, tabsOf, type Ghost } from "./tickets.ts";

export interface BoardInput {
  readonly state: ObserverState;
  readonly tickets: readonly TicketView[];
  readonly ghosts: readonly Ghost[];
  /** O projeto que está na tela; sem ele, o quadro de sempre. */
  readonly project?: ProjectView | undefined;
  readonly timeline?: readonly EnvelopeV1[];
  readonly tick?: number;
}

type Side = "projeto" | "soltos";

const MURAL_TABS: readonly (readonly [MuralTab, string])[] = [["plano", "Plano"], ["pessoas", "Pessoas"], ["quadro", "Quadro"]];

export class RetroBoard {
  readonly element: HTMLElement;
  private readonly summary = el("span", { className: "retro-board-summary" });
  /** O "Escrever pedido" do monitor maior (briefing-tela-2.md, §6): a moldura o põe aqui. */
  readonly writeSlot = el("div", { className: "retro-board-write" });
  private readonly tablist = el("div", { className: "retro-tabs" });
  private readonly panel = el("div", { className: "retro-cork" });
  private readonly cards = el("ul", { className: "retro-cards" });
  private readonly open: (ticketId: string) => void;
  private readonly faces: FaceCache;
  private active = "a_fazer";
  private shown = "";
  private ghostsShown = 0;
  private art: ArtManifest | undefined;
  private last: BoardInput | undefined;
  private readonly actions: MuralActions;
  private readonly heading = el("h2", {}, "Quadro dos pedidos");
  /** A chave "Projeto / Pedidos soltos" e as três abas do mural. */
  private readonly keyBox = el("div", { className: "mural-key" });
  private readonly muralTabs = el("div", { className: "retro-tabs mural-tabs" });
  private readonly paper = el("div", { className: "mural-paper" });
  private side: Side = "projeto";
  private mural: MuralTab = "plano";
  private shownKey = "";
  private shownMural = "";

  constructor(open: (ticketId: string) => void, faces: FaceCache, actions: MuralActions) {
    this.open = open;
    this.faces = faces;
    this.actions = actions;
    this.keyBox.setAttribute("role", "tablist");
    this.keyBox.setAttribute("aria-label", "O que o painel mostra");
    this.muralTabs.setAttribute("role", "tablist");
    this.muralTabs.setAttribute("aria-label", "O projeto no mural");
    this.paper.setAttribute("role", "tabpanel");
    this.paper.id = "retro-mural-panel";
    this.paper.tabIndex = 0;
    this.tablist.setAttribute("role", "tablist");
    this.tablist.setAttribute("aria-label", "As colunas do quadro");
    this.panel.setAttribute("role", "tabpanel");
    this.panel.id = "retro-board-panel";
    this.panel.tabIndex = 0;
    this.panel.append(this.cards);
    this.element = el(
      "section",
      { className: "retro-board" },
      el("header", { className: "retro-board-head" }, this.heading, this.keyBox, this.summary, this.writeSlot),
      this.muralTabs,
      this.paper,
      this.tablist,
      this.panel,
    );
    this.element.setAttribute("aria-label", "Quadro dos pedidos");
  }

  setArt(art: ArtManifest): void {
    this.art = art;
    this.shown = "";
    if (this.last !== undefined) {
      this.render(this.last);
    }
  }

  /** A aba ativa só se guarda na tela. */
  select(tab: string): void {
    if (tab !== this.active) {
      this.active = tab;
      this.shown = "";
      if (this.last !== undefined) {
        this.render(this.last);
      }
    }
  }

  render(input: BoardInput): void {
    this.last = input;
    // Uma ficha fantasma nova leva o quadro para "A fazer", onde ela aparece.
    if (input.ghosts.length > this.ghostsShown) {
      this.active = "a_fazer";
      this.side = "soltos"; // o pedido escrito na prancheta é solto
    }
    this.ghostsShown = input.ghosts.length;
    const project = input.project;
    const inProject = project !== undefined && this.side === "projeto";
    const tickets = project === undefined ? input.tickets : input.tickets.filter((t) => (t.project === project.id) === inProject);
    this.renderKey(input, project);
    if (project !== undefined && inProject && this.mural !== "quadro") {
      this.renderMural(input, project);
      return;
    }
    const running = tickets.map((t) => (t.pr === undefined ? undefined : ciMinutes(t.pr, input.state, input.tick ?? input.state.tick)));
    const key = JSON.stringify([this.active, tickets, running, inProject ? [] : input.ghosts, this.faces.version]);
    if (key === this.shown) {
      return;
    }
    this.shown = key;
    this.summary.textContent = boardSummary(tickets);
    this.renderTabs(tickets);
    const mine = tickets.filter((ticket) => tabOf(ticket.state) === this.active).reverse(); // a mais nova em cima
    const ghosts = this.active === "a_fazer" && !inProject ? input.ghosts.map((ghost) => this.ghost(ghost)) : [];
    const cards = mine.map((ticket) => this.card(ticket));
    this.cards.replaceChildren(...ghosts, ...cards);
    if (ghosts.length === 0 && cards.length === 0) {
      this.cards.append(el("li", { className: "retro-cards-empty" }, "Nenhum pedido aqui."));
    }
  }

  /** Mostra um lado do painel e uma aba do mural: a chave, o chip do alto e a janela mandam aqui. */
  show(side: Side, tab?: MuralTab): void {
    this.side = side;
    this.mural = tab ?? this.mural;
    this.shown = "";
    this.shownMural = "";
    if (this.last !== undefined) {
      this.render(this.last);
    }
  }

  /** A chave e as abas do mural, e o que delas aparece. */
  private renderKey(input: BoardInput, project: ProjectView | undefined): void {
    const inProject = project !== undefined && this.side === "projeto";
    const paper = inProject && this.mural !== "quadro";
    const loose = project === undefined ? 0 : liveTasks(input.tickets).filter((t) => t.project !== project.id && t.state !== "aceito").length;
    const tasks = project === undefined ? 0 : liveTasks(project.tickets).length;
    const devs = project === undefined ? 0 : castOf(input.state).length;
    const key = JSON.stringify([project !== undefined, this.side, this.mural, loose, tasks, devs]);
    if (key === this.shownKey) {
      return;
    }
    this.shownKey = key;
    this.element.classList.toggle("no-mural", project === undefined);
    this.element.classList.toggle("mural-projeto", inProject);
    this.heading.hidden = this.summary.hidden = project !== undefined;
    this.keyBox.hidden = project === undefined;
    this.muralTabs.hidden = !inProject;
    this.paper.hidden = !paper;
    this.tablist.hidden = this.panel.hidden = paper;
    const focused = [this.keyBox, this.muralTabs].some((box) => box.contains(document.activeElement)) ? document.activeElement?.id : undefined;
    const sides: readonly (readonly [Side, string, number | undefined])[] = [["projeto", "Projeto", undefined], ["soltos", "Pedidos soltos", loose]];
    this.keyBox.replaceChildren(...sides.map(([id, label, count], i) => this.choice(`retro-lado-${id}`, label, count, id === this.side, "mural-side", this.paper.id, (step) => {
      const to = step === undefined ? i : nextTab(i, step, sides.length);
      const target = to === undefined ? undefined : sides[to];
      if (target !== undefined) {
        this.show(target[0]);
      }
      return target === undefined ? undefined : `retro-lado-${target[0]}`;
    })));
    const counts: Readonly<Record<MuralTab, number>> = { plano: tasks, pessoas: devs, quadro: tasks };
    this.muralTabs.replaceChildren(...MURAL_TABS.map(([id, label], i) => this.choice(`retro-mural-${id}`, label, counts[id], id === this.mural, "retro-tab", id === "quadro" ? this.panel.id : this.paper.id, (step) => {
      const to = step === undefined ? i : nextTab(i, step, MURAL_TABS.length);
      const target = to === undefined ? undefined : MURAL_TABS[to];
      if (target !== undefined) {
        this.show("projeto", target[0]);
      }
      return target === undefined ? undefined : `retro-mural-${target[0]}`;
    })));
    this.paper.setAttribute("aria-labelledby", `retro-mural-${this.mural}`);
    if (focused !== undefined) {
      document.getElementById(focused)?.focus();
    }
  }

  /** Uma aba da chave ou do mural: o clique a escolhe, e as setas passam para a vizinha. */
  private choice(id: string, label: string, count: number | undefined, selected: boolean, className: string, controls: string, go: (key?: string) => string | undefined): HTMLButtonElement {
    const node = el("button", { className }, el("span", {}, label), count !== undefined && el("span", { className: "retro-tab-count" }, String(count)));
    node.type = "button";
    node.id = id;
    node.setAttribute("role", "tab");
    node.setAttribute("aria-label", count === undefined ? label : `${label}, ${String(count)}`);
    node.setAttribute("aria-selected", selected ? "true" : "false");
    node.setAttribute("aria-controls", controls);
    node.tabIndex = selected ? 0 : -1;
    node.addEventListener("click", () => { go(); });
    node.addEventListener("keydown", (event) => {
      const target = go(event.key === "Enter" || event.key === " " ? "" : event.key);
      if (target !== undefined) {
        event.preventDefault();
        event.stopPropagation(); // as setas aqui trocam a aba, não andam com o avatar
        document.getElementById(target)?.focus();
      }
    });
    return node;
  }

  private renderMural(input: BoardInput, project: ProjectView): void {
    const [timeline, tick] = [input.timeline ?? [], input.tick ?? input.state.tick];
    const key = `${String(this.faces.version)}|${muralKey(project, input.state, this.mural, input.tickets, timeline, tick)}`;
    if (key === this.shownMural) {
      return;
    }
    this.shownMural = key;
    const scroll = this.paper.scrollTop;
    swap(
      this.paper,
      ...(this.mural === "pessoas"
        ? peoplePanel(project, input.state, input.tickets, timeline, tick, this.faces, this.actions)
        : planPanel(project, input.state, tick, this.faces, this.actions)),
    );
    this.paper.scrollTop = scroll;
  }

  private renderTabs(tickets: readonly TicketView[]): void {
    const tabs = tabsOf(tickets);
    const focused = this.tablist.contains(document.activeElement);
    const buttons = tabs.map((tab, index) => {
      const selected = tab.id === this.active;
      const count = el("span", { className: `retro-tab-count${tab.stuck > 0 ? " stuck" : ""}` }, String(tab.count));
      const node = el("button", { className: "retro-tab" }, el("span", {}, tab.label), count);
      node.type = "button";
      node.title = tab.label; // o nome inteiro, quando a aba estreita o corta
      node.id = `retro-tab-${tab.id}`;
      node.setAttribute("role", "tab");
      const stuck = tab.stuck === 0 ? "" : `, ${String(tab.stuck)} ${tab.stuck === 1 ? "travado" : "travados"}`;
      node.setAttribute("aria-label", `${tab.label}, ${String(tab.count)} ${tab.count === 1 ? "pedido" : "pedidos"}${stuck}`);
      node.setAttribute("aria-selected", selected ? "true" : "false");
      node.setAttribute("aria-controls", this.panel.id);
      node.tabIndex = selected ? 0 : -1;
      node.addEventListener("click", () => { this.select(tab.id); });
      node.addEventListener("keydown", (event) => {
        const to = nextTab(index, event.key, tabs.length);
        if (to === undefined) {
          return;
        }
        event.preventDefault();
        event.stopPropagation(); // as setas aqui trocam a aba, não andam com o avatar
        const target = tabs[to];
        if (target !== undefined) {
          this.select(target.id);
          document.getElementById(`retro-tab-${target.id}`)?.focus();
        }
      });
      return node;
    });
    this.tablist.replaceChildren(...buttons);
    this.panel.setAttribute("aria-labelledby", `retro-tab-${this.active}`);
    if (focused) {
      document.getElementById(`retro-tab-${this.active}`)?.focus();
    }
  }

  /** A faixa na cor do dev (ADR-0093, decisão 11): da arte; sem dev, a neutra do CSS. */
  private paint(node: HTMLElement, dev: string | undefined): HTMLElement {
    const color = dev === undefined ? undefined : this.art?.avatars?.[dev]?.color;
    if (color !== undefined) {
      node.style.setProperty("--faixa", color);
    }
    return node;
  }

  private card(ticket: TicketView): HTMLElement {
    const square = squareOf(ticket, (id) => choicesOf("assignee").find(([dev]) => dev === id)?.[1] ?? id, this.last?.state, this.last?.tick ?? this.last?.state.tick);
    const icons: HTMLElement[] = [];
    const face = square.owner === undefined ? undefined : this.faces.url(square.owner);
    if (face !== undefined) {
      const picture = el("img", { className: "retro-ficha-face" });
      picture.src = face;
      picture.alt = "";
      icons.push(picture);
    }
    const seal = square.seal === undefined ? undefined : sealOf(square.seal, this.art, 3);
    if (seal !== undefined) {
      seal.title = square.sealTitle ?? "";
      icons.push(seal);
    }
    if (square.returned) {
      icons.push(el("span", { className: "retro-hand retro-ficha-returned" }, "devolvido"));
    }
    if (square.parked) {
      icons.push(el("span", { className: "retro-hand retro-ficha-returned retro-ficha-parked" }, "travado"));
    }
    const open = el(
      "button",
      { className: "retro-ficha-open" },
      el("span", { className: "retro-ficha-top" }, el("span", { className: "retro-ficha-no" }, square.number), square.ci !== undefined && el("span", { className: `retro-ficha-ci ${square.ci.tone}` }, square.ci.text)),
      el("span", { className: "retro-ficha-title" }, square.title),
      el("span", { className: "retro-ficha-icons" }, ...icons),
    );
    open.type = "button";
    open.setAttribute("aria-haspopup", "dialog");
    open.setAttribute("aria-label", square.label);
    open.addEventListener("click", () => { this.open(ticket.id); });
    return this.paint(el("li", { className: "retro-ficha" }, el("i", { className: `retro-pin ${pinOf(ticket.number)}` }), open), square.dev);
  }

  private ghost(ghost: Ghost): HTMLElement {
    const card = el(
      "li",
      { className: "retro-ficha fantasma", title: "o gerente está indo ao quadro" },
      el(
        "div",
        { className: "retro-ficha-open" },
        el("span", { className: "retro-ficha-top" }, el("span", { className: "retro-ficha-no" }, "#…")),
        el("span", { className: "retro-ficha-title" }, ghost.title),
      ),
    );
    return this.paint(card, ghost.dev);
  }
}

/** O selo do PR, da folha `selos` (6 x 6), na escala dada: 3x na ficha quadrada, 4x na aberta. */
export function sealOf(badge: string, art: ArtManifest | undefined, scale: number): HTMLElement | undefined {
  const spec = art?.cards?.badge;
  const sheet = spec === undefined ? undefined : art?.sheets?.[spec.sheet];
  const frame = spec?.frames[badge];
  if (sheet === undefined || frame === undefined) {
    return undefined;
  }
  const size = 6 * scale;
  const seal = el("span", { className: "retro-seal" });
  seal.style.width = `${String(size)}px`;
  seal.style.height = `${String(size)}px`;
  seal.style.backgroundImage = `url(${sheet.image})`;
  seal.style.backgroundSize = `auto ${String(size)}px`;
  seal.style.backgroundPosition = `-${String(frame * size)}px 0`;
  return seal;
}
