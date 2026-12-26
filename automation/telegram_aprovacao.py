"""Aprovação dos carrosséis pelo Telegram. Roda no telegram-aprovacao.yml.

processar: lê botões e respostas. Aprovar move a pasta do Drive 04 -> 06; Recusar marca "rejeitado" no repo e a resposta seguinte
           vira "aprovacao.comentario". Texto em resposta a um carrossel não recusado vira "aprovacao.ajuste" (e ele sai da
           fila): a rotina de ajustes (ajustes.py) refaz, marca "pronto" e a versão nova é enviada de novo.
           Por fim envia os rascunhos novos e os ajustados do estilo post.
confirmar: apaga os toques já processados. Só roda depois do push, para nada se perder se ele falhar.

Os toques chegam pela função telegram-otalogia do Supabase, que responde na hora e os guarda em otalogia_telegram_updates.

Secrets: TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID. Sem o segundo, o bot só responde /start com o número a cadastrar.
O repo e os logs são públicos: nunca imprimir token, chat ou comentário.
"""
import hashlib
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


def banco(verbo, tabela, corpo=None, **filtros):
    chave = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
    try:
        r = requests.request(verbo, f"{os.environ['NEXT_PUBLIC_SUPABASE_URL'].rstrip('/')}/rest/v1/otalogia_telegram_{tabela}", params=filtros, json=corpo,
                             headers={"apikey": chave, "Authorization": f"Bearer {chave}", "Prefer": "resolution=merge-duplicates"}, timeout=30)
        r.raise_for_status()
        return r.json() if verbo == "GET" else None
    except (requests.RequestException, ValueError) as e:
        raise RuntimeError(f"Supabase {verbo} {tabela}: {type(e).__name__}") from None


def ligar(chat):
    """Aponta o bot para a função do Supabase. O segredo sai do token, então trocar o token já troca o segredo."""
    segredo = hashlib.sha256(("otalogia-webhook:" + os.environ["TELEGRAM_BOT_TOKEN"]).encode()).hexdigest()
    banco("POST", "config", {"id": 1, "segredo": segredo, "chat_id": chat})
    api("setWebhook", url=f"{os.environ['NEXT_PUBLIC_SUPABASE_URL'].rstrip('/')}/functions/v1/telegram-otalogia",
        secret_token=segredo, allowed_updates=["message", "callback_query"])


def ler(slug):
    return json.loads((RAIZ / slug / "png" / "metadata.json").read_text(encoding="utf-8"))


def gravar(slug, dados):
    (RAIZ / slug / "png" / "metadata.json").write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def enviados():
    """slug -> metadata dos carrosséis que já foram para o Telegram."""
    r = {p.parts[-3]: json.loads(p.read_text(encoding="utf-8")) for p in RAIZ.glob("*/png/metadata.json")}
    return {s: d for s, d in r.items() if (d.get("aprovacao") or {}).get("mensagem")}


def decisoes(updates, chat, conhecidos):
    """Último toque e textos de cada carrossel, mensagens sem carrossel e botões de versão antiga. Só vale o chat cadastrado."""
    toques, notas, soltas, velhas = {}, {}, [], []
    por_msg = {}  # mensagem do Telegram -> (carrossel, prefixo do texto)
    for s, d in conhecidos.items():
        ap = d["aprovacao"]
        por_msg[ap["mensagem"]] = (s, "")
        for i, m in enumerate(ap.get("fotos", []), 1):
            por_msg[m] = (s, f"[slide {i}] ")
    for u in updates:
        cb, msg = u.get("callback_query"), u.get("message")
        if cb:
            acao, _, slug = (cb.get("data") or "").partition(":")
            origem = cb.get("message", {})
            dono = str(cb["from"]["id"]) == chat and str(origem.get("chat", {}).get("id")) == chat
            if dono and acao in ("a", "j", "r"):
                if slug in conhecidos and origem.get("message_id") == conhecidos[slug]["aprovacao"]["mensagem"]:
                    toques[slug] = acao
                else:
                    velhas.append(origem.get("message_id"))
        elif msg and str(msg["chat"]["id"]) == chat and str(msg.get("from", {}).get("id")) == chat:
            slug, slide = por_msg.get(msg.get("reply_to_message", {}).get("message_id"), (None, ""))
            if slug and msg.get("text"):
                notas.setdefault(slug, []).append((slide + msg["text"])[:1500])
            elif not msg.get("text", "").startswith("/"):
                soltas.append(msg["message_id"])
    return toques, notas, soltas, velhas


def pastas(svc):
    from upload_drive import achar, filhos
    ids = {"04": achar(svc, QUATRO), "06": achar(svc, SEIS)}
    return ids, {k: filhos(svc, v, True) for k, v in ids.items()}


def mover(svc, ids, dentro, slug, de, para):
    svc.files().update(fileId=dentro[de][slug], addParents=ids[para], removeParents=ids[de], fields="id").execute()
    dentro[para][slug] = dentro[de].pop(slug)


def avisar(d, texto):
    """Troca o texto da mensagem do carrossel, o que também tira os botões."""
    try:
        api("editMessageText", chat_id=os.environ["TELEGRAM_CHAT_ID"], message_id=d["aprovacao"]["mensagem"], text=f"{d['tema']}\n\n{texto}")
    except RuntimeError as e:
        print(e)  # a decisão já valeu; só o texto do aviso ficou velho


