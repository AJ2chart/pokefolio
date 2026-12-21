# Carte trouvée par son illustration (labo/trouver.js, lot 10a ; brief docs/briefs/tri-gradation.md). Demande le réseau la première fois
# (OpenCV depuis npm, images officielles depuis TCGdex, gardés dans $GV_TROUVER, /tmp/gv-trouver par défaut) : hors de tout.sh.
#   bonnes  : chaque photo de tests/photos/retex2/ dont la carte a une image officielle (cartes.json) est trouvée, coins à ≤ 2,5 % de la
#             référence quand il y en a une (seuil du brief : 2 % sur 90 % des photos, affiché dans le bilan)
#   fausses : chaque photo contre toutes les autres cartes, plus des pièges (même Pokémon, même cadre) : aucune acceptée
#   labo    : par les vrais boutons, avec la protection CSP active : chercher, choisir, résultat affiché et exporté ; dos Pokémon
#   python3 tests/trouver_mesure.py [--only bonnes|fausses|labo] [--selftest]     (≈ 1 min, 4 navigateurs à la fois)
import base64, functools, hashlib, http.server, io, json, os, re, subprocess, sys, tarfile, threading, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); DIR = f'{HERE}/photos/retex2'
CACHE = os.environ.get('GV_TROUVER', '/tmp/gv-trouver'); A = sys.argv[1:]
arg = lambda k, d=None: A[A.index(k) + 1] if k in A else d
CARDS = json.load(open(f'{DIR}/cartes.json', encoding='utf-8'))['cartes']
SERIE = {'neo2': 'neo'}
serie = lambda s: SERIE.get(s) or ('sv' if s.startswith('sv') else 'me')
SCRYDEX = {'30th-c-003': 'me55c-11'}   # sans image sur TCGdex : image de secours de l'app (js/interface.js, scrydexId)
TRAPS = ['me02.5-295', 'me02.5-277', 'me02.5-152', 'me02.5-294', '30th-149', '30th-158', 'me06-135', 'sv03-223', 'sv03.5-183', 'sv03-125', 'me02-125',
         'neo2-32', 'neo2-20', 'me01-188', 'sv08-238']
GOOD = sorted({c for c in CARDS.values() }); ALL = GOOD + TRAPS
if '--sabote' in A: ALL = TRAPS   # selftest : les pièges suffisent
path = lambda c: f'{CACHE}/{c}.webp' if c != 'dos-pokemon' else f'{ROOT}/labo/dos-pokemon.webp'
SRC = open(f'{ROOT}/labo/trouver.js', encoding='utf-8').read()

def prepare():
    os.makedirs(CACHE, exist_ok=True)
    if not os.path.exists(f'{CACHE}/opencv.js'):
        b = urllib.request.urlopen('https://registry.npmjs.org/@techstark/opencv-js/-/opencv-js-4.11.0-release.1.tgz').read()
        js = tarfile.open(fileobj=io.BytesIO(b)).extractfile('package/dist/opencv.js').read(); open(f'{CACHE}/opencv.js', 'wb').write(js)
    for c in ALL:
        if not os.path.exists(path(c)):
            s, n = c.rsplit('-', 1)
            u = f'https://assets.tcgdex.net/fr/{serie(s)}/{s}/{n}/high.webp'
            if s in ('mep', '30th-c'): u = 'https://images.scrydex.com/pokemon/' + SCRYDEX.get(c, f'{s}-{int(n)}') + '/large'
            rq = urllib.request.Request(u, headers={'User-Agent': 'Gleamvault-tests/1.0'})
            open(path(c), 'wb').write(urllib.request.urlopen(rq).read())

def gt():
    g = {k: v['reference']['coins'] for k, v in json.load(open(f'{DIR}/references.json', encoding='utf-8'))['photos'].items() if (v.get('reference') or {}).get('coins')}
    g.update({'etuis/' + k: v['coins'] for k, v in json.load(open(f'{DIR}/etuis/references.json', encoding='utf-8'))['photos'].items()}); return g
def gap(C, G):
    d = lambda a, b: ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
    return max(map(d, C, G)) / ((d(G[0], G[3]) + d(G[1], G[2])) / 2) * 100

