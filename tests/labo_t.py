# Labo de gradation (labo.html, RETEX 2 étape 0, 20 déc. 2026 ; brief docs/briefs/retex-2.md) :
#   import  : toutes les photos de tests/photos/retex2/ en une seule importation, chacune analysée ; le labo charge les fichiers du
#             moteur avec la version que nomme index.html ; page non reliée à l'app (aucun lien), noindex ; aucune erreur de script
#   bilan   : verdicts en un tap, correction à la main (outil des coins, éditeur des lignes de l'app) → référence, bilan juste
#   export  : fichier JSON (verdicts, références, mesures), aucune image dedans
#   egalite : chaque photo, dans les deux modes (photos du vendeur, carte en main), donne exactement les mêmes chiffres dans le labo
#             et dans « Vérifier pour la gradation » de l'app (coins, lignes, marge, erreur)
#   tout    : « Tout reconnaître » (lot 15a), recherche simulée (sans réseau ; la vraie : trouver_mesure.py --only tout) : photos l'une après
#             l'autre, avancement, erreur qui n'arrête pas les autres, arrêt et reprise, bilan, effacement en route, marge ± affichée et exportée
#   sw      : avec l'app installée (service worker), labo.html montre le labo, pas l'app
#   python3 tests/labo_t.py [--only <partie>] [--selftest] [--slow]
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import ROOT, ORIGIN, SLOW, entry, main

PHOTOS = sorted(f for f in glob.glob(f'{ROOT}/tests/photos/retex2/*') if re.search(r'\.(jpe?g|png|webp)$', f, re.I))
LABO = ORIGIN + '/labo.html'
WAIT = 180000 if SLOW else 60000
LB_JS = open(f'{ROOT}/labo/labo.js', encoding='utf-8').read()
CODE = {'labo': LB_JS, **{k: open(f'{ROOT}/labo/{k}.js', encoding='utf-8').read() for k in ('reconnaitre', 'trouver')}}

def labo(s, vw=1100, vh=900):
    """Le labo ouvert, avec le sabotage éventuel de labo/labo.js (s.patch['labo'])."""
    ctx = s.b.new_context(viewport={'width': vw, 'height': vh}, device_scale_factor=1, has_touch=vw < 800, is_mobile=vw < 800,
                          service_workers='block', bypass_csp=True, accept_downloads=True)
    pg = ctx.new_page(); pg.errs = []; pg.miss = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.on('response', lambda r: pg.miss.append(r.url) if r.status >= 400 else None)
    for a, n in [(a, src.count(a)) for k, src in CODE.items() for a, _ in s.patch.get(k, [])]:
        if n != 1: s.fails.append(f'run: sabotage not found exactly once in the code files ({n}×): ' + a[:70])
    def router(route):
        u = route.request.url
        if not u.startswith(ORIGIN): return route.abort()
        k = next((k for k in CODE if s.patch.get(k) and f'/labo/{k}.js' in u), None)
        if k:
            r = route.fetch(); body = r.text()
            for a, z in s.patch[k]: body = body.replace(a, z, 1)
            return route.fulfill(response=r, body=body)
        return route.continue_()
    pg.route('**/*', router)
    if SLOW: ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': 6})
    pg.goto(LABO); pg.wait_for_selector('[data-lbadd]', timeout=WAIT)
    return ctx, pg

def import_all(pg, mode='photo'):
    if mode != 'photo': pg.click(f'[data-lbmode="{mode}"]')
    pg.set_input_files('#lbFiles', PHOTOS)
    pg.wait_for_function(f'LB.rows.length==={len(PHOTOS)}&&LB.rows.every(r=>r.a)&&!LB.busy', timeout=WAIT * 2)

ROWS = """LB.rows.map(R=>{const a=R.a;return{n:R.name,mode:R.mode,err:a.err||null,C:a.C||null,L:a.L||null,u:a.u??null,nb:a.nb??null,
  dist:a.dist??null,lr:a.lr??null,tb:a.tb??null}})"""

