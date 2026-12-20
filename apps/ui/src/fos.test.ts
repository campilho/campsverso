import type { KnowledgeItem } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { FosClient, FosError, sentence } from "./fos/api.ts";
import { answerText, changeOf, dateText, EVERY_RIGHT, fileTag, filtered, machineLine, NO_FILTERS, NO_PROJECT, onMachine, plainText, sectionsFor, situation, sizeText, titleOf, undoable, whoText } from "./fos/model.ts";

const ITEM: KnowledgeItem = { item_id: "item-0001", title: "A feira", kind: "document", status: "approved", origin: { by: "ana", at: "2026-12-19T14:22:00-03:00" } };

describe("a janela do FOS 9000 (o M36, ADR-0107)", () => {
  it("as seções são as que o papel pode abrir", () => {
    expect(sectionsFor(new Set(["ask", "read", "propose"])).map((s) => s.id)).not.toContain("revisao");
    expect(sectionsFor(EVERY_RIGHT).map((s) => s.id)[0]).toBe("revisao");
    expect(sectionsFor(new Set())).toEqual([]);
  });

  it("a situação de uma ficha", () => {
    const of = (more: Partial<KnowledgeItem>): string => situation({ ...ITEM, ...more }, "2026-12-19").label;
    expect(of({})).toBe("valendo");
    expect(of({ valid_until: "2026-12-19" })).toBe("valendo"); // o último dia ainda vale
    expect(of({ valid_until: "2026-12-18" })).toBe("vencido");
    expect(of({ status: "held" })).toBe("retido");
    expect(of({ status: "archived" })).toBe("arquivado");
    expect(of({ status: "archived", replaced_by: "item-0002" })).toBe("substituído");
  });

  it("os textos curtos", () => {
    expect(fileTag({ ...ITEM, filename: "contrato.v2.pdf" })).toBe("PDF");
    expect(fileTag(ITEM)).toBe("TEXTO");
    expect(dateText("2026-12-19T14:22:00-03:00")).toBe("19/12/2026");
    expect(dateText("2026-12-19T14:22:00-03:00", true)).toBe("19/12 14:22");
    expect(dateText("2026-12-20T02:46:00+00:00", true)).toBe("19/12 23:46"); // a hora de São Paulo
    expect(dateText("2026-12-31")).toBe("31/12/2026");
    expect(plainText("## Contato\n\n| Dia | Hora |\n|---|---|\n| sábado | **8h** |")).toBe("Contato · Dia · Hora · sábado · 8h");
    expect([sizeText(12), sizeText(2048), sizeText(1_258_291)]).toEqual(["12 B", "2 KB", "1,2 MB"]);
    expect([whoText("fos"), whoText("ana"), whoText("reunioes")]).toEqual(["FOS 9000", "Ana", "a ata da reunião"]);
    expect(sentence("não achei este item")).toBe("Não achei este item.");
  });

  it("os filtros, com os itens sem projeto", () => {
    const items = [ITEM, { ...ITEM, item_id: "item-0002", project: "feira", kind: "rule" as const }];
    expect(filtered(items, NO_FILTERS)).toHaveLength(2);
    expect(filtered(items, { ...NO_FILTERS, project: NO_PROJECT }).map((i) => i.item_id)).toEqual(["item-0001"]);
    expect(filtered(items, { ...NO_FILTERS, kind: "rule" }).map((i) => i.item_id)).toEqual(["item-0002"]);
  });

  it("a troca mostra o antes e o depois", () => {
    expect(changeOf({ ...ITEM, replaces: "item-0009", summary: "até as 7h" }, { ...ITEM, summary: "até as 8h" })).toEqual({ tag: "troca", before: "até as 8h", after: "até as 7h" });
    expect(changeOf({ ...ITEM, kind: "rule", summary: "x" }, undefined).tag).toBe("regra da casa");
  });

  it("só a última mudança de um item se desfaz", () => {
    const entry = (entry_id: number, action: string, item_id = "item-0001") => ({ entry_id, at: "", who: "ana", action, item_id });
    expect([...undoable([entry(4, "archived"), entry(3, "approved"), entry(2, "rejected", "item-0002")])]).toEqual([[4, "restore"], [2, "restore"]]);
    expect([...undoable([entry(3, "approved"), entry(2, "proposed")])]).toEqual([[3, "archive"]]);
    expect([...undoable([entry(5, "restored"), entry(4, "archived")])]).toEqual([]);
  });

  it("o clique na máquina vale nas casas que o desenho dela cobre", () => {
    const state = { entities: { fos: { kind: "fos_machine", position: { x: 26, y: 2 }, attributes: {} } } };
    expect([onMachine(state, 26, 2), onMachine(state, 27, 0)]).toEqual([true, true]);
    expect([onMachine(state, 25, 2), onMachine(state, 26, 3)]).toEqual([false, false]);
  });

  it("a frase da máquina", () => {
    expect(machineLine(undefined)).toBe("Sem sinal.");
    expect(machineLine({ alive: false, state: "ocioso" })).toBe("Sem sinal.");
    expect(machineLine({ alive: true, state: "esperando", waiting: 2 })).toBe("2 coisas para revisar.");
    expect(machineLine({ alive: true, state: "recebendo", waiting: 2 })).toBe("Lendo um arquivo…");
  });

  it("o cliente manda o pedido, e a recusa vira a frase do serviço", async () => {
    const sent: [string, RequestInit | undefined][] = [];
    const answers = [new Response('{"items":[]}'), new Response('{"detail":"o seu papel não pode fazer isso"}', { status: 403 }), new Response("<html>", { status: 502 })];
    const client = new FosClient((url, init) => {
      sent.push([url, init]);
      const next = answers.shift();
      return next === undefined ? Promise.reject(new TypeError("sem rede")) : Promise.resolve(next);
    });
    expect(await client.ask("items", { kind: "rule" })).toEqual({ items: [] });
    expect(sent[0]?.[1]?.body).toBe('{"op":"items","kind":"rule"}');
    await expect(client.ask("approve", { item_id: "item-0001" })).rejects.toThrow("O seu papel não pode fazer isso.");
    await expect(client.ask("log")).rejects.toThrow("O FOS 9000 não respondeu");
    await expect(client.ask("log")).rejects.toBeInstanceOf(FosError);
  });

  it("o arquivo vai no corpo, e a ficha com acento, no cabeçalho", async () => {
    let seen: RequestInit | undefined;
    const client = new FosClient((_, init) => {
      seen = init;
      return Promise.resolve(new Response("{}"));
    });
    await client.upload(new File(["oi"], "ação.txt"), { project: "feira" });
    const card = new Headers(seen?.headers).get("x-ficha") ?? "";
    expect(JSON.parse(decodeURIComponent(card))).toEqual({ project: "feira", filename: "ação.txt" });
  });

  it("dá um nome à ficha e junta a resposta num texto", () => {
    expect(titleOf("Que horas a padaria abre? E fecha?")).toBe("Que horas a padaria abre");
    expect(titleOf(`Uma ${"frase comprida ".repeat(9)}`)).toMatch(/^Uma frase.{40,75}…$/);
    expect(titleOf("  ")).toBe("");
    const answer = { question_id: "q-1", text: "Que horas?", at: "2026-12-19T09:00:00-03:00", state: "answered" as const };
    expect(answerText({ ...answer, parts: [{ text: "**Às 8h**", sources: [1] }, { text: ", sempre.", sources: [] }] })).toBe("Às 8h, sempre.");
    expect(answerText(answer)).toBe("Não encontrei no acervo.");
  });
});
