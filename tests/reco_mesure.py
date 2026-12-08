# Taux de reconnaissance du scan, mesuré sur un jeu d'images fixe (cartes fabriquées par cartes_synth.py, graines fixes) :
# même jeu pour l'ancienne et la nouvelle version, pour comparer avant / après.
#   python3 tests/reco_mesure.py [--root DOSSIER] [--game pk|op|mg] [--n 8] [--json fichier]
#   --root : la version de l'app à mesurer (ex. git worktree add /tmp/ref <commit> pour l'ancienne) ; défaut : le dépôt.
# Le vrai moteur de lecture (Tesseract 5.1.1, le même fichier que l'app charge, empreinte SRI vérifiée) est pris dans un
# dossier npm local (GV_OCR, défaut /tmp/gv-ocr ; installé automatiquement s'il manque) : la mesure marche sans réseau.
# Les empreintes d'image : vraies tables du dépôt (hashes/*.json : des dizaines de milliers de vraies cartes, qui servent de
# leurres) + les empreintes des cartes fabriquées, calculées comme la tâche GitHub (image « officielle » de 245 px).
# Pour chaque photo, le vrai parcours de scan de l'app est lancé (fichier choisi dans la galerie) et l'issue est notée :
#   trouvée   : la bonne carte est ouverte (ou la recherche lancée ne donne qu'elle)
#   proposée  : la bonne carte est dans les cartes proposées, ou parmi plusieurs résultats de la recherche lancée
#   erreur    : une AUTRE carte est ouverte
#   ratée     : rien de tout ça (dont « coins à placer à la main » pour la nouvelle version)
import base64, functools, http.server, json, os, re, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cartes_synth as cs

