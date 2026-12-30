"""Formation: every dot is a Soldier. One drawing engine that stops when the dots are still, no endless animations, still for
reduced motion and after a crash (calm mode), leader numbers match the dots, logo and taps untouched. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
MON = "(()=>{const O=Date,off=new O('2026-11-23T09:00:00').getTime()-O.now();class D extends O{constructor(...a){super(...(a.length?a:[O.now()+off]))}static now(){return O.now()+off}};window.Date=D})()"
TABS = ['today', 'train', 'lib', 'assess', 'pt', 'sleep', 'nut', 'mind', 'spirit', 'unit', 'fm', 'creator']
SEED = """(k)=>{S.squad.members=[];for(let i=0;i<k;i++)S.squad.members.push(Object.assign(sqClean({v:1,n:'PFC Example '+i,d:i%4?today():dayKeyTs(Date.now()-12*864e5),tr:{c:3}}),{k:'m'+i}));S.squad.units=[];S.squad.log=[];save();
  const w=opWeeks();S.squad.log=[{w:w[3],n:k,rep:5,tn:5,ts:15,an:0,ap:0},{w:w[8],n:k,rep:9,tn:9,ts:30,an:0,ap:0}];save()}"""
GOLD = "(q)=>{const c=document.querySelector(q),x=c.getContext('2d'),d=x.getImageData(0,0,c.width,c.height).data;let n=0;for(let i=0;i<d.length;i+=4)if(d[i]>200&&d[i+1]>150&&d[i+2]<130&&d[i+3]>200)n++;return n}"
def app(b, rm='no-preference', init='', w=390):
    pg = b.new_page(viewport={'width': w, 'height': 844}, reduced_motion=rm); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200]))
    pg.add_init_script(MON + ";localStorage.setItem('h2f.tour','1');" + init); pg.goto('http://localhost:8765/'); return pg
with sync_playwright() as p:
    b = p.chromium.launch()
    try:
        pg = app(b); E = pg.evaluate
        pg.wait_for_selector('.fmboot', state='attached', timeout=6000)
        check('opening uses the real logo and never blocks taps', E("(()=>{const o=document.querySelector('.fmboot');return o.querySelector('svg').innerHTML===document.querySelector('header .logo').innerHTML&&getComputedStyle(o).pointerEvents==='none'})()"))
        pg.wait_for_selector('.fmboot', state='detached', timeout=8000); check('opening clears itself', True)
        pg.reload(); pg.wait_for_timeout(900); check('opening plays once a visit', not E("!!document.querySelector('.fmboot')"))
        E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true)"); pg.wait_for_timeout(900)
        check('Today ring: 144 dots, none gold yet', E("document.querySelector('.reactor canvas').fm.n()") == 144 and E(GOLD, '.reactor canvas') == 0)
        pg.click('[data-a=tdlist]'); pg.wait_for_timeout(300)
        E("document.querySelector('.tdchk[data-a=tdtick]').click()"); pg.wait_for_timeout(1200); one = E(GOLD, '.reactor canvas')
        E("document.querySelectorAll('.tdchk[data-a=tdtick]')[1].click()"); pg.wait_for_timeout(1200); two = E(GOLD, '.reactor canvas')
        check(f'each tick turns one group gold ({one}, {two})', one > 0 and 1.6 * one < two < 2.6 * one)
        E("document.querySelectorAll('.tdchk[data-a=tdtick]').forEach(b=>b.getAttribute('aria-pressed')==='false'&&b.click())"); pg.wait_for_timeout(3200)
        full = E(GOLD, '.reactor canvas'); check('all done: the whole ring is gold', full > one * 4)
        check('the engine stops when the dots are still', E("fmL.size===0&&fmQ===0"))
        E("scrollTo(0,0)"); pg.wait_for_timeout(200); pg.click('.rxdot >> nth=2'); pg.wait_for_timeout(1300)
        check('flipping to Water re-forms the same dots', E("document.querySelector('.reactor canvas').fm.n()") == 144 and E(GOLD, '.reactor canvas') == 0)
        endless = {}
        for t in TABS:
            E(f"FX.view=true;S.tab='{t}';render()"); pg.wait_for_timeout(700)
            n = E("document.getAnimations().filter(a=>a.effect.getTiming().iterations===Infinity).length")
            if n: endless[t] = n
        check(f'no endless animation on any tab {endless or ""}', not endless)
        # leaders
        E(SEED, 20); E("S.tab='unit';render();sqMode='db';sqShow()"); pg.wait_for_timeout(1800)
        check('dashboard: one dot per Soldier, words match', E("document.querySelector('.fmunit canvas').fm.n()") == 20 and '15 of 20' in pg.inner_text('.fmunit') and E("document.querySelector('.fmunit canvas').getAttribute('aria-label')").startswith('20 dots'))
        E("sqMode='op';sqShow()"); pg.wait_for_timeout(400)
        check('one-pager formation starts at the first week', '5 of 20' in pg.inner_text('.fmplay'))
        pg.wait_for_function("document.querySelector('.fmplay [data-fmp]').textContent==='Play'&&/15 of 20/.test(document.querySelector('.fmplay').innerText)", timeout=9000); check('and plays through to this week', True)
        E("(()=>{const r=document.querySelector('.fmplay input');r.value=1;r.dispatchEvent(new Event('input',{bubbles:true}))})()"); pg.wait_for_timeout(200)
        check('the slider goes to any week', '9 of 20' in pg.inner_text('.fmplay') and 'of 20' in E("document.querySelector('.fmplay input').getAttribute('aria-valuetext')"))
        check('printed page has no formation in it', E("document.querySelectorAll('#opDoc canvas').length") == 0)
        E(SEED, 4); E("sqShow()"); pg.wait_for_timeout(200)
        check('fewer than 5 Soldiers: example only, and it says so', 'Example numbers' in pg.inner_text('.fmplay'))
        # Five Strong
        E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);fvCeremony({streak:2,total:2})"); pg.wait_for_timeout(2600)
        check('Five Strong: dots close the ring clear of the words', E("(()=>{const c=document.querySelector('.fvcer canvas'),k=document.querySelector('.fvk').getBoundingClientRect(),s=document.querySelector('.fvstage').getBoundingClientRect();return c.fm.n()===150&&s.top+s.height/2+s.width/2*1.34<k.top})()"))
        pg.wait_for_selector('.fvcer', state='detached', timeout=8000)
        check('no page errors', not pg.errs); pg.close()
        # still for people who ask for it, and after a crash
        for name, rm, init in (('reduced motion', 'reduce', ''), ('calm mode', 'no-preference', "localStorage.setItem('h2f.calm',new Date().toDateString());")):
            pg = app(b, rm, init); E = pg.evaluate; pg.wait_for_timeout(900); E("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true)")
            if name == 'calm mode': check('calm mode is on', E('LV.calm===true'))
            E("S.tab='train';render();S.tab='today';render()"); pg.wait_for_timeout(120)
            check(f'{name}: ring is drawn at once, nothing moves', E("document.querySelector('.reactor canvas').fm.n()===144&&fmL.size===0"))
            E("S.tab='today';render()"); pg.wait_for_timeout(80); E("document.querySelector('.tdchk[data-a=tdtick]').click()"); pg.wait_for_timeout(60)
            check(f'{name}: ticking still fills the ring', E(GOLD, '.reactor canvas') > 0 and E("fmL.size") == 0)
            check(f'{name}: no page errors', not pg.errs); pg.close()
        # front page
        pg = b.new_page(viewport={'width': 390, 'height': 844}); er = []; pg.on('pageerror', lambda e: er.append(str(e)[:200])); pg.goto('http://localhost:8765/#about'); pg.wait_for_timeout(2600)
        check('front page: name, tagline, logo and both buttons in the first screen', pg.evaluate("(()=>{const h=innerHeight,v=q=>{const r=document.querySelector('#welcome '+q).getBoundingClientRect();return r.top>=0&&r.bottom<=h&&r.left>=0&&r.right<=innerWidth};return ['.wname','.gatelogo','.wh1','.whero .wcta','.wfacts'].every(v)&&document.querySelector('.wh1').textContent.replace(/\\s+/g,' ')==='Your H2F Program, All in one place'})()"))
        a = pg.evaluate(GOLD, 'canvas[data-fm=field]'); pg.wait_for_timeout(900); c = pg.evaluate(GOLD, 'canvas[data-fm=field]')
        check(f'front page: the gold wave moves ({a}, {c})', a > 0 and a != c)
        pg.evaluate("document.getElementById('welFive').scrollIntoView()"); pg.wait_for_timeout(3200)
        check('front page: the wave stops off screen, the five squads close the ring', pg.evaluate("document.querySelector('canvas[data-fm=field]').width") == 1 and pg.evaluate(GOLD, 'canvas[data-fm=five]') > 1500)
        AT = "(u)=>{const w=document.getElementById('welcome'),s=document.getElementById('welStory');w.scrollTop=s.offsetTop+s.offsetParent.offsetTop+u*(s.offsetHeight-innerHeight)}"
        SEEN = "[...document.querySelectorAll('.wsc')].filter(e=>+getComputedStyle(e).opacity>.9).map(e=>e.querySelector('h2').textContent).join('|')"
        seen = []
        for u in (.08, .3, .55, 1): pg.evaluate(AT, u); pg.wait_for_timeout(1300); seen.append(pg.evaluate(SEEN))
        check(f'story: one line at a time {seen}', seen == ['It starts with one Soldier.', 'Then a squad falls in.', 'Then the whole company.', '84 of 112 taking part'])
        check('story: the last scene says the numbers are an example', 'Example numbers' in pg.inner_text('.wscl') and 'Week 13' in pg.inner_text('.wscl'))
        check('story: 84 gold helmets are really drawn', pg.evaluate(GOLD, '#welStory canvas') > 1500)
        pg.evaluate(AT, .08); pg.wait_for_timeout(1500); check('story: scrolling back plays it backwards', pg.evaluate(SEEN) == 'It starts with one Soldier.')
        pg.evaluate("document.getElementById('welcome').scrollTop=0"); pg.wait_for_timeout(500); check('story: lets go of its memory off screen', pg.evaluate("document.querySelector('#welStory canvas').width") == 1)
        pg.evaluate(AT, .5); pg.wait_for_timeout(700); pg.click('.wstskip'); pg.wait_for_timeout(1600); check('story: Skip goes to the next part', abs(pg.evaluate("document.getElementById('welFive').getBoundingClientRect().top")) < 80)
        check('front page: nothing wider than the phone', pg.evaluate("document.getElementById('welcome').scrollWidth<=innerWidth")); check('front page: no page errors', not er); pg.close()
        pg = b.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce'); pg.goto('http://localhost:8765/#about'); pg.wait_for_timeout(1200)
        check('reduced motion: the story is one short still picture', pg.evaluate("document.getElementById('welStory').offsetHeight") < 844 and pg.evaluate("getComputedStyle(document.querySelector('.wscl')).opacity") == '1' and pg.evaluate(GOLD, '#welStory canvas') > 800); pg.close()
    except Exception as e:
        check('ran: ' + str(e).splitlines()[0], False)
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
