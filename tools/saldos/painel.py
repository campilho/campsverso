"""O painel de saldos (`make saldos`): quanto resta em cada provedor, quanto o escritório gastou por
dia e quando vence cada chave. Não chama modelo, não escreve no escritório e só usa a biblioteca
padrão para a rede.

- **Saldo lido:** a OpenRouter e a DeepSeek dizem o saldo pela chave que o escritório já usa.
- **Saldo estimado:** a Anthropic, a OpenAI e o Google não dão o saldo a uma chave comum. A pessoa
  anota o que viu no site (`make saldo CONTA=openai USD=29.01`), e o painel desconta o que o
  escritório gastou desde então, pelos fatos `llm.call.completed` do arquivo. O gasto de fora do
  escritório, como as provas e outro projeto na mesma conta, não aparece aqui: é só anotar de novo.
- **As chaves:** a validade da OpenRouter vem da API; a do certificado, do arquivo; as outras, do
  que a pessoa anotou (`make saldo CONTA=openai VENCE=2027-02-21`).

Tudo fica em `data/saldos/`, fora do git: `contas.json` (o anotado), `leituras.json` (a última
leitura boa de cada API) e `painel.html`. Nenhuma chave é escrita em lugar nenhum; um erro da rede
vira só o código dele.

    uv run --env-file .env python -m tools.saldos.painel atualizar [--arquivo PASTA]
    uv run python -m tools.saldos.painel anotar openai --usd 29.01 --vence 2027-02-21
"""

import argparse
import gzip
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from collections import defaultdict
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, TextIO, cast

from tools.saldos.pagina import render

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "data" / "saldos"
ARCHIVE = ROOT.parent / "campsverso-vivo" / "arquivo"
CERTIFICATE = ROOT / "privado" / "certificado" / "gateway.crt"
SPENT = "campsverso.llm.call.completed.v1"
BRL_PER_USD = 6.53  # a última compra em docs/custos/creditos.csv (28/nov/2026), com o IOF
DAYS = 14
KEY_WARNING_DAYS = 30


@dataclass(frozen=True, slots=True)
class Provider:
    id: str
    name: str
    site: str
    low_usd: float  # abaixo disto, o painel avisa


PROVIDERS = (
    Provider("anthropic", "Anthropic", "https://platform.claude.com/settings/billing", 15),
    Provider("openai", "OpenAI", "https://platform.openai.com/settings/organization/billing", 10),
    Provider("google", "Google", "https://aistudio.google.com/billing", 6),
    Provider("openrouter", "OpenRouter", "https://openrouter.ai/settings/credits", 10),
    Provider("deepseek", "DeepSeek", "https://platform.deepseek.com/usage", 3),
)

Fetch = Callable[[str, str], Any]
"""Um GET com a chave no `Authorization`, que devolve o JSON; levanta `ReadError` com o motivo."""


class ReadError(Exception):
    """A leitura falhou; o texto nunca leva a chave nem a resposta."""


