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

O NATS não está aqui: é um programa fixado, e não um serviço da versão.
"""

import json
import sys
from collections.abc import Mapping, Sequence
from typing import Any, cast

VERSION = 1
ENV = "config/env/local.yaml"
KERNEL = "kernel"
ARCHIVER = "archiver"  # sobe só depois da saúde da troca: o arquivo nunca se reescreve


def _text(params: Mapping[str, Any], key: str, default: str | None = None) -> str | None:
    value = params.get(key, default)
    return None if value is None else str(value)


def services(params: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Os serviços da versão, na ordem de subir: o nome, os argumentos depois do Python e se ele é
    da borda."""
    env = _text(params, "env", ENV)
    nats = ["--nats-url", str(params["nats_url"])]
    world = ["--world", str(params["world"]), "--data-dir", str(params["data_dir"])]
    found: list[dict[str, Any]] = []

    def add(
        name: str, module: str, *args: str, with_world: bool = True, edge: bool = False
    ) -> None:
        argv = ["-m", module, "--env", str(env), *nats, *(world if with_world else []), *args]
        found.append({"name": name, "argv": argv, "edge": edge})

    scale = params.get("scale")
    add(KERNEL, "campsverso_kernel.main", *(() if scale is None else ("--scale", str(scale))))
    add("perception", "campsverso_perception.main")
    script = _text(params, "script", "dev")
    add("controller", "campsverso_controller_runner.main", "--controller", str(script))
    add("helpers", "campsverso_controller_runner.main", "--helpers")
    add("gateway", "campsverso_gateway.main", "--port", str(params["gateway_port"]))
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
    # As mentes dos devs (ADR-0093): uma por processo.
    minds = names(params.get("minds"))
    for name in minds:
        label = "mind" if len(minds) == 1 else f"mind-{name}"
        add(label, "campsverso_controller_runner.main", "--mind", name, edge=True)
    add(ARCHIVER, "campsverso_archiver.main", "--archive-dir", str(params["archive_dir"]),
        with_world=False)  # fmt: skip
    return found


def names(value: Any) -> list[str]:
    """Os nomes de uma lista do JSON; outra coisa é nenhum."""
    if not isinstance(value, list | tuple):
        return []
    return [str(item) for item in cast(Sequence[object], value)]


def main() -> None:
    params = json.load(sys.stdin)
    json.dump({"version": VERSION, "services": services(params)}, sys.stdout)


if __name__ == "__main__":
    main()
