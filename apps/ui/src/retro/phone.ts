/** O celular (docs/design/briefing-tela-6.md, §5): a fila de rostos embaixo da sala, o pé com o Falar
 * sempre à mão, e a folha que sobe do pé, com o "Mais", a pessoa ou os robôs. As peças leem os mesmos
 * cartões da barra do computador (`cards.ts`), e cada botão chama uma ação da moldura.
 *
 * Os rostos e o pé nascem uma vez e se atualizam no lugar: refazer um botão engoliria o toque. */
import type { ObserverState } from "@campsverso/contracts";

import type { ArtManifest } from "../art/manifest.ts";
import { el } from "../dom.ts";
import { ofName } from "../locale.ts";
import { Portrait } from "../panels/portrait.ts";
import { plainButton, segmentsBar, swap } from "./bits.ts";
import { faceLine, taskOf, whoOf, type DevCard, type WorkshopCard } from "./cards.ts";
import { HAND, TalkSquare, plain, robotFace, setLabel, setText, type CounterActions, type CounterInput } from "./counter.ts";
import { FosPortrait } from "./fosportrait.ts";
import { actionIcon } from "./icons.ts";
import type { ProjectChip } from "./mural.ts";
import { whoHead, type WhoView } from "./who.ts";

export interface PhoneActions extends CounterActions {
  write(): void;
  project(): void;
  fos(): void;
  help(): void;
  exit(): void;
  view(target: "player" | "operator"): void;
}

export interface PhoneInput {
  readonly state: ObserverState;
  readonly cards: CounterInput;
  readonly who: WhoView | undefined;
  readonly project: ProjectChip | undefined;
  readonly fos: { readonly state: string; readonly waiting: number } | undefined;
  /** O papel tem a visão do operador. */
  readonly switchable: boolean;
}

type Sheet = { readonly kind: "mais" } | { readonly kind: "pessoa"; readonly id: string } | { readonly kind: "oficina" };

/** O busto da folha, em 3x: o CSS o encolhe sem borrar. */
const FACE_PX = 120;

function portraitOf(art: ArtManifest | undefined, id: string): HTMLElement {
  const picture = new Portrait(FACE_PX, "span");
  const box = el("span", { className: "phone-portrait" }, picture.element);
  if (art !== undefined) {
    picture.setArt(art, id);
    box.style.background = art.avatars?.[id]?.color ?? "";
  }
  return box;
}

/** Um rosto da fila: o toque abre a folha da pessoa. */
class FaceButton {
  readonly element: HTMLElement;
  readonly button: HTMLButtonElement;
  private readonly picture = el("span", { className: "phone-face-picture" });
  private readonly name = el("b", {});
  private readonly line = el("span", { className: "phone-face-line" });
  private readonly hand = el("span", { className: "card-hand" });

  constructor(onClick: () => void) {
    this.button = plain("phone-face", onClick);
    this.button.setAttribute("aria-haspopup", "dialog");
    this.button.append(this.picture, this.name, this.line, this.hand);
    this.element = el("li", {}, this.button);
  }

  dress(picture: HTMLElement, art: ArtManifest | undefined): void {
    this.picture.replaceChildren(picture);
    this.hand.replaceChildren(actionIcon(art, HAND));
  }

  show(mood: string, name: string, line: string, label: string): void {
    this.button.dataset.mood = mood;
    setText(this.name, name);
    setText(this.line, line);
    setLabel(this.button, label);
  }
}

export class Phone {
  readonly faces = el("ul", { className: "phone-faces" });
  readonly foot = el("nav", { className: "phone-foot" });
  /** Os botões do relógio do sandbox, que no celular ficam no "Mais". */
  readonly clockSlot = el("div", { className: "phone-clock" });
  private readonly sheet = el("dialog", { className: "phone-sheet" });
  private readonly actions: PhoneActions;
  private readonly view: "player" | "operator";
  private readonly devs = new Map<string, FaceButton>();
  private readonly workshop = new FaceButton(() => { this.open({ kind: "oficina" }); });
  private readonly square = new TalkSquare(() => { this.actions.toggleTalk(); });
  private readonly main = el("div", { className: "phone-main" });
  private readonly write: HTMLButtonElement;
  private readonly more: HTMLButtonElement;
  private art: ArtManifest | undefined;
  private last: PhoneInput | undefined;
  private shownOrder = "";
  private shownRobot = "";
  private shownMain = "";
  private shownSheet = "";
  private current: Sheet = { kind: "mais" };

