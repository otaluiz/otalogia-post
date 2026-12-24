#!/usr/bin/env bash
# Prepara um ambiente Linux limpo (rotina na nuvem) para gerar carrosséis do otalogia.
set -euo pipefail
cd "$(dirname "$0")/.."
python -m pip install -q playwright pypdf pillow numpy scipy "rembg[cpu]"
python -m playwright install --with-deps chromium
# compor.py precisa dos cascades Haar do OpenCV 4 (o 5 não traz mais)
[ -d motor/.vendor_cv4/cv2 ] || python -m pip install -q --target motor/.vendor_cv4 opencv-python-headless==4.10.0.84
# baixa o modelo do rembg usado pelo motor/capa.py uma vez (primeira chamada demora)
python -c "from rembg import new_session; new_session('birefnet-portrait')"
# fontes do tema (o Chromium da nuvem não carrega o Google Fonts; sem isso o render sai em fallback)
mkdir -p ~/.fonts && R=https://raw.githubusercontent.com/google/fonts/main/ofl
for f in "intertight/InterTight%5Bwght%5D.ttf" "instrumentserif/InstrumentSerif-Italic.ttf" "instrumentserif/InstrumentSerif-Regular.ttf" "jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf"; do
  [ -f ~/.fonts/"$(basename "$f")" ] || curl -sSfL -o ~/.fonts/"$(basename "$f")" "$R/$f"
done
fc-cache -f
echo "setup ok"
