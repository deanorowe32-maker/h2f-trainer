"""Program days can hold a circuit and stations: build, run, send, print, back up. The day editor stays short. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(at="2026-12-30T09:00:00", w=390, h=844):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.clock.install(time=at)
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    pg = new(); E = pg.evaluate; W = lambda ms=150: pg.wait_for_timeout(ms)
    E("S.prog=prBlank('Spring PT',mkey(0));S.tab='train';render();prOpen()"); pg.click('.prdays [data-a=prday][data-v="2"]'); W()
    check('an empty day offers circuit, stations and a ruck or run', pg.locator('.pradd2 button').count() == 3 and pg.locator('#prBody .prx').count() == 0)
    # circuit
    pg.click('[data-a=prciadd]'); W()
    for x in ('pu', 'gsq', 'kbs'):
        pg.click('[data-a=prcipick]'); W(80); (pg.fill('#pickQ', E('x=>EX[x].name', x)), W(120), pg.locator(f'#pickList [data-a=pick][data-v={x}]').click()); W(80)
    pg.click('#prCiEd [data-a=cistep][data-k=work][data-v="5"]'); pg.click('#prCiEd [data-a=cistep][data-k=rounds][data-v="1"]'); pg.fill('#prCiEd input[data-k=rest]', '15'); W()
    check('circuit: exercises, work, rest, rounds', E("(c=>[c.ids.join(),c.work,c.rest,c.rounds].join('|'))(S.prog.w[0].d[2].ci)") == 'pu,gsq,kbs|45|15|4')
    pg.click('#prCiEd [data-a=cimode][data-v=r]'); W(); pg.fill('#prCiEd [data-f=cirep][data-v=pu]', '20'); W(); check('circuit: reps', E("S.prog.w[0].d[2].ci.mode+S.prog.w[0].d[2].ci.reps.pu") == 'r20')
    pg.click('#prCiEd [data-a=prcirm][data-i="0"]'); W(); check('circuit: remove one', E("S.prog.w[0].d[2].ci.ids.join()+Object.keys(S.prog.w[0].d[2].ci.reps).length") == 'gsq,kbs0'); pg.click('#prCiEd [data-a=cimode][data-v=t]'); W()
    # stations
    pg.click('[data-a=prstadd]'); W(500)
    for n, x in ((0, 'pu'), (0, 'plank'), (1, 'kbs'), (2, 'bws')):
        pg.click(f'[data-a=prstpick][data-s="{n}"]'); W(80); (pg.fill('#pickQ', E('x=>EX[x].name', x)), W(120), pg.locator(f'#pickList [data-a=pick][data-v={x}]').click()); W(80)
    pg.click('#prStEd [data-a=prstmin][data-v="1"]'); pg.click('#prStEd [data-a=prstadds]'); W(); check('stations: exercises, minutes, a fourth', E("JSON.stringify(S.prog.w[0].d[2].st)") == '{"mins":11,"st":[["pu","plank"],["kbs"],["bws"],[]]}')
    pg.click('#prStEd [data-a=prstrms][data-s="3"]'); W(); check('stations: remove one', E("S.prog.w[0].d[2].st.st.length") == 3)
    check('both added: no more offers', pg.locator('.pradd2 button').count() == 1); own = E("JSON.stringify([S.circuit,S.stations,S.plan])")
    pg.click('.prdone [data-a=prday]'); W(); t = pg.inner_text('.prdays'); check('the week shows them', 'Circuit + Stations' in t)
    # run from Today
    pg.click('[data-a=pruse]'); W(); pg.click('[data-a=prtoday]'); W(300); t = pg.inner_text('#view'); check('Today shows both with a start', pg.locator('#view [data-a=ciopen][data-p]').is_visible() and pg.locator('#view [data-a=stopen][data-p]').is_visible() and '3 stations' in t.lower())
    pg.click('#view [data-a=ciopen][data-p]'); W(300); check('circuit runs the program one', E("CI.started&&CI.n===2&&CI.rounds===4&&CI.ph[0].id==='gsq'&&CI.ph[0].s===45"))
    E("CI.idx=CI.ph.length-1;ciNext()"); W(); check("finishing it can mark today's workout done", pg.locator('#ciBody [data-a=tddone]').is_visible()); pg.click('#ciBody [data-a=tddone]'); W(300); check('and it counts once', E("S.hist.length") == 1 and 'Program' in E("S.hist[0].type"))
    E("S.tab='train';render();prOpen()"); W(300); E("document.querySelectorAll('.prd').forEach(x=>x.open=true)"); pg.click('#prBody [data-a=stopen][data-p]'); W(300)
    check('stations open to look first, no edit buttons', 'Week 1 of Spring PT' in pg.inner_text('#stBody') and pg.locator('#stBody [data-a=stpick],#stBody [data-a=stshuf],#stBody [data-a=strmst]').count() == 0)
    pg.click('#stBody [data-a=ststart]'); W(300); check('stations run the program ones', E("ST.started&&ST.on") and 'Station 1 of 3' in pg.inner_text('#stBody') and '11:00' in pg.inner_text('#stClock') or '10:59' in pg.inner_text('#stClock'))
    pg.click('#stBody [data-a=stskip]'); W(); check('next station', 'Station 2 of 3' in pg.inner_text('#stBody'))
    pg.go_back(); W(500); check('Back closes stations, keeps the program open', E("document.getElementById('stSheet').hidden&&!document.getElementById('pgSheet').hidden") and E("location.hash") == '#program')
    E("ST.on=false;ST.started=false"); E("document.getElementById('pgSheet').hidden=true"); W(300); E("plShow({m:'pick',k:'s'});document.querySelector('#plBody [data-a=plnow]').click()"); W(200); check('my own stations are still mine', E("stDay") is None and pg.locator('#stBody [data-a=stshuf]').count() == 1); E("document.getElementById('stSheet').hidden=true")
    check('own circuit, stations and plan untouched', E("own=>{const o=JSON.parse(own);return JSON.stringify([S.circuit,S.plan])===JSON.stringify([o[0],o[2]])&&S.stations.mins===10&&!S.stations.st.flat().includes('bws')}", own))
    # copy, send with custom exercises, print, backup, bad codes
    E("prOpen();document.querySelector('[data-prp=plan] [data-a=prfill]').click()"); W(); check('copies to later weeks', E("S.prog.w.every(w=>w.d[2].ci.ids.length===2&&w.d[2].st.st.length===3)&&S.prog.w[1].d[2].ci!==S.prog.w[0].d[2].ci"))
    E("S.custom=[{id:'c_tire',name:'Tire Flip',cat:'bodyweight',sec:'M',eq:'Tire',steps:['Flip'],cue:'',link:''}];EX.c_tire=Object.assign({},S.custom[0],{custom:true});S.prog.w[0].d[2].st.st[2].push('c_tire');S.prog.w[0].d[3].ci=ciQClean({ids:['pu','c_tire']});save()")
    code = E("prCode()"); q = new(); F = q.evaluate; F("prOpen()"); q.click('[data-a=prpaste]'); q.fill('#prIn', code); q.click('[data-a=prload]'); q.wait_for_timeout(250)
    check('sent whole, own exercises too', F("S.prog.w[0].d[2].st.st[2].join()") == 'bws,c_tire' and F("S.prog.w[0].d[3].ci.ids.join()") == 'pu,c_tire' and F("EX.c_tire.name") == 'Tire Flip')
    check('kept in backup', F("JSON.stringify(cleanBackup(makeBackup()).prog.w)===JSON.stringify(S.prog.w)"))
    check('printed', all(x in F("prHtml('pr',false)") for x in ('<b>Circuit</b>', '<b>Stations</b>, 3 × 11 min', 'Tire Flip')) and '<b>Stations</b>' in F("(S.tab='train',prHtml('all',false)||'')+prHtml('pr',false)"))
    q.reload(); q.wait_for_timeout(700); check('still there after a refresh', F("S.prog.w[0].d[2].ci.ids.length") == 2)
    check('damaged data is cleaned', F("""(()=>{const P=JSON.parse(JSON.stringify(S.prog));P.w[0].d[0].ci={ids:['pu','nope',5,'<b>'],work:9999,rounds:-1,reps:{pu:5,zz:3}};P.w[0].d[0].st={mins:'x',st:[['pu','nope'],'bad',null]};P.w[0].d[1].ci='x';P.w[0].d[1].st={st:[]};const d=prClean(P).w[0].d;return JSON.stringify([d[0].ci.ids,d[0].ci.work,d[0].ci.rounds,d[0].ci.reps,d[0].st,'ci' in d[1],'st' in d[1]])})()""") == '[["pu"],40,3,{"pu":5},{"mins":10,"st":[["pu"],[],[]]},false,false]')
    # my current week keeps its circuit and station days
    z = new(); G = z.evaluate; G("S.types=['lower','upper','aerobic','upper','stretch'];S.fmt=['c','s','n','n','n'];S.dst=[null,{mins:7,st:[['pu'],['row']]},null,null,null];S.prog=prBlank('X',mkey(0));prOpen()"); z.click('[data-a=prmine]'); z.wait_for_timeout(200)
    check('Use my current week brings circuit and station days', G("S.prog.w[0].d[0].ci.ids.length===ciIds(S,0).length&&!S.prog.w[0].d[0].r.some(r=>r.p==='M')&&S.prog.w[0].d[1].st.mins===7&&S.prog.w[0].d[1].st.st.length===2"))
    # editor size
    y = new(); H = y.evaluate; H("S.prog=prBlank('X',mkey(0));prOpen()"); y.click('[data-a=prmine]'); y.click('.prdays [data-a=prday][data-v="0"] >> visible=true') if y.locator('.prdays [data-a=prday][data-v="0"]').is_visible() else H("document.querySelector('.prdays [data-a=prday][data-v=\"0\"]').click()"); y.wait_for_timeout(250)
    n = H("[...document.querySelectorAll('#prBody input,#prBody select')].filter(e=>e.checkVisibility({contentVisibilityAuto:true})&&!e.closest('details:not([open])')).length"); sc = H("document.querySelector('#prBody').scrollHeight/innerHeight"); check(f'a full day edits in {n} boxes, {sc:.1f} screens (was 59 and 5.7)', n < 20 and sc < 3)
    y.locator('#prBody .prx details summary').nth(5).click(); y.wait_for_timeout(100); check('details open for one exercise', y.locator('#prBody .prx details[open]').count() == 1)
    for w, h in ((390, 844), (320, 640), (1366, 820)):
        v = new(w=w, h=h); v.evaluate("S.prog=prBlank('X',mkey(0));S.prog.w[0].d[2].ci=ciQClean({ids:['pu','gsq','kbs']});S.prog.w[0].d[2].st={mins:10,st:[['pu','plank'],['kbs'],[]]};S.progLoaded=true;prMark();prOpen()"); v.wait_for_timeout(300)
        fit = "(p=>p.scrollWidth<=p.clientWidth+1)(document.querySelector('#pgSheet .panel'))"; a = v.evaluate(fit); v.evaluate("prEd=2;prBody()"); v.wait_for_timeout(150); small = v.evaluate("[...document.querySelectorAll('#prBody button')].filter(e=>e.offsetHeight&&e.offsetHeight<40).map(e=>e.textContent.slice(0,20))"); check(f'{w}: week and editor fit, buttons big enough {small[:3]}', a and v.evaluate(fit) and not small)
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
