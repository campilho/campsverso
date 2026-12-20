/** As peças pequenas das telas do projeto (o M37, ADR-0108): o rosto, a marca da tarefa, a etiqueta
 * da função, a barra de segmentos, e o redesenho que não tira o foco nem a rolagem de quem está
 * escrevendo. */
import type { ObserverState } from "@campsverso/contracts";

import { el } from "../dom.ts";
import { choicesOf } from "../locale.ts";
import type { FaceCache } from "./faces.ts";
import { MARKS, type Mark } from "./tasks.ts";

/** O nome de quem está no mundo ou no elenco; sem nenhum, o id com a primeira letra maiúscula. */
export function personName(state: ObserverState, id: string): string {
  return state.entities[id]?.display_name ?? choicesOf("assignee").find(([dev]) => dev === id)?.[1] ?? id.charAt(0).toUpperCase() + id.slice(1);
}

/** Os devs do elenco, na ordem do mundo: os da sala e os que o locale conhece. */
export function castOf(state: ObserverState): string[] {
  const found = new Set(choicesOf("assignee").map(([id]) => id));
  for (const [id, entity] of Object.entries(state.entities)) {
    if (entity?.kind === "avatar" && entity.attributes.papel === "dev") {
      found.add(id);
    }
  }
  return [...found].sort();
}

export function faceOf(faces: FaceCache, id: string, name: string, size: "small" | "big" = "small"): HTMLElement {
  const url = faces.url(id);
  if (url === undefined) {
    return el("span", { className: `retro-face-small empty ${size}` });
  }
  const image = el("img", { className: `retro-face-small ${size}`, title: name });
  image.src = url;
  image.alt = name;
  return image;
}

/** A marca da tarefa: o símbolo numa bolinha, com o nome para o leitor de tela. */
export function markNode(mark: Mark): HTMLElement {
  const node = el("span", { className: `task-mark ${mark}`, title: MARKS[mark].name }, MARKS[mark].sign);
  node.setAttribute("role", "img");
  node.setAttribute("aria-label", MARKS[mark].name);
  return node;
}

export function functionTag(fn: string | undefined): HTMLElement | undefined {
  return fn === undefined || fn === "" ? undefined : el("span", { className: `task-fn ${fn}` }, fn);
}

/** A barra com um segmento por tarefa. */
export function segmentsBar(segments: readonly Mark[], label: string): HTMLElement {
  const bar = el("span", { className: "task-segments" }, ...segments.map((mark) => el("i", { className: mark })));
  bar.setAttribute("role", "img");
  bar.setAttribute("aria-label", label);
  return bar;
}

/** A barra do gasto: até o teto, vermelha perto dele. */
export function spendBar(spent: number, limit: number): HTMLElement {
  const share = limit <= 0 ? 0 : Math.min(1, spent / limit);
  const fill = el("i", { className: share >= 0.8 ? "hot" : "" });
  fill.style.width = `${String(Math.round(share * 100))}%`;
  return el("span", { className: "task-spend" }, fill);
}

export function plainButton(label: string, className: string, onClick: () => void, enabled = true, keep = ""): HTMLButtonElement {
  const node = el("button", { className: `retro-button${className === "" ? "" : ` ${className}`}` }, label);
  node.type = "button";
  node.disabled = !enabled;
  if (keep !== "") {
    node.dataset.keep = keep;
  }
  node.addEventListener("click", onClick);
  return node;
}

/** Troca o conteúdo sem tirar de quem usa o foco, nem a rolagem: o foco volta à peça com o mesmo
 * `data-keep`, e cada parte que rola (`data-scroll`) volta ao mesmo lugar. */
export function swap(root: HTMLElement, ...content: HTMLElement[]): void {
  const active = document.activeElement;
  const keep = active instanceof HTMLElement && root.contains(active) ? active.dataset.keep : undefined;
  const cursor = active instanceof HTMLInputElement || active instanceof HTMLTextAreaElement ? ([active.selectionStart, active.selectionEnd] as const) : undefined;
  const scrolls = new Map([...root.querySelectorAll<HTMLElement>("[data-scroll]")].map((node) => [node.dataset.scroll ?? "", node.scrollTop]));
  root.replaceChildren(...content);
  for (const node of root.querySelectorAll<HTMLElement>("[data-scroll]")) {
    node.scrollTop = scrolls.get(node.dataset.scroll ?? "") ?? 0;
  }
  if (keep === undefined) {
    return;
  }
  const again = [...root.querySelectorAll<HTMLElement>("[data-keep]")].find((node) => node.dataset.keep === keep);
  again?.focus({ preventScroll: true });
  if ((again instanceof HTMLInputElement || again instanceof HTMLTextAreaElement) && cursor !== undefined && cursor[0] !== null) {
    again.setSelectionRange(cursor[0], cursor[1]);
  }
}
