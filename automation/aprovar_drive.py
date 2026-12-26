"""Move carrosséis aprovados do Drive 04-Carrosseis para a fila (06-Aprovados-para-Postar) e marca "aprovado" no repo.
Só com aprovação humana explícita. Roda no GitHub Actions (workflow aprovar-drive.yml, secrets GOOGLE_DRIVE_*).

Uso: python automation/aprovar_drive.py pasta1,pasta2 [--devolver]  (--devolver faz o caminho inverso e pede nova aprovação)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from telegram_aprovacao import gravar, ler, mover, pastas  # noqa: E402
from upload_drive import filhos, servico  # noqa: E402


def aprovar(svc, slugs):
    ids, dentro = pastas(svc)
    # confere tudo antes de mover: ou vai a lista inteira, ou nada
    for s in slugs:
        d = ler(s)
        if d.get("status") not in ("rascunho", "aprovado"):
            sys.exit(f"{s}: status {d.get('status')}, não vai para a fila")
        if s in dentro["06"]:
            continue
        if s not in dentro["04"]:
            sys.exit(f"{s}: sem pasta em 04-Carrosseis")
        arq = filhos(svc, dentro["04"][s])
        falta = [n for n in ["metadata.json"] + [f"slide-{i:02d}.png" for i in range(1, len(d["slides"]) + 1)] if n not in arq]
        if falta:
            sys.exit(f"{s}: faltam no Drive {', '.join(falta)}")
    for s in slugs:
        if s not in dentro["06"]:
            mover(svc, ids, dentro, s, "04", "06")
        d = ler(s)
        d["status"] = "aprovado"
        gravar(s, d)
        print("na fila:", s, "ordem", d.get("ordem_fila"))
    print("fila agora:", ", ".join(sorted(n for n in filhos(svc, ids["06"], True) if n != "publicados")))


def devolver(svc, slugs):
    """Tira da fila e volta a rascunho, para passar pela aprovação do Telegram."""
    ids, dentro = pastas(svc)
    for s in slugs:
        d = ler(s)
        if d.get("postado") or d.get("status") not in ("aprovado", "rascunho") or s not in {**dentro["04"], **dentro["06"]}:
            sys.exit(f"{s}: não está na fila nem nos rascunhos")
    for s in slugs:
        if s in dentro["06"]:
            mover(svc, ids, dentro, s, "06", "04")
        d = ler(s)
        d["status"] = "rascunho"
        d.pop("aprovacao", None)
        gravar(s, d)
        print("devolvido:", s)


if __name__ == "__main__":
    lista = [s.strip() for s in sys.argv[1].split(",") if s.strip()]
    (devolver if "--devolver" in sys.argv else aprovar)(servico(), lista)
