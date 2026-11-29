"""Gera data.h das versões Mega Drive, Game Boy e Game Gear a partir de tools/gen.py (versão SNES)."""
import runpy, sys, textwrap
from pathlib import Path
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(HERE.parent / "hal"), str(ROOT / "tools")]
from platlib import c_array, encode_tiles, color, stream

G = runpy.run_path(str(ROOT / "tools/gen.py"))
WIDTH = 18                      # colunas de texto dentro da caixa (tela de 20)

# Split a line of dialogue into pages of up to 4 lines.
def say(speaker, text):
    """Quebra uma fala em páginas de até 4 linhas."""
    lines = textwrap.wrap(text.replace("aperte A", "aperte o botão"), WIDTH)
    first = [speaker + ":"] if speaker else []
    pages = []
    while lines:
        n = 4 - len(first)
        pages.append("\n".join(first + lines[:n])); lines = lines[n:]
    return "\f".join(pages)

UI = dict(
    title="ECOS DO TEMPO", sub="Uma aventura\n   no tempo", press="Aperte START",
    keys="Setas: andar\nA/B: falar", by="Criado e programado\n  por André Bismara",
    pv="PV", pm="PM", lv="Nv", bar="/", enemy="PV do inimigo:", c0="Atacar", c1="Pulso (4 PM)",
    c2="Poção (+30) x", cursor=">",
    dmg="Lia atacou!\nDano:", pulse="Pulso do Tempo!\nDano:", drink="Lia bebeu a poção.\nPV +30",
    nopm="PM insuficiente!", nopot="Você não tem\npoções!", edmg="O inimigo atacou!\nDano:",
    win="Vitória! Lia subiu\nde nível! PV e PM\nrestaurados.",
    lose="Lia caiu... mas o\ntempo voltou atrás.\nTente de novo!",
    end1="  O tempo voltou\n     a correr!", end2=" O relógio de Aurora\nbateu de novo, e Lia\n  voltou para casa.",
    fim="FIM", thanks="Obrigado por jogar!", author1="Criado e programado", author2="por André Bismara")
PLACES = ["VILA AURORA\nANO 512", "FLORESTA ANTIGA\nANO 12", "CIDADE EM RUÍNAS\nANO 2999", "TORRE DO TEMPO"]

