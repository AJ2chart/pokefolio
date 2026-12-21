# Banc du RETEX 2 (gradation sur photos de vendeurs, brief docs/briefs/retex-2.md, lot A) : chaque photo de tests/photos/retex2/
# passe dans le moteur de l'app (chemin du labo, que tests/labo_t.py prouve identique à « Vérifier pour la gradation »), mode
# photos du vendeur. Pour chacune : erreur ou coins trouvés, écart des coins à la référence de l'utilisateur (references.json,
# en % de la hauteur de la carte), centrage G/D et H/B, et le résultat attendu du tableau du brief quand il est chiffrable.
#   REF : état de chaque photo au dernier lot accepté. Une photo qui se dégrade (contour trouvé → refusé, coins plus loin de la
#   référence, attendu du brief perdu) est une ALERTE ; une photo qui s'améliore est signalée en INFO (mettre REF à jour).
#   Étuis (lot A-2, 20 déc. 2026) : les 20 photos de etuis/ (cartes en toploader, coins de la carte dans etuis/references.json).
#   Pour chacune : refus ou contour, écart des coins (juste ≤ CTOL %), et écart G/D + H/B (points sur 100) à la mesure du moteur
#   faite sur les coins de référence (même moteur, seuls les coins changent : c'est l'erreur due au contour).
#   python3 tests/retex2_t.py [--only <début du nom d'une photo, « etuis/ » pour les étuis>]
import json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import ROOT, ORIGIN, SLOW, main

DIR = f'{ROOT}/tests/photos/retex2'
REFS = json.load(open(f'{DIR}/references.json', encoding='utf-8'))['photos']
REFS.update({'etuis/' + f: {'reference': {'coins': v['coins']}} for f, v in json.load(open(f'{DIR}/etuis/references.json', encoding='utf-8'))['photos'].items()})
IMG = lambda d: sorted(f for f in os.listdir(d) if re.search(r'\.(jpe?g|png|webp)$', f, re.I) and not f.startswith('planche'))
PHOTOS = IMG(DIR) + ['etuis/' + f for f in IMG(f'{DIR}/etuis')]
CTOL = 1.0    # coins « justes » : chacun à moins de 1 % de la hauteur de la carte de la référence (≈ 0,9 mm)

# attendu du brief, vérifiable par la machine : (description, fonction(r) → bool) ; r = résultat de l'analyse
NOERR = lambda r: not r['err']
NEAR = lambda lr, tb, tol=10: lambda r: not r['err'] and abs(r['lr'] - lr) <= tol and abs(r['tb'] - tb) <= tol
EXPECT = {
    'noctali-recto-scan-capture.jpg': ('contour juste sans aide ; G/D et H/B à ± 1 de 51/49', NEAR(510, 510)),
    'noctali-verso-scan-capture.jpg': ('mesuré (pas de « Recule un peu »)', NOERR),
    'dracaufeu-obf-recto-toploader.webp': ('jamais « Carte trop petite »', lambda r: r['err'] != 'small'),
    'dracaufeu-obf-recto-toploader-capture.jpg': ('jamais « Carte trop petite »', lambda r: r['err'] != 'small'),
    'dracaufeu-mew-recto-toploader-capture.jpg': ('mesuré (pas de refus)', NOERR),
    # cas 7 (21 déc. 2026) : carte nue plein cadre sur fond clair à motif ; jamais une mesure au contour faux
    'dracolosse-asc-recto-plein-cadre.jpg': (f'contour juste (≤ {CTOL} %)', lambda r: r['cerr'] is not None and r['cerr'] <= CTOL),
    'dracolosse-asc-recto-plein-cadre-capture.jpg': (f'contour juste (≤ {CTOL} %)', lambda r: r['cerr'] is not None and r['cerr'] <= CTOL),
}

