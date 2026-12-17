# Changelog do motor

## 2.0.0 — 2026-12-10 (aprovado no carrossel natal-avise-antes)

- **Personagens:** @luizota e @wel sempre no hook e no CTA, um em cada, alternando entre carrosséis
  (`meta.personagem: {"hook", "cta"}`), calçados e sem brinco.
- **Título atrás da cabeça:** capa e CTA com recorte; a linha de baixo do display só encosta no topo da cabeça, e o
  texto de apoio/botão fica na frente.
- **T3 `icones`:** ícones 3D translúcidos (PNG recortado, vidro iridescente) ou de contorno (SVG embutido).
- **T2c `stickers` + `colagem_estilo: "zine"`:** stickers P&B em retícula com borda de papel
  (`sticker_zine.py`) e acentos vetoriais azuis.
- **T2c `colagem`:** fotos em polaroide (opcional).
- **Enfeites automáticos:** `render.py` preenche todo T2c com 3 stickers e todo T3 com 4 ícones da biblioteca
  `assets/stickers` e `assets/icones3d`, variando por carrossel e sem repetir entre slides.
- **Rodapé reservado:** nenhum enfeite toca o handle nem a paginação.
- `render.py` resolve caminhos de `colagem`, `stickers` e `icones` relativos ao JSON.
- Requisito: OpenCV 4.x (o 5 removeu o Haar usado pelo `compor.py`).

## 1.x

Versão anterior, sem número (templates T1 a T5, compor em camadas, texturas LED/grain/halftone).
