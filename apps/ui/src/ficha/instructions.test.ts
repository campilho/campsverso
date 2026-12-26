import type { CognitionInstructionsPublishedV1 } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { instructionSections } from "./instructions.ts";

type Published = Pick<CognitionInstructionsPublishedV1, "avatar_id" | "parts">;

const CARD = "# Você é a Lívia\n\nVocê é a dev do escritório.\n\n";
const COMMON = "O que vai em todas";

function published(avatarId: string, texts: Readonly<Record<string, string>>): Published {
  const parts = Object.entries(texts).map(([name, text]) => ({ name, text }));
  return { avatar_id: avatarId, parts: parts as unknown as Published["parts"] };
}

/** O nome, o texto e a abertura de cada seção, na ordem. */
function shown(input: Published): [label: string, text: string, open: boolean][] {
  return instructionSections(input).map(({ label, text, open }) => [label, text, open]);
}

const DEV_TEXTS = {
  regras: "As regras da casa.",
  sessao: `${CARD}## Como você trabalha num pedido\n\nCom as ferramentas.`,
  fos: `${CARD}O FOS 9000 guarda os documentos.`,
  conversa: `${CARD}## Como você conversa\n\nEm uma ou duas frases.`,
  reuniao: "A sua vez na reunião.",
  maos: `${CARD}## Como você trabalha num pedido\n\nNo seu ambiente.`,
};

const MANAGER_TEXTS = {
  reuniao: `${CARD}## A reunião`,
  decisao: `${CARD}## Como você decide`,
  mesa: `${CARD}## Como você atende`,
};

describe("as instruções por conversa", () => {
  it("dá os nomes, a ordem e a abertura do dev, com o começo comum só das três partes", () => {
    expect(shown(published("livia", DEV_TEXTS))).toEqual([
      [COMMON, CARD, false],
      ["Programar", "## Como você trabalha num pedido\n\nNo seu ambiente.", true],
      ["Conversar", "## Como você conversa\n\nEm uma ou duas frases.", false],
      ["Reunião", DEV_TEXTS.reuniao, false],
      ["FOS 9000", DEV_TEXTS.fos, false],
      ["Regras da casa", DEV_TEXTS.regras, false],
      ["Programar pelas ferramentas de sempre", "## Como você trabalha num pedido\n\nCom as ferramentas.", false],
    ]);
  });

  it("dá os nomes, a ordem e a abertura do gerente", () => {
    expect(shown(published("gerente", MANAGER_TEXTS))).toEqual([
      [COMMON, CARD, false],
      ["Atender a mão", "## Como você atende", true],
      ["Decidir num projeto", "## Como você decide", false],
      ["Reunião", "## A reunião", false],
    ]);
  });

  it.each([
    ["livia", DEV_TEXTS, ["sessao", "maos", "conversa"]],
    ["gerente", MANAGER_TEXTS, ["mesa", "decisao", "reuniao"]],
  ])("o começo comum e cada resto recompõem o original (%s)", (id, texts: Readonly<Record<string, string>>, shared) => {
    const [first, ...rest] = instructionSections(published(id, texts));
    expect(rest).toHaveLength(Object.keys(texts).length);
    for (const section of rest) {
      expect((shared.includes(section.id) ? (first?.text ?? "") : "") + section.text).toBe(texts[section.id]);
    }
  });

  it("uma parte que é só o começo comum fica com o resto vazio", () => {
    expect(shown(published("livia", { sessao: "Igual.", maos: "Igual.\n\nMãos.", conversa: "Igual.\n\nConversa." }))).toEqual([
      [COMMON, "Igual.", false],
      ["Programar", "\n\nMãos.", true],
      ["Conversar", "\n\nConversa.", false],
      ["Programar pelas ferramentas de sempre", "", false],
    ]);
  });

  it.each([
    ["sem nada igual", { maos: "Mãos.", conversa: "Conversa.", sessao: "Sessão." }],
    ["só um pedaço da primeira linha igual", { maos: "## Como você faz", conversa: "## Como você fala", sessao: "## Como você usa" }],
    ["igual só em duas", { maos: `${CARD}Mãos.`, conversa: "Conversa.", sessao: `${CARD}Sessão.` }],
    ["só linhas em branco iguais", { maos: "\n\nMãos.", conversa: "\n\nConversa.", sessao: "\n\nSessão." }],
  ])("sem começo comum, os textos ficam inteiros: %s", (_case, texts) => {
    expect(shown(published("livia", texts))).toEqual([
      ["Programar", texts.maos, true],
      ["Conversar", texts.conversa, false],
      ["Programar pelas ferramentas de sempre", texts.sessao, false],
    ]);
  });

  it("com o trio incompleto, os textos ficam inteiros", () => {
    const { maos, sessao } = DEV_TEXTS;
    expect(shown(published("livia", { sessao, maos }))).toEqual([
      ["Programar", maos, true],
      ["Programar pelas ferramentas de sempre", sessao, false],
    ]);
    const { mesa, decisao } = MANAGER_TEXTS;
    expect(shown(published("gerente", { decisao, mesa }))).toEqual([
      ["Atender a mão", mesa, true],
      ["Decidir num projeto", decisao, false],
    ]);
  });

  it("as partes desconhecidas vêm no fim, fechadas, com o nome e o conteúdo que vieram", () => {
    const texts = { nova_parte: `${CARD}Nova.`, constructor: "Outra.", mesa: "A mesa do dev?", ...DEV_TEXTS };
    expect(shown(published("livia", texts)).slice(-3)).toEqual([
      ["nova_parte", texts.nova_parte, false],
      ["constructor", texts.constructor, false],
      ["mesa", texts.mesa, false],
    ]);
  });

  it("não muda a entrada", () => {
    const input = published("livia", DEV_TEXTS);
    const before = structuredClone(input);
    input.parts.forEach((part) => Object.freeze(part));
    Object.freeze(input.parts);
    instructionSections(Object.freeze(input));
    expect(input).toEqual(before);
  });

  it("sem partes, não há seções", () => {
    expect(instructionSections(published("livia", {}))).toEqual([]);
  });
});
