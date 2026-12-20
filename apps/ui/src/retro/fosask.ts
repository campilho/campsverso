/** Perguntar e Ensinar, as duas seções em que a pessoa escreve para o FOS 9000 (o M36, ADR-0107;
 * docs/design/fos9000). A resposta demora: a pergunta fica no serviço, e a tela pergunta de novo se
 * ela já veio, mesmo depois de fechar e abrir a janela. O que se ensina vira uma ficha na Revisão. */
import type { KnowledgeAnswer, KnowledgeExcerpt } from "@campsverso/contracts";

import { usd } from "../costs.ts";
import { el } from "../dom.ts";
import { FosError, type Fields, type Op, type Reply } from "../fos/api.ts";
import { answerText, dateText, plainText, RULE_MAX, titleOf } from "../fos/model.ts";
import { button, field, input, select, shorten } from "./fosparts.ts";

const POLL_MS = 1_000;
const QUESTION_MAX = 2_000;
const TEXT_MAX = 4_000;

/** O que as seções usam da janela. */
export interface FosHost {
  readonly page: HTMLElement;
  head(...tools: HTMLElement[]): HTMLElement;
  ask(op: Op, fields?: Fields): Promise<Reply>;
  say(text: string, bad?: boolean): void;
  may(right: string): boolean;
  showCard(itemId: string): void;
  /** Abre Ensinar já com a ficha começada. */
  teach(lesson: Lesson): void;
  /** Abre a busca do Acervo. */
  library(): void;
  /** Leva um texto a um pedido novo na prancheta; sem o gerente assumido, nada. */
  readonly ticket: ((title: string, text: string) => void) | undefined;
  /** A seção pintada agora ainda é esta. */
  current(): boolean;
}

/** Uma ficha começada: o texto e, quando corrige uma resposta, o item que ela substitui. */
export interface Lesson {
  readonly text: string;
  readonly title?: string;
  readonly why?: string;
  readonly replaces?: { readonly item_id: string; readonly title: string };
}

export class FosAsk {
  private draft = "";

  async paint(host: FosHost): Promise<void> {
    host.page.dataset.section = "perguntar";
    const [{ state }, { answers = [] }] = await Promise.all([host.ask("state"), host.ask("questions", { limit: 30 })]);
    if (!host.current()) {
      return;
    }
    const talk = el("div", { className: "fos-talk" });
    talk.setAttribute("role", "log");
    talk.setAttribute("aria-label", "As suas perguntas");
    const ready = state?.model !== undefined && state.model !== "";
    if (answers.length === 0) {
      talk.append(el("p", { className: "fos-empty" }, ready ? "Pergunte o que está nos documentos: a resposta vem com as fontes." : ""));
    }
    for (const answer of [...answers].reverse()) {
      talk.append(this.exchange(host, answer));
    }
    host.page.replaceChildren(host.head(), talk, ready ? this.composer(host, talk) : this.silent(host));
    talk.scrollTop = talk.scrollHeight;
  }

  /** Sem modelo, a janela diz isso e oferece a busca, que não precisa de um. */
  private silent(host: FosHost): HTMLElement {
    return el("div", { className: "fos-composer" }, el("p", { className: "fos-tip" }, "Agora não há um modelo para responder. A busca no Acervo continua."), button("Buscar no Acervo", "primary", () => { host.library(); }));
  }