def fetch_json(url: str, key: str) -> Any:
    if not url.startswith("https://"):
        raise ReadError("só HTTPS")
    request = urllib.request.Request(  # noqa: S310 — só HTTPS, conferido acima
        url, headers={"Authorization": f"Bearer {key}", "User-Agent": "saldos/1"}
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as answer:  # noqa: S310
            return json.load(answer)
    except urllib.error.HTTPError as error:
        raise ReadError(f"HTTP {error.code}") from None
    except (OSError, ValueError) as error:
        raise ReadError(type(error).__name__) from None


def read_openrouter(fetch: Fetch, key: str) -> dict[str, Any]:
    credits = fetch("https://openrouter.ai/api/v1/credits", key)["data"]
    about = fetch("https://openrouter.ai/api/v1/key", key)["data"]
    expires = about.get("expires_at")
    return {
        "usd": float(credits["total_credits"]) - float(credits["total_usage"]),
        "vence": None if expires is None else _local_day(str(expires)).isoformat(),
    }


def read_deepseek(fetch: Fetch, key: str) -> dict[str, Any]:
    infos = fetch("https://api.deepseek.com/user/balance", key)["balance_infos"]
    dollars = [float(i["total_balance"]) for i in infos if i["currency"] == "USD"]
    if not dollars:
        raise ReadError("sem saldo em dólar")
    return {"usd": sum(dollars)}


READERS: dict[str, tuple[str, Callable[[Fetch, str], dict[str, Any]]]] = {
    "openrouter": ("OPENROUTER_API_KEY", read_openrouter),
    "deepseek": ("DEEPSEEK_API_KEY", read_deepseek),
}


def _local_day(moment: str) -> date:
    return datetime.fromisoformat(moment).astimezone().date()


@dataclass(frozen=True, slots=True)
class Spend:
    provider: str
    at: datetime
    usd: float


def spends(archive: Path) -> Iterator[Spend]:
    """O que o escritório pagou, chamada a chamada; a resposta que veio de uma fita não conta."""
    for world in sorted(p for p in archive.glob("*") if p.is_dir()):
        files = {p.name.removesuffix(".gz"): p for p in sorted(world.glob("*.jsonl*"))}
        for path in files.values():
            with _open(path) as lines:
                for line in lines:
                    if SPENT in line and (spend := _spend(line)) is not None:
                        yield spend


def _open(path: Path) -> TextIO:
    if path.suffix == ".gz":
        return gzip.open(path, "rt", encoding="utf-8")
    return path.open(encoding="utf-8")


def _spend(line: str) -> Spend | None:
    try:
        event = cast(dict[str, Any], json.loads(line))
    except ValueError:  # a última linha, ainda sendo escrita
        return None
    data = cast(dict[str, Any], event.get("data") or {})
    if event.get("type") != SPENT or not data.get("charged"):
        return None
    at = datetime.fromisoformat(str(event["time"]))
    return Spend(str(data["provider"]), at, float(data["cost_usd"]))


def _load(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))


def _save(path: Path, content: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".novo")
    fresh.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fresh.replace(path)


def note(
    folder: Path,
    provider: str,
    now: datetime,
    *,
    usd: float | None = None,
    brl: float | None = None,
    expires: date | None = None,
) -> None:
    """Anota o saldo que a pessoa viu no site, ou a validade da chave."""
    accounts = _load(folder / "contas.json")
    account = cast(dict[str, Any], accounts.setdefault(provider, {}))
    if brl is not None:
        usd = brl / BRL_PER_USD
    if usd is not None:
        account |= {"usd": round(usd, 2), "brl": brl, "em": now.isoformat(timespec="seconds")}
    if expires is not None:
        account["vence"] = expires.isoformat()
    accounts[provider] = account
    _save(folder / "contas.json", accounts)


def read_all(
    folder: Path, env: Mapping[str, str], fetch: Fetch, now: datetime
) -> tuple[dict[str, Any], dict[str, str]]:
    """As leituras das APIs, com a última boa no lugar da que falhou, e os motivos das falhas."""
    readings = _load(folder / "leituras.json")
    problems: dict[str, str] = {}
    for provider, (variable, reader) in READERS.items():
        key = env.get(variable)
        if not key:
            problems[provider] = f"sem a {variable}"
            continue
        try:
            found = reader(fetch, key)
        except ReadError as error:
            problems[provider] = str(error)
        except KeyError, TypeError, ValueError:
            problems[provider] = "resposta num formato novo"
        else:
            readings[provider] = found | {"em": now.isoformat(timespec="seconds")}
    _save(folder / "leituras.json", readings)
    return readings, problems


