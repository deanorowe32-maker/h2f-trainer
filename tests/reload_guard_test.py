"""Two copies of the app open at once: a save in one reloads the other once, but they can never reload each other
in a loop. A second change within 30 s shows a Refresh bar instead, and that copy stops saving."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 390, 'height': 844})
    navs = []
    a = ctx.new_page(); errs = []; a.on('pageerror', lambda e: errs.append(str(e)))
    a.goto('http://localhost:8765/'); a.wait_for_timeout(400)
    a.evaluate("localStorage.clear();sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.access',CODE_HASH);localStorage.setItem('h2f.tour','1')"); a.reload(); a.wait_for_timeout(1200)
    c = ctx.new_page(); c.on('pageerror', lambda e: errs.append(str(e)))
    # count every page load of either copy (reloads may be answered by the service worker, so watch navigations)
    for pg in (a, c): pg.on('framenavigated', lambda f, pg=pg: navs.append(pg) if f == pg.main_frame else None)
    n_open = len(navs)
    c.goto('http://localhost:8765/'); c.wait_for_timeout(4000)
    check('opening a second copy does not start a reload loop', len(navs) - n_open <= 3)
    a.wait_for_timeout(31000)
    n0 = len(navs)
    a.evaluate("S.sleep.log[today()]=7;save()"); c.wait_for_timeout(1500)
    check('first change reloads the other copy once', len(navs) == n0 + 1)
    n1 = len(navs)
    a.evaluate("S.sleep.log[today()]=7.5;save()"); c.wait_for_timeout(1200)
    check('second change within 30 s does not reload again', len(navs) == n1)
    check('Refresh bar shown instead', c.evaluate("!!document.getElementById('staleBar')"))
    check('that copy stops saving', c.evaluate("STALE===true"))
    a.evaluate("for(let i=0;i<5;i++){S.sleep.log[today()]=6+i/2;save()}"); c.wait_for_timeout(1500)
    check('no reload storm', len(navs) == n1)
    c.click('#staleBar [data-a=updgo]'); c.wait_for_timeout(1200)
    check('Refresh reloads into a normal copy', c.evaluate("STALE===false") and not c.evaluate("!!document.getElementById('staleBar')"))
    check('no page errors ' + '; '.join(errs), not errs)
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
