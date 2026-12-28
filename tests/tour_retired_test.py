"""The tour video is retired: no link to it anywhere, and its Orientation ribbon shows only for people who earned it. Server on :8765."""
import os, sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
check('no video folder to download', not os.path.exists('video'))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); E = pg.evaluate
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700)
    check('nothing offers a tour', 'tour' not in pg.inner_text('#welcome').lower() and E("!document.querySelector('[data-a=touropen],[data-wel=tour],#tourSheet')"))
    E("localStorage.setItem('h2f.tour','1')"); pg.reload(); pg.wait_for_timeout(700); E("S.tab='unit';render()")
    check('Unit has no App tour', 'app tour' not in pg.inner_text('#view').lower())
    check('Orientation is not offered', not E("RB_SHOW.some(r=>r.id==='vid')")); n = E("RB_SHOW.length")
    E("S.rb.aw.vid={d:'2026-12-01',n:1};S.rb.tally.vid=1;S.rb.seen.push('vid');save();render()"); pg.wait_for_timeout(200)
    check('people who earned it keep it', f'1 of {n + 1} earned' in pg.inner_text('#rbcase .rbhead'))
    check('and it survives a backup', E("(()=>{const c=cleanBackup(makeBackup());return c.rb.aw.vid.n===1&&c.rb.tally.vid===1})()"))
    check('no page errors', not errs)
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
