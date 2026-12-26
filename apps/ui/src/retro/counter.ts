/** A barra do escritório no computador e no iPad, "o balcão" (docs/design/briefing-tela-6.md, §2): a hora,
 * os devs, o gerente, o vigia, a oficina, o FOS 9000 e o "?", numa faixa na largura da janela. Ela
 * só desenha os cartões de `cards.ts`, e cada botão chama uma ação da moldura.
 *
 * Os cartões nascem uma vez e se atualizam no lugar: refazer um botão engoliria o clique, e no demo,
 * a 72×, o "há 6 min" muda a cada segundo. */
import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";
import { ofName } from "../locale.ts";
import { Portrait } from "../panels/portrait.ts";
import { whoOf, type DevCard, type GuardCard, type ManagerCard, type RobotView, type WorkshopCard } from "./cards.ts";
import { actionIcon } from "./icons.ts";
import { phoneIcon, speechIcon } from "./pixels.ts";
import { countsLabel, type TalkCounts } from "./talk.ts";

/** O que os cartões pedem à tela; quem decide se vale é o kernel. */
export interface CounterActions {
  assume(): void;
  release(): void;
  take(): void;
  speak(): void;
  summon(devId: string): void;
  dismiss(devId: string): void;
  screen(devId: string): void;
  answer(handId: string): void;
  ficha(id: string, name: string): void;
  /** O quadrado da conversa: abre o painel, ou o fecha. */
  toggleTalk(): void;
}

export interface CounterInput {
  readonly devs: readonly DevCard[];
  readonly manager: ManagerCard;
  readonly guard: GuardCard;
  readonly workshop: WorkshopCard | undefined;
  readonly connected: boolean;
  /** O que há de novo na conversa. */
  readonly talk: TalkCounts;
}

/** O ícone da mão na folha dos ícones. */
export const HAND = "mao";
/** O busto de 40 px da folha, em 3x: o CSS o mostra com 60, 44 ou 70 px sem borrar. */
const FACE_PX = 120;
/** A letra da tecla no canto do botão; quem a lê em voz alta já tem a janela dos comandos. */
function keyTip(key: string): HTMLElement {
  const node = el("kbd", { className: "card-key" }, key);
  node.setAttribute("aria-hidden", "true");
  return node;
}

/** O quadrado da conversa: três lugares fixos, a mão, a fala e o recado, cada um com o seu número. */
export class TalkSquare {
  readonly element: HTMLButtonElement;
  private readonly hand = el("span", { className: "square-hand" });
  private readonly numbers = { hands: el("b", {}), speeches: el("b", {}), notes: el("b", {}) };
  private readonly word = el("span", { className: "square-word" });
  private readonly places: Record<"hands" | "speeches" | "notes", HTMLElement>;
  private open = false;
  private label = "";

  constructor(onClick: () => void) {
    this.element = plain("retro-card talk-square", onClick);
    this.places = {
      hands: el("span", { className: "square-hands" }, this.hand, this.numbers.hands),
      speeches: el("span", { className: "square-small" }, speechIcon(), this.numbers.speeches),
      notes: el("span", { className: "square-small" }, phoneIcon(), this.numbers.notes),
    };
    this.element.append(this.places.hands, this.places.speeches, this.places.notes, this.word, keyTip("C"));
    this.element.setAttribute("aria-controls", "retro-panel-conversa");
    this.setOpen(false);
  }

  setArt(art: ArtManifest): void {
    this.hand.replaceChildren(actionIcon(art, HAND));
  }

  setOpen(open: boolean): void {
    this.open = open;
    this.element.classList.toggle("open", open);
    this.element.setAttribute("aria-expanded", open ? "true" : "false");
    setText(this.word, open ? "Fechar" : "Conversa");
    this.name();
  }

  update(counts: TalkCounts): void {
    for (const place of ["hands", "speeches", "notes"] as const) {
      this.places[place].classList.toggle("on", counts[place] > 0);
      setText(this.numbers[place], counts[place] === 0 ? "" : counts[place] > 99 ? "99" : String(counts[place]));
    }
    this.element.classList.toggle("waiting", counts.waiting && counts.hands > 0);
    this.label = countsLabel(counts);
    this.name();
  }

  private name(): void {
    setLabel(this.element, this.open ? `Fechar a ${this.label.toLowerCase()}` : this.label);
  }
}

export function setText(node: HTMLElement, text: string): void {
  if (node.textContent !== text) {
    node.textContent = text;
  }
}

export function setLabel(node: HTMLElement, label: string): void {
  if (node.getAttribute("aria-label") !== label) {
    node.setAttribute("aria-label", label);
    node.title = label;
  }
}

