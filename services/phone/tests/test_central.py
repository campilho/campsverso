"""A central do telefone (o M29, ADR-0098; o plano, §3): as mãos viram mensagens, a régua do robô
antes de sair, os toques e as respostas viram o comando, o pareamento e o fusível."""

from datetime import UTC, date, datetime, timedelta
from itertools import count
from pathlib import Path
from typing import Any

from campsverso_adapters import (
    ContractValidator,
    FakeWallClock,
    InMemoryBus,
    MemoryBlobStore,
    MemoryDaySummary,
    MemoryPhoneCheck,
    MemoryPhoneLedger,
    MemoryTelemetry,
    SequentialUuid7Ids,
    TelegramPhone,
)
from campsverso_adapters.phone_fake_telegram import USER, FakeTelegram
from campsverso_contracts import subject
from campsverso_phone.central import (
    ANSWER,
    BUDGET_SET,
    CALL_FAILED,
    ENTERED,
    LIMIT_REACHED,
    MEETING_CLOSED,
    NOTE,
    PAIR,
    PAUSE,
    PAUSE_REQUESTED,
    PHONED,
    QUESTION_ANSWER,
    QUESTION_ANSWERED,
    QUESTION_RAISED,
    RECEIVED,
    SENT,
    SWITCH,
    VISIT_CLOSE,
    VISIT_CLOSED,
    VISIT_OPEN,
    VISIT_OPENED,
    WORLD_KEY,
    PhoneCentral,
    closing,
    hand_text,
)
from campsverso_phone.line import LineRules
from campsverso_phone.pairing import Pairing
from campsverso_tools.contracts import catalog
from campsverso_tools.contracts.validation import MessageValidator

W = "office-campsverso-04"
# Uma segunda-feira, 10h em São Paulo: dentro do expediente da linha.
MONDAY = datetime(2026, 12, 7, 13, 0, tzinfo=UTC)


_SEQ = count(1)  # o seq de cada fato do kernel, que a projeção do mundo confere
VALIDATOR = ContractValidator()
CONTRACTS = catalog.find_contracts_dir(Path(__file__).resolve().parent)
MESSAGES = MessageValidator(catalog.load(CONTRACTS))


def _fact(kind: str, /, **data: Any) -> dict[str, Any]:
    seq = next(_SEQ)
    return {
        "specversion": "1.0",
        "id": f"01a12d2b-6c90-7a01-8b16-{seq:012x}",
        "source": f"/kernel/{W}",
        "type": kind if kind.startswith("campsverso.") else f"campsverso.office.hand.{kind}.v1",
        "worldid": W,
        "cartridge": "office_campsverso",
        "seq": seq,
        "data": data,
    }


def _phoned(hand: str = "mao-001", **extra: Any) -> dict[str, Any]:
    """O gerente levou a mão ao telefone (o passo 4): o fato traz a pergunta inteira."""
    data: dict[str, Any] = {
        "hand_id": hand,
        "number": int(hand[-3:]),
        "avatar_id": "livia",
        "ticket_id": "pedido-004",
        "ticket_number": 4,
        "by": "gerente",
        "question": "Um arquivo por dia, ou um arquivo só?",
        "options": ["Um arquivo por dia", "Um arquivo só"],
        "fallback": "Faço um arquivo por dia.",
    }
    return _fact("phoned", **(data | extra))


class Office:
    def __init__(
        self,
        *,
        paired: bool = True,
        refuse: tuple[str, ...] = (),
        rules: LineRules | None = None,
        summary: MemoryDaySummary | None = None,
    ) -> None:
        self.clock = FakeWallClock(MONDAY)
        self.bus = InMemoryBus()
        self.telegram = FakeTelegram()
        self.ledger = MemoryPhoneLedger()
        if paired:
            self.ledger.pair(USER)
        self.check = MemoryPhoneCheck(refuse)
        self.telemetry = MemoryTelemetry()
        self.pairing = Pairing()
        self.blobs = MemoryBlobStore()
        self.central = PhoneCentral(
            W,
            self.bus,
            TelegramPhone(self.telegram.token, self.telegram.client()),
            self.ledger,
            self.check,
            self.clock,
            SequentialUuid7Ids(),
            self.telemetry,
            names={"livia": "Lívia"},
            caller_names={"gerente": "Camps"},
            rules=rules or LineRules(),
            pairing=self.pairing,
            blobs=self.blobs,
            summary=summary,
        )

    def answers(self) -> list[dict[str, Any]]:
        return [dict(e["data"]) for s, e in self.bus.published if s == subject(ANSWER, W)]

    def commands(self, kind: str) -> list[dict[str, Any]]:
        """Os envelopes dos comandos deste tipo que a central mandou."""
        return [dict(e) for s, e in self.bus.published if s == subject(kind, W)]

    def facts(self, kind: str) -> list[dict[str, Any]]:
        """Os dados dos fatos deste tipo que a central publicou, conferidos pelo contrato."""
        found = self.commands(kind)
        for envelope in found:
            assert VALIDATOR.validate(envelope, subject(kind, W)) == [], envelope
        return [dict(e["data"]) for e in found]

    async def says(self, text: str) -> str:
        """O usuário escreve; a central lê e manda o que pode. Devolve a última mensagem dela."""
        self.telegram.says(USER, text)
        await self.central.listen(0)
        await self.central.pump()
        return self.telegram.sent[-1].text


def test_a_mensagem_diz_quem_pergunta_e_cabe_na_regua() -> None:
    text = hand_text("Lívia", 4, "Um arquivo por dia?", "Faço um por dia.")
    assert text == (
        "Lívia pergunta no pedido 4:\nUm arquivo por dia?\n\nSe ninguém responder: Faço um por dia."
    )
    long = hand_text("Lívia", 4, "p" * 900, "f" * 900)
    assert len(long) <= 1000
    assert "p" * 599 + "…" in long  # a pergunta guarda 600; o plano encurta primeiro
    assert "Se ninguém responder: fff" in long
    assert long.endswith("…")


async def test_a_mao_ligada_passa_pelo_robo_e_sai_com_os_botoes() -> None:
    office = Office()
    await office.central.start()
    await office.bus.publish(subject(PHONED, W), _phoned())
    assert office.check.checked == [
        (
            "livia",
            4,
            hand_text(
                "Lívia", 4, "Um arquivo por dia, ou um arquivo só?", "Faço um arquivo por dia."
            ),
            ("Um arquivo por dia", "Um arquivo só"),
        )
    ]
    assert await office.central.pump() == 1
    (sent,) = office.telegram.sent
    assert sent.chat_id == USER
    assert sent.text.startswith("Lívia pergunta no pedido 4:")
    assert [b["callback_data"] for row in sent.buttons for b in row] == ["mao-001:1", "mao-001:2"]
    assert await office.central.pump() == 0  # uma vez só


