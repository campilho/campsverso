/** A moldura retrô do escritório (docs/design/briefing-tela.md, a fase 1 do plano): a barra de
 * cima, o monitor com a sala, a barra de baixo com o relógio, as pessoas e os comandos, e a coluna
 * da direita. A moldura não decide nada: cada botão chama uma ação que vira proposta, como hoje.
 *
 * Três arranjos das mesmas peças: o monitor maior, a partir de 1180 px (briefing-tela-2.md, §6;
 * ADR-0092), com a sala escalada e o painel embaixo da tela; o iPad, com a barra de baixo; e o
 * celular (§4), com a faixa, as abas e a barra de ação.
 *
 * Ela entra só no escritório. A tela monta a página de sempre e, quando o estado diz que é o
 * escritório, a moldura reorganiza as mesmas peças (o mapa, a fila, o painel do quadro) dentro
 * dela. A fazenda, a arena e o assistir não mudam. */
import type { EnvelopeV1, ObserverState } from "@campsverso/contracts";

import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";
import { articleOf, ofName, theName } from "../locale.ts";
import { summonsOf } from "../panels/office.ts";
import { Portrait } from "../panels/portrait.ts";
import { FosPortrait } from "./fosportrait.ts";
import { actionIcon } from "./icons.ts";
import { BIG, ROOM, roomLayout, SHRINK, shrinkSteps, type Shrink } from "./layout.ts";
import { segmentsBar } from "./bits.ts";
import type { Chip, ClockView, Light } from "./model.ts";
import type { ProjectChip } from "./mural.ts";
import type { Seat } from "../play.ts";
import { SevenSeg } from "./sevenseg.ts";

export interface FrameActions {
  assume(): void;
  /** Soltar o gerente: ele vai até a porta, e a tela o devolve (o `leave()` de hoje). */
  release(): void;
  /** Tomar o gerente de outra pessoa: só o proprietário (o M33, ADR-0104). */
  take(): void;
  write(): void;
  /** A janela do projeto (o M35, ADR-0106): todos a abrem; só o proprietário mexe. */
  project(): void;
  summon(devId: string): void;
  dismiss(devId: string): void;
  help(): void;
  about(): void;
  /** A câmera do celular: a sala inteira, ou seguindo o gerente (§4). */
  camera(mode: Camera): void;
  /** A tela do dev: a sessão dele na oficina (ADR-0089). */
  screen(devId: string): void;
  ficha(id: string, name: string): void;
  /** A janela do FOS 9000 (o M36, ADR-0107). */
  fos(): void;
}

export type Camera = "sala" | "seguir" | "livre";
type Tab = "quadro" | "conversa" | "pessoas";
type Arrangement = "grande" | "ipad" | "celular";

interface Summon {
  readonly id: string;
  readonly name: string;
  readonly summoned: boolean;
}

/** O celular (§4): abaixo de 760 px, a barra de baixo se desfaz na faixa, nas abas e na barra de ação. */
export const PHONE = "(max-width: 759px)";

export interface FrameInput {
  readonly state: ObserverState;
  /** Os fatos recentes: a convocação do dev que a visão do jogador não vê. */
  readonly timeline: readonly EnvelopeV1[];
  readonly light: Light;
  readonly clock: ClockView;
  readonly live: string;
  readonly chips: readonly Chip[];
  /** O gerente está com quem joga. */
  readonly mine: boolean;
  /** O assento do gerente: desta tela, livre ou com outra pessoa (o M33, ADR-0104). */
  readonly seat: Seat;
  /** O papel desta tela assume (o convidado só assiste) e toma (só o proprietário)? */
  readonly mayAssume: boolean;
  readonly mayTake: boolean;
  readonly connected: boolean;
  /** O texto de dica da vez, que vai no `title` do "?". */
  readonly hint: string;
  /** Os botões do relógio do sandbox, feitos só quando a chave muda; nenhum no escritório vivo. */
  readonly clockButtons: () => readonly HTMLElement[];
  readonly clockKey: string;
  /** As contagens das abas do celular: os pedidos e as falas. */
  readonly counts: { readonly tickets: number; readonly talk: number };
  readonly camera: Camera;
  /** A sala é maior que a tela: os botões da câmera aparecem também no computador e no tablet. */
  readonly scrolls: boolean;
  /** A máquina do FOS 9000, num mundo com o acervo: o estado, a frase e o que espera a revisão. */
  readonly fos: { readonly state: string; readonly line: string; readonly waiting: number } | undefined;
  /** O projeto que está na tela, no chip do alto (o M37, ADR-0108). */
  readonly project?: ProjectChip | undefined;
}