def body(s, only):
    if not PHOTOS: s.check(False, 'photos de tests/photos/retex2/ introuvables'); return
    rows = {}
    if only in (None, 'import', 'bilan', 'export', 'egalite'):
        ctx, pg = labo(s)
        html = open(f'{ROOT}/index.html', encoding='utf-8').read()
        ver = re.search(r'name="app-version" content="([^"]+)"', html).group(1)
        # 1. le moteur de l'app, à sa version
        srcs = pg.evaluate("[...document.scripts].map(e=>e.getAttribute('src'))")
        want = [f'{f}?v={ver}' for f in ('i18n.js', 'js/etat.js', 'js/cardgeom.js', 'js/gradation.js', 'js/trouver.js', 'js/bord.js')]
        s.check(all(w in srcs for w in want) and pg.inner_text('#lbVer') == ver,
                f'import: le labo charge le moteur de l\'app à sa version {ver} ({", ".join(x for x in srcs if x)})')
        s.check(pg.evaluate("typeof gcFind==='function'&&typeof gcMeasure==='function'&&typeof cgCornerEditor==='function'&&!document.getElementById('lbLoad')"),
                'import: moteur chargé (gcFind, gcMeasure, cgCornerEditor)')
        lab = open(f'{ROOT}/labo.html', encoding='utf-8').read()
        s.check('noindex' in lab and '<style' not in lab and not re.search(r'<script(?![^>]*src=)', lab) and not re.search(r'\son\w+=', lab),
                'import: labo.html noindex, sans script ni style en ligne, sans attribut on…=')
        app_code = html + ''.join(open(f, encoding='utf-8').read() for f in glob.glob(f'{ROOT}/js/*.js'))
        s.check('labo.html' not in app_code, 'import: aucun lien vers le labo dans l\'app')
        # 2. toutes les photos en une seule importation
        import_all(pg)
        rows['photo'] = pg.evaluate(ROWS)
        n = len(PHOTOS)
        s.check(pg.locator('#lbList .lb-row:not(.wait)').count() == n and pg.inner_text('[data-lbs="n"]') == f'{n}/{n}',
                f'import: {n} photos importées d\'un coup, {n} lignes analysées, bilan {n}/{n}')
        s.check(all(r['err'] or (r['C'] and r['L'] and r['u'] is not None) for r in rows['photo']),
                'import: chaque photo a une mesure ou un code de raison')
        imgs = pg.evaluate("[...document.querySelectorAll('#lbList .lb-th img')].filter(i=>i.complete&&i.naturalWidth>0).length")
        s.check(imgs == n, f'import: vignette avec contour et lignes pour chaque photo ({imgs}/{n})')
        codes = pg.evaluate("[...document.querySelectorAll('#lbList .lb-row')].map(li=>li.querySelector('.lb-m').innerText)")
        s.check(all(re.search(r'G/D .+ H/B|^[a-z-]+$', c) for c in codes), 'import: ratios G/D et H/B, ou le code de raison, sur chaque ligne')
        if only in (None, 'bilan', 'export'):
            bilan(s, pg)
            if only != 'bilan': export(s, pg)
        if only in (None, 'egalite'):
            import_all_main(s, pg); rows['main'] = pg.evaluate(ROWS)[n:]
            # photo fabriquée, recadrée au ras de la carte : mesurée en mode vendeur, refusée en main, « recule » ou « étui » (le mode compte vraiment)
            for mode in ('photo', 'main'):
                pg.click(f'[data-lbmode="{mode}"]'); k = pg.evaluate('LB.rows.length'); pg.set_input_files('#lbFiles', ras())
                pg.wait_for_function(f'LB.rows.length==={k + 1}&&LB.rows.every(r=>r.a)&&!LB.busy', timeout=WAIT)
                rows[mode].append(pg.evaluate(ROWS)[k])
            s.check(not rows['photo'][-1]['err'] and rows['main'][-1]['err'] in ('recule', 'etui'),
                    f'egalite: photo recadrée au ras : mesurée en mode vendeur, refusée en main ({rows["photo"][-1]["err"]} / {rows["main"][-1]["err"]})')
        s.check(not pg.errs and not [u for u in pg.miss if 'favicon' not in u], 'labo: aucune erreur de script ni fichier manquant ' + ' | '.join(pg.errs + pg.miss)[:300])
        ctx.close()
    if only in (None, 'egalite'): egalite(s, rows)
    if only in (None, 'tout'): tout(s)
    if only in (None, 'sw'): sw(s)