  constructor(parent: HTMLElement, view: "player" | "operator", actions: PhoneActions) {
    this.view = view;
    this.actions = actions;
    this.faces.setAttribute("aria-label", "Quem está no escritório");
    this.foot.setAttribute("aria-label", "A barra do escritório");
    this.write = plain("phone-tool", () => { this.actions.write(); });
    this.write.append(el("i", { className: "phone-write-icon" }), "Pedido");
    this.write.setAttribute("aria-label", "Escrever pedido");
    this.more = plain("phone-tool", () => { this.open({ kind: "mais" }); });
    this.more.append(el("i", { className: "phone-more-icon" }), "Mais");
    this.more.setAttribute("aria-haspopup", "dialog");
    this.foot.append(this.square.element, this.main, this.write, this.more);
    this.sheet.setAttribute("aria-modal", "true");
    // O teclado anda com o avatar: dentro da folha, ele para aqui.
    this.sheet.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.sheet.addEventListener("click", (event) => {
      if (event.target === this.sheet) {
        this.close(); // o toque fora da folha
      }
    });
    parent.append(this.sheet);
  }

  setArt(art: ArtManifest): void {
    this.art = art;
    this.square.setArt(art);
    this.shownOrder = this.shownRobot = this.shownMain = this.shownSheet = "";
    this.devs.clear();
    if (this.last !== undefined) {
      this.render(this.last);
    }
  }

  setTalk(open: boolean): void {
    this.square.setOpen(open);
  }

  /** O foco volta ao quadrado quando a conversa fecha. */
  focusTalk(): void {
    this.square.element.focus();
  }

  /** O foco volta ao rosto quando a ficha fecha; o gerente e o vigia estão no "Mais". */
  focusPortrait(id: string): void {
    (this.devs.get(id)?.button ?? this.more).focus();
  }

  render(input: PhoneInput): void {
    this.last = input;
    this.renderFaces(input.cards);
    this.square.update(input.cards.talk);
    this.renderMain(input.cards);
    this.renderSheet(input);
  }

  close(): void {
    if (this.sheet.open) {
      this.sheet.close();
    }
  }

  private open(sheet: Sheet): void {
    this.current = sheet;
    this.shownSheet = "";
    if (!this.sheet.open) {
      this.sheet.showModal();
    }
    if (this.last !== undefined) {
      this.renderSheet(this.last);
    }
    this.sheet.scrollTop = 0;
  }

  /** Fecha a folha e faz o que o botão diz. */
  private then(action: () => void): () => void {
    return () => {
      this.close();
      action();
    };
  }

  private renderFaces(cards: CounterInput): void {
    const order = JSON.stringify([cards.devs.map((dev) => dev.id), cards.workshop !== undefined]);
    if (order !== this.shownOrder) {
      this.shownOrder = order;
      for (const { id } of cards.devs) {
        if (!this.devs.has(id)) {
          const face = new FaceButton(() => { this.open({ kind: "pessoa", id }); });
          face.button.dataset.personId = id;
          face.dress(portraitOf(this.art, id), this.art);
          this.devs.set(id, face);
        }
      }
      this.faces.replaceChildren(...cards.devs.flatMap(({ id }) => this.devs.get(id)?.element ?? []), ...(cards.workshop === undefined ? [] : [this.workshop.element]));
    }
    for (const card of cards.devs) {
      this.devs.get(card.id)?.show(card.mood, card.name, faceLine(card), `${card.name}: ${[card.line, ...card.notes].join(", ")}`);
    }
    if (cards.workshop !== undefined) {
      this.renderRobot(cards.workshop);
    }
  }