async def test_a_mao_so_levantada_ou_ligada_por_outro_fica_na_tela() -> None:
    """A central manda a mão que o gerente levou ao telefone (o passo 4): a mão levantada, sem a
    ligação, e a ligada por quem não está em `phone.callers` não saem."""
    office = Office()
    raised = _phoned()
    raised["type"] = "campsverso.office.hand.raised.v1"
    await office.central.on_hand(raised)
    await office.central.on_hand(_phoned("mao-002", by="vigia"))
    assert office.check.checked == []
    assert office.ledger.queued() == []
    assert ("warning", "phone.not_a_caller", {"hand_id": "mao-002", "by": "vigia"}) in (
        office.telemetry.records
    )


async def test_sem_telefone_pareado_a_mao_fica_so_na_tela() -> None:
    office = Office(paired=False)
    await office.central.on_hand(_phoned())
    assert office.check.checked == []
    assert office.ledger.queued() == []
    assert "phone.unpaired" in office.telemetry.events()


def _plan_hand(estado: str = "aberta") -> dict[str, Any]:
    """A pergunta do plano como a projeção do mundo a guarda (o ensaio do M39, 24/dez)."""
    return {
        "kind": "hand",
        "attributes": {
            "numero": 1,
            "dev": "gerente",
            "pedido": "pedido-005",
            "pedido_numero": 5,
            "pergunta": "O plano tem 5 pedidos em fila.",
            "opcoes": "Aprovar o plano\nVejo na tela",
            "se_ninguem_responder": None,
            "estado": estado,
            "ligada": "gerente",
            "assunto": "plano",
        },
    }


async def test_a_mao_ligada_antes_do_pareamento_sai_ao_parear() -> None:
    """O mundo novo nasce sem telefone pareado, e o gerente liga uma vez por mão: a ligação de
    antes do pareamento sai quando o telefone é pareado, e a mão respondida na tela, não."""
    office = Office(paired=False)
    office.central.world.entities["mao-001"] = _plan_hand()
    office.central.world.entities["mao-002"] = _plan_hand("respondida")
    await office.central.on_hand(_phoned("mao-001", avatar_id="gerente", ticket_number=5))
    assert office.ledger.queued() == []
    office.pairing.offer("AJ9YAJ9Y", office.clock.now())
    office.telegram.says(USER, "/start AJ9YAJ9Y")
    await office.central.listen(0)
    assert await office.central.pump() == 2
    first, hand = office.telegram.sent
    assert first.text.startswith("Telefone ligado")
    assert hand.text == "Camps pergunta no pedido 5:\nO plano tem 5 pedidos em fila."
    assert [b["callback_data"] for row in hand.buttons for b in row] == ["mao-001:1", "mao-001:2"]
    await office.central.ring_missed()  # de novo: o livro já tem a mão
    assert await office.central.pump() == 0


async def test_a_subida_ja_pareada_manda_a_mao_perdida_uma_vez() -> None:
    """O telefone pareado depois da ligação, numa central sem o conserto: a subida seguinte manda
    a mão; a que o robô barrar não volta a cada subida."""
    office = Office(refuse=("fila",))
    office.central.world.entities["mao-001"] = _plan_hand()
    await office.central.start()
    assert "phone.missed" in office.telemetry.events()
    assert office.ledger.queued() == []  # o robô barrou
    await office.central.stop()
    checked = len(office.check.checked)
    await office.central.start()
    assert len(office.check.checked) == checked  # a marca: o robô não confere de novo
    await office.central.stop()
    clean = Office()
    clean.central.world.entities["mao-001"] = _plan_hand()
    await clean.central.start()
    assert await clean.central.pump() == 1
    await clean.central.stop()


async def test_o_robo_recusa_e_a_mensagem_nao_sai() -> None:
    office = Office(refuse=("arquivo",))
    await office.central.on_hand(_phoned())
    assert office.ledger.queued() == []
    assert "phone.refused" in office.telemetry.events("warning")
    (limit,) = office.facts(LIMIT_REACHED)  # a trava, sem o texto barrado
    assert (limit["limit"], limit["who"], limit["outcome"], limit["about"]) == (
        "linha_robo",
        "livia",
        "barrou",
        "mao-001",
    )
    assert "pergunta" not in limit["detail"].lower()


async def test_o_toque_no_botao_vira_o_comando_da_resposta() -> None:
    office = Office()
    await office.central.on_hand(_phoned())
    await office.central.pump()
    office.telegram.taps(USER, office.telegram.sent[0].message_id, "mao-001:2")
    assert await office.central.listen(0) == 1
    assert office.answers() == [{"hand_id": "mao-001", "option": 2}]
    (envelope,) = office.commands(ANSWER)
    assert (envelope["actor"], envelope["provenance"]) == ("system/phone", "real")
    assert envelope["cartridge"] == "office_campsverso"
    assert office.telegram.answered  # o toque não fica girando no celular
    assert await office.central.listen(0) == 0  # o offset andou: o toque não se repete


async def test_a_resposta_citando_a_pergunta_vira_texto() -> None:
    office = Office()
    await office.central.on_hand(_phoned())
    await office.central.pump()
    office.telegram.says(
        USER, "  Um só, com a data no nome.  ", reply_to=office.telegram.sent[0].message_id
    )
    await office.central.listen(0)
    assert office.answers() == [{"hand_id": "mao-001", "text": "Um só, com a data no nome."}]


async def test_um_recado_solto_vai_ao_kernel_e_nao_responde_nada() -> None:
    office = Office()
    await office.central.on_hand(_phoned())
    await office.central.pump()
    office.telegram.says(USER, "oi")
    office.telegram.says(USER, "oi de novo", reply_to=12345)
    office.telegram.taps(USER, office.telegram.sent[0].message_id, "qualquer-coisa")
    await office.central.listen(0)
    assert office.answers() == []
    assert "phone.bad_button" in office.telemetry.events("warning")
    # O texto solto, ou citando o que não é uma pergunta, é um recado: vai ao kernel, sem resposta.
    assert [e["data"] for e in office.commands(NOTE)] == [{"text": "oi"}, {"text": "oi de novo"}]
    assert await office.central.pump() == 0
    office.clock.advance(31)
    assert await office.central.pump() == 0  # o recado sem recusa não volta nem depois


async def test_a_mao_respondida_na_tela_fecha_a_pergunta_ou_cancela() -> None:
    office = Office()
    await office.central.on_hand(_phoned("mao-001"))
    await office.central.pump()
    await office.central.on_hand(_phoned("mao-002"))  # ainda na fila
    screen = {"avatar_id": "livia", "channel": "screen", "answer": "Um arquivo só"}
    await office.central.on_hand(_fact("answered", hand_id="mao-001", **screen))
    await office.central.on_hand(_fact("expired", hand_id="mao-002", avatar_id="livia"))
    asked = office.telegram.sent[0]
    assert asked.buttons == []  # a pergunta fica, sem os botões e com o fim dela (o passo 7b)
    assert asked.text.endswith("\n\nRespondida na tela: Um arquivo só.")
    assert asked.text.startswith("Lívia pergunta no pedido 4:")
    canceled = office.ledger.row("mao-002")
    assert canceled is not None
    assert canceled.state == "canceled"
    assert await office.central.pump() == 0