# état au 20 déc. 2026 (moteur v-190, avant le lot A) : err, ou coins à la référence (cerr, %) ; ok : attendu du brief tenu
REF = {
    'dracaufeu-151-recto-toploader.jpg': {'err': 'etui'},
    'dracaufeu-mew-recto-toploader-capture.jpg': {'err': 'etui', 'ok': False},
    'dracaufeu-obf-recto-toploader-capture.jpg': {'err': 'nocard', 'ok': True},   # A-1 : mesurée à tort → « recule » (accepté) ; A4 : → coins à la main
    'dracaufeu-obf-recto-toploader.webp': {'err': 'nocard', 'ok': True},   # 20 déc., A4 : tache = haut de la carte seul (pas « trop petite ») → coins à la main
    'dracaufeu-obf-verso-capture.jpg': {},   # 20 déc., A1 : bandes de la capture retirées → mesurée (était « flou ») ; sans bordure (lot B)
    'dracolosse-asc-recto-fond-blanc-capture.jpg': {'cerr': 0.03, 'dc': 0.72},
    'dracolosse-asc-recto-fond-sombre-capture.jpg': {'cerr': 11.39, 'dc': 48.4},
    'dracolosse-asc-recto-presentoir.webp': {'cerr': 40.84, 'dc': 6.27},
    # cas 7 (21 déc. 2026, gcFull + gcFullSnap) : « coupée » en v-194 (carte nue plein cadre, fond clair à motif ombré en bas) ; la capture
    # (bordure gauche argentée en dégradé, redressement de cgCase faussé de 2 %) : côtés reposés sur la photo
    'dracolosse-asc-recto-plein-cadre.jpg': {'cerr': 0.68, 'dc': 3.73, 'ok': True},
    'dracolosse-asc-recto-plein-cadre-capture.jpg': {'cerr': 0.85, 'dc': 6.11, 'ok': True},
    'noctali-recto-scan-capture.jpg': {'lr': 512, 'tb': 522, 'ok': False},   # 20 déc., A1 + A3 : était « étui » ; attendu ≈ 51/49 · 51/49
    'noctali-verso-scan-capture.jpg': {'lr': 541, 'tb': 528, 'ok': True},   # 21 déc., A6 : était « reflet » (blanc imprimé de la Pokéball) ; bas sur le fond ramené (± 9,9 : « bords courbés » à tort, B5)
    'pharamp-cri-recto-capture.jpg': {'cerr': 27.32, 'dc': 99.0},   # 20 déc., A-1 : 22,65 → 27,32 % (faux avant comme après), accepté par l'utilisateur
    'pikachu-asc-recto-biais-capture.jpg': {},
    'pikachu-asc-recto-capture.jpg': {'cerr': 1.38, 'dc': 7.37},   # 20 déc., A1 : 6,65 → 1,38 %
    'pikachu-asc-verso-capture.jpg': {},
    # étuis (20 déc., A-2 : carte cherchée dans l'étui, cgCase) : coins à la référence (cerr, %) et centrage dû au contour (dc, points) ;
    # au départ de A-2 : 11 refusées (« étui », « coupée »), 9 mesurées de 3,9 à 13,8 % (01 et 05 : inchangées, contour mêlé de l'ancien moteur)
    'etuis/01-psykokwak-toploader.jpg': {'cerr': 3.86, 'dc': 8.55},
    'etuis/02-mega-lucario-toploader.jpg': {'cerr': 1.79, 'dc': 10.7},
    'etuis/03-mega-dracolosse-1-toploader.jpg': {'cerr': 1.59, 'dc': 5.36},
    'etuis/04-victini-toploader.jpg': {'cerr': 0.15, 'dc': 0.79},
    'etuis/05-elekable-toploader.jpg': {'cerr': 3.96, 'dc': 19.28},
    'etuis/06-mega-dracolosse-2-toploader.jpg': {'cerr': 2.11, 'dc': 5.85},
    'etuis/07-mega-brutalibre-toploader.jpg': {'cerr': 0.95, 'dc': 4.27},
    'etuis/08-raikou-toploader.jpg': {'cerr': 0.18, 'dc': 0.69},
    'etuis/09-metalosse-toploader.jpg': {'cerr': 0.2, 'dc': 0.95},
    'etuis/10-metamorph-toploader.jpg': {'cerr': 0.12, 'dc': 0.91},
    'etuis/11-zekrom-toploader.jpg': {'cerr': 0.57, 'dc': 0.62},
    'etuis/12-plumeline-toploader.jpg': {'cerr': 0.74, 'dc': 5.9},
    'etuis/13-zeraora-toploader.jpg': {'cerr': 0.07, 'dc': 0.79},
    'etuis/14-mega-sarmurai-toploader.jpg': {'cerr': 0.79, 'dc': 1.72},
    'etuis/15-mega-dracaufeu-x-toploader.jpg': {'cerr': 1.03, 'dc': 2.96},
    'etuis/16-pikachu-ex-1-toploader.jpg': {'cerr': 1.42, 'dc': 3.47},
    'etuis/17-mew-ex-toploader.jpg': {'cerr': 1.26, 'dc': 1.91},
    'etuis/18-chochodile-toploader.jpg': {'cerr': 0.82, 'dc': 5.4},
    'etuis/19-kyogre-toploader.jpg': {'cerr': 0.13, 'dc': 0.7},
    'etuis/20-pikachu-ex-2-toploader.jpg': {'cerr': 0.6, 'dc': 0.65},
}