  private composer(host: FosHost, talk: HTMLElement): HTMLElement {
    const box = el("textarea", { className: "retro-input" });
    box.maxLength = QUESTION_MAX;
    box.rows = 2;
    box.placeholder = "Escreva a pergunta";
    box.setAttribute("aria-label", "A pergunta");
    box.value = this.draft;
    const send = button("Perguntar", "primary", () => {
      const text = box.value.trim();
      if (text === "" || send.disabled) {
        return;
      }
      send.disabled = true;
      host.say("");
      host.ask("question", { text }).then(
        ({ answer }) => {
          send.disabled = false;
          this.draft = box.value = "";
          if (answer !== undefined && host.current()) {
            talk.querySelector(".fos-empty")?.remove();
            talk.append(this.exchange(host, answer));
            talk.scrollTop = talk.scrollHeight;
          }
        },
        (error: unknown) => {
          send.disabled = false;
          host.say(error instanceof FosError ? error.message : "A pergunta não foi.", true);
        },
      );
    });
    if (matchMedia("(hover: hover)").matches) { // no celular, o teclado cobriria as respostas
      requestAnimationFrame(() => { box.focus(); });
    }
    box.addEventListener("input", () => { this.draft = box.value; });
    box.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        send.click();
      }
    });
    return el("div", { className: "fos-composer" }, el("div", { className: "fos-compose-row" }, box, send), el("p", { className: "fos-tip" }, "A pergunta e os trechos que a respondem vão ao provedor do modelo. O que é “nunca sai” não vai."));
  }

  private exchange(host: FosHost, answer: KnowledgeAnswer): HTMLElement {
    const reply = el("div", { className: "fos-answer" });
    this.fill(host, reply, answer);
    if (answer.state === "pending") {
      this.poll(host, reply, answer.question_id);
    }
    return el("article", { className: "fos-exchange" }, el("div", { className: "fos-question" }, el("p", {}, answer.text), el("small", {}, dateText(answer.at, true))), reply);
  }

  /** Pergunta se a resposta veio, enquanto a linha está na tela. */
  private poll(host: FosHost, reply: HTMLElement, id: string): void {
    window.setTimeout(() => {
      if (!reply.isConnected || !host.current()) {
        return; // a seção saiu: ao voltar, a lista traz a resposta
      }
      host.ask("answer", { question_id: id }).then(
        ({ answer }) => {
          if (answer === undefined || answer.state === "pending") {
            this.poll(host, reply, id);
            return;
          }
          this.fill(host, reply, answer);
          reply.scrollIntoView({ block: "nearest" });
        },
        () => { this.poll(host, reply, id); }, // um tropeço da rede: tenta de novo
      );
    }, POLL_MS);
  }

  private fill(host: FosHost, reply: HTMLElement, answer: KnowledgeAnswer): void {
    reply.dataset.state = answer.state;
    if (answer.state === "pending") {
      reply.replaceChildren(el("p", { className: "fos-thinking" }, "Consultando o acervo…"));
      return;
    }
    const sources = answer.sources ?? [];
    const parts = answer.parts ?? [];
    const text = el("p", { className: "fos-said" });
    for (const part of parts) {
      text.append(part.text.replace(/\*\*|`/g, ""));
      for (const number of part.sources) {
        const source = sources[number - 1];
        if (source !== undefined) {
          const chip = el("button", { className: "fos-chip-source" }, String(number));
          chip.type = "button";
          chip.title = source.title;
          chip.setAttribute("aria-label", `Fonte ${String(number)}: ${source.title}`);
          chip.addEventListener("click", () => { host.showCard(source.item_id); });
          text.append(chip);
        }
      }
    }
    const notes: string[] = [];
    if (answer.conflict === true) {
      notes.push("Duas fontes discordam: vale a aprovada por último.");
    }
    if (answer.unsourced === true) {
      notes.push("Esta resposta não cita nenhuma fonte: confira antes de usar.");
    }
    const hidden = answer.hidden ?? 0;
    if (hidden > 0) {
      notes.push(hidden === 1 ? "Existe mais um item sobre isto, e o seu papel não o vê." : `Existem mais ${String(hidden)} itens sobre isto, e o seu papel não os vê.`);
    }
    if (answer.why !== undefined) {
      notes.push(`${answer.why.charAt(0).toUpperCase()}${answer.why.slice(1)}.`);
    }
    reply.replaceChildren(
      ...(parts.length === 0 ? [] : [text]),
      ...notes.map((note) => el("p", { className: "fos-note" }, note)),
      ...(sources.length === 0 ? [] : [el("ol", { className: "fos-sources" }, ...sources.map((s) => this.source(host, s)))]),
      ...(parts.length === 0 ? [] : [this.actions(host, answer, sources)]),
    );
  }

  private source(host: FosHost, source: KnowledgeExcerpt): HTMLElement {
    const open = button("Abrir a ficha", "", () => { host.showCard(source.item_id); });
    return el(
      "li",
      {},
      el(
        "details",
        {},
        el("summary", {}, el("strong", {}, source.title), source.place !== "" && source.place !== source.title && el("small", {}, source.place)),
        el("p", {}, source.restricted === true ? "Este documento nunca sai: a resposta só mostra o título." : shorten(plainText(source.text), 600)),
        open,
      ),
    );
  }

  private actions(host: FosHost, answer: KnowledgeAnswer, sources: readonly KnowledgeExcerpt[]): HTMLElement {
    const said = answerText(answer);
    const row = el("div", { className: "fos-buttons" });
    if (host.may("propose") && answer.state === "answered") {
      row.append(button("Guardar isso", "", () => { host.teach({ text: shorten(said, TEXT_MAX), title: titleOf(answer.text) }); }));
    }
    if (host.ticket !== undefined) {
      const ticket = host.ticket;
      row.append(button("Virar pedido", "", () => { ticket(titleOf(answer.text), `${answer.text}\n\nO que o FOS 9000 respondeu:\n${said}`); }));
    }
    if (host.may("propose")) {
      row.append(button("Essa resposta está errada", "fos-danger", () => { host.teach(correction(answer, sources)); }));
    }
    if ((answer.usd ?? 0) > 0) {
      row.append(el("small", { className: "fos-last fos-quiet" }, usd(answer.usd ?? 0)));
    }
    return row;
  }
}

/** A ficha que corrige uma resposta: com uma fonte só, ela entra no lugar daquela ficha. */
function correction(answer: KnowledgeAnswer, sources: readonly KnowledgeExcerpt[]): Lesson {
  const only = new Set(sources.map((s) => s.item_id)).size === 1 ? sources[0] : undefined;
  return {
    text: "",
    title: titleOf(answer.text),
    why: `A pergunta foi “${shorten(answer.text, 200)}”, e a resposta, “${shorten(answerText(answer), 300)}”. Escreva o certo.`,
    ...(only === undefined ? {} : { replaces: { item_id: only.item_id, title: only.title } }),
  };
}

export class FosTeach {
  private lesson: Lesson = { text: "" };

  start(lesson: Lesson): void {
    this.lesson = lesson;
  }

  async paint(host: FosHost): Promise<void> {
    host.page.dataset.section = "ensinar";
    const { answers = [] } = host.may("ask") ? await host.ask("questions", { limit: 6 }) : {};
    if (!host.current()) {
      return;
    }
    const lesson = this.lesson;
    const text = el("textarea", { className: "retro-input" });
    text.maxLength = TEXT_MAX;
    text.rows = 5;
    text.value = lesson.text;
    text.placeholder = "Por exemplo: a padaria recebe entregas até as 8h, de segunda a sábado.";
    const title = input(lesson.title ?? "", 200);
    let named = title.value !== ""; // o nome segue o texto até a pessoa escrever um
    let kind: "record" | "rule" = "record";
    const project = input("", 64, "sem projeto");
    const until = input("", 10);
    until.type = "date";
    let replaces = lesson.replaces;
    const count = el("p", { className: "fos-tip" });
    const swap = el("div", { className: "fos-swap" });
    const paintSwap = (): void => {
      swap.hidden = replaces === undefined;
      swap.replaceChildren(
        ...(replaces === undefined
          ? []
          : [el("span", {}, "Entra no lugar de: ", el("strong", {}, replaces.title)), button("Não trocar", "fos-plain", () => { replaces = undefined; paintSwap(); })]),
      );
    };
    const send = button("Mandar à Revisão", "primary", () => {
      send.disabled = true;
      const fields: Fields = {
        title: title.value.trim(),
        text: text.value.trim(),
        kind,
        ...(project.value.trim() === "" ? {} : { project: project.value.trim() }),
        ...(until.value === "" ? {} : { valid_until: until.value }),
        ...(replaces === undefined ? {} : { replaces: replaces.item_id }),
      };
      host.ask("propose", fields).then(
        ({ item }) => {
          this.lesson = { text: "" };
          if (host.current()) {
            void this.paint(host).then(() => { host.say(`Na Revisão: ${item?.title ?? "a ficha"}. Vale depois que alguém aprovar.`); });
          }
        },
        (error: unknown) => {
          send.disabled = false;
          host.say(error instanceof FosError ? error.message : "A ficha não foi.", true);
        },
      );
    });
    const refresh = (): void => {
      if (!named) {
        title.value = titleOf(text.value);
      }
      const size = text.value.trim().length;
      const limit = kind === "rule" ? RULE_MAX : TEXT_MAX;
      count.textContent = kind === "rule" ? `Uma regra vai em toda chamada dos devs: ${String(size)} de ${String(RULE_MAX)} caracteres. Só o proprietário a aprova.` : "Um registro é consultado quando alguém pergunta.";
      count.classList.toggle("bad", size > limit);
      send.disabled = size === 0 || size > limit || title.value.trim() === "";
    };
    text.addEventListener("input", refresh);
    title.addEventListener("input", () => { named = title.value !== ""; refresh(); });
    const kinds = select("Que tipo de ficha", [["record", "registro"], ["rule", "regra da casa"]], kind, (value) => { kind = value === "rule" ? "rule" : "record"; refresh(); });
    paintSwap();
    refresh();
    host.page.replaceChildren(
      host.head(),
      el(
        "div",
        { className: "fos-teach" },
        el(
          "div",
          { className: "fos-lesson" },
          ...(lesson.why === undefined ? [] : [el("p", { className: "fos-note" }, lesson.why)]),
          field("O que ele precisa saber", text),
          el("h4", {}, "A ficha proposta"),
          field("O nome", title),
          el("div", { className: "fos-pair" }, field("O tipo", kinds), field("O projeto", project)),
          field("Vale até (vazio: sem prazo)", until),
          swap,
          count,
          el("div", { className: "fos-buttons" }, send),
        ),
        this.wrong(host, answers),
      ),
    );
    text.focus();
  }

  /** As últimas respostas, para corrigir uma delas. */
  private wrong(host: FosHost, answers: readonly KnowledgeAnswer[]): HTMLElement {
    const given = answers.filter((a) => a.state === "answered" || a.state === "not_found");
    return el(
      "aside",
      { className: "fos-wrong" },
      el("h4", {}, "Corrigir uma resposta"),
      ...(given.length === 0
        ? [el("p", { className: "fos-tip" }, "As suas últimas perguntas aparecem aqui.")]
        : given.map((answer) =>
            el("div", {}, el("strong", {}, shorten(answer.text, 120)), el("p", {}, shorten(answerText(answer), 160)), button("Essa resposta está errada", "fos-danger", () => { host.teach(correction(answer, answer.sources ?? [])); })),
          )),
    );
  }
}
