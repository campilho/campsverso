/** A ficha de cada pessoa, aberta pelo retrato na lista do escritório (o M34, ADR-0105). */
import type { CognitionInstructionsPublishedV1, DataFichaV1 } from "@campsverso/contracts";

import { el } from "../dom.ts";
import { allowedTab, tabsFor, type TabId, type ViewerRole } from "../ficha/access.ts";
import { FichaClient, FichaError } from "../ficha/api.ts";
import { fichaRows } from "../ficha/model.ts";
import { ofName } from "../locale.ts";
import { retroWindow } from "./about.ts";
import { nextTab } from "./tickets.ts";

/** As abas que a janela já mostra: as instruções entraram no pedido 8; as memórias, depois. */
type ShownTab = Extract<TabId, "ficha" | "instrucoes">;

export class FichaDialog {
  private readonly element = el("dialog", { className: "retro-dialog ficha-dialog" });
  private personId: string | undefined;
  private role: ViewerRole | undefined;
  private client: FichaClient | undefined;
  private panel: HTMLElement | undefined;
  private tabs: HTMLButtonElement[] = [];
  private tabIds: ShownTab[] = [];
  private active: ShownTab = "ficha";
  /** O número da consulta de agora: a resposta de um número velho não pinta o painel. */
  private generation = 0;
  /** A sessão desta tela (cada welcome abre uma nova): a troca fecha a janela e descarta a consulta. */
  private session = "";

  constructor(parent: HTMLElement, returnFocus: (id: string) => void) {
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
    const views = tabsFor(role).filter((view) => view.id === "ficha" || view.id === "instrucoes");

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
      tab.addEventListener("click", () => { this.activate(view.id as ShownTab); });
      tab.addEventListener("keydown", (event) => { this.onKey(event, index, view.id as ShownTab); });
      this.tabs.push(tab);
      this.tabIds.push(view.id as ShownTab);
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
  private onKey(event: KeyboardEvent, index: number, id: ShownTab): void {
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

  private activate(id: ShownTab): void {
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

  private ours(token: number, tab: ShownTab): boolean {
    return token === this.generation && this.element.open && this.panel !== undefined &&
      this.panel.isConnected && this.active === tab;
  }

  private async load(tab: ShownTab): Promise<void> {
    const panel = this.panel;
    const client = this.client;
    const id = this.personId;
    if (panel === undefined || client === undefined || id === undefined) {
      return;
    }
    const token = ++this.generation;
    const loading = el("p", {}, tab === "ficha" ? "Carregando a ficha…" : "Carregando as instruções…");
    loading.setAttribute("role", "status");
    panel.replaceChildren(loading);
    try {
      if (tab === "ficha") {
        const ficha = await client.ficha(id);
        if (this.ours(token, tab)) {
          panel.replaceChildren(this.rows(ficha, this.role));
        }
      } else {
        const published = await client.instructions(id);
        if (this.ours(token, tab)) {
          panel.replaceChildren(...this.instructions(published));
        }
      }
    } catch (error) {
      if (this.ours(token, tab)) {
        panel.replaceChildren(...this.failure(error, tab, panel));
      }
    }
  }

  private rows(ficha: DataFichaV1, role: ViewerRole | undefined): HTMLElement {
    return el("dl", { className: "ficha-rows" }, ...fichaRows(ficha, role).flatMap(({ label, value }) => [
      el("dt", {}, label),
      el("dd", {}, value),
    ]));
  }

  private instructions(published: CognitionInstructionsPublishedV1): HTMLElement[] {
    const parts: readonly { readonly name: string; readonly text: string }[] = published.parts;
    if (parts.length === 0) {
      return [el("p", {}, "A mente ainda não publicou as instruções.")];
    }
    return parts.map((part) => el(
      "section",
      { className: "ficha-instruction" },
      el("h3", { className: "ficha-instruction-name" }, part.name),
      el("p", { className: "ficha-instruction-text" }, part.text),
    ));
  }

  private failure(error: unknown, tab: ShownTab, panel: HTMLElement): HTMLElement[] {
    const message = el("p", {}, tab === "ficha" ? "A ficha não carregou." : this.instructionsError(error));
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

  private instructionsError(error: unknown): string {
    if (!(error instanceof FichaError) || error.status === undefined) {
      return "A mente não respondeu.";
    }
    if (error.status === 404) {
      return "A mente ainda não publicou as instruções.";
    }
    if (error.status === 403) {
      return "Sem permissão para ver as instruções.";
    }
    return "A mente não respondeu.";
  }
}
