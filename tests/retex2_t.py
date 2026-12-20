# Banc du RETEX 2 (gradation sur photos de vendeurs, brief docs/briefs/retex-2.md, lot A) : chaque photo de tests/photos/retex2/
# passe dans le moteur de l'app (chemin du labo, que tests/labo_t.py prouve identique à « Vérifier pour la gradation »), mode
# photos du vendeur. Pour chacune : erreur ou coins trouvés, écart des coins à la référence de l'utilisateur (references.json,
# en % de la hauteur de la carte), centrage G/D et H/B, et le résultat attendu du tableau du brief quand il est chiffrable.
#   REF : état de chaque photo au dernier lot accepté. Une photo qui se dégrade (contour trouvé → refusé, coins plus loin de la
#   référence, attendu du brief perdu) est une ALERTE ; une photo qui s'améliore est signalée en INFO (mettre REF à jour).
#   python3 tests/retex2_t.py [--only <début du nom d'une photo>]
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import ROOT, ORIGIN, SLOW, main

DIR = f'{ROOT}/tests/photos/retex2'
REFS = json.load(open(f'{DIR}/references.json', encoding='utf-8'))['photos']
PHOTOS = sorted(f for f in os.listdir(DIR) if re.search(r'\.(jpe?g|png|webp)$', f, re.I))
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
}

# état au 20 déc. 2026 (moteur v-190, avant le lot A) : err, ou coins à la référence (cerr, %) ; ok : attendu du brief tenu
REF = {
    'dracaufeu-151-recto-toploader.jpg': {'err': 'etui'},
    'dracaufeu-mew-recto-toploader-capture.jpg': {'err': 'etui', 'ok': False},
    'dracaufeu-obf-recto-toploader-capture.jpg': {'err': 'recule', 'ok': True},   # 20 déc., A-1 : mesurée à tort (lignes par défaut) → « recule », accepté par l'utilisateur
    'dracaufeu-obf-recto-toploader.webp': {'err': 'small', 'ok': False},
    'dracaufeu-obf-verso-capture.jpg': {},   # 20 déc., A1 : bandes de la capture retirées → mesurée (était « flou ») ; sans bordure (lot B)
    'dracolosse-asc-recto-fond-blanc-capture.jpg': {'cerr': 0.03},
    'dracolosse-asc-recto-fond-sombre-capture.jpg': {'cerr': 11.39},
    'dracolosse-asc-recto-presentoir.webp': {'cerr': 40.84},
    'noctali-recto-scan-capture.jpg': {'lr': 512, 'tb': 522, 'ok': False},   # 20 déc., A1 + A3 : était « étui » ; attendu ≈ 51/49 · 51/49
    'noctali-verso-scan-capture.jpg': {'err': 'glare', 'ok': False},   # 20 déc., A1 : était « recule » ; blanc imprimé pris pour un reflet (A6)
    'pharamp-cri-recto-capture.jpg': {'cerr': 27.32},   # 20 déc., A-1 : 22,65 → 27,32 % (faux avant comme après), accepté par l'utilisateur
    'pikachu-asc-recto-biais-capture.jpg': {},
    'pikachu-asc-recto-capture.jpg': {'cerr': 1.38},   # 20 déc., A1 : 6,65 → 1,38 %
    'pikachu-asc-verso-capture.jpg': {},
}

