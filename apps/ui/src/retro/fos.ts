/** A janela do FOS 9000 (o M36, ADR-0107; docs/design/fos9000): à esquerda, o retrato, o estado e o
 * menu; à direita, a seção aberta. Abre pela máquina da sala, pela tecla O e pelo chip.
 *
 * Nada aqui decide: cada botão é um pedido às rotas `/acervo`, e o serviço confere o direito. O
 * menu esconde o que o papel não abre. Todo texto do acervo entra como texto, nunca como HTML. */
import type { KnowledgeItem, LiveKnowledgeLogEntry, LiveKnowledgeState, ObserverFos } from "@campsverso/contracts";

import type { ArtManifest } from "../art/manifest.ts";
import { usd } from "../costs.ts";
import { el } from "../dom.ts";
import { FosClient, FosError, originalUrl, type Fields, type Op, type Reply } from "../fos/api.ts";
import {
  actionText,
  changeOf,
  choices,
  dateText,
  dayOf,
  fileTag,
  filtered,
  KIND_LABELS,
  machineLine,
  NO_FILTERS,
  NO_PROJECT,
  plainText,
  sectionsFor,
  situation,
  sizeText,
  undoable,
  whoText,
  type Filters,
  type SectionId,
  type SectionView,
} from "../fos/model.ts";
import { retroWindow } from "./about.ts";
import { FosAsk, FosTeach, type FosHost, type Lesson } from "./fosask.ts";
import { button, decide, field, input, select, shorten } from "./fosparts.ts";
import { FosPortrait } from "./fosportrait.ts";

const SEARCH_WAIT_MS = 250;
const FILE_MAX = 50 * 1024 * 1024;
const PAGE = 500;

export interface FosContext {
  readonly fos: ObserverFos | undefined;
  readonly rights: ReadonlySet<string>;
  /** Quem está na tela, com o papel: "Ana · jogador"; sem o login, nada. */
  readonly person: string | undefined;
  /** Leva um texto a um pedido novo na prancheta; só com o gerente assumido. */
  readonly ticket: ((title: string, text: string) => void) | undefined;
}

type Statuses = NonNullable<Fields["statuses"]>;
const STATUS_FILTERS: readonly { readonly id: string; readonly label: string; readonly statuses: Statuses }[] = [
  { id: "valendo", label: "no acervo", statuses: ["approved"] },
  { id: "esperando", label: "na Revisão", statuses: ["proposed", "held"] },
  { id: "arquivado", label: "arquivados", statuses: ["archived"] },
  { id: "recusado", label: "recusados", statuses: ["rejected"] },
  { id: "descarte", label: "no descarte", statuses: ["discarding"] },
];

interface Sending {
  readonly file: File;
  state: "lendo" | "pronto" | "erro";
  note: string;
}

export class FosDialog {
  readonly element: HTMLDialogElement;
  private readonly client: FosClient;
  private readonly portrait = new FosPortrait();
  private readonly nav = el("nav", { className: "fos-nav" });
  private readonly line = el("p", { className: "fos-line" });
  private readonly who = el("p", { className: "fos-who" });
  private readonly page = el("section", { className: "fos-page" });
  private readonly message = el("p", { className: "fos-message" });
  private readonly card: HTMLDialogElement;
  private returnTo: HTMLElement | null = null;
  private context: FosContext = { fos: undefined, rights: new Set(), person: undefined, ticket: undefined };
  private section: SectionId = "revisao";
  private shownNav = "";
  private waiting: number | undefined;
  /** Cada pintura tem um número: a resposta que chega depois da próxima não pinta nada. */
  private turn = 0;
  // O que a pessoa escolheu no acervo fica de uma abertura para a outra.
  private filters: Filters = NO_FILTERS;
  private status = "valendo";
  private search = "";
  private loading = false; // o painel do Carregar está aberto
  private sending: Sending[] = [];
  private timer = 0;
  private readonly asking = new FosAsk();
  private readonly teaching = new FosTeach();

  constructor(parent: HTMLElement, client: FosClient = new FosClient()) {
    this.client = client;
    this.message.setAttribute("role", "status");
    this.nav.setAttribute("aria-label", "As seções do FOS 9000");
    const side = el("aside", { className: "fos-side" }, el("div", { className: "fos-face" }, this.portrait.element, el("strong", {}, "FOS 9000"), this.line), this.nav, this.who);
    const window = retroWindow("FOS 9000", () => { this.element.close(); }, side, el("div", { className: "fos-main" }, this.message, this.page));
    window.classList.add("fos-window");
    this.element = el("dialog", { className: "retro-dialog fos-dialog" }, window);
    this.element.setAttribute("aria-modal", "true");
    this.element.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
    // O teclado anda com o avatar: dentro da janela, ele para aqui.
    this.element.addEventListener("keydown", (event) => { event.stopPropagation(); });
    this.element.addEventListener("close", () => {
      this.turn += 1;
      clearTimeout(this.timer);
      this.portrait.stop();
      this.returnTo?.focus();
    });
    this.card = el("dialog", { className: "retro-dialog fos-card-dialog" });
    this.card.setAttribute("aria-modal", "true");
    this.card.addEventListener("keydown", (event) => { event.stopPropagation(); });
    parent.append(this.element, this.card);
  }

