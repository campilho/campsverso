"""A página do painel de saldos: um HTML só, sem script de fora e sem rede."""

from collections.abc import Mapping
from datetime import date, datetime
from html import escape
from typing import Any

MONTHS = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
HEIGHT = 150  # a altura das barras, em px

STYLE = """
:root{color-scheme:light dark;--page:#f6f6f6;--card:#fff;--ink:#191919;--soft:#666;--line:#e7e7e7;
--bar:#257de0;--warn:#fbb315}
@media (prefers-color-scheme:dark){:root{--page:#101010;--card:#191919;--ink:#efefef;--soft:#9c9c9c;
--line:#303030;--bar:#338ced}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);font:15px/1.45 system-ui,sans-serif}
main{max-width:1040px;margin:0 auto;padding:28px 20px 48px}
h1{font-size:24px;margin:0}h2{font-size:17px;margin:0 0 14px}
p{margin:4px 0}.soft,th{color:var(--soft)}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:22px 0}
.card,section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}
section{margin-top:12px}.card b{display:block;font-size:26px;font-weight:600;margin:4px 0}
.card p{font-size:13px}a{color:inherit}
.tag{display:inline-block;background:var(--warn);color:#0b0b0b;border-radius:4px;padding:1px 7px;
font-size:13px;font-weight:600}
.plot{display:flex;gap:2px;align-items:flex-end;border-bottom:1px solid var(--line)}
.day{flex:1;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;
position:relative;outline-offset:2px;min-width:0}
.day i{display:block;width:100%;max-width:24px;background:var(--bar);border-radius:4px 4px 0 0}
.day small{font-size:12px;margin-bottom:3px;white-space:nowrap}
.day span{display:none;position:absolute;bottom:100%;left:50%;transform:translateX(-50%);z-index:2;
background:var(--ink);color:var(--card);padding:6px 9px;border-radius:6px;font-size:12px;
white-space:pre;pointer-events:none}
.day:first-child span,.day:nth-child(2) span{left:0;transform:none}
.day:last-child span,.day:nth-last-child(2) span{left:auto;right:0;transform:none}
.day:hover span,.day:focus span{display:block}
.axis{display:flex;gap:2px;font-size:12px;color:var(--soft);margin:6px 0 16px}
.axis div{flex:1;text-align:center;min-width:0}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}
th,td{text-align:right;padding:6px 8px;border-top:1px solid var(--line);white-space:nowrap;
font-variant-numeric:tabular-nums}th{font-weight:500;border-top:0}
th:first-child,td:first-child{text-align:left}
@media (max-width:600px){.keys td{white-space:normal}.axis div:nth-child(even){visibility:hidden}}
"""


def usd(value: float) -> str:
    text = f"{abs(value):,.2f}".replace(",", " ").replace(".", ",").replace(" ", ".")
    return f"{'-' if value < 0 else ''}US$ {text}"


def day_text(day: date) -> str:
    return f"{day.day}/{MONTHS[day.month - 1]}"


def _moment(text: str) -> str:
    at = datetime.fromisoformat(text)
    return f"{day_text(at.date())} às {at:%H:%M}"


def _card(card: Mapping[str, Any]) -> str:
    name, site = escape(card["name"]), escape(card["site"], quote=True)
    value = "—" if card["usd"] is None else usd(card["usd"])
    if card["usd"] is None:
        notes = ["Falta anotar o saldo." if not card["real"] else "Sem leitura ainda."]
    elif card["real"]:
        notes = [f"Lido da conta em {_moment(card['since'])}."]
    else:
        spent = (
            f"menos {usd(card['spent'])} do escritório"
            if card["spent"]
            else "sem gasto desde então"
        )
        notes = [f"Estimado: o que você anotou em {_moment(card['since'])}, {spent}."]
    if card["problem"]:
        notes.append(f"A última leitura falhou ({escape(card['problem'])}).")
    low = f'<p><span class="tag">⚠ Saldo baixo</span> menos de {usd(card["low_usd"])}</p>'
    return (
        f'<div class="card">{name}<b>{value}</b>{low if card["low"] else ""}'
        + "".join(f'<p class="soft">{n}</p>' for n in notes)
        + f'<p><a href="{site}">Abrir a conta</a></p></div>'
    )


