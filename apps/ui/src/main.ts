/** A UI do Campsverso (M4 a M6; ADR-0050, ADR-0051, ADR-0053): o mundo pelo gateway.
 *
 * `?view=player` (padrão) mostra o mapa e o HUD; `?view=operator` acrescenta o painel do operador.
 * Nas duas visões dá para assumir o avatar do jogador e jogar: o clique esquerdo anda, o direito abre o menu, o
 * shift enfileira, e o teclado anda e abre o menu (ADR-0068).
 * O mapa é desenhado pelo Phaser com a arte dos cartuchos; `?render=debug` volta ao canvas de
 * depuração, com ids e rótulos.
 */
import "@fontsource/pixelify-sans/500.css";
import "@fontsource/pixelify-sans/700.css";
import "@fontsource/inter/400.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/jetbrains-mono/400.css";
import "@fontsource/vt323/400.css";
import "@fontsource/jetbrains-mono/600.css";
import "@fontsource/patrick-hand/400.css";
import "./style.css";
import "./retro/retro.css";
import "./retro/board.css";
import "./retro/counter.css";
import "./retro/talk.css";
import "./retro/fos.css";
import "./retro/people.css";
import "./retro/phone.css";

import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import { ItemIcons } from "./art/icons.ts";
import { loadArt, type LoadedArt } from "./art/load.ts";
import { seatFacing } from "./art/manifest.ts";
import { Connection, type View } from "./connection.ts";
import { button, el } from "./dom.ts";
import { fogKey } from "./fog.ts";
import { castName, loadLocale, ofName } from "./locale.ts";
import { pathFrom, stepsAt } from "./motion.ts";
import { bannerOf } from "./banner.ts";
import { CreditsDialog, RetroCredits } from "./panels/credits.ts";
import { CommandsHelp } from "./panels/help.ts";
import { renderHud } from "./panels/hud.ts";
import { ActionMenu, selfHint, type MenuExtras } from "./panels/menu.ts";
import { OfficePanel, summonsOf, ticketsOf, type NewTicket, type System } from "./panels/office.ts";
import { openHands } from "./hand.ts";
import { notesOf, ReadNotes } from "./notes.ts";
import { OperatorPanel } from "./panels/operator.ts";
import { Portrait } from "./panels/portrait.ts";
import { contentsOf, holdTarget, inControl, menuFor, proposal, refusalText, seatOf, thingAt, tileMenu, walkTo, type MenuEntry, type Seat, type Tile } from "./play.ts";
import { IdleWatch } from "./idle.ts";
import { listenLongPress, type Press } from "./longpress.ts";
import { busyText, progressOf } from "./progress.ts";
import { Leaving } from "./leaving.ts";
import { ActionQueue, interruptible, keptText, pendingTargets, replacedText, type Step } from "./queue.ts";
import { MapCanvas } from "./render/canvas.ts";
import { PhaserRenderer } from "./render/phaser.ts";
import type { WorldRenderer } from "./render/renderer.ts";
import { DisplayClock, clockText, dayOf, dayText, isLive, realTime, tickSeconds } from "./simclock.ts";
import { describe, shortType } from "./timeline.ts";
import { panelOf, worldScreen } from "./screen.ts";
import { Store } from "./store.ts";
import { AboutDialog } from "./retro/about.ts";
import { RetroBoard } from "./retro/board.ts";
import { Clipboard, type ClipboardContext } from "./retro/clipboard.ts";
import { DevScreen } from "./retro/devscreen.ts";
import { FichaDialog } from "./retro/fichadialog.ts";
import { RetroTalk } from "./retro/conversation.ts";
import { FarewellDialog, farewellLines } from "./retro/farewell.ts";
import { RaisedHands } from "./retro/raised.ts";
import { FaceCache } from "./retro/faces.ts";
import { devCards, guardCard, managerCard, workshopCard } from "./retro/cards.ts";
import { RetroFrame } from "./retro/frame.ts";
import { PHONE } from "./retro/layout.ts";
import { SystemMessages } from "./retro/messages.ts";
import { Minimap } from "./retro/minimap.ts";
import { clockView, lightOf, versionLine } from "./retro/model.ts";
import { systemOf } from "./retro/system.ts";
import { SpeakBox } from "./retro/speak.ts";
import { hidesTalk, linesOf, peopleOf, SeenTalk, TalkLog, unreadOf, type TalkCounts } from "./retro/talk.ts";
import { FosDialog, type FosContext } from "./retro/fos.ts";
import { projectChip } from "./retro/mural.ts";
import { projectOf, type ProjectView } from "./retro/project.ts";
import { ProjectDialog, type ProjectContext } from "./retro/projectdialog.ts";
import { TaskDialog } from "./retro/taskdialog.ts";
import { seesOperator, whoView, type WhoView } from "./retro/who.ts";
import { EVERY_RIGHT, machineLine, onMachine } from "./fos/model.ts";
import { ghostsOf } from "./retro/tickets.ts";
import { parseTiledMap, tileAt as terrainAt, type TileGrid } from "./tiled.ts";
import { devDesks, screenAt } from "./workshop.ts";

const TILE = 32; // um tile do mapa em 1x
const NOTICE_MS = 6000;
const PANEL_EVERY_MS = 150;
const PROPOSE = "campsverso.cmd.action.propose.v1";
const POSSESS = "campsverso.cmd.avatar.possess.v1";
const RELEASE = "campsverso.cmd.avatar.release.v1";
const SET_MODE = "campsverso.cmd.clock.set_mode.v1";

const query = new URLSearchParams(location.search);
const view: View = query.get("view") === "operator" ? "operator" : "player";
const debug = query.get("render") === "debug";
const store = new Store();
const scheme = location.protocol === "https:" ? "wss" : "ws";
const run = query.get("run"); // uma corrida da arena, no modo de assistir (ADR-0068)
// `make jogar`: a tela do jogador assume o avatar sozinha ao abrir (achado do usuário no mapa d).
let autoAssume = view === "player" && run === null && query.get("assumir") === "1";
const runParam = run === null ? "" : `&run=${encodeURIComponent(run)}`;
const connection = new Connection(`${scheme}://${location.host}/ws?view=${view}${runParam}`, store);

const map: WorldRenderer = debug ? new MapCanvas(el("canvas")) : new PhaserRenderer();
map.follow?.(avatarId());
// Um estado de mentira para a máquina do FOS 9000, para ver a arte: `?fos=consultando,3` (ADR-0107).
const fakeFos = query.get("fos")?.split(",");
if (fakeFos !== undefined) {
  map.setService?.("fos", { state: fakeFos[0] ?? "", waiting: Number(fakeFos[1] ?? 0) || 0 });
}
map.setFog?.(view === "player" ? "always" : "toggle");
const hud = el("div", { className: "hud" });
// A faixa do escritório vivo (a parte 5 do M25): a troca de versão, a queda, a versão nova.
const banner = el("div", { className: "banner" });
banner.setAttribute("role", "status");
banner.hidden = true;
document.body.prepend(banner);
let lastBanner = "";

function renderBanner(): void {
  const shown = bannerOf({
    status: store.status,
    everOpen: store.everOpen,
    notice: store.notice,
    fresh: store.fresh,
    alerts: store.alerts,
    now: Date.now(),
  });
  const key = shown === undefined ? "" : `${shown.tone}:${shown.text}`;
  if (key === lastBanner) {
    return;
  }
  lastBanner = key;
  banner.hidden = shown === undefined;
  banner.textContent = shown?.text ?? "";
  banner.className = `banner ${shown?.tone ?? ""}`;
}
const control = el("div", { className: "control" });
const notice = el("div", { className: "notice" });
const queueBox = el("div", { className: "queue" });
const aside = el("aside", { className: "operator" });
const other = view === "operator" ? "player" : "operator";
const header = el(
  "header",
  {},
  el("h1", {}, "Campsverso"),
  el("span", { className: "view" }, view === "operator" ? "visão do operador" : "visão do jogador"),
);
const switchLink = el("a", {}, `abrir a visão ${other === "operator" ? "do operador" : "do jogador"}`);
switchLink.href = `?view=${other}${debug ? "&render=debug" : ""}`;
const renderLink = el("a", {}, debug ? "visual de jogo" : "canvas de depuração");
renderLink.href = `?view=${view}${debug ? "" : "&render=debug"}`;
const creditsLink = el("a", {}, "créditos");
creditsLink.href = "#creditos";
header.append(el("nav", {}, creditsLink, renderLink, switchLink));
const app = document.querySelector<HTMLElement>("#app");
if (app === null) {
  throw new Error("#app não existe no index.html");
}
const appRoot: HTMLElement = app; // o estreitamento não chega dentro das funções
app.className = view;
const footStack = el("div", { className: "map-foot-stack" }, queueBox, notice);
const foot = el("div", { className: "map-foot" }, footStack);
let footAt = "";

/** A fila e o aviso flutuam sobre o canto de baixo do mapa desenhado, que fica no meio da largura
 * quando a tela é mais larga que o mapa. */
function alignFoot(): void {
  const drawn = (map.element.querySelector("canvas") ?? map.element).getBoundingClientRect();
  const around = world.getBoundingClientRect();
  const at = `${String(Math.round(drawn.left - around.left + 12))}px,${String(Math.round(around.right - drawn.right + 12))}px`;
  if (at !== footAt) {
    footAt = at;
    const [left = "12px", right = "12px"] = at.split(",");
    footStack.style.left = left;
    footStack.style.right = right;
  }
}
const world = el("section", { className: "world" }, control, map.element, foot, hud);
// O escritório (ADR-0078): o quadro dos pedidos e a conversa do gerente, ao lado do mapa.
const officeAside = el("aside", { className: "office" });
officeAside.hidden = true;
app.replaceChildren(header, el("main", {}, world, officeAside, view === "operator" && aside));

