"""For tests that are not about the human check: gives the page a pass and forwards its human/ calls to the test's own
stand-in for the database.  allow(ctx_or_page, rpc)  rpc(fn, args) -> result"""
import json
H = {'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': '*', 'Content-Type': 'application/json'}
def allow(target, rpc=lambda fn, a: None):
    target.add_init_script("""(()=>{let v=null;const g=Storage.prototype.getItem;Storage.prototype.getItem=function(k){if(k==='h2f.human'){let d='';try{d=JSON.parse(g.call(this,'h2f.coach')).dev}catch(e){}return JSON.stringify({p:(Date.now()+4e7)+'.'+'a'.repeat(64),d})}return g.call(this,k)}})()""")
    def handle(r):
        if r.request.method == 'OPTIONS': return r.fulfill(status=204, headers=H)
        b = json.loads(r.request.post_data)
        if b['act'] != 'rpc' or not b.get('pass'): return r.fulfill(status=401, headers=H, body='{"error":"human"}')
        try: out, st = {'ok': rpc(b['fn'], b['args'])}, 200
        except Exception: out, st = {'error': 'server'}, 502
        r.fulfill(status=st, headers=H, body=json.dumps(out))
    target.route('**/functions/v1/human', handle)