# R : coins de référence (pixels du fichier) → aussi la mesure du moteur sur ces coins (rm) ; k : échelle fichier → photo lue
ANALYZE = """async ([url,mode,R])=>{const b=await (await fetch(url)).blob(),f=new File([b],url.split('/').pop(),{type:b.type});
  const{a,o}=await lbAnalyze(f,mode),bm=await createImageBitmap(b),k=o?o.w/bm.width:1;let rm=null;
  if(R&&o){const m=lbMeasure(o,R.map(([x,y])=>[x*k,y*k]));rm={err:m.err||null,lr:m.lr??null,tb:m.tb??null,nb:!!m.nb}}
  return{err:a.err||null,C:a.C?a.C.map(([x,y])=>[x/k,y/k]):null,lr:a.lr??null,tb:a.tb??null,u:a.u??null,
  nb:!!a.nb,dist:!!a.dist,sk:!!a.sk?.bad,ms:a.ms,rm,why:(a.why||[]).map(w=>w.k==='ded'?'ded-'+w.s:'res')}}"""
# même analyse sur la photo réduite (facteur z, JPEG) : image trop petite (A6)
SMALL = """async ([url,z])=>{const b=await (await fetch(url)).blob(),bm=await createImageBitmap(b),c=document.createElement('canvas');
  c.width=Math.round(bm.width*z);c.height=Math.round(bm.height*z);c.getContext('2d').drawImage(bm,0,0,c.width,c.height);
  const s=await new Promise(ok=>c.toBlob(ok,'image/jpeg',0.92)),{a,o}=await lbAnalyze(new File([s],'petite.jpg',{type:'image/jpeg'}),'photo'),k=o?o.w/c.width:1;
  return{err:a.err||null,C:a.C?a.C.map(([x,y])=>[x/k/z,y/k/z]):null,u:a.u??null,why:(a.why||[]).map(w=>w.k==='ded'?'ded-'+w.s:'res')}}"""
# marge honnête (A6, 21 déc. 2026) : sur chaque photo d'étui, l'erreur due au contour (par axe, cadre de 3 mm) tient dans la marge
# annoncée. Exceptions connues : 01 et 05, contours faux de l'ancien moteur, sans signe repérable (RETEX du brief, A-2)
UTOL = 0.15
UKNOWN = {'etuis/01-psykokwak-toploader.jpg', 'etuis/05-elekable-toploader.jpg'}
SMALLS = ('etuis/08-raikou-toploader.jpg', 'etuis/13-zeraora-toploader.jpg', 'etuis/20-pikachu-ex-2-toploader.jpg')

