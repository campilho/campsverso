"""A receita dos serviços de uma versão (ADR-0100, decisão 1).

O supervisor roda do código da pasta de onde foi chamado, e os serviços rodam o código da versão no
ar. Em 6/dez, um supervisor mais novo deu à central do telefone uma opção que a versão no ar não
conhecia (`--archive-dir`), e ela saiu no erro. Por isso a linha de comando de cada serviço sai da
própria versão: o supervisor roda esta receita com o Python da worktree da versão,

    <worktree>/.venv/bin/python -m campsverso_supervisor.receita < parametros.json

e ela devolve, em JSON, os serviços na ordem de subir. Os parâmetros são sempre todos os que o
supervisor conhece: a receita ignora os que não conhece e usa o padrão para os que faltam. Assim um
supervisor mais novo ou mais velho que a versão continua falando com ela.

Cada serviço diz se é da **borda**: a central do telefone, o publicador e cada mente. Um serviço da
borda que cai sobe de novo sozinho, sem derrubar o escritório; o núcleo (o kernel, a percepção, o
controlador, os ajudantes, o gateway, a guarda de orçamento e o arquivador) cai e o escritório
reinicia inteiro. A guarda fica no núcleo: sem ela, as mentes gastariam sem teto.

A receita diz também **do que a versão precisa de fora** para funcionar inteira (ADR-0100, decisão
3): o motor do Docker e a imagem do computador do dev, as chaves das mentes, das mãos e do revisor,
o arquivo da chave do App e o token do bot. Ela só dá os nomes: quem confere é o supervisor, que tem
o ambiente, sem nunca ler nem registrar um valor. O que é **leve** só vai às telas: a falta não
impede o escritório de trabalhar (as mãos de um sistema, o revisor, o telefone).

O NATS não está aqui: é um programa fixado, e não um serviço da versão.
"""

import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

VERSION = 1
ENV = "config/env/local.yaml"
KERNEL = "kernel"
ARCHIVER = "archiver"  # sobe só depois da saúde da troca: o arquivo nunca se reescreve


def _text(params: Mapping[str, Any], key: str, default: str | None = None) -> str | None:
    value = params.get(key, default)
    return None if value is None else str(value)


