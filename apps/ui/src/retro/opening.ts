/** A abertura de um projeto e as reuniões (o M37, ADR-0108), em funções puras: o que a janela do
 * projeto e o mural mostram, montado das entidades do mundo (`meeting`, `meeting_speech`, `question` e o
 * próprio `project`). Nada aqui decide coisa do mundo: quem dá a vez, quem encerra e quem aceita a
 * resposta é o kernel. */
import type { ObserverState } from "@campsverso/contracts";

/** O separador das listas curtas de um atributo (o `SEP` do cartucho). */
const SEP = "\n";

function text(value: unknown): string {
  return typeof value === "string" ? value : "";
}

function words(value: unknown): string[] {
  return typeof value === "string" && value.trim() !== "" ? value.trim().split(/\s+/) : [];
}

function number(value: unknown): number | undefined {
  return typeof value === "number" ? value : undefined;
}

// ---------------------------------------------------------------- os modelos e os itens

export interface ModelChoice {
  readonly id: string;
  readonly name: string;
  readonly about: string;
  /** O que sai no fim. */
  readonly out: string;
}

export const MODELS: readonly ModelChoice[] = [
  { id: "funcionalidade", name: "Uma funcionalidade", about: "Algo novo, ou que muda, neste repositório.", out: "o ramo homologado e um PR" },
  { id: "defeito", name: "Um defeito", about: "Algo que está errado e como se reproduz.", out: "o conserto, com o teste que falhava" },
  { id: "especificar", name: "Só especificar", about: "A conversa vira uma especificação, sem programar.", out: "o documento; o plano fica para depois" },
];

export function modelName(id: string): string {
  return MODELS.find((m) => m.id === id)?.name ?? id;
}

const ITEMS: Readonly<Record<string, string>> = {
  objetivo: "O objetivo",
  quem_usa: "Quem usa",
  escopo: "O que entra e o que fica de fora",
  caminho: "O caminho principal",
  erros: "O que pode dar errado",
  dados: "Os dados",
  qualidades: "Segurança, custo e tamanho",
  aceite: "Como se confere",
  reproduzir: "Como reproduzir",
  nao_muda: "O que não pode mudar",
};

export function itemName(id: string): string {
  return ITEMS[id] ?? id.replace(/_/g, " ");
}

// ---------------------------------------------------------------- as reuniões

export interface SpeechView {
  readonly order: number;
  readonly who: string;
  readonly round: number;
  readonly text: string;
  readonly covered: readonly string[];
  /** Na de rota, a saída que a pessoa apoia. */
  readonly choice: string | undefined;
  readonly tick: number;
}

export interface MeetingView {
  readonly id: string;
  readonly number: number;
  /** abertura, repasse ou rota */
  readonly kind: string;
  readonly project: string;
  readonly agenda: string;
  readonly ticket: string | undefined;
  /** chamada, andamento ou encerrada */
  readonly state: string;
  readonly invited: readonly string[];
  readonly present: readonly string[];
  readonly round: number;
  readonly rounds: number;
  readonly turn: string | undefined;
  readonly turnUntil: number | undefined;
  readonly startsBy: number | undefined;
  readonly endsBy: number | undefined;
  readonly reason: string | undefined;
  readonly tick: number;
  readonly day: number;
  readonly speeches: readonly SpeechView[];
}

const KINDS: Readonly<Record<string, string>> = {
  abertura: "A reunião de abertura",
  repasse: "O repasse do dia",
  rota: "A reunião de rota",
};

export function meetingName(kind: string): string {
  return KINDS[kind] ?? "A reunião";
}

const CHOICES: Readonly<Record<string, string>> = {
  devolver: "devolver com uma nota",
  outro_dev: "dar a outro dev",
  dividir: "dividir o pedido",
  perguntar: "perguntar ao proprietário",
};

export function choiceLine(choice: string): string {
  return `Apoia: ${CHOICES[choice] ?? choice}.`;
}

const ENDINGS: Readonly<Record<string, string>> = {
  completa: "acabou",
  tempo: "acabou no teto de minutos",
  ninguem: "não aconteceu: ninguém estava livre",
  encerrada: "foi encerrada por você",
  cancelada: "foi cancelada com o projeto",
};

/** "A reunião de abertura acabou no teto de minutos." */
export function endingLine(meeting: Pick<MeetingView, "kind" | "reason">): string {
  return `${meetingName(meeting.kind)} ${ENDINGS[meeting.reason ?? "completa"] ?? "acabou"}.`;
}

