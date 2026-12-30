"""Simpler screens: Today and Train show the main thing and fold the rest, one builder for circuits and stations, one place to
send or paste, groups only when used, Remedial PT shows this week. Nothing that was there is lost. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(w=390, h=844, at="2026-12-30T09:00:00"):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.clock.install(time=at)
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    pg = new(); E = pg.evaluate; W = lambda ms=200: pg.wait_for_timeout(ms); vis = lambda s: pg.locator(s).first.is_visible()
    # Today
    E("S.tab='today';render()"); W()
    check('Today: one next step, the rest folded', vis('.start .step') and pg.locator('.start .step').count() == 1 and not vis('.tdgrid') and not vis('#chcard') and pg.locator('#coach').count() == 0)
    check('Today is short', E("document.getElementById('view').scrollHeight/844") < 2.2)
    pg.click('.fold[data-fold=more] summary'); W(); check('More has sleep, water, fuel, AFT, week, challenges, coach', all(vis(x) for x in ('.tdgrid [data-a=hyd]', '.sched', '#chcard', '#coachMore')) and pg.locator('.tdcard').count() == 4)
    E("render()"); check('stays open when the page redraws', vis('.tdgrid')); pg.reload(); W(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); check('and after a refresh', vis('.tdgrid'))
    E("S.start={wk:1};render()"); check('next step moves on', 'sleep' in pg.text_content('.start .step')); E("S.start={hide:1};localStorage.setItem('h2f.bkAt',today());S.savedAt=1;render()"); check('then Coach is the next step, shown once', vis('#coach') and pg.locator('#coach .coachtip').count() == 1)
    E("S.pt.p.pain=8;S.start={};render()"); check('high pain always comes first', 'High pain' in pg.text_content('#coach')); E("S.pt.p.pain=2")
    # Train
    E("dyOn=true;S.tab='train';S.day=0;render()"); W(); check('Train: no boxes until you ask', E("[...document.querySelectorAll('#wkout input')].every(x=>!x.checkVisibility())"))
    pg.locator('.item.tr1 .rxb').nth(3).click(); W(); check('Edit opens one exercise', pg.locator('.item.tr1.op').count() == 1 and pg.locator('.item.tr1.op input[data-f=iw]').is_visible())
    pg.fill('.item.tr1.op [data-f=rx]', '5×5'); pg.fill('.item.tr1.op [data-f=iw]', '135'); W(); t = pg.inner_text('.item.tr1.op .rxb'); check('line follows what you type', '5×5' in t and '135' in t and E("S.plan[0][3].w") == '135')
    pg.locator('.item.tr1 .rxb').nth(0).click(); W(); check('only one open at a time', pg.locator('.item.tr1.op').count() == 1); n = E("S.plan[0].length"); pg.click('.item.tr1.op [data-a=rm]'); W(); check('remove still works', E("S.plan[0].length") == n - 1)
    E("dyOn=false;render()"); check('Week tools and history folded', not vis('[data-a=wkfill]') and not vis('.wktools')); pg.click('.fold[data-fold=wk] summary'); W(); check('Week tools has all of it', vis('[data-a=wkfill]') and vis('[data-a=genweek]') and vis('.wktools [data-a=print]') and vis('.wktools [data-a=shhub]'))
    # one builder
    E("S.circuit=ciQClean({ids:['pu','gsq']});document.getElementById('ciSheet').hidden=false;ciBuild()"); q = E("[...document.querySelectorAll('#ciBody .pgcard button,#ciBody .pgcard input')].map(x=>x.getAttribute('aria-label')||x.textContent.trim()).filter(x=>!/random|Remove$/.test(x)).join('|')")
    E("document.getElementById('ciSheet').hidden=true;S.prog=prBlank('X',mkey(0));S.prog.w[0].d[0].ci=ciQClean({ids:['pu','gsq']});prOpen();prEd=0;prBody()"); r = E("[...document.querySelectorAll('#prCiEd button,#prCiEd input')].map(x=>x.getAttribute('aria-label')||x.textContent.trim()).filter(x=>!/random|Remove$/.test(x)).join('|')"); check('circuit builder is the same in both places', q == r and len(q) > 80)
    check('no random button over a circuit you built', pg.locator('[data-a=prcishuf]').count() == 0); E("S.prog.w[0].d[0].ci.ids=[];S.prog.w[0].d[0].st={mins:10,st:[[],[],[]]};prBody()"); pg.click('[data-a=prcishuf]'); W(); pg.click('[data-a=prstshuf]'); W()
    check('random picks fill both', E("(d=>new Set(d.ci.ids).size===6&&d.st.st.every(a=>a.length===2)&&d.ci.ids.every(i=>EX[i]))(S.prog.w[0].d[0])"))
    E("S.prog.w[0].d[0].r=[{p:'M',id:'bsq',rx:'3×5',rs:''}];prBody()"); check('no A, B, C boxes without groups', pg.locator('#prBody [data-k=gA]').count() == 0)
    E("prEd=null;prTab='set';prBody()"); check('no group tab', pg.locator('.prseg button').count() == 3); pg.click('[data-a=prgx]'); W(); check('turned on: tab, tests and boxes', pg.locator('.prseg button').count() == 4 and vis('[data-a=prtadd]') and E("(prEd=0,prBody(),document.querySelectorAll('#prBody [data-k=gA]').length)") == 1)
    check('kept in the code and backup', E("prParse(prCode()).prog.gx===true") and E("cleanBackup(makeBackup()).prog.gx===true")); E("prEd=null;prBody()"); pg.click('[data-a=prgx]'); W(); check('and off again', pg.locator('.prseg button').count() == 3)
    E("S.prog.w[0].d[0].r[0].g={A:'225'};prBody()"); check('a program that uses groups always shows them', pg.locator('.prseg button').count() == 4)
    # Remedial PT
    E("document.getElementById('pgSheet').hidden=true;S.rem.st='';S.rem.days=[0,2,4];document.getElementById('ciSheet').hidden=false;remVw=null;remShow()"); W(); check('Remedial: this week, and the date box while there is no date', pg.locator('.remc').count() == 5 and not vis('.remclimb') and vis('[data-f=remst]'))
    E("S.rem.st=mkey(0);remSch=false;remShow()"); check('schedule folds once set', not vis('[data-f=remst]')); pg.click('.fold[data-fold=remw] summary'); W(); pg.locator('.remclimb button').nth(5).click(); W(); check('any week from All 12 weeks', 'Week 6' in pg.text_content('.remhd') and vis('.remclimb')); pg.click('[data-a=remnow]'); W(); check('back to this week', 'Week 1' in pg.text_content('.remhd'))
    # send or paste
    E("document.getElementById('ciSheet').hidden=true;S.squad.name='Smith';S.custom=[{id:'c_tire',name:'Tire Flip',cat:'bodyweight',sec:'M',eq:'Tire',steps:['Flip'],cue:'Go',link:''}];EX.c_tire=Object.assign({},S.custom[0],{custom:true})")
    C = {'pt': E("ptCode()"), 'prog': 'Paste this.\n' + E("prCode()"), 'sq': E("sqCode()"), 'ex': E("xsMsg([EX.c_tire])"), 'bk': E("makeBackup()")}
    z = new(); F = z.evaluate; Z = lambda: z.wait_for_timeout(600)
    def paste(c):
        F("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);S.tab='unit';render()"); z.click('#view [data-a=shhub]'); z.fill('#shIn', c); Z()
    paste(C['pt']); check('paste: training plan', F("!!ptPend&&ptPend.from==='Smith'") and z.locator('[data-a=ptapply]').is_visible())
    paste(C['prog']); check('paste: program goes straight to the start date', F("S.prog.n") == 'X' and z.locator('#prBody').is_visible() and 'start' in z.text_content('#prBody h2').lower())
    paste(C['prog']); check('paste: a second program waits for your tap', z.locator('[data-a=prload]').is_visible() and z.input_value('#prIn') == C['prog'])
    paste(C['sq']); check('paste: weekly summary', F("S.squad.members.length") == 1); paste(C['ex']); check('paste: exercise', z.locator('[data-a=xsadd]').is_visible() and 'Tire Flip' in z.text_content('#cmBody'))
    paste(C['bk']); check('paste: backup is only filled in, not restored', z.input_value('#bkIn') == C['bk'] and F("S.squad.name") != 'Smith' and z.locator('#bkIn').is_visible())
    F("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);S.prog=null;prOpen();prMode='paste';prBody()"); z.fill('#prIn', C['pt']); z.wait_for_function("!!ptPend&&document.getElementById('pgSheet').hidden&&!document.getElementById('sqSheet').hidden"); z.wait_for_timeout(400); check('wrong box still finds the right place', F("!!ptPend") and z.locator('#pgSheet').is_hidden())
    F("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true)"); z.click('#view [data-a=shhub]'); z.fill('#shIn', 'hello'); z.click('[data-a=shopen]'); check('nonsense gets a plain answer', 'No H2F Trainer code' in z.text_content('#shErr')); z.fill('#shIn', 'H2FPT1:{broken'); Z(); check('broken code says so', 'not a valid training plan' in z.text_content('#sqBody'))
    for v, sel in (('week', '#ptCode'), ('prog', '#prOut'), ('ex', '#cmBody'), ('me', '#sqCode'), ('bk', '#bkBody')):
        E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);S.tab='unit';render()"); pg.click('#view [data-a=shhub]'); pg.click(f'[data-a=shgo][data-v={v}]'); W(); check(f'send: {v}', vis(sel))
    for w, h in ((320, 640), (390, 844), (1366, 820)):
        v = new(w, h); bad = []
        for t in ('today', 'train', 'unit'):
            v.evaluate("t=>{S.tab=t;FOLD={more:true,wk:true,hist:true};S.plan[0][0].w='1000';S.plan[0][0].pct='82.5';render()}", t); v.wait_for_timeout(150)
            if v.evaluate("document.documentElement.scrollWidth>innerWidth"): bad.append(t)
        v.click('#view [data-a=shhub]'); bad += ['hub'] if v.evaluate("(p=>p.scrollWidth>p.clientWidth+1)(document.querySelector('#cmSheet .panel'))") else []; check(f'{w}: fits {bad}', not bad)
    check('computer opens More by itself', new(1366, 820).locator('.tdgrid').is_visible())
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
