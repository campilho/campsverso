"""O `make conferir` (ADR-0102): os níveis, com comandos e um .env falsos, nunca o de verdade."""

import ipaddress
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from campsverso_adapters.certificate import Names, write
from campsverso_supervisor import conferir
from campsverso_supervisor.state import State

ROOT = Path(__file__).resolve().parents[3]
ROLES = (
    "KERNEL ARCHIVER PERCEPTION CONTROLLER GATEWAY OPERATOR BUDGET MIND HELPERS CODEHOST PHONE"
    " KNOWLEDGE"
)
COLIMA = '{"name":"campsverso","status":"Running"}\n{"name":"default","status":"Stopped"}'


class Commands:
    """As respostas de cada programa, pelo começo da linha de comando."""

    def __init__(self, **answers: tuple[int, str]) -> None:
        self.answers = answers
        self.asked: list[list[str]] = []

    def __call__(self, argv: Sequence[str], timeout: float) -> tuple[int, str]:
        self.asked.append(list(argv))
        for start, answer in self.answers.items():
            if " ".join(argv).startswith(start.replace("_", " ")):
                return answer
        return 127, f"sem o programa {argv[0]}"


def _all_there() -> Commands:
    return Commands(
        uv=(0, "uv 0.13.13 (Homebrew 2026-12-04)"),
        pnpm=(0, "12.27.0"),
        openssl=(0, "OpenSSL 3.6.1"),
        colima=(0, COLIMA),
        docker_info=(0, "29.1.0"),
        docker_image=(0, "sha256:abc"),
    )


def _env(tmp_path: Path, *names: str) -> Path:
    path = tmp_path / ".env"
    lines = [f"NATS_{r}_PASSWORD=x" for r in ROLES.split()] + [f"{n}=valor" for n in names]
    path.write_text("# um comentário\n" + "\n".join(lines) + "\nVAZIA=\n")
    return path


def _levels(env: Path, run: Commands, platform: str = "darwin") -> list[conferir.Level]:
    return conferir.check(
        ROOT, {}, run, platform=platform, env_file=env, service=False, certificate=env.parent
    )


def test_os_nomes_do_env_sem_os_valores(tmp_path: Path) -> None:
    names = conferir.env_names(_env(tmp_path, "ANTHROPIC_API_KEY"), {"DO_AMBIENTE": "1"})
    assert "ANTHROPIC_API_KEY" in names
    assert "DO_AMBIENTE" in names
    assert "VAZIA" not in names
    assert "valor" not in " ".join(names)


def test_o_nivel_1_com_tudo_e_a_versao_errada(tmp_path: Path) -> None:
    levels = _levels(_env(tmp_path), _all_there())
    first = levels[0]
    assert [i.what for i in first.items if not i.ok] in ([], ["a tela compilada"])
    wrong = _all_there()
    wrong.answers["uv"] = (0, "uv 0.12.9")
    item = _levels(_env(tmp_path), wrong)[0].items[0]
    assert item == conferir.Item(
        "o uv 0.13.13 (achou o 0.12.9)", False, "instalar o uv 0.13.13 (docs.astral.sh/uv)"
    )


def test_sem_as_senhas_do_nats_o_conserto_e_o_make_secrets(tmp_path: Path) -> None:
    empty = tmp_path / ".env"
    empty.write_text("")
    senhas = next(i for i in _levels(empty, _all_there())[0].items if "NATS" in i.what)
    assert senhas == conferir.Item("as 12 senhas do NATS no .env", False, "make secrets")


def test_o_nivel_2_pede_a_chave_da_anthropic_e_o_resto_e_opcional(tmp_path: Path) -> None:
    without = _levels(_env(tmp_path), _all_there())[1]
    assert not without.ready
    assert without.items[0].fix.startswith(conferir.PERSON)
    with_key = _levels(_env(tmp_path, "ANTHROPIC_API_KEY"), _all_there())[1]
    assert with_key.ready
    assert [i.optional for i in with_key.items] == [False, True, True, True]


def test_o_nivel_3_no_mac_o_colima_o_motor_e_a_imagem(tmp_path: Path) -> None:
    assert _levels(_env(tmp_path), _all_there())[2].ready
    off = _all_there()
    off.answers["colima"] = (0, '{"name":"campsverso","status":"Stopped"}')
    off.answers["docker_info"] = (1, "Cannot connect to the Docker daemon")
    third = _levels(_env(tmp_path), off)[2]
    assert [(i.ok, i.fix) for i in third.items] == [
        (False, "colima start --profile campsverso"),
        (False, "ligar o Colima"),
        (False, "make computador-imagem"),
    ]
    assert ["docker", "image", "inspect"] not in [a[:3] for a in off.asked]  # sem motor, não


