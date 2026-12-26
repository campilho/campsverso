/** A ficha de cada pessoa, aberta pelo retrato na lista do escritório (o M34, ADR-0105). */
import type { CognitionInstructionsPublishedV1, DataFichaV1, LiveMemoriesV1 } from "@campsverso/contracts";

import { el } from "../dom.ts";
import { allowedTab, tabsFor, type TabId, type ViewerRole } from "../ficha/access.ts";
import { FichaClient, FichaError } from "../ficha/api.ts";
import { instructionSections } from "../ficha/instructions.ts";
import { markdown } from "../ficha/markdown.ts";
import { beliefsMeter, programMeter, type Meter } from "../ficha/meters.ts";
import { fichaRows, memorySections } from "../ficha/model.ts";
import { ofName } from "../locale.ts";
import { retroWindow } from "./about.ts";
import { nextTab } from "./tickets.ts";

const LOADING: Readonly<Record<TabId, string>> = {
  ficha: "Carregando a ficha…",
  instrucoes: "Carregando as instruções…",
  memorias: "Carregando as memórias…",
};

/** Uma seção que abre e fecha pelo título: o `details` do navegador já cuida do clique, do Enter,
 * do Espaço e do estado que o leitor de tela anuncia. */
function foldingSection(label: string, open: boolean, ...body: HTMLElement[]): HTMLDetailsElement {
  const section = el("details", { className: "ficha-section" }, el("summary", {}, el("h3", {}, label)), ...body);
  section.open = open;
  return section;
}

/** O medidor: o rótulo e o aviso em texto. A barra só repete o que eles dizem, e o leitor de tela a pula. */
function meterBar({ total, limit, label, warning }: Meter): HTMLElement {
  const level = total > limit ? " over" : warning === undefined ? "" : " near";
  const percent = Math.min(100, (total / limit) * 100);
  const bar = el("div", { className: "ficha-meter-bar" }, el("div", { style: `width: ${String(percent)}%` }));
  bar.setAttribute("aria-hidden", "true");
  return el(
    "div",
    { className: `ficha-meter${level}` },
    el("p", {}, el("span", {}, label), warning === undefined ? undefined : el("strong", {}, warning)),
    bar,
  );
}

export class FichaDialog {
  private readonly element = el("dialog", { className: "retro-dialog ficha-dialog" });
  private personId: string | undefined;
  private role: ViewerRole | undefined;
  private client: FichaClient | undefined;
  private panel: HTMLElement | undefined;
  private tabs: HTMLButtonElement[] = [];
  private tabIds: TabId[] = [];
  private active: TabId = "ficha";
  /** O número da consulta de agora: a resposta de um número velho não pinta o painel. */
  private generation = 0;
  /** A sessão desta tela (cada welcome abre uma nova): a troca fecha a janela e descarta a consulta. */
  private session = "";

  private readonly dayName: (day: number) => string;

  constructor(parent: HTMLElement, returnFocus: (id: string) => void, dayName: (day: number) => string = (day) => `Dia ${String(day)}`) {
    this.dayName = dayName;
    this.element.setAttribute("aria-modal", "true");
    this.element.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.element.addEventListener("close", () => {
      if (this.element.open) {
        return; // fechou e reabriu antes de o evento chegar: a janela nova continua de pé
      }
      this.generation += 1;
      this.panel = undefined;
      this.tabs = [];
      this.tabIds = [];
      if (this.personId !== undefined) {
        returnFocus(this.personId);
        this.personId = undefined;
      }
    });
    parent.append(this.element);
  }

  open(id: string, name: string, role: ViewerRole | undefined, session: string): void {
    const sheet = allowedTab(role, "ficha");
    if (sheet === undefined) {
      return;
    }
    this.personId = id;
    this.role = role;
    this.session = session;
    this.client = new FichaClient(role);
    this.active = "ficha";
    this.tabs = [];
    this.tabIds = [];
    const views = tabsFor(role);

    const panel = el("section", { className: "ficha-panel" });
    panel.id = "ficha-panel";
    panel.tabIndex = 0;
    panel.setAttribute("role", "tabpanel");
    const tablist = el("div", { className: "retro-tabs" });
    tablist.setAttribute("role", "tablist");
    tablist.setAttribute("aria-label", "Seções da ficha");
    views.forEach((view, index) => {
      const tab = el("button", { className: "retro-tab" }, view.label);
      tab.type = "button";
      tab.id = `ficha-tab-${view.id}`;
      tab.autofocus = index === 0;
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-controls", panel.id);
      tab.addEventListener("click", () => { this.activate(view.id); });
      tab.addEventListener("keydown", (event) => { this.onKey(event, index, view.id); });
      this.tabs.push(tab);
      this.tabIds.push(view.id);
      tablist.append(tab);
    });
    panel.setAttribute("aria-labelledby", `ficha-tab-${this.active}`);
    this.panel = panel;
    this.paintTabs();

    const window = retroWindow(`Ficha ${ofName(id, name)}`, () => { this.element.close(); }, tablist, panel);
    this.element.replaceChildren(window);
    this.element.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
    this.element.showModal();
    void this.load(this.active);
  }