const TELA = "/tela";
/** O retrato do chip: o busto de 40 x 40 em 1x (briefing-tela-2.md, §2). */
const FACE_PX = 40;

function pressed(node: HTMLElement, on: boolean): void {
  node.setAttribute("aria-pressed", on ? "true" : "false");
}

function button(text: string, className: string, onClick: () => void, enabled = true): HTMLButtonElement {
  const node = el("button", { className }, text);
  node.type = "button";
  node.disabled = !enabled;
  node.addEventListener("click", onClick);
  return node;
}

/** O "+N" no canto do rosto do primeiro robô, com os nomes dos outros no `title`: só aparece no
 * degrau `bench`, quando os outros robôs saem da linha. */
export function benchMore(others: readonly Chip[]): HTMLElement {
  const names = new Intl.ListFormat("pt-BR", { type: "conjunction" }).format(others.map((chip) => chip.name));
  const label = others.length === 1 ? `Mais um robô: ${names}` : `Mais ${String(others.length)} robôs: ${names}`;
  const badge = el("span", { className: "retro-bench-more", title: label }, `+${String(others.length)}`);
  badge.setAttribute("aria-label", label);
  return badge;
}

export class RetroFrame {
  readonly top: HTMLElement;
  readonly main: HTMLElement;
  private readonly lightDot: HTMLElement;
  private readonly screen: HTMLElement;
  private readonly footClock: HTMLElement;
  private readonly helpButton: HTMLButtonElement;
  private readonly cameraBox: HTMLElement;
  private readonly barClock = new SevenSeg(2);
  private readonly barClockBox: HTMLElement;
  private readonly day: HTMLElement;
  private readonly liveLine: HTMLElement;
  private readonly people: HTMLElement;
  private readonly commands: HTMLElement;
  private readonly right: HTMLElement;
  private readonly drawer: HTMLElement;
  private readonly drawerBody = el("div", { className: "retro-drawer-body" });
  private readonly portraits = new Map<string, Portrait>();
  private art: ArtManifest | undefined;
  private mounted = false;
  private shownChips = "";
  private shownCommands = "";
  private shownClock = "";
  // As peças do monitor maior (ADR-0092): o painel embaixo da tela, com o relógio, as pessoas, o "?"
  // e o "Assumir"; o "Escrever pedido" vai para o cabeçalho do quadro, e o relógio do sandbox, para a
  // barra de cima.
  private readonly big = matchMedia(BIG);
  private readonly panel = el("div", { className: "retro-panel" });
  private readonly panelClock = new SevenSeg(2);
  private readonly panelDate = el("span", {});
  private readonly panelPeriod = el("span", {});
  private readonly panelClockBox: HTMLElement;
  private readonly takeSlot = el("div", { className: "retro-panel-take" });
  private readonly topClock = el("div", { className: "retro-top-clock" });
  /** O chip do projeto na barra de cima: o título, as tarefas feitas e o gasto. */
  private readonly projectChip = button("", "retro-top-project", () => { this.actions.project(); });
  private shownProject = "";
  private writeSlot: HTMLElement | undefined;
  /** O botão de convocar ou dispensar de cada dev (ADR-0093): no chip dele, ou ao lado do "Assumir". */
  private readonly fosFace = new FosPortrait();
  private readonly fosBadge = el("span", { className: "fos-badge" });
  private readonly fosChip: HTMLButtonElement;
  private summonButtons = new Map<string, HTMLButtonElement>();
  private last: FrameInput | undefined;
  // As peças do celular (§4): a faixa, as abas, o painel das pessoas e a barra de ação.
  private readonly cameraButtons: Record<"sala" | "seguir", HTMLButtonElement>;
  private readonly onAir: HTMLElement;
  private room: number = ROOM.width; // a largura da sala, em pixels de 1x
  private readonly stripClock = new SevenSeg(1);
  private readonly stripDay = el("span", { className: "retro-strip-day" });
  private readonly stripLive = el("span", { className: "retro-strip-live" });
  private readonly tabs = el("div", { className: "retro-phone-tabs" });
  private readonly tabButtons = new Map<Tab, HTMLButtonElement>();
  private tab: Tab = "quadro";
  private readonly peoplePanel = el("section", { className: "retro-people-panel" });
  private readonly bar: HTMLElement;
  private readonly actionBar = el("div", { className: "retro-actionbar" });
  readonly minimapSlot = el("div", { className: "retro-minimap-slot" });
  private readonly phone = matchMedia(PHONE);
  private readonly view: "player" | "operator";
  private readonly debug: boolean;
  private readonly actions: FrameActions;

