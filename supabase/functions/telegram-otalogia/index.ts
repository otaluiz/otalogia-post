// Webhook do bot de aprovação da otalogia: responde ao toque na hora e guarda o pedido.
// Quem aplica (Drive, status, reenvio) é o telegram-aprovacao.yml, que lê e apaga otalogia_telegram_updates.
// O banco guarda só o hash do segredo (derivado do token do bot, ver segredo() em telegram_aprovacao.py).
// Não usa o token do bot: a resposta vai no próprio corpo do webhook. Não registrar mensagem, chat nem segredo em log.

const REST = `${Deno.env.get("SUPABASE_URL")}/rest/v1`;
const CHAVE = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? "";
const CAB = { apikey: CHAVE, Authorization: `Bearer ${CHAVE}`, "Content-Type": "application/json" };

export function igual(a: string, b: string): boolean {
  if (!a || a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}

// deno-lint-ignore no-explicit-any
export function responder(u: any): Record<string, unknown> | null {
  const cb = u.callback_query, msg = u.message;
  if (cb) {
    const ajuste = String(cb.data ?? "").startsWith("j:");
    return {
      method: "answerCallbackQuery",
      callback_query_id: cb.id,
      show_alert: ajuste,
      text: ajuste
        ? "Responda esta mensagem, ou a foto do slide, escrevendo o que mudar."
        : "Recebido! Confirmo aqui na mensagem em alguns minutos.",
    };
  }
  if (msg?.reply_to_message && msg.text) {
    return {
      method: "sendMessage",
      chat_id: msg.chat.id,
      text: "Recebido! Confirmo em alguns minutos.",
      reply_parameters: { message_id: msg.message_id, allow_sending_without_reply: true },
    };
  }
  return null; // mensagem solta: o Actions explica como responder
}

// deno-lint-ignore no-explicit-any
export function doDono(u: any, chat: string): boolean {
  const de = u.callback_query?.from?.id ?? u.message?.from?.id;
  const onde = u.callback_query?.message?.chat?.id ?? u.message?.chat?.id;
  return !!chat && String(de) === chat && String(onde) === chat;
}

async function sha256(t: string): Promise<string> {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(t));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

const banco = (caminho: string, init: RequestInit = {}) =>
  fetch(`${REST}/otalogia_telegram_${caminho}`, { ...init, headers: { ...CAB, ...(init.headers ?? {}) } });

/** Aciona o telegram-aprovacao.yml na hora. Sem OTALOGIA_GITHUB_TOKEN, fica para o agendamento do GitHub, que atrasa. */
async function acionar(): Promise<void> {
  const token = Deno.env.get("OTALOGIA_GITHUB_TOKEN");
  if (!token) return;
  try {
    const r = await fetch("https://api.github.com/repos/otaluiz/otalogia-post/actions/workflows/telegram-aprovacao.yml/dispatches", {
      method: "POST",
      headers: { Authorization: `Bearer ${token.trim()}`, Accept: "application/vnd.github+json", "User-Agent": "otalogia-bot" },
      body: JSON.stringify({ ref: "main" }),
      signal: AbortSignal.timeout(8000),
    });
    if (!r.ok) console.error("github", r.status);
  } catch (e) {
    console.error("github", (e as Error).name); // o pedido já está salvo; o agendamento processa depois
  }
}

/** Pedidos do GitHub Actions: configurar o chat, listar e apagar o que já foi processado. */
// deno-lint-ignore no-explicit-any
async function robo(p: any): Promise<Response> {
  if (p?.acao === "config" && /^-?\d+$/.test(String(p.chat_id))) {
    const r = await banco("config?id=eq.1", { method: "PATCH", body: JSON.stringify({ chat_id: String(p.chat_id) }) });
    return new Response(null, { status: r.ok ? 204 : 500 });
  }
  if (p?.acao === "listar") {
    const r = await banco("updates?select=dados&order=update_id");
    return r.ok ? Response.json(await r.json()) : new Response("lista", { status: 500 });
  }
  if (p?.acao === "apagar" && Number.isInteger(p.ate)) {
    const r = await banco(`updates?update_id=lte.${p.ate}`, { method: "DELETE" });
    return new Response(null, { status: r.ok ? 204 : 500 });
  }
  return new Response("pedido", { status: 400 });
}

export async function tratar(req: Request): Promise<Response> {
  if (req.method !== "POST") return new Response("ok");
  const doRobo = req.headers.get("x-otalogia-segredo");
  const segredo = doRobo ?? req.headers.get("x-telegram-bot-api-secret-token") ?? "";
  if (!segredo) return new Response("negado", { status: 401 });
  const r = await banco("config?select=segredo_hash,chat_id&id=eq.1");
  if (!r.ok) return new Response("config", { status: 500 });
  const [cfg] = await r.json();
  if (!cfg || !igual(await sha256(segredo), cfg.segredo_hash)) return new Response("negado", { status: 401 });
  const u = await req.json().catch(() => null);
  if (doRobo) return await robo(u);
  if (!u || !Number.isInteger(u.update_id) || !doDono(u, cfg.chat_id ?? "")) return new Response("ok"); // 200: não é do dono, não repetir
  const g = await banco("updates?on_conflict=update_id", {
    method: "POST",
    headers: { Prefer: "resolution=ignore-duplicates,return=minimal" },
    body: JSON.stringify({ update_id: u.update_id, dados: u }),
  });
  if (!g.ok) return new Response("grava", { status: 500 }); // o Telegram tenta de novo
  if (!String(u.callback_query?.data ?? "").startsWith("j:")) await acionar(); // Ajustar só explica, não há o que processar
  const resp = responder(u);
  return resp ? Response.json(resp) : new Response("ok");
}

if (import.meta.main) Deno.serve(tratar);
