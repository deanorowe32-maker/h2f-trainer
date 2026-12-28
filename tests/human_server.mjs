// Runs the real human/ and coach/ server code in Node with a pretend Turnstile, database and AI. Called by human_check_test.py.
import { execSync } from 'node:child_process'; import { pathToFileURL } from 'node:url'; import { writeFileSync, mkdtempSync } from 'node:fs'; import { stripTypeScriptTypes } from 'node:module'; import { readFileSync } from 'node:fs'; import { tmpdir } from 'node:os';
let fails = 0; const check = (n, ok) => { console.log((ok ? 'PASS ' : 'FAIL ') + n); if (!ok) fails++; };
const env = { TURNSTILE_SECRET: 'test-secret', SUPABASE_URL: 'https://db', SUPABASE_SERVICE_ROLE_KEY: 'svc', CF_AI_TOKEN: 'x', CF_ACCOUNT_ID: 'a'.repeat(32) };
let handler, counts = {}, calls = [], used = new Set(), site = { hostname: 'h2ftrainer.com', action: 'h2f' };
globalThis.Deno = { env: { get: (k) => env[k] }, serve: (h) => { handler = h; } };
const dir = mkdtempSync(tmpdir() + '/hs-');
const load = async (n) => { const f = `${dir}/${n}.mjs`; writeFileSync(f, stripTypeScriptTypes(readFileSync(`supabase/functions/${n}/index.ts`, 'utf8'))); await import(pathToFileURL(f)); return handler; };
globalThis.fetch = async (u, o) => {
  u = String(u); const J = (x, s = 200) => new Response(JSON.stringify(x), { status: s });
  if (u.includes('siteverify')) { const t = o.body.get('response'); if (o.body.get('secret') !== env.TURNSTILE_SECRET) return J({ success: false }); const ok = t.startsWith('real') && !used.has(t); used.add(t); return J({ success: ok, ...site }); }
  if (u.endsWith('/coach_hit')) return J(JSON.parse(o.body).p_keys.map((who) => ({ who, n: counts[who] = (counts[who] || 0) + 1 })));
  if (u.includes('/rpc/')) { calls.push(u.split('/').pop()); return J(true); }
  if (u.includes('api.cloudflare.com')) return J({ choices: [{ message: { content: 'Run easy.' } }] });
  throw new Error('unexpected ' + u);
};
const post = async (h, b, origin = 'https://h2ftrainer.com', ip = '1.1.1.1') => { const r = await h(new Request('https://x', { method: 'POST', headers: { ...(origin ? { origin } : {}), 'x-forwarded-for': ip }, body: JSON.stringify(b) })); return { s: r.status, j: await r.json() }; };
const human = await load('human'), coach = await load('coach'), dev = 'abcdefgh12345678', dev2 = 'zzzzzzzz12345678';
check('a robot token gets no pass', (await post(human, { act: 'pass', token: 'fake', dev })).s === 401);
const p = await post(human, { act: 'pass', token: 'real1', dev }); check('a person gets a pass', p.s === 200 && /^\d{13}\.[a-f0-9]{64}$/.test(p.j.pass));
check('the same token cannot be used twice', (await post(human, { act: 'pass', token: 'real1', dev })).s === 401);
site.hostname = 'evil.com'; check('a token from another site is refused', (await post(human, { act: 'pass', token: 'real2', dev })).s === 401); site.hostname = 'h2ftrainer.com.evil.com'; check('a look-alike site is refused', (await post(human, { act: 'pass', token: 'real3', dev })).s === 401); site.hostname = 'h2ftrainer.com';
site.action = 'other'; check('a token for something else is refused', (await post(human, { act: 'pass', token: 'real4', dev })).s === 401); site.action = 'h2f';
env.TURNSTILE_SECRET = ' test-secret\n'; used.clear(); const real0 = globalThis.fetch; let sentSecret; globalThis.fetch = async (u, o) => { if (String(u).includes('siteverify')) { sentSecret = o.body.get('secret'); return new Response(JSON.stringify({ success: true, ...site })); } return real0(u, o); };
check('spaces around the key are ignored', (await post(human, { act: 'pass', token: 'real5', dev })).s === 200 && sentSecret === 'test-secret'); globalThis.fetch = real0; env.TURNSTILE_SECRET = 'test-secret';
const args = { p_kind: 'bug', p_msg: 'hello' }, rpc = (pass, d = dev, fn = 'send_feedback', ip) => post(human, { act: 'rpc', fn, args, dev: d, pass }, undefined, ip);
check('feedback goes through with a pass', (await rpc(p.j.pass)).j.ok === true && calls.join() === 'send_feedback');
for (const [n, r] of [['no pass', rpc()], ['a made-up pass', rpc(Date.now() + 9e6 + '.' + 'a'.repeat(64))], ["someone else's pass", rpc(p.j.pass, dev2)], ['a pass with a later expiry', rpc((+p.j.pass.slice(0, 13) + 5) + p.j.pass.slice(13))]]) check(n + ' is refused', (await r).s === 401);
const real = Date.now; Date.now = () => real() + 12.1 * 3600e3; check('an expired pass is refused', (await rpc(p.j.pass)).s === 401); Date.now = real;
check('other database functions cannot be reached', (await rpc(p.j.pass, dev, 'coach_prune')).s === 400 && (await rpc(p.j.pass, dev, 'constructor')).s === 400);
check('no origin or a foreign origin is refused', (await post(human, {}, '')).s === 403 && (await post(human, {}, 'https://evil.com')).s === 403);
check('nothing else reached the database', calls.join() === 'send_feedback');
let last; for (let i = 0; i < 12; i++) last = await rpc(p.j.pass); check('one phone can send at most 10 feedbacks a day', last.s === 429 && calls.length === 10);
const q = (pass) => post(coach, { dev, ctx: '', msgs: [{ r: 'u', t: 'hi' }], ...(pass === undefined ? {} : { pass }) });
check('Coach Jolt answers with a pass', (await q(p.j.pass)).j.text === 'Run easy.');
check('Coach Jolt refuses a bad pass', (await q('nope')).s === 401 && (await q('')).s === 401);
const must = /const PASS_REQUIRED = (true|false);/.exec(readFileSync('supabase/functions/coach/index.ts', 'utf8'))[1] === 'true';
check('Coach Jolt without a pass: ' + (must ? 'refused' : 'still answered until this ships'), (await q()).s === (must ? 401 : 200));
delete env.TURNSTILE_SECRET; check('without the secret it stays shut', (await post(human, { act: 'pass', token: 'real9', dev })).s === 503 && (await q(p.j.pass)).s === 503);
console.log(fails ? 'RESULT FAIL ' + fails : 'RESULT OK'); process.exit(fails ? 1 : 0);
