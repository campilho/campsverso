/** A moldura retrô do escritório (docs/design/briefing-tela.md, a fase 1 do plano): a barra de
 * cima, o monitor com a sala, o quadro, a conversa e a barra do escritório. A moldura não decide nada:
 * cada botão chama uma ação que vira proposta, como hoje.
 *
 * Três arranjos das mesmas peças (briefing-tela-6.md, §1): o monitor maior, a partir de 1180 px
 * (ADR-0092), com a sala escalada, o quadro ao lado e a barra na largura da janela (`counter.ts`); o
 * iPad em pé, com o quadro embaixo da sala e a barra presa no pé; e o celular, com a fila de rostos e o
 * pé dele (`phone.ts`).
 *
 * Ela entra só no escritório. A tela monta a página de sempre e, quando o estado diz que é o
 * escritório, a moldura reorganiza as mesmas peças (o mapa, a fila, o painel do quadro) dentro
 * dela. A fazenda, a arena e o assistir não mudam. */
import type { ObserverState } from "@campsverso/contracts";

import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";
import { FosPortrait } from "./fosportrait.ts";
import { Counter, type CounterInput } from "./counter.ts";
import { BIG, PHONE, ROOM, roomLayout, type Arrangement } from "./layout.ts";
import { segmentsBar } from "./bits.ts";
import type { ClockView, Light } from "./model.ts";
import type { ProjectChip } from "./mural.ts";
import { Phone } from "./phone.ts";
import { SevenSeg } from "./sevenseg.ts";
import { WhoMenu, type WhoView } from "./who.ts";

export interface FrameActions {
  assume(): void;
  /** Soltar o gerente; com um dev convocado, a tela pergunta antes. */
  release(): void;
  /** Sair do escritório: solta o gerente antes, se ele está com esta tela. */
  exit(): void;
  /** Tomar o gerente de outra pessoa: só o proprietário (o M33, ADR-0104). */
  take(): void;
  write(): void;
  /** A janela do projeto (o M35, ADR-0106): todos a abrem; só o proprietário mexe. */
  project(): void;
  summon(devId: string): void;
  dismiss(devId: string): void;
  help(): void;
  about(): void;
  /** A câmera: a sala inteira, ou seguindo o gerente. */
  camera(mode: Camera): void;
  /** A tela do dev: a sessão dele na oficina (ADR-0089). */
  screen(devId: string): void;
  /** Abrir a conversa na pergunta de uma mão levantada (o cartão amarelo da barra). */
  answer(handId: string): void;
  /** O "Falar" do gerente: a caixa sobre a cabeça dele. */
  speak(): void;
  /** O painel da conversa abriu ou fechou. */
  talked(open: boolean): void;
  /** A janela mudou de arranjo. */
  arranged(arrangement: Arrangement): void;
  ficha(id: string, name: string): void;
  /** A janela do FOS 9000 (o M36, ADR-0107). */
  fos(): void;
}

export type Camera = "sala" | "seguir" | "livre";
export interface FrameInput {
  readonly state: ObserverState;
  readonly light: Light;
  readonly clock: ClockView;
  /** Os cartões da barra, que o celular põe na fila de rostos, no pé e na folha. */
  readonly counter: CounterInput;
  /** O gerente está com quem joga. */
  readonly mine: boolean;
  readonly connected: boolean;
  /** O texto de dica da vez, que vai no `title` do "?". */
  readonly hint: string;
  /** Os botões do relógio do sandbox, feitos só quando a chave muda; nenhum no escritório vivo. */
  readonly clockButtons: () => readonly HTMLElement[];
  readonly clockKey: string;
  readonly camera: Camera;
  /** A sala é maior que a tela: os botões da câmera aparecem. */
  readonly scrolls: boolean;
  /** A máquina do FOS 9000, num mundo com o acervo: o estado, a frase e o que espera a revisão. */
  readonly fos: { readonly state: string; readonly line: string; readonly waiting: number } | undefined;
  /** O projeto que está na tela, no chip do alto (o M37, ADR-0108). */
  readonly project?: ProjectChip | undefined;
  /** Quem entrou, no fim da barra de cima; sem o login no gateway, ninguém. */
  readonly who?: WhoView | undefined;
  /** O papel tem a visão do operador: a troca de visão aparece. */
  readonly switchable: boolean;
}

