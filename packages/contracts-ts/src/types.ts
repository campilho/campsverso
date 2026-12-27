/* GERADO por tools/contracts-ts a partir de contracts/: não editar à mão. */

/**
 * UUID versão 7 (RFC 9562), ordenável por tempo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Uuid7".
 */
export type Uuid7 = string;
/**
 * Id legível e estável de uma entidade: camps, plot-e-03, bed.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EntityId".
 */
export type EntityId = string;
/**
 * Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ItemId".
 */
export type ItemId = string;
/**
 * Id de ação: contador determinístico do kernel.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ActionId".
 */
export type ActionId = string;
/**
 * Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Token".
 */
export type Token = string;
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Semver".
 */
export type Semver = string;
/**
 * Quem causou: human/operator, script/farmer-v1, system/kernel.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Actor".
 */
export type Actor = string;
/**
 * Tick do kernel (1 minuto simulado na fazenda).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Tick".
 */
export type Tick = number;
/**
 * Dia simulado (dia agrícola, ADR-0018), começando em 1.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Day".
 */
export type Day = number;
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ControllerType".
 */
export type ControllerType = "human" | "script" | "replay" | "llm" | "mcp" | "supervised";
/**
 * Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ClockMode".
 */
export type ClockMode = "continuous" | "max";
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Scalar".
 */
export type Scalar = string | number | boolean | null;
/**
 * Política de interrupção de uma ação (ADR-0052): `never`, um comando novo é recusado com `busy`; `cancel`, cancela a ação e nada dela acontece; `partial`, interrompe e o cartucho grava o trabalho feito.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Interrupt".
 */
export type Interrupt = "never" | "cancel" | "partial";
/**
 * O terreno, uma string por linha e um caractere por tile, de cima para baixo e da esquerda para a direita (ADR-0056).
 *
 * @minItems 1
 * @maxItems 1024
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "TerrainRows".
 */
export type TerrainRows = [string, ...string[]];
/**
 * Id de uma crença do agente (ADR-0060): bel-0001.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "BeliefId".
 */
export type BeliefId = string;
/**
 * Quanto o agente acredita, de 0 a 1 (ADR-0060).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Confidence".
 */
export type Confidence = number;
/**
 * Evidências de uma crença: ticks e fatos de uma linha, do que o agente percebeu; nunca o `internal`.
 *
 * @maxItems 20
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "BeliefEvidence".
 */
export type BeliefEvidence =
  | []
  | [string]
  | [string, string]
  | [string, string, string]
  | [string, string, string, string]
  | [string, string, string, string, string]
  | [string, string, string, string, string, string]
  | [string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string]
  | [string, string, string, string, string, string, string, string, string, string, string, string]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ]
  | [
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
      string,
    ];
export type DataFichaHourV1 = string;

export interface ContractsBundle {}
/**
 * Posição em tiles.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Position".
 */
