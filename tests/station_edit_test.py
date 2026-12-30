"""Editing stations always works: my own, a training day and a program day, also right after a session has finished. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []; pg = b.new_context(viewport={'width': 390, 'height': 844}, has_touch=True, is_mobile=True).new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); E = pg.evaluate; W = lambda ms=250: pg.wait_for_timeout(ms)
    def edit(name, scope, A, get):
        n = E(get + ".length"); k = E(get + "[0].length"); pg.locator(f'{scope} [data-a={A[0]}]').first.tap(); W(); pg.fill('#pickQ', 'goblet squat'); W(100); pg.locator('#pickList [data-a=pick]').first.tap(); W(); a = E(get + "[0].length") == k + 1
        pg.locator(f'{scope} [data-a={A[2]}]').first.tap(); W(); c = E(get + "[0].length") == k; pg.locator(f'{scope} [data-a={A[1]}]').tap(); W(); d = E(get + ".length") == n + 1; pg.locator(f'{scope} [data-a={A[3]}]').last.tap(); W(); check(f'{name}: add, remove, add station, remove station', a and c and d and E(get + ".length") == n)
    Q = ('stpick', 'stadd', 'stclr', 'strmst'); done = "document.querySelector('[data-a=ststart]').click();ST.acc=1e9;stTick()"; shut = "document.querySelector('[data-a=stclose]').click()"
    E("S.day=0;S.types[0]='upper';S.fmt[0]='s';dyOn=true;S.tab='train';render()"); W(); pg.locator('#wkout [data-a=stopen]').first.tap(); W(); edit('training day', '#stBody', Q, 'S.dst[0].st')
    E(done); W(); check('finished screen offers Edit stations', 'Edit stations' in pg.text_content('#stBody [data-a=streset]')); E(shut); W()
    pg.locator('#wkout [data-a=stopen]').first.tap(); W(); check('Edit after a finished session opens the editor', pg.locator('#stBody [data-a=stpick]').count() > 1); edit('after finishing', '#stBody', Q, 'S.dst[0].st')
    E(done); W(); pg.locator('#stBody [data-a=streset]').tap(); W(); check('Edit stations takes one tap', pg.locator('#stBody [data-a=stpick]').count() > 1)
    E(done + ";" + shut); W(); E("plShow({m:'pick',k:'s'});document.querySelector('#plBody [data-a=plnow]').click()"); W(); check('a finished day does not block my own stations', E("stDay") is None and pg.locator('#stBody [data-a=stpick]').count() > 1); edit('my own', '#stBody', Q, 'S.stations.st')
    E("document.querySelector('[data-a=ststart]').click()"); W(); E(shut); W(); E("document.querySelector('#trLines [data-a=stopen]').click()"); W(); check('a running timer is never lost', E("ST.started&&ST.on") and pg.locator('#stClock').is_visible())
    pg.locator('#stBody [data-a=streset]').tap(); W(); check('stopping early asks twice', E("ST.started") and 'Tap again to stop' in pg.text_content('#stBody [data-a=streset]')); pg.locator('#stBody [data-a=streset]').tap(); W(); check('then opens the editor', pg.locator('#stBody [data-a=stpick]').count() > 1); E(shut)
    E("S.prog=prBlank('X',mkey(0));S.prog.w[0].d[0].st={mins:10,st:[['pu'],['bws']]};prOpen();prEd=0;prBody()"); W(); edit('program day', '#prStEd', ('prstpick', 'prstadds', 'prstrm', 'prstrms'), 'S.prog.w[0].d[0].st.st')
    E("prEd=null;stDay='p0.0';stBody();document.getElementById('stSheet').hidden=false"); E(done); W(); check('program session: Back to stations', 'Back to stations' in pg.text_content('#stBody [data-a=streset]')); pg.locator('#stBody [data-a=streset]').tap(); W(); check('and it can start again', pg.locator('#stBody [data-a=ststart]').is_visible())
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