# recherche simulée : LQF[n] = réponse de la n-ième recherche ('ok', 'ko' non reconnue, 'panne', 'images' = non reconnue faute d'images) ;
# GATE : chaque recherche attend qu'on la laisse finir, pour agir pendant une photo
FAKE = """()=>{window.CALLS=[];window.LQF=[];window.NOW=0;window.MAXI=0;window.GATE=null;LF_CV={};LQ_T=Promise.resolve({});
  lfLoad=async()=>{};lqLoad=async()=>({});
  const S={vu:true,why:null,e:0,s:1,w:3,bord:[[0,0],[1,1]],cadre:null};
  lfEdges=()=>({cotes:{l:S,r:S,t:S,b:{...S,vu:false,w:null}},lr:553,tb:null,u:{lr:1.4,tb:null},ms:5});
  lqFind=async(o,q,st)=>{const n=CALLS.length,k=LQF[n]||'ok';CALLS.push(o.w+'x'+o.h);MAXI=Math.max(MAXI,++NOW);
    if(GATE)await new Promise(r=>GATE.push(r));else await new Promise(r=>setTimeout(r,5));NOW--;
    if(k==='panne')throw new Error('réseau coupé');st.ms=1000*(n+1);st.n=3;st.par='contour';
    if(k==='ko'||k==='images'){st.par=null;st.ko=k==='images'?2:0;return null}
    return{card:{id:'x-'+n,name:'Carte '+n,url:'icons/icon-192.png'},F:{H:null,C:null,like:.9,n2:200,ms:9},bord:null,aussi:[]}}}"""

