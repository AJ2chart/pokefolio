# Service worker with a real browser: the app opens offline, with its code AND its styles, after a first install and after updates.
#   python3 tests/sw_t.py [--selftest]
# 1. first install of this version, then offline
# 4. this version installed → a next version published → « Update », then offline; files of the older version removed from the cache
# 4b. « Update » stores the new page and all its files (styles.css included) BEFORE reloading (reload blocked in a copy)
# 5. the new page served by a worker that does not know styles.css (an older worker the browser has not replaced yet, as after an
#    update made by v-152): the page stores its own missing files once online, so it still opens offline with its styles
# 6. OpenCV (gradation, js/trouver.js; a small stand-in served locally): not downloaded when the app opens, downloaded once at the first use,
#    then kept: next launch, new cache number of the worker, offline. The address in js/trouver.js and in sw.js is the same.
# --selftest: OpenCV loaded at opening, not kept, dropped with the old cache, other address in the worker;
#             styles.css not kept by the worker, applyUpdate not storing styles.css, page not storing its missing files: each must be caught.
import base64, functools, hashlib, http.server, os, re, shutil, subprocess, sys, tempfile, threading
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright

ARGS = sys.argv[1:]
CUR = os.path.abspath(ARGS[ARGS.index('--root') + 1] if '--root' in ARGS else '.')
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
    for f in [os.path.relpath(os.path.join(r, n), d) for r, _, ns in os.walk(d) for n in ns]:   # js/ included (file = path from the root)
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

class Cdn:   # stand-in for jsDelivr: another origin, counts the downloads of OpenCV, never kept by the browser's own cache
    BODY = b'window.cv={Mat:function(){},standIn:1};'
    def __init__(self):
        cdn = self; self.hits = 0
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                if self.path.endswith('/opencv.js'): cdn.hits += 1
                self.send_response(200 if self.path.endswith('/opencv.js') else 404)
                for k, v in (('Access-Control-Allow-Origin', '*'), ('Cache-Control', 'no-store'), ('Content-Type', 'application/javascript')): self.send_header(k, v)
                self.end_headers(); self.wfile.write(cdn.BODY)
        self.httpd = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.url = f'http://127.0.0.1:{self.httpd.server_port}'
        self.sri = 'sha384-' + base64.b64encode(hashlib.sha384(self.BODY).digest()).decode()