const menu = new ActionMenu(document.body);
// Sobre o mapa, sem cobrir o painel do operador; no escritório, uma janela retrô. Só os comandos que
// valem aqui: a grama na fazenda, arrastar e o espaço num mapa maior que a tela, o P no sandbox.
const help = new CommandsHelp(world, () => {
  const state = store.state;
  const larger = grid !== undefined && (grid.width > 32 || grid.height > 18); // a VIEW do Phaser
  return {
    farm: state === undefined || !inOffice(state),
    scrolls: larger || (retro.isMounted && retro.isPhone),
    pausable: state !== undefined && playerClock(),
    fos: hasFos(state),
    talk: state !== undefined && inOffice(state),
  };
});
const queue = new ActionQueue();
const portrait = new Portrait();
const icons = new ItemIcons(() => {
  lastClock = ""; // a folha dos ícones chegou: o HUD se redesenha no próximo quadro
});
// Para os testes no navegador (Playwright): onde fica, na tela, o centro de um tile; o que o
// jogador enxerga nele; o ícone de um item; onde a tela desenhou um avatar no último quadro; o que
// cada avatar falou (a fala que interrompe, ADR-0080); o que a oficina de uma coisa mostra (o robô);
// o que vai sobre a cabeça de um avatar (a mãozinha, o M29); o projeto na parede (o M37); e quem ainda
// sai pela porta, só no desenho.
const saidBy = new Map<string, string[]>();
Object.assign(window, {
  campsverso: {
    tileCenter: (x: number, y: number) => map.clientOf?.(x, y),
    drawn: (id: string) => map.motion.drawn(id),
    motionTrace: (id: string) => map.motion.trace(id),
    said: (id: string) => saidBy.get(id) ?? [],
    doing: (id: string) => store.state?.actions[id]?.action, // a ação dele agora
    sight: (x: number, y: number) => map.sight?.(x, y),
    look: (id: string) => map.workshopLook?.(id),
    head: (id: string) => map.headOf?.(id),
    wall: () => map.projectWall?.(),
    exits: () => map.exits?.(),
    itemIcon: (item: string) => icons.url(item),
  },
});
const credits = new CreditsDialog(document.body);
let art: LoadedArt | undefined;
creditsLink.addEventListener("click", (event) => {
  event.preventDefault();
  void credits.open(art?.credits ?? []);
});
const panel =
  view === "operator"
    ? new OperatorPanel(aside, (command, data) => { connection.send(command, data); }, () => { dirty = true; })
    : undefined;

/** O gerente está sendo solto, passo a passo. */
let leaving: Leaving | undefined;
/** A janela de soltar está aberta para sair do escritório, e não só para soltar. */
let farewellExits = false;
/** O plano que espera o assento do gerente, com o "Assumir o gerente e aprovar" (ADR-0112). */
let approving: { readonly project: string; readonly until: number } | undefined;
const SEAT_MS = 15_000;

/** O dev, para quem o gerente fala (o avatar de papel `dev` que está no escritório). */
function devOf(state: ObserverState): string | undefined {
  return Object.entries(state.entities).find(([, e]) => e?.kind === "avatar" && e.attributes.papel === "dev" && e.position !== undefined)?.[0];
}

/** O que o gerente faz num pedido do quadro e que leva até ele (aceitar, devolver). */
const TICKET_STEPS = ["accept_ticket", "return_ticket", "archive_ticket", "release_ticket", "pause_ticket"];

/** Os pedidos a que o gerente já está indo, para o quadro não oferecer o botão de novo (18/nov). */
function ticketsUnderway(state: ObserverState): Set<string> {
  return pendingTargets(queue.list, state, avatarId(), TICKET_STEPS);
}

function officeStep(label: string, action: string, params: Record<string, unknown>): void {
  const state = store.state;
  const target = params.target;
  if (typeof target === "string" && state !== undefined && ticketsUnderway(state).has(target)) {
    return; // o segundo clique, enquanto ele anda até o quadro
  }
  queue.push({ label, proposal: { avatar_id: avatarId(), action, params }, near: "quadro" });
  dirty = true;
}

/** O que o gerente faz no quadro, pelo painel de hoje ou pela prancheta: o passo vai à fila, e ele
 * anda até o quadro. */
const ticketSteps = {
  write: (ticket: NewTicket): void => {
    officeStep(`Escrever o pedido "${ticket.title}"`, "write_ticket", { ...ticket });
  },
  accept: (ticketId: string): void => {
    officeStep(`Aceitar ${ticketId}`, "accept_ticket", { target: ticketId });
  },
  giveBack: (ticketId: string, comment: string, system?: System): void => {
    // A volta pode trocar quem programa (ADR-0093, decisão 12): o kernel confere o par.
    officeStep(`Devolver ${ticketId}`, "return_ticket", { target: ticketId, comment, ...(system ?? {}) });
  },
  archive: (ticketId: string, comment: string): void => {
    // O motivo é opcional (a emenda da ADR-0093 de 28/nov): vazio, o kernel arquiva sem ele.
    officeStep(`Arquivar ${ticketId}`, "archive_ticket", comment === "" ? { target: ticketId } : { target: ticketId, comment });
  },
  release: (ticketId: string, comment: string): void => {
    // Soltar o pedido travado (o M32, ADR-0103): o comentário é opcional e vai ao dev.
    officeStep(`Soltar ${ticketId}`, "release_ticket", comment === "" ? { target: ticketId } : { target: ticketId, comment });
  },
  pause: (ticketId: string): void => {
    officeStep(`Pausar ${ticketId}`, "pause_ticket", { target: ticketId });
  },
};

const office = new OfficePanel(officeAside, {
  ...ticketSteps,
  // A convocação (a parte 5 do M25): de qualquer lugar da sala, sem andar até o quadro.
  summon: (devId) => {
    // Sem id, o kernel convoca o único dev do elenco.
    connection.send(PROPOSE, { avatar_id: avatarId(), action: "summon", params: devId === "" ? {} : { target: devId } });
  },
  dismiss: (devId) => {
    connection.send(PROPOSE, { avatar_id: avatarId(), action: "dismiss", params: { target: devId } });
  },
  speak: (text) => {
    const state = store.state;
    const dev = state === undefined ? undefined : devOf(state);
    connection.send(PROPOSE, { avatar_id: avatarId(), action: "say", params: { text, ...(dev === undefined ? {} : { to: dev }) } });
  },
  leave: () => {
    leaveOffice();
  },
});

/** Soltar o gerente, pelo "Soltar", pelo "Sair do escritório" do painel ou pelo "Soltar e sair". Com
 * um dev convocado, a janela conta antes o que acontece com cada um (a tela 6, §6). O gerente que se
 * solta sozinho, por falta de uso, não passa por aqui: não há a quem perguntar. */
function leaveOffice(exits = false): void {
  const state = store.state;
  if (state === undefined || leaving !== undefined) {
    return;
  }
  const lines = retro.isMounted ? farewellLines(state, store.timeline) : [];
  if (lines.length === 0) {
    startLeaving(false, exits);
    return;
  }
  farewellExits = exits;
  farewell.open(lines, art?.manifest, exits, retro.farewellAnchor);
}

function startLeaving(dismissAll: boolean, exits: boolean): void {
  queue.clear();
  leaving = new Leaving({ dismissAll, exits });
  if (dismissAll) {
    say("O gerente dispensa um de cada vez, e depois é solto. O Esc cancela."); // 3 segundos cada
  }
  dirty = true;
}

/** Sair do escritório: com o gerente nesta tela, primeiro solta, e só depois encerra a sessão. */
function exitOffice(): void {
  const state = store.state;
  if (state !== undefined && inControl(state, avatarId(), me())) {
    leaveOffice(true);
  } else {
    location.assign("/sair");
  }
}

function stepLeaving(state: ObserverState, now: number): void {
  const order = leaving?.step({
    now,
    mine: inControl(state, avatarId(), me()),
    free: interruptible(state, avatarId()),
    summoned: summonsOf(state, store.timeline).filter((dev) => dev.summoned).map((dev) => dev.id),
  });
  switch (order?.kind) {
    case undefined:
      return;
    case "dismiss":
      connection.send(PROPOSE, { avatar_id: avatarId(), action: "dismiss", params: { target: order.dev } });
      return;
    case "release":
      // Ele segue para a porta já com a mente ou o script dele: a tela não espera a caminhada.
      connection.send(PROPOSE, { avatar_id: avatarId(), action: "move", params: { near: "porta" } });
      connection.send(RELEASE, { avatar_id: avatarId() });
      return;
    case "exit":
      leaving = undefined;
      location.assign("/sair");
      return;
    case "done":
      leaving = undefined;
      dirty = true;
  }
}

/** Quem entrou, para a barra de cima: só com o login no gateway. */
function whoNow(state: ObserverState): WhoView | undefined {
  const { person, login_required } = store.welcome ?? {};
  return person === undefined || login_required !== true
    ? undefined
    : whoView({ login: person.login, role: person.role, mine: inControl(state, avatarId(), me()), leaving: leaving?.exits === true });
}

// A tela retrô do escritório (docs/design/briefing-tela.md): a moldura entra no primeiro estado do
// escritório e reorganiza as peças de sempre dentro dela; o quadro de cortiça e a prancheta tomam o
// lugar do quadro e do novo pedido do painel de hoje.
// O Sobre e os créditos: no escritório, a janela retrô dos créditos, com o "Voltar ao Sobre"
// (briefing-tela-4.md, §4); nas fazendas, a lista de sempre.
const retroCredits = new RetroCredits(document.body, () => { openAbout(); });
const about = new AboutDialog(document.body, () => {
  const state = store.state;
  if (state !== undefined && inOffice(state)) {
    void retroCredits.open(art?.credits ?? [], "o escritório");
  } else {
    void credits.open(art?.credits ?? []);
  }
});

function openAbout(): void {
  const state = store.state;
  const build = store.welcome?.build;
  about.open({
    running: build === undefined ? undefined : `${build.commit.slice(0, 7)} · ${build.date.slice(8, 10)}/${build.date.slice(5, 7)}/${build.date.slice(0, 4)}`,
    world: `${store.welcome?.worldid ?? "?"} · ${state?.cartridge ?? "?"}`,
    clock: state === undefined ? "?" : `${dayText(state, shownTick)} · ${clockText(state, shownTick).slice(0, 5)} · ${String(state.clock.scale ?? 1)}× · ${store.status === "open" ? "ao vivo" : "sem conexão"}`,
    debug,
  });
}
const devScreen = new DevScreen(document.body);
// Os rostos pequenos (a conversa, a ficha quadrada e a ficha aberta), desenhados uma vez por avatar.
const faces = new FaceCache(() => { dirty = true; });
const farewell = new FarewellDialog(document.body, faces, { release: (dismissAll) => { startLeaving(dismissAll, farewellExits); } });
const clipboard = new Clipboard(
  document.body,
  {
    ...ticketSteps,
    patch: (heading, ref) => { office.openPatch(heading, ref); },
  },
  faces,
);

