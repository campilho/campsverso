/** O quadro dos pedidos da tela retrô (docs/design/briefing-tela-6.md, §3): a moldura de madeira, o
 * cabeçalho e, na mesma cortiça, as quatro ripas, na ordem "Fazendo", "Entregue", "A fazer" e
 * "Aceito". As fichas das três primeiras rolam com as ripas sempre à vista; o aceito fica no pé, numa
 * lista de linhas. No iPad em pé, as ripas são quatro colunas, cada uma com a sua rolagem; no celular,
 * quem rola é a página, e o aceito começa fechado. Cada ficha é um botão que abre a ficha aberta, onde fica o resto, com o link do PR.
 * A ficha fantasma é o pedido que o gerente está indo escrever, até o kernel o publicar.
 *
 * Com um projeto na tela (o M37, ADR-0108), o cabeçalho ganha a chave "Projeto / Pedidos soltos", e o
 * lado do projeto, as três abas do mural (`mural.ts`). Sem projeto, nada muda. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";
import type { TicketView } from "../panels/office.ts";
import { castOf, swap } from "./bits.ts";
import type { FaceCache } from "./faces.ts";
import { muralKey, peoplePanel, planPanel, type MuralActions, type MuralTab } from "./mural.ts";
import { markIcon } from "./pixels.ts";
import type { ProjectView } from "./project.ts";
import type { Arrangement } from "./layout.ts";
import { liveTasks } from "./tasks.ts";
import { boardSummary, cardOf, nextTab, pinOf, stripsOf, stripSummary, type BoardCard, type Ghost, type Strip, type Stub } from "./tickets.ts";

export interface BoardInput {
  readonly state: ObserverState;
  readonly tickets: readonly TicketView[];
  readonly ghosts: readonly Ghost[];
  /** O projeto que está na tela; sem ele, o quadro de sempre. */
  readonly project?: ProjectView | undefined;
  readonly timeline?: readonly EnvelopeV1[];
  readonly tick?: number;
  /** Se quem olha está no gerente: o aceite que falta é o "seu". */
  readonly manager?: boolean;
  /** O convidado só assiste, e não vê o custo do projeto. */
  readonly guest?: boolean;
}

type Side = "projeto" | "soltos";

const MURAL_TABS: readonly (readonly [MuralTab, string])[] = [["plano", "Plano"], ["pessoas", "Pessoas"], ["quadro", "Quadro"]];

