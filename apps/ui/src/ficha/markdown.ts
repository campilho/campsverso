/** O Markdown seguro dos textos da ficha: só títulos, negrito, código entre crases, listas e
 * parágrafos. O resto (links, imagens, HTML, tabelas, blocos de código) fica como veio, em texto. */
import { el } from "../dom.ts";

export type Span =
  | { readonly kind: "text" | "code"; readonly text: string }
  | { readonly kind: "strong"; readonly spans: readonly Span[] };

export type Block =
  | { readonly kind: "heading"; readonly level: number; readonly spans: readonly Span[] }
  | { readonly kind: "paragraph"; readonly spans: readonly Span[] }
  /** `start` é o número do primeiro item; sem ele, a lista é de marcadores. */
  | { readonly kind: "list"; readonly start?: number; readonly items: readonly (readonly Block[])[] };

const HEADING = /^ {0,3}(#{1,6})[ \t]+(\S.*)$/;
const ITEM = /^([ \t]*)([-*+]|\d{1,9}[.)])([ \t]+)(\S.*)$/;
const RULE = /^[ \t]*([-*_])(?:[ \t]*\1){2,}[ \t]*$/;
const FENCE = /^[ \t]*(```|~~~)/;
/** O código, o link ou a imagem, a tag de HTML e a marca do negrito, nesta ordem. */
const TOKEN = /(?<!`)`([^`]+)`(?!`)|!?\[[^[\]\n]*\]\([^()\n]*\)|<!--[\s\S]*?-->|<[/!]?[a-z][^<>\n]*>|(?<!\*)\*\*(?!\*)/gi;
/** Daqui para dentro, uma lista em outra fica como texto: a leitura não afunda sem fim. */
const MAX_DEPTH = 8;

interface Item {
  readonly indent: number;
  /** A coluna em que o texto do item começa. */
  readonly offset: number;
  /** O número, numa lista numerada. */
  readonly order: number | undefined;
  readonly text: string;
}

function itemOf(line: string): Item | undefined {
  const [, indent, marker, gap, text] = ITEM.exec(line) ?? [];
  if (indent === undefined || marker === undefined || gap === undefined || text === undefined || RULE.test(line)) {
    return undefined;
  }
  const order = /^\d/.test(marker) ? Number.parseInt(marker, 10) : undefined;
  return { indent: indent.length, offset: indent.length + marker.length + gap.length, order, text };
}

function indentOf(line: string): number {
  return line.length - line.trimStart().length;
}

/** A linha que fecha o bloco de código aberto em `at`; sem fecho, não é um bloco. */
function fenceEnd(lines: readonly string[], at: number): number | undefined {
  const mark = FENCE.exec(lines[at] ?? "")?.[1];
  if (mark === undefined) {
    return undefined;
  }
  const end = lines.findIndex((line, index) => index > at && line.trim() === mark);
  return end === -1 ? undefined : end;
}

/** O título ou a lista que começa na linha. No meio de um parágrafo, só o número 1 abre uma lista:
 * "em\n2026. Depois" continua uma frase. */
function startsBlock(line: string, inside: boolean): boolean {
  const item = itemOf(line);
  return HEADING.test(line) || (item !== undefined && item.indent < 4 && (!inside || (item.order ?? 1) === 1));
}

export function parseSpans(text: string): Span[] {
  const outer: Span[] = [];
  let inner: Span[] | undefined; // o que veio depois de um ** que ainda não fechou
  let last = 0;
  const push = (kind: "text" | "code", value: string): void => {
    const spans = inner ?? outer;
    const before = spans.at(-1);
    if (kind === "text" && before?.kind === "text") {
      spans[spans.length - 1] = { kind, text: before.text + value };
    } else if (value !== "") {
      spans.push({ kind, text: value });
    }
  };
  for (const match of text.matchAll(TOKEN)) {
    const [token, code] = match;
    push("text", text.slice(last, match.index));
    last = match.index + token.length;
    if (code !== undefined) {
      push("code", code);
    } else if (token !== "**") {
      push("text", token);
    } else if (inner !== undefined && /\S/.test(text.charAt(match.index - 1))) {
      outer.push({ kind: "strong", spans: inner });
      inner = undefined;
    } else if (inner === undefined && /\S/.test(text.charAt(last))) {
      inner = [];
    } else {
      push("text", token);
    }
  }
  push("text", text.slice(last));
  if (inner !== undefined) { // o ** sem par volta a ser texto
    const rest = inner;
    inner = undefined;
    push("text", "**");
    for (const span of rest) {
      if (span.kind === "strong") {
        outer.push(span);
      } else {
        push(span.kind, span.text);
      }
    }
  }
  return outer;
}