def tout(s):
    ctx, pg = labo(s, 412, 915); T = 60000 if SLOW else 10000; pg.set_default_timeout(T)   # court : un blocage se voit vite
    btn, st = '[data-lqall]', '#lqSt'
    s.check(pg.is_disabled(btn), 'tout: sans photo, « Tout reconnaître » est inactif')
    import tempfile   # 5 photos et un fichier illisible
    tmp = tempfile.NamedTemporaryFile(prefix='labo-illisible-', suffix='.jpg'); tmp.write(b'pas une image'); tmp.flush()
    files = PHOTOS[:5] + [tmp.name]
    def load():
        pg.set_input_files('#lbFiles', files)
        pg.wait_for_function('LB.rows.length===6&&LB.rows.every(r=>r.a)&&!LB.busy', timeout=T)
    load(); pg.evaluate(FAKE)
    s.check(pg.is_enabled(btn) and pg.inner_text(st) == '' and not pg.locator('[data-lbs="reco"]').count(), 'tout: photos analysées → bouton actif, pas encore de bilan')
    idle = lambda: pg.wait_for_function('!LQ_RUN', timeout=T)
    F = lambda: pg.evaluate("LB.rows.map(R=>R.find?(R.find.err||'ok'):null)")
    tile = lambda: (pg.inner_text('[data-lbs="reco"]'), pg.inner_text('[data-lbs="recod"]'))
    # 1. arrêt pendant la 2e photo : elle se termine, les autres attendent
    pg.evaluate("GATE=[];1"); pg.click(btn); pg.wait_for_function('GATE.length===1')
    s.check(pg.inner_text(btn).endswith('Arrêter') and pg.inner_text(st).startswith('1 / 6'), f'tout: avancement et « Arrêter » pendant la recherche ({pg.inner_text(st)})')
    pg.evaluate('window.B=document.querySelector("[data-lqall]");GATE.shift()()'); pg.wait_for_function('CALLS.length===2&&GATE.length===1')
    s.check(pg.inner_text(st).startswith('2 / 6') and pg.evaluate('B===document.querySelector("[data-lqall]")'), 'tout: 2 / 6 à la photo suivante, bouton « Arrêter » jamais redessiné')
    pg.click(btn); s.check('arrêt' in pg.inner_text(st) and pg.is_disabled(btn), 'tout: arrêt demandé, affiché tout de suite')
    pg.evaluate('GATE.shift()()'); idle()
    s.check(F() == ['ok', 'ok', None, None, None, None] and 'Reste 4 photos' in pg.inner_text(st), f'tout: arrêt après la photo en cours ({F()} ; {pg.inner_text(st)})')
    # 2. reprise : seulement celles qui manquent, une photo en erreur n'arrête pas les autres
    pg.evaluate("GATE=null;LQF=[,,'panne','ko','images'];1"); pg.evaluate("window.VU=[];new MutationObserver(()=>VU.push(document.getElementById('lqSt').textContent)).observe(document.getElementById('lqSt'),{childList:true});1")
    pg.click(btn); idle()
    s.check(F() == ['ok', 'ok', 'panne', 'inconnue', 'inconnue', 'panne'] and pg.evaluate('CALLS.length') == 5, f'tout: la reprise fait les 4 restantes, erreurs comprises ({F()})')
    seen = list(dict.fromkeys(x.split(' ·')[0] for x in pg.evaluate('VU') if ' / ' in x))
    s.check(seen == ['3 / 6', '4 / 6', '5 / 6', '6 / 6'], f'tout: la reprise continue le compte ({seen})')
    s.check(pg.evaluate('MAXI') == 1, 'tout: jamais deux recherches à la fois')
    a = tile(); s.check(a == ('2/6', '2 non reconnues · 2 en erreur · 4 s par photo (médiane)'), f'tout: bilan, reconnues, non reconnues, en erreur, temps médian ({a})')
    # 3. nouvel appui : l'erreur de réseau et la recherche sans images, pas la vraie « non reconnue » ni la photo illisible
    s.check('Reste 2 photos' in pg.inner_text(st), f'tout: reste 2 photos ({pg.inner_text(st)})')
    pg.click(btn); idle()
    s.check(F() == ['ok', 'ok', 'ok', 'inconnue', 'ok', 'panne'] and pg.evaluate('CALLS.length') == 7 and pg.is_disabled(btn) and pg.inner_text(st) == '',
            f'tout: un nouvel appui reprend les photos en erreur seulement ({F()})')
    # 4. même recherche que le bouton de la ligne, bilan mis à jour par la ligne aussi
    pg.click('[data-lbi="3"] [data-lqgo]'); pg.wait_for_function('CALLS.length===8&&!LB.rows[3].reco'); s.check(tile()[0] == '5/6', f'tout: bilan à jour après le bouton d\'une ligne ({tile()})')
    # 5. marge ± du nouveau moteur, affichée et exportée ; rien pour un sens sans chiffre
    x = pg.inner_text('[data-lbi="0"]').split('Vrai bord')[1].split('\n')[0]
    s.check('55,3/44,7 ± 1,4 ·' in x and x.count('±') == 1, f'tout: marge ± à côté de « Vrai bord » ({x})')
    d = pg.evaluate('lbData()'); s.check(d['photos'][0]['trouver']['bord']['u'] == {'lr': 1.4, 'tb': None} and d['bilan']['rOk'] == 5, 'tout: marge ± et bilan dans l\'export')
    s.check(pg.evaluate('document.documentElement.scrollWidth-innerWidth') <= 0, 'tout: rien ne dépasse de l\'écran (412 px)')
    # 6. « Tout effacer » pendant une recherche : pas d'erreur, liste vide
    pg.click('[data-lbclear]'); load(); pg.evaluate('GATE=[];1'); pg.click(btn); pg.wait_for_function('GATE.length===1'); pg.click('[data-lbclear]')
    pg.evaluate('GATE.shift()()'); idle(); s.check(pg.evaluate('LB.rows.length') == 0 and pg.evaluate('CALLS.length') == 9 and pg.is_disabled(btn), 'tout: effacer en route arrête tout')
    s.check(not pg.errs, 'tout: aucune erreur de script ' + ' | '.join(pg.errs)[:300]); ctx.close()