export interface Position {
  x: number;
  y: number;
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ItemStack".
 */
export interface ItemStack {
  item: ItemId;
  qty: number;
  /**
   * Dias até o lote mais antigo vencer pela validade nominal, quando o item tem validade (ADR-0062); zero vence hoje, negativo já passou da data e ainda não estragou (o contêiner conserva).
   */
  expires_in_days?: number;
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ControllerRef".
 */
export interface ControllerRef {
  type: ControllerType;
  id: string;
}
/**
 * Atributos visíveis de uma entidade (ADR-0025): nomes em snake_case, valores escalares.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Attributes".
 */
export interface Attributes {
  [k: string]: Scalar | undefined;
}
/**
 * Valor atual de cada necessidade (0 a 100), pelo nome definido no cartucho.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Needs".
 */
export interface Needs {
  [k: string]: number | undefined;
}
/**
 * Parâmetros de uma ação. A forma depende da ação e é validada pelo cartucho, não por este schema.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Params".
 */
export interface Params {
  [k: string]: unknown | undefined;
}
/**
 * Um parâmetro que quem joga escolhe (ADR-0051). Sem `choices`, é um número inteiro.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AffordanceParam".
 */
export interface AffordanceParam {
  name: Token;
  label: string;
  choices?: string[];
  /**
   * Onde as escolhas valem: a lista toda, o que o avatar tem ou o que a entidade clicada guarda.
   */
  source: "any" | "inventory" | "target";
  minimum?: number;
  default?: number;
  /**
   * As escolhas incluem também as entidades guardadas na fonte, pelo id: as ferramentas no inventário ou no baú (ADR-0068).
   */
  entities?: boolean;
  /**
   * O preço de tabela de cada escolha que tem preço (M21).
   */
  prices?: {
    [k: string]: number | undefined;
  };
  /**
   * O começo do nome do atributo do alvo com o preço de agora de cada escolha: o prefixo seguido da escolha, com - trocado por _ como nos nomes de atributo (preco_semente_milho, diaria_ze_graudo). Sem ele no alvo, vale o de tabela (M21).
   */
  price_attribute?: string;
  /**
   * O atributo do alvo com as escolhas que há hoje, separadas por vírgula (estoque_hoje) (M21).
   */
  stock_attribute?: string;
  /**
   * A escolha só vale se quem joga tem o item com este começo seguido dela (`semente_` e a cultura); o menu mostra quantos tem (M21).
   */
  held_prefix?: string;
  /**
   * Uma nota de cada escolha, como a ficha de um ajudante (M21).
   */
  option_notes?: {
    [k: string]: string | undefined;
  };
}
/**
 * Uma ação no menu de um tipo de entidade, ou do próprio avatar (`self`). O menu só sugere; quem decide é o kernel (ADR-0051).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Affordance".
 */
export interface Affordance {
  action: Token;
  label: string;
  /**
   * Tipos de entidade em que a ação aparece; `self` é o próprio avatar; um tipo de terreno (`grass`) põe a ação no menu de um tile vazio desse terreno, e o tile vai em `target` como `{x, y}` (ADR-0068).
   *
   * @minItems 1
   */
  on: [Token, ...Token[]];
  /**
   * A entidade clicada vai no parâmetro `target`.
   */
  target: boolean;
  params?: AffordanceParam[];
  /**
   * O que a ação custa pela tabela do cartucho, para o menu (M21): a energia gasta na conclusão (sem o dobro da fome) e a duração em minutos simulados.
   */
  cost?: {
    energy: number;
    minutes: number;
  };
  /**
   * Uma nota para quem joga, como o horário de quem atende (aberto das 08:00 às 18:00) (M21).
   */
  note?: string;
  /**
   * O que precisa valer para a ação fazer sentido agora, para o menu desabilitá-la e dizer por quê (M21): um atributo do alvo com um dos valores de `values`, ou um item no inventário de quem joga. O menu só sugere; quem decide é o kernel.
   */
  requires?: {
    attribute?: Token;
    item?: string;
    hint: string;
    values?: (string | number | boolean | null)[];
  }[];
}
/**
 * Como a linha do tempo conta um tipo de evento, declarado pelo cartucho (ADR-0068). Vale o rótulo mais específico (mais campos em `where`) cujos campos do texto existem no evento; no empate, o primeiro declarado. Sem rótulo, a tela mostra o tipo cru.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EventLabel".
 */
export interface EventLabel {
  event: string;
  /**
   * Campos do evento que precisam bater; caminhos com ponto (`params.action`).
   */
  where?: {
    [k: string]: Scalar | undefined;
  };
  /**
   * O texto, com campos do evento entre chaves e caminhos com ponto (`plantou {params.crop} no {params.target}`).
   */
  text: string;
}
/**
 * Uma métrica do dia simulado, declarada pelo cartucho e contada pela projeção comum (ADR-0054). `count` conta um tipo de evento, ou soma um campo dele com `field` (ADR-0069); `max_need` guarda o pico de uma necessidade; `item` guarda a quantidade de um item com os avatares no fim do dia.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "Metric".
 */
export interface Metric {
  id: Token;
  label: string;
  kind: "count" | "max_need" | "item";
  /**
   * Num `count`, o campo numérico do evento que se soma no lugar de contar: as moedas recebidas, por exemplo (ADR-0069).
   */
  field?: string;
  /**
   * O tipo de evento contado (`count`).
   */
  event?: string;
  /**
   * Campos do evento que precisam bater; caminhos com ponto (`params.target`).
   */
  where?: {
    [k: string]: Scalar | undefined;
  };
  by?: MetricGroup;
  need?: Token;
  item?: ItemId;
}
export interface MetricGroup {
  field: string;
  attribute?: Token;
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "SeenClock".
 */
export interface SeenClock {
  tick: Tick;
  sim_time: string;
  day: Day;
  phase: Token;
  /**
   * A data do calendário do ano acelerado (ADR-0067), à parte do simtime; ausente sem ano declarado.
   */
  date?: string;
  season?: Token;
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "SeenWeather".
 */
export interface SeenWeather {
  condition: Token;
  day: Day;
  tomorrow?: Token;
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "SeenAction".
 */
export interface SeenAction {
  action_id: ActionId;
  action: Token;
  params: Params;
  end_tick: Tick;
  applied_tick?: Tick;
  interrupt?: Interrupt;
}
/**
 * O próprio avatar: posição, necessidades, se dorme e a ação em curso.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "SeenSelf".
 */
export interface SeenSelf {
  entity_id: EntityId;
  position: Position;
  needs: Needs;
  asleep: boolean;
  action?: SeenAction;
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "SeenContainer".
 */
export interface SeenContainer {
  container_id: EntityId;
  items: ItemStack[];
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "SeenEntity".
 */
export interface SeenEntity {
  entity_id: EntityId;
  kind: Token;
  position?: Position;
  container_id?: EntityId;
  attributes: Attributes;
}
/**
 * O pedido de decisão que a entrega da percepção responde: o motivo e quem deve responder (ADR-0048).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "DecisionRequest".
 */
export interface DecisionRequest {
  reason:
    | "session_started"
    | "possessed"
    | "action_completed"
    | "action_rejected"
    | "action_interrupted"
    | "phase_changed"
    | "need_threshold"
    | "woke_up";
  controller: ControllerRef;
}
/**
 * Um evento que o avatar percebeu desde a última entrega: o tick, o tipo e o payload, como foram publicados.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "SeenEvent".
 */
export interface SeenEvent {
  tick: Tick;
  type: string;
  data: {
    [k: string]: unknown | undefined;
  };
}
/**
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "TerrainTile".
 */
export interface TerrainTile {
  /**
   * A classe do tile no tileset (grass, river…); vazia quando o tile não tem classe.
   */
  kind: string;
  properties: Attributes;
}
/**
 * Legenda do terreno: o que cada caractere das linhas significa (ADR-0056).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "TerrainLegend".
 */
export interface TerrainLegend {
  [k: string]: TerrainTile | undefined;
}
/**
 * O terreno ao alcance do avatar: as linhas a partir de origin (o canto superior esquerdo da janela), com a legenda.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "TerrainWindow".
 */
export interface TerrainWindow {
  origin: Position;
  rows: TerrainRows;
  legend: TerrainLegend;
}
/**
 * O que o cartucho declara sobre a percepção (ADR-0056).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "PerceptionConfig".
 */
export interface PerceptionConfig {
  /**
   * Distância de Chebyshev, em tiles, do que um avatar enxerga; null é o mapa inteiro.
   */
  radius: number | null;
  /**
   * Tipos de entidade que todo avatar enxerga além do raio: as construções fixas, que quem mora ali conhece (ADR-0067). Ausente: nenhum.
   */
  landmarks?: Token[];
  /**
   * O raio em cada fase do dia, por nome da fase; a fase que não aparece usa `radius` (ADR-0068).
   */
  by_phase?: {
    [k: string]: number | undefined;
  };
  /**
   * Itens que, no inventário do avatar, garantem um raio mínimo: item -> raio (a lanterna; ADR-0068).
   */
  lights?: {
    [k: string]: number | undefined;
  };
}
/**
 * Tokens de uma chamada de modelo, como o provedor os contou (ADR-0058): entrada, saída, lidos do cache e gravados no cache.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LlmUsage".
 */
export interface LlmUsage {
  input_tokens: number;
  output_tokens: number;
  cache_read_input_tokens?: number;
  cache_creation_input_tokens?: number;
}
/**
 * De onde a crença veio (contratos §8.4): do que o agente observou, ou de quem lhe contou (`by`).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "BeliefSource".
 */
export interface BeliefSource {
  kind: "observation" | "told";
  /**
   * Quem contou, quando `kind` é `told`.
   */
  by?: string;
}
/**
 * Um alerta do escritório vivo na faixa das telas (ADR-0100): o que falta ou o que caiu, com a chave que o tira quando passa.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RealtimeAlert".
 */
export interface RealtimeAlert {
  /**
   * O que é, para o supervisor tirar o alerta quando passar: `falta:docker`, `falta:ANTHROPIC_API_KEY`, `servico:phone`.
   */
  key: string;
  /**
   * A frase da faixa, pronta.
   */
  text: string;
}
/**
 * Um item do acervo da organização (o M36, ADR-0107): a ficha, sem o texto.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "KnowledgeItem".
 */
export interface KnowledgeItem {
  item_id: string;
  title: string;
  kind: "document" | "record" | "rule" | "memory";
  status: "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding";
  origin: KnowledgeOrigin;
  summary?: string;
  project?: string;
  valid_until?: string;
  replaces?: string;
  replaced_by?: string;
  reserved?: boolean;
  restricted?: boolean;
  /**
   * @maxItems 20
   */
  held?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  filename?: string;
  size?: number;
  /**
   * O arquivo original está guardado e dá para baixar.
   */
  original?: boolean;
  discard_at?: string;
}
export interface KnowledgeOrigin {
  by: string;
  at: string;
  source?: string;
  commit?: string;
  approved_by?: string;
  approved_at?: string;
}
/**
 * Um trecho do acervo, com o item e o lugar de onde veio.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "KnowledgeExcerpt".
 */
export interface KnowledgeExcerpt {
  excerpt_id?: number;
  item_id: string;
  title: string;
  kind: "document" | "record" | "rule" | "memory";
  place: string;
  text: string;
  approved_at?: string;
  restricted?: boolean;
}
/**
 * Uma pergunta ao FOS 9000 e, quando pronta, a resposta com as fontes.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "KnowledgeAnswer".
 */
export interface KnowledgeAnswer {
  question_id: string;
  who?: string;
  /**
   * A pergunta.
   */
  text: string;
  at: string;
  /**
   * `not_found`: não há isso no acervo. `capped`: o teto do mês foi atingido.
   */
  state: "pending" | "answered" | "not_found" | "failed" | "capped";
  /**
   * @maxItems 200
   */
  parts?: KnowledgePart[];
  /**
   * @maxItems 20
   */
  sources?:
    | []
    | [KnowledgeExcerpt]
    | [KnowledgeExcerpt, KnowledgeExcerpt]
    | [KnowledgeExcerpt, KnowledgeExcerpt, KnowledgeExcerpt]
    | [KnowledgeExcerpt, KnowledgeExcerpt, KnowledgeExcerpt, KnowledgeExcerpt]
    | [KnowledgeExcerpt, KnowledgeExcerpt, KnowledgeExcerpt, KnowledgeExcerpt, KnowledgeExcerpt]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ]
    | [
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
        KnowledgeExcerpt,
      ];
  /**
   * O texto não cita fonte nenhuma.
   */
  unsourced?: boolean;
  /**
   * Quantos itens casaram e quem pergunta não pode ver.
   */
  hidden?: number;
  /**
   * Duas fontes discordam; a mais nova vale.
   */
  conflict?: boolean;
  usd?: number;
  model?: string;
  why?: string;
}
export interface KnowledgePart {
  text: string;
  /**
   * As fontes deste pedaço: a posição de cada uma em `sources`, a partir de 1.
   *
   * @maxItems 20
   */
  sources:
    | []
    | [number]
    | [number, number]
    | [number, number, number]
    | [number, number, number, number]
    | [number, number, number, number, number]
    | [number, number, number, number, number, number]
    | [number, number, number, number, number, number, number]
    | [number, number, number, number, number, number, number, number]
    | [number, number, number, number, number, number, number, number, number]
    | [number, number, number, number, number, number, number, number, number, number]
    | [number, number, number, number, number, number, number, number, number, number, number]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ]
    | [
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
        number,
      ];
}
/**
 * Controlador propõe uma ação para o avatar.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdActionProposeV1".
 */
export interface CmdActionProposeV1 {
  avatar_id: EntityId;
  action: Token;
  params: Params;
  intent?: string;
  at_tick?: Tick;
}
/**
 * Pede a posse do avatar para um controlador.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdAvatarPossessV1".
 */
export interface CmdAvatarPossessV1 {
  avatar_id: EntityId;
  controller: ControllerRef;
  /**
   * Toma o assento de outra pessoa (o M33, ADR-0104): sem ele, o kernel recusa com `seat_taken` a posse de um avatar que já está com outro controlador humano. Só o gateway o põe, para quem o papel deixa tomar (o proprietário).
   */
  take?: boolean;
}
/**
 * Devolve o avatar ao controlador padrão do cartucho.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdAvatarReleaseV1".
 */
export interface CmdAvatarReleaseV1 {
  avatar_id: EntityId;
  /**
   * Solta o avatar de outra pessoa (o M33, ADR-0104): sem ele, o kernel recusa com `seat_taken` a soltura pedida por um humano que não é o controlador do avatar. Só o gateway o põe, para quem o papel deixa tomar (o proprietário).
   */
  take?: boolean;
}
/**
 * O relógio ancorado no real (ADR-0078): ao subir, o mundo salta até o tick de agora, pulando o que não acontece e rodando o que vence no caminho. A raiz de composição do kernel o manda, e o diário o guarda para o replay.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdClockCatchUpV1".
 */
export interface CmdClockCatchUpV1 {
  to_tick: Tick;
  reason: Token;
}
/**
 * Pede a pausa do relógio.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdClockPauseV1".
 */
export interface CmdClockPauseV1 {
  reason: "debug" | "maintenance" | "budget";
}
/**
 * Pede a retomada do relógio.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdClockResumeV1".
 */
export interface CmdClockResumeV1 {}
/**
 * Pede a troca de modo do relógio.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdClockSetModeV1".
 */
export interface CmdClockSetModeV1 {
  mode: ClockMode;
  reason?: string;
}
/**
 * Pede a troca de escala do relógio.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdClockSetScaleV1".
 */
export interface CmdClockSetScaleV1 {
  scale: number;
  reason: "operator" | "experiment" | "budget" | "human";
}
/**
 * Avança N ticks com o relógio pausado.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdClockStepV1".
 */
export interface CmdClockStepV1 {
  ticks: number;
}
/**
 * O publicador não pôde integrar a entrega de um pedido de projeto (o M35, ADR-0106): o ramo do projeto andou e conflita, a constituição a recusou ou o plano não se lê. O kernel a devolve ao dev, na mesma conta das devoluções do revisor.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeDeliverySendBackV1".
 */
export interface CmdOfficeDeliverySendBackV1 {
  ticket_id: EntityId;
  why: Token;
  /**
   * O que o dev precisa consertar.
   */
  comment: string;
}
/**
 * A resposta do usuário a uma mão levantada, vinda do telefone (o M29, ADR-0098): a central da linha a manda ao kernel, que confere a mão, a opção e o texto como na resposta da tela e publica o `office.hand.answered.v1`, com o canal `phone` e o gerente como quem respondeu. Um botão traz a opção; uma resposta citando a pergunta traz o texto. O comando fica no diário, e o replay o refaz sem perguntar ao telefone.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeHandAnswerV1".
 */
export interface CmdOfficeHandAnswerV1 {
  hand_id: EntityId;
  /**
   * A opção do botão tocado, contada de 1. Sem ela, o texto é obrigatório (o kernel confere).
   */
  option?: number;
  /**
   * O que o usuário escreveu, citando a pergunta; com a opção, um comentário nela.
   */
  text?: string;
}
/**
 * A homologação falhou na ponta do ramo de um projeto (o M35, ADR-0106). O kernel confere que é a ponta de agora, marca o projeto e publica o office.project.homologation_failed, com o pedido de conserto que abriu, até o máximo de voltas sem o humano.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeHomologationFailV1".
 */
export interface CmdOfficeHomologationFailV1 {
  project_id: EntityId;
  /**
   * O commit da ponta do ramo do projeto.
   */
  head: string;
  /**
   * O passo que falhou e o que ele disse, para quem conserta.
   */
  report: string;
}
/**
 * O recado do telefone (o M29, ADR-0098, decisão 8): o texto que o usuário manda pela linha sem citar uma pergunta e sem ser um comando. A central da linha o leva ao kernel, que publica o office.phone.noted.v1, de visibilidade observer: o recado fica na conversa e na fila da tela, e nenhuma mente o lê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficePhoneNoteV1".
 */
export interface CmdOfficePhoneNoteV1 {
  /**
   * O recado, até 1.000 caracteres (o tamanho da resposta a uma mão).
   */
  text: string;
}
/**
 * O desenho de um dev, lido pelo publicador da entrega do pedido de desenho (o M38, ADR-0110): o texto de `docs/projetos/<projeto>/desenhos/<dev>.md`, que o publicador já pôs no ramo do projeto, sem PR. O kernel confere o tamanho, guarda o texto no pedido, o aceita e publica o office.project.designed.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeProjectDesignV1".
 */
export interface CmdOfficeProjectDesignV1 {
  ticket_id: EntityId;
  /**
   * O desenho, como está no arquivo.
   */
  text: string;
  /**
   * O commit do ramo do projeto com o desenho.
   */
  commit?: string;
}
/**
 * A homologação passou na ponta do ramo de um projeto (o M35, ADR-0106). O kernel confere que é a ponta de agora e publica o office.project.homologated; com todos os pedidos do plano aceitos, o projeto fica homologado, e o publicador abre o PR final.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeProjectHomologateV1".
 */
export interface CmdOfficeProjectHomologateV1 {
  project_id: EntityId;
  /**
   * O commit da ponta do ramo do projeto.
   */
  head: string;
}
/**
 * O plano de um projeto, lido pelo publicador do `plano.yaml` da entrega do pedido do plano (o M35, ADR-0106). O kernel confere o plano (as funções, as dependências só para trás, os tamanhos) e publica o office.project.plan_proposed; o plano que não confere volta a quem planeja, com o motivo, no office.ticket.returned.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeProjectPlanV1".
 */
export interface CmdOfficeProjectPlanV1 {
  ticket_id: EntityId;
  plan: DataPlanoV1;
}
/**
 * O plano de um projeto (o M35, ADR-0106): os pedidos em ordem, com o aceite, o tamanho, a função de quem pega, as dependências e os caminhos da segunda classe da constituição que o pedido pode tocar. Quem planeja entrega o arquivo `docs/projetos/<projeto>/plano.yaml` no ramo do projeto; aprovado, cada item vira um pedido no quadro, na ordem do arquivo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "DataPlanoV1".
 */
export interface DataPlanoV1 {
  type: "campsverso.data.plano.v1";
  project: EntityId;
  /**
   * O plano em poucas linhas, para a tela e para o telefone.
   */
  summary?: string;
  homologation?: PlanoHomologation;
  /**
   * Os pedidos, na ordem em que nascem no quadro.
   *
   * @minItems 1
   * @maxItems 30
   */
  tickets: [PlanoItem, ...PlanoItem[]];
}
/**
 * O mundo que a homologação sobe para o proprietário testar, quando o projeto tem um dele (ADR-0109). Sem o campo, o demo do escritório. Os testes da tela do escritório rodam sempre.
 */
export interface PlanoHomologation {
  /**
   * O nome do arquivo em `config/worlds/`, sem o `.yaml`. Até ele entrar no ramo, sobe o demo do escritório; com todos os pedidos dentro, a falta dele reprova a ponta.
   */
  world: string;
  tests?: Token;
}
export interface PlanoItem {
  /**
   * O nome do item dentro do plano, para as dependências (`tela-ficha`).
   */
  id: string;
  title: string;
  description?: string;
  /**
   * Quando o pedido está pronto: o que o gerente confere no aceite.
   */
  acceptance: string;
  size: "P" | "M" | "G";
  function: Token;
  /**
   * Os itens anteriores do plano que precisam estar aceitos antes. Só os anteriores: o plano não tem ciclo.
   *
   * @maxItems 30
   */
  depends?: string[];
  /**
   * Os caminhos da segunda classe da constituição ("só com alçada") que o pedido pode tocar. A aprovação do plano vale como o ok de antemão do proprietário.
   *
   * @maxItems 20
   *
   * Items: Um caminho do repositório, relativo à raiz; o `*` vale como no glob.
   */
  clearance?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * A fase do plano em que a tarefa entra (o M37), para a tela agrupar.
   */
  phase?: string;
  /**
   * As histórias da especificação que a tarefa atende (o M37). Com uma especificação, o plano cobre todas.
   *
   * @minItems 1
   * @maxItems 12
   */
  stories?:
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
}
/**
 * Uma mudança no PR final de um projeto, do ramo dele para o `main` (o M35, ADR-0106), vinda do GitHub. Só o proprietário mescla esse PR: o publicador só o abre e relata.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeProjectReportV1".
 */
export interface CmdOfficeProjectReportV1 {
  project_id: EntityId;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * Aberto, mesclado pelo proprietário (a promoção) ou fechado sem mesclar.
   */
  state: "opened" | "merged" | "closed";
  /**
   * O endereço do PR, ao abrir.
   */
  url?: string;
  /**
   * O commit da ponta do ramo do projeto.
   */
  head?: string;
}
/**
 * Uma mudança num PR do dev, vinda do GitHub (ADR-0083): o vigia do GitHub a manda ao kernel, que confere e publica o fato `office.ticket.pr_*`. O comando fica no diário, e o replay o refaz sem perguntar ao GitHub.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficePullRequestReportV1".
 */
export interface CmdOfficePullRequestReportV1 {
  ticket_id: EntityId;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O que aconteceu: aberto, mudou (o topo ou o CI), mesclado, ou fechado sem mesclar.
   */
  state: "opened" | "updated" | "merged" | "closed";
  /**
   * O endereço do PR.
   */
  url?: string;
  /**
   * O ramo do dev, sempre sob `dev/`.
   */
  branch?: string;
  /**
   * O commit do topo do ramo.
   */
  head?: string;
  /**
   * O CI do topo do ramo: rodando, verde ou vermelho.
   */
  ci?: "pending" | "success" | "failure";
  /**
   * O commit da mesclagem, num PR mesclado no ramo de um projeto (o M35, ADR-0106): a ponta nova do ramo.
   */
  merge_commit?: string;
}
/**
 * O veredito do revisor de outra família sobre a entrega de um pedido de projeto (o M35, ADR-0106). O kernel o prende ao topo do ramo e publica o office.ticket.pr_reviewed; com um achado grave, devolve a entrega ao dev, até o máximo de vezes do office.yaml, e depois leva o pedido ao gerente.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficePullRequestReviewV1".
 */
export interface CmdOfficePullRequestReviewV1 {
  ticket_id: EntityId;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O commit que o revisor leu.
   */
  head: string;
  /**
   * O veredito da primeira linha da revisão; sem o campo, o revisor não o disse.
   */
  verdict?: "mesclar" | "conferir" | "devolver";
  /**
   * Quantos achados graves a revisão tem.
   */
  grave: number;
  /**
   * Quantos achados a revisão tem, de qualquer gravidade.
   */
  findings: number;
  /**
   * O que o dev lê se a entrega voltar: os achados, os graves primeiro.
   */
  comment: string;
  /**
   * O modelo que revisou.
   */
  model: string;
}
/**
 * A resposta do proprietário a uma pergunta da abertura, vinda do telefone (o M37, ADR-0108). O kernel confere a pergunta e a opção como na tela e publica o `office.question.answered.v1`, com o canal `phone`. Traz a opção, o texto ou o `how`.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeQuestionAnswerV1".
 */
export interface CmdOfficeQuestionAnswerV1 {
  question_id: EntityId;
  /**
   * A opção do botão tocado, contada de 1.
   */
  option?: number;
  /**
   * O que o proprietário escreveu, citando a pergunta.
   */
  text?: string;
  /**
   * O botão "Decidam vocês" ou "Pular".
   */
  how?: "delegada" | "pulada";
}
/**
 * O `/pausar <nome>` do telefone (o M32, ADR-0103): o gerente pausa o pedido que o dev está fazendo, como o botão "Pausar a sessão" da ficha. A central da linha manda; o kernel publica o office.session.pause_requested. A recusa (o dev sem pedido em "fazendo") sai no world.command.rejected, com o motivo em português, que a central leva ao usuário.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeSessionPauseV1".
 */
export interface CmdOfficeSessionPauseV1 {
  dev: EntityId;
}
/**
 * O `/fechar` do telefone (o M29, ADR-0098, decisão 12): acaba a visita que o `/abrir` abriu. Os devs que ele chamou vão embora, dispensados pelo gerente, e o gerente sai quando a sala fica sem dev. O kernel publica o office.visit.closed; sem visita aberta pelo telefone, a recusa sai no world.command.rejected.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeVisitCloseV1".
 */
export interface CmdOfficeVisitCloseV1 {}
/**
 * O `/abrir` do telefone (o M29, ADR-0098, decisão 12): fora do expediente, o gerente vai para a sala e chama os devs pela convocação (a parte 5 do M25). A central da linha manda; o kernel confere o expediente, a janela da convocação, uma abertura de cada vez e o máximo do dia, e publica o office.visit.opened, com o office.staff.summoned de cada dev. A recusa sai no world.command.rejected, com o motivo em português, que a central leva ao usuário.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOfficeVisitOpenV1".
 */
export interface CmdOfficeVisitOpenV1 {
  /**
   * Só estes devs (`/abrir tiago,livia`), cada um com a convocação no acordo dele; sem a lista, os que vêm sozinhos quando o gerente entra (`on_manager_enter`), para a noite não custar mais mentes do que o acordo diz.
   *
   * @minItems 1
   * @maxItems 8
   */
  devs?:
    | [EntityId]
    | [EntityId, EntityId]
    | [EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId];
}
/**
 * Pede à guarda de orçamento novos tetos, com o mundo vivo (ADR-0080). Os tetos que não vêm ficam como estão. Quem consome é a guarda, e não o kernel; ela responde com ops.budget.limits_changed.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOpsBudgetSetV1".
 */
export interface CmdOpsBudgetSetV1 {
  /**
   * O teto de cada dia simulado.
   */
  usd_per_sim_day?: number;
  /**
   * O teto de cada pedido do escritório (ADR-0080).
   */
  usd_per_ticket?: number;
  /**
   * O teto do mundo inteiro.
   */
  usd_total?: number;
  /**
   * O teto de um projeto aberto, pelo id (ADR-0106): só os que mudam. O de um projeto que a guarda não conhece é deixado de lado.
   */
  projects?: {
    [k: string]: number | undefined;
  };
  reason: string;
}
/**
 * O freio das mentes (o M29, ADR-0098): para (`on` falso) ou religa (`on` verdadeiro) as mentes do mundo, de onde o usuário estiver; vem do `/parar` e do `/religar` do telefone. Quem consome é a guarda de orçamento, e não o kernel: ela guarda o freio no livro-caixa, responde com ops.minds.switched e põe `stopped` no sinal de vida. A mente parada desliga como no teto do dia, e a rotina conduz o dev.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOpsMindsSwitchV1".
 */
export interface CmdOpsMindsSwitchV1 {
  /**
   * Verdadeiro religa as mentes; falso as para.
   */
  on: boolean;
  reason: string;
}
/**
 * Pede à central do telefone um código de pareamento (o M29, ADR-0098, passo 7): o "Ligar o telefone" da tela do operador. Não leva segredo: a central gera o código e o mostra só no sinal de vida dela (live/phone.v1), que nenhum stream guarda. Quem consome é a central, e não o kernel. Com um telefone já pareado, ou um pedido de mais de um minuto (o que esperou a central subir), ela não faz nada; com um código ainda valendo, mostra o mesmo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdOpsPhonePairV1".
 */
export interface CmdOpsPhonePairV1 {
  reason: string;
}
/**
 * Pede a alternância de uma regra (ADR-0015).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdRulesToggleV1".
 */
export interface CmdRulesToggleV1 {
  rule: Token;
  enabled: boolean;
  params?: Attributes;
  reason: string;
  experiment_id?: string;
}
/**
 * A versão do código que roda o mundo (ADR-0083): ao subir, a raiz de composição do kernel a manda quando o supervisor do escritório vivo diz qual commit subiu. O kernel guarda a versão no estado e, se ela mudou, publica `world.version.changed`. O diário guarda o comando, e o replay o refaz sem perguntar ao git.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CmdWorldVersionRecordV1".
 */
export interface CmdWorldVersionRecordV1 {
  /**
   * O commit que subiu.
   */
  commit: string;
  /**
   * A data do commit, com o fuso.
   */
  date: string;
  /**
   * Os PRs mesclados desde a versão de antes, quando o supervisor os conhece.
   *
   * @maxItems 100
   */
  pull_requests?: number[];
}
/**
 * A especificação de um projeto (o M37, ADR-0108): o quê e o porquê, antes do como. Sai da reunião de abertura e das respostas do proprietário; o publicador a grava em `docs/projetos/<projeto>/especificacao.yaml`, ao lado do requisito, e o plano cobre cada história dela.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "DataEspecificacaoV1".
 */
export interface DataEspecificacaoV1 {
  type: "campsverso.data.especificacao.v1";
  project: EntityId;
  /**
   * Para quê, e como saber que deu certo.
   */
  objective: string;
  /**
   * As histórias, da mais importante para a menos.
   *
   * @minItems 1
   * @maxItems 12
   */
  stories:
    | [EspecificacaoHistoria]
    | [EspecificacaoHistoria, EspecificacaoHistoria]
    | [EspecificacaoHistoria, EspecificacaoHistoria, EspecificacaoHistoria]
    | [EspecificacaoHistoria, EspecificacaoHistoria, EspecificacaoHistoria, EspecificacaoHistoria]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ]
    | [
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
        EspecificacaoHistoria,
      ];
  /**
   * O que fica de fora.
   *
   * @maxItems 12
   */
  out_of_scope?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * O que ficou sem resposta, e o que se assume no lugar.
   *
   * @maxItems 12
   */
  open?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
}
export interface EspecificacaoHistoria {
  /**
   * O nome da história, que as tarefas do plano citam (`h1`).
   */
  id: string;
  title: string;
  /**
   * 1 é indispensável; 3 pode ficar para depois.
   */
  priority: number;
  /**
   * Os critérios de aceite, na forma "QUANDO isto, O SISTEMA DEVE aquilo".
   *
   * @minItems 1
   * @maxItems 8
   */
  criteria:
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string];
}
/**
 * A ficha de uma pessoa do mundo (o M34, ADR-0105): um dado só, feito à mão, num arquivo por pessoa no cenário (`cartridges/<cenário>/fichas/<id>.yaml`). Diz quem ela é (o nome, o artigo e o cartão), o papel dela no gênero, a mente e as mãos padrão e o acordo de convocação. O mundo pode pôr outra mente ou outras mãos por cima. As fichas entram na constituição: o dev não muda a própria ficha nem a de outro.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "DataFichaV1".
 */
export interface DataFichaV1 {
  type: "campsverso.data.ficha.v1";
  /**
   * O id do avatar, o mesmo do nome do arquivo.
   */
  id: string;
  /**
   * O nome que a tela, o PR e o telefone mostram.
   */
  name: string;
  /**
   * O artigo do nome nas falas ("o pedido 3 é da Lívia").
   */
  article?: "o" | "a";
  /**
   * O papel da pessoa no gênero do cartucho (no escritório: `dev`, `gerente` ou `vigia`).
   */
  role: string;
  /**
   * A ordem da pessoa nas listas da tela, como o "Para quem" da prancheta. Sem ela, depois das que têm, pelo id.
   */
  order?: number;
  /**
   * O cartão de identidade, em Markdown: quem a pessoa é, como a mente a recebe. Sem ele, ninguém com modelo a assume.
   */
  card?: string;
  mind?: DataFichaMindV1;
  hands?: DataFichaHandsV1;
  on_call?: DataFichaOnCallV1;
  permissions?: DataFichaPermissionsV1;
  authority?: DataFichaAuthorityV1;
  /**
   * Os papéis na equipe (o M34, ADR-0105, decisão 6): nomes do catálogo das funções do gênero (no escritório, `planejar`, `programar`, `testar` e `tela`). O texto de cada uma entra nas instruções da sessão de quem a tem. Sem este campo, nenhuma além das instruções de sempre.
   *
   * @maxItems 8
   */
  functions?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string];
  limits?: DataFichaLimitsV1;
}
/**
 * A mente padrão: o modelo da conversa e das decisões. O mundo pode trocar.
 */
export interface DataFichaMindV1 {
  model: string;
  /**
   * O esforço do modelo (`low`, `medium`, `high`, `xhigh` ou `max`).
   */
  effort?: string;
  /**
   * A memória do escritório e a revisão da manhã (ADR-0060).
   */
  memory?: boolean;
  decision?: DataFichaDecisionV1;
}
/**
 * O andar da decisão do gerente (o M35, ADR-0106, decisão 5): o modelo que decide os assuntos de um projeto. Sem o campo, a mente não os decide.
 */
export interface DataFichaDecisionV1 {
  model: string;
  effort?: string;
}
/**
 * As mãos padrão: o sistema que programa os pedidos e o perfil de executar, com o modelo e o esforço (ADR-0093, decisão 18; o M38, ADR-0110). Sem o modelo, o da mente; sem o esforço, o da mente. O perfil de planejar (`plan`) vale no desenho, no plano e no conserto que sobe.
 */
export interface DataFichaHandsV1 {
  /**
   * O harness (`api`, `claude_code`, `codex` ou `antigravity`).
   */
  system: string;
  model?: string;
  /**
   * O esforço das mãos no perfil de executar (`low`, `medium`, `high`, `xhigh` ou `max`). Sem ele, o da mente.
   */
  effort?: string;
  plan?: DataFichaHandsPlanV1;
}
/**
 * O perfil de planejar (o M38, ADR-0110): o modelo e o esforço das mãos no desenho, no plano de um projeto e no pedido que voltou sozinho além da conta. O sistema é o mesmo. Sem um dos campos, o do perfil de executar.
 */
export interface DataFichaHandsPlanV1 {
  model?: string;
  /**
   * O esforço do modelo (`low`, `medium`, `high`, `xhigh` ou `max`).
   */
  effort?: string;
}
/**
 * O acordo de convocação próprio (a parte 5 do M25), por cima do padrão do cenário.
 */
export interface DataFichaOnCallV1 {
  enabled?: boolean;
  /**
   * Vem sozinho quando o gerente entra fora do expediente.
   */
  on_manager_enter?: boolean;
  /**
   * As horas do dia em que a convocação vale.
   *
   * @minItems 2
   * @maxItems 2
   */
  window?: [DataFichaHourV1, DataFichaHourV1];
  arrive_minutes?: number;
  max_hours?: number;
}
/**
 * O que cada tipo de controlador pode propor no corpo desta pessoa (o M34, ADR-0105, decisão 3): `papel` são as ações do papel dela no gênero, `todos` as de qualquer papel, e um nome soma aquela ação. Sem este campo, os três tipos têm as do papel; com ele, o tipo que não está aqui não propõe nenhuma ação. O `replay` pode a união. Andar, esperar e falar são do corpo e sempre valem.
 */
export interface DataFichaPermissionsV1 {
  /**
   * Quem entra pela tela.
   *
   * @maxItems 64
   */
  human?: string[];
  /**
   * A mente, com um modelo.
   *
   * @maxItems 64
   */
  llm?: string[];
  /**
   * O script, sem modelo.
   *
   * @maxItems 64
   */
  script?: string[];
}
/**
 * A alçada (o plano macro da v0.5, §7; o M34, ADR-0105, decisão 5): o que a pessoa decide sozinha, o que leva ao proprietário pelo telefone e o que nunca faz, em frases. Vai inteira para as instruções da mente; o kernel faz valer a parte que é ação, pelas permissões do `llm`.
 */
export interface DataFichaAuthorityV1 {
  /**
   * Decide sozinho.
   *
   * @maxItems 20
   */
  alone?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * Pergunta ao proprietário, pelo telefone.
   *
   * @maxItems 20
   */
  phone?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * Nunca.
   *
   * @maxItems 20
   */
  never?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
}
/**
 * Os limites da pessoa (o M34, ADR-0105): o que a ficha não diz é o padrão do gênero. O teto de gasto é do mundo.
 */
export interface DataFichaLimitsV1 {
  session?: DataFichaSessionLimitsV1;
  hands?: DataFichaHandQuotaV1;
  tickets?: DataFichaTicketLimitsV1;
}
/**
 * Os tetos de uma sessão das mãos (ADR-0089, decisão 8). O arquivo do mundo pode trocar as voltas por cima (`hands_turns`).
 */
export interface DataFichaSessionLimitsV1 {
  /**
   * As voltas.
   */
  turns?: number;
  /**
   * O custo estimado pelo harness, em dólares.
   */
  usd?: number;
  /**
   * O relógio, em minutos.
   */
  minutes?: number;
}
/**
 * As cotas da mão levantada (ADR-0098, decisão 7).
 */
export interface DataFichaHandQuotaV1 {
  /**
   * Por hora.
   */
  per_hour?: number;
  /**
   * Por dia.
   */
  per_day?: number;
}
/**
 * Os freios de um pedido do dev (ADR-0103).
 */
export interface DataFichaTicketLimitsV1 {
  /**
   * As sessões por pedido.
   */
  sessions?: number;
  /**
   * As reflexões por pedido, antes de o kernel estacionar.
   */
  reflections?: number;
}
/**
 * Envelope CloudEvents 1.0 com as extensões do Campsverso (contratos §5; ADR-0012, ADR-0013, ADR-0031). Os nomes dos atributos seguem o CloudEvents: minúsculas sem separador (ADR-0030).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EnvelopeV1".
 */
export interface EnvelopeV1 {
  specversion: "1.0";
  id: Uuid7;
  source: string;
  type: string;
  time: string;
  subject?: string;
  datacontenttype: "application/json";
  dataschema: string;
  worldid: string;
  cartridge: string;
  tick?: number;
  simtime?: string;
  seq: number;
  actor?: string;
  controller?: ControllerType;
  controllerid?: string;
  causationid?: Uuid7;
  correlationid?: Uuid7;
  provenance: "simulated" | "real" | "staged";
  visibility: "world" | "agent" | "observer" | "internal";
  traceparent?: string;
  data: {};
}
/**
 * Ação validada e agendada; applied_tick permite o replay exato.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ActionAcceptedV1".
 */
export interface ActionAcceptedV1 {
  action_id: ActionId;
  avatar_id: EntityId;
  action: Token;
  params: Params;
  applied_tick: Tick;
  /**
   * Duração prevista.
   */
  duration_ticks: number;
  replaces?: ActionId;
  interrupt?: Interrupt;
  /**
   * A intenção declarada na proposta (cmd.action.propose), copiada pelo kernel; a tela e a linha do tempo a mostram (ADR-0059).
   */
  intent?: string;
}
/**
 * Ação concluída; observable é só um resumo legível.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ActionCompletedV1".
 */
export interface ActionCompletedV1 {
  action_id: ActionId;
  avatar_id: EntityId;
  action: Token;
  params: Params;
  /**
   * Duração real.
   */
  duration_ticks: number;
  observable?: ObservableChange[];
}
export interface ObservableChange {
  entity_id: EntityId;
  property: Token;
  before: Scalar;
  after: Scalar;
}
/**
 * Regras, inclusive ocultas, que contribuíram para o resultado de uma ação.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ActionEffectsExplainedV1".
 */
export interface ActionEffectsExplainedV1 {
  action_id: ActionId;
  /**
   * @minItems 1
   */
  rules_applied: [RuleApplied, ...RuleApplied[]];
}
export interface RuleApplied {
  rule: Token;
  version: Semver;
  hidden: boolean;
  multiplier?: number;
}
/**
 * Ação iniciada que não chegou ao fim.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ActionFailedV1".
 */
export interface ActionFailedV1 {
  action_id: ActionId;
  avatar_id: EntityId;
  action: Token;
  reason: Token;
  /**
   * Quantos ticks a ação durou antes de parar (ADR-0052).
   */
  elapsed_ticks?: number;
}
/**
 * Ação recusada, com motivo legível por máquina.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "ActionRejectedV1".
 */
export interface ActionRejectedV1 {
  avatar_id: EntityId;
  action: Token;
  params: Params;
  reason: Token;
  detail?: string;
}
/**
 * O avatar está ocioso; o controlador com a posse responde com cmd.action.propose e o mesmo correlationid.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarDecisionRequestedV1".
 */
export interface AvatarDecisionRequestedV1 {
  avatar_id: EntityId;
  reason:
    | "session_started"
    | "possessed"
    | "action_completed"
    | "action_rejected"
    | "action_interrupted"
    | "phase_changed"
    | "need_threshold"
    | "woke_up";
  controller: ControllerRef;
  needs: Needs;
  position: Position;
}
/**
 * O avatar entrou no mundo (ADR-0072): um avatar declarado fora dele, como o ajudante que chega para trabalhar, aparece numa posição e passa a receber pedidos de decisão.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarEnteredV1".
 */
export interface AvatarEnteredV1 {
  avatar_id: EntityId;
  position: Position;
  reason: Token;
}
/**
 * O avatar desmaiou: acordado às 02:00 ou sem energia (ADR-0014).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarFaintedV1".
 */
export interface AvatarFaintedV1 {
  avatar_id: EntityId;
  reason: "late_night" | "exhausted";
  position: Position;
}
/**
 * O avatar saiu do mundo (ADR-0072): some do mapa, a ação em andamento é cancelada, as necessidades param, e ele não recebe pedidos de decisão até entrar de novo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarLeftV1".
 */
export interface AvatarLeftV1 {
  avatar_id: EntityId;
  position?: Position;
  reason: Token;
}
/**
 * Posse do avatar assumida por um controlador.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarPossessedV1".
 */
export interface AvatarPossessedV1 {
  avatar_id: EntityId;
  previous_controller?: ControllerRef;
  controller: ControllerRef;
  by: Actor;
}
/**
 * Posse devolvida ao controlador padrão do cartucho.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarReleasedV1".
 */
export interface AvatarReleasedV1 {
  avatar_id: EntityId;
  previous_controller: ControllerRef;
  controller: ControllerRef;
  by: Actor;
}
/**
 * @deprecated
 * O avatar acordou (ADR-0014). Substituído pelo v2, sem produtor desde o M2 (ADR-0042).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarSleepEndedV1".
 */
export interface AvatarSleepEndedV1 {
  avatar_id: EntityId;
  cause: "bed" | "faint";
  energy: number;
}
/**
 * O avatar acordou (ADR-0014, ADR-0041, ADR-0042).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarSleepEndedV2".
 */
export interface AvatarSleepEndedV2 {
  avatar_id: EntityId;
  /**
   * voluntary: o controlador mandou dormir; faint: desmaio.
   */
  cause: "voluntary" | "faint";
  bed_id?: EntityId;
  energy: number;
}
/**
 * @deprecated
 * O avatar dormiu na cama ou desmaiou (ADR-0014). Substituído pelo v2, sem produtor desde o M2 (ADR-0042).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarSleepStartedV1".
 */
export interface AvatarSleepStartedV1 {
  avatar_id: EntityId;
  cause: "bed" | "faint";
  position: Position;
  wake_at_tick: Tick;
}
/**
 * O avatar dormiu por escolha, na cama ou onde estava, ou desmaiou (ADR-0014, ADR-0041, ADR-0042).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarSleepStartedV2".
 */
export interface AvatarSleepStartedV2 {
  avatar_id: EntityId;
  /**
   * voluntary: o controlador mandou dormir; faint: desmaio.
   */
  cause: "voluntary" | "faint";
  bed_id?: EntityId;
  position: Position;
  wake_at_tick: Tick;
}
/**
 * O avatar falou (ADR-0078): a ação `say` do kernel, com o texto inteiro. A tela mostra um balão e a linha do tempo guarda a fala; quem está perto ouve. É como o gerente, que o humano assume, conversa com o dev do escritório.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "AvatarSpokeV1".
 */
export interface AvatarSpokeV1 {
  avatar_id: EntityId;
  action_id: ActionId;
  /**
   * O que o avatar disse, sem reescrever.
   */
  text: string;
  listener_id?: EntityId;
  position?: Position;
}
/**
 * As instruções que a mente de um avatar dá ao modelo, como ela as montou (o M34, ADR-0105, decisão 7): o cartão, as notas e as instruções de cada conversa, com o hash do todo. A mente publica ao subir; o gateway guarda a última de cada avatar e a mostra na ficha. Nunca leva a regra oculta (princípio 5), porque ela nunca está nas instruções.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "CognitionInstructionsPublishedV1".
 */
export interface CognitionInstructionsPublishedV1 {
  avatar_id: EntityId;
  /**
   * Uma parte por conversa da mente, na ordem dela: no dev, a sessão no nosso harness (`sessao`), a sessão pelas mãos de fora (`maos`) a conversa na sala (`conversa`) e a fala nas reuniões, com a especificação (`reuniao`); no gerente, a mesa da mão levantada (`mesa`), o andar da decisão (`decisao`) e as reuniões (`reuniao`).
   *
   * @minItems 1
   * @maxItems 8
   */
  parts:
    | [
        {
          name: string;
          text: string;
        },
      ]
    | [
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
      ]
    | [
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
      ]
    | [
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
      ]
    | [
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
      ]
    | [
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
      ]
    | [
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
      ]
    | [
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
        {
          name: string;
          text: string;
        },
      ];
  /**
   * O sha256 das partes, cada uma como `nome` e texto, em ordem.
   */
  sha256: string;
}
/**
 * Quem contratou dispensou o ajudante antes do fim (ADR-0072): ele vai embora, e os dias pagos não voltam.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EconomyLaborDismissedV1".
 */
export interface EconomyLaborDismissedV1 {
  helper: EntityId;
  employer: EntityId;
  /**
   * Os dias pagos que ficaram sem trabalho.
   */
  days_left: number;
  day: Day;
}
/**
 * O contrato do ajudante terminou (ADR-0072): ele trabalhou o último dia pago e volta a ficar livre no quadro.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EconomyLaborEndedV1".
 */
export interface EconomyLaborEndedV1 {
  helper: EntityId;
  employer: EntityId;
  day: Day;
}
/**
 * Alguém contratou um ajudante no quadro (ADR-0072): por `days` dias, pago adiantado; ele chega na manhã de `first_day`.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EconomyLaborHiredV1".
 */
export interface EconomyLaborHiredV1 {
  helper: EntityId;
  employer: EntityId;
  /**
   * Os dias contratados.
   */
  days: number;
  /**
   * A diária, em moedas.
   */
  wage: number;
  /**
   * O que se pagou na hora: a diária vezes os dias.
   */
  total: number;
  first_day: Day;
  day: Day;
}
/**
 * Alguém aceitou um pedido do quadro (ADR-0069): o pedido fica com ele até a entrega ou o prazo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EconomyOrderAcceptedV1".
 */
export interface EconomyOrderAcceptedV1 {
  order_id: EntityId;
  taker: EntityId;
  day: Day;
}
/**
 * Um pedido aceito foi entregue no prazo e pago na hora (ADR-0069).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EconomyOrderDeliveredV1".
 */
export interface EconomyOrderDeliveredV1 {
  order_id: EntityId;
  /**
   * Quem pediu, como aparece no quadro (Dona Cida, a padaria da praça).
   */
  client: string;
  item: ItemId;
  qty: number;
  /**
   * O pagamento total, em moedas, na entrega.
   */
  reward: number;
  taker: EntityId;
  day: Day;
}
/**
 * O prazo de um pedido passou e ele saiu do quadro (ADR-0069). Com `taker`, era um pedido aceito e não entregue.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EconomyOrderExpiredV1".
 */
export interface EconomyOrderExpiredV1 {
  order_id: EntityId;
  /**
   * Quem pediu, como aparece no quadro (Dona Cida, a padaria da praça).
   */
  client: string;
  item: ItemId;
  qty: number;
  due_day: Day;
  taker?: EntityId;
  day: Day;
}
/**
 * Um pedido novo apareceu num quadro de encomendas (ADR-0069): quem pede, o quê, quanto, até quando e quanto paga. O pedido é uma entidade dentro do quadro.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "EconomyOrderPostedV1".
 */
export interface EconomyOrderPostedV1 {
  order_id: EntityId;
  board_id: EntityId;
  /**
   * Quem pediu, como aparece no quadro (Dona Cida, a padaria da praça).
   */
  client: string;
  item: ItemId;
  qty: number;
  /**
   * O pagamento total, em moedas, na entrega.
   */
  reward: number;
  posted_day: Day;
  due_day: Day;
}
/**
 * Pagamento das vendas às 06:00, com o preço de cada item.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "FarmBuyerPaidV1".
 */
export interface FarmBuyerPaidV1 {
  container_id: EntityId;
  /**
   * @minItems 1
   */
  items: [PaidItem, ...PaidItem[]];
  total: number;
  day: Day;
}
export interface PaidItem {
  item: ItemId;
  qty: number;
  unit_price: number;
}
/**
 * Uma planta madura amanheceu comida por um bicho, e o canteiro ficou vazio (ADR-0067). O efeito é visível; por que este canteiro e não outro, não.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "FarmCropEatenV1".
 */
export interface FarmCropEatenV1 {
  plot_id: EntityId;
  crop: ItemId;
  day: Day;
  by: Token;
}
/**
 * Uma planta madura foi derrubada pela tempestade da noite, e o canteiro ficou vazio (ADR-0069). A tempestade vem na previsão da véspera.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "FarmCropKnockedDownV1".
 */
export interface FarmCropKnockedDownV1 {
  plot_id: EntityId;
  crop: ItemId;
  day: Day;
}
/**
 * Planta madura; days é a evidência observável da regra oculta (bíblia §13).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "FarmCropMaturedV1".
 */
export interface FarmCropMaturedV1 {
  plot_id: EntityId;
  crop: ItemId;
  planted_day: Day;
  day: Day;
  /**
   * Dias entre o plantio e a maturidade.
   */
  days: number;
}
/**
 * Planta murchou por falta de água ou, madura, porque ninguém a colheu.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "FarmCropWitheredV1".
 */
export interface FarmCropWitheredV1 {
  plot_id: EntityId;
  crop: ItemId;
  day: Day;
  /**
   * Viradas seguidas sem rega; 0 quando a planta madura murchou porque ninguém a colheu (ADR-0062).
   */
  dry_days: number;
}
/**
 * Alguém perguntou ao FOS 9000, e a resposta saiu (o M36, ADR-0107): quem, quantas fontes e o custo, para o `make medida` e a tela. O texto da pergunta não vai: fica só no registro da organização. O custo de cada chamada de modelo sai nos `llm.call.*`, que a guarda soma. A visibilidade é observer: nenhuma mente o lê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "KnowledgeAskedV1".
 */
export interface KnowledgeAskedV1 {
  /**
   * O login da pessoa ou o id do dev.
   */
  who: string;
  by: "person" | "dev";
  outcome: "answered" | "not_found" | "failed" | "capped";
  /**
   * Quantas fontes a resposta cita.
   */
  sources: number;
  /**
   * Quantos itens casaram e quem perguntou não podia ver.
   */
  hidden?: number;
  usd: number;
  ticket_id?: EntityId;
  ms?: number;
}
/**
 * Uma chamada de modelo terminou (ADR-0058): quem chamou, qual modelo, tokens, custo e latência. Nunca leva o prompt nem a resposta. Publicado pelo decorador da porta, não pelo adaptador.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LlmCallCompletedV1".
 */
export interface LlmCallCompletedV1 {
  controller: ControllerRef;
  purpose: Token;
  avatar_id?: EntityId;
  ticket_id?: EntityId;
  project_id?: EntityId;
  provider: Token;
  model: string;
  /**
   * Hash do pedido canônico: identifica a chamada e a linha da fita, sem levar o prompt.
   */
  prompt_sha256: string;
  latency_ms: number;
  /**
   * O id do pedido no provedor, para suporte.
   */
  request_id?: string;
  /**
   * O id do modelo que a resposta disse ser (ADR-0074), que pode ser mais exato que o pedido.
   */
  response_model?: string;
  /**
   * Quem atendeu de fato, quando o provedor é um roteador: o provedor que a OpenRouter usou (ADR-0074).
   */
  served_by?: string;
  /**
   * Quantas tentativas o adaptador fez até a resposta, quando repetiu a chamada (um 429, um 5xx, uma falha de rede); sem o campo, foi a primeira (ADR-0074, decisão 28).
   */
  attempts?: number;
  /**
   * O provedor flex se esgotou num erro passageiro e o provedor normal do mesmo modelo respondeu, pelo preço dele; sem o campo, respondeu a rota da corrida (ADR-0074, decisão 31).
   */
  fallback?: true;
  usage: LlmUsage;
  /**
   * Custo nominal pela tabela de preços do ambiente, ou o que o provedor disse ter cobrado, quando diz (a OpenRouter); com conselheiro, o total.
   */
  cost_usd: number;
  /**
   * O conselheiro que o provedor consultou dentro da chamada (ADR-0074): o modelo, quantas vezes, os tokens dele e o custo na tarifa dele, que já está no cost_usd.
   */
  advisor?: {
    model: string;
    calls: number;
    usage: LlmUsage;
    cost_usd: number;
  };
  /**
   * Falso quando a resposta veio da fita: ninguém pagou, e a guarda não conta.
   */
  charged: boolean;
  stop_reason: Token;
  effort?: "low" | "medium" | "high" | "xhigh" | "max";
  harness?: Token;
  /**
   * As ferramentas do provedor que a resposta declarou ter usado, do nome à contagem, só as acima de zero (ADR-0095, decisão 3): as pesquisas na web, as páginas lidas, o código rodado no laboratório. Sem preço por enquanto. Numa chamada das mãos, com nenhuma permitida, o campo quer dizer que a alfândega da porta falhou, e a sessão para. Sem o campo, nenhuma.
   */
  provider_tools?: {
    [k: string]: number | undefined;
  };
}
/**
 * Uma chamada de modelo falhou (ADR-0058): o erro classificado, se vale repetir, e a latência até a falha.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LlmCallFailedV1".
 */
export interface LlmCallFailedV1 {
  controller: ControllerRef;
  purpose: Token;
  avatar_id?: EntityId;
  ticket_id?: EntityId;
  provider: Token;
  model: string;
  /**
   * Hash do pedido canônico: identifica a chamada e a linha da fita, sem levar o prompt.
   */
  prompt_sha256: string;
  latency_ms: number;
  error:
    "rate_limit" | "timeout" | "connection" | "auth" | "bad_request" | "server" | "cassette_miss";
  message: string;
  retryable: boolean;
  /**
   * Verdadeiro quando a conta do laboratório ficou sem crédito ou bateu num teto de gasto dela (ADR-0112): repetir não adianta, e alguém tem de pôr crédito. Sem o campo, a falha é outra.
   */
  credit?: boolean;
}
/**
 * Uma crença nova (ADR-0060; contratos §8.4): o que o agente passou a acreditar, com quanta confiança, por que evidências e de que origem.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "MemoryBeliefFormedV1".
 */
export interface MemoryBeliefFormedV1 {
  avatar_id: EntityId;
  belief_id: BeliefId;
  /**
   * A crença, em uma frase.
   */
  statement: string;
  confidence: Confidence;
  evidence: BeliefEvidence;
  source: BeliefSource;
  /**
   * Por que a reflexão fez isso.
   */
  reason?: string;
}
/**
 * O agente abandonou uma crença (ADR-0060; contratos §8.4).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "MemoryBeliefRetractedV1".
 */
export interface MemoryBeliefRetractedV1 {
  avatar_id: EntityId;
  belief_id: BeliefId;
  /**
   * A crença, em uma frase.
   */
  statement: string;
  /**
   * Por que a reflexão fez isso.
   */
  reason?: string;
}
/**
 * A confiança de uma crença mudou, ou o enunciado foi refinado (ADR-0060; contratos §8.4), com a evidência que pesou.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "MemoryBeliefUpdatedV1".
 */
export interface MemoryBeliefUpdatedV1 {
  avatar_id: EntityId;
  belief_id: BeliefId;
  /**
   * A crença, em uma frase.
   */
  statement: string;
  confidence: {
    before: Confidence;
    after: Confidence;
  };
  evidence: BeliefEvidence;
  source: BeliefSource;
  /**
   * Por que a reflexão fez isso.
   */
  reason?: string;
}
/**
 * O agente anotou algo no caderno (ADR-0060): o parâmetro `note` de uma ferramenta, com o tick do envelope. Publicado pela mente; é o que o operador vê no caderno.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "MemoryNotedV1".
 */
export interface MemoryNotedV1 {
  avatar_id: EntityId;
  day: Day;
  text: string;
}
/**
 * A reflexão de um dia terminou (ADR-0060): o resumo, o plano para amanhã e quantas crenças foram formadas, atualizadas e retiradas. Nunca leva o prompt: só o hash do pedido.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "MemoryReflectedV1".
 */
export interface MemoryReflectedV1 {
  avatar_id: EntityId;
  day: Day;
  summary: string;
  /**
   * O que o agente pretende amanhã.
   */
  plan?: string;
  beliefs: {
    formed: number;
    updated: number;
    retracted: number;
    total: number;
  };
  /**
   * O experimento que a reflexão propôs para o dia seguinte (ADR-0070).
   */
  experiment?: {
    hypothesis: string;
    test: string;
    prediction: string;
  };
  /**
   * O veredito da reflexão sobre o experimento da noite anterior (ADR-0070).
   */
  experiment_result?: "cumpriu" | "falhou" | "inconclusivo";
  /**
   * Hash do pedido da reflexão, o mesmo do llm.call.completed.
   */
  prompt_sha256?: string;
  /**
   * Os dias revistos de uma vez, do mais antigo ao mais novo, quando a revisão cobre mais de um (a revisão da manhã do escritório, ADR-0080): a segunda revê a sexta. `day` é o mais novo deles.
   *
   * @minItems 1
   * @maxItems 31
   */
  days?: [Day, ...Day[]];
}
/**
 * A mão do dev foi respondida (ADR-0098, decisão 6): pelo gerente na tela, ou pelo usuário no telefone, que o gerente leva. A resposta é a única coisa da linha que acorda uma mente: o dev volta ao pedido com ela.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeHandAnsweredV1".
 */
export interface OfficeHandAnsweredV1 {
  hand_id: EntityId;
  number: number;
  avatar_id: EntityId;
  ticket_id: EntityId;
  ticket_number: number;
  by: EntityId;
  /**
   * Por onde a resposta veio: a tela do escritório ou o telefone (o M29, passo 2).
   */
  channel: "screen" | "phone";
  /**
   * A resposta: o texto de uma opção, ou o que o gerente escreveu.
   */
  answer: string;
  /**
   * A opção escolhida, contada de 1, quando a resposta foi um botão.
   */
  option?: number;
  controller?: ControllerRef;
}
/**
 * A mão do dev venceu sem resposta (ADR-0098, decisão 6), depois do tempo do dev na sala: o dev segue pelo que escreveu ao levantá-la (`fallback`) ou larga o pedido (`dropped`). A mão vencida nunca vira uma pergunta nova sozinha.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeHandExpiredV1".
 */
export interface OfficeHandExpiredV1 {
  hand_id: EntityId;
  number: number;
  avatar_id: EntityId;
  ticket_id: EntityId;
  ticket_number: number;
  /**
   * O que o dev faz: segue pelo que escreveu, ou larga o pedido.
   */
  outcome: "fallback" | "dropped";
}
/**
 * O gerente levou uma mão aberta ao telefone (o M29, ADR-0098, o passo 4): uma vez por mão, com a pergunta inteira, para a central da linha (`services/phone`) a mandar ao celular do usuário sem ler mais nada do mundo. Quem liga é o telefonista, o gerente que ninguém assumiu; com o humano no gerente, ninguém liga, e ele responde na tela. A central só manda a mão ligada por um avatar da lista `phone.callers` do mundo. De visibilidade `world`, como a mão.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeHandPhonedV1".
 */
export interface OfficeHandPhonedV1 {
  hand_id: EntityId;
  /**
   * O número da mão, na ordem em que foram levantadas no mundo.
   */
  number: number;
  avatar_id: EntityId;
  ticket_id: EntityId;
  /**
   * O número do pedido.
   */
  ticket_number: number;
  by: EntityId;
  /**
   * A pergunta da mão, como o dev a escreveu.
   */
  question: string;
  /**
   * As opções da mão, que viram os botões no celular; sem o campo, a resposta é em texto, citando a pergunta.
   *
   * @minItems 2
   * @maxItems 4
   */
  options?: [string, string] | [string, string, string] | [string, string, string, string];
  /**
   * O que o dev fará se ninguém responder; sem o campo, ele larga o pedido.
   */
  fallback?: string;
  about?: Token;
}
/**
 * O dev levantou a mão num pedido (ADR-0098, decisão 6): uma pergunta ao gerente, que o dev não pode decidir sozinho, com até quatro opções curtas (os botões) e o que ele fará se ninguém responder. Uma mão aberta por dev, com as cotas por hora e por dia. Enquanto a mão está aberta, o dev não trabalha no pedido. De visibilidade `world`, como o pedido: a resposta chega ao dev pela percepção.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeHandRaisedV1".
 */
export interface OfficeHandRaisedV1 {
  hand_id: EntityId;
  /**
   * O número da mão, na ordem em que foram levantadas no mundo.
   */
  number: number;
  avatar_id: EntityId;
  ticket_id: EntityId;
  /**
   * O número do pedido.
   */
  ticket_number: number;
  /**
   * A pergunta, nas palavras do dev, do tamanho da devolução (ADR-0092).
   */
  question: string;
  /**
   * As respostas que o dev propõe, que viram os botões; sem o campo, a resposta é em texto.
   *
   * @minItems 2
   * @maxItems 4
   */
  options?: [string, string] | [string, string, string] | [string, string, string, string];
  /**
   * O que o dev fará se ninguém responder antes de a mão vencer; sem o campo, ele larga o pedido.
   */
  fallback?: string;
  about?: Token;
}
/**
 * A luz da sala mudou no interruptor: alguém acendeu ou apagou (o gerente, o dev ou o vigia), ou o temporizador do prédio, que acende e apaga em horas marcadas.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeLightSwitchedV1".
 */
export interface OfficeLightSwitchedV1 {
  switch_id: EntityId;
  /**
   * A luz ficou acesa (`true`) ou apagada (`false`).
   */
  on: boolean;
  by?: EntityId;
}
/**
 * Uma trava do escritório disparou (o M29, ADR-0098, decisão 7): um fato por disparo, para o relatório (`make travas`), a linha do dia no `/estado` e o alarme do fusível de respostas do dev. Sai de quem tem a trava: o kernel (a cota de mãos de cada dev e as travas do `/abrir`, junto da recusa), a central do telefone (a cota da linha, os fusíveis, as tentativas, o robô `telefone` e a conversa de fora) e a mente do dev (o fusível de respostas). Nunca leva o texto de ninguém: nem a pergunta, nem a mensagem barrada, nem o `chat_id` de fora. A visibilidade é observer: nenhuma mente o lê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeLimitReachedV1".
 */
export interface OfficeLimitReachedV1 {
  limit: Token;
  who: EntityId;
  outcome: Token;
  /**
   * O limite da trava, quando ela tem um número: 3 mãos por hora, 20 mensagens por dia, 6 mensagens em 10 minutos.
   */
  threshold?: number;
  /**
   * O valor que a atingiu: quantas já eram na janela da trava.
   */
  value?: number;
  /**
   * Do que se tratava, por um id: o pedido (`pedido-003`), a mão (`mao-004`) ou a chave da mensagem na linha (`resposta:812`).
   */
  about?: string;
  /**
   * O motivo em poucas palavras, sem o texto de ninguém: o que o robô `telefone` disse da mensagem, ou a falha da linha.
   */
  detail?: string;
}
/**
 * O kernel chamou uma reunião (o M37, ADR-0108). Ninguém para uma sessão por causa dela: quem está livre vai à mesa, e ela começa com quem veio. Sem ninguém, acaba sozinha.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeMeetingCalledV1".
 */
export interface OfficeMeetingCalledV1 {
  meeting_id: EntityId;
  /**
   * O número da reunião, na ordem em que foram chamadas no mundo.
   */
  number: number;
  kind: Token;
  project_id: EntityId;
  /**
   * A pauta, montada pelo kernel a partir do quadro.
   */
  agenda: string;
  /**
   * Os convidados, na ordem da fala.
   *
   * @minItems 1
   * @maxItems 10
   */
  people:
    | [EntityId]
    | [EntityId, EntityId]
    | [EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
      ];
  ticket_id?: EntityId;
}
/**
 * A reunião acabou (o M37, ADR-0108): quem encerra é sempre o kernel, com o que ela tiver. As falas e a ordem do dia estão nos fatos dela.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeMeetingClosedV1".
 */
export interface OfficeMeetingClosedV1 {
  meeting_id: EntityId;
  kind: Token;
  project_id: EntityId;
  reason: Token;
  /**
   * Quem falou, na ordem.
   *
   * @maxItems 10
   */
  spoke:
    | []
    | [EntityId]
    | [EntityId, EntityId]
    | [EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
      ];
  /**
   * Só na abertura: quantas perguntas ficaram para o proprietário.
   */
  questions?: number;
  ticket_id?: EntityId;
}
/**
 * Alguém não usou a vez numa reunião (o M37, ADR-0108), e ela seguiu.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeMeetingPassedV1".
 */
export interface OfficeMeetingPassedV1 {
  meeting_id: EntityId;
  avatar_id: EntityId;
  /**
   * A rodada.
   */
  round: number;
  reason: Token;
}
/**
 * Uma fala numa reunião (o M37, ADR-0108), de quem estava com a vez. Não é o `avatar.spoke.v1` de propósito: fora da vez, nenhuma mente responde.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeMeetingSaidV1".
 */
export interface OfficeMeetingSaidV1 {
  meeting_id: EntityId;
  avatar_id: EntityId;
  /**
   * A rodada.
   */
  round: number;
  text: string;
  /**
   * Só na abertura: os itens das perguntas mínimas que o pedido já responde, para quem fala.
   *
   * @minItems 1
   * @maxItems 20
   */
  covered?:
    | [Token]
    | [Token, Token]
    | [Token, Token, Token]
    | [Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ];
  choice?: Token;
  /**
   * Só no fecho do repasse: a ordem do dia, quem pega o quê primeiro.
   *
   * @minItems 1
   * @maxItems 10
   */
  order?:
    | [MeetingOrderItem]
    | [MeetingOrderItem, MeetingOrderItem]
    | [MeetingOrderItem, MeetingOrderItem, MeetingOrderItem]
    | [MeetingOrderItem, MeetingOrderItem, MeetingOrderItem, MeetingOrderItem]
    | [MeetingOrderItem, MeetingOrderItem, MeetingOrderItem, MeetingOrderItem, MeetingOrderItem]
    | [
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
      ]
    | [
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
      ]
    | [
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
      ]
    | [
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
      ]
    | [
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
        MeetingOrderItem,
      ];
}
export interface MeetingOrderItem {
  /**
   * O pedido.
   */
  ticket_number: number;
  avatar_id: EntityId;
}
/**
 * A reunião começou, com quem está na mesa (o M37, ADR-0108).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeMeetingStartedV1".
 */
export interface OfficeMeetingStartedV1 {
  meeting_id: EntityId;
  kind: Token;
  project_id: EntityId;
  /**
   * Quem está, na ordem da fala.
   *
   * @minItems 1
   * @maxItems 10
   */
  people:
    | [EntityId]
    | [EntityId, EntityId]
    | [EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
      ];
  /**
   * Os convidados que não vieram: recebem a ata.
   *
   * @minItems 1
   * @maxItems 10
   */
  missing?:
    | [EntityId]
    | [EntityId, EntityId]
    | [EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
        EntityId,
      ];
  /**
   * O tick em que o kernel encerra a reunião, com o que ela tiver.
   */
  ends_by_tick: number;
}
/**
 * Um recado chegou pelo telefone (o M29, ADR-0098, decisão 8). É do gerente, que leva o telefone, e fica na conversa da tela como "Camps (telefone)" e na fila, até o gerente marcá-lo como lido. A visibilidade é observer, e não world: nenhuma mente acorda com um recado nem o lê (o plano do M29, §3).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficePhoneNotedV1".
 */
export interface OfficePhoneNotedV1 {
  by: EntityId;
  /**
   * O recado.
   */
  text: string;
}
/**
 * A central recebeu uma mensagem da conversa pareada (o M29, ADR-0098). Sem o texto: o tipo, o comando, a mão respondida e as horas do `/quieto`. O que vem de outra conversa não vira este fato: vira a trava `linha_estranho`. Serve ao relatório das travas (quando o usuário puxou o freio) e ao resumo do dia. A visibilidade é observer: nenhuma mente o lê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficePhoneReceivedV1".
 */
export interface OfficePhoneReceivedV1 {
  kind: Token;
  command?: Token;
  hand_id?: EntityId;
  /**
   * As horas do `/quieto`; 0 acaba o silêncio.
   */
  hours?: number;
}
/**
 * A central mandou uma mensagem ao celular do usuário (o M29, ADR-0098). Sem o texto: o tipo, a chave da mensagem no livro da linha e a conta do dia. Serve ao relatório das travas e ao resumo do dia. A visibilidade é observer: nenhuma mente o lê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficePhoneSentV1".
 */
export interface OfficePhoneSentV1 {
  kind: Token;
  /**
   * A chave da mensagem no livro da linha: a mão (`mao-004`), a resposta (`resposta:812`) ou o alarme (`teto:dia:12:20.0`). A mesma chave nunca sai duas vezes.
   */
  key: string;
  hand_id?: EntityId;
  /**
   * Em que tentativa ela saiu.
   */
  attempts?: number;
  /**
   * Quantas mensagens da cota já saíram no dia de São Paulo, contando esta; os alarmes não contam.
   */
  today: number;
}
/**
 * O proprietário testou o projeto e pediu ajustes (o M35, ADR-0106): o projeto volta a "planejando" para mais uma rodada, com um pedido de plano novo. O plano da rodada traz só os pedidos dela.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectAdjustedV1".
 */
export interface OfficeProjectAdjustedV1 {
  project_id: EntityId;
  /**
   * A rodada que começa: a primeira é a da abertura.
   */
  round: number;
  /**
   * O que o proprietário quer mudar.
   */
  request: string;
  /**
   * O número do pedido do plano desta rodada.
   */
  plan_ticket: number;
  by: EntityId;
}
/**
 * O proprietário arquivou o projeto (o M35, ADR-0106): ele sai do quadro vivo, e os pedidos dele que não foram aceitos são arquivados juntos.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectArchivedV1".
 */
export interface OfficeProjectArchivedV1 {
  project_id: EntityId;
  by: EntityId;
  comment?: string;
}
/**
 * O desenho de um dev chegou (o M38, ADR-0110): antes do plano, cada dev da reunião de abertura leu o repositório e escreveu o que faria na parte que conhece, os arquivos que tocaria, os riscos e o que deixaria de fora. O texto está no ramo do projeto; o pedido de desenho fica aceito, e o FOS o propõe na Revisão.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectDesignedV1".
 */
export interface OfficeProjectDesignedV1 {
  project_id: EntityId;
  ticket_id: EntityId;
  /**
   * O número do pedido.
   */
  number: number;
  by: EntityId;
  /**
   * O desenho.
   */
  text: string;
  /**
   * O commit do ramo do projeto com o desenho.
   */
  commit?: string;
}
/**
 * A homologação passou na ponta do ramo do projeto (o M35, ADR-0106). Com `complete`, todos os pedidos do plano estão aceitos, e o projeto espera a promoção.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectHomologatedV1".
 */
export interface OfficeProjectHomologatedV1 {
  project_id: EntityId;
  /**
   * O commit da ponta do ramo do projeto.
   */
  head: string;
  /**
   * Todos os pedidos do projeto estão aceitos ou arquivados.
   */
  complete: boolean;
}
/**
 * A homologação falhou na ponta do ramo do projeto (o M35, ADR-0106): o ramo não está homologado até a próxima ponta passar. Com `repair_ticket`, há um pedido de conserto no quadro, que nasceu agora ou, quando a mesma ponta foi julgada de novo, já estava lá (ADR-0112); sem ele, o conserto automático já chegou ao máximo, e o projeto espera o proprietário.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectHomologationFailedV1".
 */
export interface OfficeProjectHomologationFailedV1 {
  project_id: EntityId;
  /**
   * O commit da ponta do ramo do projeto.
   */
  head: string;
  /**
   * O passo que falhou e o que ele disse, para quem conserta.
   */
  report: string;
  /**
   * Quantas vezes seguidas a homologação deste projeto falhou.
   */
  failures: number;
  /**
   * O número do pedido que entrou por último no ramo, quando há um.
   */
  last_ticket?: number;
  /**
   * O número do pedido de conserto que nasceu, quando há um.
   */
  repair_ticket?: number;
}
/**
 * A entrega de um pedido entrou no ramo do projeto (o M35, ADR-0106), depois das quatro travas. A ponta nova do ramo espera a homologação.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectIntegratedV1".
 */
export interface OfficeProjectIntegratedV1 {
  project_id: EntityId;
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O commit da ponta do ramo do projeto.
   */
  head?: string;
}
/**
 * O proprietário abriu um projeto no quadro (o M35, ADR-0106): o requisito de uma página, o teto de gasto e se o projeto pode andar fora do expediente. O projeto nasce em "planejando", com o primeiro pedido, o do plano, para quem planeja.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectOpenedV1".
 */
export interface OfficeProjectOpenedV1 {
  project_id: EntityId;
  title: string;
  /**
   * O requisito: o que se quer, o que fica de fora e como se confere.
   */
  requirement: string;
  /**
   * O teto de gasto do projeto, em dólares (a guarda de orçamento, no escopo `project`).
   */
  budget_usd: number;
  /**
   * Se o gerente pode convocar um dev fora do expediente para o projeto.
   */
  off_hours: boolean;
  /**
   * O número do pedido do plano, que nasce com o projeto.
   */
  plan_ticket: number;
  by: EntityId;
  model?: Token;
  specification?: DataEspecificacaoV1;
}
/**
 * O plano chegou ao projeto (o M35, ADR-0106): o publicador leu o `plano.yaml` da entrega do pedido do plano e o mandou ao kernel, que o conferiu. Fica à espera da aprovação: do proprietário na tela (N2), ou dele pelo telefone (N3). Um plano novo substitui o que esperava.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectPlanProposedV1".
 */
export interface OfficeProjectPlanProposedV1 {
  project_id: EntityId;
  ticket_id: EntityId;
  /**
   * Quantos pedidos o plano tem.
   */
  tickets: number;
  summary?: string;
}
/**
 * O plano foi aprovado (o M35, ADR-0106): os pedidos nasceram no quadro na ordem dele, e o projeto passou a "em andamento".
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectPlannedV1".
 */
export interface OfficeProjectPlannedV1 {
  project_id: EntityId;
  by: EntityId;
  /**
   * Por onde veio a aprovação: a tela (N2) ou o telefone (N3).
   */
  via: "tela" | "telefone";
  /**
   * Os números dos pedidos que nasceram, na ordem do plano.
   *
   * @minItems 1
   * @maxItems 30
   */
  numbers: [number, ...number[]];
}
/**
 * O proprietário fechou o PR final do projeto sem mesclar (o M35, ADR-0106): o projeto volta a andar.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectPrClosedV1".
 */
export interface OfficeProjectPrClosedV1 {
  project_id: EntityId;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
}
/**
 * O PR final do projeto, do ramo dele para o `main`, está aberto (o M35, ADR-0106): falta o proprietário mesclar.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectPrOpenedV1".
 */
export interface OfficeProjectPrOpenedV1 {
  project_id: EntityId;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O endereço do PR.
   */
  url: string;
  /**
   * O commit da ponta do ramo do projeto.
   */
  head: string;
}
/**
 * O proprietário mesclou o PR final (o M35, ADR-0106): o projeto está no `main`.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectPromotedV1".
 */
export interface OfficeProjectPromotedV1 {
  project_id: EntityId;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
}
/**
 * O proprietário pediu um projeto (o M37, ADR-0108): o nome, um texto livre, o modelo e quem vai à reunião de abertura. O projeto existe no quadro, ainda sem teto, sem especificação e sem pedidos; o `office.project.opened.v1` sai depois, com os limites. Até lá, vale o teto da abertura.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectRequestedV1".
 */
export interface OfficeProjectRequestedV1 {
  project_id: EntityId;
  title: string;
  /**
   * O que se espera, nas palavras do proprietário.
   */
  request: string;
  model: Token;
  /**
   * Os devs escolhidos para a abertura.
   *
   * @minItems 1
   * @maxItems 8
   */
  people:
    | [EntityId]
    | [EntityId, EntityId]
    | [EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId];
  /**
   * O teto de gasto do projeto até os limites, em dólares (a guarda de orçamento, no escopo `project`).
   */
  opening_budget_usd: number;
  by: EntityId;
}
/**
 * A especificação do projeto ficou pronta (o M37, ADR-0108): quem planeja a escreveu depois das respostas. Espera os limites, que o proprietário escolhe com a sugestão ao lado.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeProjectSpecifiedV1".
 */
export interface OfficeProjectSpecifiedV1 {
  project_id: EntityId;
  by: EntityId;
  specification: DataEspecificacaoV1;
  forecast: ProjectForecast;
}
/**
 * A previsão do kernel, por uma tabela fixa do gênero: quantas tarefas, quanto custam, quanto tempo levam e o teto sugerido.
 */
export interface ProjectForecast {
  /**
   * As tarefas previstas.
   */
  tickets: number;
  usd: number;
  /**
   * O tempo de trabalho previsto.
   */
  minutes: number;
  suggested_usd: number;
}
/**
 * O proprietário resolveu uma pergunta da abertura (o M37, ADR-0108), pela tela ou pelo telefone.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeQuestionAnsweredV1".
 */
export interface OfficeQuestionAnsweredV1 {
  question_id: EntityId;
  /**
   * O número da pergunta.
   */
  number: number;
  project_id: EntityId;
  how: Token;
  /**
   * A opção que vale, contada de 1.
   */
  option?: number;
  /**
   * A resposta em texto; numa opção, o texto dela e o comentário.
   */
  answer?: string;
  by: EntityId;
  /**
   * Por onde a resposta veio.
   */
  channel: "screen" | "phone";
}
/**
 * Uma pergunta da reunião de abertura ao proprietário (o M37, ADR-0108): o item das perguntas mínimas, as opções e a recomendada. Não vence; o telefone a recebe com os botões.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeQuestionRaisedV1".
 */
export interface OfficeQuestionRaisedV1 {
  question_id: EntityId;
  /**
   * O número da pergunta, na ordem em que foram feitas no mundo.
   */
  number: number;
  project_id: EntityId;
  meeting_id: EntityId;
  item: Token;
  question: string;
  /**
   * Por que a resposta muda o projeto.
   */
  why?: string;
  /**
   * As respostas propostas, que viram os botões.
   *
   * @minItems 2
   * @maxItems 4
   */
  options: [string, string] | [string, string, string] | [string, string, string, string];
  /**
   * A opção que a pessoa recomenda, contada de 1.
   */
  recommended: number;
  avatar_id: EntityId;
}
/**
 * O dev refletiu sobre o pedido travado e escolheu uma saída (o M32, ADR-0103, decisões 4 e 5): uma chamada curta do modelo da mente dele, com uma ferramenta só e a lista fechada das saídas. O kernel confere o máximo de reflexões e de `outro_jeito` por pedido; dividir o pedido ou pedir outro dev viram uma mão ao gerente.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeReflectionChosenV1".
 */
export interface OfficeReflectionChosenV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  dev: EntityId;
  /**
   * O número da reflexão no pedido: a primeira é 1.
   */
  reflection: number;
  /**
   * O sinal do detector: `sem_mudanca` (a sessão não mudou o diff nem passou mais testes), `mesmo_erro` (o mesmo motivo e a mesma linha dos testes pela terceira vez seguida) ou `falha` (a sessão acabou em falha, sem o pronto, a mão ou a pausa).
   */
  signal: "sem_mudanca" | "mesmo_erro" | "falha";
  /**
   * A saída: `outro_jeito` (a próxima sessão abre pelo caminho novo, que vai na nota), `perguntar` (a mão ao gerente, logo depois), `estacionar` (o pedido vai para `travado`, e o dev pega o próximo) ou `devolver` (também para `travado`, dizendo por que não dá).
   */
  choice: "outro_jeito" | "perguntar" | "estacionar" | "devolver";
  /**
   * Por que o dev escolheu esta saída, nas palavras dele, ou o motivo mecânico.
   */
  reason: string;
  /**
   * No `outro_jeito`: o caminho novo, que a próxima sessão recebe como o próximo passo da nota.
   */
  path?: string;
  /**
   * Verdadeiro quando a mente não conseguiu refletir (o modelo falhou ou a saída foi recusada) e escolheu estacionar sem o modelo.
   */
  mechanical?: boolean;
  /**
   * O modelo da reflexão.
   */
  model?: string;
}
/**
 * O dev fechou a sessão de trabalho num pedido (o M32, ADR-0103), com o jeito de terminar, a nota de passagem e a medida dela. O pedido continua em "fazendo" (a entrega e a mão vêm logo depois, cada uma com o seu fato); `blocked` diz se a próxima sessão está impedida, e por qual freio. O `workshop.session_finished.v1` continua como a medida das mãos.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeSessionClosedV1".
 */
export interface OfficeSessionClosedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  dev: EntityId;
  /**
   * O número da sessão no pedido: a primeira é 1.
   */
  session: number;
  harness?: Token;
  model?: string;
  /**
   * O esforço das mãos na sessão (o M38, ADR-0110). Sem o campo, o padrão do harness.
   */
  effort?: string;
  /**
   * O perfil da sessão (o M38, ADR-0110): `executar`, o de cada pedido, ou `planejar`, o do desenho, do plano e do pedido que voltou sozinho além da conta.
   */
  profile?: "executar" | "planejar";
  /**
   * Como a sessão terminou: `pronto` (a entrega), `mao` (a pergunta ao gerente), `pausa` (a nota de passagem, pela ferramenta `pausar` ou por um teto da sessão), `interrupcao` (o provedor, a rede, a cota, o Mac que dormiu, a troca de versão: o que vem de fora) e `falha` (o resto).
   */
  ending: "pronto" | "mao" | "pausa" | "interrupcao" | "falha";
  /**
   * A nota de passagem: o que a próxima sessão do pedido lê ao abrir. Escrita pelo dev com a ferramenta `pausar`, ou pela mente quando a sessão acaba sem ela (`mechanical`).
   */
  note?: {
    /**
     * O que fiz.
     */
    did?: string;
    /**
     * O que falta.
     */
    left?: string;
    /**
     * O próximo passo.
     */
    next?: string;
    /**
     * O que tentei e não deu.
     */
    tried?: string;
    /**
     * A nota foi escrita pela mente, sem o modelo: o motivo do fim, os arquivos do diff, a última linha dos testes e o resumo das mãos.
     */
    mechanical?: boolean;
  };
  /**
   * O hash do diff do espaço no fim da sessão; o diff vazio também tem hash.
   */
  diff_sha256?: string;
  /**
   * Quantos testes passavam na última rodada da sessão, quando as mãos rodaram os testes.
   */
  tests_passed?: number;
  /**
   * Se a sessão mudou o diff ou passou mais testes que a anterior do pedido.
   */
  changed: boolean;
  blocked?: Token;
  /**
   * O que a sessão custou pela guarda.
   */
  cost_usd?: number;
  /**
   * As voltas do modelo na sessão.
   */
  turns?: number;
  /**
   * O tempo de relógio da sessão.
   */
  duration_ms?: number;
  /**
   * O motivo do fim como as mãos o deram (`pronto`, `parada`, `limite de voltas`, `provedor fora`).
   */
  reason?: string;
}
/**
 * O dev abriu uma sessão de trabalho num pedido (o M32, ADR-0103): o kernel conferiu os freios (as sessões por pedido e a sessão sem mudança) antes de a oficina abrir. Um pedido grande atravessa várias sessões, e cada uma é um fato do mundo, com o número dela.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeSessionOpenedV1".
 */
