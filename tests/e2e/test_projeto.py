"""Um projeto do começo ao fim, sem modelo (o M35, ADR-0106; o plano, §11): o dev-script planeja e
programa, o gerente-script faz o proprietário, o revisor é falso, e o repositório de fora é um git
de verdade numa pasta.

O projeto abre; o ramo nasce do `main`; o plano vira três pedidos em fila; cada entrega entra no
ramo só com as quatro travas; o achado grave volta sozinho ao dev; com a homologação, o PR final
abre contra o `main`, e só a mesclagem do humano promove o projeto."""

from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest

from campsverso_budget.ledger import BudgetLimits
from campsverso_codehost.reviewer import Review, ReviewInput, findings_of, parse
from campsverso_contracts import CONTRACT_TYPES, subject
from campsverso_kernel.replay import replay_day
from campsverso_ports import (
    MAIN,
    MergeConflictError,
    ModelCapabilities,
    ModelRequest,
    ModelResponse,
    ModelUsage,
)
from campsverso_testkit.git_host import GitCodeHost
from campsverso_testkit.oficina import example_office_repo
from campsverso_testkit.pipeline import Pipeline

PROJECT, BRANCH = "projeto-diario", "projeto/diario"
OPEN = {
    "slug": "diario",
    "title": "O diário da sala",
    "requirement": "Um diário do que acontece na sala, por dia.",
    "budget_usd": 5,
    "off_hours": False,
}
PLAN = """\
type: campsverso.data.plano.v1
project: projeto-diario
summary: O diário em três pedidos, um depois do outro.
tickets:
  - {id: formato, title: O formato do diário, acceptance: Um exemplo., size: P, function: programar}
  - id: escrita
    title: A escrita do diário
    acceptance: O dia de hoje escrito.
    size: P
    function: programar
    depends: [formato]
  - id: leitura
    title: A leitura do diário
    acceptance: O dia de ontem lido.
    size: P
    function: programar
    depends: [formato, escrita]
"""
ADJUST = "Falta o diário de ontem no alto da página."
SECOND = """\
type: campsverso.data.plano.v1
project: projeto-diario
summary: O ajuste, num pedido só.
tickets:
  - {id: ontem, title: O diário de ontem, acceptance: O de ontem, size: P, function: programar}
"""
HOMOLOGATE = "campsverso.cmd.office.project.homologate.v1"
HOMOLOGATION_FAIL = "campsverso.cmd.office.homologation.fail.v1"


class Reviewer:
    """O revisor falso: acha um defeito grave na primeira entrega da escrita, e só nela."""

    def __init__(self) -> None:
        self.read: list[tuple[str, str]] = []

    async def __call__(self, item: ReviewInput) -> Review:
        first = item.title not in [title for title, _ in self.read]
        self.read.append((item.title, item.head))
        grave = first and item.title == "A escrita do diário"
        text = "Veredito: mesclar\n\nTudo certo."
        if grave:
            text = "Veredito: devolver\n\n1. **grave** · docs/a.md:1 · escreve o dia errado."
        verdict, body, _ = parse(text)
        found = len(findings_of(body))
        return Review("google/gemini-4-neon", verdict, body, found, 0.02, False, None, "h")


def _facts(pipeline: Pipeline, name: str) -> list[dict[str, Any]]:
    return pipeline.of_type(f"office.{name}")