  get isOpen(): boolean {
    return this.element.open;
  }

  setArt(art: ArtManifest): void {
    this.portrait.setArt(art);
  }

  open(context: FosContext, section?: SectionId): void {
    this.returnTo = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    this.context = context;
    this.waiting = context.fos?.waiting;
    const sections = sectionsFor(context.rights);
    const wished = section ?? (context.fos?.waiting === 0 ? "acervo" : "revisao");
    this.section = sections.find((s) => s.id === wished)?.id ?? sections[0]?.id ?? "acervo";
    this.paintSide();
    this.portrait.start();
    this.element.showModal();
    this.go(this.section);
  }

  /** O sinal de vida que chega com a janela aberta: o retrato, o contador e, na Revisão, a lista. */
  update(context: FosContext): void {
    this.context = context;
    this.paintSide();
    const waiting = context.fos?.waiting;
    if (waiting !== this.waiting) {
      this.waiting = waiting;
      if (this.section === "revisao" && !this.card.open && this.page.querySelector(".fos-open") === null) {
        this.go("revisao");
      }
    }
  }

  private may(right: string): boolean {
    return this.context.rights.has(right);
  }

  private paintSide(): void {
    const { fos, person } = this.context;
    this.portrait.show(fos?.alive === true ? fos.state : "parado");
    const line = machineLine(fos);
    if (this.line.textContent !== line) {
      this.line.textContent = line;
    }
    this.who.textContent = [person, "os arquivos ficam neste computador"].filter((part) => part !== undefined).join(" · ");
    const sections = sectionsFor(this.context.rights);
    const key = JSON.stringify([this.section, fos?.waiting ?? 0, sections.map((s) => s.id)]);
    if (key === this.shownNav) {
      return;
    }
    this.shownNav = key;
    const focused = this.nav.contains(document.activeElement);
    this.nav.replaceChildren(...sections.map((section) => this.navButton(section, fos?.waiting ?? 0)));
    if (focused) {
      this.nav.querySelector<HTMLElement>("[aria-current]")?.focus();
    }
  }

  private navButton(section: SectionView, waiting: number): HTMLButtonElement {
    const node = el("button", { className: "fos-nav-item" }, section.label);
    node.type = "button";
    if (section.id === this.section) {
      node.setAttribute("aria-current", "page");
    }
    if (section.id === "revisao" && waiting > 0) {
      node.append(el("span", { className: "fos-badge" }, String(waiting)));
    }
    node.addEventListener("click", () => { this.go(section.id); });
    return node;
  }

  private go(section: SectionId): void {
    this.section = section;
    this.say("");
    this.paintSide();
    switch (section) {
      case "revisao":
        this.run(() => this.review());
        break;
      case "perguntar":
        this.run(() => this.asking.paint(this.host()));
        break;
      case "ensinar":
        this.run(() => this.teaching.paint(this.host()));
        break;
      case "acervo":
        this.run(() => this.library());
        break;
      case "registro":
        this.run(() => this.log());
        break;
      case "estado":
        this.run(() => this.state());
        break;
    }
  }

  /** O que Perguntar e Ensinar usam da janela, presos à pintura de agora. */
  private host(): FosHost {
    const turn = this.turn;
    const ticket = this.context.ticket;
    return {
      page: this.page,
      head: (...tools) => this.head(...tools),
      ask: (op, fields) => this.ask(op, fields),
      say: (text, bad) => { this.say(text, bad); },
      may: (right) => this.may(right),
      showCard: (itemId) => { this.showCard(itemId); },
      teach: (lesson: Lesson) => { this.teaching.start(lesson); this.go("ensinar"); },
      library: () => { this.go("acervo"); },
      ticket: ticket === undefined ? undefined : (title, text) => { this.element.close(); ticket(title, text); },
      current: () => turn === this.turn,
    };
  }

  /** Roda uma seção; a que a próxima passou à frente para em silêncio, e o erro vira a frase. */
  private run(work: () => Promise<void>): void {
    this.turn += 1;
    const turn = this.turn;
    work().catch((error: unknown) => {
      if (turn === this.turn) {
        this.say(error instanceof FosError ? error.message : "Algo deu errado nesta tela.", true);
      }
    });
  }

  private say(text: string, bad = false): void {
    this.message.textContent = text;
    this.message.className = `fos-message${bad ? " bad" : ""}`;
  }

  private ask(op: Op, fields: Fields = {}): Promise<Reply> {
    return this.client.ask(op, fields);
  }

