"""
carrossel-engine — renderiza um carrossel (JSON) em PNGs 1080x1440, um por slide.

Uso: python render.py <carrossel.json> [out_dir] --tema <pasta_do_tema>
  (o tema também pode vir da variável de ambiente CARROSSEL_TEMA)
  out_dir padrao = pasta com o nome do "id" do JSON, ao lado do JSON.
  Tema = pasta com tema.css (só custom properties) e tema.json (marca, strings, google_fonts, fontes).

Fluxo: injeta window.__CARROSSEL e window.__TEMA (+ __TEMA_CSS), abre carrossel.html?slide=N para cada
slide, espera o title 'READY:{...}' (fontes carregadas + ajuste do display) e tira o screenshot (os PNGs só são gravados no fim, se todos os slides passarem).
Falha DURO (sem escrever PNG) se: a validacao tem erros, uma das fontes do tema nao carregou
(fallback silencioso = falha), o .slide nao mede exatamente 1080x1440, ou (modo camadas) texto cobre cabeca/rosto (colisao).

Setup: pip install playwright pillow && playwright install chromium
"""
import base64
import io
import json
import os
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

W, H = 1080, 1440
AQUI = Path(__file__).resolve().parent


def falhar(msg):
    print("ERRO:", msg, file=sys.stderr)
    sys.exit(1)


def recorte_aparado(caminho):
    """P1: apara a sobra transparente do recorte, para a figura encostar no topo da caixa e vazar do card."""
    im = Image.open(caminho).convert("RGBA")
    caixa = im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    if not caixa:
        falhar(f"recorte vazio: {caminho}")
    buf = io.BytesIO()
    im.crop(caixa).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def auto_enfeites(data):
    """Slide de papel de caderno (T2c) sempre leva stickers zine; T3 sempre leva ícones 3D translúcidos.
    Se o JSON não define, sorteia da biblioteca (assets/stickers, assets/icones3d) com semente = id do carrossel:
    cada carrossel tem combinação própria e, dentro dele, nenhum elemento se repete entre slides."""
    import random
    rnd = random.Random(data.get("id", ""))
    lib = {k: sorted(str(f) for f in (AQUI / "assets" / k).glob("*.png")) for k in ("stickers", "icones3d")}
    for k in lib:
        rnd.shuffle(lib[k])
    usados = {"stickers": [], "icones3d": []}

    def tirar(k, n):
        livres = [f for f in lib[k] if f not in usados[k]] or lib[k]
        esc = livres[:n]
        usados[k] += esc
        return esc

    for s in data["slides"]:
        if s.get("template") == "T2c" and not s.get("stickers") and not s.get("colagem"):
            s["stickers"] = tirar("stickers", 3)
            s.setdefault("colagem_estilo", "zine")
        if s.get("template") == "T3" and not s.get("icones"):
            s["icones"] = tirar("icones3d", 4)


