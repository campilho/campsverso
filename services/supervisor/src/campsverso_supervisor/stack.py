"""A pilha do escritório vivo em processos (ADR-0083): o NATS e os serviços de uma worktree.

Cada pilha sobe da sua worktree, com o Python dela (`.venv`) e a configuração dela, sobre a pasta
de dados que o supervisor diz. O NATS é próprio, com as senhas geradas a cada subida, para os
usuários que o `nats.conf` daquela versão declara. A parada é elegante: o kernel primeiro, que
grava o snapshot ao parar, depois os outros, e o NATS por último.

**A fumaça,** numa cópia dos dados, com o NATS e o gateway em portas livres:
1. a versão de antes sobe só o kernel na cópia e para com elegância. O kernel só retoma um mundo
   com entradas depois do snapshot na mesma versão do código; parado assim, o snapshot fecha a
   cópia, e a versão nova a lê sem entradas pendentes;
2. a versão nova sobe inteira na cópia, sem o publicador (nada vai ao GitHub) e sem a mente
   (nenhuma chamada paga), com a escala 72, e anda um tempo;
3. passa se nenhum processo caiu, o gateway respondeu, o pulso do kernel chega e o tick andou.

**A cópia para a volta:** os dados e o NATS, parados, numa pasta por troca, sem a oficina (os
clones de trabalho do dev) e sem o arquivo, que nunca se reescreve.
"""

import asyncio
import contextlib
import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, cast

from campsverso_supervisor import receita
from campsverso_supervisor.cycle import Build, Health, Missing

ORIGINALS = ("originais", "entrada")  # os arquivos da organização, que a fumaça não copia
_ROLE = re.compile(r"\$NATS_([A-Z]+)_PASSWORD")
WORKSHOP = "oficina"  # os clones de trabalho do dev: grandes, e refeitos a cada pedido
# A receita na worktree de uma versão (ADR-0100): as de antes dela não a têm.
RECIPE = Path("services/supervisor/src/campsverso_supervisor/receita.py")
RECIPE_SECONDS = 60.0


@dataclass(frozen=True)
class Service:
    """Um serviço da receita de uma versão: o nome, os argumentos depois do Python, se é da
    borda (sobe de novo sozinho, sem derrubar o escritório) e se pausa as sessões com o `SIGUSR1`
    (o plano do M32, §4)."""

    name: str
    argv: tuple[str, ...]
    edge: bool
    pause: bool = False


def services_of(answer: Any) -> dict[str, Service]:
    """Os serviços da resposta da receita, na ordem de subir."""
    found: dict[str, Service] = {}
    for item in cast(list[Mapping[str, Any]], answer["services"]):
        name = str(item["name"])
        argv = tuple(str(a) for a in cast(list[Any], item["argv"]))
        found[name] = Service(
            name, argv, bool(item.get("edge", False)), bool(item.get("pause", False))
        )
    return found


@dataclass(frozen=True)
class Need:
    """Do que a versão precisa de fora, pela receita dela (ADR-0100, decisão 3)."""

    name: str
    kind: str  # docker, env ou file
    why: str
    light: bool = False
    image: str = ""  # docker: a imagem do computador do dev
    # docker: a imagem das fontes desta versão (a receita, os downloads e as travas), que a do
    # computador tem de ser (o plano do M32, §7); vazia nas versões de antes.
    expected: str = ""
    docker: tuple[str, ...] = ("docker",)  # docker: o comando, com o --context se preciso
    path: str = ""  # file: o arquivo
    fix: str = ""  # o conserto, quando a receita o diz (o M33); sem ele, o de cada tipo