export class RetroBoard {
  readonly element: HTMLElement;
  private readonly summary = el("span", { className: "retro-board-summary" });
  private readonly head: HTMLElement;
  private arrangement: Arrangement = "grande";
  /** No celular, o aceito aberto pelo toque na ripa. */
  private acceptedOpen = false;
  /** O "Escrever pedido" do monitor maior (briefing-tela-2.md, §6): a moldura o põe aqui. */
  readonly writeSlot = el("div", { className: "retro-board-write" });
  private readonly panel = el("div", { className: "retro-cork" });
  /** As três ripas de cima com as suas fichas: é o que rola. */
  private readonly queue = el("div", { className: "board-queue" });
  /** O aceito, no pé. */
  private readonly done = el("div", { className: "board-done" });
  private readonly open: (ticketId: string) => void;
  private readonly faces: FaceCache;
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
    this.panel.id = "retro-board-panel";
    this.panel.append(this.queue, this.done);
    this.head = el("header", { className: "retro-board-head" }, this.heading, this.keyBox, this.summary, this.writeSlot);
    this.element = el(
      "section",
      { className: "retro-board" },
      this.head,
      this.muralTabs,
      this.paper,
      this.panel,
    );
    this.element.setAttribute("aria-label", "Quadro dos pedidos");
  }

  setArt(art: ArtManifest): void {
    this.art = art;
    this.redraw();
  }

  /** No iPad em pé, as abas do mural cabem no cabeçalho, numa linha só. */
  arrange(arrangement: Arrangement): void {
    this.arrangement = arrangement;
    if (arrangement === "ipad") {
      this.writeSlot.before(this.muralTabs);
    } else {
      this.head.after(this.muralTabs);
    }
    this.redraw();
  }

  private redraw(): void {
    this.shown = "";
    if (this.last !== undefined) {
      this.render(this.last);
    }
  }

  render(input: BoardInput): void {
    this.last = input;
    // Uma ficha fantasma nova leva o quadro até ela; o pedido escrito na prancheta é solto.
    const written = input.ghosts.length > this.ghostsShown;
    if (written) {
      this.side = "soltos";
    }
    this.ghostsShown = input.ghosts.length;
    const project = input.project;
    const inProject = project !== undefined && this.side === "projeto";
    const tickets = project === undefined ? input.tickets : input.tickets.filter((t) => (t.project === project.id) === inProject);
    this.renderKey(input, project);
    const found = stripsOf(tickets);
    const summary = project === undefined ? boardSummary(tickets) : stripSummary(found);
    if (this.summary.textContent !== summary) {
      this.summary.textContent = summary;
    }
    if (project !== undefined && inProject && this.mural !== "quadro") {
      this.renderMural(input, project);
      return;
    }
    const context = { state: input.state, tick: input.tick ?? input.state.tick, all: input.tickets, manager: input.manager === true };
    const strips = found.map((strip) => ({ strip, cards: strip.tickets.map((ticket) => cardOf(ticket, context)) }));
    const ghosts = inProject ? [] : input.ghosts;
    const key = JSON.stringify([strips, ghosts, this.faces.version, this.acceptedOpen]);
    if (key === this.shown || this.panel.matches(":active")) {
      return; // a ficha muda a cada minuto: trocá-la no meio de um clique o perderia
    }
    this.shown = key;
    const scroll = written ? Number.MAX_SAFE_INTEGER : this.queue.scrollTop; // a ficha fantasma é a última
    swap(this.queue, ...strips.filter(({ strip }) => strip.id !== "aceito").flatMap(({ strip, cards }) => {
      const list = el("ul", { className: `board-cards ${strip.id}` }, ...cards.map((card, i) => this.card(card, strip.tickets[i]?.number ?? 0)));
      if (strip.id === "a_fazer") {
        list.append(...ghosts.map((ghost) => this.ghost(ghost)));
      }
      list.dataset.scroll = strip.id; // em colunas, quem rola é a lista
      return this.stripNodes(strip, list);
    }));
    this.queue.scrollTop = scroll;
    if (written) {
      this.queue.querySelector(".board-cards.a_fazer")?.scrollTo({ top: scroll });
    }
    swap(this.done, ...strips.filter(({ strip }) => strip.id === "aceito").flatMap(({ strip, cards }) => {
      const list = el("ul", { className: "board-accepted" }, ...cards.map((card) => this.row(card)));
      list.dataset.scroll = "aceito";
      list.hidden = this.arrangement === "celular" && !this.acceptedOpen;
      return this.stripNodes(strip, list);
    }));
    // Com um ou dois aceitos, a lista cabe inteira; com mais, ela cede o lugar às fichas.
    this.done.classList.toggle("many", (strips.at(-1)?.cards.length ?? 0) > 2);
  }

  /** Uma ripa e a lista dela; vazia, só a ripa, que diz o que isso quer dizer. */
  private stripNodes(strip: Strip, list: HTMLElement): HTMLElement[] {
    const parts = [el("span", { className: "board-strip-name" }, strip.label), el("span", { className: `board-strip-count${strip.stuck > 0 ? " stuck" : ""}` }, String(strip.tickets.length)), strip.note !== "" && el("span", { className: "board-strip-note" }, strip.note)];
    const folds = this.arrangement === "celular" && strip.id === "aceito" && list.childElementCount > 0;
    const name = el("h3", { className: `board-strip ${strip.id}` }, ...(folds ? [this.fold(strip, parts)] : parts));
    name.id = `retro-ripa-${strip.id}`;
    name.setAttribute("aria-label", strip.name);
    list.setAttribute("aria-labelledby", name.id);
    return list.childElementCount === 0 ? [name] : [name, list];
  }

  /** No celular, a ripa do aceito é um botão: a lista dele é o que já passou, e começa fechada. */
  private fold(strip: Strip, parts: readonly (HTMLElement | false)[]): HTMLButtonElement {
    const open = el("button", { className: "board-fold" }, ...parts, el("i", { className: "board-fold-arrow" }));
    open.type = "button";
    open.dataset.keep = "ripa-aceito";
    open.setAttribute("aria-label", strip.name);
    open.setAttribute("aria-expanded", String(this.acceptedOpen));
    open.addEventListener("click", () => {
      this.acceptedOpen = !this.acceptedOpen;
      this.redraw();
    });
    return open;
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
    this.heading.hidden = project !== undefined;
    this.keyBox.hidden = project === undefined;
    this.muralTabs.hidden = !inProject;
    this.paper.hidden = !paper;
    this.panel.hidden = paper;
    // Sem projeto não há abas: a cortiça é só um grupo com nome.
    this.panel.setAttribute("role", project === undefined ? "group" : "tabpanel");
    if (project === undefined) {
      this.panel.removeAttribute("aria-labelledby");
      this.panel.setAttribute("aria-label", "As colunas do quadro");
    } else {
      this.panel.removeAttribute("aria-label");
      this.panel.setAttribute("aria-labelledby", inProject ? "retro-mural-quadro" : "retro-lado-soltos");
    }
    const focused = [this.keyBox, this.muralTabs].some((box) => box.contains(document.activeElement)) ? document.activeElement?.id : undefined;
    const sides: readonly (readonly [Side, string, number | undefined])[] = [["projeto", "Projeto", undefined], ["soltos", "Pedidos soltos", loose]];
    this.keyBox.replaceChildren(...sides.map(([id, label, count], i) => this.choice(`retro-lado-${id}`, label, count, id === this.side, "mural-side", id === "projeto" && this.mural !== "quadro" ? this.paper.id : this.panel.id, (step) => {
      const to = step === undefined ? i : nextTab(i, step, sides.length);
      const target = to === undefined ? undefined : sides[to];
      if (target !== undefined) {
        this.show(target[0]);
      }
      return target === undefined ? undefined : `retro-lado-${target[0]}`;
    })));
    const counts: Readonly<Record<MuralTab, number>> = { plano: tasks, pessoas: devs, quadro: tasks };
    this.muralTabs.replaceChildren(...MURAL_TABS.map(([id, label], i) => this.choice(`retro-mural-${id}`, label, counts[id], id === this.mural, `retro-tab ${id}`, id === "quadro" ? this.panel.id : this.paper.id, (step) => {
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
        : planPanel(project, input.state, tick, this.faces, this.actions, input.guest)),
    );
    this.paper.scrollTop = scroll;
  }

  /** A faixa na cor do dev (ADR-0093, decisão 11): da arte; sem dev, a neutra do CSS. */
  private paint(node: HTMLElement, dev: string | undefined): HTMLElement {
    const color = dev === undefined ? undefined : this.art?.avatars?.[dev]?.color;
    if (color !== undefined) {
      node.style.setProperty("--faixa", color);
    }
    return node;
  }

  /** O rosto de quem faz, no fundo da cor da faixa; livre, um lugar vazio. */
  private face(url: string | undefined, className: string, dev: string | undefined): HTMLElement {
    if (url === undefined) {
      return el("span", { className: `${className} empty` }, dev === undefined ? "?" : "");
    }
    const picture = el("img", { className });
    picture.src = url;
    picture.alt = "";
    return picture;
  }

  /** O botão que abre a ficha do pedido; o foco fica nele quando o quadro se redesenha. */
  private opener(card: BoardCard, className: string, ...content: (HTMLElement | false)[]): HTMLButtonElement {
    const open = el("button", { className }, ...content);
    open.type = "button";
    open.dataset.keep = card.id;
    open.setAttribute("aria-haspopup", "dialog");
    open.setAttribute("aria-label", card.label);
    open.addEventListener("click", () => { this.open(card.id); });
    return open;
  }

  private card(card: BoardCard, number: number): HTMLElement {
    const open = this.opener(
      card,
      "board-card-open",
      this.cardTop(card.dev, card.number, card.size, [card.who, card.waits].filter((part) => part !== "").join(" · "), card.title),
      card.stub !== undefined && stubNode(card.stub),
    );
    return this.paint(el("li", { className: "board-card" }, el("i", { className: `retro-pin ${pinOf(number)}` }), open), card.dev);
  }

  /** Em cima, o que o pedido é. */
  private cardTop(dev: string | undefined, number: string, size: string, who: string, title: string): HTMLElement {
    return el(
      "span",
      { className: "board-card-top" },
      this.face(dev === undefined ? undefined : this.faces.bust(dev), "board-card-face", dev),
      el(
        "span",
        { className: "board-card-text" },
        el("span", { className: "board-card-line" }, el("span", { className: "board-card-no" }, number), size !== "" && el("span", { className: "board-card-size" }, size), el("span", { className: "board-card-who" }, who)),
        el("span", { className: "board-card-title" }, title),
      ),
    );
  }

  private ghost(ghost: Ghost): HTMLElement {
    const card = el("li", { className: "board-card fantasma", title: "o gerente está indo ao quadro" }, el("div", { className: "board-card-open" }, this.cardTop(ghost.dev, "#…", "", "a caminho do quadro", ghost.title)));
    return this.paint(card, ghost.dev);
  }

  /** Um pedido aceito, numa linha. */
  private row(card: BoardCard): HTMLElement {
    const open = this.opener(
      card,
      "board-row",
      el("span", { className: "board-row-mark" }),
      el("span", { className: "board-row-no" }, card.number),
      el("span", { className: "board-row-title" }, card.title),
      card.dev !== undefined && el("span", { className: "board-row-who" }, card.who),
      card.dev !== undefined && this.face(this.faces.url(card.dev), "board-row-face", card.dev),
    );
    open.querySelector(".board-row-mark")?.append(markIcon("check"));
    return this.paint(el("li", {}, open), card.dev);
  }
}

/** O canhoto: em que pé está o pedido, com o ícone do CI e o carimbo. */
function stubNode(stub: Stub): HTMLElement {
  const node = el("span", { className: `board-stub${stub.icon === undefined ? "" : ` ${stub.icon}`}` }, el("span", { className: "board-stub-text" }, stub.text), stub.stamp !== undefined && el("span", { className: `retro-hand board-stamp ${stub.stamp}` }, stub.stamp));
  if (stub.icon !== undefined) {
    node.prepend(markIcon(stub.icon));
  }
  if (stub.title !== "") {
    node.title = stub.title;
  }
  return node;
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
