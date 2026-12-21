"""O publicador e o vigia sem o kernel (ADR-0083): o que não sai para o GitHub, e o GitHub fora
do ar. O ciclo inteiro, com o kernel e o dev-script, está em `tests/e2e/test_publicador.py`."""

from collections.abc import Mapping, Sequence
from typing import Any

from campsverso_adapters import (
    FakeWallClock,
    InMemoryBus,
    MemoryBlobStore,
    MemoryCodeHost,
    MemoryTelemetry,
    SequentialUuid7Ids,
)
from campsverso_adapters.plan_yaml import parse_plan
from campsverso_codehost.hands import ANSWERED, EXPIRED, RAISED
from campsverso_codehost.reviewer import Review, ReviewInput
from campsverso_codehost.service import (
    ARCHIVED,
    CREATED,
    DELIVERED,
    DESIGN,
    PLAN,
    PR_OPENED,
    PROJECT_OPENED,
    REPORT,
    RETRY_LIMIT,
    RETURNED,
    REVIEW_TRIES,
    SEND_BACK,
    VERDICT,
    CodeHostService,
    ReviewFn,
)
from campsverso_contracts import subject
from campsverso_ports import CodeHostError, CommitAuthor, PullRequest

WORLD = "office-teste"
BASE = "b" * 40


class Offline(MemoryCodeHost):
    """O GitHub fora do ar para o vigia."""

    async def pull_request(self, number: int) -> PullRequest:
        raise CodeHostError("503 Service Unavailable")


async def _files(base: str, patch: str) -> Mapping[str, str | None]:
    return {"docs/oficina/pedido-001.md": f"{base[:4]} {len(patch)}\n"}


def _service(
    host: MemoryCodeHost,
    review: Sequence[str] = (),
    forbidden: Sequence[str] = (),
    reviewer: ReviewFn | None = None,
    state: MemoryBlobStore | None = None,
    dev_models: Mapping[str, str] | None = None,
    dev_names: Mapping[str, str] | None = None,
) -> tuple[CodeHostService, InMemoryBus, MemoryTelemetry]:
    bus, telemetry, deliveries = InMemoryBus(), MemoryTelemetry(), MemoryBlobStore()
    deliveries.put(f"{WORLD}/pedido-001/x.patch", b"diff --git a/docs/a.md b/docs/a.md\n")
    service = CodeHostService(
        WORLD,
        bus,
        host,
        deliveries,
        state or MemoryBlobStore(),
        _files,
        lambda _diff, _clearance: list(review),
        forbidden,
        FakeWallClock(),
        SequentialUuid7Ids(),
        telemetry,
        reviewer=reviewer,
        dev_models=dev_models,
        dev_names=dev_names,
    )
    return service, bus, telemetry


class Reviews:
    """O revisor falso: guarda o que leu e responde o texto dado (ou None, a falha)."""

    def __init__(self, text: str | None = "Tudo certo.") -> None:
        self.text = text
        self.read: list[ReviewInput] = []

    async def __call__(self, item: ReviewInput) -> Review | None:
        self.read.append(item)
        if self.text is None:
            return None
        return Review("google/gemini-4-neon", "mesclar", self.text, 0, 0.031, False, None, "h")


def _event(kind: str, data: dict[str, Any], seq: int) -> dict[str, Any]:
    return {"id": f"ev-{seq}", "type": kind, "cartridge": "office_campsverso", "data": data}


async def _deliver(
    bus: InMemoryBus, title: str = "Busca no código", model: str | None = None, by: str = "camps"
) -> None:
    created: dict[str, Any] = {
        "ticket_id": "pedido-001",
        "number": 1,
        "title": title,
        "description": "Uma busca.",
        "acceptance": "Acha o texto.",
    }
    if model is not None:
        created |= {"harness": "codex", "model": model}
    await bus.publish(subject(CREATED, WORLD), _event(CREATED, created, 1))
    await _redeliver(bus, 2, by)


async def _redeliver(bus: InMemoryBus, seq: int, by: str = "camps") -> None:
    delivered = {
        "ticket_id": "pedido-001",
        "number": 1,
        "by": by,
        "patch": {
            "ref": f"{WORLD}/pedido-001/x.patch",
            "base": BASE,
            "files": ["docs/oficina/pedido-001.md"],
            "added": 1,
            "removed": 0,
        },
    }
    await bus.publish(subject(DELIVERED, WORLD), _event(DELIVERED, delivered, seq))


async def _open_project(
    bus: InMemoryBus,
    project_id: str,
    requirement: str = "Uma tela.",
    specification: Mapping[str, Any] | None = None,
) -> None:
    opened: dict[str, Any] = {
        "project_id": project_id,
        "title": "A ficha na tela",
        "requirement": requirement,
        "budget_usd": 25.0,
        "off_hours": False,
        "plan_ticket": 1,
        "by": "gerente",
    }
    if specification is not None:
        opened["specification"] = specification
    await bus.publish(subject(PROJECT_OPENED, WORLD), _event(PROJECT_OPENED, opened, 100))


