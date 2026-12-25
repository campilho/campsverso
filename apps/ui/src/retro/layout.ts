/** O monitor maior (docs/design/briefing-tela-2.md, §6; ADR-0092): a partir de 1180 px de largura, a
 * sala escala para a altura que sobra da barra das pessoas (docs/design/briefing-tela-6.md, §1). O canvas do Phaser continua em 1x (640 x
 * 512); o CSS o amplia pela escala que esta conta dá, a maior que cabe nas duas medidas. */

/** Abaixo disso, o iPad e o celular, nada muda. */
export const BIG = "(min-width: 1180px)";

export const ROOM = { width: 640, height: 512 } as const;
const TILE = 32;

/** A barra de cima, o espaço entre as peças e a margem da página. */
const TOP = 44;
const GAP = 8;
const PAGE = 8;
/** O que o monitor tem além da tela: a borda e a moldura (40 px na altura) e as bordas dos lados
 * (44 px na largura). */
const MONITOR_HEIGHT = 40;
const MONITOR_WIDTH = 44;
/** A coluna da direita, o quadro e a conversa, nunca fica com menos que isso: com 472, o
 * iPad deitado mostra a sala em 1x, sem borrar o pixel. */
const RIGHT_MIN = 472;
/** Uma sala maior que 20 colunas só mostra mais colunas com o que passar disto: abaixo, não
 * cabem duas fichas lado a lado no quadro. */
const RIGHT_ROOMY = 600;
/** Numa janela muito baixa, a sala não encolhe além disso: a página rola. */
const SMALLEST = 0.75;

/** A altura da barra das pessoas: uma fila; duas no iPad deitado; e a mesma fila 20% maior nas telas
 * grandes. O CSS da barra (`counter.css`) usa os mesmos cortes. */
export function counterHeight(width: number): number {
  return width < 1280 ? 188 : width < 1800 ? 86 : 103;
}

export interface Layout {
  /** A escala da sala, fracionária. */
  readonly scale: number;
  /** A largura do monitor, a tela mais as bordas. */
  readonly monitor: number;
  /** Quantos pixels da sala, em 1x, a tela mostra na largura: a sala inteira, ou as colunas que
   * couberem de uma sala maior (ADR-0107), que então rola. */
  readonly view: number;
  /** O que sobra para o quadro e a conversa. */
  readonly right: number;
}

/** A escala é sempre a da sala de 20 colunas: uma sala mais larga não encolhe, ocupa a largura que
 * uma coluna da direita folgada deixa, em casas inteiras, e rola no resto. */
export function roomLayout(width: number, height: number, room: number = ROOM.width): Layout {
  const column = height - TOP - GAP - counterHeight(width) - GAP - PAGE;
  const byHeight = (column - MONITOR_HEIGHT) / ROOM.height;
  const byWidth = (width - 2 * PAGE - GAP - RIGHT_MIN - MONITOR_WIDTH) / ROOM.width;
  const scale = Math.max(SMALLEST, Math.min(byHeight, byWidth));
  const fits = Math.floor((width - 2 * PAGE - GAP - RIGHT_ROOMY - MONITOR_WIDTH) / scale / TILE) * TILE;
  const view = Math.max(Math.min(room, ROOM.width), Math.min(room, fits));
  const monitor = view * scale + MONITOR_WIDTH;
  return { scale, view, monitor, right: width - 2 * PAGE - GAP - monitor };
}
