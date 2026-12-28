"""Taps every different button on every screen, one at a time from a clean start, and fails on any app error or a blank
screen. Once as a brand-new user and once with weeks of training logged."""
import sys
from playwright.sync_api import sync_playwright
TABS = ['today', 'coach', 'train', 'ruck', 'pt', 'assess', 'lib', 'fm', 'nut', 'sleep', 'mind', 'spirit', 'creator', 'unit']
SEED = """(()=>{S.hist=[];for(let w=0;w<=5;w++)for(let d=0;d<3;d++){const m=monday(-w);m.setDate(m.getDate()+d);m.setHours(10);if(m.getTime()<=Date.now())S.hist.push({id:'h'+w+d,ts:m.getTime(),day:'Mon',type:'x',ms:18e5,d:1,n:1})}
 S.plan[0]=[{id:'bsq',rx:'4x5',w:'185'},{id:'hrpu',rx:'3x10',w:''}];S.sleep.log[today()]=7;S.hyd.n=5;
 S.aft.hist=[{id:'a2',d:'2026-11-10',age:28,sex:'m',std:'g',r:[],p:[80,70,70,70,70],t:360}];save();render()})()"""
found = {}
with sync_playwright() as p:
    b = p.chromium.launch(); taps = 0
    for who in ('new', 'regular'):
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block'); pg = ctx.new_page(); E = pg.evaluate; now = ['start']
        pg.on('pageerror', lambda e: found.setdefault(str(e).split('\n')[0][:160], f'{who}: {now[0]}'))
        pg.on('dialog', lambda d: d.dismiss())
        ctx.route('**/*', lambda r: r.continue_() if '//localhost:8765' in r.request.url else r.abort())
        ctx.on('page', lambda q: q.close() if q != pg else None)
        pg.goto('http://localhost:8765/'); pg.wait_for_timeout(300)
        E("localStorage.clear();sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.access',CODE_HASH);localStorage.setItem('h2f.tour','1')"); pg.reload(); pg.wait_for_timeout(1000)
        if who == 'regular': E(SEED)
        E("window.print=()=>{};window.open=()=>null;navigator.share=undefined;window.__base=JSON.stringify(S)")
        for tab in TABS:
            def reset():
                if not E("typeof S!=='undefined'&&!!window.__base"):   # a button reloaded the app
                    pg.wait_for_timeout(500); E("window.print=()=>{};window.open=()=>null;window.__base=JSON.stringify(S)")
                E("t=>{const o=JSON.parse(window.__base);Object.keys(S).forEach(k=>delete S[k]);Object.assign(S,o);S.tab=t;document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);render();document.querySelectorAll('#view details').forEach(d=>d.open=true)}", tab)
            now[0] = tab; reset()
            keys = E("[...new Set([...document.querySelectorAll('#view [data-a],header [data-a]')].map(e=>e.dataset.a))]")
            for a in keys:
                now[0] = f'{tab} > {a}'
                try:
                    reset()
                    E("a=>{const e=document.querySelector('#view [data-a=\"'+a+'\"],header [data-a=\"'+a+'\"]');if(e)e.click()}", a); taps += 1
                    pg.wait_for_timeout(25)
                    # then each different button inside whatever sheet it opened
                    inner = E("[...new Set([...document.querySelectorAll('.sheet:not([hidden]) [data-a]')].map(e=>e.dataset.a))].slice(0,14)")
                    for i in inner:
                        now[0] = f'{tab} > {a} > {i}'
                        E("a=>{const e=document.querySelector('.sheet:not([hidden]) [data-a=\"'+a+'\"]');if(e)e.click()}", i); taps += 1
                    if inner: pg.wait_for_timeout(25)
                    if E("document.getElementById('view').textContent.trim().length") < 20: found.setdefault('blank screen', f'{who}: {now[0]}')
                except Exception as ex:
                    if 'navigation' in str(ex) or 'destroyed' in str(ex): pg.wait_for_load_state(); pg.wait_for_timeout(700)
                    else: found.setdefault('test could not continue: ' + str(ex).split('\n')[0][:140], f'{who}: {now[0]}')
        pg.wait_for_timeout(500); ctx.close()
    b.close()
print(('PASS' if taps > 300 else 'FAIL') + f' {taps} taps across {len(TABS)} screens, twice')
for m, w in found.items(): print(f'FAIL {m}   ({w})')
ok = taps > 300 and not found
print('RESULT ' + ('OK' if ok else 'FAIL')); sys.exit(0 if ok else 1)