export interface OfficeSessionOpenedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  dev: EntityId;
  /**
   * O número da sessão no pedido: a primeira é 1.
   */
  session: number;
  harness: Token;
  model?: string;
  /**
   * O esforço das mãos na sessão (o M38, ADR-0110). Sem o campo, o padrão do harness.
   */
  effort?: string;
  /**
   * O perfil da sessão (o M38, ADR-0110): `executar`, o de cada pedido, ou `planejar`, o do desenho, do plano e do pedido que voltou sozinho além da conta.
   */
  profile?: "executar" | "planejar";
}
/**
 * O gerente pediu a pausa de um pedido em "fazendo" (o M32, ADR-0103; o freio que faltou em 12/dez): a sessão das mãos termina no próximo passo, com a nota mecânica, e o pedido vai para `travado` com a nota guardada. O gerente o solta quando quiser, e a próxima sessão começa pela nota.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeSessionPauseRequestedV1".
 */
export interface OfficeSessionPauseRequestedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  dev: EntityId;
  /**
   * De onde veio o pedido de pausa: o botão "Pausar a sessão" na ficha ou o `/pausar` do telefone.
   */
  via: "tela" | "telefone";
  /**
   * Verdadeiro quando não havia sessão aberta: o pedido foi para `travado` na hora. Com a sessão aberta, ele vai quando ela fechar, no próximo passo das mãos.
   */
  parked: boolean;
}
/**
 * A convocação de um dev acabou (a parte 5 do M25): ele sai pela porta, se estava lá, e o vigia volta.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeStaffDismissedV1".
 */
