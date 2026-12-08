# Shared pieces of the focused test suites (a11y_t, pentest_t, coll_t, scanfail_t, auth_t).
# Headless Chrome, offline: only the app itself is served, outside services are answered by fakes or refused.
# Every suite takes:  --slow (processor 6× slower)   --selftest (re-introduces real bugs, each one must be caught)   --root DIR
import functools, http.server, json, re, sys, threading, time, os
from playwright.sync_api import sync_playwright

ARGS = sys.argv[1:]
ROOT = ARGS[ARGS.index('--root') + 1] if '--root' in ARGS else '.'
SLOW = '--slow' in ARGS or os.environ.get('SLOWCPU') == '1'
SELFTEST = '--selftest' in ARGS
ONLY = ARGS[ARGS.index('--only') + 1] if '--only' in ARGS else None

class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
_srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Quiet, directory=ROOT))
threading.Thread(target=_srv.serve_forever, daemon=True).start()
ORIGIN = f'http://127.0.0.1:{_srv.server_port}'
BASE = ORIGIN + '/index.html'

CHART_STUB = 'window.Chart=class{constructor(c,o){this.c=c}destroy(){}update(){}};'

def entry(i, **kw):
    e = {'uid': f'u{i}', 'cardId': f'sv0{i % 9 + 1}-{i:03}', 'lang': 'fr', 'name': f'Carte {i}', 'setId': f'sv0{i % 9 + 1}',
         'setName': f'Extension numéro {i % 9}', 'localId': f'{i:03}', 'official': 165, 'status': 'owned', 'qty': 1, 'variant': 'normal',
         'cond': 'NM', 'added': 1_700_000_000_000 + i, 'price': {'value': round(1 + i * 1.37, 2), 'updated': '2026-11-25'},
         'hist': [{'d': '2026-11-01', 'v': round(1.5 + i, 2)}, {'d': '2026-11-25', 'v': round(1 + i * 1.37, 2)}]}
    e.update(kw); return e

_PNG = bytes.fromhex('89504e470d0a1a0a0000000d4948445200000001000000010806000000'
                     '1f15c4890000000d49444154789c6360f8cfc0f01f0005000201e2b4c2e40000000049454e44ae426082')
def card_pictures(route):   # fake card pictures (TCGdex assets): a 1-pixel PNG, so that pictures exist in the page
    route.fulfill(status=200, content_type='image/png', body=_PNG)

def tcgdex(route):
    """Fake TCGdex: sets, card list and card details."""
    u = route.request.url
    m = re.search(r'/v2/(fr|en|ja)/cards/([^/?]+)$', u)
    if m:
        cid = m.group(2)
        body = {'id': cid, 'localId': cid.split('-')[-1], 'name': 'Carte ' + str(int(cid.split('-')[-1]) if cid.split('-')[-1].isdigit() else cid),
                'image': f'https://assets.tcgdex.net/{m.group(1)}/sv/{cid.split("-")[0]}/{cid.split("-")[-1]}',
                'rarity': 'Rare', 'illustrator': 'Test', 'set': {'id': cid.split('-')[0], 'name': 'Extension test', 'cardCount': {'official': 165, 'total': 200}},
                'variants': {'normal': True, 'reverse': True, 'holo': False},
                'pricing': {'cardmarket': {'trend': 12.5, 'low': 9, 'avg7': 12.2, 'avg30': 13, 'updated': '2026-11-25'}}}
    elif re.search(r'/v2/\w+/sets$', u): body = [{'id': f'sv0{i}', 'name': f'Extension numéro {i}', 'cardCount': {'official': 165, 'total': 200}} for i in range(1, 10)]
    elif '/series/' in u: body = {'sets': []}
    elif re.search(r'/v2/\w+/cards$', u): body = [{'id': f'sv0{i % 9 + 1}-{i:03}', 'localId': f'{i:03}', 'name': f'Carte {i}'} for i in range(200)]
    else: return route.abort()
    route.fulfill(status=200, content_type='application/json', body=json.dumps(body))