def certificate_day(path: Path) -> date | None:
    """Até quando vale o certificado da rede de casa, pelo openssl."""
    if not path.is_file():
        return None
    done = subprocess.run(
        ["openssl", "x509", "-in", str(path), "-noout", "-enddate"],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        return None
    end = done.stdout.strip().removeprefix("notAfter=")
    return datetime.strptime(end, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=UTC).astimezone().date()


def summary(
    accounts: Mapping[str, Any],
    readings: Mapping[str, Any],
    problems: Mapping[str, str],
    paid: list[Spend],
    certificate: date | None,
    now: datetime,
    *,
    archive: bool = True,
) -> dict[str, Any]:
    """Tudo o que a página mostra, já calculado."""
    today = now.date()
    days = [today - timedelta(days=n) for n in range(DAYS - 1, -1, -1)]
    by_day: dict[date, dict[str, float]] = {day: defaultdict(float) for day in days}
    for spend in paid:
        day = spend.at.astimezone(now.tzinfo).date()
        if day in by_day:
            by_day[day][spend.provider] += spend.usd
    cards: list[dict[str, Any]] = []
    keys: list[dict[str, Any]] = []
    for provider in PROVIDERS:
        account = cast(dict[str, Any], accounts.get(provider.id) or {})
        reading = cast(dict[str, Any], readings.get(provider.id) or {})
        real = provider.id in READERS
        source = reading if real else account
        balance: float | None = source.get("usd")
        since = source.get("em")
        spent = 0.0
        if not real and balance is not None and since is not None:
            start = datetime.fromisoformat(since)
            spent = sum(s.usd for s in paid if s.provider == provider.id and s.at > start)
            balance -= spent
        cards.append(
            {
                "id": provider.id,
                "name": provider.name,
                "site": provider.site,
                "usd": balance,
                "real": real,
                "since": since,
                "spent": spent,
                "problem": problems.get(provider.id),
                "low": balance is not None and balance < provider.low_usd,
                "low_usd": provider.low_usd,
            }
        )
        expires = reading.get("vence") or account.get("vence")
        keys.append(
            _key(f"Chave da {provider.name}".replace("da Google", "do Google"), expires, today)
        )
    keys.append(_key("Certificado da rede de casa", certificate and certificate.isoformat(), today))
    return {
        "now": now,
        "archive": archive,
        "cards": cards,
        "keys": sorted(keys, key=lambda k: (k["day"] is None, k["day"] or today)),
        "days": [(day, dict(by_day[day])) for day in days],
        "providers": [(p.id, p.name) for p in PROVIDERS],
    }


def _key(name: str, expires: str | None, today: date) -> dict[str, Any]:
    day = None if expires is None else date.fromisoformat(expires)
    left = None if day is None else (day - today).days
    return {
        "name": name,
        "day": day,
        "left": left,
        "soon": left is not None and left <= KEY_WARNING_DAYS,
    }


def update(folder: Path, archive: Path, env: Mapping[str, str], fetch: Fetch, now: datetime) -> str:
    readings, problems = read_all(folder, env, fetch, now)
    found = any(archive.glob("*/*.jsonl*"))
    data = summary(
        _load(folder / "contas.json"),
        readings,
        problems,
        list(spends(archive)),
        certificate_day(CERTIFICATE),
        now,
        archive=found,
    )
    (folder / "painel.html").write_text(render(data), encoding="utf-8")
    lines: list[str] = []
    for card in data["cards"]:
        usd = "sem saldo anotado" if card["usd"] is None else f"US$ {card['usd']:.2f}"
        kind = "lido" if card["real"] else "estimado"
        extra = f" — {card['problem']}" if card["problem"] else ""
        lines.append(
            f"{card['name']:<11} {usd:>12}  {kind}{'  BAIXO' if card['low'] else ''}{extra}"
        )
    if not found:
        lines.append(f"\nSem o arquivo do escritório em {archive}: o gasto não foi descontado.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="o painel de saldos dos provedores")
    parser.add_argument("--pasta", type=Path, default=FOLDER)
    actions = parser.add_subparsers(dest="acao", required=True)
    refresh = actions.add_parser("atualizar")
    refresh.add_argument("--arquivo", type=Path, default=ARCHIVE, help="o arquivo do escritório")
    write = actions.add_parser("anotar")
    write.add_argument("conta", choices=[p.id for p in PROVIDERS])
    write.add_argument("--usd", type=float)
    write.add_argument("--brl", type=float)
    write.add_argument("--vence", type=date.fromisoformat)
    args = parser.parse_args(argv)
    now = datetime.now().astimezone()
    if args.acao == "anotar":
        if args.usd is None and args.brl is None and args.vence is None:
            parser.error("diga o saldo (--usd ou --brl) ou a validade da chave (--vence)")
        if args.conta in READERS and (args.usd is not None or args.brl is not None):
            parser.error(f"o saldo de {args.conta} vem da API: não precisa anotar")
        note(args.pasta, args.conta, now, usd=args.usd, brl=args.brl, expires=args.vence)
        print(f"Anotado: {args.conta}.")
        return 0
    print(update(args.pasta, args.arquivo, os.environ, fetch_json, now))
    print(f"\nA página: {args.pasta / 'painel.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