export interface OfficeStaffDismissedV1 {
  avatar_id: EntityId;
  by?: EntityId;
  /**
   * Por que acabou: o gerente dispensou, o gerente saiu do escritório, passou o teto de horas, acabou a janela do dia, ou o expediente começou (o dev fica, agora no expediente).
   */
  reason: "dispensado" | "saida" | "teto" | "janela" | "expediente";
}
/**
 * O gerente convocou um dev fora do expediente (a parte 5 do M25): ele chega pela porta depois do deslocamento e fica até ser dispensado, até o gerente sair ou até o teto.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeStaffSummonedV1".
 */
export interface OfficeStaffSummonedV1 {
  avatar_id: EntityId;
  by: EntityId;
  /**
   * Como veio a convocação: o gerente entrou fora do expediente (`entrada`) ou o chamou (`gerente`): pelo botão, pelo `/abrir` do telefone ou pela regra do projeto que trabalha fora do expediente (ADR-0106).
   */
  origin: "entrada" | "gerente";
  /**
   * O tick a partir do qual o dev entra, depois do deslocamento.
   */
  arrives_tick: number;
  /**
   * O teto: o tick em que a convocação acaba, se nada a encerrar antes.
   */
  until_tick: number;
}
/**
 * O gerente aceitou um pedido entregue (ADR-0078): o pedido está pronto.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketAcceptedV1".
 */
