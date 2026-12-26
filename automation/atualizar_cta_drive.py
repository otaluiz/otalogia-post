"""Atualiza no Drive o slide CTA (último PNG, halftone) e o slide 3 T3 (quadro-negro) dos carrosséis da
otalogia já enviados, com o render atual do repo. Procura a pasta pelo nome do carrossel em Clientes/otalogia/04-Carrosseis e em
06-Aprovados-para-Postar (e nas subpastas dela) e sobe o PNG como nova revisão do mesmo arquivo (o histórico do
Drive guarda a versão anterior). Roda no GitHub Actions (workflow atualizar-cta-drive.yml, secrets GOOGLE_DRIVE_*).

Uso: python automation/atualizar_cta_drive.py [--dry-run] [--pastas a,b --slides 1,8]  (com --pastas, troca só esses slides nelas;
     --slides tudo sincroniza a pasta inteira: PNGs, guia, metadata e legenda, criando o que faltar)
"""
import json
import sys
from pathlib import Path

from googleapiclient.http import MediaFileUpload

sys.path.insert(0, str(Path(__file__).parent))
from upload_drive import achar, filhos, servico  # noqa: E402

DRY = "--dry-run" in sys.argv


def opcao(nome):
    v = sys.argv[sys.argv.index(nome) + 1] if nome in sys.argv else ""
    return [x.strip() for x in v.split(",") if x.strip()]


PASTAS, SLIDES = opcao("--pastas"), opcao("--slides")
if bool(PASTAS) != bool(SLIDES):
    sys.exit("--pastas e --slides andam juntos")


def gravar(svc, pasta, no_drive, local):
    """Nova revisão do arquivo na pasta do Drive, ou cria se ainda não existe."""
    media = MediaFileUpload(str(local))  # tipo sai da extensão
    if local.name in no_drive:
        svc.files().update(fileId=no_drive[local.name], media_body=media).execute()
    else:
        svc.files().create(body={"name": local.name, "parents": [pasta]}, media_body=media).execute()


def sincronizar(svc, slug, pasta):
    """Deixa a pasta do carrossel no Drive igual ao repo: PNGs, guia, metadata e legenda. Slide que sobrou vai para a lixeira."""
    d = Path("carrosseis") / slug
    no_drive = filhos(svc, pasta)
    locais = sorted((d / "png").iterdir()) + [d / "legenda.md"]
    for f in locais:
        if f.exists():
            gravar(svc, pasta, no_drive, f)
    for nome in set(no_drive) - {f.name for f in locais}:
        if nome.startswith("slide-") and nome.endswith(".png"):
            svc.files().update(fileId=no_drive[nome], body={"trashed": True}).execute()


def main():
    svc = servico()
    pastas = dict(filhos(svc, achar(svc, "Clientes/otalogia/04-Carrosseis"), True))
    seis = achar(svc, "Clientes/otalogia/06-Aprovados-para-Postar")
    for nome, pid in filhos(svc, seis, True).items():
        pastas.setdefault(nome, pid)
        for sub, sid in filhos(svc, pid, True).items():  # FILA/POSTADOS, se existirem
            pastas.setdefault(sub, sid)
    feitos = 0
    for d in sorted(Path("carrosseis").iterdir()):
        cj = d / "carrossel.json"
        if not cj.exists() or d.name not in pastas or (PASTAS and d.name not in PASTAS):
            continue
        slides = json.loads(cj.read_text(encoding="utf-8"))["slides"]
        alvos = [f"slide-{len(slides):02d}.png"]
        if len(slides) > 3 and slides[2].get("template") == "T3" and not slides[2].get("imagem"):
            alvos.append("slide-03.png")
        if PASTAS:
            alvos = sorted(f.name for f in (d / "png").iterdir()) + ["legenda.md"] if SLIDES == ["tudo"] else [f"slide-{int(n):02d}.png" for n in SLIDES]
        no_drive = filhos(svc, pastas[d.name])
        for arq in alvos:
            local, fid = d / arq if arq == "legenda.md" else d / "png" / arq, no_drive.get(arq)
            if not local.exists() or not (fid or SLIDES == ["tudo"]):
                print("pula:", d.name, arq, "(sem arquivo local ou no Drive)")
                continue
            print("atualiza:" if fid else "cria:", d.name, arq)
            if not DRY:
                gravar(svc, pastas[d.name], no_drive, local)
            feitos += 1
    print("total:", feitos)


if __name__ == "__main__":
    main()
