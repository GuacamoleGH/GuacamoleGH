#!/usr/bin/env python3
"""Foto -> ASCII para el README. Genera ascii_dark.txt y ascii_light.txt (uno por tema).

Ejemplos:
  python make_ascii.py foto.jpg
  python make_ascii.py foto.jpg --cols 60 --contrast 1.6 --ramp fine
  python make_ascii.py foto.jpg --crop 0.15,0.05,0.85,0.75     # izq,arriba,der,abajo (fracciones)
  python make_ascii.py foto.jpg --nobg                         # quita el fondo (pip install rembg onnxruntime)
"""
import argparse
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

RAMPS = {
    "classic": " .:-=+*#%@",
    "fine": " .'`^,:;Il!i><~+_-?][}{1)(|tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$",
}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--cols", type=int, default=50)
    ap.add_argument("--contrast", type=float, default=1.4)
    ap.add_argument("--gamma", type=float, default=1.0, help=">1 aclara, <1 oscurece")
    ap.add_argument("--ramp", choices=RAMPS, default="classic")
    ap.add_argument("--crop", help="izq,arriba,der,abajo en fracciones 0-1")
    ap.add_argument("--nobg", action="store_true", help="quitar fondo con rembg")
    ap.add_argument("--equalize", action="store_true", help="realza detalle local (ojos, boca...)")
    ap.add_argument("--sharp", type=int, default=150, help="nitidez 0-300")
    a = ap.parse_args()

    img = Image.open(a.image).convert("RGBA")
    if a.crop:
        l, t, r, b = map(float, a.crop.split(","))
        w, h = img.size
        img = img.crop((int(l * w), int(t * h), int(r * w), int(b * h)))
    if a.nobg:
        from rembg import remove
        img = remove(img)

    rows = max(1, int(a.cols * img.height / img.width * 0.5))  # celda ~ 6x12 px
    big = img.resize((a.cols * 4, rows * 4), Image.LANCZOS)          # afilar antes de reducir
    big = big.filter(ImageFilter.UnsharpMask(radius=3, percent=a.sharp, threshold=2))
    img = big.resize((a.cols, rows), Image.LANCZOS)
    alpha = img.getchannel("A")
    gray = img.convert("RGB").convert("L")
    if a.equalize:
        gray = ImageOps.equalize(gray, mask=alpha.point(lambda p: 255 if p > 128 else 0))
    gray = ImageOps.autocontrast(gray, cutoff=2)
    gray = ImageEnhance.Contrast(gray).enhance(a.contrast)
    gray = gray.point(lambda p: int(255 * (p / 255) ** (1 / a.gamma)))

    ramp, n = RAMPS[a.ramp], len(RAMPS[a.ramp])
    lum, mask = gray.tobytes(), alpha.tobytes()

    def render(invert):
        lines = []
        for r in range(rows):
            row = ""
            for c in range(a.cols):
                i = r * a.cols + c
                if mask[i] < 128:
                    row += " "
                else:
                    p = 255 - lum[i] if invert else lum[i]
                    row += ramp[p * (n - 1) // 255]
            lines.append(row.rstrip())
        return "\n".join(lines)

    # tema oscuro: texto claro sobre fondo oscuro -> lo claro de la foto = caracteres densos
    open("ascii_dark.txt", "w", encoding="utf-8").write(render(invert=False))
    # tema claro: texto oscuro sobre fondo claro -> lo oscuro de la foto = caracteres densos
    open("ascii_light.txt", "w", encoding="utf-8").write(render(invert=True))
    print(f"Generados ascii_dark.txt y ascii_light.txt ({a.cols}x{rows})")

main()
