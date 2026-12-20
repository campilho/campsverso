"""O ciclo do supervisor do escritório vivo: o auto-update (ADR-0083).

O escritório roda de uma de duas worktrees, `a` e `b`, cada uma presa num commit. A cada volta:

1. **Olhar:** busca o `origin/main`. O mesmo commit que roda, ou um que já falhou, não muda nada.
   Nunca um commit local: só o que está no GitHub.
1. **O CI verde:** o commit novo só segue com os passos do CI no GitHub terminados e verdes. Um que
   ainda roda espera a próxima volta; um vermelho também espera, porque o CI pode rodar de novo, e
   um commit novo toma o lugar dele (a parte 5 do M25: o `49fb87e` foi ao ar com o CI vermelho).
2. **Preparar, ao lado:** põe o commit novo na outra worktree e prepara as dependências e a tela.
   O escritório segue rodando.
3. **A fumaça, numa cópia:** a versão nova sobe sobre uma cópia dos dados, com o NATS próprio, e
   anda um tempo simulado. Se falha, o commit é recusado, e nada muda.
4. **Esperar a hora:** com o dev numa sessão na oficina, espera ela acabar, até 30 minutos.
5. **Guardar a volta:** para o escritório com elegância (o kernel grava o snapshot) e copia os dados
   e o NATS. Ficam as três últimas cópias.
6. **A troca:** sobe a outra worktree sobre os mesmos dados, sem o arquivador.
7. **A saúde:** por 2 minutos, nenhum processo cai, o gateway responde e o pulso do kernel anda.
8. **Deu certo:** liga o arquivador, e a worktree nova passa a ser a viva. O kernel já publicou a
   troca (`world.version.changed`), pelo commit que o supervisor lhe disse.
9. **Deu errado:** para a versão nova, devolve os dados e o NATS guardados e sobe de novo a
   worktree de antes, que ficou intacta. O commit fica recusado até chegar outro.

O arquivador só liga depois da saúde: o arquivo é o registro histórico e nunca se reescreve, então
o que a versão nova publicou numa troca que voltou fica fora dele.

Trocar de papel entre duas worktrees, em vez de mudar a viva de commit, deixa a troca e a volta
rápidas: a worktree nova já tem as dependências e a tela prontas, e a de antes fica como estava.
"""

import asyncio
import contextlib
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol, cast

from campsverso_supervisor.homologacao import Homologator
from campsverso_supervisor.state import Journal, State, Swap


@dataclass(frozen=True)
class Build:
    """A versão que uma pilha roda, como o kernel e a placa a recebem."""

    commit: str
    date: str
    pull_requests: tuple[int, ...] = ()


@dataclass(frozen=True)
class Health:
    """O que o `/health` do gateway diz."""

    tick: int
    alive: bool  # o pulso do kernel chega
    busy: bool  # um dev numa sessão na oficina


@dataclass(frozen=True)
class Missing:
    """Uma dependência que falta à versão no ar (ADR-0100, decisão 3): o nome (a chave do alerta),
    o que as telas e o telefone dizem quando falta e quando volta, e se é leve (só as telas)."""

    name: str
    text: str
    back: str
    light: bool = False
    engine: bool = False  # o motor do Docker não responde: o supervisor tenta ligá-lo uma vez


# A chave do alerta da imagem da versão nova, à parte do "imagem" da versão no ar.
IMAGE_ALERT = "falta:imagem_nova"
# O sono do Mac (o plano do M32, §3): o relógio de parede anda no sono, e o monotônico, não. Uma
# diferença maior que esta entre os dois saltos é um sono; o aviso fica nas telas um tempo.
SLEEP_GAP_SECONDS = 120.0
SLEEP_ALERT = "sono"
SLEEP_ALERT_SECONDS = 600.0

# O CI de um commit no GitHub: "success", "failure", "pending", ou None sem verificação nenhuma.
type CiCheck = Callable[[str], Awaitable[str | None]]