  constructor(view: "player" | "operator", debug: boolean, actions: FrameActions) {
    this.view = view;
    this.debug = debug;
    this.actions = actions;
    const icon = el("img", { className: "retro-icon" });
    icon.src = `${TELA}/icone.png`;
    icon.alt = "";
    const iconButton = button("", "retro-icon-button", () => { this.actions.about(); });
    iconButton.append(icon);
    iconButton.setAttribute("aria-haspopup", "dialog");
    iconButton.setAttribute("aria-label", "Sobre o Campsverso");
    this.lightDot = el("span", { className: "retro-light verde" });
    this.lightDot.setAttribute("role", "img");
    const player = button("Jogador", "", () => { this.go("player"); });
    const operator = button("Operador", "", () => { this.go("operator"); });
    pressed(player, view === "player");
    pressed(operator, view === "operator");
    this.top = el(
      "header",
      { className: "retro-top" },
      iconButton,
      el("span", { className: "retro-name" }, "Campsverso"),
      this.lightDot,
      this.projectChip,
      this.topClock,
      el("div", { className: "retro-views", title: "A visão do jogador ou a do operador" }, player, operator),
    );

    this.screen = el(
      "div",
      { className: "retro-screen" },
      el("span", { className: "retro-follow-tag" }, "seguindo o gerente"),
      this.minimapSlot,
    );
    const sala = button("sala", "", () => { this.actions.camera("sala"); });
    const seguir = button("seguir", "", () => { this.actions.camera("seguir"); });
    this.cameraButtons = { sala, seguir };
    const camera = (this.cameraBox = el("div", { className: "retro-camera" }, sala, seguir));
    camera.setAttribute("aria-label", "A câmera");
    this.helpButton = button("?", "retro-help", () => { this.actions.help(); });
    this.helpButton.setAttribute("aria-label", "Os comandos");
    this.footClock = el("div", { className: "retro-foot-clock" });
    this.fosChip = button("", "fos-chip", () => { this.actions.fos(); });
    this.fosChip.append(this.fosFace.element, this.fosBadge);
    this.fosChip.hidden = true;
    this.panelClockBox = el(
      "div",
      { className: "retro-panel-clock" },
      this.panelClock.element,
      el("div", { className: "retro-panel-day" }, this.panelDate, this.panelPeriod),
    );
    this.onAir = el("span", { className: "retro-onair" }, el("i", { className: "dot" }), "ao vivo");
    const monitor = el(
      "section",
      { className: "retro-monitor" },
      this.screen,
      el(
        "div",
        { className: "retro-monitor-foot" },
        el("span", { className: "retro-brand" }, "CAMPSVERSO"),
        el("span", { className: "retro-slots" }, el("i"), el("i"), el("i"), el("i"), el("i")),
        this.footClock,
        camera,
        this.helpButton,
        this.onAir,
      ),
      this.panel,
    );

    this.day = el("div", { className: "retro-day" });
    this.liveLine = el("div", { className: "retro-live" });
    this.barClockBox = el("div", { className: "retro-clock" }, this.barClock.element, this.day, this.liveLine);
    this.people = el("ul", { className: "retro-people" });
    this.people.setAttribute("aria-label", "Quem está no escritório");
    this.commands = el("div", { className: "retro-commands" });
    const bar = (this.bar = el(
      "section",
      { className: "retro-bar" },
      this.barClockBox,
      this.people,
      this.commands,
    ));

    const strip = el("div", { className: "retro-strip" }, this.stripClock.element, this.stripDay, this.stripLive);
    this.tabs.setAttribute("role", "tablist");
    this.tabs.setAttribute("aria-label", "O que mostrar");
    for (const id of ["quadro", "conversa", "pessoas"] as const) {
      const tab = button("", "retro-phone-tab", () => { this.select(id); });
      tab.setAttribute("role", "tab");
      tab.setAttribute("aria-controls", `retro-panel-${id}`);
      this.tabButtons.set(id, tab);
      this.tabs.append(tab);
    }
    this.peoplePanel.id = "retro-panel-pessoas";
    this.peoplePanel.dataset.panel = "pessoas";

    this.right = el("div", { className: "retro-right" });
    // A gaveta do operador (§3.8): cobre a coluna da direita, como a Central de Notificações; o "×"
    // é o mesmo que "Jogador".
    const closeDrawer = button("×", "retro-drawer-close", () => { this.go("player"); });
    closeDrawer.setAttribute("aria-label", "Fechar o painel do operador");
    this.drawer = el("section", { className: "retro-drawer" }, closeDrawer, this.drawerBody);
    this.drawer.setAttribute("aria-label", "Painel do operador");
    this.drawer.setAttribute("aria-hidden", "true");
    this.main = el(
      "main",
      { className: "retro-main" },
      el("div", { className: "retro-left" }, monitor, bar, strip, this.tabs),
      el("div", { className: "retro-rightwrap" }, this.right, this.drawer),
      this.actionBar,
    );
    this.phone.addEventListener("change", () => { this.arrange(); });
    this.big.addEventListener("change", () => { this.arrange(); });
    window.addEventListener("resize", () => {
      this.scaleRoom();
      this.fitChips();
    });
    // A fonte que chega depois alarga os nomes: mede de novo.
    void document.fonts.ready.then(() => { this.fitChips(); });
  }