// O projeto (o M35, ADR-0106; o M37, ADR-0108): a janela do botão "Projeto". Pedir, pôr os limites,
// aprovar o plano, pedir ajustes e arquivar são passos do gerente no quadro, como escrever um pedido;
// responder às perguntas e encerrar a reunião valem de onde ele estiver. O gateway os recusa a quem
// não é o proprietário.
const fromAnywhere = (action: string, params: Record<string, unknown>): void => {
  connection.send(PROPOSE, { avatar_id: avatarId(), action, params });
  dirty = true;
};
const project = new ProjectDialog(document.body, {
  request: (draft) => { officeStep(`Pedir o projeto "${draft.title}"`, "request_project", { ...draft }); },
  answer: (answer) => { fromAnywhere("answer_question", { ...answer }); },
  closeMeeting: () => { fromAnywhere("close_meeting", {}); },
  retrySpec: (projectId) => { fromAnywhere("retry_spec", { target: projectId }); },
  setLimits: (projectId, limits) => { officeStep("Pôr os limites do projeto", "set_limits", { target: projectId, ...limits }); },
  returnPlan: (ticketId, comment) => { officeStep("Devolver o plano", "return_ticket", { target: ticketId, comment }); },
  task: (ticketId) => { openTask(ticketId); },
  approve: (projectId) => {
    const state = store.state;
    if (state === undefined || inControl(state, avatarId(), me())) {
      officeStep("Aprovar o plano", "approve_plan", { target: projectId });
      return;
    }
    assume(state); // o passo entra na fila quando o assento for desta tela
    approving = { project: projectId, until: performance.now() + SEAT_MS };
  },
  adjust: (projectId, request) => { officeStep("Pedir ajustes no projeto", "adjust_project", { target: projectId, request }); },
  archive: (projectId, comment) => {
    officeStep("Arquivar o projeto", "archive_project", comment === "" ? { target: projectId } : { target: projectId, comment });
  },
}, faces);

const task = new TaskDialog(
  document.body,
  {
    ticket: (ticketId) => {
      if (store.state !== undefined) {
        clipboard.openTicket(ticketId, clipboardContext(store.state));
      }
    },
  },
  faces,
);

/** A janela da tarefa, por cima do mural ou da janela do projeto. */
function openTask(ticketId: string): void {
  if (store.state !== undefined) {
    project.close();
    task.open(ticketId, store.state, store.timeline);
  }
}

function openProject(): void {
  if (store.state !== undefined) {
    project.open(projectContext(store.state));
  }
}

// O FOS 9000 (o M36, ADR-0107): a janela do acervo, aberta pela máquina da sala, pela tecla O e pelo
// rosto no painel. Não é coisa do mundo: pergunta ao serviço pelas rotas do gateway.
const fos = new FosDialog(document.body);

/** O mundo tem o acervo, e o papel de quem olha entra nele (o convidado não entra). */
function hasFos(state: ObserverState | undefined): boolean {
  return run === null && state?.fos !== undefined && fosRights().size > 0;
}

function fosRights(): FosContext["rights"] {
  const person = store.welcome?.person;
  return person === undefined ? EVERY_RIGHT : new Set(person.fos ?? []);
}

function fosContext(state: ObserverState): FosContext {
  const manager = run === null && store.status === "open" && inControl(state, avatarId(), me());
  return {
    fos: state.fos,
    rights: fosRights(),
    person: store.welcome?.person?.name,
    ticket: manager ? (title, text) => { clipboard.openWith(title, text, clipboardContext(state)); } : undefined,
  };
}

function openFos(section?: "perguntar"): void {
  const state = store.state;
  if (state !== undefined && hasFos(state)) {
    fos.open(fosContext(state), section);
  }
}

function projectContext(state: ObserverState): ProjectContext {
  const role = store.welcome?.person?.role;
  return {
    state,
    manager: run === null && store.status === "open" && inControl(state, avatarId(), me()),
    owner: role === undefined || role === "owner" || role === "operator",
    canAssume: run === null && store.status === "open" && mayAssume() && seat(state).kind === "free",
    guest: role === "guest",
  };
}

function clipboardContext(state: ObserverState): ClipboardContext {
  return {
    state,
    me: avatarId(),
    manager: run === null && store.status === "open" && inControl(state, avatarId(), me()),
    underway: ticketsUnderway(state),
    when: `${dayText(state, shownTick)} · ${clockText(state, shownTick).slice(0, 5)}`,
    tick: shownTick,
    art: art?.manifest,
    timeline: store.timeline,
  };
}

// As mensagens do sistema (§3.9), no lugar da faixa: a troca e a queda travam a tela; o resto avisa.
const system = new SystemMessages(document.body, () => { connection.retryNow(); }, () => { window.location.reload(); });

// A conversa (§3.5), no lugar do cartão "Falar": a primeira menção vira o `to`; sem ela, o dev.
function speech(text: string, to: string | undefined): void {
  const state = store.state;
  const target = to ?? (state === undefined ? undefined : devOf(state));
  connection.send(PROPOSE, { avatar_id: avatarId(), action: "say", params: { text, ...(target === undefined ? {} : { to: target }) } });
}
const talk = new RetroTalk(faces, {
  send: speech,
  close: () => { retro.openTalk(false); },
  lines: () => {
    raised.fold();
    dirty = true;
  },
});
// O que a pessoa já leu da conversa, por mundo, no navegador; e o que o quadrado da barra conta.
let talkSeen: SeenTalk | undefined;
let talkReading = false;
let talkCounts: TalkCounts = { hands: 0, waiting: false, notes: 0, speeches: 0 };
function seenTalk(): SeenTalk | undefined {
  const worldid = store.welcome?.worldid;
  if (worldid !== undefined && talkSeen === undefined) {
    talkSeen = new SeenTalk(worldid);
  }
  return talkSeen;
}

// A caixa do Falar, sobre a cabeça do gerente (briefing-tela-6.md, §4).
const speakBox = new SpeakBox(faces, speech);
world.append(speakBox.element);
/** O desenho do avatar a partir do meio do tile, em tiles: o alto da cabeça e a sola dos pés. */
const HEAD_UP = 1.02;
const FEET_DOWN = 0.5;
/** No celular, quanto a câmera sobe com a caixa aberta, em pixels da sala: a caixa e o gerente cabem. */
const SPEAK_LIFT = 48;

function speakInput(state: ObserverState): { people: ReturnType<typeof peopleOf>; to: ReturnType<typeof peopleOf>[number] | undefined } {
  const people = peopleOf(state, avatarId());
  const dev = devOf(state);
  return { people, to: people.find((person) => person.id === dev) };
}

/** O "Falar" e a tecla F. No celular, a página volta à sala, que é o que o teclado deixa à vista. */
function openSpeak(): void {
  const state = store.state;
  if (state === undefined || run !== null || !inControl(state, avatarId(), me())) {
    return;
  }
  if (retro.isPhone) {
    window.scrollTo({ top: 0 });
    map.recenter?.();
  }
  speakBox.open(speakInput(state));
  followSpeak(state);
}

/** A cada quadro, a caixa acompanha o gerente na tela; sem ele, ela fecha. */
function followSpeak(state: ObserverState): void {
  map.setLift?.(speakBox.isOpen && retro.isPhone ? SPEAK_LIFT : 0);
  if (!speakBox.isOpen) {
    return;
  }
  const tile = map.motion.drawn(avatarId()) ?? state.entities[avatarId()]?.position;
  const at = tile === undefined ? undefined : map.clientOf?.(tile.x, tile.y);
  const next = tile === undefined ? undefined : map.clientOf?.(tile.x + 1, tile.y);
  if (tile === undefined || at === undefined || next === undefined || store.status !== "open" || !inControl(state, avatarId(), me())) {
    speakBox.close();
    return;
  }
  const box = world.getBoundingClientRect();
  const size = next.x - at.x;
  const y = at.y - box.top;
  speakBox.follow(tile, { x: at.x - box.left, head: y - HEAD_UP * size, feet: y + FEET_DOWN * size }, { width: box.width, height: box.height });
}

// A fila das mãos levantadas (o M29), no alto da conversa: o gerente responde de onde estiver, sem
// andar até o dev; o kernel confere a opção e o texto.
const raised = new RaisedHands(
  faces,
  (params) => {
    connection.send(PROPOSE, { avatar_id: avatarId(), action: "answer_hand", params });
    dirty = true;
  },
  (id) => {
    readNotes()?.add(id); // o "Lido" do recado do telefone: só desta tela
    dirty = true;
  },
  () => { retro.openTalk(false); },
);
// Os recados lidos, por mundo, no armazenamento do navegador (o M29, o passo 5).
let notesRead: ReadNotes | undefined;
function readNotes(): ReadNotes | undefined {
  const worldid = store.welcome?.worldid;
  if (worldid !== undefined && notesRead === undefined) {
    notesRead = new ReadNotes(worldid);
  }
  return notesRead;
}
talk.handsSlot.append(raised.element);

const board = new RetroBoard((ticketId) => {
  if (store.state !== undefined) {
    clipboard.openTicket(ticketId, clipboardContext(store.state));
  }
}, faces, { window: () => { openProject(); }, task: (ticketId) => { openTask(ticketId); } });
/** Os painéis que um cartucho pode pedir ao lado do mapa, pelo nome no `cartucho.yaml` (ADR-0109). */
const sidePanels: Readonly<Record<string, HTMLElement>> = { board: board.element };
const ficha = new FichaDialog(document.body, (id) => { retro.focusPortrait(id); }, (day) => dayOf(store.state, day));
/** A sessão desta tela: cada welcome abre uma conexão nova, então o contador distingue duas
 * sessões seguidas da mesma pessoa, e o login e o papel dizem quem está nela. */
