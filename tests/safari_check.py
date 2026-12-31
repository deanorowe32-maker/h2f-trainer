"""The app in Safari's engine (WebKit) with iPhone settings. GitHub runs this on every push; the other tests use Chrome.
Local dry run with Chrome: BROWSER=chromium python3 tests/safari_check.py   Needs nothing running: it starts its own server."""
import functools, os, sys, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); fails = []
class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); srv.daemon_threads = True; threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://localhost:{srv.server_port}/'
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n, flush=True)
    if not ok: fails.append(n)
with sync_playwright() as p:
    eng = os.environ.get('BROWSER', 'webkit'); dev = {k: v for k, v in p.devices['iPhone 15'].items() if k != 'default_browser_type'}; b = getattr(p, eng).launch(); print(eng, b.version)
    errs, dead = [], []
    def new():
        c = b.new_context(**dev, service_workers='block'); c.route(lambda u: not u.startswith(URL), lambda r: r.abort()); g = c.new_page()
        g.on('pageerror', lambda e: errs.append(str(e)[:200])); g.on('crash', lambda *_: dead.append(g.url))
        g.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1');localStorage.setItem('h2f.fold','{\"more\":true,\"wk\":true,\"hist\":true}')"); g.goto(URL); g.wait_for_timeout(1200); g.add_style_tag(content='#rbSheet{display:none!important}'); return g
    g = new(); E = g.evaluate; W = lambda ms=350: g.wait_for_timeout(ms); X = "document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);"
    check('starts', E("!!document.getElementById('view').children.length") and not g.locator('#bootFail').count())
    for t in ('today', 'coach', 'train', 'ruck', 'pt', 'assess', 'lib', 'fm', 'nut', 'sleep', 'mind', 'spirit', 'creator', 'unit'):
        n = len(errs); E(X + f"S.tab='{t}';FX.view=true;render()"); W(300); check(f'{t} opens and fits', len(errs) == n and E("document.getElementById('view').scrollHeight>200&&document.documentElement.scrollWidth<=innerWidth+1"))
    # what crashed on 2026-12-30: add an exercise to station 3, by touch, several times over
    E(X + "dyOn=true;S.tab='train';S.day=1;S.types[1]='upper';S.fmt[1]='s';S.dst[1]={mins:10,st:[['pu'],['bws'],['sarow']]};render()"); W()
    for i in range(5):
        g.locator('#wkout [data-a=stopen]').first.tap(); W(); g.locator('#stBody [data-a=stpick]').last.tap(); W(500); g.locator('#pickList [data-a=lmore]').tap(); W(200); g.locator('#pickList [data-a=pick]').nth(i + 3).tap(); W(); g.locator('#stSheet .pgback').tap(); W()
    check('add to station 3, five times', E("S.dst[1].st[2].length") == 6 and not dead)
    g.locator('#wkout [data-a=stopen]').first.tap(); W(); g.locator('[data-a=ststart]').tap(); W(1300); c = g.text_content('#stClock'); check('station timer runs ' + (c or ''), c in ('09:59', '9:59', '09:58', '9:58', '00:09:58', '00:09:59')); E("ST.on=false;ST.started=false")
    E(X + "S.circuit=ciQClean({ids:['pu','gsq']});document.getElementById('ciSheet').hidden=false;ciBuild()"); W(); g.locator('#ciBody [data-a=ciadd]').tap(); W(); g.fill('#pickQ', 'burpee'); W(200); g.locator('#pickList [data-a=pick]').first.tap(); W(); check('circuit: search and add', E("S.circuit.ids.length") == 3)
    E(X + "S.prog=prBlank('Test',mkey(0));S.prog.w[0].d[0].rr={k:'ruck',m:6437,lb:35,s:3600};prOpen();prEd=0;prBody()"); W(); g.locator('#prBody [data-a=pradd]').first.tap(); W(); g.locator('#pickList [data-a=pick]').first.tap(); W(); check('program: add an exercise', E("S.prog.w[0].d[0].r.length") == 1); E("prEd=null;prStartFix=1;prMode='start';prBody()"); W(); check('program: pick a start date', g.locator('#prBody [data-a=prstart]').count() >= 3 and g.locator('#prBody input[type=date]').count() == 1)
    E(X + "S.tab='lib';libC='all';render()"); W(); g.locator('.librows .nm').first.tap(); W(); check('exercise card', g.locator('#infoSheet').is_visible())
    E(X + "dyOn=true;S.tab='train';render()"); W(); g.locator('.item.tr1 .rxb').first.tap(); W(200); g.locator('.item.tr1.op [data-f=rx]').fill('5×5'); W(150); check('edit sets', '5×5' in g.inner_text('.item.tr1.op .rxb'))
    k = E("JSON.stringify(cleanBackup(makeBackup()).plan)"); g.reload(); g.wait_for_timeout(1200); check('everything is still there after a refresh', E("JSON.stringify(cleanBackup(makeBackup()).plan)") == k and E("S.circuit.ids.length") == 3)
    for h in ('#stations', '#circuit', '#program', '#ribbons', '#ruck', '#assess'):
        n = len(errs); g.goto(URL + h); g.reload(); g.wait_for_timeout(700); check(f'opens straight at {h}', len(errs) == n and E("document.getElementById('view').children.length>0"))
    # Formation: dots are really drawn by this engine, and the drawing stops when they stand still
    INK = "(q=>{const c=document.querySelector(q);if(!c||!c.width)return 0;const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>90)n++;return n})"
    E(X + "FX.view=true;S.tab='today';render()"); g.wait_for_timeout(2500); check('Today wheel is drawn', E(INK + "('.reactor canvas')") > 300 or not E("!!document.querySelector('.reactor')")); check('dots stand still', E("fmL.size===0"))
    E("sqMode='op';opEx=true;sqShow()"); g.wait_for_timeout(9000); check('leader formation plays to the last week', '84 of 112' in g.inner_text('.fmplay') and E(INK + "('.fmplay canvas')") > 1000); E(X)
    h = new(); h.goto(URL + '#about'); h.reload(); h.wait_for_timeout(1500)
    for u, w in ((.08, 'Holistic Health'), (.55, 'One app for all five'), (1, 'every week')):
        h.evaluate("(u)=>{const w=document.getElementById('welcome'),s=document.getElementById('welStory');w.scrollTop=s.offsetTop+s.offsetParent.offsetTop+u*(s.offsetHeight-innerHeight)}", u); h.wait_for_timeout(1800)
        check(f'story shows {w}', w in h.evaluate("[...document.querySelectorAll('.wsc')].filter(e=>+getComputedStyle(e).opacity>.9).map(e=>e.innerText).join()") and h.evaluate(INK + "('#welStory canvas')") > 800)
    h.close()
    E("fvCeremony({streak:2,total:2})"); g.wait_for_timeout(2300); check('Five Strong is drawn', E(INK + "('.fvcer canvas')") > 1000); g.wait_for_timeout(3500); check('and clears itself', not g.locator('.fvcer').count())
    f = new(); f.evaluate("S.savedAt=1;localStorage.setItem('h2f.first','1');S.tab='today';render()"); f.wait_for_timeout(200); check('iPhone gets the Home Screen warning', f.locator('.hsk').is_visible())
    check(f'the page never died {dead}', not dead); check(f'no page errors {errs[:3]}', not errs); b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
