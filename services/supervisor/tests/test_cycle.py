"""O ciclo do supervisor com peças falsas (ADR-0083): o git, a pilha e os dados de mentira, e o
estado e o diário de verdade, numa pasta temporária. O relógio só anda quando o ciclo espera."""

import asyncio
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from campsverso_supervisor.cycle import Build, Health, Missing, Settings, Supervisor
from campsverso_supervisor.homologacao import Homologator
from campsverso_supervisor.state import Journal, State, Swap

OLD, NEW, NEWER = "1" * 40, "2" * 40, "3" * 40


class Clock:
    def __init__(self) -> None:
        self.now = 0.0
        self.slept = 0.0  # o sono do Mac: o relógio de parede anda, e o monotônico, não

    def monotonic(self) -> float:
        return self.now

    def wall(self) -> float:
        return 1_796_000_000.0 + self.now + self.slept

    async def sleep(self, seconds: float) -> None:
        self.now += seconds

    async def yielding_sleep(self, seconds: float) -> None:
        """O relógio anda e o laço de verdade respira: para os testes do `run`."""
        self.now += seconds
        await asyncio.sleep(0.005)


@dataclass
class Releases:
    head: str = OLD
    placed: list[tuple[str, str]] = field(default_factory=list[tuple[str, str]])
    broken: set[str] = field(default_factory=set[str])  # commits que não preparam
    ready: set[str] = field(default_factory=set[str])  # as worktrees com o .venv
    offline: bool = False

    async def fetch(self) -> str:
        if self.offline:
            raise OSError("sem rede")
        return self.head

    async def build(self, commit: str, since: str | None) -> Build:
        return Build(commit, "2026-11-21T09:00:00-03:00", (7,) if since else ())

    async def place(self, slot: Path, commit: str) -> None:
        self.placed.append((slot.name, commit))

    async def prepare(self, slot: Path) -> None:
        if self.placed[-1][1] in self.broken:
            raise RuntimeError("uv sync falhou")
        self.ready.add(slot.name)

    def prepared(self, slot: Path) -> bool:
        return slot.name in self.ready


@dataclass
class Machine:
    """O que está fora da pilha e vale para todas: as dependências que faltam e o motor."""

    missing: list[Missing] = field(default_factory=list[Missing])
    engine_fixes: bool = True  # ligar o motor resolve
    engine_calls: int = 0
    broken: str | None = None  # a receita não soube dizer do que a versão precisa


@dataclass
class Running:
    slot: str
    build: Build
    archiver: bool
    clock: Clock
    behavior: str = "ok"  # ok, dies, silent, busy:<segundos>
    stopped: bool = False
    notices: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    falling: set[str] = field(default_factory=set[str])  # a borda que cai a cada subida
    restarted: list[str] = field(default_factory=list[str])
    dropped: list[str] = field(default_factory=list[str])
    alerts: list[tuple[str, str | None]] = field(default_factory=list[tuple[str, str | None]])
    machine: Machine = field(default_factory=Machine)
    embedded_recipe: bool = False
    pausable: tuple[str, ...] = ()  # as mentes que pausam com o SIGUSR1 (o M32)
    paused: int = 0

    def dead(self) -> list[str]:
        core = ["kernel"] if self.behavior == "dies" and self.clock.now > 0 else []
        return core + sorted(self.falling - set(self.dropped))

    def edge(self, name: str) -> bool:
        return name in ("phone", "codehost") or name.startswith("mind")

    async def restart_service(self, name: str) -> None:
        self.restarted.append(name)

    def drop(self, name: str) -> None:
        self.dropped.append(name)

    async def alert(self, key: str, text: str | None) -> bool:
        self.alerts.append((key, text))
        return True

    async def missing(self) -> list[Missing]:
        if self.machine.broken is not None:
            raise RuntimeError(self.machine.broken)
        return list(self.machine.missing)

    async def pause_sessions(self) -> list[str]:
        self.paused += 1
        if self.pausable and self.behavior.startswith("busy:"):
            self.behavior = f"busy:{self.clock.now + 15}"  # a sessão fecha no próximo passo
        return list(self.pausable)

    async def start_engine(self) -> bool:
        self.machine.engine_calls += 1
        if self.machine.engine_fixes:
            self.machine.missing = [m for m in self.machine.missing if not m.engine]
        return self.machine.engine_fixes

    async def health(self) -> Health | None:
        busy = self.behavior.startswith("busy:") and self.clock.now < float(self.behavior[5:])
        return Health(int(self.clock.now * 10), self.behavior != "silent", busy)

    async def notify(self, notice: Mapping[str, Any], tries: int = 10) -> bool:
        self.notices.append(dict(notice))
        return True

    async def project(self) -> Mapping[str, Any] | None:
        return None

    async def homologation(self, result: Mapping[str, Any]) -> bool:
        return True

    async def start_archiver(self) -> None:
        self.archiver = True

    async def stop(self) -> None:
        self.stopped = True