  /** A oficina: o robô que falhou, ou o que trabalha; sem nenhum, ela está parada. */
  private renderRobot(card: WorkshopCard): void {
    const robot = card.named[0];
    const id = (robot ?? card.all[0])?.id ?? "";
    if (id !== this.shownRobot) {
      this.shownRobot = id;
      this.workshop.dress(robotFace(this.art, id), this.art);
    }
    const line = robot === undefined ? "parada" : robot.line === "falhou" ? "✕ falhou" : robot.line;
    this.workshop.show(robot?.line ?? "parada", robot?.name ?? "Oficina", line, card.summary);
  }

  /** O meio do pé: falar, assumir, tomar, ou só assistir. */
  private renderMain(cards: CounterInput): void {
    const { manager } = cards;
    this.write.hidden = !manager.mine;
    this.write.disabled = !cards.connected;
    const key = JSON.stringify(manager);
    if (key === this.shownMain) {
      return;
    }
    this.shownMain = key;
    if (manager.button === undefined) {
      this.main.replaceChildren(el("span", { className: "phone-watch" }, "Você só assiste"));
      return;
    }
    const { verb, label, enabled } = manager.button;
    const act = manager.mine ? () => { this.actions.speak(); } : verb === "Tomar" ? () => { this.actions.take(); } : () => { this.actions.assume(); };
    const button = plain("phone-act", act);
    button.append(portraitOf(this.art, manager.id), el("span", {}, manager.mine ? "Falar" : verb, manager.with !== undefined && el("small", {}, `com ${manager.with}`)));
    button.disabled = !enabled;
    setLabel(button, manager.mine ? "Falar com quem está no escritório" : label);
    this.main.replaceChildren(button);
  }

  // ---------------------------------------------------------------- a folha

  private renderSheet(input: PhoneInput): void {
    if (!this.sheet.open) {
      return;
    }
    const sheet = this.current;
    const dev = sheet.kind === "pessoa" ? input.cards.devs.find((card) => card.id === sheet.id) : undefined;
    const task = dev === undefined ? undefined : taskOf(input.state, dev.id);
    const { manager, guard, workshop, connected } = input.cards;
    const key = JSON.stringify(
      sheet.kind === "mais" ? [sheet, input.who, input.project, input.fos, input.switchable, manager, guard.name] : [sheet, dev, task, manager.mine, connected, sheet.kind === "oficina" ? workshop : null],
    );
    if (key === this.shownSheet) {
      return;
    }
    this.shownSheet = key;
    const [label, content] =
      sheet.kind === "mais" ? ["Mais", this.moreSheet(input)] as const : dev !== undefined ? [dev.name, this.personSheet(dev, task, manager.mine, connected)] as const : ["A oficina", this.robotsSheet(workshop)] as const;
    this.sheet.setAttribute("aria-label", label);
    swap(this.sheet, el("div", { className: "phone-sheet-body" }, ...content));
  }

  private closeButton(): HTMLButtonElement {
    return plainButton("Fechar", "phone-close", () => { this.close(); }, true, "fechar");
  }

  private row(keep: string, icon: HTMLElement, title: string, note: string, action: () => void, extra?: HTMLElement, enabled = true): HTMLButtonElement {
    const node = plain("phone-row", this.then(action));
    node.dataset.keep = keep;
    node.disabled = !enabled;
    node.append(el("span", { className: "phone-row-icon" }, icon), el("span", { className: "phone-row-text" }, el("b", {}, title), note !== "" && el("span", {}, note)));
    if (extra !== undefined) {
      node.append(extra);
    }
    return node;
  }

