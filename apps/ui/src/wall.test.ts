// O projeto na parede (o M37, ADR-0108): o placar, a placa das rodadas e a vez de falar.
import type { EnvelopeV1, EventLabel, ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { linesOf, TalkLog } from "./retro/talk.ts";
import { roundsOf, scoreOf } from "./retro/wall.ts";

type Entities = ObserverState["entities"];
const ID = "projeto-ficha";

function state(entities: Entities, day = 1): ObserverState {
  return {
    tick: 16200,
    sim_time: "2026-11-16T09:00:00-03:00",
    day,
    phase: "manha",
    session: { cartridge_version: "0.1.0", tick_seconds: 0.25, map: { id: "office_campsverso", width: 20, height: 17 } },
    clock: { mode: "continuous", scale: 1, paused: false },
    weather: {},
    entities,
    containers: {},
    motion: {},
    actions: {},
    needs: {},
    asleep: {},
    controllers: {},
    decisions: {},
  };
}

const project = (estado: string): Entities => ({
  [ID]: { kind: "project", display_name: "A ficha", attributes: { titulo: "A ficha", requisito: "Ver.", modelo: "funcionalidade", itens: "objetivo", ramo: "projeto/ficha", estado } },
});

const tickets = (...states: string[]): Entities =>
  Object.fromEntries(
    states.map((estado, i) => [
      `pedido-${String(i + 1)}`,
      { kind: "ticket", display_name: "Tarefa", attributes: { numero: i + 1, titulo: "Tarefa", tipo: "melhoria", tamanho: "P", projeto: ID, funcao: "programar", estado } },
    ]),
  );

const meeting = (attributes: Record<string, unknown>): Entities => ({
  "reuniao-1": { kind: "meeting", display_name: "", attributes: { numero: 1, tipo: "abertura", projeto: ID, pauta: "A ficha", convidados: "livia tiago", presentes: "livia tiago", dia: 1, tick: 10, ...attributes } },
});

describe("o placar do projeto", () => {
  it("sem projeto, não há placar; com ele, conta as feitas e o total", () => {
    expect(scoreOf(state({}))).toBeUndefined();
    const score = scoreOf(state({ ...project("em_andamento"), ...tickets("aceito", "aceito", "fazendo", "a_fazer") }));
    expect(score).toMatchObject({ frame: 1, done: [0, 2], total: [0, 4], share: 0.5 });
  });

  it("a luz diz o estado: planejando, à espera do proprietário, pausado e pronto", () => {
    const frame = (estado: string): number | undefined => scoreOf(state(project(estado)))?.frame;
    expect([frame("abertura"), frame("limites"), frame("pausado"), frame("homologado")]).toEqual([0, 2, 4, 5]);
    expect(scoreOf(state(project("abertura")))?.share).toBe(0);
  });

  it("um pedido travado acende a luz vermelha", () => {
    expect(scoreOf(state({ ...project("em_andamento"), ...tickets("travado", "fazendo") }))?.frame).toBe(3);
  });
});

describe("a placa das rodadas", () => {
  it("apagada sem reunião e na chamada; a última rodada é sempre a vermelha", () => {
    const at = (attributes: Record<string, unknown>): ReturnType<typeof roundsOf> => roundsOf(state({ ...project("perguntas"), ...meeting(attributes) }));
    expect(roundsOf(state(project("perguntas")))).toEqual({ frame: 0, turn: undefined });
    expect(at({ estado: "chamada" })).toEqual({ frame: 0, turn: undefined });
    expect(at({ estado: "andamento", rodada: 1, rodadas: 2, vez: "livia" })).toEqual({ frame: 2, turn: "livia" });
    expect(at({ estado: "andamento", rodada: 2, rodadas: 2, vez: "tiago" })).toEqual({ frame: 3, turn: "tiago" });
    expect(at({ estado: "andamento", rodada: 1, rodadas: 1, vez: "tiago" }).frame).toBe(3);
  });

  it("a que acabou hoje deixa a placa verde; no dia seguinte, ela apaga", () => {
    const entities = { ...project("limites"), ...meeting({ estado: "encerrada", rodada: 2, rodadas: 2, motivo: "completa" }) };
    expect(roundsOf(state(entities)).frame).toBe(4);
    expect(roundsOf(state(entities, 2)).frame).toBe(0);
  });
});

describe("a reunião na conversa", () => {
  it("a fala na reunião é uma fala; a chamada e a pergunta são linhas do sistema", () => {
    const fact = (id: string, type: string, data: Record<string, unknown>): EnvelopeV1 => ({ id, type: `campsverso.office.${type}`, tick: 10, data }) as unknown as EnvelopeV1;
    const labels: EventLabel[] = [
      { event: "campsverso.office.meeting.called.v1", text: "reunião chamada: {agenda}" },
      { event: "campsverso.office.question.raised.v1", text: "perguntou ao proprietário: {question}" },
    ];
    const now = state({ livia: { kind: "avatar", display_name: "Lívia", attributes: {} } });
    const log = TalkLog.of([
      fact("1", "meeting.called.v1", { agenda: "A ficha" }),
      fact("2", "meeting.said.v1", { avatar_id: "livia", text: "Falta saber quem usa." }),
      fact("3", "question.raised.v1", { avatar_id: "livia", question: "Quem usa?" }),
      fact("4", "meeting.passed.v1", { avatar_id: "livia" }),
    ]);
    expect(linesOf(log, now, "gerente", labels).map((line) => [line.kind, line.text])).toEqual([
      ["system", "Reunião chamada: A ficha"],
      ["speech", "Falta saber quem usa."],
      ["system", "Lívia perguntou ao proprietário: Quem usa?"],
    ]);
  });
});
