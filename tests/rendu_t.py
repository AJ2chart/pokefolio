# « Nothing changed on screen »: renders an older version (--ref DIR) and the current one side by side, same data, same screens,
# and compares (1) the HTML written by the app, (2) position, size and colours of every element (visible or not),
# (3) the picture of the screen, pixel by pixel. Used for code tidying (moving texts, icons, CSS to other files).
#   git worktree add /tmp/ref <commit>   then   python3 tests/rendu_t.py --ref /tmp/ref [--quick] [--selftest]
# --selftest: changes one CSS colour, one text and one picture on the current side: each must be caught.
import functools, http.server, io, json, re, sys, threading, time
from PIL import Image, ImageChops
from commun import CHART_STUB, entry, tcgdex, card_pictures, ARGS
from playwright.sync_api import sync_playwright

REF = ARGS[ARGS.index('--ref') + 1] if '--ref' in ARGS else None
CUR = ARGS[ARGS.index('--root') + 1] if '--root' in ARGS else '.'
QUICK, SELFTEST = '--quick' in ARGS, '--selftest' in ARGS
if not REF: sys.exit('usage: python3 tests/rendu_t.py --ref <folder of the older version> [--quick] [--selftest]')

class _Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
def serve(root):
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(_Q, directory=root))
    threading.Thread(target=s.serve_forever, daemon=True).start(); return f'http://127.0.0.1:{s.server_port}'

LONG = 'Dracaufeu-ex-Méga-Évolution-Illustration-Spéciale-Extrêmement-Longue'
IMG = lambda i: f'https://assets.tcgdex.net/fr/sv/sv01/{i:03}'
COLL = [entry(i, image=IMG(i), qty=1 + i % 3, buy=round(i * 0.9, 2) if i % 3 else None, lang=['fr', 'en', 'ja'][i % 3]) for i in range(24)] + [
    entry(100, name=LONG, setName='Extension au nom vraiment très très long pour tester', qty=9999, image=IMG(1)),
    entry(101, name='SansPrix', price=None, hist=[]),
    entry(102, status='wish', name='Envie 1', prio=True, image=IMG(2)),
    entry(103, status='wish', name='Envie 2', alert={'dir': 'below', 'price': 500, 'hit': 1}),
    entry(104, alert={'dir': 'above', 'price': 1, 'hit': 1}, grade={'co': 'PSA', 'g': '10', 'cert': '123'}, manual=1234.56),
    entry(105, cardId='mg:abc', name='Lightning Bolt', setId='lea', setName='Alpha', lang='en'),
    entry(106, cardId='op:OP01-001', name='Monkey.D.Luffy', setId='OP01', setName='Romance Dawn', lang='en', price=None, tcp={'normal': {'marketPrice': 3.2}}),
    entry(107, cardId='manual-x', manualCard=True, name='Carte manuelle', price=None, hist=[]),
    entry(108, myPrice={'v': 50, 'est': 40, 'src': 'ebay', 'd': '2026-11-20'}),
    entry(109, rarity='Illustration spéciale rare', price={'value': 0.43, 'updated': '2026-11-25'}, tcp={'normal': {'marketPrice': 60}}),
]
SNAPS = [{'d': f'2026-11-{d:02}', 'value': 100 + d * 3, 'cost': 80, 'count': 30} for d in range(1, 29)]

SCREENS = [('collection', "location.hash='#collection'"), ('add', "location.hash='#add'"), ('wishlist', "location.hash='#wishlist'"),
           ('value', "location.hash='#evolution'"), ('settings', "location.hash='#data'"),
           ('card sheet', "location.hash='#collection';setTimeout(()=>openEntry('u5'),30)"), ('card sheet long', "setTimeout(()=>openEntry('u100'),30)"),
           ('card sheet wish', "setTimeout(()=>openEntry('u103'),30)"), ('login', 'openLogin()'), ('sign-up', 'openSignup()'),
           ('suspect prices', 'openSuspectList()'), ('good deals', 'openDealSheet()'), ('share link', "openShareSheet('link')"),
           ('game list', 'openGameView()'), ('refresh journal', 'openRefreshLog()'), ('manual cards', 'openManualList()'),
           ('update bar', "showUpdateBar()")]
COMBOS = [(320, 568, 'dark', 'fr', False), (320, 568, 'light', 'fr', False), (412, 915, 'dark', 'fr', False), (412, 915, 'light', 'fr', False),
          (1366, 800, 'dark', 'fr', False), (1366, 800, 'light', 'fr', False), (412, 915, 'dark', 'en', False), (412, 915, 'light', 'fr', True)]
