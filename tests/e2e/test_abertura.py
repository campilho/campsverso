"""A abertura de um projeto do começo ao fim, sem modelo (o M37, ADR-0108; o plano, §11).

O proprietário pede o projeto; os três devs vão à mesa e cada um faz uma pergunta; ele responde uma,
devolve outra e pula a terceira; quem planeja escreve a especificação; ele põe o teto; cada dev
desenha a parte dele, e o desenho vai ao ramo (o M38); o plano cobre as histórias e os pedidos dele
entram no ramo."""

import json
from pathlib import Path
from typing import Any

from campsverso_adapters.plan_yaml import parse_plan
from campsverso_kernel.replay import replay_day
from campsverso_testkit.git_host import GitCodeHost
from campsverso_testkit.oficina import example_office_repo
from campsverso_testkit.pipeline import Pipeline

PROJECT, BRANCH = "projeto-diario", "projeto/diario"
REQUEST = {
    "slug": "diario",
    "title": "O diário da sala",
    "request": "Um diário do que acontece na sala, por dia.",
    "model": "funcionalidade",
}
ANSWERS = {"caminho": {"how": "delegada"}, "aceite": {"how": "pulada"}}


def _facts(pipeline: Pipeline, name: str) -> list[dict[str, Any]]:
    return pipeline.of_type(f"office.{name}")


async def _until(pipeline: Pipeline, name: str, count: int = 1) -> None:
    end = pipeline.core.tick + 2 * pipeline.day
    service, host = pipeline.codehost, pipeline.host
    assert service is not None
    assert host is not None
    while len(_facts(pipeline, name)) < count:
        assert pipeline.core.tick < end, f"{name} não chegou a {count} em dois dias"
        await pipeline.run_until(pipeline.core.tick + pipeline.day // 144)
        await service.retry_pending()
        for number in sorted(host.pulls):
            pull = await host.pull_request(number)
            if pull.state == "open" and pull.ci is None:
                host.set_ci(number, "success")
        await service.watch()
        await service.integrate()


async def test_um_projeto_vai_da_reuniao_ao_plano_sem_modelo(tmp_path: Path) -> None:
    repo = example_office_repo(tmp_path)
    host = GitCodeHost(repo, tmp_path / "fora.git")
    manager: dict[str, Any] = {
        "tickets": [],
        "project": REQUEST,
        "answers": ANSWERS,
        "limits": {"budget_usd": 15, "off_hours": False},
    }
    pipeline = Pipeline(
        cartridge="office_campsverso",
        workshop_repo=repo,
        codehost=True,
        project_host=host,
        helper_config={"gerente": manager},
        devs=["tiago", "kenji", "livia"],
    )
    await pipeline.start()
    await _until(pipeline, "project.planned.v1")

    # A reunião: os três falam uma vez cada, e ela acaba sozinha.
    (started,) = _facts(pipeline, "meeting.started.v1")
    assert started["people"] == ["kenji", "livia", "tiago"]
    assert "missing" not in started
    said = _facts(pipeline, "meeting.said.v1")
    assert [s["avatar_id"] for s in said] == ["kenji", "livia", "tiago"]
    (closed,) = _facts(pipeline, "meeting.closed.v1")
    assert (closed["reason"], closed["questions"]) == ("completa", 3)

    # As três respostas, cada uma de um jeito.
    raised = _facts(pipeline, "question.raised.v1")
    assert [q["item"] for q in raised] == ["quem_usa", "caminho", "aceite"]
    answered = _facts(pipeline, "question.answered.v1")
    assert [a["how"] for a in answered] == ["opcao", "delegada", "pulada"]

    # A especificação leva as respostas, e a pulada fica em aberto.
    (specified,) = _facts(pipeline, "project.specified.v1")
    spec = specified["specification"]
    assert specified["by"] == "tiago"
    assert spec["open"] == [raised[2]["question"]]
    assert len(spec["stories"][0]["criteria"]) == 3

    # O teto abre o projeto de verdade, e o ramo nasce com o requisito e a especificação.
    (opened,) = _facts(pipeline, "project.opened.v1")
    assert (opened["budget_usd"], opened["model"]) == (15, "funcionalidade")
    written = parse_plan(host.text(BRANCH, "docs/projetos/diario/especificacao.yaml"))
    assert written == spec == opened["specification"]

    # O plano cobre a história, e o pedido dele diz qual.
    created = _facts(pipeline, "ticket.created.v1")
    assert [c["stories"] for c in created if c.get("stories")] == [["h1"]]

    # Antes do plano, cada dev chamado desenhou a parte dele, e o desenho está no ramo (o M38).
    assert [(c["function"], c.get("assignee")) for c in created[:4]] == [
        ("desenhar", "kenji"),
        ("desenhar", "livia"),
        ("desenhar", "tiago"),
        ("planejar", None),
    ]
    designed = _facts(pipeline, "project.designed.v1")
    assert sorted(d["by"] for d in designed) == ["kenji", "livia", "tiago"]
    for design in designed:
        written = host.text(BRANCH, f"docs/projetos/diario/desenhos/{design['by']}.md")
        assert written.strip() == design["text"]
    assert _facts(pipeline, "limit.reached.v1") == []
    assert pipeline.of_type("world.command.rejected.v1") == []
    assert json.loads(str(pipeline.core.world.entity_map[PROJECT].attributes["especificacao"]))

    # O replay do primeiro dia dá o mesmo mundo.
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
