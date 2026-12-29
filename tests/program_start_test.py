"""Program: you choose when it starts, steps for building one, and every page can be opened directly (#train, #assess...). Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(at=None, w=390, h=844, url=''):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        if at: pg.clock.install(time=at)
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1');localStorage.setItem('h2f.fold','{\"more\":true,\"wk\":true,\"hist\":true,\"remw\":true,\"remm\":true}')"); pg.goto('http://localhost:8765/' + url); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    # opening or refreshing on any page (Train and Test used to fail)
    for t in 'today coach train ruck pt assess lib fm nut sleep mind spirit unit creator'.split():
        q = new(url='#' + t); ok = q.evaluate("S.tab") == t and 'hit an error' not in q.inner_text('body')
        q.reload(); q.wait_for_timeout(500); check(f'opens straight on {t}, and after a refresh', ok and q.evaluate("S.tab") == t and 'hit an error' not in q.inner_text('body')); q.context.close()
    # opening, closing and reopening is not a change; logging something is
    q = new(); q.wait_for_timeout(600); q.reload(); q.wait_for_timeout(1200); q.reload(); q.wait_for_timeout(600); check('opening the app never counts as new data', q.evaluate("S.savedAt") == 0)
    q.evaluate("S.sleep.log[today()]=7;save()"); q.wait_for_timeout(1000); a1 = q.evaluate("S.savedAt"); print('   ribbons earned by that log:', q.evaluate("Object.keys(S.rb.aw).join()")); q.reload(); q.wait_for_timeout(1200); q.reload(); q.wait_for_timeout(600); check('logging does, and reopening leaves that time alone', a1 > 0 and q.evaluate("S.savedAt") == a1 and q.evaluate("S.sleep.log[today()]") == 7)
    # build: start, week 1, copy, use. Wednesday 30 Dec 2026
    pg = new(at="2026-12-30T09:00:00"); E = pg.evaluate; own = E("JSON.stringify(S.plan)")
    E("S.tab='train';render()"); pg.click('.launch [data-a=propen]'); pg.click('.prpick [data-a=prnew]'); pg.wait_for_timeout(200)
    check('building asks for a start; midweek suggests next Monday', E("S.prog.s") == '2027-01-04' and 'Week 1 starts Mon, Jan 4' in pg.inner_text('#prSum') and 'Week 8 ends Fri, Feb 26' in pg.inner_text('#prSum'))
    pg.fill('#prBody [data-k=n]', 'Spring PT'); pg.click('[data-a=prstart][data-v="2026-12-28"]'); pg.wait_for_timeout(150)
    check('this week can be picked, name kept', E("S.prog.s") == '2026-12-28' and pg.input_value('#prBody [data-k=n]') == 'Spring PT' and 'This week is Week 1' in pg.inner_text('#prSum'))
    for d, m in (('2027-02-11', '2027-02-08'), ('2027-02-13', '2027-02-15'), ('2027-02-14', '2027-02-15'), ('2027-02-15', '2027-02-15')):
        pg.fill('#prDate', d); pg.dispatch_event('#prDate', 'change'); pg.wait_for_timeout(80); check(f'any date: {d} starts Monday {m}', E("S.prog.s") == m)
    check('no week button stays lit for a custom date', E("document.querySelectorAll('[data-a=prstart][aria-pressed=true]').length") == 0)
    pg.click('[data-a=prstart][data-v="2027-01-04"]'); pg.click('[data-a=prstartok]'); pg.wait_for_timeout(200); t = pg.inner_text('#prBody')
    check('shows when it starts and what is left', 'Starts Mon, Jan 4, in 5 days' in t and 'Build it in 3 steps' in t and pg.locator('.prsteps .ok').count() == 1)
    check('empty days say so', 'Empty' in t and 'Rest' not in pg.inner_text('.prdays'))
    pg.click('[data-a=prmine]'); pg.wait_for_timeout(200); check('Week 1 from my current week', E("S.prog.w[0].d.every((d,i)=>d.r.length===S.plan[i].length&&d.r.every((r,j)=>r.id===S.plan[i][j].id&&r.rx===S.plan[i][j].rx))") and E("prClean(S.prog).w[0].d[0].r.length===S.prog.w[0].d[0].r.length"))
    pg.click('.prsteps [data-a=prfill]'); pg.wait_for_timeout(200); check('copied to all 8 weeks, steps go away', E("S.prog.w.every(w=>JSON.stringify(w.d)===JSON.stringify(S.prog.w[0].d))") and pg.locator('.prsteps').count() == 0)
    E("S.prog.w[4].d[0].cd='keep me';prBody()"); pg.click('[data-prp=plan] [data-a=prfill]'); pg.wait_for_timeout(150); check('copying over filled weeks asks first', E("S.prog.w[4].d[0].cd") == 'keep me' and 'Tap again' in pg.text_content('#prBody'))
    check('not on my plan until I say so', E("S.progLoaded") is False and 'p' not in E("S.fmt.join('')"))
    pg.click('[data-a=pruse]'); pg.wait_for_timeout(200); check('starts next week: this week stays mine', 'p' not in E("S.fmt.join('')") and E("(wkGo(1),S.fmt.join(''))") == 'ppppp'); E("wkGo(0);render()")
    pg.click('[data-a=prwhen]'); pg.click('[data-a=prstart][data-v="2026-12-28"]'); pg.wait_for_timeout(200); check('moving the start to this week moves the days', E("S.fmt.join('')") == 'ppppp')
    pg.click('[data-a=prstart][data-v="2027-01-11"]'); pg.wait_for_timeout(200); check('moving it later clears them, both weeks', E("S.fmt.join('')") == 'nnnnn' and 'p' not in E("(wkGo(1),S.fmt.join(''))")); E("wkGo(0);render()")
    pg.click('[data-a=prstart][data-v="2026-12-28"]'); pg.click('[data-a=prstartok]'); pg.wait_for_timeout(150); pg.click('[data-a=prtoday]'); pg.wait_for_timeout(300); check("today's session shows on Today", E("S.tab") == 'today' and 'Week 1 of 8' in pg.inner_text('#view') and 'Spring PT' in pg.inner_text('#view'))
    E("prOpen()"); pg.click('[data-a=pruse]'); pg.wait_for_timeout(150); check('taking it off gives my own plan back', 'p' not in E("S.fmt.join('')") and E("JSON.stringify(S.plan)") == own)
    # Soldier: leader's date first, own date allowed
    code = E("(S.prog.s='2027-01-18',S.squad.name='SGT Diaz',prCode())"); q = new(at="2026-12-30T09:00:00"); F = q.evaluate
    F("prOpen()"); q.click('[data-a=prpaste]'); q.fill('#prIn', code); q.click('[data-a=prload]'); q.wait_for_timeout(250)
    check("pasting asks when to start, on the leader's date", 'When do you start?' in q.text_content('#prBody') and "Your leader's date" in q.inner_text('.prst [aria-pressed=true]') and F("S.prog.s") == '2027-01-18')
    q.click('[data-a=prstart][data-v="2027-01-04"]'); q.click('[data-a=prstartok]'); q.wait_for_timeout(150); check('own date works, no build steps for Soldiers', F("S.prog.s") == '2027-01-04' and q.locator('.prsteps').count() == 0 and 'From SGT Diaz' in q.inner_text('#prBody'))
    q.clock.set_fixed_time("2027-03-20T09:00:00"); F("prOpen()"); check('after week 8 it says finished', 'Finished Fri, Feb 26' in q.inner_text('#prBody'))
    # every section, every size
    for w, h in ((390, 844), (320, 640), (1366, 820)):
        z = new(w=w, h=h); z.evaluate("S.prog=prBlank('A program with a fairly long name for a phone',mkey(0));S.prog.gx=true;S.prog.w[0].d[0].r.push({p:'M',id:'bench',rx:'3x5',rs:''});prOpen()"); z.wait_for_timeout(300)
        for k in ('plan', 'group', 'send', 'set'):
            z.click(f'.prseg [data-v={k}]'); z.wait_for_timeout(100); check(f'{w} {k}: shows alone and fits', z.evaluate("[[...document.querySelectorAll('[data-prp]')].filter(x=>x.offsetHeight).length,(p=>p.scrollWidth<=p.clientWidth+1)(document.querySelector('#pgSheet .panel')),[...document.querySelectorAll('.prseg button')].every(e=>e.scrollWidth<=e.clientWidth+1)].join()") == '1,true,true')
        z.click('[data-a=prwhen]'); z.wait_for_timeout(150); check(f'{w} start: fits', z.evaluate("(p=>p.scrollWidth<=p.clientWidth+1)(document.querySelector('#pgSheet .panel'))"))
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
