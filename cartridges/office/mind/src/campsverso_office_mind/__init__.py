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
# O andar da decisão do gerente (o M35, ADR-0106, decisão 5).
MANAGER_DECISION = DATA / "gerente-decisao.yaml"
DECISION_SESSION = DATA / "gerente-decisao-sessao.md"
MEETINGS = DATA / "reuniao.yaml"  # a reunião e a especificação (o M37, ADR-0108)
FUNCTIONS = DATA / "funcoes.yaml"  # os papéis na equipe (o M34, ADR-0105, decisão 6)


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


def ask_tool() -> dict[str, Any] | None:
    """A ferramenta de perguntar ao FOS 9000 (o plano do M36, §5), no nosso harness."""
    doc = cast(Mapping[str, Any], yaml.safe_load(WORKSHOP.read_text(encoding="utf-8")))
    raw = cast(Mapping[str, Any] | None, doc.get("ask_tool"))
    return None if raw is None else dict(raw)


def reflect_tool() -> dict[str, Any] | None:
    """A ferramenta da reflexão do pedido travado (o plano do M32, §2)."""
    doc = cast(Mapping[str, Any], yaml.safe_load(WORKSHOP.read_text(encoding="utf-8")))
    raw = cast(Mapping[str, Any] | None, doc.get("reflect_tool"))
    return None if raw is None else dict(raw)


def function_catalog() -> dict[str, Mapping[str, Any]]:
    """O catálogo das funções do escritório: o nome e o texto de cada uma."""
    doc = cast(Mapping[str, Any], yaml.safe_load(FUNCTIONS.read_text(encoding="utf-8")))
    return {str(k): cast(Mapping[str, Any], v) for k, v in doc["functions"].items()}


def functions_text(functions: Sequence[str]) -> str:
    """O que as funções de uma pessoa somam às instruções da sessão, na ordem da ficha: um
    parágrafo por função com texto, depois de uma linha em branco. Uma função fora do catálogo é
    um erro da ficha."""
    catalog = function_catalog()
    unknown = [name for name in functions if name not in catalog]
    if unknown:
        raise ValueError(f"funções fora do catálogo: {unknown} (o catálogo: {sorted(catalog)})")
    texts = [str(catalog[name].get("text") or "").strip() for name in functions]
    return "".join(f"\n{text}\n" for text in texts if text)


def session_instructions(functions: Sequence[str] = ()) -> str:
    return SESSION.read_text(encoding="utf-8") + functions_text(functions)


def hands_session_instructions(functions: Sequence[str] = ()) -> str:
    """As instruções da sessão quando as mãos são de fora, como o Claude Code (ADR-0089): as
    ferramentas são as do harness, e a resposta final é a entrega."""
    return HANDS_SESSION.read_text(encoding="utf-8") + functions_text(functions)


def chat_instructions() -> str:
    return CHAT.read_text(encoding="utf-8")


def memory_profile() -> MemoryProfile:
    """O que a memória guarda do dia de trabalho, e a revisão da manhã."""
    return load_profile(MEMORY)


def switchboard_tools() -> list[dict[str, Any]]:
    """As ferramentas do gerente de mente: responder a mão sozinho ou ligar, e pausar o dev em laço
    ou deixá-lo seguir (o M34)."""
    doc = cast(Mapping[str, Any], yaml.safe_load(MANAGER_DESK.read_text(encoding="utf-8")))
    return [dict(t) for t in cast(Sequence[Mapping[str, Any]], doc["tools"])]


def decision_tools() -> list[dict[str, Any]]:
    """As ferramentas do andar da decisão (o M35): aceitar, devolver, dividir e perguntar."""
    doc = cast(Mapping[str, Any], yaml.safe_load(MANAGER_DECISION.read_text(encoding="utf-8")))
    return [dict(t) for t in cast(Sequence[Mapping[str, Any]], doc["tools"])]


def meetings() -> dict[str, Any]:
    """A reunião e a especificação (o M37): os itens, as instruções e as ferramentas."""
    return cast(dict[str, Any], yaml.safe_load(MEETINGS.read_text(encoding="utf-8")))


AUTHORITY = (("alone", "Sozinho"), ("phone", "Pelo telefone"), ("never", "Nunca"))


def authority_text(authority: Mapping[str, Any]) -> str:
    """A alçada da ficha (o M34, ADR-0105) como a mente a lê."""
    parts = ["## A sua alçada"]
    for key, label in AUTHORITY:
        items = cast(Sequence[Any], authority.get(key) or ())
        if items:
            parts.append(f"**{label}:**\n" + "\n".join(f"- {item}" for item in items))
    return "" if len(parts) == 1 else "\n\n".join(parts) + "\n"


def manager(authority: Mapping[str, Any] | None = None) -> Mind:
    """A mente do gerente do gênero, sem cartão (o M29, o passo 8): a rotina é o telefonista, e o
    modelo olha uma mão aberta que ninguém levou, um laço ou um assunto de um projeto (o M35), este
    com a alçada da ficha. Sem memória e sem ferramentas do mundo."""
    return Mind(
        "office",
        card="",
        notes="",
        tools=(),
        switchboard=tuple(switchboard_tools()),
        switchboard_session=MANAGER_SESSION.read_text(encoding="utf-8"),
        decision=tuple(decision_tools()),
        decision_session=DECISION_SESSION.read_text(encoding="utf-8")
        + ("\n" + authority_text(authority) if authority else ""),
        meetings=meetings(),
    )


def mind(functions: Sequence[str] = ()) -> Mind:
    """A mente do gênero, sem cartão e sem ferramentas do mundo: a rotina anda pela sala, e a
    mente pensa na oficina e na conversa. `functions` são os papéis na equipe, da ficha."""
    return Mind(
        "office",
        card="",
        notes=NOTES.read_text(encoding="utf-8"),
        tools=(),
        workshop=tuple(workshop_tools()),
        session=session_instructions(functions),
        hands_session=hands_session_instructions(functions),
        conversation=chat_instructions(),
        memory=memory_profile(),
        robot_tool=robot_tool(),
        hand_tool=hand_tool(),
        pause_tool=pause_tool(),
        ask_tool=ask_tool(),
        reflect_tool=reflect_tool(),
        meetings=meetings(),
    )


__all__ = [
    "CHAT",
    "DATA",
    "DECISION_SESSION",
    "FUNCTIONS",
    "HANDS_SESSION",
    "MANAGER_DECISION",
    "MANAGER_DESK",
    "MANAGER_SESSION",
    "MEETINGS",
    "MEMORY",
    "NOTES",
    "SESSION",
    "WORKSHOP",
    "ask_tool",
    "authority_text",
    "chat_instructions",
    "decision_tools",
    "function_catalog",
    "functions_text",
    "hand_tool",
    "hands_session_instructions",
    "manager",
    "meetings",
    "memory_profile",
    "mind",
    "pause_tool",
    "reflect_tool",
    "robot_tool",
    "session_instructions",
    "switchboard_tools",
    "workshop_tools",
]