@dataclass
class Stacks:
    clock: Clock
    behavior: dict[str, str] = field(default_factory=dict[str, str])  # commit -> comportamento
    smoke_fails: dict[str, str] = field(default_factory=dict[str, str])
    no_image: dict[str, str] = field(default_factory=dict[str, str])  # worktree -> o que falta
    started: list[Running] = field(default_factory=list[Running])
    machine: Machine = field(default_factory=Machine)
    pausable: tuple[str, ...] = ()
    falling: set[str] = field(default_factory=set[str])

    async def start(self, slot: Path, build: Build, *, archiver: bool) -> Running:
        running = Running(
            slot.name,
            build,
            archiver,
            self.clock,
            self.behavior.get(build.commit, "ok"),
            falling=set(self.falling),
            machine=self.machine,
            pausable=self.pausable,
        )
        self.started.append(running)
        return running

    async def smoke(self, live: Path, candidate: Path, build: Build) -> str | None:
        return self.smoke_fails.get(build.commit)

    async def image(self, slot: Path) -> str | None:
        return self.no_image.get(slot.name)


@dataclass
class Vault:
    backups: list[str] = field(default_factory=list[str])
    restored: list[str] = field(default_factory=list[str])
    pruned: list[int] = field(default_factory=list[int])

    def backup(self, label: str) -> Path:
        self.backups.append(label)
        return Path(f"/versoes/{label[:7]}")

    def restore(self, backup: Path) -> None:
        self.restored.append(backup.name)

    def prune(self, keep: int) -> None:
        self.pruned.append(keep)


class Rig:
    def __init__(self, home: Path) -> None:
        self.home = home
        self.clock = Clock()
        self.releases = Releases()
        self.stacks = Stacks(self.clock)
        self.vault = Vault()
        self.homologator: Homologator | None = None
        self.ci: dict[str, str] | None = None  # o CI de cada commit no GitHub; None: sem portão

    async def ci_of(self, commit: str) -> str | None:
        assert self.ci is not None
        if commit == "fora-do-ar":
            raise RuntimeError("503")
        return self.ci.get(commit)

    def supervisor(self, settings: Settings | None = None, *, real: bool = False) -> Supervisor:
        journal = Journal(self.home / "versoes" / "supervisor.jsonl", lambda: datetime.now(UTC))
        return Supervisor(
            self.home,
            self.releases,
            self.stacks,
            self.vault,
            journal,
            settings or Settings(busy_wait_seconds=600),
            sleep=self.clock.yielding_sleep if real else self.clock.sleep,
            monotonic=self.clock.monotonic,
            ci=None if self.ci is None else self.ci_of,
            wall=self.clock.wall,
            homologator=self.homologator,
        )

    def steps(self) -> list[str]:
        path = self.home / "versoes" / "supervisor.jsonl"
        return [str(e["step"]) for e in Journal(path, lambda: datetime.now(UTC)).entries()]


@pytest.fixture
def rig(tmp_path: Path) -> Rig:
    return Rig(tmp_path)


