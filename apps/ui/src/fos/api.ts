/** As rotas do acervo no gateway (o M36, ADR-0107): a janela do FOS 9000 pede aqui. Quem pede e o
 * que pode vêm da sessão; a tela só esconde o que o gateway recusaria. */
import type { LiveKnowledgeAskV1, LiveKnowledgeReplyV1 } from "@campsverso/contracts";

export type Op = LiveKnowledgeAskV1["op"];
export type Fields = Partial<Omit<LiveKnowledgeAskV1, "type" | "worldid" | "who" | "rights" | "op">>;
export type Reply = Omit<LiveKnowledgeReplyV1, "type" | "worldid" | "ok">;
type Fetch = (url: string, init?: RequestInit) => Promise<Response>;

/** O pedido não deu certo, com a frase do serviço, para a pessoa. */
export class FosError extends Error {}

const SILENT = "O FOS 9000 não respondeu. Tente de novo.";

export class FosClient {
  private readonly get: Fetch;

  constructor(get: Fetch = (url, init) => fetch(url, init)) {
    this.get = get;
  }

  async ask(op: Op, fields: Fields = {}): Promise<Reply> {
    return this.send("/acervo", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ op, ...fields }) });
  }

  /** O arquivo vai inteiro no corpo, e a ficha, no cabeçalho, codificada como num endereço. */
  async upload(file: Blob & { readonly name: string }, ficha: Fields): Promise<Reply> {
    const card = encodeURIComponent(JSON.stringify({ ...ficha, filename: file.name }));
    return this.send("/acervo/arquivo", { method: "POST", headers: { "x-ficha": card }, body: file });
  }

  private async send(url: string, init: RequestInit): Promise<Reply> {
    let response: Response;
    try {
      response = await this.get(url, init);
    } catch {
      throw new FosError(SILENT);
    }
    const body: unknown = await response.json().catch(() => undefined);
    if (response.ok && typeof body === "object" && body !== null) {
      return body;
    }
    const detail = typeof body === "object" && body !== null && "detail" in body ? body.detail : undefined;
    throw new FosError(typeof detail === "string" && detail !== "" ? sentence(detail) : SILENT);
  }
}

/** O endereço do arquivo guardado: sempre um download. */
export function originalUrl(itemId: string): string {
  return `/acervo/original/${encodeURIComponent(itemId)}`;
}

/** As frases do serviço vêm em minúscula, para entrar no meio de outra. */
export function sentence(text: string): string {
  const full = text.charAt(0).toUpperCase() + text.slice(1);
  return /[.!?…]$/.test(full) ? full : `${full}.`;
}
