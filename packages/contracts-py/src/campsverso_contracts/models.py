# GERADO por tools/contracts a partir de contracts/: não editar à mão.

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, RootModel
from typing import Annotated, Any, Literal
from typing_extensions import TypeAliasType
from datetime import date as date_aliased


class ContractsBundle(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )


class EntityId(RootModel[str]):
    root: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """


class Token(RootModel[str]):
    root: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """


class Day(RootModel[int]):
    root: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class Position(BaseModel):
    """
    Posição em tiles.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    x: Annotated[int, Field(ge=0)]
    y: Annotated[int, Field(ge=0)]


class ItemStack(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    expires_in_days: int | None = None
    """
    Dias até o lote mais antigo vencer pela validade nominal, quando o item tem validade (ADR-0062); zero vence hoje, negativo já passou da data e ainda não estragou (o contêiner conserva).
    """


class ControllerRef(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    type: Annotated[
        Literal["human", "script", "replay", "llm", "mcp", "supervised"],
        Field(title="ControllerType"),
    ]
    id: Annotated[str, Field(max_length=128, min_length=1)]


NeedsAdditionalProperty = TypeAliasType(
    "NeedsAdditionalProperty", Annotated[float, Field(ge=0.0, le=100.0)]
)


class Choice(RootModel[str]):
    root: Annotated[str, Field(max_length=64, min_length=1)]


PricesAdditionalProperty = TypeAliasType(
    "PricesAdditionalProperty", Annotated[float, Field(ge=0.0)]
)


OptionNotesAdditionalProperty = TypeAliasType(
    "OptionNotesAdditionalProperty", Annotated[str, Field(max_length=240, min_length=1)]
)


class AffordanceParam(BaseModel):
    """
    Um parâmetro que quem joga escolhe (ADR-0051). Sem `choices`, é um número inteiro.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    name: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O nome do parâmetro na ação (crop, item, qty…).
    """
    label: Annotated[str, Field(max_length=64, min_length=1)]
    choices: list[Choice] | None = None
    source: Literal["any", "inventory", "target"]
    """
    Onde as escolhas valem: a lista toda, o que o avatar tem ou o que a entidade clicada guarda.
    """
    minimum: int | None = None
    default: int | None = None
    entities: bool | None = None
    """
    As escolhas incluem também as entidades guardadas na fonte, pelo id: as ferramentas no inventário ou no baú (ADR-0068).
    """
    prices: dict[str, PricesAdditionalProperty] | None = None
    """
    O preço de tabela de cada escolha que tem preço (M21).
    """
    price_attribute: Annotated[str | None, Field(max_length=64, min_length=1)] = None
    """
    O começo do nome do atributo do alvo com o preço de agora de cada escolha: o prefixo seguido da escolha, com - trocado por _ como nos nomes de atributo (preco_semente_milho, diaria_ze_graudo). Sem ele no alvo, vale o de tabela (M21).
    """
    stock_attribute: Annotated[str | None, Field(max_length=64, min_length=1)] = None
    """
    O atributo do alvo com as escolhas que há hoje, separadas por vírgula (estoque_hoje) (M21).
    """
    held_prefix: Annotated[str | None, Field(max_length=64, min_length=1)] = None
    """
    A escolha só vale se quem joga tem o item com este começo seguido dela (`semente_` e a cultura); o menu mostra quantos tem (M21).
    """
    option_notes: dict[str, OptionNotesAdditionalProperty] | None = None
    """
    Uma nota de cada escolha, como a ficha de um ajudante (M21).
    """


class Cost(BaseModel):
    """
    O que a ação custa pela tabela do cartucho, para o menu (M21): a energia gasta na conclusão (sem o dobro da fome) e a duração em minutos simulados.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    energy: Annotated[float, Field(ge=0.0)]
    minutes: Annotated[int, Field(ge=0)]


