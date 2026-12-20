/** O que a janela do FOS 9000 mostra, sem DOM: os nomes, as datas, os filtros e o registro
 * (o M36, ADR-0107). */
import type { KnowledgeAnswer, KnowledgeItem, LiveKnowledgeLogEntry, ObserverFos, ObserverState } from "@campsverso/contracts";

export type SectionId = "revisao" | "perguntar" | "acervo" | "ensinar" | "registro" | "estado";

export interface SectionView {
  readonly id: SectionId;
  readonly label: string;
  readonly note: string;
  /** O direito que abre a seção (`config/papeis.yaml`). */
  readonly right: string;
}

export const SECTIONS: readonly SectionView[] = [
  { id: "revisao", label: "Revisão", note: "tudo o que espera um humano, num lugar só", right: "approve" },
  { id: "perguntar", label: "Perguntar", note: "ele responde com o que está no acervo, e mostra de onde tirou", right: "ask" },
  { id: "acervo", label: "Acervo", note: "a lista com os filtros; um clique abre a ficha", right: "read" },
  { id: "ensinar", label: "Ensinar", note: "uma frase vira uma ficha, e a ficha espera na Revisão", right: "propose" },
  { id: "registro", label: "Registro", note: "o que mudou no acervo, e quem mudou", right: "log" },
  { id: "estado", label: "Estado", note: "o tamanho, o custo e o modelo", right: "read" },
];

/** Sem o login no gateway, quem está na tela é o dono da máquina: pode tudo. */
export const EVERY_RIGHT: ReadonlySet<string> = new Set([
  "ask", "read", "read_reserved", "pending", "propose", "approve", "approve_rule", "memories", "reserve", "discard", "log",
]);

export function sectionsFor(rights: ReadonlySet<string>): SectionView[] {
  return SECTIONS.filter((section) => rights.has(section.right));
}

export const KIND_LABELS: Readonly<Record<KnowledgeItem["kind"], string>> = { document: "documento", record: "registro", rule: "regra da casa", memory: "memória de um dev" };

/** A situação de uma ficha, como a etiqueta a mostra: a palavra e a cor. */
export function situation(item: KnowledgeItem, today: string): { readonly label: string; readonly tone: "ok" | "wait" | "stop" | "old" } {
  switch (item.status) {
    case "proposed":
      return { label: "na Revisão", tone: "wait" };
    case "held":
      return { label: "retido", tone: "stop" };
    case "rejected":
      return { label: "recusado", tone: "stop" };
    case "archived":
      return { label: item.replaced_by === undefined ? "arquivado" : "substituído", tone: "old" };
    case "discarding":
      return { label: "no descarte", tone: "stop" };
    case "approved":
      return item.valid_until !== undefined && item.valid_until < today ? { label: "vencido", tone: "old" } : { label: "valendo", tone: "ok" };
  }
}

/** O tipo do arquivo, na primeira coluna: "PDF", "MD" ou, no que se ensinou, "TEXTO". */
export function fileTag(item: KnowledgeItem): string {
  const ending = /\.([a-z0-9]{1,5})$/i.exec(item.filename ?? item.origin.source ?? "")?.[1];
  return ending === undefined ? "TEXTO" : ending.toUpperCase();
}

const ZONE = "America/Sao_Paulo";

/** "2026-12-19T14:22:00-03:00" vira "19/12/2026", ou "19/12 14:22" com a hora. */
export function dateText(at: string, withTime = false): string {
  const day = /^(\d{4})-(\d{2})-(\d{2})$/.exec(at);
  if (day !== null) {
    return `${day[3] ?? ""}/${day[2] ?? ""}/${day[1] ?? ""}`; // só o dia: não há hora para converter
  }
  const moment = new Date(at);
  if (Number.isNaN(moment.getTime())) {
    return at;
  }
  const date = moment.toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit", ...(withTime ? {} : { year: "numeric" }), timeZone: ZONE });
  return withTime ? `${date} ${moment.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", timeZone: ZONE })}` : date;
}