def _reports(bus: InMemoryBus) -> list[Mapping[str, Any]]:
    return [e["data"] for _, e in bus.published if e["type"] == REPORT]


async def test_a_entrega_abre_o_pr_e_relata_uma_vez() -> None:
    host = MemoryCodeHost()
    service, bus, _ = _service(host)
    await service.start()
    await _deliver(bus)
    assert host.titles[1] == "Pedido 1 · Camps: Busca no código"  # o id, com a maiúscula
    assert "**Aceite:** Acha o texto." in host.bodies[1]
    (report,) = _reports(bus)
    assert report["state"] == "opened"
    assert report["branch"] == "dev/pedido-1"
    # O kernel aceitou: o vigia vê o PR aberto, sem novidade, e não relata.
    opened = {
        "ticket_id": "pedido-001",
        "number": 1,
        "pull_request": 1,
        "url": report["url"],
        "branch": "dev/pedido-1",
        "head": report["head"],
    }
    await bus.publish(subject(PR_OPENED, WORLD), _event(PR_OPENED, opened, 3))
    assert await service.watch() == 0
    host.set_ci(1, "failure")
    assert await service.watch() == 1
    assert await service.watch() == 0  # o kernel ainda não publicou: o mesmo relato não repete
    assert _reports(bus)[-1] == {
        "ticket_id": "pedido-001",
        "pull_request": 1,
        "state": "updated",
        "ci": "failure",
    }


async def test_o_titulo_e_o_commit_levam_o_nome_do_dev() -> None:
    """Todos os PRs saem do mesmo App (3/dez): o nome do dev vai no título, que a lista do GitHub
    e o celular mostram, e na descrição, e assina o commit, com um e-mail que não é de ninguém."""
    host = MemoryCodeHost()
    service, bus, _ = _service(host, dev_names={"livia": "Lívia"})
    await service.start()
    await _deliver(bus, by="livia")
    assert host.titles[1] == "Pedido 1 · Lívia: Busca no código"
    assert "Entregue por Lívia (`livia`), dev do escritório, na oficina" in host.bodies[1]
    (commit,) = host.branches["dev/pedido-1"]
    assert commit.author == CommitAuthor("Lívia", "livia@campsverso.invalid")
    assert commit.message.startswith("feat: o pedido 1 do escritório\n")


class FlakyHost(MemoryCodeHost):
    """O GitHub fora do alcance, enquanto `down` (a queda de rede de 21/nov)."""

    down: bool = True

    async def publish_branch(
        self,
        branch: str,
        base: str,
        files: Mapping[str, str | None],
        message: str,
        *,
        fresh: bool = False,
        author: CommitAuthor | None = None,
        join_base: bool = False,
    ) -> str:
        if self.down:
            raise CodeHostError("a rede caiu")
        return await super().publish_branch(
            branch, base, files, message, fresh=fresh, author=author, join_base=join_base
        )


async def test_a_entrega_que_a_rede_derrubou_sai_numa_volta_seguinte() -> None:
    host = FlakyHost()
    service, bus, telemetry = _service(host)
    await service.start()
    await _deliver(bus)
    assert _reports(bus) == []
    assert service.refused == []  # não é uma recusa: espera a rede
    assert service.pending["pedido-001"]["attempts"] == 1
    assert await service.retry_pending() == 0  # ainda fora
    assert service.pending["pedido-001"]["attempts"] == 2
    assert telemetry.events().count("codehost.publish_failed") == 2
    host.down = False
    assert await service.retry_pending() == 1
    (report,) = _reports(bus)
    assert report["state"] == "opened"
    assert service.pending == {}


async def test_a_entrega_que_nunca_sai_desiste_no_limite() -> None:
    host = FlakyHost()
    service, bus, telemetry = _service(host)
    await service.start()
    await _deliver(bus)
    service.pending["pedido-001"]["attempts"] = RETRY_LIMIT - 1
    assert await service.retry_pending() == 1  # saiu da espera, mas como recusa
    assert service.pending == {}
    assert service.refused == ["pedido-001"]
    assert "codehost.publish_gave_up" in telemetry.events("error")


async def test_a_entrega_recusada_nao_sai() -> None:
    host = MemoryCodeHost()
    service, bus, telemetry = _service(host, review=["CLAUDE.md: a constituição não muda"])
    await service.start()
    await _deliver(bus)
    assert host.branches == {}
    assert _reports(bus) == []
    assert service.refused == ["pedido-001"]
    assert "codehost.refused" in telemetry.events("warning")


async def test_a_palavra_proibida_no_titulo_nao_vai_ao_pr_publico() -> None:
    host = MemoryCodeHost()
    service, bus, _ = _service(host, forbidden=["segredo"])
    await service.start()
    await _deliver(bus, title="O Segredo da busca")
    assert host.pulls == {}
    assert service.refused == ["pedido-001"]