export interface OfficeTicketAcceptedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
}
/**
 * O aceite de um pedido de projeto com o PR aberto (o M35, ADR-0106), preso ao topo do ramo: a quarta trava. O pedido vira "aceito" quando o publicador o mescla no ramo do projeto; um commit novo desfaz o aceite.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketApprovedV1".
 */
export interface OfficeTicketApprovedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O commit do topo do ramo do dev.
   */
  head: string;
}
/**
 * O gerente arquivou um pedido "a fazer" ou "entregue" (ADR-0093, emenda de 28/nov): ele sai do quadro vivo sem voltar a nenhum dev. É a saída da entrega que perdeu num "Para todos", e do pedido que ninguém deve fazer. Com o PR aberto, o publicador o fecha com um comentário, e o fechamento não devolve o pedido.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketArchivedV1".
 */
export interface OfficeTicketArchivedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * O motivo, opcional, até 1.000 caracteres, como o comentário da devolução: vai ao comentário do PR.
   */
  comment?: string;
  /**
   * O PR aberto do pedido no repositório de fora, que o publicador fecha; sem o campo, o pedido não tinha PR aberto.
   */
  pull_request?: number;
}
/**
 * O gerente escreveu um pedido no quadro (ADR-0078): o que o dev deve olhar, escolher e fazer, com o teste de aceite, o "pronto quando".
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketCreatedV1".
 */
export interface OfficeTicketCreatedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  title: string;
  description: string;
  /**
   * O teste de aceite do gerente: quando o pedido está pronto.
   */
  acceptance: string;
  /**
   * O tamanho; no M23, a duração do trabalho simulado do dev-script.
   */
  size: "P" | "M" | "G";
  author: EntityId;
  harness?: Token;
  /**
   * O modelo da sessão do pedido, escolhido na prancheta com o harness, como um par que o kernel confere (ADR-0089; ADR-0093, decisão 18). Sem o campo, o padrão do dev.
   */
  model?: string;
  /**
   * O perfil das mãos no pedido, escolhido na prancheta ou dado pelo kernel na volta que passa da conta (o M38, ADR-0110): `executar` ou `planejar`. Sem o campo, o da função: `planejar` no plano e no desenho, `executar` no resto.
   */
  profile?: "executar" | "planejar";
  assignee?: EntityId;
  group?: EntityId;
  project?: EntityId;
  function?: Token;
  /**
   * Os números dos pedidos que precisam estar aceitos antes de alguém pegar este (o M35).
   *
   * @maxItems 30
   */
  depends?: number[];
  /**
   * Os caminhos da segunda classe da constituição que o plano aprovado deixou o pedido tocar (o M35).
   *
   * @maxItems 20
   */
  clearance?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * Só no pedido de um projeto (o M37): a fase do plano.
   */
  phase?: string;
  /**
   * Só no pedido de um projeto (o M37): as histórias da especificação que ele atende.
   *
   * @minItems 1
   * @maxItems 12
   */
  stories?:
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  product?: Token;
  parameters?: TicketParameters;
}
/**
 * Os parâmetros do produto, pelo nome (ADR-0109): só vem com `product`.
 */
export interface TicketParameters {
  [k: string]: string | number | boolean | undefined;
}
/**
 * O dev entregou um pedido (ADR-0078): o pedido passa a "entregue" e espera o gerente.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketDeliveredV1".
 */
export interface OfficeTicketDeliveredV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * Quanto tempo simulado de trabalho o pedido levou.
   */
  worked_seconds: number;
  patch?: OfficeTicketPatch;
}
/**
 * O que o dev entregou da oficina (ADR-0080): o patch contra o commit de onde o espaço de trabalho saiu, guardado no depósito de arquivos do mundo, e o resumo dele. Sem o campo, o trabalho foi só simulado (o dev-script de antes).
 */
export interface OfficeTicketPatch {
  /**
   * A chave do patch no depósito de arquivos do mundo.
   */
  ref: string;
  /**
   * O commit de onde o espaço de trabalho saiu.
   */
  base: string;
  /**
   * Os arquivos mudados.
   *
   * @maxItems 200
   */
  files: string[];
  added: number;
  removed: number;
}
/**
 * A entrega de um pedido de projeto voltou sozinha ao dev o máximo de vezes e teve outro problema (o M35, ADR-0106): o pedido fica entregue, à espera do gerente.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketEscalatedV1".
 */
export interface OfficeTicketEscalatedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  /**
   * Quantas vezes a entrega já voltou sozinha.
   */
  returns: number;
  why: Token;
  /**
   * O que falta, nas palavras do revisor ou do publicador.
   */
  comment: string;
}
/**
 * O pedido foi para o estado `travado` (o M32, ADR-0103, decisão 4): fora do trabalho do dev, com o motivo na ficha e a nota de passagem guardada, à espera do gerente, que o solta para "a fazer" (`office.ticket.released.v1`) ou o arquiva. O dev fica livre para pegar o próximo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketParkedV1".
 */
export interface OfficeTicketParkedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * Por que o pedido foi para `travado`: a saída da reflexão (`estacionar`, `devolver`), o máximo de reflexões (`reflexoes`) ou de sessões (`sessoes`) do pedido, as falhas seguidas (`falhas`) ou a pausa pedida pelo gerente (`pausa`).
   */
  why: "estacionar" | "devolver" | "reflexoes" | "sessoes" | "falhas" | "pausa";
  /**
   * O motivo na ficha, para o gerente.
   */
  reason: string;
}
/**
 * O PR do dev foi fechado sem mesclar (ADR-0083): o pedido volta a "a fazer", e o kernel publica também o `office.ticket.returned.v1`.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketPrClosedV1".
 */
export interface OfficeTicketPrClosedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
}
/**
 * O humano mesclou o PR do dev (ADR-0083): o aceite. O pedido vai para "aceito", e o kernel publica também o `office.ticket.accepted.v1`.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketPrMergedV1".
 */
export interface OfficeTicketPrMergedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
}
/**
 * A entrega do dev virou um PR no GitHub (ADR-0083): o publicador o abriu, e o pedido espera o merge.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketPrOpenedV1".
 */
export interface OfficeTicketPrOpenedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O endereço do PR.
   */
  url: string;
  /**
   * O ramo do dev, sempre sob `dev/`.
   */
  branch: string;
  /**
   * O commit do topo do ramo.
   */
  head: string;
}
/**
 * O revisor de outra família leu a entrega de um pedido de projeto (o M35, ADR-0106): o veredito, preso ao commit que ele leu. Sem achado grave, é uma das quatro travas da integração.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketPrReviewedV1".
 */
export interface OfficeTicketPrReviewedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O commit que o revisor leu.
   */
  head: string;
  /**
   * O veredito da primeira linha da revisão; sem o campo, o revisor não o disse.
   */
  verdict?: "mesclar" | "conferir" | "devolver";
  /**
   * Quantos achados graves a revisão tem.
   */
  grave: number;
  /**
   * Quantos achados a revisão tem, de qualquer gravidade.
   */
  findings: number;
  /**
   * O modelo que revisou.
   */
  model: string;
}
/**
 * Um PR do dev mudou (ADR-0083): um commit novo no ramo (o dev refez o pedido devolvido) ou o resultado do CI.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketPrUpdatedV1".
 */
export interface OfficeTicketPrUpdatedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  /**
   * O número do PR no GitHub.
   */
  pull_request: number;
  /**
   * O commit do topo do ramo.
   */
  head?: string;
  /**
   * O CI do topo do ramo: rodando, verde ou vermelho.
   */
  ci?: "pending" | "success" | "failure";
}
/**
 * O gerente soltou um pedido `travado` (o M32, ADR-0103): ele volta para "a fazer", sem dono, com as contas das sessões, das falhas e das reflexões zeradas e a nota de passagem guardada, que a primeira sessão de quem o pegar recebe.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketReleasedV1".
 */
export interface OfficeTicketReleasedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * O que o gerente diz ao soltar, opcional: a próxima sessão o recebe como o comentário do pedido.
   */
  comment?: string;
}
/**
 * O gerente devolveu um pedido entregue (ADR-0078): o pedido volta para "a fazer", com o comentário.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketReturnedV1".
 */
export interface OfficeTicketReturnedV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * O que falta, nas palavras do gerente.
   */
  comment: string;
}
/**
 * O gerente devolveu um pedido entregue (ADR-0078), ou o PR dele foi fechado sem mesclar (ADR-0083): o pedido volta para "a fazer", com o comentário. Igual ao v1, com o comentário até 1.000 caracteres, o mesmo da descrição do pedido (ADR-0092): a ficha aberta tem um campo do tamanho do pedido. O v1, até 280, fica para os dias antigos. Desde o M27, a devolução pode trocar quem programa a volta (ADR-0093, decisão 12).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketReturnedV2".
 */
export interface OfficeTicketReturnedV2 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * O que falta, nas palavras do gerente.
   */
  comment: string;
  harness?: Token;
  /**
   * O modelo da volta, com o harness, como um par que o kernel confere. Sem o campo, o padrão do harness escolhido, ou o mesmo de antes.
   */
  model?: string;
  /**
   * O perfil das mãos no pedido, escolhido na prancheta ou dado pelo kernel na volta que passa da conta (o M38, ADR-0110): `executar` ou `planejar`. Sem o campo, o da função: `planejar` no plano e no desenho, `executar` no resto.
   */
  profile?: "executar" | "planejar";
  assignee?: EntityId;
  via?: Token;
}
/**
 * O gerente dividiu um pedido de projeto que já tinha voltado sozinho o máximo de vezes (o M35, ADR-0106): nasceram dois ou três, em fila, com a mesma função e a mesma alçada, e o primeiro foi arquivado. Quem dependia dele passa a esperar o último.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketSplitV1".
 */
export interface OfficeTicketSplitV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
  /**
   * Os números dos pedidos que nasceram, na ordem da fila.
   *
   * @minItems 2
   * @maxItems 3
   */
  into: [number, number] | [number, number, number];
}
/**
 * O detector de trava do kernel disparou num pedido, no fechamento de uma sessão (o M32, ADR-0103, decisão 2). É uma função do cartucho, sem modelo: o pedido ganha a trava, a próxima sessão não abre, e o dev reflete e escolhe uma saída (`office.reflection.chosen.v1`). Sem reflexão sobrando, o kernel estaciona o pedido.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketStuckV1".
 */
export interface OfficeTicketStuckV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  dev: EntityId;
  /**
   * A sessão que acabou de fechar e disparou o detector.
   */
  session: number;
  /**
   * O sinal do detector: `sem_mudanca` (a sessão não mudou o diff nem passou mais testes), `mesmo_erro` (o mesmo motivo e a mesma linha dos testes pela terceira vez seguida) ou `falha` (a sessão acabou em falha, sem o pronto, a mão ou a pausa).
   */
  signal: "sem_mudanca" | "mesmo_erro" | "falha";
  /**
   * As reflexões que o pedido já teve antes desta trava.
   */
  reflections: number;
  /**
   * Verdadeiro quando o pedido já não tem reflexão (o máximo do `office.yaml`) e o kernel o estacionou direto, sem chamar a mente: o `office.ticket.parked.v1` vem junto.
   */
  parked?: boolean;
}
/**
 * O dev pegou um pedido do quadro (ADR-0078): o pedido passa a "fazendo".
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeTicketTakenV1".
 */
