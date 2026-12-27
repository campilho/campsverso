/** Os ícones da tela 6 que a folha dos ícones não tem (docs/design/briefing-tela-6.md, §3 e §4): a
 * fala e o telefone do quadrado da conversa, em casas de 16 x 16, e as marcas do CI no canhoto da
 * ficha, em 12 x 12. O CSS os colore: `#` é o contorno, `o` o fundo, `x` o detalhe, e `y` e `z` os
 * botões e os cursores dos ícones dos papéis. */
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

const CLOCK = [
  "............",
  "....###.....",
  "..##ooo##...",
  ".#ooo#ooo#..",
  ".#ooo#ooo#..",
  "#oooo#oooo#.",
  "#oooo###oo#.",
  "#ooooooooo#.",
  ".#ooooooo#..",
  ".#ooooooo#..",
  "..##ooo##...",
  "....###.....",
];
const CHECK = [
  "............",
  "....###.....",
  "..##ooo##...",
  ".#ooooooo#..",
  ".#ooooooo#..",
  "#oooooxxoo#.",
  "#ooxoxxooo#.",
  "#ooxxxxooo#.",
  ".#ooxxooo#..",
  ".#ooooooo#..",
  "..##ooo##...",
  "....###.....",
];
const CROSS = [
  "............",
  ".#########..",
  "#ooooooooo#.",
  "#ooooooooo#.",
  "#ooxxooxoo#.",
  "#oooxxxxoo#.",
  "#ooooxxooo#.",
  "#oooxxxxoo#.",
  "#ooxxooxoo#.",
  "#ooooooooo#.",
  "#ooooooooo#.",
  ".#########..",
];

const SVG = "http://www.w3.org/2000/svg";
const PARTS = { "#": "line", o: "fill", x: "mark", y: "gold", z: "extra" } as const;

/** Um quadradinho por casa com aquele sinal. */
function cells(rows: readonly string[], sign: string): string {
  return rows.flatMap((row, y) => Array.from({ length: row.length }, (_, x) => (row.charAt(x) === sign ? `M${String(x)} ${String(y)}h1v1h-1z` : ""))).join("");
}

function icon(rows: readonly string[], name: string): SVGSVGElement {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", `0 0 ${String(rows.length)} ${String(rows.length)}`);
  svg.setAttribute("class", `pixel-icon ${name}`);
  svg.setAttribute("aria-hidden", "true");
  for (const [sign, part] of Object.entries(PARTS)) {
    const drawn = cells(rows, sign);
    if (drawn === "") {
      continue;
    }
    const path = document.createElementNS(SVG, "path");
    path.setAttribute("class", part);
    path.setAttribute("d", drawn);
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

/** Em que pé está a entrega: o CI rodando, o que passou e o que falhou. */
export type MarkIcon = "clock" | "check" | "cross";

const MARK_ROWS: Readonly<Record<MarkIcon, readonly string[]>> = { clock: CLOCK, check: CHECK, cross: CROSS };

export function markIcon(mark: MarkIcon): SVGSVGElement {
  return icon(MARK_ROWS[mark], `mark-icon ${mark}`);
}

/** O papel de quem entrou (a §6): a chave, os controles, o controle do videogame e o olho. */
export type Role = "owner" | "operator" | "player" | "guest";

const ROLE_ROWS: Readonly<Record<Role, readonly string[]>> = {
  owner: [
    "................",
    "................",
    "................",
    "...###..........",
    "..#ooo#.........",
    ".#ooooo#######..",
    "#oo###oooooooo#.",
    "#oo###oooooooo#.",
    "#oo###oo###o#o#.",
    ".#ooooo#..#o#o#.",
    "..#ooo#....##o#.",
    "...###.......#..",
    "................",
    "................",
    "................",
    "................",
  ],
  operator: [
    ".#############..",
    "#ooooooooooooo#.",
    "#ooooooooooooo#.",
    "#ooxoooxoooxoo#.",
    "#ooxoozzzooxoo#.",
    "#ooxoozzzooxoo#.",
    "#ooxoooxoooxoo#.",
    "#ooxoooxoozzzo#.",
    "#ozzzooxoozzzo#.",
    "#ozzzooxoooxoo#.",
    "#ooooooooooooo#.",
    "#ooooooooooooo#.",
    "#ooooooooooooo#.",
    "#ooooooooooooo#.",
    ".#############..",
    "................",
  ],
  player: [
    "................",
    "................",
    "................",
    "..############..",
    ".#oooooooooooo#.",
    ".#ooxooooooooo#.",
    "#ooxxxoooooozoo#",
    "#oooxoooooyoooo#",
    "#oooooooooooooo#",
    "#oooooooooooooo#",
    "#ooo########ooo#",
    ".###........###.",
    "................",
    "................",
    "................",
    "................",
  ],
  guest: [
    "................",
    "................",
    "................",
    ".....######.....",
    "...##oooooo##...",
    "..#oooxxxoooo#..",
    ".##ooxxxxxooo##.",
    "#ooooxx##xooooo#",
    "#ooooxx##xooooo#",
    ".##oooxxxoooo##.",
    "..#oooooooooo#..",
    "...##oooooo##...",
    ".....######.....",
    "................",
    "................",
    "................",
  ],
};

export function roleIcon(role: Role): SVGSVGElement {
  return icon(ROLE_ROWS[role], `role-icon ${role}`);
}