def run(cur_patches=()):
    fails = []
    def check(ok, what):
        if not ok: fails.append(what)
        print(('OK   ' if ok else 'FAIL ') + what, flush=True)
    # published versions are simulated with made-up numbers, always above the previous version (this branch may still carry its number)
    cur_v, next_v = '2099.06.30-500', '2099.12.31-999'
    cur = make_copy(CUR, version=cur_v, patches=cur_patches); nxt = make_copy(cur, version=next_v)
    cur_noreload = make_copy(cur, patches=[('js/demarrage.js', '  location.reload();\n}', '  window.__reloaded=1;\n}')])
    # a worker of the old model: keeps only scripts (no <link rel="stylesheet">, no .css), under the previous cache name
    # (read from sw.js: the cache number goes up with releases, the test must not break each time)
    cache_n = int(re.search(r"const CACHE = 'gleamvault-v(\d+)';", open(f'{CUR}/sw.js', encoding='utf-8').read()).group(1))
    cur_oldsw = make_copy(CUR, version=cur_v, patches=[p for p in cur_patches if p[0].startswith('js/')] + [('sw.js', '<(?:script src|link rel="stylesheet" href)="([^":]+)"', '<script src="([^":]+)"'),
                                        ('sw.js', '\\.(js|css)$', '\\.js$'),
                                        ('sw.js', f"const CACHE = 'gleamvault-v{cache_n}';", f"const CACHE = 'gleamvault-v{cache_n - 1}';")])
    V = {'cur': ver(cur), 'next': next_v}
    srv = Server()
    with sync_playwright() as pw:
        # outside sites are made unreachable by the browser itself: intercepting requests (page.route) would make the test browser
        # bypass the service worker for online pages, which a real phone never does
        b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
        def fresh(root):
            srv.publish(root)
            ctx = b.new_context(service_workers='allow', viewport={'width': 412, 'height': 915})
            ctx.add_init_script("try{localStorage.setItem('pf_tour','1');localStorage.setItem('pf_news','99')}catch(e){}")
            pg = ctx.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
            return ctx, pg
        def open_app(pg, wait_v=None):
            # opening again = a real reload (going to the very same address with its #… is only a jump inside the page, nothing reloads)
            if pg.url.startswith(srv.url): pg.reload()
            else: pg.goto(srv.url + 'index.html#collection')
            pg.wait_for_function('!document.getElementById("splash")', timeout=30000)
            if wait_v: pg.wait_for_function(f'document.querySelector("meta[name=app-version]").content==="{wait_v}"', timeout=5000)
        def until(pg, js, timeout):   # repeats an (async) check until it is true; wait_for_function would take the promise itself for « true »
            import time; end = time.time() + timeout / 1000
            while True:
                if pg.evaluate(js): return True
                if time.time() > end: return False
                pg.wait_for_timeout(250)
        def install(pg):   # the app registers its worker on https only: do it here, then wait until it is active and controls the page
            pg.evaluate("navigator.serviceWorker.register('sw.js')")
            until(pg, "navigator.serviceWorker.getRegistration().then(r=>!!(r&&r.active&&r.active.state==='activated'&&navigator.serviceWorker.controller))", 20000)
        def wait_cached(pg, names, timeout=20000):
            return until(pg, f"(async()=>{{const l=await ({CACHED})();return {names!r}.every(n=>l.some(x=>x.endsWith(' '+n)))}})()", timeout)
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
        # every file of the app named by the page with ?v= (styles.css first, then boot.js, i18n.js, icons.js, js/*.js), by its name as cached
        page_files = [os.path.basename(f) for f in re.findall(r'<(?:script src|link rel="stylesheet" href)="([^":?]+)\?v=', open(f'{CUR}/index.html', encoding='utf-8').read())]
        files = lambda v: [f'{n}?v={v}' for n in page_files]

        # 1. first install
        ctx, pg = fresh(cur); open_app(pg); install(pg)
        check(wait_cached(pg, ['index.html'] + files(V['cur'])), f'1. first install: the page and its {len(page_files)} files (styles.css included) are cached')
        open_app(pg)   # next launch (online), then offline
        offline(ctx, pg, '1. first install', V['cur']); ctx.close()

        # 4. this version installed, a next one published, « Update »
        ctx, pg = fresh(cur); open_app(pg); install(pg); wait_cached(pg, ['index.html'] + files(V['cur']))
        srv.publish(nxt)
        pg.evaluate('checkUpdate(true)'); pg.wait_for_function('!!updReady', timeout=10000)
        with pg.expect_navigation(timeout=20000): pg.evaluate('applyUpdate()')
        pg.wait_for_function('!document.getElementById("splash")', timeout=30000)
        check(pg.evaluate("document.querySelector('meta[name=app-version]').content") == V['next'], '4. Update: the next version is shown right away')
        check(wait_cached(pg, ['index.html'] + files(V['next']), 30000), f'4. Update: the next version\'s {len(page_files)} files are cached (styles.css stored by applyUpdate)')
        offline(ctx, pg, '4. this → next version (update button)', V['next'])
        open_app(pg); pg.wait_for_timeout(1500)   # online opening: the worker refreshes the page and drops files no longer named
        left = [x for x in pg.evaluate(CACHED) if f'?v={V["cur"]}' in x]
        check(not left, f'4. older version\'s files removed from the cache {left}')
        if pg.errs: check(False, '4: script errors ' + ' | '.join(pg.errs)[:300])
        ctx.close()

        # 4b. « Update » stores everything before reloading
        ctx, pg = fresh(cur_noreload); open_app(pg); install(pg); wait_cached(pg, ['index.html'] + files(V['cur']))
        srv.publish(nxt)
        pg.evaluate('checkUpdate(true)'); pg.wait_for_function('!!updReady', timeout=10000); pg.evaluate('applyUpdate()')
        check(until(pg, 'window.__reloaded===1', 15000), '4b. (set-up) applyUpdate ran up to the reload')
        got = pg.evaluate(CACHED)
        miss = [n for n in files(V['next']) if not any(x.endswith(' ' + n) for x in got)]
        check(not miss, f'4b. Update stores the next version\'s {len(page_files)} files before reloading (missing: {miss})')
        ctx.close()

        # 5. new page, older worker that does not know styles.css
        ctx, pg = fresh(cur_oldsw); open_app(pg); install(pg); wait_cached(pg, ['index.html'] + files(V['cur'])[1:])
        open_app(pg)   # next opening, online: the page stores its missing styles.css
        check(wait_cached(pg, [f'styles.css?v={V["cur"]}'], 15000), '5. with an older worker, the page stores its own styles.css in the cache')
        offline(ctx, pg, '5. new page, older worker', V['cur'])
        if pg.errs: check(False, '5: script errors ' + ' | '.join(pg.errs)[:300])
        ctx.close()

        # 6. OpenCV: nothing at opening, one download at the first use, then kept
        txt = lambda f: open(f'{cur}/{f}', encoding='utf-8').read()
        src, sri = (re.search(rf"const {k}='([^']+)'", txt('js/trouver.js')).group(1) for k in ('LF_SRC', 'LF_SRI'))
        check(f"const OPENCV = '{src}'" in txt('sw.js'), '6. OpenCV: same address in js/trouver.js and in sw.js')
        cdn = Cdn(); jsd = 'https://cdn.jsdelivr.net'
        ocv = make_copy(cur, patches=[('index.html', jsd, f'{jsd} {cdn.url}'), ('js/trouver.js', jsd, cdn.url), ('js/trouver.js', sri, cdn.sri),
                                      ('sw.js', f"const OPENCV = '{jsd}", f"const OPENCV = '{cdn.url}")])
        ocv2 = make_copy(ocv, patches=[('sw.js', f"'gleamvault-v{cache_n}'", f"'gleamvault-v{cache_n + 1}'")])
        load = "lfLoad().then(()=>LF_CV&&LF_CV.standIn===1,e=>String(e))"
        ctx, pg = fresh(ocv); open_app(pg); install(pg); open_app(pg); pg.wait_for_timeout(1500)
        check(cdn.hits == 0, f'6. OpenCV: nothing downloaded when the app opens ({cdn.hits})')
        got = pg.evaluate(load); check(got is True and cdn.hits == 1, f'6. OpenCV: downloaded at the first use ({got}, {cdn.hits} download)')
        wait_cached(pg, ['opencv.js'], 5000); open_app(pg); got = pg.evaluate(load); pg.wait_for_timeout(500)
        check(got is True and cdn.hits == 1, f'6. OpenCV: not downloaded again at the next launch ({got}, {cdn.hits} download(s))')
        srv.publish(ocv2); pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update())")
        check(until(pg, f"caches.keys().then(l=>l.includes('gleamvault-v{cache_n + 1}')&&!l.includes('gleamvault-v{cache_n}'))", 20000), '6. (set-up) new cache number in place')
        app_cache = pg.evaluate("caches.keys().then(l=>l.filter(n=>n.startsWith('gleamvault-')))")
        check(app_cache == [f'gleamvault-v{cache_n + 1}'], f'6. only the app\'s cache is named gleamvault- (js/demarrage.js takes the first one) {app_cache}')
        open_app(pg); ctx.set_offline(True); got = pg.evaluate(load)
        check(got is True and cdn.hits == 1, f'6. OpenCV: still there offline after a new cache number ({got}, {cdn.hits} download(s))')
        if pg.errs: check(False, '6: script errors ' + ' | '.join(pg.errs)[:300])
        ctx.close(); b.close(); cdn.httpd.shutdown()
    srv.httpd.shutdown()
    for d in (cur, nxt, cur_noreload, cur_oldsw, ocv, ocv2): shutil.rmtree(d, ignore_errors=True)
    return fails

