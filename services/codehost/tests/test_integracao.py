"""A integração no ramo do projeto e o PR final (o M35, ADR-0106), sem o kernel: as quatro travas, o
conflito, a base que nunca é o `main` e o relatório. O ciclo inteiro está em
`tests/e2e/test_projeto.py`."""

import asyncio
from collections.abc import Mapping
from typing import Any

import pytest
from hypothesis import given
from hypothesis import strategies as st

from campsverso_adapters import (
    FakeWallClock,
    InMemoryBus,
    MemoryBlobStore,
    MemoryCodeHost,
    MemoryTelemetry,
    SequentialUuid7Ids,
)
from campsverso_codehost import ci
from campsverso_codehost.projects import Gates, days_between
from campsverso_codehost.reviewer import Review, ReviewInput
from campsverso_codehost.service import (
    APPROVED,
    CONFLICT_TRIES,
    CREATED,
    DELIVERED,
    ESCALATED,
    PR_MERGED,
    PR_OPENED,
    PROJECT_ADJUSTED,
    PROJECT_ARCHIVED,
    PROJECT_HOMOLOGATED,
    PROJECT_OPENED,
    PROJECT_PR_OPENED,
    PROJECT_REPORT,
    REPORT,
    RETURNED,
    REVIEWED,
    SEND_BACK,
    CodeHostService,
)
from campsverso_contracts import subject
from campsverso_ports import MAIN, CiState, CodeHostError, FailedCheck, mergeable

WORLD, PROJECT, TICKET = "office-teste", "projeto-x", "pedido-001"
BRANCH = "projeto/x"
SESSION = "campsverso.office.session.closed.v1"


async def _files(_base: str, patch: str) -> Mapping[str, str | None]:
    return {"docs/a.md": patch}


async def _review(_item: ReviewInput) -> Review | None:
    return Review("google/gemini-4-neon", "mesclar", "Tudo certo.", 0, 0.03, False, None, "h")


class Office:
    """O publicador com o GitHub falso; cada fato sai como o kernel o publicaria."""

    def __init__(self, state: MemoryBlobStore | None = None, forbidden: list[str] | None = None):
        self.bus, self.host = InMemoryBus(), MemoryCodeHost()
        self.telemetry, self.state = MemoryTelemetry(), state or MemoryBlobStore()
        deliveries = MemoryBlobStore()
        for n in (1, 2):
            deliveries.put(f"{WORLD}/{n}.patch", f"entrega {n}".encode())
        self.service = CodeHostService(
            WORLD,
            self.bus,
            self.host,
            deliveries,
            self.state,
            _files,
            lambda _diff, _clearance: [],
            forbidden or [],
            FakeWallClock(),
            SequentialUuid7Ids(),
            self.telemetry,
            reviewer=_review,
            dev_names={"kenji": "Kenji"},
        )
        self.seq = 0

    async def fact(self, kind: str, data: Mapping[str, Any], when: str = "2026-12-18T09") -> None:
        self.seq += 1
        envelope = {
            "id": f"ev-{self.seq}",
            "type": kind,
            "time": f"{when}:00:00Z",
            "tick": self.seq,
            "simtime": f"{when}:00:00-03:00",
            "cartridge": "office_campsverso",
            "data": dict(data),
        }
        await self.bus.publish(subject(kind, WORLD), envelope)

    async def delivered(self, function: str = "programar", project: str | None = PROJECT) -> str:
        """Um pedido de projeto entregue, com o PR aberto e o CI verde; devolve o topo."""
        await self.service.start()
        await self.fact(
            PROJECT_OPENED,
            {"project_id": PROJECT, "title": "A tela", "requirement": "Uma tela."},
        )
        created: dict[str, Any] = {"ticket_id": TICKET, "number": 1, "title": "A rota"}
        if project is not None:
            created |= {"project": project, "function": function}
        await self.fact(CREATED, created)
        await self.deliver(1)
        pull = self.host.pulls[1]
        opened = {"pull_request": 1, "url": pull.url, "branch": pull.branch, "head": pull.head}
        await self.fact(PR_OPENED, {"ticket_id": TICKET, "number": 1, **opened})
        await self.green()
        return pull.head

    async def deliver(self, n: int) -> None:
        base = await self.host.branch_head(BRANCH)
        patch: dict[str, Any] = {
            "ref": f"{WORLD}/{n}.patch",
            "base": base,
            "files": [],
            "added": 1,
            "removed": 0,
        }
        data: dict[str, Any] = {"ticket_id": TICKET, "number": 1, "by": "kenji", "patch": patch}
        await self.fact(DELIVERED, data)

    async def green(self) -> None:
        await self.host.pull_request(1)  # o GitHub vê o commit novo, e o CI começa de novo
        await self.ci("success")

    async def ci(self, state: CiState) -> None:
        self.host.set_ci(1, state)
        await self.service.watch()
        await self.fact("campsverso.office.ticket.pr_updated.v1", {**self.pr(), "ci": state})

    def pr(self) -> dict[str, Any]:
        return {"ticket_id": TICKET, "number": 1, "pull_request": 1}

    async def reviewed(self, head: str, grave: int = 0) -> None:
        await self.fact(REVIEWED, {**self.pr(), "head": head, "grave": grave, "findings": grave})

    async def approved(self, head: str) -> None:
        await self.fact(APPROVED, {**self.pr(), "by": "gerente", "head": head})

    def sent(self, kind: str) -> list[Mapping[str, Any]]:
        return [e["data"] for _, e in self.bus.published if e["type"] == kind]

    def merged(self) -> list[Mapping[str, Any]]:
        return [d for d in self.sent(REPORT) if d["state"] == "merged"]