def homog(C, W=63, H=88):   # carte (mm) → photo, d'après ses 4 coins (même calcul que cgHomography)
    A, B = [], []
    for (u, v), (x, y) in zip([(0, 0), (W, 0), (W, H), (0, H)], C):
        A += [[u, v, 1, 0, 0, 0, -u * x, -v * x], [0, 0, 0, u, v, 1, -u * y, -v * y]]; B += [x, y]
    return np.append(np.linalg.solve(np.array(A, float), np.array(B, float)), 1).reshape(3, 3)

def dcent(C, R, b=3.0, axes=False):
    """Écart de centrage dû au contour seul, en points (G/D + H/B) : un cadre intérieur fictif à b mm du bord de la carte de
    référence est remesuré dans le contour trouvé ; avec le contour de référence, 50/50 exactement. Indépendant de la détection
    des lignes (lot B) : c'est ce que le contour coûte à la mesure."""
    if not C or not R: return None
    M = np.linalg.inv(homog(C)) @ homog(R)
    def P(u, v): q = M @ [u, v, 1]; return q[:2] / q[2]
    t = np.linspace(10, 78, 9); s_ = np.linspace(8, 55, 9)
    l = np.mean([P(b, y)[0] for y in t]); r = 63 - np.mean([P(63 - b, y)[0] for y in t])
    tp = np.mean([P(x, b)[1] for x in s_]); bt = 88 - np.mean([P(x, 88 - b)[1] for x in s_])
    if min(l + r, tp + bt) <= 0: return (99.0, 99.0) if axes else 99.0
    a, z = abs(100 * l / (l + r) - 50), abs(100 * tp / (tp + bt) - 50)
    return (round(min(99.0, a), 2), round(min(99.0, z), 2)) if axes else round(min(99.0, a + z), 2)

def cerr(C, R, h):   # plus grand écart d'un coin à la référence, en % de la hauteur de la carte sur la photo
    if not C or not R: return None
    return round(max(((c[0] - r[0]) ** 2 + (c[1] - r[1]) ** 2) ** 0.5 for c, r in zip(C, R)) / h * 100, 2)