def services(params: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Os serviços da versão, na ordem de subir: o nome, os argumentos depois do Python, se ele é
    da borda e se ele pausa as sessões com o `SIGUSR1` (as mentes, desde o M32): sem a marca, a
    troca não manda o sinal, que derrubaria o processo sem o tratador."""
    env = _text(params, "env", ENV)
    nats = ["--nats-url", str(params["nats_url"])]
    world = ["--world", str(params["world"]), "--data-dir", str(params["data_dir"])]
    found: list[dict[str, Any]] = []

    def add(
        name: str,
        module: str,
        *args: str,
        with_world: bool = True,
        edge: bool = False,
        pause: bool = False,
    ) -> None:
        argv = ["-m", module, "--env", str(env), *nats, *(world if with_world else []), *args]
        found.append(
            {"name": name, "argv": argv, "edge": edge, **({"pause": True} if pause else {})}
        )

    scale = params.get("scale")
    add(KERNEL, "campsverso_kernel.main", *(() if scale is None else ("--scale", str(scale))))
    add("perception", "campsverso_perception.main")
    script = _text(params, "script", "dev")
    add("controller", "campsverso_controller_runner.main", "--controller", str(script))
    add("helpers", "campsverso_controller_runner.main", "--helpers")
    # A entrada com a senha e a rede de casa (o M33, ADR-0104): as pessoas e o certificado vêm do
    # ambiente da versão, em `privado/`, que a worktree vê pelo link.
    door = (
        *(("--login",) if params.get("login") else ()),
        *(("--rede",) if params.get("lan") else ()),
    )
    # O acervo da organização (o M36, ADR-0107): o gateway deixa ali o arquivo que chega.
    organization = _text(params, "organization_dir")
    fos = () if organization is None else ("--organization-dir", organization)
    add("gateway", "campsverso_gateway.main", "--port", str(params["gateway_port"]), *door, *fos)
    if params.get("budget", True):
        add("budget", "campsverso_budget.main")
    if params.get("codehost", True):
        key = _text(params, "key")
        add("codehost", "campsverso_codehost.main", *(() if key is None else ("--key", key)),
            edge=True)  # fmt: skip
    if params.get("phone", True):  # a linha do telefone (o M29, ADR-0098); sem o token, só espera
        journal = _text(params, "journal")
        extra = () if journal is None else ("--supervisor-journal", journal)
        archive = ("--archive-dir", str(params["archive_dir"]))  # o resumo do dia lê o arquivo
        add("phone", "campsverso_phone.main", *extra, *archive, edge=True)
    if organization is not None:  # o FOS 9000 (o M36, ADR-0107); sem a organização, só espera
        # Sem a pasta dos dados: o acervo não é do mundo.
        here = ("--world", str(params["world"]))
        # Sem as mentes (a fumaça e o `--sem-mente`), ele também não chama modelo: só busca.
        paid = ("--modelo",) if params.get("minds") else ()
        add(
            "knowledge",
            "campsverso_knowledge.main",
            *here,
            *fos,
            "--archive-dir",
            str(params["archive_dir"]),
            *paid,
            with_world=False,
            edge=True,
        )
    # As mentes dos devs (ADR-0093): uma por processo.
    minds = names(params.get("minds"))
    for name in minds:
        label = "mind" if len(minds) == 1 else f"mind-{name}"
        add(label, "campsverso_controller_runner.main", "--mind", name, edge=True, pause=True)
    add(ARCHIVER, "campsverso_archiver.main", "--archive-dir", str(params["archive_dir"]),
        with_world=False)  # fmt: skip
    return found


def needs(params: Mapping[str, Any]) -> list[dict[str, Any]]:
    """O que a versão precisa de fora, lido da configuração dela: cada item tem o nome, o tipo
    (`docker`, `env` ou `file`), para quê e se é leve."""
    # A configuração vem pelos adaptadores, como numa raiz de composição; só aqui, e não ao montar
    # os serviços, que o supervisor também roda por dentro (a receita embutida).
    from campsverso_adapters.computer_image import image_tag
    from campsverso_adapters.hands_outside import OUTSIDE_KEYS
    from campsverso_adapters.model_routes import key_variable
    from campsverso_adapters.settings import for_world, load_env, load_world

    world = load_world(Path(str(params["world"])))
    env = for_world(load_env(Path(_text(params, "env", ENV) or ENV)), world)
    found: dict[str, dict[str, Any]] = {}

    def add(name: str, kind: str, why: str, *, light: bool = False, **extra: Any) -> None:
        if name in found:  # o mesmo nome por dois motivos: vale o que pesa mais
            found[name]["light"] = found[name]["light"] and light
            return
        found[name] = {"name": name, "kind": kind, "why": why, "light": light, **extra}

    if world.computer and env.computer is not None:
        try:  # a imagem das fontes desta versão (o plano do M32, §7)
            expected = image_tag(Path())
        except OSError:
            expected = ""
        add("docker", "docker", "o computador dos devs", image=env.computer.image,
            docker=list(env.computer.docker), expected=expected)  # fmt: skip
    minds = names(params.get("minds"))
    devs = set(env.computer.gate_ports) if env.computer is not None else set[str]()
    for avatar, mind in sorted(world.minds.items()):
        if mind.mind not in minds or mind.cassette_mode == "replay":
            continue
        add(key_variable(mind.model, env.routes, env.direct), "env", f"a mente {mind.mind}")
        if avatar in devs:  # as mãos de cada sistema: sem uma chave, o dev usa outro sistema
            for harness, variable in sorted(OUTSIDE_KEYS.items()):
                add(variable, "env", f"as mãos {harness}", light=True)
    codehost = world.codehost
    if params.get("codehost", True) and codehost is not None and codehost.host == "github":
        for model in codehost.reviewers:
            add(key_variable(model, env.routes, env.direct), "env", "o revisor", light=True)
        key = _text(params, "key")
        app = key if key is not None else (None if codehost.key is None else str(codehost.key))
        if app is not None:
            add("app", "file", "o publicador", path=app)
    if params.get("phone", True) and world.phone is not None:
        add("TELEGRAM_BOT_TOKEN", "env", "a central do telefone", light=True)
    if params.get("login"):  # sem elas, o gateway não sobe: nada aqui é leve
        add("GATEWAY_SESSION_KEY", "env", "a sessão de quem entra", fix="make secrets")
        add("pessoas", "file", "a entrada com a senha", path=str(env.gateway.people.resolve()),
            fix="make pessoa QUEM=<login> PAPEL=owner")  # fmt: skip
    if params.get("lan"):
        cert = env.gateway.certificate.resolve() / "gateway.crt"
        add("certificado", "file", "a rede de casa", path=str(cert), fix="make certificado")
    return list(found.values())


def names(value: Any) -> list[str]:
    """Os nomes de uma lista do JSON; outra coisa é nenhum."""
    if not isinstance(value, list | tuple):
        return []
    return [str(item) for item in cast(Sequence[object], value)]


def main() -> None:
    params = json.load(sys.stdin)
    answer: dict[str, Any] = {"version": VERSION, "services": services(params)}
    try:
        answer["needs"] = needs(params)
    except Exception as error:  # a conferência é um aviso: sem ela, o escritório sobe igual
        answer["needs_error"] = f"{type(error).__name__}: {error}"[:300]
    json.dump(answer, sys.stdout)


if __name__ == "__main__":
    main()