class Releases(Protocol):
    async def fetch(self) -> str:
        """O commit do `origin/main` agora."""
        ...

    async def build(self, commit: str, since: str | None) -> Build:
        """A data do commit e os PRs mesclados desde `since`."""
        ...

    async def place(self, slot: Path, commit: str) -> None:
        """A worktree `slot` presa em `commit`, criada se preciso."""
        ...

    async def prepare(self, slot: Path) -> None:
        """As dependências e a tela da worktree, prontas para subir."""
        ...

    def prepared(self, slot: Path) -> bool:
        """A worktree já tem as dependências (o `.venv`)."""
        ...


class Running(Protocol):
    # A versão não tem a receita dos serviços (as de antes da ADR-0100): vale a do supervisor.
    embedded_recipe: bool

    def dead(self) -> list[str]: ...

    def edge(self, name: str) -> bool:
        """Se o serviço é da borda (ADR-0100): cai e sobe sozinho, sem derrubar o escritório."""
        ...

    async def restart_service(self, name: str) -> None: ...

    def drop(self, name: str) -> None:
        """Deixa de olhar um serviço da borda que caiu demais, até a próxima pilha."""
        ...

    async def pause_sessions(self) -> list[str]:
        """Pede às mentes que pausem a sessão em voo, com a nota (o plano do M32, §4); devolve as
        que receberam o pedido (nenhuma nas versões de antes)."""
        ...

    async def alert(self, key: str, text: str | None) -> bool:
        """Um alerta nas telas (o `realtime.alerts.v1`, ADR-0100): o que falta ou o que caiu fica
        na faixa até sair (`text` None). Nunca derruba nada."""
        ...

    async def missing(self) -> list[Missing]:
        """O que falta agora do que a versão precisa (ADR-0100); a versão sem a lista não confere
        nada. Levanta um erro quando a receita não soube dizer."""
        ...

    async def start_engine(self) -> bool:
        """Tenta ligar o motor do Docker (o Colima, no Mac) e diz se ligou."""
        ...

    async def health(self) -> Health | None: ...

    async def notify(self, notice: Mapping[str, Any], tries: int = 10) -> bool:
        """Um aviso às telas pelo gateway da pilha (a parte 5 do M25)."""
        ...

    async def project(self) -> Mapping[str, Any] | None:
        """O projeto aberto no quadro e a ponta do ramo dele (o M35), ou None."""
        ...

    async def homologation(self, result: Mapping[str, Any]) -> bool:
        """O resultado da homologação de uma ponta, ao kernel, pelo gateway da pilha."""
        ...

    async def start_archiver(self) -> None: ...

    async def stop(self) -> None: ...


class Stacks(Protocol):
    async def start(self, slot: Path, build: Build, *, archiver: bool) -> Running: ...

    async def smoke(self, live: Path, candidate: Path, build: Build) -> str | None:
        """A versão nova numa cópia dos dados: None se passou, ou o motivo."""
        ...

    async def image(self, slot: Path) -> str | None:
        """O que falta da imagem do computador da versão em `slot`, já preparada (o plano do
        M32, §7), ou None: a imagem das fontes dela existe e é a :atual."""
        ...


class Vault(Protocol):
    def backup(self, label: str) -> Path: ...

    def restore(self, backup: Path) -> None: ...

    def prune(self, keep: int) -> None: ...


@dataclass(frozen=True)
class Settings:
    poll_seconds: float = 60.0
    health_seconds: float = 120.0
    health_every: float = 5.0
    busy_wait_seconds: float = 1800.0
    busy_every: float = 15.0
    keep_backups: int = 3
    # Um laço de quedas: depois de tantos reinícios na janela, o supervisor espera a janela passar
    # (ou um commit novo, que pode trazer o conserto) em vez de reiniciar de novo.
    restarts: int = 3
    restart_window: float = 600.0
    # A borda (ADR-0100): um serviço que cai sobe de novo sozinho na volta seguinte; depois de
    # tantas quedas na janela, fica fora até a próxima pilha, com aviso e alarme.
    edge_falls: int = 3
    edge_window: float = 600.0


