/** A ficha de cada pessoa, aberta pelo retrato na lista do escritório (o M34, ADR-0105). */
import { el } from "../dom.ts";
import { tabsFor, type TabId, type ViewerRole } from "../ficha/access.ts";
import { FichaClient, FichaError } from "../ficha/api.ts";
import { fichaRows } from "../ficha/model.ts";
import { ofName } from "../locale.ts";
import { retroWindow } from "./about.ts";
import { nextTab } from "./tickets.ts";

type FichaPart = Exclude<TabId, "memorias">;

export class FichaDialog {
  private readonly element = el("dialog", { className: "retro-dialog ficha-dialog" });
  private personId: string | undefined;
  private request = 0;

  constructor(parent: HTMLElement, returnFocus: (id: string) => void) {
    this.element.setAttribute("aria-modal", "true");
    this.element.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.element.addEventListener("close", () => {
      if (!this.element.open && this.personId !== undefined) {
        const id = this.personId;
        this.personId = undefined;
        this.element.replaceChildren();
        returnFocus(id);
      }
    });
    parent.append(this.element);
  }

  close(): void {
    this.element.close();
  }

  open(id: string, name: string, role: ViewerRole | undefined): void {
    const tabs = tabsFor(role).flatMap(({ id: part, label }) => {
      if (part === "memorias") {
        return [];
      }
      const button = el("button", { className: "retro-tab" }, label);
      button.type = "button";
      button.id = `ficha-tab-${part}`;
      button.setAttribute("role", "tab");
      const panel = el("section", { className: "ficha-panel" });
      panel.id = `ficha-panel-${part}`;
      panel.tabIndex = 0;
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", button.id);
      button.setAttribute("aria-controls", panel.id);
      return [{ part, button, panel }];
    });
    const [first] = tabs;
    if (first === undefined) {
      return;
    }
    this.personId = id;
    const client = new FichaClient(role);
    const tablist = el("div", { className: "retro-tabs" }, ...tabs.map(({ button }) => button));
    tablist.setAttribute("role", "tablist");
    tablist.setAttribute("aria-label", "Seções da ficha");
    first.button.autofocus = true;

    let active: (typeof tabs)[number] | undefined;
    const tabStop = (focus: HTMLButtonElement): void => {
      for (const { button } of tabs) {
        button.tabIndex = button === focus ? 0 : -1;
      }
    };
    const activate = (tab: (typeof tabs)[number]): void => {
      if (tab === active) {
        return;
      }
      active?.panel.replaceChildren();
      active = tab;
      tabStop(tab.button);
      for (const item of tabs) {
        item.button.setAttribute("aria-selected", String(item === tab));
        item.panel.hidden = item !== tab;
      }
      void this.load(tab.panel, tab.part, client, id, role);
    };
    tabs.forEach((tab, index) => {
      tab.button.addEventListener("focus", () => { tabStop(tab.button); });
      // O botão nativo também dispara o clique com Enter ou Espaço.
      tab.button.addEventListener("click", () => {
        activate(tab);
        tab.button.focus();
      });
      tab.button.addEventListener("keydown", (event) => {
        const target = nextTab(index, event.key, tabs.length);
        if (target !== undefined) {
          event.preventDefault();
          tabs[target]?.button.focus();
        }
      });
    });
    tablist.addEventListener("focusout", (event) => {
      const target = event.relatedTarget;
      // Quem volta com Tab encontra a aba selecionada.
      if (active !== undefined && !(target instanceof Node && tablist.contains(target))) {
        tabStop(active.button);
      }
    });

    const window = retroWindow(`Ficha ${ofName(id, name)}`, () => { this.close(); }, tablist, ...tabs.map(({ panel }) => panel));
    this.element.replaceChildren(window);
    this.element.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
    activate(first);
    this.element.showModal();
    first.button.focus();
  }

  private async load(panel: HTMLElement, part: FichaPart, client: FichaClient, id: string, role: ViewerRole | undefined): Promise<void> {
    const request = ++this.request;
    const current = (): boolean => this.element.open && request === this.request;
    const loading = el("p", {}, part === "ficha" ? "Carregando a ficha…" : "Carregando as instruções…");
    loading.setAttribute("role", "status");
    panel.replaceChildren(loading);
    try {
      if (part === "ficha") {
        const ficha = await client.ficha(id);
        if (current()) {
          const rows = fichaRows(ficha, role).flatMap(({ label, value }) => [el("dt", {}, label), el("dd", {}, value)]);
          panel.replaceChildren(el("dl", { className: "ficha-rows" }, ...rows));
        }
      } else {
        const { parts } = await client.instructions(id);
        if (!current()) {
          return;
        }
        panel.replaceChildren(...parts.map(({ name, text }) => {
          const heading = el("h3");
          heading.textContent = name;
          const body = el("p", { className: "ficha-instructions-text" });
          body.textContent = text;
          return el("section", {}, heading, body);
        }));
      }
    } catch (error: unknown) {
      if (!current()) {
        return;
      }
      const status = error instanceof FichaError ? error.status : undefined;
      const message = el("p");
      message.setAttribute("role", "alert");
      if (status === 403) {
        message.textContent = "Você não tem permissão para ver esta parte da ficha.";
        panel.replaceChildren(message);
        return;
      }
      if (part === "instrucoes" && status === 404) {
        message.setAttribute("role", "status");
        message.textContent = "A mente ainda não publicou as instruções.";
        panel.replaceChildren(message);
        return;
      }
      message.textContent = part === "ficha" ? "A ficha não carregou." : "A mente não respondeu.";
      const retry = el("button", { className: "retro-button" }, "Tentar de novo");
      retry.type = "button";
      retry.addEventListener("click", () => {
        panel.focus();
        void this.load(panel, part, client, id, role);
      });
      panel.replaceChildren(message, retry);
    }
  }
}