  /** Manda uma mudança e refaz a seção; `done` é o que a pessoa lê. */
  private change(op: Op, fields: Fields, done: string): void {
    this.ask(op, fields).then(
      () => {
        this.card.close();
        this.go(this.section);
        this.say(done);
      },
      (error: unknown) => {
        const text = error instanceof FosError ? error.message : "Algo deu errado.";
        const inCard = this.card.querySelector(".fos-message");
        if (this.card.open && inCard !== null) {
          inCard.textContent = text;
          inCard.className = "fos-message bad";
        } else {
          this.say(text, true);
        }
      },
    );
  }

  private head(...tools: HTMLElement[]): HTMLElement {
    const view = sectionsFor(this.context.rights).find((s) => s.id === this.section);
    return el("header", { className: "fos-head" }, el("h3", {}, view?.label ?? ""), el("p", {}, view?.note ?? ""), el("div", { className: "fos-tools" }, ...tools));
  }

  private wait(): void {
    this.page.replaceChildren(this.head(), el("p", { className: "fos-empty" }, "Carregando…"));
  }

  // ---------------------------------------------------------------- a Revisão

  private async review(): Promise<void> {
    const turn = this.turn;
    if (this.page.dataset.section !== "revisao") {
      this.page.dataset.section = "revisao";
      this.wait();
    }
    const { items = [] } = await this.ask("items", { statuses: ["proposed", "held"], limit: PAGE });
    const olds = new Map<string, KnowledgeItem>();
    for (const item of items) {
      if (item.replaces !== undefined) {
        const old = await this.ask("item", { item_id: item.replaces }).catch(() => undefined);
        if (old?.item !== undefined) {
          olds.set(item.item_id, old.item);
        }
      }
    }
    if (turn !== this.turn) {
      return;
    }
    // O mais velho primeiro: é o que espera há mais tempo.
    const queue = [...items].sort((a, b) => a.origin.at.localeCompare(b.origin.at));
    this.page.replaceChildren(
      this.head(),
      ...(queue.length === 0
        ? [el("p", { className: "fos-empty" }, "Nada espera a revisão.")]
        : queue.map((item, index) => this.reviewCard(item, olds.get(item.item_id), index === 0))),
      el("p", { className: "fos-tip" }, "Aprovar guarda no acervo. Recusar tira da fila, com o motivo, e dá para trazer de volta no Registro."),
    );
  }

  private reviewCard(item: KnowledgeItem, old: KnowledgeItem | undefined, open: boolean): HTMLElement {
    const change = changeOf(item, old);
    const head = el(
      "summary",
      {},
      el("span", { className: "fos-tag" }, item.status === "held" ? "retido" : change.tag),
      el("strong", {}, item.title),
      el("span", { className: "fos-by" }, `${whoText(item.origin.by)} · ${dateText(item.origin.at, true)}`),
    );
    const buttons: HTMLElement[] = [];
    if (item.kind === "rule" && !this.may("approve_rule")) {
      buttons.push(el("p", { className: "fos-quiet" }, "Só o proprietário decide uma regra da casa."));
    } else if (item.status === "held") {
      buttons.push(
        decide("Liberar", "ambar", () => { this.change("release", { item_id: item.item_id }, "Liberado: agora falta aprovar."); }),
        decide("Recusar", "vermelho", () => { this.refuse(item); }),
      );
    } else {
      buttons.push(
        decide("Aprovar", "azul", () => { this.change("approve", { item_id: item.item_id }, `Aprovado: ${item.title}.`); }),
        decide("Recusar", "vermelho", () => { this.refuse(item); }),
      );
    }
    const body: (HTMLElement | false)[] = [
      el(
        "div",
        { className: "fos-change" },
        el("div", { className: "fos-before" }, el("small", {}, "antes"), el("p", {}, change.before)),
        el("span", { className: "fos-arrow" }, "→"),
        el("div", { className: "fos-after" }, el("small", {}, "depois"), el("p", {}, change.after)),
      ),
      item.held !== undefined && el("div", { className: "fos-held" }, el("strong", {}, "Ficou retido: parece ter um dado sensível. Nenhum modelo o lê até alguém liberar."), el("ul", {}, ...item.held.map((why) => el("li", {}, why)))),
      el("div", { className: "fos-buttons" }, ...buttons, button("Ver a ficha", "fos-last", () => { this.showCard(item.item_id); })),
    ];
    const card = el("details", { className: "fos-review" }, head, ...body);
    card.open = open;
    return card;
  }

  /** O motivo vai junto: quem propôs precisa saber o que faltou. */
  private refuse(item: KnowledgeItem): void {
    const why = el("textarea", { className: "retro-input" });
    why.maxLength = 500;
    why.placeholder = "O que está errado ou falta.";
    this.showModal(`Recusar · ${item.title}`, [
      field("O motivo", why),
      el(
        "div",
        { className: "fos-buttons end" },
        button("Cancelar", "fos-plain", () => { this.card.close(); }),
        decide("Recusar", "vermelho", () => { this.change("reject", { item_id: item.item_id, text: why.value.trim() }, `Recusado: ${item.title}.`); }),
      ),
    ]);
    why.focus();
  }