def _spending(data: Mapping[str, Any]) -> str:
    if not data["archive"]:
        return (
            "<section><h2>O gasto do escritório</h2><p>Não achei o arquivo do escritório. Os saldos"
            " estimados acima estão sem o desconto do gasto.</p></section>"
        )
    days: list[tuple[date, dict[str, float]]] = data["days"]
    names: list[tuple[str, str]] = data["providers"]
    totals = [sum(by.values()) for _, by in days]
    top = max(totals)
    bars: list[str] = []
    for (day, by), total in zip(days, totals, strict=True):
        parts = "\n".join(f"{name}: {usd(by[key])}" for key, name in names if by.get(key))
        tip = escape(f"{day_text(day)}: {usd(total)}" + (f"\n{parts}" if parts else ""))
        height = 0 if top == 0 else max(2 if total else 0, round(HEIGHT * total / top))
        label = f"<small>{usd(total)[4:]}</small>" if total and total == top else ""
        bars.append(
            f'<div class="day" tabindex="0" style="height:{HEIGHT + 24}px" aria-label="{tip}">'
            f'<span>{tip}</span>{label}<i style="height:{height}px"></i></div>'
        )
    head = "".join(f"<th>{escape(name)}</th>" for _, name in names)
    rows = "".join(
        f"<tr><td>{day_text(day)}</td>"
        + "".join(f"<td>{usd(by[key])[4:] if by.get(key) else '-'}</td>" for key, _ in names)
        + f"<td>{usd(total)[4:]}</td></tr>"
        for (day, by), total in reversed(list(zip(days, totals, strict=True)))
        if total
    )
    return (
        f"<section><h2>O escritório gastou {usd(sum(totals))} em {len(days)} dias</h2>"
        f'<div class="plot">{"".join(bars)}</div>'
        f'<div class="axis">{"".join(f"<div>{day_text(d)}</div>" for d, _ in days)}</div>'
        f'<div class="scroll"><table><thead><tr><th>Dia, em US$</th>'
        f"{head}<th>Total</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></div></section>"
    )


def _keys(data: Mapping[str, Any]) -> str:
    rows: list[str] = []
    for key in data["keys"]:
        if key["day"] is None:
            when, left = "sem data anotada", ""
        else:
            when = f"{day_text(key['day'])}/{key['day'].year}"
            left = "vencida" if key["left"] < 0 else f"{key['left']} dias"
        tag = ' <span class="tag">⚠ Renovar</span>' if key["soon"] else ""
        rows.append(f"<tr><td>{escape(key['name'])}{tag}</td><td>{when}</td><td>{left}</td></tr>")
    return (
        '<section class="keys"><h2>Validade das chaves</h2><div class="scroll">'
        "<table><thead><tr><th>O quê</th>"
        f"<th>Vence</th><th>Falta</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
        "</section>"
    )


def render(data: Mapping[str, Any]) -> str:
    now: datetime = data["now"]
    known = [c["usd"] for c in data["cards"] if c["usd"] is not None]
    return (
        '<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta http-equiv="refresh" content="300"><title>Saldos do Campsverso</title>'
        f"<style>{STYLE}</style></head><body><main><h1>Saldos do Campsverso</h1>"
        f'<p class="soft">Atualizado em {day_text(now.date())} às {now:%H:%M}. '
        f"Somando as contas: {usd(sum(known))}.</p>"
        f'<div class="cards">{"".join(_card(c) for c in data["cards"])}</div>'
        f"{_spending(data)}{_keys(data)}</main></body></html>\n"
    )
