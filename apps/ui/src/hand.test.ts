/** A mão levantada na tela (o M29): as mãos abertas, a mãozinha e os parâmetros da resposta. */
import type { ObserverState } from "@campsverso/contracts";
import { afterEach, describe, expect, it } from "vitest";

import { answerParams, handOf, handTitle, openHands, type HandView } from "./hand.ts";
import { setLocale } from "./locale.ts";
import { HAND_COLORS, HAND_ICON } from "./render/handicon.ts";

function hand(id: string, attributes: Record<string, unknown>): unknown {
  return {
    kind: "hand",
    display_name: "a mão do pedido",
    attributes: {
      numero: Number(id.slice(-3)),
      dev: "tiago",
      pedido: "pedido-001",
      pedido_numero: 1,
      pergunta: "Um arquivo por dia ou um só?",
      opcoes: "um por dia\num só",
      se_ninguem_responder: "Sigo por: um por dia.",
      estado: "aberta",
      tick: 16200,
      dia: 1,
      resposta: null,
      opcao: null,
      por: null,
      ...attributes,
    },
  };
}

function room(entities: Record<string, unknown>): ObserverState {
  return {
    tick: 16300,
    entities: {
      tiago: { kind: "avatar", display_name: "Tiago", position: { x: 4, y: 5 }, attributes: { papel: "dev" } },
      ...entities,
    },
  } as unknown as ObserverState;
}

afterEach(() => {
  setLocale([]);
});

describe("as mãos abertas", () => {
  it("lista só as abertas, da mais antiga para a mais nova, com as opções numa lista", () => {
    const state = room({
      "mao-003": hand("mao-003", { dev: "livia", pedido: "pedido-004", pedido_numero: 4, opcoes: null, se_ninguem_responder: null }),
      "mao-001": hand("mao-001", {}),
      "mao-002": hand("mao-002", { estado: "respondida", resposta: "um só" }),
    });
    const hands = openHands(state);
    expect(hands.map((h) => h.id)).toEqual(["mao-001", "mao-003"]);
    expect(hands[0]).toEqual({
      id: "mao-001",
      number: 1,
      dev: "tiago",
      devName: "Tiago",
      ticket: "pedido-001",
      ticketNumber: 1,
      question: "Um arquivo por dia ou um só?",
      options: ["um por dia", "um só"],
      fallback: "Sigo por: um por dia.",
      tick: 16200,
      phoned: false,
    });
    // A Lívia fora da sala: o nome vem do locale do cenário; sem opções nem plano, vazios.
    expect(hands[1]).toMatchObject({ devName: "Livia", options: [], fallback: "" });
    setLocale([{ choices: { assignee: { livia: "Lívia" } }, articles: { livia: "a" } }]);
    expect(openHands(state)[1]?.devName).toBe("Lívia");
  });

  it("a mão que o gerente levou ao celular fica marcada (o M29, o passo 4)", () => {
    const state = room({ "mao-001": hand("mao-001", { ligada: "gerente" }), "mao-002": hand("mao-002", { ligada: null }) });
    expect(openHands(state).map((h) => [h.id, h.phoned])).toEqual([
      ["mao-001", true],
      ["mao-002", false],
    ]);
  });

  it("a mãozinha fica sobre a cabeça de quem tem a mão aberta, e só dele", () => {
    const state = room({ "mao-001": hand("mao-001", {}), "mao-002": hand("mao-002", { dev: "kenji", estado: "vencida" }) });
    expect(handOf(state, "tiago")?.id).toBe("mao-001");
    expect(handOf(state, "kenji")).toBeUndefined();
  });

  it("o título diz quem pergunta e em que pedido, com o artigo da língua", () => {
    const [mine] = openHands(room({ "mao-001": hand("mao-001", {}) }));
    expect(mine && handTitle(mine)).toBe("O Tiago pergunta no pedido 1");
    setLocale([{ articles: { livia: "a" } }]);
    const hers = { ...(mine as HandView), dev: "livia", devName: "Lívia", ticketNumber: 4 };
    expect(handTitle(hers)).toBe("A Lívia pergunta no pedido 4");
  });
});

describe("a resposta", () => {
  const [open] = openHands(room({ "mao-001": hand("mao-001", {}) }));
  const mine = open as HandView;

  it("vai pelo botão, pelo texto, ou pelos dois (o texto vira um comentário no botão)", () => {
    expect(answerParams(mine, 2, "")).toEqual({ target: "mao-001", option: 2 });
    expect(answerParams(mine, undefined, "  Um só, com a data no nome. ")).toEqual({ target: "mao-001", text: "Um só, com a data no nome." });
    expect(answerParams(mine, 1, "com a data")).toEqual({ target: "mao-001", option: 1, text: "com a data" });
  });

  it("sem opção válida nem texto, não há o que mandar", () => {
    expect(answerParams(mine, undefined, "   ")).toBeUndefined();
    expect(answerParams(mine, 3, "")).toBeUndefined(); // só há duas opções
    expect(answerParams({ ...mine, options: [] }, 1, "")).toBeUndefined();
  });
});

describe("a mãozinha desenhada", () => {
  it("tem 16 x 16, só com as cores da paleta", () => {
    expect(HAND_ICON).toHaveLength(16);
    for (const row of HAND_ICON) {
      expect(row).toHaveLength(16);
      expect(row.replace(/[.]/g, "").split("").every((cell) => HAND_COLORS[cell] !== undefined)).toBe(true);
    }
  });
});
