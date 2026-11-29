#!/usr/bin/env python3
"""Joga a ROM do início ao fim num núcleo libretro. Uso: test_rom.py CORE.so [pasta_de_capturas]"""
import array, ctypes as C, re, sys, runpy, wave
from pathlib import Path
from PIL import Image

root = Path(__file__).resolve().parent.parent
CODE = runpy.run_path(str(root / "tools/gen.py"))["CODE"]
CHAR = {v: k for k, v in CODE.items()}
sym = {m[2]: int(m[1], 16) for m in re.finditer(r"al (\w+) \.(\w+)", (root / "build/labels.txt").read_text())}
rom = (root / "build/ecos-do-tempo.sfc").read_bytes()
shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None

core = C.CDLL(sys.argv[1])
frame = {"img": None, "fmt": 0, "pad": set()}
ENV = C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p)
VID = C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t)
AUD = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
BAT = C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t)
POLL = C.CFUNCTYPE(None)
INP = C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint)
# libretro environment callback.
def env(cmd, data):
    if cmd == 10:
        frame["fmt"] = C.cast(data, C.POINTER(C.c_int))[0]
        return True
    return False
# Capture a video frame.
def video(data, w, h, pitch):
    if data:
        mode = {1: ("RGB", "BGRX"), 2: ("RGB", "BGR;16"), 0: ("RGB", "BGR;15")}[frame["fmt"]]
        frame["img"] = Image.frombytes(mode[0], (w, h), C.string_at(data, pitch * h), "raw", mode[1], pitch)
pcm = bytearray()
# Capture audio.
def audio_batch(data, n):
    pcm.extend(C.string_at(data, n * 4)); return n
# Report held buttons to the core.
def state(port, dev, idx, i):
    return int(port == 0 and i in frame["pad"])
cbs = [ENV(env), VID(video), AUD(lambda l, r: pcm.extend(l.to_bytes(2, 'little', signed=True) + r.to_bytes(2, 'little', signed=True))), BAT(audio_batch), POLL(lambda: None), INP(state)]
for name, cb in zip(["environment", "video_refresh", "audio_sample", "audio_sample_batch", "input_poll", "input_state"], cbs):
    getattr(core, "retro_set_" + name)(cb)
# libretro game info structure.
class GameInfo(C.Structure):
    _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]
core.retro_init()
buf = C.create_string_buffer(rom, len(rom))
info = GameInfo(str(root / "build/ecos-do-tempo.sfc").encode(), C.cast(buf, C.c_void_p), len(rom), None)
core.retro_load_game.restype = C.c_bool
assert core.retro_load_game(C.byref(info)), "o emulador recusou a ROM"
core.retro_get_memory_data.restype = C.c_void_p
wram = core.retro_get_memory_data(2)
mem = lambda n: C.string_at(wram + sym[n], 1)[0]

B = dict(B=0, START=3, UP=4, DOWN=5, LEFT=6, RIGHT=7, A=8)
total = [0]
# Run n frames holding buttons.
def run(n=1, *keys):
    frame["pad"] = {B[k] for k in keys}
    for _ in range(n):
        core.retro_run(); total[0] += 1
        assert total[0] < 80000, "travou:\n" + screen()
# Press and release a button.
def tap(k): run(3, k); run(12)
# Read the on-screen text from memory.
def screen():
    m = C.string_at(wram + sym["bg1map"], 2048)
    return "\n".join("".join(CHAR.get(m[(r*32+c)*2], " ") if len(CHAR.get(m[(r*32+c)*2], " ")) == 1 else " "
                             for c in range(32)) for r in range(28))
# Assert that text is on screen.
def expect(text):
    assert text in screen(), f"esperava {text!r}:\n{screen()}"
# Save a screenshot.
def shot(name):
    if shots:
        run(2); frame["img"].resize((512, 448), Image.NEAREST).save(shots / f"{name}.png")
SONGS = runpy.run_path(str(root / "tools/audio.py"))
heard = {}
# Check that the expected music is playing.
def listen(name, frames=200):
    """Confere a música pedida e que o som está saindo (sem estourar)."""
    assert mem("sndsong") == SONGS["SONG_ID"][name] + 0x20, (name, mem("sndsong"))
    del pcm[:]; run(frames)
    a = array.array("h", bytes(pcm))[::2]
    rms = (sum(x * x for x in a) / len(a)) ** 0.5
    crossings = sum((a[i] < 0) != (a[i+1] < 0) for i in range(len(a) - 1))
    assert rms > 300 and max(map(abs, a)) < 32700 and crossings > 100, (name, rms, crossings)
    heard[name] = (round(rms), crossings, bytes(pcm))
