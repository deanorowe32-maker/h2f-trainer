"""Phone memory guard. On 2026-12-30 the exercise list (411 rows, an endless shine on each button) crashed Safari on iPhone. No screen
or list may hold that many rows or endless animations again. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []; pg = b.new_context(viewport={'width': 393, 'height': 852}, device_scale_factor=3, has_touch=True, is_mobile=True).new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1');localStorage.setItem('h2f.fold','{\"more\":true,\"wk\":true,\"hist\":true}')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); E = pg.evaluate
    M = "[document.getAnimations().filter(a=>a.effect&&a.effect.getTiming().iterations===Infinity).length,document.querySelectorAll('*').length]"
    def m(name, js):
        E(js); pg.wait_for_timeout(350); a, n = E(M); check(f'{name}: {a} endless animations, {n} elements', a <= 45 and n <= 2600)
    X = "document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);"
    m('a workout day', X + "dyOn=true;S.tab='train';render()"); E('dyOn=false')
    for t in ('today', 'train', 'ruck', 'lib', 'assess', 'pt', 'sleep', 'nut', 'mind', 'spirit', 'unit'): m(t, X + f"S.tab='{t}';render()")
    m('Library, everything', "S.tab='lib';libC='all';render()"); check('40 rows first', pg.locator('.librows .item').count() == 40)
    m('+ Add on Train', X + "dyOn=true;S.tab='train';S.day=1;S.types[1]='upper';S.fmt[1]='s';render();openPick('train','M')")
    m('station exercise list', X + "document.querySelector('#wkout [data-a=stopen]').click();document.querySelector('#stBody [data-a=stpick]').click()"); check('no shine in the list', E("document.getAnimations().filter(a=>a.effect.target&&a.effect.target.closest&&a.effect.target.closest('#pickList')).length") == 0)
    pg.locator('#pickList [data-a=lmore]').tap(); pg.wait_for_timeout(200); check('Show more adds 40', pg.locator('#pickList .item').count() == 80); pg.fill('#pickQ', 'rope climb'); pg.wait_for_timeout(200); check('search looks through all of them', 0 < pg.locator('#pickList .item').count() < 40 and pg.locator('.lmore').count() == 0)
    n = E("S.dst[1].st[0].length"); pg.locator('#pickList [data-a=pick]').first.tap(); pg.wait_for_timeout(200); check('and the pick lands in the station', E("S.dst[1].st[0].length") == n + 1 and E("S.dst[1].st[0].at(-1)").startswith('rc_'))
    m('circuit list', X + "document.getElementById('ciSheet').hidden=false;CI.started=false;ciBuild();document.querySelector('[data-a=ciadd]').click()"); m('program list', X + "S.prog=prBlank('X',mkey(0));prOpen();prEd=0;prBody();document.querySelector('#prBody [data-a=pradd]').click()")
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
