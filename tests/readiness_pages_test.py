"""Sleep, Fuel, Mind and Spirit are split into short steps; nothing is lost, support is always one tap away, and Fuel is about today. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
VIS = "[...document.querySelectorAll('#view>.grp:not([hidden]) h3')].map(x=>x.textContent.trim())"
WANT = {
 ('sleep', 'tonight'): ['Go to bed at', 'Wind-down breathing', "Tonight's checklist"], ('sleep', 'log'): ['Log a night'], ('sleep', 'trends'): ['Sleep chart', 'Weekly averages', 'How to improve'],
 ('nut', 'today'): ['Your plate today', 'Plate check', 'Water today'], ('nut', 'log'): ['Meal log', 'Totals'], ('nut', 'ideas'): ['Meal ideas', 'Food recommendations'], ('nut', 'targets'): ['Daily protein range', 'Calorie and macro targets', 'This week', 'How to improve'],
 ('mind', 'check'): ['How are you today?', 'Three good things from today', 'Mood and sleep, last 14 days'], ('mind', 'tools'): ['Reset with breathing'], ('mind', 'journal'): ['My mind journal'], ('mind', 'support'): ['Talk to someone'],
 ('spirit', 'values'): ['My purpose', 'My top three values', 'Live a value this week'], ('spirit', 'journal'): ['My spiritual journal'], ('spirit', 'huddle'): ['Leader huddle'], ('spirit', 'support'): ['Support']}
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(w=390, h=844, at=None):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        if at: pg.clock.install(time=at)
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    for w, h in ((390, 844), (320, 640), (1366, 820)):
        pg = new(w, h); E = pg.evaluate
        for (t, k), want in WANT.items():
            E("t=>{S.tab=t;render()}", t); pg.click(f'.rdseg [data-rd-go={k}]'); pg.wait_for_timeout(120)
            got = E(VIS); ok = len(got) == len(want) and all(g.startswith(x) for g, x in zip(got, want))
            check(f'{w} {t}/{k}: the right cards{"" if ok else " " + str(got)}', ok)
            if E("document.documentElement.scrollWidth>innerWidth") or E("[...document.querySelectorAll('.rdseg button')].some(e=>e.scrollWidth>e.clientWidth+1||e.offsetHeight<44)"): check(f'{w} {t}/{k}: fits, buttons big enough', False)
            if t in ('mind', 'spirit'): check(f'{w} {t}/{k}: support in reach', pg.locator('.rdhelp').is_visible() or k == 'support')
        miss = E("['sleep','nut','mind','spirit'].flatMap(t=>{S.tab=t;render();return [...document.querySelectorAll('#view>.grp')].filter(g=>!g.dataset.rd||!RD[t].seg.some(s=>s[0]===g.dataset.rd)).map(g=>t+':'+g.textContent.slice(0,20))})")
        check(f'{w}: no card is unreachable {miss}', not miss)
    pg = new(); E = pg.evaluate
    # nothing typed is lost
    E("S.tab='nut';rdSel.nut='log';render()"); pg.fill('#nu_t', 'Chicken and rice'); pg.click('.rdseg [data-rd-go=targets]'); pg.click('.rdseg [data-rd-go=log]'); check('typing stays when you switch steps', pg.input_value('#nu_t') == 'Chicken and rice')
    # tools
    E("S.tab='mind';rdSel.mind='tools';render()")
    for k, h in (('gr', 'Ground yourself'), ('prep', 'AFT mental prep'), ('th', 'When a thought'), ('br', 'Reset with')): pg.click(f'[data-rd-tool={k}]'); pg.wait_for_timeout(80); got = E(VIS); check(f'tool {k} opens alone', len(got) == 1 and got[0].startswith(h))
    pg.click('#brBtn'); pg.wait_for_timeout(150); on = E("!!brT"); pg.click('[data-rd-tool=gr]'); check('leaving the breathing card stops it', on and not E("!!brT"))
    # support
    pg.click('.rdhelp'); pg.wait_for_timeout(150); check('Need to talk opens every number', '844-702-5495' in pg.inner_text('#view') and '800-342-9647' in pg.inner_text('#view') and E("scrollY") == 0)
    pg.click('.rdseg [data-rd-go=check]'); pg.click('[data-a=mood][data-v="0"]'); pg.wait_for_timeout(200); check('a low mood shows the numbers right there', '844-702-5495' in pg.inner_text('#view') and E(VIS)[1] == 'Talk to someone')
    # links land on the right step
    E("S.sleep.log={};S.tab='today';render()"); E("document.querySelector('.tdgrid [data-a=tdgo][data-v=sleep]').click()"); pg.wait_for_timeout(200); check('Log sleep opens the form', pg.locator('#sl_h').is_visible())
    E("S.tab='today';render();document.querySelector('.tdgrid [data-a=tdgo][data-v=nut]').click()"); pg.wait_for_timeout(200); check('Log a meal opens the form', pg.locator('#nu_t').is_visible())
    E("S.sleep.log[slKey(2)]=6;rdSel.sleep='trends';S.tab='sleep';render();document.querySelector('[data-a=sldsel]').dispatchEvent(new MouseEvent('click',{bubbles:true}))"); pg.wait_for_timeout(200); check('tapping a bar opens that night to edit', pg.locator('#sl_h').is_visible())
    # Fuel is about today, not the day open under Train
    for at, day, want in (("2026-12-29T09:00:00", 'aerobic', 'hard'), ("2026-12-30T09:00:00", 'stretch', 'easy')):
        q = new(at=at); q.evaluate("S.types=['lower','aerobic','stretch','upper','lower'];S.day=0;S.tab='nut';render()"); q.wait_for_timeout(200); t = q.inner_text('#view'); check(f'{day}: plate for today ({q.evaluate("fuDay().t")})', q.evaluate("fuDay().t") == day and 'Today is ' + q.evaluate(f"DTYPES.{day}") in t and 'Mon' not in t)
    q = new(at="2027-01-02T09:00:00"); q.evaluate("S.tab='nut';render()"); q.wait_for_timeout(200); check('weekend: easy day plate', "It's the weekend" in q.inner_text('#view'))
    q.evaluate("rdSel.nut='targets';rdApply()"); check('new people get inches next to pounds', q.evaluate("[S.nut.unit,S.nut.hu].join()") == 'lb,in')
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
