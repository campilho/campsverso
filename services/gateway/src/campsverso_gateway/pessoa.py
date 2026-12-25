"""O `make pessoa` (o M33, ADR-0104): as pessoas que entram no escritório, pelo terminal da máquina.

    make pessoa                          # a lista
    make pessoa QUEM=ana PAPEL=player    # cria; pede a senha duas vezes
    make pessoa QUEM=ana TROCAR=1        # a senha nova; derruba as sessões
    make pessoa QUEM=ana PAPEL=guest     # muda o papel
    make pessoa QUEM=ana SAIR=1          # derruba as sessões abertas
    make pessoa QUEM=ana REMOVER=1

A senha é pedida no terminal, sem eco, e nunca chega por argumento: um argumento fica no
histórico do shell e na lista de processos. O arquivo é `privado/pessoas.json`, fora do git,
com a permissão 600.
"""

import argparse
import getpass
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import cast

from campsverso_adapters import FileIdentity, IdentityFileError
from campsverso_adapters.identity_file import PASSWORD_RULE, valid_password
from campsverso_ports import ROLES, Person, Role

PEOPLE = Path("privado/pessoas.json")
ROLE_NAMES: dict[Role, str] = {
    "owner": "proprietário",
    "operator": "operador",
    "player": "jogador",
    "guest": "convidado",
}

type Ask = Callable[[str], str]


def ask_password(ask: Ask) -> str:
    """A senha duas vezes; repete enquanto não servir ou não conferir."""
    for _ in range(3):
        password = ask("senha: ")
        if valid_password(password) is not None:
            print(PASSWORD_RULE, file=sys.stderr)  # um texto fixo: nada que saiu da senha
            continue
        if ask("a mesma senha de novo: ") != password:
            print("as duas não conferem", file=sys.stderr)
            continue
        return password
    raise IdentityFileError("três tentativas sem uma senha que sirva")


def line(person: Person) -> str:
    teaches = ", ensina o FOS" if person.teaches else ""
    return (
        f"{person.login:<16} {person.name:<20} {ROLE_NAMES[person.role]:<13} "
        f"geração {person.generation}{teaches}"
    )


def run(
    argv: Sequence[str],
    ask: Ask = getpass.getpass,
    identity: Callable[[Path], FileIdentity] = FileIdentity,
) -> int:
    parser = argparse.ArgumentParser(prog="make pessoa", description="as pessoas do escritório")
    parser.add_argument("login", nargs="?", help="o login da pessoa; sem ele, a lista")
    parser.add_argument("--arquivo", type=Path, default=PEOPLE)
    parser.add_argument("--nome", help="o nome que a tela mostra (padrão: o login com maiúscula)")
    parser.add_argument("--papel", choices=ROLES)
    parser.add_argument("--trocar", action="store_true", help="pede uma senha nova")
    parser.add_argument("--sair", action="store_true", help="derruba as sessões abertas")
    parser.add_argument("--remover", action="store_true")
    parser.add_argument("--ensina", choices=("sim", "nao"), help="pode ensinar o FOS (o M36)")
    args = parser.parse_args(argv)
    people = identity(cast(Path, args.arquivo))
    login = cast(str | None, args.login)
    try:
        if login is None:
            listed = people.people()
            for person in listed:
                print(line(person))
            if not listed:
                print(f"nenhuma pessoa em {people.path}; make pessoa QUEM=<login> PAPEL=owner")
            return 0
        if args.remover:
            people.remove(login)
            print(f"{login} removida; as sessões dela caem na próxima conferência")
            return 0
        teaches = None if args.ensina is None else args.ensina == "sim"
        if people.person(login) is None:
            if args.papel is None:
                parser.error(f"{login} é nova: diga o papel (PAPEL={'|'.join(ROLES)})")
            name = cast(str | None, args.nome) or login.capitalize()
            person = people.add(login, name, cast(Role, args.papel), ask_password(ask))
            if teaches:
                person = people.change(login, teaches=True)
            print(f"criada: {line(person)}")
            return 0
        password = ask_password(ask) if args.trocar else None
        person = people.change(
            login,
            name=cast(str | None, args.nome),
            role=cast(Role | None, args.papel),
            password=password,
            teaches=teaches,
            sign_out=bool(args.sair),
        )
        print(f"agora: {line(person)}")
        return 0
    except IdentityFileError as error:
        print(f"erro: {error}", file=sys.stderr)
        return 1


def main() -> None:
    sys.exit(run(sys.argv[1:]))


if __name__ == "__main__":
    main()
