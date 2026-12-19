"""O telefone pelo Telegram (o M29, ADR-0098), diante do Telegram falso: a mensagem com botões e
citação, a leitura a partir do `offset`, os toques, o que não é texto nem botão, as recusas e o
token, que nunca aparece num erro."""

from pathlib import Path

import httpx2
import pytest

from campsverso_adapters import TelegramPhone
from campsverso_adapters.phone_fake_telegram import FakeTelegram
from campsverso_adapters.phone_telegram import update_of
from campsverso_ports import PhoneButton, PhoneError, PhoneMessage

ME, STRANGER = 4242, 777


def _phone(fake: FakeTelegram) -> TelegramPhone:
    return TelegramPhone(fake.token, fake.client())


async def test_a_mensagem_sai_com_os_botoes_um_por_linha_e_a_citacao() -> None:
    fake = FakeTelegram()
    phone = _phone(fake)
    asked = await phone.send(
        PhoneMessage(
            ME,
            "O Tiago pergunta no pedido 3: um arquivo por dia ou um só?",
            (PhoneButton("um por dia", "mao-001:1"), PhoneButton("um só", "mao-001:2")),
        )
    )
    said = await phone.send(PhoneMessage(ME, "Anotado.", reply_to=asked))
    first, second = fake.sent
    assert (first.message_id, second.message_id) == (asked, said)
    assert [[b["text"] for b in row] for row in first.buttons] == [["um por dia"], ["um só"]]
    assert first.buttons[1][0]["callback_data"] == "mao-001:2"
    assert (first.reply_to, second.reply_to, second.buttons) == (None, asked, [])
    await phone.aclose()


async def test_a_leitura_traz_texto_citacao_toque_e_o_resto_e_o_offset_confirma() -> None:
    fake = FakeTelegram()
    phone = _phone(fake)
    asked = await phone.send(PhoneMessage(ME, "Pergunta?", (PhoneButton("sim", "mao-001:1"),)))
    fake.says(ME, "/status")
    fake.says(ME, "Um só, com a data no nome.", reply_to=asked)
    fake.taps(ME, asked, "mao-001:1")
    fake.sticker(ME)
    fake.says(STRANGER, "oi, bot")  # a linha não filtra: quem confere a conversa é a central
    status, quoted, tap, sticker, stranger = await phone.updates(None, 0)
    assert (status.kind, status.text, status.chat_id, status.reply_to) == (
        "text",
        "/status",
        ME,
        None,
    )
    assert (quoted.kind, quoted.reply_to) == ("text", asked)
    assert (tap.kind, tap.data, tap.message_id, tap.chat_id) == ("button", "mao-001:1", asked, ME)
    assert tap.button_id is not None
    assert tap.text == ""
    assert (sticker.kind, sticker.chat_id, sticker.text) == ("other", ME, "")
    assert (stranger.chat_id, stranger.from_bot) == (STRANGER, False)
    ids = [u.update_id for u in (status, quoted, tap, sticker, stranger)]
    assert ids == sorted(ids)
    # Pedir a partir do seguinte confirma tudo o que veio antes: nada se repete.
    assert await phone.updates(ids[-1] + 1, 0) == []
    fake.says(ME, "/religar")
    (again,) = await phone.updates(ids[-1] + 1, 0)
    assert again.text == "/religar"
    assert fake.calls.count("getUpdates") == 3
    await phone.aclose()


async def test_o_toque_e_confirmado_e_a_pergunta_fecha_com_a_resposta() -> None:
    fake = FakeTelegram()
    phone = _phone(fake)
    asked = await phone.send(PhoneMessage(ME, "Pergunta?", (PhoneButton("sim", "mao-001:1"),)))
    fake.taps(ME, asked, "mao-001:1")
    (tap,) = await phone.updates(None, 0)
    assert tap.button_id is not None
    await phone.answer_button(tap.button_id, "Resposta enviada ao Tiago.")
    await phone.close(ME, asked, "Pergunta?\n\nRespondida: sim.")
    assert fake.answered == [(tap.button_id, "Resposta enviada ao Tiago.")]
    assert (fake.sent[0].text, fake.sent[0].buttons) == ("Pergunta?\n\nRespondida: sim.", [])
    with pytest.raises(PhoneError, match=r"editMessageText: recusado \(400"):
        await phone.close(ME, 999, "Outra.")
    await phone.aclose()