async def _turn(pipeline: Pipeline) -> None:
    """Dez minutos de mundo e uma volta do publicador, com o CI verde em todo PR novo."""
    service, host = pipeline.codehost, pipeline.host
    assert service is not None
    assert host is not None
    await pipeline.run_until(pipeline.core.tick + pipeline.day // 144)
    await service.retry_pending()
    await service.review_pending()
    for number in sorted(host.pulls):
        pull = await host.pull_request(number)
        if pull.state == "open" and pull.ci is None:
            host.set_ci(number, "success")
    await service.watch()
    await service.integrate()
    assert service.failure is None


async def _until(pipeline: Pipeline, name: str, count: int = 1) -> None:
    end = pipeline.core.tick + 2 * pipeline.day
    while len(_facts(pipeline, name)) < count:
        assert pipeline.core.tick < end, f"{name} não chegou a {count} em dois dias"
        await _turn(pipeline)


async def _homologate(pipeline: Pipeline, head: str, report: str | None = None) -> None:
    """O resultado da homologação, como o gateway o publica para o supervisor; com `report`, ela
    falhou. O contêiner de verdade é do `make ensaio-homologacao`."""
    command = HOMOLOGATE if report is None else HOMOLOGATION_FAIL
    info = CONTRACT_TYPES[command]
    envelope = {
        "specversion": "1.0",
        "id": pipeline.ids.new_id(),
        "source": f"/operator/{pipeline.worldid}",
        "type": command,
        "time": "2026-11-16T12:00:00.000Z",
        "datacontenttype": "application/json",
        "dataschema": info.dataschema,
        "worldid": pipeline.worldid,
        "cartridge": pipeline.cartridge,
        "seq": 0,
        "actor": "system/supervisor",
        "provenance": "simulated",
        "visibility": info.visibility,
        "data": {"project_id": PROJECT, "head": head} | ({"report": report} if report else {}),
    }
    await pipeline.bus.publish(subject(command, pipeline.worldid), envelope)


async def test_um_projeto_vai_do_pedido_ao_pr_final_sem_o_main(tmp_path: Path) -> None:
    repo = example_office_repo(tmp_path)
    host, reviewer = GitCodeHost(repo, tmp_path / "fora.git"), Reviewer()
    pipeline = Pipeline(
        cartridge="office_campsverso",
        workshop_repo=repo,
        codehost=True,
        project_host=host,
        reviewer=reviewer,
        dev_config={"plan": [PLAN, SECOND]},
        helper_config={"gerente": {"tickets": [], "project": OPEN, "adjust": ADJUST}},
    )
    main = host.main
    await pipeline.start()

    # O plano aprovado entra no ramo e vira três pedidos em fila.
    await _until(pipeline, "project.planned.v1")
    assert [t["title"] for t in _facts(pipeline, "ticket.created.v1")[1:]] == [
        "O formato do diário",
        "A escrita do diário",
        "A leitura do diário",
    ]
    await _until(pipeline, "project.integrated.v1", 4)

    # A fila: nenhum pedido sai antes de os anteriores dele entrarem no ramo.
    order: list[tuple[str, int]] = []
    for envelope in pipeline.envelopes:
        for name in ("taken.v1", "accepted.v1"):
            if envelope["type"] == f"campsverso.office.ticket.{name}":
                order.append((name[:5], int(envelope["data"]["number"])))
    numbers = [t["number"] for t in _facts(pipeline, "ticket.created.v1")]
    for before, after in pairwise(numbers[1:]):  # o plano não é uma dependência dos pedidos
        assert order.index(("accep", before)) < order.index(("taken", after))

    # O achado grave voltou sozinho, uma vez, e a entrega refeita passou de novo pelo revisor.
    (returned,) = _facts(pipeline, "ticket.returned.v2")
    assert (returned["number"], returned["via"]) == (numbers[2], "revisor")
    assert "**grave**" in returned["comment"]
    assert [t for t, _ in reviewer.read].count("A escrita do diário") == 2
    assert _facts(pipeline, "ticket.escalated.v1") == []

    # Tudo no ramo do projeto, e nada no `main`.
    files = host.files(BRANCH)
    assert {"docs/projetos/diario/requisito.md", "docs/projetos/diario/plano.yaml"} <= set(files)
    assert {f"docs/oficina/pedido-{n:03d}.md" for n in numbers} <= set(files)
    assert host.files(MAIN) == host.files(main)
    assert {p.base for p in host.pulls.values()} == {BRANCH}

    # A homologação da ponta falha: nasce um pedido de conserto, que entra no ramo como os outros.
    tip = await host.branch_head(BRANCH)
    assert tip is not None
    assert _facts(pipeline, "project.integrated.v1")[-1]["head"] == tip
    await _homologate(pipeline, tip, "Falhou em: os testes da tela.")
    await _until(pipeline, "project.homologation_failed.v1")
    (failed,) = _facts(pipeline, "project.homologation_failed.v1")
    assert (failed["head"], failed["last_ticket"]) == (tip, numbers[-1])
    await _until(pipeline, "project.integrated.v1", 5)
    assert _facts(pipeline, "project.integrated.v1")[-1]["number"] == failed["repair_ticket"]
    assert _facts(pipeline, "project.pr_opened.v1") == []

    # A ponta nova, com todos os pedidos dentro, passa, e isso abre o PR final.
    tip = await host.branch_head(BRANCH)
    assert tip is not None
    await _homologate(pipeline, tip)
    await _until(pipeline, "project.pr_opened.v1")
    assert _facts(pipeline, "project.homologated.v1")[-1]["complete"] is True
    number = _facts(pipeline, "project.pr_opened.v1")[0]["pull_request"]
    final = host.pulls[number]
    assert (final.branch, final.base, final.state) == (BRANCH, MAIN, "open")
    assert "5 pedido(s), 1 devolução(ões)" in host.bodies[number]
    for _ in range(3):
        await _turn(pipeline)
    assert host.pulls[number].state == "open"  # o publicador não o mescla

    # O proprietário testa e pede ajustes: mais uma rodada, no mesmo ramo e no mesmo PR final.
    await _until(pipeline, "project.planned.v1", 2)
    (adjusted,) = _facts(pipeline, "project.adjusted.v1")
    assert (adjusted["round"], adjusted["request"]) == (2, ADJUST)
    await _until(pipeline, "project.integrated.v1", 7)
    new = _facts(pipeline, "project.planned.v1")[-1]["numbers"]
    assert _facts(pipeline, "ticket.accepted.v1")[-1]["number"] == new[0]
    tip = await host.branch_head(BRANCH)
    assert tip is not None
    assert "O diário de ontem" in host.text(BRANCH, "docs/projetos/diario/plano.yaml")
    assert host.files(MAIN) == host.files(main)
    await _homologate(pipeline, tip)
    await _until(pipeline, "project.homologated.v1", 2)
    assert _facts(pipeline, "project.homologated.v1")[-1]["complete"] is True
    assert len(_facts(pipeline, "project.pr_opened.v1")) == 1

    # O humano mescla no GitHub: o projeto foi promovido.
    host.merge(number)
    await _until(pipeline, "project.promoted.v1")
    assert pipeline.of_type("world.command.rejected.v1") == []

    # O replay do primeiro dia dá o mesmo mundo.
    while pipeline.core.tick % pipeline.day:
        await pipeline.run_until((pipeline.core.tick // pipeline.day + 1) * pipeline.day)
    core = pipeline.core
    result = replay_day(
        core.definition,
        core.config,
        pipeline.version,
        pipeline.store,
        pipeline.blobs,
        pipeline.envelopes,
        1,
        pipeline.validator,
    )
    assert result.equal, result.first_difference()


class Expensive:
    """Um modelo falso que só lê, sem acabar nunca, e cobra dois dólares por passo da oficina."""

    def __init__(self) -> None:
        self.steps = 0

    @property
    def provider(self) -> str:
        return "roteiro"

    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities()

    async def count_tokens(self, request: ModelRequest) -> int:
        return 0

    async def complete(self, request: ModelRequest) -> ModelResponse:
        work = request.purpose == "workshop"
        self.steps += work
        use: dict[str, Any] = {
            "type": "tool_use",
            "id": f"t-{self.steps}",
            "name": "listar",
            "input": {},
        }
        return ModelResponse(
            content=[use if work else {"type": "text", "text": "Certo."}],
            stop_reason="tool_use" if work else "end_turn",
            usage=ModelUsage(10, 10, cost_usd=2.0 if work else 0.0),
            model=request.model,
            latency_ms=1,
        )


async def test_o_teto_do_projeto_pausa_as_sessoes_dele_e_o_escritorio_segue(
    tmp_path: Path,
) -> None:
    """A parte 5 (a decisão 9): o terceiro passo do plano passa dos cinco dólares do projeto; a
    sessão para, o dev estaciona o pedido, e o projeto fica pausado. O pedido solto do Kenji
    anda."""
    port = Expensive()
    loose = {
        "at": "09:20",
        "title": "Um pedido solto",
        "description": "Fora do projeto.",
        "acceptance": "Entregue.",
        "size": "P",
        "assignee": "kenji",
    }
    pipeline = Pipeline(
        cartridge="office_campsverso",
        controller="llm",
        port=port,
        workshop_repo=example_office_repo(tmp_path),
        budget=BudgetLimits(usd_per_sim_day=100.0, usd_total=100.0),
        helper_config={"gerente": {"tickets": [loose], "project": OPEN}},
    )
    guard, mind, w = pipeline.guard, pipeline.office_mind, pipeline.worldid
    assert guard is not None
    assert mind is not None

    async def heard(_: str, message: Any) -> None:
        mind.on_budget(message)

    async def warned(_: Any) -> None:
        await guard.announce_pulse(5.0)  # no escritório vivo, a cada cinco segundos

    await pipeline.bus.subscribe(f"campsverso.{w}.live.budget", heard)
    await pipeline.bus.consume(f"campsverso.{w}.observer.ops.>", "teste-avisos", warned)
    await pipeline.start()
    end = pipeline.core.tick + pipeline.day * 6 // 10
    await pipeline.run_until(end)

    assert port.steps == 3  # dois, quatro e seis dólares: nem um passo a mais
    notices = pipeline.of_type("ops.budget.threshold_reached.v3")
    assert [(n["scope"], n["threshold_pct"]) for n in notices] == [
        ("project", 50),
        ("project", 80),
        ("project", 100),
    ]
    (parked,) = _facts(pipeline, "ticket.parked.v1")
    assert parked["reason"].startswith("O teto de gasto do projeto estourou")
    limits = [d["limit"] for d in _facts(pipeline, "limit.reached.v1")]
    assert limits == ["teto_do_projeto"]
    board = pipeline.core.world.entity_map
    assert board[PROJECT].attributes["estado"] == "pausado"
    assert board[str(parked["ticket_id"])].attributes["estado"] == "travado"
    delivered = {d["ticket_id"] for d in _facts(pipeline, "ticket.delivered.v1")}
    assert delivered == {"pedido-002"}
    assert pipeline.core.paused is False


async def test_o_repositorio_de_fora_mescla_e_acusa_o_conflito_como_o_git(tmp_path: Path) -> None:
    host = GitCodeHost(example_office_repo(tmp_path), tmp_path / "fora.git")
    start = await host.publish_branch(BRANCH, host.main, {"a.md": "um\n"}, "o ramo")
    heads = [
        await host.publish_branch(f"dev/pedido-{n}", start, files, f"o pedido {n}")
        for n, files in enumerate(({"a.md": "dois\n"}, {"b.md": "b\n"}, {"a.md": "três\n"}), 1)
    ]
    for n in (1, 2, 3):
        await host.open_pull_request(f"dev/pedido-{n}", "t", "c", base=BRANCH)
    await host.merge_pull_request(1, heads[0], "um")
    tip = await host.merge_pull_request(2, heads[1], "dois")
    with pytest.raises(MergeConflictError):
        await host.merge_pull_request(3, heads[2], "três")
    assert await host.branch_head(BRANCH) == tip
    # Refeita sobre a ponta nova, a mesma entrega entra.
    again = await host.publish_branch("dev/pedido-3", tip, {"a.md": "três\n"}, "r", join_base=True)
    assert await host.merge_pull_request(3, again, "três") != tip
    assert "b.md" in host.files(BRANCH)
