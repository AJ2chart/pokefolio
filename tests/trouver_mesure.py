# Carte trouvée par son illustration (js/trouver.js, lot 10a ; brief docs/briefs/tri-gradation.md). Demande le réseau la première fois
# (OpenCV depuis npm, images officielles depuis TCGdex, gardés dans $GV_TROUVER, /tmp/gv-trouver par défaut) : hors de tout.sh.
#   bonnes  : chaque photo de tests/photos/retex2/ dont la carte a une image officielle (cartes.json) est trouvée, coins à ≤ 2,5 % de la
#             référence quand il y en a une (seuil du brief : 2 % sur 90 % des photos, affiché dans le bilan)
#   fausses : chaque photo contre toutes les autres cartes, plus des pièges (même Pokémon, même cadre) : aucune acceptée
#   bords   : (avec bonnes) vrai bord de chaque côté (js/bord.js, lot 10b) à ≤ 0,2 mm de bords.json, un bord non visible jamais chiffré ;
#             centrage comparé aux lignes placées à la main (pour information, références à ± 2 points environ)
#   synth   : cartes fabriquées, découpe décalée d'une valeur connue, sur table claire, table sombre et cadre noir d'étui : retrouvée à
#             ≤ 0,15 mm (un bord déduit de l'image officielle donnerait toujours 0) ; bord effacé → « non visible »
#   reco    : (lot 10c, labo/reconnaitre.js) chaque photo reconnue sans rien taper parmi toutes les cartes FR, sauf RECO_KO (connues) ; puis la
#             même photo avec sa carte retirée des empreintes : aucune autre carte annoncée (sauf MEME : même illustration réimprimée)
#   comparer: (lot 10d) ancien moteur (celui de l'app, photos du vendeur) et nouveau, sur les 36 photos, face aux mêmes références lues à
#             l'aveugle (centrage.json) : coins, écart du bord en mm, centrage signé (côté gauche, côté haut) en points, temps ; tableau
#             complet affiché, alerte si le nouveau moteur recule sous les niveaux du 22 déc. 2026 (COMP) ou ne bat plus l'ancien
#             et marge ± (lot 14b) : aucune erreur de centrage au-delà d'elle, jamais serrée sur les 3 bas d'étui illisibles à l'œil
#   marge   : (lot 14b) mêmes photos abîmées (VAR : réduites, sombres, ternes) : le centrage reste dans la marge ± annoncée (à 0,1 point près, comme l'écran)
#   app     : (lot 14c) chaque photo par l'écran de l'app (index.html, protection CSP active), avec le vrai moteur : carte trouvée sans coins ni
#             lignes (carte en main, puis photos du vendeur, lot 14c-2), même centrage que js/bord.js seul ; photo refusée (floue, reflet) seulement si elle est dans APP_KO ; temps complet
#   labo    : par les vrais boutons, avec la protection CSP active : chercher, choisir, résultat affiché et exporté ; dos Pokémon
#   tout    : (lot 15a) les 20 photos d'étuis reconnues en un appui sur « Tout reconnaître », arrêt et reprise compris : mêmes réponses que le
#             bouton de chaque ligne, dans une autre page
#   python3 tests/trouver_mesure.py [--only bonnes|fausses|synth|reco|comparer|marge|app|labo|tout] [--selftest]     (≈ 2,5 min, 4 navigateurs à la fois)
import base64, collections, functools, hashlib, http.server, io, json, os, re, subprocess, sys, tarfile, threading, urllib.error, urllib.request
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
if arg('--sabote') == 'seuils': ALL = TRAPS   # selftest : les pièges suffisent
path = lambda c: f'{CACHE}/{c}.webp' if c != 'dos-pokemon' else f'{ROOT}/icons/dos-pokemon.webp'
SRC = open(f'{ROOT}/js/trouver.js', encoding='utf-8').read(); BORD = open(f'{ROOT}/js/bord.js', encoding='utf-8').read()
RECO = open(f'{ROOT}/labo/reconnaitre.js', encoding='utf-8').read()
RECO_KO = {'dracaufeu-obf-recto-toploader-capture.jpg', 'dracaufeu-obf-recto-toploader.webp', 'dracolosse-asc-recto-presentoir.webp'}   # reflets holo : « non reconnue »
MEME = {('30th-c-003', 'ex11-11')}
EDGES = json.load(open(f'{DIR}/bords.json', encoding='utf-8'))['photos']; SAB = arg('--sabote')
# fautes que le banc doit voir : seuils d'acceptation retirés ; bord le plus contrasté au lieu du plus intérieur ; bord = image officielle
SABOTE = {'seuils': ('trouver', 'okPts:150,okLike:0.58,okCells:15', 'okPts:0,okLike:-1,okCells:0', 'fausses'),
          'contraste': ('bord', "p.s>LE.minDeep).pop()", "p.s>LE.minDeep).sort((a,b)=>a.s-b.s).pop()", 'bonnes'),
          'contour': ('reconnaitre', 'const g=LQ.marge,H=cgHomography(C,1,1);if(!H)', 'const g=LQ.marge,H=cgHomography(C,1,1);if(1)', 'reco'),
          'preuve': ('reconnaitre', 'filter(r=>!r.F.err)', 'filter(r=>r.F.like!=null)', 'reco'),
          'cadre': ('bord', "w=vu&&s.F?s.F-s.E.e:null", "w=vu&&s.F?s.F:null", 'comparer'),
          'accord': ('bord', 'Math.max(Math.abs(A.E.e+B.E.e),', 'Math.max(0,', 'comparer'),
          'rival': ('bord', 'return Math.max(0,...L);', 'return 0;', 'marge'),
          'officielle': ('bord', "e:(p.a-x)/LE.K}", "e:0}", 'synth')}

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

def online(r, u, H):   # carte ou image d'une candidate : prise en ligne une seule fois, puis gardée
    f = f'{CACHE}/net-{hashlib.md5(u.encode()).hexdigest()}'
    if not os.path.exists(f):
        try: b = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Gleamvault-tests/1.0'})).read()
        except urllib.error.HTTPError: return r.fulfill(status=404, headers=H)
        open(f'{f}.{os.getpid()}', 'wb').write(b); os.replace(f'{f}.{os.getpid()}', f)
    r.fulfill(body=open(f, 'rb').read(), content_type='application/json' if 'api.' in u else 'image/webp', headers=H)

