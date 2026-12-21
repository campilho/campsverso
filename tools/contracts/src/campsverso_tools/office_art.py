"""A arte do escritório a partir das folhas do Claude Design (ADR-0082).

    uv run python -m campsverso_tools.office_art [--check]   # ou: make arte-escritorio

As folhas desenhadas em código ficam em `docs/design/escritorio-arte/folhas/`, como chegaram. Daqui
saem, para os cartuchos:

- `cartridges/office/art/terreno.png` e `terreno.tsj`: o tileset do mapa visual, um tile de 32 px
  por nome (o carpete e a faixa de sombra junto ao rodapé, o corredor, as paredes e os cantos, a
  porta, o tapete 3 x 3 e, em duas metades, o que fica pendurado na parede do fundo: o quadro dos
  pedidos em módulos, a janela com a cidade e o relógio);
- as folhas dos móveis, copiadas byte a byte para `cartridges/office/art/`, e uma folha vazia para
  o que o mapa visual ou outra peça já desenha (o quadro na parede, o micro-ondas no balcão); a
  mesinha da copa sai com dois quadros, o segundo com a marmita aberta em cima, para quem come;
  e a mesa do dev ganha dois quadros, o monitor ligado à espera, com o cursor piscando (ADR-0096);
- a folha das fichas do quadro dos pedidos, que a tela pendura pelo estado de cada pedido;
- as folhas dos três personagens e a dos retratos, copiadas para
  `cartridges/office_campsverso/art/`;
- as folhas dos balões, dos ícones e da fonte (o pedido de arte de 18/nov), copiadas, e a geometria
  delas em `baloes.json`, que o `art.json` do gênero inclui: as peças, as molduras em nove fatias, o
  fio do progresso, a fonte com a largura de cada glifo e as cores da paleta em hex;
- na folha dos ícones, os dois dos chips da tela retrô (`docs/design/briefing-tela.md`), que vieram
  soltos em `escritorio-arte/tela/`: colados numa linha a mais, embaixo da folha.

O mapa visual sai depois, por `make mapa-visual`. Com `--check`, só confere se está tudo em dia.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from campsverso_tools.png import Img, blank, crop, encode_png, paste, paste_over, read_png

REPO = Path(__file__).resolve().parents[4]
SOURCE = REPO / "docs/design/escritorio-arte/folhas"
# As salas novas e o FOS 9000 (ADR-0107): as folhas vieram em outras pastas do design.
ROOMS = REPO / "docs/design/mapas/folhas-novas"
ORACLE = REPO / "docs/design/oraculo/folhas-novas"
# O projeto no mapa (o M37, ADR-0108): o placar, a placa das rodadas e a vez de falar.
PROJECT = REPO / "docs/design/projeto/arte/folhas-novas"
GENRE = REPO / "cartridges/office/art"
SCENARIO = REPO / "cartridges/office_campsverso/art"
SCREEN = REPO / "docs/design/escritorio-arte/tela"
T = 32
COLUMNS = 8
TILESET = "office-terreno"
# Os móveis e as coisas da sala, no gênero; os personagens, no cenário.
# A mesa do dev sai de `dev_desk`, com os quadros do computador ligado.
FURNITURE = (
    "cadeira",
    "cadeira_lado",
    "divisoria",
    "arquivo",
    "planta",
    "lixeira",
    "geladeira",
    "balcao_copa",
    "maquina_cafe",
    "bebedouro",
    "sofa_costas",
    "movel_tv",
    "puff",
    "banheiro",
    # A oficina dos robôs (o plano do M24, §4): a bancada e os três robôs de mesa.
    "bancada",
    "robo_testador",
    "robo_revisor",
    "robo_publicador",
    "robo_briefing",  # o robô do briefing (M25): a criação do dev, na bancada
    # A reforma (briefing-arte-reforma.md, §7; ADR-0097): a porta de entrada da parede alta, as
    # portas de dentro, a divisória alta com o vidro, a sala de reuniões e a sala de TV aberta.
    "porta_entrada",
    "porta_divisoria",
    "porta_vaivem",
    "divisoria_alta",
    "mesa_reuniao",
    "cadeira_copa_costas",
    "flipchart",
    "tela_projecao",
    "movel_tv_pequeno",
    "sofa_dois",
    "mesinha_abajur",
)
# O elenco do escritório (ADR-0092): os devs, o Tiago, o Kenji (ADR-0093), a Lívia (ADR-0096), o
# Rafael e a Mei (o M38, ADR-0110); o
# Camps, o gerente, de blazer; e o vigia. Os retratos são os bustos de 40 x 40 dos chips e da
# conversa, uma coluna por personagem. As outras folhas da pasta (o Camps de óculos, o senhor de
# terno, a camisa do gerente e a Dandara) ficam lá, guardadas para outros lugares.
CHARACTERS = ("tiago", "kenji", "livia", "rafael", "mei", "gerente_blazer", "vigia", "retratos")
# Soltas: as fichas do quadro, que a tela pendura pelo estado (10 x 10), os selos do PR nelas
# (6 x 6), a placa da versão na parede numa linha, com o commit e o dia escritos pela tela (96 x
# 64; a placa de duas linhas do M25 saiu em 21/nov), e o interruptor da luz (ADR-0088), apagado e
# aceso, redesenhado pelo Claude Design (briefing-tela-4.md, §6) no lugar do que se gerava aqui. Na
# reforma (ADR-0097), a placa larga, na face da parede de baixo, e o interruptor na altura da mão.
LOOSE = (
    "fichas",
    "selos",
    "placa_versao_linha",
    "interruptor",
    "placa_versao_larga",
    "interruptor_alto",
)
# O que fica sobre a cabeça (o pedido de arte de 18/nov): os balões, copiados; os ícones saem de
# `icons_sheet`, com os dois dos chips; a fonte sai de `font_sheet`, com cada glifo colado à
# esquerda da célula.
INTERFACE = ("baloes",)
# Os ícones dos chips da tela retrô (briefing-tela.md, §3.3), soltos em `tela/`: a casa de cada um
# na folha `icones` (coluna, linha). Desde 22/nov, a folha do Claude Design não tem casa livre (os
# ícones da luz, `acender` e `apagar`, tomaram as duas últimas), e os dos chips vão numa linha a
# mais, embaixo dela.
CHIP_ICONS = {"fora": (0, 4), "vigiar": (1, 4)}
# Os quadros da janela com São Paulo, um panorama só, da esquerda para a direita.
SP_WINDOW = ("comeco", "meio1", "meio2", "meio3", "fim")
# A parede de baixo na altura do banheiro (§2), em tiles de 32: cima e baixo de cada coluna, os
# cantos e o vão da porta, com a soleira.
# Os nomes seguem as metades das peças do mapa visual (`-t` em cima, `-b` embaixo).
TALL_WALL = (
    "alta-t",
    "alta-b",
    "alta-esq-t",
    "alta-esq-b",
    "alta-dir-t",
    "alta-dir-b",
    "alta-vao-t",
    "alta-vao-b",
)
# O que fica na parede do fundo, em módulos de 32 x 64: o nome do tile e o quadro da folha.
WALL_PIECES = (
    ("quadro-comeco", "quadro_pedidos", 0),
    ("quadro-meio", "quadro_pedidos", 1),
    ("quadro-fim", "quadro_pedidos", 2),
    ("janela-comeco", "janela_dia", 0),
    ("janela-meioA", "janela_dia", 1),
    ("janela-meioB", "janela_dia", 2),
    ("janela-fim", "janela_dia", 3),
    # A janela de noite (a luz, das 18:00 em diante) e o relógio em cada hora: a tela troca os
    # tiles pelo relógio do mundo.
    ("janela-noite-comeco", "janela_noite", 0),
    ("janela-noite-meioA", "janela_noite", 1),
    ("janela-noite-meioB", "janela_noite", 2),
    ("janela-noite-fim", "janela_noite", 3),
    *((f"relogio-{hour}", "relogio", hour) for hour in range(12)),
    # A reforma: a janela com São Paulo, de dia e de noite, em cinco quadros (a Berrini e a Ponte
    # Estaiada; §3), e a placa do Campsverso ao lado da porta de entrada (§2).
    *((f"janela-sp-{name}", "janela_sp_dia", k) for k, name in enumerate(SP_WINDOW)),
    *((f"janela-sp-noite-{name}", "janela_sp_noite", k) for k, name in enumerate(SP_WINDOW)),
    ("placa-entrada", "placa_entrada", 0),
)
# O que a sala do FOS 9000 e o projeto usam, copiado para o gênero: a pasta, a folha e o nome no
# cartucho.
COPIED = (
    (ORACLE, "ora_mainframe", "fos_maquina"),
    (ORACLE, "ora_impressora", "fos_impressora"),
    (ORACLE, "ora_fitas", "fos_fitas"),
    (ORACLE, "ora_selo", "fos_selo"),
    (ROOMS, "fichario", "fichario"),
    (ROOMS, "estante", "estante"),
    (PROJECT, "placar_projeto", "placar_projeto"),
    (PROJECT, "placar_digitos", "placar_digitos"),
    (PROJECT, "placa_rodadas", "placa_rodadas"),
    (PROJECT, "vez", "vez"),
)
# Os pisos das salas novas, na folha `piso`: o taco e o elevado.
FLOORS = (("piso-taco", 1), ("piso-elevado", 4))
# A ilha da oficina é a bancada sem o painel do fundo, cortada na altura do tampo: quem trabalha
# atrás dela aparece (ADR-0107).
ISLAND_TOP, ISLAND_MARGIN = 40, 1
# A marmita aberta na mesinha da copa, no quadro de 32 x 64 dela (a prévia: 8 px da esquerda, 30
# do alto).
LUNCHBOX_AT = (8, 30)
# A mesa do dev (96 x 64 por quadro): o vidro do monitor, de (36, 11) a (58, 28), e as cores da
# folha. A espera parte do primeiro quadro com código, com a luz de ligado acesa: o vidro fica só
# com o fósforo verde, um `>` claro e o cursor, que pisca (ADR-0096, o computador ligado sem
# ninguém).
DESK_W = 96
DESK_GLASS = (36, 11, 58, 28)
PHOSPHOR = (16, 48, 31, 255)
PHOSPHOR_BRIGHT = (168, 245, 196, 255)
PHOSPHOR_TEXT = (63, 209, 122, 255)
PROMPT = ((38, 13), (39, 14), (38, 15))  # o `>`, no alto à esquerda do vidro
CURSOR = (41, 13, 2, 3)  # x, y, largura, altura
VOID = (27, 23, 38, 255)  # o contorno da paleta, fora da sala


def tiles() -> list[tuple[str, Img]]:
    """Os tiles do mapa visual, com nome, na ordem do tileset."""
    cache: dict[str, Img] = {}

    def sheet(name: str) -> Img:
        if name not in cache:
            cache[name] = read_png(SOURCE / f"{name}.png")
        return cache[name]

    def frame(name: str, column: int, row: int = 0, height: int = T) -> Img:
        return crop(sheet(name), column * T, row * height, T, height)

    named: list[tuple[str, Img]] = [("void", blank(T, T, VOID))]
    named += [(f"carpete-{k}", frame("carpete", k)) for k in range(4)]
    named += [("carpete-sombra", frame("carpete", 4)), ("corredor", frame("corredor", 0))]
    named += [("fundo-cima", frame("parede_fundo", 0)), ("fundo-baixo", frame("parede_fundo", 1))]
    sides = ("lado-esq", "lado-dir", "canto-fundo-esq", "canto-fundo-dir")
    sides += ("canto-baixo-esq", "canto-baixo-dir")
    named += [(name, frame("parede_lado", k)) for k, name in enumerate(sides)]
    named += [
        (name, frame("parede_baixo", k))
        for k, name in enumerate(("baixo", "porta-fechada", "porta-aberta"))
    ]
    named += [
        (f"tapete-{row * 3 + col}", frame("tapete", col, row))
        for row in range(3)
        for col in range(3)
    ]
    for name, source, column in WALL_PIECES:
        tall = frame(source, column, height=2 * T)
        named += [(f"{name}-t", crop(tall, 0, 0, T, T)), (f"{name}-b", crop(tall, 0, T, T, T))]
    # A reforma (ADR-0097) vem no fim, para o mapa visual de sempre não mudar de número.
    named += [(name, frame("parede_alta", k)) for k, name in enumerate(TALL_WALL)]
    named += [("capacho", frame("capacho", 0))]  # no corredor, diante da porta de entrada
    # Os pisos das salas do mapa `fos` (ADR-0107), no fim pelo mesmo motivo.
    rooms = read_png(ROOMS / "piso.png")
    named += [(name, crop(rooms, column * T, 0, T, T)) for name, column in FLOORS]
    return named


def tileset() -> tuple[bytes, dict[str, object]]:
    """A imagem do tileset e o `.tsj` que dá o nome de cada tile."""
    named = tiles()
    rows = -(-len(named) // COLUMNS)
    image = blank(COLUMNS * T, rows * T)
    for i, (_, tile) in enumerate(named):
        paste(image, tile, (i % COLUMNS) * T, (i // COLUMNS) * T)
    tsj: dict[str, object] = {
        "type": "tileset",
        "version": "1.10",
        "tiledversion": "1.11.0",
        "name": TILESET,
        "image": "terreno.png",
        "imagewidth": COLUMNS * T,
        "imageheight": rows * T,
        "tilewidth": T,
        "tileheight": T,
        "tilecount": len(named),
        "columns": COLUMNS,
        "margin": 0,
        "spacing": 0,
        "tiles": [{"id": i, "type": name} for i, (name, _) in enumerate(named)],
    }
    return encode_png(image), tsj


def copa_table() -> Img:
    """A mesinha da copa em dois quadros: vazia e com a marmita aberta, enquanto alguém come."""
    table = read_png(SOURCE / "mesa_copa.png")
    box = crop(read_png(SOURCE / "marmita.png"), 16, 0, 16, 16)  # o quadro 1: aberta, com a comida
    sheet = blank(2 * T, 2 * T)
    paste(sheet, table, 0, 0)
    paste(sheet, table, T, 0)
    paste_over(sheet, box, T + LUNCHBOX_AT[0], LUNCHBOX_AT[1])
    return sheet


def island() -> Img:
    """A bancada baixa do meio da oficina: os quadros da bancada sem o que passa do tampo, com o
    contorno em cima."""
    sheet = read_png(SOURCE / "bancada.png")
    width = len(sheet[0])
    for y in range(ISLAND_TOP + 1):
        for x in range(width):
            inside = ISLAND_MARGIN <= x % DESK_W < DESK_W - ISLAND_MARGIN
            sheet[y][x] = VOID if y == ISLAND_TOP and inside else (0, 0, 0, 0)
    return sheet


def dev_desk() -> Img:
    """A mesa do dev com os sete quadros da folha (apagada, o código rolando em três, lendo, os
    testes verdes e vermelhos) e mais dois: ligada à espera, com o cursor e sem ele."""
    source = read_png(SOURCE / "mesa_dev.png")
    frames = len(source[0]) // DESK_W
    sheet = blank((frames + 2) * DESK_W, len(source))
    paste(sheet, source, 0, 0)
    x0, y0, x1, y1 = DESK_GLASS
    for extra, cursor in ((0, True), (1, False)):
        frame = crop(source, DESK_W, 0, DESK_W, len(source))  # o código rolando, o 1
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if frame[y][x] in (PHOSPHOR_BRIGHT, PHOSPHOR_TEXT):
                    frame[y][x] = PHOSPHOR
        for x, y in PROMPT:
            frame[y][x] = PHOSPHOR_BRIGHT
        if cursor:
            cx, cy, width, height = CURSOR
            for y in range(cy, cy + height):
                for x in range(cx, cx + width):
                    frame[y][x] = PHOSPHOR_TEXT
        paste(sheet, frame, (frames + extra) * DESK_W, 0)
    return sheet


def bubbles() -> dict[str, object]:
    """A geometria dos balões, dos ícones e da fonte, do `metadados.json` do Claude Design, no
    formato do manifesto de arte (`bubbles`), com as cores da paleta em hex."""
    meta = json.loads((SOURCE / "metadados.json").read_text(encoding="utf-8"))
    palette: dict[str, str] = meta["paleta"]
    sheets = meta["folhas"]
    balloons, icons, glyphs = sheets["baloes"], sheets["icones"], sheets["fonte"]
    pieces = balloons["pecas"]
    font = glyphs["fonte"]

    def frame(name: str, piece: str) -> dict[str, object]:
        style = balloons["molduras"][name]
        return {
            "rect": pieces[piece],
            "slice": balloons["fatia"],
            "color": palette[style["cor"]],
            "margin": style["margem"],
            "line": style["entrelinha"],
            "lines": style["linhasMax"],
        }

    tail = balloons["ponta"]
    progress = balloons["progresso"]
    return {
        "about": (
            "Gerado por make arte-escritorio a partir de docs/design/escritorio-arte/folhas/"
            "metadados.json: não edite à mão. O art.json do gênero o inclui e diz o ícone de "
            "cada ação."
        ),
        "sheets": {
            "baloes": {"image": "baloes.png", "frame_width": 8, "frame_height": 8},
            "icones": {
                "image": "icones.png",
                "frame_width": icons["quadro"][0],
                "frame_height": icons["quadro"][1],
            },
            "fonte": {
                "image": "fonte.png",
                "frame_width": font["celula"][0],
                "frame_height": font["celula"][1],
            },
        },
        "bubbles": {
            "sheet": "baloes",
            "action": {
                "rect": pieces["acao"],
                "anchor": balloons["ancora"],
                "slot": balloons["miolo"],
                "progress": {
                    "x": progress["x"],
                    "y": progress["y"],
                    "width": progress["largura"],
                    "height": progress["altura"],
                    "track": palette[progress["trilho"]],
                    "fill": palette[progress["cheio"]],
                },
                "at_desk": balloons["naMesa"],
            },
            "icons": {
                "sheet": "icones",
                "columns": icons["colunas"],
                "frames": {**icons["icones"], **{k: list(v) for k, v in CHIP_ICONS.items()}},
            },
            "label": frame("etiqueta", "etiqueta"),
            "speech": {
                **frame("fala", "fala"),
                "tail": {"rect": pieces[tail["peca"]], "rise": tail["sobe"], "tip": tail["bico"]},
            },
            "font": {
                "sheet": "fonte",
                "cell": font["celula"],
                "columns": glyphs["colunas"],
                "spacing": font["espaco"],
                "glyphs": font["glifos"],
                "widths": font["larguras"],
            },
        },
    }


def icons_sheet() -> Img:
    """A folha dos ícones com os dois dos chips colados nas casas livres, numa linha a mais se a
    folha acaba antes. Uma casa ocupada, ou um nome que a folha já tem, é erro: o Claude Design
    mudou a folha, e a escolha volta para cá."""
    meta = json.loads((SOURCE / "metadados.json").read_text(encoding="utf-8"))
    icons = meta["folhas"]["icones"]
    width, height = icons["quadro"]
    taken = {tuple(cell) for cell in icons["icones"].values()}
    sheet = read_png(SOURCE / "icones.png")
    rows = max(row for _, row in CHIP_ICONS.values()) + 1
    if rows * height > len(sheet):
        grown = blank(len(sheet[0]), rows * height)
        paste(grown, sheet, 0, 0)
        sheet = grown
    for name, (column, row) in CHIP_ICONS.items():
        cell = crop(sheet, column * width, row * height, width, height)
        drawn = any(px[3] for line in cell for px in line)
        if (column, row) in taken or name in icons["icones"] or drawn:
            raise SystemExit(f"a casa {column},{row} da folha icones não está livre para {name}")
        paste(sheet, read_png(SCREEN / f"ic_{name}.png"), column * width, row * height)
    return sheet


def font_sheet() -> Img:
    """A folha da fonte com cada glifo começando na coluna 0 da célula, como a tela o recorta (o
    metadados diz assim, mas o "." da folha de 18/nov veio na coluna 1 e sumia)."""
    meta = json.loads((SOURCE / "metadados.json").read_text(encoding="utf-8"))
    width, height = meta["folhas"]["fonte"]["fonte"]["celula"]
    sheet = read_png(SOURCE / "fonte.png")
    out = blank(len(sheet[0]), len(sheet))
    for top in range(0, len(sheet), height):
        for left in range(0, len(sheet[0]), width):
            cell = crop(sheet, left, top, width, height)
            used = [x for row in cell for x, px in enumerate(row) if px[3] > 0]
            shift = min(used, default=0)
            paste(out, crop(cell, shift, 0, width - shift, height), left, top)
    return out


def outputs() -> dict[Path, bytes]:
    """Cada arquivo que esta ferramenta escreve nos cartuchos, com o conteúdo."""
    png, tsj = tileset()
    files: dict[Path, bytes] = {
        GENRE / "terreno.png": png,
        GENRE / "terreno.tsj": (json.dumps(tsj, indent=2, ensure_ascii=False) + "\n").encode(),
        GENRE / "vazio.png": encode_png(blank(T, T)),
    }
    for name in (*FURNITURE, *LOOSE, *INTERFACE):
        files[GENRE / f"{name}.png"] = (SOURCE / f"{name}.png").read_bytes()
    for folder, source, name in COPIED:
        files[GENRE / f"{name}.png"] = (folder / f"{source}.png").read_bytes()
    files[GENRE / "bancada_ilha.png"] = encode_png(island())
    files[GENRE / "fonte.png"] = encode_png(font_sheet())
    files[GENRE / "icones.png"] = encode_png(icons_sheet())
    text = json.dumps(bubbles(), indent=2, ensure_ascii=False) + "\n"
    files[GENRE / "baloes.json"] = text.encode()
    files[GENRE / "mesa_copa.png"] = encode_png(copa_table())
    files[GENRE / "mesa_dev.png"] = encode_png(dev_desk())
    for name in CHARACTERS:
        files[SCENARIO / f"{name}.png"] = (SOURCE / f"{name}.png").read_bytes()
    return files


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="campsverso_tools.office_art")
    parser.add_argument("--check", action="store_true", help="só confere se a arte está em dia")
    args = parser.parse_args(argv)
    stale: list[Path] = []
    for path, content in outputs().items():
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                stale.append(path)
            continue
        path.write_bytes(content)
        print(f"gravado {path.relative_to(REPO)}")
    for path in stale:
        print(f"{path.relative_to(REPO)} desatualizado: rode make arte-escritorio", file=sys.stderr)
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
