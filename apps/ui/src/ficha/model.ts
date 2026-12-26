/** A apresentação da ficha e das memórias, sem DOM (o M34, ADR-0105). */
import type { DataFichaV1, LiveMemoriesV1 } from "@campsverso/contracts";

import { localName } from "../locale.ts";
import { allowedTab, type ViewerRole } from "./access.ts";

export interface FichaRow {
  /** O caminho do campo na ficha (`hands.plan.model`). */
  readonly id: string;
  readonly label: string;
  /** Texto literal; o cartão e a alçada têm quebras de linha. */
  readonly value: string;
}

type Value = string | number | boolean | readonly string[];

const EFFORTS: Readonly<Record<string, string>> = { low: "baixo", medium: "médio", high: "alto", xhigh: "muito alto", max: "máximo" };

/** As ações que as permissões somam às do papel; sem o nome aqui, o da língua. */
const ACTIONS: Readonly<Record<string, string>> = {
  papel: "as ações do papel",
  todos: "as ações de qualquer papel",
  answer_hand: "responder a mão levantada",
  phone_hand: "ligar para o celular",
  pause_ticket: "pausar um pedido",
  summon: "convocar um dev",
  accept_ticket: "aceitar um pedido",
  return_ticket: "devolver um pedido",
  split_ticket: "dividir um pedido",
  release_ticket: "soltar um pedido",
  ask_owner: "perguntar ao proprietário",
};

function valueText(value: Value): string {
  if (typeof value === "string") {
    return value;
  }
  if (typeof value === "number") {
    return value.toLocaleString("pt-BR");
  }
  if (typeof value === "boolean") {
    return value ? "sim" : "não";
  }
  return value.length === 0 ? "nenhuma" : value.join(", ");
}

function effortText(effort: string | undefined): string | undefined {
  return effort === undefined ? undefined : (EFFORTS[effort] ?? effort);
}

function actionsText(actions: readonly string[] | undefined): string[] | undefined {
  return actions?.map((action) => ACTIONS[action] ?? localName(action));
}

function dollars(value: number | undefined): string | undefined {
  return value === undefined ? undefined : `US$ ${value.toLocaleString("pt-BR", { minimumFractionDigits: 2 })}`;
}

/** As linhas da ficha, na ordem da janela. O campo ausente não vira linha; o zero, o "não" e a
 * lista vazia viram. O cartão e a alçada seguem a guarda do gateway: só para quem vê as instruções. */
export function fichaRows(ficha: DataFichaV1, role: ViewerRole | undefined): FichaRow[] {
  const { hands, on_call: onCall, permissions, limits } = ficha;
  const inner = allowedTab(role, "instrucoes") !== undefined;
  const authority = inner ? ficha.authority : undefined;
  const fields: readonly (readonly [id: string, label: string, value: Value | undefined])[] = [
    ["name", "Nome", ficha.name],
    ["role", "Papel", localName(ficha.role)],
    ["functions", "Funções", ficha.functions],
    ["mind.model", "Modelo da mente", ficha.mind?.model],
    ["hands.system", "Sistema das mãos", hands?.system],
    ["hands.model", "Modelo para executar", hands?.model],
    ["hands.effort", "Esforço para executar", effortText(hands?.effort)],
    ["hands.plan.model", "Modelo para planejar", hands?.plan?.model],
    ["hands.plan.effort", "Esforço para planejar", effortText(hands?.plan?.effort)],
    ["on_call.enabled", "Plantão: atende à convocação", onCall?.enabled],
    ["on_call.on_manager_enter", "Plantão: vem quando o gerente entra", onCall?.on_manager_enter],
    ["on_call.window", "Plantão: horário", onCall?.window?.join(" às ")],
    ["on_call.arrive_minutes", "Plantão: minutos até chegar", onCall?.arrive_minutes],
    ["on_call.max_hours", "Plantão: máximo de horas", onCall?.max_hours],
    ["permissions.human", "Permissões de quem entra pela tela", actionsText(permissions?.human)],
    ["permissions.llm", "Permissões da mente", actionsText(permissions?.llm)],
    ["permissions.script", "Permissões do script", actionsText(permissions?.script)],
    ["limits.session.turns", "Limite de voltas por sessão", limits?.session?.turns],
    ["limits.session.usd", "Limite de custo por sessão", dollars(limits?.session?.usd)],
    ["limits.session.minutes", "Limite de minutos por sessão", limits?.session?.minutes],
    ["limits.hands.per_hour", "Limite de mãos levantadas por hora", limits?.hands?.per_hour],
    ["limits.hands.per_day", "Limite de mãos levantadas por dia", limits?.hands?.per_day],
    ["limits.tickets.sessions", "Limite de sessões por pedido", limits?.tickets?.sessions],
    ["limits.tickets.reflections", "Limite de reflexões por pedido", limits?.tickets?.reflections],
    ["card", "Cartão", inner ? ficha.card : undefined],
    ["authority.alone", "Alçada: decide sozinho", linesText(authority?.alone)],
    ["authority.phone", "Alçada: pergunta ao proprietário", linesText(authority?.phone)],
    ["authority.never", "Alçada: nunca faz", linesText(authority?.never)],
  ];
  return fields.flatMap(([id, label, value]) => (value === undefined ? [] : [{ id, label, value: valueText(value) }]));
}

/** Uma frase por linha: as da alçada têm vírgulas. */
function linesText(lines: readonly string[] | undefined): string | undefined {
  return lines === undefined ? undefined : lines.length === 0 ? "nada" : lines.join("\n");
}

interface MemoryEntry {
  readonly text: string;
  readonly detail?: string;
}

interface MemorySection {
  /** O nome com a contagem, que se lê também na seção fechada: `Crenças (12)`. */
  readonly label: string;
  /** Se a seção começa aberta. */
  readonly open: boolean;
  readonly entries: readonly MemoryEntry[];
}

function memorySection(name: string, open: boolean, entries: readonly MemoryEntry[]): MemorySection {
  return { label: `${name} (${entries.length.toLocaleString("pt-BR")})`, open, entries };
}

/** As seções na ordem da janela, com o que o dev usa no alto e aberto; dentro de cada uma, os textos
 * da mente na ordem em que vieram. */
export function memorySections({ beliefs, notes, episodes, reflection }: LiveMemoriesV1): MemorySection[] {
  const reflectionEntries = [reflection?.summary, reflection?.plan].flatMap((text) =>
    text === undefined || text === "" ? [] : [{ text }],
  );
  return [
    memorySection("Última reflexão", true, reflectionEntries),
    memorySection("Crenças", true, beliefs.map(({ statement, confidence, retracted }) => ({
      text: statement,
      detail: `${String(Math.round(confidence * 100))}%${retracted === true ? " · retirada" : ""}`,
    }))),
    memorySection("Anotações", false, notes.map(({ text }) => ({ text }))),
    memorySection("Episódios", false, episodes.map(({ text }) => ({ text }))),
  ];
}