const TELA = "/tela";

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

export class RetroFrame {
  readonly top: HTMLElement;
  readonly main: HTMLElement;
  private readonly lightDot: HTMLElement;
  private readonly screen: HTMLElement;
  private readonly footClock: HTMLElement;
  private readonly helpButton: HTMLButtonElement;
  private readonly left: HTMLElement;
  private readonly right: HTMLElement;
  private readonly rightWrap: HTMLElement;
  private readonly drawer: HTMLElement;
  private talk: HTMLElement | undefined;
  private talkOpen = false;
  /** Quem tinha o foco quando o painel da conversa abriu. */
  private talkFrom: HTMLElement | undefined;
  private readonly drawerBody = el("div", { className: "retro-drawer-body" });
  private mounted = false;
  private shownWrite = "";
  private shownClock = "";
  // A barra das pessoas (a tela 6); o "Escrever pedido" vai para o cabeçalho do quadro (ADR-0092).
  private readonly big = matchMedia(BIG);
  private readonly counterClock = new SevenSeg(2);
  private readonly counterDay = el("span", { className: "counter-day" });
  private readonly counter: Counter;
  private readonly tail = el("div", { className: "counter-tools" });
  private readonly topClock = el("div", { className: "retro-top-clock" });
  /** O chip do projeto na barra de cima: o título, as tarefas feitas e o gasto. */
  private readonly projectChip = button("", "retro-top-project", () => { this.actions.project(); });
  private shownProject = "";
  private readonly views: HTMLElement;
  private readonly who: WhoMenu;
  private writeSlot: HTMLElement | undefined;
  private readonly fosFace = new FosPortrait();
  private readonly fosBadge = el("span", { className: "fos-badge" });
  private readonly fosChip: HTMLButtonElement;
  private last: FrameInput | undefined;
  private readonly cameraButtons: Record<"sala" | "seguir", HTMLButtonElement>;
  private room: number = ROOM.width; // a largura da sala, em pixels de 1x
  // O celular: a hora vai para a barra de cima, e o minimapa é o botão que mostra a sala inteira.
  private readonly topHour = new SevenSeg(1);
  private readonly topDay = el("span", { className: "retro-top-day" });
  private readonly pocket: Phone;
  readonly minimapSlot: HTMLButtonElement;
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
    this.views = el("div", { className: "retro-views", title: "A visão do jogador ou a do operador" }, player, operator);
    this.who = new WhoMenu(() => { this.actions.exit(); });
    this.top = el(
      "header",
      { className: "retro-top" },
      iconButton,
      el("span", { className: "retro-name" }, "Campsverso"),
      this.lightDot,
      el("div", { className: "retro-top-hour" }, this.topHour.element, this.topDay),
      this.projectChip,
      this.topClock,
      this.views,
      this.who.element,
    );