function sessionKey(): string {
  const person = store.welcome?.person;
  return JSON.stringify([store.welcomes, person?.login ?? null, person?.role ?? null]);
}
const retro = new RetroFrame(view, debug, {
  assume: () => {
    if (store.state !== undefined) {
      assume(store.state);
    }
  },
  release: () => { leaveOffice(); },
  exit: () => { exitOffice(); },
  take: () => { take(); },
  write: () => {
    if (store.state !== undefined) {
      clipboard.openNew(clipboardContext(store.state));
    }
  },
  project: () => { openProject(); },
  summon: (devId) => {
    connection.send(PROPOSE, { avatar_id: avatarId(), action: "summon", params: devId === "" ? {} : { target: devId } });
  },
  dismiss: (devId) => {
    connection.send(PROPOSE, { avatar_id: avatarId(), action: "dismiss", params: { target: devId } });
  },
  help: () => { help.show(); },
  camera: (mode) => {
    if (mode === "sala") {
      map.setWhole?.(true);
    } else {
      map.recenter?.();
    }
  },
  screen: (devId) => {
    if (store.state !== undefined) {
      devScreen.open(devId, store.state, shownTick);
    }
  },
  answer: (handId) => {
    retro.openTalk(true);
    raised.show(handId);
  },
  speak: () => { openSpeak(); },
  talked: (open) => {
    if (open) {
      raised.unfold();
      talk.element.focus({ preventScroll: true }); // no painel, e não num campo: o C o fecha de novo
    }
    dirty = true;
  },
  arranged: (arrangement) => {
    board.arrange(arrangement);
    speakBox.close();
    dirty = true;
  },
  ficha: (id, name) => { ficha.open(id, name, store.welcome?.person?.role, sessionKey()); },
  about: () => { openAbout(); },
  fos: () => { openFos(); },
});

// A gaveta do operador (§3.8): o painel de hoje, com a versão ao lado do caderno e as métricas
// recolhidas. As seções continuam do OperatorPanel; a gaveta só as arruma.
const versionCard = el("section", { className: "card op-version" });
let shownVersion = "";

function drawerOf(panelRoot: HTMLElement): HTMLElement {
  panelRoot.insertBefore(versionCard, panelRoot.querySelector(".notebook"));
  const metrics = panelRoot.querySelector(".metrics");
  if (metrics !== null) {
    const fold = el("details", { className: "card op-metrics" }, el("summary", {}, "Métricas do dia"));
    metrics.replaceWith(fold);
    fold.append(metrics);
  }
  return panelRoot;
}

function renderVersion(banner: ReturnType<typeof bannerOf>): void {
  const line = versionLine(store.welcome?.build, banner);
  const key = JSON.stringify(line);
  if (key !== shownVersion) {
    shownVersion = key;
    versionCard.replaceChildren(
      el("h3", {}, "Versão"),
      el("p", { className: "op-commit" }, el("i", { className: "dot" }), line.commit),
      el("p", { className: "hint" }, line.state),
    );
  }
}

// O celular (§5): a câmera segue o gerente em 1x, num recorte de 5:4 do monitor, e o minimapa do canto
// é o botão que mostra a sala inteira, com zoom. No computador e no iPad, a sala de 20 colunas cabe
// inteira, e a maior rola no zoom de sempre (ADR-0107).
const minimap = new Minimap();

function fitScreen(): void {
  if (!retro.isMounted) {
    return;
  }
  map.follow?.(avatarId()); // o gerente; antes do welcome, a tela não sabe quem é de quem joga
  if (grid !== undefined) {
    retro.setRoom(grid.width * TILE);
  }
  map.setView?.(retro.isPhone ? retro.screenSize() : retro.viewSize());
}

matchMedia(PHONE).addEventListener("change", () => { requestAnimationFrame(fitScreen); });
addEventListener("resize", () => { requestAnimationFrame(fitScreen); });

/** A moldura do escritório, pela tela que o cartucho pede (ADR-0109). */
function inOffice(state: ObserverState): boolean {
  return worldScreen(store.welcome?.screen, state).frame === "office";
}

/** O projeto da tela, lido do estado só quando o painel se redesenha, e não a cada quadro. */
let shownProject: ProjectView | undefined;

function renderRetro(state: ObserverState): void {
  if (run !== null || !inOffice(state)) {
    return;
  }
  if (!retro.isMounted) {
    retro.minimapSlot.append(minimap.element);
    requestAnimationFrame(fitScreen); // depois de a moldura ter tamanho
  }
  retro.mount(appRoot, world, [panelOf(sidePanels, worldScreen(store.welcome?.screen, state).panel, board.element), talk.element], view === "operator" ? drawerOf(aside) : undefined, board.writeSlot);
  const mine = inControl(state, avatarId(), me());
  map.track?.(mine || retro.isPhone); // no celular, a câmera segue o gerente mesmo sem assumi-lo
  const shown = clockText(state, shownTick);
  const banner = bannerOf({ status: store.status, everOpen: store.everOpen, notice: store.notice, fresh: store.fresh, alerts: store.alerts, now: Date.now() });
  const clockable = playerClock();
  if (view === "operator") {
    renderVersion(banner);
  }
  system.render(
    systemOf({
      banner,
      running: store.welcome?.build?.commit,
      notice: store.notice,
      fresh: store.fresh,
      alertKeys: store.alerts.map((alert) => alert.key),
      last: clockText(state, state.tick).slice(0, 5),
      attempt: connection.attempt,
      nextRetryAt: connection.nextRetryAt,
      now: Date.now(),
    }),
  );
  retro.render({
    state,
    light: lightOf(store.status, state.pulse?.alive !== false, banner),
    clock: clockView(state, shown, shownTick),
    counter: {
      devs: devCards(state, store.timeline, shownTick, mine),
      manager: managerCard(state, avatarId(), seat(state), { assume: mayAssume(), take: mayTake(), connected: store.status === "open" }),
      guard: guardCard(state),
      workshop: workshopCard(state, shownTick),
      connected: store.status === "open",
      talk: talkCounts,
    },
    mine,
    connected: store.status === "open",
    hint: mine ? "Sua vez: clique esquerdo anda; clique direito abre o menu; shift enfileira." : "Assuma o gerente para jogar.",
    clockButtons: () => (clockable ? clockButtons(state) : []),
    clockKey: JSON.stringify([clockable, state.clock.paused, state.clock.scale]),
    camera: map.cameraMode?.() ?? "seguir",
    scrolls: map.scrolls?.() === true,
    fos: hasFos(state)
      ? { state: state.fos?.alive === true ? state.fos.state : "parado", line: machineLine(state.fos), waiting: state.fos?.waiting ?? 0 }
      : undefined,
    project: shownProject === undefined ? undefined : projectChip(shownProject),
    who: whoNow(state),
    switchable: seesOperator(store.welcome?.person?.role),
  });
  if (farewell.isOpen) {
    if (mine) {
      farewell.update(farewellLines(state, store.timeline), art?.manifest, farewellExits);
    } else {
      farewell.close(); // outra pessoa tomou o gerente, ou ele se soltou por falta de uso
    }
  }
  if (fakeFos === undefined) {
    map.setService?.("fos", state.fos === undefined ? undefined : { state: state.fos.alive ? state.fos.state : "parado", waiting: state.fos.waiting ?? 0 });
  }
  if (fos.isOpen) {
    fos.update(fosContext(state));
  }
  if (retro.isPhone) {
    minimap.draw(grid, art?.manifest, state, avatarId(), map.viewRect?.());
  }
}

const clock = new DisplayClock();
let welcomes = 0;
let mapId: string | undefined;
let dirty = true;
let lastPanel = 0;
let lastClock = "";
let lastControl = "";
let shownTick = 0;
let noticeUntil = 0;
let lastReply = "";
let grid: TileGrid | undefined;
let shownQueue = -1;
let wasInControl = false;

function avatarId(): string {
  return store.welcome?.avatar_id ?? "camps";
}

/** O controlador de quem está nesta tela (`human/<login>`, o M33, ADR-0104); sem o login no
 * gateway, nenhum: qualquer humano no avatar é quem está no browser. */
function me(): string | undefined {
  const person = store.welcome?.person;
  return person === undefined ? undefined : `human/${person.login}`;
}

/** O assento do avatar para esta tela: dele, livre ou com outra pessoa, pelo nome. */
function seat(state: ObserverState): Seat {
  return seatOf(state, avatarId(), me(), store.welcome?.people);
}

/** Esta tela pode assumir (o convidado só assiste) e tomar (só o proprietário)? */
function mayAssume(): boolean {
  return (store.welcome?.commands ?? []).includes(POSSESS);
}

function mayTake(): boolean {
  return mayAssume() && store.welcome?.person?.take === true;
}

/** Tomar o assento de outra pessoa (o M33): só o proprietário, com o `take`. */
function take(): void {
  connection.send(POSSESS, { avatar_id: avatarId(), take: true });
}

// Quem perdeu o assento fica sabendo quem o tomou (o plano do M33, §6).
let seatBefore: Seat["kind"] = "free";

function watchSeat(state: ObserverState): void {
  const now = seat(state);
  if (seatBefore === "mine" && now.kind === "taken") {
    say(`${now.name} tomou ${inOffice(state) ? "o gerente" : avatarName(state)}.`);
  }
  seatBefore = now.kind;
}

/** O nome do avatar do jogador, como o mundo o mostra (ADR-0072: o Camps não é o único avatar). */
function avatarName(state: ObserverState | undefined = store.state): string {
  return state?.entities[avatarId()]?.display_name ?? avatarId();
}

function say(text: string, good = false): void {
  notice.textContent = text;
  notice.classList.toggle("good", good);
  notice.hidden = false;
  noticeUntil = performance.now() + NOTICE_MS;
}

/** Os contratos de quem joga (M21): contratou, dispensou ou o contrato terminou. */
const LABOR = new Set([
  "campsverso.economy.labor.hired.v1",
  "campsverso.economy.labor.dismissed.v1",
  "campsverso.economy.labor.ended.v1",
]);

/** O retrato de um avatar pelo id (a escolha do quadro de ajudantes, M21); nada sem arte dele. */
function portraitOf(id: string): HTMLElement | undefined {
  if (art?.manifest.avatars?.[id] === undefined) {
    return undefined;
  }
  const picture = new Portrait();
  picture.setArt(art.manifest, id);
  return picture.element;
}

