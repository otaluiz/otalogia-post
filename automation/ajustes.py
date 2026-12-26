"""Ajustes pedidos no Telegram, para a rotina na nuvem (cloud-ajustes-prompt.md).

listar: mostra os pedidos pendentes. Sai com código 3 se não houver nenhum.
concluir <slug>: marca o carrossel já refeito para ser reenviado; o próximo push leva ao Drive e ao Telegram.
"""
import json
import sys

from telegram_aprovacao import RAIZ, gravar, ler


def pendentes():
    r = {}
    for p in sorted(RAIZ.glob("*/png/metadata.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        ap = d.get("aprovacao") or {}
        if d.get("status") == "rascunho" and ap.get("ajuste"):
            r[p.parts[-3]] = {"ajuste": ap["ajuste"], "ajustes_anteriores": ap.get("historico", [])}
    return r


def concluir(slug):
    if slug not in pendentes():
        sys.exit(f"{slug}: sem ajuste pendente")
    d = ler(slug)
    ap = d["aprovacao"]
    d["aprovacao"] = {"pronto": True, "historico": ap.get("historico", []) + [ap["ajuste"]]}
    gravar(slug, d)


if __name__ == "__main__":
    if sys.argv[1:] == ["listar"]:
        p = pendentes()
        print(json.dumps(p, ensure_ascii=False, indent=2) if p else "nenhum ajuste pendente")
        sys.exit(0 if p else 3)
    elif len(sys.argv) == 3 and sys.argv[1] == "concluir":
        concluir(sys.argv[2])
    else:
        sys.exit(__doc__)
