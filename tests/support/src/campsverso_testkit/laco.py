"""O dev em laço (o critério do M34, ADR-0105): um roteiro de teste para a mente do gerente pausar.

No pedido que faz, o dev abre a sessão, fica nela algumas esperas e a fecha com a mesma falha, o
mesmo diff e os mesmos testes. Na trava, reflete pelo outro jeito, com um caminho que repete o
anterior, e, sem outro jeito sobrando, pergunta. Sem o gerente, o kernel estaciona o pedido no
máximo de reflexões; com ele, a mente pausa antes. O resto (pegar o pedido, o bom-dia, o almoço) é
do dev-script que ele embrulha.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

from campsverso_controller_runner.runner import Controller

DOING = "fazendo"
OTHER_WAYS = 2  # o `other_ways_per_ticket` do office.yaml
SESSION_WAITS = 4  # as esperas de 30 s dentro da sessão: uma sessão de dois minutos
SAME_DIFF = "0" * 63 + "1"  # o mesmo diff em toda sessão: nada muda
REASON = "Os testes continuam quebrados do mesmo jeito."
PATH = "Rodar os testes de novo, com mais atenção."


def _attrs(entity: Mapping[str, Any]) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], entity.get("attributes") or {})


@dataclass
class LoopingDev:
    inner: Controller
    waited: int = 0

    @property
    def controller_type(self) -> str:
        return self.inner.controller_type

    @property
    def controller_id(self) -> str:
        return self.inner.controller_id

    def decide(self, view: Mapping[str, Any]) -> Mapping[str, Any]:
        me = str(cast(Mapping[str, Any], view["self"])["entity_id"])
        doing = next(
            (
                e
                for e in cast(Sequence[Mapping[str, Any]], view["entities"])
                if e.get("kind") == "ticket"
                and _attrs(e).get("estado") == DOING
                and _attrs(e).get("dono") == me
            ),
            None,
        )
        if doing is None:
            return self.inner.decide(view)
        a = _attrs(doing)
        if a.get("trava"):
            tried = int(a.get("outros_jeitos") or 0)
            params: dict[str, Any] = {"reason": REASON}
            if tried < OTHER_WAYS:
                params |= {"choice": "outro_jeito", "path": PATH}
            else:
                params["choice"] = "perguntar"
            return {"action": "reflect", "params": params, "intent": "refletir sobre a trava"}
        if a.get("sessao") is None:
            if a.get("pausa_pedida"):
                return {"action": "wait", "params": {"seconds": 30}, "intent": "esperar"}
            self.waited = 0
            return {
                "action": "open_session",
                "params": {"harness": "api"},
                "intent": f"abrir a sessão do pedido {a.get('numero')}",
            }
        if self.waited < SESSION_WAITS:
            self.waited += 1
            return {"action": "wait", "params": {"seconds": 30}, "intent": "trabalhar na sessão"}
        return {
            "action": "close_session",
            "params": {
                "ending": "falha",
                "diff_sha256": SAME_DIFF,
                "reason": "testes quebrados",
                "tests_passed": 4,
            },
            "intent": f"fechar a sessão do pedido {a.get('numero')}",
        }


def looping(controller: Controller) -> Controller:
    """O `dev_wrap` da cena: o dev-script, em laço no pedido que pegar."""
    return cast(Controller, LoopingDev(controller))
