"""Commander's one-pager and the small-group rule: totals only, nothing under 5 Soldiers. Server on :8765."""
import json, re, sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
SEED = """(k)=>{S.squad.members=[];for(let i=0;i<k;i++)S.squad.members.push(Object.assign(sqClean({v:1,n:'SPC Secret'+i,d:today(),tr:{c:i%5+1},sl:{n:7,a:5,r:3},aft:{t:400,ok:i%4?1:0,s:'g',d:today()}}),{k:'m'+i}));S.squad.units=[];S.squad.log=[];save()}"""
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 390, 'height': 844}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)[:200])); E = pg.evaluate
    pg.goto('http://localhost:8765/'); pg.wait_for_timeout(500); E("localStorage.clear();sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.reload(); pg.wait_for_timeout(800)
    check('sleep and nutrition start off', E("S.squad.inc.sl===0&&S.squad.inc.nu===0&&S.squad.inc.tr===1"))
    E("S.squad.inc.sl=1;delete S.squad.pv;save()"); pg.wait_for_timeout(300); pg.reload(); pg.wait_for_timeout(800)
    check('turned off once for people who already had the app', E("S.squad.inc.sl") == 0)
    E("sqMode='me';sqShow()"); pg.click('[data-a=sqinc][data-v=sl]'); pg.wait_for_timeout(300); pg.reload(); pg.wait_for_timeout(800)
    check('turning sleep on is remembered', E("S.squad.inc.sl") == 1)
    E("S.tab='unit';render();sqMode='db';sqShow()"); pg.wait_for_timeout(200); pg.click('#sqBody .opgo'); pg.wait_for_timeout(300)
    t = pg.inner_text('#opDoc'); check('no Soldiers yet: a clearly marked example', 'EXAMPLE ONLY' in t and 'Example Company' in t and pg.locator('#opDoc svg').count() == 3)
    E(SEED, 4); E("sqShow()"); check('4 Soldiers is too few: still the example', 'EXAMPLE ONLY' in pg.inner_text('#opDoc'))
    c = json.loads(E("ruCode()").split(':', 1)[1]); check('a roll-up under 5 carries only the headcount', c['n'] == 4 and c['tr']['n'] == 0 and c['sl']['n'] == 0 and c['aft']['n'] == 0 and c['att'] == 0)
    E(SEED, 8); E("sqShow()"); pg.wait_for_timeout(200); t = pg.inner_text('#opDoc')
    check('8 Soldiers: real totals', 'EXAMPLE' not in t and '100%' in t and '8 of 8 Soldiers' in t and '6 of 8 passing' in t and 'First week' in t)
    check('no names, no sleep numbers', 'Secret' not in t and 'h average' not in t)
    pg.fill('#opBl', 'We need <b>two</b> more racks.'); pg.wait_for_timeout(200)
    check('bottom line shows while typing, text escaped', 'We need <b>two</b> more racks.' in pg.inner_text('#opDoc') and E("document.activeElement.id") == 'opBl')
    E("(()=>{const w=opWeeks();S.squad.log=[{w:w[2],n:8,rep:5,tn:5,ts:10,an:8,ap:4},{w:w[7],n:8,rep:4,tn:3,ts:9,an:8,ap:5}].concat(S.squad.log);sqShow()})()"); t = pg.inner_text('#opDoc')
    check('trend against the first week', 'Up 37 points since' in t or 'Up 38 points since' in t)
    check('a week with fewer than 5 sharing leaves a gap', E("OP_M[1][2]({n:8,rep:4,tn:3,ts:9,an:8,ap:5})") is None)
    E("S.squad.units=[ruClean({v:1,u:'Tiny',from:'x',d:today(),n:3,rep:3,tr:{n:3,s:9},sl:{n:3,s:15,lo:3},aft:{n:3,p:0,s:600},att:3})].map(u=>Object.assign(u,{k:'tiny'}));sqMode='db';sqShow()")
    row = pg.locator('#sqBody table tr', has_text='Tiny').inner_text(); check('a small unit shows no results on the dashboard', '3/3' in row and '0/3' not in row and row.count('–') >= 4)
    E("S.squad.bl='Keep this';save()"); check('one-pager history survives a backup', E("(()=>{const c=cleanBackup(makeBackup());return c.squad.log.length===S.squad.log.length&&c.squad.bl==='Keep this'&&c.squad.pv===2})()"))
    check('bad history is dropped', E("opClean([null,{w:'x'},{w:'2026-12-21',n:5,rep:99,tn:-1,ts:1e9,an:3,ap:9}])") == [{'w': '2026-12-21', 'n': 5, 'rep': 5, 'tn': 0, 'ts': 0, 'an': 3, 'ap': 3}])
    E("S.squad.units=[];sqMode='op';sqShow();window.print=()=>{}"); pg.click('[data-a=opprint]'); pdf = pg.pdf(format='Letter', path='/tmp/op.pdf')
    check('prints on one page', len(re.findall(rb'/Type\s*/Page[^s]', pdf)) == 1)
    E("sgPrintOff();document.getElementById('sqSheet').hidden=true;S.tab='creator';render()"); check('says it is not official, on Creator and Unit', 'not an official Army product' in pg.inner_text('#view') and 'not an official Army product' in E("(S.tab='unit',render(),document.getElementById('view').innerText)"))
    check('nothing runs off the side', E("document.documentElement.scrollWidth<=innerWidth"))
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