async def test_o_github_fora_do_ar_nao_derruba_o_vigia() -> None:
    host = Offline()
    service, bus, telemetry = _service(host)
    await service.start()
    await _deliver(bus)
    opened = {
        "ticket_id": "pedido-001",
        "number": 1,
        "pull_request": 1,
        "url": "https://github.com/exemplo/campsverso/pull/1",
        "branch": "dev/pedido-1",
        "head": "c" * 40,
    }
    await bus.publish(subject(PR_OPENED, WORLD), _event(PR_OPENED, opened, 3))
    assert await service.watch() == 0
    assert "codehost.watch_failed" in telemetry.events("warning")
    assert service.failure is None


async def test_a_entrega_publicada_entra_na_fila_e_a_revisao_vira_comentario() -> None:
    host, reviews = MemoryCodeHost(), Reviews()
    state = MemoryBlobStore()
    service, bus, telemetry = _service(host, reviewer=reviews, state=state)
    await service.start()
    await _deliver(bus)
    assert [r["pull_request"] for r in service.reviews] == [1]
    assert '"reviews"' in state.get(f"{WORLD}/codehost.json").decode()  # a fila sobrevive
    assert host.comments == {}  # a revisão é fora do consumidor
    assert await service.review_pending() == 1
    (read,) = reviews.read
    assert (read.number, read.title, read.acceptance) == (1, "Busca no código", "Acha o texto.")
    assert read.diff.startswith("diff --git")
    (comment,) = host.comments[1]
    assert comment.startswith("### Revisão do pedido 1: pode mesclar")
    assert "`google/gemini-4-neon`" in comment
    assert "US$ 0,031" in comment
    assert service.reviews == []
    assert "codehost.reviewed" in telemetry.events("info")
    assert service.published["pedido-001"]["pull_request"] == 1


def _hand(kind: str, number: int, seq: int, **extra: Any) -> tuple[str, dict[str, Any]]:
    data = {
        "hand_id": f"mao-{number:03d}",
        "number": number,
        "avatar_id": "kenji",
        "ticket_id": "pedido-001",
        "ticket_number": 1,
        **extra,
    }
    return subject(kind, WORLD), _event(kind, data, seq)


async def test_as_maos_vao_no_corpo_do_pr_e_no_pedido_ao_revisor() -> None:
    """ADR-0100, decisão 6: as mãos que chegaram antes da entrega vão no corpo do PR público; a
    que chega depois, só na revisão, que lê as mãos na hora de revisar."""
    host, reviews = MemoryCodeHost(), Reviews()
    state = MemoryBlobStore()
    service, bus, _ = _service(host, reviewer=reviews, state=state, dev_names={"kenji": "Kenji"})
    await service.start()
    await bus.publish(
        *_hand(RAISED, 1, 10, question="Busco também nos testes?", options=["Sim", "Não"])
    )
    await bus.publish(
        *_hand(ANSWERED, 1, 11, by="gerente", channel="phone", answer="Sim", option=1)
    )
    await _deliver(bus, by="kenji")
    body = host.bodies[1]
    assert "**As dúvidas no caminho**" in body
    assert '1. Kenji perguntou: "Busco também nos testes?" Opções: Sim; Não.' in body
    assert 'Respondeu o gerente, pelo telefone: "Sim"' in body
    assert body.index("**Aceite:**") < body.index("As dúvidas") < body.index("---")
    await bus.publish(*_hand(RAISED, 2, 12, question="Ignoro o .venv?", fallback="Ignoro."))
    await bus.publish(*_hand(EXPIRED, 2, 13, outcome="fallback"))
    assert await service.review_pending() == 1
    (read,) = reviews.read
    assert read.hands[-1] == '   Ninguém respondeu; seguiu por: "Ignoro."'
    assert len(read.hands) == 4
    assert '"hands"' in state.get(f"{WORLD}/codehost.json").decode()  # sobrevive a uma queda


async def test_sem_maos_o_corpo_do_pr_e_o_de_antes() -> None:
    host = MemoryCodeHost()
    service, bus, _ = _service(host)
    await service.start()
    await _deliver(bus)
    assert "As dúvidas" not in host.bodies[1]