  private arrangement(): Arrangement {
    return this.phone.matches ? "celular" : this.big.matches ? "grande" : "ipad";
  }

  /** No monitor maior, o relógio, as pessoas e o "?" vão para o painel embaixo da tela, e o relógio
   * do sandbox, para a barra de cima. No celular, as pessoas vão para a aba delas, e os comandos,
   * para a barra de ação. No iPad, tudo fica na barra de baixo e no rodapé do gabinete. */
  private arrange(): void {
    const arrangement = this.arrangement();
    const phone = arrangement === "celular"; // na largura do celular, só cabe o nome curto
    this.cameraButtons.sala.textContent = phone ? "sala" : "Mapa inteiro";
    this.cameraButtons.seguir.textContent = phone ? "seguir" : "Seguir o gerente";
    if (arrangement === "grande") {
      this.panel.replaceChildren(this.panelClockBox, this.people, this.fosChip, this.helpButton, this.takeSlot);
      this.topClock.append(this.footClock);
      this.screen.append(this.cameraBox); // numa sala maior que a tela (ADR-0107), no canto dela
    } else {
      this.onAir.before(this.footClock, this.cameraBox, this.helpButton);
      if (arrangement === "celular") {
        this.peoplePanel.append(this.people);
        this.actionBar.append(this.commands);
      } else {
        this.bar.replaceChildren(this.barClockBox, this.people, this.commands);
      }
    }
    this.scaleRoom();
    // Os botões e os chips mudam de lugar: a próxima pintura os refaz.
    this.shownChips = "";
    this.shownCommands = "";
    if (this.last !== undefined) {
      this.render(this.last);
    }
    this.renderTabs();
  }

  /** A escala da sala no monitor maior (§6), que o CSS lê em `--sala`. */
  private scaleRoom(): void {
    if (!this.mounted || !this.big.matches) {
      document.body.style.removeProperty("--sala");
      document.body.style.removeProperty("--tela");
      return;
    }
    const { scale, view } = roomLayout(window.innerWidth, window.innerHeight, this.room);
    document.body.style.setProperty("--sala", scale.toFixed(4));
    document.body.style.setProperty("--tela", `${String(view)}px`);
  }

  /** A sala do mapa de agora, em pixels de 1x: uma mais larga que 20 casas rola (ADR-0107). */
  setRoom(width: number): void {
    this.room = width;
    this.scaleRoom();
    this.fitChips();
  }

  /** Quanto da sala a tela mostra, em pixels de 1x, fora do celular. */
  viewSize(): { width: number; height: number } {
    const view = this.big.matches ? roomLayout(window.innerWidth, window.innerHeight, this.room).view : Math.min(this.room, ROOM.width);
    return { width: view, height: ROOM.height };
  }

  get isPhone(): boolean {
    return this.phone.matches;
  }

