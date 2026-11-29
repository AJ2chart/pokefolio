# Service worker with a real browser: the app opens offline, with its code AND its styles, after a first install and after updates.
#   python3 tests/sw_t.py --ref <folder of the previous published version> [--selftest]
# 1. first install of this version, then offline
# 2. previous version installed → this version published → the app is simply reopened (online), then offline
# 3. previous version installed → this version published → « Update » in the previous app, then offline
# 4. this version installed → a next version published → « Update », then offline; files of the older version removed from the cache
# --selftest: styles.css not kept by the service worker, applyUpdate not storing styles.css: each must be caught.
import functools, http.server, os, re, shutil, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ARGS = sys.argv[1:]
REF = ARGS[ARGS.index('--ref') + 1] if '--ref' in ARGS else None
CUR = os.path.abspath(ARGS[ARGS.index('--root') + 1] if '--root' in ARGS else '.')
if not REF: sys.exit('usage: python3 tests/sw_t.py --ref <folder of the previous published version> [--selftest]')
SKIP = shutil.ignore_patterns('.git', 'tests', 'hashes', 'supabase', 'tools', '*.md', '__pycache__', 'node_modules')
ver = lambda root: re.search(r'name="app-version" content="([^"]+)"', open(f'{root}/index.html', encoding='utf-8').read()).group(1)

class Server:   # one origin whose served folder can be switched (= publishing a new version)
    def __init__(self):
        srv = self; self.root = None
        class H(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a): pass
            def translate_path(self, path):
                self.directory = srv.root; return super().translate_path(path)
            def end_headers(self):
                self.send_header('Cache-Control', 'no-cache'); super().end_headers()
        self._start(H)
    def publish(self, root):   # like a deployment: every file gets today's date (else the browser may be told « 304, not modified »)
        import time; now = max(time.time(), getattr(self, 'last', 0) + 2); self.last = now   # HTTP dates count whole seconds
        for d, _, fs in os.walk(root):
            for f in fs: os.utime(os.path.join(d, f), (now, now))
        self.root = root
    def _start(self, H):
        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.httpd.server_port}/'
        return self

def make_copy(src, version=None, patches=()):
    d = tempfile.mkdtemp(prefix='gv-'); shutil.copytree(src, d, dirs_exist_ok=True, ignore=SKIP)
    old = ver(src)
    for f in os.listdir(d):
        if f.endswith(('.html', '.js', '.css')):
            p = os.path.join(d, f); s = open(p, encoding='utf-8').read()
            if version: s = s.replace(old, version)
            for file, a, z in patches:
                if f == file: assert a in s, a; s = s.replace(a, z)
            open(p, 'w', encoding='utf-8').write(s)
    return d

CACHED = "async()=>{const out=[];for(const k of await caches.keys()){const c=await caches.open(k);for(const r of await c.keys()){const u=new URL(r.url);out.push(k+' '+u.pathname.split('/').pop()+u.search)}}return out}"
LOOK = """()=>({v:document.querySelector('meta[name=app-version]')?.content,bg:getComputedStyle(document.body).backgroundColor,
  tabs:document.querySelectorAll('#tabbar a').length,tabDisplay:document.getElementById('tabbar')?getComputedStyle(document.getElementById('tabbar')).display:null,
  sheets:[...document.styleSheets].filter(s=>{try{return s.href&&s.href.includes('styles.css')&&s.cssRules.length>100}catch(e){return false}}).length})"""