ANALYZE = """async ([url,mode])=>{const b=await (await fetch(url)).blob(),f=new File([b],url.split('/').pop(),{type:b.type});
  const{a}=await lbAnalyze(f,mode);const{w,auto,...r}=a;return{err:a.err||null,C:a.C||null,lr:a.lr??null,tb:a.tb??null,u:a.u??null,
  nb:!!a.nb,dist:!!a.dist,sk:!!a.sk?.bad,ms:a.ms}}"""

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
        r = pg.evaluate(ANALYZE, [f'{ORIGIN}/tests/photos/retex2/{f}', 'photo'])
        ref = (REFS.get(f) or {}).get('reference') or {}
        R = ref.get('coins'); h = None
        if R: h = (((R[3][0] - R[0][0]) ** 2 + (R[3][1] - R[0][1]) ** 2) ** 0.5 + ((R[2][0] - R[1][0]) ** 2 + (R[2][1] - R[1][1]) ** 2) ** 0.5) / 2
        r['cerr'] = cerr(r['C'], R, h) if h else None
        r['gap'] = round((abs(r['lr'] - ref['lr']) + abs(r['tb'] - ref['tb'])) / 20, 2) if ref.get('lr') and r['lr'] is not None and not r['nb'] else None
        e = EXPECT.get(f); r['ok'] = e[1](r) if e else None
        rows.append((f, r, e))
        print(f"INFO {f:46} {r['err'] or 'mesurée':9} coins {'—' if r['cerr'] is None else str(r['cerr']) + ' %':>8} "
              f"G/D {r['lr'] if r['lr'] is not None else '—'} H/B {r['tb'] if r['tb'] is not None else '—'} ± {r['u']}"
              f"{' sans-bordure' if r['nb'] else ''}{' biais' if r['sk'] else ''}{' bords-courbes' if r['dist'] else ''}"
              f"{'' if r['gap'] is None else ' écart ' + str(r['gap'])}{'' if e is None else ' | attendu : ' + e[0] + (' ✓' if r['ok'] else ' ✗')}", flush=True)
        was = REF.get(f)
        if was is None: s.check(False, f'{f}: absente de REF (état de référence à noter)'); continue
        worse = []
        if not was.get('err') and r['err']: worse.append(f"refusée ({r['err']}) alors qu'elle était mesurée")
        if was.get('cerr') is not None and (r['cerr'] is None or r['cerr'] > was['cerr'] + 0.3): worse.append(f"coins à {r['cerr']} % de la référence (avant {was['cerr']} %)")
        for k in ('lr', 'tb'):
            if was.get(k) is not None and (r[k] is None or abs(r[k] - was[k]) > 10): worse.append(f"{'G/D' if k == 'lr' else 'H/B'} {r[k]} (avant {was[k]}, ± 1 point toléré)")
        if was.get('ok') and not r['ok']: worse.append(f'attendu du brief perdu ({e[0]})')
        s.check(not worse, f'{f}: pas de régression' + ('' if not worse else ' — ' + ' ; '.join(worse)))
        better = []
        if was.get('err') and not r['err']: better.append('mesurée (était refusée)')
        if was.get('cerr') is not None and r['cerr'] is not None and r['cerr'] < was['cerr'] - 0.3: better.append(f"coins {was['cerr']} → {r['cerr']} %")
        if e and not was.get('ok') and r['ok']: better.append('attendu du brief tenu')
        if better: print(f'INFO {f}: mieux que REF ({", ".join(better)}) : mettre REF à jour', flush=True)
    n = len(rows); cj = sum(1 for _, r, _ in rows if r['cerr'] is not None and r['cerr'] <= CTOL)
    nc = sum(1 for _, r, _ in rows if r['cerr'] is not None or (REFS.get(_) or {}).get('reference'))
    ex = [(f, r) for f, r, e in rows if e]
    print(f"INFO bilan : {sum(1 for _, r, _ in rows if not r['err'])}/{n} mesurées ; contours justes (≤ {CTOL} %) {cj}/"
          f"{sum(1 for f, _, _ in rows if (REFS.get(f) or {}).get('reference'))} ; attendus du brief tenus {sum(1 for _, r in ex if r['ok'])}/{len(ex)}", flush=True)
    s.check(not errs, 'aucune erreur de script ' + ' | '.join(errs)[:300])
    ctx.close()

if __name__ == '__main__':
    main('Banc du RETEX 2 (retex2_t)', body, {
        'bandes': {'js': [("const B=gcBars(o);if(B){", "const B=null;if(B){")]},   # A1 : bandes d'une capture gardées
        'cote':   {'js': [("return{C:gcSideFix(o,f.corners)};", "return{C:f.corners};")]},   # A3 : côté sur l'ombre du scan gardé
    })