  /** O tamanho da tela do monitor em pixels, para o recorte da câmera no celular. */
  screenSize(): { width: number; height: number } {
    return { width: this.screen.clientWidth, height: this.screen.clientHeight };
  }

  private select(tab: Tab): void {
    this.tab = tab;
    this.renderTabs();
  }

  private counts = { tickets: 0, talk: 0 };

  private renderTabs(): void {
    this.right.dataset.tab = this.tab;
    const numbers: Record<Tab, number> = { quadro: this.counts.tickets, conversa: this.counts.talk, pessoas: this.people.children.length };
    const labels: Record<Tab, string> = { quadro: "Quadro", conversa: "Conversa", pessoas: "Pessoas" };
    for (const [id, tab] of this.tabButtons) {
      tab.textContent = `${labels[id]} · ${String(numbers[id])}`;
      tab.setAttribute("aria-selected", id === this.tab ? "true" : "false");
    }
  }

  /** Põe as peças de sempre dentro da moldura: o mapa no monitor, o quadro e a conversa na coluna
   * da direita e, na visão do operador, o painel dele na gaveta, que entra deslizando. */
  mount(app: HTMLElement, world: HTMLElement, sides: readonly HTMLElement[], drawer: HTMLElement | undefined, writeSlot?: HTMLElement): void {
    if (this.mounted) {
      return;
    }
    this.mounted = true;
    this.writeSlot = writeSlot;
    document.body.classList.add("retro");
    this.screen.prepend(world);
    const [board, talk] = sides;
    if (board !== undefined) {
      board.id = "retro-panel-quadro";
      board.dataset.panel = "quadro";
    }
    if (talk !== undefined) {
      talk.id = "retro-panel-conversa";
      talk.dataset.panel = "conversa";
    }
    this.right.append(...sides, this.peoplePanel);
    // Sem o painel do operador (a visão do jogador), a gaveta nem entra no layout: escondida fora da
    // tela, ela alargaria a página no celular.
    this.drawer.hidden = drawer === undefined;
    app.replaceChildren(this.top, this.main);
    this.arrange();
    if (drawer !== undefined) {
      this.drawerBody.append(drawer);
      requestAnimationFrame(() => {
        requestAnimationFrame(() => { this.openDrawer(true); }); // depois do primeiro desenho, para deslizar
      });
    }
  }

  private openDrawer(open: boolean): void {
    this.drawer.classList.toggle("open", open);
    this.drawer.setAttribute("aria-hidden", open ? "false" : "true");
    this.right.inert = open; // o quadro e a conversa ficam atrás do vidro
  }

  get isMounted(): boolean {
    return this.mounted;
  }

  setArt(art: ArtManifest): void {
    this.art = art;
    this.fosFace.setArt(art);
    for (const [id, picture] of this.portraits) {
      picture.setArt(art, id);
    }
    this.shownChips = "";
  }

  render(input: FrameInput): void {
    this.last = input;
    this.lightDot.className = `retro-light ${input.light.color}`;
    this.lightDot.setAttribute("aria-label", input.light.label);
    this.lightDot.title = input.light.label;
    this.barClock.set(input.clock.hour);
    this.panelClock.set(input.clock.hour);
    this.stripClock.set(input.clock.hour);
    this.day.textContent = input.clock.day;
    if (this.panelDate.textContent !== input.clock.date) {
      this.panelDate.textContent = input.clock.date;
    }
    if (this.panelPeriod.textContent !== input.clock.period) {
      this.panelPeriod.textContent = input.clock.period;
    }
    const pace = input.clock.pace === undefined ? [] : [el("span", { className: "retro-pace" }, input.clock.pace)];
    const liveKey = `${input.live}|${input.clock.pace ?? ""}|${String(input.connected)}`;
    if (this.liveLine.dataset.key !== liveKey) {
      this.liveLine.dataset.key = liveKey;
      this.liveLine.replaceChildren(
        el("i", { className: `dot ${input.connected ? "" : "off"}` }),
        input.live,
        ...pace,
      );
    }
    this.helpButton.title = input.hint;
    this.stripDay.textContent = input.clock.day;
    if (this.stripLive.dataset.key !== liveKey) {
      this.stripLive.dataset.key = liveKey;
      this.stripLive.replaceChildren(el("i", { className: `dot ${input.connected ? "" : "off"}` }), input.live, ...(input.clock.pace === undefined ? [] : [el("span", { className: "retro-pace" }, input.clock.pace)]));
    }
    for (const [mode, node] of Object.entries(this.cameraButtons)) {
      pressed(node, mode === input.camera);
    }
    this.screen.classList.toggle("seguindo", input.camera === "seguir");
    document.body.classList.toggle("sala-rola", input.scrolls);
    if (input.counts.tickets !== this.counts.tickets || input.counts.talk !== this.counts.talk) {
      this.counts = { ...input.counts };
      this.renderTabs();
    }
    if (input.clockKey !== this.shownClock) {
      this.shownClock = input.clockKey;
      this.footClock.replaceChildren(...input.clockButtons());
    }
    this.renderFos(input.fos);
    this.renderProject(input.project);
    const summons = this.summonsOf(input);
    this.renderCommands(input, summons);
    this.renderChips(input.chips, summons);
  }