def run(cur_patches=()):
    fails = []
    def check(ok, what):
        if not ok: fails.append(what)
        print(('OK   ' if ok else 'FAIL ') + what, flush=True)
    # published versions are simulated with made-up numbers, always above the previous version (this branch may still carry its number)
    cur_v, next_v = '2099.06.30-500', '2099.12.31-999'
    cur = make_copy(CUR, version=cur_v, patches=cur_patches); nxt = make_copy(cur, version=next_v); old = make_copy(REF)
    V = {'old': ver(old), 'cur': ver(cur), 'next': next_v}
    srv = Server()
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        def fresh(root):
            srv.publish(root)
            ctx = b.new_context(service_workers='allow', viewport={'width': 412, 'height': 915})
            ctx.route('**/*', lambda r, req=None: r.continue_() if r.request.url.startswith(srv.url) else r.abort())
            ctx.add_init_script("try{localStorage.setItem('pf_tour','1');localStorage.setItem('pf_news','99')}catch(e){}")
            pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
            return ctx, pg
        def open_app(pg, wait_v=None):
            pg.goto(srv.url + 'index.html#collection'); pg.wait_for_function('!document.getElementById("splash")', timeout=30000)
            if wait_v: pg.wait_for_function(f'document.querySelector("meta[name=app-version]").content==="{wait_v}"', timeout=5000)
        def install(pg):   # the app registers its worker on https only: do it here, then wait until the page and its files are cached
            pg.evaluate("navigator.serviceWorker.register('sw.js')")
            pg.wait_for_function("navigator.serviceWorker.getRegistration().then(r=>!!(r&&r.active&&r.active.state==='activated'&&navigator.serviceWorker.controller))", timeout=20000, polling=200)
        def wait_cached(pg, names, timeout=20000):
            try: pg.wait_for_function(f"(async()=>{{const l=await ({CACHED})();return {names!r}.every(n=>l.some(x=>x.endsWith(' '+n)))}})()", timeout=timeout, polling=300); return True
            except Exception: return False
        def offline(ctx, pg, label, want):
            ctx.set_offline(True)
            try:
                pg.reload(); pg.wait_for_function('!document.getElementById("splash")', timeout=20000); pg.wait_for_timeout(500)
                look = pg.evaluate(LOOK)
                check(look['v'] == want, f'{label}: opens offline at version {want} ({look["v"]})')
                check(look['sheets'] == 1 and look['bg'] not in ('rgba(0, 0, 0, 0)', 'rgb(255, 255, 255)') and look['tabs'] == 5 and look['tabDisplay'] != 'none',
                      f'{label}: offline page has its styles and its tabs {look}')
            except Exception as ex: check(False, f'{label}: offline opening failed — {str(ex).splitlines()[0]}')
            ctx.set_offline(False)
        files = lambda v: [f'{n}?v={v}' for n in ('styles.css', 'boot.js', 'i18n.js', 'icons.js', 'app.js')]

        # 1. first install
        ctx, pg = fresh(cur); open_app(pg); install(pg)
        check(wait_cached(pg, ['index.html'] + files(V['cur'])), '1. first install: the page and its 5 files (styles.css included) are cached')
        open_app(pg)   # next launch (online), then offline
        offline(ctx, pg, '1. first install', V['cur']); ctx.close()

        # 2 and 3. previous version installed, this one published. The browser updates the worker itself, sometimes much later:
        # until then, the previous worker serves the new page, so the new page must have stored its own files (styles.css!) for offline.
        for how in ('reopened', 'update button'):
            ctx, pg = fresh(old); open_app(pg); install(pg); wait_cached(pg, ['index.html', f'app.js?v={V["old"]}'])
            srv.publish(cur)
            if how == 'reopened':
                open_app(pg)                    # still the previous version (opened from the cache, the new page is fetched behind)
                pg.wait_for_timeout(1500); open_app(pg)   # next opening: the new version
            else:
                pg.evaluate('checkUpdate(true)'); pg.wait_for_function('!!updReady', timeout=10000)
                with pg.expect_navigation(timeout=20000): pg.evaluate('applyUpdate()')
                pg.wait_for_function('!document.getElementById("splash")', timeout=30000)
            check(pg.evaluate("document.querySelector('meta[name=app-version]').content") == V['cur'], f'2/3. previous → this version ({how}): the new version is shown online')
            check(wait_cached(pg, ['index.html'] + files(V['cur']), 15000), f'2/3. previous → this version ({how}): this version\'s 5 files are cached (styles.css included)')
            offline(ctx, pg, f'2/3. previous → this version ({how})', V['cur'])
            if pg.errs: check(False, f'2/3 ({how}): script errors ' + ' | '.join(pg.errs)[:300])
            ctx.close()

        # 4. this version installed, a next one published, « Update »
        ctx, pg = fresh(cur); open_app(pg); install(pg); wait_cached(pg, ['index.html'] + files(V['cur']))
        srv.publish(nxt)
        pg.evaluate('checkUpdate(true)'); pg.wait_for_function('!!updReady', timeout=10000)
        with pg.expect_navigation(timeout=20000): pg.evaluate('applyUpdate()')
        pg.wait_for_function('!document.getElementById("splash")', timeout=30000)
        check(pg.evaluate("document.querySelector('meta[name=app-version]').content") == V['next'], '4. Update: the next version is shown right away')
        check(wait_cached(pg, ['index.html'] + files(V['next']), 30000), '4. Update: the next version\'s 5 files are cached (styles.css stored by applyUpdate)')
        offline(ctx, pg, '4. this → next version (update button)', V['next'])
        open_app(pg); pg.wait_for_timeout(1500)   # online opening: the worker refreshes the page and drops files no longer named
        left = [x for x in pg.evaluate(CACHED) if f'?v={V["cur"]}' in x]
        check(not left, f'4. older version\'s files removed from the cache {left}')
        if pg.errs: check(False, '4: script errors ' + ' | '.join(pg.errs)[:300])
        ctx.close(); b.close()
    srv.httpd.shutdown()
    for d in (cur, nxt, old): shutil.rmtree(d, ignore_errors=True)
    return fails

if '--selftest' in ARGS:
    cases = {'css not kept by the worker': [('sw.js', '|link rel="stylesheet" href', '')],
             'applyUpdate without styles': [('app.js', '<(?:script src|link rel="stylesheet" href)="([^":]+)"/g', '<script src="([^":]+)"/g')]}
    missed = 0
    for name, p in cases.items():
        print(f'--- sabotage: {name}'); f = run(p)
        print(('caught ' if f else 'MISSED ') + name + (': ' + f[0][:120] if f else '')); missed += not f
    print('\nsw selftest: ' + ('every sabotage was caught' if not missed else f'{missed} missed')); sys.exit(1 if missed else 0)
fails = run()
print(f'\n===== Service worker (sw_t): {len(fails)} problème(s) =====')
for f in fails: print('  - ' + f)
sys.exit(1 if fails else 0)