def page(pw, csp=False, net=False, app=None):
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
            if SAB and u.split('?')[0].endswith(('/labo/' if SABOTE[SAB][0] == 'reconnaitre' else '/js/') + SABOTE[SAB][0] + '.js'):
                f, a, b, _ = SABOTE[SAB]; src = {'trouver': SRC, 'bord': BORD, 'reconnaitre': RECO}[f]; assert src.count(a) == 1, a
                return r.fulfill(content_type='application/javascript', body=src.replace(a, b))
            return r.continue_()
        if u.endswith('/opencv.js'): return r.fulfill(path=f'{CACHE}/opencv.js', content_type='application/javascript', headers=H)
        m = re.search(r'assets\.tcgdex\.net/fr/\w+/([^/]+)/([^/]+)/(high|low)\.webp', u)
        if m and os.path.exists(path(f'{m[1]}-{m[2]}')): return r.fulfill(path=path(f'{m[1]}-{m[2]}'), content_type='image/webp', headers=H)
        m = re.search(r'images\.scrydex\.com/pokemon/mep-(\d+)/', u)
        if m and os.path.exists(path(f'mep-{int(m[1]):03}')): return r.fulfill(path=path(f'mep-{int(m[1]):03}'), content_type='image/png', headers=H)
        if '/cards/' in u or (net and re.search(r'//(assets\.tcgdex\.net|images\.scrydex\.com)/', u)): return online(r, u, H)
        if 'api.tcgdex.net' in u:
            im = lambda c: f'https://assets.tcgdex.net/fr/me/me02.5/{c}'
            return r.fulfill(json=[{'id': f'me02.5-{n}', 'localId': n, 'name': 'Méga-Dracolosse-ex', 'image': im(n)} for n in ('152', '290', '295')]
                             + [{'id': 'mep-102', 'localId': '102', 'name': 'Victini'}], headers=H)
        r.abort()
    if app is not None:   # l'app elle-même, avec une collection
        pg.add_init_script(f"localStorage.setItem('pf_tour','1');localStorage.setItem('pf_news','99');localStorage.setItem('pf_settings','{{\"lang\":\"fr\",\"lastRefresh\":9e12}}');localStorage.setItem('pf_collection',{json.dumps(json.dumps(app))})")
        pg.route('**/*', router); pg.goto(o + '/index.html#collection'); pg.wait_for_function("!document.getElementById('splash')"); return pg
    pg.route('**/*', router); pg.goto(o + '/labo.html'); pg.wait_for_selector('[data-lbadd]'); return pg

def part(i, n):   # un quart des photos : bonne carte et toutes les autres
    from playwright.sync_api import sync_playwright
    G = gt(); out = []; only = arg('--only')
    with sync_playwright() as pw:
        pg = page(pw)
        pg.evaluate("""async L=>{await lfLoad();window.RR={};window.px=async u=>{const i=new Image();i.src=u;await i.decode();return cgPixels(i,GC_MAXPX)};
          for(const[c,b]of L){const o=await px('data:;base64,'+b);RR[c]={...lfRef(o),bord:leRef(o)}}}""", [[c, base64.b64encode(open(path(c), 'rb').read()).decode()] for c in ALL])
        for f in sorted(CARDS)[i::n]:
            want = CARDS[f]; names = [c for c in ALL if (c == want and only != 'fausses') or (c != want and only != 'bonnes')]
            for c, r in zip(names, pg.evaluate("""async([u,L])=>{const o=await px(u);return lfScope(k=>{const ph=L.length>1?lfPhoto(k,o):null;return L.map(([c,ok])=>{const r=lfFind(o,RR[c],ok?null:ph);if(ok&&!r.err){const e=lfEdges(o,r.H,RR[c].bord);r.bord={lr:e.lr,tb:e.tb,ms:e.ms,e:Object.fromEntries(LE_S.map(k=>[k,e.cotes[k].vu?e.cotes[k].e:null]))}}delete r.H;return r})})}""", [f'tests/photos/retex2/{f}', [[c, c == want] for c in names]])):
                out.append({'f': f, 'c': c, 'ok': c == want, 'gap': gap(r['C'], G[f]) if c == want and f in G and r.get('C') else None, **r})
    print('@@' + json.dumps(out))

def reco(i, n):   # un quart des photos, reconnues sans rien taper, avec puis sans leur carte dans les empreintes
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        pg = page(pw, net=True)
        pg.evaluate("""async()=>{await lfLoad();window.X=await lqLoad();window.sans=w=>{const k=X.T.ids.indexOf(w),F=new Uint32Array(X.T.F.length-4);
          F.set(X.T.F.subarray(0,k*4));F.set(X.T.F.subarray(k*4+4),k*4);return{...X,T:{ids:X.T.ids.filter(x=>x!==w),F}}}}""")
        for f in sorted(CARDS)[i::n]:
            out += pg.evaluate("""async([u,f,w])=>{const b=await(await fetch(u)).blob(),{o,q}=await lbAnalyze(new File([b],f,{type:b.type}),'photo'),R=[];
              if(!X.T.ids.includes(w))return[{f,w,abs:false,r:'absente des empreintes'}];
              for(const abs of[false,true]){LQ_T=Promise.resolve(abs?sans(w):X);const st={},r=await lqFind(o,q,st);R.push({f,w,abs,r:r&&r.card.id,aussi:r?r.aussi.map(c=>c.id):[],par:st.par,ms:st.ms,n:st.n||0,ko:st.ko||0})}
              return R}""", [f'tests/photos/retex2/{f}', f, CARDS[f]])
    print('@@' + json.dumps(out))

