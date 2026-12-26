/** Os medidores de tamanho da ficha, sem DOM. É só um aviso: nada é cortado nem bloqueado. */
import type { CognitionInstructionsPublishedV1, LiveMemoriesV1 } from "@campsverso/contracts";

/** Os três números para ajustar: os dois limites, em letras, e a partir de quantos % avisa. */
export const PROGRAM_LIMIT = 12_000;
export const BELIEFS_LIMIT = 4_000;
export const NEAR_PERCENT = 80;

/** O que o dev leva para programar. */
const PROGRAM_PARTS: readonly string[] = ["maos", "fos", "regras"];

export interface Meter {
  /** O total real, mesmo acima do limite. */
  readonly total: number;
  readonly limit: number;
  readonly label: string;
  /** Sem aviso, o campo não vem. */
  readonly warning?: string;
}

/** O medidor de Programar, das partes como a mente as publicou, antes de separar o começo comum.
 * Quem não tem a parte `maos` não programa e fica sem ele: o gerente também publica `regras`. */
export function programMeter({ parts }: Pick<CognitionInstructionsPublishedV1, "parts">): Meter | undefined {
  const all: readonly { readonly name: string; readonly text: string }[] = parts;
  if (!all.some(({ name }) => name === "maos")) {
    return undefined;
  }
  return meter("Programar", all.filter(({ name }) => PROGRAM_PARTS.includes(name)).map(({ text }) => text), PROGRAM_LIMIT);
}

/** O medidor das crenças: só o texto delas, sem a confiança nem a marca de retirada. */
export function beliefsMeter({ beliefs }: Pick<LiveMemoriesV1, "beliefs">): Meter {
  return meter("Crenças", beliefs.map(({ statement }) => statement), BELIEFS_LIMIT);
}

function meter(name: string, texts: readonly string[], limit: number): Meter {
  // Por caractere, e não por unidade UTF-16: um emoji conta uma letra, como no Python.
  const total = texts.reduce((sum, text) => sum + Array.from(text).length, 0);
  const label = `${name}: ${total.toLocaleString("pt-BR")} de ${limit.toLocaleString("pt-BR")} letras`;
  const warning = warningFor(total, limit);
  return { total, limit, label, ...(warning === undefined ? {} : { warning }) };
}

function warningFor(total: number, limit: number): string | undefined {
  if (total > limit) {
    return "Passou do limite";
  }
  return total * 100 >= limit * NEAR_PERCENT ? "Perto do limite" : undefined;
}