export interface OfficeTicketTakenV1 {
  ticket_id: EntityId;
  /**
   * O número do pedido, na ordem em que foi escrito.
   */
  number: number;
  by: EntityId;
}
/**
 * A visita aberta pelo telefone acabou (o M29, ADR-0098, decisão 12): pelo `/fechar` ou porque a última convocação dela acabou. O gerente sai quando a sala fica sem dev; o humano que o assumiu e saiu não a encerra, porque quem a abriu foi o telefone.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeVisitClosedV1".
 */
export interface OfficeVisitClosedV1 {
  by: EntityId;
  /**
   * Por que acabou: o `/fechar` do telefone, os devs dispensados na tela, o teto de horas da convocação, o fim da janela do dia, ou o expediente que começou (os devs ficam, agora no expediente).
   */
  reason: "fechado" | "dispensado" | "teto" | "janela" | "expediente";
}
/**
 * O escritório abriu pelo telefone fora do expediente (o M29, ADR-0098, decisão 12): o gerente entrou na sala, e os devs vêm pela convocação, cada um com o office.staff.summoned dele (de origem `gerente`, porque o v1 só conhece `entrada` e `gerente`: é o gerente que liga). A visita fica aberta até o `/fechar` ou até a última convocação dela acabar.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OfficeVisitOpenedV1".
 */
export interface OfficeVisitOpenedV1 {
  by: EntityId;
  /**
   * Os devs chamados agora.
   *
   * @minItems 1
   * @maxItems 8
   */
  devs:
    | [EntityId]
    | [EntityId, EntityId]
    | [EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId]
    | [EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId, EntityId];
  /**
   * Qual abertura do dia é esta, contada de 1.
   */
  opening: number;
}
/**
 * O gasto com modelos estourou um teto e a guarda pediu a pausa do mundo (ADR-0058). Só o operador retoma.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsBudgetExceededV1".
 */
export interface OpsBudgetExceededV1 {
  /**
   * O teto do dia simulado ou o do mundo inteiro.
   */
  scope: "day" | "total";
  day?: Day;
  spent_usd: number;
  limit_usd: number;
  /**
   * Verdadeiro quando a guarda publicou cmd.clock.pause com reason budget.
   */
  paused: boolean;
}
/**
 * O gasto com modelos estourou um teto (ADR-0058, ADR-0080). No dia e no total, o que acontece é do mundo (`budget.on_exceeded`): a guarda pausa o mundo (`paused`) ou, no escritório, a mente desliga e a rotina assume, com o mundo seguindo. No pedido, o mundo nunca pausa: a mente larga aquele pedido. Substitui o v1.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsBudgetExceededV2".
 */
export interface OpsBudgetExceededV2 {
  /**
   * O teto do dia simulado, o de um pedido do escritório (ADR-0080) ou o do mundo inteiro.
   */
  scope: "day" | "ticket" | "total";
  day?: Day;
  ticket_id?: EntityId;
  spent_usd: number;
  limit_usd: number;
  /**
   * Verdadeiro quando a guarda publicou cmd.clock.pause com reason budget. Falso no escritório (a mente desliga) e no teto de um pedido.
   */
  paused: boolean;
}
/**
 * O gasto com modelos estourou um teto (ADR-0058, ADR-0080). No dia e no total, o que acontece é do mundo (`budget.on_exceeded`): a guarda pausa o mundo (`paused`) ou, no escritório, as sessões param, com o mundo seguindo. No pedido e no projeto (ADR-0106), o mundo nunca pausa: as sessões deles param, e o dev estaciona o pedido. Substitui o v2, que não tinha o teto do projeto.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsBudgetExceededV3".
 */
export interface OpsBudgetExceededV3 {
  /**
   * O teto do dia simulado, o de um pedido do escritório (ADR-0080), o de um projeto (ADR-0106) ou o do mundo inteiro.
   */
  scope: "day" | "ticket" | "project" | "total";
  day?: Day;
  ticket_id?: EntityId;
  project_id?: EntityId;
  spent_usd: number;
  limit_usd: number;
  /**
   * Verdadeiro quando a guarda publicou cmd.clock.pause com reason budget. Falso no escritório (a mente desliga ou as sessões param) e no teto de um pedido ou de um projeto.
   */
  paused: boolean;
}
/**
 * A guarda de orçamento passou a valer com estes tetos, pedidos pelo operador com cmd.ops.budget.set (ADR-0080). São os tetos inteiros, depois da mudança. Um teto que sobe acima do gasto deixa de estar estourado, e os avisos dele voltam a valer.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsBudgetLimitsChangedV1".
 */
export interface OpsBudgetLimitsChangedV1 {
  /**
   * O teto de cada dia simulado.
   */
  usd_per_sim_day: number;
  /**
   * O teto de cada pedido do escritório (ADR-0080).
   */
  usd_per_ticket?: number;
  /**
   * O teto do mundo inteiro.
   */
  usd_total: number;
  /**
   * O teto de cada projeto aberto (ADR-0106). Ausente sem projeto.
   */
  projects?: {
    [k: string]: number | undefined;
  };
  reason: string;
}
/**
 * O gasto com modelos passou de 50, 80 ou 100% de um teto (ADR-0058). Publicado pela guarda de orçamento.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsBudgetThresholdReachedV1".
 */
export interface OpsBudgetThresholdReachedV1 {
  /**
   * O teto do dia simulado ou o do mundo inteiro.
   */
  scope: "day" | "total";
  day?: Day;
  spent_usd: number;
  limit_usd: number;
  threshold_pct: 50 | 80 | 100;
}
/**
 * O gasto com modelos passou de 50, 80 ou 100% de um teto (ADR-0058, ADR-0080): do dia, de um pedido ou do total. Publicado pela guarda de orçamento. Substitui o v1, que não tinha o teto por pedido.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsBudgetThresholdReachedV2".
 */
export interface OpsBudgetThresholdReachedV2 {
  /**
   * O teto do dia simulado, o de um pedido do escritório (ADR-0080) ou o do mundo inteiro.
   */
  scope: "day" | "ticket" | "total";
  day?: Day;
  ticket_id?: EntityId;
  spent_usd: number;
  limit_usd: number;
  threshold_pct: 50 | 80 | 100;
}
/**
 * O gasto com modelos passou de 50, 80 ou 100% de um teto (ADR-0058, ADR-0080): do dia, de um pedido, de um projeto (ADR-0106) ou do total. Publicado pela guarda de orçamento. Substitui o v2, que não tinha o teto do projeto.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsBudgetThresholdReachedV3".
 */
export interface OpsBudgetThresholdReachedV3 {
  /**
   * O teto do dia simulado, o de um pedido do escritório (ADR-0080), o de um projeto (ADR-0106) ou o do mundo inteiro.
   */
  scope: "day" | "ticket" | "project" | "total";
  day?: Day;
  ticket_id?: EntityId;
  project_id?: EntityId;
  spent_usd: number;
  limit_usd: number;
  threshold_pct: 50 | 80 | 100;
}
/**
 * O freio das mentes mudou (o M29, ADR-0098): a guarda de orçamento parou as mentes do mundo (`on` falso) ou as religou, pedida pelo cmd.ops.minds.switch. Parada, a mente desliga como no teto do dia, e a rotina conduz o dev. O freio fica no livro-caixa da guarda e vale depois de uma queda.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "OpsMindsSwitchedV1".
 */
export interface OpsMindsSwitchedV1 {
  /**
   * Verdadeiro: as mentes voltaram; falso: pararam.
   */
  on: boolean;
  reason: string;
}
/**
 * Instantâneo do que o avatar percebe, a cada pedido de decisão (ADR-0028).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "PerceptionDeliveredV1".
 */
export interface PerceptionDeliveredV1 {
  avatar_id: EntityId;
  kind: "snapshot";
  as_of_tick: Tick;
  /**
   * O que aconteceu desde a entrega anterior, como no delta, quando o mundo pede (`perception.snapshot_events`, o escritório; ADR-0080): a foto que chega no lugar de um delta não apaga o que a memória precisa guardar. Sem o campo, o que aconteceu no meio-tempo fica de fora, como sempre na fazenda.
   *
   * @maxItems 1000
   */
  events?: SeenEvent[];
  decision?: PerceptionDecision;
  view: PerceptionView;
}
/**
 * O pedido de decisão que esta foto responde: o motivo e quem deve responder. Basta este evento para o controlador agir (ADR-0048).
 */
export interface PerceptionDecision {
  reason:
    | "session_started"
    | "possessed"
    | "action_completed"
    | "action_rejected"
    | "action_interrupted"
    | "phase_changed"
    | "need_threshold"
    | "woke_up";
  controller: ControllerRef;
}
/**
 * Visão genérica: o que é da fazenda chega como atributo de entidade (ADR-0025).
 */
export interface PerceptionView {
  clock: ViewClock;
  weather: ViewWeather;
  self: ViewSelf;
  containers: ViewContainer[];
  entities: ViewEntity[];
  map?: TerrainWindow;
  /**
   * As falas que o avatar ouviu desde a última entrega (ADR-0078): de quem estava perto, com o texto inteiro. Só vem quando houve alguma.
   *
   * @maxItems 50
   */
  heard?: HeardSpeech[];
}
export interface ViewClock {
  tick: Tick;
  sim_time: string;
  day: Day;
  phase: Token;
  /**
   * A data do calendário do ano acelerado (ADR-0067), à parte do simtime; ausente sem ano declarado.
   */
  date?: string;
  season?: Token;
}
export interface ViewWeather {
  condition: Token;
  day: Day;
  tomorrow?: Token;
}
export interface ViewSelf {
  entity_id: EntityId;
  position: Position;
  needs: Needs;
  asleep: boolean;
  action?: ViewAction;
}
export interface ViewAction {
  action_id: ActionId;
  action: Token;
  params: Params;
  end_tick: Tick;
  applied_tick?: Tick;
  interrupt?: Interrupt;
}
export interface ViewContainer {
  container_id: EntityId;
  items: ItemStack[];
}
export interface ViewEntity {
  entity_id: EntityId;
  kind: Token;
  position?: Position;
  container_id?: EntityId;
  attributes: Attributes;
}
export interface HeardSpeech {
  tick: Tick;
  avatar_id: EntityId;
  text: string;
  listener_id?: EntityId;
}
/**
 * O delta da percepção (ADR-0028, ADR-0056): o que mudou desde a última entrega ao avatar e o que aconteceu no meio-tempo. Responde a um pedido de decisão como a foto, para os controladores que pedem deltas; a foto continua em perception.delivered.v1.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "PerceptionUpdatedV1".
 */
export interface PerceptionUpdatedV1 {
  avatar_id: EntityId;
  since_tick: Tick;
  as_of_tick: Tick;
  decision: DecisionRequest;
  clock: SeenClock;
  weather?: SeenWeather;
  self: SeenSelf;
  /**
   * Os contêineres cujo conteúdo mudou, inteiros.
   */
  containers?: SeenContainer[];
  /**
   * As entidades que apareceram ou mudaram (posição, contêiner ou atributos), com o registro inteiro.
   */
  entities?: SeenEntity[];
  /**
   * As entidades que deixaram de existir à vista do avatar desde a entrega anterior (removidas do mundo). As que só saíram do raio vêm em `out_of_view` (ADR-0067).
   */
  gone?: EntityId[];
  /**
   * As entidades que saíram do raio de percepção desde a entrega anterior e continuam no mundo: quem lembra delas sabe que estão lá (ADR-0067).
   */
  out_of_view?: EntityId[];
  /**
   * O que aconteceu desde a entrega anterior, na ordem em que foi publicado: alimenta a memória e a narrativa (M11).
   *
   * @maxItems 1000
   */
  events: SeenEvent[];
}
/**
 * Efeito numérico de uma regra sobre uma entidade.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RulesEffectAppliedV1".
 */
export interface RulesEffectAppliedV1 {
  rule: Token;
  version: Semver;
  entity_id: EntityId;
  property: Token;
  base: number;
  applied: number;
}
/**
 * Conjunto de regras carregado, com versões e estado inicial.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RulesLoadedV1".
 */
export interface RulesLoadedV1 {
  rules: LoadedRule[];
  source_ref: string;
}
export interface LoadedRule {
  rule: Token;
  version: Semver;
  hidden: boolean;
  enabled: boolean;
  params: Attributes;
}
/**
 * Regra ligada, desligada ou parametrizada a quente (ADR-0015).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RulesToggledV1".
 */
export interface RulesToggledV1 {
  rule: Token;
  from_version: Semver;
  to_version: Semver;
  enabled: boolean;
  params?: Attributes;
  by: Actor;
  reason: string;
  experiment_id?: string;
  effective_at_tick: Tick;
}
/**
 * O computador do dev mudou de estado (ADR-0096, decisão 13): desligado, ligado sem ninguém, ou trabalhando, com o que roda nele (as mãos de uma sessão ou um robô da bancada). A tela mostra o computador da mesa com o estado. Quem publica é o controlador do dev, e o kernel nunca o vê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorkshopComputerChangedV1".
 */
export interface WorkshopComputerChangedV1 {
  avatar_id: EntityId;
  /**
   * O nome estável do computador (o do contêiner).
   */
  computer: string;
  /**
   * Desligado; ligado sem ninguém; ou trabalhando, com uma sessão ou um robô rodando.
   */
  state: "desligado" | "ligado" | "trabalhando";
  /**
   * O que roda no computador quando ele trabalha: as mãos da sessão (um harness, como `claude_code`) ou o robô (robo-<nome>).
   */
  running?: string;
  ticket_id?: EntityId;
}
/**
 * O dev chamou um robô da bancada na oficina (o plano do M24, §4; ADR-0080): o robô, uma linha do que ele disse, se deu certo e a duração. Um robô é uma ferramenta, nunca um LLM: um módulo Python do repositório, que roda no espaço de trabalho do dev, sem rede. Como o passo da oficina, quem publica é o controlador, e o kernel nunca o vê; a tela anima o robô na bancada pelo resultado.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorkshopRobotCalledV1".
 */
export interface WorkshopRobotCalledV1 {
  avatar_id: EntityId;
  ticket_id: EntityId;
  robot_id: EntityId;
  /**
   * Os argumentos que o dev deu ao robô.
   *
   * @maxItems 20
   */
  args?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
  /**
   * Uma linha do que aconteceu, como "chamando o robô tools.robos.testador: saída 0".
   */
  summary: string;
  /**
   * Falso quando o robô saiu com erro, foi recusado ou passou do tempo.
   */
  ok: boolean;
  duration_ms: number;
}
/**
 * O dev começou a chamar um robô da bancada na oficina (ADR-0080): o robô e os argumentos, antes de ele rodar. O `workshop.robot_called.v1` vem quando ele termina, com o resultado. A tela anima o robô trabalhando entre os dois. Quem publica é o controlador, e o kernel nunca o vê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorkshopRobotStartedV1".
 */
export interface WorkshopRobotStartedV1 {
  avatar_id: EntityId;
  ticket_id: EntityId;
  robot_id: EntityId;
  /**
   * Os argumentos que o dev deu ao robô.
   *
   * @maxItems 20
   */
  args?:
    | []
    | [string]
    | [string, string]
    | [string, string, string]
    | [string, string, string, string]
    | [string, string, string, string, string]
    | [string, string, string, string, string, string]
    | [string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string]
    | [string, string, string, string, string, string, string, string, string, string, string]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ]
    | [
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
        string,
      ];
}
/**
 * Uma sessão do dev na oficina acabou (ADR-0089): o pedido, as mãos e o modelo, as voltas, os passos, o motivo do fim, o custo e o tempo. É a fonte da comparação das mãos. Quem publica é o controlador, nas duas mãos, e o kernel nunca o vê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorkshopSessionFinishedV1".
 */
export interface WorkshopSessionFinishedV1 {
  avatar_id: EntityId;
  ticket_id: EntityId;
  harness: Token;
  model: string;
  /**
   * A sessão chegou ao fim normal: o `pronto` do nosso harness ou a resposta final do Claude Code. A entrega ainda passa pela revisão da oficina.
   */
  done: boolean;
  /**
   * O motivo do fim, como as mãos o dão: `pronto`, `parada`, `limite de voltas`, `limite de tempo`.
   */
  reason: string;
  /**
   * As voltas: as respostas do modelo, como cada harness as conta.
   */
  turns: number;
  /**
   * As ferramentas usadas.
   */
  steps: number;
  /**
   * O que as chamadas ao modelo da sessão custaram pela tabela de preços, como a guarda soma; sem ele, não foi medido.
   */
  cost_usd?: number;
  /**
   * O tempo de relógio da sessão, do briefing ao fim.
   */
  duration_ms: number;
}
/**
 * Um passo do dev na oficina (ADR-0080): a ferramenta, o caminho e uma linha do que aconteceu. É o computador do dev, e não o mundo: quem publica é o controlador, e o kernel nunca o vê. A tela mostra o último passo no monitor da mesa; o arquivo guarda todos.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorkshopStepV1".
 */
export interface WorkshopStepV1 {
  avatar_id: EntityId;
  ticket_id: EntityId;
  tool:
    | "ver_arquivos"
    | "ler"
    | "buscar"
    | "escrever"
    | "editar"
    | "rodar_testes"
    | "ver_mudancas"
    | "pronto";
  /**
   * O caminho no espaço de trabalho, quando a ferramenta usa um.
   */
  path?: string;
  /**
   * Uma linha do que aconteceu, como "rodando os testes: 12 passaram".
   */
  summary: string;
  /**
   * Falso quando a ferramenta recusou ou falhou.
   */
  ok: boolean;
  duration_ms: number;
}
/**
 * Um passo do dev na oficina, pelas mãos que trabalham no pedido (ADR-0089): a ferramenta com o nome que o harness usa (`ler` no nosso, `Read` ou `Bash` no Claude Code), o caminho, uma linha do que aconteceu, as mãos e o modelo. Substitui o v1, que só conhecia as oito ferramentas do nosso harness e fica para os dias antigos. Quem publica é o controlador, e o kernel nunca o vê.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorkshopStepV2".
 */
export interface WorkshopStepV2 {
  avatar_id: EntityId;
  ticket_id: EntityId;
  harness: Token;
  /**
   * O modelo da sessão; sem ele, a sessão não tem modelo (a reserva).
   */
  model?: string;
  /**
   * A ferramenta, pelo nome que o harness usa, sem o prefixo das ferramentas do mundo (`chamar_robo`, e não `mcp__oficina__chamar_robo`).
   */
  tool: string;
  /**
   * O caminho no espaço de trabalho, quando a ferramenta usa um.
   */
  path?: string;
  /**
   * Uma linha do que aconteceu, como "rodando os testes: 12 passaram" ou "Bash: roda os testes".
   */
  summary: string;
  /**
   * Falso quando a ferramenta recusou ou falhou.
   */
  ok: boolean;
  duration_ms: number;
  /**
   * O texto que o modelo escreveu antes do passo, até 200 caracteres (ADR-0093, decisão 12): a tela do dev o mostra como um comentário do shell, apagado. Sem o campo, o modelo não escreveu nada.
   */
  note?: string;
}
/**
 * O relógio ancorado no real alcançou o tick de agora (ADR-0078): o mundo andou de `from_tick` a `to_tick` de uma vez, ao subir de novo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockCaughtUpV1".
 */
export interface WorldClockCaughtUpV1 {
  from_tick: Tick;
  to_tick: Tick;
  reason: Token;
}
/**
 * Salto de tempo até o próximo evento agendado (simulação de eventos discretos).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockJumpedV1".
 */
export interface WorldClockJumpedV1 {
  from_tick: Tick;
  to_tick: Tick;
}
/**
 * Mudança de modo do relógio (ADR-0026).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockModeChangedV1".
 */
export interface WorldClockModeChangedV1 {
  previous_mode: ClockMode;
  mode: ClockMode;
  reason: string;
  by: Actor;
}
/**
 * Relógio pausado; a pausa é um estado, não um modo (ADR-0026).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockPausedV1".
 */
export interface WorldClockPausedV1 {
  reason: "debug" | "maintenance" | "budget";
  by: Actor;
}
/**
 * Mudança de fase do dia; os nomes das fases vêm do cartucho.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockPhaseChangedV1".
 */