async def test_a_pergunta_no_celular_diz_a_resposta_ou_que_venceu() -> None:
    """O passo 7b: o toque num botão não deixava o texto no celular, e a pergunta ficava sem dizer
    o que foi escolhido. Agora a mensagem é reescrita, também a que não tinha botões."""
    office = Office()
    await office.central.on_hand(_phoned("mao-001"))
    await office.central.on_hand(_phoned("mao-002", options=None))
    await office.central.on_hand(_phoned("mao-003"))
    await office.central.pump()
    phone = {"avatar_id": "livia", "channel": "phone"}
    await office.central.on_hand(_fact("answered", hand_id="mao-001", answer="Amanhã", **phone))
    late = {"avatar_id": "livia", "outcome": "dropped"}
    await office.central.on_hand(_fact("expired", hand_id="mao-002", **late))
    late = {"avatar_id": "livia", "outcome": "fallback"}
    await office.central.on_hand(_fact("expired", hand_id="mao-003", **late))
    ends = [m.text.rsplit("\n\n", 1)[1] for m in office.telegram.sent]
    assert ends == [
        "Respondida: Amanhã.",
        "Venceu sem resposta: Lívia larga o pedido.",
        "Venceu sem resposta: Lívia segue o plano.",
    ]
    assert all(m.buttons == [] for m in office.telegram.sent)
    # A edição recusada (a mensagem apagada no celular) fica no registro, e a central segue.
    office.telegram.refuse_next("editMessageText", 400, "Bad Request: message to edit not found")
    await office.central.on_hand(_phoned("mao-004"))
    await office.central.pump()
    await office.central.on_hand(_fact("answered", hand_id="mao-004", answer="Sim!", **phone))
    assert "phone.close_failed" in office.telemetry.events("warning")


def test_o_fim_da_pergunta_nao_repete_a_pontuacao() -> None:
    answered = {"channel": "phone", "answer": "Pode ser amanhã?"}
    assert closing("Kenji", answered, True) == "Respondida: Pode ser amanhã?"
    answered = {"channel": "screen", "answer": "Sim"}
    assert closing("Kenji", answered, True) == "Respondida na tela: Sim."


async def test_o_pareamento_so_pelo_codigo_da_tela() -> None:
    office = Office(paired=False)
    office.pairing.offer("AJ9YAJ9Y", office.clock.now())
    office.telegram.says(999, "/start AAAAAAAA")
    office.telegram.says(999, "/start AJ9YAJ9Y")
    await office.central.listen(0)
    assert office.ledger.paired() == 999
    assert await office.central.pump() == 1
    assert office.telegram.sent[0].text.startswith("Telefone ligado")
    assert ("info", "phone.pairing", {"claim": "wrong"}) in office.telemetry.records
    assert all("AJ9YAJ9Y" not in str(fields) for _, _, fields in office.telemetry.records)


async def test_outra_conversa_nao_responde_mao_nenhuma() -> None:
    office = Office()
    await office.central.on_hand(_phoned())
    await office.central.pump()
    office.telegram.taps(999, office.telegram.sent[0].message_id, "mao-001:1")
    office.telegram.says(999, "oi")
    await office.central.listen(0)
    assert office.answers() == []
    assert "phone.stranger" in office.telemetry.events()
    # Uma trava a cada 10 minutos, sem o chat de fora; nada do que ele mandou vira fato recebido.
    assert office.facts(LIMIT_REACHED) == [
        {"limit": "linha_estranho", "who": "linha", "outcome": "ignorou"}
    ]
    assert office.facts(RECEIVED) == []


async def test_a_mensagem_que_tentou_antes_da_queda_nao_sai_de_novo() -> None:
    office = Office()
    await office.central.on_hand(_phoned())
    office.ledger.attempt("mao-001")  # a central caiu no meio do envio
    again = PhoneCentral(
        W,
        office.bus,
        TelegramPhone(office.telegram.token, office.telegram.client()),
        office.ledger,
        office.check,
        office.clock,
        SequentialUuid7Ids(),
        office.telemetry,
    )
    assert await again.pump() == 0
    assert "phone.unknown_outcome" in office.telemetry.events("warning")


async def test_o_fusivel_de_entrada_para_a_linha_ate_o_religar() -> None:
    office = Office(rules=LineRules(in_burst=2))
    await office.central.on_hand(_phoned(options=["Um", "Outro"]))
    await office.central.pump()
    question = office.telegram.sent[0].message_id
    for word in ("a", "b", "c"):  # o terceiro abre o fusível
        office.telegram.says(USER, word)
    office.telegram.taps(USER, question, "mao-001:1")
    await office.central.listen(0)
    assert office.answers() == []  # com a linha parada, o toque não responde
    assert office.telegram.answered[-1][1] == "A linha está parada."
    assert office.ledger.blown() is not None
    assert await office.central.pump() == 1  # o alarme sai com o fusível aberto
    assert office.telegram.sent[-1].text.startswith("Fusível aberto: 3 mensagens chegando")
    office.telegram.says(USER, "/religar")
    await office.central.listen(0)
    assert office.ledger.blown() is None
    assert await office.central.pump() == 1
    assert office.telegram.sent[-1].text == "Linha religada. Pedi à guarda para religar as mentes."
    assert office.facts(LIMIT_REACHED) == [
        {
            "limit": "fusivel_entrada",
            "who": "linha",
            "outcome": "abriu",
            "threshold": 2,
            "value": 3,
        },
        {"limit": "fusivel_entrada", "who": "linha", "outcome": "fechou"},
    ]
    (switch,) = [e["data"] for s, e in office.bus.published if s == subject(SWITCH, W)]
    assert switch == {"on": True, "reason": "o /religar do telefone"}
    office.telegram.taps(USER, question, "mao-001:2")
    await office.central.listen(0)
    assert office.answers() == [{"hand_id": "mao-001", "option": 2}]


async def test_o_fusivel_de_saida_segura_a_fila_e_avisa() -> None:
    office = Office(rules=LineRules(out_burst=1))
    await office.central.on_hand(_phoned("mao-001"))
    await office.central.on_hand(_phoned("mao-002"))
    assert await office.central.pump() == 2  # a primeira mão e o alarme; a segunda espera
    assert office.telegram.sent[-1].text.startswith("Fusível aberto: 2 mensagens saindo")
    assert [r.key for r in office.ledger.queued()] == ["mao-002"]
    assert "phone.fuse" in office.telemetry.events("error")
    assert office.facts(LIMIT_REACHED) == [
        {"limit": "fusivel_saida", "who": "linha", "outcome": "abriu", "threshold": 1, "value": 2}
    ]
    # O fusível fica aberto numa subida: a central nova não manda a segunda mão.
    again = PhoneCentral(
        W,
        office.bus,
        TelegramPhone(office.telegram.token, office.telegram.client()),
        office.ledger,
        office.check,
        office.clock,
        SequentialUuid7Ids(),
        office.telemetry,
    )
    assert again.line.blown is not None
    assert await again.pump() == 0


