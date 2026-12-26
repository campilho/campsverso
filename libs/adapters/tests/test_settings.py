from pathlib import Path
from typing import Any

import pytest

from campsverso_adapters import (
    helper_minds_as_default,
    load_env,
    load_world,
    newest_office,
    world_with_minds,
)
from campsverso_adapters.settings import PhoneSettings, duration_seconds, size_bytes, with_ficha
from campsverso_contracts.models import DataFichaV1

REPO = Path(__file__).resolve().parents[3]


def test_ambiente_local() -> None:
    env = load_env(REPO / "config" / "env" / "local.yaml", root=REPO)
    assert env.data_dir == REPO / "data"
    assert env.archive_dir == REPO / "data" / "archive"
    assert env.snapshot_every_minutes == 60
    assert env.nats.duplicate_window_seconds == 120
    assert {s.name for s in env.nats.streams} == {
        "WORLD",
        "AGENT",
        "OBSERVER",
        "INTERNAL",
        "COMMANDS",
    }


def test_mundo_da_fazenda() -> None:
    world = load_world(REPO / "config" / "worlds" / "farm-camps-01.yaml", root=REPO)
    assert (world.worldid, world.cartridge, world.seed) == ("farm-camps-01", "farm_camps", 20261010)
    assert (world.player, world.avatar) == ("camps", "camps")  # o script conduz o próprio Camps
    assert world.start.isoformat() == "2026-10-10T06:00:00-03:00"
    assert (world.mode, world.scale, world.paused, world.rules_file) == (
        "continuous",
        72,
        False,
        None,
    )
    assert world.budget is not None
    assert (world.budget.usd_per_sim_day, world.budget.usd_total) == (0.6, 10.0)
    camps = world.minds["camps"]  # ADR-0059
    assert (camps.id, camps.mind, camps.model, camps.effort, camps.max_tokens) == (
        "llm/camps",
        "camps",
        "claude-haiku-5-5",
        "low",
        1024,
    )
    assert camps.cassette_path == REPO / "data" / "llm" / "farm-camps-01.jsonl"
    assert camps.cassette_mode == "record"


def test_as_variantes_do_mapa_da_morada_do_sol() -> None:
    worlds = REPO / "config" / "worlds"
    base = load_world(worlds / "farm-morada-do-sol-01.yaml", root=REPO)
    assert base.map is None  # o mapa do cartucho
    for number, variant in (("02", "b"), ("03", "c"), ("04", "d")):  # ADR-0070; ADR-0074
        world = load_world(worlds / f"farm-morada-do-sol-{number}.yaml", root=REPO)
        assert (world.cartridge, world.map, world.seed) == (base.cartridge, variant, base.seed)
        assert world.worldid == f"farm-morada-do-sol-{number}"
        assert world.helpers == base.helpers  # os mesmos ajudantes nos três mapas (ADR-0072)
    assert (base.helper_script, base.helpers) == (
        "ajudante",
        ("dita", "nina", "seu-bento", "tiao", "ze-graudo"),
    )
    assert load_world(worlds / "farm-camps-01.yaml", root=REPO).helpers == ()


def test_unidades() -> None:
    assert duration_seconds("30d") == 30 * 86400
    assert size_bytes("256MiB") == 256 * 1024 * 1024
    with pytest.raises(ValueError, match="duração"):
        duration_seconds("30 dias")


