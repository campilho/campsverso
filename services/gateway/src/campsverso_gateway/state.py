"""O estado que a UI recebe (`ObserverState`, contracts/realtime) e o merge patch entre dois
estados (RFC 7386; ADR-0050).

O estado não carrega null: no merge patch, null apaga a chave. Atributo nulo é atributo ausente.
"""

from collections.abc import Mapping
from typing import Any, cast

from campsverso_world_view import Projection


def without_nulls(value: Any) -> Any:
    """Cópia profunda sem as chaves de valor None (listas ficam como estão, copiadas)."""
    if isinstance(value, Mapping):
        items = cast(Mapping[str, Any], value).items()
        return {k: without_nulls(v) for k, v in items if v is not None}
    if isinstance(value, list):
        return [without_nulls(v) for v in cast(list[Any], value)]
    return value


def observer_state(
    projection: Projection,
    pulse: Mapping[str, Any] | None = None,
    guard: Mapping[str, Any] | None = None,
    phone: Mapping[str, Any] | None = None,
    fos: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """O estado da UI; `pulse` é o último pulso do kernel, já com `alive` (ADR-0051), `guard` o
    último sinal da guarda de orçamento, que vai para `costs.guard` (ADR-0080), e `phone` o da
    central do telefone (o M29), com o código do "Ligar o telefone". A visão do jogador não passa
    nem um nem outro. `fos` é o do FOS 9000 (o M36): todos veem a máquina da sala."""
    p = projection
    costs = p.costs if guard is None else {**p.costs, "guard": guard}
    return without_nulls(
        {
            "cartridge": p.cartridge,
            "tick": p.tick,
            "sim_time": p.simtime,
            "day": p.day,
            "phase": p.phase,
            "date": p.date,
            "season": p.season,
            "session": p.session,
            "clock": p.clock,
            "pulse": pulse,
            "weather": p.weather,
            "entities": p.entities,
            "containers": {k: v for k, v in p.containers.items() if v},
            "motion": p.motion,
            "actions": p.actions,
            "needs": p.needs,
            "asleep": p.asleep,
            "sleep": p.sleep,
            "controllers": p.controllers,
            "decisions": p.decisions,
            "metrics": p.metrics,
            "memory": p.memory,
            "costs": costs,  # só o operador (ADR-0074); a visão do jogador o tira
            "phone": phone,  # só o operador (ADR-0098)
            "fos": fos,
            # O monitor da mesa e os robôs da bancada (ADR-0080): o gerente os vê na sala.
            "workshop": p.workshop or None,
        }
    )


# Por avatar: o jogador vê o que está à vista (a ação, o trajeto) e o corpo só do avatar dele.
_VISIBLE_KEYED = ("motion", "actions")
_OWN_KEYED = ("needs", "asleep", "sleep", "controllers", "decisions", "memory")


def player_state(
    projection: Projection,
    avatar_id: str,
    pulse: Mapping[str, Any] | None = None,
    fos: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """A visão do jogador (ADR-0072, decisão 8): o que o avatar dele percebe, com a mesma regra da
    percepção (o raio da hora, as construções de longe, nada do que outro avatar carrega). O
    terreno e o relógio são os de todos.

    A vista é a do tick mais recente que se sabe, o do pulso, como o relógio da tela: numa
    caminhada não sai evento até a chegada, e a vista do tick do último evento ficava parada onde
    a caminhada começou, enquanto a tela via o avatar andar. A tela apagava a lembrança do que
    ficava no caminho (achado do usuário no mapa d)."""
    # Quantas coisas esperam a revisão é só de quem revisa (ADR-0107).
    shown = None if fos is None else {k: v for k, v in fos.items() if k != "waiting"}
    state = observer_state(projection, pulse, fos=shown)
    tick = projection.tick
    if pulse is not None and isinstance(pulse.get("tick"), int):
        tick = max(tick, int(pulse["tick"]))
    sees = projection.seer(avatar_id, tick)
    entities = {k: v for k, v in state.get("entities", {}).items() if sees(k)}
    state["entities"] = entities
    state["containers"] = {
        k: v
        for k, v in state.get("containers", {}).items()
        if sees(k) and not projection.other_avatar(k, avatar_id)
    }
    for key in _VISIBLE_KEYED:
        if key in state:
            state[key] = {k: v for k, v in state[key].items() if k in entities}
    for key in _OWN_KEYED:
        if key in state:
            state[key] = {k: v for k, v in state[key].items() if k == avatar_id}
    state.pop("costs", None)  # o custo das mentes é do operador (ADR-0074)
    return state


# O convidado só assiste (o M33, ADR-0104, decisão 5): nem o que a mente do avatar lembra nem o que
# ela decidiu, além do custo que a visão do jogador já não leva. As decisões são obrigatórias no
# contrato e vão vazias.
_GUEST_HIDDEN = ("memory", "costs", "phone")


def guest_state(player: Mapping[str, Any]) -> dict[str, Any]:
    """A visão do convidado, a partir da do jogador: a mesma sala, sem a cabeça do avatar."""
    state = {k: v for k, v in player.items() if k not in _GUEST_HIDDEN}
    state["decisions"] = {}
    return state


def merge_diff(old: Mapping[str, Any], new: Mapping[str, Any]) -> dict[str, Any]:
    """O merge patch que leva `old` a `new`. Vazio quando não mudou nada."""
    patch: dict[str, Any] = {key: None for key in old if key not in new}
    for key, value in new.items():
        before = old.get(key)
        if key in old and before == value:
            continue
        if isinstance(before, Mapping) and isinstance(value, Mapping):
            patch[key] = merge_diff(cast(Mapping[str, Any], before), cast(Mapping[str, Any], value))
        else:
            patch[key] = value
    return patch


def apply_merge_patch(target: Any, patch: Any) -> Any:
    """RFC 7386, como a UI aplica (usado nos testes para conferir o vai e volta)."""
    if not isinstance(patch, Mapping):
        return patch
    result: dict[str, Any] = (
        dict(cast(Mapping[str, Any], target)) if isinstance(target, Mapping) else {}
    )
    for key, value in cast(Mapping[str, Any], patch).items():
        if value is None:
            result.pop(key, None)
        else:
            result[key] = apply_merge_patch(result.get(key), value)
    return result
