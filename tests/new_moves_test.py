"""Rope climbs, cool-down stretches, machines, Army drills: complete, findable, loggable, and never sprung on anyone at random. Server on :8765."""
import sys, os
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []; pg = b.new_page(viewport={'width': 390, 'height': 844}); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
    pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1')"); pg.goto('http://localhost:8765/'); pg.wait_for_timeout(700); pg.add_style_tag(content='#rbSheet{display:none!important}'); E = pg.evaluate; W = lambda ms=200: pg.wait_for_timeout(ms)
    check('front page count is true', E("Object.values(EX).filter(e=>!e.custom).length") > 400 and '400+ exercises' in E("document.querySelector('.wfacts').textContent"))
    c = E("(()=>{const o={};Object.values(EX).forEach(e=>o[e.cat]=(o[e.cat]||0)+1);return o})()"); check(f"rope {c.get('rope')}, cool-down {c['cooldown']}, machines {c.get('machine')}, warm-up {c['warmup']}", c['rope'] == 11 and c['cooldown'] == 24 and c['machine'] == 16 and c['warmup'] == 19)
    check('every one is complete', E("Object.values(EX).filter(e=>!e.custom).filter(e=>!(e.name&&CATS[e.cat]&&'WMC'.includes(e.sec)&&e.eq&&e.steps.length>=1&&e.steps.every(Boolean)&&e.cue&&rxOf(e.id)&&rxOf(e.id).length<=30&&musclesOf(e.id).length&&musclesOf(e.id).every(m=>MZN[m]))).map(e=>e.id).join()") == '')
    ph = E("Object.keys(BPH)"); check('every photo file exists', all(os.path.exists(f'ph/{i}-{s}.jpg') for i in ph for s in 'ab'))
    check('ladders and lists name real exercises', E("LAD_CHAINS.flat().concat(HARD,Object.keys(RXI),Object.keys(MZID)).filter(i=>!EX[i]).join()") == '')
    check('rope progression', E("ladFor('rc_j').e.includes('rc_pts')&&ladFor('rc_j').h.includes('rc_temp')&&ladFor('rc_lsit').h.length===0"))
    check('hard moves are never picked at random', E("(()=>{for(let i=0;i<60;i++){stDay=null;S.stations={mins:10,st:[[],[],[]]};stShuffle();if(S.stations.st.flat().some(x=>HARD.includes(x)))return false;if(prPick(12).some(x=>HARD.includes(x)||['pt','rope','machine'].includes(EX[x].cat)))return false}return true})()"))
    E("S.tab='lib';render()"); W(); check('Library has the two new types with photos', pg.locator('.libtiles [data-v=rope] img').count() == 1 and pg.locator('.libtiles [data-v=machine] img').count() == 1); pg.click('.libtiles [data-v=rope]'); W(); check('11 rope climbs listed', pg.locator('.librows .item').count() == 11)
    pg.fill('#libQ', 'towel'); W(); check('search finds the no-rope option', 'Towel Pull-Up' in pg.text_content('#libList')); E("libQ='';libC=''")
    E("dyOn=true;S.tab='train';S.day=0;S.plan[0]=[];render()"); W(); pg.click('[data-a=add][data-sec=C]'); W(); check('+ Add under cool-down opens on stretches', pg.locator('#pickList .item').count() == 24); pg.click('#pickList [data-a=pick][data-v=cd_wall]'); W(); check('added with a sensible time', E("S.plan[0][0].rx+S.plan[0][0].s") == '3–5 minC'); E("document.getElementById('pickSheet').hidden=true")
    pg.click('[data-a=add][data-sec=M]'); W(); check('main opens with 40 of all of them', pg.locator('#pickList .item').count() == 40 and '371 left' in pg.text_content('#pickList .lmore')); pg.fill('#pickQ', 'j-hook'); W(); pg.click('#pickList [data-a=pick][data-v=rc_j]'); check('rope climb goes in as climbs', E("S.plan[0][1].rx") == '4×1 climb'); E("document.getElementById('pickSheet').hidden=true;render()")
    bad = E("""(()=>{const o=[];['rc_lay','rc_hang','rc_lock','rc_pts','rc_j','rc_s','rc_temp','rc_leg','rc_seat','rc_lsit','rc_towel','cl_sap','cl_heel','cl_alt','latpd','pd_bend','cd_wall','cd_ham'].forEach(i=>{const h=illHtml(i)+demoLink(i);if(!/youtube|ph\\/|smartworkout/i.test(h))o.push(i)});return o.join()})()"""); check('photo or video on each ' + bad, bad == '')
    check('swap stays sensible', E("swapOpts('latpd').length>0&&swapOpts('cd_ham').every(o=>(o.x||o).sec===undefined||(o.x||o).sec==='C')"))
    E("S.weeks={};save()"); check('backup keeps them', E("(c=>c.plan[0].map(x=>x.id).join())(cleanBackup(makeBackup()))") == 'cd_wall,rc_j')
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
