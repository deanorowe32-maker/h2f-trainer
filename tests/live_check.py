"""After a ship: waits for h2ftrainer.com to serve this version, then opens it like a phone and walks every screen.
Turns usage counts off in its own browser first, so it never shows up as a visitor."""
import os, re, sys, time, urllib.request
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SITE = 'https://h2ftrainer.com'
want = re.search(r"const V='([^']+)'", open(os.path.join(ROOT, 'sw.js')).read()).group(1)
UA = {'User-Agent': 'H2FTrainer-live-check'}
got = ''
for i in range(30):
    try: got = re.search(r"const V='([^']+)'", urllib.request.urlopen(urllib.request.Request(f'{SITE}/sw.js?t={time.time()}', headers=UA), timeout=20).read().decode()).group(1)
    except Exception as e: got = str(e)
    if got == want: break
    time.sleep(20)
else: sys.exit(f'FAIL the live site did not switch to {want}. It says: {got}')
print('PASS live site serves', want)
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.add_init_script("try{localStorage.setItem('h2f.usage','off');localStorage.setItem('h2f.tour','1');sessionStorage.setItem('h2f.boot','1')}catch(e){}")
    pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.goto(SITE); pg.wait_for_timeout(2500)
    if not pg.locator('#gateCode').is_visible(): errs.append('the access-code screen did not show')
    pg.evaluate("localStorage.setItem('h2f.access',CODE_HASH)"); pg.reload(); pg.wait_for_timeout(2500)
    for t in ['today', 'coach', 'train', 'ruck', 'pt', 'assess', 'lib', 'fm', 'nut', 'sleep', 'mind', 'spirit', 'creator', 'unit']:
        pg.evaluate("t=>{S.tab=t;render()}", t); pg.wait_for_timeout(150)
        if len(pg.evaluate("document.getElementById('view').textContent.trim()")) < 20: errs.append(f'{t} is blank')
    b.close()
for f in ('/tests/gate_test.py', '/supabase/check.sql', '/tools/gate.mjs'):
    try: urllib.request.urlopen(urllib.request.Request(SITE + f, headers=UA), timeout=20); errs.append(f + ' is public')
    except urllib.error.HTTPError as e:
        if e.code != 404: errs.append(f'{f} answered {e.code}')
for e in errs: print('FAIL', e)
print('RESULT ' + ('OK' if not errs else 'FAIL')); sys.exit(1 if errs else 0)