export function plain(className: string, onClick: () => void): HTMLButtonElement {
  const node = el("button", { className });
  node.type = "button";
  node.addEventListener("click", onClick);
  return node;
}

/** O robô na folha da sala: um sem desenho próprio usa a de outro (a variante do manifesto). */
export function robotFace(art: ArtManifest | undefined, id: string): HTMLElement {
  const box = el("span", { className: "robot-face" });
  const look = art?.kinds?.robot?.variants?.find((v) => v.when.nome === id.replace(/^robo-/, ""))?.look.sheet;
  const sheets = art?.sheets;
  const sheet = sheets?.[look ?? id.replace(/-/g, "_")] ?? sheets?.[art?.kinds?.robot?.sheet ?? ""];
  if (sheet !== undefined) {
    const image = el("i", {});
    image.style.backgroundImage = `url(${sheet.image})`;
    box.append(image);
  }
  return box;
}

/** O rosto que abre a ficha. */
class Face {
  readonly id: string;
  readonly element: HTMLButtonElement;
  private readonly portrait = new Portrait(FACE_PX, "span");
  private name = "";

  constructor(id: string, open: (id: string, name: string) => void) {
    this.id = id;
    this.element = plain("retro-face", () => { open(id, this.name); });
    this.element.append(this.portrait.element);
    this.element.dataset.personId = id;
    this.element.setAttribute("aria-haspopup", "dialog");
    this.element.addEventListener("keydown", (event) => {
      if (event.key === " ") {
        event.stopPropagation(); // o Espaço ativa o retrato em vez de recentrar a sala
      }
    });
  }

  /** O retrato, sobre a cor da pessoa (a das fichas do quadro). */
  dress(art: ArtManifest): void {
    this.portrait.setArt(art, this.id);
    this.element.style.background = art.avatars?.[this.id]?.color ?? "";
  }

  show(name: string): void {
    this.name = name;
    setLabel(this.element, `Ver a ficha ${ofName(this.id, name)}`);
  }
}

class DevNode {
  readonly element: HTMLElement;
  readonly face: Face;
  private readonly open: HTMLButtonElement;
  private readonly name = el("b", { className: "card-name" });
  private readonly icon = el("span", { className: "card-icon" });
  private readonly line = el("span", { className: "card-line" });
  private readonly notes = el("span", { className: "card-notes" });
  private readonly hand = el("span", { className: "card-hand" });
  private readonly summon: HTMLButtonElement;
  private card: DevCard | undefined;
  private shownIcon: string | undefined; // sem a arte, nenhum ícone foi posto ainda
  private shownNotes = "";

  constructor(id: string, actions: CounterActions) {
    this.face = new Face(id, (who, name) => { actions.ficha(who, name); });
    this.open = plain("card-open", () => {
      if (this.card?.hand === undefined) {
        actions.screen(id);
      } else {
        actions.answer(this.card.hand);
      }
    });
    this.open.append(
      this.name,
      el("span", { className: "card-doing" }, this.icon, this.line),
      this.notes,
      el("i", { className: "card-screen" }),
      this.hand,
    );
    this.summon = plain("card-summon", () => {
      if (this.card?.summon === "dismiss") {
        actions.dismiss(id);
      } else {
        actions.summon(id);
      }
    });
    this.element = el("li", { className: "retro-card dev" }, this.face.element, this.open, this.summon);
    this.element.dataset.person = id;
  }

  update(card: DevCard, art: ArtManifest | undefined, manager: boolean, connected: boolean): void {
    this.card = card;
    this.element.dataset.mood = card.mood;
    this.element.classList.toggle("lit", card.lit);
    this.element.classList.toggle("guest", card.summon !== undefined);
    this.face.show(card.name);
    setText(this.name, card.name);
    setText(this.line, card.line);
    setLabel(this.open, card.label);
    const notes = card.notes.join("\n");
    if (notes !== this.shownNotes) {
      this.shownNotes = notes;
      this.notes.replaceChildren(...card.notes.map((note) => el("span", {}, note)));
    }
    const icon = art === undefined ? undefined : (card.icon ?? "");
    if (icon !== this.shownIcon) {
      this.shownIcon = icon;
      this.icon.replaceChildren(...(card.icon === undefined ? [] : [actionIcon(art, card.icon)]));
      this.hand.replaceChildren(actionIcon(art, HAND));
    }
    this.summon.hidden = card.summon === undefined;
    if (card.summon !== undefined) {
      const verb = card.summon === "summon" ? "Convocar" : "Dispensar";
      setText(this.summon, verb);
      setLabel(this.summon, `${verb} ${whoOf(card)}`);
      this.summon.disabled = !manager || !connected;
      this.summon.title = manager ? `${verb} ${whoOf(card)}` : "Assuma o gerente antes";
    }
  }
}