/** As reuniões do projeto, da mais antiga para a mais nova, cada uma com as falas na ordem. */
export function meetingsOf(state: ObserverState, projectId: string): MeetingView[] {
  const speeches = new Map<string, SpeechView[]>();
  for (const entity of Object.values(state.entities)) {
    if (entity?.kind !== "meeting_speech") {
      continue;
    }
    const a = entity.attributes;
    const list = speeches.get(text(a.reuniao)) ?? [];
    list.push({
      order: Number(a.ordem ?? 0),
      who: text(a.quem),
      round: Number(a.rodada ?? 1),
      text: text(a.texto),
      covered: words(a.cobertos),
      choice: text(a.saida) || undefined,
      tick: Number(a.tick ?? 0),
    });
    speeches.set(text(a.reuniao), list);
  }
  const found: MeetingView[] = [];
  for (const [id, entity] of Object.entries(state.entities)) {
    if (entity?.kind !== "meeting" || entity.attributes.projeto !== projectId) {
      continue;
    }
    const a = entity.attributes;
    found.push({
      id,
      number: Number(a.numero ?? 0),
      kind: text(a.tipo),
      project: projectId,
      agenda: text(a.pauta),
      ticket: text(a.pedido) || undefined,
      state: text(a.estado),
      invited: words(a.convidados),
      present: words(a.presentes),
      round: Number(a.rodada ?? 0),
      rounds: Number(a.rodadas ?? 1),
      turn: text(a.vez) || undefined,
      turnUntil: number(a.vez_ate),
      startsBy: number(a.comeca_ate),
      endsBy: number(a.acaba_ate),
      reason: text(a.motivo) || undefined,
      tick: Number(a.tick ?? 0),
      day: Number(a.dia ?? 0),
      speeches: (speeches.get(id) ?? []).sort((x, y) => x.order - y.order),
    });
  }
  return found.sort((x, y) => x.number - y.number);
}

/** A reunião chamada ou em andamento; há no máximo uma. */
export function liveMeeting(meetings: readonly MeetingView[]): MeetingView | undefined {
  return meetings.find((m) => m.state !== "encerrada");
}

// ---------------------------------------------------------------- as perguntas

export interface QuestionView {
  readonly id: string;
  readonly number: number;
  readonly item: string;
  readonly question: string;
  readonly why: string;
  readonly options: readonly string[];
  /** A opção que os devs recomendam, a partir de 1. */
  readonly recommended: number;
  readonly who: string;
  readonly open: boolean;
  /** Como se resolveu: opcao, texto, delegada ou pulada. */
  readonly how: string | undefined;
  readonly answer: string | undefined;
}

/** As perguntas do projeto, na ordem; as canceladas com ele, não. */
export function questionsOf(state: ObserverState, projectId: string): QuestionView[] {
  const found: QuestionView[] = [];
  for (const [id, entity] of Object.entries(state.entities)) {
    if (entity?.kind !== "question" || entity.attributes.projeto !== projectId || entity.attributes.estado === "cancelada") {
      continue;
    }
    const a = entity.attributes;
    found.push({
      id,
      number: Number(a.numero ?? 0),
      item: text(a.item),
      question: text(a.pergunta),
      why: text(a.porque),
      options: text(a.opcoes).split(SEP).filter((option) => option !== ""),
      recommended: Number(a.recomendada ?? 1),
      who: text(a.quem),
      open: a.estado === "aberta",
      how: text(a.como) || undefined,
      answer: text(a.resposta) || undefined,
    });
  }
  return found.sort((x, y) => x.number - y.number);
}

/** A letra de uma opção: a 1 é a A. */
export function letterOf(option: number): string {
  return String.fromCharCode(64 + option);
}

/** O que foi respondido, numa linha: "Decidam vocês: só eu", "pulada, fica em aberto". */
export function answerLine(question: QuestionView): string {
  if (question.open) {
    return "espera você";
  }
  if (question.how === "pulada") {
    return "pulada: fica em aberto na especificação";
  }
  const said = question.answer ?? "";
  return question.how === "delegada" ? `os devs decidem: ${said}` : said;
}

/** A resposta que vai ao kernel: um texto escrito vale por si ou comenta a opção escolhida. */
export type Answer =
  | { readonly target: string; readonly option?: number; readonly text?: string }
  | { readonly target: string; readonly how: "delegada" | "pulada" };

export function answerOf(question: QuestionView, option: number | undefined, said: string): Answer | undefined {
  const words_ = said.trim();
  if (option === undefined && words_ === "") {
    return undefined;
  }
  return {
    target: question.id,
    ...(option === undefined ? {} : { option }),
    ...(words_ === "" ? {} : { text: words_ }),
  };
}

// ---------------------------------------------------------------- as perguntas mínimas

export type ItemState = "respondida" | "espera" | "pulada" | "no pedido" | "falta";

export interface ItemView {
  readonly id: string;
  readonly name: string;
  readonly state: ItemState;
  readonly line: string;
}

/** As perguntas mínimas do modelo, cada uma com a marca: respondida, à espera, pulada, já dita no
 * pedido ou ainda sem ninguém falar dela. */
export function itemsOf(items: readonly string[], questions: readonly QuestionView[], meetings: readonly MeetingView[]): ItemView[] {
  const covered = new Set(meetings.flatMap((m) => m.speeches.flatMap((s) => s.covered)));
  return items.map((id) => {
    const asked = questions.find((q) => q.item === id);
    if (asked !== undefined) {
      const state: ItemState = asked.open ? "espera" : asked.how === "pulada" ? "pulada" : "respondida";
      return { id, name: itemName(id), state, line: answerLine(asked) };
    }
    if (covered.has(id)) {
      return { id, name: itemName(id), state: "no pedido", line: "o seu pedido já diz" };
    }
    return { id, name: itemName(id), state: "falta", line: "ninguém perguntou" };
  });
}

