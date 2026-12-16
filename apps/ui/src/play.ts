/** Jogar pela tela (M5; ADR-0051): o que um clique propõe e o que o menu oferece.
 *
 * Tudo aqui é sugestão montada com o estado e o catálogo de ações do cartucho (`session.affordances`).
 * Quem decide é o kernel: uma proposta pode ser recusada, e a recusa aparece na tela.
 */
import type { Affordance, ObserverState } from "@campsverso/contracts";

import { localName } from "./locale.ts";

export interface Proposal {
  readonly avatar_id: string;
  readonly action: string;
  readonly params: Record<string, unknown>;
}

export interface MenuParam {
  readonly name: string;
  readonly label: string;
  /** Escolhas que valem agora; vazio num parâmetro de escolha: não há o que escolher. */
  readonly options: readonly string[];
  readonly numeric: boolean;
  readonly minimum?: number;
  readonly initial?: number;
  /** O nome de cada escolha que é uma entidade (o pedido do quadro, ADR-0069). */
  readonly names?: Readonly<Record<string, string>>;
  /** O preço de cada escolha que tem preço: o de agora, que o alvo mostra, ou o de tabela (M21). */
  readonly prices?: Readonly<Record<string, number>>;
  /** Quantas unidades de cada escolha há onde ela vale: o inventário, o alvo, as sementes (M21). */
  readonly counts?: Readonly<Record<string, number>>;
  /** De quem é a contagem: do avatar (`mine`, "você tem 4") ou do alvo (`there`, "há 4"). */
  readonly countsOf?: "mine" | "there";
  /** Uma nota de cada escolha, como a ficha do ajudante (M21). */
  readonly notes?: Readonly<Record<string, string | undefined>>;
}

/** Um tile do mapa, no lugar de uma entidade (o menu da grama; ADR-0068). */
export interface Tile {
  readonly x: number;
  readonly y: number;
}

export interface MenuEntry {
  readonly action: string;
  readonly label: string;
  /** A entidade clicada, ou o tile vazio (no menu do terreno). */
  readonly target?: string | Tile;
  /** Aonde andar antes da ação, quando ela não leva a coisa no `target`: as pausas do escritório
   * (beber, café, o sofá) são ao lado da coisa, sem ela nos parâmetros (ADR-0082). */
  readonly near?: string;
  readonly params: readonly MenuParam[];
  /** Todo parâmetro de escolha tem ao menos uma opção. */
  readonly ready: boolean;
  /** O que a ação custa, a nota do cartucho (o horário) e se o alvo está aberto agora (M21). */
  readonly detail?: string;
  /** Por que a ação não faz sentido agora (a planta não está madura, falta adubo) (M21). */
  readonly blocked?: string;
}

/** O que há num contêiner, para o menu desenhar o interior dele (M21): cada coisa, quantas e o
 * peso de cada uma, e quanto ocupa da capacidade. */
export interface Contents {
  readonly items: readonly { readonly item: string; readonly name: string; readonly qty: number; readonly weight: number }[];
  readonly used: number;
  readonly capacity: number;
}

/** O avatar está com quem está nesta tela? `me` é o controlador da pessoa (`human/<login>`, o M33);
 * sem ele (um gateway de antes do login), qualquer humano é quem está no browser. */
export function inControl(state: ObserverState, avatarId: string, me?: string): boolean {
  const controller = state.controllers[avatarId];
  return controller?.type === "human" && (me === undefined || controller.id === me);
}

/** O assento do avatar para quem está na tela (o M33, ADR-0104): dele, livre (com a mente ou o
 * script) ou com outra pessoa, pelo nome. */
export type Seat =
  | { readonly kind: "mine" }
  | { readonly kind: "free" }
  | { readonly kind: "taken"; readonly name: string };

