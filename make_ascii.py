#!/usr/bin/env python3
"""Convierte una foto en ASCII -> ascii.txt.   Uso: python make_ascii.py foto.jpg [columnas] [--invert]"""
import sys
from PIL import Image, ImageOps

CHARS = " .:-=+*#%@"

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    path = sys.argv[1]
    cols = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].isdigit() else 40
    invert = "--invert" in sys.argv
    img = ImageOps.autocontrast(Image.open(path).convert("L"))
    rows = int(cols * img.height / img.width * 0.5)  # los caracteres son ~2x mas altos que anchos
    img = img.resize((cols, rows))
    chars = CHARS if invert else CHARS[::-1]
    px = img.tobytes()
    lines = ["".join(chars[p * (len(chars) - 1) // 255] for p in px[r*cols:(r+1)*cols]) for r in range(rows)]
    open("ascii.txt", "w", encoding="utf-8").write("\n".join(lines))
    print(f"ascii.txt generado ({cols}x{rows})")

main()
