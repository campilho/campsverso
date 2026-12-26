"""O painel de saldos: as leituras, a conta do estimado, a falha da rede e o que nunca vaza."""

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tools.saldos import painel
from tools.saldos.painel import ReadError, Spend, note, read_all, spends, summary, update

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
ENV = {"OPENROUTER_API_KEY": "segredo-or", "DEEPSEEK_API_KEY": "segredo-ds"}
ANSWERS: dict[str, Any] = {
    "https://openrouter.ai/api/v1/credits": {"data": {"total_credits": 150, "total_usage": 105.5}},
    "https://openrouter.ai/api/v1/key": {"data": {"expires_at": "2027-01-21T12:00:00Z"}},
    "https://api.deepseek.com/user/balance": {
        "balance_infos": [
            {"currency": "CNY", "total_balance": "7.00"},
            {"currency": "USD", "total_balance": "9.61"},
        ]
    },
}


def answer(url: str, key: str) -> Any:
    assert key in ENV.values()
    return ANSWERS[url]


def down(url: str, key: str) -> Any:
    raise ReadError("HTTP 500")


def call(provider: str, cost: float, at: datetime, *, charged: bool = True) -> str:
    data = {"provider": provider, "cost_usd": cost, "charged": charged}
    return json.dumps({"type": painel.SPENT, "time": at.isoformat(), "data": data})


def card(data: dict[str, Any], provider: str) -> dict[str, Any]:
    return next(c for c in data["cards"] if c["id"] == provider)


def test_as_duas_apis_dao_o_saldo_e_a_validade(tmp_path: Path) -> None:
    readings, problems = read_all(tmp_path, ENV, answer, NOW)
    assert problems == {}
    assert readings["openrouter"]["usd"] == pytest.approx(44.5)
    assert readings["openrouter"]["vence"] == "2027-01-21"
    assert readings["deepseek"]["usd"] == pytest.approx(9.61)  # só o que está em dólar


def test_a_leitura_que_falha_guarda_a_ultima_boa(tmp_path: Path) -> None:
    read_all(tmp_path, ENV, answer, NOW)
    readings, problems = read_all(tmp_path, ENV, down, NOW + timedelta(hours=1))
    assert readings["deepseek"] == {"usd": 9.61, "em": NOW.isoformat(timespec="seconds")}
    assert problems == {"openrouter": "HTTP 500", "deepseek": "HTTP 500"}
    assert read_all(tmp_path, {}, answer, NOW)[1]["deepseek"] == "sem a DEEPSEEK_API_KEY"


def test_o_estimado_desconta_so_o_que_veio_depois(tmp_path: Path) -> None:
    note(tmp_path, "openai", NOW, usd=29.01)
    note(tmp_path, "google", NOW, brl=65.30)
    note(tmp_path, "openai", NOW + timedelta(hours=2), expires=date(2027, 2, 21))  # o saldo fica
    accounts = json.loads((tmp_path / "contas.json").read_text())
    paid = [
        Spend("openai", NOW - timedelta(hours=1), 5.0),
        Spend("openai", NOW + timedelta(hours=1), 2.0),
        Spend("google", NOW + timedelta(hours=1), 5.0),
    ]
    data = summary(accounts, {}, {}, paid, None, NOW + timedelta(hours=3))
    assert card(data, "openai")["usd"] == pytest.approx(27.01)
    assert not card(data, "openai")["low"]
    assert card(data, "google")["usd"] == pytest.approx(5.0)
    assert card(data, "google")["low"]
    assert card(data, "anthropic")["usd"] is None
    assert sum(data["days"][-1][1].values()) == pytest.approx(12.0)


def test_o_gasto_vem_do_arquivo_sem_fitas_nem_linha_cortada(tmp_path: Path) -> None:
    world = tmp_path / "office-campsverso-06"
    world.mkdir()
    lines = [call("google", 1.5, NOW), call("google", 9, NOW, charged=False), "{}"]
    (world / "2026-12-26.jsonl").write_text("\n".join([*lines, call("openai", 3, NOW)[:-9]]))
    assert [(s.provider, s.usd) for s in spends(tmp_path)] == [("google", 1.5)]


def test_a_chave_perto_de_vencer_avisa() -> None:
    accounts = {"openai": {"vence": "2027-02-21"}, "anthropic": {"vence": "2027-01-10"}}
    data = summary(accounts, {}, {}, [], date(2027, 12, 15), NOW)
    assert [(k["name"], k["soon"]) for k in data["keys"][:3]] == [
        ("Chave da Anthropic", True),
        ("Chave da OpenAI", False),
        ("Certificado da rede de casa", False),
    ]


def test_a_pagina_nao_leva_chave_e_diz_o_que_falta(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(painel, "CERTIFICATE", tmp_path / "nenhum.crt")
    note(tmp_path, "anthropic", NOW, usd=76.90)
    text = update(tmp_path, tmp_path / "arquivo", ENV, answer, NOW)
    page = (tmp_path / "painel.html").read_text()
    assert "US$ 76,90" in page
    assert "Falta anotar o saldo." in page
    assert "DeepSeek" in text
    assert "Não achei o arquivo do escritório" in page  # e não um gasto de zero
    assert "não foi descontado" in text
    for path in tmp_path.iterdir():
        assert "segredo" not in path.read_text()


def test_a_pagina_mostra_o_gasto_do_dia(tmp_path: Path) -> None:
    world = tmp_path / "arquivo" / "office-campsverso-06"
    world.mkdir(parents=True)
    (world / "2026-12-26.jsonl").write_text(call("google", 1.5, NOW) + "\n")
    update(tmp_path, tmp_path / "arquivo", ENV, answer, NOW)
    assert "O escritório gastou US$ 1,50 em 14 dias" in (tmp_path / "painel.html").read_text()


def test_anotar_recusa_o_saldo_que_a_api_da(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        painel.main(["--pasta", str(tmp_path), "anotar", "deepseek", "--usd", "5"])
    assert painel.main(["--pasta", str(tmp_path), "anotar", "openai", "--usd", "5"]) == 0