class Supervisor:
    def __init__(
        self,
        home: Path,
        releases: Releases,
        stacks: Stacks,
        vault: Vault,
        journal: Journal,
        settings: Settings | None = None,
        *,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        monotonic: Callable[[], float] = time.monotonic,
        ci: CiCheck | None = None,
        wall: Callable[[], float] = time.time,
        homologator: Homologator | None = None,
    ) -> None:
        self.home = home
        self._releases = releases
        self._stacks = stacks
        self._vault = vault
        self.journal = journal
        self._settings = settings or Settings()
        self._sleep = sleep
        self._monotonic = monotonic
        self._state_path = home / "estado.json"
        self.state = State.load(self._state_path)
        self.running: Running | None = None
        self.build: Build | None = None
        self._first_healthy: float | None = None  # quando a versão nova respondeu bem
        self._restarted: list[float] = []  # os reinícios recentes, para o laço de quedas
        self._edge_falls: dict[str, list[float]] = {}  # as quedas recentes de cada serviço da borda
        # As dependências (ADR-0100): o que falta agora, se o motor já foi ligado uma vez por este
        # supervisor, se a pilha é nova (o gateway novo não tem os alertas) e o último erro dito.
        self._missing: dict[str, Missing] = {}
        self._engine_tried = False
        self._repost = False
        self._needs_noted: str | None = None
        self._recipe_noted = False  # a pilha nova já disse se usa a receita embutida
        self._ci = ci  # None: sem o portão do CI (o ensaio com um repositório local)
        self._ci_noted: tuple[str, str] | None = None  # o último aviso do CI, para não repetir
        # A troca segurada pela imagem do computador (o plano do M32, §7): o commit preparado e a
        # versão dele, à espera do make computador-imagem.
        self._held: tuple[str, Build] | None = None
        # O laço que não trava (o plano do M32, §4): a volta com a troca roda numa tarefa ao lado.
        # `_updating`: a volta está na troca, e a pilha viva ainda é a de antes até o `_swapping`,
        # que é a parada, a subida da nova e a saúde dela, quando o laço não mexe em nada.
        self._updating = False
        self._swapping = False
        self._wall = wall
        self._homologator = homologator  # o ramo do projeto aberto (o M35); None: sem ela
        self._clocks: tuple[float, float] | None = None  # o último par (parede, monotônico)
        self._sleep_alert_until: float | None = None  # o aviso do sono sai depois disto

    def slot(self, name: str) -> Path:
        return self.home / name

    def _save(self) -> None:
        self.state.save(self._state_path)

    # ------------------------------------------------------------------ subir

    async def boot(self) -> None:
        """Sobe o escritório: termina a volta de uma troca interrompida, instala a primeira versão
        se não há nenhuma e sobe a viva."""
        if self.state.swap is not None:
            self._finish_interrupted(self.state.swap)
        if self.state.commit is None:
            commit = await self._releases.fetch()
            await self._releases.place(self.slot(self.state.live), commit)
            await self._releases.prepare(self.slot(self.state.live))
            self.state.commit = commit
            self._save()
            self.journal.write("instalou", commit=commit, slot=self.state.live)
        assert self.state.commit is not None
        live = self.slot(self.state.live)
        if not self._releases.prepared(live):  # a worktree sumiu, ou perdeu o .venv
            await self._releases.place(live, self.state.commit)
            await self._releases.prepare(live)
            self.journal.write("preparou", commit=self.state.commit, slot=self.state.live)
        self.build = await self._releases.build(self.state.commit, None)
        self._fresh_stack()
        self.running = await self._stacks.start(
            self.slot(self.state.live), self.build, archiver=True
        )
        self.journal.write("subiu", commit=self.state.commit, slot=self.state.live)

    def _finish_interrupted(self, swap: Swap) -> None:
        """O supervisor caiu no meio de uma troca: a volta, com os dados de antes dela."""
        self._vault.restore(Path(swap.backup))
        self.state.live, self.state.commit = swap.from_slot, swap.from_commit
        if swap.to_commit not in self.state.rejected:
            self.state.rejected.append(swap.to_commit)
        self.state.swap = None
        self._save()
        self.journal.write(
            "voltou", commit=swap.to_commit, to=swap.from_commit, reason="troca interrompida"
        )

    async def stop(self) -> None:
        if self._homologator is not None:
            await self._homologator.close()
        if self.running is not None:
            await self.running.stop()
            self.running = None
            self.journal.write("parou", commit=self.state.commit)

    async def run(self, stop: asyncio.Event) -> None:
        """O laço: uma volta a cada `poll_seconds`. A volta que entra numa troca (a fumaça, a espera
        do dev, a troca e a saúde) leva minutos; enquanto ela anda, o laço segue olhando os
        processos e o que falta da pilha viva, e atende o pedido de parar (o plano do M32, §4)."""
        await self.boot()
        try:
            while not stop.is_set():
                current = asyncio.create_task(self.turn())
                while not current.done():
                    stopping = asyncio.create_task(stop.wait())
                    await asyncio.wait(
                        {current, stopping},
                        timeout=self._settings.poll_seconds,
                        return_when=asyncio.FIRST_COMPLETED,
                    )
                    stopping.cancel()
                    if current.done():
                        break
                    if stop.is_set():
                        await self._interrupt(current)
                        break
                    await self.watch()
                if current.done() and not current.cancelled() and current.exception() is not None:
                    raise cast(BaseException, current.exception())
                with contextlib.suppress(TimeoutError):
                    await asyncio.wait_for(stop.wait(), self._settings.poll_seconds)
        finally:
            await self.stop()

    async def _interrupt(self, current: asyncio.Task[str]) -> None:
        """O pedido de parar no meio de uma volta: antes da troca, ela é cancelada (a fumaça para
        os processos dela, e o commit fica para a próxima subida); na troca, a parada espera ela
        acabar, para não deixar a pilha pela metade."""
        if self._swapping:
            self.journal.write("parada_espera_a_troca", commit=self.state.commit)
            with contextlib.suppress(Exception):
                await current
            return
        updating = self._updating  # o `finally` da volta o desliga ao cancelar
        current.cancel()
        with contextlib.suppress(asyncio.CancelledError, Exception):
            await current
        if updating:
            self.journal.write("troca_cancelada", commit=self.state.commit)

    async def watch(self) -> str:
        """O que o laço faz enquanto uma volta está numa troca: a pilha viva ainda é a de antes
        (até a parada dela), e um processo que cai, um serviço da borda ou o que falta não esperam
        a troca acabar."""
        if not self._updating or self._swapping or self.running is None:
            return "trocando"
        await self._woke()
        if dead := self.running.dead():
            core = [name for name in dead if not self.running.edge(name)]
            if core:
                if self._may_restart():
                    return await self._restart(dead)
            else:
                await self._edge(dead)
        await self._needs()
        return "vigiando"

    # ------------------------------------------------------------------ uma volta

    async def turn(self) -> str:
        """Uma volta do ciclo; devolve o que aconteceu, para os testes e o diário."""
        assert self.running is not None
        await self._woke()
        waiting = False
        if dead := self.running.dead():
            core = [name for name in dead if not self.running.edge(name)]
            if core:
                if self._may_restart():
                    return await self._restart(dead)
                waiting = True
            else:
                await self._edge(dead)
        await self._needs()
        try:
            head = await self._releases.fetch()
        except Exception as error:  # sem rede: a próxima volta tenta de novo
            self.journal.write("sem_origem", error=str(error)[:300])
            return "sem_origem"
        if head == self.state.commit or head in self.state.rejected:
            await self._homologate()
            return "em_espera" if waiting else "em_dia"
        if (held := await self._held_by_ci(head)) is not None:
            await self._homologate()
            return held
        if self._homologator is not None and self._homologator.busy:
            await self._homologate()
            if self._homologator.busy:
                return "homologando"  # a troca espera: as duas juntas pesam na fumaça
        return await self._update(head)

    async def _homologate(self) -> None:
        if self._homologator is not None and self.running is not None:
            await self._homologator.turn(self.running)

    async def _held_by_ci(self, head: str) -> str | None:
        """None quando o CI do commit está verde (ou não há portão); senão, o que segura a troca."""
        if self._ci is None:
            return None
        try:
            state = await self._ci(head)
        except Exception as error:  # o GitHub fora do ar: a próxima volta pergunta de novo
            self.journal.write("sem_ci", commit=head, error=str(error)[:300])
            return "sem_ci"
        if state == "success":
            self._ci_noted = None
            return None
        step = "ci_vermelho" if state == "failure" else "esperando_ci"
        if self._ci_noted != (head, step):  # uma linha no diário por commit e por estado
            self._ci_noted = (head, step)
            self.journal.write(step, commit=head, ci=state or "sem verificação")
        return step

    async def _woke(self) -> bool:
        """O Mac dormiu desde a última olhada? O relógio de parede anda no sono, e o monotônico,
        não (no macOS e no Linux). Um sono vira `dormiu` e `acordou` no diário, com a hora estimada,
        e um aviso nas telas, que sai sozinho; a conferência do que falta vem em seguida, na mesma
        volta. Devolve se acordou agora."""
        assert self.running is not None
        wall, mono = self._wall(), self._monotonic()
        last, self._clocks = self._clocks, (wall, mono)
        if self._sleep_alert_until is not None and mono >= self._sleep_alert_until:
            self._sleep_alert_until = None
            await self.running.alert(SLEEP_ALERT, None)
        if last is None:
            return False
        slept = (wall - last[0]) - (mono - last[1])
        if slept < SLEEP_GAP_SECONDS:
            return False
        fell = datetime.fromtimestamp(last[0]).astimezone()
        woke = datetime.fromtimestamp(wall).astimezone()
        minutes = round(slept / 60)
        self.journal.write(
            "dormiu", commit=self.state.commit, since=fell.isoformat(timespec="seconds")
        )
        self.journal.write("acordou", commit=self.state.commit, minutes=minutes)
        text = (
            f"O Mac dormiu das {fell:%H:%M} às {woke:%H:%M} (uns {minutes} minutos), e o "
            "escritório voltou. Quem estava numa sessão retoma pela nota."
        )
        await self.running.alert(SLEEP_ALERT, text)
        self._sleep_alert_until = mono + SLEEP_ALERT_SECONDS
        return True

    def _may_restart(self) -> bool:
        now = self._monotonic()
        window = self._settings.restart_window
        self._restarted = [t for t in self._restarted if now - t < window]
        if len(self._restarted) < self._settings.restarts:
            return True
        if len(self._restarted) == self._settings.restarts:  # avisa uma vez por laço
            self._restarted.append(now)
            self.journal.write("laco_de_quedas", commit=self.state.commit, window=window)
        return False

    async def _edge(self, dead: list[str]) -> None:
        """Serviços da borda que caíram (ADR-0100): cada um sobe de novo sozinho; o que já caiu
        demais na janela fica fora, com uma linha no diário (que a central lê para o alarme) e um
        aviso nas telas."""
        assert self.running is not None
        now = self._monotonic()
        window = self._settings.edge_window
        for name in dead:
            falls = [t for t in self._edge_falls.get(name, []) if now - t < window] + [now]
            self._edge_falls[name] = falls
            if len(falls) >= self._settings.edge_falls:
                self.running.drop(name)
                minutes = round(window / 60)
                text = (
                    f"{service_label(name).capitalize()} caiu {len(falls)} vezes em {minutes} "
                    "minutos e ficou fora. O escritório segue; ele volta na próxima troca ou num "
                    "reinício."
                )
                # O texto vai no diário: a central do telefone manda o mesmo que as telas mostram.
                self.journal.write(
                    "servico_fora",
                    commit=self.state.commit,
                    service=name,
                    falls=len(falls),
                    window=window,
                    text=text,
                )
                await self.running.alert(f"servico:{name}", text)
                continue
            self.journal.write("servico_caiu", commit=self.state.commit, service=name)
            await self.running.restart_service(name)

    def _fresh_stack(self) -> None:
        """Uma pilha nova vai subir: as quedas da borda recomeçam, e os alertas do que falta vão de
        novo ao gateway novo na volta seguinte."""
        self._edge_falls.clear()
        self._repost = True
        self._recipe_noted = False

    async def _needs(self) -> None:
        """Confere o que a versão no ar precisa (ADR-0100, decisão 3), a cada volta: o que passa a
        faltar e o que volta viram uma linha no diário (a central manda o alarme) e o alerta nas
        telas. O motor do Docker parado é ligado uma vez por supervisor (decisão 4)."""
        assert self.running is not None
        if not self._recipe_noted:
            self._recipe_noted = True
            if self.running.embedded_recipe:  # a volta para uma versão de antes da receita
                self.journal.write("receita_embutida", commit=self.state.commit)
        try:
            found = await self.running.missing()
        except Exception as error:  # a conferência só avisa: o escritório segue
            note = str(error)[:300]
            if note != self._needs_noted:
                self._needs_noted = note
                self.journal.write("sem_conferencia", commit=self.state.commit, error=note)
            return
        self._needs_noted = None
        if self._repost:
            self._repost = False
            for need in self._missing.values():
                if not await self.running.alert(f"falta:{need.name}", need.text):
                    self._repost = True
        await self._compare(found)
        if self._engine_tried or not any(need.engine for need in found):
            return
        self._engine_tried = True
        started = await self.running.start_engine()
        self.journal.write("ligou_o_motor", commit=self.state.commit, ok=started)
        if started:
            with contextlib.suppress(Exception):
                await self._compare(await self.running.missing())

    async def _compare(self, found: list[Missing]) -> None:
        assert self.running is not None
        now = {need.name: need for need in found}
        for name, need in now.items():
            if name in self._missing:
                continue
            self._missing[name] = need
            self.journal.write(
                "faltou", commit=self.state.commit, what=name, text=need.text, light=need.light
            )
            if not await self.running.alert(f"falta:{name}", need.text):
                self._repost = True  # o gateway ainda não responde: vai na volta seguinte
        for name in [name for name in self._missing if name not in now]:
            need = self._missing.pop(name)
            self.journal.write(
                "voltou_a_ter",
                commit=self.state.commit,
                what=name,
                text=need.back,
                light=need.light,
            )
            await self.running.alert(f"falta:{name}", None)

    async def _restart(self, dead: list[str]) -> str:
        """Um processo caiu sem troca nenhuma: o escritório sobe de novo, na mesma versão."""
        assert self.running is not None
        assert self.build is not None
        self._restarted.append(self._monotonic())
        self.journal.write("caiu", commit=self.state.commit, processes=dead)
        await self.running.stop()
        self._fresh_stack()
        self.running = await self._stacks.start(
            self.slot(self.state.live), self.build, archiver=True
        )
        return "reiniciou"

    async def _update(self, head: str) -> str:
        self._updating = True
        try:
            return await self._update_to(head)
        finally:
            self._updating = False

    async def _update_to(self, head: str) -> str:
        old, live, other = self.state.commit, self.state.live, self.state.other
        assert old is not None
        started = self._monotonic()
        held = self._held if self._held is not None and self._held[0] == head else None
        if held is None:
            self.journal.write("candidata", commit=head, slot=other)
            try:
                await self._releases.place(self.slot(other), head)
                await self._releases.prepare(self.slot(other))
                build = await self._releases.build(head, old)
            except Exception as error:
                return self._reject(head, "preparar", str(error))
        else:
            build = held[1]
        if (wait := await self._image_missing(head, build, other, held is not None)) is not None:
            return wait
        reason = await self._stacks.smoke(self.slot(live), self.slot(other), build)
        if reason is not None:
            return self._reject(head, "fumaca", reason)
        self.journal.write("fumaca_ok", commit=head, seconds=self._since(started))
        await self._wait_quiet(head, build)
        self._swapping = True
        try:
            return await self._swap(head, build, old, live, other)
        finally:
            self._swapping = False

    async def _image_missing(self, head: str, build: Build, other: str, held: bool) -> str | None:
        """Segura a troca enquanto falta a imagem do computador da versão nova (o plano do M32,
        §7): em 12/dez, a versão nova subiu com a imagem velha, e os devs não montavam a `.venv`.
        Não recusa o commit: a cada volta confere de novo, sem preparar de novo, e troca quando o
        `make computador-imagem` a fizer. Fazê-la baixa da internet, e isso é com o usuário."""
        assert self.running is not None
        try:
            missing = await self._stacks.image(self.slot(other))
        except Exception as error:  # a conferência falhou: não segura a troca por isso
            self.journal.write("sem_conferencia", commit=head, error=str(error)[:300])
            missing = None
        if missing is None:
            if held:
                self._held = None
                self.journal.write("imagem_chegou", commit=head)
                await self.running.alert(IMAGE_ALERT, None)
            return None
        if not held:
            self._held = (head, build)
            self.journal.write("imagem_falta", commit=head, text=missing[:300])
            text = f"A versão nova ({_version(build)}) espera a imagem do computador: {missing}"
            await self.running.alert(IMAGE_ALERT, text[:300])
        return "imagem_falta"

    def _reject(self, commit: str, step: str, reason: str) -> str:
        self.state.rejected.append(commit)
        self._save()
        self.journal.write("recusou", commit=commit, at_step=step, reason=reason[:500])
        return f"recusou:{step}"

    async def _wait_quiet(self, head: str, build: Build) -> None:
        """Pede a pausa às mentes e espera o dev sair da sessão na oficina, até o limite (o plano do
        M32, §4): a sessão fecha no próximo passo, com a nota, e a próxima abre na versão nova.
        Passou do limite, troca assim mesmo, e a sessão aberta fecha como interrupção."""
        assert self.running is not None
        start = self._monotonic()
        warned = False
        while True:
            health = await self.running.health()
            if health is None or not health.busy:
                return
            if not warned:  # a tela diz por que a versão nova ainda não subiu
                warned = True
                asked = await self.running.pause_sessions()
                if asked:
                    self.journal.write("pediu_a_pausa", commit=head, minds=asked)
                text = (
                    f"Há uma versão nova ({_version(build)}): o dev pausa a sessão na oficina, "
                    "com a nota, e o escritório troca em seguida."
                    if asked
                    else f"Há uma versão nova ({_version(build)}): o escritório troca quando o "
                    "dev terminar a sessão na oficina."
                )
                await self.running.notify(_notice("espera", text, build), tries=1)
            waited = self._monotonic() - start
            if waited >= self._settings.busy_wait_seconds:
                self.journal.write("espera_estourou", commit=head, seconds=round(waited))
                return
            await self._sleep(self._settings.busy_every)

    async def _swap(self, head: str, build: Build, old: str, live: str, other: str) -> str:
        assert self.running is not None
        assert self.build is not None
        text = (
            f"O escritório vai trocar para a versão {_version(build)} agora e volta em instantes."
        )
        await self.running.notify(_notice("troca", text, build), tries=1)
        down = self._monotonic()
        await self.running.stop()
        self.running = None
        backup = self._vault.backup(old)
        self.state.swap = Swap(live, old, other, head, str(backup))
        self._save()
        self.journal.write("troca", commit=head, previous=old, backup=str(backup))
        new: Running | None = None
        try:
            self._fresh_stack()
            new = await self._stacks.start(self.slot(other), build, archiver=False)
            reason = await self._healthy(new)
        except Exception as error:
            reason = f"não subiu: {error}"
        if reason is None:
            assert new is not None
            await new.start_archiver()
            self.running, self.build = new, build
            self.state.live, self.state.commit, self.state.swap = other, head, None
            self._save()
            self._vault.prune(self._settings.keep_backups)
            self.journal.write(
                "trocou",
                commit=head,
                previous=old,
                pull_requests=list(build.pull_requests),
                down_seconds=self._since(down, self._first_healthy),
            )
            return "trocou"
        if new is not None:
            await new.stop()
        self._vault.restore(backup)
        self.state.rejected.append(head)
        self.state.swap = None
        self._save()
        self.running = await self._stacks.start(self.slot(live), self.build, archiver=True)
        self.journal.write(
            "voltou", commit=head, to=old, reason=reason[:500], down_seconds=self._since(down)
        )
        text = (
            f"A versão {_version(build)} falhou ao subir, e o escritório voltou para a {old[:7]}."
        )
        await self.running.notify(_notice("volta", text, build))
        return "voltou"

    async def _healthy(self, running: Running) -> str | None:
        """A saúde da versão nova: até o fim do prazo, nenhum processo cai; no fim, o gateway
        respondeu, o pulso do kernel chega e o tick andou. None se está bem, ou o motivo."""
        start = self._monotonic()
        self._first_healthy = None
        first_tick: int | None = None
        last: Health | None = None
        while self._monotonic() - start < self._settings.health_seconds:
            if dead := running.dead():
                return f"caiu: {', '.join(dead)}"
            last = await running.health()
            if last is not None and last.alive:
                self._first_healthy = self._first_healthy or self._monotonic()
                first_tick = last.tick if first_tick is None else first_tick
            await self._sleep(self._settings.health_every)
        if dead := running.dead():
            return f"caiu: {', '.join(dead)}"
        if last is None:
            return "o gateway não respondeu"
        if not last.alive:
            return "o pulso do kernel não chega"
        if first_tick is None or last.tick <= first_tick:
            return "o tick não andou"
        return None

    def _since(self, start: float, end: float | None = None) -> float:
        return round((end if end is not None else self._monotonic()) - start, 1)


def _version(build: Build) -> str:
    """A versão como a faixa da tela a diz: o commit curto e os PRs."""
    prs = ", ".join(f"#{n}" for n in build.pull_requests)
    return f"{build.commit[:7]}" + (f" (PR {prs})" if prs else "")


# Os nomes dos serviços da borda nos avisos e nos alarmes (ADR-0100).
SERVICE_LABELS = {
    "phone": "a central do telefone",
    "codehost": "o publicador",
    "knowledge": "o FOS 9000",
    "mind": "a mente",
}


def service_label(name: str) -> str:
    """O nome de um serviço para quem lê o aviso; uma mente vai pelo nome dela
    (`mind-kenji_escritorio` é a mente `kenji_escritorio`), que o supervisor sabe sem o mundo."""
    if name.startswith("mind-"):
        return f"a mente {name.removeprefix('mind-')}"
    return SERVICE_LABELS.get(name, f"o serviço {name}")


def _notice(kind: str, text: str, build: Build) -> dict[str, Any]:
    return {
        "kind": kind,
        "text": text,
        "commit": build.commit,
        "pull_requests": list(build.pull_requests),
    }