/** Recusas que interessam a quem joga: as ações do avatar e os comandos desta conexão. */
function explain(event: EnvelopeV1): string | undefined {
  const data = event.data as Record<string, unknown>;
  const detail = typeof data.detail === "string" ? `: ${data.detail}` : "";
  if (event.type === "campsverso.action.rejected.v1" && data.avatar_id === avatarId()) {
    const state = store.state;
    if (data.reason === "busy" && state !== undefined) {
      return busyText(state, avatarId(), shownTick); // ADR-0052: o trabalho não se cancela
    }
    return refusalText(String(data.action), String(data.reason), typeof data.detail === "string" ? data.detail : undefined);
  }
  if (event.type === "campsverso.world.command.rejected.v1") {
    const command = String(data.command_type).replace(/^campsverso\.cmd\./, "").replace(/\.v\d+$/, "");
    return `O kernel recusou ${command} (${String(data.reason)}${detail}).`;
  }
  return undefined;
}

async function loadMap(id: string): Promise<void> {
  const response = await fetch(`/content/maps/${encodeURIComponent(id)}.tmj`);
  if (response.ok) {
    grid = parseTiledMap(await response.json());
    map.setGrid(grid);
    requestAnimationFrame(fitScreen); // uma sala de outro tamanho muda a tela
  }
}

store.onChange(() => {
  dirty = true;
  const state = store.state;
  if (state !== undefined) {
    if (store.welcomes !== welcomes) {
      welcomes = store.welcomes;
      clock.reset(state, performance.now());
      if (view === "player" && run === null && store.welcome !== undefined) {
        map.rememberFog?.(fogKey(store.welcome.worldid, avatarId())); // a névoa sobrevive à tela
      }
      if (art !== undefined) {
        portrait.setArt(art.manifest, avatarId());
      }
      map.setBuild?.(store.welcome?.build); // a placa da versão na parede (ADR-0083)
    } else {
      clock.observe(state, performance.now());
    }
  }
  const id = state?.session?.map?.id;
  if (id !== undefined && id !== mapId) {
    mapId = id;
    void loadMap(id);
  }
  if (state !== undefined && run === null) {
    watchSeat(state);
  }
  const reply = store.lastReply;
  if (reply?.ok === false && reply.error !== undefined && reply.request_id !== lastReply) {
    lastReply = reply.request_id;
    queue.clear();
    say(`O gateway recusou o pedido (${reply.error.code}): ${reply.error.message}`);
  }
});

// A conversa à parte da linha do tempo (o M29, o passo 7b): a pergunta do dev não some com os
// passos e os andares que chegam depois dela.
const talkLog = new TalkLog();
store.onWelcome((events) => {
  talkLog.reset(events);
  map.forgetExits?.(); // ao abrir ou reconectar, ninguém refaz a saída
  ficha.sessionChanged(sessionKey());
});

store.onEvents((events, before) => {
  talkLog.add(events);
  for (const event of events) {
    const data = event.data as Record<string, unknown> | undefined;
    if (event.type === TICKET_CREATED && data?.author === avatarId() && typeof data.title === "string") {
      clipboard.created(data.title); // a ficha nasceu: o rascunho da prancheta some
    }
    if ((event.type === SPOKE || event.type === MEETING_SAID) && typeof data?.avatar_id === "string" && typeof data.text === "string") {
      map.speak?.(data.avatar_id, data.text); // o balão (ADR-0078); a linha do tempo guarda o texto inteiro
      saidBy.set(data.avatar_id, [...(saidBy.get(data.avatar_id) ?? []), data.text].slice(-20));
    }
    if (event.type === MOVED && data !== undefined) {
      observeMove(data);
      continue;
    }
    if (event.type === LEFT && data !== undefined) {
      walkOut(data, event.tick, before);
    }
    if (holding() && event.type === "campsverso.action.rejected.v1" && data?.action === "move" && data.avatar_id === avatarId()) {
      continue; // segurando a seta, o kernel recusar um trecho (a cerca, o baú) só para a caminhada
    }
    if (LABOR.has(event.type) && data?.employer === avatarId()) {
      say(describe(event, store.state?.session?.labels ?? []) ?? shortType(event.type), true);
      continue;
    }
    const text = explain(event);
    const cleared = queue.settle(event, avatarId());
    if (text !== undefined || cleared !== undefined) {
      say([text, cleared].filter((part) => part !== undefined).join(" "));
    }
  }
});

/** O trajeto que chega pelo evento: a tela o desenha mesmo que ele comece e termine entre duas
 * atualizações (a 144× e a 720×; achado do usuário no mapa d). */
const MOVED = "campsverso.world.entity.moved.v1";
const LEFT = "campsverso.avatar.left.v1";
const TICKET_CREATED = "campsverso.office.ticket.created.v1";
const SPOKE = "campsverso.avatar.spoke.v1";
const MEETING_SAID = "campsverso.office.meeting.said.v1"; // a fala na reunião também sai no balão (ADR-0108)

function observeMove(data: Record<string, unknown>): void {
  const origin = data.origin as Tile | undefined;
  const waypoints = data.waypoints as Tile[] | undefined;
  if (typeof data.entity_id !== "string" || origin === undefined || waypoints === undefined) {
    return;
  }
  map.motion.observe(
    data.entity_id,
    {
      path: pathFrom(origin, waypoints),
      depart_tick: Number(data.depart_tick),
      tiles_per_tick: Number(data.tiles_per_tick),
      ...(typeof data.action_id === "string" ? { action_id: data.action_id } : {}),
    },
    performance.now(),
  );
}

const lessMotion = matchMedia("(prefers-reduced-motion: reduce)");
lessMotion.addEventListener("change", () => {
  if (lessMotion.matches) {
    map.forgetExits?.(); // ligado no meio da saída: quem ainda está nela some na hora
  }
});

/** Quem o kernel tirou do escritório ainda sai andando pela porta, só no desenho. Nas fazendas, e com
 * "reduzir movimento" no aparelho, some na hora. */
function walkOut(data: Record<string, unknown>, tick: number | undefined, before: ObserverState): void {
  const state = store.state;
  const id = data.avatar_id;
  if (state === undefined || typeof id !== "string" || !inOffice(state)) {
    return;
  }
  // Quem sai antes de a tela o desenhar parte de onde o kernel o tirou; sem isso no evento, de onde estava.
  const from = map.motion.drawn(id) ?? (data.position as Tile | undefined) ?? before.entities[id]?.position;
  map.motion.forget(id); // o estado já pode não ter a pessoa: se voltar, não anda de onde estava
  if (from !== undefined && !lessMotion.matches) {
    map.leave?.(state, id, from, tick ?? state.tick, before.entities[id] ?? state.entities[id]);
  }
}

// ---------------------------------------------------------------- jogar (ADR-0051)

function assume(state: ObserverState): void {
  if (view === "operator" && state.clock.mode === "max") {
    // O modo máximo é só de script e replay (princípio 7): o operador passa o mundo ao contínuo.
    connection.send(SET_MODE, { mode: "continuous", reason: "o humano vai jogar" });
  }
  connection.send(POSSESS, { avatar_id: avatarId() });
}

function renderControl(state: ObserverState): void {
  if (autoAssume && store.status === "open" && store.welcome !== undefined) {
    autoAssume = false; // uma vez por tela: devolver ao script continua valendo
    if (!inControl(state, avatarId(), me())) {
      assume(state);
    }
  }
  if (run !== null) {
    if (lastControl === "") {
      // Assistir não muda o mundo: no lugar de assumir o avatar, o que é esta tela e a volta à arena.
      lastControl = "assistindo";
      const back = el("a", {}, "voltar à arena");
      back.href = "/?view=arena";
      const hint = `Assistindo à corrida ${run}: só leitura; o relógio do painel controla a reprodução.`;
      control.replaceChildren(el("span", { className: "hint", title: hint }, hint), back);
    }
    return;
  }
  const mine = inControl(state, avatarId(), me());
  const controller = state.controllers[avatarId()];
  const busy = state.actions[avatarId()] !== undefined || state.asleep[avatarId()] === true;
  const clockable = playerClock(); // no escritório, só o sandbox aceita (ADR-0079)
  const { paused, scale } = state.clock;
  const where = seat(state);
  const key = JSON.stringify([mine, controller, where, mayAssume(), mayTake(), busy, store.status, state.clock.mode, clockable, paused, scale]);
  if (key === lastControl) {
    return; // refazer o botão sem mudança engoliria cliques
  }
  lastControl = key;
  const hint = !mine
    ? where.kind === "taken"
      ? `${avatarName(state)} está com ${where.name}.`
      : mayAssume()
        ? `${avatarName(state)} está com ${controller === undefined ? "ninguém" : controller.id}. Assuma para jogar.`
        : "Você assiste: o convidado não assume."
    : busy
      ? `Você controla ${avatarName(state)}.`
      : "Sua vez: clique esquerdo anda; clique direito abre o menu; shift enfileira.";
  const open = store.status === "open";
  const seatButton = mine
    ? [button("Devolver ao script", () => { connection.send(RELEASE, { avatar_id: avatarId() }); }, open)]
    : where.kind === "taken"
      ? mayTake()
        ? [button(`Tomar ${avatarName(state)}`, () => { take(); }, open)]
        : []
      : mayAssume()
        ? [button(`Assumir ${avatarName(state)}`, () => { assume(state); }, open)]
        : [];
  control.replaceChildren(
    ...seatButton,
    el("span", { className: "hint", title: hint }, hint),
    ...(mine ? [button("Comandos", () => { help.show(); })] : []),
    ...(clockable ? clockButtons(state) : []),
  );
  if (mine && !wasInControl) {
    help.firstTime();
  }
  wasInControl = mine;
}

// ---------------------------------------------------------------- a soltura por inatividade (M32)