async def test_a_mao_fora_do_horario_espera_as_oito() -> None:
    office = Office()
    office.clock.advance(12 * 3600)  # 22h em São Paulo
    await office.central.on_hand(_phoned())
    assert await office.central.pump() == 0
    assert "phone.waiting" in office.telemetry.events()
    office.clock.advance(10 * 3600)  # 8h do dia seguinte
    assert await office.central.pump() == 1


def _pair(at: datetime) -> dict[str, Any]:
    """O "Ligar o telefone" da tela do operador (o passo 7), como o gateway o manda."""
    seq = next(_SEQ)
    return {
        "specversion": "1.0",
        "id": f"01a12d2b-6c90-7a02-8b16-{seq:012x}",
        "source": f"/gateway/{W}",
        "type": PAIR,
        "time": at.isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "datacontenttype": "application/json",
        "dataschema": "contracts://commands/ops/phone.pair.v1",
        "worldid": W,
        "cartridge": "office_campsverso",
        "seq": seq,
        "provenance": "simulated",
        "visibility": "observer",
        "actor": "human/operador",
        "data": {"reason": "pela tela do operador"},
    }


def _codes(*codes: str) -> Office:
    """Um escritório sem telefone pareado, com os códigos que o sorteio vai dar."""
    given = iter(codes)
    office = Office(paired=False)
    office.central = PhoneCentral(
        W,
        office.bus,
        TelegramPhone(office.telegram.token, office.telegram.client()),
        office.ledger,
        office.check,
        office.clock,
        SequentialUuid7Ids(),
        office.telemetry,
        codes=lambda: next(given),
    )
    return office


def _signals(office: Office) -> list[dict[str, Any]]:
    """O sinal de vida da central, conferido pelo contrato da mensagem."""
    found = [dict(m) for s, m in office.bus.announced if s == f"campsverso.{W}.live.phone"]
    for message in found:
        assert MESSAGES.validate(message) == [], message
    return found


async def test_o_ligar_o_telefone_da_tela_mostra_o_codigo_so_no_sinal_de_vida() -> None:
    """O passo 7: a tela pede, e a central gera o código e o põe no sinal de vida, que nenhum
    stream guarda. O código não vai a fato nem ao registro."""
    office = _codes("AJ9YAJ9Y", "BBBBBBBB")
    await office.central.start()
    await office.central.announce()
    assert _signals(office)[-1] == {
        "type": "campsverso.live.phone.v1",
        "worldid": W,
        "paired": False,
        "pulse_seconds": 5.0,
        "sent_at": "2026-12-07T13:00:00.000Z",
    }
    await office.bus.publish(subject(PAIR, W), _pair(office.clock.now()))
    signal = _signals(office)[-1]
    assert (signal["code"], signal["expires_at"]) == ("AJ9YAJ9Y", "2026-12-07T13:10:00.000Z")
    office.clock.advance(60)  # um segundo clique, com o código valendo: o mesmo
    await office.bus.publish(subject(PAIR, W), _pair(office.clock.now()))
    assert _signals(office)[-1]["code"] == "AJ9YAJ9Y"
    office.clock.advance(600)  # venceu: o sinal o tira, e um clique novo dá outro
    await office.central.announce()
    assert "code" not in _signals(office)[-1]
    await office.bus.publish(subject(PAIR, W), _pair(office.clock.now()))
    assert _signals(office)[-1]["code"] == "BBBBBBBB"
    office.telegram.says(777, "/start bbbbbbbb")
    await office.central.listen(0)
    assert office.ledger.paired() == 777
    assert _signals(office)[-1]["paired"] is True
    assert "code" not in _signals(office)[-1]
    published = str(office.bus.published)
    records = str(office.telemetry.records)
    assert all(code not in published + records for code in ("AJ9YAJ9Y", "BBBBBBBB"))
    await office.central.stop()


async def test_o_pedido_velho_ou_com_o_telefone_pareado_nao_da_codigo() -> None:
    """O pedido que esperou a central subir não acende um código que ninguém está olhando; com o
    telefone pareado, nenhum código, e a tela só recebe o "ligado" de novo."""
    office = _codes("AJ9YAJ9Y")
    assert office.central.on_pair(_pair(office.clock.now() - timedelta(minutes=2))) is False
    assert office.central.line_pulse().get("code") is None
    assert ("info", "phone.pairing_stale") in [(k, n) for k, n, _ in office.telemetry.records]
    office.ledger.pair(USER)
    assert office.central.on_pair(_pair(office.clock.now())) is True
    pulse = office.central.line_pulse()
    assert pulse["paired"] is True
    assert "code" not in pulse
    assert not office.pairing.waiting


async def test_cinco_chutes_queimam_o_codigo_e_a_tela_fica_sem_ele() -> None:
    office = _codes("AJ9YAJ9Y")
    await office.central.start()
    await office.bus.publish(subject(PAIR, W), _pair(office.clock.now()))
    assert _signals(office)[-1]["code"] == "AJ9YAJ9Y"
    for _ in range(5):
        office.telegram.says(999, "/start AAAAAAAA")
    await office.central.listen(0)
    assert office.ledger.paired() is None
    assert "code" not in _signals(office)[-1]
    await office.central.stop()


def _pulse(*exceeded: str, total: float = 40.0) -> dict[str, Any]:
    return {
        "type": "campsverso.live.budget.v1",
        "worldid": W,
        "limits": {"usd_per_sim_day": 12.0, "usd_per_ticket": 3.0, "usd_total": total},
        "spent_total_usd": 41.0,
        "spent_day_usd": 12.4,
        "day": 4,
        "exceeded": list(exceeded),
        "pulse_seconds": 5,
        "sent_at": "2026-12-07T13:00:00.000Z",
    }


async def test_o_primeiro_sinal_da_guarda_so_marca_o_que_ja_estava_estourado() -> None:
    office = Office()
    office.central.on_budget(_pulse("pedido-002"))  # estourou semana passada
    assert office.central.guard is not None
    assert await office.central.pump() == 0
    office.central.on_budget(_pulse("pedido-002", "day"))
    office.central.on_budget(_pulse("pedido-002", "day"))  # o sinal se repete a cada 5 s
    assert await office.central.pump() == 1
    assert office.telegram.sent[-1].text.startswith("Bateu o teto do dia: US$ 12,40")
    office.central.on_budget(_pulse("pedido-002", "day", "total"))
    office.central.on_budget(_pulse("pedido-002", "day", "total", total=60.0))  # subiu e estourou
    assert await office.central.pump() == 2
    assert [m.text[:25] for m in office.telegram.sent[-2:]] == ["Bateu o teto total do mun"] * 2