def page(pw, csp=False):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    o = f'http://127.0.0.1:{srv.server_port}'
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_context(viewport={'width': 412, 'height': 915}, service_workers='block', bypass_csp=not csp).new_page(); pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.on('console', lambda m: pg.errs.append(m.text) if m.type == 'error' else None)
    H = {'Access-Control-Allow-Origin': '*'}
    def router(r):
        u = r.request.url
        if u.startswith(o):
            if '--sabote' in A and u.endswith('/labo/trouver.js'): return r.fulfill(content_type='application/javascript', body=SRC.replace('okPts:150,okLike:0.58,okCells:15', 'okPts:0,okLike:-1,okCells:0'))
            return r.continue_()
        if u.endswith('/opencv.js'): return r.fulfill(path=f'{CACHE}/opencv.js', content_type='application/javascript', headers=H)
        m = re.search(r'assets\.tcgdex\.net/fr/\w+/([^/]+)/([^/]+)/(high|low)\.webp', u)
        if m and os.path.exists(path(f'{m[1]}-{m[2]}')): return r.fulfill(path=path(f'{m[1]}-{m[2]}'), content_type='image/webp', headers=H)
        m = re.search(r'images\.scrydex\.com/pokemon/mep-(\d+)/', u)
        if m: return r.fulfill(path=path(f'mep-{int(m[1]):03}'), content_type='image/png', headers=H)
        if 'api.tcgdex.net' in u:
            im = lambda c: f'https://assets.tcgdex.net/fr/me/me02.5/{c}'
            return r.fulfill(json=[{'id': f'me02.5-{n}', 'localId': n, 'name': 'Méga-Dracolosse-ex', 'image': im(n)} for n in ('152', '290', '295')]
                             + [{'id': 'mep-102', 'localId': '102', 'name': 'Victini'}], headers=H)
        r.abort()
    pg.route('**/*', router); pg.goto(o + '/labo.html'); pg.wait_for_selector('[data-lbadd]'); return pg

def part(i, n):   # un quart des photos : bonne carte et toutes les autres
    from playwright.sync_api import sync_playwright
    G = gt(); out = []; only = arg('--only')
    with sync_playwright() as pw:
        pg = page(pw)
        pg.evaluate("""async L=>{await lfLoad();window.RR={};window.px=async u=>{const i=new Image();i.src=u;await i.decode();return cgPixels(i,GC_MAXPX)};
          for(const[c,b]of L)RR[c]=lfRef(await px('data:;base64,'+b))}""", [[c, base64.b64encode(open(path(c), 'rb').read()).decode()] for c in ALL])
        for f in sorted(CARDS)[i::n]:
            want = CARDS[f]; names = [c for c in ALL if (c == want and only != 'fausses') or (c != want and only != 'bonnes')]
            for c, r in zip(names, pg.evaluate("""async([u,L])=>{const o=await px(u);return lfScope(k=>{const ph=L.length>1?lfPhoto(k,o):null;return L.map(([c,ok])=>{const r=lfFind(o,RR[c],ok?null:ph);delete r.H;return r})})}""", [f'tests/photos/retex2/{f}', [[c, c == want] for c in names]])):
                out.append({'f': f, 'c': c, 'ok': c == want, 'gap': gap(r['C'], G[f]) if c == want and f in G and r.get('C') else None, **r})
    print('@@' + json.dumps(out))