async def test_o_revisor_sabe_o_modelo_que_escreveu_a_entrega() -> None:
    """O revisor de outra família com vários devs (ADR-0083; ADR-0093): o modelo da ficha, quando a
    prancheta ou a devolução o escolheram, ou o padrão do dev que entregou."""
    host, reviews = MemoryCodeHost(), Reviews()
    service, bus, _ = _service(host, reviewer=reviews, dev_models={"camps": "gpt-6.2-astra"})
    await service.start()
    await _deliver(bus)
    await service.review_pending()
    assert reviews.read[-1].dev_model == "gpt-6.2-astra"
    returned = {
        "ticket_id": "pedido-001",
        "number": 1,
        "by": "gerente",
        "comment": "Refaça com o Claude Code.",
        "harness": "claude_code",
        "model": "claude-opus-5-5",
    }
    await bus.publish(subject(RETURNED, WORLD), _event(RETURNED, returned, 3))
    await _redeliver(bus, 4)
    await service.review_pending()
    assert reviews.read[-1].dev_model == "claude-opus-5-5"
    chosen, bus2, _ = _service(MemoryCodeHost(), reviewer=reviews, dev_models={})
    await chosen.start()
    await _deliver(bus2, model="gpt-6.2-astra")
    await chosen.review_pending()
    assert reviews.read[-1].dev_model == "gpt-6.2-astra"
    assert chosen.published["pedido-001"]["dev"] == "camps"


async def test_a_revisao_com_palavra_proibida_nao_sai() -> None:
    host = MemoryCodeHost()
    service, bus, telemetry = _service(
        host, forbidden=["segredo"], reviewer=Reviews("Achei o Segredo no diff.")
    )
    await service.start()
    await _deliver(bus)
    assert await service.review_pending() == 1
    assert host.comments == {}
    assert "codehost.review_withheld" in telemetry.events("warning")


async def test_a_revisao_que_falha_sai_da_fila_com_um_aviso() -> None:
    host = MemoryCodeHost()
    service, bus, telemetry = _service(host, reviewer=Reviews(None))
    await service.start()
    await _deliver(bus)
    assert await service.review_pending() == 1
    assert host.comments == {}
    assert service.reviews == []
    assert "codehost.review_failed" in telemetry.events("warning")


async def test_a_fila_volta_depois_de_uma_queda_e_sem_revisor_nada_entra() -> None:
    host, state = MemoryCodeHost(), MemoryBlobStore()
    service, bus, _ = _service(host, reviewer=Reviews(), state=state)
    await service.start()
    await _deliver(bus)
    again, _, _ = _service(host, reviewer=Reviews(), state=state)
    assert [r["head"] for r in again.reviews] == [r["head"] for r in service.reviews]
    assert await again.review_pending() == 1
    assert len(host.comments[1]) == 1
    plain, bus2, _ = _service(MemoryCodeHost())
    await plain.start()
    await _deliver(bus2)
    assert plain.reviews == []
    assert await plain.review_pending() == 0


async def test_o_prefixo_dos_ramos_vale_para_o_pr() -> None:
    host = MemoryCodeHost()
    bus, deliveries = InMemoryBus(), MemoryBlobStore()
    deliveries.put(f"{WORLD}/pedido-001/x.patch", b"diff --git a/docs/a.md b/docs/a.md\n")
    service = CodeHostService(
        WORLD,
        bus,
        host,
        deliveries,
        MemoryBlobStore(),
        _files,
        lambda _diff, _clearance: [],
        [],
        FakeWallClock(),
        SequentialUuid7Ids(),
        MemoryTelemetry(),
        branch_prefix="dev/sandbox-20261121-103000/",
    )
    await service.start()
    await _deliver(bus)
    assert list(host.branches) == ["dev/sandbox-20261121-103000/pedido-1"]
    assert _reports(bus)[-1]["branch"] == "dev/sandbox-20261121-103000/pedido-1"


async def test_com_varios_devs_o_ramo_leva_o_dev_que_entregou() -> None:
    """ADR-0093: no mundo 03, o ramo de cada dev fica sob o nome dele, e o prefixo do mundo não
    deixa colidir com os ramos do mundo 02."""
    host = MemoryCodeHost()
    bus, deliveries = InMemoryBus(), MemoryBlobStore()
    deliveries.put(f"{WORLD}/pedido-001/x.patch", b"diff --git a/docs/a.md b/docs/a.md\n")
    service = CodeHostService(
        WORLD,
        bus,
        host,
        deliveries,
        MemoryBlobStore(),
        _files,
        lambda _diff, _clearance: [],
        [],
        FakeWallClock(),
        SequentialUuid7Ids(),
        MemoryTelemetry(),
        branch_prefix="dev/m03/",
        branch_by_dev=True,
    )
    await service.start()
    await _deliver(bus)
    assert list(host.branches) == ["dev/m03/camps/pedido-1"]
    assert _reports(bus)[-1]["branch"] == "dev/m03/camps/pedido-1"


async def test_o_pedido_sem_pr_aberto_comeca_da_base_mesmo_com_um_ramo_velho() -> None:
    """O PR #3 (21/nov): o ramo do primeiro PR de todos, fechado, tinha o mesmo nome."""
    host = MemoryCodeHost()
    await host.publish_branch("dev/pedido-1", "o" * 40, {"a.md": "velho\n"}, "o de ontem")
    service, bus, _ = _service(host)
    await service.start()
    await _deliver(bus)
    (commit,) = host.branches["dev/pedido-1"]
    assert commit.parent == BASE


