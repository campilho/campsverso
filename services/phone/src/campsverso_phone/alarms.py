"""Os alarmes da linha (o M29, ADR-0098; o plano, §5): o que o sistema conta ao usuário pelo
telefone, sem modelo nenhum. Os alarmes passam a qualquer hora, fora da cota do dia.

- **O teto de gasto,** do sinal de vida da guarda (`live.budget.v1`): o do dia, o total, o de um
  pedido e o de um projeto (o M35), aos 80% (`near`) e aos 100% (`exceeded`), com o gasto e o que
  dá para fazer (o M32, §5). O teto sobe só pela tela do operador, nunca pelo telefone (ADR-0103,
  decisão 9). O sinal diz o que está estourado agora, e não quando estourou: a central guarda o que
  já avisou (`visto:<chave>`), e o primeiro sinal que ela ouve só marca o que já estava estourado.
- **A troca recusada, a volta e o laço de quedas,** do diário do supervisor
  (`versoes/supervisor.jsonl`), que a pilha viva passa à central. O motivo da recusa fica no
  diário: pode trazer a saída de um comando, que não vai ao telefone.
- **O serviço da borda que ficou fora, a dependência que faltou e a que voltou** (ADR-0100), do
  mesmo diário. O texto é o que o supervisor escreveu na linha, o mesmo das telas. A queda da
  própria central e a falta leve (o token do bot, sem o qual ela nem fala) ficam só nas telas.
- **A homologação do ramo de um projeto** (o M35), do mesmo diário: a ponta que passou, com a foto
  da tela, que chega em silêncio; e a que falhou, com o passo. O que o passo disse fica no pedido de
  conserto, e não vai ao telefone.
- **A conta do laboratório sem crédito** (a ADR-0112), do `llm.call.failed.v1`: a do gerente, a do
  revisor, a do FOS 9000 e a da conversa de um dev, uma vez por dia e por laboratório. A da oficina
  não vem por aqui: o pedido estaciona, e a pergunta chega como uma mão, com as opções.
- **O fusível da linha** é da central (`line.py`), que manda o alarme dele ao abrir.

Cada alarme tem uma chave que diz o que ele avisa (`teto:dia:12:20.0`), e a mesma chave avisa uma
vez. O teto que sobe e estoura de novo é outra chave.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, cast

PROJECT = "projeto-"
_TICKET = re.compile(r"^pedido-0*(?P<number>[0-9]+)$")


@dataclass(frozen=True, slots=True)
class Alarm:
    key: str
    text: str
    photo: str | None = None  # com ela, a mensagem chega sem tocar o celular


def usd(value: float) -> str:
    """Dólares como a tela os diz: `US$ 12,40`."""
    return f"US$ {value:.2f}".replace(".", ",")


def ticket_number(ticket_id: str) -> str:
    """O número do pedido pelo id (`pedido-004` é o 4); outro id fica como veio."""
    found = _TICKET.match(ticket_id)
    return found["number"] if found else ticket_id


def project_name(project_id: str) -> str:
    """O nome do projeto pelo id (`projeto-ficha` é o ficha)."""
    return project_id.removeprefix(PROJECT)


RAISE = "Para subir o teto, use a tela do operador; o /parar desliga as mentes."


ACCOUNTS = {
    "anthropic": "da Anthropic",
    "openai": "da OpenAI",
    "google": "do Google",
    "deepseek": "da DeepSeek",
    "openrouter": "da OpenRouter",
}
# Quem ficou sem o modelo, pelo que a chamada fazia.
WORK = {
    "review": "O revisor não lê as entregas",
    "manager_decision": "O gerente não decide os assuntos do projeto",
    "switchboard": "O gerente não cuida das mãos nem dos laços",
    "knowledge": "O FOS 9000 não responde",
    "meeting": "Um dev não fala na reunião",
    "specification": "A especificação do projeto não sai",
    "conversation": "Um dev não responde ao gerente",
}
TICKET_WORK = ("workshop", "stuck")  # o pedido estaciona, e o kernel pergunta por uma mão


def credit_alarm(failed: Mapping[str, Any], day: str) -> Alarm | None:
    """A chamada que falhou porque a conta do laboratório ficou sem crédito."""
    purpose = str(failed.get("purpose"))
    if not failed.get("credit") or purpose in TICKET_WORK:
        return None
    provider = str(failed["provider"])
    work = WORK.get(purpose, "Uma mente do escritório parou")
    return Alarm(
        f"credito:{provider}:{day}",
        f"A conta {ACCOUNTS.get(provider, f'de {provider}')} ficou sem crédito, ou bateu no teto de"
        f" gasto dela. {work} até haver crédito. Ponha crédito, ou suba o teto, no painel do"
        " laboratório.",
    )


def budget_alarms(pulse: Mapping[str, Any], *, hold: bool = False) -> list[Alarm]:
    """Os tetos estourados e os que passaram de 80% que o sinal da guarda traz, um alarme por
    teto. `hold`: o teto do dia e o total param só as sessões (`pause_sessions`, o M32)."""
    limits = cast(Mapping[str, Any], pulse.get("limits") or {})
    alarms: list[Alarm] = []
    for item in (str(x) for x in cast(Sequence[Any], pulse.get("near") or ())):
        alarms.append(_near(item, pulse, limits))
    for item in (str(x) for x in cast(Sequence[Any], pulse.get("exceeded") or ())):
        if item == "day":
            limit = float(limits.get("usd_per_sim_day") or 0)
            spent = float(pulse.get("spent_day_usd") or 0)
            then = (
                "As sessões dos devs param até amanhã, e a conversa segue."
                if hold
                else "As mentes ficam desligadas até amanhã, e a rotina conduz os devs."
            )
            text = f"Bateu o teto do dia: {usd(spent)} de {usd(limit)}. {then}"
            alarms.append(Alarm(f"teto:dia:{pulse.get('day')}:{limit}", text))
        elif item == "total":
            limit = float(limits.get("usd_total") or 0)
            spent = float(pulse.get("spent_total_usd") or 0)
            then = (
                "As sessões dos devs param até o teto subir, na tela do operador."
                if hold
                else "As mentes ficam desligadas até o teto subir, na tela do operador."
            )
            text = f"Bateu o teto total do mundo: {usd(spent)} de {usd(limit)}. {then}"
            alarms.append(Alarm(f"teto:total:{limit}", text))
        elif item.startswith(PROJECT):
            spent, limit = _project(pulse, item)
            text = (
                f"Bateu o teto do projeto {project_name(item)}: {usd(spent)} de {usd(limit)}. As"
                " sessões dele param, e o resto do escritório segue. Para seguir, mande o teto novo"
                " em dólares, como /teto 40; o pedido parado volta quando o gerente o soltar."
            )
            alarms.append(Alarm(f"teto:{item}:{limit}", text))
        else:
            limit = float(limits.get("usd_per_ticket") or 0)
            number = ticket_number(item)
            text = (
                f"Bateu o teto do pedido {number} ({usd(limit)} por pedido): o dev o estacionou."
                f" Para seguir, suba o teto do pedido na tela do operador e solte o pedido"
                f" {number} no quadro; para encerrar, arquive."
            )
            alarms.append(Alarm(f"teto:{item}:{limit}", text))
    return alarms


def _project(pulse: Mapping[str, Any], project_id: str) -> tuple[float, float]:
    """O gasto e o teto de um projeto, do sinal da guarda."""
    projects = cast(Mapping[str, Mapping[str, Any]], pulse.get("projects") or {})
    mine = projects.get(project_id) or {}
    return float(mine.get("spent_usd") or 0), float(mine.get("limit_usd") or 0)


def _near(item: str, pulse: Mapping[str, Any], limits: Mapping[str, Any]) -> Alarm:
    """O aviso dos 80%: o gasto, o teto e o que dá para fazer."""
    if item == "day":
        limit = float(limits.get("usd_per_sim_day") or 0)
        spent = float(pulse.get("spent_day_usd") or 0)
        text = f"O gasto do dia chegou a {usd(spent)} de {usd(limit)} (80%). {RAISE}"
        return Alarm(f"quase:dia:{pulse.get('day')}:{limit}", text)
    if item == "total":
        limit = float(limits.get("usd_total") or 0)
        spent = float(pulse.get("spent_total_usd") or 0)
        text = f"O gasto total do mundo chegou a {usd(spent)} de {usd(limit)} (80%). {RAISE}"
        return Alarm(f"quase:total:{limit}", text)
    if item.startswith(PROJECT):
        spent, limit = _project(pulse, item)
        text = (
            f"O projeto {project_name(item)} chegou a {usd(spent)} de {usd(limit)} (80%). Aos 100%,"
            " as sessões dele param. Para subir o teto do projeto, mande /teto 40, com o valor"
            " em dólares."
        )
        return Alarm(f"quase:{item}:{limit}", text)
    limit = float(limits.get("usd_per_ticket") or 0)
    text = (
        f"O pedido {ticket_number(item)} passou de 80% do teto dele ({usd(limit)}), sem entrega."
        " Na tela, dá para subir o teto; na ficha, pausar o pedido."
    )
    return Alarm(f"quase:{item}:{limit}", text)


def _short(commit: Any) -> str:
    return str(commit or "?")[:7]


def _cause(reason: Any) -> str:
    """O que deu errado, sem a saída de um comando: só o que vem antes dos dois-pontos ("caiu",
    "não subiu", "o tick não andou")."""
    head = str(reason or "").split(":", 1)[0].strip()
    return head[:60] if head else "sem motivo"


def _homologation(entry: Mapping[str, Any], *, passed: bool) -> Alarm:
    title, head = str(entry.get("title") or entry.get("project")), _short(entry.get("head"))
    # A ponta julgada de novo (ADR-0112) avisa outra vez, uma por julgamento.
    once = f"{head}:{entry.get('at')}" if entry.get("again") else head
    if not passed:
        text = (
            f"O projeto {title} não passou na homologação ({head}): falhou em "
            f"{entry.get('failed_step') or 'um passo'}. O conserto, ou o motivo, está no quadro."
        )
        return Alarm(f"homologacao:falhou:{once}", text)
    photo = entry.get("photo")
    text = (
        f"O projeto {title} passou na homologação ({head}). Para testar, abra "
        f"{entry.get('url')} no Mac do escritório."
    )
    return Alarm(f"homologacao:passou:{once}", text, photo if isinstance(photo, str) else None)


def supervisor_alarm(entry: Mapping[str, Any]) -> Alarm | None:
    """O alarme de uma linha do diário do supervisor, ou nada: a troca que deu certo, a queda que
    ele levantou e o resto ficam só no diário."""
    step, at = entry.get("step"), str(entry.get("at") or "")
    commit = _short(entry.get("commit"))
    if step == "recusou":
        where = {"preparar": " ao preparar", "fumaca": " na fumaça"}.get(
            str(entry.get("at_step")), ""
        )
        text = f"A versão {commit} foi recusada{where}, e o escritório segue na versão de antes."
        return Alarm(f"supervisor:recusou:{commit}", text)
    if step == "voltou":
        to = _short(entry.get("to"))
        text = (
            f"A versão {commit} falhou ao subir ({_cause(entry.get('reason'))}), e o escritório "
            f"voltou para a {to}."
        )
        return Alarm(f"supervisor:voltou:{commit}:{at}", text)
    if step == "laco_de_quedas":
        minutes = round(float(entry.get("window") or 600) / 60)
        text = (
            "O escritório caiu várias vezes seguidas, e o supervisor parou de levantá-lo por "
            f"{minutes} minutos. Ele tenta de novo depois disso, ou com uma versão nova."
        )
        return Alarm(f"supervisor:laco:{at}", text)
    text = str(entry.get("text") or "")
    if step in ("homologou", "nao_homologou"):
        return _homologation(entry, passed=step == "homologou")
    if step == "servico_fora" and text and entry.get("service") != "phone":
        return Alarm(f"supervisor:fora:{entry.get('service')}:{at}", text)
    if step in ("faltou", "voltou_a_ter") and text and not entry.get("light"):
        return Alarm(f"supervisor:{step}:{entry.get('what')}:{at}", text)
    return None