export interface WorldClockPhaseChangedV1 {
  phase: Token;
  day: Day;
  /**
   * A data do calendário do ano acelerado (ADR-0067), à parte do simtime; ausente sem ano declarado.
   */
  date?: string;
  season?: Token;
}
/**
 * Relógio retomado no modo em que estava (ADR-0026).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockResumedV1".
 */
export interface WorldClockResumedV1 {
  by: Actor;
}
/**
 * Mudança de escala do relógio.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockScaleChangedV1".
 */
export interface WorldClockScaleChangedV1 {
  previous_scale: number;
  scale: number;
  reason: "operator" | "experiment" | "budget" | "human";
  by: Actor;
}
/**
 * A estação mudou na virada do dia, num mundo com ano declarado pelo cartucho (ADR-0067). A data é a do calendário do ano acelerado, à parte do simtime.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockSeasonChangedV1".
 */
export interface WorldClockSeasonChangedV1 {
  day: Day;
  /**
   * A data do calendário no dia da troca.
   */
  date: string;
  season: Token;
  previous_season?: Token;
}
/**
 * Avanço passo a passo com o relógio pausado.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldClockSteppedV1".
 */
export interface WorldClockSteppedV1 {
  ticks: number;
  from_tick: Tick;
  to_tick: Tick;
}
/**
 * Comando que não é ação (posse, relógio, regras) foi recusado.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldCommandRejectedV1".
 */
export interface WorldCommandRejectedV1 {
  command_id: Uuid7;
  command_type: string;
  reason: Token;
  detail?: string;
}
/**
 * Entidade removida do mundo em tempo de execução (o canteiro vazio que volta a ser grama; ADR-0067). Avatares, contêineres com itens e alvos de ações em andamento não se removem.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldEntityDespawnedV1".
 */
export interface WorldEntityDespawnedV1 {
  entity_id: EntityId;
  kind: Token;
  position?: Position;
  reason: Token;
  action_id?: ActionId;
}
/**
 * Movimento interrompido; traz a posição real no momento (D1).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldEntityMoveInterruptedV1".
 */
export interface WorldEntityMoveInterruptedV1 {
  entity_id: EntityId;
  action_id: ActionId;
  position: Position;
  reason: "cancelled" | "blocked" | "fainted";
}
/**
 * Movimento como trajeto: só esquinas e destino; a UI interpola (D1). Num mundo com passo de tela, a troca de escala manda de novo o andar em curso, com a mesma ação e o resto do caminho no passo novo (o adendo de 5/dez da ADR-0079): vale o último.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldEntityMovedV1".
 */
export interface WorldEntityMovedV1 {
  entity_id: EntityId;
  action_id: ActionId;
  origin: Position;
  /**
   * Pontos de inflexão do trajeto e o destino.
   *
   * @minItems 1
   */
  waypoints: [Position, ...Position[]];
  depart_tick: Tick;
  arrival_tick: Tick;
  tiles_per_tick: number;
}
/**
 * Entidade criada: no mapa (position) ou dentro de um contêiner (container_id).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldEntitySpawnedV1".
 */
export interface WorldEntitySpawnedV1 {
  entity_id: EntityId;
  kind: Token;
  position?: Position;
  container_id?: EntityId;
  /**
   * Se a entidade bloqueia a passagem no mapa.
   */
  blocking: boolean;
  display_name?: string;
  attributes?: Attributes;
  action_id?: ActionId;
}
/**
 * Mudança de atributos visíveis de uma entidade (ADR-0025).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldEntityStateChangedV1".
 */
export interface WorldEntityStateChangedV1 {
  entity_id: EntityId;
  changes: Attributes;
  cause?: Token;
  action_id?: ActionId;
}
/**
 * Entidade guardada noutro contêiner (uma ferramenta que vai do avatar para o baú, ou volta), sem posição no mapa (ADR-0062).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldEntityStoredV1".
 */
export interface WorldEntityStoredV1 {
  entity_id: EntityId;
  from_container?: EntityId;
  to_container: EntityId;
  action_id?: ActionId;
}
/**
 * Item saiu do mundo.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldItemConsumedV1".
 */
export interface WorldItemConsumedV1 {
  item: ItemId;
  qty: number;
  container_id: EntityId;
  reason: Token;
  action_id?: ActionId;
  expires_day?: Day;
}
/**
 * Item surgiu num contêiner.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldItemCreatedV1".
 */
export interface WorldItemCreatedV1 {
  item: ItemId;
  qty: number;
  container_id: EntityId;
  reason: Token;
  action_id?: ActionId;
  expires_day?: Day;
}
/**
 * Item passou de um contêiner para outro.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldItemTransferredV1".
 */
export interface WorldItemTransferredV1 {
  item: ItemId;
  qty: number;
  from_container: EntityId;
  to_container: EntityId;
  reason: Token;
  action_id?: ActionId;
  expires_day?: Day;
}
/**
 * Valor de uma necessidade; no máximo um por hora simulada por necessidade.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldNeedChangedV1".
 */
export interface WorldNeedChangedV1 {
  avatar_id: EntityId;
  need: Token;
  previous_value: number;
  value: number;
}
/**
 * Uma necessidade cruzou um limiar definido pelo cartucho.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldNeedThresholdCrossedV1".
 */
export interface WorldNeedThresholdCrossedV1 {
  avatar_id: EntityId;
  need: Token;
  threshold: number;
  direction: "up" | "down";
  value: number;
}
/**
 * Mundo carregado ou retomado a partir de snapshot.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldSessionStartedV1".
 */
export interface WorldSessionStartedV1 {
  cartridge_version: Semver;
  /**
   * Seed registrada; os fluxos de RNG nomeados derivam dela.
   */
  seed: number;
  /**
   * Duração de um tick em segundos simulados.
   */
  tick_seconds: number;
  /**
   * O passo de tela (ADR-0079): quantos tiles um avatar anda por segundo na tela, em qualquer escala. A tela anda nesse ritmo com o teclado; sem ele, o andar é do relógio do mundo.
   */
  screen_tiles_per_second?: number;
  mode: ClockMode;
  paused: boolean;
  /**
   * Segundos simulados por segundo real.
   */
  scale: number;
  /**
   * Verdadeiro quando o mundo foi retomado a partir de snapshot.
   */
  resumed: boolean;
  map: SessionMap;
  /**
   * Catálogo de ações que o cartucho oferece a quem joga (ADR-0051). O menu só sugere; quem decide é o kernel.
   */
  affordances?: Affordance[];
  /**
   * Catálogo de métricas do dia que o cartucho declara (ADR-0054).
   *
   * @maxItems 64
   */
  metrics?: Metric[];
  /**
   * Os rótulos da linha do tempo que o cartucho declara (ADR-0068).
   *
   * @maxItems 256
   */
  labels?: EventLabel[];
  perception?: PerceptionConfig;
  /**
   * O peso de cada item, para a tela desenhar o que ocupa num contêiner (M21).
   */
  items?: {
    [k: string]:
      | {
          weight: number;
        }
      | undefined;
  };
}
export interface SessionMap {
  id: string;
  width: number;
  height: number;
  rows?: TerrainRows;
  legend?: TerrainLegend;
}
/**
 * Mundo carregado ou retomado a partir de snapshot. O v2 leva o passo em milissegundos (`tick_ms`), para um tick menor que um segundo (o escritório, ADR-0081); o kernel publica o v1 quando o tick cabe em segundos inteiros.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldSessionStartedV2".
 */
export interface WorldSessionStartedV2 {
  cartridge_version: Semver;
  /**
   * Seed registrada; os fluxos de RNG nomeados derivam dela.
   */
  seed: number;
  /**
   * O passo, em milissegundos simulados; divide um minuto.
   */
  tick_ms: number;
  /**
   * O passo de tela (ADR-0079): quantos tiles um avatar anda por segundo na tela, em qualquer escala. A tela anda nesse ritmo com o teclado; sem ele, o andar é do relógio do mundo.
   */
  screen_tiles_per_second?: number;
  mode: ClockMode;
  paused: boolean;
  /**
   * Segundos simulados por segundo real.
   */
  scale: number;
  /**
   * Verdadeiro quando o mundo foi retomado a partir de snapshot.
   */
  resumed: boolean;
  map: SessionMapV2;
  /**
   * Catálogo de ações que o cartucho oferece a quem joga (ADR-0051). O menu só sugere; quem decide é o kernel.
   */
  affordances?: Affordance[];
  /**
   * Catálogo de métricas do dia que o cartucho declara (ADR-0054).
   *
   * @maxItems 64
   */
  metrics?: Metric[];
  /**
   * Os rótulos da linha do tempo que o cartucho declara (ADR-0068).
   *
   * @maxItems 256
   */
  labels?: EventLabel[];
  perception?: PerceptionConfig;
  /**
   * O peso de cada item, para a tela desenhar o que ocupa num contêiner (M21).
   */
  items?: {
    [k: string]:
      | {
          weight: number;
        }
      | undefined;
  };
}
export interface SessionMapV2 {
  id: string;
  width: number;
  height: number;
  rows?: TerrainRows;
  legend?: TerrainLegend;
}
/**
 * Snapshot persistido no BlobStore.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldSnapshotCreatedV1".
 */
export interface WorldSnapshotCreatedV1 {
  snapshot_id: string;
  ref: string;
  last_seq: number;
  sha256: string;
  size_bytes: number;
}
/**
 * O mundo passou a rodar noutra versão do código (ADR-0083): o supervisor trocou o escritório vivo para um commit novo, e o kernel subiu nele. Sem `previous`, é a primeira versão que o mundo registra. Todos veem: a placa da parede e a memória do dev.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldVersionChangedV1".
 */
export interface WorldVersionChangedV1 {
  /**
   * O commit que roda agora.
   */
  commit: string;
  /**
   * A data do commit, com o fuso.
   */
  date: string;
  /**
   * O commit que rodava antes.
   */
  previous?: string;
  /**
   * Os PRs que entraram desde a versão de antes.
   *
   * @maxItems 100
   */
  pull_requests?: number[];
}
/**
 * Clima sorteado para um dia agrícola (ADR-0018).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "WorldWeatherChangedV1".
 */
export interface WorldWeatherChangedV1 {
  condition: Token;
  day: Day;
  /**
   * O tempo de um dia que ainda não chegou: a previsão, publicada na véspera (ADR-0069).
   */
  forecast?: boolean;
}
/**
 * O sinal de vida da guarda de orçamento (ADR-0080), como o pulso do kernel (ADR-0051): os tetos e o gasto, a cada pulse_seconds de tempo real. Vai para campsverso.<mundo>.live.budget, que nenhum stream guarda. Sem ele, ou com o freio puxado (`stopped`), a mente do escritório desliga e a rotina assume.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LiveBudgetV1".
 */
export interface LiveBudgetV1 {
  type: "campsverso.live.budget.v1";
  worldid: string;
  limits: BudgetLimits;
  /**
   * O gasto desde o começo do mundo.
   */
  spent_total_usd: number;
  /**
   * O gasto do último dia com chamadas.
   */
  spent_day_usd?: number;
  day?: Day;
  /**
   * Os tetos estourados agora: day (o do último dia), total, ou o id de um pedido ou de um projeto (`projeto-…`, ADR-0106).
   *
   * @maxItems 64
   */
  exceeded: string[];
  /**
   * Os tetos em 80% ou mais, sem estourar (o M32, ADR-0103), com os mesmos nomes do exceeded: o telefone avisa antes do teto.
   *
   * @maxItems 64
   */
  near?: string[];
  /**
   * As mentes paradas pelo freio (cmd.ops.minds.switch, o M29): a mente desliga como no teto do dia, até o freio soltar.
   */
  stopped?: boolean;
  /**
   * O intervalo entre sinais; quem escuta usa para saber quando a guarda ficou sem sinal.
   */
  pulse_seconds: number;
  /**
   * Relógio de parede de quem mandou.
   */
  sent_at: string;
  /**
   * O gasto e o teto de cada projeto aberto, pelo id (ADR-0106): a soma dos pedidos dele. Ausente sem projeto.
   */
  projects?: {
    [k: string]: LiveProjectSpend | undefined;
  };
}
export interface BudgetLimits {
  /**
   * O teto de cada dia simulado.
   */
  usd_per_sim_day: number;
  /**
   * O teto de cada pedido do escritório (ADR-0080).
   */
  usd_per_ticket?: number;
  /**
   * O teto do mundo inteiro.
   */
  usd_total: number;
}
export interface LiveProjectSpend {
  spent_usd: number;
  limit_usd: number;
}
/**
 * Pulso do kernel: o tick de verdade e o relógio, a cada kernel.pulse_seconds de tempo real. Vai para campsverso.<mundo>.live.kernel, que nenhum stream guarda: não entra no histórico, no arquivo JSONL nem no replay (ADR-0051).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LiveKernelV1".
 */
export interface LiveKernelV1 {
  type: "campsverso.live.kernel.v1";
  worldid: string;
  tick: Tick;
  sim_time: string;
  mode: ClockMode;
  scale: number;
  paused: boolean;
  /**
   * O intervalo entre pulsos; quem escuta usa para saber quando o kernel ficou sem sinal.
   */
  pulse_seconds: number;
  /**
   * Relógio de parede de quem mandou.
   */
  sent_at: string;
}
/**
 * Um pedido ao serviço do acervo (o M36, ADR-0107), por pergunta e resposta do NATS, sem stream. Dois assuntos: campsverso.<mundo>.live.knowledge.ask, em que só o gateway pede, com os direitos do papel da pessoa; e campsverso.<mundo>.live.knowledge.dev.<avatar>, em que só a mente do dev pede, e o serviço ignora os direitos que vierem: os do dev são fixos. A resposta é a `campsverso.live.knowledge.reply.v1`.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LiveKnowledgeAskV1".
 */
export interface LiveKnowledgeAskV1 {
  type: "campsverso.live.knowledge.ask.v1";
  worldid: string;
  /**
   * Quem pede: o login da pessoa (`ana`) ou o id do dev (`tiago`).
   */
  who: string;
  /**
   * O que o papel da pessoa pode, do `config/papeis.yaml`: `ask`, `read`, `read_reserved`, `pending`, `propose`, `approve`, `approve_rule`, `memories`, `reserve`, `discard` e `log`. Vazio: nada.
   *
   * @maxItems 20
   */
  rights?:
    | []
    | [Token]
    | [Token, Token]
    | [Token, Token, Token]
    | [Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ]
    | [
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
        Token,
      ];
  /**
   * O que se pede. `question` abre uma pergunta e volta logo com o id dela; `answer` diz se a resposta já veio; `rules` traz as regras da casa que valem hoje, para as mentes.
   */
  op:
    | "state"
    | "items"
    | "item"
    | "search"
    | "original"
    | "propose"
    | "upload"
    | "amend"
    | "approve"
    | "release"
    | "reject"
    | "archive"
    | "restore"
    | "discard"
    | "log"
    | "question"
    | "answer"
    | "questions"
    | "rules";
  item_id?: string;
  question_id?: string;
  /**
   * As palavras da busca, a pergunta, o texto de uma ficha ou o motivo.
   */
  text?: string;
  title?: string;
  summary?: string;
  kind?: "document" | "record" | "rule";
  /**
   * O projeto; vazio tira.
   */
  project?: string;
  /**
   * AAAA-MM-DD; vazio tira.
   */
  valid_until?: string;
  replaces?: string;
  reserved?: boolean;
  restricted?: boolean;
  /**
   * @maxItems 6
   */
  statuses?:
    | []
    | ["proposed" | "held" | "approved" | "rejected" | "archived" | "discarding"]
    | [
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
      ]
    | [
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
      ]
    | [
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
      ]
    | [
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
      ]
    | [
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
        "proposed" | "held" | "approved" | "rejected" | "archived" | "discarding",
      ];
  /**
   * O arquivo na pasta de entrada, pelo nome que o gateway lhe deu.
   */
  upload?: string;
  filename?: string;
  ticket_id?: EntityId;
  limit?: number;
  before?: number;
}
/**
 * A resposta do serviço do acervo a um pedido (o M36, ADR-0107): só o que a pessoa pode ver, porque o filtro fica na busca. Com `error`, nada mudou, e a frase é para a pessoa.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LiveKnowledgeReplyV1".
 */
export interface LiveKnowledgeReplyV1 {
  type: "campsverso.live.knowledge.reply.v1";
  worldid: string;
  ok: boolean;
  error?: string;
  /**
   * O papel da pessoa não pode isso.
   */
  refused?: boolean;
  item?: KnowledgeItem;
  /**
   * @maxItems 500
   */
  items?: KnowledgeItem[];
  /**
   * @maxItems 5000
   */
  sections?: LiveKnowledgeSection[];
  /**
   * O texto foi cortado; o resto está no original.
   */
  truncated?: boolean;
  /**
   * @maxItems 50
   */
  excerpts?: KnowledgeExcerpt[];
  hidden?: number;
  /**
   * O hash do arquivo original, para o gateway o servir como download.
   */
  original?: string;
  /**
   * @maxItems 500
   */
  log?: LiveKnowledgeLogEntry[];
  answer?: KnowledgeAnswer;
  /**
   * @maxItems 100
   */
  answers?: KnowledgeAnswer[];
  state?: LiveKnowledgeState;
}
export interface LiveKnowledgeSection {
  place: string;
  text: string;
}
export interface LiveKnowledgeLogEntry {
  entry_id: number;
  at: string;
  who: string;
  action: Token;
  item_id?: string;
  detail?: string;
}
export interface LiveKnowledgeState {
  organization?: string;
  counts: {
    [k: string]: number | undefined;
  };
  month: string;
  spent_usd: number;
  cap_usd: number;
  model?: string;
  /**
   * As perguntas deste mês.
   */
  asked?: number;
  rules?: number;
  rules_chars?: number;
}
/**
 * O sinal de vida do FOS 9000 (o M36, ADR-0107), como o da central do telefone: o estado da máquina, para a sala, e quantas coisas esperam a revisão, para o selo de quem revisa. Vai a cada pulse_seconds e logo que muda, para campsverso.<mundo>.live.knowledge, que nenhum stream guarda. Nada do acervo vai aqui.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LiveKnowledgeV1".
 */
export interface LiveKnowledgeV1 {
  type: "campsverso.live.knowledge.v1";
  worldid: string;
  state:
    | "ocioso"
    | "recebendo"
    | "consultando"
    | "respondendo"
    | "esperando"
    | "rotina"
    | "lote"
    | "parado";
  waiting: number;
  pulse_seconds: number;
  sent_at: string;
}
/**
 * A pergunta do gateway à mente de um avatar pelas memórias de um dia (o M34, ADR-0105, decisão 7), em campsverso.<mundo>.live.mind.memories.<avatar>: pergunta e resposta do NATS, sem stream. Só o gateway pode perguntar (a permissão do assunto), e a resposta é a `campsverso.live.memories.v1`.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LiveMemoriesAskV1".
 */
export interface LiveMemoriesAskV1 {
  type: "campsverso.live.memories.ask.v1";
  worldid: string;
  avatar_id: EntityId;
  day: Day;
}
/**
 * A resposta da mente à pergunta das memórias (o M34, ADR-0105, decisão 7): os episódios e as anotações do dia, as crenças com a confiança e o último dia revisto, e a última reflexão. Para o proprietário e o operador, na ficha da tela: as memórias guardam o que o usuário respondeu pelo telefone.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LiveMemoriesV1".
 */
export interface LiveMemoriesV1 {
  type: "campsverso.live.memories.v1";
  worldid: string;
  avatar_id: EntityId;
  day: Day;
  /**
   * @maxItems 500
   */
  episodes: LiveMemoriesEpisode[];
  /**
   * @maxItems 500
   */
  notes: LiveMemoriesNote[];
  /**
   * @maxItems 500
   */
  beliefs: LiveMemoriesBelief[];
  reflection?: LiveMemoriesReflection;
  /**
   * Havia mais episódios ou anotações do que a resposta leva.
   */
  truncated?: boolean;
}
export interface LiveMemoriesEpisode {
  tick: number;
  sim_time?: string;
  text: string;
  importance: number;
  kind: string;
}
export interface LiveMemoriesNote {
  tick: number;
  sim_time?: string;
  text: string;
}
export interface LiveMemoriesBelief {
  belief_id: string;
  statement: string;
  confidence: number;
  source_kind?: string;
  first_day: number;
  last_day: number;
  retracted?: boolean;
}
export interface LiveMemoriesReflection {
  day: number;
  summary: string;
  plan?: string;
}
/**
 * O sinal de vida da central do telefone (o M29, ADR-0098, passo 7), como o da guarda (ADR-0080): se há um telefone pareado e, enquanto vale, o código de uma vez do "Ligar o telefone". Vai a cada pulse_seconds de tempo real, e logo depois de um pedido, de um pareamento ou de um código queimado, para campsverso.<mundo>.live.phone, que nenhum stream guarda e só o gateway ouve: o código não fica gravado em lugar nenhum.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "LivePhoneV1".
 */
