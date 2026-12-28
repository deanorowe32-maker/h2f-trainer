"""Crash alarm: errors on the live site are reported once with screen, version and phone type; typed text and numbers are
removed; silent from other hosts and when switched off; still works when the app script cannot start; a server function
that fails is reported too. The live site is imitated by serving this copy as h2ftrainer.com."""
import json, os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
CORS = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*'}
with sync_playwright() as p:
    b = p.chromium.launch()
    def page(host, html=HTML, off=False, usage_status=204, code=False):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); sent = []; pg.counts = []
        def handle(r):
            u = r.request.url
            if '/rest/v1/rpc/' in u:
                if r.request.method == 'OPTIONS': return r.fulfill(status=204, headers=CORS)
                if u.endswith('/report_error'): sent.append(json.loads(r.request.post_data)); return r.fulfill(status=200, headers=CORS, body='true')
                if u.endswith('/usage_hit'): pg.counts += json.loads(r.request.post_data)['p_keys']
                return r.fulfill(status=usage_status, headers=CORS, body='')
            if u.split('?')[0].rstrip('/') == host: return r.fulfill(status=200, content_type='text/html', body=html)
            return r.fulfill(status=404, body='')
        ctx.route('**/*', handle)
        pg.add_init_script("try{sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')%s}catch(e){}" % (";localStorage.setItem('h2f.usage','off')" if off else ''))
        pg.goto(host + '/'); pg.wait_for_timeout(1200)
        if code: pg.evaluate("localStorage.setItem('h2f.access',CODE_HASH)"); pg.reload(); pg.wait_for_timeout(1200)
        return pg, sent
    boom = "setTimeout(()=>{throw new Error('Cannot read \"Smith knee 185\" of undefined at 4417')},0)"
    pg, sent = page('https://h2ftrainer.com')
    check('a healthy start reports nothing', sent == [])
    pg.evaluate(boom); pg.wait_for_timeout(400)
    check('an error is reported once', len(sent) == 1)
    m = sent[0] if sent else {'p_msg': 'Smith 185', 'p_screen': '', 'p_ver': '', 'p_dev': ''}
    check('typed text and numbers are removed', 'Smith' not in m['p_msg'] and '185' not in m['p_msg'] and '4417' not in m['p_msg'] and 'Cannot read' in m['p_msg'])
    check('says screen, version and phone type, nothing else', m['p_screen'] == 'today' and m['p_ver'][:1] == 'c' and set(m) == {'p_msg', 'p_screen', 'p_ver', 'p_dev'})
    pg.evaluate(boom); pg.wait_for_timeout(300)
    check('the same error is not sent twice', len(sent) == 1)
    pg.evaluate("for(let i=0;i<20;i++)setTimeout(()=>{throw new Error('kind '+'abcdefghijklmnopqrstu'[i]+' broke')},0)"); pg.wait_for_timeout(500)
    check('at most 5 reports per visit', len(sent) == 5)
    pg.wait_for_timeout(3000)
    check('someone stopped at the access code is not counted as using the app', pg.counts == [])
    pg, sent = page('https://h2ftrainer.com', code=True); pg.mouse.click(4, 500); pg.wait_for_timeout(3500)
    check('opening the app counts the first screen', sorted(pg.counts) == ['open', 'tab:today'])
    pg, sent = page('https://h2ftrainer.com', code=True, usage_status=400); pg.mouse.click(4, 500); pg.wait_for_timeout(3500)
    check('a failing server function is reported', any('usage_hit' in x['p_msg'] for x in sent))
    pg, sent = page('https://h2ftrainer.com', off=True); pg.evaluate(boom); pg.wait_for_timeout(400)
    check('nothing sent when switched off', sent == [])
    pg, sent = page('https://preview.example.com'); pg.evaluate(boom); pg.wait_for_timeout(400)
    check('nothing sent from other addresses', sent == [])
    broken = HTML.replace("function render(){", "function render( {", 1); assert broken != HTML
    pg, sent = page('https://h2ftrainer.com', html=broken)
    check('an app that cannot start still raises the alarm', any('SyntaxError' in x['p_msg'] for x in sent))
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
