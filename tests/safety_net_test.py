"""Crash black box, Home Screen warning and location notice. Server on :8765."""
import sys, json
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
IPH = 'Mozilla/5.0 (iPhone; CPU iPhone OS 26_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Mobile/15E148 Safari/604.1'
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    INIT = "sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1');window.__sent=[];const _f=fetch;window.fetch=(u,o)=>{if(/report_error/.test(u)){const l=JSON.parse(localStorage.getItem('t.sent')||'[]');l.push(JSON.parse(o.body));localStorage.setItem('t.sent',JSON.stringify(l));return Promise.resolve(new Response('true'))}return _f(u,o)}"
    def ctx(**k):
        c = b.new_context(**{'viewport': {'width': 390, 'height': 844}, 'service_workers': 'block', **k}); c.add_init_script(INIT); return c
    def page(c, path=''):
        g = c.new_page(); g.on('pageerror', lambda e: errs.append(str(e)[:200])); g.goto('http://localhost:8765/' + path); g.wait_for_timeout(700); g.add_style_tag(content='#rbSheet{display:none!important}'); return g
    # ---- black box. errHost() is off on localhost, so switch it on by serving the page with the check opened
    def live(c): c.route('http://localhost:8765/', lambda r: (lambda x: r.fulfill(response=x, body=x.text().replace("return /^(www\\.)?h2ftrainer\\.com$/.test(location.hostname)", "return true")))(r.fetch()))
    c = ctx(); live(c); g = page(c); E = g.evaluate; sent = lambda q: q.evaluate("JSON.parse(localStorage.getItem('t.sent')||'[]')")
    check('mark is kept while the page is open', E("JSON.parse(localStorage.getItem('h2f.live')).tab") == 'today')
    g.reload(); g.wait_for_timeout(600); check('a normal refresh is not a crash', sent(g) == [] and g.locator('.crnote').count() == 0)
    E("dispatchEvent(new Event('pagehide'))"); check('leaving wipes the mark', E("localStorage.getItem('h2f.live')") is None); E("dispatchEvent(new Event('pageshow'))"); check('coming back puts it up again', E("localStorage.getItem('h2f.live')") is not None)
    E("dyOn=true;S.tab='train';S.day=1;S.types[1]='upper';S.fmt[1]='s';render()"); g.click('#wkout [data-a=stopen]'); g.locator('#stBody [data-a=stpick]').first.click(); g.wait_for_timeout(200)
    def kill(q):  # what a killed page leaves behind: the mark, and no pagehide
        q.evaluate("(()=>{const r=Storage.prototype.removeItem;Storage.prototype.removeItem=function(k){if(k!=='h2f.live')r.call(this,k)}})()"); q.reload(); q.wait_for_timeout(1300)
    kill(g); s = sent(g); check('a killed page is reported', len(s) == 1 and 'crash: the phone closed the page' in s[0]['p_msg'] and all(k in s[0]['p_msg'] for k in ('stSheet', 'pickSheet')) and 'crash' in s[0]['p_msg'] and s[0]['p_screen'] == 'train' and set(s[0]) == {'p_msg', 'p_screen', 'p_ver', 'p_dev'}); print('     ' + (s[0]['p_msg'] if s else ''))
    check('the Soldier is told, calmly', g.locator('.crnote').is_visible() and 'still here' in g.text_content('.crnote') and not E("LV.calm"))
    kill(g); check('twice in ten minutes: safe start on Today', len(sent(g)) == 2 and E("LV.calm&&S.tab") == 'today' and E("getComputedStyle(document.querySelector('.fx-world')).display") == 'none' and 'Moving effects are off' in g.text_content('.crnote'))
    g.click('.crnote [data-a=crclose]'); check('note closes', g.locator('.crnote').count() == 0); check('nothing endless is moving in safe mode', E("document.getAnimations().filter(a=>a.effect.getTiming().iterations===Infinity).length") == 0)
    E("localStorage.setItem('h2f.calm','x')"); g.reload(); g.wait_for_timeout(500); check('effects return the next day', not E("LV.calm"))
    h = page(c); check('a second open window is not a crash', len(sent(h)) == 2)
    d = ctx(); live(d); q = page(d); q.evaluate("localStorage.setItem('h2f.live',JSON.stringify({id:'gone',t:Date.now()-3600e3,tab:'<b>',o:'<img>',n:'x'}))"); q.evaluate("sessionStorage.removeItem('h2f.tabid');removeEventListener('pagehide',lvOff)"); q.reload(); q.wait_for_timeout(600); s = sent(q); check('closed for good, found at the next visit, cleaned', len(s) == 1 and '<' not in s[0]['p_msg'] and s[0]['p_screen'] == 'b' and q.locator('.crnote').count() == 0)
    q.evaluate("localStorage.setItem('h2f.usage','off');localStorage.setItem('t.sent','[]')"); kill(q); check('switched off means off', sent(q) == [])
    # ---- Home Screen
    i = page(ctx(user_agent=IPH, has_touch=True, is_mobile=True)); F = i.evaluate
    check('iPhone, first visit, nothing logged: no warning', i.locator('.hsk').count() == 0); F("S.savedAt=1;localStorage.setItem('h2f.first','1');render()"); check('iPhone browser with a log: the warning is the next step', i.locator('#hsKeep').is_visible() and i.locator('.start').count() <= 1)
    i.click('[data-a=hsopen]:visible'); i.wait_for_timeout(200); t = i.text_content('#hsBody'); check('says the new app starts empty and how to move', 'starts empty' in t and 'Copy backup code' in t and 'Send or paste a code' in t and 'Android' not in t)
    F("navigator.clipboard.writeText=x=>{window.__clip=x;return Promise.resolve()}"); i.click('[data-a=hscopy]'); i.wait_for_timeout(200); check('copies a real backup', F("cleanBackup(__clip)!==null&&codeKind(__clip)") == 'BACKUP1' and 'Copied' in i.text_content('[data-a=hscopy]'))
    F("document.getElementById('hsSheet').hidden=true"); i.click('[data-a=hslater]'); i.wait_for_timeout(200); check('Later hides it for two weeks', i.locator('.hsk').count() == 0); F("localStorage.setItem('h2f.hsLater',String(Date.now()-15*864e5));render()"); check('then it comes back', i.locator('.hsk').count() == 1)
    F("Object.defineProperty(navigator,'standalone',{value:true,configurable:true});render()"); check('not shown inside the Home Screen app', i.locator('.hsk').count() == 0); F("S.savedAt=0;S.start={};render()"); check('new Home Screen app offers to bring the log over', 'Paste your backup code' in i.text_content('.start')); i.click('.start [data-a=shhub]'); check('and opens the paste box', i.locator('#shIn').is_visible())
    x = page(ctx()); x.evaluate("S.savedAt=1;localStorage.setItem('h2f.first','1');render()"); check('not shown on other phones and computers', x.locator('.hsk').count() == 0)
    # ---- location
    x.evaluate("S.tab='ruck';render()"); x.wait_for_timeout(200); t = x.text_content('.locn'); check('Ruck & Run explains maps first', 'openrouteservice' in t and 'OPSEC' in t and 'stays on this phone' in t); x.evaluate("document.querySelector('[data-a=gplan]').click()"); x.wait_for_timeout(200); check('so does Plan a route', x.locator('.locn').is_visible()); x.click('[data-a=locok]'); x.evaluate("rmode='home';render()"); check('Got it puts it away for good', x.locator('.locn').count() == 0 and x.locator('.locd').count() == 1)
    x.evaluate("S.tab='unit';render()"); t = x.text_content('.uprv'); check('Unit lists everything that can leave the phone', all(k in t for k in ('Live squad', 'Coach Jolt', 'Maps', 'Reminders', 'the phone closes it')))
    for w in (320, 390, 1366):
        v = page(ctx(viewport={'width': w, 'height': 760}, user_agent=IPH)); bad = []
        v.evaluate("S.savedAt=1;localStorage.setItem('h2f.first','1')")
        for tb in ('today', 'ruck'):
            v.evaluate("t=>{S.tab=t;render()}", tb); v.wait_for_timeout(120)
            if v.evaluate("document.documentElement.scrollWidth>innerWidth"): bad.append(tb)
        check(f'{w}: fits {bad}', not bad)
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