def body(s, only):
    ctx = s.b.new_context(viewport={'width': 1000, 'height': 800}, service_workers='block', bypass_csp=True)
    def router(route):
        u = route.request.url
        if s.patch.get('js') and re.search(r'/js/\w+\.js', u):
            r = route.fetch(); b = r.text()
            for a, z in s.patch['js']: b = b.replace(a, z, 1)
            return route.fulfill(response=r, body=b)
        return route.continue_()
    ctx.route('**/*', router)
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    if SLOW: ctx.new_cdp_session(pg).send('Emulation.setCPUThrottlingRate', {'rate': 6})
    pg.goto(ORIGIN + '/labo.html'); pg.wait_for_selector('[data-lbadd]', timeout=60000)
    rows = []
    for f in PHOTOS:
        if only and not f.startswith(only): continue
        ref = (REFS.get(f) or {}).get('reference') or {}
        r = pg.evaluate(ANALYZE, [f'{ORIGIN}/tests/photos/retex2/{f}', 'photo', ref.get('coins') if f.startswith('etuis/') else None])
        if r['rm']: ref = {**ref, 'lr': r['rm']['lr'], 'tb': r['rm']['tb']} if not r['rm']['err'] and not r['rm']['nb'] else ref
        R = ref.get('coins'); h = None
        if R: h = (((R[3][0] - R[0][0]) ** 2 + (R[3][1] - R[0][1]) ** 2) ** 0.5 + ((R[2][0] - R[1][0]) ** 2 + (R[2][1] - R[1][1]) ** 2) ** 0.5) / 2
        r['cerr'] = cerr(r['C'], R, h) if h else None
        r['dc'] = dcent(r['C'], R) if R and not r['err'] else None
        if f.startswith('etuis/') and r['dc'] is not None:
            ax = dcent(r['C'], R, axes=True); r['ax'] = [float(x) for x in ax]
            if f not in UKNOWN: s.check(max(ax) <= r['u'] + UTOL, f"{f}: marge honnête, erreur due au contour G/D {ax[0]} H/B {ax[1]} ≤ ± {r['u']} {r['why']}")
        r['gap'] = round((abs(r['lr'] - ref['lr']) + abs(r['tb'] - ref['tb'])) / 20, 2) if ref.get('lr') and r['lr'] is not None and not r['nb'] else None
        e = EXPECT.get(f); r['ok'] = e[1](r) if e else None
        rows.append((f, r, e))
        print(f"INFO {f:46} {r['err'] or 'mesurée':9} coins {'—' if r['cerr'] is None else str(r['cerr']) + ' %':>8} "
              f"{'' if r['dc'] is None else 'centrage ' + str(r['dc']) + ' pt '}G/D {r['lr'] if r['lr'] is not None else '—'} H/B {r['tb'] if r['tb'] is not None else '—'} ± {r['u']}"
              f"{' sans-bordure' if r['nb'] else ''}{' biais' if r['sk'] else ''}{' bords-courbes' if r['dist'] else ''}"
              f"{'' if not r['rm'] else ' [réf. ' + (r['rm']['err'] or ('sans-bordure' if r['rm']['nb'] else f"{r['rm']['lr']}/{r['rm']['tb']}")) + ']'}"
              f"{'' if r['gap'] is None else ' écart ' + str(r['gap'])}{'' if e is None else ' | attendu : ' + e[0] + (' ✓' if r['ok'] else ' ✗')}", flush=True)
        was = REF.get(f)
        if was is None: s.check(False, f'{f}: absente de REF (état de référence à noter)'); continue
        worse = []
        if not was.get('err') and r['err']: worse.append(f"refusée ({r['err']}) alors qu'elle était mesurée")
        if was.get('cerr') is not None and (r['cerr'] is None or r['cerr'] > was['cerr'] + 0.3): worse.append(f"coins à {r['cerr']} % de la référence (avant {was['cerr']} %)")
        for k in ('lr', 'tb'):
            if was.get(k) is not None and (r[k] is None or abs(r[k] - was[k]) > 10): worse.append(f"{'G/D' if k == 'lr' else 'H/B'} {r[k]} (avant {was[k]}, ± 1 point toléré)")
        if was.get('dc') is not None and (r['dc'] is None or r['dc'] > was['dc'] + 0.5): worse.append(f"centrage dû au contour {r['dc']} pt (avant {was['dc']})")
        if was.get('gap') is not None and (r['gap'] is None or r['gap'] > was['gap'] + 0.5): worse.append(f"écart G/D + H/B {r['gap']} (avant {was['gap']})")
        if was.get('ok') and not r['ok']: worse.append(f'attendu du brief perdu ({e[0]})')
        s.check(not worse, f'{f}: pas de régression' + ('' if not worse else ' — ' + ' ; '.join(worse)))
        better = []
        if was.get('err') and not r['err']: better.append('mesurée (était refusée)')
        if was.get('cerr') is not None and r['cerr'] is not None and r['cerr'] < was['cerr'] - 0.3: better.append(f"coins {was['cerr']} → {r['cerr']} %")
        if was.get('dc') is not None and r['dc'] is not None and r['dc'] < was['dc'] - 0.5: better.append(f"centrage {was['dc']} → {r['dc']} pt")
        if was.get('err') and r['dc'] is not None and r['dc'] <= 2: better.append(f"centrage dû au contour {r['dc']} pt")
        if was.get('gap') is not None and r['gap'] is not None and r['gap'] < was['gap'] - 0.5: better.append(f"écart {was['gap']} → {r['gap']}")
        if e and not was.get('ok') and r['ok']: better.append('attendu du brief tenu')
        if better: print(f'INFO {f}: mieux que REF ({", ".join(better)}) : mettre REF à jour', flush=True)
    # image trop petite (A6) : trois étuis nets réduits au quart (carte ≈ 380 px de haut) → mesurés, marge élargie avec la raison,
    # erreur due au contour dans la marge
    big = {f: r for f, r, _ in rows}
    for f in SMALLS:
        if f not in big: continue
        R = REFS[f]['reference']['coins']; r = pg.evaluate(SMALL, [f'{ORIGIN}/tests/photos/retex2/{f}', 0.25])
        ax = dcent(r['C'], R, axes=True) if r['C'] and not r['err'] else None
        print(f"INFO {f} au quart : {r['err'] or 'mesurée'} ± {r['u']} {r['why']} erreur due au contour {ax}", flush=True)
        s.check(not r['err'] and 'res' in r['why'] and r['u'] > big[f]['u'] and max(ax) <= r['u'] + UTOL,
                f"{f}: au quart, mesurée, marge élargie (± {big[f]['u']} → ± {r['u']}, « image trop petite ») et honnête ({ax})")
    for grp, sel in (('photos du brief', lambda f: not f.startswith('etuis/')), ('étuis', lambda f: f.startswith('etuis/'))):
        g = [(f, r) for f, r, _ in rows if sel(f)]
        if not g: continue
        gp = [r['gap'] for _, r in g if r['gap'] is not None]; dc = sorted(r['dc'] for _, r in g if r['dc'] is not None)
        print(f"INFO bilan {grp} : centrage dû au contour (points G/D + H/B) : ≤ 1 pt {sum(1 for x in dc if x <= 1)}, ≤ 2 pt "
              f"{sum(1 for x in dc if x <= 2)}, ≤ 5 pt {sum(1 for x in dc if x <= 5)} sur {len(dc)} mesurées ; médiane {dc[len(dc) // 2] if dc else '—'}", flush=True)
        print(f"INFO bilan {grp} : {sum(1 for _, r in g if not r['err'])}/{len(g)} mesurées ; contours justes (≤ {CTOL} %) "
              f"{sum(1 for _, r in g if r['cerr'] is not None and r['cerr'] <= CTOL)}/{sum(1 for f, _ in g if (REFS.get(f) or {}).get('reference'))} ; "
              f"écart G/D + H/B à la mesure sur les coins de référence : moyen {round(sum(gp) / len(gp), 2) if gp else '—'} sur {len(gp)}, "
              f"pire {max(gp) if gp else '—'}", flush=True)
    n = len(rows); cj = sum(1 for _, r, _ in rows if r['cerr'] is not None and r['cerr'] <= CTOL)
    nc = sum(1 for _, r, _ in rows if r['cerr'] is not None or (REFS.get(_) or {}).get('reference'))
    ex = [(f, r) for f, r, e in rows if e]
    print(f"INFO bilan : {sum(1 for _, r, _ in rows if not r['err'])}/{n} mesurées ; contours justes (≤ {CTOL} %) {cj}/"
          f"{sum(1 for f, _, _ in rows if (REFS.get(f) or {}).get('reference'))} ; attendus du brief tenus {sum(1 for _, r in ex if r['ok'])}/{len(ex)}", flush=True)
    # A5 (20 déc. 2026) : chaque photo du brief analysée 5 fois dans chaque mode (photos du vendeur, carte en main) → toujours le même
    # résultat dans un mode, et les mêmes chiffres dans les deux (à la marge annoncée près) ; seul écart permis : carte en main, un contour
    # au bord de la photo donne « Recule un peu » (conseil valable quand on tient la carte), là où la photo du vendeur est prise telle quelle
    for f in PHOTOS:
        if f.startswith('etuis/') or (only and not f.startswith(only)): continue
        res = {m: [pg.evaluate(ANALYZE, [f'{ORIGIN}/tests/photos/retex2/{f}', m, None]) for _ in range(5)] for m in ('photo', 'main')}
        key = lambda r: r['err'] or (r['lr'], r['tb'], r['u'], r['nb'])
        same = all(len({key(r) for r in res[m]}) == 1 for m in res)
        a, b = res['photo'][0], res['main'][0]
        if a['err'] or b['err']: agree = key(a) == key(b) or b['err'] == 'recule'
        else: agree = abs(a['lr'] - b['lr']) <= 10 * min(a['u'], b['u']) and abs(a['tb'] - b['tb']) <= 10 * min(a['u'], b['u'])
        s.check(same and agree, f"{f}: 5 analyses par mode, même résultat ; vendeur {key(a)} · en main {key(b)}")
    s.check(not errs, 'aucune erreur de script ' + ' | '.join(errs)[:300])
    ctx.close()

