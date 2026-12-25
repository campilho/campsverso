/** As rotas da ficha de cada pessoa no gateway (o M34, ADR-0105), só de leitura. O que o papel de
 * quem olha não vê nem sai daqui. */
import type { CognitionInstructionsPublishedV1, DataFichaV1, LiveMemoriesV1 } from "@campsverso/contracts";

import { allowedTab, type TabId, type ViewerRole } from "./access.ts";

type Fetch = (url: string, init?: RequestInit) => Promise<Response>;

/** A consulta não deu certo. O `status` é o da resposta, 403 para a que o papel não deixa sair,
 * 400 para o id que não dá em `/fichas/{id}`, ou nenhum quando a rede falhou ou o corpo não se lê: nas instruções, o 404 é "ainda não publicou". */
export class FichaError extends Error {
  readonly status: number | undefined;

  constructor(status?: number) {
    super(status === undefined ? "a ficha não respondeu" : `a ficha respondeu ${String(status)}`);
    this.status = status;
  }
}

export class FichaClient {
  private readonly role: ViewerRole | undefined;
  private readonly get: Fetch;

  constructor(role: ViewerRole | undefined, get: Fetch = (url, init) => fetch(url, init)) {
    this.role = role;
    this.get = get;
  }

  async ficha(id: string): Promise<DataFichaV1> {
    return (await this.read(id, "ficha")) as DataFichaV1;
  }

  async instructions(id: string): Promise<CognitionInstructionsPublishedV1> {
    return (await this.read(id, "instrucoes")) as CognitionInstructionsPublishedV1;
  }

  /** As do dia do mundo: sem o `dia`, quem escolhe é o gateway. */
  async memories(id: string): Promise<LiveMemoriesV1> {
    return (await this.read(id, "memorias")) as LiveMemoriesV1;
  }

  private async read(id: string, part: TabId): Promise<object> {
    const tab = allowedTab(this.role, part);
    if (tab === undefined) {
      throw new FichaError(403);
    }
    // O navegador resolve "." e ".." no caminho, mesmo como %2E: o GET iria para fora de /fichas.
    // O id vazio daria em /fichas/ ou em /fichas//instrucoes, que não são de ninguém.
    if (id === "" || id === "." || id === "..") {
      throw new FichaError(400);
    }
    let response: Response;
    try {
      response = await this.get(`/fichas/${encodeURIComponent(id)}${tab.suffix}`, { method: "GET" });
    } catch {
      throw new FichaError();
    }
    if (!response.ok) {
      throw new FichaError(response.status);
    }
    const body: unknown = await response.json().catch(() => undefined);
    if (typeof body !== "object" || body === null) {
      throw new FichaError();
    }
    return body;
  }
}
