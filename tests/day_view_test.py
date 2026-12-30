"""Tapping a calendar day opens that day: the workout to edit, a time and place, and one message that puts it all on a Soldier's calendar. Server on :8765."""
import sys, json, base64
from playwright.sync_api import sync_playwright
fails = []
def check(n, ok):
    print(('PASS ' if ok else 'FAIL ') + n)
    if not ok: fails.append(n)
with sync_playwright() as p:
    b = p.chromium.launch(); errs = []
    def new(w=390, h=844, at='2026-12-30T09:00:00', u=''):
        ctx = b.new_context(viewport={'width': w, 'height': h}, service_workers='block', reduced_motion='reduce'); pg = ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)[:200])); pg.clock.install(time=at)
        pg.add_init_script("sessionStorage.setItem('h2f.boot','1');localStorage.setItem('h2f.tour','1');"); pg.goto('http://localhost:8765/' + u); pg.wait_for_timeout(900); pg.add_style_tag(content='#rbSheet{display:none!important}'); return pg
    pg = new(); E = pg.evaluate; W = lambda ms=150: pg.wait_for_timeout(ms); C = lambda s: (pg.click(s), W())
    cell = lambda k: E("k=>{const D=new Date(k+'T12:00:00').toLocaleDateString('en-US',{weekday:'long',month:'long',day:'numeric'});return [...document.querySelectorAll('#view .cald')].findIndex(c=>c.getAttribute('aria-label').startsWith(D+','))}", k)
    tap = lambda k: (pg.locator('#view .cald').nth(cell(k)).click(), W(300))
    C('#tabs button >> nth=1'); W(300)
    check('Train opens on the calendar, no exercise list in the way', pg.locator('#view .cald').count() == 20 and pg.locator('#wkout').count() == 0 and 'Today, Dec 30' in pg.inner_text('.dayc'))
    C('[data-a=dytoday]'); W(300); check('Open workout goes to today', pg.url.endswith('#workout') and pg.locator('#wkout .item').count() == E("S.plan[2].length") and E("S.day") == 2); pg.go_back(); W(400); check('Back returns to the calendar', pg.url.endswith('#train') and pg.locator('#view .cald').count() == 20)
    # tap a day, see it, edit it
    tap('2027-01-05'); check('tap a day: its workout', E("S.week") == 1 and E("S.day") == 1 and 'Tue, Jan 5' in pg.inner_text('.dayc') and pg.locator('#wkout .item').count() == E("S.plan[1].length") and E("scrollY") == 0)
    pg.locator('#wkout .rxb').first.click(); pg.fill('#wkout .item.op [data-f=rx]', '9×9'); W(); check('edit sets right there', E("S.plan[1][0].rx") == '9×9'); n = E("S.plan[1].length")
    pg.locator('#wkout [data-a=add]').first.click(); W(); pg.locator('#pickList [data-a=pick]').first.click(); W(); E("document.getElementById('pickSheet').hidden=true"); check('add an exercise', E("S.plan[1].length") == n + 1 and pg.locator('#wkout .item').count() == n + 1)
    C('[data-a=dystep][data-v="1"]'); check('arrow to the next day', 'Wed, Jan 6' in pg.inner_text('.dayc')); E("S.day=4;render()"); C('[data-a=dystep][data-v="1"]'); check('Friday goes on to Monday', 'Mon, Jan 11' in pg.inner_text('.dayc') and E("S.week") == 2); C('[data-a=dystep][data-v="-1"]'); check('and back to Friday', 'Fri, Jan 8' in pg.inner_text('.dayc'))
    # time and place
    C('[data-a=dyback]'); tap('2027-01-05'); C('[data-a=mtedit]'); C('[data-a=mtsave]'); check('nothing typed, nothing saved', pg.locator('#mtW').is_visible() and E("Object.keys(S.meet).length") == 0)
    pg.fill('#mtT', '06:30'); pg.fill('#mtW', 'Track <b>behind</b> the gym'); pg.fill('#mtN', 'Water'); C('[data-a=mtsave]'); t = pg.inner_text('.mtc'); check('shown in Army time, text stays text', '0630' in t and 'Track <b>behind</b> the gym' in t and 'Water' in t)
    C('[data-a=dyback]'); check('calendar marks and says it', E("document.querySelectorAll('#view .cald .mtdot').length") == 1 and '0630' in pg.locator('#view .cald').nth(cell('2027-01-05')).get_attribute('aria-label') and 'Place set' in pg.inner_text('.calk')); C('[data-a=plundo]'); check('undo', E("Object.keys(S.meet).length") == 0)
    tap('2026-12-30'); C('[data-a=mtedit]'); pg.fill('#mtT', '06:30'); pg.fill('#mtW', 'North track'); pg.check('#mtAll'); C('[data-a=mtsave]'); check('one tap for the whole week', E("Object.keys(S.meet).join()") == '2026-12-28,2026-12-29,2026-12-30,2026-12-31,2027-01-01')
    C('[data-a=dystep][data-v="1"]'); C('[data-a=mtedit]'); pg.fill('#mtW', 'Pool'); C('[data-a=mtsave]'); C('[data-a=mtedit]'); check('places you used are offered', 'North track' in pg.inner_text('#plBody .chips')); C('#plBody [data-a=mtdel]'); check('remove one day only', E("Object.keys(S.meet).length") == 4 and pg.locator('.mtc [data-a=mtedit]').inner_text().startswith('+'))
    E("S.tab='today';render()"); W(); check('Today says where to be', '0630' in pg.inner_text('.mttoday') and 'North track' in pg.inner_text('.mttoday')); check('and so does the printed week', 'North track' in E("prHtml('train',false)") and 'North track' in E("prHtml('mo',false)"))
    # send it: the message, then a Soldier's phone
    E("S.squad.name='Smith';S.custom=[{id:'c_tire',name:'Tire Flip',cat:'bodyweight',sec:'M',eq:'Tire',steps:['Flip'],cue:'Go',link:''}];EX.c_tire=Object.assign({},S.custom[0],{custom:true});S.plan[2].push({id:'c_tire',rx:'4×6',s:'M'});S.day=2;S.week=0;dyOn=true;S.tab='train';render()"); W(); C('[data-a=dysend]'); m = pg.input_value('#dyOut')
    check('message reads like a message', m.startswith('PT Wednesday, December 30\nMeet: 0630, North track\n') and 'Tire Flip, 4×6' in m and 'H2FDAY1:' in m); check('it carries nothing else about you', set(E("Object.keys(dyMake())")) == {'v', 'k', 'f', 'm', 'p'} and set(E("Object.keys(dyMake().p)")) == {'t', 'f', 'x', 'cu'})
    code = m.split('H2FDAY1:')[1].split()[0]; plan = E("JSON.stringify(S.plan[2].map(x=>[x.id,x.rx]))")
    check('on the real site it is a link to the official address', E("(()=>{const o=xsSite;xsSite=()=>APP_LINK;const t=dyMsg();xsSite=o;return t.includes('https://h2ftrainer.com/#day=')&&!t.includes('H2FDAY1:')})()"))
    q = new(u='#day=' + code); F = q.evaluate; t = q.inner_text('#cmBody'); check('link: who, when, where and what, before anything changes', 'From Smith' in t and '0630' in t and 'North track' in t and 'Tire Flip' in t and F("Object.keys(S.meet).length") == 0 and not F("!!EX.c_tire")); check('address is clean again', '#day' not in q.url)
    own = F("JSON.stringify(S.plan[2])"); q.click('[data-a=dyadd][data-v=all]'); q.wait_for_timeout(300); check('on the Soldier\'s calendar, own exercise included', F("JSON.stringify(S.plan[2].map(x=>[x.id,x.rx]))") == plan and F("S.meet['2026-12-30'].w") == 'North track' and F("EX.c_tire.name") == 'Tire Flip' and 'added from Smith' in q.inner_text('.dayc'))
    q.click('[data-a=plundo]'); q.wait_for_timeout(200); check('and can be undone', F("JSON.stringify(S.plan[2])") == own and F("Object.keys(S.meet).length") == 0)
    F("dyRecv(dyParse(%s))" % json.dumps('hello\n' + m)); q.click('[data-a=dyadd][data-v=m]'); q.wait_for_timeout(200); check('only the time and place', F("JSON.stringify(S.plan[2])") == own and F("S.meet['2026-12-30'].t") == '06:30')
    F("document.querySelectorAll('.sheet').forEach(x=>x.hidden=true);dyOn=false;S.meet={};S.tab='unit';render()"); q.click('#view [data-a=shhub]'); q.fill('#shIn', m); q.wait_for_timeout(500); check('pasting the message works the same', q.locator('[data-a=dyadd][data-v=all]').is_visible()); q.click('#cmBody [data-a=cmclose]'); check('No thanks changes nothing', F("Object.keys(S.meet).length") == 0)
    # circuit, stations, ruck and program days
    pg.click('#plBody [data-a=plclose]'); E("dayFmt(2,'c');S.dcir[2].rounds=5;S.rrg['2026-12-30']={k:'ruck',m:4828,lb:35,s:0};render()"); r = E("(()=>{const o=dyDec(b64o(dyMake()));return [o.p.fmt[0],o.p.dcir[0].rounds,o.p.rr[0].m]})()"); check('circuit and ruck travel', r == ['c', 5, 4828] and '5 rounds' in E("dyMsg()") and 'Ruck' in E("dyMsg()"))
    E("dayFmt(2,'s');S.dst[2]={mins:7,st:[['pu'],['gsq','plank']]};render()"); check('stations travel', E("JSON.stringify(dyDec(b64o(dyMake())).p.dst[0])") == '{"mins":7,"st":[["pu"],["gsq","plank"]]}' and 'Station 2: Goblet Squat' in E("dyMsg()"))
    E("S.prog=prBlank('Spring PT',mkey(0));S.prog.w[0].d[2].r=[{p:'M',id:'bsq',rx:'3×5',rs:''}];S.progLoaded=true;prMark();render()"); o = E("(()=>{const o=dyDec(b64o(dyMake()));return [o.p,o.pr,o.m.w]})()"); check('program day: time and place, the workout in words', o == [None, True, 'North track'] and 'Back Squat, 3×5' in E("dyMsg()")); E("dyRecv(dyDec(b64o(dyMake())))"); W(); check('and says the workout is in the program', '8-week program' in pg.inner_text('#cmBody') and pg.locator('#cmBody [data-a=dyadd]').count() == 1); E("document.getElementById('cmSheet').hidden=true")
    # the week plan and the backup carry places too
    E("prUnmark();S.prog=null;render()"); x = E("JSON.stringify(ptMake())"); G = new(); G.evaluate("c=>{S.meet['2026-12-31']={t:'',w:'Old place',n:''};ptPend=ptClean(JSON.parse(c));sqMode='pt';sqShow()}", x); check('week plan shows it before loading', 'Meet 0630, North track' in G.inner_text('#sqBody') if G.locator('#sqBody').count() else 'Meet 0630' in G.inner_text('#sqSheet')); G.click('[data-a=ptapply]'); G.click('[data-a=ptapply]'); G.wait_for_timeout(300)
    check('week plan sets it, an old place does not stay behind', G.evaluate("S.meet['2026-12-30'].w") == 'North track' and not G.evaluate("!!S.meet['2026-12-31']")); check('backup keeps it', E("cleanBackup(makeBackup()).meet['2026-12-30'].w") == 'North track'); E("save()"); pg.reload(); W(900); check('and a refresh', E("S.meet['2026-12-30'].w") == 'North track')
    # bad links and old days
    enc = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).decode().rstrip('=')
    bad = [enc({'v': 1, 'k': '2027-01-02', 'm': {'w': 'Sat'}}), enc({'v': 1, 'k': '2027-13-45', 'm': {'w': 'x'}}), enc({'v': 1, 'k': '2027-01-05'}), enc({'v': 2, 'k': '2027-01-05', 'm': {'w': 'x'}}), enc([1]), 'zzzz', enc({'v': 1, 'k': '2027-01-05', 'p': {'t': 'nope', 'x': 5}})]
    check('broken links do nothing', E("a=>a.every(c=>dyDec(c)===null)", bad)); E("c=>dyRecv(dyDec(c))", enc({'v': 1, 'k': '2027-01-05', 'f': '<img src=x onerror=alert(1)>', 'm': {'t': '99:99', 'w': '<script>1</script>' + 'x' * 200, 'n': 5}})); W(); check('a nasty link is only text', E("document.querySelectorAll('#cmBody img,#cmBody script').length") == 0 and E("dyIn.m.t===''&&dyIn.m.w.length===60&&dyIn.m.n===''"))
    E("c=>dyRecv(dyDec(c))", enc({'v': 1, 'k': '2026-12-29', 'm': {'w': 'x'}})); W(); check('a day that is over cannot be added', pg.locator('#cmBody [data-a=dyadd]').count() == 0 and 'over' in pg.inner_text('#cmBody')); E("document.getElementById('cmSheet').hidden=true")
    # sizes
    for w, h in ((320, 640), (390, 844), (1366, 820)):
        s = new(w, h); s.evaluate("S.meet[today()]={t:'06:30',w:'The very long name of a place that goes on and on for a while',n:'Water'};dyOn=true;S.tab='train';S.day=2;render()"); s.wait_for_timeout(200)
        tiny = s.evaluate("[...document.querySelectorAll('.dytop button,.dayc button,.mtc button')].filter(x=>x.offsetWidth&&x.getBoundingClientRect().height<43.5).map(x=>x.textContent+Math.round(x.getBoundingClientRect().height))"); check(f'{w}: day fits, buttons big enough {tiny}', not s.evaluate("document.documentElement.scrollWidth>innerWidth") and not tiny); s.close()
    check(f'no page errors {errs[:2]}', not errs); b.close()
print('RESULT ' + ('OK' if not fails else 'FAIL %d' % len(fails))); sys.exit(1 if fails else 0)