export function seatOf(
  state: ObserverState,
  avatarId: string,
  me?: string,
  people?: Readonly<Record<string, string | undefined>>,
): Seat {
  const controller = state.controllers[avatarId];
  if (controller?.type !== "human") {
    return { kind: "free" };
  }
  if (me === undefined || controller.id === me) {
    return { kind: "mine" };
  }
  const login = controller.id.replace(/^human\//, "");
  return { kind: "taken", name: people?.[login] ?? login };
}

function stock(state: ObserverState, containerId: string | undefined): Readonly<Record<string, number | undefined>> {
  return containerId === undefined ? {} : (state.containers[containerId] ?? {});
}

/** As entidades guardadas num contêiner (as ferramentas no inventário ou no baú), pelo id. */
function heldBy(state: ObserverState, containerId: string | undefined): string[] {
  return Object.entries(state.entities)
    .filter(([, e]) => containerId !== undefined && e?.container_id === containerId)
    .map(([id]) => id)
    .sort();
}

function param(state: ObserverState, avatarId: string, target: string | undefined, raw: NonNullable<Affordance["params"]>[number]): MenuParam {
  const choices = raw.choices ?? [];
  if (choices.length === 0 && raw.entities !== true) {
    return {
      name: raw.name,
      label: raw.label,
      options: [],
      numeric: true,
      ...(raw.minimum === undefined ? {} : { minimum: raw.minimum }),
      ...(raw.default === undefined ? {} : { initial: raw.default }),
    };
  }
  const from = raw.source === "inventory" ? avatarId : raw.source === "target" ? target : undefined;
  const have = stock(state, from);
  const shown = target === undefined ? undefined : state.entities[target]?.attributes;
  const today = raw.stock_attribute === undefined ? undefined : shown?.[raw.stock_attribute];
  const sold = typeof today === "string" ? new Set(today.split(",").map((c) => c.trim())) : undefined;
  const mine = stock(state, avatarId);
  const prefix = raw.held_prefix;
  const counts: Record<string, number> = {};
  const items = (from === undefined ? choices : choices.filter((c) => (have[c] ?? 0) > 0))
    .filter((c) => sold?.has(c) ?? true)
    .filter((c) => prefix === undefined || (mine[`${prefix}${c}`] ?? 0) > 0); // só a semente que se tem
  for (const item of items) {
    const count = prefix !== undefined ? mine[`${prefix}${item}`] : from !== undefined ? have[item] : undefined;
    if (count !== undefined) {
      counts[item] = count;
    }
  }
  const held = raw.entities === true ? heldBy(state, from) : [];
  const names = Object.fromEntries(
    held.map((id) => {
      const entity = state.entities[id];
      return [id, entity?.display_name ?? localName(entity?.kind ?? id)];
    }),
  );
  const prices: Record<string, number> = {};
  for (const item of items) {
    // Os nomes de atributo são snake_case: o id `ze-graudo` vira `diaria_ze_graudo`.
    const now = raw.price_attribute === undefined ? undefined : shown?.[`${raw.price_attribute}${item.replace(/-/g, "_")}`];
    const price = typeof now === "number" ? now : raw.prices?.[item];
    if (price !== undefined) {
      prices[item] = price;
    }
  }
  const notes = raw.option_notes ?? {};
  for (const item of items) {
    const note = notes[item];
    if (note !== undefined && !(item in names)) {
      names[item] = note.split(",")[0] ?? item; // a ficha começa pelo nome: "Zé Graúdo, o carregador"
    }
  }
  const countsOf = prefix !== undefined || from === avatarId ? "mine" : "there";
  return { name: raw.name, label: raw.label, options: [...items, ...held], numeric: false, names, prices, counts, countsOf, notes };
}

/** O primeiro requisito da ação que não vale agora, pelo motivo; nada se todos valem (M21). */
export function blockedBy(state: ObserverState, affordance: Affordance, avatarId: string, target: string | undefined): string | undefined {
  const mine = stock(state, avatarId);
  const shown = target === undefined ? undefined : state.entities[target]?.attributes;
  for (const need of affordance.requires ?? []) {
    if (need.item !== undefined && (mine[need.item] ?? 0) < 1) {
      return need.hint;
    }
    if (need.attribute !== undefined && shown !== undefined && !(need.values ?? []).includes(shown[need.attribute] ?? null)) {
      return need.hint;
    }
  }
  return undefined;
}

/** Os ajudantes que `avatarId` contratou, pelo quadro (M21): o valor "com camps até o dia 5" na
 * chave do ajudante (o id com `_` no lugar do `-`), como no painel de quem joga. */
export function hiredBy(state: ObserverState, avatarId: string, board: string): Set<string> {
  const mark = `com ${avatarId} até o dia `;
  return new Set(
    Object.entries(state.entities[board]?.attributes ?? {})
      .filter(([, value]) => typeof value === "string" && value.startsWith(mark))
      .map(([key]) => key.replace(/_/g, "-")),
  );
}

/** O interior de um contêiner onde se guarda ou se pega coisa (o baú, as máquinas), para o menu
 * (M21); nada nos outros, como o quadro de encomendas, que guarda os pedidos. */
export function contentsOf(state: ObserverState, target: string): Contents | undefined {
  const entity = state.entities[target];
  const capacity = entity?.attributes.capacity;
  const storage = (state.session?.affordances ?? []).some(
    (a) => (a.action === "deposit" || a.action === "withdraw") && entity !== undefined && a.on.includes(entity.kind),
  );
  if (entity === undefined || !storage || typeof capacity !== "number" || capacity <= 0) {
    return undefined;
  }
  const weights = state.session?.items ?? {};
  const items: { item: string; name: string; qty: number; weight: number }[] = [];
  for (const [item, qty] of Object.entries(state.containers[target] ?? {}).sort(([a], [b]) => a.localeCompare(b))) {
    if (qty !== undefined && qty > 0) {
      items.push({ item, name: localName(item), qty, weight: (weights[item]?.weight ?? 0) * qty });
    }
  }
  for (const id of heldBy(state, target)) {
    const held = state.entities[id];
    const weight = held?.attributes.weight;
    items.push({ item: held?.kind ?? id, name: held?.display_name ?? localName(held?.kind ?? id), qty: 1, weight: typeof weight === "number" ? weight : 0 });
  }
  const used = entity.attributes.weight;
  return { items, used: typeof used === "number" ? used : items.reduce((sum, i) => sum + i.weight, 0), capacity };
}

/** Um número com no máximo uma casa, em português (1,5): a energia, o peso. */
export function amount(value: number): string {
  return String(Math.round(value * 10) / 10).replace(".", ",");
}

/** O que cada ação faz, no infinitivo, para a frase da recusa. */
const VERBS: Readonly<Record<string, string>> = {
  accept_order: "aceitar a encomenda",
  buy: "comprar",
  clear: "limpar",
  cook: "cozinhar",
  deliver_order: "entregar a encomenda",
  deposit: "guardar",
  dig: "cavar",
  dismiss_helper: "dispensar o ajudante",
  eat: "comer",
  fertilize: "adubar",
  go_home: "mandar para casa",
  harvest: "colher",
  hire_helper: "contratar",
  move: "andar até lá",
  order_helper: "mandar no ajudante",
  place: "fincar",
  plant: "plantar",
  process: "carregar a máquina",
  refill: "encher o regador",
  sell: "vender",
  sleep: "dormir",
  wait: "esperar",
  water: "regar",
  withdraw: "pegar",
};

/** Os motivos de recusa do kernel e do gênero farm, como quem joga entende. */
const REASONS: Readonly<Record<string, string>> = {
  absent: "não está na fazenda",
  already_done: "já está feito",
  already_fertilized: "o canteiro já foi adubado",
  already_there: "você já está lá",
  can_empty: "o regador está vazio; encha no poço",
  closed: "está fechado agora",
  empty: "está vazio",
  helper_busy: "esse ajudante não está livre",
  insufficient_funds: "as moedas não bastam",
  invalid_params: "essa escolha não vale aqui",
  machine_busy: "a máquina ainda está trabalhando",
  missing_ingredients: "faltam ingredientes",
  missing_item: "falta o item",
  no_order: "essa encomenda não está no quadro",
  no_plant: "não há planta para regar",
  no_room: "a fazenda chegou ao máximo de canteiros",
  not_adjacent: "é preciso estar ao lado",
  not_edible: "isso não se come",
  not_employer: "esse ajudante não trabalha para você",
  not_grass: "só se cava na grama",
  not_in_control: "outro controlador está no comando",
  not_passable: "não dá para passar ali",
  not_permitted: "a ficha desta pessoa não permite", // o M34 (ADR-0105)
  not_ripe: "ainda não está madura",
  not_tired: "ainda não deu sono",
  not_withered: "a planta não está murcha",
  occupied: "o lugar está ocupado",
  out_of_stock: "acabou o estoque de hoje",
  plot_occupied: "o canteiro já tem planta",
  too_heavy: "não cabe na mochila; guarde alguma coisa no baú",
  too_late: "chegou tarde",
  unknown_action: "essa ação não existe aqui",
  unreachable: "não há caminho até lá",
};

/** A recusa de uma ação do avatar em português (M21): "Não deu para colher: não cabe na mochila;
 * guarde alguma coisa no baú." O detalhe do kernel vai entre parênteses; um motivo sem tradução
 * aparece pelo código. */
export function refusalText(action: string, reason: string, detail?: string): string {
  const extra = detail === undefined ? "" : ` (${detail})`;
  return `Não deu para ${VERBS[action] ?? action}: ${REASONS[reason] ?? reason}${extra}.`;
}

/** A linha de baixo de uma ação no menu: o custo, a nota e se o alvo está aberto agora (M21). */
export function detailOf(state: ObserverState, affordance: Affordance, avatarId: string, target: string | undefined): string | undefined {
  const parts: string[] = [];
  const cost = affordance.cost;
  if (cost !== undefined && cost.energy > 0) {
    parts.push(`${amount(cost.energy)} de energia`);
  }
  if (cost !== undefined && cost.minutes >= 2) {
    parts.push(`${String(cost.minutes)} min`);
  }
  const open = target === undefined ? undefined : state.entities[target]?.attributes.open;
  if (typeof open === "boolean") {
    parts.push(open ? "aberto agora" : "fechado agora");
  }
  for (const need of affordance.requires ?? []) {
    if (need.item !== undefined) {
      parts.push(`você tem ${String(state.containers[avatarId]?.[need.item] ?? 0)} ${localName(need.item)}`);
    }
  }
  if (affordance.note !== undefined) {
    // `{target.x}`: um atributo do alvo, como o dia da próxima feira.
    const shown = target === undefined ? {} : (state.entities[target]?.attributes ?? {});
    parts.push(affordance.note.replace(/\{target\.([a-z_][a-z0-9_]*)\}/g, (_, key: string) => String(shown[key] ?? "?")));
  }
  return parts.length === 0 ? undefined : parts.join(" · ");
}

/** O menu de uma entidade, ou do próprio avatar (`self`), a partir do catálogo do cartucho. */
export function menuFor(state: ObserverState, avatarId: string, clicked: string): MenuEntry[] {
  const kind = clicked === "self" ? "self" : state.entities[clicked]?.kind;
  if (kind === undefined) {
    return [];
  }
  const target = clicked === "self" ? undefined : clicked;
  const hired = kind === "helper_board" ? hiredBy(state, avatarId, clicked) : undefined;
  return (state.session?.affordances ?? [])
    .filter((a) => a.on.includes(kind))
    .map((a) => {
      const all = (a.params ?? []).map((p) => param(state, avatarId, target, p));
      // No quadro, dispensar oferece só quem quem joga contratou (achado do usuário no mapa d: a
      // lista trazia todos, pelo id, e a ficha de baixo parecia trocar a de cima).
      const dismissing = a.action === "dismiss_helper" && hired !== undefined;
      const params = dismissing ? all.map((p) => ({ ...p, options: p.options.filter((o) => hired.has(o)) })) : all;
      const detail = detailOf(state, a, avatarId, target);
      const blocked = dismissing && hired.size === 0 ? "você não contratou ninguém" : blockedBy(state, a, avatarId, target);
      return {
        action: a.action,
        label: a.label,
        ...(a.target && target !== undefined ? { target } : {}),
        ...(!a.target && target !== undefined ? { near: target } : {}),
        params,
        ready: blocked === undefined && params.every((p) => p.numeric || p.options.length > 0),
        ...(detail === undefined ? {} : { detail }),
        ...(blocked === undefined ? {} : { blocked }),
      };
    });
}

/** O menu de um tile vazio: as ações declaradas para o terreno dele (`grass`), com o tile no
 * `target`, as que têm o que escolher; e, primeiro, andar até lá (ADR-0068). */
export function tileMenu(state: ObserverState, avatarId: string, tile: Tile, terrain: string): MenuEntry[] {
  const entries = (state.session?.affordances ?? [])
    .filter((a) => terrain !== "" && a.on.includes(terrain))
    .map((a) => {
      const params = (a.params ?? []).map((p) => param(state, avatarId, undefined, p));
      const detail = detailOf(state, a, avatarId, undefined);
      return {
        action: a.action,
        label: a.label,
        ...(a.target ? { target: { x: tile.x, y: tile.y } } : {}),
        params,
        ready: params.every((p) => p.numeric || p.options.length > 0),
        ...(detail === undefined ? {} : { detail }),
      };
    })
    .filter((entry) => entry.ready);
  const walk: MenuEntry = { action: "move", label: "Andar até aqui", target: { x: tile.x, y: tile.y }, params: [], ready: true };
  return entries.length === 0 ? [] : [walk, ...entries];
}

/** O passo até o lado do alvo de uma ação, se o avatar estiver longe dele: `move {near}`. */
export function approach(state: ObserverState, avatarId: string, target: string | Tile | undefined): Proposal | undefined {
  const me = state.entities[avatarId]?.position;
  const spot = typeof target === "string" ? state.entities[target]?.position : target;
  if (me === undefined || spot === undefined || Math.max(Math.abs(me.x - spot.x), Math.abs(me.y - spot.y)) <= 1) {
    return undefined;
  }
  return { avatar_id: avatarId, action: "move", params: { near: typeof target === "string" ? target : { x: spot.x, y: spot.y } } };
}

export function proposal(avatarId: string, entry: MenuEntry, chosen: Readonly<Record<string, string | number>>): Proposal {
  return {
    avatar_id: avatarId,
    action: entry.action,
    params: { ...(entry.target === undefined ? {} : { target: entry.target }), ...chosen },
  };
}

/** A entidade desenhada no tile (não conta o que está dentro de um contêiner nem os avatares). */
export function thingAt(state: ObserverState, x: number, y: number): string | undefined {
  return Object.entries(state.entities)
    .filter(([, e]) => e !== undefined && e.kind !== "avatar" && e.position?.x === x && e.position.y === y)
    .map(([id]) => id)
    .sort()[0];
}

/** A coisa a um tile de distância (a mais perto; no empate, pelo id). */
function thingNear(state: ObserverState, x: number, y: number): string | undefined {
  return Object.entries(state.entities)
    .flatMap(([id, e]) => {
      const at = e?.kind === "avatar" ? undefined : e?.position;
      const reach = at === undefined ? Infinity : Math.max(Math.abs(at.x - x), Math.abs(at.y - y));
      return at !== undefined && reach <= 1 ? [{ id, steps: Math.abs(at.x - x) + Math.abs(at.y - y) }] : [];
    })
    .sort((a, b) => a.steps - b.steps || (a.id < b.id ? -1 : 1))[0]?.id;
}

/** Clique esquerdo: andar até o tile, ou até perto da coisa que está nele. Num tile que não deixa
 * passar e sem coisa nele (a ponta do sofá, o quadro na parede, uma divisória), vai até perto da
 * coisa vizinha, quando há, ou até o lado do próprio tile (18/nov: esses cliques eram recusados). */
export function walkTo(state: ObserverState, avatarId: string, x: number, y: number): Proposal {
  const open = passable(state, x, y);
  const thing = thingAt(state, x, y) ?? (open ? undefined : thingNear(state, x, y));
  return {
    avatar_id: avatarId,
    action: "move",
    params: thing !== undefined ? { near: thing } : open ? { target: { x, y } } : { near: { x, y } },
  };
}

/** O terreno deixa passar no tile? Pela legenda do mapa (`passable`), como o kernel; fora do mapa,
 * não. As coisas sólidas (o baú, o quiosque) a tela não sabe: quem decide é o kernel. */
export function passable(state: ObserverState, x: number, y: number): boolean {
  const map = state.session?.map;
  if (map?.rows === undefined || map.legend === undefined) {
    return true;
  }
  const char = map.rows[y]?.[x];
  return char !== undefined && map.legend[char]?.properties.passable === true;
}

/** Até onde segurar uma seta leva (M21): `steps` tiles a partir de `from` na direção, parando antes
 * do primeiro tile que o terreno não deixa passar. */
export function holdTarget(state: ObserverState, from: Tile, delta: readonly [number, number], steps: number): Tile {
  let at = from;
  for (let n = 0; n < steps; n++) {
    const next = { x: at.x + delta[0], y: at.y + delta[1] };
    if (!passable(state, next.x, next.y)) {
      break;
    }
    at = next;
  }
  return at;
}