  /** O rosto do FOS 9000 no painel do monitor, com o número do que espera a revisão. */
  private renderFos(fos: FrameInput["fos"]): void {
    this.fosChip.hidden = fos === undefined;
    if (fos === undefined) {
      return;
    }
    this.fosFace.show(fos.state);
    const label = `FOS 9000: ${fos.line}`;
    if (this.fosChip.title !== label) {
      this.fosChip.title = label;
      this.fosChip.setAttribute("aria-label", label);
    }
    this.fosBadge.hidden = fos.waiting === 0;
    this.fosBadge.textContent = String(fos.waiting);
  }

  /** As convocações dos devs (ADR-0093: um por dev), quando o gerente é de quem joga e o dev está
   * fora ou convocado. */
  private summonsOf(input: FrameInput): Summon[] {
    return input.mine ? summonsOf(input.state, input.timeline).filter((dev) => dev.summoned || !dev.present) : [];
  }

  /** No monitor maior, a convocação cabe no chip do dev ("fora · Convocar"); sem o dev na visão
   * (sem id), ela fica ao lado do "Assumir". */
  private summonInChip(summon: Summon | undefined): boolean {
    return this.arrangement() === "grande" && summon !== undefined && summon.id !== "";
  }

  /** A lista pode ter sido refeita enquanto a ficha estava aberta. */
  focusPortrait(id: string): void {
    this.people.querySelector<HTMLButtonElement>(`button[data-person-id="${CSS.escape(id)}"]`)?.focus();
  }

  private renderChips(chips: readonly Chip[], summons: readonly Summon[]): void {
    const hosts = new Set(summons.filter((s) => this.summonInChip(s)).map((s) => s.id));
    const key = JSON.stringify([chips, chips.map((chip) => articleOf(chip.id)), [...hosts], this.shownCommands]);
    if (key === this.shownChips) {
      return;
    }
    this.shownChips = key;
    const robots = chips.filter((chip) => chip.robot);
    const active = document.activeElement;
    const focused = active instanceof HTMLButtonElement ? active.dataset.personId : undefined;
    this.people.replaceChildren(
      ...chips.map((chip) => {
        const item = this.chip(chip, hosts.has(chip.id) ? this.summonButtons.get(chip.id) : undefined);
        if (chip === robots[0] && robots.length > 1) {
          item.append(benchMore(robots.slice(1)));
        }
        return item;
      }),
    );
    this.fitChips();
    if (focused !== undefined) {
      this.focusPortrait(focused);
    }
    this.renderTabs(); // "Pessoas · n"
  }

  /** No monitor maior, a gente que não cabe numa linha (os três devs, o gerente e os robôs; o
   * `futuro.md`, 29/nov) encolhe aos poucos, até caber: duas linhas de chips compactos, com o
   * rosto menor, o nome e o que faz (`compact`); o que faz só no ícone, com a frase no `title`
   * (`tiny`); os robôs só no rosto (`mini`); e, com três robôs ou mais (3/dez), só o primeiro, com
   * o "+N" dos outros no canto do rosto (`bench`). Mede com os chips inteiros a cada vez, então a
   * linha volta a eles quando a tela alarga; se nada couber, a linha rola de lado. */
  private fitChips(): void {
    const list = this.people.classList;
    const wear = (steps: readonly Shrink[]): void => {
      list.remove(...SHRINK);
      list.add(...steps);
    };
    const over = (): boolean => this.people.scrollWidth > this.people.clientWidth + 1;
    if (this.arrangement() !== "grande") {
      wear([]);
      list.remove("fits");
      return;
    }
    wear(shrinkSteps((steps) => {
      wear(steps);
      return over();
    }));
    list.toggle("fits", !over()); // a linha inteira à vista: sem o degradê de quem rola de lado
  }

