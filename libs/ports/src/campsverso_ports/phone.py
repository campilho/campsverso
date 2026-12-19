"""A porta do telefone (o M29, ADR-0098): a linha entre o escritório e o celular do usuário.

Quem a usa é a central (`services/phone`), um processo nosso; o modelo nunca a vê. A central manda
as mãos levantadas e os alarmes e lê o que o usuário responde. O Telegram é o primeiro adaptador; o
e-mail e o WhatsApp vêm depois, atrás da mesma porta (decisão 2 do plano).

**A linha não decide nada.** Ela manda o que lhe dão e devolve o que chegou, de qualquer conversa:
quem confere o `chat_id` pareado, as cotas, o fusível e o horário é a central.

**O livro da linha** (`PhoneLedger`) é o que a central guarda entre uma subida e outra: o `chat_id`
pareado, o próximo `update_id` a ler, cada mensagem, com o estado dela, e as marcas (o fusível, a
linha quieta, os alarmes que já avisaram). É ele que faz cada mensagem sair no máximo uma vez e
cada resposta ser lida uma vez só (as travas 6 do plano, §4).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal, Protocol

# O tamanho de uma mensagem e do dado de um botão, os do Telegram (a Bot API).
PHONE_TEXT_MAX = 4096
PHONE_DATA_MAX = 64
PHONE_CAPTION_MAX = 1024  # o texto embaixo de uma foto

type UpdateKind = Literal["text", "button", "other"]
type OutgoingKind = Literal["hand", "alarm", "reply"]
type OutgoingState = Literal["queued", "sent", "failed", "canceled"]


class PhoneError(Exception):
    """A linha recusou ou não respondeu. Com `retry_after`, ela pediu para esperar (em segundos).
    Com `offline`, a linha não foi alcançada (a rede ou o servidor dela fora do ar): a mensagem
    espera a rede voltar, em vez de gastar as tentativas (o plano do M32, §3)."""

    def __init__(
        self, message: str, retry_after: float | None = None, *, offline: bool = False
    ) -> None:
        super().__init__(message)
        self.retry_after = retry_after
        self.offline = offline


@dataclass(frozen=True, slots=True)
class PhoneButton:
    """Um botão embaixo da mensagem: o texto e o que volta quando o usuário toca nele."""

    label: str
    data: str  # até PHONE_DATA_MAX bytes


@dataclass(frozen=True, slots=True)
class PhoneMessage:
    """Uma mensagem a mandar: a conversa, o texto, os botões (um por linha), a mensagem citada e o
    caminho de uma foto, que vai com o texto embaixo e sem tocar o celular (a homologação, o M35).
    Sem o arquivo da foto, vai só o texto."""

    chat_id: int
    text: str
    buttons: tuple[PhoneButton, ...] = ()
    reply_to: int | None = None
    photo: str | None = None


@dataclass(frozen=True, slots=True)
class PhoneUpdate:
    """O que chegou à linha: um texto, um toque num botão, ou outra coisa (uma foto, uma edição),
    que só avança a leitura.

    - `reply_to`: a mensagem que o texto citou (a resposta a uma pergunta, citando-a);
    - `message_id`: a mensagem do texto, ou a do botão tocado;
    - `button_id`: o toque, para a linha o confirmar (`answer_button`);
    - `from_bot`: quem mandou é um bot (um bot não ouve outro, mas a central confere).
    """

    update_id: int
    chat_id: int | None
    kind: UpdateKind
    text: str = ""
    data: str = ""
    reply_to: int | None = None
    message_id: int | None = None
    button_id: str | None = None
    from_bot: bool = False


class PhonePort(Protocol):
    async def send(self, message: PhoneMessage) -> int:
        """Manda e devolve o id da mensagem na linha."""
        ...

    async def updates(self, offset: int | None, wait_seconds: int) -> Sequence[PhoneUpdate]:
        """O que chegou a partir do `update_id` `offset`, esperando até `wait_seconds` quando não
        há nada. Pedir a partir de um `offset` confirma à linha tudo o que veio antes dele."""
        ...

    async def answer_button(self, button_id: str, text: str | None = None) -> None:
        """Confirma o toque num botão (o celular para de girar), com um aviso curto, se houver."""
        ...

    async def close(self, chat_id: int, message_id: int, text: str) -> None:
        """Reescreve uma mensagem com `text` e sem os botões: a pergunta respondida ou vencida,
        com o fim dela (o M29, o passo 7b). É uma edição, e não uma mensagem nova."""
        ...


@dataclass(frozen=True, slots=True)
class OutgoingRow:
    """Uma mensagem da central, do momento em que entra na fila ao fim.

    `key` é o que a faz única (a mão `mao-004`, o alarme `teto:2026-12-05`): a mesma chave nunca
    entra duas vezes, e uma subida depois de uma queda não manda de novo."""

    key: str
    kind: OutgoingKind
    chat_id: int
    text: str
    buttons: tuple[PhoneButton, ...]
    created_at: datetime
    hand_id: str | None = None
    state: OutgoingState = "queued"
    attempts: int = 0
    phone_id: int | None = None  # o id na linha, depois de mandada
    sent_at: datetime | None = None
    photo: str | None = None  # o caminho da foto que vai com o texto


class PhoneLedger(Protocol):
    def paired(self) -> int | None:
        """O `chat_id` pareado, ou nada antes do pareamento."""
        ...

    def pair(self, chat_id: int) -> None:
        """Guarda a conversa pareada; um pareamento novo troca a anterior."""
        ...

    def offset(self) -> int | None:
        """O próximo `update_id` a ler, ou nada na primeira subida."""
        ...

    def advance(self, update_id: int) -> None:
        """Marca o `update_id` como lido, antes de a central agir sobre ele: numa subida depois de
        uma queda, ele não é lido de novo. Nunca anda para trás."""
        ...

    def blown(self) -> datetime | None:
        """Quando o fusível da linha abriu, se aberto: ele segue aberto depois de uma subida."""
        ...

    def blow(self, at: datetime | None) -> None:
        """Guarda a hora em que o fusível abriu, ou nada quando o `/religar` o fecha."""
        ...

    def mark(self, name: str) -> datetime | None:
        """Uma marca da central, com uma hora: até quando a linha fica quieta (`quieto`), o alarme
        que já avisou (`visto:teto:dia:12:20.0`), até onde ela leu o diário do supervisor."""
        ...

    def set_mark(self, name: str, at: datetime | None) -> None:
        """Grava a marca com a hora, ou a tira (`None`)."""
        ...

    def enqueue(self, row: OutgoingRow) -> bool:
        """Põe a mensagem na fila; falso se a chave já existe (nada muda)."""
        ...

    def queued(self) -> Sequence[OutgoingRow]:
        """As mensagens na fila, da mais antiga para a mais nova."""
        ...

    def attempt(self, key: str) -> int:
        """Conta uma tentativa de mandar, antes de mandar; devolve quantas já foram."""
        ...

    def mark_sent(self, key: str, phone_id: int, at: datetime) -> None: ...

    def mark_failed(self, key: str) -> None: ...

    def row(self, key: str) -> OutgoingRow | None:
        """A mensagem desta chave, em qualquer estado; nada se ela nunca entrou na fila."""
        ...

    def cancel(self, key: str) -> bool:
        """Tira da fila a mensagem que ainda não saiu (a mão respondida na tela antes da hora);
        falso se ela não está na fila."""
        ...

    def by_phone_id(self, phone_id: int) -> OutgoingRow | None:
        """A mensagem mandada com este id na linha: a pergunta que o usuário citou ao responder."""
        ...

    def sent_since(self, since: datetime) -> Sequence[OutgoingRow]:
        """As mensagens mandadas desde `since`, para as cotas e o fusível depois de uma subida."""
        ...


class PhoneCheck(Protocol):
    """A régua da mensagem antes de ela entrar na fila (o plano do M29, §3): o robô `telefone` da
    versão do `main`, e não o veredito que vem do computador do dev. Devolve nada quando a mensagem
    pode sair, ou o motivo da recusa, sem o texto dela."""

    async def check(
        self, dev: str, ticket: int, text: str, options: Sequence[str]
    ) -> str | None: ...


class SummaryError(Exception):
    """O robô `resumo` não deu o texto do dia: o motivo, curto, sem os fatos."""


class DaySummary(Protocol):
    """O resumo de um dia do escritório (o M29, a criação do marco): o robô `resumo` da versão do
    `main`, rodado com o arquivo dos fatos do dia. A central o manda às 18:00 dos dias de
    expediente e no `/resumo`. Levanta `SummaryError` quando o robô falha."""

    async def summary(self, day: date) -> str: ...
