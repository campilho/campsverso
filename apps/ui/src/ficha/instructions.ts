/** As instruções por conversa, sem DOM (a ficha que se lê bem): os nomes, a ordem, qual começa
 * aberta e o começo comum, separado dos textos. */
import type { CognitionInstructionsPublishedV1 } from "@campsverso/contracts";

export interface InstructionSection {
  /** O nome da parte; o do começo comum tem hífen, que o contrato não deixa numa parte. */
  readonly id: string;
  readonly label: string;
  /** O texto como veio, sem o começo comum quando ele tem a seção dele. */
  readonly text: string;
  /** Se a seção começa aberta. */
  readonly open: boolean;
}

interface Part {
  readonly name: string;
  readonly text: string;
}

interface Profile {
  /** As partes conhecidas, na ordem da janela. */
  readonly labels: readonly (readonly [name: string, label: string])[];
  readonly open: string;
  /** As três de onde sai o começo comum. */
  readonly shared: readonly string[];
}

const MANAGER_ID = "gerente";

const MANAGER: Profile = {
  labels: [
    ["mesa", "Atender a mão"],
    ["decisao", "Decidir num projeto"],
    ["reuniao", "Reunião"],
  ],
  open: "mesa",
  shared: ["mesa", "decisao", "reuniao"],
};

const DEV: Profile = {
  labels: [
    ["maos", "Programar"],
    ["conversa", "Conversar"],
    ["reuniao", "Reunião"],
    ["fos", "FOS 9000"],
    ["regras", "Regras da casa"],
    ["sessao", "Programar pelas ferramentas de sempre"],
  ],
  open: "maos",
  shared: ["sessao", "maos", "conversa"],
};

/** O começo igual em todos os textos, em linhas inteiras: "## Como você conversa" e "## Como você
 * trabalha" começam igual, e cada título fica inteiro na conversa dele. */
function commonStart(texts: readonly string[]): string {
  const [first = "", ...others] = texts;
  let end = 0;
  while (end < first.length && others.every((text) => text[end] === first[end])) {
    end += 1;
  }
  const wholeLine = (at: number): boolean =>
    first[at - 1] === "\n" || texts.every((text) => at === text.length || text[at] === "\n");
  while (end > 0 && !wholeLine(end)) {
    end -= 1;
  }
  const common = first.slice(0, end);
  return common.trim() === "" ? "" : common;
}

/** As seções, na ordem da janela: o começo comum, as conhecidas e, no fim, as que a tela não
 * conhece, com o nome e na ordem em que vieram. */
export function instructionSections(
  { avatar_id: avatarId, parts: published }: Pick<CognitionInstructionsPublishedV1, "avatar_id" | "parts">,
): InstructionSection[] {
  const parts: readonly Part[] = published;
  const { labels, open, shared } = avatarId === MANAGER_ID ? MANAGER : DEV;
  const complete = shared.every((name) => parts.some((part) => part.name === name));
  const common = complete ? commonStart(parts.filter(({ name }) => shared.includes(name)).map(({ text }) => text)) : "";
  const section = ({ name, text }: Part, label: string): InstructionSection => ({
    id: name,
    label,
    text: shared.includes(name) ? text.slice(common.length) : text,
    open: name === open,
  });
  return [
    ...(common === "" ? [] : [{ id: "em-todas", label: "O que vai em todas", text: common, open: false }]),
    ...labels.flatMap(([name, label]) => parts.filter((part) => part.name === name).map((part) => section(part, label))),
    ...parts.filter(({ name }) => labels.every(([known]) => known !== name)).map((part) => section(part, part.name)),
  ];
}