# ------------------------------------------------------------------ arquivar (ADR-0093, 28/nov)


async def test_o_pedido_arquivado_fecha_o_pr_com_o_motivo_e_sai_do_vigia() -> None:
    host, reviews = MemoryCodeHost(), Reviews()
    service, bus, _ = _service(host, reviewer=reviews, forbidden=["segredo"])
    await service.start()
    await _deliver(bus)
    opened = {
        "ticket_id": "pedido-001",
        "number": 1,
        "pull_request": 1,
        "url": "https://github.com/x/y/pull/1",
        "branch": "dev/pedido-1",
        "head": host.pulls[1].head,
    }
    await bus.publish(subject(PR_OPENED, WORLD), _event(PR_OPENED, opened, 3))
    assert "pedido-001" in service.open
    archived = {
        "ticket_id": "pedido-001",
        "number": 1,
        "by": "gerente",
        "comment": "O Para todos escolheu a outra receita.",
        "pull_request": 1,
    }
    await bus.publish(subject(ARCHIVED, WORLD), _event(ARCHIVED, archived, 4))
    assert host.pulls[1].state == "closed"
    (comment,) = host.comments[1]
    assert comment.startswith("### O pedido 1 foi arquivado")
    assert "O Para todos escolheu a outra receita." in comment
    assert "pedido-001" not in service.open
    assert service.reviews == []  # a revisão que esperava sai da fila
    assert service.closing == {}
    assert await service.watch() == 0  # o vigia não relata o fechamento: o kernel recusaria


async def test_o_fechamento_que_a_rede_derrubou_sai_numa_volta_seguinte() -> None:
    host = Flaky()
    service, bus, telemetry = _service(host, forbidden=["segredo"])
    await service.start()
    await _deliver(bus)
    host.down = True
    archived = {
        "ticket_id": "pedido-001",
        "number": 1,
        "by": "gerente",
        "comment": "Tem um segredo aqui.",
        "pull_request": 1,
    }
    await bus.publish(subject(ARCHIVED, WORLD), _event(ARCHIVED, archived, 3))
    assert host.pulls[1].state == "open"
    assert "codehost.close_failed" in telemetry.events("warning")
    host.down = False
    assert await service.retry_pending() == 1
    assert host.pulls[1].state == "closed"
    (comment,) = host.comments[1]
    assert "segredo" not in comment.lower()  # o PR é público: o motivo fica só no quadro


class Flaky(MemoryCodeHost):
    """O GitHub que cai na hora de fechar."""

    down: bool = False

    async def close_pull_request(self, number: int) -> None:
        if self.down:
            raise CodeHostError("502 Bad Gateway")
        await super().close_pull_request(number)


async def test_o_pedido_do_plano_manda_o_plano_ao_quadro_uma_vez() -> None:
    """O M35 (ADR-0106): o pedido `planejar` de um projeto entrega o `plano.yaml`, e o publicador
    o manda ao kernel como dado; o PR abre como sempre. A mesma entrega não vai duas vezes."""
    plan = (
        "type: campsverso.data.plano.v1\n"
        "project: projeto-ficha-na-tela\n"
        "tickets:\n"
        "  - id: rota\n"
        "    title: A rota\n"
        "    acceptance: Abre.\n"
        "    size: P\n"
        "    function: programar\n"
    )

    async def files(base: str, patch: str) -> Mapping[str, str | None]:
        return {"docs/projetos/ficha-na-tela/plano.yaml": plan}

    host = MemoryCodeHost()
    bus, telemetry, deliveries = InMemoryBus(), MemoryTelemetry(), MemoryBlobStore()
    deliveries.put(f"{WORLD}/pedido-001/x.patch", b"diff --git a/docs/a.md b/docs/a.md\n")
    service = CodeHostService(
        WORLD,
        bus,
        host,
        deliveries,
        MemoryBlobStore(),
        files,
        lambda _diff, _clearance: [],
        (),
        FakeWallClock(),
        SequentialUuid7Ids(),
        telemetry,
        plan_parse=parse_plan,
    )
    await service.start()
    await _open_project(bus, "projeto-ficha-na-tela")
    created = {
        "ticket_id": "pedido-001",
        "number": 1,
        "title": "O plano: A ficha na tela",
        "project": "projeto-ficha-na-tela",
        "function": "planejar",
    }
    await bus.publish(subject(CREATED, WORLD), _event(CREATED, created, 1))
    await _redeliver(bus, 2, "tiago")
    await _redeliver(bus, 3, "tiago")  # a mesma entrega de novo: o plano não repete
    sent = [e for _, e in bus.published if e["type"] == PLAN]
    assert [e["data"]["ticket_id"] for e in sent] == ["pedido-001"]
    assert sent[0]["data"]["plan"]["tickets"][0]["function"] == "programar"
    assert sent[0]["actor"] == "system/codehost"
    assert len(_reports(bus)) == 1  # o PR do plano abre como o de qualquer pedido