if QUICK: COMBOS = [COMBOS[2], COMBOS[5]]

DUMP = r"""()=>{
  const html=['#main','#modalRoot','header','#tabbar','.upd-bar'].map(s=>[...document.querySelectorAll(s)].map(e=>e.outerHTML).join('')).join('\n§\n')
    .replace(/\s(src|data-c|data-ok)="[^"]*"/g,m=>m.replace(/\?v=[^"&]*/g,''));
  const P=['display','position','color','background-color','background-image','font-size','font-weight','font-family','line-height','opacity','border-top-color','border-top-width','border-radius','box-shadow','text-align','visibility','z-index','transform','overflow-x','white-space'];
  const box=[];let i=0;
  for(const e of document.body.querySelectorAll('*')){if(e.closest('#splash')||/^(SCRIPT|STYLE|LINK|META|NOSCRIPT|TEMPLATE)$/.test(e.tagName))continue;const r=e.getBoundingClientRect(),cs=getComputedStyle(e);
    box.push(i+++' '+e.tagName+(e.id?'#'+e.id:'')+'.'+(typeof e.className==='string'?e.className.trim().split(/\s+/).join('.'):'')+' '+[r.x,r.y,r.width,r.height].map(v=>Math.round(v*10)/10).join(',')+' '+P.map(p=>cs.getPropertyValue(p)).join('|'))}
  for(const p of ['::before','::after'])for(const e of document.body.querySelectorAll('*')){const cs=getComputedStyle(e,p);if(cs.content&&cs.content!=='none'&&cs.content!=='normal')box.push(p+' '+e.tagName+(e.id?'#'+e.id:'')+' '+cs.content+'|'+cs.color+'|'+cs.backgroundColor+'|'+cs.width+'|'+cs.height)}
  return {html,box};
}"""

