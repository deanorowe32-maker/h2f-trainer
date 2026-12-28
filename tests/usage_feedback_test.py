"""Usage counts and feedback. Counts: none from localhost; on the live host 'open' plus each tab once a day, the off
switch stops them, and the Your data text says what is counted. Feedback: header button opens the sheet, sends kind,
message, screen and phone type (no logs), handles errors and offline. Supabase RPCs are stubbed."""
import sys, json
from playwright.sync_api import sync_playwright
import _human
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
hits = []; fb = []; mode = {'fb': 'ok'}
def rpc(r):
    if r.request.method == 'OPTIONS': return r.fulfill(status=204, headers={'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'})
    H = {'Access-Control-Allow-Origin': '*', 'Content-Type': 'application/json'}
    b = json.loads(r.request.post_data or '{}')
    if r.request.url.endswith('/usage_hit'): hits.append(b['p_keys']); return r.fulfill(status=204, headers=H, body='')
    r.continue_()
def guarded(fn, a):
    fb.append(a)
    if mode['fb'] == 'err': raise Exception('down')
    return True
with sync_playwright() as p:
    br = p.chromium.launch(); errs = []
    def page(host):
        ctx = br.new_context(viewport={'width': 390, 'height': 844})
        _human.allow(ctx, guarded); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.route('**/rest/v1/rpc/**', rpc)
        return pg
    # localhost: nothing sent
    pg = page('localhost'); E = pg.evaluate
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(400)
    E("localStorage.clear();sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.access',CODE_HASH);localStorage.setItem('h2f.tour','1')"); pg.reload(); pg.wait_for_timeout(900)
    E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);S.tab='unit';render()"); pg.wait_for_timeout(3600)
    check('no counts sent from localhost', hits == [])
    txt = E("document.getElementById('view').textContent")
    check('Your data explains the counts', 'counts which screens get opened each day' in txt and 'no name, ID or anything you logged' in txt)
    check('off switch shows On', 'Anonymous usage counts and error reports: On' in txt)
    pg.close()
    # live-host behaviour: same code with the host check switched off for the test
    pg = page('localhost'); E = pg.evaluate
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(400)
    E("localStorage.clear();sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.access',CODE_HASH);localStorage.setItem('h2f.tour','1')"); pg.reload(); pg.wait_for_timeout(900)
    E("eval(useHit.toString().replace('!/^(www\\\\.)?h2ftrainer\\\\.com$/.test(location.hostname)','false').replace('function useHit','window.useHit=function'))")
    E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);S.tab='today';render();S.tab='train';render();S.tab='today';render()"); pg.wait_for_timeout(3600)
    check('a visitor who only loads the page is not counted', hits == [])
    pg.mouse.click(4, 500); pg.wait_for_timeout(3600)
    flat = [k for b in hits for k in b]
    check('sends open + today + train once each', sorted(flat) == ['open', 'tab:today', 'tab:train'])
    E("S.tab='train';render();S.tab='today';render()"); pg.wait_for_timeout(3600)
    check('nothing sent again the same day', sorted([k for b in hits for k in b]) == ['open', 'tab:today', 'tab:train'])
    check('only screen names sent', all(isinstance(k, str) and len(k) < 20 for k in flat))
    E("S.tab='unit';render()"); pg.wait_for_timeout(3600)
    n_before = len([k for b in hits for k in b])
    pg.click('[data-a=usetog]'); pg.wait_for_timeout(200)
    check('switch turns counts off', 'Anonymous usage counts and error reports: Off' in E("document.getElementById('view').textContent") and E("localStorage.getItem('h2f.usage')") == 'off')
    E("S.tab='mind';render();S.tab='sleep';render()"); pg.wait_for_timeout(3600)
    check('no counts when off', len([k for b in hits for k in b]) == n_before)
    # feedback
    E("S.tab='nut';render()"); pg.wait_for_timeout(200)
    pg.click('header .fbbtn'); pg.wait_for_timeout(200)
    check('header button opens feedback sheet', E("!document.getElementById('fbSheet').hidden") and E("document.activeElement.id") == 'fbText')
    pg.click('[data-a=fbsend]'); pg.wait_for_timeout(200)
    check('empty message is caught', fb == [] and 'Write a few words' in E("document.getElementById('fbNote').textContent"))
    pg.click('[data-a=fbkind][data-v=idea]'); pg.fill('#fbText', 'Add voice logging'); pg.fill('#fbContact', 'me@example.com')
    mode['fb'] = 'err'; pg.click('[data-a=fbsend]'); pg.wait_for_timeout(600)
    check('server error keeps the text and says so', 'Could not send' in E("document.getElementById('fbNote').textContent") and E("document.getElementById('fbText').value") == 'Add voice logging')
    mode['fb'] = 'ok'; pg.click('[data-a=fbsend]'); pg.wait_for_timeout(600)
    b = fb[-1]
    check('sends kind, message, screen, phone type and contact only', b['p_kind'] == 'idea' and b['p_msg'] == 'Add voice logging' and b['p_screen'] == 'nut' and b['p_contact'] == 'me@example.com' and set(b) == {'p_kind', 'p_msg', 'p_screen', 'p_ver', 'p_contact'} and len(b['p_ver']) <= 40)
    check('thanks shown', 'Thanks' in E("document.getElementById('fbBody').textContent"))
    pg.click('[data-a=fbclose]'); pg.wait_for_timeout(100)
    check('closes', E("document.getElementById('fbSheet').hidden"))
    E("S.tab='unit';render()"); pg.wait_for_timeout(200)
    check('Unit has a Send feedback row', E("!!document.querySelector('.urow[data-a=fbopen]')"))
    check('feedback button is 44px', E("(()=>{const r=document.querySelector('header .fbbtn').getBoundingClientRect();return r.width>=44&&r.height>=44})()"))
    check('no page errors ' + '; '.join(errs), not errs)
    br.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