// Sem mouse, teclado ou toque pelo tempo do welcome, a tela solta o gerente, depois de um minuto de
// aviso (o plano do M32, §7; ADR-0103): a tela do Mac bloqueada com a aba aberta não o segura.
const idleWatch = new IdleWatch(Date.now());
const idleText = el("span");
const idleNotice = el(
  "div",
  { className: "idle-warning" },
  idleText,
  button("Continuar aqui", () => { idleWatch.touch(Date.now()); idleNotice.hidden = true; }),
);
idleNotice.hidden = true;
idleNotice.setAttribute("role", "alertdialog");
document.body.append(idleNotice);
for (const kind of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"]) {
  addEventListener(kind, () => { idleWatch.touch(Date.now()); }, { capture: true, passive: true });
}
setInterval(() => {
  const state = store.state;
  const seconds = store.welcome?.idle_release_seconds;
  const now = Date.now();
  const mine = state !== undefined && run === null && store.status === "open" && inControl(state, avatarId(), me());
  const limit = seconds === undefined ? undefined : seconds * 1000;
  const step = idleWatch.step(now, mine, limit);
  if (step === "aviso" && limit !== undefined) {
    idleText.textContent = `Ninguém mexe na tela: em ${String(idleWatch.left(now, limit))} s o gerente volta para a mente dele.`;
    idleNotice.hidden = false;
    return;
  }
  if (step === "soltar") {
    connection.send(RELEASE, { avatar_id: avatarId() });
  }
  idleNotice.hidden = true;
}, 1000);

// ---------------------------------------------------------------- o relógio do jogador (ADR-0074)

const CLOCK = "campsverso.cmd.clock.";
const PACES = [72, 144, 720, 1440] as const;
/** No escritório, o tempo real e o dia acelerado: com o passo de tela (ADR-0079), o andar fica
 * igual em todas. O escritório vivo (`make escritorio`) não mostra botão nenhum: o gateway dele não
 * aceita o relógio do jogador. */
const OFFICE_PACES = [1, 6, 24, 72] as const;

/** No sandbox, quem joga também opera o relógio: o gateway diz se aceita (`--relogio-do-jogador`). */
function playerClock(): boolean {
  return view === "player" && (store.welcome?.commands ?? []).includes(`${CLOCK}pause.v1`);
}

function togglePause(state: ObserverState): void {
  if (state.clock.paused === true) {
    connection.send(`${CLOCK}resume.v1`, {});
  } else {
    connection.send(`${CLOCK}pause.v1`, { reason: "debug" });
  }
}

/** Pausar ou retomar (tecla P) e as velocidades: 72x para o dia, 144x para andar mais rápido, 720x
 * e 1440x para a noite dormindo (uma noite de 10 horas em 25 segundos; achado do usuário no mapa d).
 * No escritório, 1×, 6×, 24× e 72× (achado do usuário na primeira partida do escritório). */
function clockButtons(state: ObserverState): HTMLElement[] {
  const open = store.status === "open";
  const pause = button(state.clock.paused === true ? "Retomar (P)" : "Pausar (P)", () => { togglePause(state); }, open);
  const paces = (realTime(state) ? OFFICE_PACES : PACES).map((value) =>
    button(`${String(value)}×`, () => { connection.send(`${CLOCK}set_scale.v1`, { scale: value, reason: "human" }); }, open, state.clock.scale === value),
  );
  return [el("span", { className: "clock-buttons" }, pause, ...paces)];
}

// ---------------------------------------------------------------- a fila (ADR-0068)

/** O passo da fila para uma escolha do menu: o rótulo que a fila mostra e o alvo de que o Camps
 * precisa estar ao lado (andar não tem). */
function stepFor(state: ObserverState, entry: MenuEntry, chosen: Record<string, string | number>): Step {
  const values = Object.values(chosen).filter((v): v is string => typeof v === "string").map((v) => v.replace(/_/g, " "));
  const target = entry.target;
  const where =
    typeof target === "string" ? (state.entities[target]?.display_name ?? target) : target === undefined ? "" : `(${String(target.x)}, ${String(target.y)})`;
  const label = [`${entry.label}${values.length > 0 ? ` (${values.join(", ")})` : ""}`, where].filter((part) => part !== "").join(" · ");
  const near = entry.action === "move" ? undefined : (target ?? entry.near);
  const seat = typeof near === "string" ? seatFor(state, near) : undefined;
  return { label, proposal: proposal(avatarId(), entry, chosen), ...(near === undefined ? {} : { near }), ...(seat === undefined ? {} : { seat }) };
}

/** O assento livre virado para a coisa, mais perto de quem joga: a cadeira da mesinha da copa
 * (ADR-0082). Os outros avatares ocupam o tile deles. */
function seatFor(state: ObserverState, thing: string): Tile | undefined {
  const spot = state.entities[thing]?.position;
  const me = state.entities[avatarId()]?.position;
  if (art === undefined || spot === undefined || me === undefined) {
    return undefined;
  }
  const taken = Object.entries(state.entities)
    .filter(([id, e]) => id !== avatarId() && e?.kind === "avatar" && e.position !== undefined)
    .map(([, e]) => ({ x: e?.position?.x ?? -1, y: e?.position?.y ?? -1 }));
  return seatFacing(art.manifest, state.entities, spot, me, taken);
}

/** Com o shift, o passo entra no fim da fila; sem, substitui a fila. Andar sem o shift vai na hora,
 * como o clique esquerdo: troca o trajeto em andamento. */
function act(step: Step, queued: boolean): void {
  if (!queued) {
    // Sem o shift, o passo novo troca a fila: quem joga é avisado de quantos passos saíram.
    const replaced = queue.list;
    queue.clear();
    if (replaced.length > 0) {
      say([replacedText(replaced.length), keptText(replaced)].filter((part) => part !== undefined).join(". "));
    }
    if (step.proposal.action === "move") {
      connection.send(PROPOSE, { ...step.proposal });
      return;
    }
  }
  queue.push(step);
}

/** Esvazia a fila sem alarde, a não ser que um pedido escrito saia junto. */
function dropQueue(): void {
  const kept = keptText(queue.list);
  queue.clear();
  if (kept !== undefined) {
    say(kept);
  }
}

function walkStep(state: ObserverState, tile: Tile): Step {
  return { label: `Andar até (${String(tile.x)}, ${String(tile.y)})`, proposal: walkTo(state, avatarId(), tile.x, tile.y) };
}

function renderQueue(): void {
  if (queue.version === shownQueue) {
    return;
  }
  shownQueue = queue.version;
  queueBox.hidden = queue.list.length === 0;
  queueBox.replaceChildren(
    el("strong", {}, "Fila"),
    el("ol", {}, ...queue.list.map((step) => el("li", {}, step.label))),
    el("span", { className: "hint" }, "Esc esvazia"),
  );
}

/** Onde o avatar aparece na tela agora (o trajeto interpolado, arredondado ao tile). */
function avatarTile(state: ObserverState): { x: number; y: number } | undefined {
  // Onde a tela o desenhou no último quadro, sem andar nada (a tela é quem anda o desenho).
  const at = map.motion.drawn(avatarId()) ?? state.entities[avatarId()]?.position;
  return at === undefined ? undefined : { x: Math.round(at.x), y: Math.round(at.y) };
}

// O computador do dev na sala (briefing-tela-3.md, §1): o clique abre a tela dele, com o gerente
// assumido ou não; o computador não é chão, e andar até ele continua pelo menu.
const SCREEN_ACTION = "ver_tela"; // só da tela: o menu não manda isto ao kernel
const screenHover = el("div", { className: "retro-screen-hover" });
screenHover.hidden = true;
world.append(screenHover);

function screenOf(state: ObserverState, tile: Tile): string | undefined {
  return retro.isMounted ? screenAt(state, art?.manifest.kinds, tile.x, tile.y) : undefined;
}

/** O contorno amarelo sobre o monitor da mesa, quando o mouse passa pelo computador do dev. */
function hoverScreen(dev: string | undefined, tile: Tile | undefined, state: ObserverState | undefined): void {
  const at = dev === undefined || tile === undefined || state === undefined ? undefined : devDesks(state, art?.manifest.kinds).find((desk) => desk.owner === dev);
  const center = at === undefined ? undefined : map.clientOf?.(at.x, at.y - 1);
  const next = at === undefined ? undefined : map.clientOf?.(at.x + 1, at.y - 1);
  if (dev === undefined || center === undefined || next === undefined) {
    screenHover.hidden = true;
    map.element.title = "";
    map.element.classList.remove("over-screen");
    return;
  }
  const tilePx = next.x - center.x; // um tile na tela, pela câmera e pela escala da sala
  const box = world.getBoundingClientRect();
  screenHover.style.left = `${String(center.x - box.left - tilePx * 0.62)}px`;
  screenHover.style.top = `${String(center.y - box.top - tilePx * 0.5)}px`;
  screenHover.style.width = `${String(tilePx * 1.24)}px`;
  screenHover.style.height = `${String(tilePx * 0.95)}px`;
  screenHover.hidden = false;
  const name = state?.entities[dev]?.display_name ?? castName(dev);
  map.element.title = `Ver a tela ${ofName(dev, name)}`;
  map.element.classList.add("over-screen");
}

map.element.addEventListener("pointermove", (event) => {
  const state = store.state;
  const tile = map.tileAt(event.clientX, event.clientY);
  hoverScreen(state === undefined || tile === undefined ? undefined : screenOf(state, tile), tile, state);
});
map.element.addEventListener("pointerleave", () => { hoverScreen(undefined, undefined, undefined); });

map.element.addEventListener("click", (event) => {
  menu.close();
  const state = store.state;
  const tile = map.tileAt(event.clientX, event.clientY);
  if (state === undefined || tile === undefined) {
    return;
  }
  const dev = screenOf(state, tile);
  if (dev !== undefined) {
    devScreen.open(dev, state, shownTick);
    return;
  }
  if (hasFos(state) && onMachine(state, tile.x, tile.y)) {
    openFos(); // ver o acervo não é jogar: não pede o gerente
    return;
  }
  if (!inControl(state, avatarId(), me())) {
    say(`Assuma o controle de ${avatarName(state)} para jogar.`);
    return;
  }
  hold = undefined;
  act(walkStep(state, tile), event.shiftKey);
});

map.element.addEventListener("contextmenu", (event) => {
  event.preventDefault();
  contextAt(event, event.shiftKey);
});
// No toque, o dedo parado por meio segundo é o botão direito (o M33, a parte 3).
listenLongPress(map.element, (press) => {
  contextAt(press, false);
});

