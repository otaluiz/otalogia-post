#!/usr/bin/env python3
"""Tela de pixel art para o campo `pixel` do estilo post. Desenhe com retângulos e formas prontas e use out() como `grade`.

Cores: k ink, q laranja, p papel, b branco, s marrom, v roxo, l lilás. No fundo ink o k some; no fundo quente o q some.
Tamanhos que ocupam bem o slide: duas cenas de 44x46 lado a lado, ou uma cena de 92x46.
"""


class Tela:
    def __init__(self, w, h):
        self.w, self.h, self.g = w, h, [["."] * w for _ in range(h)]

    def r(self, x, y, w, h, c):
        for j in range(max(0, y), min(self.h, y + h)):
            for i in range(max(0, x), min(self.w, x + w)):
                self.g[j][i] = c
        return self

    def disco(self, cx, cy, raio, c, furo=0):
        for j in range(self.h):
            for i in range(self.w):
                if furo <= ((i - cx) ** 2 + (j - cy) ** 2) ** .5 < raio:
                    self.g[j][i] = c
        return self

    def bmp(self, x, y, linhas, c, e=1):
        for j, l in enumerate(linhas):
            for i, ch in enumerate(l):
                if ch == "#":
                    self.r(x + i * e, y + j * e, e, e, c)
        return self

    def num(self, x, y, texto, c, e=1):
        """Dígitos 3x5 (também % - / + = ,). Avança 4 células por caractere."""
        for i, ch in enumerate(texto):
            self.bmp(x + i * 4 * e, y, DIGITOS[ch], c, e)
        return self

    def caixa(self, x, y, w, h, dentro, borda="k", e=2):
        """Retângulo de canto quebrado com contorno."""
        self.r(x + 1, y, w - 2, h, borda).r(x, y + 1, w, h - 2, borda)
        return self.r(x + e, y + e, w - 2 * e, h - 2 * e, dentro)

    def pessoa(self, x, y, pele="s", roupa="q", cabelo="k"):
        """Busto de 22x26."""
        self.r(x + 6, y, 10, 4, cabelo).r(x + 5, y + 2, 12, 6, cabelo).r(x + 6, y + 5, 10, 10, pele)
        self.r(x + 8, y + 8, 2, 2, cabelo).r(x + 12, y + 8, 2, 2, cabelo).r(x + 9, y + 12, 4, 1, cabelo)
        return self.r(x + 9, y + 15, 4, 3, pele).r(x + 2, y + 18, 18, 8, roupa).r(x, y + 20, 22, 6, roupa)

    def chave(self, x, y, ligada, contorno="k", apagada="p"):
        """Botão liga/desliga de 26x14."""
        self.caixa(x, y, 26, 14, "q" if ligada else apagada, contorno)
        return self.r(x + (14 if ligada else 3), y + 3, 9, 8, contorno).r(x + (15 if ligada else 4), y + 4, 7, 6, "b")

    def loja(self, x, y, w, h, toldo="q", parede="p", contorno="k"):
        self.r(x, y, w, h, contorno).r(x + 1, y + 1, w - 2, h - 1, parede)
        for i in range(1, w - 1):
            self.r(x + i, y + 1, 1, max(3, h // 4), toldo if (i // 3) % 2 == 0 else "b")
        return self.r(x + w // 2 - w // 8, y + h - h // 3, max(2, w // 4), h // 3, contorno)

    def out(self):
        return ["".join(l) for l in self.g]


DIGITOS = {k: v.split() for k, v in {
    "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "### ..# ### #.. ###", "3": "### ..# ### ..# ###",
    "4": "#.# #.# ### ..# ..#", "5": "### #.. ### ..# ###", "6": "### #.. ### #.# ###", "7": "### ..# ..# .#. .#.",
    "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ###", "%": "#.# ..# .#. #.. #.#", "-": "... ... ### ... ...",
    "+": "... .#. ### .#. ...", "=": "... ### ... ### ...", "/": "..# ..# .#. #.. #..", ",": "... ... ... .#. #..", " ": "... ... ... ... ..."}.items()}