ARGS = sys.argv[1:]
def arg(k, d=None): return ARGS[ARGS.index(k) + 1] if k in ARGS else d
ROOT = os.path.abspath(arg('--root', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')))
HERE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
N = int(arg('--n', 8))
OCR_DIR = os.environ.get('GV_OCR', '/tmp/gv-ocr')
LANG = {'pk': 'fr', 'op': 'en', 'mg': 'fr'}

def ensure_ocr():
    nm = f'{OCR_DIR}/node_modules'
    if not os.path.exists(f'{nm}/tesseract.js/dist/tesseract.min.js') or not os.path.exists(f'{nm}/@tesseract.js-data/fra'):
        print(f'Installation du moteur de lecture dans {OCR_DIR} (npm)…', flush=True)
        os.makedirs(OCR_DIR, exist_ok=True)
        subprocess.run(['npm', 'install', '--prefix', OCR_DIR, 'tesseract.js@5.1.1', '@tesseract.js-data/eng', '@tesseract.js-data/fra'],
                       check=True, capture_output=True)
    return nm

def build_set(game):
    """[(photo_id, octets, carte)] et la table d'empreintes à compléter (images officielles)."""
    out = []
    for c in cs.cards(game, N):
        im = cs.card_img(c, game)
        for k, (cname, kw) in enumerate(cs.CONDITIONS):
            b, _ = cs.photo(im, seed=c['seed'] * 10 + k, fmt='JPEG', **kw)
            out.append((f"{c['id']}|{cname}", b, c))
    return out

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def run_game(game, nm):
    from playwright.sync_api import sync_playwright
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    origin = f'http://127.0.0.1:{srv.server_port}'
    photos = build_set(game)
    cards = cs.cards(game, N)
    offi = {c['id']: base64.b64encode(_png(cs.official(c, game))).decode() for c in cards}
    key = 'pk-fr' if game == 'pk' else game
    table = json.load(open(f'{HERE}/hashes/{key}.json'))
    res = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
        ctx = b.new_context(viewport={'width': 412, 'height': 915}, device_scale_factor=1, has_touch=True, is_mobile=True, service_workers='block')
        pg = ctx.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        fps = {}
        def router(route):
            u = route.request.url
            if u.startswith(origin):
                if '/__photo/' in u: return route.fulfill(status=200, content_type='image/jpeg', body=photos[int(u.split('/__photo/')[1])][1])
                if '/hashes/status.json' in u: return route.fulfill(status=200, content_type='application/json', body='{"sets":{}}')
                if '/hashes/' in u:
                    h = dict(table['h']); h.update(fps)
                    return route.fulfill(status=200, content_type='application/json', body=json.dumps({'v': 1, 'updated': 'bench', 'h': h}))
                return route.continue_()
            m = re.search(r'tesseract\.js@v?[\d.]+/dist/(.+)$', u)
            if m: return route.fulfill(path=f'{nm}/tesseract.js/dist/{m.group(1)}', content_type='application/javascript', headers={'Access-Control-Allow-Origin': '*'})
            m = re.search(r'tesseract\.js-core@v?[\d.]+/(.+)$', u)
            if m: return route.fulfill(path=f'{nm}/tesseract.js-core/{m.group(1)}', headers={'Access-Control-Allow-Origin': '*'})
            m = re.search(r'/(eng|fra)\.traineddata', u)
            if m: return route.fulfill(path=f'{nm}/@tesseract.js-data/{m.group(1)}/4.0.0_best_int/{m.group(1)}.traineddata.gz', headers={'Access-Control-Allow-Origin': '*'})
            if 'api.tcgdex.net' in u: return tcgdex(route, cs.cards('pk', N))
            if 'optcgapi.com' in u: return optcg(route, cards)
            if 'api.scryfall.com' in u: return scryfall(route, cards)
            aborted.append(u[:120]); return route.abort()
        def on_resp(r):
            if r.status >= 400 and '--debug' in ARGS: print('   ', r.status, r.url[:120], flush=True)
        pg.on('response', on_resp)
        aborted = []
        ctx.route('**/*', router)
        if '--debug' in ARGS: pg.on('console', lambda m: print('   console:', m.text[:200], flush=True))
        settings = {'lang': 'fr', 'lastRefresh': 9e12, 'game': game, 'cardLang': 'fr', 'mgLang': 'fr', 'opLang': 'en', 'autoScan': False}
        pg.add_init_script("if(!sessionStorage.getItem('s')){sessionStorage.setItem('s',1);" + ''.join(
            f'localStorage.setItem({json.dumps(k)},{json.dumps(json.dumps(v))});' for k, v in
            {'pf_tour': 1, 'pf_news': 99, 'pf_scanhelp': 1, 'pf_settings': settings, 'pf_collection': []}.items()) + '}')
        pg.add_init_script('window.Chart=class{destroy(){}update(){}};')
        pg.goto(origin + '/index.html#add')
        pg.wait_for_function('!document.getElementById("splash")', timeout=60000)
        pg.evaluate('typeof lazyScan==="function"?lazyScan():0')   # scan chargé à la demande depuis le 8 déc. 2026
        # empreintes des cartes fabriquées : calculées par le code de l'app (tools/phash.mjs), sur l'image « officielle »
        fps.update(pg.evaluate("""async o=>{const mod=await import('./tools/phash.mjs'),out={};
          for(const[id,b64]of Object.entries(o.offi)){const img=new Image();img.src='data:image/png;base64,'+b64;await img.decode();
            const c=document.createElement('canvas');c.width=img.width;c.height=img.height;const x=c.getContext('2d');x.drawImage(img,0,0);
            out[o.game==='op'?id:id]=mod.fingerprint(mod.toGray(x.getImageData(0,0,c.width,c.height).data,c.width,c.height),c.width,c.height,o.game)}
          return out}""", {'offi': offi, 'game': game}))
        # l'app note ce qui est ouvert / cherché
        pg.evaluate("""()=>{window.__out=[];const oc=window.openCard;window.openCard=(l,id)=>{window.__out.push(['open',id])};
          window.toast=()=>{}}""")
        if game == 'pk': pg.evaluate("async()=>{window.__data=await loadIndex('fr')}")
        if '--debug' in ARGS:   # ce que le moteur de lecture rend, pour vérifier qu'il lit vraiment
            pg.evaluate("""()=>{const g=getOcr;window.getOcr=async l=>{const w=await g(l);if(!w.__w){const r=w.recognize.bind(w);
              w.recognize=async(...a)=>{const x=await r(...a);console.log('OCR: '+JSON.stringify(x.data.text.trim()).slice(0,80));return x};w.__w=1}return w}}""")
        t0 = time.time()
        for i, (pid, _, c) in enumerate(photos):
            pg.evaluate("()=>{window.__out=[];document.querySelectorAll('.ov').forEach(x=>x.remove());try{closeModal()}catch(_){}}")
            fn = {'pk': "f=>scanCard(f,window.__data,'fr',q=>window.__out.push(['search',q]))",
                  'op': "f=>scanOp(f,'en',q=>window.__out.push(['search',q]))",
                  'mg': "f=>scanMagic(f,'fr',q=>window.__out.push(['search',q]))"}[game]
            pg.evaluate("""async([u,fn])=>{const b=await (await fetch(u)).blob();const f=new File([b],'photo.jpg',{type:'image/jpeg'});
              window.__done=false;const run=eval(fn);Promise.resolve(run(f)).finally(()=>{window.__done=true})}""",
                        [origin + '/__photo/' + str(i), fn])
            # scan en mode document : une photo floue ou avec reflet est signalée (« Reprendre » / « Continuer quand même ») ; la mesure
            # continue comme quelqu'un qui insiste, et compte ces photos à part (« signalée »)
            flagged = False
            for _ in range(2):
                try:
                    pg.wait_for_function("""window.__done&&(window.__out.length||!document.querySelector('#scanStatus .spin'))
                      ||!!document.querySelector('.cg-ed')||!!document.querySelector('[data-anyway]')""", timeout=int(arg('--timeout', 120000)))
                except Exception: break
                if pg.evaluate("!!document.querySelector('[data-anyway]')"):
                    flagged = True; pg.evaluate("document.querySelector('[data-anyway]').click()"); pg.wait_for_timeout(100); continue
                break
            pg.wait_for_timeout(150)
            out = pg.evaluate("""()=>({out:window.__out,rec:[...document.querySelectorAll('[data-rec]')].map(b=>b.dataset.rec),
              manual:!!document.querySelector('.cg-ed')})""")
            out['flagged'] = flagged
            if '--debug' in ARGS: print('   fenêtre :', pg.evaluate("(document.querySelector('.modal')?.innerText||'—').slice(0,200)").replace('\n', ' / '), flush=True)
            res.append(judge(game, pid, c, out, cards)); res[-1]['flagged'] = out['flagged']
            if '--debug' in ARGS and aborted: print('   refusé :', aborted[-5:], flush=True)
            print(f"  {game} {i + 1:3}/{len(photos)} {pid:48} {res[-1]['issue']:9} {res[-1]['detail']}{' · signalée' if flagged else ''}", flush=True)
        dt = time.time() - t0
        ctx.close(); b.close()
    srv.shutdown()
    return {'game': game, 'res': res, 'errors': errs, 'seconds': round(dt)}

def _png(im):
    import io
    b = io.BytesIO(); im.save(b, 'PNG'); return b.getvalue()

def judge(game, pid, c, out, cards):
    want = c['id'] if game != 'op' else c['id']
    opened = [x[1] for x in out['out'] if x[0] == 'open']
    searched = [x[1] for x in out['out'] if x[0] == 'search']
    norm = lambda s: re.sub(r'[^a-z0-9/ -]', '', s.lower())
    full = {'pk': want, 'op': 'op:' + want, 'mg': 'mg:' + want}[game]
    if opened:
        return {'id': pid, 'issue': 'trouvée' if opened[-1] == full else 'erreur', 'detail': 'ouverte ' + opened[-1]}
    if searched:
        q = norm(searched[-1])
        hits = [x for x in cards if all(w in norm(x['name'] + ' ' + x['num']) for w in q.split())] if q else []
        if hits == [c]: return {'id': pid, 'issue': 'trouvée', 'detail': 'recherche « ' + searched[-1] + ' » (seul résultat)'}
        if c in hits: return {'id': pid, 'issue': 'proposée', 'detail': 'recherche « ' + searched[-1] + f' » ({len(hits)} résultats)'}
        return {'id': pid, 'issue': 'ratée', 'detail': 'recherche « ' + searched[-1] + ' » sans la carte'}
    if want in out['rec'] or ('op' == game and want in out['rec']):
        return {'id': pid, 'issue': 'proposée', 'detail': f"parmi {len(out['rec'])} cartes proposées"}
    return {'id': pid, 'issue': 'ratée', 'detail': 'coins à placer à la main' if out['manual'] else 'rien'}

# ---------- faux services (données des cartes fabriquées) ----------
def tcgdex(route, cards):
    u = route.request.url
    if re.search(r'/v2/\w+/sets$', u): body = [{'id': 'zz1', 'name': 'Extension test', 'cardCount': {'official': 165, 'total': 200}}]
    elif re.search(r'/v2/\w+/cards$', u): body = [{'id': c['id'], 'localId': c['local'], 'name': c['name'], 'image': ''} for c in cards]
    elif '/series/' in u: body = {'sets': []}
    else: return route.abort()
    route.fulfill(status=200, content_type='application/json', body=json.dumps(body))

def optcg(route, cards):
    u = route.request.url
    if 'allSets' in u: body = [{'set_id': 'OP-99', 'set_name': 'Test'}]
    elif 'allSetCards' in u: body = [{'card_image_id': c['id'], 'card_name': c['name'], 'set_id': 'OP-99', 'set_name': 'Test', 'card_set_id': c['num'],
                                     'rarity': 'SR', 'market_price': 1, 'card_image': ''} for c in cards]
    else: return route.abort()
    route.fulfill(status=200, content_type='application/json', body=json.dumps(body), headers={'Access-Control-Allow-Origin': '*'})

def _mg(c):
    return {'object': 'card', 'id': c['id'], 'lang': 'fr', 'set': c['set'], 'set_name': 'Test', 'collector_number': c['num'], 'name': c['name'],
            'printed_name': c['name'], 'illustration_id': 'ill-' + c['id'], 'games': ['paper'], 'released_at': '2026-01-01',
            'prints_search_uri': f"https://api.scryfall.com/cards/search?q=prints-{c['id']}", 'image_uris': {'normal': '', 'small': ''}, 'prices': {}}

def scryfall(route, cards):
    u = route.request.url; H = {'Access-Control-Allow-Origin': '*'}
    if '/cards/collection' in u:
        ids = [x['id'] for x in json.loads(route.request.post_data or '{}').get('identifiers', [])]
        return route.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'data': [_mg(c) for c in cards if c['id'] in ids]}))
    m = re.search(r'prints-([\w-]+)', u)
    if m: return route.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps({'data': [_mg(c) for c in cards if c['id'] == m.group(1)]}))
    m = re.search(r'/cards/(\w+)/(\d+)(?:/(\w+))?$', u)
    if m:
        hit = [c for c in cards if c['set'] == m.group(1) and c['num'] == str(int(m.group(2)))]
        if hit: return route.fulfill(status=200, content_type='application/json', headers=H, body=json.dumps(_mg(hit[0])))
    return route.fulfill(status=404, content_type='application/json', headers=H, body='{"object":"error"}')

