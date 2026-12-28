"""Loaded by run_all.py into every test: the browser can reach this copy of the app and nothing else, so tests give the
same answer on every machine and never touch the real server."""
try:
    from playwright.sync_api import BrowserType
    _launch = BrowserType.launch
    def launch(self, **k):
        k['args'] = list(k.get('args') or []) + ['--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost', '--no-proxy-server']
        return _launch(self, **k)
    BrowserType.launch = launch
except ImportError: pass
