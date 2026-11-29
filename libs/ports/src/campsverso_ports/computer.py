"""A porta do computador (ADR-0096, decisão 3): a máquina só do dev, isolada e persistente.

O computador é um lugar fechado onde o dev trabalha: o repositório, as ferramentas da receita e as
sessões dos harnesses moram nele. Quem está no Mac só faz cinco coisas:
- **liga** e **desliga** o computador;
- **lê o estado** dele;
- **roda um comando** lá dentro e lê a saída, com um limite de tempo;
- **monta a linha de comando** que abre um processo longo lá dentro (a sessão de um harness), para
  quem precisa ler a saída dele linha a linha.

Escrever um arquivo é rodar um comando com o conteúdo na entrada padrão: nada do Mac é montado no
computador, e o Mac nunca roda o `git` num repositório de lá (um `.git/config` plantado rodaria
comandos de quem o lê). Os caminhos são os de dentro (`PurePosixPath`), e não os do Mac.

O adaptador do Docker (`computer_docker.py`) põe o computador num contêiner sem privilégios, numa
rede sem internet; o falso (`computer_fake.py`) roda os comandos numa pasta local, para os testes.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Literal, Protocol

# Os estados que a tela mostra (o fato `workshop.computer.changed.v1`): o computador parado, ligado
# sem ninguém, ou com um harness ou um robô rodando nele.
type ComputerState = Literal["desligado", "ligado", "trabalhando"]
COMPUTER_STATES: tuple[ComputerState, ...] = ("desligado", "ligado", "trabalhando")


@dataclass(frozen=True, slots=True)
class Ran:
    """O que um comando devolveu: o código de saída (-1 quando passou do tempo e foi parado) e a
    saída, com a de erro junto."""

    code: int
    output: str

    @property
    def ok(self) -> bool:
        return self.code == 0


class ComputerError(Exception):
    """O computador não ligou, não respondeu ou recusou o comando."""


class Computer(Protocol):
    """O computador de um dev num mundo."""

    @property
    def name(self) -> str:
        """O nome estável do computador, que aparece na tela e nos logs."""
        ...

    @property
    def home(self) -> PurePosixPath:
        """A casa do dev, lá dentro: o único lugar que guarda arquivos entre um dia e outro."""
        ...

    @property
    def gate_port(self) -> int:
        """A porta fixa da porta das mãos deste dev no Mac, para onde a porteira repassa; 0 quando
        a porta das mãos escolhe uma (o computador falso)."""
        ...

    @property
    def gate_url(self) -> str:
        """O endereço da porta das mãos visto de dentro; vazio quando é o mesmo do Mac."""
        ...

    async def start(self) -> None:
        """Liga o computador e o que ele precisa (a rede, a porteira); se já ligado, nada muda."""
        ...

    async def stop(self) -> None:
        """Desliga o computador; a casa fica."""
        ...

    async def state(self) -> ComputerState:
        """Desligado ou ligado (o "trabalhando" é de quem roda as sessões)."""
        ...

    async def run(
        self,
        argv: Sequence[str],
        *,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
        stdin: bytes | None = None,
        timeout: float | None = None,
    ) -> Ran:
        """Roda um comando lá dentro, com um ambiente do zero (só o que vier em `env`, mais o
        `PATH` e a casa do computador), e espera o fim, até `timeout`."""
        ...

    def command(
        self,
        argv: Sequence[str],
        *,
        workdir: PurePosixPath | None = None,
        env: Mapping[str, str] | None = None,
    ) -> list[str]:
        """A linha de comando, no Mac, que abre `argv` lá dentro com a entrada e a saída ligadas a
        quem a roda: a sessão de um harness, lida linha a linha."""
        ...

    async def reap(self) -> None:
        """Encerra o que ficou rodando lá dentro depois de uma sessão (parar o processo no Mac não
        para o de dentro), menos o próprio computador."""
        ...


class ComputerPort(Protocol):
    def computer(self, worldid: str, dev: str) -> Computer:
        """O computador do dev no mundo; criado na primeira vez que liga."""
        ...
