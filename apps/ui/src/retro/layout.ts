/** O monitor maior (docs/design/briefing-tela-2.md, §6; ADR-0092): a partir de 1180 px de largura, a
 * barra de baixo sai e a sala escala para a altura toda. O canvas do Phaser continua em 1x (640 x
 * 512); o CSS o amplia pela escala que esta conta dá, a maior que cabe nas duas medidas. */

/** Abaixo disso, o iPad e o celular, nada muda. */
export const BIG = "(min-width: 1180px)";

export const ROOM = { width: 640, height: 512 } as const;
const TILE = 32;

/** A barra de cima, o espaço entre as peças e a margem da página. */
const TOP = 44;
const GAP = 8;
const PAGE = 8;
/** O que o monitor tem além da tela: a borda, o topo, a moldura, o espaço e o painel (102 px na
 * altura) e as bordas dos lados (44 px na largura). */
const MONITOR_HEIGHT = 102;
const MONITOR_WIDTH = 44;
/** A coluna da direita, o quadro e a conversa, nunca fica com menos que isso. */
const RIGHT_MIN = 400;
/** Uma sala maior que 20 colunas só mostra mais colunas com o que passar disto: abaixo, as abas do
 * quadro cortam o nome (20/dez, no escritório vivo, numa janela de 1456 x 819). */
const RIGHT_ROOMY = 540;
/** Numa janela muito baixa, a sala não encolhe além disso: a página rola. */
const SMALLEST = 0.75;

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
  const column = height - TOP - GAP - PAGE;
  const byHeight = (column - MONITOR_HEIGHT) / ROOM.height;
  const byWidth = (width - 2 * PAGE - GAP - RIGHT_MIN - MONITOR_WIDTH) / ROOM.width;
  const scale = Math.max(SMALLEST, Math.min(byHeight, byWidth));
  const fits = Math.floor((width - 2 * PAGE - GAP - RIGHT_ROOMY - MONITOR_WIDTH) / scale / TILE) * TILE;
  const view = Math.max(Math.min(room, ROOM.width), Math.min(room, fits));
  const monitor = view * scale + MONITOR_WIDTH;
  return { scale, view, monitor, right: width - 2 * PAGE - GAP - monitor };
}

/** Os degraus da linha das pessoas no painel do monitor maior, do chip inteiro ao menor: duas linhas
 * de chips compactos, com o nome e o que fazem; o que fazem só no ícone; os robôs só no rosto; e os
 * robôs num rosto só, com o "+N" dos outros (`bench`, 3/dez: o terceiro robô, o telefone). */
export const SHRINK = ["compact", "tiny", "mini", "bench"] as const;
export type Shrink = (typeof SHRINK)[number];

/** Os degraus que a linha precisa para caber: o primeiro conjunto, do nenhum ao todos, que
 * `over` diz que não transborda; se nada couber, todos (e a linha rola de lado). */
export function shrinkSteps(over: (steps: readonly Shrink[]) => boolean): Shrink[] {
  for (let count = 0; count < SHRINK.length; count++) {
    const steps = SHRINK.slice(0, count);
    if (!over(steps)) {
      return steps;
    }
  }
  return [...SHRINK];
}