  /** A sessão mudou (outro login ou papel): a resposta pendente não é mais dela. */
  sessionChanged(session: string): void {
    if (session === this.session) {
      return;
    }
    this.session = session;
    this.generation += 1;
    if (this.element.open) {
      this.element.close();
    }
  }

  /** As setas, Home e End só movem o foco; Enter e Espaço ativam a aba em foco. */
  private onKey(event: KeyboardEvent, index: number, id: TabId): void {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      event.stopPropagation();
      this.activate(id);
      return;
    }
    const to = nextTab(index, event.key, this.tabs.length);
    if (to === undefined) {
      return;
    }
    event.preventDefault();
    event.stopPropagation(); // as setas aqui trocam de aba, não andam com o gerente
    this.tabs[to]?.focus();
  }

  private activate(id: TabId): void {
    if (id === this.active) {
      return;
    }
    this.active = id;
    this.paintTabs();
    void this.load(id);
  }

  private paintTabs(): void {
    this.tabs.forEach((tab, index) => {
      const selected = this.tabIds[index] === this.active;
      tab.setAttribute("aria-selected", selected ? "true" : "false");
      tab.tabIndex = selected ? 0 : -1;
    });
    this.panel?.setAttribute("aria-labelledby", `ficha-tab-${this.active}`);
  }

  private ours(token: number, tab: TabId): boolean {
    return token === this.generation && this.element.open && this.panel !== undefined &&
      this.panel.isConnected && this.active === tab;
  }

  private async load(tab: TabId): Promise<void> {
    const panel = this.panel;
    const client = this.client;
    const id = this.personId;
    if (panel === undefined || client === undefined || id === undefined) {
      return;
    }
    const token = ++this.generation;
    const loading = el("p", {}, LOADING[tab]);
    loading.setAttribute("role", "status");
    panel.replaceChildren(loading);
    try {
      if (tab === "ficha") {
        const ficha = await client.ficha(id);
        if (this.ours(token, tab)) {
          panel.replaceChildren(this.rows(ficha, this.role));
        }
      } else if (tab === "instrucoes") {
        const published = await client.instructions(id);
        if (this.ours(token, tab)) {
          panel.replaceChildren(...this.instructions(published));
        }
      } else {
        const memories = await client.memories(id);
        if (this.ours(token, tab)) {
          panel.replaceChildren(...this.memories(memories));
        }
      }
    } catch (error) {
      if (this.ours(token, tab)) {
        panel.replaceChildren(...this.failure(error, tab, panel));
      }
    }
  }

  private rows(ficha: DataFichaV1, role: ViewerRole | undefined): HTMLElement {
    return el("dl", { className: "ficha-rows" }, ...fichaRows(ficha, role).flatMap(({ id, label, value }) => [
      el("dt", {}, label),
      id === "card" ? el("dd", { className: "ficha-markdown" }, ...markdown(value)) : el("dd", {}, value),
    ]));
  }

  private instructions(published: CognitionInstructionsPublishedV1): HTMLElement[] {
    const sections = instructionSections(published);
    if (sections.length === 0) {
      return [el("p", {}, "A mente ainda não publicou as instruções.")];
    }
    const meter = programMeter(published);
    return [
      ...(meter === undefined ? [] : [meterBar(meter)]),
      ...sections.map(({ label, text, open }) =>
        foldingSection(label, open, el("div", { className: "ficha-markdown" }, ...markdown(text)))),
    ];
  }

  private memories(memories: LiveMemoriesV1): HTMLElement[] {
    const sections = memorySections(memories).map(({ label, open, entries }) => {
      const contents = entries.length === 0 ? [el("p", { className: "ficha-memory-text" }, "Nada por aqui.")] : entries.map(({ text, detail }) => el(
        "p",
        { className: "ficha-memory-text" },
        text,
        detail === undefined ? undefined : el("small", { className: "ficha-memory-detail" }, detail),
      ));
      return foldingSection(label, open, ...contents);
    });
    return [meterBar(beliefsMeter(memories)), el("p", { className: "ficha-memory-day" }, this.dayName(memories.day)), ...sections];
  }

  private failure(error: unknown, tab: TabId, panel: HTMLElement): HTMLElement[] {
    const message = el("p", {}, this.errorText(error, tab));
    message.setAttribute("role", "alert");
    if (tab === "ficha" || !(error instanceof FichaError) || error.status === undefined || error.status >= 500) {
      const retry = el("button", { className: "retro-button" }, "Tentar de novo");
      retry.type = "button";
      retry.addEventListener("click", () => {
        panel.focus();
        void this.load(tab);
      });
      return [message, retry];
    }
    return [message];
  }

  private errorText(error: unknown, tab: TabId): string {
    if (tab === "ficha") {
      return "A ficha não carregou.";
    }
    const status = error instanceof FichaError ? error.status : undefined;
    if (status === 404 && tab === "instrucoes") {
      return "A mente ainda não publicou as instruções.";
    }
    if (status === 403) {
      return tab === "instrucoes" ? "Sem permissão para ver as instruções." : "Sem permissão para ver as memórias.";
    }
    return "A mente não respondeu.";
  }
}