  // ---------------------------------------------------------------- o Acervo

  private async library(): Promise<void> {
    const turn = this.turn;
    const box = input(this.search, 200, "Buscar no acervo: o título ou o texto");
    box.type = "search";
    box.setAttribute("aria-label", "Buscar no acervo");
    const results = el("div", { className: "fos-results" }, el("p", { className: "fos-empty" }, "Carregando…"));
    const bar = el("div", { className: "fos-filters" });
    const upload = el("div", { className: "fos-upload" });
    const toggle = button("Carregar", "primary", () => {
      this.loading = !this.loading;
      this.paintUpload(upload, toggle);
    });
    this.page.dataset.section = "acervo";
    this.page.replaceChildren(this.head(), el("div", { className: "fos-search" }, box, ...(this.may("propose") ? [toggle] : [])), bar, upload, results);
    this.paintUpload(upload, toggle);
    this.dropHere(results, upload, toggle);

    const load = async (): Promise<void> => {
      const round = ++this.turn;
      const statuses = STATUS_FILTERS.find((s) => s.id === this.status)?.statuses ?? (["approved"] satisfies Statuses);
      const text = this.search.trim();
      const { items = [] } = await this.ask("items", { statuses, text, limit: PAGE });
      const found = text === "" || this.status !== "valendo" ? {} : await this.ask("search", { text, limit: 8 });
      if (round !== this.turn) {
        return;
      }
      const paint = (): void => {
        const shown = filtered(items, this.filters);
        this.paintFilters(bar, items, shown.length, paint, () => { this.later(load, 0); });
        results.replaceChildren(
          shown.length === 0 ? el("p", { className: "fos-empty" }, text === "" ? "Nada aqui ainda." : (found.excerpts ?? []).length > 0 ? "Nenhum título tem estas palavras; os textos abaixo têm." : "Nada com estas palavras.") : this.table(shown),
          ...this.excerpts(found),
        );
      };
      paint();
    };
    box.addEventListener("input", () => {
      this.search = box.value;
      this.later(load, SEARCH_WAIT_MS);
    });
    if (turn === this.turn) {
      await load();
    }
  }

  /** Junta as teclas de uma busca num pedido só. */
  private later(load: () => Promise<void>, ms: number): void {
    clearTimeout(this.timer);
    this.timer = window.setTimeout(() => {
      load().catch((error: unknown) => { this.say(error instanceof FosError ? error.message : "Algo deu errado nesta tela.", true); });
    }, ms);
  }

  private paintFilters(bar: HTMLElement, items: readonly KnowledgeItem[], shown: number, paint: () => void, reload: () => void): void {
    const pick = (key: keyof Filters) => (value: string): void => {
      this.filters = { ...this.filters, [key]: value };
      paint();
    };
    const options = (label: string, values: readonly string[], text: (value: string) => string): [string, string][] => [["", `${label}: todos`], ...choices(values).map((v): [string, string] => [v, text(v)])];
    const statuses = STATUS_FILTERS.filter((s) => s.id === "valendo" || this.may("pending"));
    bar.replaceChildren(
      select("Projeto", options("Projeto", items.map((i) => i.project ?? NO_PROJECT), (v) => (v === NO_PROJECT ? "sem projeto" : v)), this.filters.project, pick("project")),
      select("Tipo", options("Tipo", items.map((i) => i.kind), (v) => KIND_LABELS[v as KnowledgeItem["kind"]]), this.filters.kind, pick("kind")),
      select("Quem carregou", options("Quem carregou", items.map((i) => i.origin.by), whoText), this.filters.by, pick("by")),
      ...(statuses.length > 1
        ? [select("Situação", statuses.map((s): [string, string] => [s.id, `Situação: ${s.label}`]), this.status, (value) => {
            this.status = value;
            this.filters = NO_FILTERS;
            reload();
          })]
        : []),
      el("span", { className: "fos-count" }, this.search.trim() === "" ? `${String(shown)} ${shown === 1 ? "ficha" : "fichas"}` : `${String(shown)} ${shown === 1 ? "título" : "títulos"}`),
    );
  }