def summary(r):
    tot = len(r['res']); cnt = {k: sum(1 for x in r['res'] if x['issue'] == k) for k in ('trouvée', 'proposée', 'erreur', 'ratée')}
    per = {}
    for x in r['res']:
        cond = x['id'].split('|')[1]; per.setdefault(cond, [0, 0]); per[cond][1] += 1; per[cond][0] += x['issue'] == 'trouvée'
    return tot, cnt, per

def report(results):
    T = {'trouvée': 0, 'proposée': 0, 'erreur': 0, 'ratée': 0}; tot_all = 0
    print('\n===== Taux de reconnaissance =====')
    for r in results:
        tot, cnt, per = summary(r); tot_all += tot
        for k in T: T[k] += cnt[k]
        print(f"{r['game']}: trouvée {cnt['trouvée']}/{tot} ({100 * cnt['trouvée'] / tot:.0f} %) · proposée {cnt['proposée']} · erreur {cnt['erreur']} · ratée {cnt['ratée']}"
              f"  ({r['seconds']} s){' · erreurs de script : ' + ' | '.join(r['errors'])[:300] if r['errors'] else ''}")
        print('    ' + ' · '.join(f'{c} {a}/{b}' for c, (a, b) in per.items()))
    print(f"TOTAL : trouvée {T['trouvée']}/{tot_all} ({100 * T['trouvée'] / tot_all:.1f} %) · trouvée ou proposée {T['trouvée'] + T['proposée']}/{tot_all}"
          f" ({100 * (T['trouvée'] + T['proposée']) / tot_all:.1f} %) · erreur {T['erreur']} · ratée {T['ratée']}")
    fl = sum(1 for r in results for x in r['res'] if x.get('flagged'))
    if fl: print(f"photos signalées floues ou avec reflet (« Continuer quand même » cliqué) : {fl}")

