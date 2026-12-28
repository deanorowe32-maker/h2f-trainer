"""Runs every tests/*_test.py against a local copy of the app. Exit 0 only when all of them pass.
Usage: python3 tests/run_all.py [name-part ...]   env JOBS=2
A test that fails is run once more on its own, so a slow machine cannot block a ship; a second failure is real and
a pass on the second run is listed as flaky."""
import concurrent.futures as cf, glob, os, subprocess, sys, time, socket, threading, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Server(ThreadingHTTPServer):
    def handle_error(self, *a): pass   # a closed page is not a problem
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve():
    with socket.socket() as s:
        if s.connect_ex(('127.0.0.1', 8765)) == 0:
            sys.exit('Port 8765 is already in use. Stop that server first, or the tests could check the wrong copy.')
    h = Server(('', 8765), functools.partial(Quiet, directory=ROOT)); h.daemon_threads = True
    threading.Thread(target=h.serve_forever, daemon=True).start()
def run(path):
    t = time.time()
    try:
        r = subprocess.run([sys.executable, path], cwd=ROOT, capture_output=True, text=True, timeout=300,
                           env={**os.environ, 'PYTHONPATH': os.path.join(ROOT, 'tests', '_offline')})
        out, code = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, code = str(e.stdout or '') + '\nTIMED OUT after 300 s', 1
    lines = out.splitlines()
    # some older tests print FAIL but still exit 0, so read the output as well
    bad = [l for l in lines if l.startswith('FAIL')]
    if code == 0 and not bad and not any(l.startswith(('PASS', 'ALL PASS', 'RESULT OK', 'ok')) for l in lines): bad = ['printed no result']
    return code == 0 and not bad, bad or ([] if code == 0 else lines[-4:]), time.time() - t
def main():
    want = sys.argv[1:]
    files = [f for f in sorted(glob.glob(os.path.join(ROOT, 'tests', '*_test.py'))) if not want or any(w in f for w in want)]
    if not files: sys.exit('No tests matched.')
    serve(); t0 = time.time(); again = []
    with cf.ThreadPoolExecutor(int(os.environ.get('JOBS', '2'))) as ex:
        for f, (ok, why, s) in zip(files, ex.map(run, files)):
            print(('ok    ' if ok else 'RETRY ') + os.path.basename(f) + f'  {s:.0f}s', flush=True)
            if not ok: again.append(f)
    failed = []
    for f in again:
        ok, why, s = run(f); n = os.path.basename(f)
        print(('FLAKY ' if ok else 'FAIL  ') + n, flush=True)
        if not ok: failed.append(n); print('\n'.join('      ' + w[:300] for w in why[:8]), flush=True)
    print(f'{len(files) - len(failed)} of {len(files)} test files pass, {time.time() - t0:.0f}s'); sys.exit(1 if failed else 0)
if __name__ == '__main__': main()
