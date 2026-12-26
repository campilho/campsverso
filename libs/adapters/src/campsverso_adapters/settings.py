"""Configuração do ambiente (`config/env/*.yaml`) e dos mundos (`config/worlds/*.yaml`).

Só as raízes de composição (main.py) e os testes leem estes arquivos; os serviços recebem valores.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any, Literal, cast

import yaml

from campsverso_adapters.bus_nats import StreamSpec
from campsverso_adapters.cartridge_files import CartridgeFiles
from campsverso_adapters.fichas import dev_names, fichas_dir, read_fichas
from campsverso_adapters.model_metered import ModelPrices
from campsverso_adapters.model_recording import RecordingMode
from campsverso_contracts.models import DataFichaV1
from campsverso_ports import HARNESSES, ROLES, Effort, Permissions, Role

EFFORTS = ("low", "medium", "high", "xhigh", "max")
RECORDING_MODES = ("live", "record", "replay")

_DURATION = re.compile(r"^(\d+)([smhd])$")
_SIZE = re.compile(r"^(\d+)(B|KiB|MiB|GiB|TiB)$")
_SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
_BYTES = {"B": 1, "KiB": 1 << 10, "MiB": 1 << 20, "GiB": 1 << 30, "TiB": 1 << 40}


def duration_seconds(value: str) -> int:
    match = _DURATION.match(value)
    if match is None:
        raise ValueError(f"duração inválida: {value!r} (use 30d, 12h, 90m ou 45s)")
    return int(match[1]) * _SECONDS[match[2]]


def size_bytes(value: str) -> int:
    match = _SIZE.match(value)
    if match is None:
        raise ValueError(f"tamanho inválido: {value!r} (use 512MiB, 1GiB...)")
    return int(match[1]) * _BYTES[match[2]]


@dataclass(frozen=True, slots=True)
class NatsSettings:
    url: str
    duplicate_window_seconds: int
    streams: tuple[StreamSpec, ...]


@dataclass(frozen=True, slots=True)
class GatewaySettings:
    host: str = "127.0.0.1"  # só local na v0.1, sem login (ADR-0050)
    port: int = 8765
    # O mapa, a arte e a tela de cada cartucho saem da pasta dele (ADR-0109).
    cartridges: CartridgeFiles = field(default_factory=lambda: CartridgeFiles(Path("cartridges")))
    ui_dir: Path | None = None  # UI compilada; sem ela, a UI roda pelo Vite (make ui)
    # No escritório, o gerente assumido volta à mente (o plano do M32, §7; ADR-0103): sem nenhuma
    # tela conectada por `release_after_seconds`, pelo gateway; e sem mouse, teclado ou toque por
    # `release_idle_minutes`, pela própria tela. Zero desliga cada um.
    release_after_seconds: float = 120.0
    release_idle_minutes: float = 10.0
    # A entrada com a senha (o M33, ADR-0104): desligada no sandbox e nos testes, em que toda tela
    # é o proprietário local; ligada no escritório vivo. As pessoas ficam fora do git.
    login: bool = False
    people: Path = Path("privado/pessoas.json")
    # A rede de casa (o M33, ADR-0104): desligada, o gateway só escuta na própria máquina; ligada,
    # escuta também na rede, em `lan_port`, só com o login e só com HTTPS, pelo certificado do
    # `make certificado`. O endereço local continua para o supervisor e a tela do Mac.
    lan: bool = False
    lan_port: int = 8766
    certificate: Path = Path("privado/certificado")


@dataclass(frozen=True, slots=True)
class PerceptionSettings:
    deltas_for: tuple[str, ...] = ("llm",)  # tipos de controlador que recebem deltas (ADR-0056)
    snapshot_every: int = 20  # uma foto a cada N deltas


@dataclass(frozen=True, slots=True)
class WorkshopSettings:
    """A oficina do dev (ADR-0080): onde ficam os espaços de trabalho e as entregas, e a lista de
    palavras proibidas, fora do git (`privado/`)."""

    root: Path  # os clones, por mundo e por pedido
    deliveries: Path  # os patches entregues
    forbidden_words: Path | None = None


@dataclass(frozen=True, slots=True)
class ComputerSettings:
    """Os computadores dos devs (ADR-0096): a imagem que sai da receita, os tetos de cada um, onde
    a porteira acha a porta das mãos e a porta fixa de cada dev no Mac."""

    image: str
    gate_ports: Mapping[str, int]
    gate_host: str = "host.lima.internal"
    add_host: str | None = None
    memory: str = "3g"
    cpus: str = "4"
    prefix: str = "campsverso"
    docker: tuple[str, ...] = ("docker",)


@dataclass(frozen=True, slots=True)
class KnowledgeSettings:
    """O acervo da organização (o M36, ADR-0107): a pasta das organizações, o teto por mês do FOS e
    os modelos: o que responde e o que escreve o resumo das fichas."""

    dir: Path = Path("data/organizacao")
    usd_per_month: float = 10.0
    model: str | None = None
    writer: str | None = None


@dataclass(frozen=True, slots=True)
class EnvSettings:
    data_dir: Path
    archive_dir: Path
    validate_events: bool
    nats: NatsSettings
    snapshot_every_minutes: int  # em minutos simulados; o kernel converte pelo tick do cartucho
    snapshot_keep_full: int
    archive_compress_after_days: int
    gateway: GatewaySettings = field(default_factory=GatewaySettings)
    pulse_seconds: float = 1.0  # pulso do kernel (ADR-0051); 0 desliga
    perception: PerceptionSettings = field(default_factory=PerceptionSettings)
    models: Mapping[str, ModelPrices] = field(default_factory=dict[str, ModelPrices])  # ADR-0058
    routes: Mapping[str, str] = field(default_factory=dict[str, str])  # OpenRouter (ADR-0074)
    # O provedor direto de cada modelo que fala o formato da Anthropic noutro endereço: a DeepSeek
    # (o M38, ADR-0110). A tabela dos endereços e das chaves está em `model_routes.py`.
    direct: Mapping[str, str] = field(default_factory=dict[str, str])
    # O provedor flex de cada modelo na OpenRouter, pela metade do preço (ADR-0074, decisão 28).
    flex_routes: Mapping[str, str] = field(default_factory=dict[str, str])
    workshop: WorkshopSettings | None = None  # a oficina (ADR-0080); None: data/oficina, sem lista
    computer: ComputerSettings | None = None  # os computadores dos devs (ADR-0096); None: nenhum
    knowledge: KnowledgeSettings = field(default_factory=KnowledgeSettings)  # o acervo (ADR-0107)


type ClockMode = Literal["continuous", "max"]


@dataclass(frozen=True, slots=True)
class BudgetSettings:
    usd_per_sim_day: float  # teto por dia simulado (ADR-0058)
    usd_total: float  # teto do mundo inteiro
    usd_per_ticket: float | None = None  # teto por pedido do escritório (ADR-0080)
    # No teto do dia e no total: `pause` pausa o mundo (as fazendas); `mind_off` deixa o mundo
    # seguir, e a mente desliga (o escritório, ADR-0080); `pause_sessions` para só as sessões das
    # mãos, e a conversa segue (o escritório desde o M32, ADR-0103).
    on_exceeded: Literal["pause", "mind_off", "pause_sessions"] = "pause"


@dataclass(frozen=True, slots=True)
class CodeHostSettings:
    """O repositório de fora do escritório (ADR-0083): onde o publicador abre os PRs do dev.

    `github` fala com o GitHub como o App do dev, com a chave num arquivo fora do git (`privado/`),
    que só o `openssl` lê; `memory` é o GitHub falso, para o sandbox sem a chave."""

    host: Literal["github", "memory"]
    repo: str  # dono/nome
    app_id: int | None = None
    installation_id: int | None = None
    key: Path | None = None  # a chave do App; relativa à raiz do repositório
    poll_seconds: float = 60.0  # a volta do vigia
    # O revisor de outra família (parte 3 do M25): os modelos em ordem, o plano A e a reserva;
    # cada um precisa de preço na tabela `models` do ambiente. Vazio: nenhuma revisão.
    reviewers: tuple[str, ...] = ()
    # O começo dos ramos do dev: `dev/` no escritório vivo (`dev/pedido-N`); o sandbox usa um só
    # dele (`dev/sandbox-<pasta>/`), para os pedidos de números iguais não caírem no mesmo ramo.
    branch_prefix: str = "dev/"
    # O dev no ramo, num escritório com vários devs (ADR-0093): `dev/m03/kenji/pedido-1`.
    branch_by_dev: bool = False
    # O nome do dev no título do PR e no autor do commit (3/dez), pelo id; sem ele, o id com a
    # primeira letra maiúscula. O nome com acento, como o da Lívia, vem daqui.
    names: Mapping[str, str] = field(default_factory=dict[str, str])


@dataclass(frozen=True, slots=True)
class PhoneSettings:
    """A linha do telefone do mundo (o M29, ADR-0098): a central manda as mãos levantadas ao celular
    do usuário e traz a resposta. Ela só liga com o token do bot no `.env` (`TELEGRAM_BOT_TOKEN`);
    sem ele, ou sem esta seção, o processo só espera, como o publicador sem o `codehost`."""

    # O nome de cada dev na mensagem ("Lívia pergunta no pedido 4"), pelo id; sem ele, os nomes do
    # `codehost`, e depois o id com a primeira letra maiúscula.
    names: Mapping[str, str] = field(default_factory=dict[str, str])
    wait_seconds: int = 25  # a espera longa de cada leitura da linha (o `getUpdates`)
    # Quem liga (o passo 4): a central só manda a mão que um destes avatares levou ao telefone.
    callers: tuple[str, ...] = ("gerente",)


@dataclass(frozen=True, slots=True)
class MindSettings:
    """O controlador LLM de um avatar (ADR-0059), lido na partida do processo `mind`."""

    id: str  # o controllerid, ex.: llm/camps
    mind: str  # a mente, pelo entry point campsverso.minds
    model: str  # precisa de preço na tabela `models` do ambiente (ADR-0058)
    effort: Effort | None
    max_tokens: int
    cassette_path: Path
    cassette_mode: RecordingMode
    memory_enabled: bool = True  # a memória baseline (ADR-0060); False devolve o M10
    memory_path: Path | None = None  # None: data_dir/<mundo>/memory/<avatar>.sqlite
    reflection_model: str | None = None  # None: o modelo das decisões
    reflection_effort: Effort | None = "medium"
    reflection_max_tokens: int = 16384
    # O sistema padrão do dev, quem programa os pedidos sem escolha na prancheta (ADR-0089;
    # ADR-0093, decisão 18): o harness (`api`, `claude_code`, `codex`) e o modelo dele. A mente
    # (`model`) e o sistema são independentes; sem `hands_model`, o sistema usa o modelo da mente.
    hands: str = "api"
    hands_model: str | None = None
    # Os perfis das mãos (o M38, ADR-0110): o esforço do perfil de executar e o perfil de planejar
    # (o desenho, o plano e o pedido que voltou além da conta), no mesmo sistema. Sem eles, o
    # modelo e o esforço de antes.
    hands_effort: Effort | None = None
    plan_model: str | None = None
    plan_effort: Effort | None = None
    # O teto de voltas de uma sessão das mãos (o M32, ADR-0103, decisão 11): None é o padrão da
    # porta (80); a prova do pedido grande o baixa para 25, para o pedido atravessar sessões.
    hands_turns: int | None = None
    # Os outros tetos da sessão (o M34, ADR-0105), da ficha ou do mundo: o custo estimado pelo
    # harness, em dólares, e o relógio, em minutos; None é o padrão da porta (US$ 4 e 45 minutos).
    hands_usd: float | None = None
    hands_minutes: int | None = None
    # O andar da decisão do gerente (o M35, ADR-0106, decisão 5), da ficha ou do mundo: sem o
    # modelo, a mente não decide os assuntos de um projeto, e eles esperam o proprietário na tela.
    decision_model: str | None = None
    decision_effort: Effort | None = "high"
    decision_max_tokens: int = 16384


@dataclass(frozen=True, slots=True)
class WorldSettings:
    worldid: str
    cartridge: str
    seed: int
    start: datetime
    mode: ClockMode
    scale: float | None  # None: a escala padrão do cartucho
    paused: bool
    rules_file: Path | None  # None: o arquivo de regras do cartucho
    controllers: dict[str, tuple[str, str]]  # avatar -> (tipo, id) no começo; vazio: o do cartucho
    budget: BudgetSettings | None = None  # tetos de gasto com modelos (ADR-0058)
    # Os controladores com `default: true` (o M29, o passo 8): o padrão deste mundo, para onde o
    # avatar volta ao ser devolvido, no lugar do do cartucho. O gerente de mente: o humano o assume
    # como hoje, e ao soltá-lo ele volta para a mente, e não para o telefonista por script.
    default_controllers: dict[str, tuple[str, str]] = field(
        default_factory=dict[str, tuple[str, str]]
    )
    minds: Mapping[str, MindSettings] = field(default_factory=dict[str, MindSettings])  # ADR-0059
    script: str = "farmer"  # o fazendeiro-script deste mundo (entry point campsverso.controllers)
    map: str | None = None  # a variante do mapa do cartucho (ADR-0070); None: o mapa dele
    # Os parâmetros que o cartucho lê ao montar o mundo (o M38, ADR-0110): no escritório, o elenco,
    # as funções e as mesas. Vazio: o mundo de sempre.
    parameters: Mapping[str, Any] = field(default_factory=dict[str, Any])
    helpers: tuple[str, ...] = ()  # os ajudantes do processo `helpers` (ADR-0072)
    helper_script: str = "ajudante"  # o script deles (entry point campsverso.controllers)
    # O relógio ancorado no real (ADR-0078): ao subir, o mundo salta até agora. Só no modo contínuo.
    anchor: Literal["wall"] | None = None
    # A oficina do dev (ADR-0080): o controlador do dev roda a sessão de passos antes da entrega.
    workshop: bool = False
    # A cadeira do jogador (ADR-0078): o avatar que a tela do jogador assume. No escritório, o
    # gerente: nenhum humano assume o dev.
    player: str = "camps"
    # O avatar que o script do mundo e a mente conduzem (ADR-0092): na fazenda, o próprio Camps, a
    # cadeira do jogador; no escritório, o dev (o Tiago), que nenhum humano assume.
    avatar: str = "camps"
    # Os devs que o script do mundo conduz, um runner para cada (ADR-0093): no escritório do M27, o
    # Tiago e o Kenji. Sem a lista, só o `avatar`. Cada mente acha o dela pela seção `minds`.
    devs: tuple[str, ...] = ()
    # A foto com o que aconteceu no meio-tempo (`perception.snapshot_events`, ADR-0080): a memória
    # do dev do escritório não perde o que houve entre o último delta e a foto.
    snapshot_events: bool = False
    # O repositório de fora (ADR-0083): a entrega vira um PR. None: as entregas ficam no depósito.
    codehost: CodeHostSettings | None = None
    # A linha do telefone (o M29, ADR-0098). None: a central só espera.
    phone: PhoneSettings | None = None
    # O computador do dev (ADR-0096): a oficina e as mãos moram num contêiner de cada dev, e não no
    # Mac. Pede a seção `computador` do ambiente.
    computer: bool = False
    # A organização dona do acervo (o M36, ADR-0107): o nome da pasta dela. None: sem o FOS 9000.
    organization: str | None = None
    # Os mundos de antes cujas memórias o FOS 9000 lê no arquivo, além das deste.
    memories_from: tuple[str, ...] = ()
    # As fichas das pessoas do cenário (o M34, ADR-0105), conferidas pelo schema: o nome de cada
    # dev, a mente e as mãos padrão. Um cartucho sem a pasta `fichas/` não tem nenhuma.
    fichas: Mapping[str, DataFichaV1] = field(default_factory=dict[str, DataFichaV1])
    # Os modelos que este mundo chama direto no laboratório, e não pela OpenRouter (a emenda de
    # 22/dez da ADR-0110, decisão 16): o modelo -> o provedor direto (`openai`, `google`). Vale por
    # cima do `direct` do ambiente; os provedores estão em `model_routes.py`.
    direct: Mapping[str, str] = field(default_factory=dict[str, str])


def for_world(env: EnvSettings, world: WorldSettings) -> EnvSettings:
    """O ambiente com os modelos diretos do mundo por cima dos do ambiente: quem lê as rotas
    (a mente, o revisor, a receita do supervisor) usa este, e não o ambiente puro."""
    if not world.direct:
        return env
    return replace(env, direct={**env.direct, **world.direct})


def _read(path: Path) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))


ROLE_VIEWS = ("operator", "player")
FICHA_PARTS = ("ficha", "instrucoes", "memorias")  # o M34 (ADR-0105, decisão 8)
FOS_RIGHTS = (  # o acervo (o M36, ADR-0107)
    "ask",
    "read",
    "read_reserved",
    "pending",
    "propose",
    "approve",
    "approve_rule",
    "memories",
    "reserve",
    "discard",
    "log",
)
COMMAND_TYPE = re.compile(r"^campsverso\.cmd\.[a-z0-9_]+(\.[a-z0-9_]+)+\.v[0-9]+$")
ACTION_NAME = re.compile(r"^[a-z][a-z0-9_]*$")  # o nome de uma ação (um token)


def load_roles(path: Path) -> dict[Role, Permissions]:
    """Os papéis do escritório (`config/papeis.yaml`; o M33, ADR-0104): os quatro, cada um com
    as visões e os comandos. Um papel a mais, a menos ou com uma visão que não existe é recusado."""
    doc = cast(Mapping[str, Any], _read(path).get("roles") or {})
    if set(doc) != set(ROLES):
        raise ValueError(f"{path}: os papéis são {', '.join(ROLES)}, e não {', '.join(doc)}")
    roles: dict[Role, Permissions] = {}
    for role in ROLES:
        spec = cast(Mapping[str, Any], doc[role])
        views = tuple(str(v) for v in cast(list[Any], spec.get("views") or []))
        commands = frozenset(str(c) for c in cast(list[Any], spec.get("commands") or []))
        if not views or any(v not in ROLE_VIEWS for v in views):
            raise ValueError(f"{path}: {role}.views é uma lista de {', '.join(ROLE_VIEWS)}")
        if any(not COMMAND_TYPE.match(c) for c in commands):
            raise ValueError(f"{path}: {role}.commands tem um tipo de comando errado")
        parts = frozenset(str(x) for x in cast(list[Any], spec.get("fichas") or ["ficha"]))
        if not parts <= set(FICHA_PARTS):
            raise ValueError(f"{path}: {role}.fichas é uma lista de {', '.join(FICHA_PARTS)}")
        denied = frozenset(str(a) for a in cast(list[Any], spec.get("denied_actions") or []))
        if any(not ACTION_NAME.match(a) for a in denied):
            raise ValueError(f"{path}: {role}.denied_actions tem um nome de ação errado")
        fos = frozenset(str(x) for x in cast(list[Any], spec.get("fos") or []))
        if not fos <= set(FOS_RIGHTS):
            raise ValueError(f"{path}: {role}.fos é uma lista de {', '.join(FOS_RIGHTS)}")
        roles[role] = Permissions(
            views=views,
            commands=commands,
            take=_flag(spec.get("take", False), f"{role}.take"),
            guest=_flag(spec.get("guest", False), f"{role}.guest"),
            fichas=parts,
            denied_actions=denied,
            fos=fos,
        )
    return roles


def _peak_hours(value: object, name: str) -> tuple[tuple[int, int], ...]:
    """As faixas de pico de um preço (o M38): `"01-04 06-10"`, em horas UTC, cada uma do começo ao
    fim, sem o fim."""
    if value is None:
        return ()
    found: list[tuple[int, int]] = []
    for part in str(value).split():
        start, _, end = part.partition("-")
        if not (start.isdigit() and end.isdigit() and 0 <= int(start) < int(end) <= 24):
            raise ValueError(f"{name}: faixa {part!r}; use horas UTC como 01-04")
        found.append((int(start), int(end)))
    return tuple(found)


def _flag(value: object, name: str) -> bool:
    """Um sim ou não da configuração: só `true` ou `false`, para um "no" do YAML não virar sim."""
    if not isinstance(value, bool):
        raise ValueError(f"{name} é true ou false, e não {value!r}")
    return value


def helper_minds_as_default(world: dict[str, Any], wanted: Sequence[str]) -> list[str]:
    """A mente de um ajudante, como o gerente de mente (o M29, o passo 8; ADR-0098, o adendo de
    6/dez), vira o padrão do avatar no arquivo do mundo, e o processo dos ajudantes o deixa: o
    kernel o põe com a mente, e o humano que o assume o devolve a ela. Muda o documento do mundo no
    lugar e diz os avatares mudados; sem uma mente de ajudante entre as que sobem, não muda nada."""
    minds = cast(dict[str, dict[str, Any]], world.get("minds") or {})
    helpers = cast(dict[str, Any], world.get("helpers") or {})
    ours = cast(list[str], helpers.get("avatars") or [])
    changed: list[str] = []
    for avatar, settings in sorted(minds.items()):
        if settings.get("mind") not in wanted or avatar not in ours:
            continue
        ours = [a for a in ours if a != avatar]
        controllers = cast(dict[str, Any], world.setdefault("controllers", {}))
        ref = str(settings.get("id") or f"llm/{avatar}")
        controllers[avatar] = {"type": "llm", "id": ref, "default": True}
        changed.append(avatar)
    if changed:
        helpers["avatars"] = ours
    return changed


def world_with_minds(source: Path, out: Path, wanted: Sequence[str]) -> Path | None:
    """O arquivo do mundo de uma pilha do escritório vivo com as mentes dela (o supervisor): com a
    mente de um ajudante, uma cópia em `out` com ela como o padrão do avatar; sem, nada (`None`),
    e a pilha usa o arquivo de sempre. Os caminhos de dentro do arquivo valem a partir da pasta do
    processo, e não da do arquivo, então a cópia pode morar em qualquer lugar."""
    world = dict(_read(source))
    if not helper_minds_as_default(world, wanted):
        return None
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(yaml.safe_dump(world, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return out


def load_env(path: Path, root: Path | None = None) -> EnvSettings:
    """Caminhos relativos valem a partir de `root` (padrão: o diretório atual)."""
    doc = _read(path)
    base = root or Path.cwd()
    nats = cast(Mapping[str, Any], doc["nats"])
    streams = cast(Mapping[str, Mapping[str, Any]], nats["streams"])
    snapshots = cast(Mapping[str, Any], doc["snapshots"])
    archive = cast(Mapping[str, Any], doc["archive"])
    gateway = cast(Mapping[str, Any], doc.get("gateway") or {})
    kernel = cast(Mapping[str, Any], doc.get("kernel") or {})
    perception = cast(Mapping[str, Any], doc.get("perception") or {})
    models = cast(Mapping[str, Mapping[str, Any]], doc.get("models") or {})
    release = cast(Mapping[str, Any], gateway.get("release") or {})
    shop = cast(Mapping[str, Any], doc.get("workshop") or {})
    data_dir = base / str(doc["data_dir"])
    forbidden = shop.get("forbidden_words")
    workshop = WorkshopSettings(
        root=base / str(shop["root"]) if shop.get("root") else data_dir / "oficina",
        deliveries=base / str(shop["deliveries"])
        if shop.get("deliveries")
        else data_dir / "entregas",
        forbidden_words=None if forbidden is None else base / str(forbidden),
    )
    box = cast(Mapping[str, Any] | None, doc.get("computador"))
    computer = (
        None
        if box is None
        else ComputerSettings(
            image=str(box["imagem"]),
            gate_ports={str(k): int(v) for k, v in cast(Mapping[str, Any], box["portas"]).items()},
            gate_host=str(box.get("host_da_porta", "host.lima.internal")),
            add_host=None if box.get("add_host") is None else str(box["add_host"]),
            memory=str(box.get("memoria", "3g")),
            cpus=str(box.get("nucleos", "4")),
            prefix=str(box.get("prefixo", "campsverso")),
            docker=tuple(str(x) for x in cast(list[Any], box.get("docker") or ["docker"])),
        )
    )
    fos = cast(Mapping[str, Any], doc.get("knowledge") or {})
    return EnvSettings(
        workshop=workshop,
        computer=computer,
        knowledge=KnowledgeSettings(
            dir=base / str(fos.get("dir") or "data/organizacao"),
            usd_per_month=float(fos.get("usd_per_month", 10.0)),
            model=None if fos.get("model") is None else str(fos["model"]),
            writer=None if fos.get("writer") is None else str(fos["writer"]),
        ),
        data_dir=base / str(doc["data_dir"]),
        archive_dir=base / str(archive["dir"]),
        validate_events=bool(doc.get("validate_events", True)),
        nats=NatsSettings(
            url=str(nats["url"]),
            duplicate_window_seconds=duration_seconds(str(nats["duplicate_window"])),
            streams=tuple(
                StreamSpec(
                    name=name,
                    subjects=tuple(str(s) for s in spec["subjects"]),
                    max_age_seconds=duration_seconds(str(spec["max_age"])),
                    max_bytes=size_bytes(str(spec["max_bytes"])),
                )
                for name, spec in streams.items()
            ),
        ),
        snapshot_every_minutes=int(snapshots["full_every_minutes"]),
        snapshot_keep_full=int(snapshots["keep_full"]),
        archive_compress_after_days=int(archive["compress_after_days"]),
        gateway=GatewaySettings(
            host=str(gateway.get("host", "127.0.0.1")),
            port=int(gateway.get("port", 8765)),
            cartridges=CartridgeFiles(base / "cartridges"),
            ui_dir=base / str(gateway["ui_dir"]) if gateway.get("ui_dir") else None,
            release_after_seconds=float(release.get("after_seconds", 120)),
            release_idle_minutes=float(release.get("idle_minutes", 10)),
            login=_flag(gateway.get("login", False), "gateway.login"),
            people=base / str(gateway.get("people", "privado/pessoas.json")),
            lan=_flag(gateway.get("lan", False), "gateway.lan"),
            lan_port=int(gateway.get("lan_port", 8766)),
            certificate=base / str(gateway.get("certificate", "privado/certificado")),
        ),
        pulse_seconds=float(kernel.get("pulse_seconds", 1.0)),
        perception=PerceptionSettings(
            deltas_for=tuple(str(t) for t in perception.get("deltas_for", ["llm"])),
            snapshot_every=int(perception.get("snapshot_every", 20)),
        ),
        models={
            str(name): ModelPrices(
                input_per_mtok=float(p["input_per_mtok"]),
                output_per_mtok=float(p["output_per_mtok"]),
                cache_read_per_mtok=float(p["cache_read_per_mtok"]),
                cache_write_per_mtok=float(p["cache_write_per_mtok"]),
                off_peak=float(p.get("off_peak", 1.0)),
                peak_utc=_peak_hours(p.get("peak_utc"), f"models.{name}.peak_utc"),
            )
            for name, p in models.items()
        },
        direct={str(name): str(p["direct"]) for name, p in models.items() if p.get("direct")},
        routes={
            str(name): str(p["openrouter"]) for name, p in models.items() if p.get("openrouter")
        },
        flex_routes={
            str(name): str(p["openrouter_flex"])
            for name, p in models.items()
            if p.get("openrouter_flex")
        },
    )


def world_fichas(
    fichas: Mapping[str, DataFichaV1], devs: Sequence[str], functions: Mapping[str, Any]
) -> dict[str, DataFichaV1]:
    """As fichas de um mundo (o M38, ADR-0110): as de quem não é dev e as dos devs dele, porque a
    pasta do cartucho tem também os de outros mundos (o Kenji, o Rafael e a Mei). As funções que o
    mundo dá (`parametros.funcoes`) valem por cima das da ficha, para o kernel, a mente e o gerente
    lerem a mesma equipe."""
    chosen: dict[str, DataFichaV1] = {}
    for ficha_id, ficha in sorted(fichas.items()):
        if ficha.role == "dev" and ficha_id not in devs:
            continue
        given = functions.get(ficha_id)
        if given is not None:
            doc = ficha.model_dump(mode="json", exclude_none=True)
            listed = [str(f) for f in cast(list[Any], given)]
            ficha = DataFichaV1.model_validate({**doc, "functions": listed})
        chosen[ficha_id] = ficha
    return chosen


def with_ficha(raw: Mapping[str, Any], ficha: DataFichaV1 | None) -> dict[str, Any]:
    """A mente de um avatar no mundo, com a ficha por baixo (o M34, ADR-0105, decisão 2): o modelo,
    o esforço, a memória e as mãos vêm da ficha, e o que o mundo diz vale por cima. O sandbox, as
    provas e a arena continuam trocando o modelo pelo mundo."""
    merged = dict(raw)
    if ficha is None:
        return merged
    if ficha.mind is not None:
        merged.setdefault("model", ficha.mind.model)
        if ficha.mind.effort is not None:
            merged.setdefault("effort", ficha.mind.effort)
        if ficha.mind.memory is not None:
            memory = dict(cast(Mapping[str, Any], raw.get("memory") or {}))
            memory.setdefault("enabled", ficha.mind.memory)
            merged["memory"] = memory
        if ficha.mind.decision is not None and "decision" not in raw:
            merged["decision"] = ficha.mind.decision.model_dump(exclude_none=True)
    session = None if ficha.limits is None else ficha.limits.session
    if session is not None:  # os tetos da sessão das mãos (o M34): o mundo troca por cima
        for key, value in (
            ("hands_turns", session.turns),
            ("hands_usd", session.usd),
            ("hands_minutes", session.minutes),
        ):
            if value is not None:
                merged.setdefault(key, value)
    if ficha.hands is not None and "hands" not in raw:
        # As mãos vão juntas: o mundo que troca o sistema não herda o modelo do sistema da ficha.
        merged["hands"] = ficha.hands.system
        if ficha.hands.model is not None:
            merged.setdefault("hands_model", ficha.hands.model)
        if ficha.hands.effort is not None:
            merged.setdefault("hands_effort", ficha.hands.effort)
        if ficha.hands.plan is not None and "plan" not in raw:
            merged["plan"] = ficha.hands.plan.model_dump(exclude_none=True)
    return merged


def _mind(avatar: str, raw: Mapping[str, Any], base: Path) -> MindSettings:
    effort = cast(Effort | None, raw.get("effort", "low"))
    if effort is not None and effort not in EFFORTS:
        raise ValueError(f"minds.{avatar}.effort inválido: {effort!r} (use {EFFORTS})")
    cassette = cast(Mapping[str, Any], raw.get("cassette") or {})
    mode = cast(RecordingMode, str(cassette.get("mode", "live")))
    if mode not in RECORDING_MODES:
        raise ValueError(f"minds.{avatar}.cassette.mode inválido: {mode!r} (use {RECORDING_MODES})")
    memory = cast(Mapping[str, Any], raw.get("memory") or {})
    reflection = cast(Mapping[str, Any], raw.get("reflection") or {})
    reflection_effort = cast(Effort | None, reflection.get("effort", "medium"))
    if reflection_effort is not None and reflection_effort not in EFFORTS:
        raise ValueError(f"minds.{avatar}.reflection.effort inválido: {reflection_effort!r}")
    decision = cast(Mapping[str, Any], raw.get("decision") or {})
    decision_effort = cast(Effort | None, decision.get("effort", "high"))
    if decision_effort is not None and decision_effort not in EFFORTS:
        raise ValueError(f"minds.{avatar}.decision.effort inválido: {decision_effort!r}")
    if not raw.get("model"):
        raise ValueError(f"minds.{avatar}: sem o modelo, no mundo ou na ficha")
    hands = str(raw.get("hands", "api"))
    if hands not in HARNESSES:
        raise ValueError(f"minds.{avatar}.hands inválido: {hands!r} (use {HARNESSES})")
    turns = raw.get("hands_turns")
    if turns is not None and (isinstance(turns, bool) or not isinstance(turns, int) or turns < 1):
        raise ValueError(f"minds.{avatar}.hands_turns inválido: {turns!r} (um inteiro positivo)")
    usd = raw.get("hands_usd")
    if usd is not None and (isinstance(usd, bool) or not isinstance(usd, int | float) or usd <= 0):
        raise ValueError(f"minds.{avatar}.hands_usd inválido: {usd!r} (um número positivo)")
    minutes = raw.get("hands_minutes")
    if minutes is not None and (
        isinstance(minutes, bool) or not isinstance(minutes, int) or minutes < 1
    ):
        raise ValueError(f"minds.{avatar}.hands_minutes inválido: {minutes!r} (minutos inteiros)")
    hands_effort = cast(Effort | None, raw.get("hands_effort"))
    if hands_effort is not None and hands_effort not in EFFORTS:
        raise ValueError(f"minds.{avatar}.hands_effort inválido: {hands_effort!r} (use {EFFORTS})")
    plan = cast(Mapping[str, Any], raw.get("plan") or {})
    plan_effort = cast(Effort | None, plan.get("effort"))
    if plan_effort is not None and plan_effort not in EFFORTS:
        raise ValueError(f"minds.{avatar}.plan.effort inválido: {plan_effort!r} (use {EFFORTS})")
    return MindSettings(
        id=str(raw.get("id") or f"llm/{avatar}"),
        mind=str(raw["mind"]),
        model=str(raw["model"]),
        effort=effort,
        max_tokens=int(raw.get("max_tokens", 1024)),
        cassette_path=base / str(cassette.get("path") or f"data/llm/{avatar}.jsonl"),
        cassette_mode=mode,
        memory_enabled=bool(memory.get("enabled", True)),
        memory_path=None if memory.get("path") is None else base / str(memory["path"]),
        reflection_model=cast(str | None, reflection.get("model")),
        reflection_effort=reflection_effort,
        reflection_max_tokens=int(reflection.get("max_tokens", 16384)),
        hands=hands,
        hands_model=cast(str | None, raw.get("hands_model")),
        hands_effort=hands_effort,
        plan_model=cast(str | None, plan.get("model")),
        plan_effort=plan_effort,
        hands_turns=turns,
        hands_usd=None if usd is None else float(usd),
        hands_minutes=minutes,
        decision_model=cast(str | None, decision.get("model")),
        decision_effort=decision_effort,
        decision_max_tokens=int(decision.get("max_tokens", 16384)),
    )


def newest_office(folder: Path = Path("config/worlds")) -> Path:
    """O mundo do escritório de maior número (`office-campsverso-<n>.yaml`): o padrão de quem não
    diz o mundo. O demo e o de teste não têm número. O escritório vivo não muda por aqui: o
    supervisor lembra o mundo dele no `estado.json`, e só troca com a troca pedida."""
    numbered = [
        (int(found.group(1)), path)
        for path in folder.glob("office-campsverso-*.yaml")
        if (found := re.fullmatch(r"office-campsverso-(\d+)", path.stem))
    ]
    if not numbered:
        raise FileNotFoundError(f"nenhum office-campsverso-<n>.yaml em {folder}")
    return max(numbered)[1]


def load_world(path: Path, root: Path | None = None) -> WorldSettings:
    doc = _read(path)
    clock = cast(Mapping[str, Any], doc.get("clock") or {})
    rules = doc.get("rules_file")
    mode = clock.get("mode", "continuous")
    if mode not in ("continuous", "max"):
        raise ValueError(f"modo de relógio inválido: {mode!r}")
    start = datetime.fromisoformat(str(doc["start"]))
    budget = cast(Mapping[str, Any] | None, doc.get("budget"))
    if start.tzinfo is None:
        raise ValueError("start precisa de fuso horário (ex.: 2026-10-10T06:00:00-03:00)")
    helpers = cast(Mapping[str, Any], doc.get("helpers") or {})
    anchor = clock.get("anchor")
    if anchor not in (None, "wall"):
        raise ValueError(f"clock.anchor inválido: {anchor!r} (use wall)")
    if anchor == "wall" and mode != "continuous":
        raise ValueError("clock.anchor: wall pede o modo contínuo (o mundo em tempo real)")
    perception = cast(Mapping[str, Any], doc.get("perception") or {})
    avatar = str(doc.get("avatar") or doc.get("player") or "camps")
    devs = tuple(str(a) for a in cast(list[Any], doc.get("devs") or [avatar]))
    parameters: Any = doc.get("parametros") or {}
    if not isinstance(parameters, Mapping):
        raise ValueError("parametros é um mapa, que o cartucho do mundo lê (o M38, ADR-0110)")
    fichas = world_fichas(
        read_fichas(fichas_dir(root or Path.cwd(), str(doc["cartridge"]))),
        devs,
        cast(Mapping[str, Any], cast(Mapping[str, Any], parameters).get("funcoes") or {}),
    )
    names = dev_names(fichas)  # o nome de cada dev, da ficha; o mundo pode pôr outro por cima
    organization = doc.get("organization")
    if organization is not None and not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(organization)):
        raise ValueError(f"organization inválida: {organization!r} (letras minúsculas e hífens)")
    direct: Any = doc.get("direto") or {}
    if not isinstance(direct, Mapping):
        raise ValueError("direto é um mapa: o modelo -> o provedor direto (ADR-0110, decisão 16)")
    return WorldSettings(
        direct={str(k): str(v) for k, v in cast(Mapping[str, Any], direct).items()},
        fichas=fichas,
        organization=None if organization is None else str(organization),
        memories_from=tuple(str(w) for w in cast(Sequence[Any], doc.get("memories_from") or ())),
        anchor=anchor,
        workshop=bool(doc.get("workshop", False)),
        computer=bool(doc.get("computador", False)),
        snapshot_events=bool(perception.get("snapshot_events", False)),
        player=str(doc.get("player") or "camps"),
        avatar=avatar,
        devs=devs,
        parameters=cast(Mapping[str, Any], parameters),
        helpers=tuple(str(a) for a in cast(list[Any], helpers.get("avatars") or [])),
        helper_script=str(helpers.get("script") or "ajudante"),
        worldid=str(doc["worldid"]),
        cartridge=str(doc["cartridge"]),
        script=str(doc.get("script") or "farmer"),
        map=None if doc.get("map") is None else str(doc["map"]),
        seed=int(doc["seed"]),
        start=start,
        mode=mode,
        scale=None if clock.get("scale") is None else float(clock["scale"]),
        paused=bool(clock.get("paused", False)),
        rules_file=None if rules is None else (root or Path.cwd()) / str(rules),
        controllers={
            str(avatar): (str(ref["type"]), str(ref["id"]))
            for avatar, ref in cast(
                Mapping[str, Mapping[str, Any]], doc.get("controllers") or {}
            ).items()
        },
        default_controllers={
            str(avatar): (str(ref["type"]), str(ref["id"]))
            for avatar, ref in cast(
                Mapping[str, Mapping[str, Any]], doc.get("controllers") or {}
            ).items()
            if ref.get("default") is True
        },
        budget=None if budget is None else _budget(budget),
        codehost=_codehost(doc.get("codehost"), root or Path.cwd(), names),
        phone=_phone(doc.get("phone"), names),
        minds={
            str(avatar): _mind(
                str(avatar), with_ficha(raw, fichas.get(str(avatar))), root or Path.cwd()
            )
            for avatar, raw in cast(Mapping[str, Mapping[str, Any]], doc.get("minds") or {}).items()
        },
    )


def _codehost(
    raw: Any, base: Path, names: Mapping[str, str] | None = None
) -> CodeHostSettings | None:
    if raw is None:
        return None
    doc = cast(Mapping[str, Any], raw)
    host = doc.get("host", "github")
    if host not in ("github", "memory"):
        raise ValueError(f"codehost.host inválido: {host!r} (use github ou memory)")
    repo = str(doc["repo"])
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError(f"codehost.repo inválido: {repo!r} (use dono/nome)")
    if host == "github" and not all(doc.get(k) for k in ("app_id", "installation_id", "key")):
        raise ValueError("codehost: o GitHub pede app_id, installation_id e key")
    return CodeHostSettings(
        host=host,
        repo=repo,
        app_id=None if doc.get("app_id") is None else int(doc["app_id"]),
        installation_id=None if doc.get("installation_id") is None else int(doc["installation_id"]),
        key=None if doc.get("key") is None else base / str(doc["key"]),
        poll_seconds=float(doc.get("poll_seconds", 60)),
        reviewers=tuple(str(m) for m in cast(list[Any], doc.get("reviewers") or [])),
        branch_prefix=_branch_prefix(str(doc.get("branch_prefix", "dev/"))),
        branch_by_dev=bool(doc.get("branch_by_dev", False)),
        names={**(names or {}), **_dev_names(doc.get("names"))},
    )


def _dev_names(raw: Any, where: str = "codehost") -> dict[str, str]:
    names = {str(k): str(v).strip() for k, v in cast(Mapping[Any, Any], raw or {}).items()}
    for dev, name in names.items():
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", dev) or not name:
            raise ValueError(f"{where}.names inválido: {dev!r}: {name!r} (use id: Nome)")
    return names


def _phone(raw: Any, names: Mapping[str, str] | None = None) -> PhoneSettings | None:
    if raw is None:
        return None
    doc = cast(Mapping[str, Any], raw)
    wait = int(doc.get("wait_seconds", 25))
    if not 0 <= wait <= 50:
        raise ValueError(f"phone.wait_seconds inválido: {wait} (de 0 a 50)")
    callers = tuple(str(a) for a in cast(list[Any], doc.get("callers") or ["gerente"]))
    if not all(re.fullmatch(r"[a-z0-9][a-z0-9_-]*", a) for a in callers):
        raise ValueError(f"phone.callers inválido: {list(callers)} (ids de avatares)")
    return PhoneSettings(
        names={**(names or {}), **_dev_names(doc.get("names"), "phone")},
        wait_seconds=wait,
        callers=callers,
    )


def _branch_prefix(prefix: str) -> str:
    if not re.fullmatch(r"dev/([a-z0-9][a-z0-9._-]*/)?", prefix):
        raise ValueError(f"codehost.branch_prefix inválido: {prefix!r} (use dev/ ou dev/<nome>/)")
    return prefix


def _budget(doc: Mapping[str, Any]) -> BudgetSettings:
    on_exceeded = doc.get("on_exceeded", "pause")
    if on_exceeded not in ("pause", "mind_off", "pause_sessions"):
        raise ValueError(
            f"budget.on_exceeded inválido: {on_exceeded!r} (use pause, mind_off ou pause_sessions)"
        )
    ticket = doc.get("usd_per_ticket")
    return BudgetSettings(
        usd_per_sim_day=float(doc["usd_per_sim_day"]),
        usd_total=float(doc["usd_total"]),
        usd_per_ticket=None if ticket is None else float(ticket),
        on_exceeded=on_exceeded,
    )
