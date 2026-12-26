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
const FENCE = /^[ \t]*(`{3,}(?!.*`)|~{3,})/;
const CODE = /(?<!`)`([^`]+)`(?!`)/g;
/** O código, o começo de um link, de uma imagem ou de HTML, e a marca do negrito. */
const TOKEN = new RegExp(`${CODE.source}|!?\\[|<|(?<!\\*)\\*\\*(?!\\*)`, "g");
/** Uma tag, com a barra do fechamento e o nome; um ">" entre aspas não a termina. */
const TAG = /<(?:(\/?)([a-z][\w:-]*)(?![\w:-])|![a-z])(?:(?:"[^"]*"|'[^']*'|[^<>"'])*|[^<>]*)>/gi;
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
  // O fecho usa o mesmo sinal e pode ser mais comprido que a abertura.
  const closes = (line: string): boolean => line.length >= mark.length && line === mark.charAt(0).repeat(line.length);
  const end = lines.findIndex((line, index) => index > at && closes(line.trim()));
  return end === -1 ? undefined : end;
}

/** Onde termina o HTML que começa em `at`: o comentário, ou tudo da abertura ao fechamento da tag.
 * Sem o fechamento, é só a tag. */
function htmlEnd(text: string, at: number): number | undefined {
  if (text.startsWith("<!--", at)) {
    const close = text.indexOf("-->", at + 4);
    return close === -1 ? undefined : close + 3;
  }
  let name: string | undefined;
  let depth = 1;
  let end: number | undefined;
  TAG.lastIndex = at;
  for (const match of text.matchAll(TAG)) {
    const [tag, slash, tagName] = match;
    const after = match.index + tag.length;
    if (name === undefined) {
      if (match.index !== at || /\n[ \t]*\n/.test(tag)) {
        return undefined;
      }
      end = after;
      if (tagName === undefined || slash === "/" || tag.endsWith("/>")) {
        return end;
      }
      name = tagName.toLowerCase();
    } else if (tagName?.toLowerCase() === name) {
      if (slash === "/") {
        end = after;
        depth -= 1;
      } else if (!tag.endsWith("/>")) {
        depth += 1;
      }
      if (depth === 0) {
        return end;
      }
    }
  }
  return end;
}

/** Depois do par do colchete ou do parêntese que abre em `at`, contando os de dentro. */
function pairEnd(text: string, at: number, open: string, close: string): number | undefined {
  if (text.charAt(at) !== open) {
    return undefined;
  }
  let depth = 0;
  for (let index = at; index < text.length; index += 1) {
    const char = text.charAt(index);
    if (char === "\\") {
      index += 1;
    } else if (char === open) {
      depth += 1;
    } else if (char === close) {
      depth -= 1;
      if (depth === 0) {
        return index + 1;
      }
    }
  }
  return undefined;
}

/** Onde termina o link ou a imagem que começa em `at`, com o destino inteiro. */
function linkEnd(text: string, at: number): number | undefined {
  const label = pairEnd(text, text.charAt(at) === "!" ? at + 1 : at, "[", "]");
  return label === undefined ? undefined : pairEnd(text, label, "(", ")");
}

/** A última linha do HTML aberto na linha `at`: ela mesma, quando nada passa para as de baixo.
 * Uma tag entre crases não abre nada. */
function htmlLastLine(lines: readonly string[], at: number): number {
  const line = (lines[at] ?? "").replace(CODE, (code) => " ".repeat(code.length));
  if (!line.includes("<")) {
    return at;
  }
  const text = [line, ...lines.slice(at + 1)].join("\n");
  let last = at;
  let limit = line.length;
  let start = text.indexOf("<");
  while (start !== -1 && start < limit) {
    const end = htmlEnd(text, start) ?? start + 1;
    while (end > limit) {
      last += 1;
      limit += 1 + (lines[last] ?? "").length;
    }
    start = text.indexOf("<", end);
  }
  return last;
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
  TOKEN.lastIndex = 0;
  for (let match = TOKEN.exec(text); match !== null; match = TOKEN.exec(text)) {
    const [token, code] = match;
    if (code === undefined && token !== "**") {
      const end = token === "<" ? htmlEnd(text, match.index) : linkEnd(text, match.index);
      if (end !== undefined) {
        push("text", text.slice(last, end));
        last = end;
        TOKEN.lastIndex = end; // as marcas de dentro não contam
      }
      continue;
    }
    push("text", text.slice(last, match.index));
    last = match.index + token.length;
    if (code !== undefined) {
      push("code", code);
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
  let next = htmlLastLine(lines, at) + 1;
  const body = [item.text, ...lines.slice(at + 1, next)];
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
    const after = htmlLastLine(lines, next) + 1;
    body.push(blank ? "" : line.slice(Math.min(indentOf(line), item.offset)), ...lines.slice(next + 1, after));
    next = after;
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
    if (marks !== undefined && title !== undefined && htmlLastLine(lines, at) === at) {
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
    const paragraph: string[] = [];
    do {
      const next = htmlLastLine(lines, at) + 1;
      paragraph.push(...lines.slice(at, next));
      at = next;
    } while (at < lines.length && (lines[at] ?? "").trim() !== "" && !starts(lines[at] ?? "", true) && fenceEnd(lines, at) === undefined);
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
