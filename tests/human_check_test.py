"""The human check. Server: tests/human_server.mjs runs the real server code. App: the check loads only when Coach, feedback
or squads are used, one pass is reused, a refused pass gets one fresh check, and a blocked or failed check says so and
keeps what was typed."""
import json, os, subprocess, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
r = subprocess.run(['node', '--no-warnings', 'tests/human_server.mjs'], cwd=ROOT, capture_output=True, text=True); out = r.stdout.splitlines()
for l in out:
    if l.startswith(('PASS', 'FAIL')): print(l)
if r.returncode: fails.append('server'); print('FAIL server checks', r.stderr[-400:])
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Content-Type': 'application/json'}
FAKE = """window.turnstile={render(el,o){window.__opts=o;window.__n=(window.__n||0)+1;const m=window.__mode;
 if(m==='fail')setTimeout(()=>o['error-callback']('300010'),50);
 else if(m==='ask'){setTimeout(()=>{o['before-interactive-callback']();el.innerHTML='<button id=imhuman style="width:300px;height:65px">I am human</button>';el.firstChild.onclick=()=>o.callback('real')},50)}
 else setTimeout(()=>o.callback('real'),50);return 'w1'},remove(){}}"""
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def page(script=True, mode='ok'):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); pg.log = []; pg.refuse = 0
        pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        def ts(r): pg.log.append('script'); return r.fulfill(status=200, content_type='text/javascript', body=FAKE) if script else r.abort()
        def human(r):
            if r.request.method == 'OPTIONS': return r.fulfill(status=204, headers=H)
            d = json.loads(r.request.post_data); pg.log.append(d['act'] + (':' + d['fn'] if 'fn' in d else ''))
            if d['act'] == 'pass': return r.fulfill(status=200 if d['token'] == 'real' else 401, headers=H, body=json.dumps({'pass': '9' + '0' * 12 + '.' + 'b' * 64}))
            if pg.refuse: pg.refuse -= 1; return r.fulfill(status=401, headers=H, body='{}')
            r.fulfill(status=200, headers=H, body='{"ok":true}')
        def coach(r):
            if r.request.method == 'OPTIONS': return r.fulfill(status=204, headers=H)
            d = json.loads(r.request.post_data); pg.log.append('coach' + ('+pass' if d.get('pass') else ''))
            r.fulfill(status=200, headers=H, body='{"text":"Run easy.","left":19}')
        ctx.route('https://challenges.cloudflare.com/**', ts); ctx.route('**/functions/v1/human', human); ctx.route('**/functions/v1/coach', coach); ctx.route('**/rest/v1/rpc/**', lambda r: r.abort())
        pg.add_init_script(f"window.__mode='{mode}'"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(300)
        pg.evaluate("localStorage.clear();sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.access',CODE_HASH);localStorage.setItem('h2f.tour','1')"); pg.reload(); pg.wait_for_timeout(900)
        pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    def feedback(pg, t='The timer is great'): pg.click('header .fbbtn'); pg.fill('#fbText', t); pg.click('[data-a=fbsend]')
    body = lambda pg: pg.evaluate("document.getElementById('fbBody').textContent")
    pg = page()
    for t in ('today', 'coach', 'unit', 'train'): pg.evaluate("t=>{S.tab=t;render()}", t); pg.wait_for_timeout(100)
    pg.click('header .fbbtn'); pg.wait_for_timeout(200); pg.click('[data-a=fbclose]')
    check('nothing loads from the check while just using the app', pg.log == [])
    feedback(pg); pg.wait_for_timeout(900)
    check('feedback: check, pass, then send', pg.log == ['script', 'pass', 'rpc:send_feedback'] and 'Thanks' in body(pg))
    check('usually invisible, and tied to our action', pg.evaluate("__opts.appearance==='interaction-only'&&__opts.action==='h2f'&&!document.getElementById('hmBox')"))
    pg.click('[data-a=fbclose]'); pg.log.clear(); pg.evaluate("S.tab='coach';render()"); pg.click('[data-a=cxon]'); pg.click('[data-a=cxsug] >> nth=0'); pg.wait_for_timeout(900)
    check('Coach Jolt reuses the same pass', pg.log == ['coach+pass'] and 'Run easy' in pg.evaluate("document.getElementById('cxLog').textContent"))
    pg.log.clear(); pg.refuse = 1; feedback(pg); pg.wait_for_timeout(1200)
    check('a pass the server refuses gets one fresh check', pg.log == ['rpc:send_feedback', 'pass', 'rpc:send_feedback'] and 'Thanks' in body(pg))
    pg = page(mode='ask'); feedback(pg); pg.wait_for_selector('#imhuman'); pg.wait_for_timeout(200)
    check('when it needs a tap, the box sits on top and fits the screen', pg.evaluate("(()=>{const r=document.querySelector('#imhuman').getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&document.elementFromPoint(r.left+20,r.top+20).id==='imhuman'})()"))
    pg.screenshot(path='/tmp/human.png'); pg.click('#imhuman'); pg.wait_for_timeout(700); check('after the tap it sends', 'Thanks' in body(pg))
    pg = page(mode='fail'); feedback(pg, 'keep my words'); pg.wait_for_timeout(700)
    check('a failed check says so and keeps the text', "couldn't confirm" in body(pg) and pg.evaluate("document.getElementById('fbText').value") == 'keep my words' and 'rpc:send_feedback' not in pg.log)
    pg = page(script=False); feedback(pg, 'keep my words'); pg.wait_for_timeout(700)
    check('a network that blocks the check says so and keeps the text', 'Your network may be blocking it' in body(pg) and pg.evaluate("document.getElementById('fbText').value") == 'keep my words')
    pg.click('[data-a=fbclose]'); pg.evaluate("S.tab='coach';render()"); pg.click('[data-a=cxon]'); pg.fill('#cxIn', 'how far'); pg.click('[data-a=cxsend]'); pg.wait_for_timeout(700)
    check('Coach Jolt says so too and gives the question back', 'Your network may be blocking it' in pg.evaluate("document.getElementById('cxErr').textContent") and pg.input_value('#cxIn') == 'how far')
    pg.evaluate("S.tab='unit';render();sqMode='sq';sqShow()"); pg.wait_for_timeout(200); pg.fill('#lsName', '2nd Squad'); pg.evaluate("document.querySelector('[data-a=lscreate]').click()"); pg.wait_for_timeout(700)
    check('squads say so too', 'Your network may be blocking it' in pg.evaluate("document.getElementById('sqSheet').textContent"))
    check('no page errors ' + '; '.join(errs), not errs); b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