def aplicar(svc, ids, dentro, toques, notas):
    chat = os.environ["TELEGRAM_CHAT_ID"]
    for slug, acao in toques.items():
        d = ler(slug)
        if d.get("status") != "rascunho" or d["aprovacao"].get("ajuste") or (acao == "a" and slug in notas):
            continue  # já decidido, ou tem ajuste pedido: o texto vale mais que o toque
        if acao == "j":
            continue  # a função do Supabase já explicou como responder
        if acao == "a" and slug not in dentro["06"]:
            if slug not in dentro["04"]:
                print("sem pasta no Drive:", slug)
                continue
            mover(svc, ids, dentro, slug, "04", "06")
        d["status"] = "aprovado" if acao == "a" else "rejeitado"
        gravar(slug, d)
        print(d["status"] + ":", slug)
        avisar(d, "✅ Aprovado. Já está na fila de postagem. Mudou de ideia? Responda esta mensagem com o ajuste antes de postar." if acao == "a" else
               "❌ Recusado. Não vai pra fila. Responda esta mensagem com o motivo pra eu ajustar os próximos.")
    for slug, textos in notas.items():
        d = ler(slug)
        ap, texto = d["aprovacao"], "\n".join(textos)
        if d.get("status") == "rejeitado":
            ap["comentario"] = texto
        elif d.get("status") == "publicado" or slug not in {**dentro["04"], **dentro["06"]}:
            api("sendMessage", chat_id=chat, text=f"\"{d['tema']}\" já foi publicado, não dá mais para ajustar.")
            continue
        else:
            if slug in dentro["06"]:
                mover(svc, ids, dentro, slug, "06", "04")  # sai da fila até a nova aprovação
            d["status"] = "rascunho"
            ap["ajuste"] = "\n".join(filter(None, [ap.get("ajuste"), texto]))
            avisar(d, "✏️ Ajuste anotado. Mando a versão nova aqui quando ficar pronta.")
            print("ajuste pedido:", slug)
        gravar(slug, d)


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
        ap = d.get("aprovacao") or {}
        if d.get("status") != "rascunho" or (ap and not ap.get("pronto")) or not d.get("template", "").startswith("P1"):
            continue
        if ap.get("pronto"):
            from atualizar_cta_drive import sincronizar
            sincronizar(svc, slug, dentro["04"][slug])
        arq = filhos(svc, dentro["04"][slug])
        slides = sorted(n for n in arq if n.startswith("slide-") and n.endswith(".png"))
        if len(slides) != len(d["slides"]) or "metadata.json" not in arq:
            print("pasta incompleta, fica pra próxima:", slug)
            continue
        legenda = json.loads(baixar(arq["metadata.json"]))["legenda"]
        fotos = api("sendMediaGroup", {n: (n, baixar(arq[n]), "image/png") for n in slides}, chat_id=chat,
                    media=[{"type": "photo", "media": f"attach://{n}"} for n in slides])
        historico = ap.get("historico", [])
        titulo = f"🔁 Versão {len(historico) + 1}: {d['tema']}" if historico else d["tema"]
        m = api("sendMessage", chat_id=chat,
                text=f"{titulo}\n\nLegenda:\n{legenda}"[:3800] + "\n\nPra ajustar, responda esta mensagem ou a foto do slide com o que mudar.",
                link_preview_options={"is_disabled": True},
                reply_markup={"inline_keyboard": [[{"text": "✅ Aprovar", "callback_data": f"a:{slug}"},
                                                   {"text": "✏️ Ajustar", "callback_data": f"j:{slug}"},
                                                   {"text": "❌ Recusar", "callback_data": f"r:{slug}"}]]})
        d["aprovacao"] = {"mensagem": m["message_id"], "fotos": [f["message_id"] for f in fotos], **({"historico": historico} if historico else {})}
        gravar(slug, d)
        print("enviado:", slug)
        limite -= 1
        if not limite:
            break


def processar():
    chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if chat:
        ligar(chat)
        updates = [x["dados"] for x in banco("GET", "updates", select="dados", order="update_id")]
        from upload_drive import servico
        svc = servico()
        ids, dentro = pastas(svc)
        toques, notas, soltas, velhas = decisoes(updates, chat, enviados())
        aplicar(svc, ids, dentro, toques, notas)
        for m in set(velhas):
            try:
                api("editMessageText", chat_id=chat, message_id=m, text="Versão antiga. Use a mensagem mais nova deste carrossel.")
            except RuntimeError as e:
                print(e)
        if soltas:
            api("sendMessage", chat_id=chat, reply_parameters={"message_id": soltas[-1], "allow_sending_without_reply": True},
                text="Não sei de qual carrossel você fala. Responda, por escrito, a mensagem ou a foto dele com o ajuste. Áudio eu não consigo ler.")
        enviar(svc, dentro)
    else:
        updates = api("getUpdates", allowed_updates=["message"])
        for c in {u["message"]["chat"]["id"] for u in updates if u.get("message", {}).get("text", "").startswith("/start")}:
            api("sendMessage", chat_id=c, text=f"Cadastre este número no GitHub como TELEGRAM_CHAT_ID: {c}")
        print("falta o secret TELEGRAM_CHAT_ID")
    if updates:
        OFFSET.write_text(str(updates[-1]["update_id"]))


def confirmar():
    if OFFSET.exists():
        ultimo = int(OFFSET.read_text())
        if os.environ.get("TELEGRAM_CHAT_ID", "").strip():
            banco("DELETE", "updates", update_id=f"lte.{ultimo}")
        else:
            api("getUpdates", offset=ultimo + 1, limit=1)


if __name__ == "__main__":
    {"processar": processar, "confirmar": confirmar}[sys.argv[1]]()