/** O botão direito, ou o toque longo, num ponto do mapa. */
function contextAt(event: Press, queued: boolean): void {
  const state = store.state;
  const tile = map.tileAt(event.clientX, event.clientY);
  if (state === undefined || tile === undefined) {
    return;
  }
  const dev = screenOf(state, tile);
  if (dev !== undefined && !inControl(state, avatarId(), me())) {
    // Sem o gerente, o computador do dev ainda abre a tela pelo menu: ver não é jogar.
    const desk = deskOf(state, dev);
    menu.open(
      event.pageX,
      event.pageY,
      state.entities[desk ?? ""]?.display_name ?? "O computador do dev",
      [screenEntry(dev)],
      () => {
        devScreen.open(dev, state, shownTick);
      },
      menuExtras(state, desk),
    );
    return;
  }
  if (!inControl(state, avatarId(), me())) {
    say(`Assuma o controle de ${avatarName(state)} para jogar.`);
    return;
  }
  openMenu(state, tile, event.pageX, event.pageY, queued);
}

/** O menu do clique direito: o do avatar, o da coisa no tile, o do terreno vazio, ou só andar. */
function openMenu(state: ObserverState, tile: Tile, pageX: number, pageY: number, queued: boolean): void {
  const me = avatarTile(state);
  const mine = me?.x === tile.x && me.y === tile.y;
  // O tile do próprio avatar nunca está sob a nuvem: logo depois de abrir a tela, a névoa ainda não
  // olhou em volta, e o E andava até onde ele já estava.
  if (!mine && map.sight?.(tile.x, tile.y) === "unseen") {
    act(walkStep(state, tile), queued); // sob a nuvem não há menu: o jogador não sabe o que tem lá
    return;
  }
  const screen = mine ? undefined : screenOf(state, tile);
  const clicked = mine ? "self" : (thingAt(state, tile.x, tile.y) ?? (screen === undefined ? undefined : deskOf(state, screen)));
  const choose = (entry: MenuEntry, chosen: Record<string, string | number>, shift?: boolean): void => {
    if (entry.action === SCREEN_ACTION && screen !== undefined) {
      devScreen.open(screen, state, shownTick); // só da tela, não é uma proposta
      return;
    }
    act(stepFor(state, entry, chosen), queued || shift === true);
  };
  const suffix = queued ? " · entra na fila" : "";
  if (clicked === undefined) {
    const entries = tileMenu(state, avatarId(), tile, grid === undefined ? "" : terrainAt(grid, tile.x, tile.y));
    if (entries.length === 0) {
      act(walkStep(state, tile), queued); // chão sem ação: só andar
      return;
    }
    menu.open(pageX, pageY, `(${String(tile.x)}, ${String(tile.y)})${suffix}`, entries, choose, menuExtras(state, undefined));
    return;
  }
  // Em cima de uma coisa (o canteiro), o clique cai no avatar: o menu junta as ações dela às dele
  // (achado do usuário no mapa d: não havia como regar o canteiro em que se está).
  const under = clicked === "self" ? thingAt(state, tile.x, tile.y) : undefined;
  const thing = under ?? (clicked === "self" ? undefined : clicked);
  const self = `${state.entities[avatarId()]?.display_name ?? avatarId()} (você)`;
  const title = [thing === undefined ? undefined : (state.entities[thing]?.display_name ?? thing), clicked === "self" ? self : undefined]
    .filter((part) => part !== undefined)
    .join(" · ");
  const entries = [
    ...(screen === undefined ? [] : [screenEntry(screen)]),
    ...(thing === undefined ? [] : menuFor(state, avatarId(), thing)),
    ...(clicked === "self" ? menuFor(state, avatarId(), "self") : []),
  ];
  const contents = thing === undefined ? undefined : contentsOf(state, thing);
  const touch = matchMedia("(pointer: coarse)").matches;
  menu.open(pageX, pageY, `${title}${suffix}`, entries, choose, {
    ...menuExtras(state, thing),
    ...(contents === undefined ? {} : { contents }),
    ...(clicked === "self" ? { empty: selfHint(touch) } : {}),
    icon: (item) => icons.url(item),
    portrait: (option) => portraitOf(option),
  });
}

// O contorno da coisa clicada, enquanto o menu do escritório está aberto (briefing-tela-4.md, §2).
const menuTarget = el("div", { className: "retro-menu-target" });
menuTarget.hidden = true;
document.body.append(menuTarget);

/** O que o menu do escritório precisa da tela: a arte dos ícones, a tela do monitor de onde ele
 * não sai e o contorno da coisa clicada, apagado quando ele fecha. */
function menuExtras(state: ObserverState, thing: string | undefined): MenuExtras {
  if (!retro.isMounted) {
    return {};
  }
  const screen = world.parentElement?.getBoundingClientRect();
  const box = thing === undefined ? undefined : spriteBox(state, thing);
  if (box !== undefined) {
    menuTarget.style.left = `${String(box.left)}px`;
    menuTarget.style.top = `${String(box.top)}px`;
    menuTarget.style.width = `${String(box.width)}px`;
    menuTarget.style.height = `${String(box.height)}px`;
    menuTarget.hidden = false;
  }
  return {
    ...(art === undefined ? {} : { art: art.manifest }),
    ...(screen === undefined
      ? {}
      : { bounds: { left: screen.left + scrollX, top: screen.top + scrollY, right: screen.right + scrollX, bottom: screen.bottom + scrollY } }),
    onClose: () => { menuTarget.hidden = true; },
  };
}

/** O retângulo do desenho de uma coisa na página: a folha dela, presa pelo pé no tile (como o
 * Phaser a desenha), na escala da sala. */
function spriteBox(state: ObserverState, id: string): { left: number; top: number; width: number; height: number } | undefined {
  const entity = state.entities[id];
  const at = entity?.position;
  const kind = entity === undefined ? undefined : art?.manifest.kinds?.[entity.kind];
  const sheet = kind?.sheet === undefined ? undefined : art?.manifest.sheets?.[kind.sheet];
  const center = at === undefined ? undefined : map.clientOf?.(at.x, at.y);
  const next = at === undefined ? undefined : map.clientOf?.(at.x + 1, at.y);
  if (center === undefined || next === undefined) {
    return undefined;
  }
  const scale = (next.x - center.x) / 32; // pixels da página por pixel da arte
  const width = (sheet?.frame_width ?? 32) * scale;
  const height = (sheet?.frame_height ?? 32) * scale;
  const footX = center.x + (kind?.dx ?? 0) * scale;
  const footY = center.y + (16 + (kind?.dy ?? 0)) * scale;
  return { left: footX - width / 2 + scrollX, top: footY - height + scrollY, width, height };
}

/** A entrada "Ver a tela" do menu do computador do dev: só da tela. */
function screenEntry(dev: string): MenuEntry {
  return { action: SCREEN_ACTION, label: "Ver a tela", target: dev, params: [], ready: true };
}

/** A mesa com a oficina de um dev. */
function deskOf(state: ObserverState, dev: string): string | undefined {
  return devDesks(state, art?.manifest.kinds).find((desk) => desk.owner === dev)?.id;
}

// ---------------------------------------------------------------- o teclado (ADR-0068)

const STEPS: Readonly<Record<string, readonly [number, number]>> = {
  ArrowUp: [0, -1],
  ArrowDown: [0, 1],
  ArrowLeft: [-1, 0],
  ArrowRight: [1, 0],
  w: [0, -1],
  s: [0, 1],
  a: [-1, 0],
  d: [1, 0],
};

/** Segurar uma seta anda neste ritmo, em tiles por segundo real (achado do usuário no mapa d: um
 * passo por toque esperava um tick do mundo para começar). O kernel aceita cada trecho só no tick
 * seguinte, então o destino vai adiante do desenho o que o avatar anda num tick (`lead`), e o
 * desenho, nesse ritmo, segue sem parar. Soltar a seta para no tile logo à frente. Num mundo com
 * passo de tela (o escritório, ADR-0079), o ritmo é o dele: andando a 6 contra os 4 do kernel, o
 * desenho alcançava o kernel e parava, aos trancos (achado do usuário a 1×, ADR-0081). */
const HOLD_TILES_PER_SECOND = 6;
/** Quanto tempo real a parada leva para chegar ao kernel e o desenho atrás dele: a soltura mira
 * onde o kernel vai estar depois disso, e não onde ele aparece agora (ADR-0081). */
const RELEASE_LATENCY_S = 0.2;

function holdPace(state: ObserverState): number {
  return state.session?.screen_tiles_per_second ?? HOLD_TILES_PER_SECOND;
}
/** De quanto em quanto tempo um trecho novo vai ao kernel, enquanto a seta está segurada. */
const HOLD_SEND_MS = 200;
/** Depois de soltar, por quanto tempo uma recusa de andar ainda é da caminhada do teclado. */
const HOLD_GRACE_MS = 1500;

interface Hold {
  readonly key: string;
  readonly delta: readonly [number, number];
  readonly from: Tile;
  readonly since: number;
  readonly pace: number;
  sent?: Tile;
  sentAt: number;
}

let hold: Hold | undefined;
let heldUntil = 0;
let paced = false;

function holding(): boolean {
  return hold !== undefined || performance.now() < heldUntil;
}

function sendMove(target: Tile): void {
  dropQueue();
  connection.send(PROPOSE, { avatar_id: avatarId(), action: "move", params: { target: { x: target.x, y: target.y } } });
}

/** Quantos tiles o avatar anda num tick do mundo, no ritmo do teclado: o quanto o destino vai
 * adiante do desenho. */
function lead(state: ObserverState, pace: number): number {
  const scale = state.clock.scale ?? 72;
  const tick = tickSeconds(state.session) / Math.max(1, scale);
  return Math.ceil(pace * tick) + 1;
}

function startHold(state: ObserverState, key: string, delta: readonly [number, number]): void {
  const from = avatarTile(state);
  if (from === undefined) {
    return;
  }
  const pace = holdPace(state);
  hold = { key, delta, from, since: performance.now(), pace, sentAt: 0 };
  map.motion.pace(avatarId(), pace);
  paced = true;
  steerHold(state, performance.now());
}