def run(cur_patch_css=None, cur_patch_js=None):
    ref_url, cur_url = serve(REF), serve(CUR)
    fails = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox', '--font-render-hinting=none', '--disable-lcd-text'])
        def open_side(base, vw, vh, theme, lang, safe, side):
            ctx = b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, has_touch=vw < 800, is_mobile=vw < 800,
                                service_workers='block', reduced_motion='reduce')
            ctx.clock.install(time=1795899600)   # same clock on both sides (relative dates, times shown), flowing normally
            pg = ctx.new_page(); pg.errs = []
            pg.on('pageerror', lambda e: pg.errs.append(str(e)))
            def router(route):
                u = route.request.url
                if u.startswith(base):
                    if side == 'cur' and cur_patch_js and (any(f'/{f}.js' in u for f in ('app', 'i18n', 'icons')) or '/js/' in u):
                        r = route.fetch(); body = r.text()
                        for a, z in cur_patch_js:
                            if a in body: body = body.replace(a, z, 1)
                        return route.fulfill(response=r, body=body)
                    if u.split('?')[0].split('#')[0].endswith('/index.html'):   # the version number shown in Settings differs by design: same neutral number on both sides
                        r = route.fetch(); body = re.sub(r'\d{4}\.\d{2}\.\d{2}-\d{3,}', '2000.01.01-000', r.text())
                        return route.fulfill(response=r, body=body)
                    return route.abort() if '/hashes/' in u else route.continue_()
                if 'api.tcgdex.net' in u: return tcgdex(route)
                if 'assets.tcgdex.net' in u: return card_pictures(route)
                return route.abort()
            pg.route('**/*', router)
            seed = {'pf_collection': COLL, 'pf_snapshots': SNAPS, 'pf_tour': 1, 'pf_news': 99,
                    'pf_settings': {'lang': lang, 'theme': theme, 'hidePrices': safe, 'lastRefresh': 9e12},
                    'pf_rlog': [{'ts': 1795800000000, 'a': 120, 'b': 125.5, 'n': 30, 'f': 1, 'm': [{'n': 'Carte 5', 's': 'Extension', 'a': 5, 'b': 7.5, 'sa': 'cm', 'sb': 'tcp'}]}]}
            pg.add_init_script(CHART_STUB + 'Math.random=(()=>{let s=7;return()=>(s=(s*16807)%2147483647)/2147483647})();'
                               + 'if(!sessionStorage.getItem("seeded")){sessionStorage.setItem("seeded",1);'
                               + ''.join(f'localStorage.setItem({json.dumps(k)},{json.dumps(json.dumps(v))});' for k, v in seed.items()) + '}')
            pg.goto(base + '/index.html#collection')
            pg.wait_for_function('!document.getElementById("splash")', timeout=30000)
            pg.wait_for_function('typeof collSettled==="undefined"||collSettled', timeout=20000)
            pg.add_style_tag(content='*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important;scrollbar-width:none!important;scroll-snap-type:none!important;scroll-behavior:auto!important}*::-webkit-scrollbar{display:none!important}')
            if side == 'cur' and cur_patch_css: pg.add_style_tag(content=cur_patch_css)
            return ctx, pg
        for vw, vh, theme, lang, safe in COMBOS:
            where = f'{vw} {theme} {lang}{" safe" if safe else ""}'
            sides = {s: open_side(u, vw, vh, theme, lang, safe, s) for s, u in (('ref', ref_url), ('cur', cur_url))}
            for name, js in SCREENS:
                shots, dumps = {}, {}
                for s, (ctx, pg) in sides.items():
                    pg.evaluate("document.querySelectorAll('.upd-bar,.toast').forEach(x=>x.remove());closeModal()"); pg.wait_for_timeout(120)
                    pg.evaluate(js); pg.wait_for_timeout(650)
                    pg.evaluate("document.querySelectorAll('img').forEach(i=>i.decoding='sync')"); pg.wait_for_timeout(100)
                    dumps[s] = pg.evaluate(DUMP)
                    shots[s] = Image.open(io.BytesIO(pg.screenshot(animations='disabled', caret='hide'))).convert('RGB')
                w = f'{where} | {name}'
                if dumps['ref']['html'] != dumps['cur']['html']:
                    a, c = dumps['ref']['html'], dumps['cur']['html']; k = next((i for i in range(min(len(a), len(c))) if a[i] != c[i]), min(len(a), len(c)))
                    fails.append(f'{w}: HTML differs at character {k}: «{a[max(0, k - 60):k + 60]}» → «{c[max(0, k - 60):k + 60]}»')
                rb, cb = dumps['ref']['box'], dumps['cur']['box']
                if rb != cb:
                    d = next((i for i in range(min(len(rb), len(cb))) if rb[i] != cb[i]), None)
                    fails.append(f'{w}: element layout/colours differ ({len(rb)} vs {len(cb)} elements)' + (f'\n        before: {rb[d][:300]}\n        after:  {cb[d][:300]}' if d is not None else ''))
                pix = lambda: ImageChops.difference(shots['ref'], shots['cur']).point(lambda v: 255 if v > 3 else 0).getbbox()   # ≤ 3/255: anti-aliasing noise, invisible
                diff = pix()
                for _ in range(3):   # a picture still decoding / a late repaint: take both pictures again (up to 3 times) before concluding
                    if not diff: break
                    sides['ref'][1].wait_for_timeout(500)
                    for s, (ctx, pg) in sides.items(): shots[s] = Image.open(io.BytesIO(pg.screenshot(animations='disabled', caret='hide'))).convert('RGB')
                    diff = pix()
                if diff:
                    # pictures always kept on a difference (--keep DIR, default /tmp/gv-rendu), so that a rare one can be examined afterwards
                    import os; d = ARGS[ARGS.index('--keep') + 1] if '--keep' in ARGS else '/tmp/gv-rendu'; os.makedirs(d, exist_ok=True)
                    n = w.replace(' ', '_').replace('|', ''); shots['ref'].save(f'{d}/{n}_avant.png'); shots['cur'].save(f'{d}/{n}_apres.png')
                    fails.append(f'{w}: picture differs in the zone {diff} (images : {d}/{n}_avant.png / _apres.png)')
            for s, (ctx, pg) in sides.items():
                if pg.errs: fails.append(f'{where} [{s}]: script error ' + ' | '.join(pg.errs)[:300])
                ctx.close()
        b.close()
    return fails

t0 = time.time()
if SELFTEST:
    cases = {'colour': ({'css': '.tile .nm{color:#123456!important}'}), 'text': ({'js': [("nav_wish:'Wishlist',", "nav_wish:'Wishlist ',")]}),
             'picture': ({'css': '.sumbar{outline:1px solid rgba(255,80,80,.35)!important}'})}
    missed = 0
    for name, p in cases.items():
        f = run(p.get('css'), p.get('js'))
        print(('caught ' if f else 'MISSED ') + f'{name:8} ' + (f[0][:150] if f else '')); missed += not f
    print(f'\nrendu selftest: ' + ('every change was caught' if not missed else f'{missed} missed') + f' ({int(time.time() - t0)} s)')
    sys.exit(1 if missed else 0)
fails = run()
print(f'\n===== Rendu identique (rendu_t): {len(fails)} différence(s) sur {len(COMBOS) * len(SCREENS)} écrans ({int(time.time() - t0)} s) =====')
for f in fails: print('  - ' + f)
sys.exit(1 if fails else 0)
