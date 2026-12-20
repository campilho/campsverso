"""A voz de uma mente na reunião e a especificação de um projeto (o M37, ADR-0108).

A rotina por script faz o resto: vai à mesa, senta, espera e sabe quando a vez chegou. Quando ela
propõe falar (`say_meeting`, `pass_meeting`) ou escrever a especificação (`write_spec`), a mente põe
o modelo no lugar da frase pronta.

- **Uma chamada por vez de falar.** A chave é a reunião e a rodada. A fala decidida é proposta de
  novo se não subiu, sem outra chamada, e depois de `SAY_TRIES` a pessoa passa a vez.
- **A falha nunca segura a reunião.** O modelo que falha, recusa ou não usa a ferramenta passa a
  vez; no repasse, fica a frase do script, que só diz o que o quadro diz.
- **O que o kernel recusaria é cortado aqui:** o texto longo, a pergunta sobre um item que não vale
  no modelo do projeto ou que já foi feita, e a opção repetida. Uma pergunta ruim não derruba a
  fala.
- **A especificação tem duas tentativas.** A segunda leva o que o kernel recusou na primeira. Depois
  delas, a mente espera: o kernel para a especificação no prazo, e o proprietário decide. Quem tem
  modelo nunca escreve a do script, que só repete o pedido.
- **O custo é do projeto** (`project_id`) ou do pedido que travou. Os textos que entram têm um teto,
  para o pior caso de uma reunião caber nos US$ 0,50 do plano.
"""

import copy
from collections.abc import Callable, Collection, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any, cast

from campsverso_ports import (
    Effort,
    ModelCallError,
    ModelPort,
    ModelRequest,
    ModelResponse,
    Telemetry,
)

MEETING, SPEECH, QUESTION = "meeting", "meeting_speech", "question"
PROJECT, TICKET, AVATAR = "project", "ticket", "avatar"
OPENING, DAILY, ROUTE = "abertura", "repasse", "rota"
ENDED = "encerrada"
SAY, PASS, WRITE = "say_meeting", "pass_meeting", "write_spec"
SAY_TRIES = 2  # quantas vezes a mesma fala é proposta antes de passar a vez
SPEC_TRIES = 2  # as chamadas de uma especificação, até o proprietário mandar tentar de novo
SPEC_PAUSE_SECONDS = 600  # depois de uma falha do provedor, na hora do mundo
# Os limites do kernel (`meetings` do office.yaml e `read_spec`), um pouco menores quando importa.
TEXT_MAX, QUESTION_MAX, WHY_MAX, OPTION_MAX, OPTIONS_MAX = 600, 300, 200, 60, 4
QUESTIONS_PER_TURN = 2
OBJECTIVE_MAX, TITLE_MAX, LINE_MAX = 1000, 120, 300
STORIES_MAX, CRITERIA_MAX, LINES_MAX = 12, 8, 12
ORDER_MAX = 10
CHOICES = ("devolver", "outro_dev", "dividir", "perguntar")
# O teto do que entra e do que sai de uma chamada: o pior caso de uma reunião sai daqui.
REQUEST_MAX, REASON_MAX = 6000, 3000
SAY_TOKENS, SPEC_TOKENS = 3072, 8192
KINDS = {OPENING: "opening", DAILY: "daily", ROUTE: "route"}


def _attrs(entity: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], (entity or {}).get("attributes") or {})


def _entities(view: Mapping[str, Any], kind: str) -> list[Mapping[str, Any]]:
    found = cast(Sequence[Mapping[str, Any]], view.get("entities") or ())
    return [e for e in found if e.get("kind") == kind]


def _entity(view: Mapping[str, Any], entity_id: object) -> Mapping[str, Any] | None:
    found = cast(Sequence[Mapping[str, Any]], view.get("entities") or ())
    return next((e for e in found if e.get("entity_id") == entity_id), None)


def _words(value: object) -> list[str]:
    return str(value or "").split()


def _int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def _line(value: object, limit: int) -> str:
    """O texto numa linha, cortado no limite."""
    flat = " ".join(value.split()) if isinstance(value, str) else ""
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def _list(value: object) -> list[Any]:
    return cast(list[Any], value) if isinstance(value, list) else []


def _map(value: object) -> Mapping[str, Any]:
    return cast(Mapping[str, Any], value) if isinstance(value, Mapping) else {}


def _now(view: Mapping[str, Any]) -> datetime | None:
    raw = _map(view.get("clock")).get("sim_time")
    try:
        return datetime.fromisoformat(str(raw)) if raw else None
    except ValueError:
        return None