# Write data.h for one platform from the SNES version's content.
def generate(plat, work):
    glyphs, SPR, COL = G["glyphs"], G["SPR"], G["COL"]
    strings = []
    # Id of a string, adding it if new.
    def sid(text):
        if text not in strings:
            strings.append(text)
        return strings.index(text)

    # ---- roteiro ----
    names = list(G["scripts"])
    flags, ops = G["F"], G["OPS"]
    blob, start, fix = [], {}, []
    for name, script in G["scripts"].items():
        start[name] = len(blob)
        for op in script:
            k = op[0]
            blob.append(ops[k])
            if k == "say": blob.append(sid(say(op[1], op[2])))
            elif k == "set": blob.append(flags[op[1]])
            elif k == "ifset": blob.append(flags[op[1]]); fix.append((len(blob), op[2])); blob += [0, 0]
            elif k == "jump": fix.append((len(blob), op[1])); blob += [0, 0]
            elif k in ("battle", "map"): blob += list(op[1:])
    for at, target in fix:
        blob[at:at+2] = [start[target] & 255, start[target] >> 8]
    ui = {k: sid(v) for k, v in UI.items()}
    places = [sid(p) for p in PLACES]
    enemies = [(e[0], e[1], e[2], sid(e[3])) for e in G["EN"]]

    # ---- gráficos (sem repetidos) ----
    tiles = []
    # Index of a tile, adding it if new.
    def add(px):
        px = tuple(px)
        if px not in tiles:
            tiles.append(px)
        return tiles.index(px)
    add([0] * 64)                                           # 0 = vazio
    chars = sorted({c for s in strings for c in s if c not in "\n\f"} | set("0123456789 >/"))
    code = {}
    for c in chars:
        rows = glyphs[c]
        code[c] = add([2 if y < len(rows) and 1 <= x <= len(rows[y]) and rows[y][x-1] == "#" else 1
                       for y in range(8) for x in range(8)])
    # Box border colour by distance from the edge.
    def edge(d): return 8 if d in (2, 3) else 1
    box = [add([edge(f(x, y)) for y in range(8) for x in range(8)]) for f in [
        lambda x, y: min(x, y), lambda x, y: y, lambda x, y: min(7-x, y), lambda x, y: x,
        lambda x, y: 7-x, lambda x, y: min(x, 7-y), lambda x, y: 7-y, lambda x, y: min(7-x, 7-y)]]
    quad = lambda fn: [add([fn(qx+x, qy+y) for y in range(8) for x in range(8)])
                       for qy in (0, 8) for qx in (0, 8)]
    ground = lambda n, x, y: 12 + G["META"][n](x, y)        # cores 13..15 mudam a cada cenário
    meta = [t for n in range(6) for t in quad(lambda x, y, n=n: ground(n, x, y))]
    sprites = [n for n in SPR]
    sprites.insert(3, "lia_left")
    sprite_tiles = []
    for name in sprites:
        rows = [r[::-1] for r in SPR["lia_side"]] if name == "lia_left" else SPR[name]
        for g in (0, 5):                                    # sobre chão e sobre caminho
            sprite_tiles += quad(lambda x, y: COL[rows[y][x]] or ground(g, x, y))
    assert len(tiles) <= 256, len(tiles)
    SID = {n: i for i, n in enumerate(sprites)}
    SID["lia_right"] = SID["lia_side"]

    # Game Boy: 0 branco .. 3 preto
    shades = [0, 3, 0, 0, 2, 2, 2, 1, 0, 2, 1, 1, 2, 0, 2, 3]
    if plat == "gb":
        shades[1], shades[2] = 3, 0
    out = ["#include <stdint.h>", c_array("uint8_t", "tiles", encode_tiles(plat, tiles, shades)),
           f"#define TILE_COUNT {len(tiles)}"]
    out.append(c_array("uint8_t", "box_tiles", box))
    out.append(c_array("uint8_t", "meta_tiles", meta))
    out.append(c_array("uint8_t", "sprite_tiles", sprite_tiles))
    out.append(f"#define TILE_SPACE {code[' ']}\n#define TILE_ARROW {code['>']}")
    out.append(c_array("uint8_t", "digit_tiles", [code[c] for c in "0123456789"]))
    for n, p in enumerate(G["PALS"]):
        cols = [p[0], *G["objpal"][1:13], *p[1:]]
        out.append(c_array("uint16_t", f"pal{n}", [color(plat, c) for c in cols]))
    out.append("static const uint16_t * const palettes[] = {pal0,pal1,pal2,pal3,pal4};")
    for n, m in enumerate(G["MAPS"]):
        out.append(c_array("uint8_t", f"map{n}", [G["CHARS"][c] for row in m for c in row]))
    out.append("static const uint8_t * const maps[] = {map0,map1,map2,map3,map4};")
    out.append(c_array("uint8_t", "solid", G["SOLID"]))
    for n, es in enumerate(G["ENT"]):
        data = []
        for s, x, y, need, hide, script in es:
            data += [SID[s], x, y, flags[need] if need else 0, flags[hide] if hide else 0, names.index(script)]
        out.append(c_array("uint8_t", f"ent{n}", data + [255]))
    out.append("static const uint8_t * const entities[] = {ent0,ent1,ent2,ent3};")
    out.append(c_array("uint16_t", "script_start", [start[n] for n in names]))
    out.append(c_array("uint8_t", "script", blob))
    for i, s in enumerate(strings):
        out.append(c_array("uint8_t", f"str{i}", [254 if c == "\n" else 253 if c == "\f" else code[c] for c in s] + [0]))
    out.append("static const uint8_t * const strings[] = {" + ",".join(f"str{i}" for i in range(len(strings))) + "};")
    out += [f"#define T_{k.upper()} {v}" for k, v in ui.items()]
    out.append(c_array("uint8_t", "place_names", places))
    for field, values in [("sprite", [SID[e[0]] for e in enemies]), ("hp", [e[1] for e in enemies]),
                          ("atk", [e[2] for e in enemies]), ("name", [e[3] for e in enemies])]:
        out.append(c_array("uint8_t", "enemy_" + field, values))
    out += [f"#define S_{n.upper()} {i}" for n, i in SID.items()]

    audio = G["audio"]
    for name, (melody, bass, unit) in audio.SONGS.items():
        if name == "silence": continue
        frames = round(unit * 60 / 64)                      # o driver do SNES conta a 64 Hz
        out.append(c_array("uint8_t", f"m_{name}", stream(melody, frames)))
        out.append(c_array("uint8_t", f"b_{name}", stream(bass, frames)))
    order = ["village", "past", "future", "tower", "battle", "title", "ending"]
    for p in "mb":
        out.append(f"static const uint8_t * const {p}_songs[] = {{" + ",".join(f"{p}_{n}" for n in order) + "};")
    out += [f"#define SONG_{n.upper()} {i}" for i, n in enumerate(order)]
    for name, (_, notes, unit) in audio.SFX.items():
        out.append(c_array("uint8_t", "sfx_" + name, stream(notes, max(1, round(unit * 60 / 64)))))
    (work / "data.h").write_text("\n".join(out) + "\n", encoding="utf-8")
