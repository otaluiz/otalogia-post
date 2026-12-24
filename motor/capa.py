#!/usr/bin/env python3
"""Capa do estilo post (P1): recorta a pessoa de uma foto real e gera o fundo original alinhado ao recorte.

Uso: python capa.py <foto> <carrossel.json> --crop x0,y0,x1,y1 [--largura 540] [--lado esquerda|centro|direita]
  crop em pixels da foto já na orientação certa, com a pessoa inteira na largura (o topo precisa de folga acima do cabelo).
Grava capa_recorte.png e capa_fundo.jpg ao lado do JSON e ajusta o slide 1. Rode um por vez: o modelo usa muita memória.
"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageOps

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
    rec.crop(bb).save(j.parent / "capa_recorte.png")
    foto.resize((1398, round(1398 * (cx[3] - cx[1]) / (cx[2] - cx[0]))), Image.LANCZOS, box=cx).save(j.parent / "capa_fundo.jpg", quality=90)
    s.update(imagem="capa_fundo.jpg", foco="50% 0%", recorte="capa_recorte.png", recorte_largura=a.largura)
    s.pop("recorte_lado", None)
    if a.lado != "centro":
        s["recorte_lado"] = a.lado
    j.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("ok:", j.parent.name, [round(v) for v in cx])


if __name__ == "__main__":
    main()