  private moreSheet(input: PhoneInput): HTMLElement[] {
    const { manager, guard, connected } = input.cards;
    const nodes: HTMLElement[] = [];
    if (input.who !== undefined) {
      nodes.push(el("div", { className: "phone-who" }, whoHead(input.who), plainButton(input.who.exit, "who-exit", this.then(() => { this.actions.exit(); }), input.who.enabled, "sair")));
    }
    if (manager.mine) {
      nodes.push(this.row("soltar", portraitOf(this.art, manager.id), "Soltar o gerente", "A sala continua sem ele", () => { this.actions.release(); }, undefined, connected));
    }
    const { project } = input;
    const counted = project !== undefined && project.segments.length > 0;
    const note = project === undefined ? "Nenhum na tela" : [counted ? `${project.count} aceitos` : project.count, project.money].filter((part) => part !== "").join(" · ");
    nodes.push(this.row("projeto", el("i", { className: "retro-project-icon" }), project?.title ?? "Projeto", note, () => { this.actions.project(); }, counted ? segmentsBar(project.segments, project.count) : undefined));
    if (input.fos !== undefined) {
      const face = new FosPortrait();
      if (this.art !== undefined) {
        face.setArt(this.art);
      }
      face.show(input.fos.state);
      const { waiting } = input.fos;
      nodes.push(this.row("fos", face.element, "FOS 9000", waiting === 0 ? "" : `${String(waiting)} ${waiting === 1 ? "espera" : "esperam"} a revisão`, () => { this.actions.fos(); }));
    }
    nodes.push(this.row("comandos", el("i", { className: "phone-help-icon" }, "?"), "Os comandos", "", () => { this.actions.help(); }));
    // No computador, a ficha dos dois abre pelo rosto na barra; aqui, eles não têm rosto.
    nodes.push(
      el(
        "div",
        { className: "phone-pair" },
        ...[manager, guard].map(({ id, name }) => {
          const open = plainButton(`Ficha ${ofName(id, name)}`, "", this.then(() => { this.actions.ficha(id, name); }), true, `ficha-${id}`);
          open.setAttribute("aria-label", `Ver a ficha ${ofName(id, name)}`);
          return open;
        }),
      ),
    );
    if (input.switchable) {
      const side = (target: "player" | "operator", name: string): HTMLButtonElement => {
        const node = plainButton(name, "", this.then(() => { this.actions.view(target); }), true, target);
        node.setAttribute("aria-pressed", String(this.view === target));
        return node;
      };
      nodes.push(el("div", { className: "phone-views" }, side("player", "Jogador"), side("operator", "Operador")));
    }
    nodes.push(this.clockSlot, this.closeButton());
    return nodes;
  }

  private personSheet(card: DevCard, task: string | undefined, manager: boolean, connected: boolean): HTMLElement[] {
    const { id, name, hand } = card;
    // O pedido da mão vai na linha de baixo, com o título.
    const notes = card.mood === "mao" ? card.notes.slice(-1) : card.notes;
    const nodes: HTMLElement[] = [
      el("div", { className: "phone-person" }, portraitOf(this.art, id), el("div", {}, el("h2", {}, name), el("p", {}, [card.line, ...notes].join(" · "))), this.closeButton()),
    ];
    if (task !== undefined) {
      nodes.push(el("p", { className: "phone-task" }, task));
    }
    if (hand !== undefined) {
      const answer = plainButton(manager ? "Responder" : "Ver a pergunta", manager ? "primary phone-answer" : "phone-answer", this.then(() => { this.actions.answer(hand); }), true, "responder");
      answer.prepend(el("span", { className: "phone-hand" }, actionIcon(this.art, HAND)));
      nodes.push(answer);
    }
    const screen = plainButton("Ver a tela", "", this.then(() => { this.actions.screen(id); }), true, "tela");
    screen.setAttribute("aria-label", `Ver a tela ${ofName(id, name)}`);
    const ficha = plainButton("Ver a ficha", "", this.then(() => { this.actions.ficha(id, name); }), true, "ficha");
    ficha.setAttribute("aria-label", `Ver a ficha ${ofName(id, name)}`);
    nodes.push(el("div", { className: "phone-pair" }, screen, ficha));
    if (card.summon !== undefined && manager) {
      const calls = card.summon === "summon";
      nodes.push(plainButton(`${calls ? "Convocar" : "Dispensar"} ${whoOf(card)}`, calls ? "primary" : "", this.then(() => {
        if (calls) {
          this.actions.summon(id);
        } else {
          this.actions.dismiss(id);
        }
      }), connected, "convocar"));
    }
    return nodes;
  }

  private robotsSheet(card: WorkshopCard | undefined): HTMLElement[] {
    const robots = card?.all ?? [];
    return [
      el("div", { className: "phone-person" }, el("div", {}, el("h2", {}, "A oficina")), this.closeButton()),
      el("ul", { className: "workshop-list" }, ...robots.map((robot) => el("li", { className: robot.line }, robotFace(this.art, robot.id), el("b", {}, robot.name), el("span", {}, robot.line)))),
    ];
  }
}