def my_meeting(view: Mapping[str, Any], avatar_id: str) -> Mapping[str, Any] | None:
    """A reunião que não acabou e para a qual esta pessoa foi chamada."""
    return next(
        (
            m
            for m in _entities(view, MEETING)
            if _attrs(m).get("estado") != ENDED and avatar_id in _words(_attrs(m).get("convidados"))
        ),
        None,
    )


def speeches(view: Mapping[str, Any], meeting_id: object) -> list[Mapping[str, Any]]:
    """As falas de uma reunião, na ordem, só os atributos."""
    found = [_attrs(s) for s in _entities(view, SPEECH) if _attrs(s).get("reuniao") == meeting_id]
    return sorted(found, key=lambda a: _int(a.get("ordem")))


def name_of(view: Mapping[str, Any], avatar_id: object) -> str:
    return str((_entity(view, avatar_id) or {}).get("display_name") or avatar_id)


def route_of(view: Mapping[str, Any], ticket: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """A reunião de rota de um pedido travado, quando ela está no mundo."""
    return _entity(view, _attrs(ticket).get("rota"))


def route_waits(view: Mapping[str, Any], ticket: Mapping[str, Any]) -> bool:
    """A reunião do pedido ainda vai acontecer, ou está acontecendo: quem decide espera."""
    if _attrs(ticket).get("rota") == "pendente":
        return True
    found = route_of(view, ticket)
    return found is not None and _attrs(found).get("estado") != ENDED


def route_lines(view: Mapping[str, Any], ticket: Mapping[str, Any]) -> list[str]:
    """O que cada um apoiou na reunião de rota, para quem decide."""
    return [
        f"- {name_of(view, s.get('quem'))} apoia `{s.get('saida')}`: {s.get('texto')}"
        for s in speeches(view, _attrs(ticket).get("rota"))
    ]


class MeetingVoice:
    """O modelo de uma pessoa na reunião. `doc` é o `reuniao.yaml` da mente; `identity`, o cartão e
    as notas; `ruled` soma as regras da casa às instruções."""

    def __init__(
        self,
        port: ModelPort,
        doc: Mapping[str, Any],
        *,
        avatar_id: str,
        model: str,
        identity: str,
        effort: Effort | None = None,
        ruled: Callable[[str], str] | None = None,
        telemetry: Telemetry | None = None,
    ) -> None:
        self._port, self._doc, self._avatar, self._model = port, doc, avatar_id, model
        self._identity = identity.strip()
        self._effort: Effort | None = effort
        self._ruled = ruled or _same
        self._telemetry = telemetry
        self._tools = cast(Mapping[str, Mapping[str, Any]], doc["tools"])
        self._items = cast(Mapping[str, Mapping[str, str]], doc["items"])
        # A fala decidida de cada vez, com as tentativas: a reunião e a rodada.
        self._said: dict[tuple[str, int], tuple[dict[str, Any], int]] = {}
        # A especificação: as chamadas gastas, a que espera o kernel, a recusa e a espera.
        self._tries: dict[str, int] = {}
        self._written: dict[str, dict[str, Any]] = {}
        self._refused: dict[str, str] = {}
        self._again_at: dict[str, datetime] = {}
        self.calls = 0

    @property
    def instructions(self) -> str:
        """O que a ficha da tela mostra: as instruções das reuniões e da especificação."""
        names = ("meeting", "opening", "daily", "route", "specify")
        return "\n\n".join(str(self._doc[name]).strip() for name in names)

    # ------------------------------------------------------------- a porta de entrada

    async def step(
        self,
        view: Mapping[str, Any],
        proposal: Mapping[str, Any],
        *,
        silent: bool = False,
        exceeded: Collection[str] = (),
    ) -> dict[str, Any] | None:
        """A proposta do script com a voz do modelo, ou nada quando ela não é da reunião. `silent`
        é a mente sem modelo agora (o teto, o `/parar`), e `exceeded`, o que a guarda diz que
        estourou, com os projetos: ela passa a vez e espera para escrever."""
        action = proposal.get("action")
        if action in (SAY, PASS):
            return await self._speak(view, proposal, silent, exceeded)
        if action == WRITE:
            return await self._specify(view, proposal, silent, exceeded)
        return None

    def refused(self, data: Mapping[str, Any]) -> None:
        """A recusa do kernel: a especificação volta ao modelo com o motivo."""
        if data.get("action") != WRITE:
            return
        for project_id in list(self._written):
            del self._written[project_id]
            self._refused[project_id] = str(data.get("detail") or data.get("reason") or "recusada")
            self._warn("mind.spec_refused", project=project_id, detail=self._refused[project_id])

    # ------------------------------------------------------------- a fala

    async def _speak(
        self,
        view: Mapping[str, Any],
        proposal: Mapping[str, Any],
        silent: bool,
        exceeded: Collection[str],
    ) -> dict[str, Any]:
        found = my_meeting(view, self._avatar)
        if found is None:
            return dict(proposal)
        a = _attrs(found)
        key = (str(found["entity_id"]), _int(a.get("rodada")))
        if key in self._said:
            said, tries = self._said[key]
            if tries >= SAY_TRIES:
                return _pass("a fala não subiu")
            self._said[key] = (said, tries + 1)
            return dict(said)
        plain = dict(proposal) if a.get("tipo") == DAILY else _pass("sem o modelo")
        quiet = silent or a.get("projeto") in exceeded
        said = plain if quiet else await self._ask_speech(view, found) or plain
        self._said = {key: (said, 1)}  # só a reunião de agora: as de antes acabaram
        return dict(said)

    async def _ask_speech(
        self, view: Mapping[str, Any], meeting: Mapping[str, Any]
    ) -> dict[str, Any] | None:
        a = _attrs(meeting)
        kind = KINDS.get(str(a.get("tipo")), "daily")
        if kind == "daily" and _attrs(_entity(view, self._avatar)).get("papel") == "gerente":
            kind = "daily_close"
        project = _entity(view, a.get("projeto"))
        tool = self._tool(kind, view, project)
        brief = {
            "opening": self._opening_brief,
            "daily": self._daily_brief,
            "daily_close": self._daily_brief,
            "route": self._route_brief,
        }[kind](view, meeting, project)
        given = await self._call(
            f"{self._doc['meeting'].strip()}\n\n{self._doc[kind].strip()}",
            brief,
            tool,
            purpose="meeting",
            max_tokens=SAY_TOKENS,
            effort="low",
            project_id=str(a.get("projeto") or "") or None,
            ticket_id=str(a["pedido"]) if a.get("pedido") else None,
        )
        text = _line((given or {}).get("fala"), TEXT_MAX)
        if given is None or not text:
            return None
        params: dict[str, Any] = {"target": str(meeting["entity_id"]), "text": text}
        if kind == "opening":
            items = self._open_items(project)
            covered = [c for c in dict.fromkeys(_list(given.get("cobre"))) if c in items]
            asked = self._questions(view, str(a.get("projeto")), items, given.get("perguntas"))
            about = {q["item"] for q in asked}
            params["covered"] = [c for c in covered if c not in about]
            params["questions"] = asked
        elif kind == "route":
            if given.get("saida") not in CHOICES:
                return None
            params["choice"] = str(given["saida"])
        elif kind == "daily_close":
            params["order"] = self._order(view, str(a.get("projeto")), given.get("ordem"))
        return {"action": SAY, "params": params, "intent": "falar na reunião"}

    def _tool(
        self, kind: str, view: Mapping[str, Any], project: Mapping[str, Any] | None
    ) -> dict[str, Any]:
        """A ferramenta da reunião; na abertura, só com os itens do modelo do projeto e, nas
        perguntas, sem os que já têm uma."""
        tool = copy.deepcopy(dict(self._tools[kind]))
        if kind == "opening":
            items = self._open_items(project)
            asked = self._asked(view, str((project or {}).get("entity_id")))
            fields = tool["input_schema"]["properties"]
            fields["cobre"]["items"]["enum"] = items
            left = [i for i in items if i not in asked]
            fields["perguntas"]["items"]["properties"]["item"]["enum"] = left or items
        return tool

    def _open_items(self, project: Mapping[str, Any] | None) -> list[str]:
        return [i for i in _words(_attrs(project).get("itens")) if i in self._items]

    def _asked(self, view: Mapping[str, Any], project_id: str) -> set[str]:
        return {
            str(_attrs(q).get("item"))
            for q in _entities(view, QUESTION)
            if _attrs(q).get("projeto") == project_id
        }

    def _questions(
        self, view: Mapping[str, Any], project_id: str, items: Sequence[str], raw: object
    ) -> list[dict[str, Any]]:
        """As perguntas que o kernel aceita: de um item que vale e que ninguém perguntou, com duas a
        quatro opções diferentes."""
        taken = self._asked(view, project_id)
        found: list[dict[str, Any]] = []
        for one in map(_map, _list(raw)):
            item, text = one.get("item"), _line(one.get("pergunta"), QUESTION_MAX)
            written = [_line(o, OPTION_MAX) for o in _list(one.get("opcoes"))]
            options = [o for o in dict.fromkeys(written) if o][:OPTIONS_MAX]
            if item not in items or item in taken or not text or len(options) < 2:
                continue
            taken.add(str(item))
            # A recomendada pelo texto, porque uma opção repetida muda os números.
            best = _int(one.get("recomendada"))
            chosen = written[best - 1] if 1 <= best <= len(written) else options[0]
            question: dict[str, Any] = {
                "item": str(item),
                "question": text,
                "options": options,
                "recommended": options.index(chosen) + 1 if chosen in options else 1,
            }
            why = _line(one.get("porque"), WHY_MAX)
            found.append({**question, "why": why} if why else question)
        return found[:QUESTIONS_PER_TURN]

    def _order(self, view: Mapping[str, Any], project_id: str, raw: object) -> list[dict[str, Any]]:
        """A ordem do dia, só com pedidos do projeto a fazer e devs que existem."""
        numbers = {
            _int(_attrs(t).get("numero"))
            for t in _entities(view, TICKET)
            if _attrs(t).get("projeto") == project_id and _attrs(t).get("estado") == "a_fazer"
        }
        devs = {d["entity_id"] for d in _entities(view, AVATAR) if _attrs(d).get("papel") == "dev"}
        order: dict[int, str] = {}
        for one in map(_map, _list(raw)):
            number, dev = _int(one.get("pedido")), one.get("dev")
            if number in numbers and dev in devs:
                order.setdefault(number, str(dev))
        lines = [{"ticket_number": n, "avatar_id": d} for n, d in order.items()]
        return lines[:ORDER_MAX]

    # ------------------------------------------------------------- o que o modelo lê

    def _request(self, project: Mapping[str, Any] | None) -> str:
        a = _attrs(project)
        text = str(a.get("requisito") or "").strip()
        if len(text) > REQUEST_MAX:
            text = text[:REQUEST_MAX] + "\n(o pedido foi cortado aqui)"
        return f"O projeto: {a.get('titulo')}\nO pedido do dono:\n<pedido>\n{text}\n</pedido>"

    def _heard(self, view: Mapping[str, Any], meeting: Mapping[str, Any]) -> str:
        said = speeches(view, meeting["entity_id"])
        if not said:
            return "Você é a primeira pessoa a falar."
        lines = [f"- {name_of(view, s.get('quem'))}: {s.get('texto')}" for s in said]
        return "O que já foi dito:\n" + "\n".join(lines)

    def _answers(self, view: Mapping[str, Any], project_id: str) -> list[str]:
        found = [_attrs(q) for q in _entities(view, QUESTION)]
        mine = [a for a in found if a.get("projeto") == project_id]
        lines: list[str] = []
        for a in sorted(mine, key=lambda a: _int(a.get("numero"))):
            answer = a.get("resposta") or (
                "o dono pulou: fica em aberto" if a.get("como") == "pulada" else "sem resposta"
            )
            lines.append(f"- {a.get('pergunta')}\n  Resposta: {answer}")
        return lines

    def _items_text(self, items: Sequence[str]) -> str:
        return "\n".join(
            f"- `{i}`: {self._items[i]['about']}. Padrão da casa: {self._items[i]['house']}."
            for i in items
        )

    def _opening_brief(
        self,
        view: Mapping[str, Any],
        meeting: Mapping[str, Any],
        project: Mapping[str, Any] | None,
    ) -> str:
        asked = self._asked(view, str((project or {}).get("entity_id")))
        parts = [
            self._request(project),
            "Os itens que um projeto destes precisa ter claros:\n"
            + self._items_text(self._open_items(project)),
            self._heard(view, meeting),
        ]
        if asked:
            mine = self._answers(view, str((project or {}).get("entity_id")))
            questions = [line.split("\n", 1)[0] for line in mine]
            parts.append("As perguntas que os colegas já fizeram:\n" + "\n".join(questions))
        return "\n\n".join([*parts, "A vez é sua."])

    def _daily_brief(
        self,
        view: Mapping[str, Any],
        meeting: Mapping[str, Any],
        project: Mapping[str, Any] | None,
    ) -> str:
        project_id = str((project or {}).get("entity_id"))
        tickets = [
            t for t in map(_attrs, _entities(view, TICKET)) if t.get("projeto") == project_id
        ]
        listed = [
            self._ticket_line(view, t)
            for t in sorted(tickets, key=lambda t: _int(t.get("numero")))
            if t.get("estado") != "arquivado"
        ]
        devs = [
            f"- {name_of(view, d['entity_id'])} (id {d['entity_id']}): "
            + (", ".join(_words(_attrs(d).get("funcoes"))) or "qualquer função")
            for d in _entities(view, AVATAR)
            if _attrs(d).get("papel") == "dev"
        ]
        return "\n\n".join(
            [
                f"O projeto: {_attrs(project).get('titulo')}",
                f"Como ele está: {_attrs(meeting).get('pauta')}",
                "Os pedidos:\n" + "\n".join(listed),
                "Os devs:\n" + "\n".join(devs),
                self._heard(view, meeting),
                f"Você é {name_of(view, self._avatar)}, e a vez é sua.",
            ]
        )

    def _ticket_line(self, view: Mapping[str, Any], a: Mapping[str, Any]) -> str:
        who = a.get("dono") or a.get("para")
        extra = [f"função {a.get('funcao') or 'qualquer'}", f"tamanho {a.get('tamanho')}"]
        if who:
            extra.append(f"com {name_of(view, who)}")
        if a.get("depende"):
            extra.append(f"espera os pedidos {a.get('depende')}")
        return f"- {a.get('numero')}. {a.get('titulo')} ({a.get('estado')}; {'; '.join(extra)})"

    def _route_brief(
        self,
        view: Mapping[str, Any],
        meeting: Mapping[str, Any],
        project: Mapping[str, Any] | None,
    ) -> str:
        a = _attrs(_entity(view, _attrs(meeting).get("pedido")))
        maker = a.get("dono")
        whose = "seu" if maker == self._avatar else f"de {name_of(view, maker)}"
        parts = [
            f"O projeto: {_attrs(project).get('titulo')}",
            f"O pedido {a.get('numero')}, {whose}: {a.get('titulo')} (tamanho {a.get('tamanho')})",
            f"O que fazer: {a.get('descricao') or '(sem descrição)'}",
            f"Aceite: {a.get('aceite')}",
            f"Voltou {a.get('voltas')} vezes. O motivo da última:\n"
            + str(a.get("comentario") or "não dito")[:REASON_MAX],
            self._heard(view, meeting),
            "A vez é sua.",
        ]
        return "\n\n".join(parts)

    # ------------------------------------------------------------- a especificação

    async def _specify(
        self,
        view: Mapping[str, Any],
        proposal: Mapping[str, Any],
        silent: bool,
        exceeded: Collection[str],
    ) -> dict[str, Any]:
        project_id = str(_map(proposal.get("params")).get("target"))
        project, now = _entity(view, project_id), _now(view)
        if project_id in self._written:  # escrita, e o kernel ainda não respondeu: de novo
            return dict(self._written[project_id])
        paused = self._again_at.get(project_id)
        waits = paused is not None and now is not None and now < paused
        if silent or waits or project_id in exceeded:
            return _wait("a especificação espera o modelo")
        if self._tries.get(project_id, 0) >= SPEC_TRIES:
            return _wait("a especificação não saiu: espero o proprietário")
        self._tries[project_id] = self._tries.get(project_id, 0) + 1
        given = await self._ask_spec(view, project_id, project, now)
        spec = None if given is None else _spec(given)
        if spec is None:
            if given is not None:
                self._refused[project_id] = "faltou o objetivo, ou uma história com critérios"
            return _wait("a especificação não saiu desta vez")
        self._refused.pop(project_id, None)
        self._written[project_id] = {
            "action": WRITE,
            "params": {"target": project_id, "specification": spec},
            "intent": "escrever a especificação",
        }
        return dict(self._written[project_id])

    def settle(self, view: Mapping[str, Any]) -> None:
        """A foto nova: a especificação que entrou sai da lista, e a que parou recomeça a contagem,
        para quando o proprietário mandar tentar de novo."""
        for project_id in {*self._tries, *self._written}:
            a = _attrs(_entity(view, project_id))
            if a.get("estado") != "especificando" or a.get("espec_parada"):
                self._tries.pop(project_id, None)
                self._written.pop(project_id, None)
                self._again_at.pop(project_id, None)

    async def _ask_spec(
        self,
        view: Mapping[str, Any],
        project_id: str,
        project: Mapping[str, Any] | None,
        now: datetime | None,
    ) -> Mapping[str, Any] | None:
        items = self._open_items(project)
        parts = [self._request(project)]
        answers = self._answers(view, project_id)
        if answers:
            parts.append("O que os devs perguntaram e o dono respondeu:\n" + "\n".join(answers))
        if items:
            parts.append("O padrão da casa em cada item:\n" + self._items_text(items))
        refused = self._refused.get(project_id)
        if refused:
            parts.append(f"A versão anterior foi recusada: {refused}. Escreva de novo, inteira.")
        failed = False

        def on_error() -> None:
            nonlocal failed
            failed = True

        given = await self._call(
            str(self._doc["specify"]).strip(),
            "\n\n".join([*parts, "Escreva a especificação."]),
            dict(self._tools["specify"]),
            purpose="specification",
            max_tokens=SPEC_TOKENS,
            effort=self._effort,
            project_id=project_id,
            on_error=on_error,
        )
        if failed:  # o provedor falhou: não gasta a tentativa, e espera um pouco
            self._tries[project_id] -= 1
            if now is not None:
                self._again_at[project_id] = now + timedelta(seconds=SPEC_PAUSE_SECONDS)
        return given

    # ------------------------------------------------------------- a chamada

    async def _call(
        self,
        about: str,
        text: str,
        tool: dict[str, Any],
        *,
        purpose: str,
        max_tokens: int,
        effort: Effort | None,
        project_id: str | None,
        ticket_id: str | None = None,
        on_error: Callable[[], None] | None = None,
    ) -> Mapping[str, Any] | None:
        """O que o modelo pôs na ferramenta, ou nada."""
        request = ModelRequest(
            model=self._model,
            messages=[{"role": "user", "content": [{"type": "text", "text": text}]}],
            system=[{"type": "text", "text": self._ruled(f"{self._identity}\n\n{about}")}],
            tools=[tool],
            max_tokens=max_tokens,
            effort=effort,
            purpose=purpose,
            avatar_id=self._avatar,
            ticket_id=ticket_id,
            project_id=project_id,
        )
        self.calls += 1
        try:
            response: ModelResponse = await self._port.complete(request)
        except ModelCallError as error:
            self._warn("mind.meeting_failed", purpose=purpose, kind=error.kind)
            if on_error is not None:
                on_error()
            return None
        use = next((u for u in response.tool_uses() if u.get("name") == tool["name"]), None)
        if use is None:
            self._warn("mind.meeting_unusable", purpose=purpose, stop=response.stop_reason)
            return None
        return _map(use.get("input"))

    def _warn(self, event: str, **fields: Any) -> None:
        if self._telemetry is not None:
            self._telemetry.warning(event, **fields)


def _same(text: str) -> str:
    return text


def _pass(why: str) -> dict[str, Any]:
    return {"action": PASS, "params": {}, "intent": f"passar a vez: {why}"}


def _wait(why: str) -> dict[str, Any]:
    return {"action": "wait", "params": {"seconds": 30}, "intent": why}


def _spec(given: Mapping[str, Any]) -> dict[str, Any] | None:
    """A especificação no formato do kernel, dentro dos limites dele; nada sem o objetivo ou com
    uma história sem critério, porque cortar uma história em silêncio mudaria o projeto."""
    objective = _line(given.get("objetivo"), OBJECTIVE_MAX)
    raw = [_map(s) for s in _list(given.get("historias"))]
    if not objective or not 1 <= len(raw) <= STORIES_MAX:
        return None
    stories: list[dict[str, Any]] = []
    for one in raw:
        title = _line(one.get("titulo"), TITLE_MAX)
        criteria = _lines(one.get("criterios"), CRITERIA_MAX)
        if not title or not criteria:
            return None
        priority = one.get("prioridade")
        stories.append(
            {
                "title": title,
                "priority": priority if priority in (1, 2, 3) else 2,
                "criteria": criteria,
            }
        )
    spec: dict[str, Any] = {"objective": objective, "stories": stories}
    for name, field in (("out_of_scope", "fora"), ("open", "em_aberto")):
        lines = _lines(given.get(field), LINES_MAX)
        if lines:
            spec[name] = lines
    return spec


def _lines(raw: object, most: int) -> list[str]:
    return [line for item in _list(raw) if (line := _line(item, LINE_MAX))][:most]
