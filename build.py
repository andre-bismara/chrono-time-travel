#!/usr/bin/env python3
"""Monta build/ecos-do-tempo.sfc (requer cc65)."""
import os, subprocess, sys
from pathlib import Path
os.chdir(Path(__file__).parent)
Path("build").mkdir(exist_ok=True)
subprocess.run([sys.executable, "tools/gen.py"], check=True)
subprocess.run(["ca65", "-g", "-I", "src", "-o", "build/main.o", "src/main.s"], check=True)
subprocess.run(["ld65", "-C", "src/lorom.cfg", "-Ln", "build/labels.txt", "-o", "build/bank0.bin", "build/main.o"], check=True)
rom = bytearray(Path("build/bank0.bin").read_bytes())
assert len(rom) == 0x8000
rom += b"\xFF" * (0x40000 - len(rom))          # completa 256 KB
rom[0x7FDC:0x7FE0] = b"\xFF\xFF\x00\x00"
total = sum(rom) & 0xFFFF                       # soma de verificação do cabeçalho
rom[0x7FDC:0x7FE0] = (total ^ 0xFFFF).to_bytes(2, "little") + total.to_bytes(2, "little")
Path("build/ecos-do-tempo.sfc").write_bytes(rom)
print("ROM pronta:", len(rom), "bytes")