async def test_o_plano_que_falta_ou_nao_se_le_volta_a_quem_planeja() -> None:
    for text, problem in ((None, "não traz o arquivo"), ("a: [", "não se lê")):

        async def files(base: str, patch: str, text: str | None = text) -> Mapping[str, str | None]:
            return {} if text is None else {"docs/projetos/x/plano.yaml": text}

        bus, telemetry, deliveries = InMemoryBus(), MemoryTelemetry(), MemoryBlobStore()
        deliveries.put(f"{WORLD}/pedido-001/x.patch", b"diff --git a/docs/a.md b/docs/a.md\n")
        service = CodeHostService(
            WORLD,
            bus,
            MemoryCodeHost(),
            deliveries,
            MemoryBlobStore(),
            files,
            lambda _diff, _clearance: [],
            (),
            FakeWallClock(),
            SequentialUuid7Ids(),
            telemetry,
            plan_parse=parse_plan,
        )
        await service.start()
        await _open_project(bus, "projeto-x")
        created = {
            "ticket_id": "pedido-001",
            "number": 1,
            "title": "O plano",
            "project": "projeto-x",
            "function": "planejar",
        }
        await bus.publish(subject(CREATED, WORLD), _event(CREATED, created, 1))
        await _redeliver(bus, 2, "tiago")
        assert not [e for _, e in bus.published if e["type"] == PLAN]
        (back,) = [e["data"] for _, e in bus.published if e["type"] == SEND_BACK]
        assert (back["ticket_id"], back["why"]) == ("pedido-001", "plano")
        assert problem in back["comment"]
        assert "codehost.plan_refused" in telemetry.events("warning")


def _design_service(
    host: MemoryCodeHost, text: str | None, forbidden: Sequence[str] = ()
) -> tuple[CodeHostService, InMemoryBus, MemoryTelemetry]:
    """O publicador com uma entrega de desenho da Lívia que muda também um arquivo de código."""

    async def files(base: str, patch: str) -> Mapping[str, str | None]:
        found: dict[str, str | None] = {"apps/ui/src/main.ts": "// mexi"}
        if text is not None:
            found["docs/projetos/ficha-na-tela/desenhos/livia.md"] = text
        return found

    bus, telemetry, deliveries = InMemoryBus(), MemoryTelemetry(), MemoryBlobStore()
    deliveries.put(f"{WORLD}/pedido-001/x.patch", b"diff --git a/docs/a.md b/docs/a.md\n")
    service = CodeHostService(
        WORLD,
        bus,
        host,
        deliveries,
        MemoryBlobStore(),
        files,
        lambda _diff, _clearance: [],
        forbidden,
        FakeWallClock(),
        SequentialUuid7Ids(),
        telemetry,
        dev_names={"livia": "Lívia"},
    )
    return service, bus, telemetry


async def _design_delivered(bus: InMemoryBus) -> None:
    await _open_project(bus, "projeto-ficha-na-tela")
    created = {
        "ticket_id": "pedido-001",
        "number": 1,
        "title": "O desenho: A ficha na tela",
        "project": "projeto-ficha-na-tela",
        "function": "desenhar",
        "assignee": "livia",
    }
    await bus.publish(subject(CREATED, WORLD), _event(CREATED, created, 1))
    await _redeliver(bus, 2, "livia")


async def test_o_desenho_vai_ao_ramo_do_projeto_sem_pr_e_o_texto_ao_quadro() -> None:
    """O M38 (ADR-0110): o publicador põe só o arquivo do desenho no ramo do projeto, num commit
    assinado pelo dev, e manda o texto ao kernel. O código que a entrega mudou fica de fora."""
    host = MemoryCodeHost()
    service, bus, _ = _design_service(host, "## O que eu faria\nA janela.\n")
    await service.start()
    await _design_delivered(bus)
    (sent,) = [e["data"] for _, e in bus.published if e["type"] == DESIGN]
    assert (sent["ticket_id"], sent["text"]) == ("pedido-001", "## O que eu faria\nA janela.")
    commit = host.branches["projeto/ficha-na-tela"][-1]
    assert sent["commit"] == commit.sha
    assert commit.files == {
        "docs/projetos/ficha-na-tela/desenhos/livia.md": "## O que eu faria\nA janela.\n"
    }
    assert commit.author is not None
    assert commit.author.name == "Lívia"
    assert host.pulls == {}  # o desenho não abre PR
    assert _reports(bus) == []


