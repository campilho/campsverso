"""Porta do acervo (o M36, ADR-0107): o que a organização sabe, com a ficha e a origem de tudo.

Um item é um documento, um registro, uma regra da casa ou a memória de um dev. Os três primeiros
entram como proposta e só viram acervo quando um humano aprova; quem diz se a pessoa pode aprovar é
o serviço, e não a porta. O que cada um lê é decidido na busca (`Reader`), antes de qualquer modelo:
o trecho que a pessoa não pode ver nunca sai daqui (o princípio 5).

A porta não conhece o modelo, o NATS nem o cartucho. O relógio é de quem chama: cada mudança recebe
a hora (`at`), em texto ISO 8601.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Protocol

# `memory` é o que um dev aprendeu, montado dos fatos: não passa pela Revisão, e só o proprietário e
# o operador a leem.
type ItemKind = Literal["document", "record", "rule", "memory"]
# `proposed` espera a revisão; `held`, também, e retido: uma regra achou um dado sensível, e ele não
# vai a modelo nenhum até alguém liberar. `discarding` espera os 7 dias do descarte.
type ItemStatus = Literal["proposed", "held", "approved", "rejected", "archived", "discarding"]


class KnowledgeError(Exception):
    """O pedido não vale: o item não existe, ou a mudança não cabe na situação dele."""


@dataclass(frozen=True, slots=True)
class Reader:
    """Quem lê, e o que ele pode ver. O padrão é o menos que existe."""

    who: str
    reserved: bool = False  # os itens reservados
    memories: bool = False  # as memórias dos devs
    pending: bool = False  # o que espera a revisão, além do que ele mesmo propôs


@dataclass(frozen=True, slots=True)
class Origin:
    """De onde um item veio."""

    by: str  # quem trouxe
    at: str
    source: str = ""  # o arquivo, a conversa ou o caminho no repositório
    commit: str | None = None  # só nos documentos do repositório
    approved_by: str | None = None
    approved_at: str | None = None


@dataclass(frozen=True, slots=True)
class Section:
    """Um pedaço do texto de um item, como a leitura o separou."""

    place: str  # o título da seção, a página ou a aba
    text: str


@dataclass(frozen=True, slots=True)
class Draft:
    """O que entra: a ficha proposta e o texto."""

    title: str
    kind: ItemKind
    origin: Origin
    sections: tuple[Section, ...] = ()
    summary: str = ""
    project: str | None = None
    valid_until: str | None = None  # AAAA-MM-DD
    replaces: str | None = None  # o id do item que este substitui, quando for aprovado
    reserved: bool = False
    restricted: bool = False  # "nunca sai": só o título aparece numa resposta
    held: tuple[str, ...] = ()  # por que ficou retido
    sha256: str | None = None  # o original, guardado pelo hash
    filename: str | None = None
    size: int = 0


@dataclass(frozen=True, slots=True)
class Item:
    item_id: str
    title: str
    kind: ItemKind
    status: ItemStatus
    origin: Origin
    summary: str = ""
    project: str | None = None
    valid_until: str | None = None
    replaces: str | None = None
    replaced_by: str | None = None
    reserved: bool = False
    restricted: bool = False
    held: tuple[str, ...] = ()
    sha256: str | None = None
    filename: str | None = None
    size: int = 0
    discard_at: str | None = None  # quando o descarte pedido acontece


@dataclass(frozen=True, slots=True)
class Excerpt:
    """Um trecho achado pela busca. O de um item `restricted` vem sem o texto."""

    excerpt_id: int
    item_id: str
    title: str
    kind: ItemKind
    place: str
    text: str
    approved_at: str | None = None
    restricted: bool = False


@dataclass(frozen=True, slots=True)
class Found:
    excerpts: tuple[Excerpt, ...]
    hidden: int = 0  # quantos itens casaram e quem pergunta não pode ver


@dataclass(frozen=True, slots=True)
class LogEntry:
    """Uma linha do registro da organização: quem fez o quê, e quando."""

    entry_id: int
    at: str
    who: str
    action: str
    item_id: str | None = None
    detail: str = ""


type AnswerState = Literal["pending", "answered", "not_found", "failed", "capped"]


@dataclass(frozen=True, slots=True)
class AnswerPart:
    """Um pedaço da resposta, com as fontes dele: a posição de cada uma em `sources`, desde 1."""

    text: str
    sources: tuple[int, ...] = ()


@dataclass(frozen=True, slots=True)
class Answer:
    """Uma pergunta ao FOS 9000 e, quando pronta, a resposta."""

    question_id: str
    who: str
    text: str  # a pergunta
    at: str
    state: AnswerState
    parts: tuple[AnswerPart, ...] = ()
    sources: tuple[Excerpt, ...] = ()
    hidden: int = 0  # quantos itens casaram e quem perguntou não podia ver
    conflict: bool = False  # duas fontes discordam
    usd: float = 0.0
    model: str = ""
    why: str = ""


class UnreadableDocumentError(Exception):
    """O arquivo não se lê; a mensagem é para a pessoa que o trouxe."""


class DocumentReader(Protocol):
    def read(self, path: Path, filename: str) -> tuple[Section, ...]:
        """O texto do arquivo, em seções; vazio quando ele é uma imagem, ou um PDF só de imagens."""
        ...


class KnowledgePort(Protocol):
    def propose(self, draft: Draft) -> Item: ...

    def approve(self, item_id: str, who: str, at: str) -> Item:
        """Aprova um item proposto; o que ele substitui vai para o arquivo."""
        ...

    def release(self, item_id: str, who: str, at: str) -> Item:
        """Libera um item retido: ele volta a esperar a revisão comum."""
        ...

    def reject(self, item_id: str, who: str, at: str, reason: str = "") -> Item: ...

    def archive(self, item_id: str, who: str, at: str) -> Item: ...

    def restore(self, item_id: str, who: str, at: str) -> Item:
        """Traz de volta o arquivado ou o recusado, ou desiste do descarte."""
        ...

    def discard(self, item_id: str, who: str, at: str, when: str) -> Item:
        """Marca o item para sumir em `when`; até lá, `restore` desfaz."""
        ...

    def purge(self, at: str) -> list[Item]:
        """Apaga o que passou da hora do descarte e devolve o que apagou."""
        ...

    def amend(
        self,
        item_id: str,
        who: str,
        at: str,
        *,
        title: str | None = None,
        summary: str | None = None,
        project: str | None = None,
        valid_until: str | None = None,
        reserved: bool | None = None,
        restricted: bool | None = None,
    ) -> Item:
        """Muda a ficha; o texto do item não muda (um texto novo é outro item)."""
        ...

    def item(self, item_id: str, reader: Reader) -> Item | None: ...

    def items(
        self,
        reader: Reader,
        *,
        statuses: Sequence[ItemStatus] = ("approved",),
        kind: ItemKind | None = None,
        project: str | None = None,
        text: str = "",
        limit: int = 200,
    ) -> list[Item]: ...

    def search(self, text: str, reader: Reader, *, today: str, limit: int = 8) -> Found:
        """Os trechos aprovados que casam com as palavras, do melhor para o pior."""
        ...

    def excerpt(self, excerpt_id: int, reader: Reader) -> Excerpt | None: ...

    def sections(self, item_id: str, reader: Reader) -> list[Section]: ...

    def rules(self, today: str) -> list[Item]:
        """As regras da casa que valem hoje, da mais antiga para a mais nova."""
        ...

    def sync_repository(self, drafts: Sequence[Draft], who: str, at: str) -> int:
        """Deixa os itens do repositório iguais aos dados, já aprovados (a decisão 4), e arquiva os
        que saíram. Devolve quantos mudaram."""
        ...

    def sync_memories(self, drafts: Sequence[Draft], at: str) -> int:
        """Deixa as memórias iguais às dadas, sem guardar a versão antiga: a história delas está no
        arquivo dos fatos. Devolve quantas mudaram."""
        ...

    def sync_minutes(self, drafts: Sequence[Draft], at: str) -> int:
        """Põe na Revisão as atas que ainda não passaram por ela, pela origem de cada uma. A
        recusada e a descartada não voltam. Devolve quantas entraram."""
        ...

    def note(self, who: str, at: str, action: str, item_id: str | None, detail: str) -> None: ...

    def log(self, *, limit: int = 100, before: int | None = None) -> list[LogEntry]: ...

    def keep_answer(self, answer: Answer) -> None:
        """Guarda a pergunta, e depois a resposta no lugar dela."""
        ...

    def answer(self, question_id: str, who: str) -> Answer | None:
        """Uma pergunta de quem pede; a dos outros não existe para ele."""
        ...

    def answers(self, who: str, *, limit: int = 30) -> list[Answer]: ...

    def asked(self, month: str) -> int:
        """Quantas perguntas o mês (AAAA-MM) teve."""
        ...

    def drop_pending(self, why: str) -> int:
        """Encerra como falhas as perguntas que ficaram sem resposta."""
        ...

    def spend(self, month: str, usd: float) -> float:
        """Soma `usd` ao mês (AAAA-MM) e devolve o total dele."""
        ...

    def close(self) -> None: ...