async def test_o_alarme_sai_a_noite_e_fora_da_cota() -> None:
    office = Office(rules=LineRules(daily=0))
    office.clock.advance(12 * 3600)  # 22h em São Paulo: as mãos esperam, os alarmes não
    office.central.on_budget(_pulse())
    office.central.on_budget(_pulse("total"))
    assert await office.central.pump() == 1


async def test_sem_telefone_o_alarme_fica_marcado_e_nao_chega_depois() -> None:
    office = Office(paired=False)
    office.central.on_budget(_pulse())
    office.central.on_budget(_pulse("day"))
    office.ledger.pair(USER)
    office.central.on_budget(_pulse("day"))
    assert await office.central.pump() == 0


async def test_o_sinal_que_nao_e_da_guarda_nao_muda_nada() -> None:
    office = Office()
    office.central.on_budget({"type": "campsverso.live.kernel.v1", "exceeded": ["day"]})
    assert office.central.guard is None
    assert office.ledger.mark("guarda") is None


async def test_o_diario_do_supervisor_avisa_so_o_que_veio_depois_da_primeira_leitura() -> None:
    office = Office()
    old = {"at": "2026-12-07T09:00:00-03:00", "step": "recusou", "commit": "aaaaaaaaa"}
    office.central.on_journal([old])  # a primeira leitura: o diário de antes fica nele
    assert await office.central.pump() == 0
    office.clock.advance(60)
    new = [
        old,
        {"at": "2026-12-07T10:00:30-03:00", "step": "caiu", "commit": "bbbbbbb"},
        {
            "at": "2026-12-07T10:00:40-03:00",
            "step": "voltou",
            "commit": "ccccccccc",
            "to": "aaaaaaaaa",
            "reason": "caiu: kernel",
        },
        {"at": "sem hora", "step": "recusou"},
    ]
    office.central.on_journal(new)
    office.central.on_journal(new)  # lido de novo: nada de novo
    assert await office.central.pump() == 1
    assert office.telegram.sent[-1].text == (
        "A versão ccccccc falhou ao subir (caiu), e o escritório voltou para a aaaaaaa."
    )


# ---------------------------------------------------------------- os comandos (o passo 5)


async def test_o_estado_responde_a_qualquer_hora_sem_modelo() -> None:
    office = Office()
    office.clock.advance(13 * 3600)  # 23:00 em São Paulo, fora do horário das mãos
    text = await office.says("/estado")
    assert "Ninguém na sala." in text
    assert "Linha: 0 de 20 mensagens hoje." in text
    assert "phone.command" in office.telemetry.events("info")


async def test_o_parar_puxa_o_freio_na_guarda() -> None:
    office = Office()
    assert await office.says("/parar") == (
        "Parei as mentes dos devs: a rotina conduz até o /religar."
    )
    (switch,) = office.commands(SWITCH)
    assert switch["data"] == {"on": False, "reason": "o /parar do telefone"}
    assert switch["actor"] == "system/phone"
    office.central.on_budget(_pulse() | {"stopped": True})
    assert await office.says("/religar") == "As mentes voltam a ligar."
    assert [e["data"]["on"] for e in office.commands(SWITCH)] == [False, True]


async def test_quieto_a_pergunta_espera_e_o_alarme_passa() -> None:
    office = Office()
    text = await office.says("/quieto 2")
    assert text.startswith("Quieto até as 12:00: as perguntas dos devs esperam")
    await office.central.on_hand(_phoned())
    assert await office.central.pump() == 0
    office.central.on_budget(_pulse())
    office.central.on_budget(_pulse("total", total=60.0))  # o teto que subiu e estourou de novo
    assert await office.central.pump() == 1
    assert office.telegram.sent[-1].text.startswith("Bateu o teto total")
    # A central que sobe de novo continua quieta: a marca fica no livro.
    again = PhoneCentral(
        W,
        office.bus,
        TelegramPhone(office.telegram.token, office.telegram.client()),
        office.ledger,
        office.check,
        office.clock,
        SequentialUuid7Ids(),
        office.telemetry,
    )
    assert again.line.quiet(office.clock.now()) is not None
    assert await office.says("/quieto 0") == (
        "A linha voltou a tocar: as perguntas que esperavam saem agora."
    )
    assert office.telegram.sent[-2].text.startswith("Lívia pergunta no pedido 4")


async def test_o_abrir_responde_com_o_fato_do_kernel_e_o_que_sobra_do_teto() -> None:
    office = Office()
    office.central.on_budget(_pulse())
    office.telegram.says(USER, "/abrir Lívia")
    await office.central.listen(0)
    (opening,) = office.commands(VISIT_OPEN)
    assert opening["data"] == {"devs": ["livia"]}
    assert await office.central.pump() == 0  # a resposta espera o kernel
    fact = _fact(VISIT_OPENED, by="gerente", devs=["livia"], opening=1)
    office.central.on_fact(fact | {"causationid": opening["id"]})
    await office.central.pump()
    assert office.telegram.sent[-1].text == (
        "Abri o escritório pelo telefone (a abertura 1 de hoje). Chamei: Lívia; chegam em poucos "
        "minutos. Do teto do dia, sobram US$ 12,00. O /fechar manda todos embora."
    )
    office.telegram.says(USER, "/fechar")
    await office.central.listen(0)
    (closing,) = office.commands(VISIT_CLOSE)
    assert closing["data"] == {}
    office.central.on_fact(
        _fact(VISIT_CLOSED, by="gerente", reason="fechado") | {"causationid": closing["id"]}
    )
    await office.central.pump()
    assert office.telegram.sent[-1].text == (
        "Fechei o escritório: quem o /abrir chamou foi para casa."
    )


async def test_a_recusa_do_kernel_volta_ao_celular() -> None:
    office = Office()
    office.telegram.says(USER, "/abrir")
    await office.central.listen(0)
    (opening,) = office.commands(VISIT_OPEN)
    detail = "o escritório já está aberto pelo telefone"
    office.central.on_rejected(
        {"command_id": opening["id"], "reason": "wrong_state", "detail": detail}
    )
    await office.central.pump()
    assert office.telegram.sent[-1].text == "O escritório já está aberto pelo telefone."
    office.telegram.says(USER, "/abrir")
    await office.central.listen(0)
    second = office.commands(VISIT_OPEN)[-1]
    office.central.on_rejected(
        {"command_id": second["id"], "reason": "office_hours", "detail": "no expediente"}
    )
    await office.central.pump()
    text = office.telegram.sent[-1].text
    assert text.startswith("O escritório está no expediente: não precisa abrir.\n\nEscritório")
    office.central.on_rejected({"command_id": "outro", "reason": "wrong_state", "detail": "x"})
    assert await office.central.pump() == 0  # a recusa de outro comando não é da central