if __name__ == '__main__':
    nm = ensure_ocr()
    out = arg('--json')
    if arg('--game'):     # un seul jeu, dans ce processus
        r = run_game(arg('--game'), nm)
        if out: json.dump([r], open(out, 'w'), ensure_ascii=False, indent=1)
        report([r]); sys.exit(0)
    # les 3 jeux en parallèle, chacun dans son propre processus (un navigateur chacun)
    print(f'Mesure de la version : {ROOT}  ({N} cartes × {len(cs.CONDITIONS)} situations par jeu)', flush=True)
    tmp = '/tmp/gv-mesure-' + str(os.getpid())
    procs = [subprocess.Popen([sys.executable, __file__, *[a for a in ARGS if a != '--json' and a != out], '--game', g, '--json', f'{tmp}-{g}.json'],
                              stdout=open(f'{tmp}-{g}.log', 'w'), stderr=subprocess.STDOUT) for g in ('pk', 'op', 'mg')]
    for p in procs: p.wait()
    results = []
    for g in ('pk', 'op', 'mg'):
        print(open(f'{tmp}-{g}.log').read().split('\n===== ')[0].rstrip())
        try: results += json.load(open(f'{tmp}-{g}.json'))
        except Exception: print(f'  {g} : la mesure n\'a pas pu aller au bout (voir {tmp}-{g}.log)')
    if out: json.dump(results, open(out, 'w'), ensure_ascii=False, indent=1)
    report(results)
