"""O supervisor como serviço do usuário (o plano do M32, §3; decisão 8): sobe com o login, volta se
cair e não volta se sair por uma configuração errada. Sem `sudo` e sem programa novo.

    make escritorio-instalar   # uv run python -m campsverso_supervisor.servico instalar
    make escritorio-remover    # ... remover
    make escritorio-instalar SECO=1   # só mostra o arquivo

No Mac, um agente do `launchd` em `~/Library/LaunchAgents/<rótulo>.plist`, carregado com
`launchctl bootstrap gui/<uid>`; no Linux, a unidade do `systemd` do usuário em
`~/.config/systemd/user/`, ligada com `systemctl --user enable --now`. O processo é o mesmo do
`make escritorio`, com `--servico`: uma configuração errada (o mundo, a chave do CI) sai com 0,
e o `KeepAlive` com `SuccessfulExit` falso (ou o `Restart=on-failure`) não o sobe de novo em laço.

O arquivo leva os caminhos absolutos e o `PATH` de quem instala (o uv, o git, o pnpm e o Node, o
Docker e o Colima), porque o `launchd` não lê o perfil do terminal; o `.env` chega como no
`make escritorio`, pelo `--env-file` do uv. Os logs ficam em `<casa>/logs/`.
"""

import argparse
import os
import plistlib
import shutil
import socket
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

LABEL = "local.campsverso.escritorio"
UNIT = "campsverso-escritorio.service"
# Os programas que o supervisor e as pilhas chamam pelo nome; a pasta de cada um vai no PATH.
TOOLS = ("uv", "git", "pnpm", "node", "docker", "colima", "openssl", "make")
BASE_PATH = ("/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin")
STOP_SECONDS = 180  # a parada em ordem: as mentes fecham a sessão com a nota, e a pilha cai
THROTTLE_SECONDS = 30  # entre uma queda e a volta
PORT = 8765


@dataclass(frozen=True, slots=True)
class Service:
    """O que o arquivo precisa saber: onde está o repositório, a casa, o uv e o PATH."""

    repo: Path
    home: Path
    uv: Path
    path: tuple[str, ...]

    def argv(self) -> list[str]:
        return [
            str(self.uv),
            "run",
            "--locked",
            "--env-file",
            ".env",
            "python",
            "-m",
            "campsverso_supervisor.main",
            "--home",
            str(self.home),
            "--servico",
        ]

    @property
    def logs(self) -> Path:
        return self.home / "logs"


def service_of(
    repo: Path, home: Path | None, which: Callable[[str], str | None] = shutil.which
) -> Service:
    """O serviço desta máquina: o uv e as pastas dos programas, achados agora."""
    repo = repo.resolve()
    uv = which("uv")
    if uv is None:
        raise SystemExit("o uv não está no PATH: instale-o antes (o README, nível 1)")
    folders: list[str] = []
    for tool in TOOLS:
        found = which(tool)
        if found is not None and (folder := str(Path(found).parent)) not in folders:
            folders.append(folder)
    folders += [f for f in BASE_PATH if f not in folders]
    return Service(
        repo, (home or repo.parent / "campsverso-vivo").resolve(), Path(uv), tuple(folders)
    )


def plist(service: Service) -> bytes:
    """O agente do `launchd` (`man launchd.plist`, lido em 13/dez)."""
    return plistlib.dumps(
        {
            "Label": LABEL,
            "ProgramArguments": service.argv(),
            "WorkingDirectory": str(service.repo),
            "EnvironmentVariables": {"PATH": ":".join(service.path), "PYTHONIOENCODING": "utf-8"},
            "RunAtLoad": True,
            # Volta se cair (saída diferente de 0); a parada em ordem e a configuração errada saem
            # com 0 e ficam paradas.
            "KeepAlive": {"SuccessfulExit": False},
            "ThrottleInterval": THROTTLE_SECONDS,
            "ExitTimeOut": STOP_SECONDS,
            # Sem o freio de CPU e de disco do padrão: o mundo anda a 250 ms (ADR-0081).
            "ProcessType": "Interactive",
            "StandardOutPath": str(service.logs / "supervisor.out.log"),
            "StandardErrorPath": str(service.logs / "supervisor.err.log"),
        },
        sort_keys=True,
    )


