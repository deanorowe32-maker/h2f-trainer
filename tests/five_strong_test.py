"""Five Strong: weekly targets in the five H2F areas, streaks, celebration, squad opt-in, backup. Replaced ranks. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
# a Wednesday, so a week always has days before and after today
CLOCK = "2026-12-16T12:00:00"
SEED = """(weeks)=>{S.hist=[];S.sleep.log={};S.mind.log={};S.journal.entries=[];S.nut.meals=[];S.nut.wlog={};S.nut.g4g={};S.spirit.va=null;const wk=fvMon(today());
 weeks.forEach(([w,c])=>{const d=i=>fvAdd(wk,-7*w+i);for(let i=0;i<c[0];i++)S.hist.push({id:'h'+w+i,ts:vzDay(d(i)).setHours(9),t:'1',d:1,n:1});for(let i=0;i<c[1];i++)S.nut.wlog[d(i)]=2;for(let i=0;i<c[2];i++)S.sleep.log[d(i)]=4;for(let i=0;i<c[3];i++)S.mind.log[d(i)]={mood:0,g:['','','']};for(let i=0;i<c[4];i++)S.journal.entries.push({id:'j'+w+i,d:d(i),k:'spirit',t:'x'})});save()}"""
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); pg.clock.install(time=CLOCK)
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); E = pg.evaluate
    pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')")
    pg.goto('http://localhost:8765/'); pg.clock.run_for(1500)
    pg.add_style_tag(content='#rbSheet{display:none!important}')
    F = lambda: E("(()=>{const f=fvState();return [f.cnt.join(''),f.lit,f.full,f.streak,f.best,f.total]})()")
    check('new user: nothing lit', F() == ['00000', 0, False, 0, 0, 0])
    check('Today shows the card with all five areas', E("[...document.querySelectorAll('#fvcard .fvn')].map(x=>x.textContent).join()") == 'Body,Fuel,Sleep,Mind,Spirit')
    check('no ranks left anywhere', E("typeof RK==='undefined'&&typeof rkState==='undefined'&&!document.getElementById('rkSheet')&&S.rk===undefined"))
    check('header shows the week', '0/5' in E("document.getElementById('fxTele').textContent"))
    E(SEED, [[0, [3, 3, 2, 2, 1]], [1, [3, 3, 5, 2, 1]], [2, [3, 3, 5, 2, 1]], [4, [3, 3, 5, 2, 1]]])
    check('four lit; the open week does not break the streak', F() == ['33221', 4, False, 2, 2, 3])
    check('4-hour nights and a low mood still count: it rewards logging', E("fvState().cnt[2]") == 2 and E("fvState().cnt[3]") == 2)
    E("S.sleep.log[fvAdd(today(),3)]=8"); check('days in the future do not count', E("fvState().cnt[2]") == 2); E("delete S.sleep.log[fvAdd(today(),3)]")
    E(SEED, [[0, [1, 0, 0, 0, 0]], [2, [3, 3, 5, 2, 1]], [3, [3, 3, 5, 2, 1]], [4, [3, 3, 5, 2, 1]]])
    check('a missed week resets the streak, not the total', F()[3:] == [0, 3, 3])
    check('two workouts on one day are one day', E("(()=>{S.hist.push({id:'z',ts:S.hist[0].ts+3600e3,t:'1',d:1,n:1});return fvState().cnt[0]})()") == 1)
    # finishing the week: Wednesday means only 3 nights are possible, so make this a Sunday
    pg.clock.set_fixed_time("2026-12-20T18:00:00"); E(SEED, [[0, [3, 3, 5, 2, 0]], [1, [3, 3, 5, 2, 1]]]); E("S.tab='today';render()"); pg.clock.run_for(1200)
    check('says what is left and that it is the last day', 'Spirit, 1 reflection to go. Last day' in E("document.getElementById('fvcard').textContent") and 'streak on the line' in E("document.getElementById('fvcard').textContent"))
    check('no celebration yet', not E("!!document.querySelector('.fvcer')"))
    E("S.journal.entries.push({id:'jj',d:today(),k:'spirit',t:'x'});save();render()"); pg.clock.run_for(1200)
    check('closing the ring celebrates', E("!!document.querySelector('.fvcer')") and '2 weeks in a row' in E("document.querySelector('.fvcer').textContent"))
    check('it does not block taps', E("getComputedStyle(document.querySelector('.fvcer')).pointerEvents") == 'none')
    pg.clock.run_for(6000); check('it clears itself', not E("!!document.querySelector('.fvcer')"))
    E("render()"); pg.clock.run_for(1500); check('once a week only', not E("!!document.querySelector('.fvcer')") and E("S.fv.seen") == E("fvMon(today())"))
    # sheet and rows
    E("document.querySelector('#fvcard [data-a=fvopen]').click()"); pg.clock.run_for(500)
    t = pg.inner_text('#fvBody'); check('details: targets, 12 weeks, not an Army score', E("document.querySelectorAll('#fvBody .fvhist div').length") == 12 and 'not an Army score' in t and '5 nights logged' in t)
    E("document.querySelector('[data-a=closefv]').click()"); check('closes', E("document.getElementById('fvSheet').hidden"))
    for tab in ('train', 'nut', 'sleep', 'mind', 'spirit'):
        E("S.tab='today';render()"); E(f"document.querySelector('.fvrow[data-v={tab}]').click()"); check(f'row opens {tab}', E("S.tab") == tab)
    # squad, coach, backup
    check('not shared unless switched on', 'fv' not in E("sqMake()"))
    E("S.squad.inc.fv=1;S.squad.name='Test'"); m = E("sqClean(JSON.parse(sqCode().slice(7)))")
    check('shared when switched on, with no detail of which areas', m.get('fv') == {'n': 5, 's': 2} and any('5 of 5 areas this week, 2-week streak' in x for x in E("sqLines(sqClean(JSON.parse(sqCode().slice(7))))")))
    check('a rank from an older app is ignored', 'rk' not in E("sqClean({v:1,n:'A',d:today(),rk:{t:3,p:5}})"))
    check('backup keeps it', E("(()=>{const c=cleanBackup(makeBackup());return c.fv.seen===S.fv.seen&&c.squad.inc.fv===1})()"))
    check('page fits the screen', E("document.documentElement.scrollWidth") <= 390)
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
