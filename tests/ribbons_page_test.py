"""Unit is short, and ribbons have their own page: one area at a time, every ribbon reachable, Back returns to where you were. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    for w, h in ((390, 844), (320, 640), (1366, 820)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); E = pg.evaluate
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='.fx-wait{opacity:1!important}')
        E("S.tab='unit';render()"); pg.wait_for_timeout(500)
        if w == 390: check(f"Unit is short ({E('document.documentElement.scrollHeight/innerHeight'):.1f} screens)", E("document.documentElement.scrollHeight/innerHeight") < 2.4)
        check(f'{w} Unit keeps every button', E("['sqopen','rbcase','bkopen','rmdopen','hsopen','shareapp','fbopen','touropen','about','usetog'].every(a=>{const e=document.querySelector('#view [data-a='+a+']');return e&&e.offsetHeight>=30})"))
        check(f'{w} Unit fits', E("document.documentElement.scrollWidth<=innerWidth"))
        check(f'{w} new people see how many there are', '109 to earn' in pg.inner_text('.rbgo'))
        pg.click('.rbgo'); pg.wait_for_timeout(500); check(f'{w} opens its own page', pg.locator('#rbPage').is_visible() and E("location.hash") == '#ribbons' and '109 ribbons to earn' in pg.inner_text('#rbPage'))
        seen = set()
        for a in E("RB_AREAS.map(x=>x[0])"):
            pg.click(f'[data-rb-area="{a}"]'); ids = E("[...document.querySelectorAll('.rbareas~.rbnear .rbrow')].map(x=>x.dataset.v)"); seen |= set(ids)
            if set(ids) != set(E("a=>RB.filter(r=>r.area===a).map(r=>r.id)", a)): check(f'{w} {a} lists its ribbons', False)
        check(f'{w} all 109 are reachable', len(seen) == 109)
        check(f'{w} page fits', E("(()=>{const p=document.querySelector('#rbPage .panel');return p.scrollWidth<=p.clientWidth+1&&![...document.querySelectorAll('.rbareas b')].some(e=>e.scrollWidth>e.clientWidth+1)})()"))
        pg.locator('.rbareas~.rbnear .rbrow').first.click(); pg.wait_for_timeout(400); check(f'{w} a ribbon opens on top', pg.locator('#rbSheet').is_visible() and E("!!document.elementFromPoint(innerWidth/2,innerHeight-60).closest('#rbSheet')||!!document.elementFromPoint(innerWidth/2,innerHeight/2).closest('#rbSheet')"))
        pg.keyboard.press('Escape'); pg.wait_for_timeout(400); check(f'{w} Escape closes the ribbon, not the page', E("document.getElementById('rbSheet').hidden") and pg.locator('#rbPage').is_visible())
        pg.go_back(); pg.wait_for_timeout(500); check(f'{w} Back returns to Unit', E("document.getElementById('rbPage').hidden") and E("S.tab") == 'unit' and E("location.hash") == '#unit')
    # a ribbon earned while the page is open shows on the card afterwards
    E("rbPageShow()"); pg.wait_for_timeout(300); E("S.rb.aw[RB_SHOW[3].id]={d:today(),n:1}"); pg.click('#rbPage .pgback'); pg.wait_for_timeout(500); check('the card is up to date when you come back', 'of 109' in pg.inner_text('.rbgo') and '0 of' not in pg.inner_text('.rbgo'))
    # earned, and opened from another page
    E("S.rb=rbClean(null);['ff','wf'].forEach(()=>0);RB_SHOW.slice(0,7).forEach((r,i)=>S.rb.aw[r.id]={d:'2026-12-0'+(i+1),n:1});S.rb.q=[];render()"); check('the card shows the newest six', E("document.querySelectorAll('.rbgor svg').length") == 6 and '7 of 109' in pg.inner_text('.rbgo'))
    E("S.tab='today';render();S.rb.q=[RB_SHOW[0].id];rbShow()"); pg.wait_for_timeout(300); pg.click('#rbSheet [data-a=rbcase]'); pg.wait_for_timeout(400); check('See all ribbons opens the page', pg.locator('#rbPage').is_visible() and E("document.querySelectorAll('#rbPage .rbr').length") == 7)
    pg.click('#rbPage .pgback'); pg.wait_for_timeout(400); check('Back button goes to where you were', E("S.tab") == 'today' and E("document.getElementById('rbPage').hidden"))
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