def main():
    args = sys.argv[1:]
    tema_dir = os.environ.get("CARROSSEL_TEMA")
    if "--tema" in args:
        i = args.index("--tema")
        if i + 1 >= len(args):
            falhar("--tema precisa de uma pasta")
        tema_dir = args[i + 1]
        del args[i:i + 2]
    if not args or not tema_dir:
        falhar("uso: python render.py <carrossel.json> [out_dir] --tema <pasta_do_tema>  (ou env CARROSSEL_TEMA)")
    tema_dir = Path(tema_dir).resolve()
    if not (tema_dir / "tema.json").exists() or not (tema_dir / "tema.css").exists():
        falhar(f"tema invalido: faltam tema.json/tema.css em {tema_dir}")
    tema = json.loads((tema_dir / "tema.json").read_text(encoding="utf-8"))
    fontes = tema.get("fontes", [])
    if tema.get("avatar"):
        if not (tema_dir / tema["avatar"]).exists():
            falhar(f"avatar do tema nao encontrado: {tema['avatar']}")
        tema["avatar"] = (tema_dir / tema["avatar"]).as_uri()
    json_path = Path(args[0]).resolve()
    data = json.loads(json_path.read_text(encoding="utf-8"))
    out_dir = Path(args[1]) if len(args) > 1 else json_path.parent / data["id"]

    # imagem relativa ao JSON -> URI absoluta file:///; null continua null
    auto_enfeites(data)
    for s in data["slides"]:
        for k in ("imagem", "recorte"):
            if s.get(k):
                arq = (json_path.parent / s[k]).resolve()
                if s.get("template") in ("P1", "P2", "P3") and not arq.exists():
                    falhar(f"imagem nao encontrada: {arq}")
                s[k] = recorte_aparado(arq) if k == "recorte" and s.get("template") == "P1" else arq.as_uri()
        # T3 ícones / T2c stickers e colagem: imagens relativas ao JSON
        for k in ("stickers", "icones"):
            if s.get(k):
                s[k] = [(json_path.parent / c).resolve().as_uri() if c.lower().endswith((".png", ".webp", ".jpg", ".jpeg")) else c for c in s[k]]
        if s.get("colagem"):
            s["colagem"] = [(json_path.parent / c).resolve().as_uri() for c in s["colagem"]]
        # T5: print do site, também relativo ao JSON
        ref = s.get("referencia")
        if ref and ref.get("print"):
            ref["print"] = (json_path.parent / ref["print"]).resolve().as_uri()

    url = (AQUI / "carrossel.html").as_uri()
    n = len(data["slides"])
    shots = []
    pngs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1)
        page.add_init_script(
            f"window.__CARROSSEL = {json.dumps(data)}; window.__TEMA = {json.dumps(tema)}; "
            f"window.__TEMA_CSS = {json.dumps((tema_dir / 'tema.css').as_uri())};")
        page.on("pageerror", lambda e: print("pageerror:", e, file=sys.stderr))
        try:
            for i in range(1, n + 1):
                page.goto(f"{url}?slide={i}", wait_until="load", timeout=20000)
                try:
                    page.wait_for_function("document.title.startsWith('READY:')", timeout=15000)
                except Exception:
                    falhar(f"slide {i}: a pagina nunca setou document.title = 'READY:...' (fontes offline? erro de JS?)")
                rel = json.loads(page.title()[len("READY:"):])
                if i == 1:
                    if rel["errors"]:
                        print("Validacao com erros, nenhum PNG escrito:", file=sys.stderr)
                        for e in rel["errors"]:
                            print("  -", e, file=sys.stderr)
                        sys.exit(1)
                    for w in rel["warnings"]:
                        print("AVISO:", w)
                faltando = [f for f in fontes if not page.evaluate("f => document.fonts.check(f)", f)]
                if faltando:
                    falhar(f"slide {i}: fontes nao carregaram (fallback silencioso): {faltando}")
                box = page.evaluate("() => { const r = document.querySelector('.slide').getBoundingClientRect(); return [r.width, r.height]; }")
                if [round(box[0]), round(box[1])] != [W, H]:
                    falhar(f"slide {i}: .slide mede {box}, esperado {W}x{H}")
                # camadas: texto na frente (ou display) sobre cabeça/rosto = erro bloqueante, nenhum PNG escrito
                for f in rel.get("fit", []):
                    c = f.get("camadas")
                    if c and c.get("colisao"):
                        falhar(f"slide {i}: texto cobre cabeca/rosto (colisao): {json.dumps(c)}")
                    if c:
                        print(f"slide {i}: camadas ok, movidos={c.get('movidos')} emocao={c.get('emocao')} display={c.get('display')}")
                shots.append(page.screenshot(clip={"x": 0, "y": 0, "width": W, "height": H}))
        finally:
            browser.close()

    out_dir.mkdir(parents=True, exist_ok=True)
    for i, b in enumerate(shots, 1):
        png = out_dir / f"slide-{i:02d}.png"
        png.write_bytes(b)
        pngs.append(png)
    for png in pngs:
        assert Image.open(png).size == (W, H), f"{png} fora de {W}x{H}"
    print(f"OK: {len(pngs)} PNGs {W}x{H} em {out_dir}")


if __name__ == "__main__":
    main()