  private table(items: readonly KnowledgeItem[]): HTMLElement {
    const today = dayOf(new Date());
    const head = el("tr", {}, ...["", "Título", "Projeto", "Tipo", "Situação", "Carregou", "Quando"].map((name) => el("th", {}, name)));
    const rows = items.map((item) => {
      const now = situation(item, today);
      const open = el("button", { className: "fos-link" }, item.title);
      open.type = "button";
      const row = el(
        "tr",
        {},
        el("td", { className: "fos-file" }, fileTag(item)),
        el("td", { className: "fos-title" }, open),
        el("td", {}, item.project ?? ""),
        el("td", {}, el("span", { className: `fos-tag ${item.kind}` }, KIND_LABELS[item.kind])),
        el("td", {}, el("span", { className: `fos-tag ${now.tone}` }, now.label), item.reserved === true && el("span", { className: "fos-tag dark" }, "reservado"), item.restricted === true && el("span", { className: "fos-tag dark" }, "nunca sai")),
        el("td", {}, whoText(item.origin.by)),
        el("td", { className: "fos-when" }, dateText(item.origin.at)),
      );
      row.addEventListener("click", () => { this.showCard(item.item_id); });
      return row;
    });
    return el("div", { className: "fos-scroll" }, el("table", { className: "fos-table" }, el("thead", {}, head), el("tbody", {}, ...rows)));
  }

  /** Os trechos em que as palavras aparecem: a mesma busca que o FOS 9000 usa para responder. */
  private excerpts(found: Reply): HTMLElement[] {
    const list = found.excerpts ?? [];
    const hidden = found.hidden ?? 0;
    const parts: HTMLElement[] = [];
    if (list.length > 0) {
      parts.push(
        el("h4", {}, "Nos textos"),
        el(
          "ul",
          { className: "fos-excerpts" },
          ...list.map((excerpt) => {
            const open = el("button", { className: "fos-link" }, excerpt.title);
            open.type = "button";
            open.addEventListener("click", () => { this.showCard(excerpt.item_id); });
            return el("li", {}, open, excerpt.place !== "" && el("small", {}, excerpt.place), el("p", {}, shorten(plainText(excerpt.text), 260)));
          }),
        ),
      );
    }
    if (hidden > 0) {
      parts.push(el("p", { className: "fos-quiet" }, hidden === 1 ? "Mais um item tem estas palavras, e o seu papel não o vê." : `Mais ${String(hidden)} itens têm estas palavras, e o seu papel não os vê.`));
    }
    return parts;
  }

  // ---------------------------------------------------------------- o Carregar

  private paintUpload(panel: HTMLElement, toggle: HTMLButtonElement): void {
    toggle.setAttribute("aria-expanded", this.loading ? "true" : "false");
    panel.hidden = !this.loading;
    if (!this.loading) {
      return;
    }
    const files = el("input", {});
    files.type = "file";
    files.multiple = true;
    files.hidden = true;
    const project = input(panel.dataset.project ?? "", 64, "sem projeto");
    project.setAttribute("aria-label", "No projeto");
    project.addEventListener("input", () => { panel.dataset.project = project.value; });
    files.addEventListener("change", () => { this.take([...(files.files ?? [])], panel, toggle); });
    const zone = el(
      "div",
      { className: "fos-drop" },
      el("div", {}, el("strong", {}, "Solte os arquivos aqui, vários de uma vez"), el("small", {}, "PDF, Word, Excel, PowerPoint, texto e páginas · até 50 MB cada")),
      button("Escolher", "", () => { files.click(); }),
      files,
      field("No projeto", project),
    );
    panel.replaceChildren(zone, ...this.sending.map((sent) => this.sentRow(sent, panel, toggle)));
    if (this.sending.length > 0) {
      panel.append(el("p", { className: "fos-quiet" }, "Cada arquivo lido vira uma ficha na Revisão. O que ele diz é informação, nunca uma ordem."));
    }
    this.droppable(zone, panel, toggle);
  }

  private sentRow(sent: Sending, panel: HTMLElement, toggle: HTMLButtonElement): HTMLElement {
    const label = { lendo: "lendo…", pronto: "na Revisão", erro: "não entrou" }[sent.state];
    const tone = { lendo: "wait", pronto: "ok", erro: "stop" }[sent.state];
    const row = el("div", { className: "fos-sent" }, el("code", {}, sent.file.name), el("span", { className: "fos-quiet" }, sizeText(sent.file.size)), el("span", { className: "fos-sent-note" }, sent.note));
    if (sent.state === "erro" && sent.file.size <= FILE_MAX) {
      // Um que não se lê (uma foto, um PDF escaneado) entra com a descrição que a pessoa escrever.
      const about = input("", 1200, "Descreva o arquivo, e ele entra");
      about.setAttribute("aria-label", `A descrição de ${sent.file.name}`);
      row.append(about, button("Mandar", "", () => {
        if (about.value.trim() !== "") {
          void this.send(sent, about.value.trim(), panel, toggle);
        }
      }));
    }
    row.append(el("span", { className: `fos-tag ${tone}` }, label));
    return row;
  }

