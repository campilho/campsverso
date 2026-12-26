/** A conversa da tela retrô (docs/design/briefing-tela.md, §3.5): o cabeçalho com quem está na sala,
 * a fila das mãos, o registro das falas e dos fatos do quadro, e a linha de escrever.
 *
 * No monitor maior ela é um painel sobre o quadro, que o quadrado da barra abre e fecha
 * (docs/design/briefing-tela-6.md, §4); no iPad em pé e no celular, uma peça da coluna, com o
 * aumentar.
 *
 * A fala vai como hoje, um `say` do gerente; a primeira menção de quem está na sala vira o `to`, e,
 * sem menção, quem decide para quem vai é a tela de sempre (o dev). O kernel decide se ela vale. */
import { el } from "../dom.ts";
import { faceOf } from "./bits.ts";
import { Composer } from "./composer.ts";
import type { FaceCache } from "./faces.ts";
import { speechIcon } from "./pixels.ts";
import { peopleLine, splitMentions, type Person, type TalkLine } from "./talk.ts";

export interface TalkInput {
  /** O gerente está com quem joga, e a conexão está aberta. */
  readonly manager: boolean;
  readonly lines: readonly TalkLine[];
  /** Quem está na sala, menos quem joga: a pilha do cabeçalho e as sugestões. */
  readonly people: readonly Person[];
  /** Uma pergunta longa está aberta: as falas ficam atrás de "Ver as falas e falar". */
  readonly quiet: boolean;
  /** As falas novas, no botão que as mostra. */
  readonly unread: number;
}

export interface TalkActions {
  send(text: string, to: string | undefined): void;
  /** O "Fechar" e o Esc do painel. */
  close(): void;
  /** "Ver as falas e falar": fecha a mão aberta. */
  lines(): void;
}

const STACK = 4;

export class RetroTalk {
  readonly element: HTMLElement;
  private readonly faces: FaceCache;
  private readonly stack = el("span", { className: "retro-talk-faces" });
  private readonly who = el("span", { className: "retro-talk-who" });
  private readonly toggle = el("button", { className: "retro-button retro-talk-toggle" });
  private readonly closeButton = el("button", { className: "retro-button retro-talk-close" }, "Fechar");
  private readonly log = el("div", { className: "retro-talk-log" });
  private readonly composer: Composer;
  private readonly sendButton = el("button", { className: "retro-button retro-talk-send" }, "Enviar");
  private readonly more = el("button", { className: "retro-button retro-talk-more" });
  private readonly moreCount = el("span", {});
  /** A fila das mãos levantadas (o M29): a tela a põe aqui, entre o cabeçalho e as falas. */
  readonly handsSlot = el("div", { className: "retro-talk-raised" });
  private panel = false;
  private big = false;
  /** A conversa aumentou sozinha, por uma mão aberta (o M29). */
  private auto = false;
  /** A pessoa a diminuiu com a fila aberta: ela não aumenta sozinha de novo até a fila esvaziar. */
  private kept = false;
  private manager = false;
  /** A primeira fala nova quando o painel abriu: é onde a pessoa parou de ler. */
  private fresh: string | undefined;
  private shownLog = "";
  private shownHead = "";

  constructor(faces: FaceCache, actions: TalkActions) {
    this.faces = faces;
    this.composer = new Composer(faces, {
      id: "conversa",
      send: (text, to) => { actions.send(text, to); },
      escape: () => { actions.close(); },
      changed: () => { this.sendButton.classList.toggle("ready", this.composer.text !== ""); },
    });
    this.log.setAttribute("role", "log");
    this.log.setAttribute("aria-label", "As falas e os fatos do quadro");
    this.log.tabIndex = 0;
    this.sendButton.type = "button";
    this.sendButton.disabled = true;
    this.toggle.type = "button";
    this.toggle.addEventListener("click", () => {
      this.auto = false; // a escolha agora é da pessoa
      this.kept = this.big; // diminuiu com uma mão aberta: fica assim até a fila esvaziar
      this.setBig(!this.big);
    });
    this.closeButton.type = "button";
    this.closeButton.setAttribute("aria-label", "Fechar a conversa");
    const esc = el("kbd", { className: "retro-key" }, "Esc");
    esc.setAttribute("aria-hidden", "true");
    this.closeButton.append(esc);
    this.closeButton.addEventListener("click", () => { actions.close(); });
    this.more.type = "button";
    this.more.append(speechIcon(), el("b", {}, "Ver as falas e falar"), this.moreCount);
    this.more.addEventListener("click", () => {
      actions.lines();
      requestAnimationFrame(() => { this.focus(); });
    });
    this.sendButton.addEventListener("click", () => { this.composer.submit(); });
    this.element = el(
      "section",
      { className: "retro-talk" },
      el("header", { className: "retro-talk-head" }, el("h2", {}, "Conversa"), this.stack, this.who, this.toggle, this.closeButton),
      this.handsSlot,
      this.log,
      el("div", { className: "retro-talk-write" }, this.composer.list, this.composer.at, this.composer.field, this.sendButton),
      this.more,
    );
    this.element.setAttribute("aria-label", "Conversa");
    this.element.tabIndex = -1; // o foco vem para cá quando o painel abre
    this.setBig(false);
  }