class Require(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    attribute: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    item: Annotated[str | None, Field(max_length=64, min_length=1)] = None
    hint: Annotated[str, Field(max_length=80, min_length=1)]
    values: list[str | float | bool | None] | None = None


class Affordance(BaseModel):
    """
    Uma ação no menu de um tipo de entidade, ou do próprio avatar (`self`). O menu só sugere; quem decide é o kernel (ADR-0051).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    label: Annotated[str, Field(max_length=64, min_length=1)]
    on: Annotated[list[Token], Field(min_length=1)]
    """
    Tipos de entidade em que a ação aparece; `self` é o próprio avatar; um tipo de terreno (`grass`) põe a ação no menu de um tile vazio desse terreno, e o tile vai em `target` como `{x, y}` (ADR-0068).
    """
    target: bool
    """
    A entidade clicada vai no parâmetro `target`.
    """
    params: list[AffordanceParam] | None = None
    cost: Cost | None = None
    """
    O que a ação custa pela tabela do cartucho, para o menu (M21): a energia gasta na conclusão (sem o dobro da fome) e a duração em minutos simulados.
    """
    note: Annotated[str | None, Field(max_length=120, min_length=1)] = None
    """
    Uma nota para quem joga, como o horário de quem atende (aberto das 08:00 às 18:00) (M21).
    """
    requires: list[Require] | None = None
    """
    O que precisa valer para a ação fazer sentido agora, para o menu desabilitá-la e dizer por quê (M21): um atributo do alvo com um dos valores de `values`, ou um item no inventário de quem joga. O menu só sugere; quem decide é o kernel.
    """


class EventLabel(BaseModel):
    """
    Como a linha do tempo conta um tipo de evento, declarado pelo cartucho (ADR-0068). Vale o rótulo mais específico (mais campos em `where`) cujos campos do texto existem no evento; no empate, o primeiro declarado. Sem rótulo, a tela mostra o tipo cru.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    event: Annotated[str, Field(pattern="^campsverso\\.[a-z0-9_]+(\\.[a-z0-9_]+)*\\.v[0-9]+$")]
    where: dict[str, str | float | bool | None] | None = None
    """
    Campos do evento que precisam bater; caminhos com ponto (`params.action`).
    """
    text: Annotated[str, Field(max_length=160, min_length=1)]
    """
    O texto, com campos do evento entre chaves e caminhos com ponto (`plantou {params.crop} no {params.target}`).
    """


class MetricGroup(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    field: Annotated[str, Field(pattern="^[a-z0-9_]+(\\.[a-z0-9_]+)*$")]
    attribute: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Agrupa pelo atributo da entidade cujo id está no campo (o `group` do canteiro).
    """


class Metric(BaseModel):
    """
    Uma métrica do dia simulado, declarada pelo cartucho e contada pela projeção comum (ADR-0054). `count` conta um tipo de evento, ou soma um campo dele com `field` (ADR-0069); `max_need` guarda o pico de uma necessidade; `item` guarda a quantidade de um item com os avatares no fim do dia.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    id: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    label: Annotated[str, Field(max_length=60, min_length=1)]
    kind: Literal["count", "max_need", "item"]
    field: Annotated[str | None, Field(pattern="^[a-z0-9_]+(\\.[a-z0-9_]+)*$")] = None
    """
    Num `count`, o campo numérico do evento que se soma no lugar de contar: as moedas recebidas, por exemplo (ADR-0069).
    """
    event: Annotated[
        str | None, Field(pattern="^campsverso\\.[a-z0-9_]+(\\.[a-z0-9_]+)*\\.v[0-9]+$")
    ] = None
    """
    O tipo de evento contado (`count`).
    """
    where: dict[str, str | float | bool | None] | None = None
    """
    Campos do evento que precisam bater; caminhos com ponto (`params.target`).
    """
    by: Annotated[MetricGroup | None, Field(title="MetricGroup")] = None
    need: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    A necessidade (`max_need`).
    """
    item: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId"),
    ] = None
    """
    O item (`item`).
    """


class SeenClock(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    sim_time: AwareDatetime
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    phase: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    date: date_aliased | None = None
    """
    A data do calendário do ano acelerado (ADR-0067), à parte do simtime; ausente sem ano declarado.
    """
    season: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    A estação da data (primavera, verao…), declarada pelo cartucho; ausente sem ano declarado.
    """


class SeenWeather(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    condition: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    tomorrow: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    O tempo de amanhã, quando a previsão já saiu (ADR-0069).
    """


class SeenAction(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    params: dict[str, Any]
    end_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    applied_tick: Annotated[int | None, Field(ge=0, title="Tick")] = None
    """
    Tick em que a ação começou (ADR-0052).
    """
    interrupt: Annotated[Literal["never", "cancel", "partial"] | None, Field(title="Interrupt")] = (
        None
    )
    """
    O que um comando novo do mesmo controlador faz com esta ação em andamento (ADR-0052).
    """


class SeenSelf(BaseModel):
    """
    O próprio avatar: posição, necessidades, se dorme e a ação em curso.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    position: Position
    needs: dict[str, NeedsAdditionalProperty]
    asleep: bool
    action: SeenAction | None = None


class SeenContainer(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    container_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    items: list[ItemStack]


class SeenEntity(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    position: Position | None = None
    container_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    attributes: dict[str, str | float | bool | None]


class DecisionRequest(BaseModel):
    """
    O pedido de decisão que a entrega da percepção responde: o motivo e quem deve responder (ADR-0048).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    reason: Literal[
        "session_started",
        "possessed",
        "action_completed",
        "action_rejected",
        "action_interrupted",
        "phase_changed",
        "need_threshold",
        "woke_up",
    ]
    controller: ControllerRef


class SeenEvent(BaseModel):
    """
    Um evento que o avatar percebeu desde a última entrega: o tick, o tipo e o payload, como foram publicados.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    type: Annotated[
        str,
        Field(
            max_length=128,
            pattern="^campsverso\\.[a-z0-9_]+(\\.[a-z0-9_]+)*\\.v[0-9]+$",
        ),
    ]
    data: dict[str, Any]


class TerrainTile(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z0-9_]*$")]
    """
    A classe do tile no tileset (grass, river…); vazia quando o tile não tem classe.
    """
    properties: dict[str, str | float | bool | None]
    """
    As propriedades do tile no tileset, como passable e water.
    """


class TerrainLegend(RootModel[dict[str, TerrainTile]]):
    """
    Legenda do terreno: o que cada caractere das linhas significa (ADR-0056).
    """

    root: Annotated[dict[str, TerrainTile], Field(min_length=1)]


class TerrainRow(RootModel[str]):
    root: Annotated[str, Field(max_length=1024, min_length=1)]


class TerrainWindow(BaseModel):
    """
    O terreno ao alcance do avatar: as linhas a partir de origin (o canto superior esquerdo da janela), com a legenda.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    origin: Position
    rows: Annotated[list[TerrainRow], Field(max_length=1024, min_length=1, title="TerrainRows")]
    """
    O terreno, uma string por linha e um caractere por tile, de cima para baixo e da esquerda para a direita (ADR-0056).
    """
    legend: TerrainLegend


ByPhaseAdditionalProperty = TypeAliasType("ByPhaseAdditionalProperty", Annotated[int, Field(ge=0)])


LightsAdditionalProperty = TypeAliasType("LightsAdditionalProperty", Annotated[int, Field(ge=0)])


class PerceptionConfig(BaseModel):
    """
    O que o cartucho declara sobre a percepção (ADR-0056).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    radius: Annotated[int | None, Field(ge=0)]
    """
    Distância de Chebyshev, em tiles, do que um avatar enxerga; null é o mapa inteiro.
    """
    landmarks: list[Token] | None = None
    """
    Tipos de entidade que todo avatar enxerga além do raio: as construções fixas, que quem mora ali conhece (ADR-0067). Ausente: nenhum.
    """
    by_phase: dict[str, ByPhaseAdditionalProperty] | None = None
    """
    O raio em cada fase do dia, por nome da fase; a fase que não aparece usa `radius` (ADR-0068).
    """
    lights: dict[str, LightsAdditionalProperty] | None = None
    """
    Itens que, no inventário do avatar, garantem um raio mínimo: item -> raio (a lanterna; ADR-0068).
    """


class LlmUsage(BaseModel):
    """
    Tokens de uma chamada de modelo, como o provedor os contou (ADR-0058): entrada, saída, lidos do cache e gravados no cache.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    input_tokens: Annotated[int, Field(ge=0)]
    output_tokens: Annotated[int, Field(ge=0)]
    cache_read_input_tokens: Annotated[int | None, Field(ge=0)] = None
    cache_creation_input_tokens: Annotated[int | None, Field(ge=0)] = None


class BeliefSource(BaseModel):
    """
    De onde a crença veio (contratos §8.4): do que o agente observou, ou de quem lhe contou (`by`).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    kind: Literal["observation", "told"]
    by: Annotated[str | None, Field(max_length=128, min_length=1)] = None
    """
    Quem contou, quando `kind` é `told`.
    """


class BeliefEvidenceItem(RootModel[str]):
    root: Annotated[str, Field(max_length=300, min_length=1)]


class RealtimeAlert(BaseModel):
    """
    Um alerta do escritório vivo na faixa das telas (ADR-0100): o que falta ou o que caiu, com a chave que o tira quando passa.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    key: Annotated[
        str,
        Field(max_length=100, min_length=1, pattern="^[a-z0-9_]+:[A-Za-z0-9_.:-]+$"),
    ]
    """
    O que é, para o supervisor tirar o alerta quando passar: `falta:docker`, `falta:ANTHROPIC_API_KEY`, `servico:phone`.
    """
    text: Annotated[str, Field(max_length=300, min_length=1)]
    """
    A frase da faixa, pronta.
    """


class KnowledgeOrigin(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    by: Annotated[str, Field(max_length=80, pattern="^[a-z0-9][a-z0-9._/-]*$")]
    at: Annotated[str, Field(max_length=40)]
    source: Annotated[str | None, Field(max_length=1000)] = None
    commit: Annotated[str | None, Field(max_length=64)] = None
    approved_by: Annotated[str | None, Field(max_length=80, pattern="^[a-z0-9][a-z0-9._/-]*$")] = (
        None
    )
    approved_at: Annotated[str | None, Field(max_length=40)] = None


class HeldItem(RootModel[str]):
    root: Annotated[str, Field(max_length=300)]


class KnowledgeItem(BaseModel):
    """
    Um item do acervo da organização (o M36, ADR-0107): a ficha, sem o texto.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    item_id: Annotated[str, Field(max_length=20, pattern="^item-[0-9]{4,}$")]
    title: Annotated[str, Field(max_length=200)]
    kind: Literal["document", "record", "rule", "memory"]
    status: Literal["proposed", "held", "approved", "rejected", "archived", "discarding"]
    origin: Annotated[KnowledgeOrigin, Field(title="KnowledgeOrigin")]
    summary: Annotated[str | None, Field(max_length=1200)] = None
    project: Annotated[str | None, Field(max_length=64)] = None
    valid_until: Annotated[str | None, Field(max_length=10)] = None
    replaces: Annotated[str | None, Field(max_length=20, pattern="^item-[0-9]{4,}$")] = None
    replaced_by: Annotated[str | None, Field(max_length=20, pattern="^item-[0-9]{4,}$")] = None
    reserved: bool | None = None
    restricted: bool | None = None
    held: Annotated[list[HeldItem] | None, Field(max_length=20)] = None
    filename: Annotated[str | None, Field(max_length=255)] = None
    size: Annotated[int | None, Field(ge=0)] = None
    original: bool | None = None
    """
    O arquivo original está guardado e dá para baixar.
    """
    discard_at: Annotated[str | None, Field(max_length=40)] = None


class KnowledgeExcerpt(BaseModel):
    """
    Um trecho do acervo, com o item e o lugar de onde veio.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    excerpt_id: Annotated[int | None, Field(ge=1)] = None
    item_id: Annotated[str, Field(max_length=20, pattern="^item-[0-9]{4,}$")]
    title: Annotated[str, Field(max_length=200)]
    kind: Literal["document", "record", "rule", "memory"]
    place: Annotated[str, Field(max_length=1000)]
    text: Annotated[str, Field(max_length=4000)]
    approved_at: Annotated[str | None, Field(max_length=40)] = None
    restricted: bool | None = None


class Source(RootModel[int]):
    root: Annotated[int, Field(ge=1)]


class KnowledgePart(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    text: Annotated[str, Field(max_length=8000)]
    sources: Annotated[list[Source], Field(max_length=20)]
    """
    As fontes deste pedaço: a posição de cada uma em `sources`, a partir de 1.
    """


class KnowledgeAnswer(BaseModel):
    """
    Uma pergunta ao FOS 9000 e, quando pronta, a resposta com as fontes.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    question_id: Annotated[str, Field(max_length=40, min_length=1)]
    who: Annotated[str | None, Field(max_length=80, pattern="^[a-z0-9][a-z0-9._/-]*$")] = None
    text: Annotated[str, Field(max_length=4000)]
    """
    A pergunta.
    """
    at: Annotated[str, Field(max_length=40)]
    state: Literal["pending", "answered", "not_found", "failed", "capped"]
    """
    `not_found`: não há isso no acervo. `capped`: o teto do mês foi atingido.
    """
    parts: Annotated[list[KnowledgePart] | None, Field(max_length=200)] = None
    sources: Annotated[list[KnowledgeExcerpt] | None, Field(max_length=20)] = None
    unsourced: bool | None = None
    """
    O texto não cita fonte nenhuma.
    """
    hidden: Annotated[int | None, Field(ge=0)] = None
    """
    Quantos itens casaram e quem pergunta não pode ver.
    """
    conflict: bool | None = None
    """
    Duas fontes discordam; a mais nova vale.
    """
    usd: Annotated[float | None, Field(ge=0.0)] = None
    model: Annotated[str | None, Field(max_length=80)] = None
    why: Annotated[str | None, Field(max_length=300)] = None


class CmdActionProposeV1(BaseModel):
    """
    Controlador propõe uma ação para o avatar.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    params: dict[str, Any]
    intent: Annotated[str | None, Field(max_length=500, min_length=1)] = None
    at_tick: Annotated[int | None, Field(ge=0, title="Tick")] = None
    """
    Tick exato de aplicação; só aceito do controlador replay em modo máximo.
    """


class CmdAvatarPossessV1(BaseModel):
    """
    Pede a posse do avatar para um controlador.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    controller: ControllerRef
    take: bool | None = None
    """
    Toma o assento de outra pessoa (o M33, ADR-0104): sem ele, o kernel recusa com `seat_taken` a posse de um avatar que já está com outro controlador humano. Só o gateway o põe, para quem o papel deixa tomar (o proprietário).
    """


class CmdAvatarReleaseV1(BaseModel):
    """
    Devolve o avatar ao controlador padrão do cartucho.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    take: bool | None = None
    """
    Solta o avatar de outra pessoa (o M33, ADR-0104): sem ele, o kernel recusa com `seat_taken` a soltura pedida por um humano que não é o controlador do avatar. Só o gateway o põe, para quem o papel deixa tomar (o proprietário).
    """


class CmdClockCatchUpV1(BaseModel):
    """
    O relógio ancorado no real (ADR-0078): ao subir, o mundo salta até o tick de agora, pulando o que não acontece e rodando o que vence no caminho. A raiz de composição do kernel o manda, e o diário o guarda para o replay.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    to_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Por que o relógio saltou (ex.: `wall_clock`, a pilha subiu de novo).
    """


class CmdClockPauseV1(BaseModel):
    """
    Pede a pausa do relógio.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    reason: Literal["debug", "maintenance", "budget"]


class CmdClockResumeV1(BaseModel):
    """
    Pede a retomada do relógio.
    """

    model_config = ConfigDict(
        extra="ignore",
    )


class CmdClockSetModeV1(BaseModel):
    """
    Pede a troca de modo do relógio.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    mode: Annotated[Literal["continuous", "max"], Field(title="ClockMode")]
    """
    Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
    """
    reason: Annotated[str | None, Field(max_length=200, min_length=1)] = None


class CmdClockSetScaleV1(BaseModel):
    """
    Pede a troca de escala do relógio.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scale: Annotated[float, Field(gt=0.0)]
    reason: Literal["operator", "experiment", "budget", "human"]


class CmdClockStepV1(BaseModel):
    """
    Avança N ticks com o relógio pausado.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticks: Annotated[int, Field(ge=1, le=1440)]


class CmdOfficeDeliverySendBackV1(BaseModel):
    """
    O publicador não pôde integrar a entrega de um pedido de projeto (o M35, ADR-0106): o ramo do projeto andou e conflita, a constituição a recusou ou o plano não se lê. O kernel a devolve ao dev, na mesma conta das devoluções do revisor.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    why: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Por que volta: `conflito`, `constituicao`, `plano`, `desenho` ou `ci` (o CI do PR falhou).
    """
    comment: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    O que o dev precisa consertar.
    """


class CmdOfficeHandAnswerV1(BaseModel):
    """
    A resposta do usuário a uma mão levantada, vinda do telefone (o M29, ADR-0098): a central da linha a manda ao kernel, que confere a mão, a opção e o texto como na resposta da tela e publica o `office.hand.answered.v1`, com o canal `phone` e o gerente como quem respondeu. Um botão traz a opção; uma resposta citando a pergunta traz o texto. O comando fica no diário, e o replay o refaz sem perguntar ao telefone.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    hand_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A mão respondida (`mao-NNN`).
    """
    option: Annotated[int | None, Field(ge=1, le=4)] = None
    """
    A opção do botão tocado, contada de 1. Sem ela, o texto é obrigatório (o kernel confere).
    """
    text: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    O que o usuário escreveu, citando a pergunta; com a opção, um comentário nela.
    """


class CmdOfficeHomologationFailV1(BaseModel):
    """
    A homologação falhou na ponta do ramo de um projeto (o M35, ADR-0106). O kernel confere que é a ponta de agora, marca o projeto e publica o office.project.homologation_failed, com o pedido de conserto que abriu, até o máximo de voltas sem o humano.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit da ponta do ramo do projeto.
    """
    report: Annotated[str, Field(max_length=600, min_length=1)]
    """
    O passo que falhou e o que ele disse, para quem conserta.
    """


class CmdOfficePhoneNoteV1(BaseModel):
    """
    O recado do telefone (o M29, ADR-0098, decisão 8): o texto que o usuário manda pela linha sem citar uma pergunta e sem ser um comando. A central da linha o leva ao kernel, que publica o office.phone.noted.v1, de visibilidade observer: o recado fica na conversa e na fila da tela, e nenhuma mente o lê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    text: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    O recado, até 1.000 caracteres (o tamanho da resposta a uma mão).
    """


class CmdOfficeProjectDesignV1(BaseModel):
    """
    O desenho de um dev, lido pelo publicador da entrega do pedido de desenho (o M38, ADR-0110): o texto de `docs/projetos/<projeto>/desenhos/<dev>.md`, que o publicador já pôs no ramo do projeto, sem PR. O kernel confere o tamanho, guarda o texto no pedido, o aceita e publica o office.project.designed.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido de desenho, entregue.
    """
    text: Annotated[str, Field(max_length=3000, min_length=1)]
    """
    O desenho, como está no arquivo.
    """
    commit: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit do ramo do projeto com o desenho.
    """


class CmdOfficeProjectHomologateV1(BaseModel):
    """
    A homologação passou na ponta do ramo de um projeto (o M35, ADR-0106). O kernel confere que é a ponta de agora e publica o office.project.homologated; com todos os pedidos do plano aceitos, o projeto fica homologado, e o publicador abre o PR final.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit da ponta do ramo do projeto.
    """


class CmdOfficeProjectReportV1(BaseModel):
    """
    Uma mudança no PR final de um projeto, do ramo dele para o `main` (o M35, ADR-0106), vinda do GitHub. Só o proprietário mescla esse PR: o publicador só o abre e relata.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    state: Literal["opened", "merged", "closed"]
    """
    Aberto, mesclado pelo proprietário (a promoção) ou fechado sem mesclar.
    """
    url: Annotated[
        str | None,
        Field(
            max_length=200,
            pattern="^https://github\\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/pull/[0-9]+$",
        ),
    ] = None
    """
    O endereço do PR, ao abrir.
    """
    head: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit da ponta do ramo do projeto.
    """


class CmdOfficePullRequestReportV1(BaseModel):
    """
    Uma mudança num PR do dev, vinda do GitHub (ADR-0083): o vigia do GitHub a manda ao kernel, que confere e publica o fato `office.ticket.pr_*`. O comando fica no diário, e o replay o refaz sem perguntar ao GitHub.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    state: Literal["opened", "updated", "merged", "closed"]
    """
    O que aconteceu: aberto, mudou (o topo ou o CI), mesclado, ou fechado sem mesclar.
    """
    url: Annotated[
        str | None,
        Field(
            max_length=200,
            pattern="^https://github\\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/pull/[0-9]+$",
        ),
    ] = None
    """
    O endereço do PR.
    """
    branch: Annotated[str | None, Field(max_length=100, pattern="^dev/[a-z0-9][a-z0-9._/-]*$")] = (
        None
    )
    """
    O ramo do dev, sempre sob `dev/`.
    """
    head: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit do topo do ramo.
    """
    ci: Literal["pending", "success", "failure"] | None = None
    """
    O CI do topo do ramo: rodando, verde ou vermelho.
    """
    merge_commit: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit da mesclagem, num PR mesclado no ramo de um projeto (o M35, ADR-0106): a ponta nova do ramo.
    """


class CmdOfficePullRequestReviewV1(BaseModel):
    """
    O veredito do revisor de outra família sobre a entrega de um pedido de projeto (o M35, ADR-0106). O kernel o prende ao topo do ramo e publica o office.ticket.pr_reviewed; com um achado grave, devolve a entrega ao dev, até o máximo de vezes do office.yaml, e depois leva o pedido ao gerente.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit que o revisor leu.
    """
    verdict: Literal["mesclar", "conferir", "devolver"] | None = None
    """
    O veredito da primeira linha da revisão; sem o campo, o revisor não o disse.
    """
    grave: Annotated[int, Field(ge=0)]
    """
    Quantos achados graves a revisão tem.
    """
    findings: Annotated[int, Field(ge=0)]
    """
    Quantos achados a revisão tem, de qualquer gravidade.
    """
    comment: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    O que o dev lê se a entrega voltar: os achados, os graves primeiro.
    """
    model: Annotated[str, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")]
    """
    O modelo que revisou.
    """


class CmdOfficeQuestionAnswerV1(BaseModel):
    """
    A resposta do proprietário a uma pergunta da abertura, vinda do telefone (o M37, ADR-0108). O kernel confere a pergunta e a opção como na tela e publica o `office.question.answered.v1`, com o canal `phone`. Traz a opção, o texto ou o `how`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    question_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A pergunta: a entidade no mundo (`pergunta-001`).
    """
    option: Annotated[int | None, Field(ge=1, le=4)] = None
    """
    A opção do botão tocado, contada de 1.
    """
    text: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    O que o proprietário escreveu, citando a pergunta.
    """
    how: Literal["delegada", "pulada"] | None = None
    """
    O botão "Decidam vocês" ou "Pular".
    """


class CmdOfficeSessionPauseV1(BaseModel):
    """
    O `/pausar <nome>` do telefone (o M32, ADR-0103): o gerente pausa o pedido que o dev está fazendo, como o botão "Pausar a sessão" da ficha. A central da linha manda; o kernel publica o office.session.pause_requested. A recusa (o dev sem pedido em "fazendo") sai no world.command.rejected, com o motivo em português, que a central leva ao usuário.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    dev: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O dev cujo pedido em "fazendo" pausa.
    """


class CmdOfficeVisitCloseV1(BaseModel):
    """
    O `/fechar` do telefone (o M29, ADR-0098, decisão 12): acaba a visita que o `/abrir` abriu. Os devs que ele chamou vão embora, dispensados pelo gerente, e o gerente sai quando a sala fica sem dev. O kernel publica o office.visit.closed; sem visita aberta pelo telefone, a recusa sai no world.command.rejected.
    """

    model_config = ConfigDict(
        extra="ignore",
    )


class CmdOfficeVisitOpenV1(BaseModel):
    """
    O `/abrir` do telefone (o M29, ADR-0098, decisão 12): fora do expediente, o gerente vai para a sala e chama os devs pela convocação (a parte 5 do M25). A central da linha manda; o kernel confere o expediente, a janela da convocação, uma abertura de cada vez e o máximo do dia, e publica o office.visit.opened, com o office.staff.summoned de cada dev. A recusa sai no world.command.rejected, com o motivo em português, que a central leva ao usuário.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    devs: Annotated[list[EntityId] | None, Field(max_length=8, min_length=1)] = None
    """
    Só estes devs (`/abrir tiago,livia`), cada um com a convocação no acordo dele; sem a lista, os que vêm sozinhos quando o gerente entra (`on_manager_enter`), para a noite não custar mais mentes do que o acordo diz.
    """


ProjectsAdditionalProperty = TypeAliasType(
    "ProjectsAdditionalProperty", Annotated[float, Field(gt=0.0, le=1000.0)]
)


class CmdOpsBudgetSetV1(BaseModel):
    """
    Pede à guarda de orçamento novos tetos, com o mundo vivo (ADR-0080). Os tetos que não vêm ficam como estão. Quem consome é a guarda, e não o kernel; ela responde com ops.budget.limits_changed.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    usd_per_sim_day: Annotated[float | None, Field(gt=0.0)] = None
    """
    O teto de cada dia simulado.
    """
    usd_per_ticket: Annotated[float | None, Field(gt=0.0)] = None
    """
    O teto de cada pedido do escritório (ADR-0080).
    """
    usd_total: Annotated[float | None, Field(gt=0.0)] = None
    """
    O teto do mundo inteiro.
    """
    projects: Annotated[
        dict[str, ProjectsAdditionalProperty] | None, Field(max_length=64, min_length=1)
    ] = None
    """
    O teto de um projeto aberto, pelo id (ADR-0106): só os que mudam. O de um projeto que a guarda não conhece é deixado de lado.
    """
    reason: Annotated[str, Field(max_length=500, min_length=1)]


class CmdOpsMindsSwitchV1(BaseModel):
    """
    O freio das mentes (o M29, ADR-0098): para (`on` falso) ou religa (`on` verdadeiro) as mentes do mundo, de onde o usuário estiver; vem do `/parar` e do `/religar` do telefone. Quem consome é a guarda de orçamento, e não o kernel: ela guarda o freio no livro-caixa, responde com ops.minds.switched e põe `stopped` no sinal de vida. A mente parada desliga como no teto do dia, e a rotina conduz o dev.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    on: bool
    """
    Verdadeiro religa as mentes; falso as para.
    """
    reason: Annotated[str, Field(max_length=500, min_length=1)]


class CmdOpsPhonePairV1(BaseModel):
    """
    Pede à central do telefone um código de pareamento (o M29, ADR-0098, passo 7): o "Ligar o telefone" da tela do operador. Não leva segredo: a central gera o código e o mostra só no sinal de vida dela (live/phone.v1), que nenhum stream guarda. Quem consome é a central, e não o kernel. Com um telefone já pareado, ou um pedido de mais de um minuto (o que esperou a central subir), ela não faz nada; com um código ainda valendo, mostra o mesmo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    reason: Annotated[str, Field(max_length=500, min_length=1)]


class CmdRulesToggleV1(BaseModel):
    """
    Pede a alternância de uma regra (ADR-0015).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    rule: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    enabled: bool
    params: dict[str, str | float | bool | None] | None = None
    """
    Parâmetros da regra.
    """
    reason: Annotated[str, Field(max_length=500, min_length=1)]
    experiment_id: Annotated[str | None, Field(max_length=64, min_length=1)] = None


class PullRequest(RootModel[int]):
    root: Annotated[int, Field(ge=1)]


class CmdWorldVersionRecordV1(BaseModel):
    """
    A versão do código que roda o mundo (ADR-0083): ao subir, a raiz de composição do kernel a manda quando o supervisor do escritório vivo diz qual commit subiu. O kernel guarda a versão no estado e, se ela mudou, publica `world.version.changed`. O diário guarda o comando, e o replay o refaz sem perguntar ao git.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    commit: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit que subiu.
    """
    date: Annotated[
        str,
        Field(
            pattern="^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2})$"
        ),
    ]
    """
    A data do commit, com o fuso.
    """
    pull_requests: Annotated[list[PullRequest] | None, Field(max_length=100)] = None
    """
    Os PRs mesclados desde a versão de antes, quando o supervisor os conhece.
    """


class Criterion(RootModel[str]):
    root: Annotated[str, Field(max_length=300, min_length=1)]


class EspecificacaoHistoria(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    id: Annotated[str, Field(pattern="^h[0-9]{1,2}$")]
    """
    O nome da história, que as tarefas do plano citam (`h1`).
    """
    title: Annotated[str, Field(max_length=120, min_length=1)]
    priority: Annotated[int, Field(ge=1, le=3)]
    """
    1 é indispensável; 3 pode ficar para depois.
    """
    criteria: Annotated[list[Criterion], Field(max_length=8, min_length=1)]
    """
    Os critérios de aceite, na forma "QUANDO isto, O SISTEMA DEVE aquilo".
    """


class OutOfScopeItem(RootModel[str]):
    root: Annotated[str, Field(max_length=300, min_length=1)]


class OpenItem(RootModel[str]):
    root: Annotated[str, Field(max_length=300, min_length=1)]


class DataEspecificacaoV1(BaseModel):
    """
    A especificação de um projeto (o M37, ADR-0108): o quê e o porquê, antes do como. Sai da reunião de abertura e das respostas do proprietário; o publicador a grava em `docs/projetos/<projeto>/especificacao.yaml`, ao lado do requisito, e o plano cobre cada história dela.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.data.especificacao.v1"]
    project: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    objective: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    Para quê, e como saber que deu certo.
    """
    stories: Annotated[list[EspecificacaoHistoria], Field(max_length=12, min_length=1)]
    """
    As histórias, da mais importante para a menos.
    """
    out_of_scope: Annotated[list[OutOfScopeItem] | None, Field(max_length=12)] = None
    """
    O que fica de fora.
    """
    open: Annotated[list[OpenItem] | None, Field(max_length=12)] = None
    """
    O que ficou sem resposta, e o que se assume no lugar.
    """


class DataFichaDecisionV1(BaseModel):
    """
    O andar da decisão do gerente (o M35, ADR-0106, decisão 5): o modelo que decide os assuntos de um projeto. Sem o campo, a mente não os decide.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    model: Annotated[str, Field(max_length=100, min_length=1)]
    effort: Annotated[str | None, Field(pattern="^[a-z]{1,16}$")] = None


class DataFichaMindV1(BaseModel):
    """
    A mente padrão: o modelo da conversa e das decisões. O mundo pode trocar.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    model: Annotated[str, Field(max_length=100, min_length=1)]
    effort: Annotated[str | None, Field(pattern="^[a-z]{1,16}$")] = None
    """
    O esforço do modelo (`low`, `medium`, `high`, `xhigh` ou `max`).
    """
    memory: bool | None = None
    """
    A memória do escritório e a revisão da manhã (ADR-0060).
    """
    decision: Annotated[DataFichaDecisionV1 | None, Field(title="DataFichaDecisionV1")] = None
    """
    O andar da decisão do gerente (o M35, ADR-0106, decisão 5): o modelo que decide os assuntos de um projeto. Sem o campo, a mente não os decide.
    """


class DataFichaHandsPlanV1(BaseModel):
    """
    O perfil de planejar (o M38, ADR-0110): o modelo e o esforço das mãos no desenho, no plano de um projeto e no pedido que voltou sozinho além da conta. O sistema é o mesmo. Sem um dos campos, o do perfil de executar.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    model: Annotated[str | None, Field(max_length=100, min_length=1)] = None
    effort: Annotated[str | None, Field(pattern="^[a-z]{1,16}$")] = None
    """
    O esforço do modelo (`low`, `medium`, `high`, `xhigh` ou `max`).
    """


class DataFichaHandsV1(BaseModel):
    """
    As mãos padrão: o sistema que programa os pedidos e o perfil de executar, com o modelo e o esforço (ADR-0093, decisão 18; o M38, ADR-0110). Sem o modelo, o da mente; sem o esforço, o da mente. O perfil de planejar (`plan`) vale no desenho, no plano e no conserto que sobe.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    system: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,31}$")]
    """
    O harness (`api`, `claude_code`, `codex` ou `antigravity`).
    """
    model: Annotated[str | None, Field(max_length=100, min_length=1)] = None
    effort: Annotated[str | None, Field(pattern="^[a-z]{1,16}$")] = None
    """
    O esforço das mãos no perfil de executar (`low`, `medium`, `high`, `xhigh` ou `max`). Sem ele, o da mente.
    """
    plan: Annotated[DataFichaHandsPlanV1 | None, Field(title="DataFichaHandsPlanV1")] = None
    """
    O perfil de planejar (o M38, ADR-0110): o modelo e o esforço das mãos no desenho, no plano de um projeto e no pedido que voltou sozinho além da conta. O sistema é o mesmo. Sem um dos campos, o do perfil de executar.
    """


class DataFichaHourV1(RootModel[str]):
    root: Annotated[str, Field(pattern="^([01][0-9]|2[0-4]):[0-5][0-9]$", title="DataFichaHourV1")]


class DataFichaOnCallV1(BaseModel):
    """
    O acordo de convocação próprio (a parte 5 do M25), por cima do padrão do cenário.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    enabled: bool | None = None
    on_manager_enter: bool | None = None
    """
    Vem sozinho quando o gerente entra fora do expediente.
    """
    window: Annotated[list[DataFichaHourV1] | None, Field(max_length=2, min_length=2)] = None
    """
    As horas do dia em que a convocação vale.
    """
    arrive_minutes: Annotated[int | None, Field(ge=0, le=120)] = None
    max_hours: Annotated[int | None, Field(ge=1, le=24)] = None


class HumanItem(RootModel[str]):
    root: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,63}$")]


class LlmItem(RootModel[str]):
    root: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,63}$")]


class ScriptItem(RootModel[str]):
    root: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,63}$")]


class DataFichaPermissionsV1(BaseModel):
    """
    O que cada tipo de controlador pode propor no corpo desta pessoa (o M34, ADR-0105, decisão 3): `papel` são as ações do papel dela no gênero, `todos` as de qualquer papel, e um nome soma aquela ação. Sem este campo, os três tipos têm as do papel; com ele, o tipo que não está aqui não propõe nenhuma ação. O `replay` pode a união. Andar, esperar e falar são do corpo e sempre valem.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    human: Annotated[list[HumanItem] | None, Field(max_length=64)] = None
    """
    Quem entra pela tela.
    """
    llm: Annotated[list[LlmItem] | None, Field(max_length=64)] = None
    """
    A mente, com um modelo.
    """
    script: Annotated[list[ScriptItem] | None, Field(max_length=64)] = None
    """
    O script, sem modelo.
    """


class AloneItem(RootModel[str]):
    root: Annotated[str, Field(max_length=200, min_length=1)]


class PhoneItem(RootModel[str]):
    root: Annotated[str, Field(max_length=200, min_length=1)]


class NeverItem(RootModel[str]):
    root: Annotated[str, Field(max_length=200, min_length=1)]


class DataFichaAuthorityV1(BaseModel):
    """
    A alçada (o plano macro da v0.5, §7; o M34, ADR-0105, decisão 5): o que a pessoa decide sozinha, o que leva ao proprietário pelo telefone e o que nunca faz, em frases. Vai inteira para as instruções da mente; o kernel faz valer a parte que é ação, pelas permissões do `llm`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    alone: Annotated[list[AloneItem] | None, Field(max_length=20)] = None
    """
    Decide sozinho.
    """
    phone: Annotated[list[PhoneItem] | None, Field(max_length=20)] = None
    """
    Pergunta ao proprietário, pelo telefone.
    """
    never: Annotated[list[NeverItem] | None, Field(max_length=20)] = None
    """
    Nunca.
    """


class Function(RootModel[str]):
    root: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,31}$")]


class DataFichaSessionLimitsV1(BaseModel):
    """
    Os tetos de uma sessão das mãos (ADR-0089, decisão 8). O arquivo do mundo pode trocar as voltas por cima (`hands_turns`).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    turns: Annotated[int | None, Field(ge=1, le=1000)] = None
    """
    As voltas.
    """
    usd: Annotated[float | None, Field(gt=0.0, le=100.0)] = None
    """
    O custo estimado pelo harness, em dólares.
    """
    minutes: Annotated[int | None, Field(ge=1, le=600)] = None
    """
    O relógio, em minutos.
    """


class DataFichaHandQuotaV1(BaseModel):
    """
    As cotas da mão levantada (ADR-0098, decisão 7).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    per_hour: Annotated[int | None, Field(ge=0, le=100)] = None
    """
    Por hora.
    """
    per_day: Annotated[int | None, Field(ge=0, le=100)] = None
    """
    Por dia.
    """


class DataFichaTicketLimitsV1(BaseModel):
    """
    Os freios de um pedido do dev (ADR-0103).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    sessions: Annotated[int | None, Field(ge=1, le=100)] = None
    """
    As sessões por pedido.
    """
    reflections: Annotated[int | None, Field(ge=0, le=100)] = None
    """
    As reflexões por pedido, antes de o kernel estacionar.
    """


class DataFichaLimitsV1(BaseModel):
    """
    Os limites da pessoa (o M34, ADR-0105): o que a ficha não diz é o padrão do gênero. O teto de gasto é do mundo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    session: Annotated[DataFichaSessionLimitsV1 | None, Field(title="DataFichaSessionLimitsV1")] = (
        None
    )
    """
    Os tetos de uma sessão das mãos (ADR-0089, decisão 8). O arquivo do mundo pode trocar as voltas por cima (`hands_turns`).
    """
    hands: Annotated[DataFichaHandQuotaV1 | None, Field(title="DataFichaHandQuotaV1")] = None
    """
    As cotas da mão levantada (ADR-0098, decisão 7).
    """
    tickets: Annotated[DataFichaTicketLimitsV1 | None, Field(title="DataFichaTicketLimitsV1")] = (
        None
    )
    """
    Os freios de um pedido do dev (ADR-0103).
    """


class DataFichaV1(BaseModel):
    """
    A ficha de uma pessoa do mundo (o M34, ADR-0105): um dado só, feito à mão, num arquivo por pessoa no cenário (`cartridges/<cenário>/fichas/<id>.yaml`). Diz quem ela é (o nome, o artigo e o cartão), o papel dela no gênero, a mente e as mãos padrão e o acordo de convocação. O mundo pode pôr outra mente ou outras mãos por cima. As fichas entram na constituição: o dev não muda a própria ficha nem a de outro.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.data.ficha.v1"]
    id: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,31}$")]
    """
    O id do avatar, o mesmo do nome do arquivo.
    """
    name: Annotated[str, Field(max_length=40, min_length=1)]
    """
    O nome que a tela, o PR e o telefone mostram.
    """
    article: Literal["o", "a"] | None = "o"
    """
    O artigo do nome nas falas ("o pedido 3 é da Lívia").
    """
    role: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,31}$")]
    """
    O papel da pessoa no gênero do cartucho (no escritório: `dev`, `gerente` ou `vigia`).
    """
    order: Annotated[int | None, Field(ge=1, le=999)] = None
    """
    A ordem da pessoa nas listas da tela, como o "Para quem" da prancheta. Sem ela, depois das que têm, pelo id.
    """
    card: Annotated[str | None, Field(max_length=2000, min_length=1)] = None
    """
    O cartão de identidade, em Markdown: quem a pessoa é, como a mente a recebe. Sem ele, ninguém com modelo a assume.
    """
    mind: Annotated[DataFichaMindV1 | None, Field(title="DataFichaMindV1")] = None
    """
    A mente padrão: o modelo da conversa e das decisões. O mundo pode trocar.
    """
    hands: Annotated[DataFichaHandsV1 | None, Field(title="DataFichaHandsV1")] = None
    """
    As mãos padrão: o sistema que programa os pedidos e o perfil de executar, com o modelo e o esforço (ADR-0093, decisão 18; o M38, ADR-0110). Sem o modelo, o da mente; sem o esforço, o da mente. O perfil de planejar (`plan`) vale no desenho, no plano e no conserto que sobe.
    """
    on_call: Annotated[DataFichaOnCallV1 | None, Field(title="DataFichaOnCallV1")] = None
    """
    O acordo de convocação próprio (a parte 5 do M25), por cima do padrão do cenário.
    """
    permissions: Annotated[DataFichaPermissionsV1 | None, Field(title="DataFichaPermissionsV1")] = (
        None
    )
    """
    O que cada tipo de controlador pode propor no corpo desta pessoa (o M34, ADR-0105, decisão 3): `papel` são as ações do papel dela no gênero, `todos` as de qualquer papel, e um nome soma aquela ação. Sem este campo, os três tipos têm as do papel; com ele, o tipo que não está aqui não propõe nenhuma ação. O `replay` pode a união. Andar, esperar e falar são do corpo e sempre valem.
    """
    authority: Annotated[DataFichaAuthorityV1 | None, Field(title="DataFichaAuthorityV1")] = None
    """
    A alçada (o plano macro da v0.5, §7; o M34, ADR-0105, decisão 5): o que a pessoa decide sozinha, o que leva ao proprietário pelo telefone e o que nunca faz, em frases. Vai inteira para as instruções da mente; o kernel faz valer a parte que é ação, pelas permissões do `llm`.
    """
    functions: Annotated[list[Function] | None, Field(max_length=8)] = None
    """
    Os papéis na equipe (o M34, ADR-0105, decisão 6): nomes do catálogo das funções do gênero (no escritório, `planejar`, `programar`, `testar` e `tela`). O texto de cada uma entra nas instruções da sessão de quem a tem. Sem este campo, nenhuma além das instruções de sempre.
    """
    limits: Annotated[DataFichaLimitsV1 | None, Field(title="DataFichaLimitsV1")] = None
    """
    Os limites da pessoa (o M34, ADR-0105): o que a ficha não diz é o padrão do gênero. O teto de gasto é do mundo.
    """


class PlanoHomologation(BaseModel):
    """
    O mundo que a homologação sobe para o proprietário testar, quando o projeto tem um dele (ADR-0109). Sem o campo, o demo do escritório. Os testes da tela do escritório rodam sempre.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    world: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    """
    O nome do arquivo em `config/worlds/`, sem o `.yaml`. Até ele entrar no ramo, sobe o demo do escritório; com todos os pedidos dentro, a falta dele reprova a ponta.
    """
    tests: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    O grupo de testes da tela do projeto: o `apps/ui/e2e/<tests>.spec.ts`, com o mesmo nome no `playwright.config.ts`.
    """


class Depend(RootModel[str]):
    root: Annotated[str, Field(max_length=40, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]


class ClearanceItem(RootModel[str]):
    root: Annotated[str, Field(max_length=200, pattern="^[A-Za-z0-9_.][A-Za-z0-9_./*-]*$")]
    """
    Um caminho do repositório, relativo à raiz; o `*` vale como no glob.
    """


class Story(RootModel[str]):
    root: Annotated[str, Field(pattern="^h[0-9]{1,2}$")]


class PlanoItem(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    id: Annotated[str, Field(max_length=40, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    """
    O nome do item dentro do plano, para as dependências (`tela-ficha`).
    """
    title: Annotated[str, Field(max_length=80, min_length=1)]
    description: Annotated[str | None, Field(max_length=1000)] = None
    acceptance: Annotated[str, Field(max_length=500, min_length=1)]
    """
    Quando o pedido está pronto: o que o gerente confere no aceite.
    """
    size: Literal["P", "M", "G"]
    function: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Quem pega: uma função do catálogo do gênero (`planejar`, `programar`, `testar`, `tela`).
    """
    depends: Annotated[list[Depend] | None, Field(max_length=30)] = None
    """
    Os itens anteriores do plano que precisam estar aceitos antes. Só os anteriores: o plano não tem ciclo.
    """
    clearance: Annotated[list[ClearanceItem] | None, Field(max_length=20)] = None
    """
    Os caminhos da segunda classe da constituição ("só com alçada") que o pedido pode tocar. A aprovação do plano vale como o ok de antemão do proprietário.
    """
    phase: Annotated[str | None, Field(max_length=60, min_length=1)] = None
    """
    A fase do plano em que a tarefa entra (o M37), para a tela agrupar.
    """
    stories: Annotated[list[Story] | None, Field(max_length=12, min_length=1)] = None
    """
    As histórias da especificação que a tarefa atende (o M37). Com uma especificação, o plano cobre todas.
    """


class DataPlanoV1(BaseModel):
    """
    O plano de um projeto (o M35, ADR-0106): os pedidos em ordem, com o aceite, o tamanho, a função de quem pega, as dependências e os caminhos da segunda classe da constituição que o pedido pode tocar. Quem planeja entrega o arquivo `docs/projetos/<projeto>/plano.yaml` no ramo do projeto; aprovado, cada item vira um pedido no quadro, na ordem do arquivo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.data.plano.v1"]
    project: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto do plano: o id da entidade no quadro (`projeto-<nome>`).
    """
    summary: Annotated[str | None, Field(max_length=1000)] = None
    """
    O plano em poucas linhas, para a tela e para o telefone.
    """
    homologation: Annotated[PlanoHomologation | None, Field(title="PlanoHomologation")] = None
    """
    O mundo que a homologação sobe para o proprietário testar, quando o projeto tem um dele (ADR-0109). Sem o campo, o demo do escritório. Os testes da tela do escritório rodam sempre.
    """
    tickets: Annotated[list[PlanoItem], Field(max_length=30, min_length=1)]
    """
    Os pedidos, na ordem em que nascem no quadro.
    """


class EnvelopeV1(BaseModel):
    """
    Envelope CloudEvents 1.0 com as extensões do Campsverso (contratos §5; ADR-0012, ADR-0013, ADR-0031). Os nomes dos atributos seguem o CloudEvents: minúsculas sem separador (ADR-0030).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    specversion: Literal["1.0"]
    id: Annotated[
        str,
        Field(
            pattern="^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
            title="Uuid7",
        ),
    ]
    """
    UUID versão 7 (RFC 9562), ordenável por tempo.
    """
    source: Annotated[str, Field(max_length=256, min_length=1)]
    type: Annotated[str, Field(pattern="^campsverso\\.[a-z0-9_]+(\\.[a-z0-9_]+)+\\.v[0-9]+$")]
    time: AwareDatetime
    subject: Annotated[str | None, Field(max_length=256)] = None
    datacontenttype: Literal["application/json"]
    dataschema: Annotated[
        str,
        Field(pattern="^contracts://(events|commands)/[a-z0-9_]+/[a-z0-9_.]+\\.v[0-9]+$"),
    ]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    cartridge: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$")]
    tick: Annotated[int | None, Field(ge=0)] = None
    simtime: AwareDatetime | None = None
    seq: Annotated[int, Field(ge=0)]
    actor: Annotated[str | None, Field(max_length=128)] = None
    controller: Annotated[
        Literal["human", "script", "replay", "llm", "mcp", "supervised"] | None,
        Field(title="ControllerType"),
    ] = None
    controllerid: Annotated[str | None, Field(max_length=128)] = None
    causationid: Annotated[
        str | None,
        Field(
            pattern="^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
            title="Uuid7",
        ),
    ] = None
    """
    UUID versão 7 (RFC 9562), ordenável por tempo.
    """
    correlationid: Annotated[
        str | None,
        Field(
            pattern="^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
            title="Uuid7",
        ),
    ] = None
    """
    UUID versão 7 (RFC 9562), ordenável por tempo.
    """
    provenance: Literal["simulated", "real", "staged"]
    visibility: Literal["world", "agent", "observer", "internal"]
    traceparent: Annotated[str | None, Field(max_length=128)] = None
    data: dict[str, Any]


class ActionAcceptedV1(BaseModel):
    """
    Ação validada e agendada; applied_tick permite o replay exato.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    params: dict[str, Any]
    applied_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    duration_ticks: Annotated[int, Field(ge=0)]
    """
    Duração prevista.
    """
    replaces: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    Ação em andamento cancelada por esta.
    """
    interrupt: Annotated[Literal["never", "cancel", "partial"] | None, Field(title="Interrupt")] = (
        None
    )
    """
    O que um comando novo do mesmo controlador faz com esta ação em andamento (ADR-0052).
    """
    intent: Annotated[str | None, Field(max_length=500, min_length=1)] = None
    """
    A intenção declarada na proposta (cmd.action.propose), copiada pelo kernel; a tela e a linha do tempo a mostram (ADR-0059).
    """


class ObservableChange(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    property: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    before: Annotated[str | float | bool | None, Field(title="Scalar")]
    after: Annotated[str | float | bool | None, Field(title="Scalar")]


class ActionCompletedV1(BaseModel):
    """
    Ação concluída; observable é só um resumo legível.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    params: dict[str, Any]
    duration_ticks: Annotated[int, Field(ge=0)]
    """
    Duração real.
    """
    observable: list[ObservableChange] | None = None


class RuleApplied(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    rule: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    hidden: bool
    multiplier: float | None = None


class ActionEffectsExplainedV1(BaseModel):
    """
    Regras, inclusive ocultas, que contribuíram para o resultado de uma ação.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    rules_applied: Annotated[list[RuleApplied], Field(min_length=1)]


class ActionFailedV1(BaseModel):
    """
    Ação iniciada que não chegou ao fim.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: cancelled, fainted, blocked, precondition_lost.
    """
    elapsed_ticks: Annotated[int | None, Field(ge=0)] = None
    """
    Quantos ticks a ação durou antes de parar (ADR-0052).
    """


class ActionRejectedV1(BaseModel):
    """
    Ação recusada, com motivo legível por máquina.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    params: dict[str, Any]
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: not_in_control, not_adjacent, missing_item, closed, not_ripe.
    """
    detail: Annotated[str | None, Field(max_length=500, min_length=1)] = None


class AvatarDecisionRequestedV1(BaseModel):
    """
    O avatar está ocioso; o controlador com a posse responde com cmd.action.propose e o mesmo correlationid.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    reason: Literal[
        "session_started",
        "possessed",
        "action_completed",
        "action_rejected",
        "action_interrupted",
        "phase_changed",
        "need_threshold",
        "woke_up",
    ]
    controller: ControllerRef
    """
    Quem deve responder.
    """
    needs: dict[str, NeedsAdditionalProperty]
    """
    Valores exatos no momento do pedido.
    """
    position: Position
    """
    Onde o avatar está. Quem foi chamado de fora do mundo (`woke_up`, sem ter entrado; ADR-0106) vem com a porta por onde entra, e só pode propor uma ação à distância.
    """


class AvatarEnteredV1(BaseModel):
    """
    O avatar entrou no mundo (ADR-0072): um avatar declarado fora dele, como o ajudante que chega para trabalhar, aparece numa posição e passa a receber pedidos de decisão.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    position: Position
    """
    Onde ele aparece.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Por que entrou, nos termos do cartucho (ex.: `work_day`).
    """


class AvatarFaintedV1(BaseModel):
    """
    O avatar desmaiou: acordado às 02:00 ou sem energia (ADR-0014).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    reason: Literal["late_night", "exhausted"]
    position: Position


class AvatarLeftV1(BaseModel):
    """
    O avatar saiu do mundo (ADR-0072): some do mapa, a ação em andamento é cancelada, as necessidades param, e ele não recebe pedidos de decisão até entrar de novo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    position: Position | None = None
    """
    De onde ele saiu.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Por que saiu, nos termos do cartucho (ex.: `end_of_day`, `dismissed`).
    """


class AvatarPossessedV1(BaseModel):
    """
    Posse do avatar assumida por um controlador.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    previous_controller: ControllerRef | None = None
    """
    Ausente na abertura da sessão.
    """
    controller: ControllerRef
    by: Annotated[str, Field(max_length=128, min_length=1, title="Actor")]
    """
    Quem causou: human/operator, script/farmer-v1, system/kernel.
    """


class AvatarReleasedV1(BaseModel):
    """
    Posse devolvida ao controlador padrão do cartucho.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    previous_controller: ControllerRef
    controller: ControllerRef
    by: Annotated[str, Field(max_length=128, min_length=1, title="Actor")]
    """
    Quem causou: human/operator, script/farmer-v1, system/kernel.
    """


class AvatarSleepEndedV1(BaseModel):
    """
    O avatar acordou (ADR-0014). Substituído pelo v2, sem produtor desde o M2 (ADR-0042).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    cause: Literal["bed", "faint"]
    energy: Annotated[float, Field(ge=0.0, le=100.0)]


class AvatarSleepEndedV2(BaseModel):
    """
    O avatar acordou (ADR-0014, ADR-0041, ADR-0042).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    cause: Literal["voluntary", "faint"]
    """
    voluntary: o controlador mandou dormir; faint: desmaio.
    """
    bed_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Cama ou entidade análoga usada no sono. Ausente quando o avatar dormiu onde estava.
    """
    energy: Annotated[float, Field(ge=0.0, le=100.0)]


class AvatarSleepStartedV1(BaseModel):
    """
    O avatar dormiu na cama ou desmaiou (ADR-0014). Substituído pelo v2, sem produtor desde o M2 (ADR-0042).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    cause: Literal["bed", "faint"]
    position: Position
    wake_at_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """


class AvatarSleepStartedV2(BaseModel):
    """
    O avatar dormiu por escolha, na cama ou onde estava, ou desmaiou (ADR-0014, ADR-0041, ADR-0042).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    cause: Literal["voluntary", "faint"]
    """
    voluntary: o controlador mandou dormir; faint: desmaio.
    """
    bed_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Cama ou entidade análoga usada no sono. Ausente quando o avatar dorme onde está.
    """
    position: Position
    wake_at_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """


class AvatarSpokeV1(BaseModel):
    """
    O avatar falou (ADR-0078): a ação `say` do kernel, com o texto inteiro. A tela mostra um balão e a linha do tempo guarda a fala; quem está perto ouve. É como o gerente, que o humano assume, conversa com o dev do escritório.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    text: Annotated[str, Field(max_length=280, min_length=1)]
    """
    O que o avatar disse, sem reescrever.
    """
    listener_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Com quem ele falou (o parâmetro `to` da ação); sem o campo, falou para quem estiver perto.
    """
    position: Position | None = None
    """
    Onde ele estava ao falar.
    """


class Part(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    name: Annotated[str, Field(pattern="^[a-z][a-z0-9_]{0,31}$")]
    text: Annotated[str, Field(max_length=60000, min_length=1)]


class CognitionInstructionsPublishedV1(BaseModel):
    """
    As instruções que a mente de um avatar dá ao modelo, como ela as montou (o M34, ADR-0105, decisão 7): o cartão, as notas e as instruções de cada conversa, com o hash do todo. A mente publica ao subir; o gateway guarda a última de cada avatar e a mostra na ficha. Nunca leva a regra oculta (princípio 5), porque ela nunca está nas instruções.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O avatar desta mente.
    """
    parts: Annotated[list[Part], Field(max_length=8, min_length=1)]
    """
    Uma parte por conversa da mente, na ordem dela: no dev, a sessão no nosso harness (`sessao`), a sessão pelas mãos de fora (`maos`) a conversa na sala (`conversa`) e a fala nas reuniões, com a especificação (`reuniao`); no gerente, a mesa da mão levantada (`mesa`), o andar da decisão (`decisao`) e as reuniões (`reuniao`).
    """
    sha256: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
    """
    O sha256 das partes, cada uma como `nome` e texto, em ordem.
    """


class EconomyLaborDismissedV1(BaseModel):
    """
    Quem contratou dispensou o ajudante antes do fim (ADR-0072): ele vai embora, e os dias pagos não voltam.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    helper: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    employer: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    days_left: Annotated[int, Field(ge=0)]
    """
    Os dias pagos que ficaram sem trabalho.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class EconomyLaborEndedV1(BaseModel):
    """
    O contrato do ajudante terminou (ADR-0072): ele trabalhou o último dia pago e volta a ficar livre no quadro.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    helper: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    employer: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class EconomyLaborHiredV1(BaseModel):
    """
    Alguém contratou um ajudante no quadro (ADR-0072): por `days` dias, pago adiantado; ele chega na manhã de `first_day`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    helper: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O ajudante: um avatar.
    """
    employer: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem contratou: o avatar.
    """
    days: Annotated[int, Field(ge=1)]
    """
    Os dias contratados.
    """
    wage: Annotated[int, Field(ge=0)]
    """
    A diária, em moedas.
    """
    total: Annotated[int, Field(ge=0)]
    """
    O que se pagou na hora: a diária vezes os dias.
    """
    first_day: Annotated[int, Field(ge=1, title="Day")]
    """
    O primeiro dia de trabalho.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class EconomyOrderAcceptedV1(BaseModel):
    """
    Alguém aceitou um pedido do quadro (ADR-0069): o pedido fica com ele até a entrega ou o prazo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    order_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    taker: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem aceitou: o avatar.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class EconomyOrderDeliveredV1(BaseModel):
    """
    Um pedido aceito foi entregue no prazo e pago na hora (ADR-0069).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    order_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    client: Annotated[str, Field(max_length=64, min_length=1)]
    """
    Quem pediu, como aparece no quadro (Dona Cida, a padaria da praça).
    """
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    reward: Annotated[int, Field(ge=1)]
    """
    O pagamento total, em moedas, na entrega.
    """
    taker: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem entregou e recebeu.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class EconomyOrderExpiredV1(BaseModel):
    """
    O prazo de um pedido passou e ele saiu do quadro (ADR-0069). Com `taker`, era um pedido aceito e não entregue.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    order_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    client: Annotated[str, Field(max_length=64, min_length=1)]
    """
    Quem pediu, como aparece no quadro (Dona Cida, a padaria da praça).
    """
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    due_day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    taker: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Quem tinha aceitado, se alguém tinha.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class EconomyOrderPostedV1(BaseModel):
    """
    Um pedido novo apareceu num quadro de encomendas (ADR-0069): quem pede, o quê, quanto, até quando e quanto paga. O pedido é uma entidade dentro do quadro.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    order_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    board_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O quadro em que o pedido apareceu.
    """
    client: Annotated[str, Field(max_length=64, min_length=1)]
    """
    Quem pediu, como aparece no quadro (Dona Cida, a padaria da praça).
    """
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    reward: Annotated[int, Field(ge=1)]
    """
    O pagamento total, em moedas, na entrega.
    """
    posted_day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    due_day: Annotated[int, Field(ge=1, title="Day")]
    """
    O último dia para entregar.
    """


class PaidItem(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    unit_price: Annotated[int, Field(ge=0)]


class FarmBuyerPaidV1(BaseModel):
    """
    Pagamento das vendas às 06:00, com o preço de cada item.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    container_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    items: Annotated[list[PaidItem], Field(min_length=1)]
    total: Annotated[int, Field(ge=0)]
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class FarmCropEatenV1(BaseModel):
    """
    Uma planta madura amanheceu comida por um bicho, e o canteiro ficou vazio (ADR-0067). O efeito é visível; por que este canteiro e não outro, não.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    plot_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    crop: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Quem comeu, como se vê no canteiro: corvo…
    """


class FarmCropKnockedDownV1(BaseModel):
    """
    Uma planta madura foi derrubada pela tempestade da noite, e o canteiro ficou vazio (ADR-0069). A tempestade vem na previsão da véspera.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    plot_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    crop: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """


class FarmCropMaturedV1(BaseModel):
    """
    Planta madura; days é a evidência observável da regra oculta (bíblia §13).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    plot_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    crop: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    planted_day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    days: Annotated[int, Field(ge=1)]
    """
    Dias entre o plantio e a maturidade.
    """


class FarmCropWitheredV1(BaseModel):
    """
    Planta murchou por falta de água ou, madura, porque ninguém a colheu.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    plot_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    crop: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    dry_days: Annotated[int, Field(ge=0)]
    """
    Viradas seguidas sem rega; 0 quando a planta madura murchou porque ninguém a colheu (ADR-0062).
    """


class KnowledgeAskedV1(BaseModel):
    """
    Alguém perguntou ao FOS 9000, e a resposta saiu (o M36, ADR-0107): quem, quantas fontes e o custo, para o `make medida` e a tela. O texto da pergunta não vai: fica só no registro da organização. O custo de cada chamada de modelo sai nos `llm.call.*`, que a guarda soma. A visibilidade é observer: nenhuma mente o lê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    who: Annotated[str, Field(max_length=80, pattern="^[a-z0-9][a-z0-9._/-]*$")]
    """
    O login da pessoa ou o id do dev.
    """
    by: Literal["person", "dev"]
    outcome: Literal["answered", "not_found", "failed", "capped"]
    sources: Annotated[int, Field(ge=0)]
    """
    Quantas fontes a resposta cita.
    """
    hidden: Annotated[int | None, Field(ge=0)] = None
    """
    Quantos itens casaram e quem perguntou não podia ver.
    """
    usd: Annotated[float, Field(ge=0.0)]
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido em que o dev trabalhava.
    """
    ms: Annotated[int | None, Field(ge=0)] = None


class Advisor(BaseModel):
    """
    O conselheiro que o provedor consultou dentro da chamada (ADR-0074): o modelo, quantas vezes, os tokens dele e o custo na tarifa dele, que já está no cost_usd.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    model: Annotated[str, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")]
    calls: Annotated[int, Field(ge=1)]
    usage: LlmUsage
    cost_usd: Annotated[float, Field(ge=0.0)]


ProviderToolsAdditionalProperty = TypeAliasType(
    "ProviderToolsAdditionalProperty", Annotated[int, Field(ge=1)]
)


class LlmCallCompletedV1(BaseModel):
    """
    Uma chamada de modelo terminou (ADR-0058): quem chamou, qual modelo, tokens, custo e latência. Nunca leva o prompt nem a resposta. Publicado pelo decorador da porta, não pelo adaptador.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    controller: ControllerRef
    """
    Quem fez a chamada.
    """
    purpose: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Para que a chamada serviu: decision, reflection, probe…
    """
    avatar_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O avatar em nome de quem se decidiu, quando houver.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido do escritório em que a mente trabalhava (ADR-0080): a guarda soma o gasto por pedido.
    """
    project_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O projeto em nome de quem se chamou, sem um pedido (o M37, ADR-0108): uma reunião ou a especificação. A guarda soma o gasto ao projeto.
    """
    provider: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O provedor do adaptador: anthropic, openrouter…
    """
    model: Annotated[str, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")]
    prompt_sha256: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
    """
    Hash do pedido canônico: identifica a chamada e a linha da fita, sem levar o prompt.
    """
    latency_ms: Annotated[int, Field(ge=0)]
    request_id: Annotated[str | None, Field(max_length=128)] = None
    """
    O id do pedido no provedor, para suporte.
    """
    response_model: Annotated[str | None, Field(max_length=128, min_length=1)] = None
    """
    O id do modelo que a resposta disse ser (ADR-0074), que pode ser mais exato que o pedido.
    """
    served_by: Annotated[str | None, Field(max_length=128, min_length=1)] = None
    """
    Quem atendeu de fato, quando o provedor é um roteador: o provedor que a OpenRouter usou (ADR-0074).
    """
    attempts: Annotated[int | None, Field(ge=2)] = None
    """
    Quantas tentativas o adaptador fez até a resposta, quando repetiu a chamada (um 429, um 5xx, uma falha de rede); sem o campo, foi a primeira (ADR-0074, decisão 28).
    """
    fallback: Literal[True] | None = None
    """
    O provedor flex se esgotou num erro passageiro e o provedor normal do mesmo modelo respondeu, pelo preço dele; sem o campo, respondeu a rota da corrida (ADR-0074, decisão 31).
    """
    usage: LlmUsage
    cost_usd: Annotated[float, Field(ge=0.0)]
    """
    Custo nominal pela tabela de preços do ambiente, ou o que o provedor disse ter cobrado, quando diz (a OpenRouter); com conselheiro, o total.
    """
    advisor: Advisor | None = None
    """
    O conselheiro que o provedor consultou dentro da chamada (ADR-0074): o modelo, quantas vezes, os tokens dele e o custo na tarifa dele, que já está no cost_usd.
    """
    charged: bool
    """
    Falso quando a resposta veio da fita: ninguém pagou, e a guarda não conta.
    """
    stop_reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Como o modelo parou: end_turn, tool_use, max_tokens, refusal…
    """
    effort: Literal["low", "medium", "high", "xhigh", "max"] | None = None
    harness: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Quem chamou o modelo, quando não foi a nossa porta de modelo (ADR-0089): o harness de fora que trabalhou pelo dev, como claude_code, pela porta das mãos. Sem o campo, a chamada foi nossa.
    """
    provider_tools: Annotated[
        dict[str, ProviderToolsAdditionalProperty] | None,
        Field(max_length=32, min_length=1),
    ] = None
    """
    As ferramentas do provedor que a resposta declarou ter usado, do nome à contagem, só as acima de zero (ADR-0095, decisão 3): as pesquisas na web, as páginas lidas, o código rodado no laboratório. Sem preço por enquanto. Numa chamada das mãos, com nenhuma permitida, o campo quer dizer que a alfândega da porta falhou, e a sessão para. Sem o campo, nenhuma.
    """


class LlmCallFailedV1(BaseModel):
    """
    Uma chamada de modelo falhou (ADR-0058): o erro classificado, se vale repetir, e a latência até a falha.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    controller: ControllerRef
    """
    Quem fez a chamada.
    """
    purpose: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Para que a chamada serviu: decision, reflection, probe…
    """
    avatar_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O avatar em nome de quem se decidiu, quando houver.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido do escritório em que a mente trabalhava, como no llm.call.completed.v1 (ADR-0080).
    """
    provider: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O provedor do adaptador: anthropic, openrouter…
    """
    model: Annotated[str, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")]
    prompt_sha256: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
    """
    Hash do pedido canônico: identifica a chamada e a linha da fita, sem levar o prompt.
    """
    latency_ms: Annotated[int, Field(ge=0)]
    error: Literal[
        "rate_limit",
        "timeout",
        "connection",
        "auth",
        "bad_request",
        "server",
        "cassette_miss",
    ]
    message: Annotated[str, Field(max_length=1000)]
    retryable: bool
    credit: bool | None = None
    """
    Verdadeiro quando a conta do laboratório ficou sem crédito ou bateu num teto de gasto dela (ADR-0112): repetir não adianta, e alguém tem de pôr crédito. Sem o campo, a falha é outra.
    """


class MemoryBeliefFormedV1(BaseModel):
    """
    Uma crença nova (ADR-0060; contratos §8.4): o que o agente passou a acreditar, com quanta confiança, por que evidências e de que origem.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O avatar cuja memória é esta.
    """
    belief_id: Annotated[
        str,
        Field(max_length=64, pattern="^bel-[0-9a-z]+(-[0-9a-z]+)*$", title="BeliefId"),
    ]
    """
    Id de uma crença do agente (ADR-0060): bel-0001.
    """
    statement: Annotated[str, Field(max_length=500, min_length=1)]
    """
    A crença, em uma frase.
    """
    confidence: Annotated[float, Field(ge=0.0, le=1.0, title="Confidence")]
    """
    Quanto o agente acredita, de 0 a 1 (ADR-0060).
    """
    evidence: Annotated[list[BeliefEvidenceItem], Field(max_length=20, title="BeliefEvidence")]
    """
    Evidências de uma crença: ticks e fatos de uma linha, do que o agente percebeu; nunca o `internal`.
    """
    source: BeliefSource
    reason: Annotated[str | None, Field(max_length=500, min_length=1)] = None
    """
    Por que a reflexão fez isso.
    """


class MemoryBeliefRetractedV1(BaseModel):
    """
    O agente abandonou uma crença (ADR-0060; contratos §8.4).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O avatar cuja memória é esta.
    """
    belief_id: Annotated[
        str,
        Field(max_length=64, pattern="^bel-[0-9a-z]+(-[0-9a-z]+)*$", title="BeliefId"),
    ]
    """
    Id de uma crença do agente (ADR-0060): bel-0001.
    """
    statement: Annotated[str, Field(max_length=500, min_length=1)]
    """
    A crença, em uma frase.
    """
    reason: Annotated[str | None, Field(max_length=500, min_length=1)] = None
    """
    Por que a reflexão fez isso.
    """


class Confidence1(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    before: Annotated[float, Field(ge=0.0, le=1.0, title="Confidence")]
    """
    Quanto o agente acredita, de 0 a 1 (ADR-0060).
    """
    after: Annotated[float, Field(ge=0.0, le=1.0, title="Confidence")]
    """
    Quanto o agente acredita, de 0 a 1 (ADR-0060).
    """


class MemoryBeliefUpdatedV1(BaseModel):
    """
    A confiança de uma crença mudou, ou o enunciado foi refinado (ADR-0060; contratos §8.4), com a evidência que pesou.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O avatar cuja memória é esta.
    """
    belief_id: Annotated[
        str,
        Field(max_length=64, pattern="^bel-[0-9a-z]+(-[0-9a-z]+)*$", title="BeliefId"),
    ]
    """
    Id de uma crença do agente (ADR-0060): bel-0001.
    """
    statement: Annotated[str, Field(max_length=500, min_length=1)]
    """
    A crença, em uma frase.
    """
    confidence: Confidence1
    evidence: Annotated[list[BeliefEvidenceItem], Field(max_length=20, title="BeliefEvidence")]
    """
    Evidências de uma crença: ticks e fatos de uma linha, do que o agente percebeu; nunca o `internal`.
    """
    source: BeliefSource
    reason: Annotated[str | None, Field(max_length=500, min_length=1)] = None
    """
    Por que a reflexão fez isso.
    """


class MemoryNotedV1(BaseModel):
    """
    O agente anotou algo no caderno (ADR-0060): o parâmetro `note` de uma ferramenta, com o tick do envelope. Publicado pela mente; é o que o operador vê no caderno.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O avatar cuja memória é esta.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    text: Annotated[str, Field(max_length=500, min_length=1)]


class Beliefs(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    formed: Annotated[int, Field(ge=0)]
    updated: Annotated[int, Field(ge=0)]
    retracted: Annotated[int, Field(ge=0)]
    total: Annotated[int, Field(ge=0)]


class Experiment(BaseModel):
    """
    O experimento que a reflexão propôs para o dia seguinte (ADR-0070).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    hypothesis: Annotated[str, Field(max_length=300, min_length=1)]
    test: Annotated[str, Field(max_length=300)]
    prediction: Annotated[str, Field(max_length=300)]


class MemoryReflectedV1(BaseModel):
    """
    A reflexão de um dia terminou (ADR-0060): o resumo, o plano para amanhã e quantas crenças foram formadas, atualizadas e retiradas. Nunca leva o prompt: só o hash do pedido.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O avatar cuja memória é esta.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    O dia refletido.
    """
    summary: Annotated[str, Field(max_length=2000, min_length=1)]
    plan: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    O que o agente pretende amanhã.
    """
    beliefs: Beliefs
    experiment: Experiment | None = None
    """
    O experimento que a reflexão propôs para o dia seguinte (ADR-0070).
    """
    experiment_result: Literal["cumpriu", "falhou", "inconclusivo"] | None = None
    """
    O veredito da reflexão sobre o experimento da noite anterior (ADR-0070).
    """
    prompt_sha256: Annotated[str | None, Field(pattern="^[0-9a-f]{64}$")] = None
    """
    Hash do pedido da reflexão, o mesmo do llm.call.completed.
    """
    days: Annotated[list[Day] | None, Field(max_length=31, min_length=1)] = None
    """
    Os dias revistos de uma vez, do mais antigo ao mais novo, quando a revisão cobre mais de um (a revisão da manhã do escritório, ADR-0080): a segunda revê a sexta. `day` é o mais novo deles.
    """


class OfficeHandAnsweredV1(BaseModel):
    """
    A mão do dev foi respondida (ADR-0098, decisão 6): pelo gerente na tela, ou pelo usuário no telefone, que o gerente leva. A resposta é a única coisa da linha que acorda uma mente: o dev volta ao pedido com ela.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    hand_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    number: Annotated[int, Field(ge=1)]
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O dev da mão.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_number: Annotated[int, Field(ge=1)]
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem respondeu no mundo: o gerente.
    """
    channel: Literal["screen", "phone"]
    """
    Por onde a resposta veio: a tela do escritório ou o telefone (o M29, passo 2).
    """
    answer: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    A resposta: o texto de uma opção, ou o que o gerente escreveu.
    """
    option: Annotated[int | None, Field(ge=1, le=4)] = None
    """
    A opção escolhida, contada de 1, quando a resposta foi um botão.
    """
    controller: ControllerRef | None = None
    """
    Quem respondeu pelo gerente na tela (o M29, passo 8): o humano que o assumiu ou a mente dele (`llm`). Sem o campo, a resposta veio de um mundo anterior a ele ou do telefone.
    """


class OfficeHandExpiredV1(BaseModel):
    """
    A mão do dev venceu sem resposta (ADR-0098, decisão 6), depois do tempo do dev na sala: o dev segue pelo que escreveu ao levantá-la (`fallback`) ou larga o pedido (`dropped`). A mão vencida nunca vira uma pergunta nova sozinha.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    hand_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    number: Annotated[int, Field(ge=1)]
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_number: Annotated[int, Field(ge=1)]
    outcome: Literal["fallback", "dropped"]
    """
    O que o dev faz: segue pelo que escreveu, ou larga o pedido.
    """


class Option(RootModel[str]):
    root: Annotated[str, Field(max_length=60, min_length=1)]


class OfficeHandPhonedV1(BaseModel):
    """
    O gerente levou uma mão aberta ao telefone (o M29, ADR-0098, o passo 4): uma vez por mão, com a pergunta inteira, para a central da linha (`services/phone`) a mandar ao celular do usuário sem ler mais nada do mundo. Quem liga é o telefonista, o gerente que ninguém assumiu; com o humano no gerente, ninguém liga, e ele responde na tela. A central só manda a mão ligada por um avatar da lista `phone.callers` do mundo. De visibilidade `world`, como a mão.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    hand_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A mão: a entidade no mundo (`mao-001`).
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número da mão, na ordem em que foram levantadas no mundo.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O dev que levantou a mão.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido em que o dev trabalhava.
    """
    ticket_number: Annotated[int, Field(ge=1)]
    """
    O número do pedido.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O avatar que ligou: o gerente (`gerente`), o telefonista quando ninguém o assume.
    """
    question: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    A pergunta da mão, como o dev a escreveu.
    """
    options: Annotated[list[Option] | None, Field(max_length=4, min_length=2)] = None
    """
    As opções da mão, que viram os botões no celular; sem o campo, a resposta é em texto, citando a pergunta.
    """
    fallback: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    O que o dev fará se ninguém responder; sem o campo, ele larga o pedido.
    """
    about: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Só na pergunta do gerente ao proprietário (o M35, ADR-0106): o assunto, `plano`, `entrega`, `travado` ou `credito` (a conta de um laboratório ficou sem crédito e parou pedidos, ADR-0112; o kernel a faz em nome do gerente). As opções são do kernel, e só uma pessoa a responde. Sem o campo, a mão é de um dev.
    """


class OfficeHandRaisedV1(BaseModel):
    """
    O dev levantou a mão num pedido (ADR-0098, decisão 6): uma pergunta ao gerente, que o dev não pode decidir sozinho, com até quatro opções curtas (os botões) e o que ele fará se ninguém responder. Uma mão aberta por dev, com as cotas por hora e por dia. Enquanto a mão está aberta, o dev não trabalha no pedido. De visibilidade `world`, como o pedido: a resposta chega ao dev pela percepção.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    hand_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A mão: a entidade no mundo (`mao-001`).
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número da mão, na ordem em que foram levantadas no mundo.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O dev que levantou a mão.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido em que o dev trabalhava.
    """
    ticket_number: Annotated[int, Field(ge=1)]
    """
    O número do pedido.
    """
    question: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    A pergunta, nas palavras do dev, do tamanho da devolução (ADR-0092).
    """
    options: Annotated[list[Option] | None, Field(max_length=4, min_length=2)] = None
    """
    As respostas que o dev propõe, que viram os botões; sem o campo, a resposta é em texto.
    """
    fallback: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    O que o dev fará se ninguém responder antes de a mão vencer; sem o campo, ele larga o pedido.
    """
    about: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Só na pergunta do gerente ao proprietário (o M35, ADR-0106): o assunto, `plano`, `entrega`, `travado` ou `credito` (a conta de um laboratório ficou sem crédito e parou pedidos, ADR-0112; o kernel a faz em nome do gerente). As opções são do kernel, e só uma pessoa a responde. Sem o campo, a mão é de um dev.
    """


class OfficeLightSwitchedV1(BaseModel):
    """
    A luz da sala mudou no interruptor: alguém acendeu ou apagou (o gerente, o dev ou o vigia), ou o temporizador do prédio, que acende e apaga em horas marcadas.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    switch_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O interruptor.
    """
    on: bool
    """
    A luz ficou acesa (`true`) ou apagada (`false`).
    """
    by: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Quem mexeu no interruptor; sem `by`, foi o temporizador do prédio.
    """


class OfficeLimitReachedV1(BaseModel):
    """
    Uma trava do escritório disparou (o M29, ADR-0098, decisão 7): um fato por disparo, para o relatório (`make travas`), a linha do dia no `/estado` e o alarme do fusível de respostas do dev. Sai de quem tem a trava: o kernel (a cota de mãos de cada dev e as travas do `/abrir`, junto da recusa), a central do telefone (a cota da linha, os fusíveis, as tentativas, o robô `telefone` e a conversa de fora) e a mente do dev (o fusível de respostas). Nunca leva o texto de ninguém: nem a pergunta, nem a mensagem barrada, nem o `chat_id` de fora. A visibilidade é observer: nenhuma mente o lê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    limit: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Qual trava: `mao_por_hora` e `mao_por_dia` (as mãos de um dev), `abrir_uma_por_vez`, `abrir_por_dia` e `abrir_janela` (o `/abrir`), `linha_cota` (as mensagens do dia), `fusivel_saida` e `fusivel_entrada` (o fusível da linha), `linha_tentativas` (a mensagem que falhou), `linha_robo` (a mensagem barrada pelo robô `telefone`), `linha_estranho` (uma conversa que não é a pareada) `respostas_dev` (o fusível de respostas do dev), e as do M32 (ADR-0103): `sessoes_por_pedido` e `sessao_sem_mudanca` (os freios da sessão no kernel), `reflexoes_por_pedido` e `outro_jeito_por_pedido` (os freios da reflexão), `teto_do_pedido` (o pedido estacionado no teto de gasto) e `teto_do_projeto` (o pedido estacionado, e o projeto pausado, no teto de gasto do projeto, ADR-0106), e as do M37 (ADR-0108): `reuniao_tempo` e `reunioes_por_dia` (os tetos da reunião) e `especificacao_tempo` (a especificação que não veio), e a do M38 (ADR-0110): `desenho_tempo` (o plano que seguiu sem os desenhos que não vieram), e a da ADR-0112: `sem_credito` (o pedido estacionado porque a conta do laboratório ficou sem crédito).
    """
    who: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem a atingiu: o dev (`tiago`), a linha (`linha`) o usuário pelo telefone (`telefone`) ou a reunião (`reuniao`).
    """
    outcome: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O que aconteceu depois: `recusou` (o kernel recusou o pedido), `largou` (a mensagem não saiu), `abriu` e `fechou` (o fusível; fecha só pelo `/religar`), `barrou` (o robô), `ignorou` (a conversa de fora) ou `rotina` (a rotina responde no lugar do modelo) ou `parou` (o pedido fica sem a próxima sessão) ou `estacionou` (o pedido foi para `travado`) ou `encerrou` (a reunião acabou com o que tinha).
    """
    threshold: Annotated[int | None, Field(ge=0)] = None
    """
    O limite da trava, quando ela tem um número: 3 mãos por hora, 20 mensagens por dia, 6 mensagens em 10 minutos.
    """
    value: Annotated[int | None, Field(ge=0)] = None
    """
    O valor que a atingiu: quantas já eram na janela da trava.
    """
    about: Annotated[str | None, Field(max_length=200, min_length=1, pattern="^\\S+$")] = None
    """
    Do que se tratava, por um id: o pedido (`pedido-003`), a mão (`mao-004`) ou a chave da mensagem na linha (`resposta:812`).
    """
    detail: Annotated[str | None, Field(max_length=200, min_length=1)] = None
    """
    O motivo em poucas palavras, sem o texto de ninguém: o que o robô `telefone` disse da mensagem, ou a falha da linha.
    """


class OfficeMeetingCalledV1(BaseModel):
    """
    O kernel chamou uma reunião (o M37, ADR-0108). Ninguém para uma sessão por causa dela: quem está livre vai à mesa, e ela começa com quem veio. Sem ninguém, acaba sozinha.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    meeting_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A reunião: a entidade no mundo (`reuniao-001`).
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número da reunião, na ordem em que foram chamadas no mundo.
    """
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Que reunião é: `abertura`, `repasse` ou `rota`.
    """
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    agenda: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    A pauta, montada pelo kernel a partir do quadro.
    """
    people: Annotated[list[EntityId], Field(max_length=10, min_length=1)]
    """
    Os convidados, na ordem da fala.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Só na de rota: a tarefa que travou.
    """


class OfficeMeetingClosedV1(BaseModel):
    """
    A reunião acabou (o M37, ADR-0108): quem encerra é sempre o kernel, com o que ela tiver. As falas e a ordem do dia estão nos fatos dela.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    meeting_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A reunião: a entidade no mundo (`reuniao-001`).
    """
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Que reunião é: `abertura`, `repasse` ou `rota`.
    """
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Por que acabou: `completa`, `tempo` (o teto de minutos), `ninguem` (nenhum convidado veio), `encerrada` (o proprietário encerrou) ou `cancelada` (o projeto foi arquivado).
    """
    spoke: Annotated[list[EntityId], Field(max_length=10)]
    """
    Quem falou, na ordem.
    """
    questions: Annotated[int | None, Field(ge=0, le=5)] = None
    """
    Só na abertura: quantas perguntas ficaram para o proprietário.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Só na de rota: a tarefa que travou.
    """


class OfficeMeetingPassedV1(BaseModel):
    """
    Alguém não usou a vez numa reunião (o M37, ADR-0108), e ela seguiu.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    meeting_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A reunião: a entidade no mundo (`reuniao-001`).
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    round: Annotated[int, Field(ge=1)]
    """
    A rodada.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Por quê: `nada` (a pessoa passou a vez), `tempo` (a vez venceu) ou `saiu` (a pessoa deixou a sala).
    """


class MeetingOrderItem(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_number: Annotated[int, Field(ge=1)]
    """
    O pedido.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O dev que o pega primeiro.
    """


class OfficeMeetingSaidV1(BaseModel):
    """
    Uma fala numa reunião (o M37, ADR-0108), de quem estava com a vez. Não é o `avatar.spoke.v1` de propósito: fora da vez, nenhuma mente responde.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    meeting_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A reunião: a entidade no mundo (`reuniao-001`).
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    round: Annotated[int, Field(ge=1)]
    """
    A rodada.
    """
    text: Annotated[str, Field(max_length=600, min_length=1)]
    covered: Annotated[list[Token] | None, Field(max_length=20, min_length=1)] = None
    """
    Só na abertura: os itens das perguntas mínimas que o pedido já responde, para quem fala.
    """
    choice: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Só na de rota: a saída que a pessoa apoia (`devolver`, `outro_dev`, `dividir` ou `perguntar`).
    """
    order: Annotated[list[MeetingOrderItem] | None, Field(max_length=10, min_length=1)] = None
    """
    Só no fecho do repasse: a ordem do dia, quem pega o quê primeiro.
    """


class OfficeMeetingStartedV1(BaseModel):
    """
    A reunião começou, com quem está na mesa (o M37, ADR-0108).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    meeting_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A reunião: a entidade no mundo (`reuniao-001`).
    """
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Que reunião é: `abertura`, `repasse` ou `rota`.
    """
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    people: Annotated[list[EntityId], Field(max_length=10, min_length=1)]
    """
    Quem está, na ordem da fala.
    """
    missing: Annotated[list[EntityId] | None, Field(max_length=10, min_length=1)] = None
    """
    Os convidados que não vieram: recebem a ata.
    """
    ends_by_tick: Annotated[int, Field(ge=0)]
    """
    O tick em que o kernel encerra a reunião, com o que ela tiver.
    """


class OfficePhoneNotedV1(BaseModel):
    """
    Um recado chegou pelo telefone (o M29, ADR-0098, decisão 8). É do gerente, que leva o telefone, e fica na conversa da tela como "Camps (telefone)" e na fila, até o gerente marcá-lo como lido. A visibilidade é observer, e não world: nenhuma mente acorda com um recado nem o lê (o plano do M29, §3).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O gerente, que leva o telefone.
    """
    text: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    O recado.
    """


class OfficePhoneReceivedV1(BaseModel):
    """
    A central recebeu uma mensagem da conversa pareada (o M29, ADR-0098). Sem o texto: o tipo, o comando, a mão respondida e as horas do `/quieto`. O que vem de outra conversa não vira este fato: vira a trava `linha_estranho`. Serve ao relatório das travas (quando o usuário puxou o freio) e ao resumo do dia. A visibilidade é observer: nenhuma mente o lê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    `command` (um comando com barra), `button` (o toque num botão de uma pergunta), `answer` (a resposta que cita uma pergunta), `note` (um recado) ou `other` (uma figurinha, uma foto, uma mensagem editada).
    """
    command: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    O comando, sem a barra: `estado`, `parar`, `religar`, `quieto`, `abrir`, `fechar`, `pausar`, `teto`, `resumo` ou `ajuda`.
    """
    hand_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    A mão respondida, pelo botão ou citando a pergunta.
    """
    hours: Annotated[float | None, Field(ge=0.0, le=24.0)] = None
    """
    As horas do `/quieto`; 0 acaba o silêncio.
    """


class OfficePhoneSentV1(BaseModel):
    """
    A central mandou uma mensagem ao celular do usuário (o M29, ADR-0098). Sem o texto: o tipo, a chave da mensagem no livro da linha e a conta do dia. Serve ao relatório das travas e ao resumo do dia. A visibilidade é observer: nenhuma mente o lê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    `hand` (uma mão ligada), `reply` (a resposta a um comando ou um aviso) ou `alarm` (um alarme, fora da cota).
    """
    key: Annotated[str, Field(max_length=200, min_length=1, pattern="^\\S+$")]
    """
    A chave da mensagem no livro da linha: a mão (`mao-004`), a resposta (`resposta:812`) ou o alarme (`teto:dia:12:20.0`). A mesma chave nunca sai duas vezes.
    """
    hand_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    A mão, quando a mensagem é uma pergunta.
    """
    attempts: Annotated[int | None, Field(ge=1)] = None
    """
    Em que tentativa ela saiu.
    """
    today: Annotated[int, Field(ge=0)]
    """
    Quantas mensagens da cota já saíram no dia de São Paulo, contando esta; os alarmes não contam.
    """


class OfficeProjectAdjustedV1(BaseModel):
    """
    O proprietário testou o projeto e pediu ajustes (o M35, ADR-0106): o projeto volta a "planejando" para mais uma rodada, com um pedido de plano novo. O plano da rodada traz só os pedidos dela.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    round: Annotated[int, Field(ge=2)]
    """
    A rodada que começa: a primeira é a da abertura.
    """
    request: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    O que o proprietário quer mudar.
    """
    plan_ticket: Annotated[int, Field(ge=1)]
    """
    O número do pedido do plano desta rodada.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem pediu: o gerente, que o proprietário controla.
    """


class OfficeProjectArchivedV1(BaseModel):
    """
    O proprietário arquivou o projeto (o M35, ADR-0106): ele sai do quadro vivo, e os pedidos dele que não foram aceitos são arquivados juntos.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    comment: Annotated[str | None, Field(max_length=500)] = None


class OfficeProjectDesignedV1(BaseModel):
    """
    O desenho de um dev chegou (o M38, ADR-0110): antes do plano, cada dev da reunião de abertura leu o repositório e escreveu o que faria na parte que conhece, os arquivos que tocaria, os riscos e o que deixaria de fora. O texto está no ramo do projeto; o pedido de desenho fica aceito, e o FOS o propõe na Revisão.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido de desenho.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O dev que desenhou.
    """
    text: Annotated[str, Field(max_length=3000, min_length=1)]
    """
    O desenho.
    """
    commit: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit do ramo do projeto com o desenho.
    """


class OfficeProjectHomologatedV1(BaseModel):
    """
    A homologação passou na ponta do ramo do projeto (o M35, ADR-0106). Com `complete`, todos os pedidos do plano estão aceitos, e o projeto espera a promoção.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit da ponta do ramo do projeto.
    """
    complete: bool
    """
    Todos os pedidos do projeto estão aceitos ou arquivados.
    """


class OfficeProjectHomologationFailedV1(BaseModel):
    """
    A homologação falhou na ponta do ramo do projeto (o M35, ADR-0106): o ramo não está homologado até a próxima ponta passar. Com `repair_ticket`, há um pedido de conserto no quadro, que nasceu agora ou, quando a mesma ponta foi julgada de novo, já estava lá (ADR-0112); sem ele, o conserto automático já chegou ao máximo, e o projeto espera o proprietário.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit da ponta do ramo do projeto.
    """
    report: Annotated[str, Field(max_length=600, min_length=1)]
    """
    O passo que falhou e o que ele disse, para quem conserta.
    """
    failures: Annotated[int, Field(ge=1)]
    """
    Quantas vezes seguidas a homologação deste projeto falhou.
    """
    last_ticket: Annotated[int | None, Field(ge=1)] = None
    """
    O número do pedido que entrou por último no ramo, quando há um.
    """
    repair_ticket: Annotated[int | None, Field(ge=1)] = None
    """
    O número do pedido de conserto que nasceu, quando há um.
    """


class OfficeProjectIntegratedV1(BaseModel):
    """
    A entrega de um pedido entrou no ramo do projeto (o M35, ADR-0106), depois das quatro travas. A ponta nova do ramo espera a homologação.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    head: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit da ponta do ramo do projeto.
    """


class OfficeProjectOpenedV1(BaseModel):
    """
    O proprietário abriu um projeto no quadro (o M35, ADR-0106): o requisito de uma página, o teto de gasto e se o projeto pode andar fora do expediente. O projeto nasce em "planejando", com o primeiro pedido, o do plano, para quem planeja.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`); o ramo é `projeto/<nome>`.
    """
    title: Annotated[str, Field(max_length=80, min_length=1)]
    requirement: Annotated[str, Field(max_length=6000, min_length=1)]
    """
    O requisito: o que se quer, o que fica de fora e como se confere.
    """
    budget_usd: Annotated[float, Field(gt=0.0, le=1000.0)]
    """
    O teto de gasto do projeto, em dólares (a guarda de orçamento, no escopo `project`).
    """
    off_hours: bool
    """
    Se o gerente pode convocar um dev fora do expediente para o projeto.
    """
    plan_ticket: Annotated[int, Field(ge=1)]
    """
    O número do pedido do plano, que nasce com o projeto.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem abriu: o gerente, que o proprietário controla.
    """
    model: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    O modelo do projeto: `funcionalidade`, `defeito` ou `especificar` (para na especificação).
    """
    specification: DataEspecificacaoV1 | None = None


class OfficeProjectPlanProposedV1(BaseModel):
    """
    O plano chegou ao projeto (o M35, ADR-0106): o publicador leu o `plano.yaml` da entrega do pedido do plano e o mandou ao kernel, que o conferiu. Fica à espera da aprovação: do proprietário na tela (N2), ou dele pelo telefone (N3). Um plano novo substitui o que esperava.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido do plano.
    """
    tickets: Annotated[int, Field(ge=1, le=30)]
    """
    Quantos pedidos o plano tem.
    """
    summary: Annotated[str | None, Field(max_length=1000)] = None


class Number(RootModel[int]):
    root: Annotated[int, Field(ge=1)]


class OfficeProjectPlannedV1(BaseModel):
    """
    O plano foi aprovado (o M35, ADR-0106): os pedidos nasceram no quadro na ordem dele, e o projeto passou a "em andamento".
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem aprovou no mundo: o gerente (o proprietário na tela, ou a resposta dele pelo telefone).
    """
    via: Literal["tela", "telefone"]
    """
    Por onde veio a aprovação: a tela (N2) ou o telefone (N3).
    """
    numbers: Annotated[list[Number], Field(max_length=30, min_length=1)]
    """
    Os números dos pedidos que nasceram, na ordem do plano.
    """


class OfficeProjectPrClosedV1(BaseModel):
    """
    O proprietário fechou o PR final do projeto sem mesclar (o M35, ADR-0106): o projeto volta a andar.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """


class OfficeProjectPrOpenedV1(BaseModel):
    """
    O PR final do projeto, do ramo dele para o `main`, está aberto (o M35, ADR-0106): falta o proprietário mesclar.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    url: Annotated[
        str,
        Field(
            max_length=200,
            pattern="^https://github\\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/pull/[0-9]+$",
        ),
    ]
    """
    O endereço do PR.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit da ponta do ramo do projeto.
    """


class OfficeProjectPromotedV1(BaseModel):
    """
    O proprietário mesclou o PR final (o M35, ADR-0106): o projeto está no `main`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """


class OfficeProjectRequestedV1(BaseModel):
    """
    O proprietário pediu um projeto (o M37, ADR-0108): o nome, um texto livre, o modelo e quem vai à reunião de abertura. O projeto existe no quadro, ainda sem teto, sem especificação e sem pedidos; o `office.project.opened.v1` sai depois, com os limites. Até lá, vale o teto da abertura.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    title: Annotated[str, Field(max_length=80, min_length=1)]
    request: Annotated[str, Field(max_length=6000, min_length=1)]
    """
    O que se espera, nas palavras do proprietário.
    """
    model: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O modelo do projeto: `funcionalidade`, `defeito` ou `especificar` (para na especificação).
    """
    people: Annotated[list[EntityId], Field(max_length=8, min_length=1)]
    """
    Os devs escolhidos para a abertura.
    """
    opening_budget_usd: Annotated[float, Field(gt=0.0, le=1000.0)]
    """
    O teto de gasto do projeto até os limites, em dólares (a guarda de orçamento, no escopo `project`).
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem pediu: o gerente, que o proprietário controla.
    """


class ProjectForecast(BaseModel):
    """
    A previsão do kernel, por uma tabela fixa do gênero: quantas tarefas, quanto custam, quanto tempo levam e o teto sugerido.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    tickets: Annotated[int, Field(ge=1)]
    """
    As tarefas previstas.
    """
    usd: Annotated[float, Field(ge=0.0)]
    minutes: Annotated[int, Field(ge=0)]
    """
    O tempo de trabalho previsto.
    """
    suggested_usd: Annotated[float, Field(gt=0.0)]


class OfficeProjectSpecifiedV1(BaseModel):
    """
    A especificação do projeto ficou pronta (o M37, ADR-0108): quem planeja a escreveu depois das respostas. Espera os limites, que o proprietário escolhe com a sugestão ao lado.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem a escreveu.
    """
    specification: DataEspecificacaoV1
    forecast: Annotated[ProjectForecast, Field(title="ProjectForecast")]
    """
    A previsão do kernel, por uma tabela fixa do gênero: quantas tarefas, quanto custam, quanto tempo levam e o teto sugerido.
    """


class OfficeQuestionAnsweredV1(BaseModel):
    """
    O proprietário resolveu uma pergunta da abertura (o M37, ADR-0108), pela tela ou pelo telefone.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    question_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A pergunta: a entidade no mundo (`pergunta-001`).
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número da pergunta.
    """
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    how: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Como: `opcao`, `texto`, `delegada` ("Decidam vocês": vale a recomendada) ou `pulada` (fica em aberto na especificação).
    """
    option: Annotated[int | None, Field(ge=1, le=4)] = None
    """
    A opção que vale, contada de 1.
    """
    answer: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    A resposta em texto; numa opção, o texto dela e o comentário.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    channel: Literal["screen", "phone"]
    """
    Por onde a resposta veio.
    """


class OfficeQuestionRaisedV1(BaseModel):
    """
    Uma pergunta da reunião de abertura ao proprietário (o M37, ADR-0108): o item das perguntas mínimas, as opções e a recomendada. Não vence; o telefone a recebe com os botões.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    question_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A pergunta: a entidade no mundo (`pergunta-001`).
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número da pergunta, na ordem em que foram feitas no mundo.
    """
    project_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O projeto: a entidade no quadro (`projeto-<nome>`).
    """
    meeting_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    A reunião: a entidade no mundo (`reuniao-001`).
    """
    item: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O item das perguntas mínimas (`objetivo`, `quem_usa`, `escopo`…).
    """
    question: Annotated[str, Field(max_length=300, min_length=1)]
    why: Annotated[str | None, Field(max_length=200, min_length=1)] = None
    """
    Por que a resposta muda o projeto.
    """
    options: Annotated[list[Option], Field(max_length=4, min_length=2)]
    """
    As respostas propostas, que viram os botões.
    """
    recommended: Annotated[int, Field(ge=1, le=4)]
    """
    A opção que a pessoa recomenda, contada de 1.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem perguntou.
    """


class OfficeReflectionChosenV1(BaseModel):
    """
    O dev refletiu sobre o pedido travado e escolheu uma saída (o M32, ADR-0103, decisões 4 e 5): uma chamada curta do modelo da mente dele, com uma ferramenta só e a lista fechada das saídas. O kernel confere o máximo de reflexões e de `outro_jeito` por pedido; dividir o pedido ou pedir outro dev viram uma mão ao gerente.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    dev: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O dev que refletiu.
    """
    reflection: Annotated[int, Field(ge=1, le=99)]
    """
    O número da reflexão no pedido: a primeira é 1.
    """
    signal: Literal["sem_mudanca", "mesmo_erro", "falha"]
    """
    O sinal do detector: `sem_mudanca` (a sessão não mudou o diff nem passou mais testes), `mesmo_erro` (o mesmo motivo e a mesma linha dos testes pela terceira vez seguida) ou `falha` (a sessão acabou em falha, sem o pronto, a mão ou a pausa).
    """
    choice: Literal["outro_jeito", "perguntar", "estacionar", "devolver"]
    """
    A saída: `outro_jeito` (a próxima sessão abre pelo caminho novo, que vai na nota), `perguntar` (a mão ao gerente, logo depois), `estacionar` (o pedido vai para `travado`, e o dev pega o próximo) ou `devolver` (também para `travado`, dizendo por que não dá).
    """
    reason: Annotated[str, Field(max_length=600, min_length=1)]
    """
    Por que o dev escolheu esta saída, nas palavras dele, ou o motivo mecânico.
    """
    path: Annotated[str | None, Field(max_length=600, min_length=1)] = None
    """
    No `outro_jeito`: o caminho novo, que a próxima sessão recebe como o próximo passo da nota.
    """
    mechanical: bool | None = None
    """
    Verdadeiro quando a mente não conseguiu refletir (o modelo falhou ou a saída foi recusada) e escolheu estacionar sem o modelo.
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    """
    O modelo da reflexão.
    """


class Note(BaseModel):
    """
    A nota de passagem: o que a próxima sessão do pedido lê ao abrir. Escrita pelo dev com a ferramenta `pausar`, ou pela mente quando a sessão acaba sem ela (`mechanical`).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    did: Annotated[str | None, Field(max_length=600)] = None
    """
    O que fiz.
    """
    left: Annotated[str | None, Field(max_length=600)] = None
    """
    O que falta.
    """
    next: Annotated[str | None, Field(max_length=600)] = None
    """
    O próximo passo.
    """
    tried: Annotated[str | None, Field(max_length=600)] = None
    """
    O que tentei e não deu.
    """
    mechanical: bool | None = None
    """
    A nota foi escrita pela mente, sem o modelo: o motivo do fim, os arquivos do diff, a última linha dos testes e o resumo das mãos.
    """


class OfficeSessionClosedV1(BaseModel):
    """
    O dev fechou a sessão de trabalho num pedido (o M32, ADR-0103), com o jeito de terminar, a nota de passagem e a medida dela. O pedido continua em "fazendo" (a entrega e a mão vêm logo depois, cada uma com o seu fato); `blocked` diz se a próxima sessão está impedida, e por qual freio. O `workshop.session_finished.v1` continua como a medida das mãos.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido da sessão.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    dev: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O dev dono do pedido.
    """
    session: Annotated[int, Field(ge=1, le=99)]
    """
    O número da sessão no pedido: a primeira é 1.
    """
    harness: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    As mãos da sessão: `api` (o nosso harness), `claude_code`, `codex` ou `antigravity`.
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    effort: Annotated[str | None, Field(pattern="^[a-z]{1,16}$")] = None
    """
    O esforço das mãos na sessão (o M38, ADR-0110). Sem o campo, o padrão do harness.
    """
    profile: Literal["executar", "planejar"] | None = None
    """
    O perfil da sessão (o M38, ADR-0110): `executar`, o de cada pedido, ou `planejar`, o do desenho, do plano e do pedido que voltou sozinho além da conta.
    """
    ending: Literal["pronto", "mao", "pausa", "interrupcao", "falha"]
    """
    Como a sessão terminou: `pronto` (a entrega), `mao` (a pergunta ao gerente), `pausa` (a nota de passagem, pela ferramenta `pausar` ou por um teto da sessão), `interrupcao` (o provedor, a rede, a cota, o Mac que dormiu, a troca de versão: o que vem de fora) e `falha` (o resto).
    """
    note: Note | None = None
    """
    A nota de passagem: o que a próxima sessão do pedido lê ao abrir. Escrita pelo dev com a ferramenta `pausar`, ou pela mente quando a sessão acaba sem ela (`mechanical`).
    """
    diff_sha256: Annotated[str | None, Field(pattern="^[0-9a-f]{64}$")] = None
    """
    O hash do diff do espaço no fim da sessão; o diff vazio também tem hash.
    """
    tests_passed: Annotated[int | None, Field(ge=0)] = None
    """
    Quantos testes passavam na última rodada da sessão, quando as mãos rodaram os testes.
    """
    changed: bool
    """
    Se a sessão mudou o diff ou passou mais testes que a anterior do pedido.
    """
    blocked: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    O freio que impede a próxima sessão: `sessoes_por_pedido` ou `sessao_sem_mudanca`. Sem ele, a próxima pode abrir.
    """
    cost_usd: Annotated[float | None, Field(ge=0.0)] = None
    """
    O que a sessão custou pela guarda.
    """
    turns: Annotated[int | None, Field(ge=0)] = None
    """
    As voltas do modelo na sessão.
    """
    duration_ms: Annotated[int | None, Field(ge=0)] = None
    """
    O tempo de relógio da sessão.
    """
    reason: Annotated[str | None, Field(max_length=80, min_length=1)] = None
    """
    O motivo do fim como as mãos o deram (`pronto`, `parada`, `limite de voltas`, `provedor fora`).
    """


class OfficeSessionOpenedV1(BaseModel):
    """
    O dev abriu uma sessão de trabalho num pedido (o M32, ADR-0103): o kernel conferiu os freios (as sessões por pedido e a sessão sem mudança) antes de a oficina abrir. Um pedido grande atravessa várias sessões, e cada uma é um fato do mundo, com o número dela.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido da sessão.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    dev: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O dev dono do pedido.
    """
    session: Annotated[int, Field(ge=1, le=99)]
    """
    O número da sessão no pedido: a primeira é 1.
    """
    harness: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    As mãos da sessão: `api` (o nosso harness), `claude_code`, `codex` ou `antigravity`.
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    effort: Annotated[str | None, Field(pattern="^[a-z]{1,16}$")] = None
    """
    O esforço das mãos na sessão (o M38, ADR-0110). Sem o campo, o padrão do harness.
    """
    profile: Literal["executar", "planejar"] | None = None
    """
    O perfil da sessão (o M38, ADR-0110): `executar`, o de cada pedido, ou `planejar`, o do desenho, do plano e do pedido que voltou sozinho além da conta.
    """


class OfficeSessionPauseRequestedV1(BaseModel):
    """
    O gerente pediu a pausa de um pedido em "fazendo" (o M32, ADR-0103; o freio que faltou em 12/dez): a sessão das mãos termina no próximo passo, com a nota mecânica, e o pedido vai para `travado` com a nota guardada. O gerente o solta quando quiser, e a próxima sessão começa pela nota.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O gerente, na tela ou pelo telefone.
    """
    dev: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O dev que está fazendo o pedido.
    """
    via: Literal["tela", "telefone"]
    """
    De onde veio o pedido de pausa: o botão "Pausar a sessão" na ficha ou o `/pausar` do telefone.
    """
    parked: bool
    """
    Verdadeiro quando não havia sessão aberta: o pedido foi para `travado` na hora. Com a sessão aberta, ele vai quando ela fechar, no próximo passo das mãos.
    """


class OfficeStaffDismissedV1(BaseModel):
    """
    A convocação de um dev acabou (a parte 5 do M25): ele sai pela porta, se estava lá, e o vigia volta.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O dev que estava convocado.
    """
    by: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Quem dispensou, quando foi o gerente.
    """
    reason: Literal["dispensado", "saida", "teto", "janela", "expediente"]
    """
    Por que acabou: o gerente dispensou, o gerente saiu do escritório, passou o teto de horas, acabou a janela do dia, ou o expediente começou (o dev fica, agora no expediente).
    """


class OfficeStaffSummonedV1(BaseModel):
    """
    O gerente convocou um dev fora do expediente (a parte 5 do M25): ele chega pela porta depois do deslocamento e fica até ser dispensado, até o gerente sair ou até o teto.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O dev convocado.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem convocou: o gerente.
    """
    origin: Literal["entrada", "gerente"]
    """
    Como veio a convocação: o gerente entrou fora do expediente (`entrada`) ou o chamou (`gerente`): pelo botão, pelo `/abrir` do telefone ou pela regra do projeto que trabalha fora do expediente (ADR-0106).
    """
    arrives_tick: Annotated[int, Field(ge=0)]
    """
    O tick a partir do qual o dev entra, depois do deslocamento.
    """
    until_tick: Annotated[int, Field(ge=0)]
    """
    O teto: o tick em que a convocação acaba, se nada a encerrar antes.
    """


class OfficeTicketAcceptedV1(BaseModel):
    """
    O gerente aceitou um pedido entregue (ADR-0078): o pedido está pronto.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """


class OfficeTicketApprovedV1(BaseModel):
    """
    O aceite de um pedido de projeto com o PR aberto (o M35, ADR-0106), preso ao topo do ramo: a quarta trava. O pedido vira "aceito" quando o publicador o mescla no ramo do projeto; um commit novo desfaz o aceite.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem aceitou.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit do topo do ramo do dev.
    """


class OfficeTicketArchivedV1(BaseModel):
    """
    O gerente arquivou um pedido "a fazer" ou "entregue" (ADR-0093, emenda de 28/nov): ele sai do quadro vivo sem voltar a nenhum dev. É a saída da entrega que perdeu num "Para todos", e do pedido que ninguém deve fazer. Com o PR aberto, o publicador o fecha com um comentário, e o fechamento não devolve o pedido.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem arquivou: o gerente.
    """
    comment: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    O motivo, opcional, até 1.000 caracteres, como o comentário da devolução: vai ao comentário do PR.
    """
    pull_request: Annotated[int | None, Field(ge=1)] = None
    """
    O PR aberto do pedido no repositório de fora, que o publicador fecha; sem o campo, o pedido não tinha PR aberto.
    """


class Depend1(RootModel[int]):
    root: Annotated[int, Field(ge=1)]


class ClearanceItem1(RootModel[str]):
    root: Annotated[str, Field(max_length=200, pattern="^[A-Za-z0-9_.][A-Za-z0-9_./*-]*$")]


class TicketParameters(RootModel[dict[str, Annotated[str, Field(max_length=200)] | float | bool]]):
    root: Annotated[
        dict[str, Annotated[str, Field(max_length=200)] | float | bool],
        Field(max_length=12, min_length=1, title="TicketParameters"),
    ]
    """
    Os parâmetros do produto, pelo nome (ADR-0109): só vem com `product`.
    """


class OfficeTicketCreatedV1(BaseModel):
    """
    O gerente escreveu um pedido no quadro (ADR-0078): o que o dev deve olhar, escolher e fazer, com o teste de aceite, o "pronto quando".
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    title: Annotated[str, Field(max_length=80, min_length=1)]
    description: Annotated[str, Field(max_length=1000)]
    acceptance: Annotated[str, Field(max_length=500)]
    """
    O teste de aceite do gerente: quando o pedido está pronto.
    """
    size: Literal["P", "M", "G"]
    """
    O tamanho; no M23, a duração do trabalho simulado do dev-script.
    """
    author: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem escreveu: o gerente.
    """
    harness: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Quem programa o pedido, escolhido na prancheta (ADR-0089; ADR-0093, decisão 18): um harness do catálogo dos sistemas do cartucho, como `api` (o nosso harness), `claude_code` ou `codex`. Sem o campo, o sistema padrão do dev.
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    """
    O modelo da sessão do pedido, escolhido na prancheta com o harness, como um par que o kernel confere (ADR-0089; ADR-0093, decisão 18). Sem o campo, o padrão do dev.
    """
    profile: Literal["executar", "planejar"] | None = None
    """
    O perfil das mãos no pedido, escolhido na prancheta ou dado pelo kernel na volta que passa da conta (o M38, ADR-0110): `executar` ou `planejar`. Sem o campo, o da função: `planejar` no plano e no desenho, `executar` no resto.
    """
    assignee: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Para quem (ADR-0093, decisão 8): o dev a quem o pedido é dado. Um dev só pega o que é dele ou o que não é de ninguém. Sem o campo, quem estiver livre.
    """
    group: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Para todos (ADR-0093, decisão 8): o gerente escreveu uma vez, e o kernel criou uma ficha por dev, com o mesmo texto, cada uma com o `assignee` do dev e este mesmo grupo. Sem o campo, a ficha é só dela.
    """
    project: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O projeto do pedido (o M35, ADR-0106): o pedido do plano e os que nasceram dele. Sem o campo, o pedido é solto, como antes.
    """
    function: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Quem pega (o M35): só um dev com esta função na ficha. Sem o campo, qualquer dev.
    """
    depends: Annotated[list[Depend1] | None, Field(max_length=30)] = None
    """
    Os números dos pedidos que precisam estar aceitos antes de alguém pegar este (o M35).
    """
    clearance: Annotated[list[ClearanceItem1] | None, Field(max_length=20)] = None
    """
    Os caminhos da segunda classe da constituição que o plano aprovado deixou o pedido tocar (o M35).
    """
    phase: Annotated[str | None, Field(max_length=60, min_length=1)] = None
    """
    Só no pedido de um projeto (o M37): a fase do plano.
    """
    stories: Annotated[list[Story] | None, Field(max_length=12, min_length=1)] = None
    """
    Só no pedido de um projeto (o M37): as histórias da especificação que ele atende.
    """
    product: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    O produto do catálogo que o pedido quer (ADR-0109). Sem o campo, o pedido é em texto livre.
    """
    parameters: Annotated[TicketParameters | None, Field(title="TicketParameters")] = None
    """
    Os parâmetros do produto, pelo nome (ADR-0109): só vem com `product`.
    """


class File(RootModel[str]):
    root: Annotated[str, Field(max_length=300, min_length=1)]


class OfficeTicketPatch(BaseModel):
    """
    O que o dev entregou da oficina (ADR-0080): o patch contra o commit de onde o espaço de trabalho saiu, guardado no depósito de arquivos do mundo, e o resumo dele. Sem o campo, o trabalho foi só simulado (o dev-script de antes).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ref: Annotated[str, Field(max_length=200, pattern="^[a-z0-9][a-z0-9/._-]*$")]
    """
    A chave do patch no depósito de arquivos do mundo.
    """
    base: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit de onde o espaço de trabalho saiu.
    """
    files: Annotated[list[File], Field(max_length=200)]
    """
    Os arquivos mudados.
    """
    added: Annotated[int, Field(ge=0)]
    removed: Annotated[int, Field(ge=0)]


class OfficeTicketDeliveredV1(BaseModel):
    """
    O dev entregou um pedido (ADR-0078): o pedido passa a "entregue" e espera o gerente.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    worked_seconds: Annotated[int, Field(ge=0)]
    """
    Quanto tempo simulado de trabalho o pedido levou.
    """
    patch: Annotated[OfficeTicketPatch | None, Field(title="OfficeTicketPatch")] = None
    """
    O que o dev entregou da oficina (ADR-0080): o patch contra o commit de onde o espaço de trabalho saiu, guardado no depósito de arquivos do mundo, e o resumo dele. Sem o campo, o trabalho foi só simulado (o dev-script de antes).
    """


class OfficeTicketEscalatedV1(BaseModel):
    """
    A entrega de um pedido de projeto voltou sozinha ao dev o máximo de vezes e teve outro problema (o M35, ADR-0106): o pedido fica entregue, à espera do gerente.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    returns: Annotated[int, Field(ge=1)]
    """
    Quantas vezes a entrega já voltou sozinha.
    """
    why: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O problema de agora: `revisor`, `conflito`, `constituicao`, `plano`, `desenho` ou `ci` (o CI do PR falhou).
    """
    comment: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    O que falta, nas palavras do revisor ou do publicador.
    """


class OfficeTicketParkedV1(BaseModel):
    """
    O pedido foi para o estado `travado` (o M32, ADR-0103, decisão 4): fora do trabalho do dev, com o motivo na ficha e a nota de passagem guardada, à espera do gerente, que o solta para "a fazer" (`office.ticket.released.v1`) ou o arquiva. O dev fica livre para pegar o próximo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem estacionou: o dev (a saída da reflexão, ou um freio) ou o gerente (a pausa que ele pediu).
    """
    why: Literal["estacionar", "devolver", "reflexoes", "sessoes", "falhas", "pausa"]
    """
    Por que o pedido foi para `travado`: a saída da reflexão (`estacionar`, `devolver`), o máximo de reflexões (`reflexoes`) ou de sessões (`sessoes`) do pedido, as falhas seguidas (`falhas`) ou a pausa pedida pelo gerente (`pausa`).
    """
    reason: Annotated[str, Field(max_length=600, min_length=1)]
    """
    O motivo na ficha, para o gerente.
    """


class OfficeTicketPrClosedV1(BaseModel):
    """
    O PR do dev foi fechado sem mesclar (ADR-0083): o pedido volta a "a fazer", e o kernel publica também o `office.ticket.returned.v1`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """


class OfficeTicketPrMergedV1(BaseModel):
    """
    O humano mesclou o PR do dev (ADR-0083): o aceite. O pedido vai para "aceito", e o kernel publica também o `office.ticket.accepted.v1`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """


class OfficeTicketPrOpenedV1(BaseModel):
    """
    A entrega do dev virou um PR no GitHub (ADR-0083): o publicador o abriu, e o pedido espera o merge.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    url: Annotated[
        str,
        Field(
            max_length=200,
            pattern="^https://github\\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/pull/[0-9]+$",
        ),
    ]
    """
    O endereço do PR.
    """
    branch: Annotated[str, Field(max_length=100, pattern="^dev/[a-z0-9][a-z0-9._/-]*$")]
    """
    O ramo do dev, sempre sob `dev/`.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit do topo do ramo.
    """


class OfficeTicketPrReviewedV1(BaseModel):
    """
    O revisor de outra família leu a entrega de um pedido de projeto (o M35, ADR-0106): o veredito, preso ao commit que ele leu. Sem achado grave, é uma das quatro travas da integração.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    head: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit que o revisor leu.
    """
    verdict: Literal["mesclar", "conferir", "devolver"] | None = None
    """
    O veredito da primeira linha da revisão; sem o campo, o revisor não o disse.
    """
    grave: Annotated[int, Field(ge=0)]
    """
    Quantos achados graves a revisão tem.
    """
    findings: Annotated[int, Field(ge=0)]
    """
    Quantos achados a revisão tem, de qualquer gravidade.
    """
    model: Annotated[str, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")]
    """
    O modelo que revisou.
    """


class OfficeTicketPrUpdatedV1(BaseModel):
    """
    Um PR do dev mudou (ADR-0083): um commit novo no ramo (o dev refez o pedido devolvido) ou o resultado do CI.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    pull_request: Annotated[int, Field(ge=1)]
    """
    O número do PR no GitHub.
    """
    head: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit do topo do ramo.
    """
    ci: Literal["pending", "success", "failure"] | None = None
    """
    O CI do topo do ramo: rodando, verde ou vermelho.
    """


class OfficeTicketReleasedV1(BaseModel):
    """
    O gerente soltou um pedido `travado` (o M32, ADR-0103): ele volta para "a fazer", sem dono, com as contas das sessões, das falhas e das reflexões zeradas e a nota de passagem guardada, que a primeira sessão de quem o pegar recebe.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O gerente.
    """
    comment: Annotated[str | None, Field(max_length=1000, min_length=1)] = None
    """
    O que o gerente diz ao soltar, opcional: a próxima sessão o recebe como o comentário do pedido.
    """


class OfficeTicketReturnedV1(BaseModel):
    """
    O gerente devolveu um pedido entregue (ADR-0078): o pedido volta para "a fazer", com o comentário.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    comment: Annotated[str, Field(max_length=280, min_length=1)]
    """
    O que falta, nas palavras do gerente.
    """


class OfficeTicketReturnedV2(BaseModel):
    """
    O gerente devolveu um pedido entregue (ADR-0078), ou o PR dele foi fechado sem mesclar (ADR-0083): o pedido volta para "a fazer", com o comentário. Igual ao v1, com o comentário até 1.000 caracteres, o mesmo da descrição do pedido (ADR-0092): a ficha aberta tem um campo do tamanho do pedido. O v1, até 280, fica para os dias antigos. Desde o M27, a devolução pode trocar quem programa a volta (ADR-0093, decisão 12).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    comment: Annotated[str, Field(max_length=1000, min_length=1)]
    """
    O que falta, nas palavras do gerente.
    """
    harness: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Quem programa a volta, escolhido pelo gerente ao devolver (ADR-0093, decisão 12): um harness do catálogo dos sistemas. Sem o campo, o mesmo de antes.
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    """
    O modelo da volta, com o harness, como um par que o kernel confere. Sem o campo, o padrão do harness escolhido, ou o mesmo de antes.
    """
    profile: Literal["executar", "planejar"] | None = None
    """
    O perfil das mãos no pedido, escolhido na prancheta ou dado pelo kernel na volta que passa da conta (o M38, ADR-0110): `executar` ou `planejar`. Sem o campo, o da função: `planejar` no plano e no desenho, `executar` no resto.
    """
    assignee: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Para quem volta o pedido de um projeto, escolhido pelo gerente (o M35, ADR-0106). Sem o campo, volta a quem fez, ou a quem for da função se essa pessoa não puder pegá-lo (ADR-0113).
    """
    via: Annotated[str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")] = (
        None
    )
    """
    Por onde a entrega de um projeto voltou sozinha ao dev (o M35, ADR-0106): `revisor` (um achado grave), `conflito`, `constituicao`, `plano`, `desenho` ou `ci` (o CI do PR falhou). Sem o campo, o gerente a devolveu.
    """


class IntoItem(RootModel[int]):
    root: Annotated[int, Field(ge=1)]


class OfficeTicketSplitV1(BaseModel):
    """
    O gerente dividiu um pedido de projeto que já tinha voltado sozinho o máximo de vezes (o M35, ADR-0106): nasceram dois ou três, em fila, com a mesma função e a mesma alçada, e o primeiro foi arquivado. Quem dependia dele passa a esperar o último.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Quem dividiu: o gerente.
    """
    into: Annotated[list[IntoItem], Field(max_length=3, min_length=2)]
    """
    Os números dos pedidos que nasceram, na ordem da fila.
    """


class OfficeTicketStuckV1(BaseModel):
    """
    O detector de trava do kernel disparou num pedido, no fechamento de uma sessão (o M32, ADR-0103, decisão 2). É uma função do cartucho, sem modelo: o pedido ganha a trava, a próxima sessão não abre, e o dev reflete e escolhe uma saída (`office.reflection.chosen.v1`). Sem reflexão sobrando, o kernel estaciona o pedido.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    dev: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O dev dono do pedido.
    """
    session: Annotated[int, Field(ge=1, le=99)]
    """
    A sessão que acabou de fechar e disparou o detector.
    """
    signal: Literal["sem_mudanca", "mesmo_erro", "falha"]
    """
    O sinal do detector: `sem_mudanca` (a sessão não mudou o diff nem passou mais testes), `mesmo_erro` (o mesmo motivo e a mesma linha dos testes pela terceira vez seguida) ou `falha` (a sessão acabou em falha, sem o pronto, a mão ou a pausa).
    """
    reflections: Annotated[int, Field(ge=0, le=99)]
    """
    As reflexões que o pedido já teve antes desta trava.
    """
    parked: bool | None = None
    """
    Verdadeiro quando o pedido já não tem reflexão (o máximo do `office.yaml`) e o kernel o estacionou direto, sem chamar a mente: o `office.ticket.parked.v1` vem junto.
    """


class OfficeTicketTakenV1(BaseModel):
    """
    O dev pegou um pedido do quadro (ADR-0078): o pedido passa a "fazendo".
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido: a entidade no quadro.
    """
    number: Annotated[int, Field(ge=1)]
    """
    O número do pedido, na ordem em que foi escrito.
    """
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """


class OfficeVisitClosedV1(BaseModel):
    """
    A visita aberta pelo telefone acabou (o M29, ADR-0098, decisão 12): pelo `/fechar` ou porque a última convocação dela acabou. O gerente sai quando a sala fica sem dev; o humano que o assumiu e saiu não a encerra, porque quem a abriu foi o telefone.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O gerente.
    """
    reason: Literal["fechado", "dispensado", "teto", "janela", "expediente"]
    """
    Por que acabou: o `/fechar` do telefone, os devs dispensados na tela, o teto de horas da convocação, o fim da janela do dia, ou o expediente que começou (os devs ficam, agora no expediente).
    """


class OfficeVisitOpenedV1(BaseModel):
    """
    O escritório abriu pelo telefone fora do expediente (o M29, ADR-0098, decisão 12): o gerente entrou na sala, e os devs vêm pela convocação, cada um com o office.staff.summoned dele (de origem `gerente`, porque o v1 só conhece `entrada` e `gerente`: é o gerente que liga). A visita fica aberta até o `/fechar` ou até a última convocação dela acabar.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    by: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")]
    """
    O gerente, que leva o telefone.
    """
    devs: Annotated[list[EntityId], Field(max_length=8, min_length=1)]
    """
    Os devs chamados agora.
    """
    opening: Annotated[int, Field(ge=1)]
    """
    Qual abertura do dia é esta, contada de 1.
    """


class OpsBudgetExceededV1(BaseModel):
    """
    O gasto com modelos estourou um teto e a guarda pediu a pausa do mundo (ADR-0058). Só o operador retoma.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scope: Literal["day", "total"]
    """
    O teto do dia simulado ou o do mundo inteiro.
    """
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia simulado, quando o escopo é day.
    """
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]
    paused: bool
    """
    Verdadeiro quando a guarda publicou cmd.clock.pause com reason budget.
    """


class OpsBudgetExceededV2(BaseModel):
    """
    O gasto com modelos estourou um teto (ADR-0058, ADR-0080). No dia e no total, o que acontece é do mundo (`budget.on_exceeded`): a guarda pausa o mundo (`paused`) ou, no escritório, a mente desliga e a rotina assume, com o mundo seguindo. No pedido, o mundo nunca pausa: a mente larga aquele pedido. Substitui o v1.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scope: Literal["day", "ticket", "total"]
    """
    O teto do dia simulado, o de um pedido do escritório (ADR-0080) ou o do mundo inteiro.
    """
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia simulado, quando o escopo é day.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido, quando o escopo é ticket.
    """
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]
    paused: bool
    """
    Verdadeiro quando a guarda publicou cmd.clock.pause com reason budget. Falso no escritório (a mente desliga) e no teto de um pedido.
    """


class OpsBudgetExceededV3(BaseModel):
    """
    O gasto com modelos estourou um teto (ADR-0058, ADR-0080). No dia e no total, o que acontece é do mundo (`budget.on_exceeded`): a guarda pausa o mundo (`paused`) ou, no escritório, as sessões param, com o mundo seguindo. No pedido e no projeto (ADR-0106), o mundo nunca pausa: as sessões deles param, e o dev estaciona o pedido. Substitui o v2, que não tinha o teto do projeto.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scope: Literal["day", "ticket", "project", "total"]
    """
    O teto do dia simulado, o de um pedido do escritório (ADR-0080), o de um projeto (ADR-0106) ou o do mundo inteiro.
    """
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia simulado, quando o escopo é day.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido, quando o escopo é ticket.
    """
    project_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O projeto, quando o escopo é project.
    """
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]
    paused: bool
    """
    Verdadeiro quando a guarda publicou cmd.clock.pause com reason budget. Falso no escritório (a mente desliga ou as sessões param) e no teto de um pedido ou de um projeto.
    """


class OpsBudgetLimitsChangedV1(BaseModel):
    """
    A guarda de orçamento passou a valer com estes tetos, pedidos pelo operador com cmd.ops.budget.set (ADR-0080). São os tetos inteiros, depois da mudança. Um teto que sobe acima do gasto deixa de estar estourado, e os avisos dele voltam a valer.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    usd_per_sim_day: Annotated[float, Field(gt=0.0)]
    """
    O teto de cada dia simulado.
    """
    usd_per_ticket: Annotated[float | None, Field(gt=0.0)] = None
    """
    O teto de cada pedido do escritório (ADR-0080).
    """
    usd_total: Annotated[float, Field(gt=0.0)]
    """
    O teto do mundo inteiro.
    """
    projects: Annotated[
        dict[str, ProjectsAdditionalProperty] | None, Field(max_length=64, min_length=1)
    ] = None
    """
    O teto de cada projeto aberto (ADR-0106). Ausente sem projeto.
    """
    reason: Annotated[str, Field(max_length=500, min_length=1)]


class OpsBudgetThresholdReachedV1(BaseModel):
    """
    O gasto com modelos passou de 50, 80 ou 100% de um teto (ADR-0058). Publicado pela guarda de orçamento.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scope: Literal["day", "total"]
    """
    O teto do dia simulado ou o do mundo inteiro.
    """
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia simulado, quando o escopo é day.
    """
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]
    threshold_pct: Literal[50, 80, 100]


class OpsBudgetThresholdReachedV2(BaseModel):
    """
    O gasto com modelos passou de 50, 80 ou 100% de um teto (ADR-0058, ADR-0080): do dia, de um pedido ou do total. Publicado pela guarda de orçamento. Substitui o v1, que não tinha o teto por pedido.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scope: Literal["day", "ticket", "total"]
    """
    O teto do dia simulado, o de um pedido do escritório (ADR-0080) ou o do mundo inteiro.
    """
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia simulado, quando o escopo é day.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido, quando o escopo é ticket.
    """
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]
    threshold_pct: Literal[50, 80, 100]


class OpsBudgetThresholdReachedV3(BaseModel):
    """
    O gasto com modelos passou de 50, 80 ou 100% de um teto (ADR-0058, ADR-0080): do dia, de um pedido, de um projeto (ADR-0106) ou do total. Publicado pela guarda de orçamento. Substitui o v2, que não tinha o teto do projeto.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scope: Literal["day", "ticket", "project", "total"]
    """
    O teto do dia simulado, o de um pedido do escritório (ADR-0080), o de um projeto (ADR-0106) ou o do mundo inteiro.
    """
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia simulado, quando o escopo é day.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido, quando o escopo é ticket.
    """
    project_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O projeto, quando o escopo é project.
    """
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]
    threshold_pct: Literal[50, 80, 100]


class OpsMindsSwitchedV1(BaseModel):
    """
    O freio das mentes mudou (o M29, ADR-0098): a guarda de orçamento parou as mentes do mundo (`on` falso) ou as religou, pedida pelo cmd.ops.minds.switch. Parada, a mente desliga como no teto do dia, e a rotina conduz o dev. O freio fica no livro-caixa da guarda e vale depois de uma queda.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    on: bool
    """
    Verdadeiro: as mentes voltaram; falso: pararam.
    """
    reason: Annotated[str, Field(max_length=500, min_length=1)]


class PerceptionDecision(BaseModel):
    """
    O pedido de decisão que esta foto responde: o motivo e quem deve responder. Basta este evento para o controlador agir (ADR-0048).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    reason: Literal[
        "session_started",
        "possessed",
        "action_completed",
        "action_rejected",
        "action_interrupted",
        "phase_changed",
        "need_threshold",
        "woke_up",
    ]
    controller: ControllerRef


class ViewClock(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    sim_time: AwareDatetime
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    phase: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    date: date_aliased | None = None
    """
    A data do calendário do ano acelerado (ADR-0067), à parte do simtime; ausente sem ano declarado.
    """
    season: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    A estação da data (primavera, verao…), declarada pelo cartucho; ausente sem ano declarado.
    """


class ViewWeather(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    condition: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    tomorrow: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    O tempo de amanhã, quando a previsão já saiu (ADR-0069).
    """


class ViewAction(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    params: dict[str, Any]
    end_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    applied_tick: Annotated[int | None, Field(ge=0, title="Tick")] = None
    """
    Tick em que a ação começou (ADR-0052).
    """
    interrupt: Annotated[Literal["never", "cancel", "partial"] | None, Field(title="Interrupt")] = (
        None
    )
    """
    O que um comando novo do mesmo controlador faz com esta ação em andamento (ADR-0052).
    """


class ViewSelf(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    position: Position
    needs: dict[str, NeedsAdditionalProperty]
    asleep: bool
    action: Annotated[ViewAction | None, Field(title="ViewAction")] = None


class ViewContainer(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    container_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    items: list[ItemStack]


class ViewEntity(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    position: Position | None = None
    container_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    attributes: dict[str, str | float | bool | None]


class HeardSpeech(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem falou.
    """
    text: Annotated[str, Field(max_length=280, min_length=1)]
    listener_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Com quem a fala era, se era com alguém.
    """


class PerceptionView(BaseModel):
    """
    Visão genérica: o que é da fazenda chega como atributo de entidade (ADR-0025).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    clock: Annotated[ViewClock, Field(title="ViewClock")]
    weather: Annotated[ViewWeather, Field(title="ViewWeather")]
    self: Annotated[ViewSelf, Field(title="ViewSelf")]
    containers: list[ViewContainer]
    entities: list[ViewEntity]
    map: TerrainWindow | None = None
    """
    O terreno ao alcance do avatar, recortado ao raio (ADR-0056). Só na foto; o delta nunca o repete.
    """
    heard: Annotated[list[HeardSpeech] | None, Field(max_length=50)] = None
    """
    As falas que o avatar ouviu desde a última entrega (ADR-0078): de quem estava perto, com o texto inteiro. Só vem quando houve alguma.
    """


class PerceptionDeliveredV1(BaseModel):
    """
    Instantâneo do que o avatar percebe, a cada pedido de decisão (ADR-0028).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    kind: Literal["snapshot"]
    as_of_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    events: Annotated[list[SeenEvent] | None, Field(max_length=1000)] = None
    """
    O que aconteceu desde a entrega anterior, como no delta, quando o mundo pede (`perception.snapshot_events`, o escritório; ADR-0080): a foto que chega no lugar de um delta não apaga o que a memória precisa guardar. Sem o campo, o que aconteceu no meio-tempo fica de fora, como sempre na fazenda.
    """
    decision: Annotated[PerceptionDecision | None, Field(title="PerceptionDecision")] = None
    """
    O pedido de decisão que esta foto responde: o motivo e quem deve responder. Basta este evento para o controlador agir (ADR-0048).
    """
    view: Annotated[PerceptionView, Field(title="PerceptionView")]
    """
    Visão genérica: o que é da fazenda chega como atributo de entidade (ADR-0025).
    """


class PerceptionUpdatedV1(BaseModel):
    """
    O delta da percepção (ADR-0028, ADR-0056): o que mudou desde a última entrega ao avatar e o que aconteceu no meio-tempo. Responde a um pedido de decisão como a foto, para os controladores que pedem deltas; a foto continua em perception.delivered.v1.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    since_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    O tick da entrega anterior (foto ou delta): este delta cobre o que mudou depois dele.
    """
    as_of_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    decision: DecisionRequest
    clock: SeenClock
    """
    Sempre presente: o relógio agora.
    """
    weather: SeenWeather | None = None
    """
    Só quando o clima mudou desde a entrega anterior.
    """
    self: SeenSelf
    """
    O próprio avatar, inteiro, sempre: é pequeno e é o que mais muda.
    """
    containers: list[SeenContainer] | None = None
    """
    Os contêineres cujo conteúdo mudou, inteiros.
    """
    entities: list[SeenEntity] | None = None
    """
    As entidades que apareceram ou mudaram (posição, contêiner ou atributos), com o registro inteiro.
    """
    gone: list[EntityId] | None = None
    """
    As entidades que deixaram de existir à vista do avatar desde a entrega anterior (removidas do mundo). As que só saíram do raio vêm em `out_of_view` (ADR-0067).
    """
    out_of_view: list[EntityId] | None = None
    """
    As entidades que saíram do raio de percepção desde a entrega anterior e continuam no mundo: quem lembra delas sabe que estão lá (ADR-0067).
    """
    events: Annotated[list[SeenEvent], Field(max_length=1000)]
    """
    O que aconteceu desde a entrega anterior, na ordem em que foi publicado: alimenta a memória e a narrativa (M11).
    """


class RulesEffectAppliedV1(BaseModel):
    """
    Efeito numérico de uma regra sobre uma entidade.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    rule: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    property: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    base: float
    applied: float


class LoadedRule(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    rule: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    hidden: bool
    enabled: bool
    params: dict[str, str | float | bool | None]
    """
    Parâmetros da regra.
    """


class RulesLoadedV1(BaseModel):
    """
    Conjunto de regras carregado, com versões e estado inicial.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    rules: list[LoadedRule]
    source_ref: Annotated[str, Field(max_length=256, min_length=1)]


class RulesToggledV1(BaseModel):
    """
    Regra ligada, desligada ou parametrizada a quente (ADR-0015).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    rule: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    from_version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    to_version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    enabled: bool
    params: dict[str, str | float | bool | None] | None = None
    """
    Parâmetros da regra.
    """
    by: Annotated[str, Field(max_length=128, min_length=1, title="Actor")]
    """
    Quem causou: human/operator, script/farmer-v1, system/kernel.
    """
    reason: Annotated[str, Field(max_length=500, min_length=1)]
    experiment_id: Annotated[str | None, Field(max_length=64, min_length=1)] = None
    effective_at_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """


class WorkshopComputerChangedV1(BaseModel):
    """
    O computador do dev mudou de estado (ADR-0096, decisão 13): desligado, ligado sem ninguém, ou trabalhando, com o que roda nele (as mãos de uma sessão ou um robô da bancada). A tela mostra o computador da mesa com o estado. Quem publica é o controlador do dev, e o kernel nunca o vê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O dev dono do computador.
    """
    computer: Annotated[
        str, Field(max_length=120, min_length=1, pattern="^[A-Za-z0-9][A-Za-z0-9_.-]*$")
    ]
    """
    O nome estável do computador (o do contêiner).
    """
    state: Literal["desligado", "ligado", "trabalhando"]
    """
    Desligado; ligado sem ninguém; ou trabalhando, com uma sessão ou um robô rodando.
    """
    running: Annotated[str | None, Field(max_length=80, min_length=1)] = None
    """
    O que roda no computador quando ele trabalha: as mãos da sessão (um harness, como `claude_code`) ou o robô (robo-<nome>).
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido do trabalho, quando ele trabalha.
    """


class Arg(RootModel[str]):
    root: Annotated[str, Field(max_length=300)]


class WorkshopRobotCalledV1(BaseModel):
    """
    O dev chamou um robô da bancada na oficina (o plano do M24, §4; ADR-0080): o robô, uma linha do que ele disse, se deu certo e a duração. Um robô é uma ferramenta, nunca um LLM: um módulo Python do repositório, que roda no espaço de trabalho do dev, sem rede. Como o passo da oficina, quem publica é o controlador, e o kernel nunca o vê; a tela anima o robô na bancada pelo resultado.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem chamou o robô.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido do espaço de trabalho.
    """
    robot_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O robô na bancada (robo-<nome>).
    """
    args: Annotated[list[Arg] | None, Field(max_length=20)] = None
    """
    Os argumentos que o dev deu ao robô.
    """
    summary: Annotated[str, Field(max_length=200, min_length=1)]
    """
    Uma linha do que aconteceu, como "chamando o robô tools.robos.testador: saída 0".
    """
    ok: bool
    """
    Falso quando o robô saiu com erro, foi recusado ou passou do tempo.
    """
    duration_ms: Annotated[int, Field(ge=0)]


class WorkshopRobotStartedV1(BaseModel):
    """
    O dev começou a chamar um robô da bancada na oficina (ADR-0080): o robô e os argumentos, antes de ele rodar. O `workshop.robot_called.v1` vem quando ele termina, com o resultado. A tela anima o robô trabalhando entre os dois. Quem publica é o controlador, e o kernel nunca o vê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem chamou o robô.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido do espaço de trabalho.
    """
    robot_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O robô na bancada (robo-<nome>).
    """
    args: Annotated[list[Arg] | None, Field(max_length=20)] = None
    """
    Os argumentos que o dev deu ao robô.
    """


class WorkshopSessionFinishedV1(BaseModel):
    """
    Uma sessão do dev na oficina acabou (ADR-0089): o pedido, as mãos e o modelo, as voltas, os passos, o motivo do fim, o custo e o tempo. É a fonte da comparação das mãos. Quem publica é o controlador, nas duas mãos, e o kernel nunca o vê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido da sessão.
    """
    harness: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    As mãos que trabalharam: `api`, o nosso harness, ou `claude_code`.
    """
    model: Annotated[str, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")]
    done: bool
    """
    A sessão chegou ao fim normal: o `pronto` do nosso harness ou a resposta final do Claude Code. A entrega ainda passa pela revisão da oficina.
    """
    reason: Annotated[str, Field(max_length=80, min_length=1)]
    """
    O motivo do fim, como as mãos o dão: `pronto`, `parada`, `limite de voltas`, `limite de tempo`.
    """
    turns: Annotated[int, Field(ge=0)]
    """
    As voltas: as respostas do modelo, como cada harness as conta.
    """
    steps: Annotated[int, Field(ge=0)]
    """
    As ferramentas usadas.
    """
    cost_usd: Annotated[float | None, Field(ge=0.0)] = None
    """
    O que as chamadas ao modelo da sessão custaram pela tabela de preços, como a guarda soma; sem ele, não foi medido.
    """
    duration_ms: Annotated[int, Field(ge=0)]
    """
    O tempo de relógio da sessão, do briefing ao fim.
    """


class WorkshopStepV1(BaseModel):
    """
    Um passo do dev na oficina (ADR-0080): a ferramenta, o caminho e uma linha do que aconteceu. É o computador do dev, e não o mundo: quem publica é o controlador, e o kernel nunca o vê. A tela mostra o último passo no monitor da mesa; o arquivo guarda todos.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido do espaço de trabalho.
    """
    tool: Literal[
        "ver_arquivos",
        "ler",
        "buscar",
        "escrever",
        "editar",
        "rodar_testes",
        "ver_mudancas",
        "pronto",
    ]
    path: Annotated[str | None, Field(max_length=300, min_length=1)] = None
    """
    O caminho no espaço de trabalho, quando a ferramenta usa um.
    """
    summary: Annotated[str, Field(max_length=200, min_length=1)]
    """
    Uma linha do que aconteceu, como "rodando os testes: 12 passaram".
    """
    ok: bool
    """
    Falso quando a ferramenta recusou ou falhou.
    """
    duration_ms: Annotated[int, Field(ge=0)]


class WorkshopStepV2(BaseModel):
    """
    Um passo do dev na oficina, pelas mãos que trabalham no pedido (ADR-0089): a ferramenta com o nome que o harness usa (`ler` no nosso, `Read` ou `Bash` no Claude Code), o caminho, uma linha do que aconteceu, as mãos e o modelo. Substitui o v1, que só conhecia as oito ferramentas do nosso harness e fica para os dias antigos. Quem publica é o controlador, e o kernel nunca o vê.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido do espaço de trabalho.
    """
    harness: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    As mãos (ADR-0089): `api`, o nosso harness; `claude_code`; `script`, a sessão fixa da reserva sem modelo.
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    """
    O modelo da sessão; sem ele, a sessão não tem modelo (a reserva).
    """
    tool: Annotated[str, Field(max_length=64, min_length=1)]
    """
    A ferramenta, pelo nome que o harness usa, sem o prefixo das ferramentas do mundo (`chamar_robo`, e não `mcp__oficina__chamar_robo`).
    """
    path: Annotated[str | None, Field(max_length=300, min_length=1)] = None
    """
    O caminho no espaço de trabalho, quando a ferramenta usa um.
    """
    summary: Annotated[str, Field(max_length=200, min_length=1)]
    """
    Uma linha do que aconteceu, como "rodando os testes: 12 passaram" ou "Bash: roda os testes".
    """
    ok: bool
    """
    Falso quando a ferramenta recusou ou falhou.
    """
    duration_ms: Annotated[int, Field(ge=0)]
    note: Annotated[str | None, Field(max_length=200, min_length=1)] = None
    """
    O texto que o modelo escreveu antes do passo, até 200 caracteres (ADR-0093, decisão 12): a tela do dev o mostra como um comentário do shell, apagado. Sem o campo, o modelo não escreveu nada.
    """


class WorldClockCaughtUpV1(BaseModel):
    """
    O relógio ancorado no real alcançou o tick de agora (ADR-0078): o mundo andou de `from_tick` a `to_tick` de uma vez, ao subir de novo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    from_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    to_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """


class WorldClockJumpedV1(BaseModel):
    """
    Salto de tempo até o próximo evento agendado (simulação de eventos discretos).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    from_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    to_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """


class WorldClockModeChangedV1(BaseModel):
    """
    Mudança de modo do relógio (ADR-0026).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    previous_mode: Annotated[Literal["continuous", "max"], Field(title="ClockMode")]
    """
    Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
    """
    mode: Annotated[Literal["continuous", "max"], Field(title="ClockMode")]
    """
    Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
    """
    reason: Annotated[str, Field(max_length=200, min_length=1)]
    by: Annotated[str, Field(max_length=128, min_length=1, title="Actor")]
    """
    Quem causou: human/operator, script/farmer-v1, system/kernel.
    """


class WorldClockPausedV1(BaseModel):
    """
    Relógio pausado; a pausa é um estado, não um modo (ADR-0026).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    reason: Literal["debug", "maintenance", "budget"]
    by: Annotated[str, Field(max_length=128, min_length=1, title="Actor")]
    """
    Quem causou: human/operator, script/farmer-v1, system/kernel.
    """


class WorldClockPhaseChangedV1(BaseModel):
    """
    Mudança de fase do dia; os nomes das fases vêm do cartucho.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    phase: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: amanhecer, meio_dia, entardecer, noite, madrugada.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    date: date_aliased | None = None
    """
    A data do calendário do ano acelerado (ADR-0067), à parte do simtime; ausente sem ano declarado.
    """
    season: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    A estação da data (primavera, verao…), declarada pelo cartucho; ausente sem ano declarado.
    """


class WorldClockResumedV1(BaseModel):
    """
    Relógio retomado no modo em que estava (ADR-0026).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    by: Annotated[str, Field(max_length=128, min_length=1, title="Actor")]
    """
    Quem causou: human/operator, script/farmer-v1, system/kernel.
    """


class WorldClockScaleChangedV1(BaseModel):
    """
    Mudança de escala do relógio.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    previous_scale: Annotated[float, Field(gt=0.0)]
    scale: Annotated[float, Field(gt=0.0)]
    reason: Literal["operator", "experiment", "budget", "human"]
    by: Annotated[str, Field(max_length=128, min_length=1, title="Actor")]
    """
    Quem causou: human/operator, script/farmer-v1, system/kernel.
    """


class WorldClockSeasonChangedV1(BaseModel):
    """
    A estação mudou na virada do dia, num mundo com ano declarado pelo cartucho (ADR-0067). A data é a do calendário do ano acelerado, à parte do simtime.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    date: date_aliased
    """
    A data do calendário no dia da troca.
    """
    season: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    A estação que começa: primavera, verao, outono, inverno…
    """
    previous_season: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    A estação que termina.
    """


class WorldClockSteppedV1(BaseModel):
    """
    Avanço passo a passo com o relógio pausado.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticks: Annotated[int, Field(ge=1, le=1440)]
    from_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    to_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """


class WorldCommandRejectedV1(BaseModel):
    """
    Comando que não é ação (posse, relógio, regras) foi recusado.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    command_id: Annotated[
        str,
        Field(
            pattern="^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
            title="Uuid7",
        ),
    ]
    """
    UUID versão 7 (RFC 9562), ordenável por tempo.
    """
    command_type: Annotated[
        str, Field(pattern="^campsverso\\.cmd\\.[a-z0-9_]+(\\.[a-z0-9_]+)+\\.v[0-9]+$")
    ]
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    detail: Annotated[str | None, Field(max_length=500, min_length=1)] = None


class WorldEntityDespawnedV1(BaseModel):
    """
    Entidade removida do mundo em tempo de execução (o canteiro vazio que volta a ser grama; ADR-0067). Avatares, contêineres com itens e alvos de ações em andamento não se removem.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O tipo da entidade removida.
    """
    position: Position | None = None
    """
    Onde ela estava no mapa; ausente se estava dentro de um contêiner.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O motivo, dado pelo cartucho: reverted_to_grass…
    """
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    A ação que removeu a entidade, se foi uma ação; ausente quando foi um sistema.
    """


class WorldEntityMoveInterruptedV1(BaseModel):
    """
    Movimento interrompido; traz a posição real no momento (D1).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    position: Position
    reason: Literal["cancelled", "blocked", "fainted"]


class WorldEntityMovedV1(BaseModel):
    """
    Movimento como trajeto: só esquinas e destino; a UI interpola (D1). Num mundo com passo de tela, a troca de escala manda de novo o andar em curso, com a mesma ação e o resto do caminho no passo novo (o adendo de 5/dez da ADR-0079): vale o último.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    origin: Position
    waypoints: Annotated[list[Position], Field(min_length=1)]
    """
    Pontos de inflexão do trajeto e o destino.
    """
    depart_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Quando o avatar sai da origem. Pode ser depois do tick em que a ação foi aceita: no meio de um passo, o andar novo parte do tile em que o avatar está entrando, quando chega nele (ADR-0079).
    """
    arrival_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    tiles_per_tick: Annotated[float, Field(gt=0.0)]


class WorldEntitySpawnedV1(BaseModel):
    """
    Entidade criada: no mapa (position) ou dentro de um contêiner (container_id).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Tipo definido pelo cartucho: avatar, plot, bed, chest, well, kiosk, watering_can…
    """
    position: Position | None = None
    container_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    blocking: bool
    """
    Se a entidade bloqueia a passagem no mapa.
    """
    display_name: Annotated[str | None, Field(max_length=64, min_length=1)] = None
    attributes: dict[str, str | float | bool | None] | None = None
    """
    Estado visível inicial.
    """
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    A ação que criou a entidade em tempo de execução (um canteiro cavado; ADR-0062); ausente no início da sessão.
    """


class WorldEntityStateChangedV1(BaseModel):
    """
    Mudança de atributos visíveis de uma entidade (ADR-0025).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    changes: dict[str, str | float | bool | None]
    cause: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Ação ou nome do sistema que causou a mudança.
    """
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    Id de ação: contador determinístico do kernel.
    """


class WorldEntityStoredV1(BaseModel):
    """
    Entidade guardada noutro contêiner (uma ferramenta que vai do avatar para o baú, ou volta), sem posição no mapa (ADR-0062).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    entity_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    from_container: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    De onde saiu; ausente quando estava no mapa.
    """
    to_container: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    Id de ação: contador determinístico do kernel.
    """


class WorldItemConsumedV1(BaseModel):
    """
    Item saiu do mundo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    container_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: eat, plant, buy_payment, buyer_collect.
    """
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    Id de ação: contador determinístico do kernel.
    """
    expires_day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia em que o lote consumido vencia; o motivo `spoiled` é o estrago na virada do dia (ADR-0062).
    """


class WorldItemCreatedV1(BaseModel):
    """
    Item surgiu num contêiner.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    container_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: initial, harvest, buy, payment.
    """
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    Id de ação: contador determinístico do kernel.
    """
    expires_day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia em que o lote criado vence pela validade nominal do item, quando o item tem validade (ADR-0062).
    """


class WorldItemTransferredV1(BaseModel):
    """
    Item passou de um contêiner para outro.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    item: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(_[a-z0-9]+)*$", title="ItemId")]
    """
    Id de item ou cultura; conteúdo do cartucho, em português, sem acento: moeda, semente_rabanete.
    """
    qty: Annotated[int, Field(ge=1)]
    from_container: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    to_container: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: deposit, withdraw, sell.
    """
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    Id de ação: contador determinístico do kernel.
    """
    expires_day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia em que o lote movido vence pela validade nominal; com validade, o kernel publica um evento por lote (ADR-0062).
    """


class WorldNeedChangedV1(BaseModel):
    """
    Valor de uma necessidade; no máximo um por hora simulada por necessidade.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    need: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: fome, energia.
    """
    previous_value: Annotated[float, Field(ge=0.0, le=100.0)]
    value: Annotated[float, Field(ge=0.0, le=100.0)]


class WorldNeedThresholdCrossedV1(BaseModel):
    """
    Uma necessidade cruzou um limiar definido pelo cartucho.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Avatar (o corpo), independente de quem o controla (ADR-0027).
    """
    need: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    threshold: Annotated[float, Field(ge=0.0, le=100.0)]
    direction: Literal["up", "down"]
    value: Annotated[float, Field(ge=0.0, le=100.0)]


class SessionMap(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    id: Annotated[str, Field(max_length=64, min_length=1, pattern="^[a-z0-9_-]+$")]
    width: Annotated[int, Field(ge=1)]
    height: Annotated[int, Field(ge=1)]
    rows: Annotated[
        list[TerrainRow] | None,
        Field(max_length=1024, min_length=1, title="TerrainRows"),
    ] = None
    """
    O terreno do mapa inteiro, publicado uma vez (ADR-0056): quem decide passa a enxergar onde pode pisar.
    """
    legend: TerrainLegend | None = None


class Items(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    weight: Annotated[float, Field(ge=0.0)]


class WorldSessionStartedV1(BaseModel):
    """
    Mundo carregado ou retomado a partir de snapshot.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    cartridge_version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    seed: Annotated[int, Field(ge=0)]
    """
    Seed registrada; os fluxos de RNG nomeados derivam dela.
    """
    tick_seconds: Annotated[int, Field(ge=1)]
    """
    Duração de um tick em segundos simulados.
    """
    screen_tiles_per_second: Annotated[float | None, Field(gt=0.0)] = None
    """
    O passo de tela (ADR-0079): quantos tiles um avatar anda por segundo na tela, em qualquer escala. A tela anda nesse ritmo com o teclado; sem ele, o andar é do relógio do mundo.
    """
    mode: Annotated[Literal["continuous", "max"], Field(title="ClockMode")]
    """
    Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
    """
    paused: bool
    scale: Annotated[float, Field(gt=0.0)]
    """
    Segundos simulados por segundo real.
    """
    resumed: bool
    """
    Verdadeiro quando o mundo foi retomado a partir de snapshot.
    """
    map: Annotated[SessionMap, Field(title="SessionMap")]
    affordances: list[Affordance] | None = None
    """
    Catálogo de ações que o cartucho oferece a quem joga (ADR-0051). O menu só sugere; quem decide é o kernel.
    """
    metrics: Annotated[list[Metric] | None, Field(max_length=64)] = None
    """
    Catálogo de métricas do dia que o cartucho declara (ADR-0054).
    """
    labels: Annotated[list[EventLabel] | None, Field(max_length=256)] = None
    """
    Os rótulos da linha do tempo que o cartucho declara (ADR-0068).
    """
    perception: PerceptionConfig | None = None
    """
    O raio de percepção declarado pelo cartucho; vale para todos os atores (ADR-0056).
    """
    items: dict[str, Items] | None = None
    """
    O peso de cada item, para a tela desenhar o que ocupa num contêiner (M21).
    """


class SessionMapV2(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    id: Annotated[str, Field(max_length=64, min_length=1, pattern="^[a-z0-9_-]+$")]
    width: Annotated[int, Field(ge=1)]
    height: Annotated[int, Field(ge=1)]
    rows: Annotated[
        list[TerrainRow] | None,
        Field(max_length=1024, min_length=1, title="TerrainRows"),
    ] = None
    """
    O terreno do mapa inteiro, publicado uma vez (ADR-0056): quem decide passa a enxergar onde pode pisar.
    """
    legend: TerrainLegend | None = None


class WorldSessionStartedV2(BaseModel):
    """
    Mundo carregado ou retomado a partir de snapshot. O v2 leva o passo em milissegundos (`tick_ms`), para um tick menor que um segundo (o escritório, ADR-0081); o kernel publica o v1 quando o tick cabe em segundos inteiros.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    cartridge_version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    seed: Annotated[int, Field(ge=0)]
    """
    Seed registrada; os fluxos de RNG nomeados derivam dela.
    """
    tick_ms: Annotated[int, Field(ge=1, le=60000)]
    """
    O passo, em milissegundos simulados; divide um minuto.
    """
    screen_tiles_per_second: Annotated[float | None, Field(gt=0.0)] = None
    """
    O passo de tela (ADR-0079): quantos tiles um avatar anda por segundo na tela, em qualquer escala. A tela anda nesse ritmo com o teclado; sem ele, o andar é do relógio do mundo.
    """
    mode: Annotated[Literal["continuous", "max"], Field(title="ClockMode")]
    """
    Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
    """
    paused: bool
    scale: Annotated[float, Field(gt=0.0)]
    """
    Segundos simulados por segundo real.
    """
    resumed: bool
    """
    Verdadeiro quando o mundo foi retomado a partir de snapshot.
    """
    map: Annotated[SessionMapV2, Field(title="SessionMapV2")]
    affordances: list[Affordance] | None = None
    """
    Catálogo de ações que o cartucho oferece a quem joga (ADR-0051). O menu só sugere; quem decide é o kernel.
    """
    metrics: Annotated[list[Metric] | None, Field(max_length=64)] = None
    """
    Catálogo de métricas do dia que o cartucho declara (ADR-0054).
    """
    labels: Annotated[list[EventLabel] | None, Field(max_length=256)] = None
    """
    Os rótulos da linha do tempo que o cartucho declara (ADR-0068).
    """
    perception: PerceptionConfig | None = None
    """
    O raio de percepção declarado pelo cartucho; vale para todos os atores (ADR-0056).
    """
    items: dict[str, Items] | None = None
    """
    O peso de cada item, para a tela desenhar o que ocupa num contêiner (M21).
    """


class WorldSnapshotCreatedV1(BaseModel):
    """
    Snapshot persistido no BlobStore.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    snapshot_id: Annotated[str, Field(max_length=64, min_length=1)]
    ref: Annotated[str, Field(max_length=256, min_length=1)]
    last_seq: Annotated[int, Field(ge=0)]
    sha256: Annotated[str, Field(pattern="^[0-9a-f]{64}$")]
    size_bytes: Annotated[int, Field(ge=0)]


class WorldVersionChangedV1(BaseModel):
    """
    O mundo passou a rodar noutra versão do código (ADR-0083): o supervisor trocou o escritório vivo para um commit novo, e o kernel subiu nele. Sem `previous`, é a primeira versão que o mundo registra. Todos veem: a placa da parede e a memória do dev.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    commit: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    """
    O commit que roda agora.
    """
    date: Annotated[
        str,
        Field(
            pattern="^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2})$"
        ),
    ]
    """
    A data do commit, com o fuso.
    """
    previous: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    O commit que rodava antes.
    """
    pull_requests: Annotated[list[PullRequest] | None, Field(max_length=100)] = None
    """
    Os PRs que entraram desde a versão de antes.
    """


class WorldWeatherChangedV1(BaseModel):
    """
    Clima sorteado para um dia agrícola (ADR-0018).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    condition: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Ex.: sun, rain; num cenário com clima de mundo aberto, também storm e drought (ADR-0069).
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    forecast: bool | None = None
    """
    O tempo de um dia que ainda não chegou: a previsão, publicada na véspera (ADR-0069).
    """


class BudgetLimits(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    usd_per_sim_day: Annotated[float, Field(gt=0.0)]
    """
    O teto de cada dia simulado.
    """
    usd_per_ticket: Annotated[float | None, Field(gt=0.0)] = None
    """
    O teto de cada pedido do escritório (ADR-0080).
    """
    usd_total: Annotated[float, Field(gt=0.0)]
    """
    O teto do mundo inteiro.
    """


class ExceededItem(RootModel[str]):
    root: Annotated[str, Field(max_length=64, min_length=1)]


class NearItem(RootModel[str]):
    root: Annotated[str, Field(max_length=64, min_length=1)]


class LiveProjectSpend(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]


class LiveBudgetV1(BaseModel):
    """
    O sinal de vida da guarda de orçamento (ADR-0080), como o pulso do kernel (ADR-0051): os tetos e o gasto, a cada pulse_seconds de tempo real. Vai para campsverso.<mundo>.live.budget, que nenhum stream guarda. Sem ele, ou com o freio puxado (`stopped`), a mente do escritório desliga e a rotina assume.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.budget.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    limits: Annotated[BudgetLimits, Field(title="BudgetLimits")]
    spent_total_usd: Annotated[float, Field(ge=0.0)]
    """
    O gasto desde o começo do mundo.
    """
    spent_day_usd: Annotated[float | None, Field(ge=0.0)] = None
    """
    O gasto do último dia com chamadas.
    """
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    Esse dia.
    """
    exceeded: Annotated[list[ExceededItem], Field(max_length=64)]
    """
    Os tetos estourados agora: day (o do último dia), total, ou o id de um pedido ou de um projeto (`projeto-…`, ADR-0106).
    """
    near: Annotated[list[NearItem] | None, Field(max_length=64)] = None
    """
    Os tetos em 80% ou mais, sem estourar (o M32, ADR-0103), com os mesmos nomes do exceeded: o telefone avisa antes do teto.
    """
    stopped: bool | None = None
    """
    As mentes paradas pelo freio (cmd.ops.minds.switch, o M29): a mente desliga como no teto do dia, até o freio soltar.
    """
    pulse_seconds: Annotated[float, Field(gt=0.0)]
    """
    O intervalo entre sinais; quem escuta usa para saber quando a guarda ficou sem sinal.
    """
    sent_at: AwareDatetime
    """
    Relógio de parede de quem mandou.
    """
    projects: Annotated[dict[str, LiveProjectSpend] | None, Field(max_length=64)] = None
    """
    O gasto e o teto de cada projeto aberto, pelo id (ADR-0106): a soma dos pedidos dele. Ausente sem projeto.
    """


class LiveKernelV1(BaseModel):
    """
    Pulso do kernel: o tick de verdade e o relógio, a cada kernel.pulse_seconds de tempo real. Vai para campsverso.<mundo>.live.kernel, que nenhum stream guarda: não entra no histórico, no arquivo JSONL nem no replay (ADR-0051).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.kernel.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    O tick em que o kernel está agora, mesmo sem evento.
    """
    sim_time: AwareDatetime
    mode: Annotated[Literal["continuous", "max"], Field(title="ClockMode")]
    """
    Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
    """
    scale: Annotated[float, Field(gt=0.0)]
    paused: bool
    pulse_seconds: Annotated[float, Field(gt=0.0)]
    """
    O intervalo entre pulsos; quem escuta usa para saber quando o kernel ficou sem sinal.
    """
    sent_at: AwareDatetime
    """
    Relógio de parede de quem mandou.
    """


class LiveKnowledgeAskV1(BaseModel):
    """
    Um pedido ao serviço do acervo (o M36, ADR-0107), por pergunta e resposta do NATS, sem stream. Dois assuntos: campsverso.<mundo>.live.knowledge.ask, em que só o gateway pede, com os direitos do papel da pessoa; e campsverso.<mundo>.live.knowledge.dev.<avatar>, em que só a mente do dev pede, e o serviço ignora os direitos que vierem: os do dev são fixos. A resposta é a `campsverso.live.knowledge.reply.v1`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.knowledge.ask.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    who: Annotated[str, Field(max_length=80, pattern="^[a-z0-9][a-z0-9._/-]*$")]
    """
    Quem pede: o login da pessoa (`ana`) ou o id do dev (`tiago`).
    """
    rights: Annotated[list[Token] | None, Field(max_length=20)] = None
    """
    O que o papel da pessoa pode, do `config/papeis.yaml`: `ask`, `read`, `read_reserved`, `pending`, `propose`, `approve`, `approve_rule`, `memories`, `reserve`, `discard` e `log`. Vazio: nada.
    """
    op: Literal[
        "state",
        "items",
        "item",
        "search",
        "original",
        "propose",
        "upload",
        "amend",
        "approve",
        "release",
        "reject",
        "archive",
        "restore",
        "discard",
        "log",
        "question",
        "answer",
        "questions",
        "rules",
    ]
    """
    O que se pede. `question` abre uma pergunta e volta logo com o id dela; `answer` diz se a resposta já veio; `rules` traz as regras da casa que valem hoje, para as mentes.
    """
    item_id: Annotated[str | None, Field(max_length=20, pattern="^item-[0-9]{4,}$")] = None
    question_id: Annotated[
        str | None, Field(max_length=40, min_length=1, pattern="^[a-z0-9-]+$")
    ] = None
    text: Annotated[str | None, Field(max_length=4000)] = None
    """
    As palavras da busca, a pergunta, o texto de uma ficha ou o motivo.
    """
    title: Annotated[str | None, Field(max_length=200)] = None
    summary: Annotated[str | None, Field(max_length=1200)] = None
    kind: Literal["document", "record", "rule"] | None = None
    project: Annotated[str | None, Field(max_length=64)] = None
    """
    O projeto; vazio tira.
    """
    valid_until: Annotated[str | None, Field(pattern="^([0-9]{4}-[0-9]{2}-[0-9]{2})?$")] = None
    """
    AAAA-MM-DD; vazio tira.
    """
    replaces: Annotated[str | None, Field(max_length=20, pattern="^item-[0-9]{4,}$")] = None
    reserved: bool | None = None
    restricted: bool | None = None
    statuses: Annotated[
        list[Literal["proposed", "held", "approved", "rejected", "archived", "discarding"]] | None,
        Field(max_length=6),
    ] = None
    upload: Annotated[
        str | None, Field(max_length=64, min_length=1, pattern="^[a-f0-9]{16,64}$")
    ] = None
    """
    O arquivo na pasta de entrada, pelo nome que o gateway lhe deu.
    """
    filename: Annotated[str | None, Field(max_length=255, min_length=1)] = None
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido em que o dev trabalha: o custo da pergunta conta nele.
    """
    limit: Annotated[int | None, Field(ge=1, le=500)] = None
    before: Annotated[int | None, Field(ge=1)] = None


class LiveKnowledgeSection(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    place: Annotated[str, Field(max_length=1000)]
    text: str


class LiveKnowledgeLogEntry(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    entry_id: Annotated[int, Field(ge=1)]
    at: Annotated[str, Field(max_length=40)]
    who: Annotated[str, Field(max_length=80, pattern="^[a-z0-9][a-z0-9._/-]*$")]
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    item_id: Annotated[str | None, Field(max_length=20)] = None
    detail: Annotated[str | None, Field(max_length=500)] = None


CountsAdditionalProperty = TypeAliasType("CountsAdditionalProperty", Annotated[int, Field(ge=0)])


class LiveKnowledgeState(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    organization: Annotated[str | None, Field(max_length=64)] = None
    counts: dict[str, CountsAdditionalProperty]
    month: Annotated[str, Field(max_length=7)]
    spent_usd: Annotated[float, Field(ge=0.0)]
    cap_usd: Annotated[float, Field(ge=0.0)]
    model: Annotated[str | None, Field(max_length=80)] = None
    asked: Annotated[int | None, Field(ge=0)] = None
    """
    As perguntas deste mês.
    """
    rules: Annotated[int | None, Field(ge=0)] = None
    rules_chars: Annotated[int | None, Field(ge=0)] = None


class LiveKnowledgeReplyV1(BaseModel):
    """
    A resposta do serviço do acervo a um pedido (o M36, ADR-0107): só o que a pessoa pode ver, porque o filtro fica na busca. Com `error`, nada mudou, e a frase é para a pessoa.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.knowledge.reply.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    ok: bool
    error: Annotated[str | None, Field(max_length=300)] = None
    refused: bool | None = None
    """
    O papel da pessoa não pode isso.
    """
    item: KnowledgeItem | None = None
    items: Annotated[list[KnowledgeItem] | None, Field(max_length=500)] = None
    sections: Annotated[list[LiveKnowledgeSection] | None, Field(max_length=5000)] = None
    truncated: bool | None = None
    """
    O texto foi cortado; o resto está no original.
    """
    excerpts: Annotated[list[KnowledgeExcerpt] | None, Field(max_length=50)] = None
    hidden: Annotated[int | None, Field(ge=0)] = None
    original: Annotated[str | None, Field(max_length=64, pattern="^[a-f0-9]{64}$")] = None
    """
    O hash do arquivo original, para o gateway o servir como download.
    """
    log: Annotated[list[LiveKnowledgeLogEntry] | None, Field(max_length=500)] = None
    answer: KnowledgeAnswer | None = None
    answers: Annotated[list[KnowledgeAnswer] | None, Field(max_length=100)] = None
    state: Annotated[LiveKnowledgeState | None, Field(title="LiveKnowledgeState")] = None


class LiveKnowledgeV1(BaseModel):
    """
    O sinal de vida do FOS 9000 (o M36, ADR-0107), como o da central do telefone: o estado da máquina, para a sala, e quantas coisas esperam a revisão, para o selo de quem revisa. Vai a cada pulse_seconds e logo que muda, para campsverso.<mundo>.live.knowledge, que nenhum stream guarda. Nada do acervo vai aqui.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.knowledge.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    state: Literal[
        "ocioso",
        "recebendo",
        "consultando",
        "respondendo",
        "esperando",
        "rotina",
        "lote",
        "parado",
    ]
    waiting: Annotated[int, Field(ge=0)]
    pulse_seconds: Annotated[float, Field(gt=0.0)]
    sent_at: AwareDatetime


class LiveMemoriesAskV1(BaseModel):
    """
    A pergunta do gateway à mente de um avatar pelas memórias de um dia (o M34, ADR-0105, decisão 7), em campsverso.<mundo>.live.mind.memories.<avatar>: pergunta e resposta do NATS, sem stream. Só o gateway pode perguntar (a permissão do assunto), e a resposta é a `campsverso.live.memories.v1`.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.memories.ask.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    O dia dos episódios e das anotações.
    """


class LiveMemoriesEpisode(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0)]
    sim_time: Annotated[str | None, Field(max_length=40)] = None
    text: Annotated[str, Field(max_length=2000)]
    importance: Annotated[int, Field(ge=1, le=10)]
    kind: Annotated[str, Field(max_length=80)]


class LiveMemoriesNote(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0)]
    sim_time: Annotated[str | None, Field(max_length=40)] = None
    text: Annotated[str, Field(max_length=2000)]


class LiveMemoriesBelief(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    belief_id: Annotated[str, Field(max_length=80)]
    statement: Annotated[str, Field(max_length=2000)]
    confidence: Annotated[float, Field(ge=0.0, le=1.0)]
    source_kind: Annotated[str | None, Field(max_length=40)] = None
    first_day: Annotated[int, Field(ge=0)]
    last_day: Annotated[int, Field(ge=0)]
    retracted: bool | None = None


class LiveMemoriesReflection(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    day: Annotated[int, Field(ge=0)]
    summary: Annotated[str, Field(max_length=4000)]
    plan: Annotated[str | None, Field(max_length=4000)] = None


class LiveMemoriesV1(BaseModel):
    """
    A resposta da mente à pergunta das memórias (o M34, ADR-0105, decisão 7): os episódios e as anotações do dia, as crenças com a confiança e o último dia revisto, e a última reflexão. Para o proprietário e o operador, na ficha da tela: as memórias guardam o que o usuário respondeu pelo telefone.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.memories.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    episodes: Annotated[list[LiveMemoriesEpisode], Field(max_length=500)]
    notes: Annotated[list[LiveMemoriesNote], Field(max_length=500)]
    beliefs: Annotated[list[LiveMemoriesBelief], Field(max_length=500)]
    reflection: Annotated[LiveMemoriesReflection | None, Field(title="LiveMemoriesReflection")] = (
        None
    )
    truncated: bool | None = None
    """
    Havia mais episódios ou anotações do que a resposta leva.
    """


class LivePhoneV1(BaseModel):
    """
    O sinal de vida da central do telefone (o M29, ADR-0098, passo 7), como o da guarda (ADR-0080): se há um telefone pareado e, enquanto vale, o código de uma vez do "Ligar o telefone". Vai a cada pulse_seconds de tempo real, e logo depois de um pedido, de um pareamento ou de um código queimado, para campsverso.<mundo>.live.phone, que nenhum stream guarda e só o gateway ouve: o código não fica gravado em lugar nenhum.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.live.phone.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    paired: bool
    """
    Um telefone já está pareado: só a conversa dele é ouvida, e a central não dá código.
    """
    code: Annotated[str | None, Field(pattern="^[A-HJ-NP-Z2-9]{8}$")] = None
    """
    O código de uma vez, sem 0, O, 1 e I, enquanto vale e ninguém pareou. O usuário o manda ao bot com /start.
    """
    expires_at: AwareDatetime | None = None
    """
    Até quando o código vale (10 minutos depois do pedido); vem junto com ele.
    """
    pulse_seconds: Annotated[float, Field(gt=0.0)]
    """
    O intervalo entre sinais; quem escuta usa para saber quando a central ficou sem sinal.
    """
    sent_at: AwareDatetime
    """
    Relógio de parede de quem mandou.
    """


class RealtimeAlertsV1(BaseModel):
    """
    Os alertas do escritório vivo nas telas (ADR-0100): o que falta para ele funcionar inteiro (o motor do Docker do computador do dev, a chave de um provedor) e o serviço da borda que caiu demais e ficou fora. Ao contrário do aviso (`notice`), que vale um instante, o alerta é um estado: fica na faixa até sair. A mensagem leva sempre a lista inteira dos alertas de agora; a lista vazia apaga a faixa.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.realtime.alerts.v1"]
    alerts: Annotated[list[RealtimeAlert], Field(max_length=32)]
    """
    Os alertas de agora, do mais antigo ao mais novo.
    """


class RealtimeCommandV1(BaseModel):
    """
    Pedido da UI para o gateway publicar um comando. O gateway monta o envelope e o valida contra o contrato do comando (ADR-0050).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.realtime.command.v1"]
    request_id: Annotated[str, Field(max_length=64, min_length=1)]
    """
    Escolhido pela UI; volta no reply.
    """
    command: Annotated[
        str, Field(pattern="^campsverso\\.cmd\\.[a-z0-9_]+(\\.[a-z0-9_]+)+\\.v[0-9]+$")
    ]
    data: dict[str, Any]
    """
    O payload do comando, como no contrato dele.
    """


class RealtimeNoticeV1(BaseModel):
    """
    Um aviso do escritório vivo para as telas (a parte 5 do M25): o supervisor vai trocar de versão, a troca espera o dev terminar uma sessão, ou a versão nova falhou e o escritório voltou. A tela o mostra numa faixa e, na queda da conexão que vem depois, sabe que é uma troca.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.realtime.notice.v1"]
    kind: Literal["troca", "espera", "volta"]
    """
    `troca`: o escritório vai parar e subir na versão nova agora; `espera`: há uma versão nova, esperando o dev terminar a sessão na oficina; `volta`: a versão nova falhou, e o escritório voltou para a de antes.
    """
    text: Annotated[str, Field(max_length=300, min_length=1)]
    """
    A frase da faixa, pronta.
    """
    commit: Annotated[str | None, Field(pattern="^[0-9a-f]{40}$")] = None
    """
    A versão nova.
    """
    pull_requests: Annotated[list[PullRequest] | None, Field(max_length=100)] = None
    """
    Os PRs mesclados que a versão nova traz.
    """


class RealtimeError(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    code: Literal["not_allowed", "invalid_command", "unavailable", "invalid_message"]
    message: Annotated[str, Field(max_length=500, min_length=1)]


class RealtimeReplyV1(BaseModel):
    """
    Resposta do gateway a um command: publicado ou recusado. Quem aceita ou recusa o comando no mundo é o kernel, com um evento (ADR-0050).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.realtime.reply.v1"]
    request_id: Annotated[str, Field(max_length=64, min_length=1)]
    ok: bool
    command_id: Annotated[
        str | None,
        Field(
            pattern="^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
            title="Uuid7",
        ),
    ] = None
    """
    Id do envelope publicado, quando ok.
    """
    error: Annotated[RealtimeError | None, Field(title="RealtimeError")] = None


class RealtimeUpdateV1(BaseModel):
    """
    O que mudou desde a última mensagem: um merge patch do estado (RFC 7386) e os eventos do intervalo, filtrados pela visão (ADR-0050).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.realtime.update.v1"]
    patch: dict[str, Any]
    """
    Merge patch (RFC 7386) sobre o ObserverState; null apaga a chave.
    """
    events: Annotated[list[EnvelopeV1], Field(max_length=5000)]


class Person(BaseModel):
    """
    Quem está na tela, pela sessão (o M33, ADR-0104): sem o login, o proprietário local. O papel decide a visão e os comandos no servidor.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    login: Annotated[str, Field(pattern="^[a-z][a-z0-9_-]{1,31}$")]
    name: Annotated[str, Field(max_length=40, min_length=1)]
    role: Literal["owner", "operator", "player", "guest"]
    """
    owner: o proprietário; operator: o operador; player: o jogador; guest: o convidado, que só assiste.
    """
    take: bool
    """
    O papel toma um assento ocupado por outra pessoa (o proprietário).
    """
    fos: Annotated[list[Token] | None, Field(max_length=20)] = None
    """
    O que a pessoa pode no acervo (o M36, ADR-0107), para a tela mostrar só o que ela usa; quem confere é o serviço.
    """


PeopleAdditionalProperty = TypeAliasType(
    "PeopleAdditionalProperty", Annotated[str, Field(max_length=40, min_length=1)]
)


class Build(BaseModel):
    """
    A versão do código que o gateway roda (ADR-0083), quando o supervisor a diz: a placa da parede e o HUD. Sem ela, a tela não mostra placa.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    commit: Annotated[str, Field(pattern="^[0-9a-f]{40}$")]
    date: Annotated[
        str,
        Field(
            pattern="^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-][0-9]{2}:[0-9]{2})$"
        ),
    ]


class WelcomeScreen(BaseModel):
    """
    A tela que o cartucho do mundo pede (ADR-0109): a moldura e o painel ao lado do mapa. Sem ela, a tela decide pelo que há no mundo: o quadro dos pedidos faz dele um escritório.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    frame: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    `farm` ou `office`, a moldura retrô.
    """
    panel: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    O painel ao lado do mapa: `board`, o quadro dos pedidos, ou outro que a tela conheça.
    """


class Command(RootModel[str]):
    root: Annotated[str, Field(pattern="^campsverso\\.cmd\\.[a-z0-9_]+(\\.[a-z0-9_]+)+\\.v[0-9]+$")]


class ObserverMap(BaseModel):
    """
    O mapa do cartucho; o arquivo fica no gateway em /content/maps/<id>.tmj (ADR-0050).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    id: Annotated[str, Field(max_length=64, min_length=1, pattern="^[a-z0-9_-]+$")]
    width: Annotated[int, Field(ge=1)]
    height: Annotated[int, Field(ge=1)]
    rows: Annotated[
        list[TerrainRow] | None,
        Field(max_length=1024, min_length=1, title="TerrainRows"),
    ] = None
    """
    O terreno, como o kernel publicou no session.started (ADR-0056).
    """
    legend: TerrainLegend | None = None


class ObserverSession(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    cartridge_version: Annotated[
        str,
        Field(
            pattern="^(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)$",
            title="Semver",
        ),
    ]
    tick_seconds: Annotated[int | None, Field(ge=1)] = None
    """
    O passo em segundos inteiros, quando cabe neles; num tick menor, vem `tick_ms` (ADR-0081).
    """
    tick_ms: Annotated[int | None, Field(ge=1, le=60000)] = None
    """
    O passo, em milissegundos simulados (ADR-0081). Vem sempre do gateway novo.
    """
    screen_tiles_per_second: Annotated[float | None, Field(gt=0.0)] = None
    """
    O passo de tela (ADR-0079): quantos tiles um avatar anda por segundo na tela, em qualquer escala. A tela anda nesse ritmo com o teclado; sem ele, o andar é do relógio do mundo.
    """
    map: Annotated[ObserverMap | None, Field(title="ObserverMap")] = None
    """
    O mapa do cartucho; o arquivo fica no gateway em /content/maps/<id>.tmj (ADR-0050).
    """
    affordances: list[Affordance] | None = None
    """
    O catálogo de ações do session.started, para montar os menus (ADR-0051).
    """
    metrics: list[Metric] | None = None
    """
    O catálogo de métricas do session.started (ADR-0054).
    """
    labels: list[EventLabel] | None = None
    """
    Os rótulos da linha do tempo do session.started (ADR-0068).
    """
    perception: PerceptionConfig | None = None
    items: dict[str, Items] | None = None
    """
    O peso de cada item, para a tela desenhar o que ocupa num contêiner (M21).
    """


class ObserverClock(BaseModel):
    """
    Vazio até o session.started; a pausa é estado, não modo (ADR-0026).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    mode: Annotated[Literal["continuous", "max"] | None, Field(title="ClockMode")] = None
    """
    Modos do relógio na v0.1; a pausa é um estado à parte (ADR-0026).
    """
    scale: Annotated[float | None, Field(gt=0.0)] = None
    paused: bool | None = None


class ObserverPulse(BaseModel):
    """
    O último pulso do kernel (ADR-0051): o tick de verdade, mesmo sem evento. `alive` vira falso depois de 3 pulsos perdidos. Ausente até o primeiro pulso.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    sim_time: AwareDatetime | None = None
    alive: bool


class ObserverEntity(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    kind: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Tipo definido pelo cartucho; cada renderer escolhe como desenhar.
    """
    position: Position | None = None
    """
    Onde está, ou onde vai estar ao fim do trajeto em `motion`.
    """
    container_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Dentro de outra entidade (inventário), sem posição.
    """
    display_name: Annotated[str | None, Field(max_length=64, min_length=1)] = None
    attributes: dict[str, str | float | bool | None]


ContainersAdditionalProperty = TypeAliasType(
    "ContainersAdditionalProperty", Annotated[int, Field(ge=1)]
)


class ObserverMotion(BaseModel):
    """
    Trajeto em andamento: tile a tile, a partir de depart_tick, a tiles_per_tick.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    path: Annotated[list[Position], Field(min_length=1)]
    depart_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    tiles_per_tick: Annotated[float, Field(gt=0.0)]
    action_id: Annotated[str | None, Field(pattern="^act-[0-9]{6,}$", title="ActionId")] = None
    """
    A ação do trajeto (o do `world.entity.moved`): dois trajetos no mesmo tick são dois trajetos.
    """


class ObserverAction(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    action_id: Annotated[str, Field(pattern="^act-[0-9]{6,}$", title="ActionId")]
    """
    Id de ação: contador determinístico do kernel.
    """
    action: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    params: dict[str, Any]
    end_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    applied_tick: Annotated[int | None, Field(ge=0, title="Tick")] = None
    """
    Tick em que a ação começou (ADR-0052).
    """
    interrupt: Annotated[Literal["never", "cancel", "partial"] | None, Field(title="Interrupt")] = (
        None
    )
    """
    O que um comando novo do mesmo controlador faz com esta ação em andamento (ADR-0052).
    """
    intent: Annotated[str | None, Field(max_length=500, min_length=1)] = None
    """
    A intenção declarada na proposta aceita, quando o controlador a deu (ADR-0059).
    """


class ObserverSleep(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    since_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    wake_at_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    bed_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    A cama em que dorme; ausente quando dorme onde está.
    """


class ObserverBelief(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    belief_id: Annotated[
        str,
        Field(max_length=64, pattern="^bel-[0-9a-z]+(-[0-9a-z]+)*$", title="BeliefId"),
    ]
    """
    Id de uma crença do agente (ADR-0060): bel-0001.
    """
    statement: Annotated[str, Field(max_length=500)]
    confidence: Annotated[float, Field(ge=0.0, le=1.0, title="Confidence")]
    """
    Quanto o agente acredita, de 0 a 1 (ADR-0060).
    """


class ObserverNote(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    text: Annotated[str, Field(max_length=500)]


class ObserverMemory(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    O dia da última reflexão.
    """
    summary: Annotated[str | None, Field(max_length=2000)] = None
    plan: Annotated[str | None, Field(max_length=1000)] = None
    beliefs: Annotated[list[ObserverBelief], Field(max_length=50)]
    notes: Annotated[list[ObserverNote], Field(max_length=50)]


class ObserverMindCost(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    avatar_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    model: Annotated[str | None, Field(max_length=128)] = None
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    O último dia com chamadas cobradas.
    """
    day_usd: Annotated[float, Field(ge=0.0)]
    """
    O gasto desse dia.
    """
    total_usd: Annotated[float, Field(ge=0.0)]
    """
    O gasto desde o começo.
    """
    calls: Annotated[int, Field(ge=0)]
    """
    Chamadas cobradas.
    """
    advisor_usd: Annotated[float | None, Field(ge=0.0)] = None
    """
    Do total, o que foi do conselheiro.
    """


class ObserverBudget(BaseModel):
    """
    O último aviso da guarda de orçamento (ADR-0058; o teto por pedido, ADR-0080).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    scope: Annotated[str, Field(max_length=64)]
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O pedido, quando o escopo é ticket (ADR-0080).
    """
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(ge=0.0)]
    threshold_pct: Annotated[float | None, Field(ge=0.0)] = None
    exceeded: bool
    """
    Bateu no teto.
    """
    paused: bool | None = None
    """
    A guarda pausou o mundo.
    """
    project_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    O projeto, quando o escopo é project (ADR-0106).
    """


class ObserverGuardLimits(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    usd_per_sim_day: Annotated[float, Field(gt=0.0)]
    """
    O teto de cada dia simulado.
    """
    usd_per_ticket: Annotated[float | None, Field(gt=0.0)] = None
    """
    O teto de cada pedido do escritório (ADR-0080).
    """
    usd_total: Annotated[float, Field(gt=0.0)]
    """
    O teto do mundo inteiro.
    """


class ObserverProjectSpend(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    spent_usd: Annotated[float, Field(ge=0.0)]
    limit_usd: Annotated[float, Field(gt=0.0)]


class ObserverGuard(BaseModel):
    """
    O último sinal de vida da guarda de orçamento (ADR-0080): os tetos de agora, o gasto e o que está estourado. `alive` vira falso depois de 3 sinais perdidos. Ausente até o primeiro sinal.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    alive: bool
    limits: Annotated[ObserverGuardLimits, Field(title="ObserverGuardLimits")]
    spent_total_usd: Annotated[float, Field(ge=0.0)]
    spent_day_usd: Annotated[float | None, Field(ge=0.0)] = None
    day: Annotated[int | None, Field(ge=1, title="Day")] = None
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    exceeded: Annotated[list[ExceededItem], Field(max_length=64)]
    stopped: bool | None = None
    """
    As mentes paradas pelo freio (o `/parar` do telefone, o M29).
    """
    projects: Annotated[dict[str, ObserverProjectSpend] | None, Field(max_length=64)] = None
    """
    O gasto e o teto de cada projeto aberto, pelo id (ADR-0106).
    """


class ObserverCosts(BaseModel):
    """
    O que as chamadas de modelo custaram (ADR-0074), projetado dos eventos llm.call.completed cobrados e dos avisos ops.budget.*: por controlador, o gasto do último dia com chamadas e o total; e o último aviso do orçamento. Só a visão do operador o vê; e o sinal de vida da guarda (ADR-0080).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    minds: dict[str, ObserverMindCost] | None = None
    """
    Por id de controlador (llm/camps…).
    """
    budget: Annotated[ObserverBudget | None, Field(title="ObserverBudget")] = None
    """
    O último aviso da guarda de orçamento (ADR-0058; o teto por pedido, ADR-0080).
    """
    guard: Annotated[ObserverGuard | None, Field(title="ObserverGuard")] = None
    """
    O último sinal de vida da guarda de orçamento (ADR-0080): os tetos de agora, o gasto e o que está estourado. `alive` vira falso depois de 3 sinais perdidos. Ausente até o primeiro sinal.
    """


class ObserverPhone(BaseModel):
    """
    O último sinal de vida da central do telefone (o M29, ADR-0098, passo 7): se há um telefone pareado e, enquanto vale, o código do "Ligar o telefone". `alive` vira falso depois de 3 sinais perdidos, e o código some com ele. Só a visão do operador o vê; ausente num mundo sem a central.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    alive: bool
    paired: bool
    code: Annotated[str | None, Field(pattern="^[A-HJ-NP-Z2-9]{8}$")] = None
    """
    O código de uma vez, para o /start no bot.
    """
    expires_at: AwareDatetime | None = None
    """
    Até quando o código vale.
    """


class ObserverFos(BaseModel):
    """
    O último sinal de vida do FOS 9000 (o M36, ADR-0107): o estado da máquina na sala, que todas as visões veem, e quantas coisas esperam a revisão, só para quem revisa. `alive` vira falso depois de 3 sinais perdidos. Ausente num mundo sem o acervo.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    alive: bool
    state: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    waiting: Annotated[int | None, Field(ge=0)] = None


class ObserverWorkshopComputer(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    computer: Annotated[str, Field(max_length=120, min_length=1)]
    state: Literal["desligado", "ligado", "trabalhando"]
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    O tick em que o estado mudou.
    """
    running: Annotated[str | None, Field(max_length=80, min_length=1)] = None
    """
    As mãos da sessão ou o robô que roda nele.
    """
    ticket_id: Annotated[
        str | None,
        Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId"),
    ] = None
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """


class ObserverWorkshopStep(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    tool: Annotated[str, Field(max_length=64, min_length=1)]
    """
    A ferramenta do passo, pelo nome que as mãos usam (as oito do workshop.step.v1, ou as do harness no v2).
    """
    ok: bool
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    O tick em que o passo chegou.
    """
    harness: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    As mãos do passo (workshop.step.v2; ADR-0089); sem o campo, um passo do v1.
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    """
    O modelo da sessão do passo (workshop.step.v2).
    """


class ObserverWorkshopSessionStep(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    tool: Annotated[str, Field(max_length=64, min_length=1)]
    """
    A ferramenta pelo nome das mãos, ou `robô` para uma chamada da bancada.
    """
    summary: Annotated[str, Field(max_length=200)]
    ok: bool
    path: Annotated[str | None, Field(max_length=300)] = None
    note: Annotated[str | None, Field(max_length=200)] = None
    """
    O que o modelo escreveu antes do passo (o note do workshop.step.v2; ADR-0093, decisão 12): a tela o mostra como um comentário do shell.
    """


class ObserverWorkshopSessionEnd(BaseModel):
    """
    O fim da sessão (workshop.session_finished.v1); sem ele, a sessão está em curso ou caiu sem o fato.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    done: bool
    reason: Annotated[str, Field(max_length=80, min_length=1)]
    turns: Annotated[int, Field(ge=0)]
    steps: Annotated[int, Field(ge=0)]
    cost_usd: Annotated[float | None, Field(ge=0.0)] = None
    duration_ms: Annotated[int, Field(ge=0)]


class ObserverWorkshopSession(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Id legível e estável de uma entidade: camps, plot-e-03, bed.
    """
    harness: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    As mãos; sem o campo, ainda não houve passo (só o briefing).
    """
    model: Annotated[str | None, Field(max_length=128, pattern="^[a-z0-9][a-z0-9._:/-]*$")] = None
    started_tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    O tick do primeiro fato da sessão (o briefing ou o primeiro passo).
    """
    count: Annotated[int, Field(ge=0)]
    """
    Quantos passos a sessão teve, contando os robôs; a lista guarda só os últimos.
    """
    cost_usd: Annotated[float, Field(ge=0.0)]
    """
    O custo das chamadas da oficina do pedido até agora; no fim, o do fato do fim.
    """
    steps: Annotated[list[ObserverWorkshopSessionStep], Field(max_length=50)]
    finished: Annotated[
        ObserverWorkshopSessionEnd | None, Field(title="ObserverWorkshopSessionEnd")
    ] = None
    """
    O fim da sessão (workshop.session_finished.v1); sem ele, a sessão está em curso ou caiu sem o fato.
    """


class ObserverWorkshopRobot(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
    )
    state: Literal["working", "passed", "failed"]
    """
    Rodando (entre o robot_started e o robot_called), ou o resultado.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    Quem o chamou.
    """
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """


class ObserverWorkshop(BaseModel):
    """
    A oficina do dev (ADR-0080), projetada dos eventos workshop.*: o último passo de cada dev, que acende o monitor da mesa (lendo, testes verdes ou vermelhos), e a última chamada de cada robô, que o anima na bancada.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    computers: dict[str, ObserverWorkshopComputer] | None = None
    """
    Por dev: o computador dele (ADR-0096), do workshop.computer.changed.v1: o nome, o estado e o que roda nele, para o computador da mesa.
    """
    steps: dict[str, ObserverWorkshopStep] | None = None
    """
    Por avatar: o último passo dele na oficina.
    """
    sessions: dict[str, ObserverWorkshopSession] | None = None
    """
    Por dev: a sessão na oficina em curso, ou a última (ADR-0089), para a tela acompanhar o trabalho: o pedido, as mãos, o modelo, os últimos passos, o custo e o fim.
    """
    robots: dict[str, ObserverWorkshopRobot] | None = None
    """
    Por robô da bancada: a última chamada dele.
    """


class ObserverDecision(BaseModel):
    """
    Último pedido de decisão do avatar.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    reason: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Nome definido pelo cartucho ou pelo kernel: ação, fase, estágio, necessidade, tipo de entidade, motivo.
    """
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """


class ObserverState(BaseModel):
    """
    O mundo como se vê de fora, montado só com eventos publicados (ADR-0050). Genérico e sem nada de desenho: posições em tiles, trajetos em ticks, o que é do cartucho chega como atributo. Não carrega null: atributo nulo é atributo ausente, porque no merge patch null apaga.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    cartridge: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    Cartucho do mundo, como no envelope.
    """
    tick: Annotated[int, Field(ge=0, title="Tick")]
    """
    Tick do kernel (1 minuto simulado na fazenda).
    """
    sim_time: AwareDatetime | None = None
    """
    Hora simulada do tick mais recente.
    """
    day: Annotated[int, Field(ge=1, title="Day")]
    """
    Dia simulado (dia agrícola, ADR-0018), começando em 1.
    """
    phase: Annotated[str, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")]
    """
    Fase do dia; `desconhecida` antes do primeiro evento de fase.
    """
    date: date_aliased | None = None
    """
    A data do calendário do ano acelerado (ADR-0067), da última mudança de fase; ausente sem ano declarado.
    """
    season: Annotated[
        str | None, Field(max_length=64, pattern="^[a-z][a-z0-9_]*$", title="Token")
    ] = None
    """
    A estação da data; ausente sem ano declarado.
    """
    session: Annotated[ObserverSession | None, Field(title="ObserverSession")] = None
    clock: Annotated[ObserverClock, Field(title="ObserverClock")]
    """
    Vazio até o session.started; a pausa é estado, não modo (ADR-0026).
    """
    pulse: Annotated[ObserverPulse | None, Field(title="ObserverPulse")] = None
    """
    O último pulso do kernel (ADR-0051): o tick de verdade, mesmo sem evento. `alive` vira falso depois de 3 pulsos perdidos. Ausente até o primeiro pulso.
    """
    weather: dict[str, Token]
    """
    Condição do clima por dia (a chave é o número do dia).
    """
    entities: dict[str, ObserverEntity]
    containers: dict[str, dict[str, ContainersAdditionalProperty]]
    motion: dict[str, ObserverMotion]
    actions: dict[str, ObserverAction]
    needs: dict[str, dict[str, NeedsAdditionalProperty]]
    """
    Último valor exato recebido de cada necessidade, por avatar.
    """
    asleep: dict[str, bool]
    sleep: dict[str, ObserverSleep] | None = None
    """
    O sono em andamento, por avatar: quando começou, o tick previsto para acordar e a cama, se houver (ADR-0052). Só com `sleep.started.v2`.
    """
    controllers: dict[str, ControllerRef]
    """
    Quem controla cada avatar.
    """
    memory: dict[str, ObserverMemory] | None = None
    """
    O caderno de cada avatar com controlador LLM (ADR-0060): as crenças atuais, as últimas anotações e a última reflexão, projetados dos eventos memory.*.
    """
    costs: Annotated[ObserverCosts | None, Field(title="ObserverCosts")] = None
    """
    O que as chamadas de modelo custaram (ADR-0074), projetado dos eventos llm.call.completed cobrados e dos avisos ops.budget.*: por controlador, o gasto do último dia com chamadas e o total; e o último aviso do orçamento. Só a visão do operador o vê; e o sinal de vida da guarda (ADR-0080).
    """
    phone: Annotated[ObserverPhone | None, Field(title="ObserverPhone")] = None
    """
    O último sinal de vida da central do telefone (o M29, ADR-0098, passo 7): se há um telefone pareado e, enquanto vale, o código do "Ligar o telefone". `alive` vira falso depois de 3 sinais perdidos, e o código some com ele. Só a visão do operador o vê; ausente num mundo sem a central.
    """
    fos: Annotated[ObserverFos | None, Field(title="ObserverFos")] = None
    """
    O último sinal de vida do FOS 9000 (o M36, ADR-0107): o estado da máquina na sala, que todas as visões veem, e quantas coisas esperam a revisão, só para quem revisa. `alive` vira falso depois de 3 sinais perdidos. Ausente num mundo sem o acervo.
    """
    workshop: Annotated[ObserverWorkshop | None, Field(title="ObserverWorkshop")] = None
    """
    A oficina do dev (ADR-0080), projetada dos eventos workshop.*: o último passo de cada dev, que acende o monitor da mesa (lendo, testes verdes ou vermelhos), e a última chamada de cada robô, que o anima na bancada.
    """
    decisions: dict[str, ObserverDecision]
    metrics: dict[str, dict[str, float | dict[str, float]]] | None = None
    """
    As métricas dos últimos dias simulados (no máximo 8), por dia e por id; com agrupamento, um valor por grupo (ADR-0054).
    """


class RealtimeWelcomeV1(BaseModel):
    """
    Primeira mensagem do gateway para a UI: o estado do mundo e a linha do tempo recente (ADR-0050).
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    type: Literal["campsverso.realtime.welcome.v1"]
    worldid: Annotated[str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$")]
    view: Literal["player", "operator"]
    """
    player: world e agent do avatar; operator: também internal e observer.
    """
    avatar_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O avatar que esta conexão acompanha.
    """
    person: Person | None = None
    """
    Quem está na tela, pela sessão (o M33, ADR-0104): sem o login, o proprietário local. O papel decide a visão e os comandos no servidor.
    """
    people: Annotated[dict[str, PeopleAdditionalProperty] | None, Field(max_length=100)] = None
    """
    O nome de cada pessoa pelo login, para a tela dizer com quem está o avatar ("o gerente está com Fulano").
    """
    build: Build | None = None
    """
    A versão do código que o gateway roda (ADR-0083), quando o supervisor a diz: a placa da parede e o HUD. Sem ela, a tela não mostra placa.
    """
    screen: Annotated[WelcomeScreen | None, Field(title="WelcomeScreen")] = None
    """
    A tela que o cartucho do mundo pede (ADR-0109): a moldura e o painel ao lado do mapa. Sem ela, a tela decide pelo que há no mundo: o quadro dos pedidos faz dele um escritório.
    """
    notice: RealtimeNoticeV1 | None = None
    """
    O último aviso do supervisor, de até dois minutos atrás (a parte 5 do M25): a tela que reconecta no meio de uma troca sabe que é uma troca.
    """
    alerts: Annotated[list[RealtimeAlert] | None, Field(max_length=32)] = None
    """
    Os alertas de agora do escritório vivo (ADR-0100): o que falta e o serviço que ficou fora. Só vai quando há algum.
    """
    login_required: bool | None = None
    """
    O gateway pede o login (o M33, ADR-0104): quem está na tela entrou com a senha e pode sair pelo /sair. Falso, ou ausente, é o proprietário local, sem sessão para encerrar, e a tela não mostra quem entrou.
    """
    idle_release_seconds: Annotated[int | None, Field(ge=60, le=86400)] = None
    """
    Quanto tempo a tela espera sem mouse, teclado ou toque, com o avatar assumido, antes de soltá-lo (o plano do M32, §7; ADR-0103): a tela bloqueada não segura o gerente, e a mente dele volta a telefonar. A tela avisa um minuto antes. Só vai quando o gateway solta por inatividade (no escritório).
    """
    commands: list[Command]
    """
    Tipos de comando que esta conexão pode mandar.
    """
    state: Annotated[ObserverState, Field(title="ObserverState")]
    """
    O mundo como se vê de fora, montado só com eventos publicados (ADR-0050). Genérico e sem nada de desenho: posições em tiles, trajetos em ticks, o que é do cartucho chega como atributo. Não carrega null: atributo nulo é atributo ausente, porque no merge patch null apaga.
    """
    events: Annotated[list[EnvelopeV1], Field(max_length=5000)]
    """
    As entradas mais recentes da linha do tempo, da mais antiga para a mais nova, já filtradas pela visão.
    """


class CmdOfficeProjectPlanV1(BaseModel):
    """
    O plano de um projeto, lido pelo publicador do `plano.yaml` da entrega do pedido do plano (o M35, ADR-0106). O kernel confere o plano (as funções, as dependências só para trás, os tamanhos) e publica o office.project.plan_proposed; o plano que não confere volta a quem planeja, com o motivo, no office.ticket.returned.
    """

    model_config = ConfigDict(
        extra="ignore",
    )
    ticket_id: Annotated[
        str, Field(max_length=64, pattern="^[a-z0-9]+(-[a-z0-9]+)*$", title="EntityId")
    ]
    """
    O pedido do plano, entregue.
    """
    plan: DataPlanoV1
    """
    O plano, como está no arquivo.
    """