# l'app installée (service worker actif) ne remplace pas le labo : sans l'exception de sw.js, labo.html affichait l'app
def sw(s):
    ctx = s.b.new_context(viewport={'width': 412, 'height': 915}, service_workers='allow')
    pg = ctx.new_page()
    def router(route):
        u = route.request.url
        if not u.startswith(ORIGIN): return route.abort()
        if s.patch.get('sw') and u.split('?')[0].endswith('/sw.js'):
            r = route.fetch(); body = r.text()
            for a, z in s.patch['sw']: body = body.replace(a, z, 1)
            return route.fulfill(response=r, body=body)
        return route.continue_()
    ctx.route('**/*', router)
    pg.goto(ORIGIN + '/index.html')
    # l'app n'enregistre son service worker qu'en https : on le fait ici (comme sw_t), puis on attend qu'il contrôle la page
    pg.evaluate("navigator.serviceWorker.register('sw.js')")
    pg.wait_for_function('!!navigator.serviceWorker.controller', timeout=WAIT)
    pg.goto(LABO)
    try: pg.wait_for_selector('[data-lbadd]', timeout=15000); ok = True
    except Exception: ok = False
    s.check(ok and 'Labo' in pg.title(), f'sw: app installée (service worker actif) : labo.html affiche bien le labo ({pg.title()})')
    ctx.close()

_RAS = []
def ras():
    if not _RAS:
        import tempfile
        from gradation_t import SELLER   # photo d'annonce synthétique, recadrée au ras de la carte (banc de la gradation)
        f = tempfile.NamedTemporaryFile(prefix='labo-ras-', suffix='.png', delete=False); f.write(SELLER(53, 51, (235, 200, 40), (40, 42, 48), 31)); f.close()
        _RAS.append(f.name)
    return _RAS[0]

def import_all_main(s, pg):
    n = len(PHOTOS)
    pg.click('[data-lbmode="main"]'); pg.set_input_files('#lbFiles', PHOTOS)
    pg.wait_for_function(f'LB.rows.length==={2 * n}&&LB.rows.every(r=>r.a)&&!LB.busy', timeout=WAIT * 2)
    s.check(pg.evaluate(f'LB.rows.slice({n}).every(R=>R.mode==="main")'), 'import: le mode « carte en main » s\'applique aux photos importées ensuite')

def lbn(x):   # lbN du labo : arrondi au dixième comme Math.round (0,95 → 1), virgule, sans « ,0 »
    import math; v = math.floor(x * 10 + 0.5) / 10; return (str(int(v)) if v == int(v) else str(v)).replace('.', ',')

def stats(pg): return {k: pg.inner_text(f'[data-lbs="{k}"]') for k in ('c', 'l', 'gap')}

