from dataclasses import dataclass, field
from pathlib import Path

import pytest

from campsverso_cartridge_api import (
    CartridgeManifest,
    CommandContext,
    ItemDef,
    MetricDef,
    Position,
    Rejection,
    WorldBuilder,
    WorldOps,
)
from campsverso_kernel import DefinitionError, RealTimePacer, build_world, resolve_chain
from campsverso_kernel.testing import LabCartridge, lab_map


@dataclass(frozen=True)
class Layer:
    manifest: CartridgeManifest
    items: tuple[str, ...] = ()
    override: bool = False
    calls: list[str] = field(default_factory=list[str])

    def contribute(self, world: WorldBuilder) -> None:
        self.calls.append(self.manifest.id)
        for item in self.items:
            world.define_item(ItemDef(item, "teste"), override=self.override)

    def rules_file(self) -> Path | None:
        return None


def test_cadeia_monta_da_base_para_o_topo() -> None:
    available = {
        "base": Layer(CartridgeManifest("base", "1.0.0")),
        "genero": Layer(CartridgeManifest("genero", "1.0.0", ("base",))),
        "cenario": Layer(CartridgeManifest("cenario", "1.0.0", ("genero",))),
    }
    chain = resolve_chain("cenario", available)
    assert [c.manifest.id for c in chain] == ["base", "genero", "cenario"]


def test_ciclo_e_cartucho_ausente_falham_na_carga() -> None:
    cyclic = {
        "a": Layer(CartridgeManifest("a", "1.0.0", ("b",))),
        "b": Layer(CartridgeManifest("b", "1.0.0", ("a",))),
    }
    with pytest.raises(DefinitionError, match="ciclo"):
        resolve_chain("a", cyclic)
    with pytest.raises(DefinitionError, match="não encontrado"):
        resolve_chain("x", cyclic)


def test_nome_repetido_sem_override_falha_e_com_override_substitui() -> None:
    lab = LabCartridge()
    repeated = {"lab": lab, "top": Layer(CartridgeManifest("top", "1.0.0", ("lab",)), ("pedra",))}
    with pytest.raises(DefinitionError, match="repetido sem override"):
        build_world("top", repeated)
    replaced = {
        "lab": lab,
        "top": Layer(CartridgeManifest("top", "1.0.0", ("lab",)), ("pedra",), override=True),
    }
    definition = build_world("top", replaced)
    assert definition.items["pedra"].category == "teste"
    assert [m.id for m in definition.chain] == ["lab", "top"]


def test_acumulador_converte_tempo_real_em_ticks_sem_perder_o_resto() -> None:
    pacer = RealTimePacer(tick_seconds=60, scale=72)  # 1 tick a cada 0,8333 s reais
    assert pacer.ticks_for(0.5) == 0
    assert pacer.ticks_for(0.5) == 1
    assert sum(pacer.ticks_for(0.1) for _ in range(100)) == 12


@dataclass(frozen=True)
class MetricLayer:
    """Uma camada que só acrescenta métricas (ADR-0054)."""

    manifest: CartridgeManifest
    metrics: tuple[MetricDef, ...]

    def contribute(self, world: WorldBuilder) -> None:
        for metric in self.metrics:
            world.add_metric(metric)

    def rules_file(self) -> Path | None:
        return None


def test_o_laco_dorme_so_ate_a_proxima_virada() -> None:
    """ADR-0081: a 1x, com o tick de 250 ms, o laço acordado por um comando volta a dormir só até
    a virada do tick, e não um tick inteiro a partir dali."""
    pacer = RealTimePacer(0.25, 1.0)
    assert pacer.seconds_to_next_tick() == 0.25
    assert pacer.ticks_for(0.1) == 0
    assert abs(pacer.seconds_to_next_tick() - 0.15) < 1e-9
    assert pacer.advance_early()  # o tick antecipado deixa uma dívida: a virada vem depois
    assert abs(pacer.seconds_to_next_tick() - 0.4) < 1e-9
    pacer.scale = 2.0
    assert abs(pacer.seconds_to_next_tick() - 0.2) < 1e-9


def test_metricas_em_camadas_e_conferidas_na_carga() -> None:
    touches = MetricDef(
        "toques",
        "Toques",
        "count",
        event="campsverso.action.completed.v1",
        where={"action": "touch"},
    )
    energy = MetricDef("energia_max", "Pico de energia", "max_need", need="energia")
    top = MetricLayer(CartridgeManifest("top", "1.0.0", ("lab",)), (touches, energy))
    definition = build_world("top", {"lab": LabCartridge(), "top": top})
    assert [m.id for m in definition.metrics] == ["toques", "energia_max"]

    wrong = (
        MetricDef("x", "X", "count", event="campsverso.farm.inexistente.v1"),
        MetricDef("y", "Y", "max_need", need="sede"),
        MetricDef("z", "Z", "item", item="ouro"),
    )
    for metric, problem in zip(wrong, ("contratos", "necessidade", "item"), strict=True):
        layer = MetricLayer(CartridgeManifest("top", "1.0.0", ("lab",)), (metric,))
        with pytest.raises(DefinitionError, match=problem):
            build_world("top", {"lab": LabCartridge(), "top": layer})


