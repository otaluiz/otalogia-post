#!/usr/bin/env python3
"""Desenha um objeto 3D em caracteres, para o campo `ascii` do estilo post (P2/P3).

Uso: python ascii3d.py balao|aviao|moeda|etiqueta|barras|lupa|site [colunas]   -> imprime a lista JSON de linhas ([trecho] sai em laranja)
"""
import json
import sys

import numpy as np

RAMPA = " .:-=+*#%@"
V = lambda *a: np.array(a, float)
norma = lambda p: np.sqrt((p * p).sum(-1))


def gira(p, x=0, y=0, z=0):
    for a, (i, j) in ((z, (0, 1)), (y, (0, 2)), (x, (1, 2))):
        c, s = np.cos(a), np.sin(a)
        q = p.copy()
        q[..., i], q[..., j] = c * p[..., i] - s * p[..., j], s * p[..., i] + c * p[..., j]
        p = q
    return p


def caixa(p, b, r):
    q = np.abs(p) - b + r
    return norma(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r


def triangulo(p, a, b, c, e):
    n = np.cross(b - a, c - a)
    lados = [(a, b), (b, c), (c, a)]
    dentro = sum(np.sign(((p - u) * np.cross(v - u, n)).sum(-1)) for u, v in lados) <= -2
    borda = np.min([norma((p - u) - np.clip(((p - u) * (v - u)).sum(-1) / ((v - u) @ (v - u)), 0, 1)[..., None] * (v - u)) for u, v in lados], 0)
    return np.where(dentro, np.abs(((p - a) * n).sum(-1)) / np.linalg.norm(n), borda) - e


def segmento(p, a, b, r):
    t = np.clip(((p - a) * (b - a)).sum(-1) / ((b - a) @ (b - a)), 0, 1)[..., None]
    return norma(p - a - t * (b - a)) - r


# cada objeto devolve (distância da parte laranja, distância da parte clara)
def balao(p):
    p = gira(p, .22, -.4, .06)
    corpo = np.minimum(caixa(p - V(0, .16, 0), V(1.12, .78, .3), .28),
                       triangulo(p, V(-.75, -.5, 0), V(-.1, -.5, 0), V(-.8, -1.12, 0), .16))
    pontos = np.min([norma(p - V(x, .16, .3)) - .23 for x in (-.62, 0, .62)], 0)
    return corpo, pontos


def aviao(p):
    p = gira(p, -.75, .35, -.62)
    bico, asa1, asa2, cauda, quilha = V(1.35, .1, 0), V(-1.1, .42, 1.05), V(-1.1, .42, -1.05), V(-.85, 0, 0), V(-.8, -.75, 0)
    asas = np.minimum(triangulo(p, bico, asa1, cauda + V(0, 0, .1), .025), triangulo(p, bico, asa2, cauda - V(0, 0, .1), .025))
    return asas, triangulo(p, bico, cauda, quilha, .03)


def moeda(p):
    p = gira(p, .2, -.45, .08)
    r = np.sqrt(p[..., 0] ** 2 + p[..., 1] ** 2)
    cil = lambda raio, z: np.maximum(r - raio, np.abs(p[..., 2]) - z)
    disco = np.minimum(cil(1.02, .13), np.maximum(cil(1.2, .2), 1.02 - r))
    f = p - V(0, 0, .15)
    t = np.linspace(np.pi * .12, np.pi * 1.5, 9)
    s = [V(.33 * np.cos(a), .3 + .3 * np.sin(a), 0) for a in t] + [V(-.33 * np.cos(a), -.3 - .3 * np.sin(a), 0) for a in t[::-1]][1:]
    cifrao = np.min([segmento(f, a, b, .13) for a, b in zip(s, s[1:])] + [segmento(f, V(0, .82, 0), V(0, -.82, 0), .08)], 0)
    return disco, cifrao


def etiqueta(p):
    p = gira(p, .15, -.5, -.5)
    corpo = np.minimum(caixa(p - V(.25, 0, 0), V(.95, .68, .16), .08), triangulo(p, V(-.6, .56, 0), V(-.6, -.56, 0), V(-1.3, 0, 0), .15))
    furo = segmento(p, V(-.88, 0, -1), V(-.88, 0, 1), .17)
    linhas = np.min([caixa(p - V(x, y, .19), V(c, .09, .06), .03) for x, y, c in ((.35, .28, .62), (.35, 0, .62), (.15, -.28, .42))], 0)
    return np.maximum(corpo, -furo), linhas


def barras(p):
    p = gira(p, .38, -.6)
    torres = [caixa(p - V(x, h - 1.05, 0), V(.27, h, .27), .04) for x, h in ((-.95, .32), (-.3, .58), (.35, .85), (1., 1.12))]
    return torres[3], np.min(torres[:3], 0)


def lupa(p):
    p = gira(p, .12, -.45, .75)
    q = p - V(0, .45, 0)
    r = np.sqrt(q[..., 0] ** 2 + q[..., 1] ** 2)
    aro = np.sqrt((r - .85) ** 2 + q[..., 2] ** 2) - .17
    return np.minimum(aro, segmento(p, V(0, -.6, 0), V(0, -1.5, 0), .2)), np.maximum(r - .72, np.abs(q[..., 2]) - .04)


def site(p):
    p = gira(p, .2, -.5, .04)
    faixas = ((-.3, .78, .78, .07), (-.62, .28, .44, .14), (.42, .28, .5, .3), (-.62, -.12, .44, .1), (0, -.62, 1.06, .16))
    blocos = [caixa(p - V(x, y, .14), V(c, h, .08), .03) for x, y, c, h in faixas]
    return caixa(p, V(1.25, 1., .12), .08), np.min(blocos, 0)


OBJETOS = {"site": site, "balao": balao, "aviao": aviao, "moeda": moeda, "etiqueta": etiqueta, "barras": barras, "lupa": lupa}


def desenhar(nome, colunas=56, aspecto=1 / .6, ss=3):
    cena = OBJETOS[nome]
    linhas = round(colunas / aspecto * 1.1)
    x = np.linspace(-1.5, 1.5, colunas * ss)
    y = np.linspace(1.65, -1.65, linhas * ss)
    o = np.stack(np.broadcast_arrays(x[None], y[:, None], 4.), -1).copy()
    d = o * V(.12, .12, 0) - V(0, 0, 1) - o * V(.24, .24, 0)  # leve perspectiva
    d /= norma(d)[..., None]
    o = o * V(1.35, 1.35, 1)
    t = np.zeros(o.shape[:2])
    for _ in range(110):
        t += np.minimum(*cena(o + d * t[..., None])) * .8
        t = np.minimum(t, 9)
    p = o + d * t[..., None]
    a, b = cena(p)
    bateu = np.minimum(a, b) < .02
    e = .004
    n = np.stack([np.minimum(*cena(p + V(*v))) - np.minimum(*cena(p - V(*v))) for v in np.eye(3) * e], -1)
    n /= norma(n)[..., None] + 1e-9
    n = np.where(((n * d).sum(-1) > 0)[..., None], -n, n)
    luz = V(-.5, .75, .65) / np.linalg.norm(V(-.5, .75, .65))
    dif = np.clip((n * luz).sum(-1), 0, 1)
    brilho = np.clip((n * (luz - d)).sum(-1) / norma(luz - d), 0, 1) ** 24
    lum = np.where(bateu, .16 + (.72 * dif + .3 * brilho) * (.82 + .16 * p[..., 1] - .1 * p[..., 0]), 0)
    lum = np.where(b < a, .3 + lum, lum * .74)  # parte clara salta da laranja
    bloco = lambda m: m.reshape(linhas, ss, colunas, ss).mean((1, 3))
    cob, lum, claro = bloco(bateu * 1.), bloco(lum), bloco((bateu & (b < a)) * 1.)
    saida = []
    for i in range(linhas):
        txt, quente = "", False
        for j in range(colunas):
            ch = RAMPA[max(1, min(9, int(lum[i, j] * 10)))] if cob[i, j] > .3 else " "
            q = ch != " " and claro[i, j] < cob[i, j] / 2
            if q != quente:
                txt += "[" if q else "]"
                quente = q
            txt += ch
        saida.append(txt + ("]" if quente else ""))
    while saida and not saida[0].strip():
        saida.pop(0)
    while saida and not saida[-1].strip():
        saida.pop()
    corte = min(len(l) - len(l.lstrip()) for l in saida if l.strip())
    return [l[corte:].rstrip() for l in saida]


if __name__ == "__main__":
    print(json.dumps(desenhar(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 56), ensure_ascii=False, indent=1))
