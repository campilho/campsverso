"""O que todo script do escritório lê da foto da percepção, e as propostas mais simples."""

from collections.abc import Mapping, Sequence
from typing import Any, cast

type View = Mapping[str, Any]
type Proposal = dict[str, Any]


def minute_of(view: View) -> int:
    """O minuto do dia na hora da foto (o relógio do mundo, no fuso dele)."""
    hhmm = str(view["clock"]["sim_time"])[11:16]
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def minutes(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:5])


def day_of(view: View) -> int:
    return int(view["clock"]["day"])


def me(view: View) -> str:
    return str(view["self"]["entity_id"])


def position(view: View) -> Mapping[str, int] | None:
    return cast(Mapping[str, int] | None, view["self"].get("position"))


def entities(view: View, kind: str) -> list[Mapping[str, Any]]:
    return [e for e in cast(Sequence[Mapping[str, Any]], view["entities"]) if e["kind"] == kind]


def entity(view: View, entity_id: str) -> Mapping[str, Any] | None:
    found = (
        e
        for e in cast(Sequence[Mapping[str, Any]], view["entities"])
        if e["entity_id"] == entity_id
    )
    return next(found, None)


def present(view: View, avatar_id: str) -> bool:
    found = entity(view, avatar_id)
    return found is not None and found.get("position") is not None


def tickets(view: View) -> list[Mapping[str, Any]]:
    return sorted(entities(view, "ticket"), key=lambda t: int(t["attributes"]["numero"]))


def attrs(item: Mapping[str, Any]) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], item["attributes"])


def adjacent(a: Mapping[str, int] | None, b: Mapping[str, int] | None) -> bool:
    return a is not None and b is not None and max(abs(a["x"] - b["x"]), abs(a["y"] - b["y"])) <= 1


def at(a: Mapping[str, int] | None, x: int, y: int) -> bool:
    return a is not None and a["x"] == x and a["y"] == y


def go_near(entity_id: str, intent: str) -> Proposal:
    return {"action": "move", "params": {"near": entity_id}, "intent": intent}


def go_to(x: int, y: int, intent: str) -> Proposal:
    return {"action": "move", "params": {"target": {"x": x, "y": y}}, "intent": intent}


def wait(seconds: int, intent: str) -> Proposal:
    return {"action": "wait", "params": {"seconds": seconds}, "intent": intent}


def say(text: str, to: str | None, intent: str) -> Proposal:
    params: dict[str, Any] = {"text": text}
    if to is not None:
        params["to"] = to
    return {"action": "say", "params": params, "intent": intent}


def xy(item: Mapping[str, Any]) -> tuple[int, int]:
    spot = cast(Mapping[str, int], item["position"])
    return int(spot["x"]), int(spot["y"])
