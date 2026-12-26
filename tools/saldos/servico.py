"""O painel de saldos de hora em hora no Mac: um agente do `launchd` do usuário, sem `sudo`.

    make saldos-instalar     # escreve o agente, carrega e atualiza na hora
    make saldos-remover      # descarrega e apaga o agente; os dados ficam

O agente roda o `make saldos` pelo uv, uma vez por hora, e sai. Com o Mac dormindo, a volta perdida
roda quando ele acorda. O log fica em `data/saldos/painel.log`, só com os saldos.
"""

import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LABEL = "local.campsverso.saldos"
EVERY_SECONDS = 3600


def target(user_home: Path) -> Path:
    return user_home / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def plist(repo: Path, uv: str) -> bytes:
    log = str(repo / "data" / "saldos" / "painel.log")
    return plistlib.dumps(
        {
            "Label": LABEL,
            "ProgramArguments": [
                *(uv, "run", "--locked", "--env-file", ".env"),
                *("python", "-m", "tools.saldos.painel", "atualizar"),
            ],
            "WorkingDirectory": str(repo),
            "EnvironmentVariables": {
                "PATH": f"{Path(uv).parent}:/usr/bin:/bin",
                "PYTHONIOENCODING": "utf-8",
            },
            "RunAtLoad": True,
            "StartInterval": EVERY_SECONDS,
            "ProcessType": "Background",  # o escritório tem a vez
            "StandardOutPath": log,
            "StandardErrorPath": log,
        },
        sort_keys=True,
    )


def main(argv: list[str]) -> int:
    if sys.platform != "darwin":
        print("Só no Mac. No Linux, ponha o make saldos no cron.")
        return 1
    path, domain = target(Path.home()), f"gui/{os.getuid()}"
    subprocess.run(["launchctl", "bootout", f"{domain}/{LABEL}"], check=False, capture_output=True)
    if argv == ["remover"]:
        path.unlink(missing_ok=True)
        print("O painel não se atualiza mais sozinho; o make saldos continua valendo.")
        return 0
    uv = shutil.which("uv")
    if argv != ["instalar"] or uv is None:
        print("uso: instalar | remover, com o uv no PATH")
        return 2
    (ROOT / "data" / "saldos").mkdir(parents=True, exist_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(plist(ROOT, uv))
    code = subprocess.run(["launchctl", "bootstrap", domain, str(path)], check=False).returncode
    if code == 0:
        print("O painel se atualiza de hora em hora: data/saldos/painel.html")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
