"""Aprovação dos carrosséis pelo Telegram. Roda no telegram-aprovacao.yml.

processar: lê os botões tocados. Aprovar move a pasta do Drive 04 -> 06; Recusar marca "rejeitado" no repo; resposta
           à mensagem vira "aprovacao.comentario" no metadata. Depois envia os rascunhos novos do estilo post.
confirmar: descarta no Telegram os toques já processados. Só roda depois do push, para nada se perder se ele falhar.

Secrets: TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID. Sem o segundo, o bot só responde /start com o número a cadastrar.
O repo e os logs são públicos: nunca imprimir token, chat ou comentário.
"""
import io
import json
import os
import sys
import time
from pathlib import Path

import requests

RAIZ = Path("carrosseis")
OFFSET = Path(os.environ.get("RUNNER_TEMP", "/tmp")) / "telegram_offset"
QUATRO, SEIS = "Clientes/otalogia/04-Carrosseis", "Clientes/otalogia/06-Aprovados-para-Postar"


def api(metodo, arquivos=None, **dados):
    corpo = {k: json.dumps(v) if isinstance(v, (dict, list)) else v for k, v in dados.items()}
    for _ in range(3):
        try:
            r = requests.post(f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN']}/{metodo}",
                              data=corpo, files=arquivos, timeout=120).json()
        except (requests.RequestException, ValueError) as e:
            raise RuntimeError(f"Telegram {metodo}: {type(e).__name__}") from None  # a URL do erro leva o token
        espera = r.get("parameters", {}).get("retry_after")
        if not espera:
            break
        time.sleep(min(espera, 60) + 1)
    if not r.get("ok"):
        raise RuntimeError(f"Telegram {metodo}: {r.get('description')}")
    return r["result"]


def ler(slug):
    return json.loads((RAIZ / slug / "png" / "metadata.json").read_text(encoding="utf-8"))


def gravar(slug, dados):
    (RAIZ / slug / "png" / "metadata.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def enviados():
    """slug -> metadata dos carrosséis que já foram para o Telegram."""
    r = {p.parts[-3]: json.loads(p.read_text(encoding="utf-8")) for p in RAIZ.glob("*/png/metadata.json")}
    return {s: d for s, d in r.items() if d.get("aprovacao")}


def decisoes(updates, chat, conhecidos):
    """Último toque e última resposta de cada carrossel. Só vale o que veio do chat cadastrado."""
    toques, notas = {}, {}
    por_msg = {d["aprovacao"]["mensagem"]: s for s, d in conhecidos.items()}
    for u in updates:
        cb, msg = u.get("callback_query"), u.get("message")
        if cb:
            acao, _, slug = (cb.get("data") or "").partition(":")
            dono = str(cb["from"]["id"]) == chat and str(cb.get("message", {}).get("chat", {}).get("id")) == chat
            if dono and acao in ("a", "r") and slug in conhecidos:
                toques[slug] = acao
        elif msg and str(msg["chat"]["id"]) == chat and msg.get("text"):
            slug = por_msg.get(msg.get("reply_to_message", {}).get("message_id"))
            if slug:
                notas[slug] = msg["text"][:500]
    return toques, notas


def pastas(svc):
    from upload_drive import achar, filhos
    ids = {"04": achar(svc, QUATRO), "06": achar(svc, SEIS)}
    return ids, {k: filhos(svc, v, True) for k, v in ids.items()}


def aplicar(svc, ids, dentro, toques, notas):
    for slug, texto in notas.items():
        d = ler(slug)
        d["aprovacao"]["comentario"] = texto
        gravar(slug, d)
    for slug, acao in toques.items():
        d = ler(slug)
        if d.get("status") != "rascunho":
            continue  # já decidido
        if acao == "a" and slug not in dentro["06"]:
            if slug not in dentro["04"]:
                print("sem pasta no Drive:", slug)
                continue
            svc.files().update(fileId=dentro["04"][slug], addParents=ids["06"], removeParents=ids["04"], fields="id").execute()
            dentro["06"][slug] = dentro["04"].pop(slug)
        d["status"] = "aprovado" if acao == "a" else "rejeitado"
        gravar(slug, d)
        print(d["status"] + ":", slug)
        fim = "✅ Aprovado. Já está na fila de postagem." if acao == "a" else \
            "❌ Recusado. Não vai pra fila. Responda esta mensagem com o motivo pra eu ajustar os próximos."
        try:
            api("editMessageText", chat_id=os.environ["TELEGRAM_CHAT_ID"], message_id=d["aprovacao"]["mensagem"],
                text=f"{d['tema']}\n\n{fim}")
        except RuntimeError as e:
            print(e)  # a decisão já valeu; só o texto do aviso ficou velho


def enviar(svc, dentro, limite=6):
    """Manda o que está na pasta do Drive, que é exatamente o que será postado."""
    from googleapiclient.http import MediaIoBaseDownload
    from upload_drive import filhos

    def baixar(fid):
        b = io.BytesIO()
        leitor, fim = MediaIoBaseDownload(b, svc.files().get_media(fileId=fid)), False
        while not fim:
            _, fim = leitor.next_chunk()
        return b.getvalue()

    chat = os.environ["TELEGRAM_CHAT_ID"]
    for slug in sorted(dentro["04"]):
        if not (RAIZ / slug / "png" / "metadata.json").exists():
            continue
        d = ler(slug)
        if d.get("status") != "rascunho" or d.get("aprovacao") or not d.get("template", "").startswith("P1"):
            continue
        arq = filhos(svc, dentro["04"][slug])
        slides = sorted(n for n in arq if n.startswith("slide-") and n.endswith(".png"))
        if len(slides) != len(d["slides"]) or "metadata.json" not in arq:
            print("pasta incompleta, fica pra próxima:", slug)
            continue
        legenda = json.loads(baixar(arq["metadata.json"]))["legenda"]
        api("sendMediaGroup", {n: (n, baixar(arq[n]), "image/png") for n in slides}, chat_id=chat,
            media=[{"type": "photo", "media": f"attach://{n}"} for n in slides])
        m = api("sendMessage", chat_id=chat, text=f"{d['tema']}\n\nLegenda:\n{legenda}"[:4000],
                link_preview_options={"is_disabled": True},
                reply_markup={"inline_keyboard": [[{"text": "✅ Aprovar", "callback_data": f"a:{slug}"},
                                                   {"text": "❌ Recusar", "callback_data": f"r:{slug}"}]]})
        d["aprovacao"] = {"mensagem": m["message_id"]}
        gravar(slug, d)
        print("enviado:", slug)
        limite -= 1
        if not limite:
            break


def processar():
    updates = api("getUpdates", allowed_updates=["message", "callback_query"])
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if chat:
        from upload_drive import servico
        svc = servico()
        ids, dentro = pastas(svc)
        aplicar(svc, ids, dentro, *decisoes(updates, chat, enviados()))
        enviar(svc, dentro)
    else:
        for c in {u["message"]["chat"]["id"] for u in updates if u.get("message", {}).get("text", "").startswith("/start")}:
            api("sendMessage", chat_id=c, text=f"Cadastre este número no GitHub como TELEGRAM_CHAT_ID: {c}")
        print("falta o secret TELEGRAM_CHAT_ID")
    if updates:
        OFFSET.write_text(str(updates[-1]["update_id"] + 1))


def confirmar():
    if OFFSET.exists():
        api("getUpdates", offset=int(OFFSET.read_text()), limit=1)


if __name__ == "__main__":
    {"processar": processar, "confirmar": confirmar}[sys.argv[1]]()
