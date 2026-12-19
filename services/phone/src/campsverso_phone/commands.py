"""Os comandos do usuário pela linha (o M29, ADR-0098, decisão 8; o plano, §3): o que começa com
uma barra. Função pura do texto: quem age é a central.

- `/estado`: quem está, os pedidos, as mãos e o gasto do dia, montado pela central, sem modelo;
- `/parar` e `/religar`: o freio das mentes, na guarda; o `/religar` também fecha o fusível;
- `/quieto [horas]`: as mãos esperam (2 horas, se não diz; até 24); `/quieto 0` acaba;
- `/abrir [nomes]` e `/fechar`: a visita fora do expediente, no kernel;
- `/pausar <nome>`: a pausa do pedido que o dev está fazendo (o M32, ADR-0103), no kernel;
- `/teto <dólares>`: o teto novo do projeto aberto (o M35, ADR-0106), na guarda; até 100 pela linha;
- `/resumo`: o resumo de hoje até agora, pelo robô `resumo` (o mesmo das 18:00);
- `/ajuda`, e qualquer outro comando: a lista.

O texto sem barra não é comando: é a resposta a uma pergunta, se a cita, ou um recado.

Os nomes do `/abrir` e do `/pausar` valem pelo id ou pelo nome da tela, sem acento nem maiúscula
(`/abrir Lívia` chama a `livia`), separados por vírgula ou espaço. O nome que a central não conhece
segue como veio, e o kernel o recusa.
"""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass

QUIET_HOURS = 2.0  # o `/quieto` sem número
QUIET_MAX = 24.0
CAP_MAX = 100.0  # o maior teto de projeto que a linha aceita: um zero a mais não passa
_COMMAND = re.compile(r"^/(?P<name>[A-Za-z]+)(?:@\w+)?(?:\s+(?P<rest>.*))?$", re.DOTALL)
_ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_ALIASES = {"start": "ajuda", "help": "ajuda", "status": "estado"}
NAMES = (
    "estado",
    "parar",
    "religar",
    "quieto",
    "abrir",
    "fechar",
    "pausar",
    "teto",
    "resumo",
    "ajuda",
)

HELP = (
    "Os comandos do escritório:\n"
    "/estado: quem está, os pedidos, as mãos e o gasto do dia\n"
    "/abrir: fora do expediente, chama o gerente e os devs (ou /abrir tiago, livia)\n"
    "/fechar: manda embora quem o /abrir chamou\n"
    "/pausar tiago: a sessão do dev para no próximo passo, e o pedido vai para travado\n"
    "/teto 40: o teto do projeto aberto passa a 40 dólares (até 100 por aqui)\n"
    "/resumo: o resumo de hoje até agora (nos dias de expediente, ele chega sozinho às 18:00)\n"
    "/parar: desliga as mentes dos devs, e a rotina conduz\n"
    "/religar: religa as mentes e, depois do fusível, a linha\n"
    "/quieto 2: por 2 horas, as perguntas dos devs esperam; os alarmes passam (/quieto 0 acaba)\n"
    "Para responder a uma pergunta, toque num botão ou responda citando a mensagem. Qualquer outro "
    "texto é um recado: fica na tela do escritório, e nenhuma mente o lê."
)


@dataclass(frozen=True, slots=True)
class Command:
    """Um comando lido: o nome, as horas do `/quieto`, os devs do `/abrir`, os dólares do `/teto`
    e, no `/ajuda` que veio de um comando mal escrito, o que não deu para entender."""

    name: str
    hours: float | None = None
    devs: tuple[str, ...] = ()
    problem: str | None = None
    usd: float | None = None


def plain(text: str) -> str:
    """Sem acento e em minúsculas: `Lívia` vira `livia`."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower().strip()


def _hours(rest: str) -> Command:
    if not rest:
        return Command("quieto", hours=QUIET_HOURS)
    try:
        hours = float(rest.replace(",", ".").removesuffix("h").strip())
    except ValueError:
        return Command("ajuda", problem=f"o /quieto quer as horas, de 0 a {QUIET_MAX:.0f}")
    if not 0 <= hours <= QUIET_MAX:
        return Command("ajuda", problem=f"o /quieto quer as horas, de 0 a {QUIET_MAX:.0f}")
    return Command("quieto", hours=hours)


def _pause(rest: str, names: Mapping[str, str]) -> Command:
    found = _devs(rest, names)
    if found.name != "abrir" or len(found.devs) != 1:
        return Command("ajuda", problem=found.problem or "o /pausar quer o nome de um dev")
    return Command("pausar", devs=found.devs)


def _cap(rest: str) -> Command:
    """Os dólares do `/teto`: um número, com vírgula ou ponto."""
    clean = re.sub(r"(?i)^(us\$|\$)\s*", "", rest.strip())
    if not re.fullmatch(r"\d{1,4}([.,]\d{1,2})?", clean):
        return Command("ajuda", problem="o /teto quer os dólares do projeto, como /teto 40")
    value = float(clean.replace(",", "."))
    if not 0 < value <= CAP_MAX:
        why = f"o /teto vai até {CAP_MAX:.0f} dólares; acima disso, use a tela do operador"
        return Command("ajuda", problem=why)
    return Command("teto", usd=value)


def _devs(rest: str, names: Mapping[str, str]) -> Command:
    known = {plain(avatar): avatar for avatar in names} | {
        plain(name): avatar for avatar, name in names.items()
    }
    chosen: list[str] = []
    for token in (t for t in re.split(r"[\s,;]+", rest) if t):
        avatar = known.get(plain(token), plain(token))
        if not _ID.match(avatar):
            return Command("ajuda", problem=f"não conheço {token[:30]!r}")
        if avatar not in chosen:
            chosen.append(avatar)
    if len(chosen) > 8:
        return Command("ajuda", problem="o /abrir chama no máximo 8 devs")
    return Command("abrir", devs=tuple(chosen))


def parse(text: str, names: Mapping[str, str] | None = None) -> Command | None:
    """O comando do texto, ou nada quando ele não começa com uma barra (um recado)."""
    found = _COMMAND.match(text.strip())
    if not text.strip().startswith("/"):
        return None
    if found is None:
        return Command("ajuda", problem="não entendi o comando")
    name = plain(found["name"])
    name = _ALIASES.get(name, name)
    rest = (found["rest"] or "").strip()
    if name == "quieto":
        return _hours(rest)
    if name == "abrir":
        return _devs(rest, names or {})
    if name == "pausar":
        return _pause(rest, names or {})
    if name == "teto":
        return _cap(rest)
    if name not in NAMES:
        return Command("ajuda", problem=f"não conheço o /{name[:30]}")
    return Command(name)