async def test_a_entrega_entra_no_ramo_so_com_as_quatro_travas() -> None:
    office = Office()
    head = await office.delivered()
    before = await office.host.branch_head(BRANCH)
    assert await office.service.integrate() == 0
    await office.approved(head)
    assert await office.service.integrate() == 0  # falta o revisor
    await office.reviewed(head)
    assert await office.service.integrate() == 1
    tip = await office.host.branch_head(BRANCH)
    assert tip != before
    assert office.merged() == [
        {"ticket_id": TICKET, "pull_request": 1, "state": "merged", "merge_commit": tip}
    ]
    assert await office.service.integrate() == 0  # antes do fato, não mescla nem relata de novo
    assert await office.service.watch() == 0
    assert office.host.main == "0" * 40


@pytest.mark.parametrize("what", ["grave", "ci", "outro commit", "devolvido", "pedido solto"])
async def test_uma_trava_que_falta_segura_a_entrega(what: str) -> None:
    office = Office()
    head = await office.delivered(project=None if what == "pedido solto" else PROJECT)
    stale = "c" * 40 if what == "outro commit" else head
    await office.reviewed(stale, 1 if what == "grave" else 0)
    await office.approved(stale)
    if what == "ci":
        office.host.set_ci(1, "failure")  # mudou no GitHub, e o vigia ainda não passou
    if what == "devolvido":
        await office.fact(RETURNED, {"ticket_id": TICKET, "number": 1, "comment": "Falta."})
    assert await office.service.integrate() == 0
    assert office.host.pulls[1].state == "open"


async def test_um_commit_novo_desfaz_as_travas_e_o_estado_as_guarda() -> None:
    office = Office()
    head = await office.delivered()
    await office.reviewed(head)
    await office.approved(head)
    again = Office(state=office.state)
    assert again.service.open[TICKET].gates == Gates(head, 0, head)
    await office.fact(RETURNED, {"ticket_id": TICKET, "number": 1, "comment": "Falta."})
    await office.deliver(2)
    await office.green()
    await office.approved(head)  # o aceite de antes, atrasado
    assert await office.service.integrate() == 0
    new = office.host.pulls[1].head
    assert new != head
    await office.reviewed(new)
    await office.approved(new)
    assert await office.service.integrate() == 1


async def test_o_publicador_guarda_o_ultimo_instante_do_mundo_que_viu() -> None:
    """É o carimbo do custo do revisor, e volta com o estado (o M35, a parte 5)."""
    office = Office()
    await office.delivered()
    assert office.service.at == (office.seq, "2026-12-18T09:00:00-03:00")
    assert Office(state=office.state).service.at == office.service.at


async def test_no_pedido_do_plano_o_aceite_basta() -> None:
    office = Office()
    head = await office.delivered(function="planejar")
    await office.reviewed(head, grave=1)
    assert await office.service.integrate() == 0
    await office.approved(head)
    assert await office.service.integrate() == 1