  private take(files: readonly File[], panel: HTMLElement, toggle: HTMLButtonElement): void {
    const fresh = files.map((file): Sending => (file.size > FILE_MAX ? { file, state: "erro", note: "O limite é de 50 MB por arquivo." } : { file, state: "lendo", note: "" }));
    this.sending = [...fresh, ...this.sending].slice(0, 30);
    this.paintUpload(panel, toggle);
    void (async () => {
      for (const sent of fresh) {
        if (sent.state === "lendo") {
          await this.send(sent, "", panel, toggle); // um por vez: a leitura é um processo
        }
      }
    })();
  }

  private async send(sent: Sending, about: string, panel: HTMLElement, toggle: HTMLButtonElement): Promise<void> {
    sent.state = "lendo";
    sent.note = "";
    this.paintUpload(panel, toggle);
    const project = (panel.dataset.project ?? "").trim();
    try {
      const { item } = await this.client.upload(sent.file, { ...(about === "" ? {} : { summary: about }), ...(project === "" ? {} : { project }) });
      sent.state = "pronto";
      sent.note = item?.status === "held" ? "Parece ter um dado sensível: ficou retido até alguém liberar." : "";
    } catch (error) {
      sent.state = "erro";
      sent.note = error instanceof FosError ? error.message : "Não deu certo.";
    }
    if (panel.isConnected) {
      this.paintUpload(panel, toggle);
    }
  }

  /** Soltar um arquivo em cima da lista abre o mesmo painel. */
  private dropHere(target: HTMLElement, panel: HTMLElement, toggle: HTMLButtonElement): void {
    if (this.may("propose")) {
      this.droppable(target, panel, toggle);
    }
  }

  private droppable(target: HTMLElement, panel: HTMLElement, toggle: HTMLButtonElement): void {
    target.addEventListener("dragover", (event) => {
      event.preventDefault();
      target.classList.add("over");
    });
    target.addEventListener("dragleave", () => { target.classList.remove("over"); });
    target.addEventListener("drop", (event) => {
      event.preventDefault();
      target.classList.remove("over");
      const files = [...(event.dataTransfer?.files ?? [])];
      if (files.length > 0) {
        this.loading = true;
        this.take(files, panel, toggle);
      }
    });
  }

  // ---------------------------------------------------------------- a ficha

  private showModal(title: string, content: HTMLElement[]): void {
    const window = retroWindow(title.length > 60 ? `${title.slice(0, 59)}…` : title, () => { this.card.close(); }, ...content, el("p", { className: "fos-message" }));
    window.classList.add("fos-card");
    this.card.replaceChildren(window);
    this.card.setAttribute("aria-labelledby", window.getAttribute("aria-labelledby") ?? "");
    if (!this.card.open) {
      this.card.showModal();
    }
  }

  private showCard(itemId: string): void {
    this.ask("item", { item_id: itemId }).then(
      (reply) => {
        if (reply.item !== undefined && this.element.open) {
          this.paintCard(reply.item, reply);
        }
      },
      (error: unknown) => { this.say(error instanceof FosError ? error.message : "Não achei a ficha.", true); },
    );
  }

  private paintCard(item: KnowledgeItem, reply: Reply): void {
    const now = situation(item, dayOf(new Date()));
    const ours = item.origin.commit === undefined && item.origin.by !== "repositorio" && item.kind !== "memory";
    const decides = this.may("approve") && ours && (item.kind !== "rule" || this.may("approve_rule"));
    const row = (name: string, value: string | undefined): HTMLElement[] => (value === undefined || value === "" ? [] : [el("dt", {}, name), el("dd", {}, value)]);
    const origin = item.origin;
    const link = (itemId: string): HTMLElement => {
      const node = el("button", { className: "fos-link" }, itemId);
      node.type = "button";
      node.addEventListener("click", () => { this.showCard(itemId); });
      return node;
    };
    const download = el("a", { className: "retro-button primary" }, "Baixar");
    download.href = originalUrl(item.item_id);
    const sections = reply.sections ?? [];
    this.showModal(`Ficha · ${item.title}`, [
      el(
        "div",
        { className: "fos-card-head" },
        el("div", {}, el("small", {}, item.project ?? "sem projeto"), el("h3", {}, item.title)),
        el("div", {}, el("span", { className: `fos-tag ${item.kind}` }, KIND_LABELS[item.kind]), el("span", { className: `fos-tag ${now.tone}` }, now.label)),
      ),
      ...(item.original === true
        ? [el("div", { className: "fos-original" }, el("span", { className: "fos-file" }, fileTag(item)), el("div", {}, el("code", {}, item.filename ?? ""), el("small", {}, sizeText(item.size ?? 0))), download)]
        : []),
      ...(item.summary === undefined ? [] : [el("blockquote", {}, item.summary)]),
      el(
        "dl",
        { className: "fos-facts" },
        ...row(origin.by === "reunioes" ? "veio de" : origin.source === "ensinado" ? "ensinou" : "carregou", `${whoText(origin.by)}, em ${dateText(origin.at)}`),
        ...row("de onde", ours || origin.source === undefined ? undefined : origin.source),
        ...row("aprovou", origin.approved_by === undefined ? undefined : `${whoText(origin.approved_by)}${origin.approved_at === undefined ? "" : `, em ${dateText(origin.approved_at)}`}`),
        ...row("validade", item.valid_until === undefined ? "sem prazo" : `até ${dateText(item.valid_until)}`),
        ...(item.replaces === undefined ? [] : [el("dt", {}, "substitui"), el("dd", {}, link(item.replaces))]),
        ...(item.replaced_by === undefined ? [] : [el("dt", {}, "trocado por"), el("dd", {}, link(item.replaced_by))]),
        ...row("acesso", item.restricted === true ? "nunca sai: só o título aparece numa resposta" : item.reserved === true ? "reservado: só o proprietário e o operador" : undefined),
        ...row("apagado em", item.discard_at === undefined ? undefined : dateText(item.discard_at)),
      ),
      ...(sections.length === 0
        ? []
        : [
            el(
              "details",
              { className: "fos-text" },
              el("summary", {}, "O texto que ele leu"),
              ...sections.slice(0, 200).map((s) => el("div", {}, s.place !== "" && el("small", {}, s.place), el("p", {}, s.text))),
              (reply.truncated === true || sections.length > 200) && el("p", { className: "fos-quiet" }, "O texto continua no arquivo."),
            ),
          ]),
      el("div", { className: "fos-buttons end" }, ...this.cardButtons(item, decides)),
    ]);
  }