def judge(L, check):
    A = [r for r in L if not r['abs']]; ok = [r for r in A if r['r'] == r['w']]
    for r in sorted(A, key=lambda r: r['f']):
        if r['r'] is None and r['f'] in RECO_KO: print(f"INFO reco: {r['f']} · non reconnue (connu)"); continue
        check(r['r'] == r['w'], f"reco: {r['f']} · {r['r'] or 'non reconnue'} (attendu {r['w']})" + (f" · {r['par']} · {r['n']} vérifiées · {r['ms']} ms" if 'par' in r else ''))
    bad = [r for r in L if r['r'] and r['r'] != r['w'] and (r['w'], r['r']) not in MEME]
    check(not bad, f"reco: aucune mauvaise carte annoncée, carte présente ou absente des empreintes ({len(L)} essais, {sum(r.get('n', 0) for r in L)} cartes vérifiées) " + ', '.join(f"{r['f']}→{r['r']}" for r in bad)[:600])
    ko = sum(r.get('ko', 0) for r in L); check(ko <= sum(r.get('n', 0) for r in L) // 20, f'reco: images officielles des candidates chargées ({ko} manquantes)')
    ms = sorted(r['ms'] for r in ok) or [0]
    print(f"INFO reco: {len(ok)}/{len(A)} reconnues sans rien taper {dict(collections.Counter(r['par'] for r in ok))} ; {ms[len(ms) // 2]} ms (médiane), {ms[-1]} ms (max), plusieurs navigateurs à la fois")

def compare(i, n):   # un quart des photos, dans les deux moteurs ; coordonnées en px du fichier
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        pg = page(pw)
        pg.evaluate("async()=>{await lfLoad();window.px=async u=>{const i=new Image();i.src=u;await i.decode();return cgPixels(i,GC_MAXPX)}}")
        for f in sorted(CARDS)[i::n]:
            out.append({'f': f, **pg.evaluate("""async([u,f,b])=>{const B=await(await fetch(u)).blob(),bm=await createImageBitmap(B),{a,o}=await lbAnalyze(new File([B],f,{type:B.type}),'photo');
              const k=o.w/bm.width,P=L=>L?L.map(([x,y])=>[x/k,y/k]):null,ro=await px('data:;base64,'+b),R=lfRef(ro),x=lfFind(o,R),N={err:x.err||null,C:P(x.C),ms:x.ms};lfFree(R);
              if(!x.err){const e=lfEdges(o,x.H,leRef(ro));N.ms+=e.ms;N.u=e.u;N.w=Object.fromEntries(LE_S.map(s=>[s,e.cotes[s].w]));N.bord=Object.fromEntries(LE_S.map(s=>[s,P(e.cotes[s].bord)]))}
              const L=a.L;return{old:{err:a.err||null,nb:!!a.nb,C:a.err?null:P(a.C),ms:a.ms,w:a.err||a.nb?null:{l:L.il-L.ol,r:L.or-L.ir,t:L.it-L.ot,b:L.ob-L.ib}},neuf:N}}""",
              [f'tests/photos/retex2/{f}', f, base64.b64encode(open(path(CARDS[f]), 'rb').read()).decode()])})
    print('@@' + json.dumps(out))

# photos abîmées : [taille, filtre, qualité JPEG]
VAR = {'demi': [.5, 'none', .85], 'tiers': [.3, 'none', .8], 'sombre': [1, 'brightness(.45)', .8], 'terne': [.6, 'contrast(.6) blur(1px)', .8]}
def marge(i, n):   # un quart des photos, chacune abîmée de 4 façons
    from playwright.sync_api import sync_playwright
    out = []
    with sync_playwright() as pw:
        pg = page(pw)
        pg.evaluate("async()=>{await lfLoad();window.gvImg=async u=>{const i=new Image();i.src=u;await i.decode();return i}}")
        for f in sorted(CARDS)[i::n]:
            out += pg.evaluate("""async([u,f,b,V])=>{const i=await gvImg(u),ro=cgPixels(await gvImg('data:;base64,'+b),GC_MAXPX),R=lfRef(ro),B=leRef(ro),L=[];
              for(const[v,[k,flt,q]]of Object.entries(V)){const c=document.createElement('canvas');c.width=Math.round(i.naturalWidth*k);c.height=Math.round(i.naturalHeight*k);
                const x=c.getContext('2d');x.imageSmoothingQuality='high';x.filter=flt;x.drawImage(i,0,0,c.width,c.height);
                const o=cgPixels(await gvImg(c.toDataURL('image/jpeg',q)),GC_MAXPX),r=lfFind(o,R);if(r.err){L.push({f,v,err:r.err});continue}
                const e=lfEdges(o,r.H,B);L.push({f,v,u:e.u,w:Object.fromEntries(LE_S.map(s=>[s,e.cotes[s].w]))})}
              lfFree(R);return L}""", [f'tests/photos/retex2/{f}', f, base64.b64encode(open(path(CARDS[f]), 'rb').read()).decode(), VAR])
    print('@@' + json.dumps(out))

share = lambda a, b: 100 * a / (a + b) if a and b and a > 0 and b > 0 else None
def truth(R):   # centrage lu à l'aveugle (centrage.json) : part de la gauche et du haut, None si illisible
    g = {}
    for k in 'lrtb': d = [c - b for b, c in zip(R[k]['bord'], R[k]['cadre']) if None not in (b, c)]; g[k] = sum(d) / len(d) if d else None
    return {'G/D': share(g['l'], g['r']), 'H/B': share(g['t'], g['b'])}
def spread(r, want):   # [(erreur ou None, marge ±, sens)] des mesures chiffrées
    got = {'G/D': (share(r['w']['l'], r['w']['r']), r['u']['lr']), 'H/B': (share(r['w']['t'], r['w']['b']), r['u']['tb'])}
    return [(None if want[x] is None else abs(g - want[x]), u, x) for x, (g, u) in got.items() if g is not None]
def around(L, check):
    REF = json.load(open(f'{DIR}/centrage.json', encoding='utf-8'))['photos']; bad = []; U = []; n = 0
    for r in L:
        if r.get('err'): continue
        for e, u, x in spread(r, truth(REF[r['f']])):
            U.append(u); n += e is not None
            if e is not None and e > u + .1: bad.append(f"{r['f']} {x} {r['v']} {e:.1f} > {u}")
    U.sort(); U = U or [None]; check(n >= 235 and not bad, f'marge: {n} mesures sur photos abîmées, aucune hors de sa marge ± (médiane {U[len(U) // 2]}) ' + ' ; '.join(bad)[:600])

# photos du banc que l'app refuse, carte en main (raison) ; NB : le banc est fait de photos d'annonces et de captures d'écran
APP_KO = {'dracaufeu-obf-verso-capture.jpg': 'blur', 'etuis/18-chochodile-toploader.jpg': 'ancien parcours'}   # bas invisible
def appli(i, n):   # un quart des photos, par l'écran « Vérifier pour la gradation »
    from playwright.sync_api import sync_playwright
    out = []; F = sorted(CARDS)[i::n]
    def carte(k, c):
        s, l = ('sv03', '125') if c == 'dos-pokemon' else c.rsplit('-', 1)
        img = {} if s in ('mep', '30th-c') else {'image': f'https://assets.tcgdex.net/fr/{serie(s)}/{s}/{l}'}
        return {'uid': f'u{k}', 'cardId': f'{s}-{l}', 'lang': 'fr', 'name': 'Carte', 'setId': s, 'setName': 'x', 'localId': l, 'official': 100, 'status': 'owned', 'qty': 1, 'variant': 'normal', 'cond': 'NM', 'added': 1, **img}
    with sync_playwright() as pw:
        pg = page(pw, csp=True, net=True, app=[{**carte(k, CARDS[f]), 'uid': f'{m}{k}', 'status': st} for m, st in (('u', 'owned'), ('w', 'wish')) for k, f in enumerate(F)])
        for m, inp, k, f in [(m, i_, k, f) for m, i_ in (('u', '#gcFile'), ('w', '#gcGal')) for k, f in enumerate(F)]:
            face = 'b' if CARDS[f] == 'dos-pokemon' else 'f'
            pg.evaluate('([u,s])=>{closeModal();gcOpen(u);GC.step=s;gcDraw();window.__t=performance.now()}', [f'{m}{k}', face])
            pg.set_input_files(inp, f'{DIR}/{f}'); pg.wait_for_function("!GC.busy&&!document.querySelector('.gc-busy')&&document.querySelector('#gcFd,#gcCorners .cg-cv,.gc-err,[data-gcskewgo]')", timeout=90000)
            ms = pg.evaluate('Math.round(performance.now()-__t)'); sk = pg.locator('[data-gcskewgo]').count() > 0
            if sk: pg.click('[data-gcskewgo]'); pg.wait_for_selector('#gcFd,#gcCv,.gc-err')
            if '--shots' in A and pg.locator('#gcFd').count(): pg.screenshot(path=f"{arg('--shots')}/{m}-{f.replace('/', '-').rsplit('.', 1)[0]}.png")
            out.append({'f': f, 'm': m, 'sk': sk, 'ms': ms, **pg.evaluate("k=>({step:GC.step,err:GC.err,s:GC[k]?gcRatio(GC[k].L).s:null,u:GC[k]?.u,why:(GC[k]?.why||[]).map(w=>w.k)})", face)})
        out[-1]['errs'] = pg.errs   # les deux passages, notées sur le second
    print('@@' + json.dumps(out))
def judge_app(L, check, who):
    REF = json.load(open(f'{DIR}/centrage.json', encoding='utf-8'))['photos']; bad = []; ko = {}; first = []
    for r in sorted(L, key=lambda r: r['f']):
        if r['step'] not in ('fn', 'bn'): ko[r['f']] = r['err'] or 'ancien parcours'; continue
        w = truth(REF[r['f']]); first.append(r['ms'])
        for x, g in zip(('G/D', 'H/B'), r['s']):
            if w[x] is not None and abs(g / 10 - w[x]) > r['u'] + .1: bad.append(f"{r['f']} {x} {g / 10} (vrai {w[x]:.1f} ± {r['u']})")
    first.sort(); print(f"INFO {who}: {len(first)}/{len(L)} mesurées sans rien placer, {sum(r['sk'] for r in L)} alertes de biais ; {first[len(first) // 2]} ms (médiane), {first[-1]} ms (max), 4 navigateurs à la fois ; autres : {ko}")
    check(not bad, who + ': centrage affiché dans la marge ± ' + ' ; '.join(bad)[:600])
    check(ko == APP_KO, f'{who}: photos non mesurées = celles connues ({ko})')
    e = [x for r in L for x in r.get('errs', []) if 'Failed to load resource' not in x]; check(not e, who + ': aucune erreur ni blocage CSP ' + ' | '.join(e)[:400])

# niveaux atteints le 22 déc. 2026 par le nouveau moteur : cotes = mesures de centrage chiffrées, med et p3 = écart médian (points) et part à ≤ 3 points,
# coins = part des photos à ≤ 2 %, mm = écart médian du bord
COMP = {'cotes': 68, 'med': 1.0, 'p3': 0.92, 'coins': 0.97, 'mm': 0.08}   # atteints : 68 ; 0,8 ; 96 % ; 100 % ; 0,05
def versus(L, check):
    import numpy as np
    from retex2_t import homog, cerr
    REF = json.load(open(f'{DIR}/centrage.json', encoding='utf-8'))['photos']; T = (0.2, 0.5, 0.8); K = {'l': (0, 3), 'r': (1, 2), 't': (0, 1), 'b': (3, 2)}
    S = {m: {'cent': [], 'mm': [], 'coins': [], 'ms': [], 'err': 0, 'nb': 0} for m in ('old', 'neuf')}
    mean = lambda v: float(np.mean(v)) if v else None; part = share; M_ = []
    for r in sorted(L, key=lambda r: r['f']):
        R = REF[r['f']]; M = np.linalg.inv(homog(R['repere'])); inv = lambda p: (lambda q: q[:2] / q[2])(M @ [p[0], p[1], 1])
        dep = lambda k, p: p[0] if k == 'l' else 63 - p[0] if k == 'r' else p[1] if k == 't' else 88 - p[1]   # profondeur (mm) d'un point, depuis le côté k
        along = lambda k, p: p[1] / 88 if k in 'lr' else p[0] / 63
        want = truth(R); M_ += [(*x, r['f']) for x in spread(r['neuf'], want)] if not r['neuf']['err'] else []
        full = all(None not in R[k]['bord'] for k in 'lrtb'); TC = None
        if full:   # vrais coins : droites passant par les trois points lus de chaque côté
            D = {k: np.polyfit(T, R[k]['bord'], 1) for k in 'lrtb'}; A = homog(R['repere']); TC = []
            for a, b in (('l', 't'), ('r', 't'), ('r', 'b'), ('l', 'b')):
                x, y = 0.0 if a == 'l' else 63.0, 0.0 if b == 't' else 88.0
                for _ in range(5): u, v = np.polyval(D[a], y / 88), np.polyval(D[b], x / 63); x = u if a == 'l' else 63 - u; y = v if b == 't' else 88 - v
                q = A @ [x, y, 1]; TC.append(list(q[:2] / q[2]))
        cells = []
        for m in ('old', 'neuf'):
            e, s = r[m], S[m]; s['ms'].append(e['ms']); s['err'] += bool(e['err']); s['nb'] += bool(e.get('nb')); c = mm = None
            if TC: h = (np.hypot(*np.subtract(TC[3], TC[0])) + np.hypot(*np.subtract(TC[2], TC[1]))) / 2; c = cerr(e['C'], TC, h) if e['C'] and not e['err'] else 99.0; s['coins'].append(c)
            if not e['err']:
                Q = {k: e['bord'][k] if m == 'neuf' else [e['C'][K[k][0]], e['C'][K[k][1]]] for k in 'lrtb'}; v = []
                for k in 'lrtb':
                    if not Q[k] or None in R[k]['bord']: continue
                    p = sorted((along(k, q), dep(k, q)) for q in map(inv, Q[k])); v.append(mean([abs(np.interp(t, *zip(*p)) - b) for t, b in zip(T, R[k]['bord'])]))
                s['mm'] += v; mm = max(v) if v else None
            got = {'G/D': part(e['w']['l'], e['w']['r']), 'H/B': part(e['w']['t'], e['w']['b'])} if e.get('w') else {'G/D': None, 'H/B': None}
            for x in got:
                if want[x] is not None: s['cent'].append((None if got[x] is None else abs(got[x] - want[x]), r['f'], x))
            fm = lambda x: '  — ' if got[x] is None else f'{got[x]:4.1f}'
            cells.append(f"{e['err'] or ('sans-bordure' if e.get('nb') else 'mesurée'):12} coins {'—' if c is None else 'aucun' if c == 99 else f'{c:.1f} %':>6} bord {'—' if mm is None else f'{mm:.1f}':>4} mm G {fm('G/D')} H {fm('H/B')}")
        print(f"INFO {r['f']:46} vrai G {want['G/D']:4.1f} H {'  — ' if want['H/B'] is None else format(want['H/B'], '4.1f')} | ancien {cells[0]} | nouveau {cells[1]}")
    out = {}
    for m, nom in (('old', 'ancien'), ('neuf', 'nouveau')):
        s = S[m]; d = sorted(x for x in s['cent'] if x[0] is not None); n = len(s['cent']); g = [x[0] for x in d]; mm = sorted(s['mm']); c = s['coins']; ms = sorted(s['ms'])
        o = out[m] = {'cotes': len(d), 'med': float(np.median(g)), 'p3': sum(x <= 3 for x in g) / len(g), 'coins': sum(x <= 2 for x in c) / len(c), 'mm': float(np.median(mm))}
        print(f"INFO comparer, {nom} : coins à ≤ 2 % {sum(x <= 2 for x in c)}/{len(c)} (≤ 1 % : {sum(x <= 1 for x in c)}) ; bord : écart médian {o['mm']:.2f} mm, ≤ 0,3 mm {sum(x <= 0.3 for x in mm)}/{len(mm)} côtés ; centrage chiffré {len(d)}/{n}, "
              f"écart médian {o['med']:.1f} pt, ≤ 3 pt {sum(x <= 3 for x in g)}/{len(d)} ; {s['err']} refusées, {s['nb']} sans bordure ; {ms[len(ms) // 2]} ms (médiane), {ms[-1]} ms (max) ; plus grands : "
              + ', '.join(f'{x[1]} {x[2]} {x[0]:.1f}' for x in d[:-7:-1]))
    o, a = out['neuf'], out['old']; us = sorted(m[1] for m in M_); out_ = [f'{f} {x} {e:.1f} > {u}' for e, u, x, f in M_ if e is not None and e > u]; blind = [u for e, u, _, _ in M_ if e is None]
    print(f"INFO marge ± : médiane {us[len(us) // 2]}, quart le plus net ≤ {us[len(us) // 4]}, max {us[-1]} ; au plus près : " + ', '.join(f'{f} {x} {e:.1f} pour ± {u}' for e, u, x, f in sorted((m for m in M_ if m[0] is not None), key=lambda m: -m[0] / m[1])[:3]))
    check(not out_, f'comparer: aucune erreur de centrage au-delà de la marge ± ({len(M_) - len(blind)} mesures) ' + ' ; '.join(out_))
    check(len(blind) == 3 and min(blind) >= 4, f'comparer: bas des étuis illisibles à l\'œil, jamais une marge serrée ({blind})')
    dos = {f: u for _, u, x, f in M_ if x == 'H/B' and CARDS[f] == 'dos-pokemon'}   # image du dos trop haute (lot 14e) : marge de ± 4,9 à 7, verso net refusé
    check(len(dos) == 3 and max(dos.values()) <= 4.5, f'comparer: image du dos à la bonne hauteur, versos chiffrés en H/B sans marge gonflée ({dos})')
    check(us[len(us) // 2] <= 4.5 and us[len(us) // 4] <= 3, 'comparer: marge ± encore utile sur les photos nettes')
    check(o['cotes'] >= COMP['cotes'] and o['med'] <= COMP['med'] and o['p3'] >= COMP['p3'], f"comparer: centrage du nouveau moteur au niveau du 22 déc. ({o['cotes']} mesures, médiane {o['med']:.2f}, ≤ 3 pt {o['p3']:.0%})")
    check(o['coins'] >= COMP['coins'] and o['mm'] <= COMP['mm'], f"comparer: position et bord au niveau du 22 déc. (coins {o['coins']:.0%}, bord {o['mm']:.2f} mm)")
    check(o['coins'] > a['coins'] and o['cotes'] > a['cotes'] and o['mm'] < a['mm'], "comparer: le nouveau moteur bat l'ancien (coins, bord, nombre de mesures)")

def lines():   # centrage placé à la main par l'utilisateur, en points : (G/D, H/B)
    g = {k: v['reference'] for k, v in json.load(open(f'{DIR}/references.json', encoding='utf-8'))['photos'].items() if (v.get('reference') or {}).get('lr')}
    g.update({'etuis/' + k: v for k, v in json.load(open(f'{DIR}/etuis/references.json', encoding='utf-8'))['photos'].items() if v.get('lr')})
    return {k: (v['lr'] / 10, v['tb'] / 10) for k, v in g.items()}

def synth(check):   # découpe connue : l'image officielle glisse de (dx, dy) mm dans une carte de 63 × 88 mm, bordure prolongée
    import random
    from PIL import Image, ImageDraw, ImageFilter
    from playwright.sync_api import sync_playwright
    K = 14; W, H = 63 * K, 88 * K; M = 10 * K
    def photo(c, dx, dy, fond, effacer=False):
        im = Image.open(path(c)).convert('RGB').resize((W, H), Image.LANCZOS); card = Image.new('RGB', (W, H)); X, Y = round(dx * K), round(dy * K)
        if c == 'dos-pokemon':   # scan d'une vraie carte : son liseré blanc usé serait un second bord, dans la carte ; recouvert par le bleu voisin
            e = K * 8 // 10
            for src, to in (((e, 0, e + 1, H), (0, 0, e, H)), ((W - e - 1, 0, W - e, H), (W - e, 0, W, H)), ((0, e, W, e + 1), (0, 0, W, e)), ((0, H - e - 1, W, H - e), (0, H - e, W, H))):
                im.paste(im.crop(src).resize((to[2] - to[0], to[3] - to[1])), to[:2])
        for x, y in ((a, b) for a in (-1, 1, 0) for b in (-1, 1, 0)):   # bords étirés d'abord (couleur de la bordure à 0,8 mm), carte ensuite
            e = K * 8 // 10; src = im.crop((e if x < 0 else W - e - 1 if x > 0 else 0, e if y < 0 else H - e - 1 if y > 0 else 0,
                                             e + 1 if x < 0 else W - e if x > 0 else W, e + 1 if y < 0 else H - e if y > 0 else H))
            z = 3 * K; src = src.resize((z if x else W, z if y else H)); card.paste(src, (X - z if x < 0 else X + W if x > 0 else X, Y - z if y < 0 else Y + H if y > 0 else Y))
        bg = Image.new('RGB', (W + 2 * M, H + 2 * M), {'clair': (226, 222, 214), 'sombre': (38, 34, 33), 'cadre': (196, 150, 60)}[fond]); d = ImageDraw.Draw(bg); g = round(1.3 * K)
        if fond == 'cadre': d.rectangle((M - g, M - g, M + W + g, M + H + g), fill=(22, 21, 22))
        bg.paste(card, (M, M))
        if effacer: d.rectangle((M + W - K * 3 // 2, 0, M + W + (g if fond == 'cadre' else 0), H + 2 * M), fill=(22, 21, 22))   # côté droit noyé dans le cadre noir
        w, h = bg.size; q = [(-20, 12), (15, h + 18), (w + 14, h - 14), (w - 18, -10)]   # léger biais
        bg = bg.transform((w, h), Image.QUAD, [v for p in q for v in p], Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
        rnd = random.Random(7); n = Image.frombytes('L', (w, h), rnd.randbytes(w * h)).point(lambda v: v // 16); bg = Image.merge('RGB', [Image.blend(b, n, 0.06) for b in bg.split()])
        b = io.BytesIO(); bg.save(b, 'JPEG', quality=90); return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    cas = [(c, dx, dy, f, False) for c in ('me02.5-290', 'neo2-13') for dx, dy, f in ((0.6, -0.4, 'clair'), (-0.5, 0.5, 'sombre'), (0.4, 0.6, 'cadre'), (0, 0, 'clair'))] + [('dos-pokemon', 0.5, -0.5, 'sombre', False), ('me02.5-290', 0, 0, 'cadre', True)]
    with sync_playwright() as pw:
        pg = page(pw)
        pg.evaluate("async()=>{await lfLoad();window.px=async u=>{const i=new Image();i.src=u;await i.decode();return cgPixels(i,GC_MAXPX)}}")
        for c, dx, dy, f, eff in cas:
            r = pg.evaluate("async([r,u])=>{const a=await px(r),o=await px(u),R=lfRef(a),L=leRef(a),x=lfFind(o,R);lfFree(R);return x.err?{err:x.err}:{...lfEdges(o,x.H,L),F:LE_S.map(k=>L[k].F)}}",
                            ['data:;base64,' + base64.b64encode(open(path(c), 'rb').read()).decode(), photo(c, dx, dy, f, eff)])
            if r.get('err'): check(False, f'synth: {c} {f} non trouvée'); continue
            e = {k: v['e'] if v['vu'] else None for k, v in r['cotes'].items()}; name = f"synth: {c}, découpe décalée de {dx:+} / {dy:+} mm, fond {f}"
            if eff: check(e['r'] is None and r['lr'] is None and r['u']['lr'] is None and r['tb'] is not None, f'{name}, côté droit effacé → non visible, pas de G/D ({e})'); continue
            want = {'l': -dx, 'r': dx, 't': -dy, 'b': dy}; F = r['F']; w = max(F[0] + dx, F[1] - dx) / (F[0] + F[1]) * 100
            check(all(e[k] is not None and abs(e[k] - want[k]) <= 0.15 for k in 'lrtb') and r['lr'] and abs(r['lr'] / 10 - w) <= min(2, r['u']['lr']),
                  name + ' → ' + ' '.join(f"{k} {'—' if e[k] is None else format(e[k], '+.2f')}" for k in 'lrtb') + f" · G/D {(r['lr'] or 0) / 10} ± {r['u']['lr']} (vrai {w:.1f})")

def ui(check):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        pg = page(pw, csp=True, net=True)
        pg.set_input_files('#lbFiles', [f'{DIR}/dracolosse-asc-recto-fond-sombre-capture.jpg', f'{DIR}/pikachu-asc-verso-capture.jpg', f'{DIR}/etuis/04-victini-toploader.jpg'])
        pg.wait_for_function('LB.rows.length===3&&LB.rows.every(r=>r.a)&&!LB.busy')
        check(not pg.evaluate('!!LF_CV'), "labo: OpenCV n'est pas chargé avant la première recherche")
        def pick(row, q, card):
            pg.click(f'[data-lbi="{row}"] [data-lbfind]')
            if q: pg.fill('.lf-q', q); pg.press('.lf-q', 'Enter'); pg.wait_for_selector('.lf-card')
            n = pg.locator('.lf-card').count(); pg.click(card); pg.wait_for_selector('#lbEd', state='hidden', timeout=60000); return n, pg.inner_text(f'[data-lbi="{row}"]')
        n, t = pick(0, 'dracolosse 290', '[data-lfcard="me02.5-290"]')
        check(n == 1 and 'trouvée' in t, f'labo: nom + numéro → 1 carte, trouvée ({n})')
        check('Vrai bord : G/D' in t and 'non visible' not in t, 'labo: centrage sur le vrai bord affiché')
        n, t = pick(2, 'victini 102', '[data-lfcard="mep-102"]'); check(n == 1 and 'trouvée' in t, 'labo: promo sans image TCGdex → image de secours, trouvée')
        n, t = pick(0, 'dracolosse', '[data-lfcard="me02.5-295"]'); check(n == 4 and 'trouvée' not in t and ('introuvable' in t or 'pas cette carte' in t), f'labo: autre illustration du même Pokémon refusée ({n})'); check('Vrai bord' not in t, 'labo: carte refusée → aucun centrage')
        n, t = pick(1, '', '[data-lfdos]'); check('trouvée' in t, 'labo: dos Pokémon trouvé')
        d = pg.evaluate('lbData().photos.map(p=>p.trouver)')
        def reco1(row): pg.click(f'[data-lbi="{row}"] [data-lqgo]'); pg.wait_for_selector(f'[data-lbi="{row}"] [data-lqgo]', state='detached'); pg.wait_for_selector(f'[data-lbi="{row}"] [data-lqgo]', timeout=60000); return pg.inner_text(f'[data-lbi="{row}"]')
        old = pg.evaluate('LB.rows.map(r=>r.find)')
        for row, w in ((0, 'me02.5-290'), (1, 'dos-pokemon'), (2, 'mep-102')):
            t = reco1(row); check(w in t and 'trouvée' in t and 'Reconnue sans rien taper' in t and 'Vrai bord : G/D' in t, f'labo: bouton « Reconnaître la carte » → {w}')
        pg.wait_for_function("[...document.querySelectorAll('.lq-res img')].length===3&&[...document.querySelectorAll('.lq-res img')].every(i=>i.naturalWidth)"); check(True, 'labo: image officielle montrée à côté du résultat')
        a = pg.evaluate('lbData().photos[2].trouver'); check(a['carte'] == 'mep-102' and a['auto']['par'] == 'contour' and a['auto']['ms'] > 0, "labo: reconnaissance automatique dans l'export")
        pg.evaluate("window.__p=lqProve;lqProve=async()=>null;1"); t = reco1(0); check('non reconnue' in t and 'Chercher à la main' in t and 'Vrai bord' not in t and pg.evaluate('lbData().photos[0].trouver.carte') is None, 'labo: rien de prouvé → « non reconnue », recherche à la main proposée')
        pg.evaluate("lqProve=async()=>{throw new Error('images officielles non chargées (réseau ?)')};1"); check('réseau' in reco1(0), 'labo: panne affichée, bouton toujours là'); pg.evaluate("lqProve=__p;1")
        pg.evaluate("LB.rows[2].find.aussi=[{id:'me02.5-290',name:'<b>x</b>',url:'https://assets.tcgdex.net/fr/me/me02.5/290/high.webp'}];lbRow(2)"); check('<b>x</b>' in pg.inner_text('[data-lqalt]'), 'labo: même illustration → autre carte proposée, texte échappé')
        pg.click('[data-lqalt]'); pg.wait_for_function("LB.rows[2].find.card.id==='me02.5-290'"); check(pg.evaluate('!!LB.rows[2].find.err'), 'labo: autre carte choisie → cherchée à son tour')
        if '--shotreco' in A: reco1(0); reco1(2); pg.screenshot(path=arg('--shotreco'), full_page=True)
        w = pg.evaluate('document.documentElement.scrollWidth-innerWidth'); check(w <= 0, f'labo: rien ne dépasse de l\'écran ({w})')
        pg.evaluate('f=>f.forEach((x,i)=>{LB.rows[i].find=x;lbRow(i)})', old)
        check(d[0]['err'] in ('autre', 'forme') and d[1]['err'] is None and d[1]['ms'] > 0 and len(d[1]['coins']) == 4, "labo: résultat et temps dans l'export")
        check(d[0]['bord'] is None and all(d[1]['bord']['cotes'][k]['vu'] for k in 'lrtb') and d[1]['bord']['lr'], "labo: vrais bords dans l'export")
        t = pg.evaluate("(()=>{const b=structuredClone(LB.rows[1].find.bord);b.cotes.b.vu=false;b.cotes.b.w=null;b.tb=null;return lfBordHtml(b)})()"); check('Bord non visible : bas' in t and 'H/B <b>—</b>' in t, 'labo: bord non visible nommé, sans chiffre')
        pg.click('[data-lbi="1"] [data-lbzoom]'); pg.wait_for_selector('.lb-bigimg'); tx = pg.inner_text('#lbEdBox'); check('orange : position approximative (dessin de la carte)' in tx and 'violet : vrai bord' in tx, 'labo: orange et violet expliqués sur la grande vue')
        blue = pg.evaluate("""async()=>{const i=document.querySelector('.lb-bigimg');await i.decode();const c=document.createElement('canvas');c.width=i.naturalWidth;c.height=i.naturalHeight;const x=c.getContext('2d');x.drawImage(i,0,0);
          const b=LB.rows[1].find.bord,s=c.width/LB.rows[1].w,p=b.cotes.b.bord[10],d=x.getImageData(p[0]*s-2,p[1]*s-2,5,5).data;let n=0;for(let q=0;q<d.length;q+=4)if(d[q+2]>200&&d[q]>120&&d[q+1]<120)n++;return n}"""); check(blue > 3, f'labo: trait violet dessiné sur le vrai bord ({blue})')
        if '--zoom' in A: pg.screenshot(path=arg('--zoom'))
        check(not pg.errs, 'labo: aucune erreur ni blocage CSP ' + ' | '.join(pg.errs)[:400])
        if '--shot' in A: pg.click('[data-lbcancel]'); pg.screenshot(path=arg('--shot'), full_page=True)

def batch(k):   # les mêmes photos par le bouton de chaque ligne (0) ou par « Tout reconnaître » (1), avec un arrêt après la 3e
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        pg = page(pw, csp=True, net=True); F = sorted(f for f in CARDS if f.startswith('etuis/'))
        pg.set_input_files('#lbFiles', [f'{DIR}/{f}' for f in F]); pg.wait_for_function(f'LB.rows.length==={len(F)}&&LB.rows.every(r=>r.a)&&!LB.busy', timeout=120000)
        cut = None
        if k:
            pg.click('[data-lqall]'); pg.wait_for_function('LB.rows[2].reco', timeout=60000); pg.click('[data-lqall]'); pg.wait_for_function('!LQ_RUN', timeout=60000)
            cut = pg.evaluate('LB.rows.filter(R=>R.find).length'); pg.click('[data-lqall]'); pg.wait_for_function('!LQ_RUN', timeout=180000)
        else:
            for i in range(len(F)): pg.click(f'[data-lbi="{i}"] [data-lqgo]'); pg.wait_for_function(f'LB.rows[{i}].find&&!LB.rows[{i}].reco', timeout=60000)
        if k and '--shot' in A: pg.screenshot(path=arg('--shot'))
        R = pg.evaluate("LB.rows.map(({find:f})=>({c:f.card&&f.card.id,err:f.err||null,msg:f.msg,ko:f.auto&&f.auto.ko,C:f.C,lr:f.bord&&f.bord.lr,tb:f.bord&&f.bord.tb,u:f.bord&&f.bord.u}))")
        print('@@' + json.dumps({'F': F, 'R': R, 'cut': cut, 'tile': pg.inner_text('[data-lbs="reco"]') + ' ' + pg.inner_text('[data-lbs="recod"]'), 'errs': pg.errs}))

def judge_batch(L, check):
    a, b = L
    for f, x, y in zip(a['F'], a['R'], b['R']): check(x == y and y['c'] == CARDS[f], f"tout: {f} · {y['c'] or y['err']} {y['msg'] or ''} (attendu {CARDS[f]}) · " + ('comme sa ligne' if x == y else f'par sa ligne : {x}'))
    check(len(b['F']) == 20 and b['cut'] == 3, f"tout: {len(b['F'])} photos, arrêt après la 3e ({b['cut']}) puis reprise")
    check(b['tile'].startswith('20/20') and not a['errs'] + b['errs'], f"tout: bilan {b['tile']} " + ' | '.join(a['errs'] + b['errs'])[:300])

def main():
    fails = []; only = arg('--only')
    def check(ok, what):
        print(('OK   ' if ok else 'FAIL ') + what, flush=True)
        if not ok: fails.append(what)
    prepare()
    sri = 'sha384-' + base64.b64encode(hashlib.sha384(open(f'{CACHE}/opencv.js', 'rb').read()).digest()).decode()
    check(sri in SRC, "empreinte d'OpenCV = celle du paquet npm")
    if only == 'synth': synth(check)
    if only in (None, 'reco'):
        if not only: ui(check); synth(check)
        L = []
        for p in [subprocess.Popen([sys.executable, __file__, '--recopart', str(i)] + A, stdout=subprocess.PIPE, text=True) for i in range(4)]:
            o = p.communicate()[0]
            if p.returncode or '@@' not in o: check(False, 'reco: un navigateur du banc a échoué : ' + o[-300:])
            else: L += json.loads(o.split('@@')[1])
        judge(L, check)
    if only in (None, 'marge'):
        L = []
        for p in [subprocess.Popen([sys.executable, __file__, '--margepart', str(i)] + A, stdout=subprocess.PIPE, text=True) for i in range(4)]:
            o = p.communicate()[0]
            if p.returncode or '@@' not in o: check(False, 'marge: un navigateur du banc a échoué : ' + o[-300:])
            else: L += json.loads(o.split('@@')[1])
        around(L, check)
    if only in (None, 'app'):
        L = []
        for p in [subprocess.Popen([sys.executable, __file__, '--apppart', str(i)] + A, stdout=subprocess.PIPE, text=True) for i in range(4)]:
            o = p.communicate()[0]
            if p.returncode or '@@' not in o: check(False, 'app: un navigateur du banc a échoué : ' + o[-300:])
            else: L += json.loads(o.split('@@')[1])
        for m in 'uw' if L else '': judge_app([r for r in L if r['m'] == m], check, {'u': 'app', 'w': 'app vendeur'}[m])
    if only in (None, 'tout'):
        L = [p.communicate()[0] for p in [subprocess.Popen([sys.executable, __file__, '--batchpart', str(i)] + A, stdout=subprocess.PIPE, text=True) for i in range(2)]]
        if all('@@' in o for o in L): judge_batch([json.loads(o.split('@@')[1]) for o in L], check)
        else: check(False, 'tout: un navigateur du banc a échoué : ' + ' '.join(o[-300:] for o in L))
    if only in (None, 'comparer'):
        L = []
        for p in [subprocess.Popen([sys.executable, __file__, '--comppart', str(i)] + A, stdout=subprocess.PIPE, text=True) for i in range(4)]:
            o = p.communicate()[0]
            if p.returncode or '@@' not in o: check(False, 'comparer: un navigateur du banc a échoué : ' + o[-300:])
            else: L += json.loads(o.split('@@')[1])
        versus(L, check)
    if only not in ('synth', 'reco', 'labo', 'comparer', 'marge', 'app', 'tout'):
        ps = [subprocess.Popen([sys.executable, __file__, '--part', str(i)] + A, stdout=subprocess.PIPE, text=True) for i in range(4)]
        L = []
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
            for r in ok:
                b, w = (r.get('bord') or {}).get('e') or {}, EDGES[r['f']]
                bad_ = [f"{k} {b.get(k) if b.get(k) is None else round(b[k], 2)} au lieu de {w[k]}" for k in 'lrtb' if (b.get(k) is None) != (w[k] is None) or (w[k] is not None and abs(b[k] - w[k]) > 0.2)]
                half = b and (r['bord']['lr'] is not None and None in (b['l'], b['r']) or r['bord']['tb'] is not None and None in (b['t'], b['b']))
                check(b and not bad_ and not half, f"bords: {r['f']} " + (', '.join(bad_) or f"bords attendus · G/D {r['bord']['lr']} H/B {r['bord']['tb']} · {r['bord']['ms']} ms"))
            L_ = lines(); d = sorted((abs(v / 10 - L_[r['f']][i]), r['f'], 'G/D H/B'.split()[i]) for r in ok if r['f'] in L_ and r.get('bord') for i, v in enumerate((r['bord']['lr'], r['bord']['tb'])) if v)
            if d: print(f"INFO centrage face aux lignes placées à la main : écart médian {d[len(d) // 2][0]:.1f} pt, ≤ 3 pt : {sum(x[0] <= 3 for x in d)}/{len(d)} ; plus grands : " + ', '.join(f'{x[1]} {x[2]} {x[0]:.1f}' for x in d[:-6:-1]))
            print(f"INFO bonnes: {sum(not r.get('err') for r in ok)}/{len(ok)} trouvées ; coins à ≤ 2 % : {sum(x <= 2 for x in g)}/{len(g)} ; {ms[len(ms) // 2]} ms (médiane), {ms[-1]} ms (max), 4 navigateurs à la fois")
        if bad:
            acc = [r for r in bad if not r.get('err')]
            check(not acc, f"fausses: {len(bad)} essais, {len(acc)} mauvaise(s) carte(s) acceptée(s) " + ', '.join(f"{r['f']}→{r['c']}" for r in acc)[:600])
            c = [r for r in bad if r.get('like') is not None]
            print(f"INFO fausses: au plus {max(r['n2'] for r in c)} points, ressemblance {max(r['like'] for r in c)}")
    if only == 'labo': ui(check)
    print(f'\n{len(fails)} échec(s)'); sys.exit(bool(fails))

if '--part' in A: part(int(arg('--part')), 4)
elif '--comppart' in A: compare(int(arg('--comppart')), 4)
elif '--margepart' in A: marge(int(arg('--margepart')), 4)
elif '--apppart' in A: appli(int(arg('--apppart')), 4)
elif '--batchpart' in A: batch(int(arg('--batchpart')))
elif '--recopart' in A: reco(int(arg('--recopart')), 4)
elif '--selftest' in A:   # chaque faute de SABOTE doit être vue par la partie qui la surveille
    from concurrent.futures import ThreadPoolExecutor   # deux fautes à la fois (4 navigateurs chacune) : au-delà, la mémoire manque
    go = lambda k: subprocess.run([sys.executable, __file__, '--only', SABOTE[k][3], '--sabote', k], stdout=subprocess.PIPE, text=True); miss = 0
    with ThreadPoolExecutor(2) as ex:
        for k, p in zip(SABOTE, ex.map(go, SABOTE)):   # un navigateur en panne n'est pas une faute vue
            o = p.stdout; hit = p.returncode == 1 and ('FAIL bords' if k == 'contraste' else f'FAIL {SABOTE[k][3]}') in o and 'navigateur du banc a échoué' not in o; miss += not hit; print('CAUGHT' if hit else 'MISSED', k)
    sys.exit(bool(miss))
else: main()
