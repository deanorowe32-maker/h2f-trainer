"""Rucks and runs belong to the PT plan: on a program day and on a normal training day, started in Ruck & Run with the goal
loaded, tracked against it, ticked off on the plan, sent, printed and backed up. Server on :8765."""
import sys, math
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
LAT, LNG = 40.0, -100.0
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(at="2026-12-30T09:00:00", w=390, h=844):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block', geolocation={'latitude': LAT, 'longitude': LNG, 'accuracy': 5}, permissions=['geolocation']); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.clock.install(time=at)
        pg.route('https://tile.openstreetmap.org/**', lambda r: r.fulfill(status=404, body='')); pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    pg = new(); E = pg.evaluate; W = lambda ms=200: pg.wait_for_timeout(ms); T = lambda s: pg.text_content(s)
    # program day
    E("S.prog=prBlank('Spring PT',mkey(0));S.tab='train';render();prOpen()"); pg.click('.prdays [data-a=prday][data-v="2"]'); W(); pg.click('#prBody [data-a=rradd]'); W()
    for _ in range(4): pg.click('#prBody [data-a=rrst][data-k=m][data-v="0.5"]')
    pg.fill('#prBody [data-f=rrn][data-k=s]', '60'); W(); check('pace worked out from distance and time', '15:00 per mile' in T('#prBody [data-rrh]'))
    pg.click('#prBody [data-a=rrst][data-k=lb][data-v="5"]'); W(); check('ruck saved on the day', E("JSON.stringify(S.prog.w[0].d[2].rr)") == '{"k":"ruck","m":6437,"lb":40,"s":3600}')
    pg.fill('#prBody [data-f=rrn][data-k=m]', '999'); W(); check('silly distance ignored', E("S.prog.w[0].d[2].rr.m") == 6437)
    pg.click('.prdone [data-a=prday]'); W(); check('week list says Ruck', 'Ruck' in T('.prdays')); pg.click('[data-a=pruse]'); W(); pg.click('[data-a=prtoday]'); W(300)
    check('Today shows it once', E("document.querySelectorAll('#view .rrbox').length") == 1 and 'Ruck 4 mi' in T('#view .rrbox') and '1 h or less' in T('#view .rrbox'))
    # start and track
    pg.click('#view [data-a=rrgo]'); W(900); check('Ruck & Run opens with the goal and weight', E("S.tab") == 'ruck' and '4 mi in 1 h' in T('.rkgoal') and pg.input_value('#gLb') == '40' and pg.locator('[data-a=gstart]').is_visible())
    check("this week's plan is listed", 'Today · Ruck' in T('.rrwk') and pg.locator('.rrwk .item').count() == 1)
    pg.click('[data-a=gstart]'); W(400); check('goal and distance left while tracking', 'Goal 4 mi in 1 h' in T('#gtG') and T('#gtL') == '4.00 mi')
    W(600); check('map zooms in on the first fix', E("gm.getZoom()") == 16 and E("Math.abs(gm.getCenter().lat-40)<.01"))
    E("rt.m=3218.7;rt.start=Date.now()-28*60000;rt.gs=0;gTick()"); check('ahead of pace', 'finish 4:00 early' in T('#gtG') and T('#gtL') == '2.00 mi')
    E("rt.start=Date.now()-32*60000;rt.gs=0;gTick()"); check('behind pace', '4:00 behind' in T('#gtG'))
    E("rtSave()"); check('goal survives a restart', E("rrClean(JSON.parse(localStorage.getItem('h2f.rt')).goal).m") == 6437)
    E("rt.m=6450;rt.start=Date.now()-58*60000;gTick()"); check('says when the distance is done', 'Planned distance done in 58:0' in T('#gtG') and T('#gtL') == '0.00 mi')
    pg.click('#gFinBtn'); pg.click('#gFinBtn'); W(300); check('finish screen: goal met', 'Plan goal met' in T('#view')); pg.click('[data-a=gkeep]'); W(300)
    check('ticked off on Ruck & Run', '4.01 mi in 58:' in T('.rrwk') and pg.locator('.rkgoal').count() == 0)
    E("S.tab='today';render()"); check('ticked off on Today and the day is done', 'Goal met' in T('#view .rrbox') and pg.locator('.tddone').count() == 1); E("prOpen()"); W(); check('and in the program', 'Goal met' in E("document.getElementById('prBody').textContent"))
    E("document.getElementById('pgSheet').hidden=true")
    # normal training day
    E("S.day=3;S.tab='train';render()"); W(); pg.click('[data-a=plopen]'); pg.click('#plBody [data-v=r]'); pg.click('#plBody [data-a=plpick][data-v="'+E('prDate(0,3)')+'"]'); W(500); pg.click('#view [data-a=rrk][data-v=run]'); W(); check('run has no weight box', pg.locator('#view .rred [data-k=lb]').count() == 0)
    pg.click('#view [data-a=rrst][data-k=m][data-v="0.5"]'); W(); pg.click('#view [data-a=rrok]'); W(); check('run on Thursday', E("JSON.stringify(S.rrg)") == '{"2026-12-31":{"k":"run","m":4023,"lb":40,"s":0}}' and 'Run 2.5 mi' in T('#view .rrday') and 'No time goal' in T('#view .rrday'))
    E("S.day=2;render()"); E("plShow({m:'day'})"); check('program day with its own ruck offers no second one', pg.locator('#plBody [data-a=rradd]').count() == 0); E("plShow({m:'pick',k:'r'})"); check('and cannot be picked for another', pg.locator('#plBody [data-a=plpick][data-v="'+E('prDate(0,2)')+'"]').is_disabled()); E("plHide()"); E("S.tab='ruck';render()"); W(); check('both are in this week', pg.locator('.rrwk .item').count() == 2)
    pg.click('.rrwk [data-a=rrgo]'); W(); check('Use loads the run', E("gpsS().kind") == 'run' and '2.5 mi' in T('.rkgoal')); pg.click('[data-a=rrclr]'); W(); check('Clear drops the goal', pg.locator('.rkgoal').count() == 0)
    pg.click('[data-a=rrplan]'); W(); check('link to the plan', E("S.tab") == 'train' and E("S.day") == 2)
    E("S.week===0;wkGo(1)"); W(); check('next week is its own', E("S.rrg[prDate(S.week,3)]===undefined") and E("S.rrg['2026-12-31'].m") == 4023); E("wkGo(0);render()")
    # sending, both kinds of plan
    q = new(); F = q.evaluate; code = E("ptCode()"); check('squad plan names it', any('Run 2.5 mi' in x for x in E("ptSummary(ptMake())"))); check('squad plan carries it', F("c=>{const x=ptClean(JSON.parse(c.slice(7)));return x.rr[3].m+x.rr[3].k}", code) == '4023run')
    F("c=>{ptPend=ptClean(JSON.parse(c.slice(7)));sqMode='pt';sqShow()}", code); q.click('[data-a=ptapply]'); q.click('[data-a=ptapply]'); q.wait_for_timeout(300); check('loaded on the Soldier\'s Thursday', F("S.rrg['2026-12-31'].m") == 4023); q.click('[data-a=ptundo]'); q.wait_for_timeout(200); check('undo takes it off', F("Object.keys(S.rrg).length") == 0)
    pc = E("prCode()"); F("prOpen()"); q.click('[data-a=prpaste]'); q.fill('#prIn', pc); q.click('[data-a=prload]'); q.wait_for_timeout(250); check('program code carries the ruck', F("S.prog.w[0].d[2].rr.lb") == 40)
    check('backup keeps both', E("(c=>c.rrg['2026-12-31'].m+c.prog.w[0].d[2].rr.m)(cleanBackup(makeBackup()))") == 4023 + 6437)
    check('damaged data is cleaned', E("JSON.stringify([rrgClean({x:{m:5},'2026-12-31':{k:'<b>',m:5000,lb:'x',s:-4},'2026-12-30':{m:'zz'}}),rrgClean([1]),rrgClean('a')])") == '[{"2026-12-31":{"k":"ruck","m":5000,"lb":35,"s":0}},{},{}]')
    check('printed in both', 'Ruck</b> 4 mi, 40 lb, in 1 h or less' in E("prHtml('pr',false)") and '2.5 mi' in E("prHtml('train',false)"))
    E("gpsS().u='km';render()"); check('kilometres work', '6.44 km' in E("rrTxt(S.prog.w[0].d[2].rr)")); E("gpsS().u='mi'")
    pg.reload(); W(700); check('still there after a refresh', E("S.rrg['2026-12-31'].m") == 4023 and E("S.prog.w[0].d[2].rr.m") == 6437)
    z = new(); z.evaluate("S.prog=null;S.rrg={[prDate(0,1)]:{k:'run',m:5000,lb:0,s:1500}};S.prog=prBlank('X',mkey(0));prOpen()"); z.click('[data-a=prmine]'); z.wait_for_timeout(200); check('Use my current week brings it', z.evaluate("S.prog.w[0].d[1].rr.m") == 5000)
    z.evaluate("document.getElementById('pgSheet').hidden=true;S.prog=null;S.rrg={[today()]:{k:'run',m:4828,lb:0,s:1620}};gGoal=undefined;S.tab='today';render()"); check('Today shows it next to a normal workout', 'Run on your plan' in z.text_content('#view') and z.locator('#tdhero').count() == 1); z.evaluate("S.tab='ruck';render()"); check("opening Ruck & Run on its own picks up today's run", z.evaluate("gpsS().kind") == 'run' and '3 mi in 27 min' in z.text_content('.rkgoal'))
    for w, h in ((320, 640), (390, 844), (1366, 820)):
        v = new(w=w, h=h); bad = []
        v.evaluate("S.rrg={[today()]:{k:'ruck',m:6437,lb:35,s:3600},[prDate(0,3)]:{k:'run',m:4828,lb:0,s:0}};gGoal=undefined;S.day=2")
        for t in ('today', 'train', 'ruck'):
            v.evaluate("t=>{S.tab=t;rrOpen=t==='train'?today():'';render()}", t); v.wait_for_timeout(200)
            if v.evaluate("document.documentElement.scrollWidth>innerWidth"): bad.append(t)
        check(f'{w}: fits {bad}', not bad)
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