async def test_a_recusa_por_excesso_diz_quanto_esperar() -> None:
    fake = FakeTelegram()
    phone = _phone(fake)
    fake.refuse_next("sendMessage", 429, "Too Many Requests: retry after 7", retry_after=7)
    with pytest.raises(PhoneError) as refused:
        await phone.send(PhoneMessage(ME, "Oi"))
    assert refused.value.retry_after == 7.0
    assert "sendMessage: recusado (429" in str(refused.value)
    assert await phone.send(PhoneMessage(ME, "Oi")) == 1  # a seguinte passa
    await phone.aclose()


async def test_sem_rede_ou_com_o_servidor_fora_o_erro_diz_que_a_linha_caiu() -> None:
    """O plano do M32, §3: a central guarda a mensagem até a rede voltar."""
    fake = FakeTelegram()
    phone = _phone(fake)
    fake.refuse_next("sendMessage", 400, "Bad Request: chat not found")
    with pytest.raises(PhoneError) as refused:
        await phone.send(PhoneMessage(ME, "Oi"))
    assert not refused.value.offline  # uma recusa de verdade gasta as tentativas
    fake.refuse_next("sendMessage", 502, "Bad Gateway")
    with pytest.raises(PhoneError) as down:
        await phone.send(PhoneMessage(ME, "Oi"))
    assert down.value.offline
    fake.offline = True
    with pytest.raises(PhoneError) as cut:
        await phone.send(PhoneMessage(ME, "Oi"))
    assert cut.value.offline
    assert "a linha não respondeu (ConnectError)" in str(cut.value)
    fake.offline = False
    assert await phone.send(PhoneMessage(ME, "Oi")) == 1
    await phone.aclose()


async def test_os_limites_do_telegram_valem_no_falso() -> None:
    fake = FakeTelegram()
    phone = _phone(fake)
    with pytest.raises(PhoneError, match="too long"):
        await phone.send(PhoneMessage(ME, "x" * 4097))
    with pytest.raises(PhoneError, match="BUTTON_DATA_INVALID"):
        await phone.send(PhoneMessage(ME, "Oi", (PhoneButton("sim", "x" * 65),)))
    assert fake.sent == []
    await phone.aclose()


async def test_o_token_nunca_aparece_num_erro() -> None:
    fake = FakeTelegram()
    wrong = TelegramPhone("999:outro-segredo", fake.client())
    with pytest.raises(PhoneError) as refused:
        await wrong.send(PhoneMessage(ME, "Oi"))
    assert "401" in str(refused.value)
    assert "outro-segredo" not in repr(refused.value)

    def falls(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError(f"não conectou em {request.url}", request=request)

    down = TelegramPhone(
        fake.token,
        httpx2.AsyncClient(
            base_url="https://api.telegram.org", transport=httpx2.MockTransport(falls)
        ),
    )
    with pytest.raises(PhoneError) as lost:
        await down.updates(None, 0)
    assert str(lost.value) == "getUpdates: a linha não respondeu (ConnectError)"
    assert lost.value.__cause__ is None
    assert lost.value.__suppress_context__
    assert fake.token not in repr(lost.value)
    await wrong.aclose()
    await down.aclose()


def test_um_update_de_outro_tipo_so_avanca_a_leitura() -> None:
    edited = update_of({"update_id": 9, "edited_message": {"message_id": 1, "chat": {"id": ME}}})
    assert (edited.update_id, edited.kind, edited.chat_id) == (9, "other", None)
    by_bot = update_of(
        {
            "update_id": 10,
            "message": {
                "message_id": 2,
                "from": {"is_bot": True},
                "chat": {"id": ME},
                "text": "eco",
            },
        }
    )
    assert (by_bot.kind, by_bot.from_bot) == ("text", True)


async def test_a_foto_vai_com_o_texto_embaixo_e_sem_o_arquivo_vai_so_o_texto(
    tmp_path: Path,
) -> None:
    fake = FakeTelegram()
    phone = _phone(fake)
    photo = tmp_path / "tela.png"
    photo.write_bytes(b"\x89PNG\r\n\x1a\numa tela")
    await phone.send(PhoneMessage(ME, "O projeto passou na homologação.", photo=str(photo)))
    photo.unlink()
    await phone.send(PhoneMessage(ME, "Outra ponta passou.", photo=str(photo)))
    assert fake.calls == ["sendPhoto", "sendMessage"]
    assert [(s.chat_id, s.text, s.photo) for s in fake.sent] == [
        (ME, "O projeto passou na homologação.", True),
        (ME, "Outra ponta passou.", False),
    ]