if __name__ == '__main__':
    main('Banc du RETEX 2 (retex2_t)', body, {
        'bandes': {'js': [("const B=gcBars(o);if(B){", "const B=null;if(B){")]},   # A1 : bandes d'une capture gardées
        'cote':   {'js': [("return{C:gcSideFix(o,f.corners)};", "return{C:f.corners};")]},   # A3 : côté sur l'ombre du scan gardé
        'etui':   {'js': [("if(k.etui)return{C:k.C,etui:true};", "if(k.etui)return r;")]},   # A6 : carte trouvée dans l'étui ignorée
        'paroi':  {'js': [("if(!etui)cs=cs.map(()=>[0]);", "cs=cs.map(()=>[0]);")]},   # A6 : bande sombre de la paroi jamais franchie
        'fragment': {'js': [("if(f.err==='small'&&f.corners&&!gcCardLike(f.corners))", "if(0)")]},   # A4 : bout de carte pris pour une carte trop petite
        'bandes-main': {'js': [("  if(!opt.crop){const B=gcBars(o);", "  if(opt.photo&&!opt.crop){const B=gcBars(o);")]},   # A5 : captures traitées seulement en photo fournie
        'marge-deduit': {'js': [("const GC_CU={ded:5,", "const GC_CU={ded:0,")], 'only': 'etuis/'},   # A6 : côté déduit sans marge
        'marge-petite': {'js': [("if(h<GC_RES.h0){", "if(0){")], 'only': 'etuis/'},   # A6 : image trop petite sans marge
        'cote-vendeur': {'js': [("return{C:gcSideFix(o,cgRefineEdges(o,outer)||outer)};", "return{C:cgRefineEdges(o,outer)||outer};")], 'only': 'noctali-verso'},   # A6 : bas du verso sur le fond du scan
        'reflet-centre': {'js': [("if(q.glare>GC_GLARE&&!opt.photo)", "if(q.glare>GC_GLARE)")], 'only': 'noctali-verso'},   # A6 : blanc imprimé du verso pris pour un reflet
        'propor': {'js': [("if(d.p)y1=y0+(x1-x0)/C.asp;", "if(d.p)y1=y0+(x1-x0)/C.asp*1.03;")]},   # A6 : bas déduit des proportions faussé
        'plein-cadre': {'js': [("const r=gcFull(o,gcFindBase(o,opt));", "const r=gcFindBase(o,opt);")], 'only': 'dracolosse-asc-recto-plein'},   # cas 7 : carte plein cadre « coupée »
        'plein-cotes': {'js': [("const C=gcFullSnap(o,k.C,sg);", "const C=k.C;")], 'only': 'dracolosse-asc-recto-plein'},   # cas 7 : côtés de cgCase gardés (bas sur l'illustration)
        'plein-ombre': {'js': [(",rel:0.6,", ",rel:0,")], 'only': 'dracolosse-asc-recto-plein'},   # cas 7 : bout de côté dans l'ombre portée gardé
        'plein-debut': {'js': [(",q:0.25};", ",q:9};")], 'only': 'dracolosse-asc-recto-plein'},   # cas 7 : bord au milieu du passage, pas à son début
    })
