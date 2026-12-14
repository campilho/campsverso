"""O supervisor como serviço (o plano do M32, §3): o plist do launchd e a unidade do systemd,
conferidos só na geração; a instalação de verdade é a prova no Mac, com o ok do usuário."""

import plistlib
from collections.abc import Sequence
from pathlib import Path

import pytest

from campsverso_supervisor import main as supervisor_main
from campsverso_supervisor.servico import (
    LABEL,
    Service,
    install,
    installed,
    plist,
    remove,
    service_of,
    target,
    unit,
)

WHERE = {"uv": "/opt/uv/bin/uv", "git": "/usr/bin/git", "pnpm": "/opt/node/bin/pnpm"}


def _service(tmp_path: Path) -> Service:
    repo = tmp_path / "CampsVerso"
    repo.mkdir()
    return service_of(repo, None, WHERE.get)


def test_o_plist_leva_os_caminhos_o_path_e_volta_so_se_cair(tmp_path: Path) -> None:
    service = _service(tmp_path)
    assert service.home == (tmp_path / "campsverso-vivo").resolve()
    data = plistlib.loads(plist(service))
    assert data["Label"] == LABEL
    assert data["ProgramArguments"][:2] == ["/opt/uv/bin/uv", "run"]
    assert data["ProgramArguments"][-3:] == ["--home", str(service.home), "--servico"]
    assert data["WorkingDirectory"] == str(service.repo)
    path = data["EnvironmentVariables"]["PATH"].split(":")
    assert path[:3] == ["/opt/uv/bin", "/usr/bin", "/opt/node/bin"]  # sem repetir a pasta
    assert "/bin" in path
    assert data["KeepAlive"] == {"SuccessfulExit": False}
    assert data["RunAtLoad"] is True
    assert data["ExitTimeOut"] >= 120  # a parada em ordem
    assert data["StandardErrorPath"] == str(service.home / "logs" / "supervisor.err.log")


def test_a_unidade_do_systemd_e_o_mesmo_desenho(tmp_path: Path) -> None:
    text = unit(_service(tmp_path))
    assert "Restart=on-failure" in text
    assert "ExecStart=/opt/uv/bin/uv run --locked --env-file .env python -m" in text
    assert text.rstrip().endswith("WantedBy=default.target")


def test_sem_o_uv_nao_ha_servico(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="uv"):
        service_of(tmp_path, None, lambda _: None)


def test_instalar_escreve_e_carrega_e_remover_tira(tmp_path: Path) -> None:
    service = _service(tmp_path)
    ran: list[list[str]] = []

    def run(argv: Sequence[str]) -> int:
        ran.append(list(argv))
        return 0

    user = tmp_path / "usuario"
    code = install(
        service,
        "darwin",
        run=run,
        busy=lambda _: False,
        loaded=lambda _: True,
        user_home=user,
        uid=501,
    )
    assert code == 0
    assert installed("darwin", user)
    assert target("darwin", user).parent == user / "Library" / "LaunchAgents"
    assert ran == [
        ["launchctl", "bootout", f"gui/501/{LABEL}"],
        ["launchctl", "bootstrap", "gui/501", str(target("darwin", user))],
    ]
    assert service.logs.is_dir()
    remove("darwin", run=run, user_home=user, uid=501)
    assert not installed("darwin", user)
    assert ran[-1] == ["launchctl", "bootout", f"gui/501/{LABEL}"]


def test_com_o_escritorio_no_terminal_nao_instala(tmp_path: Path) -> None:
    ran: list[list[str]] = []
    user = tmp_path / "usuario"
    code = install(
        _service(tmp_path),
        "linux",
        run=lambda a: ran.append(list(a)) or 0,
        busy=lambda _: True,
        user_home=user,
    )
    assert code == 1
    assert ran == []
    assert not installed("linux", user)


def test_no_linux_a_unidade_vai_para_o_systemd_do_usuario(tmp_path: Path) -> None:
    ran: list[list[str]] = []
    user = tmp_path / "usuario"
    install(
        _service(tmp_path),
        "linux",
        run=lambda a: ran.append(list(a)) or 0,
        busy=lambda _: False,
        user_home=user,
    )
    assert (
        target("linux", user)
        == user / ".config" / "systemd" / "user" / "campsverso-escritorio.service"
    )
    assert ran[-1] == ["systemctl", "--user", "enable", "--now", "campsverso-escritorio.service"]


async def test_como_servico_a_configuracao_errada_sai_com_zero(tmp_path: Path) -> None:
    """Outro mundo sem `--trocar-mundo` é uma configuração errada: no terminal, sai com 2; como
    serviço, com 0, e o launchd não o sobe de novo em laço."""
    base = ["--repo", str(tmp_path), "--home", str(tmp_path / "vivo"), "--sem-ci"]
    supervisor_main.settle(supervisor_main._parse([*base, "--world", "a.yaml"]))  # pyright: ignore[reportPrivateUsage]
    other = [*base, "--world", "b.yaml"]
    assert await supervisor_main.run(supervisor_main._parse(other)) == 2  # pyright: ignore[reportPrivateUsage]
    service = supervisor_main._parse([*other, "--servico"])  # pyright: ignore[reportPrivateUsage]
    assert await supervisor_main.run(service) == 0


def test_sem_o_servico_de_antes_nao_ha_bootout(tmp_path: Path) -> None:
    ran: list[list[str]] = []
    code = install(
        _service(tmp_path),
        "darwin",
        run=lambda a: ran.append(list(a)) or 0,
        busy=lambda _: False,
        loaded=lambda _: False,
        user_home=tmp_path / "user",
        uid=501,
    )
    assert code == 0
    assert [a[1] for a in ran] == ["bootstrap"]
