"""Move carrosséis aprovados do Drive 04-Carrosseis para a fila (06-Aprovados-para-Postar) e marca "aprovado" no repo.
Só com aprovação humana explícita. Roda no GitHub Actions (workflow aprovar-drive.yml, secrets GOOGLE_DRIVE_*).

Uso: python automation/aprovar_drive.py pasta1,pasta2
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from telegram_aprovacao import gravar, ler, pastas  # noqa: E402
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
            svc.files().update(fileId=dentro["04"][s], addParents=ids["06"], removeParents=ids["04"], fields="id").execute()
        d = ler(s)
        d["status"] = "aprovado"
        gravar(s, d)
        print("na fila:", s, "ordem", d.get("ordem_fila"))
    print("fila agora:", ", ".join(sorted(n for n in filhos(svc, ids["06"], True) if n != "publicados")))


if __name__ == "__main__":
    aprovar(servico(), [s.strip() for s in sys.argv[1].split(",") if s.strip()])
