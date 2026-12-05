/** A mãozinha levantada sobre a cabeça do dev (o M29), em 16 x 16, no lugar do ícone da ação dentro
 * do balão. A folha dos ícones do escritório (`icones.png`) vem da sessão de arte e ainda não tem a
 * mão: até ter, ela é desenhada aqui, pixel a pixel, com o contorno e o creme dos balões. */

/** As linhas da mão: `o` o contorno, `s` a pele, `m` o punho da camisa e `.` o vazio. */
export const HAND_ICON: readonly string[] = [
  ".......oo.......",
  "....ooossooo....",
  "...ossossosso...",
  "...ossossossooo.",
  "...ossossossosso",
  ".ooossossossosso",
  "ossossossossosso",
  "ossossossossosso",
  "osssssssssssssso",
  ".ossssssssssssso",
  "..osssssssssssso",
  "...ossssssssssso",
  "...ossssssssssso",
  "....ossssssssso.",
  "....ommmmmmmmmo.",
  "....ommmmmmmmmo.",
];

export const HAND_COLORS: Readonly<Record<string, string>> = {
  o: "#1b1726", // o contorno da fala dos balões
  s: "#f2c38f",
  m: "#f4ead0", // o creme da etiqueta
};

/** A mão numa tela de 16 x 16, para virar uma textura. */
export function handCanvas(): HTMLCanvasElement {
  const canvas = document.createElement("canvas");
  canvas.width = HAND_ICON[0]?.length ?? 16;
  canvas.height = HAND_ICON.length;
  const context = canvas.getContext("2d");
  if (context !== null) {
    HAND_ICON.forEach((row, y) => {
      for (let x = 0; x < row.length; x++) {
        const color = HAND_COLORS[row.charAt(x)];
        if (color !== undefined) {
          context.fillStyle = color;
          context.fillRect(x, y, 1, 1);
        }
      }
    });
  }
  return canvas;
}