async def test_o_kernel_que_nao_responde_vira_aviso_e_a_resposta_recusada_tambem() -> None:
    office = Office()
    office.telegram.says(USER, "/fechar")
    await office.central.listen(0)
    office.clock.advance(31)
    await office.central.pump()
    assert office.telegram.sent[-1].text == (
        "O escritório não respondeu ao /fechar: pode estar fora do ar."
    )
    await office.central.on_hand(_phoned(options=["Um", "Outro"]))
    await office.central.pump()
    office.telegram.taps(USER, office.telegram.sent[-1].message_id, "mao-001:1")
    await office.central.listen(0)
    (answer,) = office.commands(ANSWER)
    office.central.on_rejected(
        {"command_id": answer["id"], "reason": "wrong_state", "detail": "a mão já venceu"}
    )
    await office.central.pump()
    assert office.telegram.sent[-1].text == "A resposta não entrou: a mão já venceu."


# ------------------------------------------------------------ o resumo do dia (a criação do M29)

RESUMO = "Resumo do dia:\nPedidos: 1 criado (#4 kenji)."


async def test_o_resumo_responde_com_o_texto_do_robo_e_conta_na_cota() -> None:
    summary = MemoryDaySummary({date(2026, 12, 7): RESUMO})
    office = Office(summary=summary)
    assert await office.says("/resumo") == RESUMO
    assert summary.asked == [date(2026, 12, 7)]  # o dia de São Paulo
    assert office.central.line.today(office.clock.now()) == 1  # uma mensagem da linha
    assert "phone.summary" in office.telemetry.events("info")


async def test_o_resumo_que_falha_avisa_e_a_central_sem_robo_diz_que_nao_esta_ligado() -> None:
    office = Office(summary=MemoryDaySummary(fail="o robô resumo não respondeu"))
    assert await office.says("/resumo") == "O resumo do dia não saiu: o robô resumo não respondeu."
    assert "phone.summary_failed" in office.telemetry.events("warning")
    assert await Office().says("/resumo") == "O resumo do dia não está ligado nesta central."


def _entered(avatar: str, day: str) -> dict[str, Any]:
    fact = _fact(ENTERED, avatar_id=avatar, position={"x": 9, "y": 15}, reason="expediente")
    return fact | {"simtime": f"{day}T09:00:00-03:00"}


async def test_o_resumo_sai_as_18_so_no_dia_de_expediente_e_uma_vez() -> None:
    summary = MemoryDaySummary({date(2026, 12, 7): RESUMO})
    office = Office(summary=summary)
    await office.central.start()
    await office.bus.publish(subject(ENTERED, W), _entered("kenji", "2026-12-07"))
    await office.bus.publish(subject(ENTERED, W), _entered("livia", "2026-12-07"))
    office.clock.advance(8 * 3600 - 60)  # 17:59 em São Paulo
    await office.central.pump()
    assert office.telegram.sent == []
    office.clock.advance(60)  # 18:00
    await office.central.pump()
    await office.central.pump()
    assert [m.text for m in office.telegram.sent] == [RESUMO]  # uma vez, com dois devs entrando
    assert summary.asked == [date(2026, 12, 7)]
    # A terça sem ninguém pelo expediente (um feriado, para o cartucho): nada às 18:00.
    office.clock.advance(24 * 3600)
    await office.central.pump()
    assert len(office.telegram.sent) == 1
    await office.central.stop()


async def test_o_resumo_das_18_que_falha_avisa_uma_vez_e_depois_das_22_nao_sai() -> None:
    office = Office(summary=MemoryDaySummary(fail="erro ao ler o arquivo"))
    await office.central.start()
    await office.bus.publish(subject(ENTERED, W), _entered("tiago", "2026-12-07"))
    office.clock.advance(8 * 3600)
    await office.central.pump()
    await office.central.pump()
    assert [m.text for m in office.telegram.sent] == [
        "O resumo do dia não saiu: erro ao ler o arquivo."
    ]
    await office.bus.publish(subject(ENTERED, W), _entered("tiago", "2026-12-08"))
    office.clock.advance(24 * 3600 + 4 * 3600)  # terça, 22:00: a linha fechou
    await office.central.pump()
    assert len(office.telegram.sent) == 1
    await office.central.stop()


async def test_a_visita_que_acaba_sozinha_avisa_e_o_mundo_fica_gravado() -> None:
    office = Office()
    await office.central.start()
    await office.bus.publish(
        subject(VISIT_CLOSED, W), _fact(VISIT_CLOSED, by="gerente", reason="janela")
    )
    await office.central.pump()
    assert office.telegram.sent[-1].text == (
        "A visita pelo telefone acabou: a janela da convocação fechou."
    )
    assert office.blobs.get(WORLD_KEY)  # a projeção gravada antes de confirmar o lote
    await office.central.stop()


async def test_o_comando_desconhecido_responde_a_ajuda_e_o_fusivel_cala_os_comandos() -> None:
    office = Office(rules=LineRules(in_burst=1))
    text = await office.says("/dormir")
    assert text.startswith("Não conheço o /dormir.\n\nOs comandos do escritório:")
    office.telegram.says(USER, "/estado")  # o segundo em dez minutos abre o fusível de entrada
    await office.central.listen(0)
    await office.central.pump()
    assert office.telegram.sent[-1].text.startswith("Fusível aberto")
    assert not office.commands(SWITCH)


async def test_o_recado_recusado_volta_ao_celular() -> None:
    office = Office()
    office.telegram.says(USER, "Amanhã eu olho o PR.")
    await office.central.listen(0)
    (note,) = office.commands(NOTE)
    assert note["data"] == {"text": "Amanhã eu olho o PR."}
    office.central.on_rejected(
        {
            "command_id": note["id"],
            "reason": "invalid_params",
            "detail": "text não pode ficar vazio",
        }
    )
    await office.central.pump()
    assert office.telegram.sent[-1].text == "O recado não entrou: text não pode ficar vazio."


async def test_a_cota_da_linha_e_as_tentativas_viram_travas() -> None:
    office = Office(rules=LineRules(daily=1, attempts=1))
    await office.central.on_hand(_phoned("mao-001"))
    await office.central.on_hand(_phoned("mao-002"))
    assert await office.central.pump() == 1  # a segunda passa da cota do dia
    office.telegram.refuse_next("sendMessage", 400, "Bad Request: chat not found")
    office.clock.advance(24 * 3600)  # outro dia: a cota volta, e a linha falha
    await office.central.on_hand(_phoned("mao-003"))
    assert await office.central.pump() == 0
    assert office.facts(LIMIT_REACHED) == [
        {
            "limit": "linha_cota",
            "who": "linha",
            "outcome": "largou",
            "threshold": 1,
            "value": 1,
            "about": "mao-002",
        },
        {
            "limit": "linha_tentativas",
            "who": "linha",
            "outcome": "largou",
            "threshold": 1,
            "value": 1,
            "about": "mao-003",
            "detail": "sendMessage: recusado (400: Bad Request: chat not found)",
        },
    ]


