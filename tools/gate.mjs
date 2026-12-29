// The deploy gate. Cloudflare runs this before every publish (wrangler.jsonc, "build"). If any check fails the publish
// stops and the version already live stays up. Plain Node, no packages, about a second.
import { readFileSync, existsSync, statSync, readdirSync } from 'node:fs';
import vm from 'node:vm';
const bad = [], read = (f) => readFileSync(f, 'utf8');
const check = (name, problems) => { console.log((problems.length ? 'BLOCK ' : 'ok    ') + name); problems.slice(0, 8).forEach((p) => console.log('      ' + p)); if (problems.length) bad.push(name); };
const html = read('index.html'), sw = read('sw.js'), sql = read('supabase/check.sql');
const parse = (code, name, line = 0) => { try { new vm.Script(code, { filename: name, lineOffset: line }); return []; } catch (e) { return [String(e.stack).split('\n').slice(0, 1).join('') + ' ' + e.message]; } };

// 1. every script can start
const scripts = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)];
check('every script in the app parses', scripts.length >= 3 ? scripts.flatMap((m) => parse(m[1], 'index.html', html.slice(0, m.index).split('\n').length - 1)) : ['expected at least 3 scripts, found ' + scripts.length]);
check('the offline script parses', parse(sw, 'sw.js'));
check('the page is complete', ['</html>', 'id="view"', 'id="welcome"', "function render()"].filter((x) => !html.includes(x)).map((x) => 'missing ' + x));
check('the access code stays gone', ['gateCode', 'CODE_HASH'].filter((x) => html.includes(x)));
check('no leftover merge marks', [['index.html', html], ['sw.js', sw]].filter(([, t]) => /^(<{7}|>{7}|={7})( |$)/m.test(t)).map(([f]) => f));

// 2. phones will notice the update
const app = (/APP_V='(c\d+)'/.exec(html) || [])[1], cache = (/const V='h2f-[a-z0-9]*?(c\d+)'/.exec(sw) || [])[1];
check('app version matches the offline version', app && app === cache ? [] : [`index.html says ${app}, sw.js says ${cache}`]);

// 3. nothing it needs is missing
const refs = new Set();
for (const m of (html + sw).matchAll(/["'(](?:\.?\/)?((?:ph|icons|fonts|video|vendor)\/[A-Za-z0-9_./-]+\.[a-z0-9]{2,5})(?:\?[^"')]*)?["')]/g)) refs.add(m[1]);
check(`all ${refs.size} files the app names exist`, refs.size > 10 ? [...refs].filter((f) => !existsSync(f)) : ['found too few file names, so this check is broken']);
for (const f of ['manifest.webmanifest']) check(f + ' is valid', (() => { try { return JSON.parse(read(f)).icons.map((i) => i.src.replace(/^\.?\//, '').split('?')[0]).filter((x) => !existsSync(x)).map((x) => 'missing ' + x); } catch (e) { return [e.message]; } })());
const big = (d) => readdirSync(d, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? big(d + '/' + e.name) : statSync(d + '/' + e.name).size > 25 * 1048576 ? [d + '/' + e.name] : []);
check('no file over the 25 MB hosting limit', ['ph', 'icons', 'fonts', 'video', 'vendor'].flatMap(big));

// the app is a personal project: no military email address, no rank next to the creator's name
check('no military email or creator rank', [...html.matchAll(/[\w.+-]+@[\w.-]*\.mil\b|\b(?:SFC|SSG|MSG|SGT)\.? (?:Deano|Rowe)\b|As a Sergeant First Class/gi)].map((m) => m[0]));

// 4. no dead buttons: each data-a name used in a button is handled somewhere in the code
const acts = new Set([...html.matchAll(/data-a="([a-z0-9]+)"/gi)].map((m) => m[1]));
check(`all ${acts.size} button actions are handled`, [...acts].filter((a) => !new RegExp(`['"\`]${a}['"\`]`).test(html.replaceAll(`data-a="${a}"`, '')) && !new RegExp(`data-a=\\\\?["']?${a}["']?\\]`).test(html)).map((a) => 'nothing handles ' + a));

// 5. each server function the app calls has a real check
const rpcs = new Set([...html.matchAll(/(?:lsRpc|hmRpc)\('([a-z_]+)'|\/rpc\/([a-z_]+)'/g)].map((m) => m[1] || m[2]));
check(`all ${rpcs.size} server functions are covered by supabase/check.sql`, rpcs.size > 5 ? [...rpcs].filter((r) => !sql.includes('public.' + r + '(')) : ['found too few, so this check is broken']);

const cut = (f) => (/\/\/ --- human pass[\s\S]*?\/\/ --- end human pass ---/.exec(read(f)) || [f])[0];
check('both servers check the human pass the same way', cut('supabase/functions/coach/index.ts') === cut('supabase/functions/human/index.ts') ? [] : ['the pass code differs between coach and human']);

// 6. nothing private is about to go public
const secret = /sb_secret_[A-Za-z0-9]{6}|"role"\s*:\s*"service_role"|gsk_[A-Za-z0-9]{20}|sk-ant-[A-Za-z0-9-]{10}|gh[pousr]_[A-Za-z0-9]{30}|-----BEGIN [A-Z ]*PRIVATE KEY/;
check('no private keys in public files', ['index.html', 'sw.js', '_headers', 'robots.txt', 'manifest.webmanifest'].filter((f) => secret.test(read(f))));
const ignore = read('.assetsignore').split('\n');
check('tests and server code stay off the public site', ['tests', 'tools', 'supabase', 'docs', 'wrangler.jsonc', '*.md'].filter((x) => !ignore.includes(x)).map((x) => x + ' is not in .assetsignore'));
check('AhrefsBot is told to stay away', /User-agent: AhrefsBot\r?\nDisallow: \/\r?\n/.test(read('robots.txt')) ? [] : ['robots.txt no longer blocks it']);

console.log(bad.length ? `\nBLOCKED: ${bad.length} check(s) failed. Nothing was published.` : '\nGATE OK');
process.exit(bad.length ? 1 : 0);