def unit(service: Service) -> str:
    """A unidade do `systemd` do usuário: o mesmo desenho, para o Linux."""
    argv = " ".join(_quoted(a) for a in service.argv())
    return "\n".join(
        [
            "[Unit]",
            "Description=O escritório vivo do Campsverso, sob o supervisor",
            "After=network-online.target",
            "",
            "[Service]",
            "Type=simple",
            f"WorkingDirectory={service.repo}",
            f"ExecStart={argv}",
            f"Environment=PATH={':'.join(service.path)}",
            "Environment=PYTHONIOENCODING=utf-8",
            "Restart=on-failure",
            f"RestartSec={THROTTLE_SECONDS}",
            "KillSignal=SIGTERM",
            f"TimeoutStopSec={STOP_SECONDS}",
            f"StandardOutput=append:{service.logs / 'supervisor.out.log'}",
            f"StandardError=append:{service.logs / 'supervisor.err.log'}",
            "",
            "[Install]",
            "WantedBy=default.target",
            "",
        ]
    )


def _quoted(arg: str) -> str:
    return f'"{arg}"' if any(c.isspace() for c in arg) else arg


def target(platform: str = sys.platform, user_home: Path | None = None) -> Path:
    """Onde o arquivo do serviço mora nesta máquina."""
    base = user_home or Path.home()
    if platform == "darwin":
        return base / "Library" / "LaunchAgents" / f"{LABEL}.plist"
    return base / ".config" / "systemd" / "user" / UNIT


def installed(platform: str = sys.platform, user_home: Path | None = None) -> bool:
    return target(platform, user_home).is_file()


def _busy(port: int) -> bool:
    """Já há um escritório nesta porta (o supervisor numa aba do terminal)?"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.settimeout(1.0)
        return probe.connect_ex(("127.0.0.1", port)) == 0


type Run = Callable[[Sequence[str]], int]


def _run(argv: Sequence[str]) -> int:
    print("$ " + " ".join(argv))
    return subprocess.run(list(argv), check=False).returncode


def _loaded(name: str) -> bool:
    """O agente já está carregado no `launchd`? Calado: sem ele, o `print` sai com erro."""
    done = subprocess.run(["launchctl", "print", name], check=False, capture_output=True)
    return done.returncode == 0


def install(
    service: Service,
    platform: str = sys.platform,
    *,
    run: Run = _run,
    busy: Callable[[int], bool] = _busy,
    loaded: Callable[[str], bool] = _loaded,
    user_home: Path | None = None,
    uid: int | None = None,
) -> int:
    if busy(PORT):
        print(
            f"Já há um escritório na porta {PORT}. Pare o supervisor da aba do terminal (Ctrl+C) e"
            " espere ele descer antes de instalar o serviço: dois supervisores na mesma casa se"
            " atropelam."
        )
        return 1
    path = target(platform, user_home)
    path.parent.mkdir(parents=True, exist_ok=True)
    service.logs.mkdir(parents=True, exist_ok=True)
    if platform == "darwin":
        path.write_bytes(plist(service))
        domain = f"gui/{os.getuid() if uid is None else uid}"
        if loaded(f"{domain}/{LABEL}"):  # o de antes; sem ele, o bootout só assusta com um erro
            run(["launchctl", "bootout", f"{domain}/{LABEL}"])
        code = run(["launchctl", "bootstrap", domain, str(path)])
    else:
        path.write_text(unit(service), encoding="utf-8")
        code = run(["systemctl", "--user", "daemon-reload"]) or run(
            ["systemctl", "--user", "enable", "--now", UNIT]
        )
    if code == 0:
        print(f"O serviço está em {path}; os logs, em {service.logs}.")
    return code


def remove(
    platform: str = sys.platform,
    *,
    run: Run = _run,
    user_home: Path | None = None,
    uid: int | None = None,
) -> int:
    """Tira o serviço: o supervisor recebe o SIGTERM e desce em ordem, e o arquivo sai."""
    path = target(platform, user_home)
    if platform == "darwin":
        run(["launchctl", "bootout", f"gui/{os.getuid() if uid is None else uid}/{LABEL}"])
    else:
        run(["systemctl", "--user", "disable", "--now", UNIT])
    path.unlink(missing_ok=True)
    print(f"O serviço saiu ({path}). O make escritorio volta a ser o jeito de subir.")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="o supervisor como serviço do usuário")
    parser.add_argument("acao", choices=["instalar", "remover", "mostrar"])
    parser.add_argument("--home", type=Path, help="a casa do escritório vivo")
    args = parser.parse_args(argv)
    if args.acao == "remover":
        return remove()
    service = service_of(Path.cwd(), args.home)
    if args.acao == "mostrar":
        text = plist(service).decode() if sys.platform == "darwin" else unit(service)
        print(f"# {target()}\n{text}")
        return 0
    return install(service)


if __name__ == "__main__":
    sys.exit(main())
