"""Welcome screen: shown once to a new visitor, never to anyone who already used the app. No access code. Server on :8765."""
import sys
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
URL = 'http://localhost:8765/'
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(w=390, h=844, url=URL, keep=''):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200]))
        pg.add_init_script("try{sessionStorage.setItem('h2f.boot','1');%s}catch(e){}" % keep)
        pg.goto(url); pg.wait_for_timeout(900); return pg
    shown = lambda pg: pg.locator('#welcome').is_visible()
    pg = new(); E = pg.evaluate
    check('a new visitor sees the welcome', shown(pg) and not pg.locator('main').is_visible())
    check('no access code anywhere', pg.locator('#gateCode').count() == 0 and 'access code' not in E("document.body.innerText.toLowerCase()"))
    check('says what the app is and that it is not official', 'Holistic Health and Fitness' in pg.inner_text('#welcome') and 'not an official Army product' in pg.inner_text('#welcome'))
    check('four first steps, each big enough to tap', E("[...document.querySelectorAll('#welcome .wopt')].map(x=>x.getBoundingClientRect().height).every(h=>h>=44)") and pg.locator('#welcome .wopt').count() == 4)
    pg.click('#welcome [data-a=fbopen]'); pg.wait_for_timeout(500)
    check('Contact support opens on top', E("(r=>!!document.elementFromPoint(r.x+r.width/2,r.y+20).closest('#fbSheet'))(document.querySelector('#fbSheet .panel').getBoundingClientRect())"))
    pg.keyboard.press('Escape'); pg.wait_for_timeout(500)
    check('Escape closes it, back to the welcome', shown(pg) and not pg.locator('#fbSheet').is_visible())
    for v, tab in (('train', 'train'), ('assess', 'assess'), ('pt', 'pt'), ('tour', 'today'), ('today', 'today')):
        pg = new(); pg.click(f'#welcome :is(.wopt,.glink)[data-wel={v}]'); pg.wait_for_timeout(500)
        check(f'{v}: opens the right screen', pg.evaluate("S.tab") == tab and not shown(pg) and pg.locator('main').is_visible() and len(pg.inner_text('#view')) > 40)
        check(f'{v}: tour only when asked', pg.locator('#tourSheet').is_visible() == (v == 'tour'))
        if v == 'today':
            pg.reload(); pg.wait_for_timeout(900); check('not shown a second time', not shown(pg) and pg.locator('main').is_visible())
    pg = new(); pg.wait_for_timeout(300)
    check('front page: screens, leaders, privacy', all(x in pg.inner_text('#welcome') for x in ('Five areas', 'For leaders', 'Your data stays yours', 'EXAMPLE ONLY')) and pg.evaluate("document.querySelectorAll('#welAreas li').length") == 5)
    check('every picture loads and is described', pg.evaluate("(async()=>{const a=[...document.querySelectorAll('#welcome img')];a.forEach(i=>i.loading='eager');await Promise.all(a.map(i=>i.decode()));return a.length===4&&a.every(i=>i.naturalWidth>0&&i.alt.length>10)})()"))
    pg.click('#welcome [data-wgo]'); pg.wait_for_timeout(1500)
    check('Get started goes to the first steps', pg.evaluate("(r=>r.top>=0&&r.top<innerHeight/2)(document.querySelector('#welFirst').getBoundingClientRect())") and pg.evaluate("document.activeElement.textContent") == 'What do you want to do first?')
    pg.evaluate("document.getElementById('welcome').scrollTo(0,1e5)"); pg.wait_for_timeout(1500)
    check('nothing stays hidden at the bottom', pg.evaluate("getComputedStyle(document.querySelector('#welFirst>*')).opacity") == '1')
    pg = new(url=URL + '#about', keep="localStorage.setItem('h2f.tour','1')"); check('h2ftrainer.com/#about shows it to anyone', shown(pg))
    pg.click('#welcome .glink[data-wel=today]'); pg.wait_for_timeout(500); check('and leads back into the app', not shown(pg) and 'about' not in pg.url)
    pg.evaluate("S.tab='unit';render()"); pg.click('#view [data-a=about]'); pg.wait_for_timeout(500); check('About H2F Trainer in Unit opens it', shown(pg))
    for k in ('h2f.access', 'h2f.tour'):
        pg = new(keep=f"localStorage.setItem('{k}','x')"); check(f'someone who used the app before ({k}) goes straight in', not shown(pg) and pg.locator('main').is_visible())
    pg = new(); link = pg.evaluate("'#gt='+gtEnc({id:'x1',who:'',name:'Shared test',why:'',due:'',appr:{by:'',d:''},ev:[{name:'Push-Up',exId:null,m:'reps',unit:'',note:'',base:20,goal:40}],log:[]})")
    pg = new(url=URL + link); pg.wait_for_timeout(500)
    check('a shared link opens right away for a new visitor', not shown(pg) and pg.locator('#gtShared').is_visible())
    for w, h in ((320, 568), (390, 664), (844, 390), (1440, 900)):
        pg = new(w, h); pg.locator('#welcome [data-a=fbopen]').scroll_into_view_if_needed()
        top = pg.evaluate("(document.getElementById('welcome').scrollTop=0,document.querySelector('#welcome .mark').getBoundingClientRect().top)")
        check(f'{w}x{h}: everything reachable, nothing sideways', top >= 0 and pg.evaluate("document.getElementById('welcome').scrollWidth<=innerWidth&&[...document.querySelectorAll('#welcome .wopt')].every(x=>x.scrollWidth<=x.clientWidth+1)"))
    E = pg.evaluate
    check('nothing left of the lock', E("!document.getElementById('lockBtn')&&typeof unlocked==='undefined'") and 'Lock app' not in E("moreHtml?.toString()||''" if E("typeof moreHtml==='function'") else "document.documentElement.innerHTML"))
    check('share link uses the h2ftrainer.com address', E("APP_LINK") == 'https://h2ftrainer.com/')
    check('shared links never use the address the app was opened from', not E("xsSite.toString().includes('location.origin')") and not E("appLink.toString().includes('xsSite')"))
    check('share message: recovery, the link, no code', 'injury PT' not in E("shareMsg()") and 'h2ftrainer.com' in E("shareMsg()") and 'code' not in E("shareMsg()"))
    check('no page errors', not errs)
    if errs: print(errs[:3])
    b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
