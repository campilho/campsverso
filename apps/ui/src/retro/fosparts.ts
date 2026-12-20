/** As peças da janela do FOS 9000: os botões, os campos e o texto curto (o M36, ADR-0107). */
import { el } from "../dom.ts";

export function button(text: string, className: string, onClick: () => void): HTMLButtonElement {
  const node = el("button", { className: `retro-button ${className}`.trim() }, text);
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

/** Os botões de decidir têm um quadradinho da cor: azul aprova, vermelho recusa (o desenho). */
export function decide(text: string, color: "azul" | "vermelho" | "ambar", onClick: () => void): HTMLButtonElement {
  const node = button(text, "fos-decide", onClick);
  node.prepend(el("i", { className: `fos-square ${color}` }));
  return node;
}

export function field(label: string, input: HTMLElement): HTMLElement {
  return el("label", { className: "fos-field" }, el("span", {}, label), input);
}

export function input(value: string, max: number, placeholder = ""): HTMLInputElement {
  const node = el("input", { className: "retro-input" });
  node.value = value;
  node.maxLength = max;
  node.placeholder = placeholder;
  return node;
}

export function select(label: string, options: readonly (readonly [string, string])[], value: string, onPick: (value: string) => void): HTMLSelectElement {
  const node = el("select", { className: "fos-select" });
  node.setAttribute("aria-label", label);
  for (const [id, text] of options) {
    const option = el("option", {}, text);
    option.value = id;
    option.selected = id === value;
    node.append(option);
  }
  node.addEventListener("change", () => { onPick(node.value); });
  return node;
}

export function shorten(text: string, limit: number): string {
  return text.length > limit ? `${text.slice(0, limit - 1)}…` : text;
}