// ---------------------------------------------------------------- a especificação e a previsão

export interface StoryView {
  readonly id: string;
  readonly title: string;
  readonly priority: number;
  readonly criteria: readonly string[];
}

export interface SpecView {
  readonly objective: string;
  readonly stories: readonly StoryView[];
  readonly outside: readonly string[];
  readonly open: readonly string[];
}

function list(value: unknown): string[] {
  return Array.isArray(value) ? value.filter((v): v is string => typeof v === "string") : [];
}

function parsed(value: unknown): Record<string, unknown> | undefined {
  if (typeof value !== "string" || value === "") {
    return undefined;
  }
  try {
    const raw: unknown = JSON.parse(value);
    return typeof raw === "object" && raw !== null && !Array.isArray(raw) ? (raw as Record<string, unknown>) : undefined;
  } catch {
    return undefined;
  }
}

/** A especificação, do atributo do projeto; o que vier torto é como não haver. */
export function specOf(value: unknown): SpecView | undefined {
  const raw = parsed(value);
  if (raw === undefined || !Array.isArray(raw.stories)) {
    return undefined;
  }
  const stories = (raw.stories as unknown[]).map((item) => {
    const story = (typeof item === "object" && item !== null ? item : {}) as Record<string, unknown>;
    return { id: text(story.id), title: text(story.title), priority: Number(story.priority ?? 2), criteria: list(story.criteria) };
  });
  return { objective: text(raw.objective), stories, outside: list(raw.out_of_scope), open: list(raw.open) };
}

/** "H1": a história como a tela a chama. */
export function storyName(id: string): string {
  return id.toUpperCase();
}

export interface ForecastView {
  readonly tickets: number;
  readonly usd: number;
  readonly minutes: number;
  readonly suggested: number;
  /** A conta é a do plano, só das tarefas dele: falta somar o que já se gastou (ADR-0112). */
  readonly plan: boolean;
}

/** O "previsto" da janela do plano: o gasto até aqui mais as tarefas; antes do plano, a conta da
 * abertura inteira. */
export function expectedUsd(forecast: ForecastView, spent: number | undefined): number {
  return forecast.usd + (forecast.plan ? (spent ?? 0) : 0);
}

export function forecastOf(value: unknown): ForecastView | undefined {
  const raw = parsed(value);
  const [tickets, usd, minutes, suggested] = [raw?.tickets, raw?.usd, raw?.minutes, raw?.suggested_usd].map(number);
  if (tickets === undefined || usd === undefined || minutes === undefined || suggested === undefined) {
    return undefined;
  }
  return { tickets, usd, minutes, suggested, plan: raw?.plan === true };
}

/** "2 h 30", "45 min": uma duração em minutos. */
export function minutesText(minutes: number): string {
  const [h, m] = [Math.floor(minutes / 60), Math.round(minutes % 60)];
  return h === 0 ? `${String(m)} min` : m === 0 ? `${String(h)} h` : `${String(h)} h ${String(m).padStart(2, "0")}`;
}

// ---------------------------------------------------------------- os quatro passos

export const STEPS = ["O pedido", "A reunião de abertura", "Os limites", "O plano"] as const;

const STEP_OF: Readonly<Record<string, number>> = { abertura: 2, perguntas: 2, especificando: 2, limites: 3, planejando: 4 };

/** Os estados da abertura, antes de o projeto andar de verdade. */
export function isOpening(state: string): boolean {
  return state === "abertura" || state === "perguntas" || state === "especificando" || state === "limites";
}

/** Em qual dos quatro passos o projeto está, de 1 a 4; depois do plano aprovado, nenhum. */
export function stepOf(state: string | undefined): number | undefined {
  return state === undefined ? 1 : STEP_OF[state];
}

/** O que a abertura espera agora, numa frase: a da janela, a do mural e a da abertura no celular. */
export function openingLine(
  state: string,
  meeting: MeetingView | undefined,
  questions: readonly QuestionView[],
  stopped: boolean,
  nameOf: (id: string) => string,
): string {
  const waiting = questions.filter((q) => q.open).length;
  if (waiting > 0) {
    return waiting === 1 ? "Uma pergunta espera você." : `${String(waiting)} perguntas esperam você.`;
  }
  if (state === "limites") {
    return "A especificação está pronta: falta você pôr o teto.";
  }
  if (state === "especificando") {
    return stopped ? "A especificação não saiu a tempo: tente de novo, ou arquive." : "Quem planeja está escrevendo a especificação.";
  }
  if (meeting?.state === "andamento") {
    return meeting.turn === undefined ? "A reunião está andando." : `A reunião está andando: a vez é de ${nameOf(meeting.turn)}.`;
  }
  if (meeting !== undefined) {
    return meeting.present.length === 0 ? "A reunião foi chamada e espera os devs." : "Os devs estão chegando à mesa.";
  }
  return "A abertura está andando.";
}