async def test_o_que_sai_e_o_que_chega_vira_fato_sem_o_texto() -> None:
    office = Office()
    await office.central.start()
    await office.bus.publish(subject(PHONED, W), _phoned(options=["Um", "Outro"]))
    await office.central.pump()
    question = office.telegram.sent[0].message_id
    office.telegram.taps(USER, question, "mao-001:1")
    office.telegram.says(USER, "um por dia", reply_to=question)
    office.telegram.says(USER, "/quieto 1,5h")
    office.telegram.says(USER, "volto às nove")
    office.telegram.sticker(USER)
    await office.central.listen(0)
    await office.central.pump()
    sent = office.facts(SENT)
    assert sent[0] == {
        "kind": "hand",
        "key": "mao-001",
        "hand_id": "mao-001",
        "attempts": 1,
        "today": 1,
    }
    assert [d["kind"] for d in sent[1:]] == ["reply"]  # a resposta do /quieto
    assert office.facts(RECEIVED) == [
        {"kind": "button", "hand_id": "mao-001"},
        {"kind": "answer", "hand_id": "mao-001"},
        {"kind": "command", "command": "quieto", "hours": 1.5},
        {"kind": "note"},
        {"kind": "other"},
    ]


async def test_as_travas_do_dia_vao_ao_estado_e_o_fusivel_do_dev_avisa() -> None:
    office = Office()

    def limit(**data: Any) -> dict[str, Any]:
        fact = _fact(LIMIT_REACHED, **data)
        return fact | {"simtime": "2026-12-07T10:00:00-03:00", "time": "2026-12-07T13:00:00Z"}

    # O fusível que a central alcança na subida conta no dia, mas não vira alarme de novo (o
    # barramento em memória não repete o stream: a entrega vai direto).
    office.central.on_limit(
        limit(limit="respostas_dev", who="livia", outcome="rotina", threshold=20, value=21)
    )
    await office.central.start()
    await office.central.pump()
    assert office.telegram.sent == []
    await office.bus.publish(
        subject(LIMIT_REACHED, W),
        limit(limit="mao_por_hora", who="livia", outcome="recusou", threshold=3, value=3),
    )
    await office.bus.publish(
        subject(LIMIT_REACHED, W),
        limit(limit="respostas_dev", who="livia", outcome="rotina", threshold=20, value=20),
    )
    await office.central.pump()
    assert [m.text for m in office.telegram.sent] == [
        "O fusível de respostas de Lívia abriu: 20 respostas do modelo na última hora do mundo. "
        "A rotina responde por ele até a hora passar."
    ]
    status = await office.says("/estado")
    assert status.endswith(
        "Travas atingidas hoje:\n"
        "- fusível de respostas do dev, 2 vezes (Lívia)\n"
        "- mão acima da cota da hora, 1 vez (Lívia)"
    )
    assert office.blobs.get("travas.json")  # o dia fica gravado para uma subida


async def test_a_conta_sem_credito_avisa_uma_vez_por_dia_e_por_laboratorio() -> None:
    """A ADR-0112: a do gerente, a do revisor e a do FOS; a da oficina vira uma mão."""
    office = Office()
    await office.central.start()

    async def failed(at: str, **data: Any) -> None:
        fact = _fact(CALL_FAILED, **{"provider": "openai", "credit": True, **data})
        await office.bus.publish(subject(CALL_FAILED, W), fact | {"time": at})

    today = "2026-12-07T13:00:00Z"
    await failed("2026-12-06T13:00:00Z", purpose="review")  # a de ontem, na subida
    await failed(today, purpose="workshop")
    await failed(today, purpose="review", credit=False)
    await office.central.pump()
    assert office.telegram.sent == []
    await failed(today, purpose="review")
    await failed(today, purpose="review")
    await failed(today, purpose="knowledge", provider="google")
    await office.central.pump()
    openai, google = [m.text for m in office.telegram.sent]
    assert openai.startswith("A conta da OpenAI ficou sem crédito")
    assert "O revisor não lê as entregas até haver crédito." in openai
    assert "O FOS 9000 não responde" in google


async def test_o_pausar_manda_o_comando_e_responde_com_o_fato() -> None:
    office = Office()
    office.telegram.says(USER, "/pausar Lívia")
    await office.central.listen(0)
    (pause,) = office.commands(PAUSE)
    assert pause["data"] == {"dev": "livia"}
    fact = _fact(
        PAUSE_REQUESTED,
        ticket_id="pedido-004",
        number=4,
        by="gerente",
        dev="livia",
        via="telefone",
        parked=False,
    )
    office.central.on_fact(fact | {"causationid": pause["id"]})
    await office.central.pump()
    assert office.telegram.sent[-1].text == (
        "Pausei o pedido 4 de Lívia: a sessão para no próximo passo, e o pedido vai para travado,"
        " com a nota. Solte-o pelo quadro."
    )
    office.telegram.says(USER, "/pausar kenji")
    await office.central.listen(0)
    second = office.commands(PAUSE)[-1]
    detail = "o Kenji não está fazendo nenhum pedido"
    office.central.on_rejected(
        {"command_id": second["id"], "reason": "no_ticket", "detail": detail}
    )
    await office.central.pump()
    assert office.telegram.sent[-1].text == "O Kenji não está fazendo nenhum pedido."


async def test_o_alarme_sem_rede_espera_a_rede_voltar_e_sai_depois() -> None:
    """O plano do M32, §3: o Mac acordou sem Wi-Fi. A mensagem não gasta as tentativas nem é
    largada em segundos; a espera dobra até 5 minutos, e ela sai quando a rede volta."""
    office = Office(rules=LineRules(attempts=1))
    await office.central.on_hand(_phoned("mao-001"))
    office.telegram.offline = True
    for _ in range(8):  # oito voltas sem rede, cada uma depois da espera
        assert await office.central.pump() == 0
        office.clock.advance(300)
    assert office.facts(LIMIT_REACHED) == []  # nada largado
    office.telegram.offline = False
    assert await office.central.pump() == 1
    assert len(office.telegram.sent) == 1
    assert office.facts(LIMIT_REACHED) == []


async def test_o_alarme_sem_rede_por_um_dia_inteiro_e_largado() -> None:
    office = Office(rules=LineRules(offline_keep=timedelta(hours=1)))
    await office.central.on_hand(_phoned("mao-001"))
    office.telegram.offline = True
    for _ in range(14):
        await office.central.pump()
        office.clock.advance(300)
    assert [f["limit"] for f in office.facts(LIMIT_REACHED)] == ["linha_tentativas"]
    office.telegram.offline = False
    assert await office.central.pump() == 0  # largada, não volta


