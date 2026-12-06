/** A faixa do escritório vivo (a parte 5 do M25): a troca, a queda, a versão nova, a espera e a
 * volta, e a loja que guarda o aviso e a versão nova do welcome. */
import type { RealtimeAlert, RealtimeNoticeV1, RealtimeWelcomeV1 } from "@campsverso/contracts";
import { describe, expect, it } from "vitest";

import { BACK_MS, FRESH_MS, SWAP_MS, bannerOf, type BannerInput } from "./banner.ts";
import { Store } from "./store.ts";

const NEW = "8".repeat(40);
const OLD = "4".repeat(40);
const swap: RealtimeNoticeV1 = {
  type: "campsverso.realtime.notice.v1",
  kind: "troca",
  text: "O escritório vai trocar para a versão 8888888 (PR #2) agora e volta em instantes.",
  commit: NEW,
  pull_requests: [2],
};

function input(overrides: Partial<BannerInput>): BannerInput {
  return { status: "open", everOpen: true, notice: undefined, fresh: undefined, now: 1_000_000, ...overrides };
}

function welcome(commit: string, notice?: RealtimeNoticeV1): RealtimeWelcomeV1 {
  return {
    type: "campsverso.realtime.welcome.v1",
    worldid: "office-campsverso-01",
    view: "player",
    avatar_id: "gerente",
    build: { commit, date: "2026-11-21T10:00:00-03:00" },
    ...(notice === undefined ? {} : { notice }),
    commands: [],
    events: [],
    state: {} as RealtimeWelcomeV1["state"],
  };
}

describe("a faixa", () => {
  it("não aparece na primeira carga nem sem aviso", () => {
    expect(bannerOf(input({ status: "connecting", everOpen: false }))).toBeUndefined();
    expect(bannerOf(input({}))).toBeUndefined();
  });

  it("diz a troca antes, durante a queda e some quando o aviso fica velho", () => {
    const notice = { message: swap, at: 1_000_000 };
    expect(bannerOf(input({ notice }))?.text).toBe(swap.text);
    expect(bannerOf(input({ notice, status: "closed" }))).toEqual({
      text: "Trocando de versão… o escritório volta em instantes.",
      tone: "info",
      kind: "troca",
    });
    const late = 1_000_000 + SWAP_MS + 1;
    expect(bannerOf(input({ notice, status: "closed", now: late }))?.text).toBe("Conexão perdida; tentando de novo…");
  });

  it("diz a versão nova por alguns segundos e a volta como alerta", () => {
    const fresh = { commit: NEW, pullRequests: [2], at: 1_000_000 };
    expect(bannerOf(input({ fresh }))?.text).toBe("Versão nova no ar: 8888888 (PR #2).");
    expect(bannerOf(input({ fresh, now: 1_000_000 + FRESH_MS }))).toBeUndefined();
    const back = { message: { ...swap, kind: "volta" as const, text: "A versão falhou." }, at: 1_000_000 };
    expect(bannerOf(input({ notice: back }))).toEqual({ text: "A versão falhou.", tone: "warn", kind: "volta" });
    expect(bannerOf(input({ notice: back, now: 1_000_000 + BACK_MS }))).toBeUndefined();
  });

  it("o alerta fica até sair; a troca, a queda e a versão nova passam na frente dele, e a espera, atrás", () => {
    const docker: RealtimeAlert = { key: "falta:docker", text: "O motor do Docker não responde: o computador do dev está fora." };
    const phone: RealtimeAlert = { key: "servico:phone", text: "A central do telefone caiu 3 vezes em 10 minutos e ficou fora." };
    expect(bannerOf(input({ alerts: [docker] }))).toEqual({ text: docker.text, tone: "warn", kind: "alerta" });
    expect(bannerOf(input({ alerts: [docker], now: 1_000_000 + 24 * 3_600_000 }))?.kind).toBe("alerta");
    expect(bannerOf(input({ alerts: [docker, phone] }))?.text).toBe(`${docker.text} (e mais 1 alerta)`);
    expect(bannerOf(input({ alerts: [] }))).toBeUndefined();
    const notice = { message: swap, at: 1_000_000 };
    expect(bannerOf(input({ alerts: [docker], notice }))?.kind).toBe("troca");
    expect(bannerOf(input({ alerts: [docker], status: "closed" }))?.kind).toBe("queda");
    expect(bannerOf(input({ alerts: [docker], fresh: { commit: NEW, pullRequests: [], at: 1_000_000 } }))?.kind).toBe("fresh");
    const wait = { message: { ...swap, kind: "espera" as const, text: "Há uma versão nova." }, at: 1_000_000 };
    expect(bannerOf(input({ alerts: [docker], notice: wait }))?.kind).toBe("alerta");
    expect(bannerOf(input({ notice: wait }))?.kind).toBe("espera");
  });
});

describe("a loja do aviso", () => {
  it("guarda o aviso, e o welcome da versão nova o troca pela versão nova com os PRs", () => {
    let now = 1_000;
    const store = new Store(() => now);
    store.applyWelcome(welcome(OLD));
    expect(store.fresh).toBeUndefined();
    store.applyNotice(swap);
    expect(store.notice?.message.kind).toBe("troca");
    now = 9_000;
    store.applyWelcome(welcome(NEW));
    expect(store.fresh).toEqual({ commit: NEW, pullRequests: [2], at: 9_000 });
    expect(store.notice).toBeUndefined();
  });

  it("a tela que reconecta no meio da troca recebe o aviso no welcome", () => {
    const store = new Store(() => 5);
    store.applyWelcome(welcome(OLD, swap));
    expect(store.notice).toEqual({ message: swap, at: 5 });
    store.setStatus("open");
    expect(store.everOpen).toBe(true);
  });

  it("guarda a lista inteira dos alertas, e o welcome a traz ou a apaga", () => {
    const store = new Store(() => 5);
    const docker: RealtimeAlert = { key: "falta:docker", text: "O computador do dev está fora." };
    store.applyAlerts({ type: "campsverso.realtime.alerts.v1", alerts: [docker] });
    expect(store.alerts).toEqual([docker]);
    store.applyAlerts({ type: "campsverso.realtime.alerts.v1", alerts: [] });
    expect(store.alerts).toEqual([]);
    store.applyWelcome({ ...welcome(OLD), alerts: [docker] });
    expect(store.alerts).toEqual([docker]);
    store.applyWelcome(welcome(OLD));
    expect(store.alerts).toEqual([]);
  });
});
