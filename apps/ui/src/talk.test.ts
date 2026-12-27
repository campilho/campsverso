/** A conversa da tela 6 (docs/design/briefing-tela-6.md, §4): o que é novo, o que o quadrado conta,
 * a pergunta que entra no registro com a resposta e o lugar da caixa do Falar. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { placeSpeak } from "./retro/speak.ts";
import { countsLabel, hidesTalk, linesOf, SeenTalk, unreadOf, type TalkLine } from "./retro/talk.ts";

const said = (id: string, mine = false): TalkLine => ({ kind: "speech", id, who: mine ? "gerente" : "tiago", name: "", text: id, mine, time: "09:00" });
const fact = (id: string): TalkLine => ({ kind: "system", id, text: id, time: "09:00" });

function storage(): Pick<Storage, "getItem" | "setItem"> {
  const kept = new Map<string, string>();
  return { getItem: (key) => kept.get(key) ?? null, setItem: (key, value) => void kept.set(key, value) };
}

describe("o que é novo na conversa", () => {
  it("conta as falas dos outros depois da última lida; não conta a minha, nem os fatos do quadro", () => {
    const lines = [said("a"), fact("b"), said("c", true), fact("d"), said("e"), said("f")];
    expect(unreadOf(lines, "a")).toEqual({ count: 2, first: "e" });
    expect(unreadOf(lines, "f")).toEqual({ count: 0, first: undefined });
    expect(unreadOf(lines, "já saiu da conversa")).toEqual({ count: 3, first: "a" });
  });

  it("a pergunta de uma mão não é uma fala nova, mas a resposta pelo telefone é", () => {
    const question: TalkLine = { ...said("p"), hand: 8 } as TalkLine;
    const answer: TalkLine = { ...said("r"), hand: 8, to: "Tiago" } as TalkLine;
    expect(unreadOf([said("a"), question, answer], "a")).toEqual({ count: 1, first: "r" });
  });

  it("lembra a última lida por mundo, e a primeira visita não tem nenhuma", () => {
    const kept = storage();
    const seen = new SeenTalk("mundo-1", kept);
    expect(seen.id).toBeUndefined();
    seen.see([]); // a primeira visita a uma conversa vazia: tudo o que vier é novo
    expect(seen.id).toBe("");
    seen.see([said("a"), fact("b")]);
    expect(new SeenTalk("mundo-1", kept).id).toBe("b");
    expect(new SeenTalk("mundo-2", kept).id).toBeUndefined();
  });
});

describe("o quadrado da conversa", () => {
  it("diz tudo no nome: as mãos, os recados e as falas", () => {
    expect(countsLabel({ hands: 3, waiting: true, notes: 1, speeches: 1 })).toBe("Conversa: 3 mãos esperam você, 1 recado, 1 fala nova");
    expect(countsLabel({ hands: 1, waiting: false, notes: 0, speeches: 2 })).toBe("Conversa: 1 mão levantada, 2 falas novas"); // quem só assiste
    expect(countsLabel({ hands: 0, waiting: true, notes: 0, speeches: 0 })).toBe("Conversa: nada novo");
  });

  it("uma pergunta longa esconde as falas, e com mais cartões na fila, uma menor", () => {
    expect(hidesTalk(undefined, 3)).toBe(false);
    expect(hidesTalk("x".repeat(360), 1)).toBe(false);
    expect(hidesTalk("x".repeat(361), 1)).toBe(true);
    expect(hidesTalk("x".repeat(250), 3)).toBe(true);
    expect(hidesTalk("um por dia?", 8)).toBe(false);
  });
});

describe("a pergunta no registro", () => {
  const at = (type: string, data: Record<string, unknown>, id: string): EnvelopeV1 => ({ id, type, data, tick: 0, visibility: "world" }) as unknown as EnvelopeV1;
  const hand = { hand_id: "mao-001", number: 1, avatar_id: "tiago", ticket_id: "pedido-008", ticket_number: 8 };
  const room = (estado: string): ObserverState =>
    ({ entities: { "mao-001": { kind: "hand", attributes: { estado } } }, session: { start: "2026-11-16T09:00:00-03:00", tick_seconds: 1, labels: [] }, clock: {} }) as unknown as ObserverState;
  const raised = at("campsverso.office.hand.raised.v1", { ...hand, question: "Um por dia ou um só?" }, "p");
  const between = at("campsverso.avatar.spoke.v1", { avatar_id: "tiago", text: "Bom dia!", action_id: "a" }, "f");

  it("fica na fila enquanto a mão está aberta, e entra logo antes do que a fechou", () => {
    const ids = (events: EnvelopeV1[], estado: string): string[] => linesOf(events, room(estado), "gerente", []).map((line) => line.id);
    expect(ids([raised, between], "aberta")).toEqual(["f"]);
    const answered = at("campsverso.office.hand.answered.v1", { ...hand, by: "gerente", channel: "screen", answer: "um só" }, "r");
    expect(ids([raised, between, answered], "respondida")).toEqual(["f", "p", "r"]);
  });
});

describe("a caixa do Falar", () => {
  const box = { width: 340, height: 110 };
  const screen = { width: 780, height: 624 };

  it("fica 13 px acima da cabeça, com a seta nela", () => {
    expect(placeSpeak({ x: 400, head: 250, feet: 310 }, box, screen)).toEqual({ left: 230, top: 127, below: false, arrow: 170 });
  });

  it("não sai da sala: a caixa para na borda, e a seta segue o gerente até o canto", () => {
    expect(placeSpeak({ x: 60, head: 250, feet: 310 }, box, screen)).toMatchObject({ left: 8, arrow: 52 });
    expect(placeSpeak({ x: 778, head: 250, feet: 310 }, box, screen)).toMatchObject({ left: 432, arrow: 322 });
  });

  it("sem lugar em cima, vai para baixo dos pés", () => {
    expect(placeSpeak({ x: 400, head: 60, feet: 120 }, box, screen)).toMatchObject({ top: 133, below: true });
  });
});