/** A cada quadro: estende o destino da seta segurada e o manda ao kernel, se mudou. */
function steerHold(state: ObserverState, now: number): void {
  if (hold === undefined || now - hold.sentAt < HOLD_SEND_MS) {
    return;
  }
  const walked = Math.floor(((now - hold.since) / 1000) * hold.pace);
  const target = holdTarget(state, hold.from, hold.delta, 1 + walked + lead(state, hold.pace));
  if (target.x === hold.from.x && target.y === hold.from.y) {
    return; // a cerca logo à frente: nada a mandar
  }
  if (hold.sent?.x !== target.x || hold.sent.y !== target.y) {
    sendMove(target);
    hold.sent = target;
    hold.sentAt = now;
  }
}

/** Soltou a seta: para no tile logo à frente de onde o avatar aparece, se o destino mandado está
 * além dele. */
function releaseHold(): void {
  const state = store.state;
  const released = hold;
  hold = undefined;
  heldUntil = performance.now() + HOLD_GRACE_MS;
  if (state === undefined || released?.sent === undefined) {
    return;
  }
  const me = avatarTile(state);
  if (me === undefined) {
    return;
  }
  const [dx, dy] = released.delta;
  const along = (t: Tile): number => (t.x - released.from.x) * dx + (t.y - released.from.y) * dy;
  // Nunca antes do tile em que o kernel vai estar entrando quando a parada chegar: depois do atraso
  // da rede, no tick seguinte. O passo começado termina (ADR-0079), e parar atrás dele faria o
  // avatar voltar. Com a tela lenta (a aba em segundo plano), o desenho fica para trás do kernel,
  // e o tile à frente do desenho ficava tiles atrás dele. A 1×, com o tick de 250 ms, a parada
  // sem o atraso chegava com o kernel um tile além, e ele voltava (ADR-0081).
  const motion = state.motion[avatarId()];
  const tickReal = tickSeconds(state.session) / Math.max(1, state.clock.scale ?? 72);
  const applied = Math.floor(shownTick + RELEASE_LATENCY_S / tickReal) + 1;
  const kernel =
    motion === undefined
      ? state.entities[avatarId()]?.position
      : motion.path[Math.min(motion.path.length - 1, Math.ceil(stepsAt(motion, applied) - 1e-9))];
  const ahead = holdTarget(state, me, released.delta, 1);
  const stop = kernel !== undefined && along(kernel) > along(ahead) ? { x: kernel.x, y: kernel.y } : ahead;
  if (along(released.sent) > along(stop)) {
    sendMove(stop);
    map.motion.limit(avatarId(), stop, HOLD_GRACE_MS); // o desenho não passa da parada (ADR-0081)
  }
}

document.addEventListener("keyup", (event) => {
  const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
  if (hold?.key === key) {
    releaseHold();
  }
});
window.addEventListener("blur", () => {
  if (hold !== undefined) {
    releaseHold();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.target instanceof Element && event.target.closest("input, select, textarea") !== null) {
    return;
  }
  if (event.metaKey || event.ctrlKey || event.altKey) {
    return;
  }
  const key = event.key.length === 1 ? event.key.toLowerCase() : event.key;
  if (key === " ") {
    if (event.target instanceof Element && event.target.closest("button, summary") !== null) {
      return; // o Espaço é do botão com o foco
    }
    event.preventDefault();
    map.recenter?.();
    return;
  }
  if (key === "?") {
    help.show();
    return;
  }
  if (key === "o" && hasFos(store.state)) {
    openFos("perguntar"); // perguntar sem ir até a sala; quem não pergunta abre a seção que vê
    return;
  }
  if (key === "p" && store.state !== undefined && playerClock()) {
    togglePause(store.state);
    return;
  }
  if (key === "c" && retro.isMounted) {
    retro.openTalk(!retro.isTalkOpen);
    return;
  }
  if (key === "f" && retro.isMounted) {
    event.preventDefault();
    openSpeak();
    return;
  }
  if (key === "Escape") {
    // Uma coisa por vez: o menu (que já fechou, no ouvinte dele), a caixa, a conversa e a fila.
    if (event.defaultPrevented) {
      return;
    }
    if (speakBox.isOpen) {
      speakBox.close();
      return;
    }
    if (retro.isTalkOpen) {
      retro.openTalk(false);
      return;
    }
    if (leaving?.released === false) {
      leaving = undefined;
      dirty = true;
      say("Você ficou com o gerente.");
      return;
    }
    const kept = keptText(queue.list);
    if (queue.clear()) {
      say(["A fila foi esvaziada.", kept].filter((part) => part !== undefined).join(" "));
    }
    return;
  }
  const state = store.state;
  if (state === undefined || run !== null || !inControl(state, avatarId(), me())) {
    return;
  }
  const delta = STEPS[key];
  if (delta !== undefined) {
    event.preventDefault();
    if (!event.repeat && hold?.key !== key) {
      startHold(state, key, delta); // a repetição do sistema não conta: o quadro estende a caminhada
    }
    return;
  }
  if (key === "e") {
    const me = avatarTile(state);
    const at = me === undefined ? undefined : map.clientOf?.(me.x, me.y);
    if (me !== undefined && at !== undefined) {
      openMenu(state, me, at.x + window.scrollX, at.y + window.scrollY, event.shiftKey);
    }
  }
});

// ---------------------------------------------------------------- quadros

function frame(now: number): void {
  const state = store.state;
  if (state !== undefined) {
    const tick = clock.at(state, now, isLive(state, store.status === "open"));
    shownTick = tick;
    map.draw(state, tick);
    renderControl(state);
    renderRetro(state);
    followSpeak(state);
    if (hold !== undefined) {
      steerHold(state, now);
    } else if (paced && !holding() && state.actions[avatarId()] === undefined) {
      map.motion.pace(avatarId(), undefined); // a caminhada do teclado acabou: o desenho volta a seguir o kernel
      paced = false;
    }
    if (approving !== undefined) {
      if (inControl(state, avatarId(), me())) {
        officeStep("Aprovar o plano", "approve_plan", { target: approving.project });
        approving = undefined;
      } else if (now > approving.until) {
        approving = undefined;
        say("O gerente não ficou com você: o plano não foi aprovado.");
      }
    }
    if (run === null && inControl(state, avatarId(), me())) {
      const next = queue.next(state, avatarId());
      if (next !== undefined) {
        connection.send(PROPOSE, { ...next });
      }
    } else if (queue.list.length > 0) {
      dropQueue(); // sem o controle, a fila não vale
    }
    renderQueue();
    if (!queueBox.hidden || !notice.hidden) {
      alignFoot();
    }
    const shownClock = clockText(state, tick);
    const panelDue = (dirty || now - lastPanel > 1000) && now - lastPanel >= PANEL_EVERY_MS;
    if (panelDue || shownClock !== lastClock) {
      // O HUD acompanha cada minuto mostrado; o painel do operador, só as mudanças de estado.
      portrait.setBadge(progressOf(state, avatarId(), tick)?.label ?? "");
      renderHud(hud, state, tick, avatarId(), store.status, portrait.element, (item) => icons.url(item), store.welcome?.build);
      lastClock = shownClock;
    }
    if (store.status === "open") {
      stepLeaving(state, now);
    }
    if (panelDue) {
      officeAside.hidden = !inOffice(state);
      if (!officeAside.hidden) {
        office.render(state, run === null && inControl(state, avatarId(), me()), ticketsUnderway(state), store.timeline);
      }
      if (retro.isMounted) {
        shownProject = projectOf(state);
        board.render({ state, tickets: ticketsOf(state), ghosts: ghostsOf(queue.list, state, avatarId()), project: shownProject, timeline: store.timeline, tick: shownTick, manager: inControl(state, avatarId(), me()), guest: store.welcome?.person?.role === "guest" });
        clipboard.update(clipboardContext(state));
        if (project.isOpen) {
          project.update(projectContext(state));
        }
        if (task.isOpen) {
          task.update(state, store.timeline);
        }
        devScreen.update(state, shownTick);
        const lines = linesOf(talkLog, state, avatarId(), state.session?.labels ?? []);
        const manager = run === null && store.status === "open" && inControl(state, avatarId(), me());
        const notes = notesOf(talkLog.events, state, readNotes()?.set ?? new Set<string>());
        const hands = openHands(state);
        raised.render({ state, hands, manager, notes, tick: shownTick });
        const quiet = hidesTalk(raised.openHand?.question, hands.length + notes.length);
        const seen = seenTalk();
        if (seen?.id === undefined) {
          seen?.see(lines); // a primeira visita a este mundo: nada do que já foi dito é novo
        }
        const unread = unreadOf(lines, seen?.id ?? "");
        const reading = retro.isTalkOpen && !quiet;
        if (reading && !talkReading) {
          talk.opened(unread.first);
        }
        talkReading = reading;
        if (reading) {
          seen?.see(lines);
        }
        talkCounts = { hands: hands.length, waiting: manager, notes: notes.length, speeches: reading ? 0 : unread.count };
        talk.render({ manager, lines, people: peopleOf(state, avatarId()), quiet, unread: unread.count });
        if (speakBox.isOpen) {
          speakBox.update(speakInput(state));
        }
      }
      panel?.render(state, avatarId(), store.welcome?.commands ?? [], store.timeline, store.lastReply);
      dirty = false;
      lastPanel = now;
    }
  } else {
    hud.replaceChildren(el("p", {}, store.status === "closed" ? "sem conexão com o gateway…" : "conectando ao gateway…"));
  }
  if (!notice.hidden && now > noticeUntil) {
    notice.hidden = true;
  }
  renderBanner();
  requestAnimationFrame(frame);
}

notice.hidden = true;
queueBox.hidden = true;
connection.open();
void loadArt().then((loaded) => {
  art = loaded;
  void loadLocale(loaded.layers).then(() => {
    lastClock = ""; // os nomes chegaram: o HUD se redesenha no próximo quadro
    // E o que já se desenhou sem eles ("O Lívia pergunta") se refaz.
    faces.setArt(loaded.manifest);
    board.setArt(loaded.manifest);
    retro.setArt(loaded.manifest);
  });
  map.setArt(loaded.manifest);
  retro.setArt(loaded.manifest);
  devScreen.setArt(loaded.manifest);
  fos.setArt(loaded.manifest);
  board.setArt(loaded.manifest);
  faces.setArt(loaded.manifest);
  icons.setArt(loaded.manifest);
  portrait.setArt(loaded.manifest, avatarId());
});
requestAnimationFrame(frame);