if '--selftest' in ARGS:
    cases = {'OpenCV loaded at opening': [('js/trouver.js', 'const lfFree=', 'setTimeout(()=>lfLoad().catch(()=>{}),0);\nconst lfFree=')],
             'OpenCV not kept': [('sw.js', 'if (req.url === OPENCV)', 'if (false)')],
             'OpenCV dropped with the old cache': [('sw.js', ' && k !== OPENCV_CACHE', '')],
             'OpenCV: other address in the worker': [('sw.js', 'opencv-js@4.11.0-release.1/', 'opencv-js@4.10.0-release.1/')],
             'css not kept by the worker': [('sw.js', '|link rel="stylesheet" href', '')],
             'applyUpdate without styles': [('js/demarrage.js', '<(?:script src|link rel="stylesheet" href)="([^":]+)"/g', '<script src="([^":]+)"/g')],
             'page not repairing the cache': [('js/demarrage.js', "await c.match(u.href))continue;const r=await fetch(u.href);if(r.ok)await c.put(u.href,r)", "await c.match(u.href)||1)continue;")]}
    if '--case' in ARGS: sys.exit(1 if run(cases[ARGS[ARGS.index('--case') + 1]]) else 0)   # one sabotage, in its own process
    def one(name):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), *ARGS, '--case', name], capture_output=True, text=True)
        return name, r, re.findall(r'^FAIL (.*)', r.stdout, re.M)
    missed = 0
    with ThreadPoolExecutor(3) as ex:   # 3 browsers at once
        for name, r, f in ex.map(one, cases):
            if not f and r.returncode: f = ['stopped by an error: ' + (r.stderr.strip().split('\n') or [''])[-1]]   # the bug broke the run itself
            print(('caught ' if f else 'MISSED ') + name + (': ' + f[0][:120] if f else ''), flush=True); missed += not f
    print('\nsw selftest: ' + ('every sabotage was caught' if not missed else f'{missed} missed')); sys.exit(1 if missed else 0)
fails = run()
print(f'\n===== Service worker (sw_t): {len(fails)} problème(s) =====')
for f in fails: print('  - ' + f)
sys.exit(1 if fails else 0)