async def test_o_conflito_que_persiste_devolve_a_entrega() -> None:
    office = Office()
    head = await office.delivered()
    await office.reviewed(head)
    await office.approved(head)
    office.host.conflicts.add(1)
    for _ in range(CONFLICT_TRIES + 2):
        assert await office.service.integrate() == 0
    sent = office.sent(SEND_BACK)
    assert [(s["ticket_id"], s["why"]) for s in sent] == [(TICKET, "conflito")]
    assert BRANCH in sent[0]["comment"]


LINT = FailedCheck(
    1,
    "make check: o lint, os tipos e os contratos",
    "failure",
    "pessoas.spec.ts\n  328:40  error  void is only valid as a return type\n\n"
    "[ELIFECYCLE] Command failed with exit code 1.\nmake: *** [Makefile:71: lint] Error 1",
)
SLICE = FailedCheck(2, "make check: o pytest 2/4", "failure", "FAILED tests/test_a.py::test_b")
GATHER = FailedCheck(3, "make check", "failure")


async def test_o_lint_vermelho_devolve_a_entrega_uma_vez_com_o_fim_do_erro() -> None:
    """O PR #20 do ensaio: o CI parou no lint, e ninguém agiu."""
    office = Office()
    await office.delivered()
    office.host.failures = (GATHER, LINT, SLICE)
    assert await office.service.settle_ci() == 0  # verde: nada a fazer
    await office.ci("failure")
    assert await office.service.settle_ci() == 1
    assert await office.service.settle_ci() == 0  # antes do fato, não devolve de novo
    (back,) = office.sent(SEND_BACK)
    assert (back["ticket_id"], back["why"]) == (TICKET, "ci")
    assert "328:40  error  void is only valid" in back["comment"]
    assert "Makefile:71" not in back["comment"]
    assert "“make check”" not in back["comment"]  # o job que só junta as partes
    assert office.host.reruns == []
    assert await Office(state=office.state).service.settle_ci() == 0  # nem depois de uma queda


async def test_o_pytest_vermelho_roda_de_novo_uma_vez_antes_de_voltar() -> None:
    office = Office()
    head = await office.delivered()
    office.host.failures = (GATHER, SLICE)
    await office.ci("failure")
    for _ in range(3):  # a execução nova ainda não apareceu no GitHub
        assert await office.service.settle_ci() == 0
    assert office.host.reruns == [head]
    await office.ci("pending")
    assert await office.service.settle_ci() == 0
    office.host.failures = (FailedCheck(9, SLICE.name, "failure", SLICE.text),)
    await office.ci("failure")
    assert await office.service.settle_ci() == 1
    assert office.host.reruns == [head]
    assert "duas vezes" in office.sent(SEND_BACK)[0]["comment"]


async def test_o_pytest_que_passa_na_segunda_nao_volta() -> None:
    office = Office()
    await office.delivered()
    office.host.failures = (SLICE,)
    await office.ci("failure")
    await office.service.settle_ci()
    await office.ci("success")
    assert await office.service.settle_ci() == 0
    assert office.sent(SEND_BACK) == []


async def test_sem_a_permissao_de_rodar_de_novo_a_entrega_volta_direto() -> None:
    office = Office()
    await office.delivered()
    office.host.failures, office.host.may_rerun = (SLICE,), False
    await office.ci("failure")
    assert await office.service.settle_ci() == 1
    assert "duas vezes" not in office.sent(SEND_BACK)[0]["comment"]


@pytest.mark.parametrize("what", ["pedido solto", "devolvido", "com o gerente", "outro commit"])
async def test_o_ci_vermelho_que_nao_volta(what: str) -> None:
    office = Office()
    await office.delivered(project=None if what == "pedido solto" else PROJECT)
    office.host.failures = (LINT,)
    await office.ci("failure")
    if what == "devolvido":
        await office.fact(RETURNED, {"ticket_id": TICKET, "number": 1, "comment": "Falta."})
    if what == "com o gerente":
        await office.fact(ESCALATED, {"ticket_id": TICKET, "number": 1, "why": "revisor"})
    if what == "outro commit":
        await office.deliver(2)  # o CI do quadro era o do topo de antes
    assert await office.service.settle_ci() == 0
    assert office.sent(SEND_BACK) == []


