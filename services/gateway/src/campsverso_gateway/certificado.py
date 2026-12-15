"""O `make certificado` (o M33, ADR-0104): a autoridade da rede de casa e o certificado do gateway.

    make certificado                      # o nome e o endereço do Mac, achados sozinhos
    make certificado NOME=mac.local IP=192.168.0.20
    make certificado AUTORIDADE=1         # refaz a autoridade (e a instalação nos aparelhos)

Os arquivos vão a `privado/certificado/`, fora do git: a chave da autoridade e a do gateway, com a
permissão 600, e os dois certificados. Só o `autoridade.crt` sai da máquina, para o tablet e o
celular (o README, nível 4). Rodar de novo renova o certificado do gateway pela mesma autoridade.
"""

import argparse
import ipaddress
import socket
import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from campsverso_adapters.certificate import (
    AUTHORITY_CERT,
    HOME_NETWORKS,
    Address,
    CertificateError,
    Names,
    read_server,
    write,
)

FOLDER = Path("privado/certificado")
PROBE = ("192.0.2.1", 9)  # um endereço de documentação: só escolhe a saída, nada é enviado


def local_name(platform: str = sys.platform) -> str:
    """O nome do Mac na rede de casa, com o `.local` do mDNS."""
    name = ""
    if platform == "darwin":
        try:
            done = subprocess.run(
                ["scutil", "--get", "LocalHostName"], capture_output=True, text=True, check=False
            )
            name = done.stdout.strip() if done.returncode == 0 else ""
        except OSError:
            name = ""
    name = name or socket.gethostname().split(".")[0]
    return f"{name.lower()}.local"


def home_address() -> Address | None:
    """O endereço desta máquina na rede de casa, se for um endereço privado."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(PROBE)
            found = ipaddress.ip_address(probe.getsockname()[0])
    except OSError:
        return None
    return found if any(found in net for net in HOME_NETWORKS) else None


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="make certificado", description="o certificado da rede")
    parser.add_argument("--pasta", type=Path, default=FOLDER)
    parser.add_argument("--nome", action="append", help="o nome do Mac na rede (padrão: o .local)")
    parser.add_argument("--ip", action="append", help="o endereço do Mac (padrão: o da rede)")
    parser.add_argument("--autoridade", action="store_true", help="refaz a autoridade")
    args = parser.parse_args(argv)
    given: list[str] = args.ip or []
    try:
        ips = tuple(ipaddress.ip_address(ip) for ip in given)
    except ValueError as error:
        print(f"endereço inválido: {error}", file=sys.stderr)
        return 2
    if not given:
        found = home_address()
        ips = (found,) if found is not None else ()
    named: list[str] = args.nome or [local_name()]
    names = Names(tuple(named), ips)
    try:
        fresh = write(args.pasta, names, renew=args.autoridade)
        made = read_server(args.pasta)
    except (CertificateError, OSError) as error:
        print(f"não deu: {error}", file=sys.stderr)
        return 1
    shown = ", ".join([*made.names.dns, *(str(ip) for ip in made.names.ips)])
    print(f"o certificado do gateway: {shown}; vale até {made.expires:%d/%m/%Y}")
    print(f"os arquivos: {args.pasta}/ (as chaves só para você)")
    authority = args.pasta / AUTHORITY_CERT
    if fresh:
        print(f"a autoridade é nova: mande {authority} ao tablet e ao celular (README, nível 4)")
    else:
        print(f"a mesma autoridade de antes ({authority}): nada a reinstalar nos aparelhos")
    if not ips:
        print("sem endereço da rede de casa: o tablet entra só pelo nome .local")
    days = made.days_left(datetime.now(UTC))
    print(f"no escritório: gateway.lan: true no ambiente, e https://{made.names.dns[0]}:<porta>")
    return 0 if days > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
