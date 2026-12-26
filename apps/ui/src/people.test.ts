import type { ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { farewellLines } from "./retro/farewell.ts";
import { seesOperator, whoView } from "./retro/who.ts";

const HOUR = 60 * 60 * 4; // a 250 ms por tick, como no escritório

/** 20:14 de uma sexta, com o que a cena traz. */
function night(entities: ObserverState["entities"]): ObserverState {
  return {
    tick: HOUR,
    sim_time: "2026-12-25T20:14:00-03:00",
    session: { tick_ms: 250 },
    entities,
    actions: {},
    asleep: {},
  } as unknown as ObserverState;
}

const dev = (name: string, present: boolean, more: Record<string, unknown> = {}): NonNullable<ObserverState["entities"][string]> => ({
  kind: "avatar",
  display_name: name,
  ...(present ? { position: { x: 3, y: 3 } } : {}),
  attributes: { papel: "dev", convocado_por: "gerente", convocado_origem: "gerente", convocado_chega: HOUR, convocado_ate: HOUR + (106 * HOUR) / 60, ...more },
});
const doing = (number: number, owner: string, state = "fazendo"): NonNullable<ObserverState["entities"][string]> => ({
  kind: "ticket",
  attributes: { numero: number, titulo: "Um conserto", estado: state, dono: owner },
});
const texts = (state: ObserverState): string[] => farewellLines(state, []).map((line) => `${line.name} ${line.text}${line.stays ? " (fica)" : ""}`);

describe("a janela de soltar o gerente (a tela 6, §6)", () => {
  it("diz o que a ADR-0113 faz com cada dev convocado", () => {
    expect(
      texts(night({
        tiago: dev("Tiago", false),
        rafael: dev("Rafael", true),
        livia: dev("Lívia", true),
        "pedido-012": doing(12, "livia"),
        "pedido-011": doing(11, "rafael", "entregue"),
      })),
    ).toEqual(["O Lívia termina o pedido 12 e vai embora, no máximo às 22:00. (fica)", "O Rafael não tem pedido na mão e vai agora.", "O Tiago estava a caminho e não vem mais."]);
  });

  it("quem está a caminho com um pedido na mão ainda vem terminá-lo", () => {
    expect(texts(night({ tiago: dev("Tiago", false), "pedido-012": doing(12, "tiago") }))).toEqual(["O Tiago ainda vem, termina o pedido 12 e vai embora, no máximo às 22:00. (fica)"]);
  });

  it("quem veio pelo telefone ou pelo projeto fica, com ou sem pedido", () => {
    expect(
      texts(night({ mei: dev("Mei", true, { convocado_origem: "telefone" }), tiago: dev("Tiago", true, { convocado_origem: "projeto" }), "pedido-012": doing(12, "tiago") })),
    ).toEqual(["O Mei fica até as 22:00. (fica)", "O Tiago fica com o projeto, no máximo até as 22:00. (fica)"]);
  });

  it("no expediente, ou sem ninguém convocado, não há linha: solta na hora", () => {
    expect(texts(night({ tiago: dev("Tiago", true, { convocado_por: null }), "pedido-012": doing(12, "tiago") }))).toEqual([]);
  });
});

describe("quem entrou (a tela 6, §6)", () => {
  it("com o gerente na mão, o botão solta e sai; soltando, ele espera", () => {
    const camps = { login: "camps", role: "owner" } as const;
    expect(whoView({ ...camps, mine: true, leaving: false })).toMatchObject({ login: "camps", roleName: "proprietário", exit: "Soltar e sair", enabled: true });
    expect(whoView({ ...camps, mine: true, leaving: true })).toMatchObject({ exit: "Soltando o gerente…", enabled: false });
    expect(whoView({ login: "bia", role: "guest", mine: false, leaving: false })).toMatchObject({ roleName: "convidado", exit: "Sair", may: "Só assiste: não fala, não responde e não assume." });
  });

  it("a troca de visão é do proprietário e do operador", () => {
    expect((["owner", "operator", "player", "guest", undefined] as const).map(seesOperator)).toEqual([true, true, false, false, true]);
  });
});