async def test_a_entrega_refeita_que_falha_volta_outra_vez() -> None:
    office = Office()
    await office.delivered()
    office.host.failures = (LINT,)
    await office.ci("failure")
    await office.service.settle_ci()
    await office.fact(RETURNED, {"ticket_id": TICKET, "number": 1, "comment": "x", "via": "ci"})
    assert await office.service.settle_ci() == 0
    await office.deliver(2)
    head = office.service.open[TICKET].head
    updated = {**office.pr(), "head": head, "ci": "pending"}
    await office.fact("campsverso.office.ticket.pr_updated.v1", updated)
    await office.host.pull_request(1)
    await office.ci("failure")
    assert await office.service.settle_ci() == 1
    assert len(office.sent(SEND_BACK)) == 2


async def test_o_erro_com_uma_palavra_proibida_nao_sai() -> None:
    office = Office(forbidden=["segredo"])
    await office.delivered()
    office.host.failures = (FailedCheck(1, "make check: x", "failure", "o segredo apareceu"),)
    await office.ci("failure")
    await office.service.settle_ci()
    comment = office.sent(SEND_BACK)[0]["comment"]
    assert "segredo" not in comment
    assert "make check: x" in comment


def test_o_comentario_do_ci_cabe_no_quadro_e_guarda_o_fim() -> None:
    long = "\n".join(f"\x1b[31mlinha {n}\x1b[0m " + "x" * 80 for n in range(400))
    many = [FailedCheck(n, f"make ui-e2e: grupo {n}", "failure", long) for n in range(6)]
    text = ci.comment(many, 1000, again=False)
    assert len(text) <= 1000
    assert "linha 399" in text
    assert "\x1b" not in text
    assert "e mais 2" in text
    assert ci.worth_rerun([FailedCheck(1, "make check: o lint", "timed_out")])
    assert not ci.worth_rerun([LINT, SLICE])
    assert ci.worth_rerun([GATHER, SLICE])


async def _homologated(office: Office) -> None:
    head = await office.delivered()
    await office.reviewed(head)
    await office.approved(head)
    closed = {"ticket_id": TICKET, "number": 1, "dev": "kenji", "session": 1, "cost_usd": 1.5}
    await office.fact(SESSION, closed)
    await office.service.review_pending()
    await office.service.integrate()
    await office.fact(PR_MERGED, office.pr())
    tip = await office.host.branch_head(BRANCH)
    data = {"project_id": PROJECT, "head": tip}
    await office.fact(PROJECT_HOMOLOGATED, {**data, "complete": False}, "2026-12-20T09")
    assert office.sent(PROJECT_REPORT) == []
    await office.fact(PROJECT_HOMOLOGATED, {**data, "complete": True}, "2026-12-21T09")


async def test_o_pr_final_leva_o_relatorio_e_so_o_proprietario_o_mescla() -> None:
    office = Office()
    await _homologated(office)
    final = office.host.pulls[2]
    assert (final.branch, final.base) == (BRANCH, MAIN)
    assert office.host.titles[2] == "Projeto: A tela"
    body = office.host.bodies[2]
    assert "| 1. A rota | Kenji | #1 | 0 | 0 | 1 | US$ 1,53 |" in body
    assert "US$ 1,50 das mãos dos devs e US$ 0,03 do revisor, em 3 dias" in body
    (opened,) = office.sent(PROJECT_REPORT)
    assert (opened["state"], opened["pull_request"], opened["url"]) == ("opened", 2, final.url)
    await office.fact(
        PROJECT_PR_OPENED,
        {"project_id": PROJECT, "pull_request": 2, "url": final.url, "head": final.head},
    )
    office.host.set_ci(2, "success")
    assert await office.service.integrate() == 0  # o publicador não mescla o PR final
    with pytest.raises(CodeHostError, match="só o humano"):
        await office.host.merge_pull_request(2, final.head, "não")
    assert office.host.pulls[2].state == "open"
    office.host.merge(2)
    assert await office.service.watch() == 1
    assert office.sent(PROJECT_REPORT)[-1]["state"] == "merged"
    assert await office.service.watch() == 0


async def test_os_ajustes_tiram_da_fila_o_pr_final_que_o_github_nao_recebeu() -> None:
    office = Office()
    await _homologated(office)
    project = office.service.projects[PROJECT]
    project.pull_request, project.ready = None, "2026-12-21T09"
    ask = {"round": 2, "request": "Outra cor.", "plan_ticket": 5, "by": "gerente"}
    await office.fact(PROJECT_ADJUSTED, {"project_id": PROJECT, **ask})
    assert project.ready is None


