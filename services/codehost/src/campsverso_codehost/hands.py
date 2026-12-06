"""As mãos do pedido no PR e na revisão (ADR-0100, decisão 6).

O dev levanta a mão no meio de um pedido, e o gerente decide, pelo quadro ou pelo telefone (o M29).
O publicador lê os fatos das mãos (`office.hand.*`, no stream `world`) e guarda, por pedido, a
pergunta, as opções, a resposta e por onde ela veio. Elas vão:

- no corpo do PR, em "As dúvidas no caminho": o registro da decisão junto do código que ela mudou.
  O PR é público, então vai só o que já é do pedido, sem nada do celular além de "pelo telefone";
- no pedido ao revisor, em "As decisões do gerente no caminho", que valem como parte do pedido. Um
  pedido sem mãos dá o mesmo prompt de antes da ADR-0100.

Tudo aqui é puro: os fatos entram, as linhas saem.
"""

from collections.abc import Mapping, Sequence
from typing import Any, cast

RAISED = "campsverso.office.hand.raised.v1"
ANSWERED = "campsverso.office.hand.answered.v1"
EXPIRED = "campsverso.office.hand.expired.v1"
KINDS = (RAISED, ANSWERED, EXPIRED)

# Uma mão guardada: o número, o dev, a pergunta, as opções, o "se ninguém responder", a resposta,
# por onde veio, se foi a mente do gerente e o que o dev fez quando a mão venceu.
type Hand = dict[str, Any]


def apply(hands: dict[str, dict[str, Hand]], kind: str, data: Mapping[str, Any]) -> bool:
    """Guarda um fato de mão no pedido dele; diz se era um fato de mão."""
    if kind not in KINDS:
        return False
    ticket = hands.setdefault(str(data["ticket_id"]), {})
    hand = ticket.setdefault(str(data["hand_id"]), {})
    hand["number"] = int(data["number"])
    hand["dev"] = str(data["avatar_id"])
    if kind == RAISED:
        hand["question"] = str(data["question"])
        hand["options"] = [str(o) for o in cast(list[Any], data.get("options") or [])]
        hand["fallback"] = str(data["fallback"]) if data.get("fallback") else None
    elif kind == ANSWERED:
        controller = cast(Mapping[str, Any], data.get("controller") or {})
        hand["answer"] = str(data["answer"])
        hand["channel"] = str(data["channel"])
        hand["mind"] = controller.get("type") == "llm"  # a mente do gerente respondeu na tela
    else:
        hand["outcome"] = str(data["outcome"])
    return True


def _flat(text: object) -> str:
    """Numa linha só: a pergunta e a resposta vão num item de lista."""
    return " ".join(str(text).split())


def written(hands: Mapping[str, Hand], names: Mapping[str, str] | None = None) -> list[str]:
    """As mãos de um pedido, na ordem, em itens de lista numerada; nenhuma, nenhuma linha."""
    found: list[str] = []
    # A resposta sem a pergunta (um fato perdido) fica de fora.
    asked = [hand for hand in hands.values() if hand.get("question")]
    ordered = sorted(asked, key=lambda hand: int(hand.get("number") or 0))
    for index, hand in enumerate(ordered, start=1):
        dev = str(hand.get("dev") or "o dev")
        who = (names or {}).get(dev) or dev.capitalize()
        options = cast(Sequence[str], hand.get("options") or [])
        line = f'{index}. {who} perguntou: "{_flat(hand["question"])}"'
        if options:
            line += " Opções: " + "; ".join(_flat(option) for option in options) + "."
        found.append(line)
        if hand.get("answer"):
            by = "a mente do gerente" if hand.get("mind") else "o gerente"
            where = "pelo telefone" if hand.get("channel") == "phone" else "pelo quadro"
            found.append(f'   Respondeu {by}, {where}: "{_flat(hand["answer"])}"')
        elif hand.get("outcome") == "fallback":
            found.append(f'   Ninguém respondeu; seguiu por: "{_flat(hand.get("fallback") or "")}"')
        elif hand.get("outcome") == "dropped":
            found.append("   Ninguém respondeu, e o dev largou o pedido.")
        else:
            found.append("   Sem resposta até a entrega.")
    return found