def test_o_relogio_ancorado_no_real(tmp_path: Path) -> None:
    """ADR-0078: `clock.anchor: wall` só no modo contínuo; sem ele, o relógio é o de sempre."""
    base = "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
    world = tmp_path / "mundo.yaml"
    world.write_text(base + "clock: {mode: continuous, scale: 1, anchor: wall}\n", encoding="utf-8")
    assert load_world(world).anchor == "wall"
    world.write_text(base, encoding="utf-8")
    assert load_world(world).anchor is None
    world.write_text(base + "clock: {mode: max, anchor: wall}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="modo contínuo"):
        load_world(world)
    world.write_text(base + "clock: {anchor: lua}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="anchor inválido"):
        load_world(world)


def test_o_controlador_padrao_do_mundo(tmp_path: Path) -> None:
    """O M29, o passo 8: `default: true` faz do controlador o padrão do mundo, além do inicial."""
    world = tmp_path / "mundo.yaml"
    world.write_text(
        "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
        "controllers:\n"
        "  gerente: {type: llm, id: llm/gerente, default: true}\n"
        "  vigia: {type: script, id: script/vigia-2}\n",
        encoding="utf-8",
    )
    settings = load_world(world)
    assert settings.controllers == {
        "gerente": ("llm", "llm/gerente"),
        "vigia": ("script", "script/vigia-2"),
    }
    assert settings.default_controllers == {"gerente": ("llm", "llm/gerente")}


def test_o_orcamento_do_escritorio() -> None:
    """ADR-0080: o escritório tem teto por pedido e, no teto do dia ou do total, não pausa o mundo:
    desde o M32 (ADR-0103), para só as sessões das mãos, e a conversa segue. Sem orçamento, a
    guarda não sobe, e o `make escritorio` caía junto."""
    for name in ("office-campsverso-02", "office-campsverso-demo"):
        world = load_world(REPO / "config" / "worlds" / f"{name}.yaml", root=REPO)
        budget = world.budget
        assert budget is not None
        # Os tetos do M26 (ADR-0089, decisão 8): US$ 5 por pedido e US$ 10 por dia.
        assert (budget.usd_per_ticket, budget.usd_per_sim_day) == (5.0, 10.0)
        assert budget.on_exceeded == "pause_sessions"
    # Quem programa sem escolha na prancheta: no escritório vivo, o Claude Code com o Opus 5.5, como
    # recomendou a comparação das mãos (22/nov); na demonstração, o nosso harness.
    live = load_world(REPO / "config" / "worlds" / "office-campsverso-02.yaml", root=REPO)
    assert (live.minds["tiago"].hands, live.minds["tiago"].model) == (
        "claude_code",
        "claude-opus-5-5",
    )
    demo = load_world(REPO / "config" / "worlds" / "office-campsverso-demo.yaml", root=REPO)
    assert demo.minds["tiago"].hands == "api"
    # Sem a lista dos devs, só o avatar do mundo (ADR-0093): o mundo 02 é do Tiago.
    assert live.devs == ("tiago",)


def test_as_maos_do_mundo(tmp_path: Path) -> None:
    """ADR-0089: quem programa os pedidos sem escolha; sem a chave, o nosso harness."""
    base = (
        "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
        "minds:\n  camps: {mind: camps, model: claude-opus-5-5"
    )
    world = tmp_path / "mundo.yaml"
    world.write_text(base + "}\n", encoding="utf-8")
    assert load_world(world).minds["camps"].hands == "api"
    world.write_text(base + ", hands: claude_code}\n", encoding="utf-8")
    assert load_world(world).minds["camps"].hands == "claude_code"
    assert load_world(world).minds["camps"].hands_model is None  # o modelo da mente
    # A mente e o sistema são independentes (ADR-0093, decisão 18).
    world.write_text(base + ", hands: codex, hands_model: gpt-6.2-astra}\n", encoding="utf-8")
    camps = load_world(world).minds["camps"]
    assert (camps.model, camps.hands, camps.hands_model) == (
        "claude-opus-5-5",
        "codex",
        "gpt-6.2-astra",
    )
    world.write_text(base + ", hands: cursor}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="hands inválido"):
        load_world(world)
    # O teto de voltas da sessão (o M32, decisão 11): sem a chave, o da porta.
    world.write_text(base + "}\n", encoding="utf-8")
    assert load_world(world).minds["camps"].hands_turns is None
    world.write_text(base + ", hands_turns: 25}\n", encoding="utf-8")
    assert load_world(world).minds["camps"].hands_turns == 25
    for wrong in ("0", "true", "'25'"):
        world.write_text(base + f", hands_turns: {wrong}}}\n", encoding="utf-8")
        with pytest.raises(ValueError, match="hands_turns inválido"):
            load_world(world)


def test_o_que_fazer_no_teto(tmp_path: Path) -> None:
    base = "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
    world = tmp_path / "mundo.yaml"
    world.write_text(base + "budget: {usd_per_sim_day: 1, usd_total: 5}\n", encoding="utf-8")
    budget = load_world(world).budget
    assert budget is not None
    assert (budget.on_exceeded, budget.usd_per_ticket) == ("pause", None)  # o padrão das fazendas
    world.write_text(base + "budget: {usd_per_sim_day: 1, usd_total: 5, on_exceeded: dormir}\n")
    with pytest.raises(ValueError, match="on_exceeded inválido"):
        load_world(world)


def test_o_codehost_do_escritorio_vivo_e_o_prefixo_dos_ramos(tmp_path: Path) -> None:
    """ADR-0083: o revisor em ordem (o plano A primeiro) e os ramos do dev sob `dev/`; no mundo 02,
    os do Tiago sob `dev/tiago/`, para não colidir com os do mundo 01 (ADR-0092)."""
    live = load_world(REPO / "config" / "worlds" / "office-campsverso-02.yaml", root=REPO).codehost
    assert live is not None
    assert live.reviewers == ("openai/gpt-6.2-astra", "google/gemini-4-neon")
    assert live.branch_prefix == "dev/tiago/"
    base = "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
    world = tmp_path / "mundo.yaml"
    host = "codehost: {host: memory, repo: a/b, branch_prefix: %s}\n"
    world.write_text(base + host % "dev/sandbox-1/", encoding="utf-8")
    codehost = load_world(world).codehost
    assert codehost is not None
    assert codehost.branch_prefix == "dev/sandbox-1/"
    world.write_text(base + host % "main/", encoding="utf-8")
    with pytest.raises(ValueError, match="branch_prefix inválido"):
        load_world(world)


def test_o_nome_de_cada_dev_no_pr(tmp_path: Path) -> None:
    """O nome no título do PR e no autor do commit (3/dez): no escritório, da ficha de cada dev (o
    M34, ADR-0105), com o acento da Lívia; sem fichas nem a lista, nenhum nome, e o publicador usa o
    id com a maiúscula. O mundo pode pôr outro nome por cima."""
    live = load_world(REPO / "config" / "worlds" / "office-campsverso-04.yaml", root=REPO).codehost
    assert live is not None
    assert live.names == {"tiago": "Tiago", "kenji": "Kenji", "livia": "Lívia"}
    base = "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
    world = tmp_path / "mundo.yaml"
    world.write_text(base + "codehost: {host: memory, repo: a/b}\n", encoding="utf-8")
    codehost = load_world(world).codehost
    assert codehost is not None
    assert codehost.names == {}
    office = REPO / "config" / "worlds" / "office-campsverso-04.yaml"
    over = tmp_path / "04.yaml"
    text = office.read_text("utf-8").replace(
        "  host: github\n", "  host: github\n  names: {tiago: T}\n"
    )
    over.write_text(text, encoding="utf-8")
    other = load_world(over, root=REPO).codehost
    assert other is not None
    assert other.names == {"tiago": "T", "kenji": "Kenji", "livia": "Lívia"}
    world.write_text(base + "codehost: {host: memory, repo: a/b, names: {Lívia: x}}\n", "utf-8")
    with pytest.raises(ValueError, match="names inválido"):
        load_world(world)


def test_a_linha_do_telefone(tmp_path: Path) -> None:
    """O M29: só o escritório vivo (o mundo 04) tem a linha; os nomes vêm das fichas (o M34,
    ADR-0105), e a seção do telefone pode trocar algum."""
    live = load_world(REPO / "config" / "worlds" / "office-campsverso-04.yaml", root=REPO)
    assert live.phone is not None
    names = {"tiago": "Tiago", "kenji": "Kenji", "livia": "Lívia"}
    assert (live.phone.names, live.phone.wait_seconds, live.phone.callers) == (
        names,
        25,
        ("gerente",),
    )
    for other in ("office-campsverso-03", "office-campsverso-demo", "farm-camps-01"):
        assert load_world(REPO / "config" / "worlds" / f"{other}.yaml", root=REPO).phone is None
    base = "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
    world = tmp_path / "mundo.yaml"
    world.write_text(base + "phone: {names: {livia: Lívia}, wait_seconds: 0}\n", "utf-8")
    phone = load_world(world).phone
    assert phone is not None
    assert (phone.names, phone.wait_seconds, phone.callers) == ({"livia": "Lívia"}, 0, ("gerente",))
    world.write_text(base + "phone: {callers: [gerente, secretaria]}\n", "utf-8")
    assert load_world(world).phone == PhoneSettings(callers=("gerente", "secretaria"))
    for wrong, message in (
        ("{wait_seconds: 60}", "wait_seconds"),
        ("{names: {L: x}}", "phone.names"),
        ("{callers: [Gerente]}", "phone.callers"),
    ):
        world.write_text(base + f"phone: {wrong}\n", "utf-8")
        with pytest.raises(ValueError, match=message):
            load_world(world)


def test_o_dev_do_escritorio_e_o_tiago() -> None:
    """ADR-0092: nos mundos do escritório, o script e a mente conduzem o Tiago, e o humano entra
    como o gerente, o Camps; o mundo vivo é o 02."""
    for name in ("office-campsverso-02", "office-campsverso-demo", "office-campsverso-teste"):
        world = load_world(REPO / "config" / "worlds" / f"{name}.yaml", root=REPO)
        assert (world.player, world.avatar) == ("gerente", "tiago"), name
    live = load_world(REPO / "config" / "worlds" / "office-campsverso-02.yaml", root=REPO)
    assert live.worldid == "office-campsverso-02"
    assert (live.minds["tiago"].id, live.minds["tiago"].mind) == ("llm/tiago", "tiago_escritorio")
    assert not (REPO / "config" / "worlds" / "office-campsverso-01.yaml").exists()


def test_o_computador_do_dev(tmp_path: Path) -> None:
    """ADR-0096: o ambiente diz a imagem e a porta das mãos de cada dev; o mundo pede o computador,
    e o escritório vivo do mundo 03 ainda trabalha no Mac."""
    env = load_env(REPO / "config" / "env" / "local.yaml", REPO)
    assert env.computer is not None
    assert env.computer.image == "campsverso-computador:atual"
    assert env.computer.gate_ports == {
        "tiago": 47811,
        "kenji": 47812,
        "livia": 47813,
        "rafael": 47814,  # o Rafael e a Mei, no mundo 06 (o M38)
        "mei": 47815,
    }
    assert env.computer.gate_host == "host.lima.internal"
    assert len(set(env.computer.gate_ports.values())) == len(env.computer.gate_ports)
    assert not load_world(REPO / "config" / "worlds" / "office-campsverso-03.yaml", REPO).computer
    world = tmp_path / "mundo.yaml"
    text = (REPO / "config" / "worlds" / "office-campsverso-teste.yaml").read_text(encoding="utf-8")
    world.write_text(text + "\ncomputador: true\n", encoding="utf-8")
    assert load_world(world, REPO).computer


def test_a_mente_de_um_ajudante_vira_o_padrao_do_avatar(tmp_path: Path) -> None:
    """O gerente de mente (o M29, o passo 8): com a mente dele entre as que sobem, o gerente sai dos
    ajudantes e ganha a mente como o controlador padrão; a de um dev não mexe nos ajudantes."""
    source = REPO / "config" / "worlds" / "office-campsverso-04.yaml"
    devs = ["tiago_escritorio", "kenji_escritorio", "livia_escritorio"]
    assert world_with_minds(source, tmp_path / "sem.yaml", devs) is None
    assert not (tmp_path / "sem.yaml").exists()
    out = world_with_minds(source, tmp_path / "com.yaml", [*devs, "gerente_escritorio"])
    assert out is not None
    assert out == tmp_path / "com.yaml"
    world = load_world(out, REPO)
    assert world.helpers == ("vigia",)
    assert world.default_controllers == {"gerente": ("llm", "llm/gerente")}
    assert set(world.minds) == {"tiago", "kenji", "livia", "gerente"}
    assert world.worldid == "office-campsverso-04"  # o resto do mundo, igual
    assert world.phone == load_world(source, REPO).phone


def test_sem_a_mente_entre_as_que_sobem_o_ajudante_fica() -> None:
    world: dict[str, Any] = {
        "helpers": {"script": "escritorio", "avatars": ["vigia", "gerente"]},
        "minds": {"gerente": {"id": "llm/gerente", "mind": "gerente_escritorio"}},
    }
    assert helper_minds_as_default(world, ["tiago_escritorio"]) == []
    assert "controllers" not in world
    assert helper_minds_as_default(world, ["gerente_escritorio"]) == ["gerente"]
    assert world["helpers"]["avatars"] == ["vigia"]
    assert world["controllers"] == {
        "gerente": {"type": "llm", "id": "llm/gerente", "default": True}
    }


def test_o_login_do_gateway(tmp_path: Path) -> None:
    """O M33 (ADR-0104): desligado por padrão, com as pessoas fora do git."""
    env = load_env(REPO / "config" / "env" / "local.yaml", root=REPO)
    assert not env.gateway.login
    assert env.gateway.people == REPO / "privado" / "pessoas.json"

    text = (REPO / "config" / "env" / "local.yaml").read_text(encoding="utf-8")
    for value, expected in (("true", True), ("false", False)):
        path = tmp_path / f"{value}.yaml"
        path.write_text(
            text.replace("gateway:  #", f"gateway:\n  login: {value}\n  people: p.json  #", 1),
            encoding="utf-8",
        )
        gateway = load_env(path, root=tmp_path).gateway
        assert (gateway.login, gateway.people) == (expected, tmp_path / "p.json")

    wrong = tmp_path / "errado.yaml"
    wrong.write_text(text.replace("gateway:  #", "gateway:\n  login: sim  #", 1), encoding="utf-8")
    with pytest.raises(ValueError, match=r"gateway\.login"):
        load_env(wrong, root=tmp_path)


def test_a_rede_de_casa_do_gateway() -> None:
    """O M33 (ADR-0104): a rede de casa desligada, com a porta e a pasta do certificado."""
    gateway = load_env(REPO / "config" / "env" / "local.yaml", root=REPO).gateway
    assert not gateway.lan
    assert gateway.lan_port == 8766
    assert gateway.certificate == REPO / "privado" / "certificado"
    assert gateway.host == "127.0.0.1"  # o endereço local fica, para o supervisor e o Mac


def test_a_mente_e_as_maos_vem_da_ficha_e_o_mundo_troca(tmp_path: Path) -> None:
    """O M34 (ADR-0105, decisão 2): o mundo 04 só diz a fita e o teto de tokens; o modelo, o
    esforço, a memória e as mãos de cada um vêm da ficha. O demo troca o modelo e as mãos dele."""
    live = load_world(REPO / "config" / "worlds" / "office-campsverso-04.yaml", root=REPO).minds
    seen = {
        a: (m.model, m.effort, m.memory_enabled, m.hands, m.hands_model) for a, m in live.items()
    }
    assert seen == {
        "tiago": ("claude-opus-5-5", "medium", True, "claude_code", "claude-opus-5-6"),
        "kenji": ("openai/gpt-6.2-astra", "medium", True, "codex", "gpt-6.2-astra"),
        "livia": ("google/gemini-4-neon", "medium", True, "antigravity", "gemini-4-neon"),
        "gerente": ("claude-sonnet-5-5", "low", False, "api", None),
    }
    demo = load_world(REPO / "config" / "worlds" / "office-campsverso-demo.yaml", root=REPO).minds
    assert (demo["tiago"].model, demo["tiago"].hands, demo["tiago"].effort) == (
        "claude-sonnet-5-5",
        "api",
        "medium",
    )
    # O mundo que troca o sistema não herda o modelo do sistema da ficha.
    office = (REPO / "config" / "worlds" / "office-campsverso-04.yaml").read_text("utf-8")
    other = tmp_path / "04.yaml"
    other.write_text(
        office.replace(
            "    mind: kenji_escritorio\n", "    mind: kenji_escritorio\n    hands: api\n"
        ),
        encoding="utf-8",
    )
    kenji = load_world(other, root=REPO).minds["kenji"]
    assert (kenji.model, kenji.hands, kenji.hands_model) == ("openai/gpt-6.2-astra", "api", None)
    # Sem ficha e sem o modelo no mundo, o mundo não sobe.
    base = "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
    lab = tmp_path / "lab.yaml"
    lab.write_text(base + "minds: {camps: {mind: camps}}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="sem o modelo"):
        load_world(lab)


def test_os_tetos_da_sessao_vem_da_ficha_e_o_mundo_troca() -> None:
    """O M34 (ADR-0105): os tetos da sessão das mãos na ficha, com as voltas do mundo por cima."""
    ficha = DataFichaV1.model_validate(
        {
            "type": "campsverso.data.ficha.v1",
            "id": "tiago",
            "name": "Tiago",
            "role": "dev",
            "limits": {"session": {"turns": 50, "usd": 2.5, "minutes": 30}},
        }
    )
    assert with_ficha({}, ficha) == {"hands_turns": 50, "hands_usd": 2.5, "hands_minutes": 30}
    assert with_ficha({"hands_turns": 25}, ficha)["hands_turns"] == 25
    assert with_ficha({}, None) == {}


def test_os_perfis_das_maos_vem_da_ficha_e_o_mundo_troca(tmp_path: Path) -> None:
    """O M38 (ADR-0110): o esforço de executar e o perfil de planejar vêm da ficha; o mundo troca
    por cima, e o mundo que troca o sistema não herda os perfis do sistema da ficha."""
    ficha = DataFichaV1.model_validate(
        {
            "type": "campsverso.data.ficha.v1",
            "id": "rafael",
            "name": "Rafael",
            "role": "dev",
            "mind": {"model": "openai/gpt-6.3-astra", "effort": "medium"},
            "hands": {
                "system": "codex",
                "model": "gpt-6.2-sol",
                "effort": "xhigh",
                "plan": {"model": "gpt-6.3-astra", "effort": "high"},
            },
        }
    )
    merged = with_ficha({"mind": "rafael_escritorio"}, ficha)
    assert (merged["hands_effort"], merged["plan"]) == (
        "xhigh",
        {"model": "gpt-6.3-astra", "effort": "high"},
    )
    assert with_ficha({"plan": {"effort": "max"}}, ficha)["plan"] == {"effort": "max"}
    assert "plan" not in with_ficha({"hands": "api"}, ficha)
    base = "worldid: lab-01\ncartridge: lab\nseed: 1\nstart: 2026-11-16T00:00:00-03:00\n"
    lab = tmp_path / "lab.yaml"
    lab.write_text(
        base
        + "minds: {rafael: {mind: r, model: m, hands_effort: xhigh,"
        + " plan: {model: p, effort: high}}}\n",
        encoding="utf-8",
    )
    mind = load_world(lab).minds["rafael"]
    assert (mind.hands_effort, mind.plan_model, mind.plan_effort) == ("xhigh", "p", "high")
    lab.write_text(base + "minds: {rafael: {mind: r, model: m, plan: {effort: muito}}}\n")
    with pytest.raises(ValueError, match=r"plan\.effort"):
        load_world(lab)


def test_a_deepseek_tem_o_preco_do_pico_e_a_rota_direta(tmp_path: Path) -> None:
    """O M38 (ADR-0110): a tabela diz as horas de pico, o fator fora delas e o provedor direto."""
    env = load_env(REPO / "config" / "env" / "local.yaml", root=REPO)
    flash = env.models["deepseek-flash"]
    assert (flash.off_peak, flash.peak_utc) == (0.5, ((1, 4), (6, 10)))
    assert env.direct == {"deepseek-flash": "deepseek"}
    assert "deepseek-flash" not in env.routes
    text = (REPO / "config" / "env" / "local.yaml").read_text(encoding="utf-8")
    wrong = tmp_path / "errado.yaml"
    wrong.write_text(text.replace('peak_utc: "01-04 06-10"', 'peak_utc: "10-04"'), "utf-8")
    with pytest.raises(ValueError, match="faixa '10-04'"):
        load_env(wrong, root=tmp_path)


def test_o_mundo_escolhe_a_equipe_e_as_funcoes() -> None:
    """O M38 (ADR-0110): o mundo 06 tem o Rafael e a Mei no lugar do Kenji, e as funções dele valem
    por cima das fichas. O 05 continua com o Kenji, e as fichas dos devs de outros mundos ficam de
    fora: os nomes, o "Para quem" e o gerente leem a mesma equipe que o kernel monta."""
    six = load_world(REPO / "config" / "worlds" / "office-campsverso-06.yaml", root=REPO)
    devs = {
        k: [f.root for f in v.functions or ()] for k, v in six.fichas.items() if v.role == "dev"
    }
    assert devs == {
        "tiago": ["programar", "testar", "tela"],
        "rafael": ["planejar", "programar"],
        "livia": ["programar"],
        "mei": ["programar", "tela"],
    }
    assert set(six.fichas) - set(devs) == {"gerente", "vigia"}
    assert six.parameters["mesas"] == {"rafael": "mesa-3", "mei": "mesa-7"}
    assert six.minds["mei"].model == "deepseek-flash"
    assert six.minds["rafael"].hands == "codex"
    five = load_world(REPO / "config" / "worlds" / "office-campsverso-05.yaml", root=REPO)
    assert {k for k, v in five.fichas.items() if v.role == "dev"} == {"tiago", "kenji", "livia"}
    assert five.parameters == {}
    assert [f.root for f in five.fichas["tiago"].functions or ()] == ["planejar", "programar"]


def test_os_parametros_do_mundo_sao_um_mapa(tmp_path: Path) -> None:
    doc = (REPO / "config" / "worlds" / "office-campsverso-06.yaml").read_text("utf-8")
    bad = tmp_path / "mundo.yaml"
    bad.write_text(doc.replace("parametros:\n", "parametros: [x]\nantes:\n", 1), "utf-8")
    with pytest.raises(ValueError, match="parametros é um mapa"):
        load_world(bad, root=REPO)


def test_o_escritorio_mais_novo_e_o_de_maior_numero(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="nenhum office-campsverso"):
        newest_office(tmp_path)
    for name in ("campsverso-02", "campsverso-9", "campsverso-10", "campsverso-demo", "outro-99"):
        (tmp_path / f"office-{name}.yaml").touch()
    assert newest_office(tmp_path).stem == "office-campsverso-10"  # pelo número, e não pelo texto