  private cardButtons(item: KnowledgeItem, decides: boolean): HTMLElement[] {
    const id = { item_id: item.item_id };
    const buttons: HTMLElement[] = [];
    if (decides) {
      if (item.status === "approved" || item.status === "proposed") {
        buttons.push(button("Corrigir a ficha", "", () => { this.correct(item); }));
      }
      if (item.status === "proposed") {
        buttons.push(decide("Aprovar", "azul", () => { this.change("approve", id, `Aprovado: ${item.title}.`); }));
      }
      if (item.status === "approved") {
        buttons.push(button("Arquivar", "", () => { this.change("archive", id, `Arquivado: ${item.title}. Dá para desfazer no Registro.`); }));
      }
      if (["archived", "rejected", "discarding"].includes(item.status)) {
        buttons.push(button("Trazer de volta", "", () => { this.change("restore", id, `De volta: ${item.title}.`); }));
      }
      if (this.may("discard") && item.status !== "discarding" && item.status !== "approved") {
        buttons.push(button("Descartar…", "fos-danger", () => { this.discard(item); }));
      }
    }
    return buttons;
  }

  private correct(item: KnowledgeItem): void {
    const title = input(item.title, 200);
    const project = input(item.project ?? "", 64, "sem projeto");
    const until = input(item.valid_until ?? "", 10);
    until.type = "date";
    const summary = el("textarea", { className: "retro-input" });
    summary.value = item.summary ?? "";
    summary.maxLength = 1200;
    const check = (label: string, on: boolean): [HTMLElement, HTMLInputElement] => {
      const box = el("input", {});
      box.type = "checkbox";
      box.checked = on;
      return [el("label", { className: "fos-check" }, box, label), box];
    };
    const [reservedRow, reserved] = check("Reservado: só o proprietário e o operador veem", item.reserved === true);
    const [restrictedRow, restricted] = check("Nunca sai: o texto não vai a modelo nenhum", item.restricted === true);
    this.showModal(`Corrigir · ${item.title}`, [
      field("Título", title),
      el("div", { className: "fos-pair" }, field("Projeto", project), field("Vale até", until)),
      ...(item.kind === "rule" ? [el("p", { className: "fos-quiet" }, "O texto de uma regra não muda: ensine outra no lugar dela.")] : [field("Resumo", summary)]),
      ...(this.may("reserve") ? [reservedRow, restrictedRow] : []),
      el(
        "div",
        { className: "fos-buttons end" },
        button("Cancelar", "fos-plain", () => { this.card.close(); }),
        button("Guardar", "primary", () => {
          this.change(
            "amend",
            {
              item_id: item.item_id,
              title: title.value.trim(),
              project: project.value.trim(),
              valid_until: until.value,
              ...(item.kind === "rule" ? {} : { summary: summary.value.trim() }),
              ...(this.may("reserve") ? { reserved: reserved.checked, restricted: restricted.checked } : {}),
            },
            `Corrigido: ${title.value.trim()}.`,
          );
        }),
      ),
    ]);
  }

