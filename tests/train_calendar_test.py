"""Train calendar: a circuit, stations, a ruck and the 8-week program all sit on a date you pick, can be moved, and every change can be undone. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(w=390, h=844, at='2026-12-30T09:00:00', pre=''):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block', reduced_motion='reduce'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.clock.install(time=at)
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1');" + pre); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}')
        pg.evaluate("S.tab='train';S.day=2;render()"); pg.wait_for_timeout(150); return pg
    pg = new(); E = pg.evaluate; W = lambda ms=150: pg.wait_for_timeout(ms); C = lambda s: (any(x in s for x in ('plopen', 'caltoday', 'calview', '#view [data-a=calmo]', 'data-fold=wk', '#trLines', '#view .cald')) and E('dyOn')and E("dyOn=false;render()"), pg.click(s), W())
    lab = lambda k: E("k=>{const v=document.createElement('div');v.innerHTML=calHtml();const c=[...v.querySelectorAll('.cald')].find(x=>x.dataset.v===k||x.dataset.a==='day'&&prDate(S.week,+x.dataset.v)===k);return c?c.getAttribute('aria-label'):''}", k)
    add = lambda kind, k: (C('[data-a=plopen]'), C(f'#plBody [data-a=plkind][data-v={kind}]'), C(f'#plBody [data-a=plpick][data-v="{k}"]'))
    back = lambda: (E("Object.keys(PGS).forEach(i=>document.getElementById(i).hidden=true);render()"), W(250))
    secs = "(i=>{const g=s=>S.plan[i].filter(x=>(x.s||EX[x.id].sec)===s).map(x=>x.id).join();return [g('W'),g('M'),g('C')]})"
    # what you see first
    check('four weeks, Monday to Friday, today marked', pg.locator('#view .cald').count() == 20 and 'Wednesday, December 30' in pg.locator('#view .cald[aria-current=date]').get_attribute('aria-label'))
    n = pg.locator('#view button:visible,#view select:visible,#view input:visible').count() - 20; check(f'far fewer controls than before ({n}, was 61 without the days)', n < 25)
    check('one gold button in the first screen: Open workout', E("[...document.querySelectorAll('#view .btn:not(.ghost)')].filter(x=>x.offsetWidth).map(x=>x.textContent).join()") == 'Open workout')
    check('it is on the first screen', E("document.querySelector('.dayc [data-a=dytoday]').getBoundingClientRect().bottom") < 760)
    # a circuit for a day next week
    before = E(secs + "(2)"); add('c', '2027-01-06')
    check('circuit opens on the day you picked', E("S.week") == 1 and E("S.fmt.join('')") == 'nncnn' and 'Wed, Jan 6' in pg.inner_text('#ciBody .forday') and pg.locator('#ciBody .lpn').count() == len(before[1].split(',')))
    C('[data-a=cishuf]'); a = E(secs + "(2)"); check('random picks change the main exercises only', a[0] == before[0] and a[2] == before[2] and a[1] != before[1] and len(a[1].split(',')) == 6)
    pg.click('#ciBody [data-a=ciadd]'); pg.fill('#pickQ', 'burpee'); W(200); pg.locator('#pickList [data-a=pick]').first.click(); W(); x = E(secs + "(2)"); check('add goes to the end of the circuit', x[1].startswith(a[1] + ',') and x[0] == a[0])
    pg.locator('#ciBody [data-a=cirm]').first.click(); W(); y = E(secs + "(2)"); check('remove takes the right one', y[1] == x[1].split(',', 1)[1] and y[0] == a[0])
    C('#ciBody [data-a=cistep][data-k=rounds][data-v="1"]'); check('settings stay on that day', E("S.dcir[2].rounds") == 4 and '4 rounds' in pg.inner_text('#ciBody .lpc'))
    C('#ciSheet .pgback'); check('calendar marks it, this week is untouched', 'circuit' in lab('2027-01-06') and 'circuit' not in lab('2026-12-30') and E("wkData(0).fmt.join('')") == 'nnnnn' and E("wkData(0).plan[2].filter(x=>(x.s||EX[x.id].sec)==='M').map(x=>x.id).join()") == before[1])
    check('the day card starts the circuit', 'Circuit, 6 exercises' in pg.inner_text('.dayc') and pg.locator('.dayc [data-a=ciopen]').is_visible())
    # move it
    C('#view .cicard [data-a=cibuild]'); C('#ciBody [data-a=plmove]'); C('#plBody [data-a=plpick][data-v="2026-12-31"]')
    check('moved: exercises and settings go along', E("S.week") == 0 and E(secs + "(3)")[1] == y[1] and E("S.dcir[3].rounds") == 4 and 'Thu, Dec 31' in pg.inner_text('#ciBody .forday')); back()
    check('the old day is a normal day again', 'circuit' not in lab('2027-01-06') and 'circuit' in lab('2026-12-31'))
    C('[data-a=plundo]'); check('undo puts both days back', E("S.week") == 1 and E("S.day") == 2 and 'circuit' in lab('2027-01-06') and 'circuit' not in lab('2026-12-31') and E(secs + "(2)")[1] == y[1] and pg.locator('[data-a=plundo]').count() == 0)
    # do it now, then decide on a day
    C('#view [data-a=calmo][data-v="1"]'); C('[data-a=caltoday]'); check('Today comes back to today', E("S.week===0&&S.day===2")); C('[data-a=plopen]'); C('#plBody [data-v=c]'); C('#plBody [data-a=plnow]'); C('#ciBody [data-a=cishuf]'); q = E("S.circuit.ids.join()")
    check('without a day it leaves the plan alone', 'Not on your calendar' in pg.inner_text('#ciBody .forday') and E(secs + "(2)") == before); C('#ciBody [data-a=plmove]'); C('#plBody [data-a=plpick][data-v="2027-01-01"]'); check('and can be put on a day later', E("S.fmt[4]") == 'c' and E(secs + "(4)")[1] == q); back()
    # stations on a running day
    E("S.day=3;render()"); keep = E("JSON.stringify(S.plan[3])"); add('s', '2026-12-31'); check('stations on any kind of day, at least three', E("S.fmt[3]") == 's' and E("stN()") >= 3 and 'Thu, Dec 31' in pg.inner_text('#stBody .forday') and E("JSON.stringify(S.plan[3])") == keep)
    C('#stBody [data-a=stshuf]'); st = E("JSON.stringify(S.dst[3].st)"); C('#stBody [data-a=plmove]'); C('#plBody [data-a=plpick][data-v="2027-01-12"]'); check('stations move with everything in them', E("S.week") == 2 and E("JSON.stringify(S.dst[1].st)") == st and E("wkData(0).fmt[3]") == 'n'); back()
    check('day card starts the stations', pg.locator('.dayc [data-a=stopen]').is_visible() and 'stations' in lab('2027-01-12'))
    # a running timer is never replaced by planning another day
    E("CI.started=false;ciBd=null;S.circuit=ciQClean({ids:['pu','gsq']});ciBuild();document.getElementById('ciSheet').hidden=false"); C('#ciBody [data-a=ciopen]'); back(); add('c', '2027-01-14'); check('planning while a circuit runs keeps it running', E("CI.started&&!CI.done&&CI.n===2&&CI.ctx===null&&document.getElementById('ciSheet').hidden") and E("S.fmt[3]") == 'c' and 'Circuit running' in pg.inner_text('#trLines')); E("CI.started=false;CI.on=false")
    # ruck
    E("calHome();dyOn=false;render()"); C('[data-a=plopen]'); C('#plBody [data-v=r]'); check('days that are over cannot be picked', pg.locator('#plBody .cald:disabled').count() == 2); C('#plBody [data-a=calmo][data-v="1"]'); check('later weeks in the picker', 'Jan 25' in pg.inner_text('#plBody .calt')); C('#plBody [data-a=calmo][data-v="-1"]'); C('#plBody [data-v="2026-12-30"]')
    check('ruck lands on the day, ready to set', E("!!S.rrg['2026-12-30']") and pg.locator('#view .rred').is_visible() and 'ruck or run' in lab('2026-12-30')); C('[data-a=plundo]'); check('undo removes it', not E("S.rrg['2026-12-30']"))
    # change and copy a day
    C('[data-a=plday]'); C('#plBody [data-a=type][data-v=stretch]'); check('new focus, sheet stays open', E("S.types[2]") == 'stretch' and pg.locator('#plBody').is_visible() and pg.locator('#plBody [data-a=type][data-v=stretch]').get_attribute('aria-pressed') == 'true'); C('#plBody [data-a=plclose]'); C('[data-a=plundo]'); check('undo brings the old exercises back', E(secs + "(2)") == before and E("S.types[2]") == 'upper')
    E("S.plan[2][3].done=true;S.plan[2][3].w='135'"); C('[data-a=plday]'); C('[data-a=plcopy]'); C('#plBody [data-v="2027-01-05"]'); check('copy a day, not the ticks', E(secs + "(1)") == before and E("S.types[1]") == 'upper' and E("S.plan[1][3].w") == '135' and not E("S.plan[1].some(x=>x.done)")); C('[data-a=plundo]'); check('undo the copy', E("S.week") == 0 and E("wkData(1).types[1]") == 'aerobic')
    C('.fold[data-fold=wk] summary'); E("S.plan[0][0].rx='9×9'"); C('[data-a=genweek]'); C('[data-a=plundo]'); check('rebuild whole week can be undone', E("S.plan[0][0].rx") == '9×9')
    # the 8-week program is a band on the calendar
    E("S.prog=prBlank('Spring PT',mkey(1));S.prog.w.forEach(w=>w.d.forEach((d,i)=>{d.r=[{p:'M',id:'bsq',rx:'3×5',rs:''}];if(i===1)d.ci=ciQClean({ids:['pu','gsq']});if(i===3)d.rr={k:'ruck',m:4828,lb:35,s:0}}));render()"); W()
    check('a program you are only building stays off the calendar', pg.locator('#view .pg').count() == 0 and 'not on your calendar' in pg.inner_text('#trLines')); E("S.progLoaded=true;prMark();save();render()"); W()
    wk = lambda: E("[...document.querySelectorAll('#view .calr:not(.calg) .calw')].map(x=>x.textContent).join()")
    check('weeks 1 to 3 on this page ' + wk(), wk() == ',W1,W2,W3' and 'program week 1' in lab('2027-01-04') and 'circuit' in lab('2027-01-05') and 'ruck or run' in lab('2027-01-07'))
    C('#view [data-a=calmo][data-v="1"]'); check('4 to 7 on the next', wk() == 'W4,W5,W6,W7'); C('#view .cald[data-v="2027-02-02"]'); check('tap a day in week 5', E("S.week") == 5 and 'Program, week 5 of 8' in pg.inner_text('.dayc') and 'week 5 of 8' in pg.inner_text('#wkout').lower()); C('[data-a=dyback]'); check('and back on the same page', wk() == 'W4,W5,W6,W7')
    E("calHome();dyOn=false;render()"); E("prSetStart(mkey(0))"); W(); check('new start date moves the band', wk() == 'W1,W2,W3,W4'); C('#trLines [data-a=propen]'); check('one tap to the program', pg.locator('#prBody').is_visible()); back()
    # week view, remembered
    C('[data-a=calview]'); check('one week view', pg.locator('#view .cald').count() == 5); C('#view [data-a=wk][data-v="1"]'); check('arrows go by week', E("S.week") == 1 and pg.locator('#view .cald').count() == 5); E("save()"); pg.reload(); pg.wait_for_timeout(800); E("S.tab='train';render()"); check('view is remembered', pg.locator('#view .cald').count() == 5)
    # old marks on other days do not come alive
    o = new(); o.evaluate("S.types=['lower','aerobic','upper','anaerobic','stretch'];S.fmt=['c','s','s','c','n'];delete S.anyFmt;save()"); o.reload(); o.wait_for_timeout(800); check('update: only real circuit days stay', o.evaluate("S.fmt.join('')") == 'cnsnn'); o.evaluate("S.fmt[1]='c';save()"); o.reload(); o.wait_for_timeout(800); check('and new ones are kept', o.evaluate("S.fmt[1]") == 'c')
    # weekend, small and large screens
    z = new(at='2027-01-02T09:00:00'); check('Saturday shows the coming weeks', 'Jan 4' in z.inner_text('.calt') and z.locator('#view .cald.out').count() == 0)
    for w, h in ((320, 640), (390, 844), (768, 1024), (1366, 820)):
        s = new(w, h); s.evaluate("S.prog=prBlank('Spring PT',mkey(0));S.prog.w.forEach(w=>w.d.forEach((d,i)=>{d.r=[{p:'M',id:'bsq',rx:'3×5',rs:''}];d.ci=ciQClean({ids:['pu','gsq']});d.rr={k:'ruck',m:4828,lb:35,s:0}}));S.progLoaded=true;prMark();S.rem.st=mkey(0);render()"); s.wait_for_timeout(200)
        bad = s.evaluate("[...document.querySelectorAll('#view .cald')].filter(c=>[...c.children].some(x=>x.getBoundingClientRect().right>c.getBoundingClientRect().right+.5)).map(c=>c.textContent.trim()).slice(0,4)")
        tiny = s.evaluate("[...document.querySelectorAll('#view .cal button,#view .dayc button,#trLines button')].filter(x=>x.offsetWidth&&(x.getBoundingClientRect().height<43.5||x.getBoundingClientRect().width<43.5)).map(x=>x.textContent+' '+Math.round(x.getBoundingClientRect().width)+'x'+Math.round(x.getBoundingClientRect().height)).slice(0,4)")
        check(f'{w}: fits, nothing spills, big enough {bad} {tiny}', not s.evaluate("document.documentElement.scrollWidth>innerWidth") and not bad and not tiny); s.close()
    check(f'no page errors {errs[:2]}', not errs); b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
