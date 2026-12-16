"""A mente do gênero office (ADR-0080): só dados. As notas do escritório dizem o que um dev
recém-chegado saberia (o quadro, o expediente, a oficina e as regras dela); as ferramentas da
oficina estão no formato da Messages API; há as instruções da sessão de trabalho (as do nosso
harness e as das mãos de fora, ADR-0089) e da conversa; e o perfil da memória, com a revisão da
manhã (o plano do M24, §2.2 e §2.3). O cenário põe o cartão por cima. A mente do gerente (o M29,
o passo 8) é outra: só a mesa da mão levantada, com as duas ferramentas e como usá-las."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import yaml

from campsverso_mind import MemoryProfile, Mind, load_profile

DATA = Path(__file__).parent / "data"
NOTES = DATA / "escritorio.md"
WORKSHOP = DATA / "oficina.yaml"
SESSION = DATA / "sessao.md"
HANDS_SESSION = DATA / "sessao-maos.md"
CHAT = DATA / "conversa.md"
MEMORY = DATA / "memoria.yaml"
MANAGER_DESK = DATA / "gerente.yaml"
MANAGER_SESSION = DATA / "gerente-sessao.md"  # as instruções da sessão do gerente (ADR-0105)


def workshop_tools() -> list[dict[str, Any]]:
    """As oito ferramentas da oficina, prontas para o pedido ao modelo."""
    doc = cast(Mapping[str, Any], yaml.safe_load(WORKSHOP.read_text(encoding="utf-8")))
    return [dict(t) for t in cast(Sequence[Mapping[str, Any]], doc["tools"])]


def robot_tool() -> dict[str, Any] | None:
    """A ferramenta da bancada, que a mente oferece quando há robô (o plano do M24, §4)."""
    doc = cast(Mapping[str, Any], yaml.safe_load(WORKSHOP.read_text(encoding="utf-8")))
    raw = cast(Mapping[str, Any] | None, doc.get("robot_tool"))
    return None if raw is None else dict(raw)


def hand_tool() -> dict[str, Any] | None:
    """A ferramenta da mão levantada (o plano do M29, §2), no nosso harness."""
    doc = cast(Mapping[str, Any], yaml.safe_load(WORKSHOP.read_text(encoding="utf-8")))
    raw = cast(Mapping[str, Any] | None, doc.get("hand_tool"))
    return None if raw is None else dict(raw)


def pause_tool() -> dict[str, Any] | None:
    """A ferramenta da pausa com a nota de passagem (o plano do M32, §1), no nosso harness."""
    doc = cast(Mapping[str, Any], yaml.safe_load(WORKSHOP.read_text(encoding="utf-8")))
    raw = cast(Mapping[str, Any] | None, doc.get("pause_tool"))
    return None if raw is None else dict(raw)


def reflect_tool() -> dict[str, Any] | None:
    """A ferramenta da reflexão do pedido travado (o plano do M32, §2)."""
    doc = cast(Mapping[str, Any], yaml.safe_load(WORKSHOP.read_text(encoding="utf-8")))
    raw = cast(Mapping[str, Any] | None, doc.get("reflect_tool"))
    return None if raw is None else dict(raw)


def session_instructions() -> str:
    return SESSION.read_text(encoding="utf-8")


def hands_session_instructions() -> str:
    """As instruções da sessão quando as mãos são de fora, como o Claude Code (ADR-0089): as
    ferramentas são as do harness, e a resposta final é a entrega."""
    return HANDS_SESSION.read_text(encoding="utf-8")


def chat_instructions() -> str:
    return CHAT.read_text(encoding="utf-8")


def memory_profile() -> MemoryProfile:
    """O que a memória guarda do dia de trabalho, e a revisão da manhã."""
    return load_profile(MEMORY)


def switchboard_tools() -> list[dict[str, Any]]:
    """As duas ferramentas do gerente de mente: responder a mão sozinho ou ligar."""
    doc = cast(Mapping[str, Any], yaml.safe_load(MANAGER_DESK.read_text(encoding="utf-8")))
    return [dict(t) for t in cast(Sequence[Mapping[str, Any]], doc["tools"])]


def manager() -> Mind:
    """A mente do gerente do gênero, sem cartão (o M29, o passo 8): a rotina é o telefonista, e o
    modelo só olha uma mão aberta que ninguém levou. Sem memória e sem ferramentas do mundo."""
    return Mind(
        "office",
        card="",
        notes="",
        tools=(),
        switchboard=tuple(switchboard_tools()),
        switchboard_session=MANAGER_SESSION.read_text(encoding="utf-8"),
    )


def mind() -> Mind:
    """A mente do gênero, sem cartão e sem ferramentas do mundo: a rotina anda pela sala, e a
    mente pensa na oficina e na conversa."""
    return Mind(
        "office",
        card="",
        notes=NOTES.read_text(encoding="utf-8"),
        tools=(),
        workshop=tuple(workshop_tools()),
        session=session_instructions(),
        hands_session=hands_session_instructions(),
        conversation=chat_instructions(),
        memory=memory_profile(),
        robot_tool=robot_tool(),
        hand_tool=hand_tool(),
        pause_tool=pause_tool(),
        reflect_tool=reflect_tool(),
    )


__all__ = [
    "CHAT",
    "DATA",
    "HANDS_SESSION",
    "MANAGER_DESK",
    "MANAGER_SESSION",
    "MEMORY",
    "NOTES",
    "SESSION",
    "WORKSHOP",
    "chat_instructions",
    "hand_tool",
    "hands_session_instructions",
    "manager",
    "memory_profile",
    "mind",
    "pause_tool",
    "reflect_tool",
    "robot_tool",
    "session_instructions",
    "switchboard_tools",
    "workshop_tools",
]
