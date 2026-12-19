"""O telefone pelo Telegram (o M29, ADR-0098): a Bot API, pelo cliente HTTP do projeto (`httpx2`),
sem biblioteca nova (a decisão 1 do plano).

**O token** vem do `.env` (`TELEGRAM_BOT_TOKEN`), pela raiz de composição, e só vai no caminho de
cada chamada (`/bot<token>/<método>`). Ele nunca entra num erro: o erro leva o método, o código e a
descrição do Telegram, e a exceção do cliente HTTP, que poderia trazer o endereço, é cortada.

**A leitura** é o `getUpdates` com espera longa: só mensagens e toques em botões
(`allowed_updates`), e o resto que chegar vira `other`, para a central só avançar a leitura. Pedir
a partir de um `offset` confirma ao Telegram tudo o que veio antes dele.

**A mensagem** sai sem a prévia dos links, com os botões um por linha, e cita a mensagem
respondida quando há uma (`reply_parameters`, que não falha se a citada sumiu). Com uma foto, é o
`sendPhoto`, com o texto embaixo dela e em silêncio.
"""

import asyncio
import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, cast

import httpx2

from campsverso_ports import PHONE_CAPTION_MAX, PhoneError, PhoneMessage, PhoneUpdate

API = "https://api.telegram.org"
ALLOWED = ("message", "callback_query")
# A espera da chamada: a espera longa do Telegram e uma folga para a resposta chegar.
SLACK_SECONDS = 10.0


def _int(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


def _dict(value: object) -> dict[str, Any]:
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def update_of(raw: Mapping[str, Any]) -> PhoneUpdate:
    """Um update da Bot API como a porta o mostra."""
    update_id = int(raw["update_id"])
    message = _dict(raw.get("message"))
    if message:
        sender = _dict(message.get("from"))
        text = message.get("text")
        return PhoneUpdate(
            update_id,
            _int(_dict(message.get("chat")).get("id")),
            "text" if isinstance(text, str) else "other",
            text=text if isinstance(text, str) else "",
            reply_to=_int(_dict(message.get("reply_to_message")).get("message_id")),
            message_id=_int(message.get("message_id")),
            from_bot=sender.get("is_bot") is True,
        )
    button = _dict(raw.get("callback_query"))
    if button:
        held = _dict(button.get("message"))
        data = button.get("data")
        return PhoneUpdate(
            update_id,
            _int(_dict(held.get("chat")).get("id")),
            "button",
            data=data if isinstance(data, str) else "",
            message_id=_int(held.get("message_id")),
            button_id=str(button.get("id")),
            from_bot=_dict(button.get("from")).get("is_bot") is True,
        )
    return PhoneUpdate(update_id, None, "other")


def _read(path: str) -> bytes | None:
    """A foto, ou nada se o arquivo sumiu: o texto vai do mesmo jeito."""
    try:
        return Path(path).read_bytes()
    except OSError:
        return None


class TelegramPhone:
    def __init__(self, token: str, client: httpx2.AsyncClient) -> None:
        self._token = token
        self._client = client

    @classmethod
    def connect(cls, token: str, *, base_url: str = API) -> TelegramPhone:
        return cls(token, httpx2.AsyncClient(base_url=base_url, timeout=30.0))

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _call(
        self,
        method: str,
        payload: Mapping[str, Any],
        wait: float = 30.0,
        photo: bytes | None = None,
    ) -> Any:
        try:
            if photo is None:
                response = await self._client.post(
                    f"/bot{self._token}/{method}", json=dict(payload), timeout=wait
                )
            else:  # um arquivo vai num formulário, com os outros campos em texto
                response = await self._client.post(
                    f"/bot{self._token}/{method}",
                    data={
                        k: v if isinstance(v, str) else json.dumps(v) for k, v in payload.items()
                    },
                    files={"photo": ("tela.png", photo, "image/png")},
                    timeout=wait,
                )
        except httpx2.HTTPError as error:
            # Sem encadear: a exceção do cliente pode trazer o endereço, com o token nele.
            raise PhoneError(
                f"{method}: a linha não respondeu ({type(error).__name__})", offline=True
            ) from None
        try:
            body = _dict(response.json())
        except ValueError:
            raise PhoneError(
                f"{method}: a resposta não é JSON ({response.status_code})",
                offline=response.status_code >= 500,
            ) from None
        if body.get("ok") is not True:
            code = body.get("error_code", response.status_code)
            description = str(body.get("description", ""))[:200]
            retry = _dict(body.get("parameters")).get("retry_after")
            after = float(retry) if isinstance(retry, int | float) else None
            offline = isinstance(code, int) and code >= 500  # o servidor da linha fora do ar
            raise PhoneError(f"{method}: recusado ({code}: {description})", after, offline=offline)
        return body.get("result")

    async def send(self, message: PhoneMessage) -> int:
        payload: dict[str, Any] = {
            "chat_id": message.chat_id,
            "text": message.text,
            "link_preview_options": {"is_disabled": True},
        }
        if message.buttons:
            payload["reply_markup"] = {
                "inline_keyboard": [
                    [{"text": b.label, "callback_data": b.data}] for b in message.buttons
                ]
            }
        if message.reply_to is not None:
            payload["reply_parameters"] = {
                "message_id": message.reply_to,
                "allow_sending_without_reply": True,
            }
        photo = None if message.photo is None else await asyncio.to_thread(_read, message.photo)
        if photo is None:
            sent = _dict(await self._call("sendMessage", payload))
        else:
            del payload["text"], payload["link_preview_options"]
            payload |= {"caption": message.text[:PHONE_CAPTION_MAX], "disable_notification": True}
            sent = _dict(await self._call("sendPhoto", payload, wait=60.0, photo=photo))
        number = _int(sent.get("message_id"))
        if number is None:
            raise PhoneError("a mensagem mandada veio sem id")
        return number

    async def updates(self, offset: int | None, wait_seconds: int) -> Sequence[PhoneUpdate]:
        payload: dict[str, Any] = {"timeout": wait_seconds, "allowed_updates": list(ALLOWED)}
        if offset is not None:
            payload["offset"] = offset
        result = await self._call("getUpdates", payload, wait=wait_seconds + SLACK_SECONDS)
        raw = cast(list[Any], result) if isinstance(result, list) else []
        return [update_of(_dict(item)) for item in raw if "update_id" in _dict(item)]

    async def answer_button(self, button_id: str, text: str | None = None) -> None:
        payload: dict[str, Any] = {"callback_query_id": button_id}
        if text:
            payload["text"] = text[:200]
        await self._call("answerCallbackQuery", payload)

    async def close(self, chat_id: int, message_id: int, text: str) -> None:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "link_preview_options": {"is_disabled": True},
            "reply_markup": {"inline_keyboard": []},
        }
        await self._call("editMessageText", payload)