    const sala = button("Mapa inteiro", "", () => { this.actions.camera("sala"); });
    const seguir = button("Seguir o gerente", "", () => { this.actions.camera("seguir"); });
    this.cameraButtons = { sala, seguir };
    const camera = el("div", { className: "retro-camera" }, sala, seguir);
    camera.setAttribute("role", "group");
    camera.setAttribute("aria-label", "A câmera");
    this.minimapSlot = button("", "retro-minimap-slot", () => { this.actions.camera(this.last?.camera === "sala" ? "seguir" : "sala"); });
    this.screen = el("div", { className: "retro-screen" }, camera, this.minimapSlot);
    this.helpButton = button("?", "retro-help", () => { this.actions.help(); });
    this.helpButton.setAttribute("aria-label", "Os comandos");
    this.footClock = el("div", { className: "retro-foot-clock" });
    this.fosChip = button("", "fos-chip", () => { this.actions.fos(); });
    this.fosChip.append(this.fosFace.element, this.fosBadge);
    this.fosChip.hidden = true;
    this.tail.append(this.fosChip, this.helpButton);
    const cards = { ...actions, toggleTalk: () => { this.openTalk(!this.talkOpen); } };
    this.counter = new Counter(cards, el("div", { className: "counter-hour" }, this.counterClock.element, this.counterDay), [this.tail]);
    this.pocket = new Phone(document.body, view, { ...cards, view: (target) => { this.go(target); } });
    this.right = el("div", { className: "retro-right" });
    // A gaveta do operador (§3.8): cobre a coluna da direita, como a Central de Notificações; o "×"
    // é o mesmo que "Jogador".
    const closeDrawer = button("×", "retro-drawer-close", () => { this.go("player"); });
    closeDrawer.setAttribute("aria-label", "Fechar o painel do operador");
    this.drawer = el("section", { className: "retro-drawer" }, closeDrawer, this.drawerBody);
    this.drawer.setAttribute("aria-label", "Painel do operador");
    this.drawer.setAttribute("aria-hidden", "true");
    this.left = el("div", { className: "retro-left" }, el("section", { className: "retro-monitor" }, this.screen));
    this.rightWrap = el("div", { className: "retro-rightwrap" }, this.right, this.drawer);
    this.main = el("main", { className: "retro-main" }, this.left, this.pocket.faces, this.rightWrap);
    this.phone.addEventListener("change", () => { this.arrange(); });
    this.big.addEventListener("change", () => { this.arrange(); });
    window.addEventListener("resize", () => { this.scaleRoom(); });
  }

  private arrangement(): Arrangement {
    return this.phone.matches ? "celular" : this.big.matches ? "grande" : "ipad";
  }

  /** O relógio do sandbox fica na barra de cima, no monitor maior; num canto da sala, no iPad em pé; e no
   * "Mais", no celular. O resto do arranjo é do CSS. */
  private arrange(): void {
    const arrangement = this.arrangement();
    const place = arrangement === "grande" ? this.topClock : arrangement === "ipad" ? this.screen : this.pocket.clockSlot;
    place.append(this.footClock);
    if (arrangement !== "celular") {
      this.pocket.close();
    }
    this.talkOpen = false;
    this.showTalk();
    this.actions.arranged(arrangement);
    this.scaleRoom();
    if (this.last !== undefined) {
      this.render(this.last);
    }
  }

  /** O painel cobre a coluna do quadro e a gaveta; no celular, cobre tudo, menos a barra de cima. O que
   * fica embaixo dele sai da ordem do Tab. */
  private showTalk(): void {
    const open = this.talkOpen;
    if (this.talk !== undefined) {
      this.talk.classList.toggle("open", open);
      this.talk.inert = !open;
    }
    this.right.inert = open || this.drawer.classList.contains("open");
    this.drawer.inert = open;
    const all = open && this.isPhone;
    this.left.inert = this.pocket.faces.inert = this.pocket.foot.inert = all;
    document.body.classList.toggle("conversa-inteira", all);
    this.counter.setTalk(open);
    this.pocket.setTalk(open);
  }

  /** Abre ou fecha a conversa. */
  openTalk(open: boolean): void {
    if (open === this.talkOpen || this.talk === undefined) {
      return;
    }
    const active = document.activeElement;
    const inside = this.talk.contains(active);
    this.talkOpen = open;
    if (open) {
      this.talkFrom = active instanceof HTMLElement && active !== document.body ? active : undefined;
    }
    this.showTalk();
    this.actions.talked(open);
    if (!open && inside) {
      if (this.talkFrom?.isConnected === true) {
        this.talkFrom.focus();
      } else {
        (this.isPhone ? this.pocket : this.counter).focusTalk();
      }
    }
  }

  get isTalkOpen(): boolean {
    return this.talkOpen;
  }

  /** A escala da sala (`--sala`) e quanto dela a tela mostra (`--tela`), que o CSS lê. */
  private scaleRoom(): void {
    if (!this.mounted || this.isPhone) {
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
  }

  /** Quanto da sala a tela mostra, em pixels de 1x, fora do celular. */
  viewSize(): { width: number; height: number } {
    return { width: roomLayout(window.innerWidth, window.innerHeight, this.room).view, height: ROOM.height };
  }

  get isPhone(): boolean {
    return this.phone.matches;
  }

  /** O tamanho da tela do monitor em pixels, para o recorte da câmera no celular. */
  screenSize(): { width: number; height: number } {
    return { width: this.screen.clientWidth, height: this.screen.clientHeight };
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
      this.right.append(board);
    }
    if (talk !== undefined) {
      talk.id = "retro-panel-conversa"; // o quadrado da barra aponta para ela
      this.talk = talk;
      this.rightWrap.append(talk);
    }
    // Sem o painel do operador (a visão do jogador), a gaveta nem entra no layout: escondida fora da
    // tela, ela alargaria a página no celular.
    this.drawer.hidden = drawer === undefined;
    app.replaceChildren(this.top, this.main, this.counter.element, this.pocket.foot);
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
    this.showTalk(); // o quadro fica atrás do vidro, fora da ordem do Tab
  }

  get isMounted(): boolean {
    return this.mounted;
  }

  setArt(art: ArtManifest): void {
    this.fosFace.setArt(art);
    this.counter.setArt(art);
    this.pocket.setArt(art);
  }

  /** De onde sai a janela de soltar: o cartão do gerente; no celular, o meio da tela. */
  get farewellAnchor(): HTMLElement | undefined {
    return this.isPhone ? undefined : this.counter.managerCard;
  }

  render(input: FrameInput): void {
    this.last = input;
    this.views.hidden = !input.switchable;
    this.who.render(input.who);
    this.lightDot.className = `retro-light ${input.light.color}`;
    this.lightDot.setAttribute("aria-label", input.light.label);
    this.lightDot.title = input.light.label;
    this.counterClock.set(input.clock.hour);
    this.topHour.set(input.clock.hour);
    for (const day of [this.counterDay, this.topDay]) {
      if (day.textContent !== input.clock.day) {
        day.textContent = input.clock.day;
      }
    }
    this.helpButton.title = input.hint;
    for (const [mode, node] of Object.entries(this.cameraButtons)) {
      pressed(node, mode === input.camera);
    }
    const whole = input.camera === "sala";
    this.minimapSlot.setAttribute("aria-label", whole ? "Voltar a seguir o gerente" : "Ver a sala inteira");
    document.body.classList.toggle("sala-rola", input.scrolls);
    if (input.clockKey !== this.shownClock) {
      this.shownClock = input.clockKey;
      this.footClock.replaceChildren(...input.clockButtons());
    }
    this.renderFos(input.fos);
    this.renderProject(input.project);
    this.renderWrite(input);
    if (this.isPhone) {
      this.pocket.render({ state: input.state, cards: input.counter, who: input.who, project: input.project, fos: input.fos, switchable: input.switchable });
    } else {
      this.counter.render(input.counter);
    }
  }

  /** O rosto do FOS 9000 na barra, com o número do que espera a revisão. */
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

  /** A lista pode ter sido refeita enquanto a ficha estava aberta. */
  focusPortrait(id: string): void {
    (this.isPhone ? this.pocket : this.counter).focusPortrait(id);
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

  /** Os botões do cabeçalho do quadro: o projeto e o "Escrever pedido", que no celular fica no pé. */
  private renderWrite(input: FrameInput): void {
    const key = JSON.stringify([input.mine, input.connected, input.project !== undefined]);
    if (key === this.shownWrite) {
      return; // refazer o botão sem mudança engoliria cliques
    }
    this.shownWrite = key;
    // Com a chave do mural no cabeçalho, "Projeto" já está escrito ao lado: o botão só abre.
    const project = button(input.project === undefined ? "Projeto" : "Abrir", "retro-small retro-project-button", () => { this.actions.project(); }, input.connected);
    const write = button("Escrever pedido", "retro-small retro-write", () => { this.actions.write(); }, input.mine && input.connected);
    write.prepend(el("i", { className: "retro-pin" }));
    this.writeSlot?.replaceChildren(project, write);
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
