"""O Telegram falso (o M29, ADR-0098): a Bot API do outro lado do transporte do `httpx2`, em
memória, para os testes, o teste do laço e o ensaio, sem rede. O CI nunca chama o Telegram.

Ele guarda o que o bot mandou e os updates que o usuário (e quem mais) gerou, e responde como o
Telegram: o `getUpdates` a partir do `offset` esquece o que veio antes, o token errado é um 401, o
texto e o dado do botão têm os limites da Bot API, e uma recusa por excesso (429) traz o
`retry_after`. Os testes fazem o usuário falar, citar e tocar nos botões.
"""

import json
from dataclasses import dataclass, field
from email import message_from_bytes
from email.message import Message
from typing import Any, cast

import httpx2

from campsverso_ports import PHONE_CAPTION_MAX, PHONE_DATA_MAX, PHONE_TEXT_MAX

USER, BOT = 1001, 9000  # os ids das pessoas: o usuário e o bot


@dataclass
class Sent:
    """Uma mensagem que o bot mandou, como o Telegram a guarda."""

    message_id: int
    chat_id: int
    text: str
    buttons: list[list[dict[str, Any]]]
    reply_to: int | None
    photo: bool = False


@dataclass
class FakeTelegram:
    token: str = "123:segredo-de-teste"  # noqa: S105 — o Telegram falso dos testes
    sent: list[Sent] = field(default_factory=list[Sent])
    answered: list[tuple[str, str | None]] = field(default_factory=list[tuple[str, str | None]])
    calls: list[str] = field(default_factory=list[str])
    pending: list[dict[str, Any]] = field(default_factory=list[dict[str, Any]])
    refuse: dict[str, tuple[int, str, int | None]] = field(
        default_factory=dict[str, tuple[int, str, int | None]]
    )
    offline: bool = False  # a rede caiu: nenhuma chamada chega ao servidor (o M32, §3)
    _next_update: int = 500
    _next_message: int = 1

    def transport(self) -> httpx2.MockTransport:
        return httpx2.MockTransport(self)

    def client(self) -> httpx2.AsyncClient:
        return httpx2.AsyncClient(base_url="https://api.telegram.org", transport=self.transport())

    # ------------------------------------------------------------ o usuário e quem mais escreve

    def _update(self, body: dict[str, Any]) -> int:
        update_id = self._next_update
        self._next_update += 1
        self.pending.append({"update_id": update_id, **body})
        return update_id

    def _message_id(self) -> int:
        number = self._next_message
        self._next_message += 1
        return number

    def says(
        self, chat_id: int, text: str, *, reply_to: int | None = None, bot: bool = False
    ) -> int:
        """Alguém escreve na conversa `chat_id`, citando a mensagem `reply_to`, se houver."""
        message: dict[str, Any] = {
            "message_id": self._message_id(),
            "from": {"id": BOT + 1 if bot else USER, "is_bot": bot, "first_name": "Camps"},
            "chat": {"id": chat_id, "type": "private"},
            "date": 0,
            "text": text,
        }
        if reply_to is not None:
            message["reply_to_message"] = {"message_id": reply_to, "chat": {"id": chat_id}}
        return self._update({"message": message})

    def taps(self, chat_id: int, message_id: int, data: str) -> int:
        """O usuário toca num botão da mensagem `message_id`."""
        return self._update(
            {
                "callback_query": {
                    "id": f"toque-{self._next_update}",
                    "from": {"id": USER, "is_bot": False, "first_name": "Camps"},
                    "message": {"message_id": message_id, "chat": {"id": chat_id}},
                    "data": data,
                }
            }
        )

    def sticker(self, chat_id: int) -> int:
        """Uma figurinha: nem texto, nem botão."""
        message = {"message_id": self._message_id(), "chat": {"id": chat_id}, "sticker": {}}
        return self._update({"message": message})

    def refuse_next(
        self, method: str, code: int, description: str, retry_after: int | None = None
    ) -> None:
        """A próxima chamada a `method` é recusada (um 429 com `retry_after`, um 400...)."""
        self.refuse[method] = (code, description, retry_after)

    # ------------------------------------------------------------------- o lado do servidor

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        _, bot, method = request.url.path.split("/", 2)
        if self.offline:
            raise httpx2.ConnectError("sem rede", request=request)
        self.calls.append(method)
        if bot != f"bot{self.token}":
            return _error(401, "Unauthorized")
        if method in self.refuse:
            code, description, after = self.refuse.pop(method)
            return _error(code, description, after)
        if method == "sendPhoto":
            return self._send_photo(request)
        body = cast(dict[str, Any], json.loads(request.content or b"{}"))
        if method == "getUpdates":
            return self._get_updates(body)
        if method == "sendMessage":
            return self._send(body)
        if method == "answerCallbackQuery":
            text = body.get("text")
            self.answered.append((str(body["callback_query_id"]), text))
            return _ok(True)
        if method == "editMessageText":
            found = next((s for s in self.sent if s.message_id == body["message_id"]), None)
            if found is None:
                return _error(400, "Bad Request: message to edit not found")
            if body["text"] == found.text and not found.buttons:
                return _error(400, "Bad Request: message is not modified")
            found.text = str(body["text"])
            markup = cast(dict[str, Any], body.get("reply_markup") or {})
            found.buttons = cast(list[list[dict[str, Any]]], markup.get("inline_keyboard", []))
            return _ok(True)
        return _error(404, "Not Found")

    def _send_photo(self, request: httpx2.Request) -> httpx2.Response:
        form = _form(request)
        caption = form.get("caption", b"").decode()
        if not form.get("photo"):
            return _error(400, "Bad Request: there is no photo in the request")
        if len(caption) > PHONE_CAPTION_MAX:
            return _error(400, "Bad Request: message caption is too long")
        sent = Sent(self._message_id(), int(form["chat_id"]), caption, [], None, photo=True)
        self.sent.append(sent)
        return _ok({"message_id": sent.message_id, "chat": {"id": sent.chat_id}})

    def _get_updates(self, body: dict[str, Any]) -> httpx2.Response:
        offset = body.get("offset")
        if isinstance(offset, int):
            self.pending = [u for u in self.pending if u["update_id"] >= offset]  # confirmados
        allowed = body.get("allowed_updates")
        if isinstance(allowed, list):
            kinds = set(cast(list[str], allowed))
            ready = [u for u in self.pending if kinds & set(u) or not (set(u) - {"update_id"})]
        else:
            ready = list(self.pending)
        return _ok(ready)

    def _send(self, body: dict[str, Any]) -> httpx2.Response:
        text = str(body.get("text", ""))
        if not text.strip():
            return _error(400, "Bad Request: message text is empty")
        if len(text) > PHONE_TEXT_MAX:
            return _error(400, "Bad Request: message is too long")
        markup = cast(dict[str, Any], body.get("reply_markup") or {})
        rows = cast(list[list[dict[str, Any]]], markup.get("inline_keyboard") or [])
        for row in rows:
            for button in row:
                if not 1 <= len(str(button.get("callback_data", "")).encode()) <= PHONE_DATA_MAX:
                    return _error(400, "Bad Request: BUTTON_DATA_INVALID")
        reply = cast(dict[str, Any], body.get("reply_parameters") or {}).get("message_id")
        sent = Sent(self._message_id(), int(body["chat_id"]), text, rows, reply)
        self.sent.append(sent)
        return _ok({"message_id": sent.message_id, "chat": {"id": sent.chat_id}, "text": text})


def _form(request: httpx2.Request) -> dict[str, bytes]:
    """Os campos de um formulário com arquivo, pelo nome."""
    kind = request.headers["content-type"].encode()
    parts = message_from_bytes(b"Content-Type: " + kind + b"\r\n\r\n" + request.content)
    found: dict[str, bytes] = {}
    for part in cast(list[Message], parts.get_payload()):
        name = part.get_param("name", header="content-disposition")
        found[str(name)] = cast(bytes, part.get_payload(decode=True))
    return found


def _ok(result: object) -> httpx2.Response:
    return httpx2.Response(200, json={"ok": True, "result": result})


def _error(code: int, description: str, retry_after: int | None = None) -> httpx2.Response:
    body: dict[str, Any] = {"ok": False, "error_code": code, "description": description}
    if retry_after is not None:
        body["parameters"] = {"retry_after": retry_after}
    return httpx2.Response(code, json=body)