export interface LivePhoneV1 {
  type: "campsverso.live.phone.v1";
  worldid: string;
  /**
   * Um telefone já está pareado: só a conversa dele é ouvida, e a central não dá código.
   */
  paired: boolean;
  /**
   * O código de uma vez, sem 0, O, 1 e I, enquanto vale e ninguém pareou. O usuário o manda ao bot com /start.
   */
  code?: string;
  /**
   * Até quando o código vale (10 minutos depois do pedido); vem junto com ele.
   */
  expires_at?: string;
  /**
   * O intervalo entre sinais; quem escuta usa para saber quando a central ficou sem sinal.
   */
  pulse_seconds: number;
  /**
   * Relógio de parede de quem mandou.
   */
  sent_at: string;
}
/**
 * Os alertas do escritório vivo nas telas (ADR-0100): o que falta para ele funcionar inteiro (o motor do Docker do computador do dev, a chave de um provedor) e o serviço da borda que caiu demais e ficou fora. Ao contrário do aviso (`notice`), que vale um instante, o alerta é um estado: fica na faixa até sair. A mensagem leva sempre a lista inteira dos alertas de agora; a lista vazia apaga a faixa.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RealtimeAlertsV1".
 */
export interface RealtimeAlertsV1 {
  type: "campsverso.realtime.alerts.v1";
  /**
   * Os alertas de agora, do mais antigo ao mais novo.
   *
   * @maxItems 32
   */
  alerts: RealtimeAlert[];
}
/**
 * Pedido da UI para o gateway publicar um comando. O gateway monta o envelope e o valida contra o contrato do comando (ADR-0050).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RealtimeCommandV1".
 */
export interface RealtimeCommandV1 {
  type: "campsverso.realtime.command.v1";
  /**
   * Escolhido pela UI; volta no reply.
   */
  request_id: string;
  command: string;
  data: Params;
}
/**
 * Um aviso do escritório vivo para as telas (a parte 5 do M25): o supervisor vai trocar de versão, a troca espera o dev terminar uma sessão, ou a versão nova falhou e o escritório voltou. A tela o mostra numa faixa e, na queda da conexão que vem depois, sabe que é uma troca.
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RealtimeNoticeV1".
 */
export interface RealtimeNoticeV1 {
  type: "campsverso.realtime.notice.v1";
  /**
   * `troca`: o escritório vai parar e subir na versão nova agora; `espera`: há uma versão nova, esperando o dev terminar a sessão na oficina; `volta`: a versão nova falhou, e o escritório voltou para a de antes.
   */
  kind: "troca" | "espera" | "volta";
  /**
   * A frase da faixa, pronta.
   */
  text: string;
  /**
   * A versão nova.
   */
  commit?: string;
  /**
   * Os PRs mesclados que a versão nova traz.
   *
   * @maxItems 100
   */
  pull_requests?: number[];
}
/**
 * Resposta do gateway a um command: publicado ou recusado. Quem aceita ou recusa o comando no mundo é o kernel, com um evento (ADR-0050).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RealtimeReplyV1".
 */
export interface RealtimeReplyV1 {
  type: "campsverso.realtime.reply.v1";
  request_id: string;
  ok: boolean;
  command_id?: Uuid7;
  error?: RealtimeError;
}
export interface RealtimeError {
  code: "not_allowed" | "invalid_command" | "unavailable" | "invalid_message";
  message: string;
}
/**
 * O que mudou desde a última mensagem: um merge patch do estado (RFC 7386) e os eventos do intervalo, filtrados pela visão (ADR-0050).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RealtimeUpdateV1".
 */
export interface RealtimeUpdateV1 {
  type: "campsverso.realtime.update.v1";
  /**
   * Merge patch (RFC 7386) sobre o ObserverState; null apaga a chave.
   */
  patch: {};
  /**
   * @maxItems 5000
   */
  events: EnvelopeV1[];
}
/**
 * Primeira mensagem do gateway para a UI: o estado do mundo e a linha do tempo recente (ADR-0050).
 *
 * This interface was referenced by `ContractsBundle`'s JSON-Schema
 * via the `definition` "RealtimeWelcomeV1".
 */
export interface RealtimeWelcomeV1 {
  type: "campsverso.realtime.welcome.v1";
  worldid: string;
  /**
   * player: world e agent do avatar; operator: também internal e observer.
   */
  view: "player" | "operator";
  avatar_id: EntityId;
  /**
   * Quem está na tela, pela sessão (o M33, ADR-0104): sem o login, o proprietário local. O papel decide a visão e os comandos no servidor.
   */
  person?: {
    login: string;
    name: string;
    /**
     * owner: o proprietário; operator: o operador; player: o jogador; guest: o convidado, que só assiste.
     */
    role: "owner" | "operator" | "player" | "guest";
    /**
     * O papel toma um assento ocupado por outra pessoa (o proprietário).
     */
    take: boolean;
    /**
     * O que a pessoa pode no acervo (o M36, ADR-0107), para a tela mostrar só o que ela usa; quem confere é o serviço.
     *
     * @maxItems 20
     */
    fos?:
      | []
      | [Token]
      | [Token, Token]
      | [Token, Token, Token]
      | [Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
      | [Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token, Token]
      | [
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
        ]
      | [
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
        ]
      | [
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
        ]
      | [
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
        ]
      | [
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
        ]
      | [
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
        ]
      | [
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
          Token,
        ];
  };
  /**
   * O nome de cada pessoa pelo login, para a tela dizer com quem está o avatar ("o gerente está com Fulano").
   */
  people?: {
    [k: string]: string | undefined;
  };
  /**
   * A versão do código que o gateway roda (ADR-0083), quando o supervisor a diz: a placa da parede e o HUD. Sem ela, a tela não mostra placa.
   */
  build?: {
    commit: string;
    date: string;
  };
  screen?: WelcomeScreen;
  notice?: RealtimeNoticeV1;
  /**
   * Os alertas de agora do escritório vivo (ADR-0100): o que falta e o serviço que ficou fora. Só vai quando há algum.
   *
   * @maxItems 32
   */
  alerts?: RealtimeAlert[];
  /**
   * O gateway pede o login (o M33, ADR-0104): quem está na tela entrou com a senha e pode sair pelo /sair. Falso, ou ausente, é o proprietário local, sem sessão para encerrar, e a tela não mostra quem entrou.
   */
  login_required?: boolean;
  /**
   * Quanto tempo a tela espera sem mouse, teclado ou toque, com o avatar assumido, antes de soltá-lo (o plano do M32, §7; ADR-0103): a tela bloqueada não segura o gerente, e a mente dele volta a telefonar. A tela avisa um minuto antes. Só vai quando o gateway solta por inatividade (no escritório).
   */
  idle_release_seconds?: number;
  /**
   * Tipos de comando que esta conexão pode mandar.
   */
  commands: string[];
  state: ObserverState;
  /**
   * As entradas mais recentes da linha do tempo, da mais antiga para a mais nova, já filtradas pela visão.
   *
   * @maxItems 5000
   */
  events: EnvelopeV1[];
}
/**
 * A tela que o cartucho do mundo pede (ADR-0109): a moldura e o painel ao lado do mapa. Sem ela, a tela decide pelo que há no mundo: o quadro dos pedidos faz dele um escritório.
 */
export interface WelcomeScreen {
  frame: Token;
  panel: Token;
}
/**
 * O mundo como se vê de fora, montado só com eventos publicados (ADR-0050). Genérico e sem nada de desenho: posições em tiles, trajetos em ticks, o que é do cartucho chega como atributo. Não carrega null: atributo nulo é atributo ausente, porque no merge patch null apaga.
 */
export interface ObserverState {
  cartridge?: Token;
  tick: Tick;
  /**
   * Hora simulada do tick mais recente.
   */
  sim_time?: string;
  day: Day;
  phase: Token;
  /**
   * A data do calendário do ano acelerado (ADR-0067), da última mudança de fase; ausente sem ano declarado.
   */
  date?: string;
  season?: Token;
  session?: ObserverSession;
  clock: ObserverClock;
  pulse?: ObserverPulse;
  /**
   * Condição do clima por dia (a chave é o número do dia).
   */
  weather: {
    [k: string]: Token | undefined;
  };
  entities: {
    [k: string]: ObserverEntity | undefined;
  };
  containers: {
    [k: string]:
      | {
          [k: string]: number | undefined;
        }
      | undefined;
  };
  motion: {
    [k: string]: ObserverMotion | undefined;
  };
  actions: {
    [k: string]: ObserverAction | undefined;
  };
  /**
   * Último valor exato recebido de cada necessidade, por avatar.
   */
  needs: {
    [k: string]: Needs | undefined;
  };
  asleep: {
    [k: string]: boolean | undefined;
  };
  /**
   * O sono em andamento, por avatar: quando começou, o tick previsto para acordar e a cama, se houver (ADR-0052). Só com `sleep.started.v2`.
   */
  sleep?: {
    [k: string]: ObserverSleep | undefined;
  };
  /**
   * Quem controla cada avatar.
   */
  controllers: {
    [k: string]: ControllerRef | undefined;
  };
  /**
   * O caderno de cada avatar com controlador LLM (ADR-0060): as crenças atuais, as últimas anotações e a última reflexão, projetados dos eventos memory.*.
   */
  memory?: {
    [k: string]: ObserverMemory | undefined;
  };
  costs?: ObserverCosts;
  phone?: ObserverPhone;
  fos?: ObserverFos;
  workshop?: ObserverWorkshop;
  decisions: {
    [k: string]: ObserverDecision | undefined;
  };
  /**
   * As métricas dos últimos dias simulados (no máximo 8), por dia e por id; com agrupamento, um valor por grupo (ADR-0054).
   */
  metrics?: {
    [k: string]: ObserverDayMetrics | undefined;
  };
}
export interface ObserverSession {
  cartridge_version: Semver;
  /**
   * O passo em segundos inteiros, quando cabe neles; num tick menor, vem `tick_ms` (ADR-0081).
   */
  tick_seconds?: number;
  /**
   * O passo, em milissegundos simulados (ADR-0081). Vem sempre do gateway novo.
   */
  tick_ms?: number;
  /**
   * O passo de tela (ADR-0079): quantos tiles um avatar anda por segundo na tela, em qualquer escala. A tela anda nesse ritmo com o teclado; sem ele, o andar é do relógio do mundo.
   */
  screen_tiles_per_second?: number;
  map?: ObserverMap;
  /**
   * O catálogo de ações do session.started, para montar os menus (ADR-0051).
   */
  affordances?: Affordance[];
  /**
   * O catálogo de métricas do session.started (ADR-0054).
   */
  metrics?: Metric[];
  /**
   * Os rótulos da linha do tempo do session.started (ADR-0068).
   */
  labels?: EventLabel[];
  perception?: PerceptionConfig;
  /**
   * O peso de cada item, para a tela desenhar o que ocupa num contêiner (M21).
   */
  items?: {
    [k: string]:
      | {
          weight: number;
        }
      | undefined;
  };
}
/**
 * O mapa do cartucho; o arquivo fica no gateway em /content/maps/<id>.tmj (ADR-0050).
 */
export interface ObserverMap {
  id: string;
  width: number;
  height: number;
  rows?: TerrainRows;
  legend?: TerrainLegend;
}
/**
 * Vazio até o session.started; a pausa é estado, não modo (ADR-0026).
 */
export interface ObserverClock {
  mode?: ClockMode;
  scale?: number;
  paused?: boolean;
}
/**
 * O último pulso do kernel (ADR-0051): o tick de verdade, mesmo sem evento. `alive` vira falso depois de 3 pulsos perdidos. Ausente até o primeiro pulso.
 */
export interface ObserverPulse {
  tick: Tick;
  sim_time?: string;
  alive: boolean;
}
export interface ObserverEntity {
  kind: Token;
  position?: Position;
  container_id?: EntityId;
  display_name?: string;
  attributes: Attributes;
}
/**
 * Trajeto em andamento: tile a tile, a partir de depart_tick, a tiles_per_tick.
 */
export interface ObserverMotion {
  /**
   * @minItems 1
   */
  path: [Position, ...Position[]];
  depart_tick: Tick;
  tiles_per_tick: number;
  action_id?: ActionId;
}
export interface ObserverAction {
  action_id: ActionId;
  action: Token;
  params: Params;
  end_tick: Tick;
  applied_tick?: Tick;
  interrupt?: Interrupt;
  /**
   * A intenção declarada na proposta aceita, quando o controlador a deu (ADR-0059).
   */
  intent?: string;
}
export interface ObserverSleep {
  since_tick: Tick;
  wake_at_tick: Tick;
  bed_id?: EntityId;
}
export interface ObserverMemory {
  day?: Day;
  summary?: string;
  plan?: string;
  /**
   * @maxItems 50
   */
  beliefs: ObserverBelief[];
  /**
   * @maxItems 50
   */
  notes: ObserverNote[];
}
export interface ObserverBelief {
  belief_id: BeliefId;
  statement: string;
  confidence: Confidence;
}
export interface ObserverNote {
  tick: Tick;
  text: string;
}
/**
 * O que as chamadas de modelo custaram (ADR-0074), projetado dos eventos llm.call.completed cobrados e dos avisos ops.budget.*: por controlador, o gasto do último dia com chamadas e o total; e o último aviso do orçamento. Só a visão do operador o vê; e o sinal de vida da guarda (ADR-0080).
 */
export interface ObserverCosts {
  /**
   * Por id de controlador (llm/camps…).
   */
  minds?: {
    [k: string]: ObserverMindCost | undefined;
  };
  budget?: ObserverBudget;
  guard?: ObserverGuard;
}
export interface ObserverMindCost {
  avatar_id?: EntityId;
  model?: string;
  day: Day;
  /**
   * O gasto desse dia.
   */
  day_usd: number;
  /**
   * O gasto desde o começo.
   */
  total_usd: number;
  /**
   * Chamadas cobradas.
   */
  calls: number;
  /**
   * Do total, o que foi do conselheiro.
   */
  advisor_usd?: number;
}
/**
 * O último aviso da guarda de orçamento (ADR-0058; o teto por pedido, ADR-0080).
 */
export interface ObserverBudget {
  scope: string;
  day?: Day;
  ticket_id?: EntityId;
  spent_usd: number;
  limit_usd: number;
  threshold_pct?: number;
  /**
   * Bateu no teto.
   */
  exceeded: boolean;
  /**
   * A guarda pausou o mundo.
   */
  paused?: boolean;
  project_id?: EntityId;
}
/**
 * O último sinal de vida da guarda de orçamento (ADR-0080): os tetos de agora, o gasto e o que está estourado. `alive` vira falso depois de 3 sinais perdidos. Ausente até o primeiro sinal.
 */
export interface ObserverGuard {
  alive: boolean;
  limits: ObserverGuardLimits;
  spent_total_usd: number;
  spent_day_usd?: number;
  day?: Day;
  /**
   * @maxItems 64
   */
  exceeded: string[];
  /**
   * As mentes paradas pelo freio (o `/parar` do telefone, o M29).
   */
  stopped?: boolean;
  /**
   * O gasto e o teto de cada projeto aberto, pelo id (ADR-0106).
   */
  projects?: {
    [k: string]: ObserverProjectSpend | undefined;
  };
}
export interface ObserverGuardLimits {
  /**
   * O teto de cada dia simulado.
   */
  usd_per_sim_day: number;
  /**
   * O teto de cada pedido do escritório (ADR-0080).
   */
  usd_per_ticket?: number;
  /**
   * O teto do mundo inteiro.
   */
  usd_total: number;
}
export interface ObserverProjectSpend {
  spent_usd: number;
  limit_usd: number;
}
/**
 * O último sinal de vida da central do telefone (o M29, ADR-0098, passo 7): se há um telefone pareado e, enquanto vale, o código do "Ligar o telefone". `alive` vira falso depois de 3 sinais perdidos, e o código some com ele. Só a visão do operador o vê; ausente num mundo sem a central.
 */
export interface ObserverPhone {
  alive: boolean;
  paired: boolean;
  /**
   * O código de uma vez, para o /start no bot.
   */
  code?: string;
  /**
   * Até quando o código vale.
   */
  expires_at?: string;
}
/**
 * O último sinal de vida do FOS 9000 (o M36, ADR-0107): o estado da máquina na sala, que todas as visões veem, e quantas coisas esperam a revisão, só para quem revisa. `alive` vira falso depois de 3 sinais perdidos. Ausente num mundo sem o acervo.
 */
export interface ObserverFos {
  alive: boolean;
  state: Token;
  waiting?: number;
}
/**
 * A oficina do dev (ADR-0080), projetada dos eventos workshop.*: o último passo de cada dev, que acende o monitor da mesa (lendo, testes verdes ou vermelhos), e a última chamada de cada robô, que o anima na bancada.
 */
export interface ObserverWorkshop {
  /**
   * Por dev: o computador dele (ADR-0096), do workshop.computer.changed.v1: o nome, o estado e o que roda nele, para o computador da mesa.
   */
  computers?: {
    [k: string]: ObserverWorkshopComputer | undefined;
  };
  /**
   * Por avatar: o último passo dele na oficina.
   */
  steps?: {
    [k: string]: ObserverWorkshopStep | undefined;
  };
  /**
   * Por dev: a sessão na oficina em curso, ou a última (ADR-0089), para a tela acompanhar o trabalho: o pedido, as mãos, o modelo, os últimos passos, o custo e o fim.
   */
  sessions?: {
    [k: string]: ObserverWorkshopSession | undefined;
  };
  /**
   * Por robô da bancada: a última chamada dele.
   */
  robots?: {
    [k: string]: ObserverWorkshopRobot | undefined;
  };
}
export interface ObserverWorkshopComputer {
  computer: string;
  state: "desligado" | "ligado" | "trabalhando";
  tick: Tick;
  /**
   * As mãos da sessão ou o robô que roda nele.
   */
  running?: string;
  ticket_id?: EntityId;
}
export interface ObserverWorkshopStep {
  ticket_id: EntityId;
  /**
   * A ferramenta do passo, pelo nome que as mãos usam (as oito do workshop.step.v1, ou as do harness no v2).
   */
  tool: string;
  ok: boolean;
  tick: Tick;
  harness?: Token;
  /**
   * O modelo da sessão do passo (workshop.step.v2).
   */
  model?: string;
}
export interface ObserverWorkshopSession {
  ticket_id: EntityId;
  harness?: Token;
  model?: string;
  started_tick: Tick;
  /**
   * Quantos passos a sessão teve, contando os robôs; a lista guarda só os últimos.
   */
  count: number;
  /**
   * O custo das chamadas da oficina do pedido até agora; no fim, o do fato do fim.
   */
  cost_usd: number;
  /**
   * @maxItems 50
   */
  steps: ObserverWorkshopSessionStep[];
  finished?: ObserverWorkshopSessionEnd;
}
export interface ObserverWorkshopSessionStep {
  tick: Tick;
  /**
   * A ferramenta pelo nome das mãos, ou `robô` para uma chamada da bancada.
   */
  tool: string;
  summary: string;
  ok: boolean;
  path?: string;
  /**
   * O que o modelo escreveu antes do passo (o note do workshop.step.v2; ADR-0093, decisão 12): a tela o mostra como um comentário do shell.
   */
  note?: string;
}
/**
 * O fim da sessão (workshop.session_finished.v1); sem ele, a sessão está em curso ou caiu sem o fato.
 */
export interface ObserverWorkshopSessionEnd {
  tick: Tick;
  done: boolean;
  reason: string;
  turns: number;
  steps: number;
  cost_usd?: number;
  duration_ms: number;
}
export interface ObserverWorkshopRobot {
  /**
   * Rodando (entre o robot_started e o robot_called), ou o resultado.
   */
  state: "working" | "passed" | "failed";
  avatar_id: EntityId;
  tick: Tick;
}
/**
 * Último pedido de decisão do avatar.
 */
export interface ObserverDecision {
  reason: Token;
  tick: Tick;
}
export interface ObserverDayMetrics {
  [k: string]:
    | number
    | {
        [k: string]: number | undefined;
      }
    | undefined;
}
