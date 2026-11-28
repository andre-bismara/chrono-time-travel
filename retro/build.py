#!/usr/bin/env python3
"""Compila as versões Mega Drive, Game Boy e Game Gear e gera os zips em ../release.
Precisa de: sdcc e gcc-m68k-linux-gnu."""
import subprocess, sys, zipfile
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "hal"), str(HERE / "c")]
import platlib, gen

readme = (HERE / "LEIA-ME.txt").read_bytes()
for (plat, ext), label in zip(platlib.PLATFORMS.items(), ["megadrive", "gameboy", "gamegear"]):
    work = HERE / "build" / plat
    work.mkdir(parents=True, exist_ok=True)
    gen.generate(plat, work)
    rom = HERE / "build" / ("ecos-do-tempo" + ext)
    platlib.build(plat, "ECOS DO TEMPO", [HERE / "c" / "game.c"], work, rom)
    with zipfile.ZipFile(HERE.parent / "release" / f"ecos-do-tempo-{label}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(rom, rom.name)
        z.writestr("LEIA-ME.txt", readme)
print("pronto")