async def test_arquivar_o_projeto_fecha_o_pr_final_sem_relato() -> None:
    office = Office()
    await _homologated(office)
    await office.fact(PROJECT_ARCHIVED, {"project_id": PROJECT, "by": "gerente"})
    assert office.host.pulls[2].state == "closed"
    assert "O projeto foi arquivado" in office.host.comments[2][0]
    assert await office.service.watch() == 0
    assert [r["state"] for r in office.sent(PROJECT_REPORT)] == ["opened"]


async def test_o_relatorio_com_uma_palavra_proibida_fica_no_quadro() -> None:
    office = Office(forbidden=["Kenji"])
    await office.service.start()
    opened = {"project_id": PROJECT, "title": "A tela", "requirement": "Uma tela."}
    await office.fact(PROJECT_OPENED, opened)
    created = {"ticket_id": TICKET, "number": 1, "title": "A rota", "project": PROJECT}
    await office.fact(CREATED, created)
    tip = await office.host.branch_head(BRANCH)
    office.service.works[TICKET] = {
        "by": "kenji",
        "returns": 0,
        "sessions": 0,
        "hands_usd": 0.0,
        "review_usd": 0.0,
        "pr": 1,
    }
    await office.fact(PROJECT_HOMOLOGATED, {"project_id": PROJECT, "head": tip, "complete": True})
    assert office.host.titles[1] == "Projeto do escritório"
    assert "Kenji" not in office.host.bodies[1]


@given(st.text(max_size=30))
def test_nenhuma_base_fora_de_projeto_recebe_uma_mesclagem(base: str) -> None:
    """A propriedade da ADR-0106, decisão 5: o publicador nunca mescla fora de `projeto/*`."""

    async def attempt() -> None:
        host = MemoryCodeHost()
        for branch in {base, "dev/pedido-1"} - {MAIN}:
            await host.publish_branch(branch, host.main, {"a": branch}, "x")
        pull = await host.open_pull_request("dev/pedido-1", "t", "b", base=base)
        before = await host.branch_head(base)
        if mergeable(base):
            await host.merge_pull_request(pull.number, pull.head, "m")
            assert await host.branch_head(base) != before
        else:
            with pytest.raises(CodeHostError):
                await host.merge_pull_request(pull.number, pull.head, "m")
            assert await host.branch_head(base) == before

    assert mergeable(base) == (base.startswith("projeto/") and base != "projeto/")
    asyncio.run(attempt())


def test_o_tempo_do_projeto() -> None:
    assert days_between("2026-12-18T09:00:00-03:00", "2026-12-18T14:00:00-03:00") == "5 h"
    assert days_between("2026-12-18T09:00:00-03:00", "2026-12-21T09:00:00-03:00") == "3 dias"
    assert days_between(None, "2026-12-21T09:00:00-03:00") is None


async def test_o_veredito_recusado_pelo_topo_trocado_volta_a_fila() -> None:
    """O ensaio do M39 (24/dez): uma leitura atrasada do GitHub relatou o topo velho meio segundo
    depois do novo, e o kernel recusou o veredito do topo novo. Quando o topo da última entrega
    volta ao quadro, ou na subida seguinte, a revisão volta à fila, uma vez, e o veredito que o
    kernel aceitou não a traz de novo."""
    office = Office()
    head = await office.delivered()
    assert await office.service.review_pending() == 1  # o veredito sai, e o kernel o recusa
    updated = "campsverso.office.ticket.pr_updated.v1"
    await office.fact(updated, {**office.pr(), "head": "c" * 40})  # o topo velho, atrasado
    assert office.service.reviews == []
    await office.fact(updated, {**office.pr(), "head": head})  # o vigia corrige o topo
    assert [r["head"] for r in office.service.reviews] == [head]
    assert "codehost.review_again" in office.telemetry.events()
    assert office.service.requeue_lost_reviews() == 0  # já está na fila
    again = Office(state=office.state)
    assert again.service.requeue_lost_reviews() == 0  # a fila foi guardada
    assert await office.service.review_pending() == 1
    await office.reviewed(head)
    after = Office(state=office.state)
    await after.service.start()
    assert after.service.reviews == []


async def test_a_subida_refaz_a_revisao_que_nao_chegou_ao_quadro() -> None:
    office = Office()
    head = await office.delivered()
    assert await office.service.review_pending() == 1
    again = Office(state=office.state)
    await again.service.start()
    assert [r["head"] for r in again.service.reviews] == [head]