async def test_o_desenho_que_falta_e_grande_ou_tem_palavra_proibida_volta_ao_dev() -> None:
    cases = (
        (None, "não traz o arquivo"),
        ("x" * 3001, "3001 caracteres"),
        ("O segredo do projeto.", "lista proibida"),
    )
    for text, problem in cases:
        host = MemoryCodeHost()
        service, bus, telemetry = _design_service(host, text, forbidden=["segredo"])
        await service.start()
        await _design_delivered(bus)
        assert not [e for _, e in bus.published if e["type"] == DESIGN]
        (back,) = [e["data"] for _, e in bus.published if e["type"] == SEND_BACK]
        assert (back["ticket_id"], back["why"]) == ("pedido-001", "desenho")
        assert problem in back["comment"]
        assert "segredo" not in back["comment"]
        assert len(host.branches["projeto/ficha-na-tela"]) == 1  # só o requisito
        assert "codehost.design_refused" in telemetry.events("warning")


async def test_o_desenho_espera_o_ramo_do_projeto_e_sai_numa_volta_seguinte() -> None:
    host = MemoryCodeHost()
    service, bus, telemetry = _design_service(host, "O desenho.")
    await service.start()
    await _design_delivered(bus)
    host.branches.pop("projeto/ficha-na-tela")  # o ramo ainda não chegou ao GitHub
    await _redeliver(bus, 3, "livia")
    assert not [e for _, e in bus.published if e["type"] == DESIGN][1:]
    assert "codehost.publish_failed" in telemetry.events("warning")
    host.branches["projeto/ficha-na-tela"] = []
    await host.publish_branch("projeto/ficha-na-tela", BASE, {}, "o requisito")
    assert await service.retry_pending() == 1
    assert len([e for _, e in bus.published if e["type"] == DESIGN]) == 2


async def _deliver_in_project(bus: InMemoryBus, project_id: str) -> None:
    created = {
        "ticket_id": "pedido-001",
        "number": 1,
        "title": "A rota da ficha",
        "project": project_id,
        "function": "programar",
    }
    await bus.publish(subject(CREATED, WORLD), _event(CREATED, created, 1))
    await _redeliver(bus, 2, "kenji")


async def test_o_projeto_aberto_ganha_o_ramo_e_os_prs_vao_contra_ele() -> None:
    """O M35 (ADR-0106): o ramo sai da ponta do `main`, com o requisito; a entrega do pedido
    continua no ramo do dev, e o PR vai contra o ramo do projeto."""
    host = MemoryCodeHost()
    state = MemoryBlobStore()
    service, bus, _ = _service(host, state=state)
    await service.start()
    await _open_project(bus, "projeto-ficha-na-tela")
    (commit,) = host.branches["projeto/ficha-na-tela"]
    assert commit.parent == host.main
    assert commit.files == {
        "docs/projetos/ficha-na-tela/requisito.md": "# A ficha na tela\n\nUma tela.\n"
    }
    await _deliver_in_project(bus, "projeto-ficha-na-tela")
    assert host.pulls[1].base == "projeto/ficha-na-tela"
    assert host.pulls[1].branch == "dev/pedido-1"
    assert "contra o ramo do projeto, `projeto/ficha-na-tela`" in host.bodies[1]
    # Depois de uma queda, o ramo que já existe não ganha outro commit.
    again, bus_again, _ = _service(host, state=state)
    assert again.projects["projeto-ficha-na-tela"].created
    again.projects.clear()
    await again.start()
    await _open_project(bus_again, "projeto-ficha-na-tela")
    assert len(host.branches["projeto/ficha-na-tela"]) == 1


async def test_a_entrega_espera_o_ramo_do_projeto_que_a_rede_derrubou() -> None:
    host = FlakyHost()
    service, bus, telemetry = _service(host)
    await service.start()
    await _open_project(bus, "projeto-x")
    await _deliver_in_project(bus, "projeto-x")
    assert host.pulls == {}
    assert "codehost.project_failed" in telemetry.events("warning")
    assert service.pending["pedido-001"]["attempts"] == 1
    host.down = False
    assert await service.retry_pending() == 1
    assert host.pulls[1].base == "projeto/x"


async def test_o_requisito_com_uma_palavra_proibida_fica_so_no_quadro() -> None:
    host = MemoryCodeHost()
    service, bus, telemetry = _service(host, forbidden=["segredo"])
    await service.start()
    await _open_project(bus, "projeto-x", "Mostrar o Segredo na tela.")
    (commit,) = host.branches["projeto/x"]
    text = commit.files["docs/projetos/x/requisito.md"]
    assert text is not None
    assert "segredo" not in text.lower()
    assert "codehost.requirement_withheld" in telemetry.events("warning")


