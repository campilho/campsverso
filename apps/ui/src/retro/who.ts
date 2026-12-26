/** Quem entrou, e o "Sair" (docs/design/briefing-tela-6.md, §6): o botão no fim da barra de cima, com
 * o ícone do papel e o login, e a janelinha que ele abre. Só aparece quando o gateway pede o login:
 * sem ele, quem está na tela é o proprietário local, e não há sessão para encerrar. No celular, a mesma cabeça
 * fica no "Mais" (`phone.ts`). */
import { el } from "../dom.ts";
import { plainButton } from "./bits.ts";
import { roleIcon, type Role } from "./pixels.ts";

/** O que cada papel pode, como o `config/papeis.yaml` diz ao gateway; quem confere é ele. */
const ROLES: Readonly<Record<Role, { readonly name: string; readonly may: string }>> = {
  owner: { name: "proprietário", may: "Pode tudo, e toma o gerente de outra pessoa." },
  operator: { name: "operador", may: "Vê a tela do operador e assume o gerente, se estiver livre." },
  player: { name: "jogador", may: "Assume o gerente, se estiver livre. Não abre nem muda projetos." },
  guest: { name: "convidado", may: "Só assiste: não fala, não responde e não assume." },
};

/** O papel tem a visão do operador: sem ela, a troca de visão não aparece. */
export function seesOperator(role: Role | undefined): boolean {
  return role === undefined || role === "owner" || role === "operator";
}

export interface WhoInput {
  readonly login: string;
  readonly role: Role;
  /** O gerente está com esta tela: sair o solta antes. */
  readonly mine: boolean;
  /** A saída já começou: o gerente está sendo solto. */
  readonly leaving: boolean;
}

export interface WhoView {
  readonly role: Role;
  readonly login: string;
  readonly roleName: string;
  readonly may: string;
  readonly exit: string;
  readonly enabled: boolean;
}

export function whoView(input: WhoInput): WhoView {
  const { name, may } = ROLES[input.role];
  return {
    role: input.role,
    login: input.login,
    roleName: name,
    may,
    exit: input.leaving ? "Soltando o gerente…" : input.mine ? "Soltar e sair" : "Sair",
    enabled: !input.leaving,
  };
}

/** "Entrou como camps, proprietário", com o ícone do papel. */
export function whoHead(view: WhoView): HTMLElement {
  return el("div", { className: "who-head" }, roleIcon(view.role), el("p", {}, "Entrou como", el("br"), el("b", {}, view.login), " ", el("span", { className: "who-role" }, view.roleName)));
}

export class WhoMenu {
  readonly element: HTMLElement;
  private readonly toggle: HTMLButtonElement;
  private readonly panel = el("section", { className: "who-panel" });
  private readonly exit: () => void;
  private shown = "";

  constructor(exit: () => void) {
    this.exit = exit;
    this.toggle = el("button", { className: "who-toggle" });
    this.toggle.type = "button";
    this.toggle.setAttribute("aria-haspopup", "dialog");
    this.toggle.setAttribute("aria-controls", "retro-quem-entrou");
    this.toggle.addEventListener("click", () => { this.show(this.panel.hidden !== false); });
    this.panel.id = "retro-quem-entrou";
    this.panel.setAttribute("role", "dialog");
    this.panel.setAttribute("aria-label", "Quem entrou");
    this.element = el("div", { className: "retro-who" }, this.toggle, this.panel);
    this.element.hidden = true;
    this.element.addEventListener("focusout", (event) => {
      if (event.relatedTarget instanceof Node && !this.element.contains(event.relatedTarget)) {
        this.show(false);
      }
    });
    this.element.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !this.panel.hidden) {
        event.stopPropagation(); // o Esc fecha uma coisa por vez
        this.show(false);
        this.toggle.focus();
      }
    });
    // O canvas do mapa não recebe o foco: o clique fora fecha a janelinha.
    document.addEventListener(
      "pointerdown",
      (event) => {
        if (!this.panel.hidden && !(event.target instanceof Node && this.element.contains(event.target))) {
          this.show(false);
        }
      },
      { capture: true },
    );
    this.show(false);
  }

  render(view: WhoView | undefined): void {
    const key = JSON.stringify(view ?? null);
    if (key === this.shown) {
      return; // refazer o botão sem mudança engoliria cliques
    }
    this.shown = key;
    this.element.hidden = view === undefined;
    if (view === undefined) {
      this.show(false);
      return;
    }
    const inside = this.panel.contains(document.activeElement);
    this.toggle.replaceChildren(roleIcon(view.role), el("span", { className: "who-login" }, view.login), el("i", { className: "who-arrow" }));
    this.toggle.setAttribute("aria-label", `Entrou como ${view.login}, ${view.roleName}`);
    const exit = plainButton(view.exit, "who-exit", () => { this.exit(); }, view.enabled);
    this.panel.replaceChildren(
      whoHead(view),
      el("p", { className: "who-may" }, view.may),
      exit,
    );
    if (inside) {
      (view.enabled ? exit : this.toggle).focus();
    }
  }

  private show(open: boolean): void {
    this.panel.hidden = !open;
    this.toggle.setAttribute("aria-expanded", String(open));
    if (open) {
      this.panel.querySelector<HTMLButtonElement>(".who-exit")?.focus();
    }
  }
}