def bilan(s, pg):
    ok = pg.evaluate('LB.rows.findIndex(R=>!R.a.err&&!R.a.nb)')
    bad = pg.evaluate(f'LB.rows.findIndex((R,i)=>!R.a.err&&i!=={ok})')
    s.check(ok >= 0 and bad >= 0, f'bilan: deux photos mesurées pour l\'essai ({ok}, {bad})')
    if ok < 0 or bad < 0: return
    row = lambda i: f'#lbList [data-lbi="{i}"] '
    # photo jugée juste : référence = mesure automatique, écart 0
    pg.click(row(ok) + '[data-lbv="c1"]'); pg.click(row(ok) + '[data-lbv="l1"]')
    st = stats(pg)
    s.check(st == {'c': '1/1', 'l': '1/1', 'gap': '0 pt'}, f'bilan: contour et lignes justes → 1/1, 1/1, écart 0 ({st})')
    # photo dont le contour est faux : l'outil des coins de l'app s'ouvre, puis l'éditeur des lignes
    pg.click(row(bad) + '[data-lbv="c0"]')
    pg.wait_for_selector('#lbEd:not([hidden]) #lbCorners .cg-cv', timeout=WAIT)
    pg.click('#lbCorners [data-cgok]'); pg.wait_for_selector('#lbEd #gcCv', timeout=WAIT)
    s.check(pg.evaluate("GC&&GC.f&&GC.step==='fa'"), 'bilan: contour faux → outil des coins, puis les 4 lignes (outils de l\'app)')
    for _ in range(12): pg.click('#lbEd [data-gcstep="1"]')   # ligne de gauche : 12 px vers la droite
    pg.click('#lbEd [data-gcnext]'); pg.wait_for_selector('#lbEd', state='hidden')
    r = pg.evaluate(f'(()=>{{const R=LB.rows[{bad}];return{{ref:R.ref,a:{{lr:R.a.lr,tb:R.a.tb,L:R.a.L}},gap:lbGap(R)}}}})()')
    ref = r['ref'] or {}
    s.check(ref.get('manual') and ref.get('ml') and abs(ref['L']['il'] - r['a']['L']['il'] - 12) < 1e-6 and ref['lr'] != r['a']['lr'],
            f'bilan: référence = mesure corrigée à la main (ligne gauche +12 px, G/D {r["a"]["lr"]} → {ref.get("lr")})')
    # retour du 20 déc. : coins validés sans les bouger → pas « coins corrigés » ; lignes bougées → verdict « Lignes : fausses »
    s.check(ref.get('mc') is False, f'bilan: coins validés sans les bouger → non comptés comme corrigés (mc {ref.get("mc")})')
    s.check(pg.evaluate(f'LB.rows[{bad}].v.l') is False, 'bilan: lignes bougées à la main → verdict « Lignes : fausses » mis tout seul')
    want = (abs(r['a']['lr'] - ref.get('lr', 0)) + abs(r['a']['tb'] - ref.get('tb', 0))) / 20
    s.check(r['gap'] is not None and abs(r['gap'] - want) < 1e-9 and r['gap'] > 0, f'bilan: écart = moyenne des écarts G/D et H/B en points ({r["gap"]} ; attendu {want})')
    st = stats(pg); g = (0 + want) / 2
    s.check(st['c'] == '1/2' and st['l'] == '1/2' and st['gap'] == lbn(g) + ' pt',
            f'bilan: 1 contour juste sur 2, écart moyen {g:.2f} pt affiché ({st})')
    s.check('corrigés à la main' in pg.inner_text(row(bad) + '.lb-ref'), 'bilan: la ligne de la photo montre la référence corrigée à la main')
    # même verdict re-touché : effacé
    pg.click(row(ok) + '[data-lbv="l1"]'); st = stats(pg)
    s.check(st['l'] == '0/1', f'bilan: un second tap sur le même verdict l\'efface ({st})')
    pg.click(row(ok) + '[data-lbv="l1"]')
    # grande vue
    pg.click(row(bad) + '[data-lbzoom]'); pg.wait_for_selector('#lbEd .lb-bigimg', timeout=WAIT)
    s.check('jaune' in pg.inner_text('#lbEd'), 'bilan: grande vue d\'une photo, avec la référence corrigée')
    pg.click('#lbEd [data-lbcancel]')
    # correction reprise, un coin déplacé au clavier : compté comme « coins corrigés »
    pg.click(row(bad) + '[data-lbfix]'); pg.wait_for_selector('#lbEd:not([hidden]) #lbCorners .cg-cv', timeout=WAIT)
    pg.focus('#lbCorners .cg-cv')
    for _ in range(8): pg.keyboard.press('ArrowRight')
    pg.click('#lbCorners [data-cgok]'); pg.wait_for_selector('#lbEd #gcCv', timeout=WAIT)
    pg.click('#lbEd [data-gcnext]'); pg.wait_for_selector('#lbEd', state='hidden')
    mc = pg.evaluate(f'LB.rows[{bad}].ref.mc')
    s.check(mc is True and 'coins' in pg.inner_text(row(bad) + '.lb-ref'), f'bilan: un coin déplacé → « coins corrigés à la main » (mc {mc})')

