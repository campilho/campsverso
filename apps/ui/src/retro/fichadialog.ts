/** A ficha de cada pessoa, aberta pelo retrato na lista do escritório (o M34, ADR-0105). */
import { el } from "../dom.ts";
import { allowedTab, type ViewerRole } from "../ficha/access.ts";
import { FichaClient } from "../ficha/api.ts";
import { fichaRows } from "../ficha/model.ts";
import { ofName } from "../locale.ts";
import { retroWindow } from "./about.ts";

export class FichaDialog {
  private readonly element = el("dialog", { className: "retro-dialog ficha-dialog" });
  private personId: string | undefined;

  constructor(parent: HTMLElement, returnFocus: (id: string) => void) {
    this.element.setAttribute("aria-modal", "true");
    this.element.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.element.addEventListener("close", () => {
      if (!this.element.open && this.personId !== undefined) {
        returnFocus(this.personId);
        this.personId = undefined;
      }
    });
    parent.append(this.element);
  }

  open(id: string, name: string, role: ViewerRole | undefined): void {
    const sheet = allowedTab(role, "ficha");
    if (sheet === undefined) {
      return;
    }
    this.personId = id;
    const tab = el("button", { className: "retro-tab" }, sheet.label);
    tab.type = "button";
    tab.id = "ficha-tab";
    tab.autofocus = true;
    tab.setAttribute("role", "tab");
    tab.setAttribute("aria-selected", "true");
    const tabs = el("div", { className: "retro-tabs" }, tab);
    tabs.setAttribute("role", "tablist");
    tabs.setAttribute("aria-label", "Seções da ficha");
    const panel = el("section", { className: "ficha-panel" });
    panel.id = "ficha-panel";
    panel.tabIndex = 0;
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", tab.id);
    tab.setAttribute("aria-controls", panel.id);

    const window = retroWindow(`Ficha ${ofName(id, name)}`, () => { this.element.close(); }, tabs, panel);
    this.element.replaceChildren(window);
    this.element.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
    this.element.showModal();
    void this.load(panel, new FichaClient(role), id, role);
  }

  private async load(panel: HTMLElement, client: FichaClient, id: string, role: ViewerRole | undefined): Promise<void> {
    const loading = el("p", {}, "Carregando a ficha…");
    loading.setAttribute("role", "status");
    panel.replaceChildren(loading);
    try {
      const ficha = await client.ficha(id);
      // Cada abertura tem seu painel. Uma resposta atrasada não pinta a ficha seguinte.
      if (this.element.open && panel.isConnected) {
        panel.replaceChildren(el("dl", { className: "ficha-rows" }, ...fichaRows(ficha, role).flatMap(({ label, value }) => [
          el("dt", {}, label),
          el("dd", {}, value),
        ])));
      }
    } catch {
      if (this.element.open && panel.isConnected) {
        const message = el("p", {}, "A ficha não carregou.");
        message.setAttribute("role", "alert");
        const retry = el("button", { className: "retro-button" }, "Tentar de novo");
        retry.type = "button";
        retry.addEventListener("click", () => {
          panel.focus();
          void this.load(panel, client, id, role);
        });
        panel.replaceChildren(message, retry);
      }
    }
  }
}
