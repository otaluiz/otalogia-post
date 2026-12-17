"""
Sticker "zine" para a colagem do T2c (ref. collage halftone P&B + acentos azuis, 2026-12-10):
foto em fundo liso -> recorte (rembg isnet) -> P&B em retícula de pontos (binária, 45°) -> borda branca de papel
recortado (levemente irregular) + sombra suave. Saída PNG transparente, pronta para "stickers" com "colagem_estilo":"zine".

Uso: python sticker_zine.py <entrada> <saida> [--cell 9] [--borda 16]
"""
import sys

import numpy as np
from PIL import Image, ImageFilter, ImageOps


def retícula(lum, cell, ang=45):
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    a = np.deg2rad(ang)
    u = (xx * np.cos(a) + yy * np.sin(a)) / cell
    v = (-xx * np.sin(a) + yy * np.cos(a)) / cell
    d = np.hypot(u - np.round(u), v - np.round(v)) / 0.7071          # 0 centro .. 1 canto
    return d ** 2 > (1 - lum) * 1.15                                 # True = papel (ponto cresce na sombra)


def zine(im, cell=9, borda=16):
    from rembg import new_session, remove
    rec = remove(im.convert("RGB"), session=new_session("isnet-general-use"))
    rec = rec.crop(rec.getbbox())
    pad = borda * 3
    rec = ImageOps.expand(rec, pad, fill=(0, 0, 0, 0))
    alpha = rec.getchannel("A").point(lambda v: 255 if v > 128 else 0)
    g = ImageOps.autocontrast(rec.convert("L"), cutoff=2)
    lum = np.asarray(g).astype(float) / 255
    pontos = np.where(retícula(lum, cell), 236, 22).astype("uint8")   # papel claro, tinta quase preta
    tinta = Image.fromarray(pontos)
    # borda de papel: alpha dilatado, com bordas um pouco quebradas
    papel = alpha.filter(ImageFilter.MaxFilter(borda * 2 + 1)).filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 110 else 0)
    sombra = papel.filter(ImageFilter.GaussianBlur(borda))
    out = Image.new("RGBA", rec.size, (0, 0, 0, 0))
    out.paste(Image.new("RGBA", rec.size, (0, 0, 0, 70)), (borda // 2, borda), sombra)
    out.paste(Image.new("RGBA", rec.size, (250, 250, 247, 255)), (0, 0), papel)
    out.paste(Image.merge("RGBA", (tinta, tinta, tinta, Image.new("L", rec.size, 255))), (0, 0), alpha)
    return out.crop(out.getbbox())


if __name__ == "__main__":
    a = sys.argv[1:]
    cell = int(a[a.index("--cell") + 1]) if "--cell" in a else 9
    borda = int(a[a.index("--borda") + 1]) if "--borda" in a else 16
    zine(Image.open(a[0]), cell, borda).save(a[1])