def export(s, pg):
    with pg.expect_download() as d: pg.click('[data-lbexp]')
    path = d.value.path(); raw = open(path, encoding='utf-8').read(); data = json.loads(raw)
    n = len(PHOTOS); ph = data.get('photos', [])
    s.check(data.get('labo') == 1 and len(ph) == n and [p['fichier'] for p in ph] == [os.path.basename(f) for f in PHOTOS],
            f'export: un fichier JSON avec les {n} photos, par leur nom ({d.value.suggested_filename})')
    s.check(not re.search(r'data:image|base64|"d":', raw) and len(raw) < 4000 * n, f'export: aucune image dans le fichier ({len(raw)} octets)')
    ex = sum(1 for p in ph if p['verdict']['contour'] is not None)
    refs = [p for p in ph if p['reference']]
    s.check(ex == 2 and len(refs) == 2 and any(p['reference']['main'] for p in refs)
            and all('coinsMain' in p['reference'] and 'lignesMain' in p['reference'] for p in refs) and all('auto' in p and 'ecart' in p for p in ph),
            'export: verdicts, références (dont une corrigée à la main), mesures automatiques et écarts')
    s.check(data['bilan']['cOk'] == 1 and data['bilan']['cN'] == 2, 'export: le bilan du fichier est celui de la page')

# l'app : « Vérifier pour la gradation » d'une carte de la Wishlist (photos du vendeur) ou de la Collection (carte en main),
# photo importée à l'étape recto, coins validés tels que détectés, biais accepté : ce que l'utilisateur fait
APP_AFTER = "!document.querySelector('.gc-busy')&&!!document.querySelector('#gcCv,.gc-err,.gc-nb,[data-gcskewgo],#gcCorners .cg-cv')"
APP_READ = """(()=>{if(GC.err)return{err:GC.err};const F=GC.f,m=gcRatio(F.L);
  return{C:GC.p.f.C,L:F.L,u:F.u,nb:F.nb,dist:F.dist,lr:m?m.lr:null,tb:m?m.tb:null}})()"""

def egalite(s, rows):
    from commun import Suite
    ctx, pg = s.page(coll=[entry(1, status='wish'), entry(2)])
    for mode, uid in (('photo', 'u1'), ('main', 'u2')):
        got = rows.get(mode) or []; files = PHOTOS + [ras()]
        if len(got) != len(files): s.check(False, f'egalite: mesures du labo en mode {mode} manquantes'); continue
        same = 0
        for f, lb in zip(files, got):
            pg.evaluate('u=>{closeModal();gcOpen(u)}', uid); pg.wait_for_selector('#gcGal', state='attached', timeout=WAIT)
            pg.set_input_files('#gcGal', f)
            pg.wait_for_function(APP_AFTER, timeout=WAIT)
            # carte non trouvée (RETEX 2, A4, 20 déc.) : le labo le note « nocard », l'app ouvre l'outil des coins sur un rectangle par défaut
            nocard = pg.evaluate("!!GC.p.f?.nocard")
            if pg.locator('#gcCorners .cg-cv').count():
                pg.wait_for_timeout(100); pg.click('#gcCorners [data-cgok]')
                pg.wait_for_function("!document.querySelector('#gcCorners')&&" + APP_AFTER, timeout=WAIT)
            if pg.locator('[data-gcskewgo]').count(): pg.click('[data-gcskewgo]'); pg.wait_for_function(APP_AFTER, timeout=WAIT)
            app = pg.evaluate(APP_READ)
            name = 'photo recadrée au ras' if f == files[-1] else os.path.basename(f)
            if lb['err'] == 'nocard' or nocard:
                eq = lb['err'] == 'nocard' and nocard
                diff = f'labo {lb["err"]} / app {"coins à placer" if nocard else app.get("err") or "mesurée"}'
            elif lb['err'] or app.get('err'):
                eq = lb['err'] == app.get('err')
                diff = f'labo {lb["err"]} / app {app.get("err")}'
            else:
                eq = all(lb[k] == app[k] for k in ('C', 'L', 'u', 'nb', 'dist', 'lr', 'tb'))
                diff = ' ; '.join(f'{k}: labo {lb[k]} / app {app[k]}' for k in ('C', 'L', 'u', 'nb', 'dist', 'lr', 'tb') if lb[k] != app[k])[:300]
            if not eq: s.check(False, f'egalite: {name} ({mode}) : {diff}')
            same += eq
        s.check(same == len(files), f'egalite: mode {"photos du vendeur" if mode == "photo" else "carte en main"} : {same}/{len(files)} photos aux mêmes chiffres que l\'app')
    s.errors(pg, 'egalite (app)')
    ctx.close()