/** As linhas do item que começa em `at`, sem o recuo dele, e a linha seguinte a elas. */
function itemLines(lines: readonly string[], at: number, item: Item): { readonly body: string[]; readonly next: number } {
  const body = [item.text];
  let next = at + 1;
  while (next < lines.length) {
    const line = lines[next] ?? "";
    const blank = line.trim() === "";
    // Depois de uma linha em branco, só o que está recuado ainda é do item.
    const follower = blank ? lines.slice(next).find((one) => one.trim() !== "") : line;
    if (follower === undefined) {
      break;
    }
    const inside = indentOf(follower) > item.indent;
    const afterBlank = blank || body.at(-1) === "";
    if (!inside && (afterBlank || itemOf(line) !== undefined || HEADING.test(line) || fenceEnd(lines, next) !== undefined)) {
      break;
    }
    body.push(blank ? "" : line.slice(Math.min(indentOf(line), item.offset)));
    next += 1;
  }
  return { body, next };
}

function parseLines(lines: readonly string[], depth: number): Block[] {
  const blocks: Block[] = [];
  const starts = (line: string, inside: boolean): boolean => depth < MAX_DEPTH && startsBlock(line, inside);
  let at = 0;
  while (at < lines.length) {
    const line = lines[at] ?? "";
    if (line.trim() === "") {
      at += 1;
      continue;
    }
    const fence = fenceEnd(lines, at);
    if (fence !== undefined) {
      blocks.push({ kind: "paragraph", spans: [{ kind: "text", text: lines.slice(at, fence + 1).join("\n") }] });
      at = fence + 1;
      continue;
    }
    const [, marks, title] = HEADING.exec(line) ?? [];
    if (marks !== undefined && title !== undefined) {
      blocks.push({ kind: "heading", level: marks.length, spans: parseSpans(title.replace(/[ \t]+#+[ \t]*$/, "").trimEnd()) });
      at += 1;
      continue;
    }
    const first = starts(line, false) ? itemOf(line) : undefined;
    if (first !== undefined) {
      const items: Block[][] = [];
      let item: Item | undefined = first;
      while (item !== undefined && (item.order === undefined) === (first.order === undefined)) {
        const { body, next } = itemLines(lines, at, item);
        items.push(parseLines(body, depth + 1));
        at = next;
        while (at < lines.length && (lines[at] ?? "").trim() === "") {
          at += 1;
        }
        item = itemOf(lines[at] ?? "");
      }
      blocks.push({ kind: "list", ...(first.order === undefined ? {} : { start: first.order }), items });
      continue;
    }
    const paragraph = [line];
    at += 1;
    while (at < lines.length && (lines[at] ?? "").trim() !== "" && !starts(lines[at] ?? "", true) && fenceEnd(lines, at) === undefined) {
      paragraph.push(lines[at] ?? "");
      at += 1;
    }
    blocks.push({ kind: "paragraph", spans: parseSpans(paragraph.join("\n")) });
  }
  return blocks;
}

export function parseMarkdown(text: string): Block[] {
  return parseLines(text.split(/\r?\n/), 0);
}

function spanNode(span: Span): Node | string {
  if (span.kind === "strong") {
    return el("strong", {}, ...span.spans.map(spanNode));
  }
  return span.kind === "code" ? el("code", {}, span.text) : span.text;
}

/** O título da janela é h2 e o de uma seção, h3: os do texto começam no h4. */
function headingTag(level: number): "h4" | "h5" | "h6" {
  return level === 1 ? "h4" : level === 2 ? "h5" : "h6";
}

function blockNode(block: Block): HTMLElement {
  if (block.kind === "heading") {
    return el(headingTag(block.level), {}, ...block.spans.map(spanNode));
  }
  if (block.kind === "paragraph") {
    return el("p", {}, ...block.spans.map(spanNode));
  }
  const items = block.items.map((item) => el("li", {}, ...item.map(blockNode)));
  if (block.start === undefined) {
    return el("ul", {}, ...items);
  }
  const list = el("ol", {}, ...items);
  list.start = block.start;
  return list;
}

/** Os elementos do texto, com os estilos de `.ficha-markdown` (retro.css). */
export function markdown(text: string): HTMLElement[] {
  return parseMarkdown(text).map(blockNode);
}