def test_tick_antecipado_desconta_do_tempo_real_e_so_um_por_vez() -> None:
    """ADR-0057: o antecipado não cria tick a mais; com a dívida em aberto, o próximo espera."""
    pacer = RealTimePacer(60, 1.0)
    assert pacer.ticks_for(10) == 0
    assert pacer.advance_early() is True
    assert pacer.advance_early() is False  # dívida em aberto
    assert pacer.ticks_for(50) == 0  # completaria o primeiro tick: ele já rodou antes da hora
    assert pacer.ticks_for(60) == 1  # o segundo vem na hora normal
    assert pacer.advance_early() is True  # dívida paga: pode antecipar de novo


# ----------------------------------------------------------------- variantes do mapa (ADR-0070)


@dataclass(frozen=True)
class Variants:
    """Um cenário sobre o laboratório que oferece outro mapa: o mesmo, sem a caixa."""

    manifest: CartridgeManifest = field(
        default_factory=lambda: CartridgeManifest("sitio", "1.0.0", ("lab",))
    )

    def contribute(self, world: WorldBuilder) -> None:
        other = lab_map()
        other["layers"][1]["objects"] = other["layers"][1]["objects"][:1]
        world.add_map_variant("b", other)

    def rules_file(self) -> Path | None:
        return None


def test_o_mundo_escolhe_a_variante_do_mapa_pelo_nome() -> None:
    chain = {"lab": LabCartridge(), "sitio": Variants()}
    base = build_world("sitio", chain)
    assert base.grid.map_id == "sitio"
    assert "box" in base.spawns
    variant = build_world("sitio", chain, map_variant="b")
    assert variant.grid.map_id == "sitio-b"
    assert "box" not in variant.spawns
    with pytest.raises(DefinitionError, match="não tem a variante de mapa 'z' \\(b\\)"):
        build_world("sitio", chain, map_variant="z")


def test_o_nome_da_variante_cabe_no_id_do_mapa() -> None:
    class Bad(Variants):
        def contribute(self, world: WorldBuilder) -> None:
            world.add_map_variant("Rio Leste", lab_map())

    with pytest.raises(DefinitionError, match="nome de variante do mapa inválido"):
        build_world("sitio", {"lab": LabCartridge(), "sitio": Bad()})


@dataclass(frozen=True)
class Report:
    """Um comando de cartucho de teste (ADR-0084)."""

    type: str

    def apply(self, ctx: CommandContext, ops: WorldOps) -> Rejection | None:
        return None


@dataclass(frozen=True)
class CommandLayer:
    manifest: CartridgeManifest
    command: str

    def contribute(self, world: WorldBuilder) -> None:
        world.add_command(Report(self.command))

    def rules_file(self) -> Path | None:
        return None


def test_o_comando_do_cartucho_e_do_dominio_dele_e_esta_nos_contratos() -> None:
    """ADR-0084: um cartucho só declara comandos do próprio domínio (ou de uma biblioteca que ele
    usa), e só os que existem em contracts/ como comando."""
    office = "campsverso.cmd.office.pull_request.report.v1"
    for top, command, problem in (
        ("outro", office, "domínio"),  # o comando do escritório num mundo sem o escritório
        ("office", "campsverso.cmd.office.inexistente.v1", "contracts"),
        ("office", "campsverso.office.ticket.pr_opened.v1", "domínio"),  # um evento, não comando
    ):
        layer = CommandLayer(CartridgeManifest(top, "1.0.0", ("lab",)), command)
        with pytest.raises(DefinitionError, match=problem):
            build_world(top, {"lab": LabCartridge(), top: layer})
    layer = CommandLayer(CartridgeManifest("office", "1.0.0", ("lab",)), office)
    definition = build_world("office", {"lab": LabCartridge(), "office": layer})
    assert list(definition.commands) == [office]


@dataclass(frozen=True)
class VariantLayer:
    """Uma camada com uma variante do mapa que troca dados e a entrada (ADR-0107)."""

    manifest: CartridgeManifest

    def contribute(self, world: WorldBuilder) -> None:
        world.merge_data("lab", {"porta": {"x": 1}, "outro": 7})
        world.add_map_variant(
            "b", lab_map(), data={"lab": {"porta": {"x": 2}}}, enters_at=Position(2, 2)
        )

    def rules_file(self) -> Path | None:
        return None


def test_a_variante_do_mapa_troca_so_o_que_ela_diz() -> None:
    chain = {
        "lab": LabCartridge(),
        "top": VariantLayer(CartridgeManifest("top", "1.0.0", ("lab",))),
    }
    plain, other = build_world("top", chain), build_world("top", chain, map_variant="b")
    assert plain.data["lab"]["porta"] == {"x": 1}
    assert (other.data["lab"]["porta"], other.data["lab"]["outro"]) == ({"x": 2}, 7)
    assert other.grid.map_id == "top-b"
    # Só quem entra por uma porta muda de porta; os do laboratório nascem no mundo.
    assert [a.enters_at for a in other.avatars.values()] == [
        a.enters_at for a in plain.avatars.values()
    ]


def test_os_parametros_do_mundo_chegam_ao_cartucho_sem_o_kernel_ler() -> None:
    """O M38 (ADR-0110): o arquivo do mundo dá parâmetros ao cartucho (`parametros:`), e o kernel só
    os entrega; sem eles, o cartucho vê um mapa vazio."""
    seen: list[dict[str, object]] = []

    @dataclass(frozen=True)
    class Reader(LabCartridge):
        def contribute(self, world: WorldBuilder) -> None:
            seen.append(dict(world.parameters))
            super().contribute(world)

    build_world("lab", {"lab": Reader()}, parameters={"elenco": ["ana"]})
    build_world("lab", {"lab": Reader()})
    assert seen == [{"elenco": ["ana"]}, {}]
