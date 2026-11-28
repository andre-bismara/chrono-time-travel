"""Confere pela cor se a captura mostra a tela de título ou a vila."""
import sys
from PIL import Image

img = Image.open(sys.argv[1]).convert("RGB").resize((320, 180))
px = list(img.getdata())
green = sum(g > r + 40 and g > b + 40 for r, g, b in px) / len(px)
blue = sum(b > r + 20 and b > g + 20 for r, g, b in px) / len(px)
print(f"{sys.argv[2]}: verde={green:.2f} azul={blue:.2f}")
assert (blue > 0.3 and green < 0.05) if sys.argv[2] == "titulo" else green > 0.2