async def test_a_primeira_subida_instala_o_main_na_worktree_a(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    assert rig.releases.placed == [("a", OLD)]
    (running,) = rig.stacks.started
    assert (running.slot, running.build.commit, running.archiver) == ("a", OLD, True)
    assert State.load(rig.home / "estado.json").commit == OLD
    assert await supervisor.turn() == "em_dia"
    assert rig.steps() == ["instalou", "subiu"]


async def test_um_commit_bom_troca_de_worktree_e_liga_o_arquivador_so_depois(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    old = rig.stacks.started[0]
    rig.releases.head = NEW
    assert await supervisor.turn() == "trocou"
    new = rig.stacks.started[-1]
    assert old.stopped
    assert (new.slot, new.build, new.archiver) == ("b", Build(NEW, new.build.date, (7,)), True)
    assert rig.vault.backups == [OLD]  # os dados de antes, guardados antes de subir a nova
    assert rig.vault.pruned == [3]
    state = State.load(rig.home / "estado.json")
    assert (state.live, state.commit, state.swap) == ("b", NEW, None)
    assert rig.steps()[-4:] == ["candidata", "fumaca_ok", "troca", "trocou"]
    # A parte 5 do M25: a pilha de antes avisou as telas antes de parar.
    (notice,) = old.notices
    assert (notice["kind"], notice["commit"], notice["pull_requests"]) == ("troca", NEW, [7])
    assert notice["text"] == (
        f"O escritório vai trocar para a versão {NEW[:7]} (PR #7) agora e volta em instantes."
    )
    assert await supervisor.turn() == "em_dia"
    # A próxima volta usa a worktree a de novo: as duas trocam de papel.
    rig.releases.head = NEWER
    assert await supervisor.turn() == "trocou"
    assert rig.stacks.started[-1].slot == "a"


async def test_a_fumaca_que_falha_recusa_o_commit_e_nao_toca_no_escritorio(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    rig.stacks.smoke_fails[NEW] = "o kernel não leu o snapshot"
    assert await supervisor.turn() == "recusou:fumaca"
    assert not rig.stacks.started[0].stopped
    assert len(rig.stacks.started) == 1
    assert rig.vault.backups == []
    assert await supervisor.turn() == "em_dia"  # não tenta de novo o mesmo commit
    rig.releases.head = NEWER  # até chegar outro
    assert await supervisor.turn() == "trocou"


async def test_a_troca_espera_a_imagem_da_versao_nova_sem_recusar_o_commit(rig: Rig) -> None:
    """O plano do M32, §7: em 12/dez, a versão nova subiu com a imagem velha do computador. Sem a
    imagem das travas novas, a troca espera, sem preparar de novo, e segue quando ela chega."""
    supervisor = rig.supervisor()
    await supervisor.boot()
    live = rig.stacks.started[0]
    rig.releases.head = NEW
    rig.stacks.no_image["b"] = "falta a campsverso-computador:abc"
    assert await supervisor.turn() == "imagem_falta"
    assert await supervisor.turn() == "imagem_falta"
    assert rig.releases.placed == [("a", OLD), ("b", NEW)]  # preparou uma vez só
    assert rig.steps()[-2:] == ["candidata", "imagem_falta"]
    ((key, text),) = live.alerts
    assert key == "falta:imagem_nova"
    assert text is not None
    assert "falta a campsverso-computador:abc" in text
    assert not live.stopped
    del rig.stacks.no_image["b"]
    assert await supervisor.turn() == "trocou"
    assert live.alerts[-1] == ("falta:imagem_nova", None)
    assert rig.steps()[-5:] == ["imagem_falta", "imagem_chegou", "fumaca_ok", "troca", "trocou"]


async def test_a_versao_que_cai_depois_de_subir_volta_com_os_dados_de_antes(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    rig.stacks.behavior[NEW] = "dies"
    assert await supervisor.turn() == "voltou"
    new, back = rig.stacks.started[-2], rig.stacks.started[-1]
    assert new.stopped
    assert not new.archiver  # o arquivo nunca viu a versão que voltou
    assert (back.slot, back.build.commit, back.archiver) == ("a", OLD, True)
    assert rig.vault.restored == [OLD[:7]]
    state = State.load(rig.home / "estado.json")
    assert (state.live, state.commit, state.rejected, state.swap) == ("a", OLD, [NEW], None)
    assert rig.steps()[-1] == "voltou"
    (notice,) = back.notices  # a pilha de antes, de pé de novo, conta a volta às telas
    assert notice["kind"] == "volta"
    assert notice["text"].endswith(f"voltou para a {OLD[:7]}.")


async def test_a_versao_sem_pulso_tambem_volta(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    rig.stacks.behavior[NEW] = "silent"
    assert await supervisor.turn() == "voltou"
    entry = [e for e in Journal(rig.home / "versoes" / "supervisor.jsonl", datetime.now).entries()]
    assert entry[-1]["reason"] == "o pulso do kernel não chega"


async def test_a_troca_espera_o_dev_sair_da_oficina(rig: Rig) -> None:
    rig.stacks.behavior[OLD] = "busy:90"
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    assert await supervisor.turn() == "trocou"
    assert 90 <= rig.clock.now < 300  # esperou a sessão, e depois a saúde
    assert "espera_estourou" not in rig.steps()
    # A tela soube uma vez que a troca esperava o dev, e depois que ela vinha.
    assert [n["kind"] for n in rig.stacks.started[0].notices] == ["espera", "troca"]


async def test_a_espera_tem_limite(rig: Rig) -> None:
    rig.stacks.behavior[OLD] = "busy:99999"
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    assert await supervisor.turn() == "trocou"
    assert "espera_estourou" in rig.steps()


async def test_o_supervisor_que_cai_no_meio_da_troca_volta_ao_subir(rig: Rig) -> None:
    state = State(live="a", commit=OLD, swap=Swap("a", OLD, "b", NEW, "/versoes/1111111"))
    state.save(rig.home / "estado.json")
    rig.releases.ready.add("a")  # a worktree de antes, intacta
    supervisor = rig.supervisor()
    await supervisor.boot()
    assert rig.vault.restored == ["1111111"]
    (running,) = rig.stacks.started
    assert (running.slot, running.build.commit) == ("a", OLD)
    rig.releases.head = NEW
    assert await supervisor.turn() == "em_dia"  # o commit da troca interrompida ficou recusado
    assert rig.steps()[:2] == ["voltou", "subiu"]


async def test_um_processo_que_cai_sem_troca_sobe_de_novo_na_mesma_versao(rig: Rig) -> None:
    rig.stacks.behavior[OLD] = "dies"
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.clock.now = 1
    assert await supervisor.turn() == "reiniciou"
    assert rig.stacks.started[0].stopped
    assert rig.stacks.started[-1].build.commit == OLD


async def test_o_laco_de_quedas_espera_mas_aceita_o_conserto(rig: Rig) -> None:
    rig.stacks.behavior[OLD] = "dies"
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.clock.now = 1
    assert [await supervisor.turn() for _ in range(5)] == [
        "reiniciou",
        "reiniciou",
        "reiniciou",
        "em_espera",
        "em_espera",
    ]
    assert rig.steps().count("laco_de_quedas") == 1
    rig.releases.head = NEW  # o conserto chega: a troca segue, mesmo com o escritório caído
    assert await supervisor.turn() == "trocou"
    rig.clock.now += 601  # e, passada a janela, reiniciar volta a valer
    rig.stacks.started[-1].behavior = "dies"
    assert await supervisor.turn() == "reiniciou"


async def test_a_worktree_viva_sem_dependencias_e_preparada_de_novo_ao_subir(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    await supervisor.stop()
    rig.releases.ready.clear()  # alguém apagou o .venv da worktree viva
    again = rig.supervisor()
    await again.boot()
    assert rig.releases.placed[-1] == ("a", OLD)
    assert rig.steps()[-2:] == ["preparou", "subiu"]


async def test_sem_rede_nada_muda(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.offline = True
    assert await supervisor.turn() == "sem_origem"
    assert len(rig.stacks.started) == 1


async def test_um_commit_que_nao_prepara_e_recusado(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    rig.releases.broken.add(NEW)
    assert await supervisor.turn() == "recusou:preparar"
    assert len(rig.stacks.started) == 1


async def test_so_o_commit_com_o_ci_verde_vai_ao_ar(rig: Rig) -> None:
    """A parte 5 do M25: o `49fb87e` foi ao ar com o CI vermelho. O que ainda roda espera; o
    vermelho também, porque o CI pode rodar de novo; o verde troca."""
    rig.ci = {}
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    assert await supervisor.turn() == "esperando_ci"  # nenhuma verificação ainda
    rig.ci[NEW] = "pending"
    assert await supervisor.turn() == "esperando_ci"
    rig.ci[NEW] = "failure"
    assert await supervisor.turn() == "ci_vermelho"
    assert await supervisor.turn() == "ci_vermelho"
    assert len(rig.stacks.started) == 1  # nada subiu, nem a fumaça
    assert NEW not in State.load(rig.home / "estado.json").rejected
    rig.ci[NEW] = "success"  # o CI rodou de novo e passou
    assert await supervisor.turn() == "trocou"
    steps = rig.steps()
    assert steps.count("esperando_ci") == 1  # uma linha por estado, sem repetir a cada volta
    assert steps.count("ci_vermelho") == 1
    rig.releases.head = "fora-do-ar"
    assert await supervisor.turn() == "sem_ci"


async def test_a_borda_que_cai_sobe_sozinha_e_fica_fora_na_terceira_queda(rig: Rig) -> None:
    """ADR-0100: a central do telefone que cai sobe de novo sozinha, sem derrubar o escritório; na
    terceira queda em 10 minutos, fica fora até a próxima pilha, com o alerta nas telas e a linha
    no diário que a central (ou o que sobrar dela) lê para o alarme."""
    supervisor = rig.supervisor()
    await supervisor.boot()
    (running,) = rig.stacks.started
    running.falling.add("phone")
    for _ in range(4):
        rig.clock.now += 60
        assert await supervisor.turn() == "em_dia"
    assert len(rig.stacks.started) == 1  # o escritório não reiniciou
    assert not running.stopped
    assert running.restarted == ["phone", "phone"]
    assert running.dropped == ["phone"]
    ((key, text),) = running.alerts
    assert key == "servico:phone"
    assert text is not None
    assert text.startswith("A central do telefone caiu 3 vezes em 10 minutos")
    assert rig.steps() == ["instalou", "subiu", "servico_caiu", "servico_caiu", "servico_fora"]
    fora = Journal(rig.home / "versoes" / "supervisor.jsonl", lambda: datetime.now(UTC)).entries()
    assert fora[-1]["service"] == "phone"
    assert fora[-1]["falls"] == 3


async def test_as_quedas_espacadas_da_borda_nunca_a_deixam_fora(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    (running,) = rig.stacks.started
    running.falling.add("mind-kenji_escritorio")
    for _ in range(5):
        rig.clock.now += 400  # mais que meia janela: nunca três na mesma janela de 10 minutos
        await supervisor.turn()
    assert running.restarted == ["mind-kenji_escritorio"] * 5
    assert running.dropped == []


async def test_o_nucleo_que_cai_reinicia_o_escritorio_mesmo_com_a_borda_caida(rig: Rig) -> None:
    """O kernel é do núcleo: o escritório sobe de novo inteiro, como antes da ADR-0100, e a
    contagem das quedas da borda começa de novo na pilha nova."""
    supervisor = rig.supervisor()
    await supervisor.boot()
    (first,) = rig.stacks.started
    first.falling.add("phone")
    first.behavior = "dies"
    rig.clock.now += 60
    assert await supervisor.turn() == "reiniciou"
    assert first.stopped
    assert first.restarted == []
    assert len(rig.stacks.started) == 2
    assert rig.steps()[-1] == "caiu"


DOCKER = Missing(
    "docker", "O motor do Docker não responde.", "O motor do Docker voltou.", engine=True
)
TOKEN = Missing("TELEGRAM_BOT_TOKEN", "Falta o token.", "O token voltou.", light=True)


def _entries(rig: Rig) -> list[dict[str, Any]]:
    return Journal(rig.home / "versoes" / "supervisor.jsonl", lambda: datetime.now(UTC)).entries()


async def test_o_que_falta_vira_alerta_e_linha_no_diario_e_o_que_volta_tambem(rig: Rig) -> None:
    """ADR-0100, decisão 3: o escritório sobe e avisa. O texto vai na linha do diário, que a
    central manda ao telefone; a falta leve vai marcada, e a central não a manda."""
    rig.stacks.machine.missing = [TOKEN]
    supervisor = rig.supervisor()
    await supervisor.boot()
    (running,) = rig.stacks.started
    assert await supervisor.turn() == "em_dia"
    assert running.alerts == [("falta:TELEGRAM_BOT_TOKEN", "Falta o token.")]
    assert await supervisor.turn() == "em_dia"  # a mesma falta não avisa de novo
    assert rig.steps() == ["instalou", "subiu", "faltou"]
    assert _entries(rig)[-1] | {"at": ""} == {
        "at": "",
        "step": "faltou",
        "commit": OLD,
        "what": "TELEGRAM_BOT_TOKEN",
        "text": "Falta o token.",
        "light": True,
    }
    rig.stacks.machine.missing = []
    await supervisor.turn()
    assert running.alerts[-1] == ("falta:TELEGRAM_BOT_TOKEN", None)
    assert rig.steps()[-1] == "voltou_a_ter"
    assert _entries(rig)[-1]["text"] == "O token voltou."


async def test_o_motor_parado_e_ligado_uma_vez_e_a_volta_avisa(rig: Rig) -> None:
    """ADR-0100, decisão 4: o supervisor liga o Colima uma vez; o alerta da falta sai antes, e o
    da volta logo depois. Se o motor cair de novo, ele não tenta mais até reiniciar."""
    rig.stacks.machine.missing = [DOCKER]
    supervisor = rig.supervisor()
    await supervisor.boot()
    (running,) = rig.stacks.started
    await supervisor.turn()
    assert rig.stacks.machine.engine_calls == 1
    assert rig.steps()[-3:] == ["faltou", "ligou_o_motor", "voltou_a_ter"]
    assert running.alerts == [
        ("falta:docker", "O motor do Docker não responde."),
        ("falta:docker", None),
    ]
    rig.stacks.machine.missing = [DOCKER]
    await supervisor.turn()
    await supervisor.turn()
    assert rig.stacks.machine.engine_calls == 1
    assert rig.steps()[-1] == "faltou"


async def test_o_motor_que_nao_liga_fica_no_alerta(rig: Rig) -> None:
    rig.stacks.machine.missing = [DOCKER]
    rig.stacks.machine.engine_fixes = False
    supervisor = rig.supervisor()
    await supervisor.boot()
    await supervisor.turn()
    assert rig.steps()[-2:] == ["faltou", "ligou_o_motor"]
    assert _entries(rig)[-1]["ok"] is False


async def test_a_pilha_nova_recebe_de_novo_os_alertas_do_que_falta(rig: Rig) -> None:
    """O gateway novo de um reinício não sabe dos alertas: eles vão de novo, sem outra linha no
    diário (e sem outro alarme no telefone)."""
    rig.stacks.machine.missing = [TOKEN]
    supervisor = rig.supervisor()
    await supervisor.boot()
    (first,) = rig.stacks.started
    await supervisor.turn()
    first.behavior = "dies"
    rig.clock.now += 60
    assert await supervisor.turn() == "reiniciou"
    second = rig.stacks.started[-1]
    await supervisor.turn()
    assert second.alerts == [("falta:TELEGRAM_BOT_TOKEN", "Falta o token.")]
    assert rig.steps().count("faltou") == 1


async def test_a_receita_que_nao_diz_do_que_precisa_vira_uma_linha_e_o_escritorio_segue(
    rig: Rig,
) -> None:
    rig.stacks.machine.broken = "a receita não disse do que a versão precisa: KeyError"
    supervisor = rig.supervisor()
    await supervisor.boot()
    assert await supervisor.turn() == "em_dia"
    assert await supervisor.turn() == "em_dia"
    assert rig.steps() == ["instalou", "subiu", "sem_conferencia"]


async def test_a_pilha_com_a_receita_embutida_deixa_uma_linha_no_diario(rig: Rig) -> None:
    """A versão sem a receita (as de antes da ADR-0100) sobe pela do supervisor, com uma linha no
    diário por pilha."""
    supervisor = rig.supervisor()
    await supervisor.boot()
    (running,) = rig.stacks.started
    running.embedded_recipe = True
    await supervisor.turn()
    await supervisor.turn()
    assert rig.steps() == ["instalou", "subiu", "receita_embutida"]


# ---------------------------------------------------------------- o plano do M32, §4


async def test_com_as_mentes_pausaveis_a_troca_pede_a_pausa_e_nao_espera_o_limite(rig: Rig) -> None:
    rig.stacks.behavior[OLD] = "busy:99999"
    rig.stacks.pausable = ("mind-tiago_escritorio",)
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    assert await supervisor.turn() == "trocou"
    old = rig.stacks.started[0]
    assert old.paused == 1
    assert rig.clock.now < 300  # a sessão fechou no próximo passo: nada dos 600 s do limite
    assert "pediu_a_pausa" in rig.steps()
    assert "espera_estourou" not in rig.steps()
    assert "o dev pausa a sessão na oficina, com a nota" in old.notices[0]["text"]


async def test_sem_mente_pausavel_a_troca_espera_como_antes(rig: Rig) -> None:
    rig.stacks.behavior[OLD] = "busy:90"
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    assert await supervisor.turn() == "trocou"
    assert "pediu_a_pausa" not in rig.steps()
    assert "quando o dev terminar a sessão" in rig.stacks.started[0].notices[0]["text"]


async def test_o_laco_vigia_a_pilha_durante_a_espera_e_cancela_a_troca_ao_parar(
    rig: Rig,
) -> None:
    rig.stacks.behavior[OLD] = "busy:99999"
    rig.stacks.falling = {"phone"}  # a central cai a cada volta, durante a espera do dev
    settings = Settings(poll_seconds=0.01, busy_wait_seconds=600, busy_every=15)
    first = rig.supervisor()  # a primeira subida instala o OLD
    await first.boot()
    await first.stop()
    supervisor = rig.supervisor(settings, real=True)
    rig.releases.head = NEW
    stop = asyncio.Event()
    asyncio.get_running_loop().call_later(0.1, stop.set)
    await supervisor.run(stop)
    steps = rig.steps()
    # A primeira queda vem da volta; as outras, do laço, enquanto a volta espera o dev.
    assert steps.count("servico_caiu") == 2
    assert "servico_fora" in steps
    assert "troca_cancelada" in steps
    assert "troca" not in steps
    old = rig.stacks.started[-1]
    assert old.stopped
    assert old.dropped == ["phone"]
    assert State.load(rig.home / "estado.json").commit == OLD


async def test_na_troca_o_laco_nao_mexe_e_a_parada_espera(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    supervisor._updating = supervisor._swapping = True  # pyright: ignore[reportPrivateUsage]
    supervisor.running.falling = {"phone"}  # pyright: ignore[reportOptionalMemberAccess, reportAttributeAccessIssue]
    assert await supervisor.watch() == "trocando"
    assert "servico_caiu" not in rig.steps()
    finished = asyncio.Event()

    async def swap() -> str:
        await asyncio.sleep(0.01)
        finished.set()
        return "trocou"

    current = asyncio.create_task(swap())
    await supervisor._interrupt(current)  # pyright: ignore[reportPrivateUsage]
    assert finished.is_set()
    assert not current.cancelled()
    assert "parada_espera_a_troca" in rig.steps()


async def test_o_sono_do_mac_vai_ao_diario_e_as_telas_e_o_aviso_sai_sozinho(rig: Rig) -> None:
    supervisor = rig.supervisor()
    await supervisor.boot()
    assert await supervisor.turn() == "em_dia"
    rig.clock.now += 60
    rig.clock.slept += 60  # um minuto a mais na parede: um atraso, não um sono
    await supervisor.turn()
    assert "dormiu" not in rig.steps()
    rig.clock.now += 60
    rig.clock.slept += 1800  # a tampa fechada por meia hora
    await supervisor.turn()
    assert rig.steps()[-2:] == ["dormiu", "acordou"]
    journal = Journal(rig.home / "versoes" / "supervisor.jsonl", lambda: datetime.now(UTC))
    assert journal.entries()[-1]["minutes"] == 30
    running = rig.stacks.started[0]
    key, text = running.alerts[-1]
    assert key == "sono"
    assert text is not None
    assert text.startswith("O Mac dormiu das ")
    assert "(uns 30 minutos)" in text
    rig.clock.now += 601
    await supervisor.turn()
    assert running.alerts[-1] == ("sono", None)


async def test_a_troca_espera_a_homologacao_que_esta_andando(rig: Rig) -> None:
    """O M35 (ADR-0106): o contêiner da homologação e a fumaça da versão nova não andam juntos."""

    class Busy(Homologator):
        left = 2

        def __init__(self) -> None:
            self.closed = False

        @property
        def busy(self) -> bool:
            return self.left > 0

        async def turn(self, office: object) -> None:
            self.left -= 1

        async def close(self) -> None:
            self.closed = True

    busy = Busy()
    rig.homologator = busy
    supervisor = rig.supervisor()
    await supervisor.boot()
    rig.releases.head = NEW
    assert await supervisor.turn() == "homologando"
    assert await supervisor.turn() == "trocou"
    await supervisor.stop()
    assert busy.closed
