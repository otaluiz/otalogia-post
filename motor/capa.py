#!/usr/bin/env python3
"""Capa do estilo post (P1): recorta a pessoa de uma foto real e gera o fundo original alinhado ao recorte.

Uso: python capa.py <foto> <carrossel.json> --crop x0,y0,x1,y1 [--largura 540] [--lado esquerda|centro|direita]
  crop em pixels da foto já na orientação certa, com a pessoa inteira na largura (o topo precisa de folga acima do cabelo).
A foto sai com tratamento de cor (tratar): só luz, contraste e tom, nunca o rosto.
Grava capa_recorte.png e capa_fundo.jpg ao lado do JSON e ajusta o slide 1. Rode um por vez: o modelo usa muita memória.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

CARD, POP, BORDA, ALTURA = 936, 74, 2, 700  # medidas do card no carrossel.css, em unidades de 1080


def caixa_fundo(fig, largura, lado, foto):
    """Trecho da foto que cai atrás da figura na mesma escala. fig = (x0, y0, x1) da figura aparada, em px da foto."""
    p = (fig[2] - fig[0]) / largura  # px da foto por unidade do card
    folga = {"esquerda": 0, "centro": (CARD - largura) / 2, "direita": CARD - largura}[lado]
    x, y = fig[0] - folga * p, fig[1] + POP * p
    cx = (x + BORDA * p, y + BORDA * p, x + (CARD - BORDA) * p, min(foto[1], y + ALTURA * p))
    if cx[0] < 0 or cx[2] > foto[0]:
        raise SystemExit(f"o fundo sai da foto ({cx[0]:.0f}..{cx[2]:.0f} de {foto[0]}): mude --lado ou aumente --largura")
    if (cx[3] - cx[1]) / p < 560:
        raise SystemExit("a foto acaba antes da base do card: diminua --largura")
    return cx


def _cor(rgb, gama, satura, luz):
    """Exposição, contraste em S, meio-tom quente e saturação. rgb de 0 a 1."""
    x = np.clip(rgb, 0, 1) ** gama
    x = x * .65 + x * x * (3 - 2 * x) * .35
    l = x @ np.array([.2126, .7152, .0722], np.float32)
    x = l[..., None] + (x - l[..., None]) * satura
    x = x + l[..., None] * (1 - l[..., None]) * np.array([.10, .02, -.10], np.float32)  # puxa pro laranja da marca
    return np.clip(x * luz, 0, 1)


def tratar(rec, fundo):
    """Mesma cor nas duas camadas: clareia a pessoa se a foto estiver escura e segura o fundo para ela saltar."""
    r = np.asarray(rec.convert("RGBA"), np.float32) / 255
    topo = r[: r.shape[0] // 3]
    claro = float((topo[..., :3] @ np.array([.2126, .7152, .0722], np.float32))[topo[..., 3] > .9].mean())
    gama = float(np.clip(np.log(.36) / np.log(claro), .72, 1))
    figura = Image.fromarray((_cor(r[..., :3], gama, 1.06, 1) * 255).astype("uint8")).filter(ImageFilter.UnsharpMask(2, 45, 2))
    figura.putalpha(rec.getchannel("A"))
    f = np.asarray(fundo.convert("RGB"), np.float32) / 255
    h, w = f.shape[:2]
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    vinheta = 1 - .22 * np.clip((x * x + y * y) / 2, 0, 1)
    f = _cor(f, (gama + 1) / 2, .78, .86) * vinheta[..., None]
    return figura, Image.fromarray((f * 255).astype("uint8"))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("foto"); a.add_argument("json"); a.add_argument("--crop", required=True)
    a.add_argument("--largura", type=int, default=540)
    a.add_argument("--lado", choices=("esquerda", "centro", "direita"), default="centro")
    a = a.parse_args()
    from rembg import new_session, remove
    foto = ImageOps.exif_transpose(Image.open(a.foto)).convert("RGB")
    x0, y0, x1, y1 = map(int, a.crop.split(","))
    rec = foto.crop((x0, y0, x1, y1))
    rec.thumbnail((1300, 1700))
    k = (x1 - x0) / rec.width
    rec = remove(rec, session=new_session("birefnet-portrait"))
    bb = rec.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    fig = (x0 + bb[0] * k, y0 + bb[1] * k, x0 + bb[2] * k)
    cx = caixa_fundo(fig, a.largura, a.lado, foto.size)
    j = Path(a.json); d = json.loads(j.read_text(encoding="utf-8")); s = d["slides"][0]
    fundo = foto.resize((1398, round(1398 * (cx[3] - cx[1]) / (cx[2] - cx[0]))), Image.LANCZOS, box=cx)
    figura, fundo = tratar(rec.crop(bb), fundo)
    figura.save(j.parent / "capa_recorte.png")
    fundo.save(j.parent / "capa_fundo.jpg", quality=90)
    s.update(imagem="capa_fundo.jpg", foco="50% 0%", recorte="capa_recorte.png", recorte_largura=a.largura)
    s.pop("recorte_lado", None)
    if a.lado != "centro":
        s["recorte_lado"] = a.lado
    j.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("ok:", j.parent.name, [round(v) for v in cx])


if __name__ == "__main__":
    main()