def test_sem_o_perfil_o_conserto_cria_a_maquina(tmp_path: Path) -> None:
    run = _all_there()
    run.answers["colima"] = (0, '{"name":"default","status":"Running"}')
    item = _levels(_env(tmp_path), run)[2].items[0]
    assert item.fix == "colima start --profile campsverso --cpu 6 --memory 8 --mount none"


def test_o_nivel_3_no_linux_sem_colima(tmp_path: Path) -> None:
    third = _levels(_env(tmp_path), _all_there(), platform="linux")[2]
    assert [i.what for i in third.items] == [
        "o motor do Docker",
        "a imagem campsverso-computador:atual",
    ]


def test_o_nivel_4_e_a_lista_da_receita(tmp_path: Path) -> None:
    keys = ("ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY")
    fourth = _levels(_env(tmp_path, *keys), _all_there())[3]
    missing = {i.what for i in fourth.items if not i.ok}
    assert any("TELEGRAM_BOT_TOKEN" in w for w in missing)  # leve: o telefone espera
    assert all(i.optional for i in fourth.items if "TELEGRAM" in i.what)
    assert any(i.what == "o arquivo da chave do App" for i in fourth.items)


def test_o_relatorio_nunca_mostra_um_valor(tmp_path: Path) -> None:
    text = conferir.report(_levels(_env(tmp_path, "ANTHROPIC_API_KEY"), _all_there()))
    assert "valor" not in text
    assert "nível 1, sem chave nenhuma" in text
    assert text.splitlines()[-1].startswith("níveis prontos:")


@pytest.mark.parametrize("world", ["nao-existe"])
def test_um_mundo_que_nao_existe(tmp_path: Path, world: str) -> None:
    env = _env(tmp_path)
    levels = conferir.check(ROOT, {}, _all_there(), world=world, env_file=env, certificate=tmp_path)
    assert [i.ok for i in levels[3].items] == [False]


def test_o_nivel_4_e_do_mundo_vivo_ou_do_mais_novo(tmp_path: Path) -> None:
    folder = tmp_path / "config" / "worlds"
    folder.mkdir(parents=True)
    for name in ("office-campsverso-04", "office-campsverso-05", "office-campsverso-teste"):
        (folder / f"{name}.yaml").write_text(f"worldid: {name}\n")
    home = tmp_path / "vivo"
    assert conferir.office_world(tmp_path, home) == "office-campsverso-05"  # nunca subiu
    State(world="config/worlds/office-campsverso-04.yaml").save(home / "estado.json")
    assert conferir.office_world(tmp_path, home) == "office-campsverso-04"


def test_o_servico_e_opcional_no_nivel_4(tmp_path: Path) -> None:
    """O plano do M32, §3: sem o serviço, o nível 4 fica pronto; o conserto é o alvo do make."""
    env = _env(tmp_path)
    off = conferir.check(ROOT, {}, _all_there(), env_file=env, service=False, certificate=tmp_path)
    item = off[3].items[-1]
    assert (item.what, item.ok, item.optional) == ("o supervisor como serviço", False, True)
    assert item.fix == "make escritorio-instalar"
    on = conferir.check(ROOT, {}, _all_there(), env_file=env, service=True, certificate=tmp_path)
    assert on[3].items[-1].ok


NOW = datetime(2026, 12, 15, 12, tzinfo=UTC)


def test_sem_a_rede_de_casa_o_certificado_e_opcional(tmp_path: Path) -> None:
    item = conferir.home_network(ROOT, tmp_path, NOW)
    assert (item.ok, item.optional, item.fix) == (False, True, "make certificado")


def test_o_certificado_avisa_um_mes_antes_de_vencer(tmp_path: Path) -> None:
    write(tmp_path, Names(("mac.local",), (ipaddress.ip_address("192.168.0.20"),)), NOW)
    fine = conferir.home_network(ROOT, tmp_path, NOW)
    near = conferir.home_network(ROOT, tmp_path, NOW + timedelta(days=345))
    gone = conferir.home_network(ROOT, tmp_path, NOW + timedelta(days=400))

    assert fine.ok
    assert "vale até 15/12/2027" in fine.what
    assert (near.ok, near.optional) == (False, True)
    assert "daqui a 20 dias" in near.what
    assert "venceu em 15/12/2027" in gone.what
    assert not gone.ok