SABOTAGES = {
    'tout arrêt':  {'reconnaitre': [("if(run.stop||i<0)break;", "if(i<0)break;")], 'only': 'tout'},
    'tout effacer': {'reconnaitre': [("if(run.stop||i<0)break;", "if(run.stop)break;")], 'only': 'tout'},
    'tout reprise': {'reconnaitre': [("const L=LB.rows.filter(lqTodo),n=", "const L=[...LB.rows],n="), ("if(R.reco||!lqTodo(R))continue;", "if(R.reco)continue;")], 'only': 'tout'},
    'tout images': {'reconnaitre': [("(R.find.err!=='inconnue'||R.find.auto.ko>0)", "R.find.err!=='inconnue'")], 'only': 'tout'},
    'tout ensemble': {'reconnaitre': [("lqBar();await lqRun(i);", "lqBar();lqRun(i);")], 'only': 'tout'},
    'tout bilan':  {'labo': [("rErr:F.filter(f=>f.err==='panne').length", "rErr:0")], 'only': 'tout'},
    'tout marge':  {'trouver': [("b[k]==null?'':", "true?'':")], 'only': 'tout'},
    'tout export': {'labo': [("tb:R.find.bord.tb,u:R.find.bord.u,", "tb:R.find.bord.tb,")], 'only': 'tout'},
    'coins bouges':  {'labo': [("mc:lbMoved(m.C,R.a.C)", "mc:true")], 'only': 'bilan'},
    'verdict lignes': {'labo': [("if(ml)R.v.l=false;", "")], 'only': 'bilan'},
    'export main':  {'labo': [(",coinsMain:!!R.ref.mc,lignesMain:!!R.ref.ml}", "}")], 'only': 'export'},
    'sw':          {'sw': [("if (url.pathname.endsWith('/labo.html') || url.pathname.includes('/labo/')) return;", "")], 'only': 'sw'},
    'version':     {'labo': [(".filter(s=>LB_ENGINE.test(s.split('?')[0]))", ".filter(s=>LB_ENGINE.test(s.split('?')[0])).map(s=>s.split('?')[0])")], 'only': 'import'},
    'multiple':    {'labo': [('<input type="file" accept="image/*" multiple id="lbFiles" hidden>', '<input type="file" accept="image/*" id="lbFiles" hidden>')], 'only': 'import'},
    'vignette':    {'labo': [("if(C&&L)lines(C,L,'#ff4fa3');", "if(C&&L&&o.w>9e9)lines(C,L,'#ff4fa3');"), ("R.thumb=o?lbThumb(", "R.thumb=o&&R.a.err?lbThumb(")], 'only': 'import'},
    'bilan':       {'labo': [("cOk:c.filter(R=>R.v.c).length", "cOk:c.length")], 'only': 'bilan'},
    'ecart':       {'labo': [("return(Math.abs(a.lr-r.lr)+Math.abs(a.tb-r.tb))/20;", "return Math.abs(a.lr-r.lr)/10;")], 'only': 'bilan'},
    'reference':   {'labo': [("const L={...F.L},r=gcRatio(L)", "const L={...m.L},r=gcRatio(L)")], 'only': 'bilan'},
    'export image': {'labo': [("return{fichier:R.name,", "return{vignette:R.thumb,fichier:R.name,")], 'only': 'export'},
    'mode':        {'labo': [("f=gcFind(o,{photo:mode==='photo'})", "f=gcFind(o,{photo:true})")], 'only': 'egalite'},
    'pixels':      {'labo': [("return{o:cgPixels(img,GC_MAXPX)}", "return{o:cgPixels(img,2000)}")], 'only': 'egalite'},
}

if __name__ == '__main__':
    main('labo_t', body, SABOTAGES)
