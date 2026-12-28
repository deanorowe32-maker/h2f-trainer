// Keeps bots out of feedback, squads and Coach Jolt. Cloudflare Turnstile checks the visitor; this confirms the result.
// POST {act:"pass", token, dev}           -> {pass}     swaps a fresh Turnstile token for a 12-hour pass for this phone
// POST {act:"rpc", fn, args, dev, pass}   -> the result  runs one of the three writes below, only with a valid pass
// Secret needed: TURNSTILE_SECRET. Stores nothing but daily counts per phone id and address (coach_use, 14 days).
const ORIGINS = ["https://h2ftrainer.com", "https://www.h2ftrainer.com", "https://h2f-trainer.vercel.app", "http://localhost:8765"];
const PREVIEW = /^https:\/\/h2f-trainer-git-[a-z0-9-]+-h2-f-trainer\.vercel\.app$/;
const PAGES = /^https:\/\/(([a-z0-9-]+\.)?h2f-trainer\.pages\.dev|([a-z0-9-]+-)?h2f-trainer\.deanorowe32\.workers\.dev)$/; // Cloudflare site and its previews
const allowed = (o: string) => ORIGINS.includes(o) || PREVIEW.test(o) || PAGES.test(o);
const HOSTS = /^(www\.)?h2ftrainer\.com$|^([a-z0-9-]+-)?h2f-trainer\.deanorowe32\.workers\.dev$/;
const SITE_KEY = "0x4AAAAAAHF4j1L0TBDn3nxb"; // public, only used to notice when it was pasted in place of the secret
const ACTION = "h2f", FNS: Record<string, number> = { send_feedback: 10, create_squad: 5, join_squad: 20 }; // most a day per phone
function cors(req: Request) {
  const o = req.headers.get("origin") || "";
  return { "Access-Control-Allow-Origin": allowed(o) ? o : ORIGINS[0], "Access-Control-Allow-Methods": "POST, OPTIONS", "Access-Control-Allow-Headers": "content-type", "Vary": "Origin" };
}
const json = (req: Request, body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: { ...cors(req), "Content-Type": "application/json", "Cache-Control": "no-store" } });
// --- human pass (same code in human/ and coach/) ---
// A pass is "<expiry>.<signature>", tied to one phone's random id, good for 12 hours. Signed with the Turnstile secret,
// so only our server can make one.
const enc = new TextEncoder();
async function sign(dev: string, exp: number, secret: string) {
  const k = await crypto.subtle.importKey("raw", enc.encode("h2f-pass:" + secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const s = new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(dev + "." + exp)));
  return [...s].map((x) => x.toString(16).padStart(2, "0")).join("");
}
async function passOk(pass: unknown, dev: string, secret: string) {
  const m = typeof pass === "string" ? /^(\d{13})\.([a-f0-9]{64})$/.exec(pass) : null;
  if (!m || +m[1] < Date.now() || +m[1] > Date.now() + 13 * 3600e3) return false;
  const want = await sign(dev, +m[1], secret); let diff = 0;
  for (let i = 0; i < 64; i++) diff |= want.charCodeAt(i) ^ m[2].charCodeAt(i);
  return diff === 0;
}
// --- end human pass ---

const db = (fn: string, args: unknown) => {
  const url = Deno.env.get("SUPABASE_URL"), sk = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!;
  return fetch(url + "/rest/v1/rpc/" + fn, { method: "POST", headers: { apikey: sk, Authorization: "Bearer " + sk, "Content-Type": "application/json" }, body: JSON.stringify(args) });
};
async function over(keys: Record<string, number>) {
  const r = await db("coach_hit", { p_keys: Object.keys(keys) });
  if (!r.ok) return true;
  return ((await r.json()) as { who: string; n: number }[]).some((x) => x.n > keys[x.who]);
}
Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response(null, { headers: cors(req) });
  const o = req.headers.get("origin");
  if (!o || !allowed(o)) return json(req, { error: "origin" }, 403);
  if (req.method !== "POST") return json(req, { error: "method" }, 405);
  try {
    const secret = (Deno.env.get("TURNSTILE_SECRET") || "").trim(); if (!secret) return json(req, { error: "no key" }, 503);
    const b = await req.json().catch(() => null) as Record<string, unknown> | null;
    if (!b || typeof b.dev !== "string" || !/^[a-z0-9]{16}$/.test(b.dev)) return json(req, { error: "input" }, 400);
    const ip = (req.headers.get("x-forwarded-for") || "").split(",")[0].trim() || "anon";
    if (b.act === "pass") {
      if (typeof b.token !== "string" || !b.token || b.token.length > 2048) return json(req, { error: "input" }, 400);
      if (await over({ ["t:" + ip]: 100 })) return json(req, { error: "cap" }, 429);
      const v = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ secret, response: b.token, remoteip: ip === "anon" ? "" : ip }), signal: AbortSignal.timeout(10000) });
      const g = await v.json().catch(() => null);
      if (!v.ok || !g || g.success !== true || g.action !== ACTION || !HOSTS.test(String(g.hostname || ""))) {
        console.log("turnstile no", v.status, JSON.stringify({ e: g?.["error-codes"], a: g?.action, h: g?.hostname, keyLength: secret.length, isSiteKey: secret === SITE_KEY }));
        return json(req, { error: "human" }, 401);
      }
      const exp = Date.now() + 12 * 3600e3;
      return json(req, { pass: exp + "." + await sign(b.dev, exp, secret) });
    }
    if (b.act === "rpc") {
      const fn = String(b.fn);
      if (!Object.hasOwn(FNS, fn) || !b.args || typeof b.args !== "object") return json(req, { error: "input" }, 400);
      if (!await passOk(b.pass, b.dev, secret)) return json(req, { error: "human" }, 401);
      if (await over({ [fn + ":" + b.dev]: FNS[fn], [fn + ":" + ip]: FNS[fn] * 3 })) return json(req, { error: "cap" }, 429);
      const r = await db(fn, b.args), t = await r.text();
      if (!r.ok) { console.log("rpc", fn, r.status, t.slice(0, 200)); return json(req, { error: "server" }, r.status === 400 ? 400 : 502); }
      return json(req, { ok: t ? JSON.parse(t) : null });
    }
    return json(req, { error: "input" }, 400);
  } catch (e) {
    console.log("human error", String(e).slice(0, 300));
    return json(req, { error: "server" }, 500);
  }
});