def needs_of(answer: Mapping[str, Any]) -> list[Need]:
    """A lista da resposta da receita; uma receita que não soube dizer levanta o erro dela."""
    if "needs_error" in answer:
        raise RuntimeError(f"a receita não disse do que a versão precisa: {answer['needs_error']}")
    found: list[Need] = []
    for item in cast(list[Mapping[str, Any]], answer.get("needs") or []):
        found.append(
            Need(
                name=str(item["name"]),
                kind=str(item["kind"]),
                why=str(item.get("why") or ""),
                light=bool(item.get("light", False)),
                image=str(item.get("image") or ""),
                expected=str(item.get("expected") or ""),
                docker=tuple(str(x) for x in cast(list[Any], item.get("docker") or ["docker"])),
                path=str(item.get("path") or ""),
                fix=str(item.get("fix") or ""),
            )
        )
    return found


# Um comando de fora, com o prazo: (o código de saída, a saída); 127 sem o programa, 124 no prazo.
type Run = Callable[[Sequence[str], float], Awaitable[tuple[int, str]]]


async def run_command(argv: Sequence[str], timeout: float) -> tuple[int, str]:
    try:
        process = await asyncio.create_subprocess_exec(
            *argv, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
        )
    except OSError:
        return 127, f"sem o programa {argv[0]}"
    try:
        out, _ = await asyncio.wait_for(process.communicate(), timeout)
    except TimeoutError:
        process.kill()
        await process.wait()
        return 124, "não respondeu"
    return process.returncode or 0, out.decode(errors="replace")


DOCKER_SECONDS = 20.0
COLIMA_PROFILE = "campsverso"  # o perfil do Colima do computador do dev (ADR-0096)
COLIMA_SECONDS = 180.0


async def check_needs(needs: Sequence[Need], environ: Mapping[str, str], run: Run) -> list[Missing]:
    """O que falta, sem nunca ler nem registrar o valor de uma chave: só se ela está no ambiente."""
    found: list[Missing] = []
    for need in needs:
        if need.kind == "env" and not environ.get(need.name):
            found.append(
                Missing(
                    need.name,
                    f"Falta a chave {need.name} no .env, para {need.why}"
                    + (f" ({need.fix})." if need.fix else "."),
                    f"A chave {need.name} voltou.",
                    light=need.light,
                )
            )
        elif need.kind == "file" and not Path(need.path).is_file() and need.name != "app":
            found.append(
                Missing(
                    need.name,
                    f"Falta {need.path}, para {need.why}"
                    + (f" ({need.fix})." if need.fix else "."),
                    f"O arquivo de {need.why} voltou.",
                    light=need.light,
                )
            )
        elif need.kind == "file" and not Path(need.path).is_file():
            found.append(
                Missing(
                    need.name,
                    f"Falta o arquivo da chave do App do GitHub, para {need.why}.",
                    "O arquivo da chave do App do GitHub voltou.",
                    light=need.light,
                )
            )
        elif need.kind == "docker":
            code, _ = await run(
                [*need.docker, "info", "--format", "{{.ServerVersion}}"], DOCKER_SECONDS
            )
            if code != 0:
                found.append(
                    Missing(
                        "docker",
                        "O motor do Docker não responde: o computador dos devs está fora, e eles "
                        "não conseguem trabalhar nos pedidos.",
                        "O motor do Docker voltou: o computador dos devs funciona de novo.",
                        light=need.light,
                        engine=True,
                    )
                )
                continue
            image = [*need.docker, "image", "inspect", "--format", "{{.Id}}", need.image]
            code, now = await run(image, DOCKER_SECONDS)
            if code != 0:
                found.append(
                    Missing(
                        "imagem",
                        f"Falta a imagem do computador dos devs ({need.image}): rode o make "
                        "computador-imagem.",
                        "A imagem do computador dos devs voltou.",
                        light=need.light,
                    )
                )
            elif need.expected and need.expected != need.image:
                wanted = [*need.docker, "image", "inspect", "--format", "{{.Id}}", need.expected]
                code, then = await run(wanted, DOCKER_SECONDS)
                if code != 0 or then.strip() != now.strip():
                    found.append(
                        Missing(
                            "imagem",
                            f"A imagem do computador dos devs não é a das travas desta versão "
                            f"({need.expected}): rode o make computador-imagem.",
                            "A imagem do computador dos devs voltou.",
                            light=need.light,
                        )
                    )
    return found


