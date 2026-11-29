#!/usr/bin/env python3
"""Joga as versões Mega Drive, Game Gear e Game Boy do início ao fim num núcleo libretro.
Uso: test.py [pasta_de_capturas] (rode build.py antes)."""
import array, ctypes as C, runpy, subprocess, sys
from collections import deque
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "hal")]
import platlib
G = runpy.run_path(str(HERE.parent / "tools/gen.py"))

CORES = Path("/usr/lib/x86_64-linux-gnu/libretro")
SETUP = {"md": ("genesis_plus_gx", ".md"), "gg": ("genesis_plus_gx", ".gg"), "gb": ("gambatte", ".gb")}
# Play one platform from start to finish in a libretro core.
def play(plat, shots):
    name, ext = SETUP[plat]
    path = HERE / "build" / ("ecos-do-tempo" + ext)
    rom = path.read_bytes()
    core = C.CDLL(str(CORES / f"{name}_libretro.so"))
    frame = {"img": None, "fmt": 0, "pad": set()}
    pcm = bytearray()
    # libretro environment callback.
    def env(cmd, data):
        if cmd == 3:                        # can duplicate frames
            C.cast(data, C.POINTER(C.c_bool))[0] = True
            return True
        if cmd == 10:
            frame["fmt"] = C.cast(data, C.POINTER(C.c_int))[0]
            return True
        return False
    # Capture a video frame.
    def video(data, w, h, pitch):
        if data:
            raw = {1: "BGRX", 2: "BGR;16", 0: "BGR;15"}[frame["fmt"]]
            frame["img"] = Image.frombytes("RGB", (w, h), C.string_at(data, pitch * h), "raw", raw, pitch)
    # Capture audio.
    def batch(data, n):
        pcm.extend(C.string_at(data, n * 4)); return n
    types = [("environment", C.CFUNCTYPE(C.c_bool, C.c_uint, C.c_void_p), env),
             ("video_refresh", C.CFUNCTYPE(None, C.c_void_p, C.c_uint, C.c_uint, C.c_size_t), video),
             ("audio_sample", C.CFUNCTYPE(None, C.c_int16, C.c_int16),
              lambda l, r: pcm.extend(array.array("h", [l, r]).tobytes())),
             ("audio_sample_batch", C.CFUNCTYPE(C.c_size_t, C.c_void_p, C.c_size_t), batch),
             ("input_poll", C.CFUNCTYPE(None), lambda: None),
             ("input_state", C.CFUNCTYPE(C.c_int16, C.c_uint, C.c_uint, C.c_uint, C.c_uint),
              lambda port, dev, idx, i: int(port == 0 and i in frame["pad"]))]
    keep = []
    for n, t, f in types:
        keep.append(t(f))
        getattr(core, "retro_set_" + n)(keep[-1])
    # libretro game info structure.
    class Info(C.Structure):
        _fields_ = [("path", C.c_char_p), ("data", C.c_void_p), ("size", C.c_size_t), ("meta", C.c_char_p)]
    core.retro_init()
    buf = C.create_string_buffer(rom, len(rom))
    info = Info(str(path).encode(), C.cast(buf, C.c_void_p), len(rom), None)
    core.retro_load_game.restype = C.c_bool
    assert core.retro_load_game(C.byref(info)), "emulator rejected the ROM"
    core.retro_get_memory_data.restype = C.c_void_p
    ram = core.retro_get_memory_data(2)

    sym = platlib.symbols(plat, HERE / "build" / plat)
    base = {"md": 0xFF0000, "gb": 0xC000, "gg": 0xC000}[plat]
    # Read a game variable from emulated RAM.
    def read(var, size=1, offset=0):
        at = (sym[var] & 0xFFFFFF) - base + offset
        if plat == "md":                    # 68000 memory is stored byte swapped
            return int.from_bytes(bytes(C.string_at(ram + ((at + i) ^ 1), 1)[0] for i in range(size)), "big")
        return int.from_bytes(C.string_at(ram + at, size), "little")
    total = [0]
    # Run n frames holding the given buttons.
    def run(n=1, *keys):
        frame["pad"] = set(keys)
        for _ in range(n):
            core.retro_run(); total[0] += 1
            assert total[0] < 60000, "took too long"
    # Press and release a button.
    def tap(*keys): run(2, *keys); run(2)
    # Save a screenshot.
    def shot(label):
        if shots:
            run(3)
            w, h = frame["img"].size
            k = 4 if w <= 160 else 2
            frame["img"].resize((w * k, h * k), Image.NEAREST).save(shots / f"{plat}-{label}.png")
    # Measure the loudness of the current audio.
    def sound(label):
        del pcm[:]; run(120)
        a = array.array("h", bytes(pcm))[::2]
        mean = sum(a) / len(a)
        rms = (sum((x - mean) ** 2 for x in a) / len(a)) ** 0.5
        assert max(map(abs, a)) <= 32767
        return round(rms)


    A, START, UP, DOWN, LEFT, RIGHT = 8, 3, 4, 5, 6, 7
    TITLE, WALK, DIALOG, MENU, MESSAGE, ENDING = range(6)
    taken = set()
    # Save one screenshot per label.
    def snap(label):
        if label not in taken:
            taken.add(label); shot(label)
    # Read the story flags.
    def flags(): return [read("flags", 1, i) for i in range(8)]
    # Entities currently visible on the map.
    def visible():
        f = flags()
        out = []
        for s, x, y, need, hide, script in G["ENT"][read("cur_map")]:
            if (not need or f[G["F"][need]]) and not (hide and f[G["F"][hide]]):
                out.append((script, x, y))
        return out
    # Find the key presses that walk to a character.
    def path_to(script):
        ents = visible()
        tx, ty = next((x, y) for s, x, y in ents if s == script)
        grid = G["MAPS"][read("cur_map")]
        solid = lambda x, y: G["SOLID"][G["CHARS"][grid[y][x]]] or any((x, y) == (a, b) for _, a, b in ents)
        near = lambda x, y: [s for s, a, b in ents if abs(a - x) <= 1 and abs(b - y) <= 1]
        queue, seen = deque([((read("hx"), read("hy")), [])]), set()
        while queue:
            (x, y), keys = queue.popleft()
            if near(x, y)[:1] == [script]: return keys
            for key, dx, dy in ((UP, 0, -1), (DOWN, 0, 1), (LEFT, -1, 0), (RIGHT, 1, 0)):
                p = (x + dx, y + dy)
                if p not in seen and not solid(*p):
                    seen.add(p); queue.append((p, keys + [key]))
        raise AssertionError(f"no way to {script}")
    music = {}
    battles = [0]
    # Walk to a character and play through the interaction.
    def visit(script, label=None):
        for key in path_to(script):
            before = read("hx"), read("hy")
            run(2, key); run(10)
            assert (read("hx"), read("hy")) != before, ("blocked", before, key)
        snap(f"map{read('cur_map')}")
        tap(A); run(30)
        in_battle = False
        for _ in range(900):
            mode = read("mode")
            if mode == WALK: return
            if mode == ENDING: return
            if mode == DIALOG:
                run(90); snap("dialog" if label is None else label)
                if read("mode") != DIALOG: continue
                tap(A); run(8)
            elif mode == MENU:
                if not in_battle:
                    in_battle = True; battles[0] += 1
                    music[f"battle{battles[0]}"] = sound("battle")
                run(20); snap(f"battle{battles[0]}")
                enemy, hp, mp, potions = (read(v) for v in ("enemy", "hp", "mp", "potions"))
                worst = G["EN"][enemy][2] + 3
                want = 2 if hp <= worst + 2 and potions else 1 if mp >= 4 else 0
                for _ in range(3):
                    now = read("sel")
                    if now == want: break
                    tap(DOWN if now < want else UP); run(3)
                tap(A); run(40)
            else:
                run(6); snap("message"); tap(A); run(40)
        raise AssertionError(f"stuck in {script}, mode {read('mode')}")

    run(120); assert read("mode") == TITLE; shot("title")
    music["title"] = sound("title")
    tap(START); run(40); assert read("mode") == WALK and read("cur_map") == 0
    music["village"] = sound("village")
    shot("village")
    visit("bento_talk"); assert flags()[G["F"]["QUEST"]]
    visit("rosa_talk"); assert read("potions") == 3
    visit("go_past"); assert read("cur_map") == 1
    music["past"] = sound("past")
    visit("iara_talk"); visit("wolf_fight"); assert flags()[G["F"]["WOLF"]], "wolf"
    visit("go_home1"); assert read("cur_map") == 0
    visit("go_future"); assert read("cur_map") == 2
    music["future"] = sound("future")
    visit("zeca_talk"); visit("drone_fight"); assert flags()[G["F"]["DRONE"]], "drone"
    visit("go_home2"); visit("bento_talk"); assert flags()[G["F"]["TOWER"]]
    visit("rosa_talk"); visit("go_tower"); assert read("cur_map") == 3
    music["tower"] = sound("tower")
    for attempt in range(4):
        visit("boss_fight")
        if read("mode") == ENDING: break
    assert read("mode") == ENDING, "boss not beaten"
    run(30); shot("ending")
    music["ending"] = sound("ending")
    assert all(v > 150 for v in music.values()), music
    level = read("level")
    tap(A); run(60); assert read("mode") == TITLE
    print(f"{plat}: OK  full game, {battles[0]} battles, level {level}, frames {total[0]}, sound {music}")

if __name__ == "__main__":
    shots = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
    if len(sys.argv) > 2:
        play(sys.argv[2], shots)
    else:                                   # one process per emulator
        if shots: shots.mkdir(parents=True, exist_ok=True)
        bad = [p for p in SETUP if subprocess.run([sys.executable, __file__, str(shots or "/tmp/shots"), p]).returncode]
        sys.exit(f"failed: {bad}" if bad else 0)