def ui(check):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        pg = page(pw, csp=True)
        pg.set_input_files('#lbFiles', [f'{DIR}/dracolosse-asc-recto-fond-sombre-capture.jpg', f'{DIR}/pikachu-asc-verso-capture.jpg', f'{DIR}/etuis/04-victini-toploader.jpg'])
        pg.wait_for_function('LB.rows.length===3&&LB.rows.every(r=>r.a)&&!LB.busy')
        check(not pg.evaluate('!!LF_CV'), "labo: OpenCV n'est pas chargé avant la première recherche")
        def pick(row, q, card):
            pg.click(f'[data-lbi="{row}"] [data-lbfind]')
            if q: pg.fill('.lf-q', q); pg.press('.lf-q', 'Enter'); pg.wait_for_selector('.lf-card')
            n = pg.locator('.lf-card').count(); pg.click(card); pg.wait_for_selector('#lbEd', state='hidden', timeout=60000); return n, pg.inner_text(f'[data-lbi="{row}"]')
        n, t = pick(0, 'dracolosse 290', '[data-lfcard="me02.5-290"]')
        check(n == 1 and 'trouvée' in t, f'labo: nom + numéro → 1 carte, trouvée ({n})')
        n, t = pick(2, 'victini 102', '[data-lfcard="mep-102"]'); check(n == 1 and 'trouvée' in t, 'labo: promo sans image TCGdex → image de secours, trouvée')
        n, t = pick(0, 'dracolosse', '[data-lfcard="me02.5-295"]'); check(n == 4 and 'trouvée' not in t and ('introuvable' in t or 'pas cette carte' in t), f'labo: autre illustration du même Pokémon refusée ({n})')
        n, t = pick(1, '', '[data-lfdos]'); check('trouvée' in t, 'labo: dos Pokémon trouvé')
        d = pg.evaluate('lbData().photos.map(p=>p.trouver)')
        check(d[0]['err'] in ('autre', 'forme') and d[1]['err'] is None and d[1]['ms'] > 0 and len(d[1]['coins']) == 4, "labo: résultat et temps dans l'export")
        pg.click('[data-lbi="1"] [data-lbzoom]'); pg.wait_for_selector('.lb-bigimg'); check('orange' in pg.inner_text('#lbEdBox'), 'labo: contour trouvé sur la grande vue')
        check(not pg.errs, 'labo: aucune erreur ni blocage CSP ' + ' | '.join(pg.errs)[:400])
        if '--shot' in A: pg.click('[data-lbcancel]'); pg.screenshot(path=arg('--shot'), full_page=True)

def main():
    fails = []; only = arg('--only')
    def check(ok, what):
        print(('OK   ' if ok else 'FAIL ') + what, flush=True)
        if not ok: fails.append(what)
    prepare()
    sri = 'sha384-' + base64.b64encode(hashlib.sha384(open(f'{CACHE}/opencv.js', 'rb').read()).digest()).decode()
    check(sri in SRC, "empreinte d'OpenCV = celle du paquet npm")
    if only != 'labo':
        ps = [subprocess.Popen([sys.executable, __file__, '--part', str(i)] + A, stdout=subprocess.PIPE, text=True) for i in range(4)]
        L = []
        if not only: ui(check)
        for p in ps:
            o = p.communicate()[0]
            if p.returncode or '@@' not in o: check(False, 'un navigateur du banc a échoué : ' + o[-300:])
            else: L += json.loads(o.split('@@')[1])
        ok = sorted((r for r in L if r['ok']), key=lambda r: r['f']); bad = [r for r in L if not r['ok']]
        for r in ok:
            check(not r.get('err') and (r['gap'] is None or r['gap'] <= 2.5), f"bonnes: {r['f']} · {r['c']} · {r.get('err') or 'trouvée'} · écart "
                  + ('sans référence' if r['gap'] is None else f"{r['gap']:.2f} %") + f" · {r.get('n2')} points · ressemblance {r.get('like')} · {r['ms']} ms")
        if ok:
            g = [r['gap'] for r in ok if r['gap'] is not None]; ms = sorted(r['ms'] for r in ok)
            print(f"INFO bonnes: {sum(not r.get('err') for r in ok)}/{len(ok)} trouvées ; coins à ≤ 2 % : {sum(x <= 2 for x in g)}/{len(g)} ; {ms[len(ms) // 2]} ms (médiane), {ms[-1]} ms (max), 4 navigateurs à la fois")
        if bad:
            acc = [r for r in bad if not r.get('err')]
            check(not acc, f"fausses: {len(bad)} essais, {len(acc)} mauvaise(s) carte(s) acceptée(s) " + ', '.join(f"{r['f']}→{r['c']}" for r in acc)[:600])
            c = [r for r in bad if r.get('like') is not None]
            print(f"INFO fausses: au plus {max(r['n2'] for r in c)} points, ressemblance {max(r['like'] for r in c)}")
    if only == 'labo': ui(check)
    print(f'\n{len(fails)} échec(s)'); sys.exit(bool(fails))

if '--part' in A: part(int(arg('--part')), 4)
elif '--selftest' in A:   # seuils d'acceptation retirés : des mauvaises cartes passent, le banc doit le voir
    p = subprocess.run([sys.executable, __file__, '--only', 'fausses', '--sabote'], capture_output=True, text=True)
    hit = p.returncode == 1 and 'FAIL fausses' in p.stdout; print('CAUGHT' if hit else 'MISSED', 'seuils d\'acceptation retirés'); sys.exit(not hit)
else: main()