  private chip(chip: Chip, action: HTMLButtonElement | undefined): HTMLElement {
    const item = el("li", { className: `retro-chip${chip.away ? " away" : ""}${chip.screen === true ? " has-screen" : ""}${chip.robot ? " robot" : ""}`, title: chip.title });
    item.append(
      this.face(chip),
      el(
        "div",
        { className: "retro-chip-text" },
        el("div", { className: "retro-chip-name" }, chip.name, el("span", { className: `retro-tag ${chip.tag === "você" ? "you" : chip.tag === "LLM" ? "llm" : ""}` }, chip.tag)),
        el(
          "div",
          { className: "retro-chip-line" },
          this.icon(chip.icon),
          el("span", {}, chip.line),
          ...(action === undefined ? [] : [el("span", { className: "retro-chip-sep" }, "·"), action]),
        ),
      ),
    );
    if (chip.dev === true) {
      // O monitorzinho do chip do dev abre a tela dele (briefing-tela-3.md, §1), com ou sem sessão.
      const open = el("button", { className: "retro-chip-screen" }, el("i"));
      open.type = "button";
      open.setAttribute("aria-label", `Ver a tela ${ofName(chip.id, chip.name)}`);
      open.title = `Ver a tela ${ofName(chip.id, chip.name)}`;
      open.addEventListener("click", () => { this.actions.screen(chip.id); });
      item.append(open);
    }
    return item;
  }

  private face(chip: Chip): HTMLElement {
    if (chip.robot) {
      return this.robotFace(chip.id);
    }
    let picture = this.portraits.get(chip.id);
    if (picture === undefined) {
      picture = new Portrait(FACE_PX, "span");
      this.portraits.set(chip.id, picture);
      if (this.art !== undefined) {
        picture.setArt(this.art, chip.id);
      }
    }
    const label = `Ver a ficha ${ofName(chip.id, chip.name)}`;
    const open = el("button", { className: "retro-face", title: label }, picture.element);
    open.type = "button";
    open.dataset.personId = chip.id;
    open.setAttribute("aria-label", label);
    open.setAttribute("aria-haspopup", "dialog");
    open.addEventListener("click", () => { this.actions.ficha(chip.id, chip.name); });
    open.addEventListener("keydown", (event) => {
      if (event.key === " ") {
        event.stopPropagation(); // o Espaço ativa o retrato em vez de recentrar a sala
      }
    });
    return open;
  }

  private robotFace(id: string): HTMLElement {
    const box = el("div", { className: "retro-face robot" });
    // A folha do robô na sala: um robô sem desenho próprio usa a de outro (a variante do manifesto).
    const look = this.art?.kinds?.robot?.variants?.find((v) => v.when.nome === id.replace(/^robo-/, ""))?.look.sheet;
    const sheet = this.art?.sheets?.[look ?? id.replace(/-/g, "_")];
    if (sheet !== undefined) {
      const image = el("span", { className: "retro-robot" });
      image.style.backgroundImage = `url(${sheet.image})`;
      box.append(image);
    }
    return box;
  }

  /** O ícone de 16 px da ação, ou o dos chips ("fora", "vigiar"). */
  private icon(name: string | undefined): HTMLElement {
    return actionIcon(this.art, name);
  }

  private renderProject(project: ProjectChip | undefined): void {
    const key = JSON.stringify(project ?? null);
    if (key === this.shownProject) {
      return;
    }
    this.shownProject = key;
    this.projectChip.hidden = project === undefined;
    if (project === undefined) {
      return;
    }
    this.projectChip.classList.toggle("waiting", project.waiting);
    this.projectChip.setAttribute("aria-label", project.label);
    this.projectChip.title = project.label;
    this.projectChip.replaceChildren(
      el("i", { className: "retro-project-icon" }),
      el(
        "span",
        {},
        el("b", {}, project.title),
        el("span", { className: "count" }, project.count),
        project.money !== "" && el("span", { className: "money" }, project.money),
        project.segments.length > 0 && segmentsBar(project.segments, project.count),
      ),
    );
  }

