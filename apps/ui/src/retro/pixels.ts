/** Os dois ícones do quadrado da conversa que a folha dos ícones não tem (docs/design/
 * briefing-tela-6.md, §4): a fala e o telefone, desenhados em casas de 16 x 16 e coloridos pelo
 * CSS: `#` é o contorno, `o` o fundo e `x` o detalhe. */
const SPEECH = [
  "................",
  "................",
  "..###########...",
  ".#ooooooooooo#..",
  ".#ooooooooooo#..",
  ".#ooooooooooo#..",
  ".#oxxoxxoxxoo#..",
  ".#oxxoxxoxxoo#..",
  ".#ooooooooooo#..",
  ".#ooooooooooo#..",
  "..##ooo######...",
  "...#oo#.........",
  "...#o#..........",
  "...##...........",
  "................",
  "................",
];
const PHONE = [
  ".........##.....",
  ".........##.....",
  "....#######.....",
  "....#ooooo#.....",
  "....#oxxxo#.....",
  "....#oxxxo#.....",
  "....#oxxxo#.....",
  "....#ooooo#.....",
  "....#o#o#o#.....",
  "....#ooooo#.....",
  "....#o#o#o#.....",
  "....#ooooo#.....",
  "....#o#o#o#.....",
  "....#ooooo#.....",
  "....#######.....",
  "................",
];

const SVG = "http://www.w3.org/2000/svg";
const PARTS = { "#": "line", o: "fill", x: "mark" } as const;

/** Um quadradinho por casa com aquele sinal. */
function cells(rows: readonly string[], sign: string): string {
  return rows.flatMap((row, y) => Array.from({ length: row.length }, (_, x) => (row.charAt(x) === sign ? `M${String(x)} ${String(y)}h1v1h-1z` : ""))).join("");
}

function icon(rows: readonly string[], name: string): SVGSVGElement {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 16 16");
  svg.setAttribute("class", `pixel-icon ${name}`);
  svg.setAttribute("aria-hidden", "true");
  for (const [sign, part] of Object.entries(PARTS)) {
    const path = document.createElementNS(SVG, "path");
    path.setAttribute("class", part);
    path.setAttribute("d", cells(rows, sign));
    svg.append(path);
  }
  return svg;
}

export function speechIcon(): SVGSVGElement {
  return icon(SPEECH, "speech");
}

export function phoneIcon(): SVGSVGElement {
  return icon(PHONE, "phone");
}
