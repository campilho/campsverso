/** O recado do telefone (o M29, ADR-0098, decisão 8; o passo 5), em funções puras: o texto que o
 * usuário manda pela linha sem citar uma pergunta. O kernel o publica em `observer`
 * (`office.phone.noted.v1`), e nenhuma mente o lê; a tela o põe na conversa, como "Camps
 * (telefone)", e na fila das mãos, até o gerente marcá-lo como lido.
 *
 * O "lido" é só da tela, no armazenamento do navegador: não é um fato do mundo. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import { devName } from "./hand.ts";

export const NOTED = "campsverso.office.phone.noted.v1";
/** Quantos recados lidos a tela lembra, os mais novos. */
const READ_LIMIT = 200;

export interface NoteView {
  readonly id: string;
  /** Quem leva o telefone (o gerente): o id e o nome, com "(telefone)". */
  readonly by: string;
  readonly name: string;
  readonly text: string;
  readonly tick: number;
}

/** O nome de quem mandou o recado: "Camps (telefone)". */
export function phoneName(state: ObserverState, by: string): string {
  return `${devName(state, by)} (telefone)`;
}

/** Os recados da linha do tempo que ainda não foram lidos, do mais antigo para o mais novo. */
export function notesOf(timeline: readonly EnvelopeV1[], state: ObserverState, read: ReadonlySet<string>): NoteView[] {
  const notes: NoteView[] = [];
  for (const event of timeline) {
    const data = event.data as Record<string, unknown>;
    if (event.type !== NOTED || read.has(event.id) || typeof data.by !== "string" || typeof data.text !== "string") {
      continue;
    }
    notes.push({
      id: event.id,
      by: data.by,
      name: phoneName(state, data.by),
      text: data.text,
      tick: typeof event.tick === "number" ? event.tick : 0,
    });
  }
  return notes;
}

/** Os recados lidos, guardados no navegador por mundo. Sem armazenamento, valem até recarregar. */
export class ReadNotes {
  private readonly key: string;
  private readonly ids: string[];
  private readonly storage: Pick<Storage, "getItem" | "setItem"> | undefined;

  constructor(worldid: string, storage: Pick<Storage, "getItem" | "setItem"> | undefined = globalStorage()) {
    this.key = `campsverso.recados-lidos.${worldid}`;
    this.storage = storage;
    this.ids = load(storage, this.key);
  }

  get set(): ReadonlySet<string> {
    return new Set(this.ids);
  }

  add(id: string): void {
    if (this.ids.includes(id)) {
      return;
    }
    this.ids.push(id);
    this.ids.splice(0, Math.max(0, this.ids.length - READ_LIMIT));
    try {
      this.storage?.setItem(this.key, JSON.stringify(this.ids));
    } catch {
      // sem armazenamento, o recado volta na próxima vez
    }
  }
}

/** O armazenamento do navegador, quando a página pode usá-lo. */
export function globalStorage(): Storage | undefined {
  try {
    return typeof localStorage === "undefined" ? undefined : localStorage;
  } catch {
    return undefined;
  }
}

function load(storage: Pick<Storage, "getItem"> | undefined, key: string): string[] {
  try {
    const raw: unknown = JSON.parse(storage?.getItem(key) ?? "[]");
    return Array.isArray(raw) ? raw.filter((id): id is string => typeof id === "string") : [];
  } catch {
    return [];
  }
}
