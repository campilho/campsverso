import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { CONTRACTS_DIR, EventValidator, checkExamples, loadSchemas, readJson, typeInfos } from "../src/contracts.ts";

describe("validador ajv dos contratos", () => {
  it("aceita os válidos e recusa os inválidos com o código esperado", () => {
    expect(checkExamples()).toEqual([]);
  });

  it("conhece os 78 eventos (os da v0.1 e da v0.2, os da Morada do Sol, os 4 das encomendas, a entrada e a saída do avatar, os 3 do contrato de trabalho, a fala, o relógio que alcança o real, os 5 do pedido do escritório, os 2 avisos do orçamento na v2, os tetos mudados e a sessão em milissegundos, o passo na oficina e o robô da bancada, que começa e termina, os 4 do PR do dev, a troca de versão, a luz da sala, o passo das mãos e o fim da sessão, a devolução maior, o pedido arquivado e os 3 da mão levantada, e o resto do M29: a mão ligada, o freio das mentes, a visita, o recado, a trava atingida e as mensagens da linha, e a sessão aberta e fechada, a trava, a reflexão, o pedido estacionado e solto e a pausa do M32, e as instruções da mente do M34, os do projeto do M35, a pergunta ao FOS 9000 do M36 e o desenho do M38) e 26 comandos, com o do vigia, o da versão, o da resposta pelo telefone, o de ligar o telefone pela tela, o do /pausar, o do plano, os 4 da integração e o da homologação que falha e o do desenho", () => {
    const kinds = typeInfos(loadSchemas()).map((info) => info.kind);
    expect(kinds.filter((kind) => kind === "event")).toHaveLength(138);
    expect(kinds.filter((kind) => kind === "command")).toHaveLength(28);
  });

  it("recusa um evento da regra oculta publicado como world", () => {
    const path = join(CONTRACTS_DIR, "examples", "valid", "campsverso.rules.effect_applied.v1.json");
    const event = { ...readJson(path), visibility: "world" };
    const codes = new EventValidator().validate(event).map((problem) => problem.code);
    expect(codes).toEqual(["visibility_mismatch"]);
  });
});