class Suite:
    """One run of a suite: a browser, the list of failures, and optionally a sabotage of the code (js/*.js, i18n.js, icons.js) / CSS (selftest)."""
    def __init__(self, pw, patch=None, quiet=False):
        self.b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        self.patch, self.quiet, self.fails = patch or {}, quiet, []
        code = ''.join(open(f'{ROOT}/{f}', encoding='utf-8').read() for f in ['i18n.js', 'icons.js'] + sorted('js/' + f for f in os.listdir(f'{ROOT}/js') if f.endswith('.js')))
        for x, _ in self.patch.get('js', []):
            if x not in code: self.fails.append('run: sabotage not found in the code files: ' + x[:70])

    def check(self, ok, what):
        if not self.quiet: print(('OK   ' if ok else 'FAIL ') + what, flush=True)
        if not ok: self.fails.append(what)
        return ok

    def page(self, vw=412, vh=915, settings=None, coll=None, seed=None, hash='collection', init='', fakes=None,
             bypass_csp=False, wait=True, url=None, before=None, scan=True):
        """A fresh browser context with the app open. seed: extra localStorage keys (written once, before the app starts).
        fakes: {url part: handler(route)}. before(pg): runs on a same-origin blank page before the app is opened (e.g. to fill IndexedDB)."""
        ctx = self.b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, has_touch=vw < 800, is_mobile=vw < 800,
                                 service_workers='block', bypass_csp=bypass_csp, accept_downloads=True)
        pg = ctx.new_page(); pg.errs = []
        pg.on('pageerror', lambda e: pg.errs.append(str(e)))
        fakes = {'api.tcgdex.net': tcgdex, 'assets.tcgdex.net': card_pictures, **(fakes or {})}
        def router(route):
            u = route.request.url
            if u.startswith(ORIGIN):
                if self.patch.get('js') and re.search(r'/(js/\w+|i18n|icons)\.js', u):   # code files (js/*.js, texts in i18n.js, drawings in icons.js)
                    r = route.fetch(); body = r.text()
                    for a, z in self.patch['js']:
                        if a in body: body = body.replace(a, z, 1)
                    return route.fulfill(response=r, body=body)
                if '/hashes/' in u and not self.patch.get('hashes'): return route.abort()   # no picture fingerprints: tests stay deterministic
                return route.continue_()
            for k, h in fakes.items():
                if k in u: return h(route)
            return route.abort()
        pg.route('**/*', router)
        if SLOW: ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': 6})
        if before:
            pg.goto(ORIGIN + '/manifest.json'); before(pg)
        if coll is not None or settings is not None or seed:
            st = {'pf_tour': 1, 'pf_news': 99, 'pf_settings': {'lang': 'fr', 'lastRefresh': 9e12, **(settings or {})}}
            if coll is not None: st['pf_collection'] = coll
            st.update(seed or {})
            raw = ''.join(f'localStorage.setItem({json.dumps(k)},{json.dumps(v if isinstance(v, str) else json.dumps(v))});' for k, v in st.items() if v is not None)
            pg.add_init_script('if(!sessionStorage.getItem("seeded")){sessionStorage.setItem("seeded",1);' + raw + '}')
        pg.add_init_script(CHART_STUB + init)
        pg.goto(url or (BASE + '#' + hash))
        if wait: self.ready(pg, scan=scan)
        css = self.patch.get('css')
        if css:
            pg.add_style_tag(content=css); pg.css = css
        return ctx, pg

    def ready(self, pg, timeout=None, scan=True):
        pg.wait_for_function('!document.getElementById("splash")', timeout=timeout or (60000 if SLOW else 20000))
        # scan et gradation sont chargés à la demande (8 déc. 2026) : chargés ici d'emblée, pour que les suites les appellent comme avant ;
        # scan=False : vrai démarrage (decoupage_t vérifie le chargement à la demande lui-même)
        if scan: pg.evaluate('typeof lazyScan==="function"?lazyScan():0')
        if self.patch.get('css'): pg.add_style_tag(content=self.patch['css'])

    def errors(self, pg, where, journal=True):
        """Script errors of the page; journal=False when the test provoked logged failures on purpose (network cut…)."""
        log = json.loads(pg.evaluate("localStorage.getItem('pf_errlog')||'[]'") or '[]') if journal else []
        # lignes 'scan' : diagnostic du scan en direct (pourquoi la photo ne part pas, résumé), pas des erreurs
        errs = pg.errs + ['journal: ' + x.get('m', '') for x in log if isinstance(x, dict) and x.get('s') != 'scan']
        self.check(not errs, f'{where}: no script error' + ('' if not errs else ' — ' + ' | '.join(errs)[:400]))
        pg.errs.clear(); pg.evaluate("localStorage.removeItem('pf_errlog')")

    def close(self): self.b.close()

def main(title, body, sabotages):
    """body(suite, only) runs the checks (only = name of one section, or None for all).
    sabotages: {name: {'js': [(old, new)], 'css': '...', 'only': section}} — each one must make at least one check fail."""
    t0 = time.time()
    with sync_playwright() as pw:
        if SELFTEST:
            missed = ran = 0
            for name, sab in sabotages.items():
                # --only: one sabotage by its name, or every sabotage of one section
                if ONLY and name != ONLY and sab.get('only') != ONLY: continue
                ran += 1
                s = Suite(pw, sab, quiet=True)
                try: body(s, sab.get('only'))
                except Exception as ex: s.fails.append('run: ' + str(ex).split('\n')[0])
                s.close()
                hit = [f for f in s.fails if not f.startswith('run: sabotage not found')]
                print(('caught ' if hit else 'MISSED ') + f'{name:14} ' + (hit[0][:120] if hit else (s.fails[0][:120] if s.fails else '')), flush=True)
                missed += not hit
            if not ran:   # nothing tried is not a success (« --only prix » used to say « every sabotage was caught »)
                print(f'\n{title} selftest: no sabotage matches --only {ONLY}'); sys.exit(1)
            print(f'\n{title} selftest: ' + ('every sabotage was caught' if not missed else f'{missed} sabotage(s) missed') + f' ({int(time.time() - t0)} s)')
            sys.exit(1 if missed else 0)
        s = Suite(pw)
        try: body(s, ONLY)
        except Exception as ex: s.check(False, 'the test could not finish: ' + str(ex).split('\n')[0])
        s.close()
    print(f'\n===== {title}: {len(s.fails)} problème(s) ({int(time.time() - t0)} s){" — processeur ×6" if SLOW else ""} =====')
    for f in s.fails: print('  - ' + f)
    _srv.shutdown()
    sys.exit(1 if s.fails else 0)