/** Um trecho numa linha, sem as marcas do Markdown: os títulos, os destaques, o código e as tabelas. */
export function plainText(text: string): string {
  return text
    .replace(/^[\s:|-]*-{3,}[\s:|-]*$/gm, " ")
    .replace(/(?:\|\s*:?-{3,}:?\s*)+\|/g, " ")
    .replace(/^\s*(?:#{1,6}|[-*+]|>)\s+/gm, "")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/\*\*|__|`/g, "")
    .replace(/(?:\s*\|\s*)+/g, " · ")
    .replace(/\s+/g, " ")
    .replace(/^[\s·]+|[\s·]+$/g, "");
}

/** O dia de hoje em AAAA-MM-DD, no fuso de quem olha. */
export function dayOf(now: Date): string {
  return `${String(now.getFullYear())}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

export function sizeText(bytes: number): string {
  if (bytes < 1024) {
    return `${String(bytes)} B`;
  }
  const kb = bytes / 1024;
  return kb < 1000 ? `${String(Math.round(kb))} KB` : `${(kb / 1024).toLocaleString("pt-BR", { maximumFractionDigits: 1 })} MB`;
}

/** Quem pôs: o login, o dev, o próprio FOS 9000 ou o repositório. */
export function whoText(who: string): string {
  if (who === "fos") {
    return "FOS 9000";
  }
  if (who === "repositorio") {
    return "o repositório";
  }
  if (who === "reunioes") {
    return "a ata da reunião";
  }
  if (who === "camps-browser") {
    return "nesta máquina"; // sem o login, quem está no navegador
  }
  return who.charAt(0).toUpperCase() + who.slice(1);
}

export interface Filters {
  readonly project: string;
  readonly kind: string;
  readonly by: string;
}

export const NO_FILTERS: Filters = { project: "", kind: "", by: "" };
/** O filtro dos itens sem projeto: um nome que nenhum projeto tem. */
export const NO_PROJECT = "—";

export function filtered(items: readonly KnowledgeItem[], filters: Filters): KnowledgeItem[] {
  return items.filter(
    (item) =>
      (filters.project === "" || (item.project ?? NO_PROJECT) === filters.project) &&
      (filters.kind === "" || item.kind === filters.kind) &&
      (filters.by === "" || item.origin.by === filters.by),
  );
}

/** Os valores de um filtro, sem repetir, na ordem do alfabeto. */
export function choices(values: readonly string[]): string[] {
  return [...new Set(values)].sort((a, b) => a.localeCompare(b, "pt-BR"));
}

/** O que a ficha nova muda, em "antes" e "depois", para quem revisa. */
export function changeOf(item: KnowledgeItem, old: KnowledgeItem | undefined): { readonly tag: string; readonly before: string; readonly after: string } {
  const after = item.summary ?? "sem resumo";
  if (item.replaces !== undefined) {
    return { tag: "troca", before: old?.summary ?? old?.title ?? item.replaces, after };
  }
  return { tag: item.kind === "rule" ? "regra da casa" : "item novo", before: "nada: o acervo ainda não tem isto", after };
}

const ACTIONS: Readonly<Record<string, string>> = {
  proposed: "propôs",
  approved: "aprovou",
  replaced: "trocou",
  released: "liberou",
  rejected: "recusou",
  archived: "arquivou",
  restored: "trouxe de volta",
  discard_asked: "mandou descartar",
  discarded: "apagou de vez",
  amended: "corrigiu",
  repository: "leu o repositório",
};

export function actionText(action: string): string {
  return ACTIONS[action] ?? action;
}

/** Como se desfaz cada mudança: o que saiu volta, e o que foi aprovado vai para o arquivo. */
const UNDO: Readonly<Record<string, "restore" | "archive">> = { rejected: "restore", archived: "restore", discard_asked: "restore", approved: "archive" };

/** As linhas que dá para desfazer: a última mudança de cada item, se ela tem volta. O
 * registro vem do mais novo para o mais velho. */
export function undoable(log: readonly LiveKnowledgeLogEntry[]): Map<number, "restore" | "archive"> {
  const seen = new Set<string>();
  const found = new Map<number, "restore" | "archive">();
  for (const entry of log) {
    if (entry.item_id === undefined || seen.has(entry.item_id)) {
      continue;
    }
    seen.add(entry.item_id);
    const undo = UNDO[entry.action];
    if (undo !== undefined) {
      found.set(entry.entry_id, undo);
    }
  }
  return found;
}

/** O tile é o da máquina, ou um dos que o desenho dela cobre: duas casas de largura por três de
 * altura, a partir do pé. O clique ali abre a janela, e não anda. */
export function onMachine(state: Pick<ObserverState, "entities">, x: number, y: number): boolean {
  return Object.values(state.entities).some((entity) => {
    const at = entity?.kind === "fos_machine" ? entity.position : undefined;
    return at !== undefined && (x === at.x || x === at.x + 1) && y <= at.y && y >= at.y - 2;
  });
}

/** A frase embaixo do retrato, e no chip da tela principal. */
export function machineLine(fos: ObserverFos | undefined): string {
  if (fos?.alive !== true) {
    return "Sem sinal.";
  }
  const waiting = fos.waiting ?? 0;
  switch (fos.state) {
    case "recebendo":
      return "Lendo um arquivo…";
    case "consultando":
      return "Procurando no acervo…";
    case "respondendo":
      return "Respondendo.";
    case "parado":
      return "Parado.";
    default:
      return waiting === 0 ? "Pronto." : waiting === 1 ? "1 coisa para revisar." : `${String(waiting)} coisas para revisar.`;
  }
}

/** O tamanho de uma regra da casa: ela vai em toda chamada dos devs. O serviço recusa a maior. */
export const RULE_MAX = 400;

/** A resposta inteira num texto, sem as fontes: para uma ficha ou um pedido. */
export function answerText(answer: KnowledgeAnswer): string {
  const text = (answer.parts ?? []).map((part) => part.text).join("").replace(/\*\*|`/g, "").trim();
  return text === "" ? "Não encontrei no acervo." : text;
}

/** Um nome para a ficha, da primeira frase: até 80 letras, sem cortar uma palavra ao meio. */
export function titleOf(text: string): string {
  const first = /^[^.!?\n]*/.exec(text.trim())?.[0].trim() ?? "";
  if (first.length <= 80) {
    return first;
  }
  const cut = first.slice(0, 79);
  const space = cut.lastIndexOf(" ");
  return `${space > 40 ? cut.slice(0, space) : cut}…`;
}
