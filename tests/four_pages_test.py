"""Library opens on picture tiles, Test shows one tool at a time, Recovery is Find / Build / My week, Ruck & Run puts the map first. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(w, h):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block', geolocation={'latitude': 34.66, 'longitude': -98.4}, permissions=['geolocation']); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700)
        pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    pg = new(390, 844); E = pg.evaluate
    go = lambda t: (E("t=>{S.tab=t;render();scrollTo(0,0)}", t), pg.wait_for_timeout(500))
    # Library
    go('lib'); check('Library: a tile for every type, plus everything', E("document.querySelectorAll('.libtiles button').length") == E("Object.keys(CATS).length") + 1 and E("document.querySelectorAll('.libtiles img').length") == E("Object.keys(CATS).length"))
    check('Library: opens short', E("document.documentElement.scrollHeight") < 2200)
    check('Library: tile photos load', E("(async()=>{const a=[...document.querySelectorAll('.libtiles img')];a.forEach(i=>i.loading='eager');await Promise.all(a.map(i=>i.decode()));return a.every(i=>i.naturalWidth>0)})()"))
    pg.click('.libtiles [data-v=kettlebell]'); pg.wait_for_timeout(300)
    check('Library: a tile opens that type only', E("[...document.querySelectorAll('.librows .nm')].length") == E("Object.values(EX).filter(e=>e.cat==='kettlebell').length") and E("document.activeElement.dataset.v") == 'kettlebell')
    pg.click('.librows .nm >> nth=0'); pg.wait_for_timeout(400); check('Library: a row opens the steps', E("[...document.querySelectorAll('.sheet:not([hidden])')].length") == 1); E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true)")
    pg.fill('#libQ', 'plank'); pg.wait_for_timeout(200); n = E("document.querySelectorAll('.librows .nm').length"); pg.click('#libChips [data-v=all]'); pg.wait_for_timeout(200)
    check('Library: search works across all types', E("document.querySelectorAll('.librows .nm').length") >= max(n, 1)); pg.fill('#libQ', ''); pg.wait_for_timeout(200)
    check('Library: All lists every exercise', E("(()=>{let b,n=0;while((b=document.querySelector('#libList [data-a=lmore]'))&&n++<30)b.click();return document.querySelectorAll('.librows .nm').length===Object.keys(EX).length})()"))
    pg.click('#libChips [data-v=""]'); pg.wait_for_timeout(200); check('Library: Types goes back to the tiles', E("!!document.querySelector('.libtiles')"))
    # Test
    go('assess'); check('Test: eight tools, AFT open', E("[document.querySelectorAll('.tstiles button').length,document.querySelector('.tstiles [aria-pressed=true]').dataset.tsGo].join()") == '8,aft')
    for k, sel in (('cft', '#cftClock'), ('sg', '[data-a=sgnew]'), ('gt', '[data-a=gtnew]'), ('prog', '[data-a=asev]'), ('rm', '#rmW'), ('pc', '#pcMax'), ('run', '#runD'), ('aft', '#aftRes')):
        pg.click(f'[data-ts-go={k}]'); pg.wait_for_timeout(150)
        check(f'Test: {k} shows on its own', pg.locator(sel).first.is_visible() and E("new Set([...document.querySelectorAll('#view>.grp:not([hidden])')].map(g=>g.dataset.ts)).size") == 1)
    for t, v in (('age', '28'), ('mdl', '280'), ('hrp', '42'), ('sdc', '1:48'), ('plk', '2:50'), ('run', '16:10')): pg.fill(f'[data-f=aftf][data-t={t}]', v)
    pg.select_option('[data-f=aftf][data-t=sex]', 'm'); pg.wait_for_timeout(200); t = E("aftScore().t")
    E("document.querySelector('.aftring').scrollIntoView({block:'center'})"); pg.wait_for_timeout(1500); check('Test: the ring matches the score', pg.inner_text('.aftring b') == str(t) and abs(E("gySt('aft').sv*500") - t) < 6)
    pg.click('[data-ts-go=rm]'); pg.fill('#rmW', '225'); pg.fill('#rmR', '5'); pg.click('[data-ts-go=aft]'); pg.click('[data-ts-go=rm]')
    check('Test: entries stay when you switch', pg.input_value('#rmW') == '225' and E("document.querySelector('[data-ts-go=aft] small').textContent") == f'{t} points')
    E("S.tab='today';render();(b=>{b.dataset.a='cftpractice';document.getElementById('view').appendChild(b);b.click()})(document.createElement('button'))"); pg.wait_for_timeout(500); check('Test: links from other pages open the right tool', E("tsSel") == 'cft' and pg.locator('#cftClock').is_visible())
    # Recovery
    go('pt'); vis = lambda: E("[...document.querySelectorAll('[data-ptp]')].filter(x=>x.offsetHeight).map(x=>x.dataset.ptp).join()")
    check('Recovery: new people start at Find', vis() == 'find')
    pg.click('[data-pt-go=week]'); check('Recovery: the example week says so', vis() == 'week' and 'example week' in pg.inner_text('[data-ptp=week]'))
    pg.click('[data-pt-go=build]'); pg.select_option('#ptArea', 'ankle'); pg.click('[data-a=ptgen]'); pg.wait_for_timeout(500)
    check('Recovery: building opens My week, at the top, no longer an example', vis() == 'week' and E("scrollY") == 0 and 'example week' not in pg.inner_text('[data-ptp=week]') and 'ankle' in pg.inner_text('[data-ptp=week] h3').lower())
    E("ptView=''"); go('pt'); check('Recovery: people with a plan land on My week', vis() == 'week')
    # Ruck & Run
    go('ruck'); pg.wait_for_timeout(600); r = E("(()=>{const a=document.querySelector('#gMap').getBoundingClientRect(),b=document.querySelector('.rkstart').getBoundingClientRect(),n=document.getElementById('tabs').getBoundingClientRect();return [a.top<b.top,b.bottom<=n.top]})()")
    check(f'Ruck: map first, Start in reach without scrolling {r}', r == [True, True])
    lb = E("gpsS().lb"); pg.click('[data-glb="5"]'); check('Ruck: weight steps by 5', E("gpsS().lb") == lb + 5 and pg.input_value('#gLb') == str(lb + 5))
    pg.click('[data-glb="-5"]'); E("scrollTo(0,400)"); E("document.querySelector('[data-a=gplan]').click()"); pg.wait_for_timeout(500); check('Ruck: the planner opens at the top', E("scrollY") == 0)
    E("rmode='';render()")
    # small screens and computers
    for w, h in ((320, 640), (1366, 820)):
        d = new(w, h)
        for t in ('ruck', 'lib', 'assess', 'pt'):
            d.evaluate("t=>{S.tab=t;render()}", t); d.wait_for_timeout(250); check(f'{t} fits {w} wide', d.evaluate("document.documentElement.scrollWidth<=innerWidth"))
        small = d.evaluate("(()=>{const o=[];['ruck','lib','assess','pt'].forEach(t=>{S.tab=t;render();document.querySelectorAll('.tstiles b,.ptseg button,.libtiles b').forEach(e=>{if(e.offsetWidth&&e.scrollWidth>e.clientWidth+1)o.push(e.textContent)})});return o})()")
        check(f'no cut-off labels at {w} {small[:3]}', not small)
    d.evaluate("tsSel='aft';S.tab='assess';render()"); d.wait_for_timeout(200); check('Test on a computer: score sits beside the entries', d.evaluate("document.querySelector('#aftRes').getBoundingClientRect().left>=document.querySelector('[data-f=aftf][data-t=mdl]').getBoundingClientRect().right"))
    d.evaluate("S.tab='pt';render()"); d.wait_for_timeout(200); check('Recovery on a computer: all three together', d.evaluate("[...document.querySelectorAll('[data-ptp]')].every(x=>x.offsetHeight>100)"))
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
