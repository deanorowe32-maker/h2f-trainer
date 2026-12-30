"""Circuit, Stations, Integrator program and Remedial PT each have a page, an address and a layout of their own; computers get a side menu. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(w, h):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1');localStorage.setItem('h2f.fold','{\"more\":true,\"wk\":true,\"hist\":true,\"remw\":true,\"remm\":true}')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700)
        pg.evaluate("S.tab='train';S.types[0]='lower';S.day=0;render()"); pg.wait_for_timeout(300); return pg
    pg = new(390, 844); E = pg.evaluate
    top = lambda: E("(r=>{const e=document.elementFromPoint(innerWidth/2,innerHeight/2);return !!e.closest('.sheet.page')})()")
    pg.click('[data-a=plopen]'); check('one Add button lists every way to train', E("[...document.querySelectorAll('#plBody .pllist b')].map(x=>x.textContent).join()") == 'Circuit,Stations,Ruck or run,8-week program,Remedial PT'); pg.click('[data-a=plclose]')
    def go(a, q=None):
        q = q or pg; q.click('[data-a=plopen]'); q.click('#plBody [data-a=plkind][data-v=%s]' % {'cibuild': 'c', 'stopen': 's', 'propen': 'p', 'remopen': 'm'}[a])
        if a in ('cibuild', 'stopen'): q.click('#plBody [data-a=plnow]')
    for a, h in (('cibuild', 'circuit'), ('stopen', 'stations'), ('propen', 'program'), ('remopen', 'remedial')):
        go(a); pg.wait_for_timeout(700)
        r = E("(p=>{const x=p.getBoundingClientRect();return [x.left,x.top,x.width===innerWidth,x.height===innerHeight,p.scrollWidth<=innerWidth]})(document.querySelector('.sheet.page:not([hidden]) .panel'))")
        check(f'{h}: full page with its own address', pg.url.endswith('#' + h) and r == [0, 0, True, True, True] and top())
        small = E("[...document.querySelectorAll('.sheet.page:not([hidden]) button,.sheet.page:not([hidden]) summary')].filter(x=>x.offsetWidth&&(x.getBoundingClientRect().height<43.5)).map(x=>x.textContent.slice(0,20)+' '+Math.round(x.getBoundingClientRect().height))")
        check(f'{h}: icons are icon size', E("[...document.querySelectorAll('.sheet.page:not([hidden]) svg.ico,.trlines svg.ico,.cal svg.ico,.wktools svg.ico')].every(x=>x.getBoundingClientRect().width<=28)"))
        check(f'{h}: buttons big enough {small[:3]}', not small)
        pg.go_back(); pg.wait_for_timeout(400); check(f'{h}: Back returns to Train', E("!pgOpen()&&S.tab") == 'train' and pg.url.endswith('#train'))
        go(a); pg.wait_for_timeout(250); pg.click('.sheet.page:not([hidden]) .pgback'); pg.wait_for_timeout(300)
        check(f'{h}: the Train button closes it', E("!pgOpen()") and pg.url.endswith('#train'))
    # circuit: a loop
    E("S.circuit=ciQClean({ids:['pu','gsq','kbs','plank'],work:40,rest:20,rounds:2,rrest:60,mode:'t'});render()"); go('cibuild'); pg.wait_for_timeout(300)
    check('loop has one stop per exercise', E("document.querySelectorAll('#ciBody .lpn').length") == 4 and '8:20' in pg.inner_text('#ciBody .lpc'))
    pg.click('#ciBody [data-a=cistep][data-k=rounds][data-v="1"]'); pg.wait_for_timeout(150)
    check('plus adds a round, the time follows, the button keeps focus', E("S.circuit.rounds") == 3 and '13:00' in pg.inner_text('#ciBody .lpc') and E("document.activeElement.dataset.k") == 'rounds')
    for _ in range(3): pg.click('#ciBody [data-a=cistep][data-k=rounds][data-v="-1"]')
    check('never below one round', E("S.circuit.rounds") == 1)
    pg.click('#ciBody [data-a=ciopen]'); pg.wait_for_timeout(200); E("CI.idx=2;CI.acc=0;CI.start=Date.now();ciBody()")
    check('running: the current stop is lit, earlier ones done', E("[...document.querySelectorAll('#ciBody .lpn')].map(x=>x.classList[1]||'').join()") == 'done,on,,')
    pg.click('#ciSheet .pgback'); pg.wait_for_timeout(250); check('leaving keeps it running, and Train says so', E("CI.started&&!CI.done") and 'Circuit running' in pg.inner_text('#trLines'))
    E("CI.started=false;CI.on=false;render()")
    # stations: a floor plan
    go('stopen'); pg.wait_for_timeout(300)
    check('stations in order, one card each', E("document.querySelectorAll('#stBody .stflow li').length===stN()&&document.querySelectorAll('#stBody section.stcard').length===stN()"))
    rows = E("[...document.querySelectorAll('.strot tbody tr')].map(r=>[...r.cells].slice(1).map(c=>+c.textContent))"); n = len(rows)
    check('who goes where: every group visits every station, never two at one', all(sorted(r) == list(range(1, n + 1)) for r in rows) and all(sorted(c) == list(range(1, n + 1)) for c in zip(*rows)))
    pg.click('#stBody [data-a=ststep][data-v="1"]'); pg.wait_for_timeout(100); check('minutes step up', E("stCfg().mins") == 11 and f'{11*n} min' in pg.inner_text('#stBody [data-a=ststart]').lower())
    pg.click('#stBody [data-a=ststart]'); pg.wait_for_timeout(200); check('running shows the current station', E("document.querySelector('#stBody .stflow .on b').textContent") == '1')
    E("ST.on=false;ST.started=false;pgClose()"); pg.wait_for_timeout(200)
    # program: eight weeks
    go('propen'); pg.wait_for_timeout(250); check('no program yet: Soldier or leader', E("[...document.querySelectorAll('.prpick small')].map(x=>x.textContent).join()") == 'Soldiers,Leaders and integrators')
    pg.click('.prpick [data-a=prnew]'); pg.wait_for_timeout(250); pg.click(f'#prBody [data-a=prstart][data-v="{E("mkey(0)")}"]'); pg.click('#prBody [data-a=prstartok]'); pg.wait_for_timeout(250)
    check('8-week line, 5 days, this week marked', E("document.querySelectorAll('.prtl button').length===8&&document.querySelectorAll('.prd').length===5&&document.querySelectorAll('.prtl .now').length===1"))
    pg.click('.prtl [data-v="3"]'); pg.click('#prBody [data-a=prdl]'); pg.wait_for_timeout(150); check('deload shows on the line', 'Deload' in pg.inner_text('.prtl [data-v="3"]'))
    E("pgClose()"); pg.wait_for_timeout(200)
    # remedial: the climb
    go('remopen'); pg.wait_for_timeout(250); pg.click('.remclimb button >> nth=8'); pg.wait_for_timeout(200)
    check('tap a bar to open that week', 'Week 9 of 12' in pg.inner_text('#ciBody') and E("document.querySelectorAll('.remc').length") == 5 and E("document.querySelectorAll('.remc .remt svg path,.remc .remt svg circle').length") >= 5)
    E("pgClose()")
    # computer
    d = new(1366, 820)
    r = d.evaluate("(a=>[a.left,a.width,a.height===innerHeight])(document.getElementById('tabs').getBoundingClientRect())"); check(f'computer: side menu {r}', r == [0, 104, True])
    check('computer: two columns, nothing sideways', d.evaluate("getComputedStyle(document.getElementById('view')).columnCount") == '2' and d.evaluate("document.documentElement.scrollWidth<=innerWidth"))
    go('cibuild', d); d.wait_for_timeout(300); check('computer: the menu stays beside a page', d.evaluate("document.querySelector('#ciSheet').getBoundingClientRect().left") == 104)
    d.click('#tabs button >> nth=3'); d.wait_for_timeout(500); check('computer: the menu leaves the page', d.evaluate("!pgOpen()&&S.tab") == 'sleep' and d.url.endswith('#sleep'))
    for t in ['today', 'coach', 'train', 'ruck', 'pt', 'assess', 'lib', 'fm', 'nut', 'sleep', 'mind', 'spirit', 'creator', 'unit']:
        d.evaluate("t=>{S.tab=t;render()}", t); d.wait_for_timeout(120)
        if not d.evaluate("document.documentElement.scrollWidth<=innerWidth"): check(f'computer: {t} fits', False)
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