  /** No monitor maior, o painel sobre o quadro; nos outros, a peça da coluna. */
  setPanel(panel: boolean): void {
    this.setBig(false);
    this.auto = false;
    this.panel = panel;
    this.element.classList.toggle("panel", panel);
    this.composer.field.rows = panel ? 2 : 1;
  }

  /** O painel abriu: as falas que chegaram desde a última vez ficam embaixo de "novas". */
  opened(fresh: string | undefined): void {
    this.fresh = fresh;
    this.shownLog = ""; // redesenha com a marca, e vai para o fim
  }

  render(input: TalkInput): void {
    if (input.manager !== this.manager) {
      this.manager = input.manager;
      this.sendButton.disabled = !input.manager;
    }
    this.composer.update(input.manager, input.people);
    this.element.classList.toggle("quiet", this.panel && input.quiet);
    this.moreCount.textContent = input.unread === 0 ? "" : `${String(input.unread)} nova${input.unread === 1 ? "" : "s"}`;
    const head = JSON.stringify([input.people, this.faces.version]);
    if (head !== this.shownHead) {
      this.shownHead = head;
      this.stack.replaceChildren(...input.people.slice(0, STACK).map((p) => faceOf(this.faces, p.id, p.name)));
      this.who.textContent = peopleLine(input.people);
    }
    const key = JSON.stringify([input.lines.map((line) => line.id), this.faces.version]);
    if (key !== this.shownLog) {
      const first = this.shownLog === "";
      this.shownLog = key;
      const atEnd = this.log.scrollHeight - this.log.scrollTop - this.log.clientHeight < 24;
      const mark = this.panel && this.fresh !== undefined ? this.mark() : undefined;
      const nodes = input.lines.flatMap((line) => (mark !== undefined && line.id === this.fresh ? [mark, this.line(line)] : [this.line(line)]));
      this.log.replaceChildren(...(nodes.length === 0 ? [el("p", { className: "retro-talk-empty" }, "Ninguém falou ainda.")] : nodes));
      // Fica no fim, a menos que a pessoa tenha subido para ler.
      if (first && mark?.isConnected === true) {
        this.log.scrollTo({ top: mark.offsetTop - this.log.offsetTop - 8, behavior: "instant" }); // onde parou de ler
      } else if (first || atEnd) {
        this.log.scrollTo({ top: this.log.scrollHeight, behavior: first ? "instant" : "auto" });
      }
    }
  }

  focus(): void {
    if (this.manager) {
      this.composer.field.focus();
    } else {
      this.log.focus();
    }
  }

  /** Com a fila das mãos à vista (o M29), a conversa da coluna aumenta sozinha: o cartão da pergunta
   * precisa de lugar, e a fila rola por dentro do painel. Quando a fila esvazia, ela volta ao tamanho
   * de antes; se a pessoa mexeu no botão no meio, vale a escolha dela. */
  fitRaised(open: boolean): void {
    if (this.panel) {
      return; // o painel já tem a altura do quadro
    }
    if (!open) {
      this.kept = false;
      if (this.auto) {
        this.auto = false;
        this.setBig(false);
      }
      return;
    }
    if (!this.big && !this.kept) {
      this.auto = true;
      this.setBig(true);
    }
  }

  /** A conversa normal (300 px) ou aumentada (520 px); com ela aumentada, o quadro vira uma fileira. */
  private setBig(big: boolean): void {
    this.big = big;
    this.element.classList.toggle("big", big);
    this.element.parentElement?.classList.toggle("talk-big", big);
    this.toggle.textContent = big ? "⌄ Diminuir" : "⌃ Aumentar";
    this.toggle.setAttribute("aria-label", big ? "Diminuir a conversa" : "Aumentar a conversa");
    this.toggle.setAttribute("aria-pressed", big ? "true" : "false");
  }

  private mark(): HTMLElement {
    const node = el("p", { className: "retro-talk-new" }, "novas");
    node.setAttribute("aria-label", "Falas novas daqui em diante");
    return node;
  }

  private line(line: TalkLine): HTMLElement {
    if (line.kind === "system") {
      const time = line.time !== "" && el("time", {}, line.time);
      return el("p", { className: "retro-sys" }, time, line.time === "" ? line.text : ` ${line.text}`);
    }
    const bubble = el(
      "div",
      { className: "retro-bubble" },
      ...splitMentions(line.text).map((part) => (part.mention ? el("span", { className: "retro-mention" }, part.text) : part.text)),
    );
    // A pergunta da mão (o M29, o passo 7b): a marca e o pedido, e a cor do cartão da fila; a
    // resposta diz também a quem vai ("Camps (telefone) → Tiago").
    const who = line.to === undefined ? line.name : `${line.name} → ${line.to}`;
    const name = line.hand === undefined ? who : `${who} · ✋ pedido ${String(line.hand)}`;
    const meta = el("div", { className: "retro-say-meta" }, line.time === "" ? name : `${name} · ${line.time}`);
    const question = line.hand !== undefined && line.to === undefined; // a resposta fica na cor de quem fala
    const kind = `retro-say${line.mine ? " mine" : ""}${question ? " hand" : ""}`;
    if (line.mine) {
      return el("div", { className: kind }, el("div", { className: "retro-say-body" }, bubble, meta));
    }
    return el("div", { className: kind }, faceOf(this.faces, line.who, line.name), el("div", { className: "retro-say-body" }, bubble, meta));
  }
}