def _money(spent: float, limit: float) -> dict[str, Any]:
    return {"projeto-ficha": {"spent_usd": spent, "limit_usd": limit}}


async def test_o_teto_do_projeto_vai_a_guarda_e_a_resposta_vem_do_sinal_dela() -> None:
    office = Office()
    assert await office.says("/teto 40") == "Não há projeto aberto: o /teto é do projeto."
    office.central.on_budget(_pulse() | {"projects": _money(25.1, 25.0)})
    low = await office.says("/teto 20")
    assert low.startswith("O projeto ficha já gastou US$ 25,10")
    assert office.commands(BUDGET_SET) == []
    sent = len(office.telegram.sent)
    await office.says("/teto 40")
    (command,) = office.facts(BUDGET_SET)
    assert command == {"projects": {"projeto-ficha": 40.0}, "reason": "o /teto do telefone"}
    office.central.on_budget(_pulse() | {"projects": _money(25.1, 25.0)})  # ainda o velho
    await office.central.pump()
    assert len(office.telegram.sent) == sent
    office.central.on_budget(_pulse() | {"projects": _money(25.1, 40.0)})
    await office.central.pump()
    assert "agora é US$ 40,00; gastos até aqui, US$ 25,10" in office.telegram.sent[-1].text
    assert await office.says("/teto 40") == "O teto já é US$ 40,00."
    await office.says("/teto 50")
    office.clock.advance(31)
    await office.central.pump()
    assert office.telegram.sent[-1].text.startswith("A guarda não respondeu ao /teto")


async def test_a_pergunta_do_gerente_leva_o_nome_dele() -> None:
    office = Office()
    options = ["Aprovar o plano", "Vejo na tela"]
    await office.central.on_hand(_phoned(avatar_id="gerente", options=options))
    await office.central.pump()
    assert office.telegram.sent[-1].text.startswith("Camps pergunta no pedido")


def _asked(**extra: Any) -> dict[str, Any]:
    """Uma pergunta da reunião de abertura (o M37)."""
    data: dict[str, Any] = {
        "question_id": "pergunta-001",
        "number": 1,
        "project_id": "projeto-ficha-na-tela",
        "meeting_id": "reuniao-001",
        "item": "quem_usa",
        "question": "O que o convidado vê?",
        "why": "Muda o teste de permissão.",
        "options": ["Só a ficha", "Tudo"],
        "recommended": 1,
        "avatar_id": "livia",
    }
    return _fact(QUESTION_RAISED, **(data | extra))


def _speech(order: int, who: str, text: str, choice: str | None = None) -> dict[str, Any]:
    about = {"reuniao": "reuniao-002", "ordem": order, "quem": who, "texto": text}
    return {"kind": "meeting_speech", "attributes": {**about, "saida": choice}}


async def test_o_resumo_da_reuniao_chega_ao_celular_uma_vez() -> None:
    """O M37 (ADR-0108): uma linha por fala, com a saída de cada um; na abertura, só a conta."""
    office = Office()
    route: dict[str, Any] = {
        "meeting_id": "reuniao-002",
        "kind": "rota",
        "project_id": "projeto-ficha",
        "ticket_id": "pedido-004",
        "reason": "completa",
        "spoke": ["kenji", "livia"],
    }
    office.central.on_fact(_fact(MEETING_CLOSED, **route))
    await office.central.pump()
    assert office.telegram.sent == []  # o que aconteceu antes de a central subir não avisa
    office.central._caught_up = True  # pyright: ignore[reportPrivateUsage]
    office.central.world.entities["fala-2"] = _speech(2, "livia", "O teste e a tela.", "dividir")
    office.central.world.entities["fala-1"] = _speech(1, "kenji", "x" * 900, "perguntar")
    fact = _fact(MEETING_CLOSED, **route)
    office.central.on_fact(fact)
    office.central.on_fact(fact)  # o mesmo fato de novo, depois de uma queda
    await office.central.pump()
    (sent,) = office.telegram.sent
    lines = sent.text.splitlines()
    assert lines[0] == "A reunião de rota do pedido 004 (ficha):"
    assert lines[1].startswith("Kenji (apoia perguntar a você): xxx")
    assert lines[2:] == ["Lívia (apoia dividir): O teste e a tela.", "O gerente decide agora."]
    assert len(sent.text) <= 1000
    opening = {"kind": "abertura", "ticket_id": None, "questions": 1}
    office.central.on_fact(_fact(MEETING_CLOSED, **(route | opening)))
    office.central.on_fact(_fact(MEETING_CLOSED, **(route | {"spoke": [], "reason": "ninguem"})))
    await office.central.pump()
    assert len(office.telegram.sent) == 2  # ninguém veio: nada a contar
    assert office.telegram.sent[-1].text == (
        "A reunião de abertura do projeto ficha acabou, com uma pergunta para você."
    )


async def test_a_pergunta_da_abertura_toca_com_os_dois_botoes_a_mais() -> None:
    """O M37 (ADR-0108): as opções, o "Decidam vocês" e o "Pular"; a resposta tem o seu comando."""
    office = Office()
    await office.central.on_hand(_asked())
    await office.central.pump()
    (sent,) = office.telegram.sent
    assert sent.text == (
        "Lívia pergunta sobre o projeto ficha-na-tela:\nO que o convidado vê?\n"
        "Por quê: Muda o teste de permissão.\nRecomenda: Só a ficha"
    )
    for tap in ("pergunta-001:2", "pergunta-001:decidam", "pergunta-001:pular"):
        office.telegram.taps(USER, sent.message_id, tap)
    office.telegram.says(USER, "Só o nome.", reply_to=sent.message_id)
    office.telegram.taps(USER, sent.message_id, "mao-001:pular")  # nenhuma mão tem este botão
    await office.central.listen(0)
    said = {"question_id": "pergunta-001"}
    assert office.facts(QUESTION_ANSWER) == [
        {**said, "option": 2},
        {**said, "how": "delegada"},
        {**said, "how": "pulada"},
        {**said, "text": "Só o nome."},
    ]
    assert office.answers() == []


async def test_a_pergunta_da_abertura_resolvida_diz_o_fim() -> None:
    office = Office()
    for number in (1, 2, 3):
        await office.central.on_hand(_asked(question_id=f"pergunta-00{number}", number=number))
    await office.central.pump()
    ends = (
        {"how": "opcao", "answer": "Tudo", "channel": "screen"},
        {"how": "delegada", "answer": "Só a ficha", "channel": "phone"},
        {"how": "pulada", "channel": "phone"},
    )
    for number, end in enumerate(ends, 1):
        data = {"question_id": f"pergunta-00{number}", **end}
        await office.central.on_hand(_fact(QUESTION_ANSWERED, **data))
    assert [m.text.rsplit("\n\n", 1)[1] for m in office.telegram.sent] == [
        "Respondida na tela: Tudo.",
        "Com os devs: Só a ficha.",
        "Pulada: fica em aberto na especificação.",
    ]
