import { CONTRACT_TYPES, type Envelope } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

describe("contratos vistos pela UI", () => {
  it("conhecem a visibilidade de cada tipo", () => {
    // 78 eventos e 11 comandos: a fala, o relógio que alcança o real e o pedido do escritório
    // chegaram no M23 (ADR-0078); os avisos do orçamento na v2, os tetos mudados e o comando deles,
    // no M24 (ADR-0080), a sessão com o tick em milissegundos (ADR-0081), o passo na oficina e o
    // robô da bancada, que começa e termina; no M25, os quatro do PR do dev com o comando do vigia
    // e a troca de versão com o comando dela (ADR-0083); a luz da sala (ADR-0088); o passo das mãos
    // e o fim da sessão (ADR-0089); a devolução maior (ADR-0092); o pedido arquivado (ADR-0093);
    // os três da mão levantada e o comando da resposta pelo telefone (ADR-0098), e o resto do M29:
    // a mão ligada, o freio das mentes, a visita, o recado, a trava atingida, as mensagens da linha
    // e o "Ligar o telefone"; no M32 (ADR-0103), a sessão aberta e fechada, a trava, a reflexão,
    // o pedido estacionado e solto, a pausa do gerente e o comando do `/pausar`; no M34
    // (ADR-0105), as instruções da mente; no M35 (ADR-0106), os quatro do projeto e o comando do
    // plano, os oito e os quatro da integração no ramo do projeto, o pedido dividido, a rodada de ajustes
    // e a homologação que falha, com o comando dela; no M38 (ADR-0110), o desenho de um dev, com o
    // comando do publicador.
    expect(Object.keys(CONTRACT_TYPES)).toHaveLength(166);
    expect(CONTRACT_TYPES["campsverso.office.ticket.parked.v1"].visibility).toBe("world");
    expect(CONTRACT_TYPES["campsverso.office.session.closed.v1"].visibility).toBe("world");
    expect(CONTRACT_TYPES["campsverso.office.hand.answered.v1"].visibility).toBe("world");
    expect(CONTRACT_TYPES["campsverso.world.version.changed.v1"].visibility).toBe("world");
    expect(CONTRACT_TYPES["campsverso.workshop.robot_called.v1"].visibility).toBe("observer");
    expect(CONTRACT_TYPES["campsverso.avatar.spoke.v1"].visibility).toBe("world");
    expect(CONTRACT_TYPES["campsverso.rules.effect_applied.v1"].visibility).toBe("internal");
    expect(CONTRACT_TYPES["campsverso.perception.updated.v1"].visibility).toBe("agent");
  });

  it("tipam o payload pelo tipo do evento", () => {
    const event: Envelope<"campsverso.world.clock.phase_changed.v1"> = {
      specversion: "1.0",
      id: "019a1b2c-3d4e-7f60-8a9b-0c1d2e3f4a5b",
      source: "/kernel/farm-camps-01",
      type: "campsverso.world.clock.phase_changed.v1",
      time: "2026-10-11T22:00:00Z",
      datacontenttype: "application/json",
      dataschema: "contracts://events/world/clock.phase_changed.v1",
      worldid: "farm-camps-01",
      cartridge: "farm_camps",
      seq: 1,
      provenance: "simulated",
      visibility: "world",
      data: { phase: "amanhecer", day: 2 },
    };
    expect(event.data.day).toBe(2);
  });
});