async def start_colima(run: Run, platform: str = sys.platform) -> bool:
    """Liga o Colima do perfil do escritório (ADR-0100, decisão 4): só no Mac e só se o perfil
    existe; espera até 3 minutos."""
    if platform != "darwin":
        return False
    code, out = await run(["colima", "list", "--json"], DOCKER_SECONDS)
    profiles: set[str] = set()
    for line in out.splitlines() if code == 0 else []:
        with contextlib.suppress(ValueError, TypeError):
            profiles.add(str(json.loads(line)["name"]))
    if COLIMA_PROFILE not in profiles:
        return False
    code, _ = await run(["colima", "start", "--profile", COLIMA_PROFILE], COLIMA_SECONDS)
    return code == 0


async def run_recipe(slot: Path, python: Path, params: Mapping[str, Any]) -> dict[str, Any]:
    """A receita da versão, rodada pelo Python dela. Só o `PATH` e o `HOME` vão no ambiente: a
    receita não precisa das chaves."""
    environ = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME")}
    process = await asyncio.create_subprocess_exec(
        str(python),
        "-m",
        "campsverso_supervisor.receita",
        cwd=slot,
        env=environ,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        out, err = await asyncio.wait_for(
            process.communicate(json.dumps(dict(params)).encode()), RECIPE_SECONDS
        )
    except TimeoutError:
        process.kill()
        await process.wait()
        raise RuntimeError("a receita da versão não respondeu") from None
    if process.returncode != 0:
        tail = err.decode(errors="replace").strip()[-300:]
        raise RuntimeError(f"a receita da versão falhou: {tail}")
    return cast(dict[str, Any], json.loads(out))


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def mind_names(text: str | None) -> list[str]:
    """As mentes de `--mind`, separadas por vírgula (ADR-0093): uma por dev, cada uma no processo
    dela."""
    return [name.strip() for name in (text or "").split(",") if name.strip()]


@dataclass(frozen=True)
class StackConfig:
    world: str  # o arquivo do mundo, relativo à worktree
    data: Path
    archive: Path
    nats_store: Path
    logs: Path
    nats_bin: Path
    nats_port: int
    gateway_port: int
    environ: Mapping[str, str]
    pids: Path  # os processos de pé, para quem subir depois de uma queda do supervisor
    key: Path | None = None  # a chave do App, para o publicador
    script: str = "dev"
    budget: bool = True
    codehost: bool = True
    phone: bool = True  # a central do telefone (o M29): só na pilha viva, nunca na fumaça
    journal: Path | None = None  # o diário do supervisor, que a central lê para os alarmes
    # As organizações do acervo (o M36, ADR-0107): ao lado dos dados, e não dentro, porque a volta
    # de versão desfaz os dados. A fumaça usa uma cópia do índice.
    organization: Path | None = None
    mind: str | None = None
    # A entrada com a senha e a rede de casa no gateway (o M33, ADR-0104): a rede só na pilha
    # viva, que tem a porta fixa dela; a fumaça sobe só com o login.
    login: bool = False
    lan: bool = False
    # O mundo de uma pilha com as mentes dela (o M29, o passo 8): (o arquivo da worktree, a cópia,
    # as mentes) -> a cópia com a mente de um ajudante como o padrão do avatar, ou None. Vem da
    # raiz de composição, que lê o YAML; sem ela, toda pilha usa o arquivo da worktree.
    world_for: Callable[[Path, Path, Sequence[str]], Path | None] | None = None
    smoke_seconds: float = 50.0
    smoke_scale: float = 72.0
    ready_seconds: float = 120.0


class ProcessStack:
    """Uma pilha de pé: implementa o `Running` do ciclo."""

    def __init__(
        self,
        slot: Path,
        config: StackConfig,
        build: Build | None,
        *,
        data: Path,
        archive: Path,
        nats_store: Path,
        nats_port: int,
        gateway_port: int,
        label: str,
        scale: float | None = None,
        codehost: bool = True,
        phone: bool = True,
        mind: str | None = None,
        run_minds: bool = True,
        lan: bool = False,
        organization: Path | None = None,
    ) -> None:
        self.slot = slot.resolve()
        self._config = config
        self._build = build
        self._data, self._archive, self._store = data, archive, nats_store
        self._nats_port, self.gateway_port = nats_port, gateway_port
        self._label = label
        self._scale = scale
        self._codehost = codehost and config.codehost
        self._phone = phone and config.phone
        self._mind = mind
        self._run_minds = run_minds
        self._lan = lan and config.lan and config.login
        self._organization = organization
        self._world: str | None = None
        self.processes: dict[str, subprocess.Popen[bytes]] = {}
        self._env: dict[str, str] = {}
        self._recipe: dict[str, Service] | None = None
        self._needs: list[Need] = []
        self._needs_error: str | None = None
        self.embedded_recipe = False  # a versão não tem receita: vale a do supervisor
        self.run: Run = run_command  # os comandos de fora da conferência (o Docker, o Colima)

    # ------------------------------------------------------------------ subir

    def _log(self, name: str) -> Path:
        self._config.logs.mkdir(parents=True, exist_ok=True)
        return self._config.logs / f"{self._label}-{name}.log"

    def _spawn(self, name: str, args: Sequence[str]) -> None:
        with self._log(name).open("ab") as log:
            self.processes[name] = subprocess.Popen(
                list(args),
                cwd=self.slot,
                env=self._env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,  # um Ctrl+C no terminal não derruba a pilha sem ordem
            )
        self._remember()

    def _remember(self) -> None:
        pids = _read_pids(self._config.pids)
        pids[self._label] = {name: p.pid for name, p in self.processes.items()}
        _write_pids(self._config.pids, pids)

    def world(self) -> str:
        """O arquivo do mundo dos processos desta pilha: o da worktree, ou, com a mente de um
        ajudante entre as dela (o gerente de mente, o M29), uma cópia ao lado dos logs com ela como
        o padrão do avatar. A fumaça usa o mesmo mundo da pilha viva, sem os processos das mentes:
        o kernel dela retoma o diário que a viva escreveu, e com o telefonista no lugar do gerente
        de mente a reexecução divergia (6/dez, a troca do 4f971a7 recusada por determinismo)."""
        if self._world is None:
            self._world = self._config.world
            minds = mind_names(self._mind)
            if minds and self._config.world_for is not None:
                source = self.slot / self._config.world
                out = self._config.logs / f"{self._label}-mundo.yaml"
                derived = self._config.world_for(source, out, minds)
                if derived is not None:
                    self._world = str(derived)
        return self._world

    def params(self) -> dict[str, Any]:
        """Os parâmetros da receita: todos os que o supervisor conhece (ADR-0100)."""
        c = self._config
        return {
            "env": receita.ENV,
            "nats_url": f"nats://127.0.0.1:{self._nats_port}",
            "world": self.world(),
            "data_dir": str(self._data),
            "archive_dir": str(self._archive),
            "gateway_port": self.gateway_port,
            "scale": self._scale,
            "script": c.script,
            "budget": c.budget,
            "codehost": self._codehost,
            "key": None if c.key is None else str(c.key),
            "phone": self._phone,
            "journal": None if c.journal is None else str(c.journal),
            "minds": mind_names(self._mind) if self._run_minds else [],
            "organization_dir": None if self._organization is None else str(self._organization),
            "login": c.login,
            "lan": self._lan,
        }

    async def recipe(self) -> dict[str, Service]:
        """Os serviços desta versão, pela receita dela (ADR-0100); uma versão sem receita, de antes
        da ADR, usa a do supervisor. Depois da primeira troca com o supervisor novo, a volta é
        sempre para uma versão com receita."""
        if self._recipe is None:
            if (self.slot / RECIPE).is_file():
                python = self.slot / ".venv" / "bin" / "python"
                answer = await run_recipe(self.slot, python, self.params())
            else:
                self.embedded_recipe = True
                answer = {"services": receita.services(self.params())}
            self._recipe = services_of(answer)
            try:
                self._needs = needs_of(answer)
            except RuntimeError as error:
                self._needs_error = str(error)
        return self._recipe

    async def missing(self) -> list[Missing]:
        """O que falta do que a versão precisa (ADR-0100); a versão sem receita não diz nada."""
        await self.recipe()
        if self._needs_error is not None:
            raise RuntimeError(self._needs_error)
        return await check_needs(self._needs, self._config.environ, self.run)

    async def start_engine(self) -> bool:
        return await start_colima(self.run)

    async def _service(self, name: str) -> None:
        python = self.slot / ".venv" / "bin" / "python"
        service = (await self.recipe())[name]
        self._spawn(name, [str(python), *service.argv])

    def edge(self, name: str) -> bool:
        """Se o serviço é da borda: cai e sobe sozinho, sem derrubar o escritório."""
        service = (self._recipe or {}).get(name)
        return service is not None and service.edge

    async def restart_service(self, name: str) -> None:
        """Sobe de novo só um serviço que caiu (a borda, ADR-0100)."""
        await self._service(name)

    async def pause_sessions(self) -> list[str]:
        """Pede às mentes que pausem a sessão em voo (o plano do M32, §4): o `SIGUSR1` a cada
        serviço vivo que a receita marca com o `pause`. Devolve os que receberam."""
        recipe = self._recipe or {}
        sent: list[str] = []
        for name, process in sorted(self.processes.items()):
            service = recipe.get(name)
            if service is not None and service.pause and process.poll() is None:
                process.send_signal(signal.SIGUSR1)
                sent.append(name)
        return sent

    def drop(self, name: str) -> None:
        """Um serviço da borda que caiu demais fica fora até a próxima pilha."""
        self.processes.pop(name, None)
        self._remember()

    async def start_nats(self) -> None:
        conf = self.slot / "config" / "nats" / "nats.conf"
        roles = sorted({m.lower() for m in _ROLE.findall(conf.read_text(encoding="utf-8"))})
        self.passwords = {role: secrets.token_hex(16) for role in roles}
        env = {**self._config.environ}
        env |= {f"NATS_{role.upper()}_PASSWORD": pw for role, pw in self.passwords.items()}
        if self._build is not None:
            env |= {
                "CAMPSVERSO_COMMIT": self._build.commit,
                "CAMPSVERSO_COMMIT_DATE": self._build.date,
                "CAMPSVERSO_PRS": ",".join(str(n) for n in self._build.pull_requests),
            }
        self._env = env
        self._store.mkdir(parents=True, exist_ok=True)
        self._spawn(
            "nats",
            [
                str(self._config.nats_bin),
                "-c",
                str(conf),
                "-p",
                str(self._nats_port),
                "-sd",
                str(self._store),
            ],
        )
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            with socket.socket() as sock:
                if sock.connect_ex(("127.0.0.1", self._nats_port)) == 0:
                    return
            if self.processes["nats"].poll() is not None:
                break
            await asyncio.sleep(0.05)
        raise RuntimeError(f"o NATS não subiu (veja {self._log('nats')})")

    async def start_kernel(self) -> None:
        await self._service(receita.KERNEL)

    async def start(self, *, archiver: bool) -> None:
        """O NATS, o kernel e o resto da receita da versão, na ordem dela; o arquivador só quando
        pedido (na troca, depois da saúde)."""
        await self.start_nats()
        await self.start_kernel()
        for name in await self.recipe():
            if name not in (receita.KERNEL, receita.ARCHIVER):
                await self._service(name)
        if archiver:
            await self.start_archiver()

    async def start_archiver(self) -> None:
        await self._service(receita.ARCHIVER)

    # ------------------------------------------------------------------ olhar

    def dead(self) -> list[str]:
        return sorted(name for name, p in self.processes.items() if p.poll() is not None)

    async def _status(self) -> dict[str, Any] | None:
        url = f"http://127.0.0.1:{self.gateway_port}/health"

        def get() -> dict[str, Any] | None:
            try:
                with urllib.request.urlopen(url, timeout=3) as response:
                    return cast(dict[str, Any], json.loads(response.read()))
            except OSError, ValueError:
                return None

        return await asyncio.to_thread(get)

    async def project(self) -> Mapping[str, Any] | None:
        """O projeto aberto, pelo `/health` (o M35); uma versão de antes dele não diz nada."""
        body = await self._status()
        if body is None or "project" not in body:
            raise RuntimeError("o gateway não disse o projeto")
        return cast(Mapping[str, Any] | None, body["project"])

    async def homologation(self, result: Mapping[str, Any]) -> bool:
        return await self._post("/homologacao", result, tries=3)

    async def health(self) -> Health | None:
        body = await self._status()
        if body is None or "tick" not in body:
            return None
        pulse = cast(Mapping[str, Any] | None, body.get("pulse"))
        alive = bool(pulse.get("alive")) if pulse is not None else False
        # O tick do pulso, que anda com o relógio; o da projeção é o do último fato, e de
        # madrugada, com o vigia sentado, ele fica parado (o ensaio de 21/nov).
        tick = int(pulse["tick"]) if pulse is not None and "tick" in pulse else int(body["tick"])
        return Health(tick, alive, bool(body.get("busy")))

    async def notify(self, notice: Mapping[str, Any], tries: int = 10) -> bool:
        """Um aviso às telas pelo gateway desta pilha (a parte 5 do M25), com algumas tentativas:
        a pilha que acabou de subir ainda pode estar abrindo a porta. Nunca derruba nada."""
        return await self._post("/aviso", notice, tries)

    async def alert(self, key: str, text: str | None) -> bool:
        """Um alerta nas telas (ADR-0100): fica na faixa até sair, com `text` None."""
        return await self._post("/alerta", {"key": key, "text": text}, tries=3)

    async def _post(self, path: str, given: Mapping[str, Any], tries: int) -> bool:
        url = f"http://127.0.0.1:{self.gateway_port}{path}"
        body = json.dumps(dict(given)).encode()

        def post() -> bool:
            request = urllib.request.Request(
                url, data=body, headers={"Content-Type": "application/json"}, method="POST"
            )
            try:
                # O gateway desta pilha, em http://127.0.0.1: o endereço é montado aqui.
                with urllib.request.urlopen(request, timeout=3) as response:  # noqa: S310
                    return response.status == 200
            except OSError, ValueError:
                return False

        for attempt in range(tries):
            if await asyncio.to_thread(post):
                return True
            if attempt + 1 < tries:
                await asyncio.sleep(1.0)
        return False

    def logged(self, name: str, event: str) -> bool:
        path = self._log(name)
        return path.is_file() and f'"event": "{event}"' in path.read_text(errors="replace")

    # ------------------------------------------------------------------ parar

    async def _terminate(self, names: Sequence[str], timeout: float) -> None:
        for name in names:
            process = self.processes.get(name)
            if process is not None and process.poll() is None:
                process.send_signal(signal.SIGTERM)
        deadline = time.monotonic() + timeout
        for name in names:
            process = self.processes.get(name)
            if process is None:
                continue
            while process.poll() is None and time.monotonic() < deadline:
                await asyncio.sleep(0.1)
            if process.poll() is None:
                process.kill()
                process.wait()

    async def stop(self) -> None:
        """O kernel primeiro, que grava o snapshot ao parar; os outros; o NATS por último."""
        await self._terminate(["kernel"], 60)
        others = [n for n in self.processes if n not in ("kernel", "nats")]
        await self._terminate(others, 30)
        await self._terminate(["nats"], 15)
        pids = _read_pids(self._config.pids)
        pids.pop(self._label, None)
        _write_pids(self._config.pids, pids)


def _read_pids(path: Path) -> dict[str, dict[str, int]]:
    if not path.is_file():
        return {}
    with contextlib.suppress(ValueError):
        return cast(dict[str, dict[str, int]], json.loads(path.read_text(encoding="utf-8")))
    return {}


def _write_pids(path: Path, pids: Mapping[str, Mapping[str, int]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(pids, indent=2) + "\n", encoding="utf-8")


def reap(path: Path, marker: str) -> list[int]:
    """Os processos de uma pilha que ficaram de pé depois de uma queda do supervisor: só os que
    ainda rodam com a pasta do escritório vivo na linha de comando, para não matar um processo
    alheio que herdou o número."""
    killed: list[int] = []
    for group in _read_pids(path).values():
        for pid in group.values():
            # `-ww`: sem limite de largura. Fora de um terminal, o `ps` do Linux corta a linha em
            # 80 colunas, e a pasta do escritório, no fim da linha, ficava de fora (CI de 21/nov).
            probe = subprocess.run(
                ["ps", "-ww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True
            )
            if marker in probe.stdout:
                with contextlib.suppress(ProcessLookupError):
                    os.kill(pid, signal.SIGKILL)
                killed.append(pid)
    _write_pids(path, {})
    return killed


class ProcessStacks:
    """As pilhas do escritório vivo: implementa o `Stacks` do ciclo."""

    def __init__(self, home: Path, config: StackConfig) -> None:
        self._home = home
        self._config = config

    async def start(self, slot: Path, build: Build, *, archiver: bool) -> ProcessStack:
        c = self._config
        stack = ProcessStack(
            slot,
            c,
            build,
            data=c.data,
            archive=c.archive,
            nats_store=c.nats_store,
            nats_port=c.nats_port,
            gateway_port=c.gateway_port,
            label=f"vivo-{slot.name}",
            mind=c.mind,
            lan=True,  # a rede de casa só na pilha viva (com o lan da configuração)
            organization=c.organization,
        )
        try:
            await stack.start(archiver=archiver)
        except Exception:
            await stack.stop()
            raise
        return stack

    async def smoke(self, live: Path, candidate: Path, build: Build) -> str | None:
        root = self._home / "fumaca"
        shutil.rmtree(root, ignore_errors=True)
        data = root / "dados"
        if self._config.data.is_dir():
            shutil.copytree(
                self._config.data, data, ignore=shutil.ignore_patterns(WORKSHOP), symlinks=True
            )
        data.mkdir(parents=True, exist_ok=True)
        home = self._config.organization
        if home is not None and home.is_dir():  # o índice do acervo; os arquivos não fazem falta
            shutil.copytree(home, root / "organizacao", ignore=shutil.ignore_patterns(*ORIGINALS))
        try:
            closed = await self._close_copy(live, data, root, build)
            if closed is not None:
                return closed
            return await self._run_candidate(candidate, data, root, build)
        finally:
            shutil.rmtree(root, ignore_errors=True)

    async def image(self, slot: Path) -> str | None:
        """O que falta da imagem do computador da versão em `slot`, pela receita dela."""
        root = self._home / "conferencia"
        stack = self._stack(slot, None, root / "dados", root, "conferencia-imagem")
        found = await stack.missing()
        return next((m.text for m in found if m.name == "imagem"), None)

    def _stack(self, slot: Path, build: Build | None, data: Path, root: Path, label: str,
               scale: float | None = None) -> ProcessStack:  # fmt: skip
        return ProcessStack(
            slot,
            self._config,
            build,
            data=data,
            archive=root / "arquivo",
            nats_store=root / "nats",
            nats_port=free_port(),
            gateway_port=free_port(),
            label=label,
            scale=scale,
            codehost=False,  # a fumaça não fala com o GitHub
            phone=False,  # nem com o telefone: uma central só lê a linha do bot
            mind=self._config.mind,  # o mundo da pilha viva, com o gerente de mente (6/dez)...
            organization=None if self._config.organization is None else root / "organizacao",
            run_minds=False,  # ...mas sem os processos das mentes: a fumaça não chama o modelo
        )

    async def _close_copy(self, live: Path, data: Path, root: Path, build: Build) -> str | None:
        """A versão de antes retoma a cópia e para com elegância: o snapshot a fecha."""
        before = self._stack(live, None, data, root, f"fumaca-{build.commit[:7]}-antes")
        try:
            await before.start_nats()
            await before.start_kernel()
            deadline = time.monotonic() + self._config.ready_seconds
            while not before.logged("kernel", "kernel.running"):
                if before.dead() or time.monotonic() > deadline:
                    return "a versão de antes não retomou a cópia dos dados"
                await asyncio.sleep(0.5)
        finally:
            await before.stop()
        return None

    async def _run_candidate(self, slot: Path, data: Path, root: Path, build: Build) -> str | None:
        label = f"fumaca-{build.commit[:7]}"
        stack = self._stack(slot, build, data, root, label, scale=self._config.smoke_scale)
        try:
            try:
                await stack.start(archiver=True)
            except Exception as error:
                return f"não subiu: {error}"
            first: Health | None = None
            deadline = time.monotonic() + self._config.ready_seconds
            while first is None or not first.alive:
                if dead := stack.dead():
                    return f"caiu ao subir: {', '.join(dead)} (veja {label}-*.log)"
                if time.monotonic() > deadline:
                    return "o gateway ou o pulso do kernel não chegaram"
                await asyncio.sleep(1)
                first = await stack.health()
            end = time.monotonic() + self._config.smoke_seconds
            while time.monotonic() < end:
                if dead := stack.dead():
                    return f"caiu: {', '.join(dead)} (veja {label}-*.log)"
                await asyncio.sleep(1)
            last = await stack.health()
            if last is None or not last.alive:
                return "o gateway ou o pulso do kernel sumiram"
            if last.tick <= first.tick:
                return "o tick não andou"
            return None
        finally:
            await stack.stop()


class DirVault:
    """As cópias dos dados para a volta: implementa o `Vault` do ciclo."""

    def __init__(
        self, data: Path, nats_store: Path, root: Path, now: Callable[[], datetime]
    ) -> None:
        self._data, self._store, self._root, self._now = data, nats_store, root, now

    def backup(self, label: str) -> Path:
        target = self._root / f"{self._now().strftime('%Y%m%d-%H%M%S')}-{label[:7]}"
        target.mkdir(parents=True, exist_ok=False)
        if self._data.is_dir():
            shutil.copytree(
                self._data,
                target / "dados",
                ignore=shutil.ignore_patterns(WORKSHOP),
                symlinks=True,
            )
        if self._store.is_dir():
            shutil.copytree(self._store, target / "nats", symlinks=True)
        return target

    def restore(self, backup: Path) -> None:
        """Os dados e o NATS de volta ao que eram, menos a oficina, que segue a de agora."""
        if self._data.is_dir():
            for entry in self._data.iterdir():
                if entry.name == WORKSHOP:
                    continue
                if entry.is_dir() and not entry.is_symlink():
                    shutil.rmtree(entry)
                else:
                    entry.unlink()
        if (backup / "dados").is_dir():
            shutil.copytree(backup / "dados", self._data, symlinks=True, dirs_exist_ok=True)
        shutil.rmtree(self._store, ignore_errors=True)
        if (backup / "nats").is_dir():
            shutil.copytree(backup / "nats", self._store, symlinks=True)

    def prune(self, keep: int) -> None:
        if not self._root.is_dir():
            return
        copies = sorted(p for p in self._root.iterdir() if p.is_dir())
        for old in copies[: max(0, len(copies) - keep)]:
            shutil.rmtree(old)