# Is a dialogue box visible?
def box(): return C.string_at(wram + sym["bg1map"] + (19*32+1)*2, 1)[0] == CODE["BOX_TL"]
log = []
# Advance a dialogue, fighting if a battle starts.
def dialog(snap=None):
    run(6)
    if not box(): tap("A")
    assert box(), "nenhum diálogo:\n" + screen()
    run(150)
    if snap: shot(snap)
    for _ in range(60):
        in_battle = "PV do inimigo" in screen()
        if in_battle: battle()
        elif "Obrigado" in screen() or not box(): return
        else:
            log.append(screen()); tap("A"); run(100)
    raise AssertionError("diálogo sem fim")
# Peak audio level.
def loud():
    a = array.array("h", bytes(pcm))
    return max(map(abs, a), default=0)
sfx_heard = set()
# Play a battle with a simple strategy.
def battle():
    run(10); first = True
    for _ in range(200):
        s = screen()
        if "PV do inimigo" not in s: run(10); return
        if "Atacar" in s:
            want = 2 if mem("hp") <= 22 and mem("potions") else 1 if mem("mp") >= 4 else 0
            if first: shot(f"batalha{mem('enemy')}"); first = False
            while mem("sel") != want: tap("DOWN" if mem("sel") < want else "UP")
        del pcm[:]; tap("A"); run(30)
        for text, name in (("Vitória", "win"), ("Lia caiu", "lose"), ("Lia atacou", "attack"), ("Pulso do Tempo! Dano", "pulse"), ("O inimigo atacou", "hurt")):
            if text in screen():
                assert loud() > 500, "efeito mudo: " + name
                sfx_heard.add(name)
    raise AssertionError("batalha sem fim")
# Walk along one axis to a coordinate.
def walk(axis, target):
    var = "hx" if axis == "x" else "hy"
    for _ in range(200):
        v = mem(var)
        if abs(v - target) <= 3: run(3); return
        run(1, ("RIGHT" if v < target else "LEFT") if axis == "x" else ("DOWN" if v < target else "UP"))
    raise AssertionError(f"não cheguei em {var}={target}, parei em {mem('hx')},{mem('hy')}\n" + screen())
# Walk through a list of waypoints.
def go(*steps):
    for a, v in steps: walk(a, v)

run(60); expect("ECOS DO TEMPO"); expect("Criado e programado por"); expect("André Bismara"); shot("titulo"); listen("title")
tap("START"); run(30); expect("VILA AURORA"); shot("vila"); listen("village")
# paredes bloqueiam
run(200, "LEFT"); assert 13 <= mem("hx") < 112, mem("hx")
run(150, "RIGHT"); assert mem("hx") > 112
go(("x", 112))
go(("y", 64)); dialog("dialogo"); assert mem("flags") == 0
go(("y", 80), ("x", 48)); tap("A"); run(30); assert mem("cur_map") == 1; shot("passado"); listen("past")
go(("y", 128), ("x", 112), ("y", 64))
# derrota: com 1 PV o lobo vence, o roteiro para e dá para tentar de novo
real_battle = battle
# Write a byte into emulated RAM.
def poke(n, v): C.memset(wram + sym[n], v, 1)
# Force a defeat to test that path.
def losing():
    run(10); listen("battle")
    poke("hp", 1); poke("mp", 0); poke("potions", 0); real_battle()
battle = losing; dialog(); battle = real_battle
assert mem("level") == 1 and mem("hp") == mem("maxhp") and C.string_at(wram + sym["flags"] + 2, 1)[0] == 0
poke("potions", 2)
dialog(); assert mem("level") == 2, "perdeu para o lobo"
go(("y", 128), ("x", 32), ("y", 160)); tap("A"); run(30); assert mem("cur_map") == 0
go(("y", 80), ("x", 192)); tap("A"); run(30); assert mem("cur_map") == 2; shot("futuro"); listen("future")
go(("y", 128), ("x", 64)); dialog()
go(("x", 112), ("y", 64)); dialog(); assert mem("level") == 3, "perdeu para a sentinela"
go(("y", 128), ("x", 208), ("y", 160)); tap("A"); run(30); assert mem("cur_map") == 0
go(("y", 80), ("x", 112), ("y", 64)); dialog()
go(("y", 128), ("x", 160)); dialog()
go(("x", 112), ("y", 160)); tap("A"); run(30); assert mem("cur_map") == 3; shot("torre"); listen("tower")
go(("y", 64)); dialog()
run(60); expect("O tempo voltou a correr"); expect("Criado e programado por"); expect("André Bismara"); shot("final")
listen("ending", 600)
tap("A"); run(60); expect("Aperte START"); expect("ECOS DO TEMPO")
for name, (rms, zc, _) in heard.items(): print(f"som {name}: volume {rms}, oscilações {zc}")
assert len({h[2] for h in heard.values()}) == len(heard) == 7
if shots:
    with wave.open(str(shots / "previa.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(32040)
        for name in ("title", "village", "past", "future", "tower", "battle", "ending"): w.writeframes(heard[name][2])
print("efeitos com som:", sorted(sfx_heard))
assert {"win", "lose"} <= sfx_heard
print(f"OK: jogo completo em {total[0]} quadros")