  /** Apagar de vez pede o nome digitado, e o item ainda espera sete dias. */
  private discard(item: KnowledgeItem): void {
    const name = input("", 200);
    const go = button("Descartar", "fos-danger", () => { this.change("discard", { item_id: item.item_id, title: name.value }, "Sai de vez em sete dias. Até lá, dá para trazer de volta."); });
    go.disabled = true;
    name.addEventListener("input", () => { go.disabled = name.value.trim() === ""; });
    this.showModal(`Descartar · ${item.title}`, [
      el("p", {}, "O texto e o arquivo somem de vez em sete dias, e o Registro guarda só a linha. Arquivar tira das respostas e não apaga nada."),
      field(`Para confirmar, escreva: ${item.title}`, name),
      el("div", { className: "fos-buttons end" }, button("Cancelar", "fos-plain", () => { this.card.close(); }), go),
    ]);
    name.focus();
  }

  // ---------------------------------------------------------------- o Registro e o Estado

  private async log(): Promise<void> {
    const turn = this.turn;
    this.page.dataset.section = "registro";
    this.wait();
    const entries: LiveKnowledgeLogEntry[] = [];
    const table = el("tbody", {});
    const more = button("Mais antigos", "", () => {
      load().catch((error: unknown) => { this.say(error instanceof FosError ? error.message : "Algo deu errado.", true); });
    });
    const load = async (): Promise<void> => {
      const last = entries.at(-1)?.entry_id;
      const { log = [] } = await this.ask("log", { limit: 100, ...(last === undefined ? {} : { before: last }) });
      if (turn !== this.turn) {
        return;
      }
      entries.push(...log);
      more.hidden = log.length < 100;
      const can = this.may("approve") ? undoable(entries) : new Map<number, "restore" | "archive">();
      table.replaceChildren(...entries.map((entry) => this.logRow(entry, can.get(entry.entry_id))));
      this.page.replaceChildren(
        this.head(),
        entries.length === 0
          ? el("p", { className: "fos-empty" }, "Nada mudou ainda.")
          : el("div", { className: "fos-scroll" }, el("table", { className: "fos-table" }, el("thead", {}, el("tr", {}, ...["Nº", "Quando", "Quem", "O quê", "Item", ""].map((name) => el("th", {}, name)))), table)),
        more,
      );
    };
    await load();
  }

  private logRow(entry: LiveKnowledgeLogEntry, undo: "restore" | "archive" | undefined): HTMLElement {
    const id = entry.item_id;
    const item = el("td", {});
    if (id !== undefined && entry.action !== "discarded") {
      const open = el("button", { className: "fos-link" }, id);
      open.type = "button";
      open.addEventListener("click", () => { this.showCard(id); });
      item.append(open, " ");
    }
    item.append(entry.detail ?? "");
    const last = el("td", {});
    if (undo !== undefined && id !== undefined) {
      last.append(button("Desfazer", "", () => { this.change(undo, { item_id: id }, "Desfeito."); }));
    }
    return el("tr", {}, el("td", { className: "fos-when" }, String(entry.entry_id)), el("td", { className: "fos-when" }, dateText(entry.at, true)), el("td", {}, el("strong", {}, whoText(entry.who))), el("td", {}, actionText(entry.action)), item, last);
  }

  private async state(): Promise<void> {
    const turn = this.turn;
    this.page.dataset.section = "estado";
    this.wait();
    const { state } = await this.ask("state");
    if (turn === this.turn && state !== undefined) {
      this.page.replaceChildren(this.head(), el("div", { className: "fos-cards" }, ...stateCards(state)));
    }
  }
}

function stateCards(state: LiveKnowledgeState): HTMLElement[] {
  const tile = (title: string, big: string, ...rest: (HTMLElement | string)[]): HTMLElement => el("section", {}, el("h4", {}, title), el("p", { className: "fos-big" }, big), ...rest);
  const count = (name: string): number => state.counts[name] ?? 0;
  const waiting = count("proposed") + count("held");
  const part = state.cap_usd > 0 ? Math.min(100, (state.spent_usd / state.cap_usd) * 100) : 100;
  const bar = el("div", { className: "fos-bar" }, el("i", { style: `width:${part.toFixed(1)}%` }));
  return [
    tile("Acervo", `${String(count("approved"))} fichas`, el("p", {}, `${String(waiting)} na Revisão · ${String(count("archived"))} arquivadas`)),
    tile("Custo do mês", usd(state.spent_usd), el("p", {}, `de ${usd(state.cap_usd)}`), bar),
    tile("Regras da casa", String(state.rules ?? 0), el("p", {}, `${(state.rules_chars ?? 0).toLocaleString("pt-BR")} de 2.000 caracteres: elas vão nas instruções de todos`)),
    tile("O modelo", state.model ?? "nenhum", el("p", {}, "trocar o modelo não muda o acervo: muda quem lê")),
    tile("O que sai da máquina", "só trechos", el("p", {}, "Os arquivos ficam neste computador. Uma pergunta manda ao provedor do modelo os trechos que respondem a ela. O que é \"nunca sai\" não vai.")),
    tile("No teto do mês", "a busca continua", el("p", {}, "O acervo, as fichas, a Revisão e o Registro não usam modelo.")),
  ];
}