async def test_a_especificacao_vai_ao_ramo_ao_lado_do_requisito() -> None:
    """O M37 (ADR-0108): o YAML que o publicador escreve volta igual ao que o mundo guardou."""
    spec: dict[str, Any] = {
        "type": "campsverso.data.especificacao.v1",
        "project": "projeto-x",
        "objective": 'Ver quem é quem: "sem" abrir o arquivo.',
        "stories": [
            {"id": "h1", "title": "Ver", "priority": 1, "criteria": ["QUANDO clica, DEVE abrir."]}
        ],
        "open": ["A ordem das abas?"],
    }
    host = MemoryCodeHost()
    service, bus, telemetry = _service(host, forbidden=["segredo"])
    await service.start()
    await _open_project(bus, "projeto-x", specification=spec)
    (commit,) = host.branches["projeto/x"]
    assert parse_plan(str(commit.files["docs/projetos/x/especificacao.yaml"])) == spec
    await _open_project(bus, "projeto-y", specification={**spec, "objective": "O Segredo."})
    (held,) = host.branches["projeto/y"]
    assert "segredo" not in str(held.files["docs/projetos/y/especificacao.yaml"]).lower()
    assert "codehost.specification_withheld" in telemetry.events("warning")


async def test_o_veredito_de_um_pedido_de_projeto_vai_ao_quadro() -> None:
    """O M35 (ADR-0106): o veredito e os achados graves, presos ao commit, e o que o dev lê. O do
    pedido solto continua só no comentário do PR."""
    text = "Falta coisa.\n\n1. **leve** · a.py:1 · nome.\n2. **grave** · b.py:2 · apaga o arquivo."
    for project in ("projeto-x", None):
        service, bus, _ = _service(MemoryCodeHost(), reviewer=Reviews(text))
        await service.start()
        await _open_project(bus, "projeto-x")
        await (_deliver(bus) if project is None else _deliver_in_project(bus, project))
        assert await service.review_pending() == 1
        sent = [e["data"] for _, e in bus.published if e["type"] == VERDICT]
        if project is None:
            assert sent == []
            continue
        (verdict,) = sent
        assert (verdict["grave"], verdict["findings"]) == (1, 2)
        assert verdict["head"] == _reports(bus)[0]["head"]
        assert verdict["comment"].splitlines()[1].startswith("2. **grave**")  # o grave primeiro


async def test_a_revisao_de_um_projeto_tenta_de_novo_antes_de_desistir() -> None:
    reviews = Reviews(None)
    service, bus, telemetry = _service(MemoryCodeHost(), reviewer=reviews)
    await service.start()
    await _open_project(bus, "projeto-x")
    await _deliver_in_project(bus, "projeto-x")
    for _ in range(REVIEW_TRIES - 1):
        assert await service.review_pending() == 0
        assert service.reviews == []  # espera a volta do vigia, e não martela o modelo
        await service.retry_pending()
        assert len(service.reviews) == 1
    assert await service.review_pending() == 1
    assert service.reviews == []
    assert len(reviews.read) == REVIEW_TRIES
    assert "codehost.review_failed" in telemetry.events("warning")


async def test_a_entrega_do_projeto_recusada_volta_com_o_motivo() -> None:
    service, bus, _ = _service(MemoryCodeHost(), review=["CLAUDE.md: a constituição não muda"])
    await service.start()
    await _open_project(bus, "projeto-x")
    await _deliver_in_project(bus, "projeto-x")
    (back,) = [e["data"] for _, e in bus.published if e["type"] == SEND_BACK]
    assert back["why"] == "constituicao"
    assert "CLAUDE.md" in back["comment"]
    assert _reports(bus) == []


async def test_o_publicador_confere_a_alcada_do_pedido_do_projeto() -> None:
    """A segunda classe da constituição (o M35): a revisão recebe os caminhos que o plano deu; no
    pedido solto, nenhum plano. O revisor também fica sabendo, e o estado guarda a alçada."""
    given: list[Sequence[str] | None] = []

    def review(_diff: str, clearance: Sequence[str] | None) -> Sequence[str]:
        given.append(clearance)
        return []

    reviews, state = Reviews(), MemoryBlobStore()
    service, bus, _ = _service(MemoryCodeHost(), reviewer=reviews, state=state)
    service._review = review  # pyright: ignore[reportPrivateUsage]
    await service.start()
    await _open_project(bus, "projeto-x")
    created = {
        "ticket_id": "pedido-001",
        "number": 1,
        "title": "O fato da ficha",
        "project": "projeto-x",
        "function": "programar",
        "clearance": ["contracts/events/office/"],
    }
    await bus.publish(subject(CREATED, WORLD), _event(CREATED, created, 1))
    await _redeliver(bus, 2, "kenji")
    assert given == [("contracts/events/office/",)]
    await service.review_pending()
    assert reviews.read[0].clearance == ("contracts/events/office/",)
    again, _, _ = _service(MemoryCodeHost(), state=state)
    assert again.tickets["pedido-001"].clearance == ("contracts/events/office/",)
    loose, other, _ = _service(MemoryCodeHost())
    loose._review = review  # pyright: ignore[reportPrivateUsage]
    await loose.start()
    await _deliver(other)
    assert given[-1] is None