  private renderCommands(input: FrameInput, summons: readonly Summon[]): void {
    const arrangement = this.arrangement();
    const key = JSON.stringify([input.mine, input.seat, input.mayAssume, input.mayTake, input.connected, summons.map((s) => [s.id, s.summoned, s.name]), arrangement, input.fos?.waiting, input.project !== undefined]);
    if (key === this.shownCommands) {
      return; // refazer o botão sem mudança engoliria cliques
    }
    this.shownCommands = key;
    const take = input.mine
      ? button("Soltar o gerente", "retro-take release", () => { this.actions.release(); }, input.connected)
      : input.seat.kind === "taken"
        ? input.mayTake
          ? button("Tomar o gerente", "retro-take", () => { this.actions.take(); }, input.connected)
          : button(`O gerente está com ${input.seat.name}`, "retro-take", () => undefined, false)
        : button("Assumir o gerente", "retro-take", () => { this.actions.assume(); }, input.connected && input.mayAssume);
    pressed(take, input.mine);
    const write = button("Escrever pedido", "retro-small retro-write", () => { this.actions.write(); }, input.mine && input.connected);
    // Com a chave do mural no cabeçalho, "Projeto" já está escrito ao lado: o botão só abre.
    const project = button(arrangement === "grande" && input.project !== undefined ? "Abrir" : "Projeto", "retro-small retro-project-button", () => { this.actions.project(); }, input.connected);
    const waiting = input.fos?.waiting ?? 0;
    const fos = input.fos === undefined ? [] : [button(waiting === 0 ? "FOS 9000" : `FOS 9000 · ${String(waiting)}`, "retro-small", () => { this.actions.fos(); })];
    this.summonButtons = new Map(summons.map((s) => [s.id, this.summonAction(s, input.connected)]));
    const loose = summons.filter((s) => !this.summonInChip(s)).map((s) => this.summonButtons.get(s.id)).filter((b) => b !== undefined);
    if (arrangement === "grande") {
      // O pino vermelho do "Escrever pedido" no cabeçalho do quadro (§6).
      write.prepend(el("i", { className: "retro-pin" }));
      // Nas janelas menores fica só o verbo, e a linha das pessoas cabe; o leitor de tela lê o resto.
      const [verb, who] = [take.textContent.split(" ")[0] ?? "", " o gerente"];
      if (take.textContent === `${verb}${who}`) {
        take.replaceChildren(verb, el("span", { className: "retro-take-who" }, who));
      }
      this.takeSlot.replaceChildren(...loose, take);
      this.writeSlot?.replaceChildren(project, write);
      this.commands.replaceChildren();
    } else {
      this.takeSlot.replaceChildren();
      this.writeSlot?.replaceChildren();
      this.commands.replaceChildren(take, write, project, ...fos, ...this.summonButtons.values());
    }
  }

  /** "Convocar o Tiago" ou "Dispensar o Tiago"; no chip do monitor maior, só o verbo. */
  private summonAction(summon: Summon, connected: boolean): HTMLButtonElement {
    const who = summon.id === "" ? summon.name : theName(summon.id, summon.name); // sem o dev na visão, "o dev"
    const verb = summon.summoned ? "Dispensar" : "Convocar";
    const short = this.summonInChip(summon);
    const node = button(short ? verb : `${verb} ${who}`, short ? "retro-chip-action" : "retro-small", () => {
      if (summon.summoned) {
        this.actions.dismiss(summon.id);
      } else {
        this.actions.summon(summon.id);
      }
    }, connected);
    node.setAttribute("aria-label", `${verb} ${who}`);
    // No chip que abre a tela do dev, o clique do botão não abre a tela.
    node.addEventListener("click", (event) => { event.stopPropagation(); });
    node.addEventListener("keydown", (event) => { event.stopPropagation(); });
    return node;
  }

  private go(target: "player" | "operator"): void {
    if (target === this.view) {
      return;
    }
    const search = `?view=${target}${this.debug ? "&render=debug" : ""}`;
    if (target === "player" && this.drawer.classList.contains("open") && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
      this.openDrawer(false); // a gaveta sai deslizando, e a tela troca de visão depois
      window.setTimeout(() => { location.search = search; }, 350);
      return;
    }
    location.search = search;
  }
}
