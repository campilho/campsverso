/** A tela retrô do escritório (docs/design/briefing-tela.md): a luz, o relógio e os chips das
 * pessoas, em funções puras. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { bannerOf, type Banner, type Notice } from "./banner.ts";
import { articleOf, choicesOf, ofName, setLocale, theName } from "./locale.ts";
import { parkedLine, summonsOf, type PullRequestView, type TicketView } from "./panels/office.ts";
import type { Step } from "./queue.ts";
import { chipsOf, clockView, lightOf, robotLine, summonShort, versionLine } from "./retro/model.ts";
import { overHead } from "./progress.ts";
import { handsLine, modelsFor, paperPullRequest, profileLine } from "./retro/clipboard.ts";
import { BADGE_SAID, badgeText, fitCommand, screenView, stepCommand, terminalOf } from "./retro/devscreen.ts";
import { prsText, systemOf } from "./retro/system.ts";
import {
  completeMention,
  linesOf,
  mentionQuery,
  mentionTarget,
  peopleLine,
  peopleOf,
  personTag,
  splitMentions,
  suggestionsOf,
  TalkLog,
} from "./retro/talk.ts";
import {
  EMPTY_DRAFT,
  badgeOfPullRequest,
  boardSummary,
  cardOf,
  counterOf,
  ghostsOf,
  nextNumber,
  nextTab,
  parseDraft,
  pinOf,
  remainingOf,
  stateLabel,
  stripSummary,
  stripsOf,
  whoLine,
  writtenOf,
  type BoardCard,
} from "./retro/tickets.ts";

function state(overrides: Partial<ObserverState> = {}): ObserverState {
  return {
    tick: 16200,
    sim_time: "2026-11-16T09:00:00-03:00",
    day: 1,
    phase: "manha",
    session: { cartridge_version: "0.1.0", tick_seconds: 2, map: { id: "office_campsverso", width: 20, height: 17 } },
    clock: { mode: "continuous", scale: 1, paused: false },
    weather: {},
    entities: {},
    containers: {},
    motion: {},
    actions: {},
    needs: {},
    asleep: {},
    controllers: {},
    decisions: {},
    ...overrides,
  };
}

const swap: Banner = { text: "Trocando de versão…", tone: "info", kind: "troca" };

describe("a luz da barra de cima", () => {
  it("é verde online, âmbar na troca e na espera, vermelha sem conexão, sempre com o rótulo", () => {
    expect(lightOf("open", true, undefined)).toEqual({ color: "verde", label: "online" });
    expect(lightOf("open", true, swap)).toEqual({ color: "ambar", label: "atualizando" });
    expect(lightOf("open", true, { ...swap, kind: "espera" }).color).toBe("ambar");
    expect(lightOf("open", true, { ...swap, kind: "fresh" }).color).toBe("verde");
    expect(lightOf("closed", true, swap)).toEqual({ color: "vermelha", label: "sem conexão" });
    expect(lightOf("connecting", true, undefined).color).toBe("vermelha");
    expect(lightOf("open", false, undefined).color).toBe("vermelha"); // o mundo parou de pulsar
  });
});

describe("o relógio da barra de baixo", () => {
  it("diz a hora, a data com a fase e o ritmo só quando não é 1×", () => {
    expect(clockView(state(), "09:00:12")).toEqual({ hour: "09:00", day: "16/11 · manhã" });
    const fast = state({ day: 3, phase: "tarde", clock: { mode: "continuous", scale: 72, paused: false } });
    expect(clockView(fast, "15:30:00")).toEqual({ hour: "15:30", day: "16/11 · tarde" });
  });
});

describe("os chips das pessoas", () => {
  const out = { kind: "avatar", display_name: "Camps", attributes: { papel: "dev" } }; // fora: sem posição
  const camps = { ...out, position: { x: 4, y: 6 } };
  const vigia = { kind: "avatar", display_name: "Vigia", position: { x: 2, y: 14 }, attributes: { papel: "vigia" } };
  const gerente = { kind: "avatar", display_name: "Gerente", position: { x: 9, y: 14 }, attributes: { papel: "gerente" } };
  const testador = { kind: "robot", display_name: "Testador", position: { x: 15, y: 4 }, attributes: {} };
  const briefing = { kind: "robot", display_name: "Briefing", position: { x: 16, y: 4 }, attributes: {} };

  it("vêm nesta ordem: o dev, o vigia, o gerente e os robôs, com a etiqueta de quem controla", () => {
    const office = state({
      entities: { testador, gerente, vigia, camps, briefing },
      controllers: {
        camps: { type: "llm" },
        vigia: { type: "script" },
        gerente: { type: "human" },
      } as unknown as ObserverState["controllers"],
    });
    const chips = chipsOf(office, "gerente", office.tick);
    expect(chips.map((c) => [c.id, c.tag])).toEqual([
      ["camps", "LLM"],
      ["vigia", "script"],
      ["gerente", "você"],
      ["briefing", "robô"],
      ["testador", "robô"],
    ]);
    expect(chips.find((c) => c.id === "vigia")).toMatchObject({ icon: "vigiar", line: "vigiando", away: false });
    const looking = state({ ...office, actions: { vigia: { action: "wait" } } as unknown as ObserverState["actions"] });
    expect(chipsOf(looking, "gerente", office.tick).find((c) => c.id === "vigia")?.line).toBe("vigiando"); // olhando a sala
    expect(chips.find((c) => c.id === "gerente")?.line).toBe("no escritório");
    expect(chips.filter((c) => c.robot).map((c) => c.line)).toEqual(["parado", "parado"]);
  });

  it("o gerente com o script não é você, e a ação curta vai na linha, a intenção no title", () => {
    const office = state({
      entities: { camps, gerente },
      controllers: { gerente: { type: "script" } } as unknown as ObserverState["controllers"],
      actions: { camps: { action: "work", intent: "o pedido 3" } } as unknown as ObserverState["actions"],
    });
    const chips = chipsOf(office, "gerente", office.tick);
    // O gerente sem ninguém nele é o telefonista do M29: na linha, parado ou esperando uma mão.
    expect(chips.find((c) => c.id === "gerente")).toMatchObject({ tag: "script", line: "na linha" });
    const waiting = state({ ...office, actions: { gerente: { action: "wait" } } as unknown as ObserverState["actions"] });
    expect(chipsOf(waiting, "gerente", office.tick).find((c) => c.id === "gerente")?.line).toBe("na linha");
    const dev = chips.find((c) => c.id === "camps");
    expect(dev?.icon).toBe("work");
    expect(dev?.title).toBe(`${dev?.line ?? ""} · o pedido 3`);
    expect(dev?.line.charAt(0)).toBe(dev?.line.charAt(0).toLowerCase());
  });

  it("o dev na mesa com uma sessão na oficina diz quem programa e o modelo (ADR-0089)", () => {
    setLocale([{ choices: { hands: { claude_code: "Claude Code" }, models: { "claude-opus-5-5": "Opus 5.5" } } }]);
    const step = { ticket_id: "pedido-003", tool: "Edit", ok: true, tick: 16100, harness: "claude_code", model: "claude-opus-5-5" };
    const office = state({
      entities: { camps, gerente },
      actions: { camps: { action: "work", intent: "o pedido 3" } } as unknown as ObserverState["actions"],
      workshop: { steps: { camps: step } },
    });
    const dev = chipsOf(office, "gerente", office.tick).find((c) => c.id === "camps");
    expect(dev?.line).toBe("programando · Claude Code · Opus 5.5");
    expect(dev?.title).toBe("programando · Claude Code · Opus 5.5 · o pedido 3");
    // Um passo velho, ou do v1 (sem as mãos), não muda a linha.
    const old = state({ ...office, workshop: { steps: { camps: { ...step, tick: 0 } } } });
    expect(chipsOf(old, "gerente", 16200 + 3 * 3600).find((c) => c.id === "camps")?.line).not.toContain("programando");
    const v1 = state({ ...office, workshop: { steps: { camps: { ticket_id: "pedido-003", tool: "ler", ok: true, tick: 16100 } } } });
    expect(chipsOf(v1, "gerente", v1.tick).find((c) => c.id === "camps")?.line).not.toContain("programando");
    setLocale([]);
  });

  it("quem dorme mostra dormindo, e quem está fora tem a borda tracejada", () => {
    const office = state({
      entities: { camps: out, gerente },
      asleep: { gerente: true },
    });
    const chips = chipsOf(office, "gerente", office.tick);
    expect(chips.find((c) => c.id === "camps")).toMatchObject({ away: true, icon: "fora", line: "fora" });
    expect(chips.find((c) => c.id === "gerente")).toMatchObject({ icon: "dormir", line: "dormindo" });
  });

  it("o dev fora da visão do jogador vem da convocação na linha do tempo, e o gerente fora também aparece", () => {
    const empty = state({ entities: {} });
    expect(chipsOf(empty, "gerente", empty.tick).map((c) => [c.id, c.away])).toEqual([["gerente", true]]);
    const event = {
      type: "campsverso.office.staff.summoned.v1",
      data: { avatar_id: "camps", by: "gerente", origin: "botao", arrives_tick: 16260, until_tick: 16800 },
    } as unknown as EnvelopeV1;
    const chips = chipsOf(empty, "gerente", empty.tick, [event]);
    expect(chips.map((c) => c.id)).toEqual(["camps", "gerente"]);
    expect(chips[0]).toMatchObject({ name: "Camps", away: true, line: "a caminho · 09:02" });
  });

  it("a linha curta da convocação: a caminho, convocado até uma hora, fora", () => {
    const summon = { convocado_por: "gerente", convocado_chega: 16260, convocado_ate: 16200 + 6 * 60 * 30 };
    const coming = state({ entities: { camps: { ...out, attributes: { papel: "dev", ...summon } } } });
    const [dev] = summonsOf(coming);
    expect(dev && summonShort(coming, dev)).toBe("a caminho · 09:02");
    const there = state({ entities: { camps: { ...camps, attributes: { papel: "dev", ...summon } } } });
    const [present] = summonsOf(there);
    expect(present && summonShort(there, present)).toBe("convocado até 15:00");
    const away = state({ entities: { camps: out } });
    const [gone] = summonsOf(away);
    expect(gone && summonShort(away, gone)).toBe("fora");
    // A Lívia (ADR-0096), convocada, pelo artigo da língua.
    setLocale([{ articles: { livia: "a" } }]);
    const hers = state({ entities: { livia: { ...camps, display_name: "Lívia", attributes: { papel: "dev", ...summon } } } });
    const [her] = summonsOf(hers);
    expect(her && summonShort(hers, her)).toBe("convocada até 15:00");
    setLocale([]);
  });

  it("o artigo de cada nome: o Kenji, a Lívia, e o da língua por cima do padrão (ADR-0096)", () => {
    expect([articleOf("livia"), theName("livia", "Lívia"), ofName("kenji", "Kenji")]).toEqual(["o", "o Lívia", "do Kenji"]);
    setLocale([{ articles: { livia: "a" } }]);
    expect([articleOf("livia"), theName("livia", "Lívia"), ofName("livia", "Lívia"), ofName("kenji", "Kenji")]).toEqual(["a", "a Lívia", "da Lívia", "do Kenji"]);
    setLocale([]);
  });
});

describe("o robô da bancada", () => {
  it("trabalha, passa ou falha pela última chamada, e volta a parado depois", () => {
    const robots = (robot: { state: "working" | "passed" | "failed"; tick: number }): ObserverState =>
      state({ workshop: { robots: { testador: { ...robot, avatar_id: "camps" } } } });
    expect(robotLine(state(), "testador", 16200)).toBe("parado");
    expect(robotLine(robots({ state: "working", tick: 16100 }), "testador", 16200)).toBe("trabalhando");
    expect(robotLine(robots({ state: "passed", tick: 16190 }), "testador", 16200)).toBe("passou");
    expect(robotLine(robots({ state: "failed", tick: 16190 }), "testador", 16200)).toBe("falhou");
    expect(robotLine(robots({ state: "passed", tick: 10000 }), "testador", 16200)).toBe("parado");
    expect(robotLine(robots({ state: "working", tick: 0 }), "testador", 16200)).toBe("parado"); // passou das duas horas
  });
});

describe("o quadro de cortiça (§3.4)", () => {
  const ticket = (n: number, state: string, extra: Partial<TicketView> = {}): TicketView => ({
    id: `pedido-${String(n).padStart(3, "0")}`,
    number: n,
    title: `Pedido ${String(n)}`,
    description: "",
    acceptance: "",
    size: "M",
    state,
    owner: undefined,
    author: "gerente",
    comment: undefined,
    patch: undefined,
    pr: undefined,
    harness: undefined,
    model: undefined,
    profile: undefined,
    assignee: undefined,
    group: undefined,
    parked: undefined,
    pausing: false,
    next: undefined,
    project: undefined,
    function: undefined,
    depends: [],
    ...extra,
  });
  const open = { number: 7, url: "https://github.com/campilho/campsverso/pull/7", state: "aberto", ci: "success" };
  const tickets = [
    ticket(1, "aceito", { pr: { ...open, number: 5, state: "mesclado" } }),
    ticket(2, "entregue", { pr: open }),
    ticket(3, "fazendo", { owner: "camps" }),
    ticket(4, "a_fazer"),
    ticket(5, "a_fazer"),
  ];

  it("põe os pedidos nas quatro ripas, primeiro o que anda; o travado conta em Fazendo, e o arquivado não tem ripa", () => {
    const strips = stripsOf([...tickets, ticket(6, "arquivado"), ticket(7, "travado"), ticket(8, "fazendo"), ticket(9, "aceito")]);
    expect(strips.map((s) => [s.label, s.tickets.map((t) => t.number)])).toEqual([
      ["Fazendo", [3, 8, 7]], // o travado por último
      ["Entregue", [2]],
      ["A fazer", [4, 5]],
      ["Aceito", [9, 1]], // o mais novo em cima
    ]);
    expect(strips.map((s) => s.name)).toEqual(["Fazendo, 3 pedidos, 1 travado", "Entregue, 1 pedido", "A fazer, 2 pedidos", "Aceito, 2 pedidos"]);
    expect(strips.map((s) => [s.stuck, s.note])).toEqual([[1, "1 travado"], [0, ""], [0, ""], [0, ""]]);
    // Sem pedido, a ripa diz o que isso quer dizer.
    expect(stripsOf([]).map((s) => [s.name, s.note])).toEqual([
      ["Fazendo, 0 pedidos", "ninguém com pedido na mão"],
      ["Entregue, 0 pedidos", "nada à espera"],
      ["A fazer, 0 pedidos", "nada na fila"],
      ["Aceito, 0 pedidos", "nada aceito ainda"],
    ]);
    expect(stateLabel("travado")).toBe("TRAVADO");
    expect(parkedLine({ why: "estacionar", reason: "Depende de rede." })).toBe("Travado: o dev estacionou. Depende de rede.");
    expect(parkedLine({ why: "pausa", reason: "O gerente pausou o pedido." })).toBe("Travado: o gerente pausou.");
    expect(parkedLine({ why: "novo", reason: "" })).toBe("Travado: novo.");
  });

  it("no celular, o cabeçalho conta cada ripa", () => {
    expect(stripSummary(stripsOf([]))).toBe("0 fazendo · 0 entregues · 0 a fazer · 0 aceitos");
    const some = [ticket(1, "aceito"), ticket(2, "aceito"), ticket(3, "fazendo"), ticket(4, "travado"), ticket(5, "entregue")];
    expect(stripSummary(stripsOf(some))).toBe("2 fazendo · 1 entregue · 0 a fazer · 2 aceitos");
  });

  it("diz no cabeçalho quantos pedidos há, sem os arquivados", () => {
    expect(boardSummary([...tickets, ticket(6, "arquivado")])).toBe("5 pedidos");
    expect(boardSummary([ticket(1, "a_fazer")])).toBe("1 pedido");
  });

  it("anda entre as abas pelas setas, dando a volta, e Home e End vão às pontas", () => {
    expect(nextTab(0, "ArrowRight", 4)).toBe(1);
    expect(nextTab(3, "ArrowRight", 4)).toBe(0);
    expect(nextTab(0, "ArrowLeft", 4)).toBe(3);
    expect(nextTab(2, "Home", 4)).toBe(0);
    expect(nextTab(1, "End", 4)).toBe(3);
    expect(nextTab(1, "Enter", 4)).toBeUndefined();
  });

  it("põe a ficha fantasma do pedido que o gerente está escrevendo e dos que estão na fila", () => {
    const step = (title: string, assignee?: string): Step => ({
      label: `Escrever o pedido "${title}"`,
      proposal: { avatar_id: "gerente", action: "write_ticket", params: { title, size: "M", ...(assignee === undefined ? {} : { assignee }) } },
      near: "quadro",
    });
    const walk: Step = { label: "Ir até a porta", proposal: { avatar_id: "gerente", action: "move", params: { near: "porta" } } };
    const writing = state({
      actions: { gerente: { action: "write_ticket", params: { title: "A lousa", size: "M" } } } as unknown as ObserverState["actions"],
    });
    // A faixa da fantasma é a do "para quem" (ADR-0093); sem ele, a neutra.
    expect(ghostsOf([walk, step("O café", "kenji")], writing, "gerente")).toEqual([
      { title: "A lousa", dev: undefined },
      { title: "O café", dev: "kenji" },
    ]);
    expect(ghostsOf([walk], state(), "gerente")).toEqual([]);
    expect(ghostsOf([], writing, "camps")).toEqual([]); // só os passos de quem joga
  });

  it("diz de quem é a ficha, o selo do PR, o pino e o número de prévia", () => {
    const office = state({
      entities: {
        camps: { kind: "avatar", display_name: "Camps", attributes: { papel: "dev" } },
        gerente: { kind: "avatar", display_name: "Gerente", attributes: { papel: "gerente" } },
      },
    });
    expect(whoLine(ticket(3, "fazendo", { owner: "camps" }), office)).toBe("com Camps");
    expect(whoLine(ticket(4, "a_fazer"), office)).toBe("do gerente");
    expect(whoLine(ticket(4, "a_fazer", { author: undefined }), office)).toBe("");
    expect(badgeOfPullRequest(open)).toBe("ci_verde");
    expect(badgeOfPullRequest({ ...open, ci: "failure" })).toBe("ci_vermelho");
    expect(badgeOfPullRequest({ ...open, ci: "" })).toBe("pr");
    expect(badgeOfPullRequest({ ...open, state: "mesclado" })).toBe("mesclado");
    expect(badgeOfPullRequest({ ...open, state: "fechado" })).toBeUndefined();
    expect([pinOf(1), pinOf(2)]).toEqual(["vermelho", "azul"]);
    expect(nextNumber(tickets)).toBe(6);
    expect(nextNumber([])).toBe(1);
    expect(stateLabel("entregue")).toBe("ENTREGUE");
  });
});

describe("a ficha da cortiça (briefing-tela-6.md, §3) e a ficha aberta", () => {
  const base: TicketView = {
    id: "pedido-017",
    number: 17,
    title: "Um relatório da semana no quadro",
    description: "Toda sexta.",
    acceptance: "",
    size: "M",
    state: "a_fazer",
    owner: undefined,
    author: "gerente",
    comment: undefined,
    patch: undefined,
    pr: undefined,
    harness: undefined,
    model: undefined,
    profile: undefined,
    assignee: undefined,
    group: undefined,
    parked: undefined,
    pausing: false,
    next: undefined,
    project: undefined,
    function: undefined,
    depends: [],
  };
  const open = { number: 11, url: "https://github.com/campilho/campsverso/pull/11", state: "aberto", ci: "success" };

  const now = state({ tick: 100_000, entities: { tiago: { kind: "avatar", display_name: "Tiago", attributes: { papel: "dev" } }, kenji: { kind: "avatar", display_name: "Kenji", attributes: { papel: "dev" } } } });
  const cardFor = (extra: Partial<TicketView>, all: readonly TicketView[] = [], manager = true): BoardCard => cardOf({ ...base, ...extra }, { state: now, tick: now.tick, all, manager });
  const back = (minutes: number): number => now.tick - minutes * 30 - 5; // ticks de 2 s

  it("diz em cima o que o pedido é: o número, o tamanho, o título e de quem é", () => {
    expect(cardFor({})).toEqual({
      id: "pedido-017",
      number: "#17",
      size: "M",
      dev: undefined,
      who: "quem estiver livre",
      waits: "",
      title: "Um relatório da semana no quadro",
      stub: undefined, // sem nada a dizer, o canhoto não existe
      label: "Pedido 17: Um relatório da semana no quadro",
    });
    // A cor e o rosto (ADR-0093, decisão 11): o dev do "para quem" na fila; quem pegou, depois.
    const queued = cardFor({ assignee: "kenji" });
    expect([queued.dev, queued.who, queued.label]).toEqual(["kenji", "para o Kenji", "Pedido 17: Um relatório da semana no quadro, para Kenji"]);
    const taken = cardFor({ state: "fazendo", assignee: "kenji", owner: "tiago" });
    expect([taken.dev, taken.who]).toEqual(["tiago", "Tiago"]);
    expect(cardFor({ assignee: "kenji", group: "grupo-017" }).label).toBe("Pedido 17: Um relatório da semana no quadro, para todos");
  });

  it("diz na fila o que o pedido ainda espera, até ser aceito", () => {
    const all = [{ ...base, id: "pedido-010", number: 10, state: "fazendo" }, { ...base, id: "pedido-011", number: 11, state: "a_fazer" }];
    expect(cardFor({ depends: [10, 11] }, all)).toMatchObject({ who: "livre", waits: "espera o #10 e o #11", label: "Pedido 17: Um relatório da semana no quadro, espera o #10 e o #11" });
    expect(cardFor({ depends: [10] }, [{ ...base, number: 10, state: "aceito" }]).waits).toBe("");
    expect(cardFor({ state: "fazendo", depends: [10] }, all).waits).toBe("");
  });

  it("diz no canhoto como ele está: o tempo, o travado e o devolvido", () => {
    const doing = cardFor({ state: "fazendo", owner: "tiago", since: back(26) });
    expect(doing.stub).toEqual({ icon: undefined, text: "começou há 26 min", stamp: undefined, title: "" });
    expect(doing.label).toBe("Pedido 17: Um relatório da semana no quadro, com Tiago, começou há 26 min");
    expect(cardFor({ state: "fazendo", owner: "tiago" }).stub).toBeUndefined(); // um pedido de antes, sem a hora
    const parked = cardFor({ state: "travado", owner: "tiago", comment: "Siga.", since: back(26) });
    expect(parked.stub).toMatchObject({ text: "estacionado", stamp: "travado" });
    expect(parked.label).toBe("Pedido 17: Um relatório da semana no quadro, com Tiago, travado");
    expect(cardFor({ comment: "Falta o caso vazio." }).stub).toEqual({ icon: undefined, text: "", stamp: "devolvido", title: "" });
    // O comentário do aceito e o motivo do arquivamento não são uma devolução (28/nov).
    expect(cardFor({ state: "aceito", comment: "Falta o caso vazio.", pr: open }).stub).toBeUndefined();
    expect(cardFor({ state: "arquivado", comment: "O outro dev venceu." }).stub).toBeUndefined();
  });

  it("junta o CI e o PR numa coisa só, com o que falta (ADR-0112)", () => {
    const delivered = (pr: Partial<PullRequestView>, extra: Partial<TicketView> = {}, manager = true): BoardCard["stub"] => cardFor({ state: "entregue", owner: "tiago", pr: { ...open, ...pr }, ...extra }, [], manager).stub;
    expect(delivered({ ci: "pending", since: back(8) })).toEqual({ icon: "clock", text: "CI há 8 min", stamp: undefined, title: "PR #11 · aberto · CI rodando há 8 min" });
    expect(delivered({ ci: "pending" })?.text).toBe("CI rodando"); // um PR de antes, sem a hora
    expect(delivered({ ci: "failure" })).toMatchObject({ icon: "cross", text: "CI vermelho" });
    expect(delivered({})).toMatchObject({ icon: "check", text: "CI verde · falta mesclar" }); // o solto
    // No projeto, o que falta vem das travas, e o aceite só é "seu" para quem está no gerente.
    const gates = { reviewed: true, grave: 0, accepted: false, escalated: false, plan: false } as TicketView["gates"];
    expect(delivered({}, { gates })?.text).toBe("CI verde · falta o seu aceite");
    expect(delivered({}, { gates }, false)?.text).toBe("CI verde · falta o aceite");
    expect(cardFor({ state: "entregue", owner: "tiago" }).stub?.text).toBe("falta o seu aceite"); // sem PR
    // O CI caiu, e o pedido voltou a quem fez.
    expect(cardFor({ state: "fazendo", owner: "tiago", since: back(5), comment: "O CI caiu.", pr: { ...open, ci: "failure" } }).stub).toMatchObject({ icon: "cross", text: "CI vermelho", stamp: "devolvido" });
  });

  it("conta o que falta da devolução, sempre à vista, até 1.000", () => {
    expect(remainingOf(0, 1000)).toBe("faltam 1.000 de 1.000");
    expect(remainingOf(588, 1000)).toBe("faltam 412 de 1.000");
    expect(remainingOf(999, 1000)).toBe("falta 1 de 1.000");
    expect(remainingOf(1000, 1000)).toBe("faltam 0 de 1.000");
  });

  it("diz quando o pedido foi escrito pelo fato da linha do tempo; sem ele, nada", () => {
    const now = state({ tick: 100_000, day: 3 }); // 09:00 do dia 3, num tick de 2 s
    const created = (tick: number): EnvelopeV1 =>
      ({ type: "campsverso.office.ticket.created.v1", tick, data: { ticket_id: "pedido-017" } }) as unknown as EnvelopeV1;
    expect(writtenOf(now, [created(100_000 - 1800)], "pedido-017")).toBe("escrito em 16/11 · 08:00");
    expect(writtenOf(now, [created(100_000 - 23 * 1800)], "pedido-017")).toBe("escrito em 15/11 · 10:00");
    expect(writtenOf(now, [created(100_000 - 1800)], "pedido-018")).toBeUndefined();
    expect(writtenOf(now, [], "pedido-017")).toBeUndefined();
  });
});

describe("a prancheta (§3.6)", () => {
  it("mostra o contador só depois de 80% do limite", () => {
    expect(counterOf(800, 1000)).toBeUndefined();
    expect(counterOf(812, 1000)).toBe("812/1000");
  });

  it("lê o rascunho guardado, e o que vier torto vira o rascunho vazio", () => {
    expect(parseDraft(null)).toEqual(EMPTY_DRAFT);
    expect(EMPTY_DRAFT.size).toBe("M"); // o padrão é M
    expect(parseDraft("{")).toEqual(EMPTY_DRAFT);
    expect(parseDraft(JSON.stringify({ title: "A lousa", description: 3, size: "X" }))).toEqual({ ...EMPTY_DRAFT, title: "A lousa" });
    // O tamanho saiu da tela (ADR-0093, decisão 11): o rascunho de antes, com "G", volta com "M".
    const draft = { title: "A lousa", description: "Na copa", acceptance: "Entro e vejo", size: "G" };
    expect(parseDraft(JSON.stringify(draft))).toEqual({ ...EMPTY_DRAFT, ...draft, size: "M" }); // o rascunho de antes do M26
    const chosen = { ...draft, size: "M", harness: "claude_code", model: "claude-opus-5-5", profile: "", assignee: "kenji", everyone: false };
    expect(parseDraft(JSON.stringify(chosen))).toEqual(chosen);
    // O perfil das mãos (o M38, ADR-0110): o rascunho guarda o escolhido.
    expect(parseDraft(JSON.stringify({ ...chosen, profile: "planejar" })).profile).toBe("planejar");
    expect(parseDraft(JSON.stringify({ ...chosen, everyone: "sim" })).everyone).toBe(false);
  });

  it("diz quem programa e o modelo pelos nomes do locale, e o padrão no que não foi escolhido (ADR-0089)", () => {
    setLocale([{ choices: { hands: { api: "harness próprio", claude_code: "Claude Code" }, models: { "claude-opus-5-5": "Opus 5.5" } } }]);
    expect(choicesOf("hands")).toEqual([["api", "harness próprio"], ["claude_code", "Claude Code"]]);
    expect(handsLine(undefined, undefined)).toBeUndefined();
    expect(handsLine("claude_code", "claude-opus-5-5")).toBe("Claude Code · Opus 5.5");
    expect(handsLine(undefined, "claude-opus-5-5")).toBe("o padrão do dev · Opus 5.5");
    expect(handsLine("api", "claude-haiku-5-5")).toBe("harness próprio · claude-haiku-5-5"); // sem nome, o id
    // O perfil (o M38, ADR-0110): sem ele, nada; vale o da função.
    expect(profileLine(undefined)).toBeUndefined();
    expect(profileLine("planejar")).toBe("o perfil de planejar");
    setLocale([]);
    expect(choicesOf("hands")).toEqual([]);
  });

  it("põe o PR e o CI no cabeçalho da ficha, na cor do CI (6/dez)", () => {
    const url = "https://github.com/campilho/campsverso/pull/11";
    expect(paperPullRequest(undefined)).toBeUndefined();
    expect(paperPullRequest({ number: 11, url, state: "aberto", ci: "failure" })).toEqual({ text: "PR #11 · CI vermelho", tone: "ci-failure" });
    expect(paperPullRequest({ number: 13, url, state: "aberto", ci: "success" })).toEqual({ text: "PR #13 · CI verde", tone: "ci-success" });
    expect(paperPullRequest({ number: 13, url, state: "mesclado", ci: "success" })).toEqual({ text: "PR #13 · mesclado", tone: "mesclado" });
  });

  it("oferece os modelos da língua de quem programa (ADR-0093, decisão 18)", () => {
    const claude = { "claude-opus-5-5": "Opus 5.5", "claude-sonnet-5-5": "Sonnet 5.5" };
    setLocale([{ choices: { models: { ...claude, "gpt-6.2-astra": "GPT-6.2 Astra" }, "models.claude_code": claude, "models.codex": { "gpt-6.2-astra": "GPT-6.2 Astra" } } }]);
    expect(modelsFor("codex")).toEqual([["gpt-6.2-astra", "GPT-6.2 Astra"]]);
    expect(modelsFor("claude_code").map(([id]) => id)).toEqual(["claude-opus-5-5", "claude-sonnet-5-5"]);
    expect(modelsFor("sem_lista").map(([id]) => id)).toEqual(["claude-opus-5-5", "claude-sonnet-5-5", "gpt-6.2-astra"]); // sem a lista dele, todos
    setLocale([]);
  });
});

describe("a conversa (§3.5)", () => {
  const room = state({
    entities: {
      camps: { kind: "avatar", display_name: "Camps", position: { x: 4, y: 5 }, attributes: { papel: "dev" } },
      vigia: { kind: "avatar", display_name: "Vigia", position: { x: 2, y: 14 }, attributes: { papel: "vigia" } },
      gerente: { kind: "avatar", display_name: "Gerente", position: { x: 9, y: 14 }, attributes: { papel: "gerente" } },
      faxina: { kind: "avatar", display_name: "Fátima", attributes: { papel: "dev" } }, // fora da sala
      "robo-testador": { kind: "robot", display_name: "Testador", position: { x: 15, y: 4 }, attributes: {} },
    },
    controllers: { camps: { type: "llm" }, vigia: { type: "script" }, gerente: { type: "human" } } as unknown as ObserverState["controllers"],
  });
  const people = peopleOf(room, "gerente");

  it("tem quem está na sala, menos quem joga e menos os robôs, o dev primeiro", () => {
    expect(people.map((p) => [p.id, p.controller])).toEqual([
      ["camps", "LLM"],
      ["vigia", "script"],
    ]);
    expect(peopleLine(people)).toBe("o Camps e o vigia");
    expect(peopleLine(people.slice(0, 1))).toBe("o Camps");
    expect(peopleLine([])).toBe("ninguém na sala");
    expect(people[0] && personTag(people[0])).toBe("o dev · LLM");
  });

  it("a primeira menção de quem está na sala vira o `to`; o gerente e quem está fora, nunca", () => {
    expect(mentionTarget("@Vigia e @Camps, tudo certo?", people)).toBe("vigia");
    expect(mentionTarget("@gerente @camps olha isto", people)).toBe("camps"); // sem diferença de maiúsculas
    expect(mentionTarget("@Fátima vem amanhã?", people)).toBeUndefined();
    expect(mentionTarget("sem menção", people)).toBeUndefined();
  });

  it("sugere pelo começo do nome quando o texto termina em @, e completa a menção", () => {
    expect(mentionQuery("oi @Ca")).toBe("Ca");
    expect(mentionQuery("@")).toBe("");
    expect(mentionQuery("oi @Camps e")).toBeUndefined();
    expect(mentionQuery("email@dominio")).toBeUndefined();
    expect(suggestionsOf("", people).map((p) => p.id)).toEqual(["camps", "vigia"]);
    expect(suggestionsOf("vi", people).map((p) => p.id)).toEqual(["vigia"]);
    const camps = people[0];
    expect(camps && completeMention("oi @ca", camps)).toBe("oi @Camps ");
  });

  it("separa as menções do texto, para a fala as mostrar como pílulas", () => {
    expect(splitMentions("@Camps depois veja o @Vigia.")).toEqual([
      { text: "@Camps", mention: true },
      { text: " depois veja o ", mention: false },
      { text: "@Vigia", mention: true },
      { text: ".", mention: false },
    ]);
    expect(splitMentions("sem nada")).toEqual([{ text: "sem nada", mention: false }]);
  });

  it("monta as falas e as linhas do quadro, do PR e da bancada, na ordem, com a hora", () => {
    const at = (type: string, data: Record<string, unknown>, tick: number, id: string): EnvelopeV1 =>
      ({ id, type, data, tick, visibility: "public" }) as unknown as EnvelopeV1;
    const labels = [
      { event: "campsverso.office.ticket.taken.v1", text: "pegou o pedido {number}" },
      { event: "campsverso.office.ticket.pr_merged.v1", text: "PR #{pull_request} mesclado" },
    ] as unknown as Parameters<typeof linesOf>[3];
    const timeline = [
      at("campsverso.avatar.spoke.v1", { avatar_id: "gerente", text: "@Camps bom dia", action_id: "a1" }, 16200, "e1"),
      at("campsverso.world.entity.moved.v1", { entity_id: "camps" }, 16210, "e2"),
      at("campsverso.office.ticket.taken.v1", { ticket_id: "pedido-001", number: 1, by: "camps" }, 16230, "e3"),
      at("campsverso.workshop.robot_called.v1", { robot_id: "robo-testador", summary: "testes verdes", ok: true }, 16260, "e4"),
      at("campsverso.office.ticket.pr_merged.v1", { ticket_id: "pedido-001", number: 1, pull_request: 7 }, 16290, "e5"),
      at("campsverso.avatar.spoke.v1", { avatar_id: "camps", text: "Anotado.", action_id: "a2" }, 16320, "e6"),
    ];
    expect(linesOf(timeline, room, "gerente", labels)).toEqual([
      { kind: "speech", id: "e1", who: "gerente", name: "Gerente", text: "@Camps bom dia", mine: true, time: "09:00" },
      { kind: "system", id: "e3", text: "Camps pegou o pedido 1", time: "09:01" },
      { kind: "system", id: "e4", text: "o testador passou: testes verdes", time: "09:02" },
      { kind: "system", id: "e5", text: "PR #7 mesclado", time: "09:03" },
      { kind: "speech", id: "e6", who: "camps", name: "Camps", text: "Anotado.", mine: false, time: "09:04" },
    ]);
    expect(linesOf(timeline, room, "gerente", labels, 2).map((l) => l.id)).toEqual(["e5", "e6"]); // só as últimas
    // O telefone (o M29, o passo 5): o recado é a fala de quem leva o telefone, e a visita que
    // acaba sozinha não tem quem a fechou.
    const visits = [
      { event: "campsverso.office.visit.opened.v1", text: "abriu o escritório pelo telefone" },
      { event: "campsverso.office.visit.closed.v1", where: { reason: "fechado" }, text: "fechou o escritório pelo telefone" },
      { event: "campsverso.office.visit.closed.v1", text: "a visita pelo telefone acabou" },
    ] as unknown as Parameters<typeof linesOf>[3];
    const phone = [
      at("campsverso.office.visit.opened.v1", { by: "gerente", devs: ["camps"], opening: 1 }, 16200, "p1"),
      at("campsverso.office.phone.noted.v1", { by: "gerente", text: "Olho amanhã." }, 16230, "p2"),
      at("campsverso.office.visit.closed.v1", { by: "gerente", reason: "fechado" }, 16260, "p3"),
      at("campsverso.office.visit.closed.v1", { by: "gerente", reason: "janela" }, 16290, "p4"),
    ];
    expect(linesOf(phone, room, "gerente", visits)).toEqual([
      { kind: "system", id: "p1", text: "Gerente abriu o escritório pelo telefone", time: "09:00" },
      { kind: "speech", id: "p2", who: "gerente", name: "Gerente (telefone)", text: "Olho amanhã.", mine: true, time: "09:01" },
      { kind: "system", id: "p3", text: "Gerente fechou o escritório pelo telefone", time: "09:02" },
      { kind: "system", id: "p4", text: "A visita pelo telefone acabou", time: "09:03" },
    ]);
    // A luz (ADR-0088): quem acendeu, ou o temporizador do prédio.
    const light = [
      { event: "campsverso.office.light.switched.v1", where: { on: true }, text: "acendeu a luz da sala" },
      { event: "campsverso.office.light.switched.v1", where: { on: false }, text: "apagou a luz da sala" },
    ] as unknown as Parameters<typeof linesOf>[3];
    const switched = [
      at("campsverso.office.light.switched.v1", { switch_id: "interruptor", on: true, by: "gerente" }, 16200, "l1"),
      at("campsverso.office.light.switched.v1", { switch_id: "interruptor", on: false }, 16230, "l2"),
    ];
    expect(linesOf(switched, room, "gerente", light).map((l) => (l.kind === "system" ? l.text : ""))).toEqual([
      "Gerente acendeu a luz da sala",
      "O temporizador apagou a luz da sala",
    ]);
    // A convocação com o nome do dev (ADR-0093), e o dev que vai para casa por conta dele.
    const staff = [
      { event: "campsverso.office.staff.summoned.v1", text: "convocou o dev" },
      { event: "campsverso.office.staff.dismissed.v1", where: { reason: "dispensado" }, text: "dispensou o dev" },
      { event: "campsverso.office.staff.dismissed.v1", where: { reason: "saida" }, text: "a convocação do dev acabou: o gerente saiu" },
    ] as unknown as Parameters<typeof linesOf>[3];
    const calls = [
      at("campsverso.office.staff.summoned.v1", { avatar_id: "kenji", by: "gerente", origin: "botao" }, 16200, "s1"),
      at("campsverso.office.staff.dismissed.v1", { avatar_id: "kenji", reason: "dispensado", by: "kenji" }, 16210, "s2"),
      at("campsverso.office.staff.dismissed.v1", { avatar_id: "kenji", reason: "dispensado", by: "gerente" }, 16220, "s3"),
      at("campsverso.office.staff.dismissed.v1", { avatar_id: "kenji", reason: "saida" }, 16230, "s4"),
    ];
    expect(linesOf(calls, room, "gerente", staff).map((l) => (l.kind === "system" ? l.text : ""))).toEqual([
      "Gerente convocou o Kenji",
      "Kenji foi para casa",
      "Gerente dispensou o Kenji",
      "a convocação do Kenji acabou: o gerente saiu",
    ]);
    // A Lívia (ADR-0096): o artigo vem da língua, e o particípio concorda com ela.
    setLocale([{ articles: { livia: "a" } }]);
    const ended = [
      ...staff,
      { event: "campsverso.office.staff.dismissed.v1", where: { reason: "expediente" }, text: "o expediente começou: o dev convocado segue no escritório" },
    ] as unknown as Parameters<typeof linesOf>[3];
    const hers = [
      at("campsverso.office.staff.summoned.v1", { avatar_id: "livia", by: "gerente", origin: "botao" }, 16200, "v1"),
      at("campsverso.office.staff.dismissed.v1", { avatar_id: "livia", reason: "saida" }, 16230, "v2"),
      at("campsverso.office.staff.dismissed.v1", { avatar_id: "livia", reason: "expediente" }, 16240, "v3"),
    ];
    const lounge = { ...room, entities: { ...room.entities, livia: { kind: "avatar", display_name: "Lívia", attributes: { papel: "dev" } } } } as ObserverState;
    expect(linesOf(hers, lounge, "gerente", ended).map((l) => (l.kind === "system" ? l.text : ""))).toEqual([
      "Gerente convocou a Lívia",
      "a convocação da Lívia acabou: o gerente saiu",
      "o expediente começou: a Lívia convocada segue no escritório",
    ]);
    setLocale([]);
    // A devolução maior (ADR-0092): o v2 conta como o v1 dos dias antigos, com o comentário inteiro.
    const comment = "Falta o caso vazio. ".repeat(50).trim();
    const back = [
      { event: "campsverso.office.ticket.returned.v2", text: "devolveu o pedido {number}: {comment}" },
      { event: "campsverso.office.ticket.returned.v1", text: "devolveu o pedido {number}: {comment}" },
    ] as unknown as Parameters<typeof linesOf>[3];
    const returned = [
      at("campsverso.office.ticket.returned.v1", { ticket_id: "pedido-001", number: 1, by: "gerente", comment: "curto" }, 16200, "r1"),
      at("campsverso.office.ticket.returned.v2", { ticket_id: "pedido-002", number: 2, by: "gerente", comment }, 16230, "r2"),
    ];
    expect(linesOf(returned, room, "gerente", back).map((l) => (l.kind === "system" ? l.text : ""))).toEqual([
      "Gerente devolveu o pedido 1: curto",
      `Gerente devolveu o pedido 2: ${comment}`,
    ]);
  });

  it("conta a mão levantada: quem pergunta, quem responde e a mão que vence com o nome do dev (o M29)", () => {
    const at = (type: string, data: Record<string, unknown>, tick: number, id: string): EnvelopeV1 =>
      ({ id, type, data, tick, visibility: "world" }) as unknown as EnvelopeV1;
    const labels = [
      { event: "campsverso.office.hand.raised.v1", text: "levantou a mão no pedido {ticket_number}: {question}" },
      { event: "campsverso.office.hand.answered.v1", text: "respondeu a mão do pedido {ticket_number}: {answer}" },
      { event: "campsverso.office.hand.expired.v1", where: { outcome: "fallback" }, text: "a mão do pedido {ticket_number} venceu: o dev segue pelo que escreveu" },
      { event: "campsverso.office.hand.expired.v1", where: { outcome: "dropped" }, text: "a mão do pedido {ticket_number} venceu: o dev larga o pedido" },
    ] as unknown as Parameters<typeof linesOf>[3];
    const hand = { hand_id: "mao-001", number: 1, avatar_id: "camps", ticket_id: "pedido-001", ticket_number: 1 };
    const timeline = [
      at("campsverso.office.hand.raised.v1", { ...hand, question: "Um por dia ou um só?", options: ["um por dia", "um só"] }, 16200, "h1"),
      at("campsverso.office.hand.answered.v1", { ...hand, by: "gerente", channel: "screen", answer: "um só", option: 2 }, 16230, "h2"),
      at("campsverso.office.hand.expired.v1", { ...hand, hand_id: "mao-002", number: 2, outcome: "fallback" }, 16260, "h3"),
      at("campsverso.office.hand.expired.v1", { ...hand, hand_id: "mao-003", number: 3, outcome: "dropped" }, 16290, "h4"),
    ];
    // A pergunta e a resposta são falas (o passo 7b): a do dev com a marca da mão, e a do gerente,
    // pelo telefone, como o recado, dizendo a quem vai e o pedido (6/dez). A mão vencida segue do
    // sistema.
    const phoned = at("campsverso.office.hand.answered.v1", { ...hand, by: "gerente", channel: "phone", answer: "Amanhã" }, 16240, "h5");
    // A mente do gerente (o passo 8) responde pela tela com o `controller` dela: a fala é marcada
    // como dela, e não como do humano que está no gerente.
    const mind = { type: "llm", id: "llm/gerente" };
    const byMind = at("campsverso.office.hand.answered.v1", { ...hand, by: "gerente", channel: "screen", answer: "um só: o pedido 1 diz", option: 2, controller: mind }, 16245, "h6");
    expect(linesOf([...timeline.slice(0, 2), phoned, byMind, ...timeline.slice(2)], room, "gerente", labels)).toEqual([
      { kind: "speech", id: "h1", who: "camps", name: "Camps", text: "Um por dia ou um só?", mine: false, time: "09:00", hand: 1 },
      { kind: "speech", id: "h2", who: "gerente", name: "Gerente", text: "um só", mine: true, time: "09:01", hand: 1, to: "Camps" },
      { kind: "speech", id: "h5", who: "gerente", name: "Gerente (telefone)", text: "Amanhã", mine: true, time: "09:01", hand: 1, to: "Camps" },
      { kind: "speech", id: "h6", who: "gerente", name: "Gerente (mente)", text: "um só: o pedido 1 diz", mine: false, time: "09:01", hand: 1, to: "Camps" },
      { kind: "system", id: "h3", text: "A mão do pedido 1 venceu: o Camps segue pelo que escreveu", time: "09:02" },
      { kind: "system", id: "h4", text: "A mão do pedido 1 venceu: o Camps larga o pedido", time: "09:03" },
    ]);
  });

  it("guarda a conversa à parte da linha do tempo: a pergunta não some com os passos e os andares (o passo 7b)", () => {
    const at = (type: string, data: Record<string, unknown>, id: string): EnvelopeV1 =>
      ({ id, type, data, tick: 16200, visibility: "world" }) as unknown as EnvelopeV1;
    const hand = { hand_id: "mao-001", number: 1, avatar_id: "camps", ticket_id: "pedido-001", ticket_number: 1 };
    const raised = at("campsverso.office.hand.raised.v1", { ...hand, question: "Hoje ou amanhã?" }, "q1");
    const moves = Array.from({ length: 50 }, (_, i) => at("campsverso.world.entity.moved.v1", { entity_id: "camps" }, `m${String(i)}`));
    const step = (id: string, tool: string, ticket: string): EnvelopeV1 =>
      at("campsverso.workshop.step.v2", { avatar_id: "camps", ticket_id: ticket, tool, summary: `${tool}: x`, ok: true }, id);
    const log = new TalkLog(3);
    log.reset([raised, ...moves]);
    log.add([step("s1", "Edit", "pedido-001"), step("s2", "Edit", "pedido-001"), step("s3", "rodar_testes", "pedido-001")]);
    // Só os fatos que viram linha: a pergunta, o começo da sessão e os testes; não o Edit do meio.
    expect(log.events.map((e) => e.id)).toEqual(["q1", "s1", "s3"]);
    expect([...log.starts]).toEqual(["s1"]);
    log.add([step("s4", "Edit", "pedido-002"), step("s4", "Edit", "pedido-002")]); // o outro pedido; e o repetido, uma vez
    expect(log.events.map((e) => e.id)).toEqual(["s1", "s3", "s4"]); // no limite, sai a mais velha
    expect([...log.starts]).toEqual(["s1", "s4"]);
    log.reset([raised]); // a chegada recomeça
    expect(log.events.map((e) => e.id)).toEqual(["q1"]);
    expect(log.starts.size).toBe(0);
  });

  it("conta os marcos da sessão do dev: o começo, os testes e o fim, e não cada passo (ADR-0089)", () => {
    setLocale([{ choices: { hands: { claude_code: "Claude Code" }, models: { "claude-opus-5-5": "Opus 5.5" } } }]);
    const at = (type: string, data: Record<string, unknown>, tick: number, id: string): EnvelopeV1 =>
      ({ id, type, data, tick, visibility: "observer" }) as unknown as EnvelopeV1;
    const who = { avatar_id: "camps", ticket_id: "pedido-002", harness: "claude_code", model: "claude-opus-5-5" };
    const timeline = [
      at("campsverso.workshop.robot_called.v1", { ...who, robot_id: "robo-testador", ok: true, summary: "chamando o robô tools.robos.testador: saída 0" }, 16200, "w1"),
      at("campsverso.workshop.step.v2", { ...who, tool: "Read", summary: "Read: a.py", ok: true }, 16210, "w2"),
      at("campsverso.workshop.step.v2", { ...who, tool: "Edit", summary: "Edit: a.py", ok: true }, 16220, "w3"),
      at("campsverso.workshop.step.v2", { ...who, tool: "Bash", summary: "Bash: python -m pytest -q tests", ok: false }, 16230, "w4"),
      at("campsverso.workshop.step.v2", { ...who, tool: "mcp__campsverso__perguntar_ao_fos", summary: "FOS 9000: achou", ok: true }, 16240, "w7"),
      at("campsverso.workshop.session_finished.v1", { ...who, done: true, reason: "pronto", turns: 19, steps: 18, cost_usd: 0.5032, duration_ms: 324000 }, 16290, "w5"),
      at("campsverso.workshop.step.v2", { ...who, tool: "Read", summary: "Read: a.py", ok: true }, 16300, "w6"),
    ];
    expect(linesOf(timeline, room, "gerente", []).map((l) => (l.kind === "system" ? l.text : ""))).toEqual([
      "o testador passou", // a linha da tela do robô não diz nada a quem lê
      "Camps começou a programar o pedido 2: Claude Code (Opus 5.5)",
      "Camps rodou os testes: falharam",
      "Camps perguntou ao FOS 9000",
      "Camps terminou a sessão do pedido 2: pronto, 19 voltas, US$ 0,50, 5,4 min",
      "Camps começou a programar o pedido 2: Claude Code (Opus 5.5)", // a devolução abre outra
    ]);
    setLocale([]);
  });
});

describe("a tela do dev (ADR-0089)", () => {
  const session = {
    ticket_id: "pedido-002",
    harness: "claude_code",
    model: "claude-opus-5-5",
    started_tick: 16200,
    count: 23,
    cost_usd: 0.614,
    steps: [
      { tick: 16200, tool: "robô", summary: "briefing passou", ok: true },
      { tick: 16260, tool: "Write", summary: "Write: libs/adapters/src/campsverso_adapters/hands_codex.py", ok: true, path: "libs/adapters/src/campsverso_adapters/hands_codex.py" },
      { tick: 16300, tool: "Bash", summary: "Bash: pytest libs/adapters/tests", ok: false, note: "Vou rodar os testes do conector." },
    ],
  };
  const working = state({
    entities: {
      camps: { kind: "avatar", display_name: "Camps", position: { x: 4, y: 5 }, attributes: { papel: "dev" } },
      "pedido-002": { kind: "ticket", display_name: "Conector do Codex", attributes: { numero: 2, titulo: "Conector do Codex", estado: "fazendo" } },
    },
    actions: { camps: { action: "work", intent: "o pedido 2" } } as unknown as ObserverState["actions"],
    workshop: { sessions: { camps: session } },
  });

  it("mostra o pedido, as mãos, o andamento e os passos, e no fim o motivo e o custo", () => {
    setLocale([{ choices: { hands: { claude_code: "Claude Code" }, models: { "claude-opus-5-5": "Opus 5.5" } } }]);
    const view = screenView(working, "camps", 16200 + 18 * 60 / 2);
    expect(view).toMatchObject({
      heading: "Tela do Camps",
      title: "Pedido 2 · Conector do Codex",
      hands: "Claude Code · Opus 5.5",
      status: "começou 09:00 · 18 min · 23 passos · US$ 0,61",
      end: undefined,
    });
    expect(view?.lines).toEqual([
      { time: "09:00", text: "robô: briefing passou", ok: true },
      { time: "09:02", text: "Write hands_codex.py", ok: true },
      { time: "09:03", text: "Bash: pytest libs/adapters/tests", ok: false },
    ]);
    const done = state({ ...working, workshop: { sessions: { camps: { ...session, finished: { tick: 16400, done: true, reason: "pronto", turns: 19, steps: 18, cost_usd: 0.5032, duration_ms: 324000 } } } } });
    expect(screenView(done, "camps", 99999)?.end).toBe("terminou: pronto · 19 voltas · US$ 0,50 · 5,4 min");
    expect(screenView(working, "vigia", 16300)).toBeUndefined();
    // A sessão fixa da rotina não publica o fim: a ficha entregue a encerra, e o tempo para.
    const entregue = state({
      ...working,
      entities: { ...working.entities, "pedido-002": { kind: "ticket", display_name: "x", attributes: { numero: 2, titulo: "x", estado: "entregue" } } },
    });
    expect(screenView(entregue, "camps", 99999)).toMatchObject({ end: "fim: o pedido está entregue" });
    expect(screenView(entregue, "camps", 99999)?.status).toContain("começou 09:00 · 3,3 min");
    expect(overHead(entregue, "camps", 16300)?.label ?? "").not.toContain("passo");
    setLocale([]);
  });

  it("cada passo vira um comando com o selo: com o caminho, sem ele e o do robô (briefing-tela-3.md, §3.3)", () => {
    expect(stepCommand({ tool: "Edit", summary: "+24 -6", ok: true, path: "libs/adapters/hands_codex.py" })).toEqual({
      command: "Edit libs/adapters/hands_codex.py",
      badge: "ok",
      result: "+24 -6",
    });
    // Sem o caminho, o resumo é o comando, sem repetir a ferramenta; o resultado é só o selo.
    expect(stepCommand({ tool: "Bash", summary: "Bash: uv run pytest tests/test_hands_codex.py", ok: false })).toEqual({
      command: "Bash uv run pytest tests/test_hands_codex.py",
      badge: "falhou",
      result: "",
    });
    expect(stepCommand({ tool: "robô", summary: "testador passou", ok: true })).toEqual({ command: "robô testador", badge: "robo", result: "passou" });
    expect([badgeText("ok"), badgeText("falhou"), badgeText("robo")]).toEqual(["  OK  ", "FALHOU", " ROBÔ "]);
    expect(BADGE_SAID).toEqual({ ok: "ok", falhou: "falhou", robo: "robô" }); // por extenso, para o leitor de tela
  });

  it("corta o comando com reticências no que cabe na linha, em letras", () => {
    expect(fitCommand("Edit libs/adapters/hands_codex.py", 40)).toBe("Edit libs/adapters/hands_codex.py");
    expect(fitCommand("Edit libs/adapters/hands_codex.py", 20)).toBe("Edit libs/adapters/…");
    expect(fitCommand("Edit libs/adapters/hands_codex.py", 20)).toHaveLength(20);
    expect(fitCommand("Edit libs", 1)).toBe("Edi…"); // nunca menos de 4
  });

  it("monta o terminal: a entrada, os passos numerados, o fim e a barra; sem sessão, o vazio", () => {
    setLocale([{ choices: { hands: { claude_code: "Claude Code" }, models: { "claude-opus-5-5": "Opus 5.5" } } }]);
    const live = terminalOf(working, "camps", 16200 + 18 * 60 / 2);
    expect(live.state).toBe("live");
    expect(live.heading).toBe("Tela do Camps");
    expect(live.boot.map((line) => line.text)).toEqual([
      "Campsverso OS 0.4 (oficina-1) tty1",
      "login: camps",
      "Bem-vindo, Camps. Mãos: Claude Code · modelo: Opus 5.5",
      "Pedido #2 · Conector do Codex · sessão desde 09:00",
    ]);
    expect(live.boot.map((line) => line.dim)).toEqual([true, true, false, false]);
    expect(live.prompt).toBe("camps@oficina:~/pedido-2$");
    // A sessão teve 23 passos e guarda os 3 últimos: os números são 21, 22 e 23.
    expect(live.entries.map((entry) => [entry.key, entry.command, entry.badge])).toEqual([
      [21, "robô briefing", "robo"],
      [22, "Write libs/adapters/src/campsverso_adapters/hands_codex.py", "ok"],
      [23, "Bash pytest libs/adapters/tests", "falhou"],
    ]);
    // O texto do modelo antes do passo (ADR-0093, decisão 12): o comentário acima do comando.
    expect(live.entries.map((entry) => entry.note)).toEqual(["", "", "Vou rodar os testes do conector."]);
    expect(live.end).toEqual([]);
    expect(live.bar).toEqual({ who: "[camps]", ticket: "#2 Conector do Codex", right: ["Claude Code · Opus 5.5", "18 min", "23 passos", "US$ 0,61"], state: "AO VIVO" });
    // No fim: o resumo e o pedido entregue, com o PR.
    const pr = { pr: 4, pr_url: "https://github.com/campilho/campsverso/pull/4", pr_estado: "aberto", pr_ci: "success" };
    const done = terminalOf(
      state({
        ...working,
        entities: { ...working.entities, "pedido-002": { kind: "ticket", display_name: "x", attributes: { numero: 2, titulo: "Conector do Codex", estado: "entregue", ...pr } } },
        workshop: { sessions: { camps: { ...session, finished: { tick: 16400, done: true, reason: "pronto", turns: 19, steps: 18, cost_usd: 0.5032, duration_ms: 900000 } } } },
      }),
      "camps",
      99999,
    );
    expect(done.state).toBe("done");
    expect(done.end).toEqual(["pronto · 19 voltas · 23 passos · US$ 0,50 · 15 min", "o pedido #2 foi entregue: PR #4 · aberto · CI verde"]);
    expect(done.bar.state).toBe("TERMINOU · pronto");
    // Sem sessão: a tela de entrada diz que a tela acende quando o dev sentar.
    const empty = terminalOf(state({ entities: working.entities }), "camps", 16300);
    expect(empty.state).toBe("empty");
    expect(empty.boot.map((line) => line.text)).toEqual([
      "Campsverso OS 0.4 (oficina-1) tty1",
      "login: camps",
      "Nenhuma sessão na oficina ainda.",
      "A tela acende quando o Camps sentar para trabalhar num pedido.",
    ]);
    expect(empty.prompt).toBe("camps@oficina:~$");
    expect(empty.bar.state).toBe("SEM SESSÃO");
    // No computador do dev (ADR-0096): uma linha diz em qual computador a sessão roda.
    const computers = { camps: { computer: "campsverso-office-campsverso-04-camps", state: "trabalhando" as const, tick: 16200, running: "claude_code" } };
    const inside = terminalOf(state({ ...working, workshop: { ...working.workshop, computers } }), "camps", 16300);
    expect(inside.boot.at(-1)).toEqual({ text: "Computador: campsverso-office-campsverso-04-camps · trabalhando · claude_code", dim: true });
    setLocale([]);
  });

  it("o chip do dev com sessão acende a borda, e sobre ele vai o último passo, não a barra", () => {
    const camps = chipsOf(working, "gerente", 16300).find((c) => c.id === "camps");
    expect(camps?.screen).toBe(true);
    expect(camps?.dev).toBe(true); // o monitorzinho que abre a tela, com ou sem sessão
    expect(chipsOf(state({ entities: working.entities }), "gerente", 16300).find((c) => c.id === "camps")?.screen).toBeUndefined();
    expect(overHead(working, "camps", 16300)).toEqual({ label: "passo 23 · Bash: pytest libs/adapters/tests" });
    const ended = state({ ...working, workshop: { sessions: { camps: { ...session, finished: { tick: 16400, done: true, reason: "pronto", turns: 1, steps: 1, duration_ms: 1 } } } } });
    expect(overHead(ended, "camps", 16410)?.label).not.toContain("passo");
  });
});

describe("as mensagens do sistema (§3.9)", () => {
  const commit = "5485c2e1234567890abcdef1234567890abcdef0";
  const notice = (kind: "troca" | "espera" | "volta", text: string): Notice => ({
    message: { type: "campsverso.realtime.notice.v1", kind, text, commit, pull_requests: [11] },
    at: 1000,
  });
  const base = { running: "89f4167aaaa", notice: undefined, fresh: undefined, last: "10:59", attempt: 0, nextRetryAt: undefined, now: 5000 };

  it("a troca e a queda travam a tela num modal; a espera, a volta e a versão nova só avisam", () => {
    const swap = notice("troca", "O escritório vai trocar.");
    const banner = bannerOf({ status: "closed", everOpen: true, notice: swap, fresh: undefined, now: 2000 });
    expect(systemOf({ ...base, banner, notice: swap })).toEqual({ form: "modal", kind: "troca", from: "89f4167", to: "5485c2e", pullRequests: [11] });
    const fall = bannerOf({ status: "closed", everOpen: true, notice: undefined, fresh: undefined, now: 2000 });
    expect(systemOf({ ...base, banner: fall, attempt: 3, nextRetryAt: 12_100 })).toEqual({ form: "modal", kind: "queda", last: "10:59", attempt: 3, nextIn: 8 });
    const wait = notice("espera", "Há uma versão nova.");
    const waiting = systemOf({ ...base, banner: bannerOf({ status: "open", everOpen: true, notice: wait, fresh: undefined, now: 2000 }), notice: wait });
    expect(waiting).toMatchObject({ form: "aviso", tone: "amarelo", title: "Versão nova na fila", text: "Há uma versão nova." });
    const back = notice("volta", "A versão nova falhou, e o escritório voltou.");
    expect(systemOf({ ...base, banner: bannerOf({ status: "open", everOpen: true, notice: back, fresh: undefined, now: 2000 }), notice: back })).toMatchObject({
      form: "aviso",
      tone: "vermelho",
      title: "O escritório voltou",
    });
    const fresh = { commit, pullRequests: [11, 12], at: 1500 };
    expect(systemOf({ ...base, banner: bannerOf({ status: "open", everOpen: true, notice: undefined, fresh, now: 2000 }), fresh })).toMatchObject({
      form: "aviso",
      tone: "verde",
      title: "Versão nova no ar",
      text: "5485c2e, com os PRs #11 e #12.",
      reload: true,
    });
    // Passado o aviso, a página aberta ainda é a de antes: o convite fica até recarregar.
    expect(systemOf({ ...base, banner: undefined, fresh })).toMatchObject({ kind: "velha", title: "Atualize a tela", reload: true });
    expect(systemOf({ ...base, banner: undefined })).toBeUndefined();
  });

  it("o aviso novo tem outra chave, para o × fechar só o de agora", () => {
    const wait = notice("espera", "Há uma versão nova.");
    const banner = bannerOf({ status: "open", everOpen: true, notice: wait, fresh: undefined, now: 2000 });
    const first = systemOf({ ...base, banner, notice: wait });
    const second = systemOf({ ...base, banner, notice: { ...wait, at: 9000 } });
    expect(first?.form === "aviso" && second?.form === "aviso" && first.key !== second.key).toBe(true);
  });

  it("o alerta só avisa, em amarelo, e um alerta novo reabre o aviso fechado", () => {
    const docker = { key: "falta:docker", text: "O computador do dev está fora." };
    const banner = bannerOf({ status: "open", everOpen: true, notice: undefined, fresh: undefined, alerts: [docker], now: 2000 });
    const one = systemOf({ ...base, banner, alertKeys: [docker.key] });
    expect(one).toMatchObject({ form: "aviso", kind: "alerta", tone: "amarelo", title: "O escritório pede atenção", text: docker.text });
    const two = systemOf({ ...base, banner, alertKeys: [docker.key, "servico:phone"] });
    expect(one?.form === "aviso" && two?.form === "aviso" && one.key !== two.key).toBe(true);
    expect(versionLine({ commit }, banner).state).toBe("rodando, com alerta");
    expect(lightOf("open", true, banner).color).toBe("verde"); // o escritório está no ar; só falta uma parte
  });

  it("diz os PRs por extenso", () => {
    expect(prsText([])).toBe("");
    expect(prsText([7])).toBe("com o PR #7");
    expect(prsText([7, 8, 9])).toBe("com os PRs #7, #8 e #9");
  });
});

describe("a gaveta do operador (§3.8)", () => {
  it("diz a versão que roda e o estado da troca, e sem supervisor, nenhuma versão", () => {
    const build = { commit: "89f4167899ef434436544f05a028f39a51dabc3e" };
    expect(versionLine(build, undefined)).toEqual({ commit: "89f4167", state: "rodando" });
    expect(versionLine(build, { text: "", tone: "info", kind: "espera" }).state).toBe("uma versão nova na fila");
    expect(versionLine(build, { text: "", tone: "info", kind: "troca" }).state).toBe("trocando de versão");
    expect(versionLine(build, { text: "", tone: "warn", kind: "volta" }).state).toBe("voltou de uma troca");
    expect(versionLine(undefined, undefined)).toEqual({ commit: "esta pasta", state: "sem supervisor" });
  });
});