export class Counter {
  readonly element: HTMLElement;
  private readonly people = el("ul", { className: "counter-people" });
  private readonly devs = new Map<string, DevNode>();
  private readonly actions: CounterActions;
  private art: ArtManifest | undefined;
  private last: CounterInput | undefined;
  private shownOrder = "";
  private manager: Face | undefined;
  private readonly managerItem = el("li", { className: "retro-card manager" });
  private readonly managerName = el("b", { className: "card-name" });
  private readonly managerTag = el("span", { className: "retro-tag" });
  private readonly managerWith = el("span", { className: "card-with" });
  private readonly managerButtons = el("div", { className: "card-buttons" });
  private shownManager = "";
  private guard: Face | undefined;
  private readonly guardItem = el("li", { className: "retro-card guard" });
  private readonly guardName = el("b", { className: "card-name" });
  private readonly guardLine = el("span", { className: "card-line" });
  private readonly workshop: HTMLButtonElement;
  private readonly workshopBox: HTMLElement;
  private readonly workshopList = el("ul", { className: "workshop-list" });
  private shownWorkshop = "";
  private readonly square = new TalkSquare(() => { this.actions.toggleTalk(); });

  /** `clock` à esquerda e `tail` (o FOS 9000 e o "?") à direita são peças da moldura. */
  constructor(actions: CounterActions, clock: HTMLElement, tail: readonly HTMLElement[]) {
    this.actions = actions;
    this.people.setAttribute("aria-label", "Quem está no escritório");
    this.people.setAttribute("role", "list"); // o `display: contents` tira o papel em alguns navegadores
    this.workshop = plain("retro-card workshop", () => { this.listRobots(this.workshopList.hidden !== false); });
    this.workshop.setAttribute("aria-haspopup", "true");
    this.workshopList.hidden = true;
    this.workshopList.id = "retro-workshop-list";
    this.workshopList.setAttribute("aria-label", "Os robôs da oficina");
    this.workshop.setAttribute("aria-controls", this.workshopList.id);
    this.workshopBox = el("div", { className: "counter-workshop" }, this.workshop, this.workshopList);
    this.workshopBox.addEventListener("focusout", (event) => {
      if (!(event.relatedTarget instanceof Node && this.workshopBox.contains(event.relatedTarget))) {
        this.listRobots(false);
      }
    });
    this.workshopBox.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !this.workshopList.hidden) {
        event.stopPropagation(); // o Esc fecha uma coisa por vez: a fila do avatar fica
        this.listRobots(false);
      }
    });
    this.listRobots(false);
    this.element = el(
      "section",
      { className: "retro-counter" },
      el("div", { className: "counter-clock" }, clock),
      this.people,
      this.workshopBox,
      el("div", { className: "counter-tail" }, ...tail),
      this.square.element,
    );
    this.element.setAttribute("aria-label", "A barra do escritório");
  }

  setArt(art: ArtManifest): void {
    this.art = art;
    this.square.setArt(art);
    for (const face of [...[...this.devs.values()].map((dev) => dev.face), this.manager, this.guard]) {
      face?.dress(art);
    }
    this.shownWorkshop = "";
    if (this.last !== undefined) {
      this.render(this.last);
    }
  }

  /** O painel da conversa abriu ou fechou. */
  setTalk(open: boolean): void {
    this.square.setOpen(open);
  }

  /** O cartão do gerente: a janela de soltar sai de cima dele. */
  get managerCard(): HTMLElement {
    return this.managerItem;
  }

  /** O foco volta ao quadrado quando o painel fecha. */
  focusTalk(): void {
    this.square.element.focus();
  }

  /** O foco volta ao rosto quando a ficha fecha. */
  focusPortrait(id: string): void {
    this.people.querySelector<HTMLButtonElement>(`button[data-person-id="${CSS.escape(id)}"]`)?.focus();
  }

  render(input: CounterInput): void {
    this.last = input;
    const order = JSON.stringify([input.devs.map((dev) => dev.id), input.manager.id, input.guard.id]);
    if (order !== this.shownOrder) {
      this.shownOrder = order;
      this.arrange(input);
    }
    for (const card of input.devs) {
      this.devs.get(card.id)?.update(card, this.art, input.manager.mine, input.connected);
    }
    this.renderManager(input.manager);
    this.guard?.show(input.guard.name);
    this.guardItem.classList.toggle("away", input.guard.away);
    setText(this.guardName, input.guard.name);
    setText(this.guardLine, input.guard.line);
    this.renderWorkshop(input.workshop);
    this.square.update(input.talk);
  }

  private arrange(input: CounterInput): void {
    const nodes = input.devs.map((card) => {
      const node = this.devs.get(card.id) ?? new DevNode(card.id, this.actions);
      if (!this.devs.has(card.id)) {
        this.devs.set(card.id, node);
        this.dress(node.face);
      }
      return node.element;
    });
    const ficha = (id: string, name: string): void => { this.actions.ficha(id, name); };
    if (this.manager?.id !== input.manager.id) {
      this.manager = this.dress(new Face(input.manager.id, ficha));
      this.managerItem.replaceChildren(
        this.manager.element,
        el("div", { className: "card-body" }, el("div", { className: "card-head" }, this.managerName, this.managerTag), this.managerWith, this.managerButtons),
      );
    }
    if (this.guard?.id !== input.guard.id) {
      this.guard = this.dress(new Face(input.guard.id, ficha));
      this.guardItem.replaceChildren(this.guard.element, this.guardName, this.guardLine);
    }
    this.element.style.setProperty("--devs", String(Math.max(1, nodes.length)));
    this.people.replaceChildren(...nodes, this.managerItem, this.guardItem);
  }

  private dress(face: Face): Face {
    if (this.art !== undefined) {
      face.dress(this.art);
    }
    return face;
  }

  private renderManager(card: ManagerCard): void {
    const key = JSON.stringify(card);
    if (key === this.shownManager) {
      return; // refazer o botão sem mudança engoliria cliques
    }
    this.shownManager = key;
    this.manager?.show(card.name);
    this.managerItem.classList.toggle("mine", card.mine);
    setText(this.managerName, card.name);
    this.managerTag.hidden = card.tag === undefined;
    this.managerTag.classList.toggle("you", card.mine);
    setText(this.managerTag, card.tag ?? "");
    this.managerWith.hidden = card.with === undefined;
    setText(this.managerWith, card.with === undefined ? "" : `com ${card.with}`);
    if (card.button === undefined) {
      this.managerButtons.replaceChildren(el("span", { className: "card-watch" }, "Você só assiste"));
      return;
    }
    const { verb, label, enabled } = card.button;
    const take = plain(`retro-take${verb === "Soltar" ? " release" : ""}`, () => {
      if (verb === "Soltar") {
        this.actions.release();
      } else if (verb === "Tomar") {
        this.actions.take();
      } else {
        this.actions.assume();
      }
    });
    take.textContent = verb;
    setLabel(take, label);
    take.disabled = !enabled;
    if (!card.mine) {
      this.managerButtons.replaceChildren(take);
      return;
    }
    const talk = plain("retro-take speak", () => { this.actions.speak(); });
    talk.append("Falar", keyTip("F"));
    talk.title = "Falar com quem está no escritório";
    talk.disabled = !enabled;
    this.managerButtons.replaceChildren(talk, take);
  }

  private renderWorkshop(card: WorkshopCard | undefined): void {
    const key = JSON.stringify(card ?? null);
    if (key === this.shownWorkshop) {
      return;
    }
    this.shownWorkshop = key;
    this.workshopBox.hidden = card === undefined;
    if (card === undefined) {
      return;
    }
    setLabel(this.workshop, card.summary);
    const [first, ...rest] = card.others;
    const calm = card.named.length === 0 && first !== undefined;
    const rows = calm
      ? [this.robotRow({ ...first, name: "Oficina", line: `${String(card.all.length)} parado${card.all.length === 1 ? "" : "s"}` })]
      : card.named.map((robot) => this.robotRow(robot));
    // Com dois pelo nome, a fila não cabe: os outros ficam na lista.
    const queue = calm ? rest : card.named.length > 1 ? [] : card.others;
    this.workshop.replaceChildren(...rows, el("span", { className: "workshop-queue" }, ...queue.map((robot) => robotFace(this.art, robot.id))));
    this.workshopList.replaceChildren(
      ...card.all.map((robot) => el("li", { className: robot.line }, robotFace(this.art, robot.id), el("b", {}, robot.name), el("span", {}, robot.line))),
    );
  }

  private listRobots(open: boolean): void {
    this.workshopList.hidden = !open;
    this.workshop.setAttribute("aria-expanded", open ? "true" : "false");
  }

  private robotRow(robot: RobotView): HTMLElement {
    const line = robot.line === "falhou" ? "✕ falhou" : robot.line;
    return el("span", { className: `workshop-row ${robot.line}` }, robotFace(this.art, robot.id), el("span", {}, el("b", {}, robot.name), el("span", {}, line)));
  }
}
